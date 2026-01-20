from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils.translation import gettext_lazy as _


class EquipmentType(models.Model):
    """Тип оборудования"""
    name = models.CharField('Название типа', max_length=200)
    slug = models.SlugField('URL', unique=True, max_length=200)
    description = models.TextField('Описание', blank=True)
    icon = models.CharField('Иконка FontAwesome', max_length=50, default='fa-cogs')
    parent = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, 
                              related_name='children', verbose_name='Родительский тип')
    order = models.IntegerField('Порядок', default=0)
    
    # Технические параметры по умолчанию для типа
    default_voltage = models.DecimalField('Напряжение по умолчанию (кВ)', max_digits=10, 
                                         decimal_places=2, null=True, blank=True)
    default_power = models.DecimalField('Мощность по умолчанию (МВА)', max_digits=10, 
                                       decimal_places=2, null=True, blank=True)
    
    class Meta:
        verbose_name = 'Тип оборудования'
        verbose_name_plural = 'Типы оборудования'
        ordering = ['order', 'name']
    
    def __str__(self):
        return self.name
    
    def get_full_path(self):
        """Получить полный путь типа с родителями"""
        path = [self.name]
        parent = self.parent
        while parent:
            path.insert(0, parent.name)
            parent = parent.parent
        return ' / '.join(path)


class Equipment(models.Model):
    """Модель оборудования подстанции"""
    
    # Основные поля
    name = models.CharField('Название', max_length=200)
    inventory_number = models.CharField('Инвентарный номер', max_length=100, unique=True)
    serial_number = models.CharField('Серийный номер', max_length=100, blank=True)
    
    # Тип оборудования
    equipment_type = models.ForeignKey(
        EquipmentType,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='Тип оборудования',
        related_name='equipment'
    )
    
    # Технические характеристики
    voltage = models.DecimalField(
        'Номинальное напряжение (кВ)',
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)]
    )
    
    power = models.DecimalField(
        'Номинальная мощность (МВА)',
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)]
    )
    
    current = models.DecimalField(
        'Номинальный ток (А)',
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)]
    )
    
    frequency = models.DecimalField(
        'Частота (Гц)',
        max_digits=5,
        decimal_places=2,
        default=50.0,
        validators=[MinValueValidator(0)]
    )
    
    # Производитель и даты
    manufacturer = models.CharField('Производитель', max_length=200, blank=True)
    manufacturer_country = models.CharField('Страна производителя', max_length=100, blank=True)
    production_year = models.IntegerField(
        'Год выпуска',
        null=True,
        blank=True,
        validators=[MinValueValidator(1900), MaxValueValidator(2100)]
    )
    
    installation_date = models.DateField('Дата установки', null=True, blank=True)
    commissioning_date = models.DateField('Дата ввода в эксплуатацию', null=True, blank=True)
    
    # Местоположение
    bay = models.CharField('КРУ', max_length=50, blank=True, help_text='Клетка распределительного устройства')
    cell = models.CharField('Ячейка', max_length=50, blank=True)
    position = models.CharField('Позиция', max_length=50, blank=True)
    
    # Статус
    STATUS_CHOICES = [
        ('operational', 'В работе'),
        ('reserve', 'В резерве'),
        ('repair', 'В ремонте'),
        ('decommissioned', 'Выведено из эксплуатации'),
        ('project', 'Проект'),
    ]
    
    status = models.CharField(
        'Статус',
        max_length=20,
        choices=STATUS_CHOICES,
        default='operational'
    )
    
    is_active = models.BooleanField('Активное', default=True)
    
    # Дополнительная информация
    description = models.TextField('Описание', blank=True)
    technical_data = models.JSONField('Технические данные', default=dict, blank=True)
    
    # Важные параметры (для быстрого доступа)
    important_parameters = models.JSONField('Важные параметры', default=dict, blank=True)
    
    # Техническое обслуживание
    last_maintenance = models.DateField('Последнее ТО', null=True, blank=True)
    next_maintenance = models.DateField('Следующее ТО', null=True, blank=True)
    maintenance_interval = models.IntegerField(
        'Интервал ТО (дни)',
        default=365,
        validators=[MinValueValidator(1)]
    )
    
    # Резервное оборудование
    backup_equipment = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='Резервное оборудование',
        related_name='primary_for'
    )
    
    # Системные поля
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)
    updated_at = models.DateTimeField('Дата обновления', auto_now=True)
    created_by = models.ForeignKey(
        'auth.User',
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='Создал',
        related_name='created_equipment'
    )
    updated_by = models.ForeignKey(
        'auth.User',
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='Обновил',
        related_name='updated_equipment'
    )
    
    
    class Meta:
        verbose_name = 'Оборудование'
        verbose_name_plural = 'Оборудование'
        ordering = ['bay', 'cell', 'position', 'name']
        indexes = [
            models.Index(fields=['inventory_number']),
            models.Index(fields=['serial_number']),
            models.Index(fields=['equipment_type']),
            models.Index(fields=['status']),
            models.Index(fields=['bay', 'cell', 'position']),
        ]
    
    def __str__(self):
        return f'{self.name} ({self.inventory_number})'
    
    def get_full_location(self):
        """Получить полное местоположение"""
        parts = []
        if self.bay:
            parts.append(f'КРУ: {self.bay}')
        if self.cell:
            parts.append(f'Ячейка: {self.cell}')
        if self.position:
            parts.append(f'Позиция: {self.position}')
        return ', '.join(parts) if parts else 'Не указано'
    
    def get_status_display_class(self):
        """Получить CSS класс для отображения статуса"""
        status_classes = {
            'operational': 'success',
            'reserve': 'info',
            'repair': 'warning',
            'decommissioned': 'danger',
            'project': 'secondary',
        }
        return status_classes.get(self.status, 'secondary')
    
    def get_documents_count(self):
        """Получить количество привязанных документов"""
        return self.documents.count()
    
    def needs_maintenance(self):
        """Проверить, требуется ли техническое обслуживание"""
        if not self.next_maintenance:
            return False
        
        from datetime import date
        return date.today() >= self.next_maintenance
    
    def calculate_next_maintenance(self):
        """Рассчитать дату следующего ТО"""
        if self.last_maintenance and self.maintenance_interval:
            from datetime import timedelta
            return self.last_maintenance + timedelta(days=self.maintenance_interval)
        return None
    @property
    def get_status_class(self):
        """Получить CSS класс для статуса"""
        classes = {
            'operational': 'success',
            'reserve': 'info',
            'repair': 'warning',
            'decommissioned': 'danger',
            'project': 'secondary',
        }
        return classes.get(self.status, 'secondary')
    
    def get_file_icon(self):
        """Получить иконку для типа файла"""
        ext_icons = {
            'pdf': 'pdf',
            'doc': 'word',
            'docx': 'word',
            'xls': 'excel',
            'xlsx': 'excel',
            'txt': 'alt',
            'rtf': 'alt',
        }
        if self.file:
            ext = self.file.name.split('.')[-1].lower()
            return ext_icons.get(ext, 'alt')
        return 'alt'

