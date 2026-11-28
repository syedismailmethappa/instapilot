from rest_framework import serializers

from .entitlements import current_usage_period, entitlements_for
from .models import Invoice, Payment, Plan, Subscription


class PlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = Plan
        fields = (
            "id",
            "slug",
            "name",
            "description",
            "amount_subunit",
            "currency",
            "interval",
            "entitlements",
        )


class SubscriptionSerializer(serializers.ModelSerializer):
    plan = PlanSerializer(read_only=True)
    entitlements = serializers.SerializerMethodField()
    usage = serializers.SerializerMethodField()
    trial_days_remaining = serializers.SerializerMethodField()

    class Meta:
        model = Subscription
        fields = (
            "id",
            "status",
            "plan",
            "trial_starts_at",
            "trial_ends_at",
            "trial_days_remaining",
            "current_period_start",
            "current_period_end",
            "cancel_at_period_end",
            "entitlements",
            "usage",
        )

    def get_entitlements(self, obj):
        return entitlements_for(obj.organization)

    def get_usage(self, obj):
        period = current_usage_period(obj.organization)
        return {
            "ai_replies": period.ai_replies,
            "incoming_messages": period.incoming_messages,
            "outgoing_messages": period.outgoing_messages,
            "claude_input_tokens": period.claude_input_tokens,
            "claude_output_tokens": period.claude_output_tokens,
            "period_start": period.period_start,
            "period_end": period.period_end,
        }

    def get_trial_days_remaining(self, obj):
        from django.utils import timezone

        if obj.status != Subscription.Status.TRIALING or not obj.trial_ends_at:
            return 0
        delta = obj.trial_ends_at - timezone.now()
        return max(0, delta.days)


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = (
            "id",
            "provider_payment_id",
            "amount_subunit",
            "currency",
            "status",
            "created_at",
        )


class InvoiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Invoice
        fields = (
            "id",
            "number",
            "amount_subunit",
            "currency",
            "status",
            "hosted_url",
            "issued_at",
        )
