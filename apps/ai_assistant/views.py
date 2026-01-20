from django.shortcuts import render, get_object_or_404
from django.views.generic import TemplateView, ListView, DetailView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse, Http404
from django.views.decorators.http import require_POST, require_GET
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
import json

from .models import AIQuery, AIConversation, AIMessage
from .services.ai_assistant import AIAssistant


class AssistantView(LoginRequiredMixin, TemplateView):
    """Главная страница AI помощника"""
    template_name = 'ai_assistant/assistant.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Получаем активные диалоги пользователя
        conversations = AIConversation.objects.filter(
            user=self.request.user,
            is_active=True
        ).order_by('-updated_at')[:10]
        
        context['conversations'] = conversations
        
        # Статистика
        context['total_queries'] = AIQuery.objects.filter(user=self.request.user).count()
        context['successful_queries'] = AIQuery.objects.filter(
            user=self.request.user, 
            is_successful=True
        ).count()
        
        return context


class ConversationDetailView(LoginRequiredMixin, DetailView):
    """Детальная страница диалога"""
    model = AIConversation
    template_name = 'ai_assistant/conversation_detail.html'
    context_object_name = 'conversation'
    
    def get_queryset(self):
        return AIConversation.objects.filter(user=self.request.user)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['messages'] = self.object.messages.all().order_by('sequence_number')
        return context


class QueryHistoryView(LoginRequiredMixin, ListView):
    """История запросов к AI"""
    model = AIQuery
    template_name = 'ai_assistant/query_history.html'
    context_object_name = 'queries'
    paginate_by = 20
    
    def get_queryset(self):
        return AIQuery.objects.filter(
            user=self.request.user
        ).order_by('-created_at')


@login_required
@require_POST
def ask_question(request):
    """API для вопроса AI помощнику"""
    try:
        data = json.loads(request.body)
        question = data.get('question', '').strip()
        conversation_id = data.get('conversation_id')
        use_rag = data.get('use_rag', True)
        
        if not question:
            return JsonResponse({
                'success': False,
                'error': 'Вопрос не может быть пустым'
            })
        
        # Создаем AI помощника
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
        
        return JsonResponse({
            'success': True,
            **result
        })
        
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Неверный формат JSON'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


@login_required
@require_POST
def start_conversation(request):
    """API для начала нового диалога"""
    try:
        data = json.loads(request.body)
        title = data.get('title', '').strip()
        
        assistant = AIAssistant()
        conversation = assistant.start_conversation(request.user, title)
        
        return JsonResponse({
            'success': True,
            'conversation_id': conversation.id,
            'title': conversation.title,
            'created_at': conversation.created_at.isoformat()
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


@login_required
@require_GET
def get_conversation(request, conversation_id):
    """API для получения диалога"""
    try:
        conversation = get_object_or_404(
            AIConversation, 
            id=conversation_id, 
            user=request.user
        )
        
        assistant = AIAssistant()
        messages = assistant.get_conversation_history(conversation_id)
        
        return JsonResponse({
            'success': True,
            'conversation': {
                'id': conversation.id,
                'title': conversation.title,
                'message_count': conversation.message_count,
                'token_count': conversation.token_count,
                'created_at': conversation.created_at.isoformat(),
                'updated_at': conversation.updated_at.isoformat(),
                'is_active': conversation.is_active
            },
            'messages': messages
        })
        
    except Http404:
        return JsonResponse({
            'success': False,
            'error': 'Диалог не найден'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


@login_required
@require_POST
def close_conversation(request, conversation_id):
    """API для закрытия диалога"""
    try:
        conversation = get_object_or_404(
            AIConversation, 
            id=conversation_id, 
            user=request.user
        )
        
        conversation.is_active = False
        conversation.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Диалог закрыт'
        })
        
    except Http404:
        return JsonResponse({
            'success': False,
            'error': 'Диалог не найден'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


@login_required
@require_GET
def get_conversations(request):
    """API для получения списка диалогов"""
    try:
        conversations = AIConversation.objects.filter(
            user=request.user,
            is_active=True
        ).order_by('-updated_at')
        
        conversations_data = []
        for conv in conversations:
            conversations_data.append({
                'id': conv.id,
                'title': conv.title,
                'message_count': conv.message_count,
                'token_count': conv.token_count,
                'updated_at': conv.updated_at.isoformat(),
                'preview': conv.messages.last().content[:100] + '...' if conv.messages.exists() else ''
            })
        
        return JsonResponse({
            'success': True,
            'conversations': conversations_data,
            'count': len(conversations_data)
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


@login_required
@require_POST
def provide_feedback(request, query_id):
    """API для предоставления обратной связи по ответу"""
    try:
        data = json.loads(request.body)
        rating = data.get('rating')
        comment = data.get('comment', '').strip()
        
        if rating not in [1, 2, 3, 4, 5]:
            return JsonResponse({
                'success': False,
                'error': 'Рейтинг должен быть от 1 до 5'
            })
        
        query = get_object_or_404(
            AIQuery, 
            id=query_id, 
            user=request.user
        )
        
        query.user_feedback = rating
        query.feedback_comment = comment
        query.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Спасибо за обратную связь!'
        })
        
    except Http404:
        return JsonResponse({
            'success': False,
            'error': 'Запрос не найден'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


@login_required
@require_GET
def test_connection(request):
    """API для тестирования подключения к AI сервисам"""
    try:
        assistant = AIAssistant()
        test_results = assistant.test_connection()
        
        return JsonResponse({
            'success': True,
            'results': test_results
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


@login_required
@require_GET
def statistics(request):
    """API для статистики AI помощника"""
    try:
        # Общая статистика
        total_queries = AIQuery.objects.filter(user=request.user).count()
        successful_queries = AIQuery.objects.filter(
            user=request.user, 
            is_successful=True
        ).count()
        
        # Статистика по типам запросов
        query_types = AIQuery.objects.filter(
            user=request.user
        ).values('query_type').annotate(
            count=models.Count('id'),
            avg_response_time=models.Avg('response_time'),
            avg_tokens=models.Avg('tokens_used')
        )
        
        # Средняя оценка пользователя
        avg_rating = AIQuery.objects.filter(
            user=request.user,
            user_feedback__isnull=False
        ).aggregate(avg=models.Avg('user_feedback'))['avg'] or 0
        
        # Активные диалоги
        active_conversations = AIConversation.objects.filter(
            user=request.user,
            is_active=True
        ).count()
        
        return JsonResponse({
            'success': True,
            'statistics': {
                'total_queries': total_queries,
                'successful_queries': successful_queries,
                'success_rate': round((successful_queries / total_queries * 100) if total_queries > 0 else 0, 1),
                'average_rating': round(avg_rating, 1),
                'active_conversations': active_conversations,
                'query_types': list(query_types)
            }
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


@csrf_exempt
@require_GET
def health_check(request):
    """Проверка работоспособности AI помощника (публичный endpoint)"""
    try:
        assistant = AIAssistant()
        test_results = assistant.test_connection()
        
        return JsonResponse({
            'status': 'healthy' if test_results['overall'] else 'unhealthy',
            'timestamp': timezone.now().isoformat(),
            'components': {
                'deepseek': test_results['deepseek']['success'] if test_results['deepseek'] else False,
                'embedding_service': test_results['embedding_service']['success'] if test_results['embedding_service'] else False,
                'vector_search': test_results['vector_search']['success'] if test_results['vector_search'] else False,
            }
        })
        
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'error': str(e),
            'timestamp': timezone.now().isoformat()
        })