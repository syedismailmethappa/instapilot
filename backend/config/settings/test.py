from .development import *  # noqa: F403

PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
CELERY_TASK_ALWAYS_EAGER = True
CHANNEL_LAYERS = {"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}}
DATABASES = {  # noqa: F405
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}
SECRET_KEY = "test-secret-key"
FIELD_ENCRYPTION_KEY = "MDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDA="
ANTHROPIC_API_KEY = ""
RAZORPAY_KEY_SECRET = "test_razorpay_secret"
RAZORPAY_WEBHOOK_SECRET = "test_webhook_secret"
INSTAGRAM_APP_SECRET = "test_ig_secret"
META_APP_SECRET = "test_meta_secret"
INSTAGRAM_WEBHOOK_VERIFY_TOKEN = "test-verify-token"
REST_FRAMEWORK = {**REST_FRAMEWORK, "DEFAULT_THROTTLE_CLASSES": (), "DEFAULT_THROTTLE_RATES": {}}  # noqa: F405
