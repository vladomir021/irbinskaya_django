from rest_framework import serializers
from .models import AIQuery, AIConversation, AIMessage, AISystemPrompt, AIModelConfiguration
from apps.documents.serializers import DocumentListSerializer


class AIQuerySerializer(serializers.ModelSerializer):
    """Сериализатор для запросов к AI"""
    user_name = serializers.CharField(source='user.get_full_name', read_only=True)
    response_preview = serializers.CharField(source='get_response_preview', read_only=True)
    short_query = serializers.CharField(source='get_short_query', read_only=True)
    used_documents_info = DocumentListSerializer(source='used_documents', many=True, read_only=True)
    
    class Meta:
        model = AIQuery
        fields = [
            'id', 'user', 'user_name', 'query_text', 'short_query',
            'query_type', 'rag_context', 'used_documents', 'used_documents_info',
            'chunk_count', 'ai_response', 'response_preview',
            'response_time', 'tokens_used', 'user_feedback', 'feedback_comment',
            'is_successful', 'error_message', 'created_at', 'updated_at',
            'ip_address'
        ]
        read_only_fields = [
            'created_at', 'updated_at', 'response_time', 'tokens_used',
            'is_successful', 'error_message'
        ]
    
    def validate_user_feedback(self, value):
        """Валидация оценки пользователя"""
        if value is not None and (value < 1 or value > 5):
            raise serializers.ValidationError("Рейтинг должен быть от 1 до 5")
        return value


class AIMessageSerializer(serializers.ModelSerializer):
    """Сериализатор для сообщений AI"""
    conversation_title = serializers.CharField(source='conversation.title', read_only=True)
    used_documents_info = DocumentListSerializer(source='used_documents', many=True, read_only=True)
    
    class Meta:
        model = AIMessage
        fields = [
            'id', 'conversation', 'conversation_title', 'role', 'content',
            'rag_context', 'used_documents', 'used_documents_info',
            'tokens', 'model_used', 'created_at', 'sequence_number'
        ]
        read_only_fields = ['created_at', 'sequence_number']


class AIConversationSerializer(serializers.ModelSerializer):
    """Сериализатор для диалогов с AI"""
    user_name = serializers.CharField(source='user.get_full_name', read_only=True)
    last_message = serializers.SerializerMethodField()
    last_message_time = serializers.DateTimeField(source='updated_at', read_only=True)
    
    class Meta:
        model = AIConversation
        fields = [
            'id', 'user', 'user_name', 'title', 'context',
            'message_count', 'token_count', 'last_message', 'last_message_time',
            'created_at', 'updated_at', 'is_active'
        ]
        read_only_fields = [
            'created_at', 'updated_at', 'message_count', 'token_count'
        ]
    
    def get_last_message(self, obj):
        """Получить последнее сообщение диалога"""
        last_msg = obj.messages.last()
        if last_msg:
            return last_msg.content[:100] + '...' if len(last_msg.content) > 100 else last_msg.content
        return "Нет сообщений"


class AISystemPromptSerializer(serializers.ModelSerializer):
    """Сериализатор для системных промптов"""
    class Meta:
        model = AISystemPrompt
        fields = [
            'id', 'name', 'category', 'prompt_text',
            'temperature', 'max_tokens',
            'is_active', 'is_default', 'order',
            'description', 'usage_examples'
        ]
    
    def validate(self, data):
        """Валидация данных промпта"""
        # Проверка температуры
        temperature = data.get('temperature', self.instance.temperature if self.instance else 0.7)
        if temperature < 0.0 or temperature > 1.0:
            raise serializers.ValidationError("Температура должна быть в диапазоне 0.0-1.0")
        
        # Проверка максимального количества токенов
        max_tokens = data.get('max_tokens', self.instance.max_tokens if self.instance else 1000)
        if max_tokens < 1 or max_tokens > 100000:
            raise serializers.ValidationError("Максимальное количество токенов должно быть от 1 до 100000")
        
        return data


