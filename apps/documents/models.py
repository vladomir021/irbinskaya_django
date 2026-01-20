import os
import logging  # ДОБАВЬТЕ ЭТОТ ИМПОРТ
from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from django.core.validators import FileExtensionValidator
from django.db.models import F
from django.utils import timezone
import hashlib
from apps.equipment.models import Equipment

# СОЗДАЙТЕ ЛОГГЕР
logger = logging.getLogger(__name__)


class DocumentCategory(models.Model):
    """Категория документов"""
    CATEGORY_TYPES = [
        ('SECTION', 'Раздел документации'),
        ('EQUIPMENT', 'Тип оборудования'),
        ('PROCESS', 'Технологический процесс'),
    ]
    
    name = models.CharField('Название', max_length=200)
    slug = models.SlugField('URL', unique=True, max_length=200)
    category_type = models.CharField('Тип категории', max_length=20, choices=CATEGORY_TYPES, default='SECTION')
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='children')
    icon = models.CharField('Иконка FontAwesome', max_length=50, default='fa-folder')
    order = models.IntegerField('Порядок', default=0)
    description = models.TextField('Описание', blank=True)
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)
    updated_at = models.DateTimeField('Дата обновления', auto_now=True)
    
    class Meta:
        verbose_name = 'Категория документов'
        verbose_name_plural = 'Категории документов'
        ordering = ['order', 'name']
    
    def __str__(self):
        return self.name
    
    def get_full_path(self):
        """Получить полный путь категории с родителями"""
        path = [self.name]
        parent = self.parent
        while parent:
            path.insert(0, parent.name)
            parent = parent.parent
        return ' / '.join(path)
    
    def get_documents_count(self):
        """Получить количество документов в категории"""
        return self.documents.count()


