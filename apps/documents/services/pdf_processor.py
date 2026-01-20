# apps/documents/services/pdf_processor.py
import os
import logging
from django.conf import settings
import PyPDF2
import chardet
import hashlib

logger = logging.getLogger(__name__)

class PDFProcessor:
    """Процессор для работы с PDF файлами"""
    
    def __init__(self):
        self.supported_encodings = ['utf-8', 'cp1251', 'koi8-r', 'iso-8859-5']
    
    def extract_text_from_pdf(self, file_path):
        """
        Извлечение текста из PDF файла
        
        Args:
            file_path: Путь к PDF файлу
            
        Returns:
            dict: {
                'success': bool,
                'text': str,
                'pages_count': int,
                'error': str или None
            }
        """
        try:
            # Проверяем существование файла
            if not os.path.exists(file_path):
                error_msg = f"Файл не найден: {file_path}"
                logger.error(error_msg)
                return {
                    'success': False,
                    'text': "",
                    'pages_count': 0,
                    'error': error_msg
                }
            
            # Проверяем размер файла
            file_size = os.path.getsize(file_path)
            if file_size == 0:
                error_msg = f"Файл пустой: {file_path}"
                logger.error(error_msg)
                return {
                    'success': False,
                    'text': "",
                    'pages_count': 0,
                    'error': error_msg
                }
            
            text = ""
            
            with open(file_path, 'rb') as file:
                # Создаем объект PDF reader
                try:
                    pdf_reader = PyPDF2.PdfReader(file)
                except Exception as e:
                    error_msg = f"Не удалось прочитать PDF файл: {str(e)}"
                    logger.error(error_msg)
                    return {
                        'success': False,
                        'text': "",
                        'pages_count': 0,
                        'error': error_msg
                    }
                
                # Проверяем, не зашифрован ли PDF
                if pdf_reader.is_encrypted:
                    logger.warning(f"PDF файл зашифрован: {file_path}")
                    # Пытаемся декодировать с пустым паролем
                    try:
                        pdf_reader.decrypt('')
                    except:
                        error_msg = "PDF файл защищен паролем"
                        logger.error(error_msg)
                        return {
                            'success': False,
                            'text': "",
                            'pages_count': len(pdf_reader.pages),
                            'error': error_msg
                        }
                
                pages_count = len(pdf_reader.pages)
                successful_pages = 0
                
                # Извлекаем текст из всех страниц
                for page_num in range(pages_count):
                    try:
                        page = pdf_reader.pages[page_num]
                        page_text = page.extract_text()
                        
                        if page_text and page_text.strip():
                            # PyPDF2 уже возвращает строку в Unicode
                            text += page_text + "\n\n"
                            successful_pages += 1
                        else:
                            logger.debug(f"Страница {page_num + 1} не содержит текста или текст пустой")
                            
                    except Exception as page_error:
                        logger.warning(f"Ошибка чтения страницы {page_num + 1}: {page_error}")
                        continue
            
            # Очистка текста от мусора
            if text.strip():
                text = self.clean_text(text)
                logger.info(f"Успешно извлечен текст из {successful_pages}/{pages_count} страниц, {len(text)} символов")
            else:
                logger.warning(f"Не удалось извлечь текст из PDF файла: {file_path}")
            
            return {
                'success': bool(text.strip()),
                'text': text,
                'pages_count': pages_count,
                'error': None if text.strip() else "Текст не найден или пуст"
            }
            
        except PyPDF2.errors.PdfReadError as e:
            error_msg = f"Ошибка чтения PDF файла: {str(e)}"
            logger.error(error_msg)
            return {
                'success': False,
                'text': "",
                'pages_count': 0,
                'error': error_msg
            }
        except Exception as e:
            error_msg = f"Неожиданная ошибка при обработке PDF файла {file_path}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return {
                'success': False,
                'text': "",
                'pages_count': 0,
                'error': error_msg
            }
    
    def detect_encoding(self, data):
        """
        Определение кодировки бинарных данных
        
        Args:
            data: bytes или str
            
        Returns:
            str: название кодировки
        """
        try:
            if isinstance(data, str):
                # Если уже строка, возвращаем UTF-8
                return 'utf-8'
            
            if not data:
                return 'utf-8'
            
            # Определяем кодировку для bytes
            result = chardet.detect(data)
            encoding = result.get('encoding', 'utf-8')
            
            if not encoding:
                return 'utf-8'
            
            # Нормализация названия кодировки
            encoding = encoding.lower()
            if encoding == 'windows-1251':
                encoding = 'cp1251'
            
            # Проверяем что кодировка поддерживается
            if encoding not in self.supported_encodings:
                encoding = 'utf-8'
                
            return encoding
            
        except Exception as e:
            logger.warning(f"Ошибка определения кодировки: {e}")
            return 'utf-8'
    
    def clean_text(self, text):
        """
        Очистка текста от мусорных символов
        
        Args:
            text: строка для очистки
            
        Returns:
            str: очищенная строка
        """
        if not text:
            return ""
        
        import re
        
        try:
            # Удаляем управляющие символы
            text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]', '', text)
            
            # Заменяем множественные пробелы и переносы строк
            text = re.sub(r'\s+', ' ', text)
            text = re.sub(r'\n\s*\n', '\n\n', text)
            
            # Удаляем странные unicode символы, но сохраняем кириллицу и основные символы
            # Расширенный набор разрешенных символов
            text = re.sub(r'[^\w\s.,;:!?()\[\]{}\-—–«»„"\'№@#$%^&*+=<>/\\|`~а-яА-ЯёЁ©§±×÷℃°¼½¾←↑→↓↔↕↨∙∟≈≠≤≥⌂⌐⌠⌡─│┌┐└┘├┤┬┴┼═║╒╓╔╕╖╗╘╙╚╛╜╝╞╟╠╡╢╣╤╥╦╧╨╩╪╫╬█▄▌▐▀]', ' ', text)
            
            # Удаляем одиночные символы, которые могли остаться после фильтрации
            text = re.sub(r'\s[^\w\sа-яА-ЯёЁ]\s', ' ', text)
            
            return text.strip()
            
        except Exception as e:
            logger.warning(f"Ошибка очистки текста: {e}")
            return text.strip() if text else ""
    
    def get_pdf_metadata(self, file_path):
        """
        Получение метаданных PDF файла
        
        Args:
            file_path: путь к PDF файлу
            
        Returns:
            dict: метаданные или пустой словарь при ошибке
        """
        try:
            if not os.path.exists(file_path):
                logger.error(f"Файл не найден: {file_path}")
                return {}
            
            with open(file_path, 'rb') as file:
                try:
                    pdf_reader = PyPDF2.PdfReader(file)
                except Exception as e:
                    logger.error(f"Ошибка чтения PDF для метаданных {file_path}: {e}")
                    return {}
                
                metadata = {}
                if pdf_reader.metadata:
                    # Преобразуем метаданные в словарь с нормальными ключами
                    raw_metadata = pdf_reader.metadata
                    metadata = {
                        'title': raw_metadata.get('/Title', ''),
                        'author': raw_metadata.get('/Author', ''),
                        'subject': raw_metadata.get('/Subject', ''),
                        'keywords': raw_metadata.get('/Keywords', ''),
                        'creator': raw_metadata.get('/Creator', ''),
                        'producer': raw_metadata.get('/Producer', ''),
                        'creation_date': raw_metadata.get('/CreationDate', ''),
                        'modification_date': raw_metadata.get('/ModDate', ''),
                        'pages_count': len(pdf_reader.pages)
                    }
                
                return metadata
                
        except Exception as e:
            logger.error(f"Ошибка получения метаданных PDF {file_path}: {e}")
            return {}
    
    def calculate_file_hash(self, file_path):
        """
        Вычисление хеша файла для идентификации
        
        Args:
            file_path: путь к файлу
            
        Returns:
            str: хеш SHA256 файла или пустая строка при ошибке
        """
        try:
            if not os.path.exists(file_path):
                return ""
            
            sha256_hash = hashlib.sha256()
            with open(file_path, "rb") as f:
                # Читаем файл по частям для больших файлов
                for byte_block in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(byte_block)
            
            return sha256_hash.hexdigest()
            
        except Exception as e:
            logger.error(f"Ошибка вычисления хеша файла {file_path}: {e}")
            return ""
    
    def validate_pdf(self, file_path):
        """
        Проверка валидности PDF файла
        
        Args:
            file_path: путь к файлу
            
        Returns:
            dict: результат проверки
        """
        try:
            if not os.path.exists(file_path):
                return {'valid': False, 'error': 'Файл не найден'}
            
            with open(file_path, 'rb') as file:
                # Проверяем сигнатуру PDF (первые 5 байт)
                header = file.read(5)
                if header != b'%PDF-':
                    return {'valid': False, 'error': 'Неверная сигнатура PDF файла'}
                
                # Пытаемся создать PdfReader
                file.seek(0)
                pdf_reader = PyPDF2.PdfReader(file)
                
                info = {
                    'valid': True,
                    'pages': len(pdf_reader.pages),
                    'encrypted': pdf_reader.is_encrypted,
                    'has_metadata': bool(pdf_reader.metadata)
                }
                
                return info
                
        except PyPDF2.errors.PdfReadError as e:
            return {'valid': False, 'error': f'Ошибка чтения PDF: {str(e)}'}
        except Exception as e:
            return {'valid': False, 'error': f'Ошибка проверки PDF: {str(e)}'}