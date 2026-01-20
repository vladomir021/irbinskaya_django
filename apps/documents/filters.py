import django_filters
from .models import Document, DocumentCategory


class DocumentFilter(django_filters.FilterSet):
    """Фильтры для документов"""
    
    title = django_filters.CharFilter(lookup_expr='icontains', label='Название')
    doc_number = django_filters.CharFilter(lookup_expr='icontains', label='Номер документа')
    keywords = django_filters.CharFilter(lookup_expr='icontains', label='Ключевые слова')
    
    # Диапазон дат
    upload_date_from = django_filters.DateFilter(
        field_name='upload_date', 
        lookup_expr='gte',
        label='Дата загрузки от'
    )
    upload_date_to = django_filters.DateFilter(
        field_name='upload_date', 
        lookup_expr='lte',
        label='Дата загрузки до'
    )
    
    # Фильтр по размеру файла
    min_file_size = django_filters.NumberFilter(
        field_name='file_size', 
        lookup_expr='gte',
        label='Минимальный размер файла (байт)'
    )
    max_file_size = django_filters.NumberFilter(
        field_name='file_size', 
        lookup_expr='lte',
        label='Максимальный размер файла (байт)'
    )
    
    # Фильтр по количеству открытий
    min_open_count = django_filters.NumberFilter(
        field_name='open_count',
        lookup_expr='gte',
        label='Минимальное количество открытий'
    )
    
    # Фильтр по наличию файла
    has_file = django_filters.BooleanFilter(
        method='filter_has_file',
        label='Имеет файл'
    )
    
    # Фильтр по внешнему пути
    has_external_path = django_filters.BooleanFilter(
        field_name='external_path',
        lookup_expr='isnull',
        exclude=True,
        label='Имеет внешний путь'
    )
    
    class Meta:
        model = Document
        fields = [
            'title', 'doc_number', 'doc_type', 'category', 
            'equipment', 'is_indexed', 'keywords'
        ]
    
    def filter_has_file(self, queryset, name, value):
        """Фильтр по наличию файла"""
        if value:
            return queryset.exclude(file='').exclude(file__isnull=True)
        else:
            return queryset.filter(file='') | queryset.filter(file__isnull=True)


class DocumentCategoryFilter(django_filters.FilterSet):
    """Фильтры для категорий документов"""
    
    name = django_filters.CharFilter(lookup_expr='icontains', label='Название')
    category_type = django_filters.ChoiceFilter(
        choices=DocumentCategory.CATEGORY_TYPES,
        label='Тип категории'
    )
    
    # Фильтр по родительской категории
    parent_is_null = django_filters.BooleanFilter(
        field_name='parent',
        lookup_expr='isnull',
        label='Корневые категории'
    )
    
    class Meta:
        model = DocumentCategory
        fields = ['name', 'category_type', 'parent']