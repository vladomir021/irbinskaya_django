from django.contrib import admin
from .models import ProjectInfo, SystemLog, Configuration


@admin.register(ProjectInfo)
class ProjectInfoAdmin(admin.ModelAdmin):
    list_display = ['name', 'version', 'total_documents', 'total_equipment', 'indexed_documents', 'last_maintenance']
    readonly_fields = ['last_maintenance', 'total_documents', 'total_equipment', 'indexed_documents']
    actions = ['update_statistics']
    
    def update_statistics(self, request, queryset):
        for project_info in queryset:
            project_info.update_statistics()
        self.message_user(request, "Статистика обновлена")
    update_statistics.short_description = "Обновить статистику"


@admin.register(SystemLog)
class SystemLogAdmin(admin.ModelAdmin):
    list_display = ['timestamp', 'level', 'module', 'message_short', 'user', 'ip_address']
    list_filter = ['level', 'module', 'timestamp']
    search_fields = ['message', 'module']
    readonly_fields = ['timestamp', 'level', 'module', 'message', 'user', 'ip_address']
    date_hierarchy = 'timestamp'
    
    def message_short(self, obj):
        return obj.message[:100] + '...' if len(obj.message) > 100 else obj.message
    message_short.short_description = 'Сообщение'


@admin.register(Configuration)
class ConfigurationAdmin(admin.ModelAdmin):
    list_display = ['key', 'value_short', 'data_type', 'is_public', 'updated_at']
    list_filter = ['data_type', 'is_public']
    search_fields = ['key', 'description']
    
    def value_short(self, obj):
        return obj.value[:50] + '...' if len(obj.value) > 50 else obj.value
    value_short.short_description = 'Значение'