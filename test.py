from rest_framework import viewsets, status, generics
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import JSONParser
from django_filters.rest_framework import DjangoFilterBackend
from django.shortcuts import get_object_or_404
from django.db.models import Count, Avg
import json

from .models import AIQuery, AIConversation, AIMessage, AISystemPrompt, AIModelConfiguration
from .serializers import (
    AIQuerySerializer, AIConversationSerializer, AIMessageSerializer,
    AISystemPromptSerializer, AIModelConfigurationSerializer,
    AskQuestionSerializer, RAGSearchSerializer, QueryClassificationSerializer
)
from .services.ai_assistant import AIAssistant
from .services.vector_search import VectorSearchService
from .services.deepseek_client import DeepSeekClient


class AIQueryViewSet(viewsets.ModelViewSet):
    """API для запросов к AI"""
    queryset = AIQuery.objects.all()
    serializer_class = AIQuerySerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['query_type', 'is_successful', 'user_feedback']
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Пользователь видит только свои запросы
        if self.request.user.is_authenticated:
            queryset = queryset.filter(user=self.request.user)
        
        # Фильтрация по дате
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        
        if date_from:
            queryset = queryset.filter(created_at__gte=date_from)
        if date_to:
            queryset = queryset.filter(created_at__lte=date_to)
        
        return queryset.order_by('-created_at')


