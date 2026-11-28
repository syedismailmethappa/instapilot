from django.db import models

from apps.common.models import TenantModel


class KnowledgeItem(TenantModel):
    class Kind(models.TextChoices):
        FAQ = "faq"
        PRODUCT = "product"
        SERVICE = "service"
        DOCUMENT = "document"
        DESCRIPTION = "description"

    kind = models.CharField(max_length=20, choices=Kind.choices)
    title = models.CharField(max_length=200)
    body = models.TextField()
    is_active = models.BooleanField(default=True)
    ai_enabled = models.BooleanField(default=True)


class KnowledgeChunk(TenantModel):
    item = models.ForeignKey(KnowledgeItem, on_delete=models.CASCADE, related_name="chunks")
    content = models.TextField()
    position = models.PositiveIntegerField(default=0)
