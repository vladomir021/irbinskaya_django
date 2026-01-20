@echo off
echo =========================================
echo Упрощенная настройка для Windows
echo =========================================
echo.

echo 1. Проверка Python...
python --version
if %ERRORLEVEL% NEQ 0 (
    echo Python не найден! Установите Python 3.9+
    pause
    exit /b 1
)

echo 2. Создание виртуального окружения...
if not exist venv python -m venv venv

echo 3. Активация виртуального окружения...
call venv\Scripts\activate.bat

echo 4. Установка Django и основных пакетов...
pip install Django==4.2.16
pip install djangorestframework
pip install django-filter
pip install django-cors-headers

echo 5. Установка фронтенд пакетов...
pip install django-bootstrap5
pip install django-fontawesome

echo 6. Установка AI и обработки документов...
pip install openai
pip install PyPDF2
pip install python-docx
pip install Pillow
pip install requests
pip install python-dotenv

echo 7. Копирование настроек...
if not exist .env copy .env.example .env
echo Файл .env создан!

echo 8. Миграции базы данных...
python manage.py makemigrations
python manage.py migrate

echo 9. Суперпользователь (нажмите Enter чтобы пропустить)...
python manage.py createsuperuser || echo Можно создать позже

echo 10. Статические файлы...
python manage.py collectstatic --noinput

echo.
echo =========================================
echo ГОТОВО!
echo =========================================
echo.
echo Для запуска сервера выполните:
echo runserver.bat
echo.
pause