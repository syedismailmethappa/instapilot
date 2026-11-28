from django.db import models

from apps.common.models import TimeStampedModel


class WebhookEvent(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "pending"
        PROCESSED = "processed"
        FAILED = "failed"
        DUPLICATE = "duplicate"

    provider = models.CharField(max_length=32)
    event_key = models.CharField(max_length=191, unique=True)
    payload = models.JSONField(default=dict)
    headers = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    error = models.TextField(blank=True)
    processed_at = models.DateTimeField(null=True, blank=True)
