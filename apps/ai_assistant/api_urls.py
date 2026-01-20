from django.urls import path, include
from rest_framework import routers
from . import api_views

app_name = 'ai_assistant_api'

# Маршрутизатор для REST API
router = routers.DefaultRouter()
router.register(r'queries', api_views.AIQueryViewSet)
router.register(r'conversations', api_views.AIConversationViewSet)
router.register(r'messages', api_views.AIMessageViewSet)
router.register(r'prompts', api_views.AISystemPromptViewSet)
router.register(r'models', api_views.AIModelConfigurationViewSet)

urlpatterns = [
    path('', include(router.urls)),
    
    # Дополнительные API endpoints
    path('ask/', api_views.AskQuestionAPIView.as_view(), name='ask'),
    path('rag-search/', api_views.RAGSearchAPIView.as_view(), name='rag-search'),
    path('classify-query/', api_views.ClassifyQueryAPIView.as_view(), name='classify-query'),
    path('test-connection/', api_views.TestConnectionAPIView.as_view(), name='test-connection'),
    path('statistics/', api_views.AIStatisticsAPIView.as_view(), name='statistics'),
    path('system-info/', api_views.SystemInfoAPIView.as_view(), name='system-info'),
]