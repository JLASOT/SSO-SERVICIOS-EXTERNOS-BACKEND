
import os
from pathlib import Path
from corsheaders.defaults import default_headers
from celery.schedules import crontab
from datetime import timedelta
from kombu import Exchange, Queue

BASE_DIR = Path(__file__).resolve().parent.parent.parent

# --- SOLUCIÓN DEL ERROR DE LOGS ---
LOGS_DIR = BASE_DIR / "logs"
LOGS_DIR.mkdir(parents=True, exist_ok=True)

DEBUG = os.getenv("DJANGO_DEBUG", "False").lower() == "true"

SECRET_KEY = os.getenv("DJANGO_SECRET_KEY")
if not SECRET_KEY:
    raise ValueError("¡ERROR CRÍTICO! SECRET_KEY no está configurada en el entorno.")

allowed_hosts_env = os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1")
ALLOWED_HOSTS = [host.strip() for host in allowed_hosts_env.split(",") if host.strip()]

USER_HASH_SECRET = os.getenv("USER_HASH_SECRET", SECRET_KEY)
AUDIT_SEAL_SECRET = os.getenv("AUDIT_SEAL_SECRET", SECRET_KEY)

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "strawberry.django",
    # "apps.tickets", # App propia
    "core.permissions",
    "core.bitacora",
    "corsheaders",
    "auditlog",
    "axes",
    # Apps de Auditoría
    "apps.auditoria",
    # "apps.graphql_api",
    'apps.integraciones',
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware", 
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "axes.middleware.AxesMiddleware", 
    "apps.auditoria.middleware.IframeSecurityMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

DATABASES = {
    "default": {
        "ENGINE": os.getenv("DB_ENGINE", "django.db.backends.postgresql"),
        "NAME": os.getenv("DB_NAME", "app_db"),
        "USER": os.getenv("DB_USER", "app_user"),
        "PASSWORD": os.getenv("DB_PASSWORD", "secret"),
        "HOST": os.getenv("DB_HOST", "localhost"),
        "PORT": os.getenv("DB_PORT", "5432"),
    }
}

LANGUAGE_CODE = "es-bo"
TIME_ZONE = "America/La_Paz"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles" 
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_HEADERS = list(default_headers) + ["apollo-require-preflight", "x-correlation-id",]

cors_env = os.getenv("CORS_ALLOWED_ORIGINS", "")
CORS_ALLOWED_ORIGINS = [origin.strip() for origin in cors_env.split(",") if origin.strip()]

