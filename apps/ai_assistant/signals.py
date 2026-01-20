from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.utils import timezone

from .models import AIQuery, AIConversation, AISystemPrompt, AIModelConfiguration
from apps.core.models import SystemLog


@receiver(post_save, sender=AIQuery)
def ai_query_post_save(sender, instance, created, **kwargs):
    """Обработка после сохранения запроса к AI"""
    if created:
        SystemLog.objects.create(
            level='INFO',
            module='ai_assistant',
            message=f'Создан новый запрос к AI: {instance.get_short_query()}',
            user=instance.user
        )
    elif instance.user_feedback and instance.user_feedback <= 2:
        # Логируем низкие оценки
        SystemLog.objects.create(
            level='WARNING',
            module='ai_assistant',
            message=f'Низкая оценка запроса AI: {instance.get_short_query()} (оценка: {instance.user_feedback})',
            user=instance.user
        )


@receiver(post_save, sender=AIConversation)
def ai_conversation_post_save(sender, instance, created, **kwargs):
    """Обработка после сохранения диалога с AI"""
    if created:
        SystemLog.objects.create(
            level='INFO',
            module='ai_assistant',
            message=f'Начат новый диалог с AI: {instance.title}',
            user=instance.user
        )


@receiver(pre_save, sender=AISystemPrompt)
def ai_system_prompt_pre_save(sender, instance, **kwargs):
    """Обработка перед сохранением системного промпта"""
    if instance.is_default and instance.is_active:
        # Сбрасываем флаг is_default у других активных промптов
        AISystemPrompt.objects.filter(
            is_default=True,
            is_active=True
        ).exclude(pk=instance.pk).update(is_default=False)


@receiver(pre_save, sender=AIModelConfiguration)
def ai_model_configuration_pre_save(sender, instance, **kwargs):
    """Обработка перед сохранением конфигурации модели"""
    if instance.is_default and instance.is_active:
        # Сбрасываем флаг is_default у других активных моделей того же типа
        AIModelConfiguration.objects.filter(
            model_type=instance.model_type,
            is_default=True,
            is_active=True
        ).exclude(pk=instance.pk).update(is_default=False)