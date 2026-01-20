# test_search_after_rebuild.py
import os
import sys
import django

sys.path.append('.')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings.development')
django.setup()

print("=== ТЕСТ ПОИСКА ПОСЛЕ ПЕРЕИНДЕКСАЦИИ ===")

from apps.ai_assistant.services.vector_search import VectorSearchService

service = VectorSearchService()
service.load_index()

print(f"Векторов в индексе: {service.index.ntotal if service.index else 0}")

# Ключевые слова из документа
test_queries = [
    "СОГЛАСОВАНО",
    "УТВЕРЖДАЮ",
    "техническое задание",
    "программа переключений",
    "Красноярское РДУ"
]

print("\nПоиск по ключевым словам из документа:")
for query in test_queries:
    results = service.search(query, k=2, threshold=0.1)
    print(f"\n'{query}':")
    print(f"  Найдено: {len(results)}")
    
    for i, r in enumerate(results):
        print(f"  {i+1}. Сходство: {r.get('similarity', 0):.3f}")
        print(f"     Документ: {r.get('document_title', 'Нет названия')}")
        
        # Покажем, где найдено совпадение
        text = r.get('text', '')
        if query.lower() in text.lower():
            print(f"     ✓ Найдено прямое совпадение!")
        print(f"     Текст: {text[:80]}...")