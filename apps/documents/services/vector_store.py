import os
import json
import pickle
import numpy as np
from typing import List, Dict, Optional
from django.conf import settings
import hashlib

class VectorStore:
    """Векторное хранилище для документов"""
    
    def __init__(self, storage_dir=None):
        self.storage_dir = storage_dir or settings.VECTOR_STORAGE_DIR
        os.makedirs(self.storage_dir, exist_ok=True)
        
        # Файлы для хранения
        self.embeddings_file = os.path.join(self.storage_dir, 'embeddings.pkl')
        self.metadata_file = os.path.join(self.storage_dir, 'metadata.json')
        
        # Загружаем данные
        self.embeddings = self._load_embeddings()
        self.metadata = self._load_metadata()
    
    def _load_embeddings(self):
        """Загружаем эмбеддинги из файла"""
        if os.path.exists(self.embeddings_file):
            try:
                with open(self.embeddings_file, 'rb') as f:
                    return pickle.load(f)
            except:
                return {}
        return {}
    
    def _load_metadata(self):
        """Загружаем метаданные из файла"""
        if os.path.exists(self.metadata_file):
            try:
                with open(self.metadata_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return []
        return []
    
    def _save_embeddings(self):
        """Сохраняем эмбеддинги в файл"""
        with open(self.embeddings_file, 'wb') as f:
            pickle.dump(self.embeddings, f)
    
    def _save_metadata(self):
        """Сохраняем метаданные в файл"""
        with open(self.metadata_file, 'w', encoding='utf-8') as f:
            json.dump(self.metadata, self.metadata_file, indent=2, ensure_ascii=False)
    
    def add_document_chunk(self, chunk_id: int, text: str, embedding: List[float], 
                          metadata: Dict = None):
        """Добавить чанк документа в векторное хранилище"""
        # Сохраняем эмбеддинг
        self.embeddings[str(chunk_id)] = {
            'embedding': embedding,
            'text': text,
            'chunk_id': chunk_id
        }
        
        # Сохраняем метаданные
        if metadata:
            metadata['chunk_id'] = chunk_id
            metadata['text'] = text
            self.metadata.append(metadata)
        
        self._save_embeddings()
        self._save_metadata()
    
    def search(self, query_embedding: List[float], top_k: int = 5, 
               threshold: float = 0.5) -> List[Dict]:
        """Поиск похожих чанков"""
        results = []
        
        for chunk_id, data in self.embeddings.items():
            similarity = self._cosine_similarity(query_embedding, data['embedding'])
            
            if similarity >= threshold:
                results.append({
                    'chunk_id': data['chunk_id'],
                    'text': data['text'],
                    'similarity': similarity,
                    'metadata': self._get_metadata_for_chunk(data['chunk_id'])
                })
        
        # Сортируем по сходству
        results.sort(key=lambda x: x['similarity'], reverse=True)
        
        return results[:top_k]
    
    def _get_metadata_for_chunk(self, chunk_id: int) -> Dict:
        """Получить метаданные для чанка"""
        for meta in self.metadata:
            if meta.get('chunk_id') == chunk_id:
                return meta
        return {}
    
    @staticmethod
    def _cosine_similarity(vec1: List[float], vec2: List[float]) -> float:
        """Вычисление косинусного сходства"""
        vec1 = np.array(vec1)
        vec2 = np.array(vec2)
        
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)
    
    def count(self) -> int:
        """Количество эмбеддингов в хранилище"""
        return len(self.embeddings)
    
    def clear(self):
        """Очистить векторное хранилище"""
        self.embeddings = {}
        self.metadata = []
        self._save_embeddings()
        self._save_metadata()
    
    def remove_chunk(self, chunk_id: int):
        """Удалить чанк из хранилища"""
        chunk_id_str = str(chunk_id)
        if chunk_id_str in self.embeddings:
            del self.embeddings[chunk_id_str]
        
        # Удаляем из метаданных
        self.metadata = [m for m in self.metadata if m.get('chunk_id') != chunk_id]
        
        self._save_embeddings()
        self._save_metadata()
    
    def get_stats(self) -> Dict:
        """Получить статистику хранилища"""
        return {
            'total_chunks': self.count(),
            'storage_dir': self.storage_dir,
            'embeddings_file_size': os.path.getsize(self.embeddings_file) if os.path.exists(self.embeddings_file) else 0,
            'metadata_file_size': os.path.getsize(self.metadata_file) if os.path.exists(self.metadata_file) else 0
        }