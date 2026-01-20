from django.apps import AppConfig


class AIAssistantConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.ai_assistant'
    verbose_name = 'AI Помощник'
    
    def ready(self):
        # Import signals
        import apps.ai_assistant.signals