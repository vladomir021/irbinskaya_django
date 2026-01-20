from rest_framework import viewsets, status, generics
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.shortcuts import get_object_or_404
from django.db.models import Q, Count
from datetime import date, timedelta

from .models import Equipment, EquipmentType, EquipmentParameter, MaintenanceRecord
from .serializers import (
    EquipmentSerializer, EquipmentTypeSerializer, EquipmentParameterSerializer,
    MaintenanceRecordSerializer, EquipmentListSerializer, EquipmentStatisticsSerializer
)
from .filters import EquipmentFilter
from apps.documents.models import Document


class EquipmentTypeViewSet(viewsets.ModelViewSet):
    """API для типов оборудования"""
    queryset = EquipmentType.objects.all()
    serializer_class = EquipmentTypeSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['parent']
    search_fields = ['name', 'description']
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Поддержка древовидной структуры
        parent_id = self.request.query_params.get('parent_id')
        if parent_id:
            if parent_id == 'null':
                queryset = queryset.filter(parent__isnull=True)
            else:
                queryset = queryset.filter(parent_id=parent_id)
        
        return queryset
    
    @action(detail=True, methods=['get'])
    def equipment(self, request, pk=None):
        """Получить оборудование данного типа"""
        equipment_type = self.get_object()
        equipment = equipment_type.equipment.filter(is_active=True)
        serializer = EquipmentListSerializer(equipment, many=True)
        return Response(serializer.data)


