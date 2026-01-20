# apps/documents/services/document_processor.py
import os
import logging
from django.conf import settings
from .pdf_processor import PDFProcessor

logger = logging.getLogger(__name__)

class DocumentProcessor:
    """Процессор для обработки документов"""
    
    def __init__(self):
        self.pdf_processor = PDFProcessor()
        self.supported_extensions = {
            '.pdf': self.process_pdf,
            '.txt': self.process_text,
            '.doc': self.process_doc,
            '.docx': self.process_docx,
            '.xls': self.process_excel,
            '.xlsx': self.process_excel,
            '.rtf': self.process_rtf,
        }
    
    def process_document(self, document):
        """Основной метод обработки документа"""
        try:
            actual_path = document.get_actual_path()
            
            if not actual_path or not os.path.exists(actual_path):
                return {
                    'success': False,
                    'error': f'Файл не найден: {actual_path}'
                }
            
            # Определяем расширение файла
            file_ext = os.path.splitext(actual_path)[1].lower()
            
            if file_ext in self.supported_extensions:
                # Вызываем соответствующий обработчик
                result = self.supported_extensions[file_ext](actual_path)
                
                if result['success']:
                    # Сохраняем текст в документ
                    document.content = result['text']
                    document.chunks_count = 0  # Будет установлено при индексации
                    document.save()
                    
                    return {
                        'success': True,
                        'text_length': len(result['text']),
                        'pages_count': result.get('pages_count', 0),
                        'message': 'Документ успешно обработан'
                    }
                else:
                    return result
            else:
                return {
                    'success': False,
                    'error': f'Неподдерживаемый формат файла: {file_ext}'
                }
                
        except Exception as e:
            logger.error(f"Ошибка обработки документа {document.id}: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def process_pdf(self, file_path):
        """Обработка PDF файлов"""
        return self.pdf_processor.extract_text_from_pdf(file_path)
    
    def process_text(self, file_path):
        """Обработка текстовых файлов"""
        try:
            # Сначала пробуем UTF-8
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    text = f.read()
            except UnicodeDecodeError:
                # Пробуем другие кодировки
                with open(file_path, 'rb') as f:
                    raw_data = f.read()
                    
                # Определяем кодировку
                import chardet
                result = chardet.detect(raw_data)
                encoding = result.get('encoding', 'cp1251')
                
                text = raw_data.decode(encoding, errors='ignore')
            
            # Очистка текста
            text = self.pdf_processor.clean_text(text)
            
            return {
                'success': True,
                'text': text
            }
            
        except Exception as e:
            logger.error(f"Ошибка обработки текстового файла {file_path}: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def process_doc(self, file_path):
        """Обработка DOC файлов"""
        # TODO: Добавить обработку DOC файлов с помощью python-docx
        return {
            'success': False,
            'error': 'Обработка DOC файлов пока не реализована'
        }
    
    def process_docx(self, file_path):
        """Обработка DOCX файлов"""
        try:
            import docx
            doc = docx.Document(file_path)
            text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
            
            return {
                'success': True,
                'text': text
            }
        except Exception as e:
            logger.error(f"Ошибка обработки DOCX файла {file_path}: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def process_excel(self, file_path):
        """Обработка Excel файлов"""
        try:
            import pandas as pd
            
            # Читаем все листы
            excel_file = pd.ExcelFile(file_path)
            text_parts = []
            
            for sheet_name in excel_file.sheet_names:
                df = pd.read_excel(file_path, sheet_name=sheet_name)
                text_parts.append(f"=== Лист: {sheet_name} ===")
                
                # Конвертируем DataFrame в текст
                text_parts.append(df.to_string(index=False))
                text_parts.append("\n")
            
            text = "\n".join(text_parts)
            
            return {
                'success': True,
                'text': text
            }
        except Exception as e:
            logger.error(f"Ошибка обработки Excel файла {file_path}: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def process_rtf(self, file_path):
        """Обработка RTF файлов"""
        try:
            import striprtf.striprtf
            with open(file_path, 'r', encoding='cp1251', errors='ignore') as f:
                rtf_text = f.read()
            
            text = striprtf.striprtf.rtf_to_text(rtf_text)
            
            return {
                'success': True,
                'text': text
            }
        except Exception as e:
            logger.error(f"Ошибка обработки RTF файла {file_path}: {e}")
            return self.process_text(file_path)  # Пробуем как обычный текст