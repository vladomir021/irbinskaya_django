from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.db.models import Q, F
from django.contrib import messages
from django.http import JsonResponse, FileResponse, Http404
from django.views.decorators.http import require_POST, require_http_methods
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
import os
import logging
import json
from .services.text_chunker import TextChunker
from .models import DocumentChunk
from .models import Document, DocumentCategory
from .forms import DocumentForm

logger = logging.getLogger(__name__)
# Импорты с обработкой ошибок
try:
    from .services.document_analyzer import DocumentAnalyzer
except ImportError:
    DocumentAnalyzer = None
    logger.warning("DocumentAnalyzer not available")

try:
    from .services.document_processor import DocumentProcessor
except ImportError:
    DocumentProcessor = None
    logger.warning("DocumentProcessor not available")


class DocumentListView(LoginRequiredMixin, ListView):
    """Список всех документов"""
    model = Document
    template_name = 'documents/document_list.html'
    context_object_name = 'documents'
    paginate_by = 20
    
    def get_queryset(self):
        queryset = Document.objects.filter(is_active=True).select_related(
            'category', 'equipment', 'uploaded_by'
        )
        
        # Поиск
        search_query = self.request.GET.get('q')
        if search_query:
            queryset = queryset.filter(
                Q(title__icontains=search_query) |
                Q(doc_number__icontains=search_query) |
                Q(keywords__icontains=search_query) |
                Q(content__icontains=search_query)
            )
        
        # Фильтрация по типу
        doc_type = self.request.GET.get('type')
        if doc_type:
            queryset = queryset.filter(doc_type=doc_type)
        
        # Фильтрация по категории
        category_id = self.request.GET.get('category')
        if category_id:
            queryset = queryset.filter(category_id=category_id)
        
        # Фильтрация по статусу индексации
        indexed = self.request.GET.get('indexed')
        if indexed == 'true':
            queryset = queryset.filter(is_indexed=True)
        elif indexed == 'false':
            queryset = queryset.filter(is_indexed=False)
        
        # Сортировка
        sort_by = self.request.GET.get('sort', '-upload_date')
        valid_sort_fields = ['title', 'doc_number', 'upload_date', 'open_count']
        
        if sort_by.lstrip('-') in valid_sort_fields:
            queryset = queryset.order_by(sort_by)
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = DocumentCategory.objects.all()
        context['document_types'] = Document.DOCUMENT_TYPES
        context['total_count'] = Document.objects.filter(is_active=True).count()
        context['indexed_count'] = Document.objects.filter(is_active=True, is_indexed=True).count()
        
        if context['total_count'] > 0:
            context['indexed_percentage'] = round(
                (context['indexed_count'] / context['total_count']) * 100, 1
            )
        else:
            context['indexed_percentage'] = 0
        
        return context


class DocumentDetailView(LoginRequiredMixin, DetailView):
    """Детальная информация о документе"""
    model = Document
    template_name = 'documents/document_detail.html'
    context_object_name = 'document'
    
    def get_object(self, queryset=None):
        """
        Получаем документ и атомарно увеличиваем счетчик просмотров.
        Это самый правильный способ - атомарное обновление через F().
        """
        # Получаем объект стандартным способом
        obj = super().get_object(queryset)
        
        # Атомарное увеличение счетчика просмотров в БД
        # Используем F() выражение для thread-safe обновления
        Document.objects.filter(pk=obj.pk).update(
            open_count=F('open_count') + 1,
            last_opened=timezone.now()
        )
        
        # Обновляем локальную копию объекта
        obj.refresh_from_db()
        
        return obj
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Безопасный доступ к фрагментам
        document = self.object
        if hasattr(document, 'chunks') and hasattr(document.chunks, 'all'):
            context['chunks'] = document.chunks.all()[:20]
        else:
            context['chunks'] = []
            
        return context


class DocumentCreateView(LoginRequiredMixin, CreateView):
    """Создание нового документа"""
    model = Document
    form_class = DocumentForm
    template_name = 'documents/document_form.html'
    
    def get_success_url(self):
        # Вместо перенаправления на анализ, показываем детальную страницу
        return reverse_lazy('documents:detail', kwargs={'pk': self.object.pk})
    
    def form_valid(self, form):
        form.instance.uploaded_by = self.request.user
        response = super().form_valid(form)
        
        messages.success(self.request, f'Документ "{form.instance.title}" успешно добавлен')
        
        # Информируем о возможности анализа
        messages.info(self.request, 
                     'Документ сохранен. Вы можете проанализировать его AI на странице документа.')
        
        return response


class DocumentUpdateView(LoginRequiredMixin, UpdateView):
    """Редактирование документа"""
    model = Document
    form_class = DocumentForm
    template_name = 'documents/document_form.html'
    
    def get_success_url(self):
        return reverse_lazy('documents:detail', kwargs={'pk': self.object.pk})
    
    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f'Документ "{form.instance.title}" успешно обновлен')
        return response
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = f'Редактирование документа: {self.object.title}'
        return context


