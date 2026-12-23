"""
Django settings for myproject project.
"""

from pathlib import Path
import os
import sys
# # Add the HR project's root to the Python path so its apps (e.g., org) can be imported.
# HR_PROJECT_ROOT = r"c:\\Users\\Pro\\Desktop\\PROJECT\\Live\\HR\\myproject"
# if HR_PROJECT_ROOT not in sys.path:
#     sys.path.append(HR_PROJECT_ROOT)
import ssl
import django
from dotenv import load_dotenv
from yaml import compose


# Load environment variables from a .env file
load_dotenv()

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# ==============================================================================
#  Core Settings
# ==============================================================================

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.getenv("SECRET_KEY")

# SECURITY WARNING: don't run with debug turned on in production!
# DEBUG = os.getenv("DEBUG", "True") == "True"
DEBUG = os.getenv("DEBUG", "False").lower() == "true"
# DEBUG="false"

# ALLOWED_HOSTS = ['*'] # Change to specific domain names in production
ALLOWED_HOSTS = [
    '*',  # Allow all hosts (not recommended for production)
    "tenant1.com",
    "tenant2.com",
    "tenant3.com",
    "yourmainapp.com",
    "whatsapp-1-laundry-2-compose.xqqhik.easypanel.host",
    "powervoice.ng",
    "www.powervoice.ng",
    ".powervoice.ng",
    "powerheart.ng",
    "www.powerheart.ng",
    ".powerheart.ng",
]

# CSRF trusted origins for cross-site requests
CSRF_TRUSTED_ORIGINS = [
    "https://whatsapp-1-laundry-2-compose.xqqhik.easypanel.host",
    "https://powervoice.ng",
    "http://powervoice.ng",
    "https://www.powervoice.ng",
    "http://www.powervoice.ng",
    "https://powerheart.ng",
    "http://powerheart.ng",
    "https://www.powerheart.ng",
    "http://www.powerheart.ng",
]

# ==============================================================================
#  Application Definition
# ==============================================================================

INSTALLED_APPS = [
    # My apps
    'myapp', # Correct app name

    # Django apps
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # Third-party apps
    'crispy_forms',
    'crispy_bootstrap5', # Needed for Bootstrap 5 template pack
    'whitenoise.runserver_nostatic', # For serving static files in development
    'django.contrib.humanize',
    'django_otp',
    'django_otp.plugins.otp_totp',
    'django_otp.plugins.otp_static',
    'django_otp.plugins.otp_email',
    'django_htmx',   # optional, for enhanced HTMX support
    'django_celery_beat', # Added for celery beat admin
    "customer",  # Add the customer app to INSTALLED_APPS
    # "org",  # Include org app for Location and related models
  
    # Allauth apps
    'django.contrib.sites',
    'allauth',
    'allauth.account',
    'allauth.socialaccount',
    # Add providers if needed, e.g.:
    'allauth.socialaccount.providers.google',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware', # For serving static files in production
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    "myapp.tenant_middleware.TenantMiddleware",
    "myapp.middleware.CSRFDynamicOriginMiddleware",

    # Allauth middleware
    'allauth.account.middleware.AccountMiddleware',
    'django_htmx.middleware.HtmxMiddleware',  # ✅ valid middlewar

]

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [os.path.join(BASE_DIR, 'static')]



ROOT_URLCONF = 'myproject.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [os.path.join(BASE_DIR, 'templates')],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'myapp.context_processors.tenant_assets',
            ],
        },
    },
]

WSGI_APPLICATION = 'myproject.wsgi.application'

# ==============================================================================
#  Database & Auth
# ==============================================================================

import dj_database_url

# Use SQLite locally (dev only)
# DATABASES = {
#     'default': {
#         'ENGINE': 'django.db.backends.sqlite3',
#         'NAME': BASE_DIR / 'db.sqlite3',
#     }
# }

# Use DATABASE_URI env var if set and non-empty; otherwise fall back to local SQLite
_database_uri = os.getenv("DATABASE_URI", "").strip()
if not _database_uri:
    _database_uri = f"sqlite:///{os.path.join(BASE_DIR, 'db.sqlite3')}"

_db_config = dj_database_url.parse(
    _database_uri,
    conn_max_age=600,
    conn_health_checks=True,
)
if _db_config.get('ENGINE') == 'django.db.backends.postgresql':
    _opts = _db_config.setdefault('OPTIONS', {})
    if 'connect_timeout' not in _opts:
        _opts['connect_timeout'] = 30
    _opts['options'] = '-c statement_timeout=30000'
