import json
import hashlib
from datetime import datetime
from typing import Any, Dict, List


def calculate_file_hash(file_path: str, algorithm: str = 'md5') -> str:
    """Рассчитать хеш файла"""
    hash_func = hashlib.new(algorithm)
    
    try:
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b''):
                hash_func.update(chunk)
        return hash_func.hexdigest()
    except Exception as e:
        raise Exception(f"Не удалось рассчитать хеш файла {file_path}: {str(e)}")


def format_file_size(size_bytes: int) -> str:
    """Форматирование размера файла в читаемый вид"""
    if size_bytes == 0:
        return "0 Б"
    
    size_names = ("Б", "КБ", "МБ", "ГБ", "ТБ")
    i = 0
    size = float(size_bytes)
    
    while size >= 1024 and i < len(size_names) - 1:
        size /= 1024
        i += 1
    
    return f"{size:.2f} {size_names[i]}"


def safe_json_dumps(data: Any) -> str:
    """Безопасная сериализация JSON с обработкой datetime"""
    def json_serializer(obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        raise TypeError(f"Type {type(obj)} not serializable")
    
    return json.dumps(data, default=json_serializer, ensure_ascii=False)


def get_file_extension(filename: str) -> str:
    """Получить расширение файла"""
    return filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''


def is_text_file(file_path: str) -> bool:
    """Проверить, является ли файл текстовым"""
    text_extensions = ['.txt', '.md', '.rst', '.py', '.js', '.html', '.css', 
                      '.xml', '.json', '.csv', '.log']
    ext = get_file_extension(file_path)
    return ext in text_extensions


def chunk_list(lst: List, chunk_size: int) -> List[List]:
    """Разбить список на части указанного размера"""
    return [lst[i:i + chunk_size] for i in range(0, len(lst), chunk_size)]