class DocumentDeleteView(LoginRequiredMixin, DeleteView):
    """Удаление документа"""
    model = Document
    template_name = 'documents/document_confirm_delete.html'
    success_url = reverse_lazy('documents:list')
    
    def delete(self, request, *args, **kwargs):
        response = super().delete(request, *args, **kwargs)
        messages.success(request, 'Документ успешно удален')
        return response


def download_document(request, pk):
    """Скачивание документа"""
    document = get_object_or_404(Document, pk=pk)
    actual_path = document.get_actual_path()
    
    if not actual_path or not os.path.exists(actual_path):
        raise Http404("Файл не найден")
    
    # Атомарное увеличение счетчика
    Document.objects.filter(pk=document.pk).update(
        open_count=F('open_count') + 1,
        last_opened=timezone.now()
    )
    
    try:
        # Отправляем файл
        response = FileResponse(open(actual_path, 'rb'))
        filename = os.path.basename(actual_path)
        
        # Устанавливаем правильные заголовки
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        response['Content-Type'] = 'application/octet-stream'
        
        return response
    except Exception as e:
        logger.error(f"Ошибка скачивания файла {actual_path}: {e}")
        raise Http404("Ошибка при открытии файла")


@require_POST
def mark_for_reindex(request, pk):
    """Пометить документ для переиндексации"""
    document = get_object_or_404(Document, pk=pk)
    document.mark_for_reindex()
    return JsonResponse({
        'status': 'success', 
        'message': 'Документ помечен для переиндексации'
    })


# apps/documents/views.py
@require_POST
def index_document(request, pk):
    """Запустить индексацию документа"""
    from .services.document_processor import DocumentProcessor
    from apps.ai_assistant.services.vector_search import VectorSearchService
    
    document = get_object_or_404(Document, pk=pk)
    
    try:
        # Создаем процессор
        processor = DocumentProcessor()
        
        # Проверяем что файл существует
        actual_path = document.get_actual_path()
        if not actual_path or not os.path.exists(actual_path):
            return JsonResponse({
                'status': 'error',
                'message': f'Файл не найден: {actual_path}'
            }, status=400)
        
        # Запускаем обработку
        process_result = processor.process_document(document)
        
        # Проверяем успешность обработки
        if not process_result.get('success'):
            return JsonResponse({
                'status': 'error',
                'message': process_result.get('error', 'Ошибка обработки документа')
            }, status=500)
        
        # Создаем фрагменты из текста документа
        text = document.content
        chunks_created = 0
        
        if text and len(text.strip()) > 0:
            # Используем TextChunker для создания фрагментов
            chunker = TextChunker()
            
            # Выбираем метод разбиения в зависимости от типа документа
            chunks_data = []
            
            # Для PDF пробуем разбивать по страницам (если есть информация)
            if document.file_type == 'pdf' and hasattr(process_result, 'page_breaks'):
                chunks_data = chunker.chunk_by_pages(text, process_result.get('page_breaks', []))
            else:
                # Используем стандартное разбиение с сохранением границ предложений
                chunks_data = chunker.chunk(
                    text, 
                    chunk_size=600, 
                    overlap=100,
                    preserve_boundaries=True,
                    detect_sections=True
                )
            
            # Удаляем старые фрагменты если есть
            document.chunks.all().delete()
            
            # Сохраняем новые фрагменты в базу и собираем их в список
            chunk_objects = []  # ДОБАВИТЬ: список для хранения объектов чанков
            for chunk in chunks_data:
                # Создаем объект DocumentChunk
                chunk_obj = DocumentChunk.objects.create(
                    document=document,
                    chunk_index=chunk.index,
                    text=chunk.text,
                    token_count=chunk.token_count,
                    char_count=chunk.char_count,
                    page_number=chunk.page_number,
                    section=chunk.section
                )
                chunk_objects.append(chunk_obj)  # ДОБАВИТЬ: сохраняем объект
                chunks_created += 1
            
            # ДОБАВИТЬ: Добавляем в векторный индекс
            vector_index_success = False
            vector_error = None
            
            if chunk_objects:  # Если есть созданные чанки
                try:
                    vector_service = VectorSearchService()
                    vector_service.add_document_chunks(document, chunk_objects)
                    vector_service.save_index()
                    vector_index_success = True
                    vector_message = " и добавлен в векторный индекс"
                except Exception as e:
                    logger.error(f"Ошибка добавления в векторный индекс документа {pk}: {e}")
                    vector_error = str(e)
                    vector_message = f", но ошибка векторного индекса: {str(e)[:100]}"
            else:
                vector_message = "но чанков для векторного индекса нет"
            
            # Помечаем документ как проиндексированный
            document.mark_as_indexed(chunks_created)
            
            return JsonResponse({
                'status': 'success', 
                'message': f'Документ успешно проиндексирован\nСоздано фрагментов: {chunks_created}{vector_message}',
                'is_indexed': document.is_indexed,
                'chunks_count': document.chunks_count,
                'vector_index_success': vector_index_success,
                'vector_error': vector_error,
                'result': {
                    'success': True,
                    'chunks_created': chunks_created,
                    'text_length': len(text),
                    'text_extracted': bool(text and len(text.strip()) > 0),
                    'vector_indexed': vector_index_success
                }
            })
        else:
            # Если текста нет
            document.mark_as_indexed(0)
            return JsonResponse({
                'status': 'warning',
                'message': 'Документ обработан, но текст не извлечен или пуст',
                'is_indexed': document.is_indexed,
                'chunks_count': 0,
                'result': {
                    'success': True,
                    'chunks_created': 0,
                    'text_length': 0,
                    'text_extracted': False
                }
            })
        
    except Exception as e:
        logger.error(f"Ошибка индексации документа {pk}: {e}")
        return JsonResponse({
            'status': 'error',
            'message': f'Ошибка индексации: {str(e)}'
        }, status=500)

