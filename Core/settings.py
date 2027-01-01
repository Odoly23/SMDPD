"""
Settings project SPBD-PLP (Sistema Plataforma Base de Dadus Partidu Libertasaun Popular).
"""
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / '.env')

# Seguru tuir defeitu: DEBUG la'ós (tenke define DJANGO_DEBUG=True iha .env ba dezenvolvimentu)
DEBUG = os.environ.get('DJANGO_DEBUG', 'False') == 'True'

SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY')
# Password inisiál uzuáriu foun ne'ebé Admin kria ho password mamuk (uzuáriu tenke troka bainhira login dahuluk). Define iha .env
PASSWORD_INISIAL = os.environ.get('PASSWORD_INISIAL', '')
if not SECRET_KEY:
	if DEBUG:
		SECRET_KEY = 'dev-only-key-troka-iha-produksaun'  # nosec B105 - deit ba DEBUG/dezenvolvimentu
	else:
		raise RuntimeError('DJANGO_SECRET_KEY tenke iha se DEBUG=False. Ba dezenvolvimentu: kopia .env.example ba .env (DJANGO_DEBUG=True).')

CSRF_TRUSTED_ORIGINS = [o.strip() for o in os.environ.get('DJANGO_CSRF_TRUSTED_ORIGINS', '').split(',') if o.strip()]
ALLOWED_HOSTS = [h.strip() for h in os.environ.get('DJANGO_ALLOWED_HOSTS', '127.0.0.1,localhost').split(',') if h.strip()]

INSTALLED_APPS = [
	'django.contrib.admin',
	'django.contrib.auth',
	'django.contrib.contenttypes',
	'django.contrib.sessions',
	'django.contrib.messages',
	'django.contrib.staticfiles',
	'django.contrib.humanize',
	'crispy_forms',
	'crispy_bootstrap4',
	'rest_framework',
	'main.apps.MainConfig',
	'custom.apps.CustomConfig',
	'config.apps.ConfigConfig',
	'user.apps.UserConfig',
	'membro.apps.MembroConfig',
	'npp.apps.NppConfig',
	'notif.apps.NotifConfig',
	'anunsiu.apps.AnunsiuConfig',
	'eventu.apps.EventuConfig',
	'report.apps.ReportConfig',
]

