from django.conf import settings
from django.db import models

from apps.common.models import TenantModel


class Conversation(TenantModel):
    class Status(models.TextChoices):
        OPEN = "open"
        PENDING = "pending"
        CLOSED = "closed"

    instagram_account = models.ForeignKey(
        "instagram.InstagramAccount", on_delete=models.CASCADE, related_name="conversations"
    )
    participant_id = models.CharField(max_length=64, db_index=True)
    participant_username = models.CharField(max_length=128, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.OPEN)
    unread_count = models.PositiveIntegerField(default=0)
    last_customer_message_at = models.DateTimeField(null=True, blank=True)
    last_message_at = models.DateTimeField(null=True, blank=True)
    last_message_preview = models.CharField(max_length=240, blank=True)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="assigned_conversations"
    )
    human_takeover = models.BooleanField(default=False)
    takeover_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="takeover_conversations"
    )
    notes = models.TextField(blank=True)

    class Meta:
        unique_together = ("instagram_account", "participant_id")


class ConversationEvent(TenantModel):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="events")
    kind = models.CharField(max_length=40)
    data = models.JSONField(default=dict, blank=True)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