class Document(models.Model):
    """Основная модель документа с гибридным хранением"""
    DOCUMENT_TYPES = [
        ('instruction', 'Инструкция'),
        ('protocol', 'Протокол'),
        ('passport', 'Паспорт'),
        ('scheme', 'Схема'),
        ('drawing', 'Чертеж'),
        ('act', 'Акт'),
        ('report', 'Отчет'),
        ('journal', 'Журнал'),
        ('program', 'Программа'),
        ('order', 'Бланк'),
        ('directive', 'Распоряжение'),
        ('plan', 'План'),
        ('other', 'Другое'),
    ]
    
    # Основные поля
    title = models.CharField('Название', max_length=255)
    doc_number = models.CharField('Номер документа', max_length=100, blank=True)
    doc_type = models.CharField('Тип', max_length=50, choices=DOCUMENT_TYPES, default='other')
    
    # Гибридное хранение
    file = models.FileField(
        upload_to='documents/%Y/%m/%d/',
        verbose_name="Файл документа",
        blank=True,
        null=True,
        max_length=200,  # Увеличиваем максимальную длину имени файла
        validators=[
            FileExtensionValidator(
                allowed_extensions=['pdf', 'doc', 'docx', 'xls', 'xlsx', 'txt', 'rtf'],
                message='Разрешены только файлы: PDF, DOC, DOCX, XLS, XLSX, TXT, RTF'
            )
        ],
        help_text="Поддерживаемые форматы: PDF, DOC, DOCX, XLS, XLSX, TXT, RTF (максимум 50MB)"
    )
    
    external_path = models.CharField(
        'Путь к внешнему файлу',
        max_length=500,
        blank=True,
        help_text='Пример: E:\\Технический\\Инструкция\\файл.pdf'
    )
    
    # Связи
    category = models.ForeignKey(
        DocumentCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='Категория',
        related_name='documents'
    )
    
    equipment = models.ForeignKey(
        Equipment,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='Оборудование',
        related_name='documents'
    )
    
    # RAG поля
    is_indexed = models.BooleanField('Проиндексирован для AI', default=False)
    index_date = models.DateTimeField('Дата индексации', null=True, blank=True)
    chunks_count = models.IntegerField('Количество фрагментов', default=0)
    
    # Метаданные
    keywords = models.TextField('Ключевые слова', blank=True)
    content = models.TextField('Текст документа (автоизвлечение)', blank=True)
    
    # Технические поля
    file_size = models.BigIntegerField('Размер файла (байт)', default=0)
    file_type = models.CharField('Тип файла', max_length=50, blank=True)
    file_hash = models.CharField('Хеш файла', max_length=64, blank=True)
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, verbose_name='Загрузил')
    upload_date = models.DateTimeField('Дата загрузки', auto_now_add=True)
    open_count = models.IntegerField('Количество открытий', default=0)
    last_opened = models.DateTimeField('Последнее открытие', null=True, blank=True)
    last_modified = models.DateTimeField('Последнее изменение файла', null=True, blank=True)
    
    # Статусы
    is_active = models.BooleanField('Активный', default=True)
    needs_reindex = models.BooleanField('Требует переиндексации', default=False)
    
    class Meta:
        verbose_name = 'Документ'
        verbose_name_plural = 'Документы'
        ordering = ['-upload_date']
        indexes = [
            models.Index(fields=['title']),
            models.Index(fields=['doc_number']),
            models.Index(fields=['doc_type']),
            models.Index(fields=['upload_date']),
            models.Index(fields=['is_indexed']),
        ]
    
    def __str__(self):
        if self.doc_number:
            return f'{self.title} ({self.doc_number})'
        return self.title
    
    def get_actual_path(self):
        """Возвращает актуальный путь к файлу"""
        if self.external_path and os.path.exists(self.external_path):
            return self.external_path
        elif self.file and hasattr(self.file, 'path'):
            return self.file.path
        return None
    
    def clean(self):
        """Валидация модели - вызывается перед save()"""
        super().clean()
        
        # Проверка, что хотя бы один путь указан
        if not self.file and not self.external_path:
            raise ValidationError('Необходимо указать либо файл, либо внешний путь')
        
        # Проверка файла
        if self.file:
            # Проверка размера (50MB)
            if self.file.size > 50 * 1024 * 1024:
                raise ValidationError({'file': 'Размер файла не должен превышать 50MB'})
            
            # Проверка расширения
            allowed_extensions = ['.pdf', '.doc', '.docx', '.xls', '.xlsx', '.txt', '.rtf']
            file_ext = os.path.splitext(self.file.name)[1].lower()
            if file_ext not in allowed_extensions:
                raise ValidationError({
                    'file': f'Недопустимое расширение файла "{file_ext}". Разрешены: {", ".join(allowed_extensions)}'
                })
        
        # Проверка внешнего пути
        if self.external_path:
            # Проверка существования пути (если указан)
            if not os.path.exists(self.external_path):
                raise ValidationError({'external_path': 'Указанный путь не существует'})
            
            # Проверка расширения
            allowed_extensions = ['.pdf', '.doc', '.docx', '.xls', '.xlsx', '.txt', '.rtf']
            file_ext = os.path.splitext(self.external_path)[1].lower()
            if file_ext not in allowed_extensions:
                raise ValidationError({
                    'external_path': f'Недопустимое расширение файла в пути "{file_ext}". Разрешены: {", ".join(allowed_extensions)}'
                })
    
    def save(self, *args, **kwargs):
        """Переопределение сохранения с валидацией и обновлением полей"""
        # Обновление технических полей перед валидацией
        self._update_technical_fields()
        
        # Валидация
        self.full_clean()
        
        # Сохранение
        super().save(*args, **kwargs)
    
    def _update_technical_fields(self):
        """Обновление технических полей (размер, тип, хеш)"""
        actual_path = self.get_actual_path()
        
        if actual_path and os.path.exists(actual_path):
            try:
                # Размер файла
                self.file_size = os.path.getsize(actual_path)
                
                # Тип файла
                file_ext = os.path.splitext(actual_path)[1].lower()
                if file_ext.startswith('.'):
                    file_ext = file_ext[1:]
                self.file_type = file_ext
                
                # Хеш файла
                self.file_hash = self._calculate_file_hash(actual_path)
                
                # Дата изменения файла
                timestamp = os.path.getmtime(actual_path)
                dt = timezone.datetime.fromtimestamp(timestamp)
                
                # Делаем aware
                if timezone.is_naive(dt):
                    dt = timezone.make_aware(dt, timezone.get_current_timezone())
                
                self.last_modified = dt
                
                # Проверка необходимости переиндексации
                if self.last_modified and self.index_date:
                    if self.last_modified > self.index_date:
                        self.needs_reindex = True
                        
            except (OSError, IOError) as e:
                logger.warning(f"Could not read file at {actual_path}: {e}")
                # Или используйте print если предпочитаете
                # print(f"Warning: Could not read file at {actual_path}: {e}")
    
    def _calculate_file_hash(self, file_path):
        """Расчет хеша файла с обработкой больших файлов"""
        try:
            sha256_hash = hashlib.sha256()
            
            with open(file_path, "rb") as f:
                # Читаем файл частями для экономии памяти
                for byte_block in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(byte_block)
            
            return sha256_hash.hexdigest()
        except Exception as e:
            logger.error(f"Ошибка расчета хеша файла {file_path}: {e}")
            # Или используйте print если предпочитаете
            # print(f"Ошибка расчета хеша файла {file_path}: {e}")
            return ""
    
    def increment_open_count(self):
        """Увеличить счетчик открытий"""
        self.open_count += 1
        self.last_opened = timezone.now()
        self.save(update_fields=['open_count', 'last_opened'])
    
    def mark_as_indexed(self, chunks_count=0):
        """Пометить документ как проиндексированный"""
        self.is_indexed = True
        self.needs_reindex = False
        self.index_date = timezone.now()
        self.chunks_count = chunks_count
        self.save(update_fields=['is_indexed', 'needs_reindex', 'index_date', 'chunks_count'])
    
    def mark_for_reindex(self):
        """Пометить документ для переиндексации"""
        self.needs_reindex = True
        self.is_indexed = False
        self.save(update_fields=['needs_reindex', 'is_indexed'])
    
    def get_file_size_display(self):
        """Отображение размера файла в читаемом формате"""
        if not self.file_size:
            return "0 Б"
        
        units = ['Б', 'КБ', 'МБ', 'ГБ', 'ТБ']
        size = self.file_size
        unit_index = 0
        
        while size >= 1024 and unit_index < len(units) - 1:
            size /= 1024.0
            unit_index += 1
        
        return f"{size:.1f} {units[unit_index]}"


