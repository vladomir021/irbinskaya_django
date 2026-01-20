import logging
from typing import List, Optional
import requests
import numpy as np
from django.conf import settings

logger = logging.getLogger(__name__)


class EmbeddingService:
    """Сервис для создания эмбеддингов с fallback на локальную модель"""
    
    def __init__(self):
        self.use_local = False
        self.local_model = None
        
        # Проверяем доступность DeepSeek API
        self._check_api_availability()
    
    def _check_api_availability(self):
        """Проверка доступности DeepSeek embedding API"""
        try:
            test_url = f"{settings.DEEPSEEK_API_BASE}/embeddings"
            headers = {
                "Authorization": f"Bearer {settings.DEEPSEEK_API_KEY}",
                "Content-Type": "application/json"
            }
            data = {
                "model": settings.DEEPSEEK_EMBEDDING_MODEL,
                "input": ["test"]
            }
            
            response = requests.post(test_url, json=data, headers=headers, timeout=10)
            
            if response.status_code == 404:
                logger.warning("DeepSeek Embedding API недоступен (404). Используем локальную модель.")
                self.use_local = True
            elif response.status_code != 200:
                logger.warning(f"DeepSeek Embedding API недоступен: {response.status_code}. Используем локальную модель.")
                self.use_local = True
                
        except Exception as e:
            logger.warning(f"Ошибка проверки DeepSeek API: {e}. Используем локальную модель.")
            self.use_local = True
    
    def _get_local_model(self):
        """Ленивая загрузка локальной модели"""
        if self.local_model is None:
            try:
                from sentence_transformers import SentenceTransformer
                # Используем легкую мультиязычную модель
                self.local_model = SentenceTransformer('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2')
                logger.info("Локальная модель эмбеддингов загружена")
            except Exception as e:
                logger.error(f"Ошибка загрузки локальной модели: {e}")
                raise
        return self.local_model
    
    def create_embedding(self, text: str) -> List[float]:
        """Создать эмбеддинг для текста"""
        if not self.use_local:
            try:
                return self._deepseek_embedding(text)
            except Exception as e:
                logger.warning(f"DeepSeek embedding failed: {e}. Switching to local model.")
                self.use_local = True
        
        # Используем локальную модель
        return self._local_embedding(text)
    
    def _deepseek_embedding(self, text: str) -> List[float]:
        """Эмбеддинг через DeepSeek API"""
        url = f"{settings.DEEPSEEK_API_BASE}/embeddings"
        headers = {
            "Authorization": f"Bearer {settings.DEEPSEEK_API_KEY}",
            "Content-Type": "application/json"
        }
        data = {
            "model": settings.DEEPSEEK_EMBEDDING_MODEL,
            "input": text
        }
        
        response = requests.post(url, json=data, headers=headers, timeout=30)
        
        if response.status_code != 200:
            error_msg = f"DeepSeek embedding API error: {response.text}"
            logger.error(error_msg)
            raise Exception(f"Ошибка создания эмбеддинга: {response.text}")
        
        result = response.json()
        return result['data'][0]['embedding']
    
    def _local_embedding(self, text: str) -> List[float]:
        """Эмбеддинг через локальную модель"""
        model = self._get_local_model()
        embedding = model.encode(text, convert_to_numpy=True)
        return embedding.tolist()
    
    def create_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """Создать эмбеддинги для батча текстов"""
        if not self.use_local:
            try:
                return self._deepseek_embeddings_batch(texts)
            except Exception as e:
                logger.warning(f"DeepSeek batch embedding failed: {e}. Switching to local model.")
                self.use_local = True
        
        # Используем локальную модель
        return self._local_embeddings_batch(texts)
    
    def _deepseek_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """Батч эмбеддингов через DeepSeek API"""
        url = f"{settings.DEEPSEEK_API_BASE}/embeddings"
        headers = {
            "Authorization": f"Bearer {settings.DEEPSEEK_API_KEY}",
            "Content-Type": "application/json"
        }
        data = {
            "model": settings.DEEPSEEK_EMBEDDING_MODEL,
            "input": texts
        }
        
        response = requests.post(url, json=data, headers=headers, timeout=60)
        
        if response.status_code != 200:
            error_msg = f"DeepSeek batch embedding API error: {response.text}"
            logger.error(error_msg)
            raise Exception(f"Ошибка создания эмбеддингов: {response.text}")
        
        result = response.json()
        return [item['embedding'] for item in result['data']]
    
    def _local_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """Батч эмбеддингов через локальную модель"""
        model = self._get_local_model()
        embeddings = model.encode(texts, convert_to_numpy=True)
        return embeddings.tolist()
    
    def get_embedding_dimension(self) -> int:
        """Получить размерность эмбеддингов"""
        if self.use_local:
            # Размерность для paraphrase-multilingual-MiniLM-L12-v2
            return 384
        else:
            # Размерность для DeepSeek text-embedding-3-small
            return 1536