class EquipmentParameter(models.Model):
    """Дополнительные параметры оборудования"""
    
    PARAMETER_TYPES = [
        ('string', 'Строка'),
        ('integer', 'Целое число'),
        ('float', 'Дробное число'),
        ('boolean', 'Да/Нет'),
        ('date', 'Дата'),
        ('choice', 'Выбор из списка'),
    ]
    
    UNIT_TYPES = [
        ('', 'без единиц'),
        ('kV', 'кВ'),
        ('kVA', 'кВА'),
        ('A', 'А'),
        ('V', 'В'),
        ('Hz', 'Гц'),
        ('W', 'Вт'),
        ('°C', '°C'),
        ('bar', 'бар'),
        ('MPa', 'МПа'),
        ('kg', 'кг'),
        ('mm', 'мм'),
        ('m', 'м'),
        ('year', 'год'),
    ]
    
    equipment = models.ForeignKey(
        Equipment,
        on_delete=models.CASCADE,
        verbose_name='Оборудование',
        related_name='parameters'
    )
    
    name = models.CharField('Название параметра', max_length=200)
    key = models.SlugField('Ключ параметра', max_length=100)
    value = models.TextField('Значение', blank=True)
    
    parameter_type = models.CharField(
        'Тип параметра',
        max_length=20,
        choices=PARAMETER_TYPES,
        default='string'
    )
    
    unit = models.CharField(
        'Единица измерения',
        max_length=20,
        choices=UNIT_TYPES,
        blank=True
    )
    
    description = models.TextField('Описание параметра', blank=True)
    is_important = models.BooleanField('Важный параметр', default=False)
    order = models.IntegerField('Порядок', default=0)
    
    # Для параметров типа choice
    choices = models.TextField(
        'Варианты выбора',
        blank=True,
        help_text='Каждый вариант с новой строки'
    )
    
    class Meta:
        verbose_name = 'Параметр оборудования'
        verbose_name_plural = 'Параметры оборудования'
        ordering = ['equipment', 'order', 'name']
        unique_together = ['equipment', 'key']
    
    def __str__(self):
        return f'{self.name} ({self.equipment.name})'
    
    def get_typed_value(self):
        """Получить значение с правильным типом"""
        if self.parameter_type == 'integer':
            try:
                return int(self.value)
            except (ValueError, TypeError):
                return 0
        elif self.parameter_type == 'float':
            try:
                return float(self.value)
            except (ValueError, TypeError):
                return 0.0
        elif self.parameter_type == 'boolean':
            return self.value.lower() in ['true', 'yes', '1', 'да']
        elif self.parameter_type == 'date':
            from datetime import datetime
            try:
                return datetime.strptime(self.value, '%Y-%m-%d').date()
            except (ValueError, TypeError):
                return None
        else:
            return self.value
    
    def get_choices_list(self):
        """Получить список вариантов для выбора"""
        if self.choices:
            return [choice.strip() for choice in self.choices.split('\n') if choice.strip()]
        return []


