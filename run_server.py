#!/usr/bin/env python
import os
import sys
import subprocess
from pathlib import Path

def run_server():
    """Запуск сервера разработки"""
    project_dir = Path(__file__).parent.absolute()
    venv_path = project_dir / "venv"
    
    # Определяем путь к python
    if sys.platform == "win32":
        python_path = venv_path / "Scripts" / "python.exe"
    else:
        python_path = venv_path / "bin" / "python"
    
    if not python_path.exists():
        print("Ошибка: Python не найден в виртуальном окружении")
        print("Сначала выполните настройку проекта:")
        print("python setup_project.py")
        return False
    
    print("=" * 60)
    print("Запуск сервера разработки Django")
    print("=" * 60)
    print(f"Проект: {project_dir}")
    print(f"Python: {python_path}")
    print("=" * 60)
    print("\nСервер будет доступен по адресу:")
    print("http://127.0.0.1:8000/")
    print("\nДля остановки сервера нажмите Ctrl+C")
    print("=" * 60)
    
    try:
        subprocess.run([str(python_path), "manage.py", "runserver"], cwd=project_dir)
    except KeyboardInterrupt:
        print("\n\nСервер остановлен")
    except Exception as e:
        print(f"\nОшибка при запуске сервера: {str(e)}")
        return False
    
    return True

if __name__ == "__main__":
    run_server()