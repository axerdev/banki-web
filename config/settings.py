"""A helyi fejlesztéshez és az éles szerverhez közös, környezetből állítható beállítások."""
import os
import re
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
# A .env egyszerű KEY=value fájl. Nincs shell-kiértékelés.
env_file = Path(os.environ.get('BANKI_ENV_FILE', str(BASE_DIR / '.env')))
if env_file.exists():
    for line in env_file.read_text(encoding='utf-8').splitlines():
        if line.strip() and not line.lstrip().startswith('#') and '=' in line:
            key, value = line.split('=', 1)
            os.environ.setdefault(key.strip(), value.strip().strip('\"\''))

DEBUG = os.getenv('DEBUG', '1') == '1'
SECRET_KEY = os.getenv('SECRET_KEY', '')
if not SECRET_KEY:
    if not DEBUG:
        raise RuntimeError('Éles módban SECRET_KEY beállítás szükséges.')
    secret_file = BASE_DIR / '.local-secret'
    if not secret_file.exists():
        secret_file.write_text(secrets.token_urlsafe(64), encoding='utf-8')
        secret_file.chmod(0o600)
    SECRET_KEY = secret_file.read_text(encoding='utf-8').strip()
if not DEBUG and len(SECRET_KEY) < 50:
    raise RuntimeError('Legalább 50 karakteres SECRET_KEY szükséges.')

ALLOWED_HOSTS = [s.strip() for s in os.getenv('ALLOWED_HOSTS', '127.0.0.1,localhost,testserver' if DEBUG else '').split(',') if s.strip()]
if not ALLOWED_HOSTS or '*' in ALLOWED_HOSTS:
    raise RuntimeError('Pontos ALLOWED_HOSTS megadása szükséges, csillag nélkül.')
ADMIN_PATH = os.getenv('ADMIN_PATH', 'intezmeny-kezeles').strip('/')
if not re.fullmatch(r'[a-zA-Z0-9_-]{8,80}', ADMIN_PATH):
    raise RuntimeError('ADMIN_PATH: 8–80 betű, szám, kötőjel vagy aláhúzás.')

INSTALLED_APPS = ['django.contrib.admin', 'django.contrib.auth', 'django.contrib.contenttypes',
                  'django.contrib.sessions', 'django.contrib.messages', 'django.contrib.staticfiles', 'school']
MIDDLEWARE = ['django.middleware.security.SecurityMiddleware', 'whitenoise.middleware.WhiteNoiseMiddleware',
              'django.contrib.sessions.middleware.SessionMiddleware', 'django.middleware.common.CommonMiddleware',
              'django.middleware.csrf.CsrfViewMiddleware', 'django.contrib.auth.middleware.AuthenticationMiddleware',
              'django.contrib.messages.middleware.MessageMiddleware', 'django.middleware.clickjacking.XFrameOptionsMiddleware',
              'school.security.HeadersMiddleware']
ROOT_URLCONF = 'config.urls'
WSGI_APPLICATION = 'config.wsgi.application'
TEMPLATES = [{'BACKEND': 'django.template.backends.django.DjangoTemplates', 'DIRS': [BASE_DIR / 'templates'],
              'APP_DIRS': True, 'OPTIONS': {'context_processors': [
                  'django.template.context_processors.request', 'django.contrib.auth.context_processors.auth',
                  'django.contrib.messages.context_processors.messages', 'school.context.site_context']}}]
DATA_DIR = Path(os.getenv('DATA_DIR', str(BASE_DIR / 'data')))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': DATA_DIR / 'school.sqlite3', 'OPTIONS': {'timeout': 20}}}
AUTHENTICATION_BACKENDS = ['school.security.EmailOrUsernameBackend']
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator', 'OPTIONS': {'min_length': 6}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'}]
LANGUAGE_CODE = 'hu'
TIME_ZONE = 'Europe/Budapest'
USE_I18N = True
USE_TZ = True
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [BASE_DIR / 'static']
MEDIA_ROOT = DATA_DIR / 'uploads'
MEDIA_URL = '/uploads/'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
LOGIN_URL = f'/{ADMIN_PATH}/belepes/'
LOGIN_REDIRECT_URL = f'/{ADMIN_PATH}/'
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
SESSION_COOKIE_AGE = 7200
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = 'Lax'
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SECURE_SSL_REDIRECT = not DEBUG
SECURE_HSTS_SECONDS = 31536000 if not DEBUG else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_HSTS_PRELOAD = False
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'same-origin'
X_FRAME_OPTIONS = 'DENY'
# Csak a mellékelt, localhosthoz kötött Waitress + Caddy konfigurációnál kapcsold be.
if os.getenv('TRUST_PROXY', '0') == '1':
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
CSRF_TRUSTED_ORIGINS = [v for v in os.getenv('CSRF_TRUSTED_ORIGINS', '').split(',') if v]
DATA_UPLOAD_MAX_MEMORY_SIZE = 85 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 2 * 1024 * 1024
DATA_UPLOAD_MAX_NUMBER_FILES = 20
# A vezérlés külön, korlátozott jogosultságú workerben fut.
SERVER_CONTROL_ENABLED = os.getenv('SERVER_CONTROL_ENABLED', '0') == '1'
SERVER_CONTROL_CONFIG = os.getenv('SERVER_CONTROL_CONFIG', '')
