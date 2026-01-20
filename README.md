# Цифровая платформа управления технической документацией подстанции

## Описание
Цифровая платформа для управления технической документацией подстанции с интеграцией AI помощника для семантического поиска и анализа документов.

## Основные возможности
- Гибридное хранение документов (Django Media + внешние диски)
- AI помощник с семантическим поиском (RAG система)
- Интеллектуальная классификация документов
- Интеграция с внешними носителями (диски E:, F: и т.д.)
- Адаптивный веб-интерфейс

## Стек технологий
- **Backend**: Python 3.9+, Django 4.2+, Django REST Framework
- **Database**: PostgreSQL / SQLite (для разработки)
- **AI**: DeepSeek API, FAISS для векторного поиска
- **Frontend**: HTML5, CSS3, JavaScript, Bootstrap 5, Chart.js
- **Document processing**: PyPDF2, pdfplumber, python-docx

## Быстрый старт

### Установка для разработки
```bash
# 1. Клонировать репозиторий
git clone <repository-url>
cd irbinskaya_django

# 2. Создать виртуальное окружение
python -m venv venv

# 3. Активировать окружение
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# 4. Установить зависимости
pip install -r requirements.txt

# 5. Настройка переменных окружения
cp .env.example .env
# Отредактировать .env файл

# 6. Применить миграции
python manage.py migrate

# 7. Создать суперпользователя
python manage.py createsuperuser

# 8. Запустить сервер
python manage.py runserver