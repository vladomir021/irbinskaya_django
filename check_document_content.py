# check_document_content.py
import os
import sys
import django

sys.path.append('.')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings.development')
django.setup()

print("=== ПРОВЕРКА СОДЕРЖАНИЯ ДОКУМЕНТОВ ===")

from apps.documents.models import Document, DocumentChunk

# 1. Все документы
docs = Document.objects.all()
print(f"Всего документов: {docs.count()}")

for doc in docs:
    print(f"\nДокумент: {doc.title}")
    print(f"  ID: {doc.id}")
    print(f"  Проиндексирован: {doc.is_indexed}")
    print(f"  Фрагментов: {doc.chunks_count}")
    
    if doc.chunks_count > 0:
        chunks = DocumentChunk.objects.filter(document_id=doc.id)
        print(f"  Первые 3 фрагмента:")
        
        for i, chunk in enumerate(chunks[:3]):
            text_preview = chunk.text.replace('\n', ' ').strip()
            print(f"    {i+1}. {text_preview[:100]}...")
            
            # Проверим ключевые слова
            keywords = ['Тбп', 'Рз', 'вывод', 'трансформатор']
            found = []
            for kw in keywords:
                if kw.lower() in chunk.text.lower():
                    found.append(kw)
            
            if found:
                print(f"      Найдены ключевые слова: {found}")