class MaintenanceRecord(models.Model):
    """Запись о техническом обслуживании"""
    
    MAINTENANCE_TYPES = [
        ('scheduled', 'Плановое ТО'),
        ('unscheduled', 'Внеплановое ТО'),
        ('repair', 'Ремонт'),
        ('inspection', 'Осмотр'),
        ('testing', 'Испытания'),
        ('calibration', 'Калибровка'),
    ]
    
    equipment = models.ForeignKey(
        Equipment,
        on_delete=models.CASCADE,
        verbose_name='Оборудование',
        related_name='maintenance_records'
    )
    
    maintenance_type = models.CharField(
        'Тип обслуживания',
        max_length=20,
        choices=MAINTENANCE_TYPES,
        default='scheduled'
    )
    
    date = models.DateField('Дата обслуживания')
    next_date = models.DateField('Дата следующего обслуживания', null=True, blank=True)
    
    performed_by = models.CharField('Выполнил', max_length=200, blank=True)
    department = models.CharField('Подразделение', max_length=100, blank=True)
    
    description = models.TextField('Описание работ', blank=True)
    results = models.TextField('Результаты', blank=True)
    
    # Замененные детали
    replaced_parts = models.TextField('Замененные детали', blank=True)
    
    # Затраты
    labor_hours = models.DecimalField(
        'Трудоемкость (часы)',
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)]
    )
    
    cost = models.DecimalField(
        'Стоимость (руб.)',
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)]
    )
    
    # Документация
    documents = models.ManyToManyField(
        'documents.Document',
        verbose_name='Документы',
        blank=True,
        related_name='maintenance_records'
    )
    
    # Системные поля
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)
    updated_at = models.DateTimeField('Дата обновления', auto_now=True)
    created_by = models.ForeignKey(
        'auth.User',
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='Создал'
    )
    
    class Meta:
        verbose_name = 'Запись ТО'
        verbose_name_plural = 'Записи ТО'
        ordering = ['-date', 'equipment']
        indexes = [
            models.Index(fields=['equipment', 'date']),
            models.Index(fields=['maintenance_type']),
        ]
    
    def __str__(self):
        return f'{self.equipment.name} - {self.get_maintenance_type_display()} - {self.date}'
    
    def save(self, *args, **kwargs):
        # При сохранении записи ТО обновляем даты в оборудовании
        is_new = self.pk is None
        
        super().save(*args, **kwargs)
        
        if is_new and self.next_date:
            # Обновляем оборудование
            self.equipment.last_maintenance = self.date
            self.equipment.next_maintenance = self.next_date
            self.equipment.save(update_fields=['last_maintenance', 'next_maintenance'])