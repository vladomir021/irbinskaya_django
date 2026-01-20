from django.contrib import admin
from django.utils.html import format_html
from .models import EquipmentType, Equipment, EquipmentParameter, MaintenanceRecord


@admin.register(EquipmentType)
class EquipmentTypeAdmin(admin.ModelAdmin):
    list_display = ['name', 'parent', 'order', 'get_equipment_count', 'icon']
    list_filter = ['parent']
    search_fields = ['name', 'description']
    prepopulated_fields = {'slug': ['name']}
    ordering = ['order', 'name']
    
    def get_equipment_count(self, obj):
        return obj.equipment.count()
    get_equipment_count.short_description = 'Оборудования'
    
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "parent":
            kwargs["queryset"] = EquipmentType.objects.exclude(id=request.resolver_match.kwargs.get('object_id', 0))
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


class EquipmentParameterInline(admin.TabularInline):
    """Встроенная админка для параметров оборудования"""
    model = EquipmentParameter
    extra = 1
    fields = ['name', 'key', 'value', 'parameter_type', 'unit', 'is_important', 'order']
    ordering = ['order']


class MaintenanceRecordInline(admin.TabularInline):
    """Встроенная админка для записей ТО"""
    model = MaintenanceRecord
    extra = 0
    fields = ['date', 'maintenance_type', 'performed_by', 'description', 'results']
    readonly_fields = ['created_at']
    ordering = ['-date']


@admin.register(Equipment)
class EquipmentAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'inventory_number', 'equipment_type', 'get_status_display', 
        'voltage', 'power', 'bay', 'cell', 'position', 'is_active'
    ]
    list_filter = [
        'equipment_type', 'status', 'is_active', 'bay', 
        'manufacturer', 'production_year'
    ]
    search_fields = [
        'name', 'inventory_number', 'serial_number', 
        'manufacturer', 'description'
    ]
    readonly_fields = [
        'created_at', 'updated_at', 'created_by', 'updated_by',
        'get_documents_count', 'get_full_location'
    ]
    fieldsets = (
        ('Основная информация', {
            'fields': (
                'name', 'inventory_number', 'serial_number', 
                'equipment_type', 'status', 'is_active'
            )
        }),
        ('Технические характеристики', {
            'fields': (
                'voltage', 'power', 'current', 'frequency',
                'manufacturer', 'manufacturer_country', 'production_year'
            ),
            'classes': ('collapse',)
        }),
        ('Местоположение', {
            'fields': ('bay', 'cell', 'position', 'get_full_location'),
            'classes': ('collapse',)
        }),
        ('Даты', {
            'fields': (
                'installation_date', 'commissioning_date',
                'last_maintenance', 'next_maintenance', 'maintenance_interval'
            ),
            'classes': ('collapse',)
        }),
        ('Дополнительная информация', {
            'fields': ('description', 'technical_data', 'important_parameters'),
            'classes': ('collapse',)
        }),
        ('Резервное оборудование', {
            'fields': ('backup_equipment',),
            'classes': ('collapse',)
        }),
        ('Системная информация', {
            'fields': (
                'created_at', 'updated_at', 'created_by', 'updated_by',
                'get_documents_count'
            ),
            'classes': ('collapse',)
        }),
    )
    inlines = [EquipmentParameterInline, MaintenanceRecordInline]
    
    def get_status_display(self, obj):
        status_classes = {
            'operational': 'success',
            'reserve': 'info',
            'repair': 'warning',
            'decommissioned': 'danger',
            'project': 'secondary',
        }
        color = status_classes.get(obj.status, 'secondary')
        return format_html(
            '<span class="badge badge-{}">{}</span>',
            color, obj.get_status_display()
        )
    get_status_display.short_description = 'Статус'
    
    def get_documents_count(self, obj):
        count = obj.get_documents_count()
        url = f'/admin/documents/document/?equipment__id__exact={obj.id}'
        return format_html('<a href="{}">{} документов</a>', url, count)
    get_documents_count.short_description = 'Документы'
    
    def get_full_location(self, obj):
        return obj.get_full_location()
    get_full_location.short_description = 'Полное местоположение'
    
    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        obj.updated_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(EquipmentParameter)
class EquipmentParameterAdmin(admin.ModelAdmin):
    list_display = ['equipment', 'name', 'key', 'value', 'parameter_type', 'unit', 'is_important']
    list_filter = ['parameter_type', 'unit', 'is_important', 'equipment']
    search_fields = ['name', 'key', 'value', 'equipment__name']
    list_select_related = ['equipment']
    
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "equipment":
            kwargs["queryset"] = Equipment.objects.filter(is_active=True)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


@admin.register(MaintenanceRecord)
class MaintenanceRecordAdmin(admin.ModelAdmin):
    list_display = [
        'equipment', 'date', 'maintenance_type', 'performed_by', 
        'labor_hours', 'cost', 'created_at'
    ]
    list_filter = ['maintenance_type', 'date', 'equipment', 'department']
    search_fields = [
        'equipment__name', 'performed_by', 'department', 
        'description', 'results'
    ]
    readonly_fields = ['created_at', 'updated_at', 'created_by']
    filter_horizontal = ['documents']
    
    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)