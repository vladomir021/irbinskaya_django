# diagnostic2.py
import os
import sys
import traceback

print("=" * 70)
print("ПОЛНАЯ ДИАГНОСТИКА ПРОЕКТА")
print("=" * 70)

# 1. Добавляем путь
project_path = r'C:\DOC\irbinskaya_django'
sys.path.insert(0, project_path)

# 2. Проверяем apps
print("\n🔍 1. ПРОВЕРКА APPS:")
try:
    import apps
    print("   ✓ apps/__init__.py найден")
    
    # Пробуем все приложения
    for app in ['core', 'documents', 'equipment', 'ai_assistant']:
        try:
            __import__(f'apps.{app}')
            print(f"   ✓ apps.{app} импортирован")
        except Exception as e:
            print(f"   ✗ apps.{app}: {str(e)[:50]}")
except Exception as e:
    print(f"   ✗ apps: {e}")

# 3. Проверяем decouple
print("\n🔍 2. ПРОВЕРКА DECOUPLE:")
try:
    from decouple import config
    print("   ✓ python-decouple установлен")
    
    # Тестируем config
    test_debug = config('DEBUG', default=True, cast=bool)
    print(f"   ✓ DEBUG из .env: {test_debug}")
except Exception as e:
    print(f"   ✗ python-decouple: {e}")

# 4. Загружаем настройки
print("\n🔍 3. ЗАГРУЗКА НАСТРОЕК:")
os.environ['DJANGO_SETTINGS_MODULE'] = 'backend.settings.development'

try:
    import django
    from django.conf import settings
    
    print(f"   ✓ Django {django.__version__}")
    print(f"   ✓ SECRET_KEY: {settings.SECRET_KEY[:10]}...")
    print(f"   ✓ DEBUG: {settings.DEBUG}")
    print(f"   ✓ Приложений: {len(settings.INSTALLED_APPS)}")
    
    # Проверяем каждое приложение
    print("\n   Список приложений:")
    for app in settings.INSTALLED_APPS:
        try:
            __import__(app)
            print(f"     ✓ {app}")
        except ImportError:
            print(f"     ✗ {app} - ошибка импорта")
            
except Exception as e:
    print(f"   ✗ Ошибка: {e}")
    traceback.print_exc()
    sys.exit(1)

# 5. Django setup
print("\n🔍 4. DJANGO SETUP:")
try:
    django.setup()
    print("   ✓ Django setup успешен")
    
    # Проверяем приложения Django
    from django.apps import apps as django_apps
    
    print("\n   Зарегистрированные приложения:")
    for app_config in django_apps.get_app_configs():
        print(f"     {app_config.name}: {app_config.verbose_name}")
        
except Exception as e:
    print(f"   ✗ Ошибка setup: {e}")
    traceback.print_exc()

# 6. Проверяем модели core
print("\n🔍 5. ПРОВЕРКА МОДЕЛЕЙ CORE:")
try:
    from apps.core.models import ProjectInfo
    print("   ✓ Модель ProjectInfo импортирована")
    
    # Пробуем получить поле
    fields = [f.name for f in ProjectInfo._meta.get_fields()]
    print(f"   ✓ Поля модели: {', '.join(fields[:3])}...")
    
except Exception as e:
    print(f"   ✗ Ошибка моделей: {e}")
    traceback.print_exc()

print("\n" + "=" * 70)
print("ДИАГНОСТИКА ЗАВЕРШЕНА")
print("=" * 70)

