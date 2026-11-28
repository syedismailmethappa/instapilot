from django.db import models

from apps.common.crypto import decrypt_value, encrypt_value
from apps.common.models import TenantModel


class InstagramAccount(TenantModel):
    class Status(models.TextChoices):
        ACTIVE = "active"
        DISCONNECTED = "disconnected"
        ERROR = "error"
        TOKEN_EXPIRED = "token_expired"

    ig_user_id = models.CharField(max_length=64, db_index=True)
    username = models.CharField(max_length=128, blank=True)
    name = models.CharField(max_length=150, blank=True)
    account_type = models.CharField(max_length=32, blank=True)
    encrypted_access_token = models.TextField()
    token_expires_at = models.DateTimeField(null=True, blank=True)
    scopes = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    last_error = models.TextField(blank=True)
    webhook_subscribed = models.BooleanField(default=False)

    class Meta:
        unique_together = ("organization", "ig_user_id")

    def set_access_token(self, token: str):
        self.encrypted_access_token = encrypt_value(token)

    def get_access_token(self) -> str:
        return decrypt_value(self.encrypted_access_token)
