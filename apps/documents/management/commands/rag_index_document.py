from django.core.management.base import BaseCommand
from django.core.exceptions import ObjectDoesNotExist

from apps.documents.models import Document
from apps.documents.services.document_processor import DocumentProcessor


class Command(BaseCommand):
    """Команда для индексации конкретного документа"""
    help = 'Индексация конкретного документа для RAG системы'
    
    def add_arguments(self, parser):
        parser.add_argument(
            'document_id',
            type=int,
            help='ID документа для индексации'
        )
        parser.add_argument(
            '--reindex',
            action='store_true',
            help='Переиндексировать документ'
        )
    
    def handle(self, *args, **options):
        document_id = options['document_id']
        
        try:
            document = Document.objects.get(id=document_id)
            self.stdout.write(f'Индексация документа: {document.title} (ID: {document.id})')
            
            processor = DocumentProcessor()
            
            if options['reindex']:
                self.stdout.write('Режим: переиндексация')
                result = processor.reindex_document(document)
            else:
                self.stdout.write('Режим: обычная индексация')
                result = processor.process_document(document)
            
            if result['success']:
                self.stdout.write(
                    self.style.SUCCESS(
                        f'Документ успешно проиндексирован! '
                        f'Создано фрагментов: {result["chunks_count"]}'
                    )
                )
                self.stdout.write(f'Длина текста: {result.get("text_length", 0)} символов')
            else:
                self.stdout.write(
                    self.style.ERROR(
                        f'Ошибка индексации: {result.get("error", "Неизвестная ошибка")}'
                    )
                )
        
        except ObjectDoesNotExist:
            self.stdout.write(self.style.ERROR(f'Документ с ID {document_id} не найден'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Ошибка: {str(e)}'))