from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.audit_logs.services import log_event
from apps.notifications.services import queue_email

from .entitlements import current_subscription
from .models import BillingEvent, EntitlementDefaults, Invoice, Payment, Plan, Subscription
from .providers import get_provider


def start_trial_for_organization(organization, eligible: bool = True) -> Subscription:
    now = timezone.now()
    if eligible:
        status = Subscription.Status.TRIALING
        trial_end = now + timedelta(days=settings.TRIAL_DAYS)
    else:
        status = Subscription.Status.EXPIRED
        trial_end = now
    starter = Plan.objects.filter(slug="starter-monthly", is_active=True).first()
    sub, created = Subscription.objects.get_or_create(
        organization=organization,
        defaults={
            "plan": starter,
            "status": status,
            "trial_starts_at": now if eligible else None,
            "trial_ends_at": trial_end if eligible else now,
            "current_period_start": now,
            "current_period_end": trial_end if eligible else now,
            "provider": settings.DEFAULT_BILLING_PROVIDER,
        },
    )
    if eligible:
        queue_email(
            to=organization.owner.email,
            template="trial_started",
            context={"days": settings.TRIAL_DAYS, "organization": organization.name},
            organization=organization,
        )
    return sub


@transaction.atomic
def activate_subscription(organization, plan: Plan, provider_subscription_id: str, provider="razorpay"):
    sub = current_subscription(organization)
    now = timezone.now()
    period_end = now + timedelta(days=365 if plan.interval == Plan.Interval.ANNUAL else 30)
    sub.plan = plan
    sub.status = Subscription.Status.ACTIVE
    sub.provider = provider
    sub.provider_subscription_id = provider_subscription_id
    sub.current_period_start = now
    sub.current_period_end = period_end
    sub.cancelled_at = None
    sub.save()
    queue_email(
        to=organization.owner.email,
        template="subscription_activated",
        context={"plan": plan.name},
        organization=organization,
    )
    log_event(organization=organization, action="subscription.activated", metadata={"plan": plan.slug})
    return sub


def create_checkout(organization, plan: Plan, email: str) -> dict:
    provider = get_provider(plan.provider or settings.DEFAULT_BILLING_PROVIDER)
    result = provider.create_subscription_checkout(
        plan=plan, organization=organization, customer_email=email
    )
    sub = current_subscription(organization)
    sub.provider_subscription_id = result["subscription_id"]
    sub.provider = provider.name
    sub.plan = plan
    sub.save(update_fields=["provider_subscription_id", "provider", "plan", "updated_at"])
    return result


def verify_and_record_checkout(organization, payment_id: str, signature: str) -> Subscription:
    sub = current_subscription(organization)
    if not sub or not sub.provider_subscription_id:
        raise ValueError("No checkout in progress")
    provider = get_provider(sub.provider)
    if not provider.verify_checkout_signature(payment_id, sub.provider_subscription_id, signature):
        raise ValueError("Invalid payment signature")
    Payment.objects.get_or_create(
        organization=organization,
        provider=sub.provider,
        provider_payment_id=payment_id,
        defaults={
            "subscription": sub,
            "amount_subunit": sub.plan.amount_subunit if sub.plan else 0,
            "currency": sub.plan.currency if sub.plan else "INR",
            "status": Payment.Status.CAPTURED,
        },
    )
    return activate_subscription(organization, sub.plan, sub.provider_subscription_id, sub.provider)


def record_billing_event(event_id: str, event_type: str, payload: dict, organization=None, provider="razorpay"):
    event, created = BillingEvent.objects.get_or_create(
        event_id=event_id,
        defaults={
            "event_type": event_type,
            "payload": payload,
            "organization": organization,
            "provider": provider,
        },
    )
    return event, created


def apply_razorpay_event(event_type: str, payload: dict) -> None:
    notes = ((payload.get("payload") or {}).get("subscription") or {}).get("entity") or {}
    sub_id = notes.get("id")
    if not sub_id:
        return
    sub = Subscription.objects.select_related("organization", "plan").filter(provider_subscription_id=sub_id).first()
    if not sub:
        return
    now = timezone.now()
    if event_type in {"subscription.activated", "subscription.authenticated", "subscription.charged"}:
        sub.status = Subscription.Status.ACTIVE
        sub.current_period_start = now
        if sub.plan and sub.plan.interval == Plan.Interval.ANNUAL:
            sub.current_period_end = now + timedelta(days=365)
        else:
            sub.current_period_end = now + timedelta(days=30)
        payment_entity = ((payload.get("payload") or {}).get("payment") or {}).get("entity") or {}
        if payment_entity.get("id"):
            Payment.objects.get_or_create(
                organization=sub.organization,
                provider="razorpay",
                provider_payment_id=payment_entity["id"],
                defaults={
                    "subscription": sub,
                    "amount_subunit": payment_entity.get("amount") or 0,
                    "currency": payment_entity.get("currency") or "INR",
                    "status": Payment.Status.CAPTURED,
                    "payload": payment_entity,
                },
            )
            Invoice.objects.create(
                organization=sub.organization,
                subscription=sub,
                provider_invoice_id=payment_entity.get("invoice_id") or "",
                number=payment_entity.get("id"),
                amount_subunit=payment_entity.get("amount") or 0,
                currency=payment_entity.get("currency") or "INR",
                issued_at=now,
            )
    elif event_type == "subscription.pending":
        sub.status = Subscription.Status.PAST_DUE
        queue_email(
            to=sub.organization.owner.email,
            template="payment_failed",
            context={},
            organization=sub.organization,
        )
    elif event_type == "subscription.halted":
        sub.status = Subscription.Status.SUSPENDED
    elif event_type == "subscription.cancelled":
        sub.status = Subscription.Status.CANCELLED
        sub.cancelled_at = now
    sub.save()


def expire_due_trials() -> int:
    now = timezone.now()
    qs = Subscription.objects.filter(status=Subscription.Status.TRIALING, trial_ends_at__lte=now)
    count = 0
    for sub in qs.select_related("organization", "organization__owner"):
        sub.status = Subscription.Status.EXPIRED
        sub.save(update_fields=["status", "updated_at"])
        org = sub.organization
        org.trial_eligible = False
        org.save(update_fields=["trial_eligible"])
        if not sub.trial_expired_notice_sent_at:
            queue_email(
                to=org.owner.email,
                template="trial_expired",
                context={"organization": org.name},
                organization=org,
            )
            sub.trial_expired_notice_sent_at = now
            sub.save(update_fields=["trial_expired_notice_sent_at"])
        count += 1
    return count
