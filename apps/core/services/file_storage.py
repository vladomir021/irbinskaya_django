import os
import re
from django.core.exceptions import ValidationError
from pathlib import Path, PureWindowsPath, PurePosixPath
from django.conf import settings


class FileStorageService:
    """Универсальный сервис работы с файлами"""
    
    @staticmethod
    def get_file_path(document):
        """Получить актуальный путь к файлу"""
        if document.external_path and os.path.exists(document.external_path):
            return document.external_path
        elif document.file and hasattr(document.file, 'path'):
            return document.file.path
        return None
    
    @staticmethod
    def file_exists(document):
        """Проверить существование файла"""
        path = FileStorageService.get_file_path(document)
        return path and os.path.exists(path)
    
    @staticmethod
    def open_file(document):
        """Открыть файл для чтения"""
        path = FileStorageService.get_file_path(document)
        if path and os.path.exists(path):
            try:
                return open(path, 'rb')
            except (IOError, OSError) as e:
                raise Exception(f"Не удалось открыть файл {path}: {str(e)}")
        return None
    
    @staticmethod
    def get_file_size(path):
        """Получить размер файла в байтах"""
        if path and os.path.exists(path):
            return os.path.getsize(path)
        return 0
    
    @staticmethod
    def get_file_type(path):
        """Определить тип файла по расширению"""
        if path:
            ext = os.path.splitext(path)[1].lower()
            return ext[1:] if ext.startswith('.') else ext
        return ''
    
    @staticmethod
    def normalize_path(path):
        """Нормализация пути для текущей ОС"""
        if not path:
            return None
        
        # Если путь уже существует, возвращаем как есть
        if os.path.exists(path):
            return os.path.abspath(path)
        
        # Пытаемся нормализовать для текущей ОС
        try:
            # Для Windows путей
            if '\\' in path or (len(path) > 1 and path[1] == ':'):
                # Это Windows путь
                if os.name == 'nt':  # Мы на Windows
                    return os.path.abspath(path)
                else:  # Мы на Unix, но путь Windows
                    # Конвертируем Windows путь в Unix
                    path_obj = PureWindowsPath(path)
                    # Пытаемся найти соответствующий mount point
                    return str(path_obj)
            else:
                # Это Unix путь
                return os.path.abspath(path)
        except Exception:
            return path


class PathValidator:
    """Валидатор путей к файлам"""
    
    ALLOWED_DRIVES = getattr(settings, 'ALLOWED_EXTERNAL_DRIVES', ['E', 'F', 'G', 'H'])
    FORBIDDEN_PATTERNS = ['..', '//', '\\\\', '~', '$', '&', '|', ';', '`']
    ALLOWED_EXTENSIONS = ['.pdf', '.doc', '.docx', '.xls', '.xlsx', '.txt', 
                          '.rtf', '.odt', '.ods', '.png', '.jpg', '.jpeg', '.tiff']
    
    @staticmethod
    def validate_external_path(path: str):
        """Проверить путь к внешнему файлу"""
        if not path:
            return True
        
        # 1. Проверка формата для Windows путей
        if re.match(r'^[A-Za-z]:\\', path):
            # Это Windows путь
            drive = path[:2].upper()
            
            # 2. Проверка допустимого диска
            if drive[:-1] not in PathValidator.ALLOWED_DRIVES:
                raise ValidationError(f'Диск {drive} не разрешен. Разрешены: {", ".join(PathValidator.ALLOWED_DRIVES)}')
        
        # 3. Проверка на опасные символы
        for pattern in PathValidator.FORBIDDEN_PATTERNS:
            if pattern in path:
                raise ValidationError('Путь содержит запрещенные символы')
        
        # 4. Проверка расширения файла
        ext = os.path.splitext(path)[1].lower()
        if ext and ext not in PathValidator.ALLOWED_EXTENSIONS:
            raise ValidationError(f'Расширение {ext} не разрешено')
        
        # 5. Проверка длины пути
        if len(path) > 500:
            raise ValidationError('Путь слишком длинный (максимум 500 символов)')
        
        # 6. Проверка существования (опционально, можно отключить)
        # if not os.path.exists(path):
        #     raise ValidationError('Файл не существует по указанному пути')
        
        return True
    
    @staticmethod
    def get_safe_filename(filename):
        """Получить безопасное имя файла"""
        # Удаляем опасные символы
        filename = re.sub(r'[<>:"/\\|?*]', '', filename)
        # Ограничиваем длину
        if len(filename) > 255:
            name, ext = os.path.splitext(filename)
            filename = name[:255 - len(ext)] + ext
        return filename