@require_POST
def analyze_document(request, pk):
    """Анализировать документ с помощью AI"""
    document = get_object_or_404(Document, pk=pk)
    
    try:
        if DocumentAnalyzer is None:
            return JsonResponse({
                'status': 'error',
                'message': 'Модуль DocumentAnalyzer не доступен'
            }, status=500)
        
        analyzer = DocumentAnalyzer()
        result = analyzer.analyze_document(document)
        
        return JsonResponse({
            'status': 'success' if result.get('success') else 'error',
            'message': result.get('message', 'Документ проанализирован') if result.get('success') else result.get('error', 'Ошибка анализа'),
            'updated_fields': result.get('updated_fields', {}),
            'analysis': result.get('analysis', {})
        })
        
    except Exception as e:
        logger.error(f"Ошибка анализа документа {pk}: {e}")
        return JsonResponse({
            'status': 'error',
            'message': f'Ошибка анализа: {str(e)}'
        }, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def analyze_file(request):
    """Анализировать загруженный файл с помощью AI"""
    try:
        # Проверяем наличие файла
        if 'file' not in request.FILES:
            return JsonResponse({
                'status': 'error',
                'message': 'Файл не предоставлен'
            }, status=400)
        
        uploaded_file = request.FILES['file']
        
        # Проверяем размер файла (макс. 10MB для анализа)
        if uploaded_file.size > 10 * 1024 * 1024:
            return JsonResponse({
                'status': 'error',
                'message': 'Файл слишком большой (максимум 10MB)'
            }, status=400)
        
        # Получаем дополнительные данные
        title = request.POST.get('title', uploaded_file.name)
        
        # Анализируем имя файла
        import re
        filename_without_ext = os.path.splitext(uploaded_file.name)[0]
        
        # Извлекаем номер документа из имени файла
        doc_number_match = re.search(r'(\d{2,}[-\s]?\d{2,})', uploaded_file.name)
        doc_number = doc_number_match.group(1) if doc_number_match else ''
        
        # Определяем тип по расширению
        ext = os.path.splitext(uploaded_file.name)[1].lower()
        ext_to_type = {
            '.pdf': 'technical',
            '.doc': 'contract',
            '.docx': 'contract',
            '.xls': 'report',
            '.xlsx': 'report',
            '.txt': 'instruction',
            '.rtf': 'instruction'
        }
        doc_type = ext_to_type.get(ext, 'other')
        
        # Генерируем ключевые слова из имени файла
        keywords = [word for word in re.split(r'[_\-\s]+', filename_without_ext) 
                   if word.isalnum() and len(word) > 2]
        
        # Предлагаем название
        suggested_title = filename_without_ext.replace('_', ' ').replace('-', ' ').title()
        
        return JsonResponse({
            'status': 'success',
            'doc_type': doc_type,
            'doc_number': doc_number,
            'keywords': keywords[:5],  # Берем первые 5 ключевых слов
            'suggested_title': suggested_title,
            'confidence': 0.7
        })
            
    except Exception as e:
        logger.error(f"Ошибка анализа файла: {e}")
        return JsonResponse({
            'status': 'error',
            'message': f'Внутренняя ошибка сервера: {str(e)}'
        }, status=500)
def document_statistics(request):
    """Статистика по документам"""
    from django.db.models import Count
    
    stats = {
        'total': Document.objects.count(),
        'indexed': Document.objects.filter(is_indexed=True).count(),
        'by_type': list(Document.objects.values('doc_type').annotate(
            count=Count('id')
        ).order_by('-count')),
        'by_category': list(Document.objects.values('category__name').annotate(
            count=Count('id')
        ).order_by('-count')[:10]),
        'recent_uploads': [
            {
                'id': doc.id,
                'title': doc.title,
                'upload_date': doc.upload_date.isoformat() if doc.upload_date else None
            }
            for doc in Document.objects.order_by('-upload_date')[:10]
        ],
        'most_viewed': [
            {
                'id': doc.id,
                'title': doc.title,
                'open_count': doc.open_count
            }
            for doc in Document.objects.order_by('-open_count')[:10]
        ],
    }
    
    return JsonResponse(stats)
    