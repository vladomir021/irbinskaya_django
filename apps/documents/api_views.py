from rest_framework import viewsets, status, generics
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.shortcuts import get_object_or_404
from django.db.models import Q
import os

from .models import Document, DocumentCategory, DocumentChunk
from .serializers import (
    DocumentSerializer, DocumentCategorySerializer, DocumentChunkSerializer,
    DocumentListSerializer, DocumentUploadSerializer, DocumentSearchSerializer
)
from .filters import DocumentFilter
from .services.document_processor import DocumentProcessor


class DocumentCategoryViewSet(viewsets.ModelViewSet):
    """API для категорий документов"""
    queryset = DocumentCategory.objects.all()
    serializer_class = DocumentCategorySerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['category_type', 'parent']
    search_fields = ['name', 'description']
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Поддержка древовидной структуры
        parent_id = self.request.query_params.get('parent_id')
        if parent_id:
            if parent_id == 'null':
                queryset = queryset.filter(parent__isnull=True)
            else:
                queryset = queryset.filter(parent_id=parent_id)
        
        return queryset
    
    @action(detail=True, methods=['get'])
    def documents(self, request, pk=None):
        """Получить документы в категории"""
        category = self.get_object()
        documents = category.documents.all()
        serializer = DocumentListSerializer(documents, many=True)
        return Response(serializer.data)


