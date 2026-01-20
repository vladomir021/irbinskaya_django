from django.urls import path
from . import views

app_name = 'documents'

urlpatterns = [
    # Основные маршруты

    path('upload/', views.DocumentCreateView.as_view(), name='upload'),
    path('', views.DocumentListView.as_view(), name='list'),
    path('add/', views.DocumentCreateView.as_view(), name='add'),
    path('<int:pk>/', views.DocumentDetailView.as_view(), name='detail'),
    path('<int:pk>/edit/', views.DocumentUpdateView.as_view(), name='edit'),
    path('<int:pk>/delete/', views.DocumentDeleteView.as_view(), name='delete'),
    
    # Действия с документами
    path('<int:pk>/download/', views.download_document, name='download'),
    path('<int:pk>/reindex/', views.mark_for_reindex, name='reindex'),
    path('<int:pk>/index/', views.index_document, name='index'),
    path('<int:pk>/analyze/', views.analyze_document, name='analyze'),
    path('analyze-text/', views.analyze_file, name='analyze_file'),
    
    
    # API маршруты (будут дополнены REST API)
    path('statistics/', views.document_statistics, name='statistics'),
]