DATABASES = {
    'default': _db_config,
    # Remote target database for migrated HR data
    'remote': dj_database_url.parse(
        "postgres://postgres:postgres@24.144.119.35:5439/laundry_db?connect_timeout=100",
        conn_max_age=600,
    ),
}
print("Using DB:", DATABASES['default']['ENGINE'], "at", DATABASES['default'].get('HOST', 'local SQLite'))
DATABASES1 = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}


# ddd
# AUTH_USER_MODEL = 'myapp.CustomUser' # Correct user model reference
AUTH_USER_MODEL = 'myapp.CustomUser'


AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LOGIN_REDIRECT_URL = 'laundry:customer_order'
LOGOUT_REDIRECT_URL = 'laundry:login'
LOGIN_URL = 'laundry:login'


# ==============================================================================
#  Internationalization & Time
# ==============================================================================

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Africa/Lagos'
USE_I18N = True
USE_TZ = True

# ==============================================================================
#  Static & Media Files
# ==============================================================================

STATIC_URL = 'static/'
STATICFILES_DIRS = [os.path.join(BASE_DIR, 'static')]
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')

MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')


def get_csrf_trusted_origins():
    """
    Dynamically fetch CSRF_TRUSTED_ORIGINS from active tenants.
    Called at runtime to include all active tenant subdomains.
    """
    origins = [
        "https://whatsapp-1-vectra-laundry-app.xqqhik.easypanel.host",  # Fallback/production
    ]
    
    try:
        # Import here to avoid circular imports at settings load time
        from myapp.models import Tenant
        from django.conf import settings
        
        # Get all active tenants
        active_tenants = Tenant.objects.filter(is_active=True)
        
        for tenant in active_tenants:
            if tenant.subdomain:
                # Add common deployment patterns
                origins.append(f"https://{tenant.subdomain}.xqqhik.easypanel.host")
                origins.append(f"https://vectra-laundry-app.qgmg5v.easypanel.host")
                origins.append(f"https://{tenant.subdomain}.localhost:8000")
                origins.append(f"http://{tenant.subdomain}.localhost:8000")
                origins.append(f"http://{tenant.subdomain}.127.0.0.1:8000")
                origins.append(f"http://{tenant.subdomain}.127.0.0.1:8002")
        
        # Remove duplicates while preserving order
        seen = set()
        unique_origins = []
        for origin in origins:
            if origin not in seen:
                seen.add(origin)
                unique_origins.append(origin)
        
        return unique_origins
    except Exception as e:
        # If database isn't ready yet, return fallback origins
        import logging
        logging.getLogger(__name__).warning(f"Could not load tenant origins: {e}")
        return origins

raw_origins = os.getenv("CSRF_TRUSTED_ORIGINS", "")
CSRF_TRUSTED_ORIGINS = [origin.strip() for origin in raw_origins.split(",") if origin.strip()]
# Default CSRF_TRUSTED_ORIGINS (fallback until database is ready)
CSRF_TRUSTED_ORIGINS.extend([
     "https://whatsapp-1-vectra-laundry-app.xqqhik.easypanel.host",
     "https://vectra-laundry-app.qgmg5v.easypanel.host/",
    "http://dignityconcept.tech",
    "https://dignityconcept.tech",
    "http://www.dignityconcept.tech",
    "https://www.dignityconcept.tech",
    "http://vectra.ng",
    "https://vectra.ng",
    "http://www.vectra.ng",
    "https://www.vectra.ng",
    "https://whatsapp-1-laundry-2-compose.xqqhik.easypanel.host",
    "https://whatsapp-1-laundry-2-compose.xqqhik.easypanel.host",
    "https://laundry-combo-celery-laundry-combo-suite.cn2yy4.easypanel.host",
    "https://powervoice.ng",
    "http://powervoice.ng",
    "https://www.powervoice.ng",
    "http://www.powervoice.ng",
    "https://powerheart.ng",
    "http://powerheart.ng",
    "https://www.powerheart.ng",
    "http://www.powerheart.ng",
])






# ==============================================================================
#  Third-party App Settings
# ==============================================================================

CRISPY_ALLOWED_TEMPLATE_PACKS = "bootstrap5"
CRISPY_TEMPLATE_PACK = "bootstrap5"

# ==============================================================================
#  Default
# ==============================================================================

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
SITE_ID = 1




# ✅ Required for django-allauth
SITE_ID = 1
AUTHENTICATION_BACKENDS = [
    'django.contrib.auth.backends.ModelBackend',  # default
    'allauth.account.auth_backends.AuthenticationBackend',  # allauth
]

# Django-allauth configuration
ACCOUNT_LOGIN_METHODS = {'email'}
ACCOUNT_SIGNUP_FIELDS = ['email*', 'password1*', 'password2*']
ACCOUNT_USER_MODEL_USERNAME_FIELD = None
# ACCOUNT_EMAIL_REQUIRED = True
# ACCOUNT_USERNAME_REQUIRED = False
# ACCOUNT_AUTHENTICATION_METHOD = 'email'
ACCOUNT_UNIQUE_EMAIL = True
ACCOUNT_EMAIL_VERIFICATION = 'optional'  # Change to 'mandatory' in production






