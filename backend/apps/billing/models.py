from django.conf import settings
from django.db import models

from apps.common.models import TenantModel, TimeStampedModel


class Plan(TimeStampedModel):
    class Interval(models.TextChoices):
        MONTHLY = "monthly"
        ANNUAL = "annual"

    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=80)
    description = models.TextField(blank=True)
    amount_subunit = models.PositiveIntegerField(help_text="Amount in paise / cents")
    currency = models.CharField(max_length=8, default="INR")
    interval = models.CharField(max_length=16, choices=Interval.choices, default=Interval.MONTHLY)
    is_active = models.BooleanField(default=True)
    is_public = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)
    entitlements = models.JSONField(default=dict)
    provider = models.CharField(max_length=32, default="razorpay")
    provider_plan_id = models.CharField(max_length=128, blank=True)

    class Meta:
        ordering = ["sort_order", "amount_subunit"]

    def __str__(self):
        return f"{self.name} ({self.interval})"


class Subscription(TenantModel):
    class Status(models.TextChoices):
        TRIALING = "trialing"
        ACTIVE = "active"
        PAST_DUE = "past_due"
        EXPIRED = "expired"
        CANCELLED = "cancelled"
        SUSPENDED = "suspended"

    plan = models.ForeignKey(Plan, null=True, blank=True, on_delete=models.SET_NULL)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.TRIALING)
    provider = models.CharField(max_length=32, default="razorpay")
    provider_subscription_id = models.CharField(max_length=128, blank=True, db_index=True)
    provider_customer_id = models.CharField(max_length=128, blank=True)
    trial_starts_at = models.DateTimeField(null=True, blank=True)
    trial_ends_at = models.DateTimeField(null=True, blank=True)
    trial_reminder_7d_sent_at = models.DateTimeField(null=True, blank=True)
    trial_reminder_3d_sent_at = models.DateTimeField(null=True, blank=True)
    trial_expired_notice_sent_at = models.DateTimeField(null=True, blank=True)
    current_period_start = models.DateTimeField(null=True, blank=True)
    current_period_end = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancel_at_period_end = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["organization"], name="one_subscription_per_org"),
        ]

    @property
    def is_entitled(self) -> bool:
        return self.status in {self.Status.TRIALING, self.Status.ACTIVE}


class Payment(TenantModel):
    class Status(models.TextChoices):
        CREATED = "created"
        AUTHORIZED = "authorized"
        CAPTURED = "captured"
        FAILED = "failed"
        REFUNDED = "refunded"

    subscription = models.ForeignKey(Subscription, on_delete=models.CASCADE, related_name="payments")
    provider = models.CharField(max_length=32, default="razorpay")
    provider_payment_id = models.CharField(max_length=128, db_index=True)
    amount_subunit = models.PositiveIntegerField()
    currency = models.CharField(max_length=8, default="INR")
    status = models.CharField(max_length=20, choices=Status.choices)
    payload = models.JSONField(default=dict, blank=True)

    class Meta:
        unique_together = ("provider", "provider_payment_id")


class Invoice(TenantModel):
    subscription = models.ForeignKey(Subscription, on_delete=models.CASCADE, related_name="invoices")
    provider_invoice_id = models.CharField(max_length=128, blank=True)
    number = models.CharField(max_length=64)
    amount_subunit = models.PositiveIntegerField()
    currency = models.CharField(max_length=8, default="INR")
    status = models.CharField(max_length=20, default="paid")
    hosted_url = models.URLField(blank=True)
    issued_at = models.DateTimeField()


class BillingEvent(TimeStampedModel):
    organization = models.ForeignKey(
        "organizations.Organization", null=True, blank=True, on_delete=models.SET_NULL
    )
    provider = models.CharField(max_length=32)
    event_id = models.CharField(max_length=128, unique=True)
    event_type = models.CharField(max_length=80)
    payload = models.JSONField(default=dict)
    processed_at = models.DateTimeField(null=True, blank=True)


class UsagePeriod(TenantModel):
    period_start = models.DateTimeField()
    period_end = models.DateTimeField()
    ai_replies = models.PositiveIntegerField(default=0)
    incoming_messages = models.PositiveIntegerField(default=0)
    outgoing_messages = models.PositiveIntegerField(default=0)
    claude_input_tokens = models.PositiveIntegerField(default=0)
    claude_output_tokens = models.PositiveIntegerField(default=0)
    estimated_cost_subunit = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = ("organization", "period_start")


class EntitlementDefaults:
    STARTER = {
        "instagram_accounts": 1,
        "ai_replies_per_period": 500,
        "team_members": 1,
        "basic_automation": True,
        "advanced_automation": False,
        "knowledge_base": False,
        "human_takeover": False,
        "advanced_analytics": False,
        "priority_support": False,
    }
    PROFESSIONAL = {
        "instagram_accounts": 3,
        "ai_replies_per_period": 3000,
        "team_members": 5,
        "basic_automation": True,
        "advanced_automation": True,
        "knowledge_base": True,
        "human_takeover": True,
        "advanced_analytics": True,
        "priority_support": False,
    }
    BUSINESS = {
        "instagram_accounts": 10,
        "ai_replies_per_period": 10000,
        "team_members": 25,
        "basic_automation": True,
        "advanced_automation": True,
        "knowledge_base": True,
        "human_takeover": True,
        "advanced_analytics": True,
        "priority_support": True,
    }
