from django.db.models import F
from django.utils import timezone

from .models import Subscription, UsagePeriod


def current_subscription(organization) -> Subscription | None:
    return Subscription.objects.filter(organization=organization).select_related("plan").first()


def entitlements_for(organization) -> dict:
    sub = current_subscription(organization)
    if not sub or not sub.is_entitled:
        return {
            "instagram_accounts": 0,
            "ai_replies_per_period": 0,
            "team_members": 1,
            "basic_automation": False,
            "advanced_automation": False,
            "knowledge_base": False,
            "human_takeover": False,
            "advanced_analytics": False,
            "priority_support": False,
            "status": getattr(sub, "status", Subscription.Status.EXPIRED),
        }
    data = dict(sub.plan.entitlements) if sub.plan else {}
    data["status"] = sub.status
    return data


def feature_allowed(organization, feature: str) -> bool:
    ents = entitlements_for(organization)
    return bool(ents.get(feature))


def current_usage_period(organization) -> UsagePeriod:
    sub = current_subscription(organization)
    now = timezone.now()
    if sub and sub.current_period_start and sub.current_period_end:
        start, end = sub.current_period_start, sub.current_period_end
    else:
        start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        if start.month == 12:
            end = start.replace(year=start.year + 1, month=1)
        else:
            end = start.replace(month=start.month + 1)
    period, _ = UsagePeriod.objects.get_or_create(
        organization=organization,
        period_start=start,
        defaults={"period_end": end},
    )
    return period


def increment_usage(organization, field: str, amount: int = 1) -> UsagePeriod:
    period = current_usage_period(organization)
    UsagePeriod.objects.filter(pk=period.pk).update(**{field: F(field) + amount})
    period.refresh_from_db()
    return period


def can_consume_ai_reply(organization) -> bool:
    ents = entitlements_for(organization)
    limit = int(ents.get("ai_replies_per_period") or 0)
    if limit <= 0:
        return False
    period = current_usage_period(organization)
    return period.ai_replies < limit