class AIConversationViewSet(viewsets.ModelViewSet):
    """API для диалогов с AI"""
    queryset = AIConversation.objects.all()
    serializer_class = AIConversationSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Пользователь видит только свои диалоги
        if self.request.user.is_authenticated:
            queryset = queryset.filter(user=self.request.user)
        
        # Фильтрация по активности
        is_active = self.request.query_params.get('is_active')
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        
        return queryset.order_by('-updated_at')
    
    @action(detail=True, methods=['get'])
    def messages(self, request, pk=None):
        """Получить сообщения диалога"""
        conversation = self.get_object()
        messages = conversation.messages.all().order_by('sequence_number')
        serializer = AIMessageSerializer(messages, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def close(self, request, pk=None):
        """Закрыть диалог"""
        conversation = self.get_object()
        conversation.is_active = False
        conversation.save()
        return Response({'status': 'conversation closed'})


class AIMessageViewSet(viewsets.ModelViewSet):
    """API для сообщений AI"""
    queryset = AIMessage.objects.all()
    serializer_class = AIMessageSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['conversation', 'role']
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Пользователь видит только сообщения из своих диалогов
        if self.request.user.is_authenticated:
            queryset = queryset.filter(conversation__user=self.request.user)
        
        return queryset.order_by('sequence_number')


class AISystemPromptViewSet(viewsets.ModelViewSet):
    """API для системных промптов"""
    queryset = AISystemPrompt.objects.all()
    serializer_class = AISystemPromptSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['category', 'is_active', 'is_default']
    
    @action(detail=False, methods=['get'])
    def default(self, request):
        """Получить промпт по умолчанию"""
        prompt = AISystemPrompt.objects.filter(
            is_active=True,
            is_default=True
        ).first()
        
        if prompt:
            serializer = self.get_serializer(prompt)
            return Response(serializer.data)
        else:
            return Response({'detail': 'Промпт по умолчанию не найден'}, 
                          status=status.HTTP_404_NOT_FOUND)


class AIModelConfigurationViewSet(viewsets.ModelViewSet):
    """API для конфигураций AI моделей"""
    queryset = AIModelConfiguration.objects.all()
    serializer_class = AIModelConfigurationSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['model_type', 'provider', 'is_active', 'is_default']
    
    @action(detail=False, methods=['get'])
    def default(self, request):
        """Получить модели по умолчанию по типам"""
        chat_model = AIModelConfiguration.objects.filter(
            model_type='chat',
            is_active=True,
            is_default=True
        ).first()
        
        embedding_model = AIModelConfiguration.objects.filter(
            model_type='embedding',
            is_active=True,
            is_default=True
        ).first()
        
        result = {}
        if chat_model:
            result['chat'] = self.get_serializer(chat_model).data
        if embedding_model:
            result['embedding'] = self.get_serializer(embedding_model).data
        
        return Response(result)


class AskQuestionAPIView(generics.CreateAPIView):
    """API для вопроса AI помощнику"""
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser]
    serializer_class = AskQuestionSerializer
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        data = serializer.validated_data
        question = data['question']
        conversation_id = data.get('conversation_id')
        use_rag = data.get('use_rag', True)
        
        try:
            assistant = AIAssistant()
            
            # Метаданные запроса
            request_meta = {
                'ip_address': request.META.get('REMOTE_ADDR'),
                'user_agent': request.META.get('HTTP_USER_AGENT', '')
            }
            
            # Задаем вопрос
            result = assistant.ask_question(
                question=question,
                user=request.user,
                conversation_id=conversation_id,
                use_rag=use_rag,
                request_meta=request_meta
            )
            
            return Response({
                'success': True,
                **result
            })
            
        except Exception as e:
            return Response({
                'success': False,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class RAGSearchAPIView(generics.GenericAPIView):
    """API для RAG поиска"""
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser]
    serializer_class = RAGSearchSerializer
    
    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        data = serializer.validated_data
        query = data['query']
        k = data.get('k', 5)
        threshold = data.get('threshold', 0.5)
        filter_document_ids = data.get('filter_document_ids')
        
        try:
            vector_search = VectorSearchService()
            results = vector_search.search(
                query=query,
                k=k,
                threshold=threshold,
                filter_document_ids=filter_document_ids
            )
            
            # Форматируем результаты
            formatted_results = []
            for result in results:
                formatted_results.append({
                    'document_id': result['document_id'],
                    'document_title': result['document_title'],
                    'chunk_index': result['chunk_index'],
                    'text': result['text'],
                    'similarity': result['similarity'],
                    'metadata': result['metadata']
                })
            
            return Response({
                'success': True,
                'query': query,
                'results': formatted_results,
                'count': len(formatted_results)
            })
            
        except Exception as e:
            return Response({
                'success': False,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class ClassifyQueryAPIView(generics.GenericAPIView):
    """API для классификации запроса"""
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser]
    serializer_class = QueryClassificationSerializer
    
    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        query = serializer.validated_data['query']
        
        try:
            deepseek_client = DeepSeekClient()
            classification = deepseek_client.classify_query(query)
            
            return Response({
                'success': True,
                'query': query,
                'classification': classification
            })
            
        except Exception as e:
            return Response({
                'success': False,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class TestConnectionAPIView(generics.GenericAPIView):
    """API для тестирования подключения к AI сервисам"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        try:
            assistant = AIAssistant()
            test_results = assistant.test_connection()
            
            return Response({
                'success': True,
                'results': test_results
            })
            
        except Exception as e:
            return Response({
                'success': False,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class AIStatisticsAPIView(generics.GenericAPIView):
    """API для статистики AI помощника"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        try:
            user = request.user
            
            # Общая статистика
            total_queries = AIQuery.objects.filter(user=user).count()
            successful_queries = AIQuery.objects.filter(
                user=user, 
                is_successful=True
            ).count()
            
            # Статистика по типам запросов
            query_types = AIQuery.objects.filter(
                user=user
            ).values('query_type').annotate(
                count=Count('id'),
                avg_response_time=Avg('response_time'),
                avg_tokens=Avg('tokens_used'),
                avg_rating=Avg('user_feedback')
            )
            
            # Средняя оценка пользователя
            avg_rating = AIQuery.objects.filter(
                user=user,
                user_feedback__isnull=False
            ).aggregate(avg=Avg('user_feedback'))['avg'] or 0
            
            # Активные диалоги
            active_conversations = AIConversation.objects.filter(
                user=user,
                is_active=True
            ).count()
            
            # Использование токенов
            total_tokens = AIQuery.objects.filter(
                user=user,
                is_successful=True
            ).aggregate(total=Sum('tokens_used'))['total'] or 0
            
            return Response({
                'success': True,
                'statistics': {
                    'total_queries': total_queries,
                    'successful_queries': successful_queries,
                    'success_rate': round((successful_queries / total_queries * 100) if total_queries > 0 else 0, 1),
                    'average_rating': round(avg_rating, 1),
                    'active_conversations': active_conversations,
                    'total_tokens': total_tokens,
                    'query_types': list(query_types)
                }
            })
            
        except Exception as e:
            return Response({
                'success': False,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class SystemInfoAPIView(generics.GenericAPIView):
    """API для получения системной информации"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        try:
            # Информация о векторном индексе
            vector_search = VectorSearchService()
            index_stats = vector_search.get_index_stats()
            
            # Информация о моделях
            chat_model = AIModelConfiguration.objects.filter(
                model_type='chat',
                is_active=True,
                is_default=True
            ).first()
            
            embedding_model = AIModelConfiguration.objects.filter(
                model_type='embedding',
                is_active=True,
                is_default=True
            ).first()
            
            # Системный промпт
            system_prompt = AISystemPrompt.objects.filter(
                is_active=True,
                is_default=True
            ).first()
            
            return Response({
                'success': True,
                'system_info': {
                    'vector_index': index_stats,
                    'chat_model': chat_model.name if chat_model else 'Не настроена',
                    'embedding_model': embedding_model.name if embedding_model else 'Не настроена',
                    'system_prompt': system_prompt.name if system_prompt else 'По умолчанию',
                    'rag_enabled': True,
                    'max_context_length': 4000,
                    'similarity_threshold': 0.7
                }
            })
            
        except Exception as e:
            return Response({
                'success': False,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