csrf_env = os.getenv("CSRF_TRUSTED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
CSRF_TRUSTED_ORIGINS = [origin.strip() for origin in csrf_env.split(",") if origin.strip()]

USE_HTTPS = os.getenv("USE_HTTPS", "False") == "True"
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SECURE = USE_HTTPS
CSRF_COOKIE_SECURE = USE_HTTPS

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ─── Dominios autorizados para el IFRAME (Variables de Entorno) ───
iframe_env = os.getenv("IFRAME_DOMINIOS_AUTORIZADOS", "http://localhost:3000")
IFRAME_DOMINIOS_AUTORIZADOS = [dominio.strip() for dominio in iframe_env.split(",") if dominio.strip()]


# ─── Configuración de django-axes (bloqueo de fuerza bruta) ───────
AXES_FAILURE_LIMIT = int(os.getenv("AXES_FAILURE_LIMIT", 5))
minutos_bloqueo = int(os.getenv("AXES_COOLOFF_TIME_MINUTES", 5)) # 5 Minutos
AXES_COOLOFF_TIME = int(os.getenv("AXES_COOLOFF_TIME", 1))
AXES_LOCKOUT_CALLABLE = 'apps.auditoria.utils.manejar_bloqueo_axes'
# Bloqueamos por IP para proteger la red
AXES_LOCKOUT_PARAMETERS = ["ip_address"]

# AXES_META_PRECEDENCE_ORDER = [
#     'HTTP_X_FORWARDED_FOR', 
#     'REMOTE_ADDR',
# ]

# AXES_PROXY_COUNT = 2
# AXES_IP_GETTER = 'apps.auditoria.utils.obtener_ip_cliente_axes'
AXES_CLIENT_IP_CALLABLE = 'apps.auditoria.utils.obtener_ip_cliente_axes'

AXES_TRUST_CONFIRMED_PROXY = True

# base.py — añadir junto a las otras variables de seguridad
TURNSTILE_SECRET_KEY = os.getenv("TURNSTILE_SECRET_KEY", "")

AUTHENTICATION_BACKENDS = [
    'axes.backends.AxesStandaloneBackend',
    'django.contrib.auth.backends.ModelBackend',
]

# ─── Configuración Core del SSO (Especificaciones de Seguridad) ───
SSO_MAX_LOGIN_ATTEMPTS = int(os.getenv("SSO_MAX_LOGIN_ATTEMPTS", 5)) 
SSO_TICKET_LIFETIME_MINUTES = int(os.getenv("SSO_TICKET_LIFETIME_MINUTES", 5)) 
SSO_CONSENT_TIMEOUT_SECONDS = int(os.getenv("SSO_CONSENT_TIMEOUT_SECONDS", 300)) 


SSO_IFRAME_ORIGIN = os.getenv("SSO_IFRAME_ORIGIN", "http://localhost:8000")
# DEFAULT_PORTAL_DOMAIN = os.getenv("DEFAULT_PORTAL_DOMAIN", "localhost")

# ─── Configuración de Logs de Django ──────────────────────────────
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '[{asctime}] {levelname} {name} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'archivo_seguridad': {
            'level': 'WARNING',
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': LOGS_DIR / 'seguridad.log', 
            'maxBytes': 1024 * 1024 * 10,  # 10 MB
            'backupCount': 30,
            'formatter': 'verbose',
            'encoding': 'utf-8',
        },
        'archivo_auditoria': {
            'level': 'INFO',
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': LOGS_DIR / 'auditoria.log', 
            'maxBytes': 1024 * 1024 * 10,
            'backupCount': 30,
            'formatter': 'verbose',
            'encoding': 'utf-8',
        },
        'consola': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'loggers': {
        # -----> ESTO ES LO NUEVO QUE ESTAMOS AÑADIENDO <-----
        'django.request': {
            'handlers': ['consola'],
            'level': 'ERROR',
            'propagate': False,
        },
        # ----------------------------------------------------
        'django.security': {
            'handlers': ['archivo_seguridad', 'consola'],
            'level': 'WARNING',
            'propagate': False,
        },
        'auditoria': {
            'handlers': ['archivo_auditoria', 'consola'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}

# --- Configuración de Cache con Redis ---
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": os.getenv("REDIS_URL", "redis://127.0.0.1:6379/1"),
    }
}

# CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", "redis://127.0.0.1:6379/2")
CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", "")
CELERY_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", CELERY_BROKER_URL)
CELERY_TIMEZONE = TIME_ZONE


CELERY_TASK_ACKS_LATE = True
CELERY_TASK_REJECT_ON_WORKER_LOST = True

CELERY_TASK_CREATE_MISSING_QUEUES = False

CELERY_BEAT_SCHEDULE = {
    "auditoria-verificar-cumplimiento-logs-diario": {
        "task": "auditoria.verificar_cumplimiento_logs_diario",
        "schedule": crontab(hour=2, minute=0),
    },
    "auditoria-generar-sello-logs-diario": {
        "task": "auditoria.generar_sello_logs_diario",
        "schedule": crontab(hour=2, minute=10),
    },
    "auditoria-generar-reporte-logs-mensual": {
        "task": "auditoria.generar_reporte_logs_mensual",
        "schedule": crontab(day_of_month=1, hour=3, minute=0),
    },
    'limpieza-tickets-sso-cada-hora': {
        'task': 'sso.limpiar_tickets_zombis',
        'schedule': crontab(minute=0),
    }
}


AUDITORIA_RABBIT_URL = os.getenv('AUDITORIA_RABBIT_URL')
AUDITORIA_RABBIT_QUEUE = os.getenv('AUDITORIA_RABBIT_QUEUE', 'auditoria_queue')

AUDITORIA_SISTEMA_ORIGEN = 'servicio-externos' 
AUDITORIA_APPS_MODELOS = ['integraciones',]       

USE_MOCK_INFORMIX = True