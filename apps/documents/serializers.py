from rest_framework import serializers
from .models import Document, DocumentCategory, DocumentChunk
from apps.equipment.serializers import EquipmentSerializer


class DocumentCategorySerializer(serializers.ModelSerializer):
    """Сериализатор для категорий документов"""
    documents_count = serializers.IntegerField(source='get_documents_count', read_only=True)
    full_path = serializers.CharField(source='get_full_path', read_only=True)
    
    class Meta:
        model = DocumentCategory
        fields = [
            'id', 'name', 'slug', 'category_type', 'parent', 'icon',
            'order', 'description', 'documents_count', 'full_path',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']


class DocumentChunkSerializer(serializers.ModelSerializer):
    """Сериализатор для фрагментов документов"""
    class Meta:
        model = DocumentChunk
        fields = [
            'id', 'chunk_index', 'text', 'token_count', 'char_count',
            'page_number', 'section', 'created_at'
        ]
        read_only_fields = ['created_at']


class DocumentSerializer(serializers.ModelSerializer):
    """Сериализатор для документов"""
    category = DocumentCategorySerializer(read_only=True)
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=DocumentCategory.objects.all(),
        source='category',
        write_only=True,
        required=False,
        allow_null=True
    )
    
    equipment = EquipmentSerializer(read_only=True)
    equipment_id = serializers.PrimaryKeyRelatedField(
        queryset=DocumentCategory.objects.all(),
        source='equipment',
        write_only=True,
        required=False,
        allow_null=True
    )
    
    uploaded_by = serializers.StringRelatedField(read_only=True)
    file_url = serializers.SerializerMethodField()
    file_size_display = serializers.CharField(source='get_file_size_display', read_only=True)
    actual_path = serializers.SerializerMethodField()
    exists = serializers.SerializerMethodField()
    
    class Meta:
        model = Document
        fields = [
            'id', 'title', 'doc_number', 'doc_type',
            'category', 'category_id', 'equipment', 'equipment_id',
            'file', 'external_path', 'file_url', 'file_size', 'file_size_display',
            'file_type', 'actual_path', 'exists',
            'keywords', 'content',
            'is_indexed', 'index_date', 'chunks_count', 'needs_reindex',
            'uploaded_by', 'upload_date', 'open_count', 'last_opened',
            'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'file_size', 'file_type', 'uploaded_by', 'upload_date',
            'open_count', 'last_opened', 'is_indexed', 'index_date',
            'chunks_count', 'needs_reindex', 'created_at', 'updated_at'
        ]
    
    def get_file_url(self, obj):
        """Получить URL файла"""
        if obj.file:
            return obj.file.url
        return None
    
    def get_actual_path(self, obj):
        """Получить актуальный путь к файлу"""
        return obj.get_actual_path()
    
    def get_exists(self, obj):
        """Проверить существование файла"""
        from apps.core.services.file_storage import FileStorageService
        return FileStorageService.file_exists(obj)
    
    def validate(self, data):
        """Валидация данных документа"""
        # Проверка, что указан хотя бы один способ хранения
        if not data.get('file') and not data.get('external_path'):
            raise serializers.ValidationError(
                'Необходимо указать либо файл, либо внешний путь'
            )
        return data


class DocumentListSerializer(serializers.ModelSerializer):
    """Упрощенный сериализатор для списка документов"""
    category_name = serializers.CharField(source='category.name', read_only=True)
    equipment_name = serializers.CharField(source='equipment.name', read_only=True)
    file_size_display = serializers.CharField(source='get_file_size_display', read_only=True)
    
    class Meta:
        model = Document
        fields = [
            'id', 'title', 'doc_number', 'doc_type',
            'category_name', 'equipment_name',
            'file_size_display', 'is_indexed',
            'upload_date', 'open_count'
        ]


class DocumentUploadSerializer(serializers.Serializer):
    """Сериализатор для загрузки документа"""
    title = serializers.CharField(max_length=255)
    doc_number = serializers.CharField(max_length=100, required=False, allow_blank=True)
    doc_type = serializers.ChoiceField(choices=Document.DOCUMENT_TYPES)
    category_id = serializers.IntegerField(required=False, allow_null=True)
    equipment_id = serializers.IntegerField(required=False, allow_null=True)
    keywords = serializers.CharField(required=False, allow_blank=True)
    
    # Для загрузки файла
    file = serializers.FileField(required=False)
    
    # Для внешнего пути
    external_path = serializers.CharField(max_length=500, required=False, allow_blank=True)
    
    def validate(self, data):
        # Проверка, что указан либо файл, либо внешний путь
        if not data.get('file') and not data.get('external_path'):
            raise serializers.ValidationError(
                'Необходимо указать либо файл, либо внешний путь'
            )
        return data


class DocumentSearchSerializer(serializers.Serializer):
    """Сериализатор для поиска документов"""
    query = serializers.CharField(required=True)
    limit = serializers.IntegerField(default=10, min_value=1, max_value=100)
    offset = serializers.IntegerField(default=0, min_value=0)
    
    # Фильтры
    doc_type = serializers.CharField(required=False, allow_blank=True)
    category_id = serializers.IntegerField(required=False, allow_null=True)
    indexed_only = serializers.BooleanField(default=False)