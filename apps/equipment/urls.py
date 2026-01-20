from django.urls import path
from . import views

app_name = 'equipment'

urlpatterns = [
    path('', views.EquipmentListView.as_view(), name='list'),
    path('create/', views.EquipmentCreateView.as_view(), name='create'),
    path('<int:pk>/', views.EquipmentDetailView.as_view(), name='detail'),
    path('<int:pk>/edit/', views.EquipmentUpdateView.as_view(), name='edit'),
    path('<int:pk>/delete/', views.EquipmentDeleteView.as_view(), name='delete'),
    path('<int:pk>/update-maintenance/', views.update_maintenance, name='update_maintenance'),
    path('<int:pk>/documents/', views.equipment_documents, name='documents'),
    path('statistics/', views.equipment_statistics, name='statistics'),
]