class AIModelConfigurationSerializer(serializers.ModelSerializer):
    """Сериализатор для конфигураций AI моделей"""
    cost_per_token_rub = serializers.DecimalField(
        source='cost_per_token',
        max_digits=10,
        decimal_places=8,
        read_only=True
    )
    
    class Meta:
        model = AIModelConfiguration
        fields = [
            'id', 'name', 'model_type', 'provider', 'model_id',
            'max_tokens', 'temperature', 'top_p',
            'frequency_penalty', 'presence_penalty',
            'is_active', 'is_default',
            'cost_per_token_rub', 'latency_ms',
            'description', 'capabilities', 'limitations'
        ]
    
    def validate(self, data):
        """Валидация данных модели"""
        # Проверка температуры
        temperature = data.get('temperature', self.instance.temperature if self.instance else 0.7)
        if temperature < 0.0 or temperature > 2.0:
            raise serializers.ValidationError("Температура должна быть в диапазоне 0.0-2.0")
        
        # Проверка Top P
        top_p = data.get('top_p', self.instance.top_p if self.instance else 1.0)
        if top_p < 0.0 or top_p > 1.0:
            raise serializers.ValidationError("Top P должен быть в диапазоне 0.0-1.0")
        
        # Проверка штрафов
        frequency_penalty = data.get('frequency_penalty', self.instance.frequency_penalty if self.instance else 0.0)
        if frequency_penalty < -2.0 or frequency_penalty > 2.0:
            raise serializers.ValidationError("Штраф за частоту должен быть в диапазоне -2.0-2.0")
        
        presence_penalty = data.get('presence_penalty', self.instance.presence_penalty if self.instance else 0.0)
        if presence_penalty < -2.0 or presence_penalty > 2.0:
            raise serializers.ValidationError("Штраф за присутствие должен быть в диапазоне -2.0-2.0")
        
        return data


class AskQuestionSerializer(serializers.Serializer):
    """Сериализатор для вопроса AI помощнику"""
    question = serializers.CharField(required=True, max_length=2000)
    conversation_id = serializers.IntegerField(required=False, allow_null=True)
    use_rag = serializers.BooleanField(default=True)
    temperature = serializers.FloatField(default=0.7, min_value=0.0, max_value=1.0)
    max_tokens = serializers.IntegerField(default=1000, min_value=1, max_value=10000)
    
    def validate_question(self, value):
        """Валидация вопроса"""
        if not value.strip():
            raise serializers.ValidationError("Вопрос не может быть пустым")
        return value.strip()
    
    def validate_conversation_id(self, value):
        """Валидация ID диалога"""
        if value is not None:
            from .models import AIConversation
            try:
                conversation = AIConversation.objects.get(id=value)
                # Проверяем, что диалог принадлежит пользователю
                request = self.context.get('request')
                if request and conversation.user != request.user:
                    raise serializers.ValidationError("Диалог не принадлежит пользователю")
            except AIConversation.DoesNotExist:
                raise serializers.ValidationError("Диалог не найден")
        return value


class RAGSearchSerializer(serializers.Serializer):
    """Сериализатор для RAG поиска"""
    query = serializers.CharField(required=True, max_length=1000)
    k = serializers.IntegerField(default=5, min_value=1, max_value=100)
    threshold = serializers.FloatField(default=0.5, min_value=0.0, max_value=1.0)
    filter_document_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        allow_empty=True
    )
    
    def validate_query(self, value):
        """Валидация запроса"""
        if not value.strip():
            raise serializers.ValidationError("Запрос не может быть пустым")
        return value.strip()


class QueryClassificationSerializer(serializers.Serializer):
    """Сериализатор для классификации запроса"""
    query = serializers.CharField(required=True, max_length=1000)
    
    def validate_query(self, value):
        """Валидация запроса"""
        if not value.strip():
            raise serializers.ValidationError("Запрос не может быть пустым")
        return value.strip()


class TestConnectionResultSerializer(serializers.Serializer):
    """Сериализатор для результатов тестирования подключения"""
    deepseek = serializers.DictField()
    embedding_service = serializers.DictField()
    vector_search = serializers.DictField()
    overall = serializers.BooleanField()


class AIStatisticsSerializer(serializers.Serializer):
    """Сериализатор для статистики AI помощника"""
    total_queries = serializers.IntegerField()
    successful_queries = serializers.IntegerField()
    success_rate = serializers.FloatField()
    average_rating = serializers.FloatField()
    active_conversations = serializers.IntegerField()
    total_tokens = serializers.IntegerField()
    query_types = serializers.ListField()