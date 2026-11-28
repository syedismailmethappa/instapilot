from django.db import models

from apps.common.models import TenantModel


class AISettings(TenantModel):
    class Personality(models.TextChoices):
        FRIENDLY = "friendly"
        PROFESSIONAL = "professional"
        SALES = "sales"
        SUPPORT = "support"
        CUSTOM = "custom"

    class Mode(models.TextChoices):
        OFF = "off"
        SUGGEST = "suggest"
        AUTO = "auto"

    business_name = models.CharField(max_length=150, blank=True)
    business_description = models.TextField(blank=True)
    language = models.CharField(max_length=32, default="en")
    tone = models.CharField(max_length=64, default="professional")
    personality = models.CharField(max_length=20, choices=Personality.choices, default=Personality.PROFESSIONAL)
    custom_instructions = models.TextField(blank=True)
    response_length = models.CharField(max_length=20, default="medium")
    business_hours = models.CharField(max_length=120, blank=True)
    escalation_rules = models.TextField(blank=True)
    restricted_topics = models.TextField(blank=True)
    model = models.CharField(max_length=80, default="claude-sonnet-4-5")
    automation_mode = models.CharField(max_length=16, choices=Mode.choices, default=Mode.SUGGEST)


class AIGeneration(TenantModel):
    conversation = models.ForeignKey(
        "conversations.Conversation", on_delete=models.CASCADE, related_name="generations"
    )
    prompt_hash = models.CharField(max_length=64, blank=True)
    output_text = models.TextField()
    input_tokens = models.PositiveIntegerField(default=0)
    output_tokens = models.PositiveIntegerField(default=0)
    was_sent = models.BooleanField(default=False)
    safety_flags = models.JSONField(default=list, blank=True)
