from django.db.models.signals import post_save, post_delete, pre_save
from django.dispatch import receiver
from django.utils import timezone

from .models import Equipment, EquipmentType, MaintenanceRecord
from apps.core.models import SystemLog


@receiver(pre_save, sender=Equipment)
def equipment_pre_save(sender, instance, **kwargs):
    """Обработка перед сохранением оборудования"""
    # Автоматическое заполнение технических характеристик из типа
    if instance.equipment_type and not instance.voltage:
        instance.voltage = instance.equipment_type.default_voltage
    if instance.equipment_type and not instance.power:
        instance.power = instance.equipment_type.default_power


@receiver(post_save, sender=Equipment)
def equipment_post_save(sender, instance, created, **kwargs):
    """Обработка после сохранения оборудования"""
    if created:
        SystemLog.objects.create(
            level='INFO',
            module='equipment',
            message=f'Создано новое оборудование: {instance.name} ({instance.inventory_number})',
            user=instance.created_by
        )
    else:
        # Логирование изменений
        try:
            old_equipment = Equipment.objects.get(pk=instance.pk)
            changes = []
            
            if old_equipment.name != instance.name:
                changes.append(f'Название: {old_equipment.name} -> {instance.name}')
            if old_equipment.status != instance.status:
                changes.append(f'Статус: {old_equipment.get_status_display()} -> {instance.get_status_display()}')
            if old_equipment.bay != instance.bay:
                changes.append(f'КРУ: {old_equipment.bay} -> {instance.bay}')
            if old_equipment.cell != instance.cell:
                changes.append(f'Ячейка: {old_equipment.cell} -> {instance.cell}')
            
            if changes:
                SystemLog.objects.create(
                    level='INFO',
                    module='equipment',
                    message=f'Оборудование изменено: {instance.name}. Изменения: {", ".join(changes)}',
                    user=instance.updated_by
                )
        except Equipment.DoesNotExist:
            pass


@receiver(post_delete, sender=Equipment)
def equipment_post_delete(sender, instance, **kwargs):
    """Обработка после удаления оборудования"""
    SystemLog.objects.create(
        level='WARNING',
        module='equipment',
        message=f'Оборудование удалено: {instance.name} ({instance.inventory_number})'
    )


@receiver(post_save, sender=EquipmentType)
def equipment_type_post_save(sender, instance, created, **kwargs):
    """Обработка после сохранения типа оборудования"""
    if created:
        SystemLog.objects.create(
            level='INFO',
            module='equipment',
            message=f'Создан новый тип оборудования: {instance.name}'
        )


@receiver(post_save, sender=MaintenanceRecord)
def maintenance_record_post_save(sender, instance, created, **kwargs):
    """Обработка после сохранения записи ТО"""
    if created:
        SystemLog.objects.create(
            level='INFO',
            module='equipment',
            message=f'Создана запись ТО для оборудования: {instance.equipment.name}',
            user=instance.created_by
        )


@receiver(pre_save, sender=MaintenanceRecord)
def maintenance_record_pre_save(sender, instance, **kwargs):
    """Обработка перед сохранением записи ТО"""
    # Автоматическое заполнение даты следующего ТО если не указана
    if instance.date and not instance.next_date:
        if instance.equipment and instance.equipment.maintenance_interval:
            instance.next_date = instance.date + timezone.timedelta(
                days=instance.equipment.maintenance_interval
            )