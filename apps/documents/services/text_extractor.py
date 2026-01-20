import os
import PyPDF2
import pdfplumber
import docx
import chardet
from typing import Optional, Tuple
from PIL import Image
import pytesseract
import io


class TextExtractor:
    """Сервис для извлечения текста из различных форматов файлов"""
    
    @staticmethod
    def extract(document) -> Tuple[str, dict]:
        """
        Извлечь текст из документа
        
        Returns:
            tuple: (текст документа, метаданные)
        """
        from apps.core.services.file_storage import FileStorageService
        
        actual_path = document.get_actual_path()
        if not actual_path or not os.path.exists(actual_path):
            raise FileNotFoundError(f"Файл не найден: {actual_path}")
        
        # Определяем тип файла и вызываем соответствующий метод
        file_ext = os.path.splitext(actual_path)[1].lower()
        metadata = {
            'file_path': actual_path,
            'file_size': os.path.getsize(actual_path),
            'file_type': file_ext,
            'pages_count': 0
        }
        
        try:
            if file_ext == '.pdf':
                text, pdf_metadata = TextExtractor._extract_from_pdf(actual_path)
                metadata.update(pdf_metadata)
            elif file_ext in ['.doc', '.docx']:
                text, doc_metadata = TextExtractor._extract_from_docx(actual_path)
                metadata.update(doc_metadata)
            elif file_ext in ['.txt', '.md', '.rtf', '.log']:
                text, txt_metadata = TextExtractor._extract_from_text(actual_path)
                metadata.update(txt_metadata)
            elif file_ext in ['.jpg', '.jpeg', '.png', '.tiff', '.bmp']:
                text, img_metadata = TextExtractor._extract_from_image(actual_path)
                metadata.update(img_metadata)
            else:
                # Пытаемся извлечь как текстовый файл
                text, txt_metadata = TextExtractor._extract_from_text(actual_path)
                metadata.update(txt_metadata)
                metadata['warning'] = f'Неизвестный формат файла: {file_ext}'
            
            return text, metadata
            
        except Exception as e:
            raise Exception(f"Ошибка извлечения текста из {actual_path}: {str(e)}")
    
    @staticmethod
    def _extract_from_pdf(file_path: str) -> Tuple[str, dict]:
        """Извлечь текст из PDF файла"""
        text = ""
        metadata = {'pages_count': 0}
        
        try:
            # Сначала пробуем pdfplumber для лучшего извлечения текста
            with pdfplumber.open(file_path) as pdf:
                metadata['pages_count'] = len(pdf.pages)
                
                for page_num, page in enumerate(pdf.pages, 1):
                    page_text = page.extract_text()
                    if page_text:
                        text += f"\n--- Страница {page_num} ---\n{page_text}\n"
                    
                    # Пытаемся извлечь таблицы
                    tables = page.extract_tables()
                    if tables:
                        for table_num, table in enumerate(tables):
                            if table:
                                text += f"\n--- Таблица {table_num + 1} на странице {page_num} ---\n"
                                for row in table:
                                    text += " | ".join([str(cell) if cell else "" for cell in row]) + "\n"
                
                # Получаем метаданные
                if hasattr(pdf, 'metadata') and pdf.metadata:
                    metadata.update({
                        'title': pdf.metadata.get('Title'),
                        'author': pdf.metadata.get('Author'),
                        'subject': pdf.metadata.get('Subject'),
                        'creator': pdf.metadata.get('Creator'),
                        'producer': pdf.metadata.get('Producer'),
                        'creation_date': pdf.metadata.get('CreationDate'),
                        'modification_date': pdf.metadata.get('ModDate'),
                    })
        
        except Exception as e:
            # Если pdfplumber не сработал, пробуем PyPDF2
            try:
                with open(file_path, 'rb') as file:
                    pdf_reader = PyPDF2.PdfReader(file)
                    metadata['pages_count'] = len(pdf_reader.pages)
                    
                    for page_num in range(len(pdf_reader.pages)):
                        page = pdf_reader.pages[page_num]
                        page_text = page.extract_text()
                        if page_text:
                            text += f"\n--- Страница {page_num + 1} ---\n{page_text}\n"
                    
                    # Метаданные из PyPDF2
                    if pdf_reader.metadata:
                        metadata.update({
                            'title': pdf_reader.metadata.get('/Title'),
                            'author': pdf_reader.metadata.get('/Author'),
                            'subject': pdf_reader.metadata.get('/Subject'),
                            'creator': pdf_reader.metadata.get('/Creator'),
                            'producer': pdf_reader.metadata.get('/Producer'),
                            'creation_date': pdf_reader.metadata.get('/CreationDate'),
                        })
            except Exception as e2:
                raise Exception(f"Не удалось извлечь текст из PDF: {str(e2)}")
        
        return text.strip(), metadata
    
    @staticmethod
    def _extract_from_docx(file_path: str) -> Tuple[str, dict]:
        """Извлечь текст из DOCX файла"""
        try:
            doc = docx.Document(file_path)
            text = ""
            
            # Извлекаем текст из параграфов
            for para in doc.paragraphs:
                if para.text.strip():
                    text += para.text + "\n"
            
            # Извлекаем текст из таблиц
            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join([cell.text for cell in row.cells])
                    if row_text.strip():
                        text += row_text + "\n"
            
            metadata = {
                'core_properties': {
                    'title': doc.core_properties.title,
                    'author': doc.core_properties.author,
                    'subject': doc.core_properties.subject,
                    'keywords': doc.core_properties.keywords,
                    'created': doc.core_properties.created,
                    'modified': doc.core_properties.modified,
                }
            }
            
            return text.strip(), metadata
            
        except Exception as e:
            raise Exception(f"Ошибка извлечения текста из DOCX: {str(e)}")
    
    @staticmethod
    def _extract_from_text(file_path: str) -> Tuple[str, dict]:
        """Извлечь текст из текстового файла"""
        try:
            # Определяем кодировку
            with open(file_path, 'rb') as file:
                raw_data = file.read(10000)  # Читаем первые 10KB для определения кодировки
                result = chardet.detect(raw_data)
                encoding = result['encoding'] if result['encoding'] else 'utf-8'
            
            # Читаем файл с определенной кодировкой
            with open(file_path, 'r', encoding=encoding, errors='ignore') as file:
                text = file.read()
            
            metadata = {
                'encoding': encoding,
                'confidence': result.get('confidence', 0)
            }
            
            return text.strip(), metadata
            
        except Exception as e:
            raise Exception(f"Ошибка чтения текстового файла: {str(e)}")
    
    @staticmethod
    def _extract_from_image(file_path: str) -> Tuple[str, dict]:
        """Извлечь текст из изображения с помощью OCR"""
        try:
            # Проверяем, установлен ли Tesseract
            try:
                pytesseract.get_tesseract_version()
            except:
                return "", {'warning': 'Tesseract OCR не установлен'}
            
            # Открываем изображение
            with Image.open(file_path) as img:
                # Конвертируем в RGB если нужно
                if img.mode != 'RGB':
                    img = img.convert('RGB')
                
                # Применяем OCR
                text = pytesseract.image_to_string(img, lang='rus+eng')
                
                metadata = {
                    'image_size': img.size,
                    'image_mode': img.mode,
                    'image_format': img.format,
                    'ocr_used': True
                }
                
                return text.strip(), metadata
                
        except Exception as e:
            raise Exception(f"Ошибка OCR обработки изображения: {str(e)}")
    
    @staticmethod
    def estimate_token_count(text: str) -> int:
        """Оценка количества токенов в тексте"""
        # Простая эвристика: 1 токен ≈ 4 символа для русского текста
        # Более точную оценку нужно делать с помощью токенизатора
        return len(text) // 4