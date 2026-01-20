# Создай файл rebuild_index.py
import os
import sys
import django

sys.path.append('.')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings.development')
django.setup()

print("=== ПЕРЕСТРОЙКА ИНДЕКСА С ЛОКАЛЬНОЙ МОДЕЛЬЮ ===")

from apps.ai_assistant.services.vector_search import VectorSearchService
from apps.documents.models import Document, DocumentChunk

# 1. Удалим старый индекс
index_path = "E:/irbinskaya_db/vector_index/main_index.faiss"
meta_path = "E:/irbinskaya_db/vector_index/main_index_meta.pkl"

for path in [index_path, meta_path]:
    if os.path.exists(path):
        os.remove(path)
        print(f"Удален: {path}")

# 2. Создаем новый сервис
service = VectorSearchService()
print(f"Размерность эмбеддингов: {service.dimension}")

# 3. Переиндексируем все проиндексированные документы
docs = Document.objects.filter(is_indexed=True)
print(f"Документов для переиндексации: {docs.count()}")

for doc in docs:
    print(f"\nИндексация документа: {doc.title}")
    chunks = DocumentChunk.objects.filter(document_id=doc.id)
    print(f"  Чанков: {chunks.count()}")
    
    if chunks.exists():
        service.add_document_chunks(doc, list(chunks))
        print(f"  Добавлено в индекс")

print(f"\nВсего векторов в индексе: {service.index.ntotal}")
service.save_index()
print("Индекс перестроен!")