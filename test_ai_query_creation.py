import os
import sys
import django

sys.path.append('.')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings.development')
django.setup()

print("=== ТЕСТ СОЗДАНИЯ AIQuery ===")

from apps.ai_assistant.models import AIQuery
from django.contrib.auth.models import User

# Получим любого пользователя
user = User.objects.first()
if not user:
    print("Создаем тестового пользователя...")
    user = User.objects.create_user('test_user', 'test@example.com', 'testpass')

print(f"Используем пользователя: {user.username}")

# Тест 1: Создание с rag_context как словарь
print("\n1. Тест с rag_context как словарь:")
try:
    query1 = AIQuery.objects.create(
        user=user,
        query_text="Тестовый вопрос 1",
        rag_context={"documents": [1, 2], "chunks": ["текст1", "текст2"]},
        ai_response="Тестовый ответ",
        tokens_used=100
    )
    print("✓ Успешно создан с rag_context как словарь")
    query1.delete()
except Exception as e:
    print(f"✗ Ошибка: {e}")

# Тест 2: Создание с rag_context как пустой словарь
print("\n2. Тест с rag_context как пустой словарь:")
try:
    query2 = AIQuery.objects.create(
        user=user,
        query_text="Тестовый вопрос 2",
        rag_context={},
        ai_response="Тестовый ответ",
        tokens_used=100
    )
    print("✓ Успешно создан с rag_context как {}")
    query2.delete()
except Exception as e:
    print(f"✗ Ошибка: {e}")

# Тест 3: Создание с rag_context=None (то что вызывает ошибку)
print("\n3. Тест с rag_context=None (должна быть ошибка):")
try:
    query3 = AIQuery.objects.create(
        user=user,
        query_text="Тестовый вопрос 3",
        rag_context=None,  # ← Проблема!
        ai_response="Тестовый ответ",
        tokens_used=100
    )
    print("✓ Создан с rag_context=None")
    query3.delete()
except Exception as e:
    print(f"✗ Ожидаемая ошибка: {e}")