from pathlib import PurePosixPath

from django.core.exceptions import ImproperlyConfigured
from cryptography.fernet import Fernet

from .base import *  # noqa: F403

DEBUG = False

for required_name in ("DJANGO_SECRET_KEY", "FIELD_ENCRYPTION_KEY", "DATABASE_URL"):
    configured_value = env(required_name, default="")  # noqa: F405
    if not configured_value:
        raise ImproperlyConfigured(f"{required_name} must be configured in production")

if DATABASES["default"]["ENGINE"] == "django.db.backends.sqlite3":  # noqa: F405
    sqlite_path = PurePosixPath(str(DATABASES["default"]["NAME"]))  # noqa: F405
    if PurePosixPath("/var/data") not in sqlite_path.parents:
        raise ImproperlyConfigured(
            "Production SQLite must be stored on the persistent /var/data disk"
        )
    if not CELERY_TASK_ALWAYS_EAGER:  # noqa: F405
        raise ImproperlyConfigured(
            "Production SQLite requires CELERY_TASK_ALWAYS_EAGER=true"
        )

if SECRET_KEY in {"dev-only-change-me", "replace-with-a-long-random-production-secret"}:  # noqa: F405
    raise ImproperlyConfigured("DJANGO_SECRET_KEY must be replaced in production")

try:
    Fernet(FIELD_ENCRYPTION_KEY.encode())  # noqa: F405
except (TypeError, ValueError) as exc:
    raise ImproperlyConfigured("FIELD_ENCRYPTION_KEY must be a valid Fernet key") from exc

if not REDIS_URL or REDIS_URL.startswith("redis://localhost"):
    raise ImproperlyConfigured("REDIS_URL must point to the production Redis service")

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_SSL_REDIRECT = env.bool("SECURE_SSL_REDIRECT", default=True)  # noqa: F405
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
STORAGES = {
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    }
}
