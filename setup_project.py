#!/usr/bin/env python
import os
import sys
import subprocess
import shutil
from pathlib import Path

def run_command(command, cwd=None):
    """Выполнить команду и вывести результат"""
    print(f"Выполняю: {command}")
    try:
        result = subprocess.run(
            command,
            shell=True,
            cwd=cwd,
            capture_output=True,
            text=True,
            encoding='utf-8'
        )
        if result.returncode != 0:
            print(f"Ошибка: {result.stderr}")
            return False
        print(result.stdout)
        return True
    except Exception as e:
        print(f"Исключение: {str(e)}")
        return False

def setup_project():
    """Настройка проекта"""
    print("=" * 60)
    print("Настройка проекта Цифровой платформы подстанции")
    print("=" * 60)
    
    # Определяем путь к проекту
    project_dir = Path(__file__).parent.absolute()
    
    # 1. Создаем виртуальное окружение
    print("\n1. Создание виртуального окружения...")
    venv_path = project_dir / "venv"
    if not venv_path.exists():
        run_command(f"python -m venv venv", cwd=project_dir)
    else:
        print("Виртуальное окружение уже существует")
    
    # 2. Активируем виртуальное окружение и устанавливаем зависимости
    print("\n2. Установка зависимостей...")
    
    # Для Windows
    if sys.platform == "win32":
        pip_path = venv_path / "Scripts" / "pip.exe"
        python_path = venv_path / "Scripts" / "python.exe"
    else:
        # Для Linux/Mac
        pip_path = venv_path / "bin" / "pip"
        python_path = venv_path / "bin" / "python"
    
    if pip_path.exists():
        run_command(f'"{pip_path}" install --upgrade pip', cwd=project_dir)
        run_command(f'"{pip_path}" install -r requirements.txt', cwd=project_dir)
    else:
        print(f"Ошибка: pip не найден по пути {pip_path}")
        return False
    
    # 3. Копируем .env.example в .env
    print("\n3. Настройка переменных окружения...")
    env_example = project_dir / ".env.example"
    env_file = project_dir / ".env"
    
    if env_example.exists() and not env_file.exists():
        shutil.copy(env_example, env_file)
        print(f"Создан файл {env_file}")
        print("Пожалуйста, отредактируйте .env файл с вашими настройками")
    elif env_file.exists():
        print(f"Файл {env_file} уже существует")
    else:
        print(f"Ошибка: файл {env_example} не найден")
    
    # 4. Создаем миграции
    print("\n4. Создание миграций...")
    if python_path.exists():
        run_command(f'"{python_path}" manage.py makemigrations', cwd=project_dir)
    else:
        print(f"Ошибка: python не найден по пути {python_path}")
        return False
    
    # 5. Применяем миграции
    print("\n5. Применение миграций...")
    if python_path.exists():
        run_command(f'"{python_path}" manage.py migrate', cwd=project_dir)
    else:
        return False
    
    # 6. Создаем суперпользователя
    print("\n6. Создание суперпользователя...")
    print("Для создания суперпользователя выполните команду:")
    print(f'"{python_path}" manage.py createsuperuser')
    print("Или нажмите Enter для пропуска этого шага...")
    input()
    
    # 7. Собираем статические файлы
    print("\n7. Сбор статических файлов...")
    if python_path.exists():
        run_command(f'"{python_path}" manage.py collectstatic --noinput', cwd=project_dir)
    else:
        return False
    
    # 8. Создаем базовые данные
    print("\n8. Создание базовых данных...")
    if python_path.exists():
        # Создаем проектную информацию
        run_command(f'"{python_path}" manage.py shell -c "'
                   'from apps.core.models import ProjectInfo; '
                   'ProjectInfo.objects.get_or_create(name=\"Цифровая платформа подстанции\", '
                   'defaults={\"version\": \"1.0.0\"}); '
                   'print(\"Базовая информация проекта создана\")"', cwd=project_dir)
        
        # Создаем векторное хранилище по умолчанию
        run_command(f'"{python_path}" manage.py shell -c "'
                   'from apps.documents.models import VectorStorage; '
                   'VectorStorage.objects.get_or_create(name=\"default\", '
                   'defaults={\"storage_type\": \"local\", '
                   '\"base_path\": \"storage/vector_index/\", '
                   '\"is_active\": True, '
                   '\"is_default\": True}); '
                   'print(\"Векторное хранилище создано\")"', cwd=project_dir)
    else:
        return False
    
    print("\n" + "=" * 60)
    print("Настройка проекта завершена!")
    print("=" * 60)
    print("\nДля запуска сервера выполните:")
    
    if sys.platform == "win32":
        print(f'"{python_path}" manage.py runserver')
    else:
        print(f'"{python_path}" manage.py runserver')
    
    print("\nДля входа в административную панель:")
    print("1. Перейдите по адресу: http://127.0.0.1:8000/admin/")
    print("2. Используйте данные суперпользователя")
    
    return True

if __name__ == "__main__":
    setup_project()