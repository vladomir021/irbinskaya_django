from django.contrib import admin
from django.utils.html import format_html
from .models import AIQuery, AIConversation, AIMessage, AISystemPrompt, AIModelConfiguration


@admin.register(AIQuery)
class AIQueryAdmin(admin.ModelAdmin):
    list_display = [
        'get_short_query', 'user', 'query_type', 'is_successful', 
        'response_time', 'tokens_used', 'created_at'
    ]
    list_filter = ['query_type', 'is_successful', 'created_at', 'user']
    search_fields = ['query_text', 'ai_response', 'user__username']
    readonly_fields = [
        'created_at', 'updated_at', 'response_time', 'tokens_used',
        'ip_address', 'user_agent', 'get_response_preview', 'get_short_query'
    ]
    fieldsets = (
        ('Основная информация', {
            'fields': ('user', 'query_text', 'query_type', 'is_successful')
        }),
        ('Ответ AI', {
            'fields': ('ai_response', 'get_response_preview', 'rag_context', 'used_documents')
        }),
        ('Техническая информация', {
            'fields': ('response_time', 'tokens_used', 'chunk_count')
        }),
        ('Обратная связь', {
            'fields': ('user_feedback', 'feedback_comment'),
            'classes': ('collapse',)
        }),
        ('Системная информация', {
            'fields': ('created_at', 'updated_at', 'ip_address', 'user_agent'),
            'classes': ('collapse',)
        }),
        ('Ошибки', {
            'fields': ('error_message',),
            'classes': ('collapse',)
        }),
    )
    filter_horizontal = ['used_documents']
    
    def get_response_preview(self, obj):
        return obj.get_response_preview()
    get_response_preview.short_description = 'Превью ответа'
    
    def get_short_query(self, obj):
        return obj.get_short_query()
    get_short_query.short_description = 'Запрос'


@admin.register(AIConversation)
class AIConversationAdmin(admin.ModelAdmin):
    list_display = ['title', 'user', 'message_count', 'token_count', 'is_active', 'updated_at']
    list_filter = ['is_active', 'created_at', 'user']
    search_fields = ['title', 'user__username']
    readonly_fields = ['created_at', 'updated_at', 'message_count', 'token_count']
    
    def get_queryset(self):
        return super().get_queryset().prefetch_related('messages')


@admin.register(AIMessage)
class AIMessageAdmin(admin.ModelAdmin):
    list_display = ['conversation', 'role', 'get_content_preview', 'tokens', 'created_at']
    list_filter = ['role', 'created_at', 'conversation']
    search_fields = ['content', 'conversation__title']
    readonly_fields = ['created_at', 'sequence_number']
    filter_horizontal = ['used_documents']
    
    def get_content_preview(self, obj):
        if len(obj.content) > 100:
            return obj.content[:100] + '...'
        return obj.content
    get_content_preview.short_description = 'Содержание'
    
    def get_queryset(self):
        return super().get_queryset().select_related('conversation')


@admin.register(AISystemPrompt)
class AISystemPromptAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'is_active', 'is_default', 'order', 'temperature', 'max_tokens']
    list_filter = ['category', 'is_active', 'is_default']
    search_fields = ['name', 'prompt_text', 'description']
    list_editable = ['order', 'is_active', 'is_default']
    
    def save_model(self, request, obj, form, change):
        # Проверяем уникальность промпта по умолчанию
        if obj.is_default and obj.is_active:
            # Сбрасываем другие промпты по умолчанию
            AISystemPrompt.objects.filter(
                is_default=True, is_active=True
            ).exclude(pk=obj.pk).update(is_default=False)
        super().save_model(request, obj, form, change)


@admin.register(AIModelConfiguration)
class AIModelConfigurationAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'model_type', 'provider', 'model_id', 
        'is_active', 'is_default', 'cost_per_token', 'latency_ms'
    ]
    list_filter = ['model_type', 'provider', 'is_active', 'is_default']
    search_fields = ['name', 'model_id', 'description']
    list_editable = ['is_active', 'is_default']
    
    def save_model(self, request, obj, form, change):
        # Проверяем уникальность модели по умолчанию для данного типа
        if obj.is_default and obj.is_active:
            # Сбрасываем другие модели по умолчанию того же типа
            AIModelConfiguration.objects.filter(
                model_type=obj.model_type, is_default=True, is_active=True
            ).exclude(pk=obj.pk).update(is_default=False)
        super().save_model(request, obj, form, change)