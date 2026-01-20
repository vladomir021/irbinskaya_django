import faiss
import numpy as np
import pickle
import os
from typing import List, Dict, Any, Optional, Tuple
from django.conf import settings
import logging
from pathlib import Path

from .embedding_service import EmbeddingService
from apps.documents.models import Document, DocumentChunk

logger = logging.getLogger(__name__)


class VectorSearchService:
    """Сервис векторного поиска с использованием FAISS"""
    
    def __init__(self, index_path: Optional[str] = None):
        self.index_path = index_path or os.path.join(settings.VECTOR_STORAGE_DIR, 'main_index.faiss')
        self.metadata_path = self.index_path.replace('.faiss', '_meta.pkl')
        
        #self.embedding_service = EmbeddingService()
        #self.dimension = self.embedding_service.get_embedding_dimension()
        self.embedding_service = EmbeddingService()
        self.dimension = self.embedding_service.get_embedding_dimension() 

        self.index = None
        self.metadata = []  # Список метаданных для каждого вектора
        self.is_loaded = False
        
        # Создаем директорию если она не существует
        os.makedirs(os.path.dirname(self.index_path), exist_ok=True)
    
    def initialize_index(self, index_type: str = 'IndexFlatIP'):
       """Инициализировать FAISS индекс"""
       if index_type == 'IndexFlatIP':
        # Inner Product (скалярное произведение) для косинусного сходства
        # Требует нормализованных векторов (норма=1)
        self.index = faiss.IndexFlatIP(self.dimension)
        logger.info(f"Инициализирован индекс типа IndexFlatIP (косинусное сходство) с размерностью {self.dimension}")
        
       elif index_type == 'IndexFlatL2':
        # Евклидово расстояние (L2)
        self.index = faiss.IndexFlatL2(self.dimension)
        logger.info(f"Инициализирован индекс типа IndexFlatL2 (евклидово расстояние) с размерностью {self.dimension}")
        
       elif index_type == 'IndexFlatIPWithNormalization':
        # Обертка для автоматической нормализации перед поиском
        self.index = faiss.IndexFlatIP(self.dimension)
        self.auto_normalize = True  # Флаг для автоматической нормализации
        logger.info(f"Инициализирован индекс типа IndexFlatIP с автоматической нормализацией, размерность {self.dimension}")
        
       elif index_type == 'IVFFlat':
        # IVF индекс требует обучения
        quantizer = faiss.IndexFlatL2(self.dimension)
        nlist = 100  # Количество кластеров
        self.index = faiss.IndexIVFFlat(quantizer, self.dimension, nlist)
        self.index.nprobe = 10  # Количество кластеров для поиска
        
        # Для косинусного сходства с IVF нужно использовать IndexFlatIP как квантайзер
        if hasattr(self, 'use_cosine_similarity') and self.use_cosine_similarity:
            quantizer = faiss.IndexFlatIP(self.dimension)
            self.index = faiss.IndexIVFFlat(quantizer, self.dimension, nlist)
            self.index.nprobe = 10
            self.auto_normalize = True
            
            logger.info(f"Инициализирован индекс типа IVFFlat с размерностью {self.dimension}")
        
        elif index_type == 'IVFPQ':
           # Продуктовая квантизация для сжатия
            quantizer = faiss.IndexFlatL2(self.dimension)
            nlist = 100
            m = 8  # Количество сегментов (должно делиться на dimension)
            bits = 8  # Битов на сегмент
            self.index = faiss.IndexIVFPQ(quantizer, self.dimension, nlist, m, bits)
            self.index.nprobe = 10
            logger.info(f"Инициализирован индекс типа IVFPQ с размерностью {self.dimension}")
        
        else:
         raise ValueError(f"Неизвестный тип индекса: {index_type}")
    
           # Сохраняем тип индекса для использования в других методах
        self.index_type = index_type
    
    def load_index(self) -> bool:
        """Загрузить индекс из файла"""
        try:
            if os.path.exists(self.index_path):
                self.index = faiss.read_index(self.index_path)
                
                # Загружаем метаданные
                if os.path.exists(self.metadata_path):
                    with open(self.metadata_path, 'rb') as f:
                        self.metadata = pickle.load(f)
                
                self.is_loaded = True
                logger.info(f"Загружен индекс из {self.index_path}")
                logger.info(f"Размер индекса: {self.index.ntotal} векторов")
                return True
            else:
                logger.info("Индекс не найден, будет создан новый")
                return False
                
        except Exception as e:
            logger.error(f"Ошибка загрузки индекса: {str(e)}")
            return False
    
    def save_index(self):
        """Сохранить индекс в файл"""
        try:
            if self.index is not None:
                faiss.write_index(self.index, self.index_path)
                
                # Сохраняем метаданные
                with open(self.metadata_path, 'wb') as f:
                    pickle.dump(self.metadata, f)
                
                logger.info(f"Индекс сохранен в {self.index_path}")
                logger.info(f"Сохранено {len(self.metadata)} метаданных записей")
            else:
                logger.warning("Индекс не инициализирован, нечего сохранять")
                
        except Exception as e:
            logger.error(f"Ошибка сохранения индекса: {str(e)}")
            raise
    
    def add_document_chunks(self, document: Document, chunks: List[DocumentChunk]):
        """Добавить фрагменты документа в индекс"""
        if not chunks:
           logger.warning(f"Нет фрагментов для документа {document.id}")
           return
        
        # Получаем эмбеддинги для фрагментов
        texts = [chunk.text for chunk in chunks]
        
        try:
            embeddings = self.embedding_service.create_embeddings_batch(texts)
            
            # Конвертируем в numpy array
            embeddings_array = np.array(embeddings, dtype=np.float32)
            # Нормализуем векторы для косинусного сходства
            import faiss
            faiss.normalize_L2(embeddings_array)
            import faiss
            faiss.normalize_L2(embeddings_array)
            
            # Если индекс еще не создан, инициализируем его
            if self.index is None:
                self.initialize_index('IndexFlatIP') 
            
            # Добавляем векторы в индекс
            start_idx = self.index.ntotal
            self.index.add(embeddings_array)
            
            # Добавляем метаданные для каждого фрагмента
            for i, chunk in enumerate(chunks):
                self.metadata.append({
                    'document_id': document.id,
                    'document_title': document.title,
                    'chunk_id': chunk.id,
                    'chunk_index': chunk.chunk_index,
                    'text': chunk.text[:500],  # Сохраняем только начало текста
                    'char_count': chunk.char_count,
                    'token_count': chunk.token_count,
                    'page_number': chunk.page_number,
                    'section': chunk.section,
                    'vector_index': start_idx + i
                })
            
            logger.info(f"Добавлено {len(chunks)} фрагментов документа {document.id} в индекс")
            
            # Автоматически сохраняем индекс
            self.save_index()
            
        except Exception as e:
            logger.error(f"Ошибка добавления документа в индекс: {str(e)}")
            raise
    
    def search(
        self, 
        query: str, 
        k: int = 5, 
        threshold: float = 0.3,
        filter_document_ids: Optional[List[int]] = None
    ) -> List[Dict[str, Any]]:
        """
        Поиск похожих фрагментов по запросу
        
        Args:
            query: Текст запроса
            k: Количество результатов
            threshold: Порог сходства (косинусное сходство)
            filter_document_ids: Фильтр по ID документов
        
        Returns:
            Список результатов поиска
        """
        if not self.is_loaded and not self.load_index():
            logger.warning("Индекс не загружен, выполняется поиск без индекса")
            return self._fallback_search(query, k)
        
        if self.index.ntotal == 0:
            logger.warning("Индекс пуст")
            return []
        
        try:
            # Создаем эмбеддинг для запроса
            query_embedding = self.embedding_service.create_embedding(query)
            query_vector = np.array([query_embedding], dtype=np.float32)
            # Нормализуем вектор запроса
            faiss.normalize_L2(query_vector)
            
            # Выполняем поиск
            distances, indices = self.index.search(query_vector, min(k * 2, self.index.ntotal))
            
            # Формируем результаты
            results = []
            seen_documents = set()  # Для исключения дубликатов документов
            
            for i, (distance, idx) in enumerate(zip(distances[0], indices[0])):
                if idx < 0 or idx >= len(self.metadata):
                    continue
                
                metadata = self.metadata[idx]
                
                # Применяем фильтр по документам если указан
                if (filter_document_ids is not None and 
                    metadata['document_id'] not in filter_document_ids):
                    continue
                
                # Рассчитываем косинусное сходство из L2 расстояния
                # Для нормализованных векторов: similarity = 1 - distance/2
                similarity = 1.0 - (distance / 2.0)
                
                # Фильтруем по порогу
                if similarity < threshold:
                    continue
                
                # Исключаем дубликаты документов (берем только лучший фрагмент)
                if metadata['document_id'] in seen_documents:
                    continue
                
                seen_documents.add(metadata['document_id'])
                
                # Получаем полный объект документа и чанка
                try:
                    document = Document.objects.get(id=metadata['document_id'])
                    chunk = DocumentChunk.objects.get(id=metadata['chunk_id'])
                except (Document.DoesNotExist, DocumentChunk.DoesNotExist):
                    # Если объекты не найдены, используем метаданные
                    document = None
                    chunk = None
                
                result = {
                    'document_id': metadata['document_id'],
                    'document_title': metadata['document_title'],
                    'chunk_id': metadata['chunk_id'],
                    'chunk_index': metadata['chunk_index'],
                    'text': metadata['text'],
                    'similarity': float(similarity),
                    'distance': float(distance),
                    'metadata': metadata,
                    'document': document,
                    'chunk': chunk
                }
                
                results.append(result)
                
                # Ограничиваем количество результатов
                if len(results) >= k:
                    break
            
            # Сортируем по сходству
            results.sort(key=lambda x: x['similarity'], reverse=True)
            
            logger.info(f"Найдено {len(results)} результатов для запроса: {query[:50]}...")
            return results
            
        except Exception as e:
            logger.error(f"Ошибка поиска: {str(e)}")
            return self._fallback_search(query, k)
    
    def _fallback_search(self, query: str, k: int = 5) -> List[Dict[str, Any]]:
        """Резервный поиск без индекса (по текстовому поиску)"""
        from django.db.models import Q
        
        try:
            # Простой текстовый поиск по документам
            documents = Document.objects.filter(
                Q(title__icontains=query) |
                Q(content__icontains=query) |
                Q(keywords__icontains=query)
            ).filter(is_active=True)[:k]
            
            results = []
            for doc in documents:
                results.append({
                    'document_id': doc.id,
                    'document_title': doc.title,
                    'chunk_id': None,
                    'chunk_index': 0,
                    'text': doc.content[:500] if doc.content else '',
                    'similarity': 0.5,  # Примерное сходство
                    'distance': 1.0,
                    'document': doc,
                    'chunk': None,
                    'metadata': {
                        'document_id': doc.id,
                        'document_title': doc.title,
                        'text': doc.content[:500] if doc.content else ''
                    }
                })
            
            return results
            
        except Exception as e:
            logger.error(f"Ошибка резервного поиска: {str(e)}")
            return []
    
    def search_by_embedding(
        self, 
        embedding: np.ndarray, 
        k: int = 5, 
        threshold: float = 0.5
    ) -> List[Dict[str, Any]]:
        """Поиск по эмбеддингу"""
        if not self.is_loaded and not self.load_index():
            return []
        
        if self.index.ntotal == 0:
            return []
        
        try:
            query_vector = np.array([embedding], dtype=np.float32)
            distances, indices = self.index.search(query_vector, min(k * 2, self.index.ntotal))
            
            results = []
            seen_documents = set()
            
            for i, (distance, idx) in enumerate(zip(distances[0], indices[0])):
                if idx < 0 or idx >= len(self.metadata):
                    continue
                
                metadata = self.metadata[idx]
                
                # Исключаем дубликаты документов
                if metadata['document_id'] in seen_documents:
                    continue
                
                seen_documents.add(metadata['document_id'])
                
                similarity = 1.0 - (distance / 2.0)
                if similarity < threshold:
                    continue
                
                results.append({
                    'document_id': metadata['document_id'],
                    'document_title': metadata['document_title'],
                    'chunk_id': metadata['chunk_id'],
                    'chunk_index': metadata['chunk_index'],
                    'text': metadata['text'],
                    'similarity': float(similarity),
                    'distance': float(distance),
                    'metadata': metadata
                })
                
                if len(results) >= k:
                    break
            
            results.sort(key=lambda x: x['similarity'], reverse=True)
            return results
            
        except Exception as e:
            logger.error(f"Ошибка поиска по эмбеддингу: {str(e)}")
            return []
    
    def remove_document(self, document_id: int):
        """Удалить все фрагменты документа из индекса"""
        if not self.is_loaded and not self.load_index():
            return
        
        # Находим индексы векторов для удаления
        indices_to_remove = []
        new_metadata = []
        
        for i, metadata in enumerate(self.metadata):
            if metadata['document_id'] == document_id:
                indices_to_remove.append(metadata['vector_index'])
            else:
                # Обновляем индексы в метаданных
                metadata['vector_index'] = len(new_metadata)
                new_metadata.append(metadata)
        
        if not indices_to_remove:
            logger.info(f"Документ {document_id} не найден в индексе")
            return
        
        # Удаляем векторы из индекса (FAISS не поддерживает удаление напрямую)
        # Создаем новый индекс без удаленных векторов
        self._rebuild_index_without_vectors(indices_to_remove, new_metadata)
        
        logger.info(f"Удалено {len(indices_to_remove)} фрагментов документа {document_id} из индекса")
    
    def _rebuild_index_without_vectors(self, indices_to_remove: List[int], new_metadata: List[dict]):
        """Перестроить индекс без указанных векторов"""
        # Получаем все векторы из текущего индекса
        all_vectors = self.index.reconstruct_n(0, self.index.ntotal)
        
        # Создаем новый массив без удаленных векторов
        indices_to_keep = [i for i in range(self.index.ntotal) if i not in indices_to_remove]
        new_vectors = all_vectors[indices_to_keep]
        
        # Создаем новый индекс
        old_index_type = type(self.index).__name__
        self.initialize_index(old_index_type.replace('Index', ''))
        
        # Добавляем векторы в новый индекс
        if len(new_vectors) > 0:
            self.index.add(new_vectors)
        
        # Обновляем метаданные
        self.metadata = new_metadata
        
        # Сохраняем новый индекс
        self.save_index()
    
    def get_index_stats(self) -> Dict[str, Any]:
        """Получить статистику индекса"""
        stats = {
            'is_loaded': self.is_loaded,
            'index_path': self.index_path,
            'dimension': self.dimension,
            'total_vectors': 0,
            'total_documents': 0,
            'index_size_mb': 0,
            'metadata_count': len(self.metadata)
        }
        
        if self.index is not None:
            stats['total_vectors'] = self.index.ntotal
            
            # Подсчитываем количество уникальных документов
            document_ids = set()
            for metadata in self.metadata:
                document_ids.add(metadata['document_id'])
            stats['total_documents'] = len(document_ids)
            
            # Размер индекса в MB
            if os.path.exists(self.index_path):
                stats['index_size_mb'] = os.path.getsize(self.index_path) / (1024 * 1024)
        
        return stats
    
    def rebuild_index(self, index_type: str = 'FlatL2'):
        """Перестроить индекс с новыми параметрами"""
        logger.info(f"Перестройка индекса с типом {index_type}")
        
        # Сохраняем текущие векторы и метаданные
        if self.index is not None and self.index.ntotal > 0:
            vectors = self.index.reconstruct_n(0, self.index.ntotal)
            old_metadata = self.metadata.copy()
        else:
            vectors = None
            old_metadata = []
        
        # Создаем новый индекс
        self.initialize_index(index_type)
        
        # Добавляем векторы в новый индекс
        if vectors is not None and len(vectors) > 0:
            self.index.add(vectors)
            self.metadata = old_metadata
        
        # Сохраняем новый индекс
        self.save_index()
        
        logger.info(f"Индекс перестроен. Векторов: {self.index.ntotal if self.index else 0}")
    
    def train_index(self, training_vectors: np.ndarray):
        """Обучить индекс (требуется для IVF индексов)"""
        if self.index is None:
            raise ValueError("Индекс не инициализирован")
        
        if not hasattr(self.index, 'train'):
            logger.warning("Текущий тип индекса не поддерживает обучение")
            return
        
        if training_vectors.shape[1] != self.dimension:
            raise ValueError(f"Размерность тренировочных векторов {training_vectors.shape[1]} "
                           f"не совпадает с размерностью индекса {self.dimension}")
        
        logger.info(f"Обучение индекса на {len(training_vectors)} векторах...")
        self.index.train(training_vectors)
        logger.info("Обучение завершено")