MIDDLEWARE = [
	'django.middleware.security.SecurityMiddleware',
	'whitenoise.middleware.WhiteNoiseMiddleware',
	'django.contrib.sessions.middleware.SessionMiddleware',
	'django.middleware.common.CommonMiddleware',
	'django.middleware.csrf.CsrfViewMiddleware',
	'django.contrib.auth.middleware.AuthenticationMiddleware',
	'django.contrib.messages.middleware.MessageMiddleware',
	'config.sesaun.SesaunMiddleware',
	'config.middleware.SeguransaMiddleware',
	'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'Core.urls'

TEMPLATES = [
	{
		'BACKEND': 'django.template.backends.django.DjangoTemplates',
		'DIRS': [],
		'APP_DIRS': True,
		'OPTIONS': {
			'context_processors': [
				'django.template.context_processors.debug',
				'django.template.context_processors.request',
				'django.contrib.auth.context_processors.auth',
				'django.contrib.messages.context_processors.messages',
				'config.context_processors.nav_context',
			],
		},
	},
]

WSGI_APPLICATION = 'Core.wsgi.application'

if os.environ.get('DB_ENGINE', 'sqlite') == 'mysql':
	DATABASES = {
		'default': {
			'ENGINE': 'django.db.backends.mysql',
			'NAME': os.environ.get('DB_NAME', 'smdpd'),
			'USER': os.environ.get('DB_USER', 'root'),
			'PASSWORD': os.environ.get('DB_PASSWORD', ''),
			'HOST': os.environ.get('DB_HOST', 'localhost'),
			'PORT': os.environ.get('DB_PORT', '3306'),
		}
	}
else:
	DATABASES = {
		'default': {
			'ENGINE': 'django.db.backends.sqlite3',
			'NAME': BASE_DIR / 'db.sqlite3',
		}
	}

AUTH_PASSWORD_VALIDATORS = [
	{'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
	{'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator', 'OPTIONS': {'min_length': 10}},
	{'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
	{'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Dili'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')
STORAGES = {
	'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
	'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedStaticFilesStorage'},
}

# MEDIA = file públiku (logo orgaun). Fotu membru rai iha PRIVATE_MEDIA_ROOT (la públiku): hatudu liu husi view ho login no área.
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')
MEDIA_URL = '/media/'
PRIVATE_MEDIA_ROOT = os.path.join(BASE_DIR, 'private_media')

# Limite upload no form (proteje husi file boot liu / field barak liu)
DATA_UPLOAD_MAX_MEMORY_SIZE = 2 * 1024 * 1024
DATA_UPLOAD_MAX_NUMBER_FIELDS = 1000
FILE_UPLOAD_MAX_MEMORY_SIZE = 2 * 1024 * 1024
FILE_UPLOAD_PERMISSIONS = 0o640
FILE_UPLOAD_DIRECTORY_PERMISSIONS = 0o750

CRISPY_ALLOWED_TEMPLATE_PACKS = 'bootstrap4'
CRISPY_TEMPLATE_PACK = 'bootstrap4'

LOGIN_REDIRECT_URL = 'home'
LOGIN_URL = 'login'
LOGOUT_REDIRECT_URL = 'login'

from django.contrib.messages import constants as message_constants
MESSAGE_TAGS = {
	message_constants.DEBUG: 'debug',
	message_constants.INFO: 'info',
	message_constants.SUCCESS: 'success',
	message_constants.WARNING: 'warning',
	message_constants.ERROR: 'danger',
}

REST_FRAMEWORK = {
	'DEFAULT_AUTHENTICATION_CLASSES': [
		'rest_framework.authentication.SessionAuthentication',
	],
	'DEFAULT_PERMISSION_CLASSES': [
		'rest_framework.permissions.IsAuthenticated',
	],
}

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# ───────── Seguransa login no sesaun ─────────
def _env_bool(nome, defeitu):
	return os.environ.get(nome, str(defeitu)) == 'True'


# ── Sesaun no cookie ──
# Idle = sai automátiku bainhira la uza. Absolutu = sesaun nunka sei liu tempu ida ne'e (maske uza kontinua).
# Peran sensitivu (Admin, Presidente, Sekretaria Nasionál) hetan limite kle'ur liu.
SESSION_IDLE_MINUTES = int(os.environ.get('SESSION_IDLE_MINUTES', '60'))
SESSION_IDLE_SENSITIVU_MINUTES = int(os.environ.get('SESSION_IDLE_SENSITIVU_MINUTES', '20'))
SESSION_ABSOLUTU_ORA = int(os.environ.get('SESSION_ABSOLUTU_ORA', '12'))
SESSION_ABSOLUTU_SENSITIVU_ORA = int(os.environ.get('SESSION_ABSOLUTU_SENSITIVU_ORA', '8'))
SESSION_IKATAN_BROWSER = _env_bool('SESSION_IKATAN_BROWSER', True)       # sesaun ligadu ba tipu browser: sesaun hetan-sama la bele uza iha browser seluk
SESSION_COOKIE_AGE = SESSION_IDLE_MINUTES * 60                           # umur cookie (Max-Age/Expires), renova bainhira uza
SESSION_SAVE_EVERY_REQUEST = True
SESSION_EXPIRE_AT_BROWSER_CLOSE = _env_bool('SESSION_TUTUP_BROWSER', False)
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_AGE = int(os.environ.get('CSRF_COOKIE_ORA', '12')) * 3600     # CSRF la 1 tinan (defeitu Django), maibé 12 oras
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = 'Lax'
X_FRAME_OPTIONS = 'DENY'
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'same-origin'
SECURE_CROSS_ORIGIN_OPENER_POLICY = 'same-origin'

# Password: troka obrigatóriu bainhira liu loron (0 = la uza). Sensitivu = Admin, Presidente, Sekretaria.
PASSWORD_MAX_LORON = int(os.environ.get('PASSWORD_MAX_LORON', '180'))
PASSWORD_MAX_SENSITIVU_LORON = int(os.environ.get('PASSWORD_MAX_SENSITIVU_LORON', '90'))
# Limite tentativa sala husi IP ida (hotu username) iha 10 minutu: proteje husi 'credential stuffing'
LOGIN_MAKSIMU_IP = int(os.environ.get('LOGIN_MAKSIMU_IP', '30'))
# Esporta CSV/imprime kartaun barak: limite kada oras kada uzuáriu (kontra dadus sai barak)
ESPORTA_MAKSIMU_ORA = int(os.environ.get('ESPORTA_MAKSIMU_ORA', '20'))
# CSP: enforce (defeitu) | report-only | off
CSP_MODE = os.environ.get('DJANGO_CSP', 'enforce')
SECURITY_CONTACT = os.environ.get('SECURITY_CONTACT', '')
# HSTS preload = komitmentu permanente ba domíniu hotu: la aktiva automátiku (avizu W021 silénsia intensionál)
SILENCED_SYSTEM_CHECKS = ['security.W021']
# Xave enkripsaun field (segredu 2FA). Produksaun: define xave rasik (separa ho vírgula ba rotasaun)
FIELD_KEY = os.environ.get('DJANGO_FIELD_KEY', '')

# Proxy (nginx/PythonAnywhere): fiar header X-Forwarded-* ba IP no HTTPS
TRUST_PROXY = _env_bool('DJANGO_TRUST_PROXY', False)
if TRUST_PROXY:
	SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

# 2FA = fitur VERSAUN 2. Defeitu LA aktivu (uzuáriu barak seidauk hatene 2FA): login deit ho password; menu/pájina 2FA subar.
# Kódigu 2FA mantein (la hamoos) no sei aktiva iha versaun 2 ho DJANGO_2FA_AKTIVU=True.
SPBD_2FA_AKTIVU = _env_bool('DJANGO_2FA_AKTIVU', False)
# Se 2FA aktivu: obrigatóriu ba Admin, Presidente no Sekretaria Nasionál (DJANGO_2FA_WAJIBA=True)
SPBD_2FA_WAJIBA = SPBD_2FA_AKTIVU and _env_bool('DJANGO_2FA_WAJIBA', False)
# Media públiku = deit logo orgaun. Se nginx/Caddy fo /media/ rasik, bele define DJANGO_SERVE_MEDIA=False.
SERVE_MEDIA = _env_bool('DJANGO_SERVE_MEDIA', True)
# Kartaun membru: naran/títulu presidente ne'ebé sai iha kartaun (fotu: main/images/presidente_plp.jpg, opsionál)
KARTAUN_PRESIDENTE_NARAN = os.environ.get('KARTAUN_PRESIDENTE_NARAN', 'TAUR MATAN RUAK')
KARTAUN_PRESIDENTE_TITULU = os.environ.get('KARTAUN_PRESIDENTE_TITULU', 'Presidente do PLP')

# URL admin Django bele muda (ez. DJANGO_ADMIN_URL=gestaun-rahasia/)
ADMIN_URL = os.environ.get('DJANGO_ADMIN_URL', 'admin/').strip('/') + '/'

if not DEBUG:
	SESSION_COOKIE_SECURE = True
	CSRF_COOKIE_SECURE = True
	if _env_bool('DJANGO_COOKIE_HOST_PREFIX', True):
		# Prefiksu __Host-: browser la simu cookie ne'e se la Secure, la iha Domain, no Path la '/'. Bele sobu-tau husi subdomínio seluk
		SESSION_COOKIE_NAME = '__Host-spbd_sid'
		CSRF_COOKIE_NAME = '__Host-spbd_csrf'
	SECURE_SSL_REDIRECT = _env_bool('DJANGO_SSL_REDIRECT', True)
	SECURE_HSTS_SECONDS = int(os.environ.get('DJANGO_HSTS_SECONDS', '31536000'))
	SECURE_HSTS_INCLUDE_SUBDOMAINS = True
	SECURE_HSTS_PRELOAD = False
