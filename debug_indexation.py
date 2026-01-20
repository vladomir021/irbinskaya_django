import os
import sys
import django

sys.path.append('.')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings.development')
django.setup()

print("=== ДЕБАГ АВТОМАТИЧЕСКОЙ ИНДЕКСАЦИИ ===")

from apps.documents.models import Document
from apps.ai_assistant.services.vector_search import VectorSearchService

# 1. Проверим индекс
service = VectorSearchService()
service.load_index()
print(f"1. Векторов в индексе: {service.index.ntotal}")

# 2. Все проиндексированные документы
indexed_docs = Document.objects.filter(is_indexed=True)
print(f"\n2. Проиндексированных документов в БД: {indexed_docs.count()}")

for doc in indexed_docs:
    print(f"   - {doc.title} (ID: {doc.id}, чанков: {doc.chunks_count})")
    
    # Проверим, есть ли в индексе
    chunks_in_index = 0
    for meta in service.metadata:
        if meta.get('document_id') == doc.id:
            chunks_in_index += 1
    
    print(f"     Чанков в индексе: {chunks_in_index}")
    
    if doc.chunks_count > 0 and chunks_in_index == 0:
        print(f"     ⚠️  ПРОБЛЕМА: чанки есть в БД, но нет в индексе!")

# 3. Найти функцию индексации
print("\n3. Поиск функции индексации...")
import inspect
import apps.documents.views as views_module

for name, obj in inspect.getmembers(views_module):
    if callable(obj) and 'index' in name.lower():
        print(f"   Найдена функция: {name}")
        try:
            source = inspect.getsource(obj)
            if 'add_document_chunks' in source or 'vector_search' in source:
                print(f"   ✓ Содержит вызов vector_search!")
            else:
                print(f"   ✗ Не содержит вызов vector_search")
        except:
            print(f"   Не могу получить исходный код")
            