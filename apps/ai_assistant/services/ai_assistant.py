from typing import Dict, List, Any, Optional, Tuple
import json
import time
import logging
from django.contrib.auth.models import User

from .deepseek_client import DeepSeekClient
from .embedding_service import EmbeddingService
from .vector_search import VectorSearchService
from apps.ai_assistant.models import AIQuery, AIConversation, AIMessage, AISystemPrompt
from apps.documents.models import Document, DocumentChunk

logger = logging.getLogger(__name__)


class AIAssistant:
    """Основной класс AI помощника"""
    
    def __init__(self):
        self.deepseek_client = DeepSeekClient()
        self.embedding_service = EmbeddingService()
        self.vector_search = VectorSearchService()
        
        # Загружаем системный промпт по умолчанию
        self.system_prompt = self._get_system_prompt()
        
        # Настройки
        self.max_context_length = 4000  # Максимальная длина контекста в токенах
        self.max_results = 3  # Максимальное количество документов для RAG
        self.similarity_threshold = 0.7  # Порог сходства для RAG
    
    def ask_question(
        self, 
        question: str, 
        user: Optional[User] = None,
        conversation_id: Optional[int] = None,
        use_rag: bool = True,
        request_meta: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Ответить на вопрос пользователя
        
        Args:
            question: Вопрос пользователя
            user: Пользователь (опционально)
            conversation_id: ID диалога (опционально)
            use_rag: Использовать RAG для поиска документов
            request_meta: Метаданные запроса (IP, user agent)
        
        Returns:
            Ответ AI помощника
        """
        start_time = time.time()
        
        try:
            # Создаем запись запроса
            query = self._create_query_record(question, user, request_meta)
            
            # Определяем тип запроса
            query_type_info = self._classify_query(question)
            query.query_type = query_type_info['query_type']
            
            # Получаем контекст из документов если нужно
            rag_context = {}  # По умолчанию пустой словарь
            
            if use_rag and query_type_info['use_rag']:
                context = self._get_rag_context(question, query_type_info)
                if context:  # Проверяем, что контекст не пустой
                    rag_context = context
            
            query.rag_context = rag_context  # Теперь всегда словарь (пустой или с данными)
            query.chunk_count = len(rag_context.get('chunks', []))  # Безопасно работает со словарем
            
            # Формируем промпт
            messages = self._build_messages(question, rag_context, conversation_id)
            
            # Получаем ответ от AI
            ai_response = self.deepseek_client.chat_completion(
                messages=messages,
                temperature=query_type_info.get('temperature', 0.7),
                max_tokens=query_type_info.get('max_tokens', 1000)
            )
            
            # Сохраняем ответ
            response_time = time.time() - start_time
            self._save_response(query, ai_response, response_time)
            
            # Обновляем диалог если есть
            if conversation_id:
                self._update_conversation(conversation_id, question, ai_response['content'])
            
            # Формируем финальный ответ
            result = {
                'answer': ai_response['content'],
                'query_type': query.query_type,
                'query_type_info': query_type_info,
                'used_documents': query.used_documents.count() if hasattr(query, 'used_documents') else 0,
                'chunk_count': query.chunk_count,
                'tokens_used': ai_response['usage']['total_tokens'],
                'response_time': response_time,
                'model': ai_response['model'],
                'query_id': query.id,
                'conversation_id': conversation_id,
                'rag_context': rag_context
            }
            
            return result
            
        except Exception as e:
            logger.error(f"Ошибка AI помощника: {str(e)}", exc_info=True)
            
            # Сохраняем запрос с ошибкой
            if 'query' in locals():
                query.mark_as_error(str(e))
            
            # Возвращаем ошибку
            return {
                'answer': f"Извините, произошла ошибка при обработке запроса: {str(e)}",
                'error': True,
                'error_message': str(e),
                'response_time': time.time() - start_time
            }
    
    def _create_query_record(
        self, 
        question: str, 
        user: Optional[User],
        request_meta: Optional[Dict]
    ) -> AIQuery:
        """Создать запись запроса в базе данных"""
        query = AIQuery.objects.create(
            user=user,
            query_text=question,
            ip_address=request_meta.get('ip_address') if request_meta else None,
            user_agent=request_meta.get('user_agent') if request_meta else None
        )
        return query
    
    def _classify_query(self, question: str) -> Dict[str, Any]:
        """Классифицировать запрос пользователя"""
        # Ключевые слова для определения типа запроса
        document_keywords = [
            'инструкция', 'протокол', 'паспорт', 'схема', 'чертеж', 'акт',
            'отчет', 'журнал', 'программа', 'бланк', 'распоряжение', 'план',
            'документ', 'файл', 'найти документ', 'поиск документа'
        ]
        
        technical_keywords = [
            'параметр', 'настройка', 'уставка', 'режим', 'характеристика',
            'технический', 'оборудование', 'трансформатор', 'выключатель',
            'защита', 'релейная', 'автоматика', 'диспетчерский', 'эксплуатация'
        ]
        
        analysis_keywords = [
            'проанализируй', 'анализ', 'сравни', 'оцени', 'проверь',
            'найди несоответствие', 'контроль', 'мониторинг', 'статистика'
        ]
        
        classification_keywords = [
            'классифицируй', 'отнеси к', 'категория', 'тип', 'вид',
            'раздели по', 'группировка', 'сортировка'
        ]
        
        question_lower = question.lower()
        
        # Проверяем ключевые слова
        for keyword in document_keywords:
            if keyword in question_lower:
                return {
                    'query_type': 'document_search',
                    'use_rag': True,
                    'temperature': 0.3,
                    'max_tokens': 1500,
                    'confidence': 0.9
                }
        
        for keyword in technical_keywords:
            if keyword in question_lower:
                return {
                    'query_type': 'technical_question',
                    'use_rag': True,
                    'temperature': 0.5,
                    'max_tokens': 2000,
                    'confidence': 0.8
                }
        
        for keyword in analysis_keywords:
            if keyword in question_lower:
                return {
                    'query_type': 'analysis',
                    'use_rag': True,
                    'temperature': 0.7,
                    'max_tokens': 2500,
                    'confidence': 0.85
                }
        
        for keyword in classification_keywords:
            if keyword in question_lower:
                return {
                    'query_type': 'classification',
                    'use_rag': False,
                    'temperature': 0.2,
                    'max_tokens': 1000,
                    'confidence': 0.9
                }
        
        # По умолчанию - общий вопрос
        return {
            'query_type': 'general',
            'use_rag': False,
            'temperature': 0.7,
            'max_tokens': 1000,
            'confidence': 0.5
        }
    
    def _get_rag_context(self, question: str, query_type_info: Dict) -> Dict:
        """Получить контекст из документов с помощью RAG"""
        try:
            # Выполняем поиск в векторной базе
            search_results = self.vector_search.search(
                query=question,
                k=self.max_results,
                threshold=self.similarity_threshold
            )
            
            if not search_results:
                return {}  # Возвращаем пустой словарь вместо None
            
            # Формируем контекст
            context = {
                'chunks': [],
                'documents': [],
                'total_chunks': len(search_results),
                'avg_similarity': sum(r['similarity'] for r in search_results) / len(search_results)
            }
            
            document_ids = set()
            
            for result in search_results:
                # Добавляем информацию о фрагменте
                context['chunks'].append({
                    'document_id': result['document_id'],
                    'document_title': result['document_title'],
                    'chunk_index': result['chunk_index'],
                    'text': result['text'],
                    'similarity': result['similarity']
                })
                
                document_ids.add(result['document_id'])
            
            # Добавляем информацию о документах
            for doc_id in document_ids:
                try:
                    document = Document.objects.get(id=doc_id)
                    context['documents'].append({
                        'id': document.id,
                        'title': document.title,
                        'doc_number': document.doc_number,
                        'doc_type': document.get_doc_type_display(),
                        'upload_date': document.upload_date
                    })
                except Document.DoesNotExist:
                    continue
            
            return context
            
        except Exception as e:
            logger.error(f"Ошибка получения RAG контекста: {str(e)}")
            return {}  # Возвращаем пустой словарь вместо None
    
    def _build_messages(
        self, 
        question: str, 
        rag_context: Dict,
        conversation_id: Optional[int]
    ) -> List[Dict[str, str]]:
        """Построить список сообщений для AI"""
        messages = []
        
        # Добавляем системный промпт
        messages.append({
            "role": "system",
            "content": self.system_prompt
        })
        
        # Добавляем контекст из документов если есть
        if rag_context and rag_context.get('chunks'):
            context_text = self._format_rag_context(rag_context)
            messages.append({
                "role": "system",
                "content": f"Контекст из документов:\n{context_text}\n\nИспользуй эту информацию для ответа на вопрос."
            })
        
        # Добавляем историю диалога если есть
        if conversation_id:
            try:
                conversation = AIConversation.objects.get(id=conversation_id)
                previous_messages = conversation.messages.all().order_by('sequence_number')[:10]
                
                for msg in previous_messages:
                    messages.append({
                        "role": msg.role,
                        "content": msg.content
                    })
            except AIConversation.DoesNotExist:
                pass
        
        # Добавляем текущий вопрос
        messages.append({
            "role": "user",
            "content": question
        })
        
        return messages
    
    def _format_rag_context(self, rag_context: Dict) -> str:
        """Форматировать RAG контекст для промпта"""
        if not rag_context or 'chunks' not in rag_context or not rag_context['chunks']:
            return "Нет информации из документов."
        
        context_text = "Информация из документов:\n\n"
        
        for i, chunk in enumerate(rag_context['chunks'], 1):
            context_text += f"[Документ {i}] {chunk['document_title']}\n"
            context_text += f"Фрагмент: {chunk['text']}\n\n"
        
        context_text += "Используй эту информацию для ответа. Если информация недостаточна, скажи об этом."
        
        return context_text
    
    def _save_response(self, query: AIQuery, ai_response: Dict, response_time: float):
        """Сохранить ответ AI в базу данных"""
        query.ai_response = ai_response['content']
        query.response_time = response_time
        query.tokens_used = ai_response['usage']['total_tokens']
        query.is_successful = True
        
        # Сохраняем использованные документы если есть в RAG контексте
        if query.rag_context and 'documents' in query.rag_context:
            for doc_info in query.rag_context['documents']:
                try:
                    document = Document.objects.get(id=doc_info['id'])
                    query.used_documents.add(document)
                except Document.DoesNotExist:
                    continue
        
        query.save()
    
    def _update_conversation(self, conversation_id: int, question: str, answer: str):
        """Обновить диалог с новыми сообщениями"""
        try:
            conversation = AIConversation.objects.get(id=conversation_id)
            
            # Добавляем вопрос пользователя
            user_message = AIMessage.objects.create(
                conversation=conversation,
                role='user',
                content=question,
                tokens=len(question) // 4  # Примерная оценка токенов
            )
            
            # Добавляем ответ помощника
            assistant_message = AIMessage.objects.create(
                conversation=conversation,
                role='assistant',
                content=answer,
                tokens=len(answer) // 4  # Примерная оценка токенов
            )
            
            # Обновляем заголовок если это первый вопрос
            if conversation.message_count == 2:  # user + assistant
                conversation.update_title(question)
            
        except AIConversation.DoesNotExist:
            logger.warning(f"Диалог {conversation_id} не найден")
    
    def _get_system_prompt(self) -> str:
        """Получить системный промпт"""
        try:
            # Пытаемся получить активный промпт по умолчанию
            prompt = AISystemPrompt.objects.filter(
                is_active=True,
                is_default=True
            ).first()
            
            if prompt:
                return prompt.prompt_text
        
        except Exception as e:
            logger.warning(f"Ошибка получения системного промпта: {str(e)}")
        
        # Промпт по умолчанию
        return """Ты - AI помощник на подстанции "Ирбинская". 
        Твоя задача - помогать персоналу с техническими вопросами, поиском документов и анализом данных.
        
        Правила:
        1. Будь точным и технически грамотным
        2. Если не знаешь ответа, честно скажи об этом
        3. Используй предоставленную информацию из документов
        4. Отвечай на русском языке
        5. Будь вежливым и профессиональным
        
        Специализация:
        - Техническая документация подстанции
        - Оборудование и его параметры
        - Процессы эксплуатации и обслуживания
        - Нормативная документация"""
    
    def start_conversation(self, user: User, title: str = "") -> AIConversation:
        """Начать новый диалог"""
        conversation = AIConversation.objects.create(
            user=user,
            title=title
        )
        return conversation
    
    def get_conversation_history(self, conversation_id: int) -> List[Dict]:
        """Получить историю диалога"""
        try:
            conversation = AIConversation.objects.get(id=conversation_id)
            messages = conversation.messages.all().order_by('sequence_number')
            
            return [
                {
                    'role': msg.role,
                    'content': msg.content,
                    'timestamp': msg.created_at,
                    'tokens': msg.tokens
                }
                for msg in messages
            ]
        except AIConversation.DoesNotExist:
            return []
    
    def test_connection(self) -> Dict[str, Any]:
        """Тестировать подключение к AI сервисам"""
        results = {
            'deepseek': None,
            'embedding_service': None,
            'vector_search': None,
            'overall': False
        }
        
        # Тест DeepSeek API
        try:
            deepseek_test = self.deepseek_client.test_connection()
            results['deepseek'] = deepseek_test
        except Exception as e:
            results['deepseek'] = {'success': False, 'error': str(e)}
        
        # Тест сервиса эмбеддингов
        try:
            test_text = "Тестовый текст"
            embedding = self.embedding_service.create_embedding(test_text)
            results['embedding_service'] = {
                'success': True,
                'dimension': len(embedding),
                'model': self.embedding_service.model
            }
        except Exception as e:
            results['embedding_service'] = {'success': False, 'error': str(e)}
        
        # Тест векторного поиска
        try:
            stats = self.vector_search.get_index_stats()
            results['vector_search'] = {
                'success': True,
                'stats': stats
            }
        except Exception as e:
            results['vector_search'] = {'success': False, 'error': str(e)}
        
        # Общий статус
        results['overall'] = all(
            result['success'] if isinstance(result, dict) and 'success' in result else False
            for result in [results['deepseek'], results['embedding_service'], results['vector_search']]
            if result is not None
        )
        
        return results