class EquipmentViewSet(viewsets.ModelViewSet):
    """API для оборудования"""
    queryset = Equipment.objects.filter(is_active=True)
    serializer_class = EquipmentSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_class = EquipmentFilter
    search_fields = [
        'name', 'inventory_number', 'serial_number',
        'manufacturer', 'description'
    ]
    
    def get_serializer_class(self):
        if self.action == 'list':
            return EquipmentListSerializer
        return EquipmentSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset().select_related(
            'equipment_type', 'backup_equipment', 'created_by', 'updated_by'
        ).prefetch_related('parameters')
        
        # Фильтрация по статусу
        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        # Фильтрация по наличию ТО
        needs_maintenance = self.request.query_params.get('needs_maintenance')
        if needs_maintenance == 'true':
            today = date.today()
            queryset = queryset.filter(
                Q(next_maintenance__lte=today) | Q(next_maintenance__isnull=True),
                status__in=['operational', 'reserve']
            )
        
        return queryset
    
    def perform_create(self, serializer):
        serializer.save(
            created_by=self.request.user,
            updated_by=self.request.user
        )
    
    def perform_update(self, serializer):
        serializer.save(updated_by=self.request.user)
    
    @action(detail=True, methods=['get'])
    def parameters(self, request, pk=None):
        """Получить параметры оборудования"""
        equipment = self.get_object()
        parameters = equipment.parameters.all()
        serializer = EquipmentParameterSerializer(parameters, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def documents(self, request, pk=None):
        """Получить документы оборудования"""
        equipment = self.get_object()
        documents = Document.objects.filter(equipment=equipment).values(
            'id', 'title', 'doc_number', 'doc_type', 'upload_date', 'is_indexed'
        )
        return Response(list(documents))
    
    @action(detail=True, methods=['get'])
    def maintenance_history(self, request, pk=None):
        """Получить историю ТО оборудования"""
        equipment = self.get_object()
        records = equipment.maintenance_records.all().order_by('-date')
        serializer = MaintenanceRecordSerializer(records, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def add_maintenance(self, request, pk=None):
        """Добавить запись ТО"""
        equipment = self.get_object()
        
        serializer = MaintenanceRecordSerializer(
            data=request.data,
            context={'request': request}
        )
        
        if serializer.is_valid():
            serializer.save(equipment=equipment)
            
            # Обновляем даты в оборудовании
            if serializer.validated_data.get('next_date'):
                equipment.last_maintenance = serializer.validated_data['date']
                equipment.next_maintenance = serializer.validated_data['next_date']
                equipment.save(update_fields=['last_maintenance', 'next_maintenance'])
            
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class EquipmentParameterViewSet(viewsets.ModelViewSet):
    """API для параметров оборудования"""
    queryset = EquipmentParameter.objects.all()
    serializer_class = EquipmentParameterSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['equipment', 'parameter_type', 'is_important']
    
    def perform_create(self, serializer):
        equipment_id = self.request.data.get('equipment')
        if equipment_id:
            equipment = get_object_or_404(Equipment, id=equipment_id)
            serializer.save(equipment=equipment)
        else:
            serializer.save()


class MaintenanceRecordViewSet(viewsets.ModelViewSet):
    """API для записей ТО"""
    queryset = MaintenanceRecord.objects.all()
    serializer_class = MaintenanceRecordSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['equipment', 'maintenance_type', 'date']
    
    def get_queryset(self):
        queryset = super().get_queryset().select_related(
            'equipment', 'created_by'
        ).prefetch_related('documents')
        
        # Фильтрация по дате
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        
        if date_from:
            queryset = queryset.filter(date__gte=date_from)
        if date_to:
            queryset = queryset.filter(date__lte=date_to)
        
        return queryset
    
    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class EquipmentStatisticsAPIView(generics.GenericAPIView):
    """API для статистики оборудования"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        # Базовая статистика
        total = Equipment.objects.filter(is_active=True).count()
        
        # По статусам
        by_status = {}
        for status_code, status_name in Equipment.STATUS_CHOICES:
            count = Equipment.objects.filter(
                status=status_code, is_active=True
            ).count()
            if count > 0:
                by_status[status_code] = {
                    'name': status_name,
                    'count': count,
                    'percentage': round((count / total * 100), 1) if total > 0 else 0
                }
        
        # По типам
        by_type = Equipment.objects.filter(
            is_active=True, equipment_type__isnull=False
        ).values('equipment_type__name').annotate(
            count=Count('id')
        ).order_by('-count')[:10]
        
        # Требует ТО
        today = date.today()
        needs_maintenance = Equipment.objects.filter(
            Q(next_maintenance__lte=today) | Q(next_maintenance__isnull=True),
            is_active=True,
            status__in=['operational', 'reserve']
        ).count()
        
        # Недавно установленное (последние 2 года)
        two_years_ago = date(today.year - 2, today.month, today.day)
        recently_installed = Equipment.objects.filter(
            installation_date__gte=two_years_ago,
            is_active=True
        ).count()
        
        # По КРУ
        by_bay = Equipment.objects.filter(
            is_active=True, bay__isnull=False
        ).values('bay').annotate(
            count=Count('id')
        ).order_by('-count')[:10]
        
        stats = {
            'total': total,
            'by_status': by_status,
            'by_type': list(by_type),
            'needs_maintenance': needs_maintenance,
            'recently_installed': recently_installed,
            'by_bay': list(by_bay)
        }
        
        serializer = EquipmentStatisticsSerializer(stats)
        return Response(serializer.data)


class EquipmentSearchAPIView(generics.ListAPIView):
    """API для поиска оборудования"""
    serializer_class = EquipmentListSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        queryset = Equipment.objects.filter(is_active=True).select_related('equipment_type')
        
        search_query = self.request.query_params.get('q')
        if search_query:
            queryset = queryset.filter(
                Q(name__icontains=search_query) |
                Q(inventory_number__icontains=search_query) |
                Q(serial_number__icontains=search_query) |
                Q(manufacturer__icontains=search_query) |
                Q(description__icontains=search_query)
            )
        
        # Дополнительные фильтры
        equipment_type = self.request.query_params.get('type')
        if equipment_type:
            queryset = queryset.filter(equipment_type_id=equipment_type)
        
        status = self.request.query_params.get('status')
        if status:
            queryset = queryset.filter(status=status)
        
        bay = self.request.query_params.get('bay')
        if bay:
            queryset = queryset.filter(bay=bay)
        
        # Сортировка
        sort_by = self.request.query_params.get('sort', 'bay')
        if sort_by in ['name', 'inventory_number', 'bay', 'cell', 'position', 'status', 'installation_date']:
            if sort_by.startswith('-'):
                field = sort_by[1:]
                queryset = queryset.order_by(f'-{field}')
            else:
                queryset = queryset.order_by(sort_by)
        
        return queryset
    
    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        
        # Пагинация
        limit = int(request.query_params.get('limit', 20))
        offset = int(request.query_params.get('offset', 0))
        
        total = queryset.count()
        queryset = queryset[offset:offset + limit]
        
        serializer = self.get_serializer(queryset, many=True)
        
        return Response({
            'count': total,
            'next': offset + limit < total,
            'previous': offset > 0,
            'results': serializer.data
        })


class EquipmentByBayAPIView(generics.GenericAPIView):
    """API для получения оборудования по КРУ"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        bays = Equipment.objects.filter(
            is_active=True, bay__isnull=False
        ).values_list('bay', flat=True).distinct().order_by('bay')
        
        result = []
        for bay in bays:
            equipment_count = Equipment.objects.filter(bay=bay, is_active=True).count()
            
            # Статусы оборудования в этом КРУ
            status_counts = {}
            for status_code, status_name in Equipment.STATUS_CHOICES:
                count = Equipment.objects.filter(
                    bay=bay, status=status_code, is_active=True
                ).count()
                if count > 0:
                    status_counts[status_code] = {
                        'name': status_name,
                        'count': count
                    }
            
            result.append({
                'bay': bay,
                'equipment_count': equipment_count,
                'status_counts': status_counts
            })
        
        return Response(result)


class EquipmentByTypeAPIView(generics.GenericAPIView):
    """API для получения оборудования по типам"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        types = EquipmentType.objects.all().order_by('order', 'name')
        
        result = []
        for equipment_type in types:
            equipment_count = equipment_type.equipment.filter(is_active=True).count()
            
            if equipment_count > 0:
                result.append({
                    'id': equipment_type.id,
                    'name': equipment_type.name,
                    'equipment_count': equipment_count,
                    'description': equipment_type.description
                })
        
        return Response(result)


class NeedsMaintenanceAPIView(generics.ListAPIView):
    """API для оборудования, требующего ТО"""
    serializer_class = EquipmentListSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        today = date.today()
        return Equipment.objects.filter(
            Q(next_maintenance__lte=today) | Q(next_maintenance__isnull=True),
            is_active=True,
            status__in=['operational', 'reserve']
        ).select_related('equipment_type').order_by('next_maintenance')


class EquipmentDocumentsAPIView(generics.GenericAPIView):
    """API для получения документов оборудования"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        equipment = get_object_or_404(Equipment, pk=pk)
        documents = Document.objects.filter(equipment=equipment).values(
            'id', 'title', 'doc_number', 'doc_type', 
            'upload_date', 'is_indexed', 'file_size'
        )
        
        return Response({
            'equipment_id': equipment.id,
            'equipment_name': equipment.name,
            'documents_count': documents.count(),
            'documents': list(documents)
        })


class EquipmentMaintenanceHistoryAPIView(generics.GenericAPIView):
    """API для истории ТО оборудования"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        equipment = get_object_or_404(Equipment, pk=pk)
        records = MaintenanceRecord.objects.filter(
            equipment=equipment
        ).order_by('-date')
        
        serializer = MaintenanceRecordSerializer(records, many=True)
        
        return Response({
            'equipment_id': equipment.id,
            'equipment_name': equipment.name,
            'records_count': records.count(),
            'records': serializer.data
        })