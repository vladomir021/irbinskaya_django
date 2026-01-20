# test_embeddings.py
import os
import sys
import django
import numpy as np

sys.path.append('.')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings.development')
django.setup()

print("=== АНАЛИЗ ЭМБЕДДИНГОВ В ИНДЕКСЕ ===")

from apps.ai_assistant.services.vector_search import VectorSearchService

service = VectorSearchService()
service.load_index()

if service.index and service.index.ntotal > 0:
    print(f"1. Векторов в индексе: {service.index.ntotal}")
    print(f"2. Размерность: {service.dimension}")
    
    # Получим первый вектор
    first_vector = service.index.reconstruct_n(0, 1)[0]
    print(f"\n3. Первый вектор:")
    print(f"   Форма: {first_vector.shape}")
    print(f"   Минимальное значение: {np.min(first_vector):.6f}")
    print(f"   Максимальное значение: {np.max(first_vector):.6f}")
    print(f"   Среднее значение: {np.mean(first_vector):.6f}")
    print(f"   Норма: {np.linalg.norm(first_vector):.6f}")
    
    # Проверим, не нулевой ли вектор
    if np.allclose(first_vector, 0):
        print("   ⚠️  ВЕКТОР НУЛЕВОЙ!")
    elif np.std(first_vector) < 0.01:
        print("   ⚠️  Вектор почти константный (возможно случайный)")
    else:
        print("   ✓ Вектор выглядит нормально")
    
    # Проверим несколько векторов
    print(f"\n4. Проверка всех векторов:")
    all_vectors = service.index.reconstruct_n(0, service.index.ntotal)
    
    for i in range(min(3, service.index.ntotal)):
        vec = all_vectors[i]
        print(f"   Вектор {i}: мин={np.min(vec):.4f}, макс={np.max(vec):.4f}, "
              f"среднее={np.mean(vec):.4f}, норма={np.linalg.norm(vec):.4f}")
else:
    print("Индекс пуст!")