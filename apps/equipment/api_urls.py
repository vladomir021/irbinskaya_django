from django.urls import path, include
from rest_framework import routers
from . import api_views

app_name = 'equipment_api'

# Маршрутизатор для REST API
router = routers.DefaultRouter()
router.register(r'types', api_views.EquipmentTypeViewSet)
router.register(r'equipment', api_views.EquipmentViewSet)
router.register(r'parameters', api_views.EquipmentParameterViewSet)
router.register(r'maintenance', api_views.MaintenanceRecordViewSet)

urlpatterns = [
    path('', include(router.urls)),
    
    # Дополнительные API endpoints
    path('statistics/', api_views.EquipmentStatisticsAPIView.as_view(), name='statistics'),
    path('search/', api_views.EquipmentSearchAPIView.as_view(), name='search'),
    path('by-bay/', api_views.EquipmentByBayAPIView.as_view(), name='by-bay'),
    path('by-type/', api_views.EquipmentByTypeAPIView.as_view(), name='by-type'),
    path('needs-maintenance/', api_views.NeedsMaintenanceAPIView.as_view(), name='needs-maintenance'),
    path('<int:pk>/documents/', api_views.EquipmentDocumentsAPIView.as_view(), name='documents'),
    path('<int:pk>/maintenance-history/', api_views.EquipmentMaintenanceHistoryAPIView.as_view(), name='maintenance-history'),
]