import hashlib
import hmac

from django.conf import settings


def verify_meta_signature(raw_body: bytes, header_value: str) -> bool:
    if not header_value or not settings.META_APP_SECRET:
        return False
    try:
        algo, provided = header_value.split("=", 1)
    except ValueError:
        return False
    if algo != "sha256":
        return False
    expected = hmac.new(settings.META_APP_SECRET.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, provided)
