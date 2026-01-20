import re
from typing import List, Dict, Any
from dataclasses import dataclass


@dataclass
class Chunk:
    """Класс для представления фрагмента текста"""
    text: str
    index: int
    page_number: int = None
    section: str = ""
    token_count: int = 0
    char_count: int = 0
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        self.char_count = len(self.text)
        if self.metadata is None:
            self.metadata = {}


class TextChunker:
    """Сервис для разбивки текста на фрагменты (чанки)"""
    
    # Регулярные выражения для определения границ предложений
    SENTENCE_BOUNDARIES = [
        r'(?<=[.!?])\s+(?=[А-ЯA-Z])',  # Русские и английские предложения
        r'(?<=\.)\s+(?=[А-Я])',  # Русские предложения после точки
        r'\n\s*\n',  # Пустые строки
    ]
    
    # Регулярные выражения для заголовков
    HEADER_PATTERNS = [
        r'^(Глава|Раздел|Часть|ГЛАВА|РАЗДЕЛ|ЧАСТЬ)\s+\d+[.:]?\s*.+$',
        r'^\d+[.\-]\s*.+$',  # Нумерованные заголовки: 1. Заголовок
        r'^[IVXLCDM]+[.\-]\s*.+$',  # Римские цифры
        r'^[А-Я][А-ЯА-Я\s]+\s*$',  # Заголовки заглавными буквами
    ]
    
    @staticmethod
    def chunk(text: str, chunk_size: int = 600, overlap: int = 100, 
              preserve_boundaries: bool = True, detect_sections: bool = True) -> List[Chunk]:
        """
        Разбить текст на фрагменты
        
        Args:
            text: Исходный текст
            chunk_size: Максимальный размер фрагмента в токенах
            overlap: Перекрытие между фрагментами в символах
            preserve_boundaries: Сохранять границы предложений
            detect_sections: Определять разделы/заголовки
        
        Returns:
            List[Chunk]: Список фрагментов текста
        """
        if not text.strip():
            return []
        
        # Сначала разбиваем на предложения/параграфы
        if preserve_boundaries:
            sentences = TextChunker._split_into_sentences(text)
        else:
            sentences = [text]
        
        chunks = []
        current_chunk = []
        current_length = 0
        chunk_index = 0
        
        # Определяем текущий раздел
        current_section = ""
        
        for sentence in sentences:
            sentence_length = len(sentence)
            
            # Проверяем, является ли предложение заголовком
            if detect_sections:
                section = TextChunker._detect_section(sentence)
                if section:
                    current_section = section
            
            # Если текущее предложение слишком длинное, разбиваем его
            if sentence_length > chunk_size:
                sub_chunks = TextChunker._split_long_sentence(
                    sentence, chunk_size, overlap
                )
                
                for sub_chunk in sub_chunks:
                    if current_length + len(sub_chunk) > chunk_size and current_chunk:
                        # Сохраняем текущий чанк
                        chunk_text = " ".join(current_chunk)
                        chunk = Chunk(
                            text=chunk_text,
                            index=chunk_index,
                            section=current_section,
                            token_count=TextChunker._estimate_tokens(chunk_text),
                            char_count=len(chunk_text),
                            metadata={'split_method': 'sentence_boundary'}
                        )
                        chunks.append(chunk)
                        chunk_index += 1
                        
                        # Начинаем новый чанк с перекрытием
                        current_chunk = []
                        current_length = 0
                    
                    current_chunk.append(sub_chunk)
                    current_length += len(sub_chunk)
            
            else:
                # Если добавление предложения превышает размер чанка
                if current_length + sentence_length > chunk_size and current_chunk:
                    # Сохраняем текущий чанк
                    chunk_text = " ".join(current_chunk)
                    chunk = Chunk(
                        text=chunk_text,
                        index=chunk_index,
                        section=current_section,
                        token_count=TextChunker._estimate_tokens(chunk_text),
                        char_count=len(chunk_text),
                        metadata={'split_method': 'sentence_boundary'}
                    )
                    chunks.append(chunk)
                    chunk_index += 1
                    
                    # Начинаем новый чанк с перекрытием
                    if overlap > 0 and current_chunk:
                        # Берем последние N символов для перекрытия
                        overlap_text = chunk_text[-overlap:]
                        current_chunk = [overlap_text]
                        current_length = len(overlap_text)
                    else:
                        current_chunk = []
                        current_length = 0
                
                current_chunk.append(sentence)
                current_length += sentence_length
        
        # Добавляем последний чанк, если он не пустой
        if current_chunk:
            chunk_text = " ".join(current_chunk)
            chunk = Chunk(
                text=chunk_text,
                index=chunk_index,
                section=current_section,
                token_count=TextChunker._estimate_tokens(chunk_text),
                char_count=len(chunk_text),
                metadata={'split_method': 'sentence_boundary'}
            )
            chunks.append(chunk)
        
        return chunks
    
    @staticmethod
    def _split_into_sentences(text: str) -> List[str]:
        """Разбить текст на предложения"""
        if not text.strip():
            return []
        
        # Сначала разбиваем по пустым строкам (параграфы)
        paragraphs = re.split(r'\n\s*\n', text)
        sentences = []
        
        for paragraph in paragraphs:
            paragraph = paragraph.strip()
            if not paragraph:
                continue
            
            # Разбиваем предложения внутри параграфа
            # Используем несколько паттернов для лучшего определения границ
            paragraph_sentences = re.split(
                r'(?<=[.!?])\s+(?=[А-ЯA-Z])|(?<=\.)\s+(?=[А-Я])',
                paragraph
            )
            
            # Фильтруем пустые предложения и добавляем
            sentences.extend([s.strip() for s in paragraph_sentences if s.strip()])
        
        return sentences
    
    @staticmethod
    def _split_long_sentence(sentence: str, max_length: int, overlap: int) -> List[str]:
        """Разбить длинное предложение на части"""
        words = sentence.split()
        parts = []
        current_part = []
        current_length = 0
        
        for word in words:
            word_length = len(word) + 1  # +1 для пробела
            
            if current_length + word_length > max_length and current_part:
                # Сохраняем текущую часть
                parts.append(" ".join(current_part))
                
                # Начинаем новую часть с перекрытием
                if overlap > 0:
                    # Берем последние N слов для перекрытия
                    overlap_words = current_part[-5:]  # Примерно 5 слов для перекрытия
                    current_part = overlap_words
                    current_length = sum(len(w) + 1 for w in current_part)
                else:
                    current_part = []
                    current_length = 0
            
            current_part.append(word)
            current_length += word_length
        
        # Добавляем последнюю часть
        if current_part:
            parts.append(" ".join(current_part))
        
        return parts
    
    @staticmethod
    def _detect_section(text: str) -> str:
        """Определить, является ли текст заголовком/разделом"""
        for pattern in TextChunker.HEADER_PATTERNS:
            if re.match(pattern, text.strip(), re.IGNORECASE):
                return text.strip()
        return ""
    
    @staticmethod
    def _estimate_tokens(text: str) -> int:
        """Оценить количество токенов в тексте"""
        # Примерная оценка: 1 токен ≈ 4 символа для русского текста
        # В реальной системе нужно использовать токенизатор модели
        return len(text) // 4
    
    @staticmethod
    def chunk_by_pages(text: str, page_breaks: List[int]) -> List[Chunk]:
        """
        Разбить текст по страницам
        
        Args:
            text: Исходный текст с маркерами страниц
            page_breaks: Список позиций начала страниц
        
        Returns:
            List[Chunk]: Список фрагментов по страницам
        """
        chunks = []
        
        # Если есть информация о страницах, разбиваем по ним
        if page_breaks and len(page_breaks) > 1:
            for i in range(len(page_breaks) - 1):
                start = page_breaks[i]
                end = page_breaks[i + 1] if i + 1 < len(page_breaks) else len(text)
                
                page_text = text[start:end].strip()
                if page_text:
                    chunk = Chunk(
                        text=page_text,
                        index=i,
                        page_number=i + 1,
                        token_count=TextChunker._estimate_tokens(page_text),
                        char_count=len(page_text),
                        metadata={'split_method': 'page_boundary'}
                    )
                    chunks.append(chunk)
        else:
            # Если нет информации о страницах, используем обычное разбиение
            chunks = TextChunker.chunk(text)
        
        return chunks
    
    @staticmethod
    def chunk_fixed_size(text: str, chunk_size: int = 400, overlap: int = 50) -> List[Chunk]:
        """
        Разбить текст на фрагменты фиксированного размера
        
        Args:
            text: Исходный текст
            chunk_size: Размер фрагмента в символах
            overlap: Перекрытие между фрагментами
        
        Returns:
            List[Chunk]: Список фрагментов
        """
        chunks = []
        text_length = len(text)
        start = 0
        chunk_index = 0
        
        while start < text_length:
            end = min(start + chunk_size, text_length)
            
            # Пытаемся закончить на границе предложения
            if end < text_length:
                # Ищем ближайшую границу предложения
                for lookahead in range(0, 100):  # Смотрим вперед на 100 символов
                    if end + lookahead >= text_length:
                        break
                    if text[end + lookahead] in '.!?':
                        end = end + lookahead + 1
                        break
            
            chunk_text = text[start:end].strip()
            if chunk_text:
                chunk = Chunk(
                    text=chunk_text,
                    index=chunk_index,
                    token_count=TextChunker._estimate_tokens(chunk_text),
                    char_count=len(chunk_text),
                    metadata={'split_method': 'fixed_size'}
                )
                chunks.append(chunk)
                chunk_index += 1
            
            # Сдвигаем начало с учетом перекрытия
            start = end - overlap if end - overlap > start else end
        
        return chunks