# Social account settings
SOCIALACCOUNT_AUTO_SIGNUP = True
# ACCOUNT_EMAIL_VERIFICATION = "none"
SOCIALACCOUNT_QUERY_EMAIL = True
SOCIALACCOUNT_ADAPTER = 'myapp.adapter.MySocialAccountAdapter'
# SOCIALACCOUNT_ADAPTER = 'users.adapters.CustomSocialAccountAdapter'
ACCOUNT_ADAPTER = 'allauth.account.adapter.DefaultAccountAdapter'



# Configure allauth social providers to avoid SocialApp.DoesNotExist
# SOCIALACCOUNT_PROVIDERS = {
#     'google': {
#         'APP': {
#             'client_id': 'your-client-id',
#             'secret': 'your-secret',
#             'key': ''
#         }
#     }
# }


SITE_URL = 'http://localhost:8000'







# ==============================================================================
#  Email Configuration
# ==============================================================================





import os


EMAIL_PROVIDER = os.getenv("EMAIL_PROVIDER", "gmail")
print("Using email provider:", EMAIL_PROVIDER)

# if EMAIL_PROVIDER == "gmail":
#     EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
#     EMAIL_HOST = "smtp.gmail.com"
#     # EMAIL_PORT = 465
#     EMAIL_PORT = 587
#     # EMAIL_USE_SSL = True
#     # EMAIL_USE_TLS = False
#     EMAIL_USE_SSL = False
#     EMAIL_USE_TLS = True
#     EMAIL_HOST_USER = os.getenv("GMAIL_USER")
#     EMAIL_HOST_PASSWORD = os.getenv("GMAIL_PASS")
#     DEFAULT_FROM_EMAIL = f"Dignity Concept <{EMAIL_HOST_USER}>"

# elif EMAIL_PROVIDER == "vectra":
#     EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
#     EMAIL_HOST = "mail.vectra.ng"
#     # EMAIL_PORT = 465
#     EMAIL_PORT = 587   # ✅ use 587, not 465
#     # EMAIL_USE_SSL = True
#     # EMAIL_USE_TLS = False
    
#     EMAIL_USE_SSL = False
#     EMAIL_USE_TLS = True
#     EMAIL_HOST_USER = os.getenv("VECTRA_USER")
#     EMAIL_HOST_PASSWORD = os.getenv("VECTRA_PASS")
#     DEFAULT_FROM_EMAIL = f"Vectra Laundry <{EMAIL_HOST_USER}>"


import os

EMAIL_PROVIDER = os.getenv("EMAIL_PROVIDER", "gmail")


EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
# settings.py
# EMAIL_BACKEND = "myproject.email_backend.FallbackEmailBackend"

if EMAIL_PROVIDER == "gmail":
    EMAIL_HOST = "smtp.gmail.com"
    EMAIL_PORT = 587
    EMAIL_USE_TLS = True
    EMAIL_USE_SSL = False
    EMAIL_HOST_USER = os.getenv("GMAIL_USER")
    EMAIL_HOST_PASSWORD = os.getenv("GMAIL_PASS")
    DEFAULT_FROM_EMAIL = f"Dignity Concept <{EMAIL_HOST_USER}>"

elif EMAIL_PROVIDER == "vectra":
    EMAIL_HOST = "mail.vectra.ng"
    EMAIL_PORT = 587   # ✅ confirmed open
    EMAIL_USE_TLS = True
    EMAIL_USE_SSL = False
    EMAIL_HOST_USER = os.getenv("VECTRA_USER")
    EMAIL_HOST_PASSWORD = os.getenv("VECTRA_PASS")
    DEFAULT_FROM_EMAIL = f"Vectra Laundry <{EMAIL_HOST_USER}>"






PAYSTACK_PUBLIC_KEY = os.getenv("PAYSTACK_PUBLIC_KEY")
PAYSTACK_SECRET_KEY = os.getenv("PAYSTACK_SECRET_KEY")  # ⚠️ REPLACE THIS WITH YOUR SECRET KEY
# PAYSTACK_PAYMENT_AMOUNT = 1550000  # Amount in kobo (e.g., 999 kobo = 9.99 NGN)

# Google Maps API Key
GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY", "YOUR_PLACEHOLDER_KEY")

# ==============================================================================
#  Redis & Celery Configuration (RabbitMQ as Default)
# ==============================================================================

import os
import re
import urllib.parse

