# apps/documents/services/document_analyzer.py
import logging
import re
from typing import Dict, Any, Optional
from ..models import Document, DocumentCategory
from apps.ai_assistant.services.deepseek_client import DeepSeekClient

logger = logging.getLogger(__name__)


class DocumentAnalyzer:
    """Сервис для автоматического анализа и заполнения документов с помощью AI"""
    
    def __init__(self):
        self.deepseek_client = DeepSeekClient()
    
    def analyze_document(self, document: Document) -> Dict[str, Any]:
        """
        Проанализировать документ и заполнить метаданные
        
        Args:
            document: Документ для анализа
        
        Returns:
            Словарь с результатами анализа
        """
        try:
            # Получаем текст документа
            if not document.content:
                return {
                    'success': False,
                    'error': 'Документ не содержит текста для анализа'
                }
            
            text = document.content[:5000]  # Ограничиваем текст для анализа
            
            # Анализируем с помощью AI
            analysis_result = self._analyze_with_ai(text, document.title)
            
            # Применяем результаты анализа
            updated_fields = self._apply_analysis_results(document, analysis_result)
            
            return {
                'success': True,
                'updated_fields': updated_fields,
                'analysis': analysis_result
            }
            
        except Exception as e:
            logger.error(f"Error analyzing document {document.id}: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _analyze_with_ai(self, text: str, title: str) -> Dict[str, Any]:
        """
        Анализировать текст документа с помощью AI
        
        Args:
            text: Текст документа
            title: Название документа
        
        Returns:
            Результаты анализа
        """
        system_prompt = """Ты - эксперт по технической документации на подстанциях.
        Проанализируй документ и определи:
        1. Тип документа (инструкция, протокол, паспорт, схема, чертеж, акт, отчет, журнал, программа, бланк, распоряжение, план, другое)
        2. Категорию (если можно определить)
        3. Ключевые слова (7-10 наиболее важных слов/фраз)
        4. Номер документа (если есть в тексте)
        5. Оборудование (если упоминается)
        
        Верни ответ в формате JSON:
        {
            "doc_type": "тип_документа",
            "suggested_category": "предлагаемая_категория",
            "keywords": ["ключевое_слово1", "ключевое_слово2"],
            "doc_number": "номер_документа_или_null",
            "equipment": "оборудование_или_null",
            "confidence": 0.95
        }
        
        Доступные типы документов: instruction, protocol, passport, scheme, drawing, act, report, journal, program, order, directive, plan, other"""
        
        try:
            response = self.deepseek_client.chat_completion(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Название: {title}\n\nТекст документа:\n{text[:3000]}"}
                ],
                temperature=0.3,
                max_tokens=500
            )
            
            # Парсим JSON ответ
            result_text = response['content'].strip()
            
            # Извлекаем JSON из ответа
            json_match = re.search(r'\{.*\}', result_text, re.DOTALL)
            if json_match:
                import json
                result = json.loads(json_match.group())
            else:
                # Если не удалось распарсить JSON, возвращаем значения по умолчанию
                result = {
                    'doc_type': 'other',
                    'suggested_category': '',
                    'keywords': self._extract_keywords(text),
                    'doc_number': self._extract_doc_number(text, title),
                    'equipment': None,
                    'confidence': 0.5
                }
            
            # Добавляем метаданные
            result['ai_model'] = response.get('model', 'unknown')
            result['tokens_used'] = response.get('usage', {}).get('total_tokens', 0)
            
            return result
            
        except Exception as e:
            logger.error(f"Error in AI analysis: {e}")
            # Возвращаем значения по умолчанию в случае ошибки
            return {
                'doc_type': 'other',
                'suggested_category': '',
                'keywords': self._extract_keywords(text),
                'doc_number': self._extract_doc_number(text, title),
                'equipment': None,
                'confidence': 0.0,
                'error': str(e)
            }
    
    def _apply_analysis_results(self, document: Document, analysis: Dict[str, Any]) -> Dict[str, Any]:
        """
        Применить результаты анализа к документу
        
        Args:
            document: Документ для обновления
            analysis: Результаты анализа
        
        Returns:
            Словарь с обновленными полями
        """
        updated_fields = {}
        
        # Обновляем тип документа если уверенность высокая
        if analysis.get('confidence', 0) > 0.7:
            doc_type = analysis.get('doc_type')
            if doc_type and doc_type in dict(Document.DOCUMENT_TYPES):
                if document.doc_type != doc_type:
                    document.doc_type = doc_type
                    updated_fields['doc_type'] = doc_type
        
        # Обновляем номер документа
        doc_number = analysis.get('doc_number')
        if doc_number and doc_number != 'null' and doc_number.lower() != 'none':
            if document.doc_number != doc_number:
                document.doc_number = doc_number
                updated_fields['doc_number'] = doc_number
        
        # Обновляем ключевые слова
        keywords = analysis.get('keywords', [])
        if keywords and isinstance(keywords, list):
            current_keywords = set(document.keywords.split(', ') if document.keywords else [])
            new_keywords = set([str(k).strip() for k in keywords if k])
            all_keywords = list(current_keywords.union(new_keywords))
            
            if all_keywords:
                keywords_str = ', '.join(all_keywords[:15])  # Ограничиваем количество
                if document.keywords != keywords_str:
                    document.keywords = keywords_str
                    updated_fields['keywords'] = keywords_str
        
        # Ищем или создаем категорию
        suggested_category = analysis.get('suggested_category')
        if suggested_category and analysis.get('confidence', 0) > 0.6:
            category = self._get_or_create_category(suggested_category)
            if category and document.category != category:
                document.category = category
                updated_fields['category'] = category.name
        
        # Сохраняем изменения если есть что сохранять
        if updated_fields:
            document.save()
        
        return updated_fields
    
    def _extract_keywords(self, text: str) -> list:
        """Извлечь ключевые слова из текста (простой алгоритм)"""
        # Простая реализация - можно улучшить
        import string
        
        # Удаляем пунктуацию
        text = text.translate(str.maketrans('', '', string.punctuation))
        
        # Разбиваем на слова
        words = text.lower().split()
        
        # Исключаем стоп-слова
        stop_words = {'и', 'в', 'на', 'с', 'по', 'для', 'от', 'до', 'из', 'у', 'о', 'об', 'за', 'к', 'же', 'бы', 'ли', 'то', 'не', 'но', 'а', 'или', 'что', 'это', 'как', 'так', 'вот', 'все', 'его', 'ее', 'их', 'им', 'ним', 'ими', 'него', 'нее', 'них', 'нем', 'нём', 'ими', 'ею'}
        
        # Считаем частоту слов
        from collections import Counter
        word_counts = Counter(words)
        
        # Убираем стоп-слова и короткие слова
        filtered_words = {word: count for word, count in word_counts.items() 
                         if word not in stop_words and len(word) > 3}
        
        # Возвращаем топ-10 слов
        return [word for word, _ in filtered_words.most_common(10)]
    
    def _extract_doc_number(self, text: str, title: str) -> Optional[str]:
        """Извлечь номер документа из текста"""
        # Ищем паттерны номеров документов
        patterns = [
            r'№\s*([\w\-/]+)',  # № 123/а
            r'№([\w\-/]+)',     # №123/а
            r'номер[:\s]+([\w\-/]+)',  # номер: 123/а
            r'документ[:\s]+([\w\-/]+)',  # документ: 123/а
            r'([A-ZА-Я]{1,3}[-/]\d+[/\w]*)',  # ABC-123/а
            r'(\d{1,4}[-/]\d{1,4})',  # 123-456
        ]
        
        # Проверяем сначала заголовок
        for pattern in patterns:
            match = re.search(pattern, title, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        
        # Затем текст
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        
        return None
    
    def _get_or_create_category(self, category_name: str) -> Optional[DocumentCategory]:
        """Найти или создать категорию"""
        if not category_name.strip():
            return None
        
        try:
            # Ищем существующую категорию
            category = DocumentCategory.objects.filter(
                name__iexact=category_name
            ).first()
            
            if not category:
                # Создаем новую категорию
                category = DocumentCategory.objects.create(
                    name=category_name,
                    slug=self._create_slug(category_name),
                    category_type='SECTION'
                )
            
            return category
            
        except Exception as e:
            logger.error(f"Error creating category {category_name}: {e}")
            return None
    
    def _create_slug(self, text: str) -> str:
        """Создать slug из текста"""
        import unicodedata
        import re
        
        # Нормализуем Unicode
        text = unicodedata.normalize('NFKD', text)
        
        # Преобразуем в ASCII
        text = text.encode('ascii', 'ignore').decode('ascii')
        
        # Заменяем не-буквенно-цифровые символы на дефисы
        text = re.sub(r'[^\w\s-]', '', text.lower())
        
        # Заменяем пробелы на дефисы
        text = re.sub(r'[-\s]+', '-', text)
        
        return text.strip('-')
    
    def batch_analyze(self, documents: list, batch_size: int = 5) -> list:
        """
        Пакетный анализ документов
        
        Args:
            documents: Список документов
            batch_size: Размер пакета
        
        Returns:
            Список результатов
        """
        results = []
        
        for i in range(0, len(documents), batch_size):
            batch = documents[i:i + batch_size]
            
            for document in batch:
                try:
                    result = self.analyze_document(document)
                    results.append({
                        'document_id': document.id,
                        'document_title': document.title,
                        **result
                    })
                except Exception as e:
                    results.append({
                        'document_id': document.id,
                        'document_title': document.title,
                        'success': False,
                        'error': str(e)
                    })
        
        return results