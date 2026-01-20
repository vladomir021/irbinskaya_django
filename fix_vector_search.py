import os
import sys
import django

sys.path.append('.')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings.development')
django.setup()

print("=== ИСПРАВЛЕНИЕ VECTOR SEARCH ===")

# 1. Прочитаем файл
with open('apps/ai_assistant/services/vector_search.py', 'r', encoding='utf-8') as f:
    content = f.read()

# 2. Найдем и исправим ключевые места
changes = []

# Изменить initialize_index по умолчанию
old_init = "def initialize_index(self, index_type: str = 'FlatL2'):"
new_init = "def initialize_index(self, index_type: str = 'IndexFlatIP'):"
if old_init in content:
    content = content.replace(old_init, new_init)
    changes.append("По умолчанию IndexFlatIP вместо FlatL2")

# Изменить в методе initialize_index
old_flat_l2 = "if index_type == 'FlatL2':\n        self.index = faiss.IndexFlatL2(self.dimension)"
new_flat_ip = "if index_type == 'IndexFlatIP':\n        self.index = faiss.IndexFlatIP(self.dimension)\n    elif index_type == 'FlatL2':\n        self.index = faiss.IndexFlatL2(self.dimension)"
if old_flat_l2 in content:
    content = content.replace(old_flat_l2, new_flat_ip)
    changes.append("Добавлен IndexFlatIP")

# Найти метод add_document_chunks и добавить нормализацию
add_method = "def add_document_chunks(self, document: Document, chunks: List[DocumentChunk]):"
if add_method in content:
    # Найдем где добавляются векторы
    lines = content.split('\n')
    for i, line in enumerate(lines):
        if 'embeddings_array = np.array(embeddings, dtype=np.float32)' in line:
            # Добавим нормализацию после этой строки
            indent = len(line) - len(line.lstrip())
            spaces = ' ' * indent
            lines.insert(i + 1, f'{spaces}# Нормализуем векторы для косинусного сходства')
            lines.insert(i + 2, f'{spaces}import faiss')
            lines.insert(i + 3, f'{spaces}faiss.normalize_L2(embeddings_array)')
            changes.append("Добавлена нормализация векторов")
            break
    
    content = '\n'.join(lines)

# Найти метод search и исправить порог
search_method = "def search(\n        self, \n        query: str, \n        k: int = 5, \n        threshold: float = 0.5,"
if search_method in content:
    content = content.replace("threshold: float = 0.5,", "threshold: float = 0.3,")
    changes.append("Порог уменьшен до 0.3")
    
    # Добавить нормализацию вектора запроса
    lines = content.split('\n')
    for i, line in enumerate(lines):
        if 'query_vector = np.array([query_embedding], dtype=np.float32)' in line:
            indent = len(line) - len(line.lstrip())
            spaces = ' ' * indent
            lines.insert(i + 1, f'{spaces}# Нормализуем вектор запроса')
            lines.insert(i + 2, f'{spaces}faiss.normalize_L2(query_vector)')
            changes.append("Добавлена нормализация вектора запроса")
            break
    
    content = '\n'.join(lines)

# 3. Сохраним изменения
with open('apps/ai_assistant/services/vector_search.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("Исправления применены:")
for change in changes:
    print(f"  ✓ {change}")

# 4. Перестроим индекс
print("\nПерестраиваем индекс...")
from apps.ai_assistant.services.vector_search import VectorSearchService
from apps.documents.models import Document, DocumentChunk
import glob

# Удалим старый индекс
for f in glob.glob("E:/irbinskaya_db/vector_index/*"):
    os.remove(f)
    print(f"Удален: {f}")

# Создаем новый
service = VectorSearchService()
doc = Document.objects.get(id=2)
chunks = DocumentChunk.objects.filter(document_id=2)

if chunks.exists():
    service.add_document_chunks(doc, list(chunks))
    service.save_index()
    print(f"Индекс перестроен. Векторов: {service.index.ntotal}")

# 5. Тестируем
print("\nТестируем поиск...")
service.load_index()
results = service.search("СОГЛАСОВАНО", k=3, threshold=0.1)
print(f"Найдено результатов: {len(results)}")
for r in results:
    print(f"  Сходство: {r.get('similarity', 0):.3f}")