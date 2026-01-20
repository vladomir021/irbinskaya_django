@echo off
echo =========================================
echo Запуск сервера разработки Django
echo =========================================
echo.

echo Активация виртуального окружения...
call venv\Scripts\activate.bat

echo Запуск сервера...
echo.
echo Сервер будет доступен по адресу:
echo http://127.0.0.1:8000/
echo.
echo Админка: http://127.0.0.1:8000/admin/
echo.
echo Для остановки нажмите Ctrl+C
echo =========================================
echo.

python manage.py runserver

pause