class DocumentViewSet(viewsets.ModelViewSet):
    """API для документов"""
    queryset = Document.objects.filter(is_active=True)
    serializer_class = DocumentSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_class = DocumentFilter
    search_fields = ['title', 'doc_number', 'keywords', 'content']
    
    def get_serializer_class(self):
        if self.action == 'list':
            return DocumentListSerializer
        return DocumentSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset().select_related(
            'category', 'equipment', 'uploaded_by'
        )
        
        # Фильтрация по статусу индексации
        indexed = self.request.query_params.get('indexed')
        if indexed == 'true':
            queryset = queryset.filter(is_indexed=True)
        elif indexed == 'false':
            queryset = queryset.filter(is_indexed=False)
        
        # Фильтрация по наличию файла
        has_file = self.request.query_params.get('has_file')
        if has_file == 'true':
            queryset = queryset.filter(Q(file__isnull=False) | Q(external_path__isnull=False))
        elif has_file == 'false':
            queryset = queryset.filter(file__isnull=True, external_path__isnull=True)
        
        return queryset
    
    def perform_create(self, serializer):
        serializer.save(uploaded_by=self.request.user)
    
    @action(detail=True, methods=['post'])
    def index(self, request, pk=None):
        """Запустить индексацию документа"""
        document = self.get_object()
        
        try:
            processor = DocumentProcessor()
            result = processor.process_document(document)
            
            return Response({
                'status': 'success',
                'message': 'Документ успешно проиндексирован',
                'chunks_count': result.get('chunks_count', 0)
            })
        except Exception as e:
            return Response({
                'status': 'error',
                'message': f'Ошибка индексации: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=True, methods=['get'])
    def chunks(self, request, pk=None):
        """Получить фрагменты документа"""
        document = self.get_object()
        chunks = document.chunks.all()
        serializer = DocumentChunkSerializer(chunks, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def reindex(self, request, pk=None):
        """Пометить документ для переиндексации"""
        document = self.get_object()
        document.mark_for_reindex()
        return Response({
            'status': 'success',
            'message': 'Документ помечен для переиндексации'
        })
    
    @action(detail=True, methods=['get'])
    def file_info(self, request, pk=None):
        """Получить информацию о файле"""
        document = self.get_object()
        actual_path = document.get_actual_path()
        
        info = {
            'exists': False,
            'path': actual_path,
            'size': document.file_size,
            'size_display': document.get_file_size_display(),
            'type': document.file_type,
            'last_modified': document.last_modified,
        }
        
        if actual_path and os.path.exists(actual_path):
            info['exists'] = True
            try:
                info['size'] = os.path.getsize(actual_path)
                info['last_modified'] = os.path.getmtime(actual_path)
            except:
                pass
        
        return Response(info)


class DocumentChunkViewSet(viewsets.ReadOnlyModelViewSet):
    """API для фрагментов документов (только чтение)"""
    queryset = DocumentChunk.objects.all()
    serializer_class = DocumentChunkSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['document', 'page_number']
    
    def get_queryset(self):
        queryset = super().get_queryset().select_related('document')
        
        # Фильтрация по документу
        document_id = self.request.query_params.get('document_id')
        if document_id:
            queryset = queryset.filter(document_id=document_id)
        
        return queryset


class DocumentSearchAPIView(generics.ListAPIView):
    """API для поиска документов"""
    serializer_class = DocumentListSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        queryset = Document.objects.filter(is_active=True).select_related(
            'category', 'equipment'
        )
        
        search_serializer = DocumentSearchSerializer(data=self.request.query_params)
        if search_serializer.is_valid():
            data = search_serializer.validated_data
            
            # Поиск по тексту
            if data['query']:
                queryset = queryset.filter(
                    Q(title__icontains=data['query']) |
                    Q(doc_number__icontains=data['query']) |
                    Q(keywords__icontains=data['query']) |
                    Q(content__icontains=data['query'])
                )
            
            # Дополнительные фильтры
            if data.get('doc_type'):
                queryset = queryset.filter(doc_type=data['doc_type'])
            
            if data.get('category_id'):
                queryset = queryset.filter(category_id=data['category_id'])
            
            if data.get('indexed_only'):
                queryset = queryset.filter(is_indexed=True)
        
        return queryset
    
    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        
        # Пагинация
        limit = int(request.query_params.get('limit', 10))
        offset = int(request.query_params.get('offset', 0))
        
        total = queryset.count()
        queryset = queryset[offset:offset + limit]
        
        serializer = self.get_serializer(queryset, many=True)
        
        return Response({
            'count': total,
            'next': offset + limit < total,
            'previous': offset > 0,
            'results': serializer.data
        })


class DocumentUploadAPIView(generics.CreateAPIView):
    """API для загрузки документа"""
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    permission_classes = [IsAuthenticated]
    serializer_class = DocumentUploadSerializer
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            # Создание документа
            document_data = serializer.validated_data.copy()
            
            # Создаем документ
            document = Document.objects.create(
                title=document_data['title'],
                doc_number=document_data.get('doc_number', ''),
                doc_type=document_data['doc_type'],
                keywords=document_data.get('keywords', ''),
                uploaded_by=request.user
            )
            
            # Обработка файла или внешнего пути
            if 'file' in document_data and document_data['file']:
                document.file = document_data['file']
            elif 'external_path' in document_data and document_data['external_path']:
                document.external_path = document_data['external_path']
            
            # Установка категории и оборудования
            if document_data.get('category_id'):
                document.category_id = document_data['category_id']
            if document_data.get('equipment_id'):
                document.equipment_id = document_data['equipment_id']
            
            document.save()
            
            # Возвращаем созданный документ
            result_serializer = DocumentSerializer(document)
            return Response(result_serializer.data, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)


class DocumentDownloadAPIView(generics.GenericAPIView):
    """API для скачивания документа"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        document = get_object_or_404(Document, pk=pk)
        actual_path = document.get_actual_path()
        
        if not actual_path or not os.path.exists(actual_path):
            return Response(
                {'error': 'Файл не найден'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Увеличиваем счетчик открытий
        document.increment_open_count()
        
        # В реальном приложении здесь был бы код для отдачи файла
        # Для API возвращаем информацию о файле
        return Response({
            'document_id': document.id,
            'title': document.title,
            'file_path': actual_path,
            'file_name': os.path.basename(actual_path),
            'file_size': document.file_size,
            'download_url': f'/documents/{pk}/download/'  # URL для скачивания через веб-интерфейс
        })


class IndexDocumentAPIView(generics.GenericAPIView):
    """API для индексации документа"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, pk):
        document = get_object_or_404(Document, pk=pk)
        
        try:
            processor = DocumentProcessor()
            result = processor.process_document(document)
            
            return Response({
                'status': 'success',
                'message': 'Документ успешно проиндексирован',
                'document_id': document.id,
                'chunks_count': result.get('chunks_count', 0),
                'is_indexed': document.is_indexed
            })
        except Exception as e:
            return Response({
                'status': 'error',
                'message': f'Ошибка индексации: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class DocumentStatisticsAPIView(generics.GenericAPIView):
    """API для получения статистики по документам"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        from django.db.models import Count, Q
        from datetime import datetime, timedelta
        
        # Базовая статистика
        total = Document.objects.count()
        indexed = Document.objects.filter(is_indexed=True).count()
        
        # По типам документов
        by_type = Document.objects.values('doc_type').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # По категориям
        by_category = Document.objects.values('category__name').annotate(
            count=Count('id')
        ).filter(category__isnull=False).order_by('-count')[:10]
        
        # Активность за последние 30 дней
        last_30_days = datetime.now() - timedelta(days=30)
        recent_uploads = Document.objects.filter(
            upload_date__gte=last_30_days
        ).count()
        
        # Документы без файлов
        missing_files = Document.objects.filter(
            Q(file__isnull=True) & Q(external_path__isnull=True)
        ).count()
        
        # Документы требующие индексации
        needs_indexing = Document.objects.filter(
            Q(is_indexed=False) | Q(needs_reindex=True)
        ).count()
        
        return Response({
            'total_documents': total,
            'indexed_documents': indexed,
            'indexed_percentage': round((indexed / total * 100) if total > 0 else 0, 1),
            'by_type': list(by_type),
            'by_category': list(by_category),
            'recent_uploads_30d': recent_uploads,
            'missing_files': missing_files,
            'needs_indexing': needs_indexing
        })


class BulkUploadAPIView(generics.GenericAPIView):
    """API для массовой загрузки документов из директории"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        # Этот endpoint будет реализован позже
        return Response({
            'status': 'not_implemented',
            'message': 'Массовая загрузка будет реализована в следующих версиях'
        })


class CheckFileExistsAPIView(generics.GenericAPIView):
    """API для проверки существования файла"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        document = get_object_or_404(Document, pk=pk)
        actual_path = document.get_actual_path()
        
        exists = False
        if actual_path:
            exists = os.path.exists(actual_path)
        
        return Response({
            'document_id': document.id,
            'title': document.title,
            'file_path': actual_path,
            'exists': exists,
            'last_checked': datetime.now().isoformat()
        })