# apps/documents/management/commands/fix_pdf_files.py
from django.core.management.base import BaseCommand
from apps.documents.models import Document
from apps.documents.services.pdf_processor import PDFProcessor
import os

class Command(BaseCommand):
    help = 'Исправление некорректно сохраненных PDF файлов'
    
    def handle(self, *args, **options):
        pdf_processor = PDFProcessor()
        
        # Получаем все PDF документы
        pdf_docs = Document.objects.filter(file_type='pdf')
        
        self.stdout.write(f'Найдено {pdf_docs.count()} PDF документов')
        
        for doc in pdf_docs:
            actual_path = doc.get_actual_path()
            
            if actual_path and os.path.exists(actual_path):
                try:
                    self.stdout.write(f'Обработка документа: {doc.title}')
                    
                    # Извлекаем текст заново
                    result = pdf_processor.extract_text_from_pdf(actual_path)
                    
                    if result['success']:
                        # Сохраняем текст
                        doc.content = result['text']
                        doc.save()
                        
                        self.stdout.write(f'  ✓ Успешно: {len(result["text"])} символов')
                    else:
                        self.stdout.write(f'  ✗ Ошибка: {result.get("error")}')
                        
                except Exception as e:
                    self.stdout.write(f'  ✗ Исключение: {str(e)}')