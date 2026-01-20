from django.urls import path, include
from rest_framework import routers
from . import api_views

app_name = 'documents_api'

# Маршрутизатор для REST API
router = routers.DefaultRouter()
router.register(r'categories', api_views.DocumentCategoryViewSet)
router.register(r'documents', api_views.DocumentViewSet)
router.register(r'chunks', api_views.DocumentChunkViewSet)

urlpatterns = [
    path('', include(router.urls)),
    
    # Дополнительные API endpoints
    path('search/', api_views.DocumentSearchAPIView.as_view(), name='search'),
    path('upload/', api_views.DocumentUploadAPIView.as_view(), name='upload'),
    path('bulk-upload/', api_views.BulkUploadAPIView.as_view(), name='bulk-upload'),
    path('<int:pk>/download/', api_views.DocumentDownloadAPIView.as_view(), name='download'),
    path('<int:pk>/index/', api_views.IndexDocumentAPIView.as_view(), name='index'),
    path('statistics/', api_views.DocumentStatisticsAPIView.as_view(), name='statistics'),
    path('file-exists/<int:pk>/', api_views.CheckFileExistsAPIView.as_view(), name='file-exists'),
]