def get_rabbitmq_broker_url():
    rmq_user = os.getenv("RABBITMQ_DEFAULT_USER", "agobadaniel")
    rmq_pass = os.getenv("RABBITMQ_DEFAULT_PASS", "@Ajibandele13&")
    rmq_host = os.getenv("RABBITMQ_HOST", "vectra-rabbitmq")
    rmq_port = os.getenv("RABBITMQ_PORT", "5672")
    rmq_vhost = os.getenv("RABBITMQ_DEFAULT_VHOST", "/")
    quoted_user = urllib.parse.quote(rmq_user, safe='')
    quoted_pass = urllib.parse.quote(rmq_pass, safe='')
    vhost_part = "%2F" if rmq_vhost == "/" else urllib.parse.quote(rmq_vhost.lstrip("/"), safe='')
    return f"amqp://{quoted_user}:{quoted_pass}@{rmq_host}:{rmq_port}/{vhost_part}"

BROKER_TYPE = os.getenv("BROKER_TYPE", "rabbitmq").strip().lower()
WORKER_URL = os.getenv("WORKER_URL", "").strip()
REDIS_URL = os.getenv("REDIS_URL", "").strip()
CELERY_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", "").strip()

# Determine broker: defaults to RabbitMQ
if BROKER_TYPE == "rabbitmq" or WORKER_URL.startswith("amqp://") or (not WORKER_URL and bool(os.getenv("RABBITMQ_HOST") or os.getenv("RABBITMQ_DEFAULT_USER"))):
    CELERY_BROKER_URL = WORKER_URL if WORKER_URL.startswith("amqp://") else get_rabbitmq_broker_url()
    CELERY_RESULT_BACKEND = CELERY_RESULT_BACKEND or "rpc://"

    # RabbitMQ cannot serve as Django cache; use Redis if REDIS_URL is provided, otherwise fallback to LocMemCache
    if REDIS_URL and REDIS_URL.startswith("redis://"):
        base_redis_url = re.sub(r'/[0-9]*$', '', REDIS_URL)
        CACHES = {
            "default": {
                "BACKEND": "django_redis.cache.RedisCache",
                "LOCATION": f"{base_redis_url}/1",
                "OPTIONS": {
                    "CLIENT_CLASS": "django_redis.client.DefaultClient",
                }
            }
        }
    else:
        CACHES = {
            "default": {
                "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
                "LOCATION": "unique-snowflake",
            }
        }

elif WORKER_URL.startswith("redis://"):
    base_redis_url = re.sub(r'/[0-9]*$', '', WORKER_URL)
    CELERY_BROKER_URL = f"{base_redis_url}/0"
    CELERY_RESULT_BACKEND = CELERY_RESULT_BACKEND or f"{base_redis_url}/0"
    CACHES = {
        "default": {
            "BACKEND": "django_redis.cache.RedisCache",
            "LOCATION": f"{base_redis_url}/1",
            "OPTIONS": {
                "CLIENT_CLASS": "django_redis.client.DefaultClient",
            }
        }
    }

else:
    # Default fallback to RabbitMQ
    CELERY_BROKER_URL = get_rabbitmq_broker_url()
    CELERY_RESULT_BACKEND = CELERY_RESULT_BACKEND or "rpc://"
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "unique-snowflake",
        }
    }

# Common Celery settings
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = TIME_ZONE

# Connection retry & reliability settings
CELERY_TASK_ACKS_LATE = True
CELERY_TASK_ALWAYS_EAGER = os.getenv("CELERY_ALWAYS_EAGER", "False").lower() == "true"
CELERY_TASK_WORKER_LOST = 30 # Seconds to wait before declaring a worker lost
CELERY_TASK_IGNORE_RESULT = True
CELERY_TASK_RETRY_POLICY = {
    'max_retries': 5,
    'interval_start': 0, # First retry delay in seconds
    'interval_step': 0.1, # Exponential backoff multiplier
    'interval_max': 10, # Maximum retry delay in seconds
    # 'result_expires': 1000, # Result expiration time in seconds
}
CELERY_BROKER_CONNECTION_RETRY = True
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True
CELERY_BROKER_CONNECTION_MAX_RETRIES = None   # None = infinite retries
CELERY_BROKER_CONNECTION_TIMEOUT = 30    

# Additional reliability settings
CELERY_WORKER_PREFETCH_MULTIPLIER = 1  # Better fairness for long-running tasks
CELERY_WORKER_MAX_TASKS_PER_CHILD = 1000  # Prevent memory leaks by restarting workers
CELERY_BROKER_POOL_LIMIT = None  # Prevent connection pool issues under high load

# Celery Beat settings
CELERY_BEAT_SCHEDULER = 'django_celery_beat.schedulers:DatabaseScheduler'
