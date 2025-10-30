import os
from pathlib import Path
from dotenv import load_dotenv
load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = os.getenv('SECRET_KEY', 'dev-key')
DEBUG = os.getenv('DEBUG', 'True').lower() == 'true'
# Allow all Vercel domains, localhost, and mobile access
ALLOWED_HOSTS = [
    '127.0.0.1',
    '192.168.252.133',
    'localhost', 
    '0.0.0.0',
    '.vercel.app',  # This allows all Vercel subdomains
    'book-website-zshv.vercel.app',
    'book-website-zshv-lmgk7r5gp-sujals-projects-16143a66.vercel.app',
]

# Add any additional hosts from environment variable
if os.getenv('ALLOWED_HOSTS'):
    ALLOWED_HOSTS.extend(os.getenv('ALLOWED_HOSTS').split(','))

INSTALLED_APPS = [
    'django.contrib.admin','django.contrib.auth','django.contrib.contenttypes',
    'django.contrib.sessions','django.contrib.messages','django.contrib.staticfiles',
    'booking',"tournaments",'location_services','promotions',
    'whitenoise.runserver_nostatic',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

# Custom Authentication Backends
AUTHENTICATION_BACKENDS = [
    'booking.auth_backends.EmailOrUsernameModelBackend',  # Custom backend for email/username auth
    'django.contrib.auth.backends.ModelBackend',  # Default backend as fallback
]

ROOT_URLCONF = 'turfbooking.urls'

TEMPLATES = [{
    'BACKEND':'django.template.backends.django.DjangoTemplates',
    'DIRS':[
        BASE_DIR / 'booking' / 'templates',
    ],
    'APP_DIRS':True,
    'OPTIONS':{'context_processors':[
            'booking.context_processors.auth_roles',
            'booking.context_processors.branding',
        'django.template.context_processors.debug','django.template.context_processors.request',
        'django.contrib.auth.context_processors.auth','django.contrib.messages.context_processors.messages',
    ]},
}]

WSGI_APPLICATION = 'turfbooking.wsgi.application'

# Database configuration
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME':'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME':'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME':'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME':'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en-in'
TIME_ZONE = 'Asia/Kolkata'
USE_I18N = True
USE_TZ = True

# Static files configuration
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [
    BASE_DIR / 'booking' / 'static',
    BASE_DIR / 'static'
]

# WhiteNoise configuration for static files
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'booking:home'
LOGOUT_REDIRECT_URL = 'booking:home'

# Email Configuration
# For development, you can choose between console or SMTP
# Set USE_SMTP_EMAIL=True to send real emails, False to print to console
USE_SMTP_EMAIL = os.getenv('USE_SMTP_EMAIL', 'True').lower() == 'true'  # Set to True to send real emails

if USE_SMTP_EMAIL:
    # Use SMTP to send real emails
    EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
    EMAIL_HOST = 'smtp.gmail.com'
    EMAIL_PORT = 587
    EMAIL_USE_TLS = True
    EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER') or 'booknjoyconnect07@gmail.com'
    EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD') or 'yhct xuur yjdu dgbf'
    DEFAULT_FROM_EMAIL = os.getenv('DEFAULT_FROM_EMAIL') or 'booknjoyconnect07@gmail.com'
    EMAIL_USE_SSL = False
else:
    # Use console backend for development (emails printed to terminal)
    EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
    DEFAULT_FROM_EMAIL = 'noreply@turfbooking.local'

# OTP Configuration
OTP_EXPIRY_MINUTES = 10  # OTP expires after 10 minutes
PASSWORD_RESET_TIMEOUT = 3600  # Password reset link expires after 1 hour

# Base URL for callbacks and redirects
BASE_URL = os.getenv('BASE_URL', 'http://127.0.0.1:8000')

# PhonePe Configuration - Mock Payment Mode
# Set to True for fake/test payments, False for real payments
PHONEPE_DEMO_MODE = True  # Always True for testing
PHONEPE_MERCHANT_ID = os.getenv('PHONEPE_MERCHANT_ID', 'PGTESTPAYUAT')
PHONEPE_MERCHANT_USER_ID = os.getenv('PHONEPE_MERCHANT_USER_ID', 'MUID123')
PHONEPE_SALT_KEY = os.getenv('PHONEPE_SALT_KEY', '099eb0cd-02cf-4e2a-8aca-3e6c6aff0399')
PHONEPE_SALT_INDEX = os.getenv('PHONEPE_SALT_INDEX', '1')
PHONEPE_BASE_URL = os.getenv('PHONEPE_BASE_URL', 'https://api-preprod.phonepe.com/apis/pg-sandbox')

# Payment Settings
PAYMENT_TEST_MODE = os.getenv('PAYMENT_TEST_MODE', 'True').lower() == 'true'
PAYMENT_HOLD_MINUTES = int(os.getenv('PAYMENT_HOLD_MINUTES', '7'))

# Google Maps API (optional - for enhanced location features)
GOOGLE_MAPS_API_KEY = os.getenv('GOOGLE_MAPS_API_KEY', '')

# For user-uploaded files (videos, images, etc.)
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / "media"

# Security settings for production
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# CSRF settings
CSRF_TRUSTED_ORIGINS = [
    "https://*.vercel.app",
    "https://book-website-zshv.vercel.app",
    "https://book-website-zshv-lmgk7r5gp-sujals-projects-16143a66.vercel.app",
    "http://localhost:8000",
    "http://127.0.0.1:8000"
]

# Logging configuration
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
        },
    },
    'root': {
        'handlers': ['console'],
    },
}

# Twilio WhatsApp Configuration
TWILIO_ACCOUNT_SID = os.getenv('TWILIO_ACCOUNT_SID', '')  # Your Twilio Account SID
TWILIO_AUTH_TOKEN = os.getenv('TWILIO_AUTH_TOKEN', '')  # Your Twilio Auth Token
TWILIO_WHATSAPP_NUMBER = os.getenv('TWILIO_WHATSAPP_NUMBER', 'whatsapp:+14155238886')  # Twilio WhatsApp Sandbox number

# Twilio SMS Configuration
TWILIO_SMS_ACCOUNT_SID = os.getenv('TWILIO_SMS_ACCOUNT_SID', 'ACbf57691439ff4178b8d09a7a08fe9d4e')  # Your Twilio Account SID
TWILIO_SMS_AUTH_TOKEN = os.getenv('TWILIO_SMS_AUTH_TOKEN', 'a45098aff0bbfb7f8b6efdc4d70e3492')  # Your Twilio Auth Token
TWILIO_SMS_PHONE_NUMBER = os.getenv('TWILIO_SMS_PHONE_NUMBER', '+12184844917')  # Your Twilio phone number (e.g., +1234567890)
TWILIO_SMS_ENABLED = os.getenv('TWILIO_SMS_ENABLED', 'True').lower() == 'true'  # Enable/disable SMS service