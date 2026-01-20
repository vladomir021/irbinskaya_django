from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import Equipment, EquipmentType, EquipmentParameter, MaintenanceRecord


class EquipmentForm(forms.ModelForm):
    """Форма для создания и редактирования оборудования"""
    
    class Meta:
        model = Equipment
        fields = [
            'name', 'inventory_number', 'serial_number', 'equipment_type',
            'voltage', 'power', 'current', 'frequency',
            'manufacturer', 'manufacturer_country', 'production_year',
            'installation_date', 'commissioning_date',
            'bay', 'cell', 'position',
            'status', 'description', 'technical_data', 'important_parameters',
            'backup_equipment', 'maintenance_interval'
        ]
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Введите название оборудования'
            }),
            'inventory_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Инвентарный номер'
            }),
            'serial_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Серийный номер'
            }),
            'equipment_type': forms.Select(attrs={'class': 'form-control'}),
            'voltage': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'кВ'
            }),
            'power': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'МВА'
            }),
            'current': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'А'
            }),
            'frequency': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Гц'
            }),
            'manufacturer': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Производитель'
            }),
            'manufacturer_country': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Страна производителя'
            }),
            'production_year': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Год выпуска',
                'min': '1900',
                'max': '2100'
            }),
            'installation_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'commissioning_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'bay': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'КРУ'
            }),
            'cell': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ячейка'
            }),
            'position': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Позиция'
            }),
            'status': forms.Select(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Описание оборудования'
            }),
            'technical_data': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Дополнительные технические данные в формате JSON'
            }),
            'important_parameters': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Важные параметры в формате JSON'
            }),
            'backup_equipment': forms.Select(attrs={'class': 'form-control'}),
            'maintenance_interval': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Дней между ТО',
                'min': '1'
            }),
        }
        help_texts = {
            'inventory_number': 'Уникальный номер оборудования',
            'technical_data': 'Введите данные в формате JSON: {"ключ": "значение"}',
            'important_parameters': 'Введите параметры в формате JSON: {"параметр": "значение"}',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Ограничиваем выбор резервного оборудования активным оборудованием
        self.fields['backup_equipment'].queryset = Equipment.objects.filter(
            is_active=True
        ).exclude(pk=self.instance.pk if self.instance.pk else None)
        
        # Делаем необязательные поля
        optional_fields = [
            'serial_number', 'voltage', 'power', 'current',
            'manufacturer', 'manufacturer_country', 'production_year',
            'installation_date', 'commissioning_date',
            'bay', 'cell', 'position', 'description',
            'technical_data', 'important_parameters', 'backup_equipment',
            'maintenance_interval'
        ]
        for field in optional_fields:
            self.fields[field].required = False
    
    def clean_inventory_number(self):
        """Проверка уникальности инвентарного номера"""
        inventory_number = self.cleaned_data['inventory_number']
        if self.instance.pk:
            # При редактировании проверяем, кроме текущего объекта
            if Equipment.objects.filter(
                inventory_number=inventory_number
            ).exclude(pk=self.instance.pk).exists():
                raise ValidationError('Оборудование с таким инвентарным номером уже существует')
        else:
            # При создании просто проверяем существование
            if Equipment.objects.filter(inventory_number=inventory_number).exists():
                raise ValidationError('Оборудование с таким инвентарным номером уже существует')
        return inventory_number
    
    def clean_installation_date(self):
        """Проверка даты установки"""
        installation_date = self.cleaned_data.get('installation_date')
        if installation_date:
            if installation_date > timezone.now().date():
                raise ValidationError('Дата установки не может быть в будущем')
        return installation_date
    
    def clean_commissioning_date(self):
        """Проверка даты ввода в эксплуатацию"""
        commissioning_date = self.cleaned_data.get('commissioning_date')
        installation_date = self.cleaned_data.get('installation_date')
        
        if commissioning_date and installation_date:
            if commissioning_date < installation_date:
                raise ValidationError('Дата ввода в эксплуатацию не может быть раньше даты установки')
        
        return commissioning_date


class EquipmentParameterForm(forms.ModelForm):
    """Форма для параметров оборудования"""
    
    class Meta:
        model = EquipmentParameter
        fields = ['name', 'key', 'value', 'parameter_type', 'unit', 'is_important', 'order', 'description']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'key': forms.TextInput(attrs={'class': 'form-control'}),
            'value': forms.TextInput(attrs={'class': 'form-control'}),
            'parameter_type': forms.Select(attrs={'class': 'form-control'}),
            'unit': forms.Select(attrs={'class': 'form-control'}),
            'is_important': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'order': forms.NumberInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }


class MaintenanceRecordForm(forms.ModelForm):
    """Форма для записи ТО"""
    
    class Meta:
        model = MaintenanceRecord
        fields = [
            'equipment', 'maintenance_type', 'date', 'next_date',
            'performed_by', 'department', 'description', 'results',
            'replaced_parts', 'labor_hours', 'cost', 'documents'
        ]
        widgets = {
            'equipment': forms.Select(attrs={'class': 'form-control'}),
            'maintenance_type': forms.Select(attrs={'class': 'form-control'}),
            'date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'next_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'performed_by': forms.TextInput(attrs={'class': 'form-control'}),
            'department': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'results': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'replaced_parts': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'labor_hours': forms.NumberInput(attrs={'class': 'form-control'}),
            'cost': forms.NumberInput(attrs={'class': 'form-control'}),
            'documents': forms.SelectMultiple(attrs={'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['equipment'].queryset = Equipment.objects.filter(is_active=True)
        self.fields['documents'].queryset = self.fields['documents'].queryset.filter(is_active=True)
        
        # Делаем необязательные поля
        optional_fields = ['next_date', 'department', 'results', 'replaced_parts', 'labor_hours', 'cost', 'documents']
        for field in optional_fields:
            self.fields[field].required = False
    
    def clean_date(self):
        """Проверка даты ТО"""
        date = self.cleaned_data.get('date')
        if date:
            if date > timezone.now().date():
                raise ValidationError('Дата ТО не может быть в будущем')
        return date
    
    def clean_next_date(self):
        """Проверка даты следующего ТО"""
        next_date = self.cleaned_data.get('next_date')
        date = self.cleaned_data.get('date')
        
        if next_date and date:
            if next_date <= date:
                raise ValidationError('Дата следующего ТО должна быть позже текущей даты ТО')
        
        return next_date


class EquipmentSearchForm(forms.Form):
    """Форма поиска оборудования"""
    
    q = forms.CharField(
        required=False,
        label='Поиск',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Поиск по названию, номеру, производителю...'
        })
    )
    
    equipment_type = forms.ModelChoiceField(
        required=False,
        label='Тип оборудования',
        queryset=EquipmentType.objects.all(),
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    status = forms.ChoiceField(
        required=False,
        label='Статус',
        choices=[('', 'Все статусы')] + Equipment.STATUS_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    bay = forms.CharField(
        required=False,
        label='КРУ',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Номер КРУ'
        })
    )
    
    needs_maintenance = forms.BooleanField(
        required=False,
        label='Требует ТО',
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
    
    sort_by = forms.ChoiceField(
        required=False,
        label='Сортировка',
        choices=[
            ('bay', 'По КРУ (А-Я)'),
            ('-bay', 'По КРУ (Я-А)'),
            ('name', 'По названию (А-Я)'),
            ('-name', 'По названию (Я-А)'),
            ('status', 'По статусу'),
            ('installation_date', 'По дате установки (старые)'),
            ('-installation_date', 'По дате установки (новые)'),
        ],
        initial='bay',
        widget=forms.Select(attrs={'class': 'form-control'})
    )