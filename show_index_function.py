import os
import sys

# Читаем views.py
with open('apps/documents/views.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

print("=== ПОИСК ФУНКЦИИ INDEX_DOCUMENT ===")

in_function = False
function_lines = []

for i, line in enumerate(lines):
    if 'def index_document' in line:
        in_function = True
        print(f"Найдена на строке {i+1}")
    
    if in_function:
        function_lines.append(f"{i+1:4}: {line.rstrip()}")
        
        # Если видим конец функции (пустая строка после кода или другая функция)
        if line.strip() == '' and i > 0 and 'def ' in lines[i-1]:
            # Проверим следующую строку
            if i+1 < len(lines) and lines[i+1].startswith('def '):
                break
    
    # Ограничим вывод 50 строками
    if len(function_lines) > 50:
        function_lines.append("... (функция продолжается)")
        break

print("\nСОДЕРЖИМОЕ ФУНКЦИИ:")
print('\n'.join(function_lines))