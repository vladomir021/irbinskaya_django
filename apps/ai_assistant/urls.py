from django.urls import path
from . import views

app_name = 'ai_assistant'

urlpatterns = [
    # Основные страницы
    path('', views.AssistantView.as_view(), name='assistant'),
    path('conversation/<int:pk>/', views.ConversationDetailView.as_view(), name='conversation_detail'),
    path('history/', views.QueryHistoryView.as_view(), name='query_history'),
    
    # API endpoints
    path('api/ask/', views.ask_question, name='ask_question'),
    path('api/conversation/start/', views.start_conversation, name='start_conversation'),
    path('api/conversation/<int:conversation_id>/', views.get_conversation, name='get_conversation'),
    path('api/conversation/<int:conversation_id>/close/', views.close_conversation, name='close_conversation'),
    path('api/conversations/', views.get_conversations, name='get_conversations'),
    path('api/feedback/<int:query_id>/', views.provide_feedback, name='provide_feedback'),
    path('api/test/', views.test_connection, name='test_connection'),
    path('api/statistics/', views.statistics, name='statistics'),
    
    # Системные
    path('health/', views.health_check, name='health_check'),
]