class DocumentChunk(models.Model):
    """Фрагмент документа для RAG системы"""
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name='chunks')
    chunk_index = models.IntegerField('Индекс фрагмента')
    text = models.TextField('Текст фрагмента')
    embedding = models.BinaryField('Векторное представление', null=True, blank=True)
    token_count = models.IntegerField('Количество токенов', default=0)
    char_count = models.IntegerField('Количество символов', default=0)
    page_number = models.IntegerField('Номер страницы', null=True, blank=True)
    section = models.CharField('Раздел', max_length=200, blank=True)
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)
    
    class Meta:
        verbose_name = 'Фрагмент документа'
        verbose_name_plural = 'Фрагменты документов'
        unique_together = ['document', 'chunk_index']
        ordering = ['document', 'chunk_index']
        indexes = [
            models.Index(fields=['document', 'chunk_index']),
        ]
    
    def __str__(self):
        return f'{self.document.title} - фрагмент {self.chunk_index}'


class VectorStorage(models.Model):
    """Векторное хранилище для FAISS индексов"""
    STORAGE_TYPES = [
        ('local', 'Локальное'),
        ('external', 'Внешний диск'),
        ('network', 'Сетевое'),
    ]
    
    INDEX_TYPES = [
        ('FlatL2', 'Flat L2'),
        ('IVFFlat', 'IVF Flat'),
        ('IVFPQ', 'IVF Product Quantization'),
    ]
    
    name = models.CharField('Название хранилища', max_length=200)
    storage_type = models.CharField('Тип хранилища', max_length=20, choices=STORAGE_TYPES, default='local')
    drive_letter = models.CharField('Буква диска', max_length=1, blank=True)
    base_path = models.CharField('Базовый путь', max_length=500)
    is_active = models.BooleanField('Активно', default=True)
    is_default = models.BooleanField('По умолчанию', default=False)
    
    # Параметры индекса
    dimension = models.IntegerField('Размерность векторов', default=768)
    index_type = models.CharField('Тип индекса', max_length=20, choices=INDEX_TYPES, default='FlatL2')
    
    # Статистика
    document_count = models.IntegerField('Документов', default=0)
    chunk_count = models.IntegerField('Фрагментов', default=0)
    index_size = models.BigIntegerField('Размер индекса (байт)', default=0)
    last_rebuild = models.DateTimeField('Последняя перестройка', null=True, blank=True)
    
    class Meta:
        verbose_name = 'Векторное хранилище'
        verbose_name_plural = 'Векторные хранилища'
        ordering = ['name']
    
    def __str__(self):
        return f'{self.name} ({self.storage_type})'
    
    def get_index_path(self):
        """Получить путь к файлу индекса"""
        import os
        from django.conf import settings
        
        if self.storage_type == 'local':
            # Проверяем, есть ли настройка VECTOR_STORAGE_DIR
            try:
                base_dir = settings.VECTOR_STORAGE_DIR
            except AttributeError:
                # Если настройки нет, используем MEDIA_ROOT
                base_dir = os.path.join(settings.MEDIA_ROOT, 'vector_storage')
                os.makedirs(base_dir, exist_ok=True)
        else:
            base_dir = self.base_path
        
        return os.path.join(base_dir, f'{self.name.lower().replace(" ", "_")}.faiss')
    
    def get_metadata_path(self):
        """Получить путь к файлу метаданных"""
        index_path = self.get_index_path()
        return index_path.replace('.faiss', '_meta.pkl')