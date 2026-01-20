import os

# Читаем текущий файл
with open('apps/documents/views.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Заменяем импорты
old_imports = """@require_POST
def index_document(request, pk):
    \"\"\"Запустить индексацию документа\"\"\"
    from .services.document_processor import DocumentProcessor"""
    
new_imports = """@require_POST
def index_document(request, pk):
    \"\"\"Запустить индексацию документа\"\"\"
    from .services.document_processor import DocumentProcessor
    from apps.ai_assistant.services.vector_search import VectorSearchService"""

content = content.replace(old_imports, new_imports)

# Заменяем создание чанков
old_chunk_creation = """            # Сохраняем новые фрагменты в базу
            for chunk in chunks_data:
                # Создаем объект DocumentChunk
                DocumentChunk.objects.create(
                    document=document,
                    chunk_index=chunk.index,
                    text=chunk.text,
                    token_count=chunk.token_count,
                    char_count=chunk.char_count,
                    page_number=chunk.page_number,
                    section=chunk.section
                )
                chunks_created += 1"""
                
new_chunk_creation = """            # Сохраняем новые фрагменты в базу и собираем их в список
            chunk_objects = []  # ДОБАВИТЬ: список для хранения объектов чанков
            for chunk in chunks_data:
                # Создаем объект DocumentChunk
                chunk_obj = DocumentChunk.objects.create(
                    document=document,
                    chunk_index=chunk.index,
                    text=chunk.text,
                    token_count=chunk.token_count,
                    char_count=chunk.char_count,
                    page_number=chunk.page_number,
                    section=chunk.section
                )
                chunk_objects.append(chunk_obj)  # ДОБАВИТЬ: сохраняем объект
                chunks_created += 1
            
            # ДОБАВИТЬ: Добавляем в векторный индекс
            vector_index_success = False
            vector_error = None
            
            if chunk_objects:  # Если есть созданные чанки
                try:
                    vector_service = VectorSearchService()
                    vector_service.add_document_chunks(document, chunk_objects)
                    vector_service.save_index()
                    vector_index_success = True
                    vector_message = " и добавлен в векторный индекс"
                except Exception as e:
                    logger.error(f"Ошибка добавления в векторный индекс документа {pk}: {e}")
                    vector_error = str(e)
                    vector_message = f", но ошибка векторного индекса: {str(e)[:100]}"
            else:
                vector_message = ", но чанков для векторного индекса нет"""

content = content.replace(old_chunk_creation, new_chunk_creation)

# Обновляем возвращаемый JSON
old_json = """            return JsonResponse({
                'status': 'success', 
                'message': f'Документ успешно проиндексирован\\nСоздано фрагментов: {chunks_created}',
                'is_indexed': document.is_indexed,
                'chunks_count': document.chunks_count,
                'result': {
                    'success': True,
                    'chunks_created': chunks_created,
                    'text_length': len(text),
                    'text_extracted': bool(text and len(text.strip()) > 0)
                }
            })"""
            
new_json = """            return JsonResponse({
                'status': 'success', 
                'message': f'Документ успешно проиндексирован\\nСоздано фрагментов: {chunks_created}{vector_message}',
                'is_indexed': document.is_indexed,
                'chunks_count': document.chunks_count,
                'vector_index_success': vector_index_success,
                'vector_error': vector_error,
                'result': {
                    'success': True,
                    'chunks_created': chunks_created,
                    'text_length': len(text),
                    'text_extracted': bool(text and len(text.strip()) > 0),
                    'vector_indexed': vector_index_success
                }
            })"""

content = content.replace(old_json, new_json)

# Сохраняем
with open('apps/documents/views.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("Функция index_document успешно исправлена!")