from django.db.models.signals import post_save, post_delete, pre_save
from django.dispatch import receiver
from django.db import transaction
from django.utils import timezone

from .models import Document, DocumentCategory
from apps.core.models import SystemLog


@receiver(pre_save, sender=Document)
def document_pre_save(sender, instance, **kwargs):
    """Обработка перед сохранением документа"""
    # Логирование изменения документа
    if instance.pk:
        try:
            old_doc = Document.objects.get(pk=instance.pk)
            changes = []
            
            if old_doc.title != instance.title:
                changes.append(f'Название: {old_doc.title} -> {instance.title}')
            if old_doc.doc_number != instance.doc_number:
                changes.append(f'Номер: {old_doc.doc_number} -> {instance.doc_number}')
            if old_doc.file != instance.file:
                changes.append('Файл изменен')
            if old_doc.external_path != instance.external_path:
                changes.append('Внешний путь изменен')
            
            if changes:
                SystemLog.objects.create(
                    level='INFO',
                    module='documents',
                    message=f'Документ изменен: {instance.title}. Изменения: {", ".join(changes)}',
                    user=instance.uploaded_by
                )
        except Document.DoesNotExist:
            pass


@receiver(post_save, sender=Document)
def document_post_save(sender, instance, created, **kwargs):
    """Обработка после сохранения документа"""
    if created:
        # Логирование создания нового документа
        SystemLog.objects.create(
            level='INFO',
            module='documents',
            message=f'Создан новый документ: {instance.title} (ID: {instance.id})',
            user=instance.uploaded_by
        )
    
    # Автоматическая пометка для переиндексации при изменении файла
    if not created and instance.file and hasattr(instance.file, 'path'):
        # Проверяем, изменился ли файл
        try:
            old_doc = Document.objects.get(pk=instance.pk)
            if old_doc.file != instance.file:
                instance.needs_reindex = True
                instance.is_indexed = False
                
                # Сохраняем без повторного вызова сигналов
                Document.objects.filter(pk=instance.pk).update(
                    needs_reindex=True,
                    is_indexed=False
                )
                
                SystemLog.objects.create(
                    level='INFO',
                    module='documents',
                    message=f'Документ помечен для переиндексации: {instance.title}',
                    user=instance.uploaded_by
                )
        except Document.DoesNotExist:
            pass


@receiver(post_delete, sender=Document)
def document_post_delete(sender, instance, **kwargs):
    """Обработка после удаления документа"""
    # Логирование удаления
    SystemLog.objects.create(
        level='WARNING',
        module='documents',
        message=f'Документ удален: {instance.title} (ID: {instance.id})'
    )
    
    # Здесь можно добавить очистку связанных данных
    # Например, удаление файлов, эмбеддингов и т.д.


@receiver(post_save, sender=DocumentCategory)
def category_post_save(sender, instance, created, **kwargs):
    """Обработка после сохранения категории"""
    if created:
        SystemLog.objects.create(
            level='INFO',
            module='documents',
            message=f'Создана новая категория: {instance.name}'
        )