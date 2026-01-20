import django_filters
from .models import Equipment, EquipmentType, MaintenanceRecord


class EquipmentFilter(django_filters.FilterSet):
    """Фильтры для оборудования"""
    
    name = django_filters.CharFilter(lookup_expr='icontains', label='Название')
    inventory_number = django_filters.CharFilter(lookup_expr='icontains', label='Инвентарный номер')
    serial_number = django_filters.CharFilter(lookup_expr='icontains', label='Серийный номер')
    manufacturer = django_filters.CharFilter(lookup_expr='icontains', label='Производитель')
    description = django_filters.CharFilter(lookup_expr='icontains', label='Описание')
    
    # Диапазон напряжений
    min_voltage = django_filters.NumberFilter(
        field_name='voltage', 
        lookup_expr='gte',
        label='Минимальное напряжение (кВ)'
    )
    max_voltage = django_filters.NumberFilter(
        field_name='voltage', 
        lookup_expr='lte',
        label='Максимальное напряжение (кВ)'
    )
    
    # Диапазон мощностей
    min_power = django_filters.NumberFilter(
        field_name='power', 
        lookup_expr='gte',
        label='Минимальная мощность (МВА)'
    )
    max_power = django_filters.NumberFilter(
        field_name='power', 
        lookup_expr='lte',
        label='Максимальная мощность (МВА)'
    )
    
    # Диапазон годов выпуска
    min_production_year = django_filters.NumberFilter(
        field_name='production_year',
        lookup_expr='gte',
        label='Минимальный год выпуска'
    )
    max_production_year = django_filters.NumberFilter(
        field_name='production_year',
        lookup_expr='lte',
        label='Максимальный год выпуска'
    )
    
    # Диапазон дат установки
    installation_date_from = django_filters.DateFilter(
        field_name='installation_date', 
        lookup_expr='gte',
        label='Дата установки от'
    )
    installation_date_to = django_filters.DateFilter(
        field_name='installation_date', 
        lookup_expr='lte',
        label='Дата установки до'
    )
    
    # Фильтр по наличию резервного оборудования
    has_backup = django_filters.BooleanFilter(
        field_name='backup_equipment',
        lookup_expr='isnull',
        exclude=True,
        label='Имеет резервное оборудование'
    )
    
    class Meta:
        model = Equipment
        fields = [
            'name', 'inventory_number', 'equipment_type',
            'status', 'bay', 'cell', 'position',
            'manufacturer', 'manufacturer_country'
        ]


class EquipmentTypeFilter(django_filters.FilterSet):
    """Фильтры для типов оборудования"""
    
    name = django_filters.CharFilter(lookup_expr='icontains', label='Название')
    description = django_filters.CharFilter(lookup_expr='icontains', label='Описание')
    
    # Фильтр по наличию родителя
    has_parent = django_filters.BooleanFilter(
        field_name='parent',
        lookup_expr='isnull',
        exclude=True,
        label='Имеет родительский тип'
    )
    
    class Meta:
        model = EquipmentType
        fields = ['name', 'parent']


class MaintenanceRecordFilter(django_filters.FilterSet):
    """Фильтры для записей ТО"""
    
    equipment_name = django_filters.CharFilter(
        field_name='equipment__name',
        lookup_expr='icontains',
        label='Название оборудования'
    )
    
    performed_by = django_filters.CharFilter(lookup_expr='icontains', label='Выполнил')
    department = django_filters.CharFilter(lookup_expr='icontains', label='Подразделение')
    description = django_filters.CharFilter(lookup_expr='icontains', label='Описание работ')
    
    # Диапазон дат
    date_from = django_filters.DateFilter(
        field_name='date', 
        lookup_expr='gte',
        label='Дата от'
    )
    date_to = django_filters.DateFilter(
        field_name='date', 
        lookup_expr='lte',
        label='Дата до'
    )
    
    # Диапазон трудоемкости
    min_labor_hours = django_filters.NumberFilter(
        field_name='labor_hours',
        lookup_expr='gte',
        label='Минимальная трудоемкость (часы)'
    )
    max_labor_hours = django_filters.NumberFilter(
        field_name='labor_hours',
        lookup_expr='lte',
        label='Максимальная трудоемкость (часы)'
    )
    
    # Диапазон стоимости
    min_cost = django_filters.NumberFilter(
        field_name='cost',
        lookup_expr='gte',
        label='Минимальная стоимость (руб.)'
    )
    max_cost = django_filters.NumberFilter(
        field_name='cost',
        lookup_expr='lte',
        label='Максимальная стоимость (руб.)'
    )
    
    class Meta:
        model = MaintenanceRecord
        fields = [
            'equipment', 'maintenance_type', 'date',
            'performed_by', 'department'
        ]