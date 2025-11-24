"""
Django settings for config project.
"""

from pathlib import Path
import os

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


# Quick-start development settings - unsuitable for production
# See https://docs.djangoproject.com/en/5.0/howto/deployment/checklist/

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = 'django-insecure-change-this-in-production'

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

ALLOWED_HOSTS = []


# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django_htmx',
    'core',
    'users',  # User app - handles base user authentication
    'owners',  # Owner app - handles owner-specific data
    'admins',  # Admin app - handles admin-specific data
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'users.middleware.RoleBasedAccessMiddleware',  # Role-based access control (must be after AuthenticationMiddleware)
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'django_htmx.middleware.HtmxMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'


# Database
# https://docs.djangoproject.com/en/5.0/ref/settings/#databases

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}


# Password validation
# https://docs.djangoproject.com/en/5.0/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/5.0/topics/i18n/

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'UTC'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.0/howto/static-files/

STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Media files
MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Default primary key field type
# https://docs.djangoproject.com/en/5.0/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Custom User Model
AUTH_USER_MODEL = 'users.User'

# Admin email configuration (for special admin login)
ADMIN_EMAIL_DOMAIN = '@booknjoy.admin'  # Special domain for admin emails
ADMIN_LOGIN_EMAILS = [
    'admin@booknjoy.admin',  # Default admin email
]

# Caching Configuration
# Using in-memory cache for development (upgrade to Redis/Memcached for production)
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'LOCATION': 'unique-snowflake',
        'OPTIONS': {
            'MAX_ENTRIES': 1000,
        },
        # Shorter timeout in development for faster sync, longer in production
        'TIMEOUT': 10 if DEBUG else 300,  # 10 seconds in dev, 5 minutes in prod
    }
}

# Cache middleware settings
CACHE_MIDDLEWARE_ALIAS = 'default'
CACHE_MIDDLEWARE_SECONDS = 10 if DEBUG else 300  # 10 seconds in dev, 5 minutes in prod
CACHE_MIDDLEWARE_KEY_PREFIX = 'booknjoy'

# Session Configuration
SESSION_COOKIE_AGE = 1209600  # 2 weeks in seconds (default, can be overridden per session)
SESSION_EXPIRE_AT_BROWSER_CLOSE = False  # Allow per-session expiry control (set_expiry() will work correctly)
SESSION_SAVE_EVERY_REQUEST = True  # Save session on every request to ensure cross-tab synchronization
SESSION_COOKIE_SECURE = False  # Set to True in production with HTTPS
SESSION_COOKIE_HTTPONLY = True  # Prevent JavaScript access to session cookie
SESSION_COOKIE_SAMESITE = 'Lax'  # Allows cross-tab session sharing within same site
SESSION_COOKIE_DOMAIN = None  # None means cookie is set for current domain (allows cross-tab sharing)
SESSION_COOKIE_PATH = '/'  # Cookie available for entire site (ensures cross-tab synchronization)
SESSION_COOKIE_NAME = 'sessionid'  # Default session cookie name (explicit for clarity)
SESSION_ENGINE = 'django.contrib.sessions.backends.db'  # Use database backend for reliable persistence

# Logging Configuration for debugging session issues
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'loggers': {
        'core.views': {
            'handlers': ['console'],
            'level': 'DEBUG' if DEBUG else 'INFO',
            'propagate': False,
        },
        'users.views': {
            'handlers': ['console'],
            'level': 'DEBUG' if DEBUG else 'INFO',
            'propagate': False,
        },
    },
}

# Email Configuration
# Using Gmail SMTP to send actual emails

EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = 'booknjoyhelp9@gmail.com'
# IMPORTANT: Use App Password, not regular password
# To generate App Password:
# 1. Go to Google Account settings (https://myaccount.google.com/)
# 2. Enable 2-Step Verification (if not already enabled)
# 3. Go to App Passwords (https://myaccount.google.com/apppasswords)
# 4. Generate a new app password for "Mail"
# 5. Copy the 16-character password (without spaces)
# 6. Replace 'YOUR_APP_PASSWORD_HERE' below with your actual app password
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', 'YOUR_APP_PASSWORD_HERE')  # Replace with your Gmail App Password

DEFAULT_FROM_EMAIL = 'booknjoyhelp9@gmail.com'
SERVER_EMAIL = 'booknjoyhelp9@gmail.com'

# Fallback: File-based backend for testing (uncomment to use instead of SMTP)
# EMAIL_BACKEND = 'django.core.mail.backends.filebased.EmailBackend'
# EMAIL_FILE_PATH = BASE_DIR / 'emails'  # Directory where emails will be saved

