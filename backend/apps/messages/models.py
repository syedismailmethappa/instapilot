from django.conf import settings
from django.db import models

from apps.common.models import TenantModel


class Message(TenantModel):
    class Direction(models.TextChoices):
        IN = "in"
        OUT = "out"

    class SenderType(models.TextChoices):
        CUSTOMER = "customer"
        HUMAN = "human"
        AI = "ai"
        SYSTEM = "system"

    class Status(models.TextChoices):
        PENDING = "pending"
        SENT = "sent"
        DELIVERED = "delivered"
        FAILED = "failed"
        SUGGESTED = "suggested"

    conversation = models.ForeignKey(
        "conversations.Conversation", on_delete=models.CASCADE, related_name="messages"
    )
    instagram_message_id = models.CharField(max_length=128, blank=True, db_index=True)
    direction = models.CharField(max_length=8, choices=Direction.choices)
    sender_type = models.CharField(max_length=16, choices=SenderType.choices)
    body = models.TextField()
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.SENT)
    error = models.TextField(blank=True)
    sent_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL
    )
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["created_at"]
        indexes = [models.Index(fields=["organization", "created_at"])]
