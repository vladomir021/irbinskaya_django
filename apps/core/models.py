from django.db import models
from django.utils import timezone


class ProjectInfo(models.Model):
    """Модель для хранения информации о проекте"""
    name = models.CharField('Название проекта', max_length=200, default='Цифровая платформа подстанции')
    version = models.CharField('Версия', max_length=50, default='1.0.0')
    description = models.TextField('Описание', blank=True)
    last_maintenance = models.DateTimeField('Последнее обслуживание', auto_now=True)
    
    # Статистика
    total_documents = models.IntegerField('Всего документов', default=0)
    total_equipment = models.IntegerField('Всего оборудования', default=0)
    indexed_documents = models.IntegerField('Индексировано документов', default=0)
    
    class Meta:
        verbose_name = 'Информация о проекте'
        verbose_name_plural = 'Информация о проекте'
    
    def __str__(self):
        return f'{self.name} v{self.version}'
    
    def update_statistics(self):
        """Обновление статистики проекта"""
        from apps.documents.models import Document
        from apps.equipment.models import Equipment
        
        self.total_documents = Document.objects.count()
        self.total_equipment = Equipment.objects.count()
        self.indexed_documents = Document.objects.filter(is_indexed=True).count()
        self.save()


class SystemLog(models.Model):
    """Модель для системных логов"""
    LOG_LEVELS = [
        ('INFO', 'Информация'),
        ('WARNING', 'Предупреждение'),
        ('ERROR', 'Ошибка'),
        ('DEBUG', 'Отладка'),
    ]
    
    timestamp = models.DateTimeField('Время', default=timezone.now)
    level = models.CharField('Уровень', max_length=10, choices=LOG_LEVELS, default='INFO')
    module = models.CharField('Модуль', max_length=100)
    message = models.TextField('Сообщение')
    user = models.ForeignKey('auth.User', on_delete=models.SET_NULL, null=True, blank=True)
    ip_address = models.GenericIPAddressField('IP адрес', null=True, blank=True)
    
    class Meta:
        verbose_name = 'Системный лог'
        verbose_name_plural = 'Системные логи'
        ordering = ['-timestamp']
    
    def __str__(self):
        return f'{self.timestamp.strftime("%Y-%m-%d %H:%M")} [{self.level}] {self.module}: {self.message[:50]}...'


class Configuration(models.Model):
    """Модель для конфигурационных параметров"""
    key = models.CharField('Ключ', max_length=100, unique=True)
    value = models.TextField('Значение')
    description = models.CharField('Описание', max_length=255, blank=True)
    data_type = models.CharField('Тип данных', max_length=50, default='string')
    is_public = models.BooleanField('Публичный параметр', default=False)
    updated_at = models.DateTimeField('Обновлено', auto_now=True)
    
    class Meta:
        verbose_name = 'Конфигурационный параметр'
        verbose_name_plural = 'Конфигурационные параметры'
    
    def __str__(self):
        return self.key
    
    def get_value(self):
        """Получение значения с учетом типа данных"""
        if self.data_type == 'int':
            return int(self.value)
        elif self.data_type == 'float':
            return float(self.value)
        elif self.data_type == 'bool':
            return self.value.lower() == 'true'
        elif self.data_type == 'json':
            import json
            return json.loads(self.value)
        else:
            return self.value