from django.core.management.base import BaseCommand
from django.utils import timezone
from django.db.models import Q
from tqdm import tqdm
import logging

from apps.documents.models import Document
from apps.documents.services.document_processor import DocumentProcessor

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    """Команда для индексации всех документов"""
    help = 'Индексация всех документов для RAG системы'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--batch-size',
            type=int,
            default=10,
            help='Размер батча для обработки'
        )
        parser.add_argument(
            '--reindex',
            action='store_true',
            help='Переиндексировать все документы'
        )
        parser.add_argument(
            '--only-missing',
            action='store_true',
            help='Индексировать только неиндексированные документы'
        )
        parser.add_argument(
            '--document-ids',
            type=str,
            help='ID документов для индексации (через запятую)'
        )
    
    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Запуск индексации документов...'))
        
        # Определяем какие документы индексировать
        if options['document_ids']:
            document_ids = [int(id.strip()) for id in options['document_ids'].split(',')]
            documents = Document.objects.filter(id__in=document_ids)
            total = documents.count()
            self.stdout.write(f'Индексация {total} выбранных документов...')
        elif options['reindex']:
            documents = Document.objects.all()
            total = documents.count()
            self.stdout.write(f'Переиндексация всех {total} документов...')
        elif options['only_missing']:
            documents = Document.objects.filter(
                Q(is_indexed=False) | Q(needs_reindex=True)
            )
            total = documents.count()
            self.stdout.write(f'Индексация {total} неиндексированных документов...')
        else:
            # Индексируем все документы
            documents = Document.objects.all()
            total = documents.count()
            self.stdout.write(f'Индексация всех {total} документов...')
        
        if total == 0:
            self.stdout.write(self.style.WARNING('Нет документов для индексации'))
            return
        
        # Создаем процессор
        processor = DocumentProcessor()
        
        # Статистика
        success_count = 0
        error_count = 0
        errors = []
        
        # Используем tqdm для прогресс-бара
        with tqdm(total=total, desc="Индексация документов") as pbar:
            batch_size = options['batch_size']
            
            for i in range(0, total, batch_size):
                batch = documents[i:i + batch_size]
                
                for document in batch:
                    try:
                        if options['reindex']:
                            result = processor.reindex_document(document)
                        else:
                            result = processor.process_document(document)
                        
                        if result['success']:
                            success_count += 1
                            pbar.set_postfix({
                                'success': success_count,
                                'errors': error_count,
                                'chunks': result.get('chunks_count', 0)
                            })
                        else:
                            error_count += 1
                            errors.append({
                                'document_id': document.id,
                                'title': document.title,
                                'error': result.get('error', 'Неизвестная ошибка')
                            })
                            logger.error(f"Ошибка индексации документа {document.id}: {result.get('error')}")
                    
                    except Exception as e:
                        error_count += 1
                        errors.append({
                            'document_id': document.id,
                            'title': document.title,
                            'error': str(e)
                        })
                        logger.exception(f"Исключение при индексации документа {document.id}")
                    
                    pbar.update(1)
        
        # Выводим статистику
        self.stdout.write('\n' + '='*50)
        self.stdout.write(self.style.SUCCESS('Индексация завершена!'))
        self.stdout.write(f'Обработано документов: {total}')
        self.stdout.write(f'Успешно: {success_count}')
        self.stdout.write(f'С ошибками: {error_count}')
        
        if error_count > 0:
            self.stdout.write(self.style.ERROR('\nОшибки:'))
            for error in errors[:10]:  # Показываем первые 10 ошибок
                self.stdout.write(f"  Документ {error['document_id']} ({error['title']}): {error['error']}")
            
            if len(errors) > 10:
                self.stdout.write(f"  ... и еще {len(errors) - 10} ошибок")
        
        # Сохраняем статистику
        self._save_statistics(success_count, error_count)
    
    def _save_statistics(self, success_count, error_count):
        """Сохранить статистику индексации"""
        from apps.core.models import Configuration
        
        try:
            stats = Configuration.objects.get(key='indexing_statistics')
            stats.value = f'{{"last_run": "{timezone.now()}", "success": {success_count}, "errors": {error_count}}}'
            stats.save()
        except Configuration.DoesNotExist:
            Configuration.objects.create(
                key='indexing_statistics',
                value=f'{{"last_run": "{timezone.now()}", "success": {success_count}, "errors": {error_count}}}',
                description='Статистика последней индексации документов',
                data_type='json'
            )