# rebuild_with_embeddings.py
import os
import sys
import django

sys.path.append('.')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings.development')
django.setup()

print("=== ПЕРЕИНДЕКСАЦИЯ С ЭМБЕДДИНГАМИ ===")

from apps.documents.models import Document, DocumentChunk
from apps.ai_assistant.services.vector_search import VectorSearchService
from apps.ai_assistant.services.embedding_service import EmbeddingService

# 1. Удалим старый индекс
import glob
for f in glob.glob("E:/irbinskaya_db/vector_index/*"):
    os.remove(f)
    print(f"Удален: {f}")

# 2. Создаем новые сервисы
embedding_service = EmbeddingService()
vector_service = VectorSearchService()

print(f"Размерность эмбеддингов: {embedding_service.get_embedding_dimension()}")

# 3. Берем проиндексированный документ
doc = Document.objects.get(id=2, is_indexed=True)
print(f"\nДокумент: {doc.title}")

# 4. Получаем чанки
chunks = DocumentChunk.objects.filter(document_id=doc.id)
print(f"Чанков: {chunks.count()}")

if chunks.exists():
    print("\nСоздаем эмбеддинги для чанков...")
    
    # Создаем эмбеддинги
    texts = [chunk.text for chunk in chunks]
    
    try:
        embeddings = embedding_service.create_embeddings_batch(texts)
        print(f"Эмбеддингов создано: {len(embeddings)}")
        
        # Проверяем эмбеддинги
        if embeddings and len(embeddings[0]) > 0:
            print(f"Размерность эмбеддингов: {len(embeddings[0])}")
            print(f"Пример эмбеддинга: {embeddings[0][:5]}...")
        else:
            print("⚠️  Эмбеддинги не созданы или пустые!")
            
    except Exception as e:
        print(f"Ошибка создания эмбеддингов: {e}")
        import traceback
        traceback.print_exc()
        
    # 5. Добавляем в индекс
    print("\nДобавляем в индекс...")
    try:
        vector_service.add_document_chunks(doc, list(chunks))
        print(f"Векторов добавлено: {vector_service.index.ntotal}")
        
        # Сохраняем
        vector_service.save_index()
        print("Индекс сохранен")
        
    except Exception as e:
        print(f"Ошибка добавления в индекс: {e}")
else:
    print("Нет чанков для индексации!")