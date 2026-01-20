from rest_framework import serializers
from .models import Equipment, EquipmentType, EquipmentParameter, MaintenanceRecord
from apps.documents.serializers import DocumentListSerializer


class EquipmentTypeSerializer(serializers.ModelSerializer):
    """Сериализатор для типов оборудования"""
    equipment_count = serializers.IntegerField(source='equipment.count', read_only=True)
    full_path = serializers.CharField(source='get_full_path', read_only=True)
    
    class Meta:
        model = EquipmentType
        fields = [
            'id', 'name', 'slug', 'description', 'icon', 'parent',
            'order', 'default_voltage', 'default_power',
            'equipment_count', 'full_path'
        ]
        read_only_fields = ['slug']


class EquipmentParameterSerializer(serializers.ModelSerializer):
    """Сериализатор для параметров оборудования"""
    typed_value = serializers.SerializerMethodField()
    choices_list = serializers.SerializerMethodField()
    
    class Meta:
        model = EquipmentParameter
        fields = [
            'id', 'name', 'key', 'value', 'typed_value',
            'parameter_type', 'unit', 'description',
            'is_important', 'order', 'choices', 'choices_list'
        ]
        read_only_fields = ['equipment']
    
    def get_typed_value(self, obj):
        return obj.get_typed_value()
    
    def get_choices_list(self, obj):
        return obj.get_choices_list()


class EquipmentSerializer(serializers.ModelSerializer):
    """Сериализатор для оборудования"""
    equipment_type = EquipmentTypeSerializer(read_only=True)
    equipment_type_id = serializers.PrimaryKeyRelatedField(
        queryset=EquipmentType.objects.all(),
        source='equipment_type',
        write_only=True,
        required=False,
        allow_null=True
    )
    
    backup_equipment = serializers.StringRelatedField(read_only=True)
    backup_equipment_id = serializers.PrimaryKeyRelatedField(
        queryset=Equipment.objects.all(),
        source='backup_equipment',
        write_only=True,
        required=False,
        allow_null=True
    )
    
    created_by = serializers.StringRelatedField(read_only=True)
    updated_by = serializers.StringRelatedField(read_only=True)
    
    full_location = serializers.CharField(source='get_full_location', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    status_class = serializers.CharField(source='get_status_display_class', read_only=True)
    needs_maintenance = serializers.BooleanField(source='needs_maintenance', read_only=True)
    documents_count = serializers.IntegerField(source='get_documents_count', read_only=True)
    
    # Вложенные сериализаторы
    parameters = EquipmentParameterSerializer(many=True, read_only=True)
    important_parameters_list = serializers.SerializerMethodField()
    
    class Meta:
        model = Equipment
        fields = [
            'id', 'name', 'inventory_number', 'serial_number',
            'equipment_type', 'equipment_type_id',
            'voltage', 'power', 'current', 'frequency',
            'manufacturer', 'manufacturer_country', 'production_year',
            'installation_date', 'commissioning_date',
            'bay', 'cell', 'position', 'full_location',
            'status', 'status_display', 'status_class',
            'is_active', 'description', 'technical_data', 'important_parameters',
            'important_parameters_list',
            'backup_equipment', 'backup_equipment_id',
            'last_maintenance', 'next_maintenance', 'maintenance_interval',
            'needs_maintenance',
            'parameters', 'documents_count',
            'created_by', 'updated_by', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'created_by', 'updated_by', 'created_at', 'updated_at',
            'last_maintenance', 'next_maintenance', 'needs_maintenance'
        ]
    
    def get_important_parameters_list(self, obj):
        """Получить список важных параметров как словарь"""
        if obj.important_parameters and isinstance(obj.important_parameters, dict):
            return obj.important_parameters
        return {}
    
    def validate_inventory_number(self, value):
        """Проверка уникальности инвентарного номера"""
        if self.instance and self.instance.inventory_number == value:
            return value
        
        if Equipment.objects.filter(inventory_number=value).exists():
            raise serializers.ValidationError('Оборудование с таким инвентарным номером уже существует')
        
        return value
    
    def create(self, validated_data):
        """Создание оборудования с пользователем"""
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            validated_data['created_by'] = request.user
            validated_data['updated_by'] = request.user
        return super().create(validated_data)
    
    def update(self, instance, validated_data):
        """Обновление оборудования с пользователем"""
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            validated_data['updated_by'] = request.user
        return super().update(instance, validated_data)


class EquipmentListSerializer(serializers.ModelSerializer):
    """Упрощенный сериализатор для списка оборудования"""
    equipment_type_name = serializers.CharField(source='equipment_type.name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    status_class = serializers.CharField(source='get_status_display_class', read_only=True)
    full_location = serializers.CharField(source='get_full_location', read_only=True)
    needs_maintenance = serializers.BooleanField(source='needs_maintenance', read_only=True)
    
    class Meta:
        model = Equipment
        fields = [
            'id', 'name', 'inventory_number',
            'equipment_type_name', 'voltage', 'power',
            'bay', 'cell', 'position', 'full_location',
            'status', 'status_display', 'status_class',
            'is_active', 'needs_maintenance',
            'last_maintenance', 'next_maintenance',
            'created_at'
        ]


class MaintenanceRecordSerializer(serializers.ModelSerializer):
    """Сериализатор для записей ТО"""
    equipment_name = serializers.CharField(source='equipment.name', read_only=True)
    equipment_inventory_number = serializers.CharField(source='equipment.inventory_number', read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    documents = DocumentListSerializer(many=True, read_only=True)
    
    class Meta:
        model = MaintenanceRecord
        fields = [
            'id', 'equipment', 'equipment_name', 'equipment_inventory_number',
            'maintenance_type', 'date', 'next_date',
            'performed_by', 'department', 'description', 'results',
            'replaced_parts', 'labor_hours', 'cost',
            'documents', 'created_by', 'created_by_name',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['created_by', 'created_at', 'updated_at']
    
    def create(self, validated_data):
        """Создание записи ТО с пользователем"""
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            validated_data['created_by'] = request.user
        return super().create(validated_data)


class EquipmentStatisticsSerializer(serializers.Serializer):
    """Сериализатор для статистики оборудования"""
    total = serializers.IntegerField()
    by_status = serializers.DictField()
    by_type = serializers.ListField()
    needs_maintenance = serializers.IntegerField()
    recently_installed = serializers.IntegerField()
    by_bay = serializers.ListField()