from django.db import models
from django.contrib.auth.models import User
from django.utils.translation import gettext_lazy as _


class AIQuery(models.Model):
    """Запрос к AI помощнику"""
    
    QUERY_TYPES = [
        ('document_search', 'Поиск документов'),
        ('technical_question', 'Технический вопрос'),
        ('analysis', 'Анализ'),
        ('general', 'Общий вопрос'),
        ('classification', 'Классификация'),
    ]
    
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='Пользователь',
        related_name='ai_queries'
    )
    
    query_text = models.TextField('Текст запроса')
    query_type = models.CharField(
        'Тип запроса',
        max_length=50,
        choices=QUERY_TYPES,
        default='general'
    )
    
    # RAG контекст
    rag_context = models.JSONField('RAG контекст', default=dict, blank=True)
    used_documents = models.ManyToManyField(
        'documents.Document',
        verbose_name='Использованные документы',
        blank=True,
        related_name='ai_queries'
    )
    chunk_count = models.IntegerField('Количество использованных фрагментов', default=0)
    
    # Ответ AI
    ai_response = models.TextField('Ответ AI', blank=True)
    response_time = models.FloatField('Время ответа (сек)', null=True, blank=True)
    tokens_used = models.IntegerField('Использовано токенов', default=0)
    
    # Оценка ответа пользователем
    user_feedback = models.IntegerField(
        'Оценка пользователя',
        null=True,
        blank=True,
        choices=[(1, 'Плохо'), (2, 'Удовлетворительно'), (3, 'Хорошо'), (4, 'Отлично'), (5, 'Прекрасно')]
    )
    feedback_comment = models.TextField('Комментарий к оценке', blank=True)
    
    # Системные поля
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)
    updated_at = models.DateTimeField('Дата обновления', auto_now=True)
    ip_address = models.GenericIPAddressField('IP адрес', null=True, blank=True)
    user_agent = models.TextField('User Agent', blank=True)
    
    # Статистика
    is_successful = models.BooleanField('Успешный запрос', default=True)
    error_message = models.TextField('Сообщение об ошибке', blank=True)
    
    class Meta:
        verbose_name = 'Запрос к AI'
        verbose_name_plural = 'Запросы к AI'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'created_at']),
            models.Index(fields=['query_type']),
            models.Index(fields=['is_successful']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f'{self.query_text[:50]}... ({self.get_query_type_display()})'
    
    def get_short_query(self):
        """Получить сокращенный текст запроса"""
        if len(self.query_text) > 100:
            return self.query_text[:100] + '...'
        return self.query_text
    
    def get_response_preview(self):
        """Получить превью ответа"""
        if self.ai_response:
            if len(self.ai_response) > 150:
                return self.ai_response[:150] + '...'
            return self.ai_response
        return 'Нет ответа'
    
    def mark_as_error(self, error_message):
        """Пометить запрос как ошибочный"""
        self.is_successful = False
        self.error_message = error_message
        self.save()


class AIConversation(models.Model):
    """Диалог с AI помощником"""
    
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        verbose_name='Пользователь',
        related_name='ai_conversations'
    )
    
    title = models.CharField('Название диалога', max_length=200, blank=True)
    
    # Контекст диалога
    context = models.JSONField('Контекст диалога', default=dict, blank=True)
    
    # Статистика
    message_count = models.IntegerField('Количество сообщений', default=0)
    token_count = models.IntegerField('Общее количество токенов', default=0)
    
    # Системные поля
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)
    updated_at = models.DateTimeField('Дата обновления', auto_now=True)
    is_active = models.BooleanField('Активный диалог', default=True)
    
    class Meta:
        verbose_name = 'Диалог с AI'
        verbose_name_plural = 'Диалоги с AI'
        ordering = ['-updated_at']
        indexes = [
            models.Index(fields=['user', 'is_active']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        if self.title:
            return self.title
        return f'Диалог {self.id} с {self.user.username}'
    
    def update_title(self, first_message):
        """Обновить название диалога на основе первого сообщения"""
        if not self.title and first_message:
            self.title = first_message[:100] + '...' if len(first_message) > 100 else first_message
            self.save()


class AIMessage(models.Model):
    """Сообщение в диалоге с AI"""
    
    ROLE_CHOICES = [
        ('user', 'Пользователь'),
        ('assistant', 'Помощник'),
        ('system', 'Система'),
    ]
    
    conversation = models.ForeignKey(
        AIConversation,
        on_delete=models.CASCADE,
        verbose_name='Диалог',
        related_name='messages'
    )
    
    role = models.CharField('Роль', max_length=20, choices=ROLE_CHOICES)
    content = models.TextField('Содержание')
    
    # RAG информация
    rag_context = models.JSONField('RAG контекст', default=dict, blank=True)
    used_documents = models.ManyToManyField(
        'documents.Document',
        verbose_name='Использованные документы',
        blank=True,
        related_name='ai_messages'
    )
    
    # Техническая информация
    tokens = models.IntegerField('Количество токенов', default=0)
    model_used = models.CharField('Использованная модель', max_length=100, blank=True)
    
    # Системные поля
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)
    sequence_number = models.IntegerField('Порядковый номер', default=0)
    
    class Meta:
        verbose_name = 'Сообщение AI'
        verbose_name_plural = 'Сообщения AI'
        ordering = ['conversation', 'sequence_number']
        indexes = [
            models.Index(fields=['conversation', 'sequence_number']),
        ]
    
    def __str__(self):
        return f'{self.get_role_display()}: {self.content[:50]}...'
    
    def save(self, *args, **kwargs):
        # Автоматически устанавливаем порядковый номер
        if not self.sequence_number:
            last_message = AIMessage.objects.filter(
                conversation=self.conversation
            ).order_by('-sequence_number').first()
            self.sequence_number = last_message.sequence_number + 1 if last_message else 1
        
        super().save(*args, **kwargs)
        
        # Обновляем счетчик сообщений в диалоге
        self.conversation.message_count = AIMessage.objects.filter(
            conversation=self.conversation
        ).count()
        self.conversation.token_count = AIMessage.objects.filter(
            conversation=self.conversation
        ).aggregate(total=models.Sum('tokens'))['total'] or 0
        self.conversation.save()


class AISystemPrompt(models.Model):
    """Системные промпты для AI помощника"""
    
    CATEGORY_CHOICES = [
        ('general', 'Общий'),
        ('technical', 'Технический'),
        ('documentation', 'Документация'),
        ('analysis', 'Анализ'),
        ('classification', 'Классификация'),
    ]
    
    name = models.CharField('Название промпта', max_length=200)
    category = models.CharField('Категория', max_length=50, choices=CATEGORY_CHOICES, default='general')
    prompt_text = models.TextField('Текст промпта')
    
    # Настройки
    temperature = models.FloatField(
        'Температура',
        default=0.7,
        help_text='Контроль случайности ответов (0.0-1.0)'
    )
    max_tokens = models.IntegerField(
        'Максимальное количество токенов',
        default=1000,
        help_text='Максимальная длина ответа'
    )
    
    # Применение
    is_active = models.BooleanField('Активный', default=True)
    is_default = models.BooleanField('Промпт по умолчанию', default=False)
    order = models.IntegerField('Порядок', default=0)
    
    # Описание
    description = models.TextField('Описание', blank=True)
    usage_examples = models.TextField('Примеры использования', blank=True)
    
    class Meta:
        verbose_name = 'Системный промпт AI'
        verbose_name_plural = 'Системные промпты AI'
        ordering = ['order', 'name']
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        # Если этот промпт становится промптом по умолчанию, сбрасываем другие
        if self.is_default and self.is_active:
            AISystemPrompt.objects.filter(is_default=True).exclude(pk=self.pk).update(is_default=False)
        super().save(*args, **kwargs)


class AIModelConfiguration(models.Model):
    """Конфигурация AI моделей"""
    
    MODEL_TYPES = [
        ('chat', 'Чат-модель'),
        ('embedding', 'Модель эмбеддингов'),
        ('classification', 'Классификация'),
    ]
    
    name = models.CharField('Название модели', max_length=200)
    model_type = models.CharField('Тип модели', max_length=50, choices=MODEL_TYPES)
    provider = models.CharField('Провайдер', max_length=100, default='DeepSeek')
    model_id = models.CharField('ID модели', max_length=200)
    
    # Параметры
    max_tokens = models.IntegerField('Максимальное количество токенов', default=4096)
    temperature = models.FloatField('Температура', default=0.7)
    top_p = models.FloatField('Top P', default=1.0)
    frequency_penalty = models.FloatField('Штраф за частоту', default=0.0)
    presence_penalty = models.FloatField('Штраф за присутствие', default=0.0)
    
    # Статус
    is_active = models.BooleanField('Активная', default=True)
    is_default = models.BooleanField('Модель по умолчанию', default=False)
    
    # Производительность
    cost_per_token = models.DecimalField(
        'Стоимость за токен',
        max_digits=10,
        decimal_places=8,
        default=0.000002,
        help_text='Стоимость в рублях за 1 токен'
    )
    latency_ms = models.IntegerField('Задержка (мс)', default=100)
    
    # Описание
    description = models.TextField('Описание', blank=True)
    capabilities = models.JSONField('Возможности', default=list, blank=True)
    limitations = models.TextField('Ограничения', blank=True)
    
    class Meta:
        verbose_name = 'Конфигурация AI модели'
        verbose_name_plural = 'Конфигурации AI моделей'
        ordering = ['model_type', 'name']
    
    def __str__(self):
        return f'{self.name} ({self.provider})'
    
    def save(self, *args, **kwargs):
        # Если эта модель становится моделью по умолчанию, сбрасываем другие того же типа
        if self.is_default and self.is_active:
            AIModelConfiguration.objects.filter(
                model_type=self.model_type, is_default=True
            ).exclude(pk=self.pk).update(is_default=False)
        super().save(*args, **kwargs)
    
    def get_cost_estimate(self, tokens):
        """Получить оценку стоимости для заданного количества токенов"""
        return float(self.cost_per_token) * tokens