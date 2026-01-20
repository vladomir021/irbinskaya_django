import os
import sys
import django

sys.path.append('.')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings.development')
django.setup()

print("=== АНАЛИЗ КОНКРЕТНОГО ЗАПРОСА ===")

from apps.ai_assistant.services.ai_assistant import AIAssistant
from apps.ai_assistant.services.vector_search import VectorSearchService

# 1. Создаем сервисы
assistant = AIAssistant()
vector_service = VectorSearchService()

# 2. Твой запрос
query = "Тбп №21 О выводе Рз"
print(f"Запрос: '{query}'")

# 3. Классифицируем запрос
query_type = assistant._classify_query(query)
print(f"Тип запроса: {query_type['query_type']}")
print(f"Использовать RAG: {query_type['use_rag']}")

# 4. Получаем RAG контекст напрямую
context = assistant._get_rag_context(query, query_type)
print(f"\nRAG контекст получен: {'Да' if context else 'Нет'}")
print(f"Фрагментов в контексте: {len(context.get('chunks', []))}")

if context and context.get('chunks'):
    print("\nНайденные фрагменты:")
    for i, chunk in enumerate(context['chunks']):
        print(f"\n{i+1}. Сходство: {chunk.get('similarity', 0):.3f}")
        print(f"   Документ: {chunk.get('document_title')}")
        print(f"   Текст: {chunk.get('text', '')[:100]}...")
        
        # Проверим содержит ли текст ключевые слова
        keywords = ['Тбп', '№21', 'вывод', 'Рз']
        found = [kw for kw in keywords if kw.lower() in chunk.get('text', '').lower()]
        print(f"   Найдены ключевые слова: {found if found else 'Нет'}")
else:
    print("\nКонтекст пуст или не содержит фрагментов")
    
    # 5. Проверим поиск с низким порогом
    print("\nПоиск с очень низким порогом (0.01):")
    vector_service.load_index()
    results = vector_service.search(query, k=5, threshold=0.01)
    print(f"Найдено результатов: {len(results)}")
    
    if results:
        for i, r in enumerate(results):
            print(f"\n{i+1}. Сходство: {r.get('similarity', 0):.3f}")
            print(f"   Документ: {r.get('document_title')}")
            print(f"   Текст: {r.get('text', '')[:100]}...")
    else:
        print("Ничего не найдено даже с очень низким порогом!")