from django.contrib import admin
from django.utils.html import format_html
from .models import DocumentCategory, Document, DocumentChunk, VectorStorage
from .forms import DocumentForm

@admin.register(DocumentCategory)
class DocumentCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'category_type', 'parent', 'order', 'get_documents_count', 'created_at']
    list_filter = ['category_type', 'created_at']
    search_fields = ['name', 'description']
    prepopulated_fields = {'slug': ['name']}
    ordering = ['order', 'name']
    
    def get_documents_count(self, obj):
        return obj.get_documents_count()
    get_documents_count.short_description = 'Документов'

    pass

@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    form = DocumentForm  # ДОБАВЬТЕ ЭТУ СТРОКУ
    list_display = ['title', 'doc_number', 'doc_type', 'get_file_path_display', 
                   'file_size_display', 'is_indexed', 'upload_date', 'uploaded_by']
    list_filter = ['doc_type', 'is_indexed', 'upload_date', 'category', 'equipment']
    search_fields = ['title', 'doc_number', 'keywords', 'content']
    readonly_fields = ['file_size', 'file_type', 'upload_date', 'last_opened', 
                      'open_count', 'index_date', 'needs_reindex', 'last_modified']
    fieldsets = (
    ('Основная информация', {
        'fields': ('title', 'doc_number', 'doc_type', 'category', 'equipment')
    }),
    ('Хранение файла', {
        'fields': ('file', 'external_path'),
        'description': 'Укажите либо файл для загрузки, либо путь к внешнему файлу'
    }),
    ('Метаданные', {
        'fields': ('keywords', 'content')
    }),
    ('RAG система', {
        'fields': ('is_indexed', 'index_date', 'chunks_count', 'needs_reindex')
    }),
    ('Техническая информация', {
        'fields': ('file_size', 'file_type', 'uploaded_by', 'upload_date', 
                  'open_count', 'last_opened', 'last_modified'),
        'classes': ('collapse',)
    }),
)
    actions = ['mark_for_reindex', 'update_file_info']
    
    def get_file_path_display(self, obj):
        if obj.external_path:
            return format_html('<span style="color: #0066cc;"><i class="fas fa-external-link-alt"></i> {}</span>', 
                             obj.external_path[:100] + '...' if len(obj.external_path) > 100 else obj.external_path)
        elif obj.file:
            return format_html('<span style="color: #28a745;"><i class="fas fa-database"></i> {}</span>', 
                             obj.file.name)
        return '-'
    get_file_path_display.short_description = 'Путь к файлу'
    
    def file_size_display(self, obj):
        return obj.get_file_size_display()
    file_size_display.short_description = 'Размер'
    
    def mark_for_reindex(self, request, queryset):
        count = queryset.update(needs_reindex=True, is_indexed=False)
        self.message_user(request, f"{count} документов помечено для переиндексации")
    mark_for_reindex.short_description = "Пометить для переиндексации"
    
    def update_file_info(self, request, queryset):
        updated = 0
        for doc in queryset:
            try:
                doc._update_technical_fields()
                doc.save()
                updated += 1
            except Exception as e:
                self.message_user(request, f"Ошибка обновления документа {doc.title}: {str(e)}", level='error')
        self.message_user(request, f"Обновлено {updated} документов")
    update_file_info.short_description = "Обновить информацию о файлах"


@admin.register(DocumentChunk)
class DocumentChunkAdmin(admin.ModelAdmin):
    list_display = ['document', 'chunk_index', 'page_number', 'char_count', 'token_count', 'created_at']
    list_filter = ['document', 'page_number', 'created_at']
    search_fields = ['text', 'document__title']
    readonly_fields = ['created_at']
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False


@admin.register(VectorStorage)
class VectorStorageAdmin(admin.ModelAdmin):
    list_display = ['name', 'storage_type', 'is_active', 'is_default', 
                   'document_count', 'chunk_count', 'index_size_display', 'last_rebuild']
    list_filter = ['storage_type', 'is_active', 'is_default']
    readonly_fields = ['document_count', 'chunk_count', 'index_size', 'last_rebuild']
    actions = ['set_as_default', 'rebuild_index']
    
    def index_size_display(self, obj):
        from apps.core.services.utils import format_file_size
        return format_file_size(obj.index_size)
    index_size_display.short_description = 'Размер индекса'
    
    def set_as_default(self, request, queryset):
        # Сначала сбросим все флаги по умолчанию
        VectorStorage.objects.filter(is_default=True).update(is_default=False)
        # Установим выбранное как default
        count = queryset.update(is_default=True)
        self.message_user(request, f"{count} хранилищ установлено как default")
    set_as_default.short_description = "Установить как хранилище по умолчанию"
    
    def rebuild_index(self, request, queryset):
        self.message_user(request, "Перестройка индекса будет выполнена через команду manage.py", level='info')
    rebuild_index.short_description = "Перестроить индекс"