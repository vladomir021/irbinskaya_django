import os
from backend.settings.base import *

# Debug settings for development
DEBUG = True

# Database
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': os.path.join(BASE_DIR, 'db.sqlite3'),
    }
}

# Email settings for development
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# CORS settings for development
CORS_ALLOW_ALL_ORIGINS = True

# Disable password validators for easier development
AUTH_PASSWORD_VALIDATORS = []

# Additional apps for development
INSTALLED_APPS += [
    'debug_toolbar',
]

MIDDLEWARE.insert(0, 'debug_toolbar.middleware.DebugToolbarMiddleware')

INTERNAL_IPS = [
    '127.0.0.1',
]

# Show SQL queries in console
LOGGING['loggers']['django.db.backends'] = {
    'handlers': ['console'],
    'level': 'DEBUG',
    'propagate': False,
}
# Принудительная UTF-8 кодировка
DEFAULT_CHARSET = 'utf-8'
FILE_CHARSET = 'utf-8'

# Для шаблонов
TEMPLATES[0]['OPTIONS']['string_if_invalid'] = ''
TEMPLATES[0]['OPTIONS']['debug'] = DEBUG