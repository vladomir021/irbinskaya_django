from django import forms
from django.core.exceptions import ValidationError
from .models import Document, DocumentCategory
from apps.core.services.file_storage import PathValidator


class DocumentForm(forms.ModelForm):
    """Форма для создания и редактирования документа"""
    class Meta:
        model = Document
        fields = [
            'title', 'doc_number', 'doc_type', 'category', 'equipment',
            'file', 'external_path', 'keywords', 'content'
        ]
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Введите название документа'
            }),
            'doc_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Номер документа (необязательно)'
            }),
            'doc_type': forms.Select(attrs={'class': 'form-control'}),
            'category': forms.Select(attrs={'class': 'form-control'}),
            'equipment': forms.Select(attrs={'class': 'form-control'}),
            'file': forms.FileInput(attrs={'class': 'form-control'}),
            'external_path': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'E:\\Папка\\файл.pdf'
            }),
            'keywords': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Ключевые слова через запятую'
            }),
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 6,
                'placeholder': 'Текст документа (заполнится автоматически при индексации)'
            }),
        }
        help_texts = {
            'external_path': 'Укажите полный путь к файлу на внешнем диске',
            'file': 'Или загрузите файл через эту форму',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Делаем equipment необязательным
        self.fields['equipment'].required = False
        self.fields['content'].required = False
    
    def clean(self):
        cleaned_data = super().clean()
        file = cleaned_data.get('file')
        external_path = cleaned_data.get('external_path')
        
        # Проверка, что указан хотя бы один способ хранения
        if not file and not external_path:
            raise ValidationError('Необходимо указать либо файл, либо внешний путь')
        
        # Валидация внешнего пути
        if external_path:
            try:
                PathValidator.validate_external_path(external_path)
            except ValidationError as e:
                self.add_error('external_path', e)
        
        return cleaned_data


class DocumentSearchForm(forms.Form):
    """Форма поиска документов"""
    q = forms.CharField(
        required=False,
        label='Поиск',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Поиск по названию, номеру, ключевым словам...'
        })
    )
    
    doc_type = forms.ChoiceField(
        required=False,
        label='Тип документа',
        choices=[('', 'Все типы')] + Document.DOCUMENT_TYPES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    category = forms.ModelChoiceField(
        required=False,
        label='Категория',
        queryset=DocumentCategory.objects.all(),
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    indexed = forms.ChoiceField(
        required=False,
        label='Статус индексации',
        choices=[('', 'Все'), ('true', 'Индексирован'), ('false', 'Не индексирован')],
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    sort_by = forms.ChoiceField(
        required=False,
        label='Сортировка',
        choices=[
            ('-upload_date', 'Сначала новые'),
            ('upload_date', 'Сначала старые'),
            ('title', 'По названию (А-Я)'),
            ('-title', 'По названию (Я-А)'),
            ('open_count', 'По просмотрам (возрастание)'),
            ('-open_count', 'По просмотрам (убывание)'),
        ],
        initial='-upload_date',
        widget=forms.Select(attrs={'class': 'form-control'})
    )


class BulkUploadForm(forms.Form):
    """Форма для массовой загрузки документов"""
    external_directory = forms.CharField(
        label='Внешняя директория',
        max_length=500,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'E:\\Технический\\Документы\\'
        }),
        help_text='Укажите путь к папке с документами'
    )
    
    recursive = forms.BooleanField(
        label='Рекурсивный поиск',
        required=False,
        initial=True,
        help_text='Искать документы во вложенных папках'
    )
    
    auto_create_categories = forms.BooleanField(
        label='Создавать категории автоматически',
        required=False,
        initial=True,
        help_text='Создавать категории на основе структуры папок'
    )
    
    default_category = forms.ModelChoiceField(
        label='Категория по умолчанию',
        queryset=DocumentCategory.objects.all(),
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )