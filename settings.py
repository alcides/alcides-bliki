import os
from django.core.management.utils import get_random_secret_key
from dotenv import load_dotenv


def relative(*x):
    return os.path.join(os.path.abspath(os.path.dirname(__file__)), *x)

load_dotenv(relative('.env'), override=False)

DEBUG = True
ALLOWED_HOSTS = []
SITE_ID = 1


ADMINS = (
    ('Alcides', 'me@alcidesfonseca.com'),
)
MANAGERS = ADMINS

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': relative('db/dev.db')
    }
}

SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY') or get_random_secret_key()

try:
    from local_settings import *
except:
    pass


LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Europe/Lisbon'
USE_I18N = True
USE_L10N = True
USE_TZ = True

MEDIA_ROOT = relative('public/media/')
MEDIA_URL = '/media/'
STATIC_ROOT = relative('public/static/')
STATIC_URL = '/static/'

ROOT_URLCONF = 'urls'
APPEND_SLASH = True

INSTALLED_APPS = (
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.messages',
    'django.contrib.sessions',
    'django.contrib.admin',
    'django.contrib.sites',
    'django.contrib.staticfiles',
    'django.contrib.humanize',
    'django_markup',
    'wiki',
)


TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'APP_DIRS': True,
        "DIRS": ["wiki/templates/"],
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
				"django.contrib.messages.context_processors.messages",
				"wiki.context_processors.blogroll",
				"wiki.context_processors.current_activity",
            ]
        },
    },
]


WSGI_APPLICATION = 'wiki.wsgi.application'

DEFAULT_AUTO_FIELD = 'django.db.models.AutoField'

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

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

# django-markup: pass extras to python-markdown. Bleach tags/attrs are
# hardcoded in the stock filter, so replace markdown with a subclass that
# keeps footnote class/rel. See wiki.markdown_filter.
from wiki.markdown_filter import WikiMarkdownMarkupFilter

MARKUP_FILTER = {
    "markdown": WikiMarkdownMarkupFilter,
}
MARKUP_SETTINGS = {
    "markdown": {
        "extensions": ["footnotes", "fenced_code", "tables"],
    },
}
