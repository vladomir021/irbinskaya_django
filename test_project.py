# test_project.py

import os
import sys

# Добавим путь к проекту
sys.path.insert(0, r'C:\DOC\irbinskaya_django')

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings.development')

print('Starting Django...')
try:
    import django
    django.setup()
    print('Django setup complete')
    
    from django.conf import settings
    print(f'Project: {settings.SECRET_KEY[:10]}...')
    print(f'Apps: {len(settings.INSTALLED_APPS)} installed')
    
except Exception as e:
    print(f'Error: {e}')
    import traceback
    traceback.print_exc()


