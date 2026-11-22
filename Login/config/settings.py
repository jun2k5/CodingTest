"""로컬 학습용 설정. 비밀값은 모두 로컬 전용 테스트 값이다."""
from datetime import timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = "local-dev-only-not-a-secret"
DEBUG = True
ALLOWED_HOSTS = ["*"]
ROOT_URLCONF = "config.urls"
USE_TZ = True
TIME_ZONE = "Asia/Seoul"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "rest_framework",
    "rest_framework_simplejwt.token_blacklist",
    "accounts",
]

MIDDLEWARE = [
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
]

TEMPLATES = [{"BACKEND": "django.template.backends.django.DjangoTemplates", "DIRS": [], "APP_DIRS": True}]

DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}

# 01편: 첫 번째 해셔가 새 비밀번호에 쓰이고, 나머지는 기존 해시 검증·자동 업그레이드용이다.
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]

# 03·04편: 세션 쿠키 속성
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_SECURE = False  # 로컬 http 실습용. 운영은 True
SESSION_COOKIE_AGE = 60 * 60 * 2
CSRF_COOKIE_SAMESITE = "Lax"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "DEFAULT_PERMISSION_CLASSES": [],
    "UNAUTHENTICATED_USER": None,
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=5),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    # 기본값은 SECRET_KEY. HS256 키는 32바이트 이상이어야 하고, 용도별로 키를 나눠 두면 따로 교체할 수 있다.
    "SIGNING_KEY": "local-dev-jwt-signing-key-not-a-secret-0123456789",
}

# 08~10편: 로컬 Keycloak (docker-compose.yml)
KEYCLOAK = {
    "BASE": "http://127.0.0.1:18080",
    "REALM": "demo",
    "CLIENT_ID": "login-demo",
    "CLIENT_SECRET": "local-dev-client-secret",
    "REDIRECT_URI": "http://localhost:8000/oidc/callback/",
}

EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
