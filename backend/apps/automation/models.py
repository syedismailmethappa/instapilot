from django.db import models

from apps.common.models import TenantModel


class AutomationRule(TenantModel):
    class Trigger(models.TextChoices):
        KEYWORD = "keyword"
        WELCOME = "welcome"
        FAQ = "faq"
        ALWAYS = "always"

    name = models.CharField(max_length=120)
    trigger_type = models.CharField(max_length=20, choices=Trigger.choices)
    keyword = models.CharField(max_length=120, blank=True)
    static_response = models.TextField(blank=True)
    use_ai = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    priority = models.PositiveIntegerField(default=100)


class AutomationLog(TenantModel):
    rule = models.ForeignKey(AutomationRule, null=True, blank=True, on_delete=models.SET_NULL)
    conversation = models.ForeignKey("conversations.Conversation", on_delete=models.CASCADE)
    success = models.BooleanField(default=True)
    detail = models.CharField(max_length=255, blank=True)
    action = models.CharField(max_length=40)
