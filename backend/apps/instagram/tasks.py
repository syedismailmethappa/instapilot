from celery import shared_task
from django.utils import timezone
from datetime import timedelta

from .models import InstagramAccount
from .services import refresh_account_token


@shared_task
def refresh_expiring_tokens():
    cutoff = timezone.now() + timedelta(days=7)
    for account in InstagramAccount.objects.filter(
        status=InstagramAccount.Status.ACTIVE, token_expires_at__lte=cutoff
    ):
        try:
            refresh_account_token(account)
        except Exception as exc:  # noqa: BLE001
            account.status = InstagramAccount.Status.TOKEN_EXPIRED
            account.last_error = str(exc)
            account.save(update_fields=["status", "last_error"])
