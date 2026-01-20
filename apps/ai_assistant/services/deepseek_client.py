import openai
from django.conf import settings
from typing import Dict, List, Optional, Any
import json
import time
import logging

logger = logging.getLogger(__name__)


class DeepSeekClient:
    """Клиент для работы с DeepSeek API"""
    
    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        self.api_key = api_key or settings.DEEPSEEK_API_KEY
        self.base_url = base_url or settings.DEEPSEEK_API_BASE
        self.model = settings.DEEPSEEK_MODEL
        
        # Настройка клиента OpenAI (DeepSeek совместим с OpenAI API)
        self.client = openai.OpenAI(
            api_key=self.api_key,
            base_url=self.base_url
        )
    
    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 1000,
        stream: bool = False,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Отправить запрос к чат-модели
        
        Args:
            messages: Список сообщений в формате [{"role": "user", "content": "текст"}]
            model: ID модели (если None, используется модель по умолчанию)
            temperature: Контроль случайности (0.0-1.0)
            max_tokens: Максимальное количество токенов в ответе
            stream: Потоковый ответ
        
        Returns:
            Ответ от API
        """
        try:
            start_time = time.time()
            
            response = self.client.chat.completions.create(
                model=model or self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=stream,
                **kwargs
            )
            
            response_time = time.time() - start_time
            
            if stream:
                # Для потокового ответа возвращаем генератор
                return self._handle_stream_response(response, response_time)
            else:
                return self._handle_regular_response(response, response_time)
                
        except openai.APIError as e:
            logger.error(f"DeepSeek API error: {str(e)}")
            raise Exception(f"Ошибка API DeepSeek: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error in DeepSeek client: {str(e)}")
            raise Exception(f"Неожиданная ошибка: {str(e)}")
    
    def _handle_regular_response(self, response, response_time: float) -> Dict[str, Any]:
        """Обработка обычного (не потокового) ответа"""
        result = {
            'content': response.choices[0].message.content,
            'model': response.model,
            'usage': {
                'prompt_tokens': response.usage.prompt_tokens,
                'completion_tokens': response.usage.completion_tokens,
                'total_tokens': response.usage.total_tokens,
            },
            'response_time': response_time,
            'finish_reason': response.choices[0].finish_reason,
        }
        
        # Рассчитываем стоимость (примерные цены DeepSeek)
        cost_per_token = 0.000002  # 0.000002 рубля за токен (примерно)
        result['estimated_cost'] = result['usage']['total_tokens'] * cost_per_token
        
        return result
    
    def _handle_stream_response(self, response, response_time: float):
        """Обработка потокового ответа"""
        collected_chunks = []
        collected_content = []
        
        for chunk in response:
            if chunk.choices[0].delta.content is not None:
                content = chunk.choices[0].delta.content
                collected_content.append(content)
                yield {
                    'content': content,
                    'chunk': True,
                    'finish_reason': None,
                }
            
            collected_chunks.append(chunk)
        
        # Когда поток завершен, возвращаем полный результат
        full_response = ''.join(collected_content)
        
        # Оценка использования токенов (точные значения недоступны в потоковом режиме)
        estimated_tokens = len(full_response) // 4  # Примерная оценка
        
        yield {
            'content': full_response,
            'chunk': False,
            'finish_reason': 'stop',
            'estimated_tokens': estimated_tokens,
            'response_time': response_time,
            'model': self.model,
        }
    
    def create_embedding(
        self,
        text: str,
        model: str = "text-embedding-3-small"
    ) -> List[float]:
        """
        Создать эмбеддинг для текста
        
        Args:
            text: Текст для векторизации
            model: Модель эмбеддингов
        
        Returns:
            Вектор эмбеддинга
        """
        try:
            response = self.client.embeddings.create(
                model=model,
                input=text
            )
            
            return response.data[0].embedding
            
        except openai.APIError as e:
            logger.error(f"DeepSeek embedding API error: {str(e)}")
            raise Exception(f"Ошибка создания эмбеддинга: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error in embedding creation: {str(e)}")
            raise Exception(f"Неожиданная ошибка: {str(e)}")
    
    def create_embeddings_batch(
        self,
        texts: List[str],
        model: str = "text-embedding-3-small"
    ) -> List[List[float]]:
        """
        Создать эмбеддинги для списка текстов
        
        Args:
            texts: Список текстов для векторизации
            model: Модель эмбеддингов
        
        Returns:
            Список векторов эмбеддингов
        """
        try:
            response = self.client.embeddings.create(
                model=model,
                input=texts
            )
            
            return [item.embedding for item in response.data]
            
        except openai.APIError as e:
            logger.error(f"DeepSeek batch embedding API error: {str(e)}")
            raise Exception(f"Ошибка создания эмбеддингов: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error in batch embedding creation: {str(e)}")
            raise Exception(f"Неожиданная ошибка: {str(e)}")
    
    def classify_query(self, query: str) -> Dict[str, Any]:
        """
        Классифицировать запрос пользователя
        
        Args:
            query: Текст запроса
        
        Returns:
            Результат классификации
        """
        system_prompt = """Ты - классификатор технических запросов на подстанции.
        Определи тип запроса из следующих категорий:
        1. document_search - поиск документов (инструкции, протоколы, схемы)
        2. technical_question - технические вопросы (параметры, настройки, эксплуатация)
        3. analysis - анализ данных или документов
        4. classification - классификация или категоризация
        5. general - общие вопросы
        
        Верни ответ в формате JSON:
        {
            "query_type": "тип_запроса",
            "confidence": 0.95,
            "keywords": ["ключевое_слово1", "ключевое_слово2"],
            "suggested_action": "рекомендуемое_действие"
        }"""
        
        try:
            response = self.chat_completion(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": query}
                ],
                temperature=0.3,
                max_tokens=200
            )
            
            # Парсим JSON ответ
            result_text = response['content'].strip()
            if result_text.startswith('```json'):
                result_text = result_text[7:-3].strip()
            elif result_text.startswith('```'):
                result_text = result_text[3:-3].strip()
            
            result = json.loads(result_text)
            
            # Добавляем метаданные
            result['tokens_used'] = response['usage']['total_tokens']
            result['response_time'] = response['response_time']
            
            return result
            
        except json.JSONDecodeError:
            logger.warning(f"Failed to parse classification response: {response.get('content', '')}")
            # Возвращаем результат по умолчанию
            return {
                "query_type": "general",
                "confidence": 0.5,
                "keywords": [],
                "suggested_action": "answer_general",
                "tokens_used": 0,
                "response_time": 0
            }
        except Exception as e:
            logger.error(f"Error in query classification: {str(e)}")
            raise
    
    def test_connection(self) -> Dict[str, Any]:
        """Тестирование подключения к API"""
        try:
            start_time = time.time()
            
            # Простой запрос для тестирования
            response = self.chat_completion(
                messages=[{"role": "user", "content": "Привет! Ответь 'OK' если ты работаешь."}],
                max_tokens=10,
                temperature=0.1
            )
            
            test_result = {
                'success': True,
                'response_time': response['response_time'],
                'model': response['model'],
                'tokens_used': response['usage']['total_tokens'],
                'response': response['content']
            }
            
            return test_result
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'response_time': 0
            }