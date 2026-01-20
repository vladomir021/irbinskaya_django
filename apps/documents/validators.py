import os
from django.core.exceptions import ValidationError
from django.conf import settings
import magic

def validate_file_extension(value):
    """Проверка расширения файла"""
    ext = os.path.splitext(value.name)[1].lower()
    
    allowed_extensions = getattr(settings, 'ALLOWED_DOCUMENT_EXTENSIONS', [])
    
    if not allowed_extensions:
        # Если настройки не заданы, разрешаем все для разработки
        return
    
    if ext not in allowed_extensions:
        raise ValidationError(
            f'Расширение {ext} не разрешено. '
            f'Разрешены: {", ".join(allowed_extensions)}'
        )

def validate_file_size(value):
    """Проверка размера файла"""
    max_size = getattr(settings, 'MAX_DOCUMENT_SIZE', 50 * 1024 * 1024)
    
    if value.size > max_size:
        size_mb = max_size // (1024 * 1024)
        raise ValidationError(
            f'Файл слишком большой ({value.size // (1024*1024)} MB). '
            f'Максимальный размер: {size_mb} MB'
        )

def validate_file_type(value):
    """Проверка MIME типа файла"""
    allowed_mime_types = getattr(settings, 'ALLOWED_DOCUMENT_MIME_TYPES', [])
    
    if not allowed_mime_types:
        return
    
    try:
        # Используем python-magic для определения реального MIME типа
        mime = magic.from_buffer(value.read(2048), mime=True)
        value.seek(0)  # Возвращаем указатель файла
        
        if mime not in allowed_mime_types:
            # Проверяем расширение как fallback
            ext = os.path.splitext(value.name)[1].lower()
            if ext in ['.docx', '.xlsx', '.pptx']:
                # Office 2007+ файлы имеют разные MIME типы
                office_mime_map = {
                    '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                    '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                    '.pptx': 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
                }
                if ext in office_mime_map and office_mime_map[ext] in allowed_mime_types:
                    return
            
            raise ValidationError(
                f'Тип файла {mime} не разрешен. '
                f'Пожалуйста, загрузите файл допустимого формата.'
            )
    except ImportError:
        # Если python-magic не установлен, пропускаем проверку
        pass