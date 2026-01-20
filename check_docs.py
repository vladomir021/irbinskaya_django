import os
import sys
import django

sys.path.append('.')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings.development')
django.setup()

from apps.documents.models import Document

print('=== ДИАГНОСТИКА ДОКУМЕНТОВ ===')

# 1. Сколько документов
count = Document.objects.count()
print(f'Всего документов в базе: {count}')

if count > 0:
    # 2. Проверим первые 3 документа
    for i, doc in enumerate(Document.objects.all()[:3]):
        print(f'\n--- Документ {i+1} ---')
        print(f'ID: {doc.id}')
        print(f'Заголовок: {doc.title}')
        print(f'Тип: {doc.doc_type}')
        print(f'Файл в БД: {doc.file}')
        print(f'Внешний путь: {doc.external_path}')
        
        actual_path = doc.get_actual_path()
        print(f'Актуальный путь: {actual_path}')
        
        if actual_path:
            exists = os.path.exists(actual_path)
            print(f'Файл существует: {exists}')
            
            if exists:
                print(f'Размер: {os.path.getsize(actual_path)} байт')
            else:
                print('ФАЙЛ НЕ НАЙДЕН!')
        else:
            print('НЕТ ПУТИ К ФАЙЛУ!')
            
        print(f'Проиндексирован: {doc.is_indexed}')
        print(f'Требует переиндексации: {doc.needs_reindex}')
else:
    print('В базе нет документов!')