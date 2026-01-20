import os
import sys
import django

# Настройка Django
sys.path.append('.')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings.development')
django.setup()

from apps.documents.models import Document
from django.conf import settings

print("=== ПРОВЕРКА ИНДЕКСАЦИИ ===")

# 1. Проверим документы
docs = Document.objects.all()
print(f"1. Всего документов: {docs.count()}")

for doc in docs:
    print(f"\nДокумент: {doc.title}")
    print(f"  ID: {doc.id}")
    print(f"  Проиндексирован: {doc.is_indexed}")
    print(f"  Фрагментов: {doc.chunks_count}")
    print(f"  Дата индексации: {doc.index_date}")

# 2. Проверим индекс Faiss
print("\n=== ПРОВЕРКА FAISS ИНДЕКСА ===")
index_path = os.path.join(settings.VECTOR_STORAGE_DIR, 'main_index.faiss')
print(f"Путь к индексу: {index_path}")
print(f"Индекс существует: {os.path.exists(index_path)}")

if os.path.exists(index_path):
    size_mb = os.path.getsize(index_path) / (1024 * 1024)
    print(f"Размер индекса: {size_mb:.2f} MB")
else:
    print("Индекс не найден!")

    print("\n=== ПОИСК ВСЕХ FAISS ФАЙЛОВ ===")
import glob

# Ищем везде
search_paths = [
    settings.VECTOR_STORAGE_DIR,
    'storage',
    'storage/vector_index',
    '.',
    'media',
    'media/vector_index'
]

for path in search_paths:
    if os.path.exists(path):
        faiss_files = glob.glob(os.path.join(path, '*.faiss'))
        faiss_files += glob.glob(os.path.join(path, '*.index'))
        
        if faiss_files:
            print(f"\nНайдено в {path}:")
            for f in faiss_files:
                size = os.path.getsize(f) / 1024
                print(f"  {os.path.basename(f)} ({size:.1f} KB)")
print("\n=== ДЕТАЛЬНЫЙ ПОИСК ===")
import glob

# Список возможных имен файлов
possible_names = [
    'main_index.faiss',
    'faiss.index', 
    'index.faiss',
    '*.faiss',
    '*.index'
]

found = False
for name in possible_names:
    full_path = os.path.join(settings.VECTOR_STORAGE_DIR, name)
    
    # Для wildcards
    if '*' in name:
        files = glob.glob(full_path)
        for f in files:
            found = True
            size_kb = os.path.getsize(f) / 1024
            print(f"✓ Найден: {f} ({size_kb:.1f} KB)")
    else:
        if os.path.exists(full_path):
            found = True
            size_kb = os.path.getsize(full_path) / 1024
            print(f"✓ Найден: {full_path} ({size_kb:.1f} KB)")

if not found:
    print("✗ Файлы индекса не найдены!")
    
    # Покажем что есть в папке
    print(f"\nСодержимое {settings.VECTOR_STORAGE_DIR}:")
    try:
        files = os.listdir(settings.VECTOR_STORAGE_DIR)
        if files:
            for f in files:
                print(f"  {f}")
        else:
            print("  Папка пуста!")
    except Exception as e:
        print(f"  Ошибка: {e}")
print("\n=== ТЕСТ VectorSearchService ===")
from apps.ai_assistant.services.vector_search import VectorSearchService

try:
    service = VectorSearchService()
    print(f"1. Путь индекса: {service.index_path}")
    print(f"2. Папка существует: {os.path.exists(os.path.dirname(service.index_path))}")
    
    # Проверим загрузку
    loaded = service.load_index()
    print(f"3. Индекс загружен: {loaded}")
    
    if not loaded:
        print("4. Создаем новый индекс...")
        service.initialize_index('FlatL2')
        print("   Индекс инициализирован")
        
        # Проверим сохранение
        print("5. Пробуем сохранить...")
        service.save_index()
        print("   save_index() вызван")
        
        # Проверим создался ли файл
        if os.path.exists(service.index_path):
            print(f"✓ Файл создан: {service.index_path}")
            size_kb = os.path.getsize(service.index_path) / 1024
            print(f"  Размер: {size_kb:.1f} KB")
        else:
            print("✗ Файл не создался!")
            
except Exception as e:
    print(f"ОШИБКА: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
    print("\n=== ПРОВЕРКА ЧАНКОВ ДОКУМЕНТА ===")
from apps.documents.models import DocumentChunk

# Проверим чанки документа 2 (проиндексированного)
chunks = DocumentChunk.objects.filter(document_id=2)
print(f"Чанков у документа 2: {chunks.count()}")

if chunks.exists():
    for chunk in chunks[:3]:  # Первые 3
        print(f"\nЧанк {chunk.chunk_index}:")
        print(f"  Текст: {chunk.text[:100]}...")
        print(f"  Символов: {chunk.char_count}")
        print(f"  Токенов: {chunk.token_count}")
        print(f"  Embedding: {chunk.embedding is not None}")
else:
    print("Чанков нет! Значит индексация не создала чанки.")