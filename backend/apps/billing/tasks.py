from celery import shared_task
from django.utils import timezone

from apps.notifications.services import queue_email

from .models import Subscription
from .services import expire_due_trials


@shared_task
def expire_trials():
    return expire_due_trials()


@shared_task
def send_trial_reminders():
    now = timezone.now()
    sent = 0
    for sub in Subscription.objects.filter(status=Subscription.Status.TRIALING).select_related(
        "organization", "organization__owner"
    ):
        if not sub.trial_ends_at:
            continue
        remaining = (sub.trial_ends_at - now).days
        org = sub.organization
        if remaining <= 7 and remaining > 3 and not sub.trial_reminder_7d_sent_at:
            queue_email(
                to=org.owner.email,
                template="trial_reminder_7d",
                context={"days": remaining},
                organization=org,
            )
            sub.trial_reminder_7d_sent_at = now
            sub.save(update_fields=["trial_reminder_7d_sent_at"])
            sent += 1
        if remaining <= 3 and remaining >= 0 and not sub.trial_reminder_3d_sent_at:
            queue_email(
                to=org.owner.email,
                template="trial_reminder_3d",
                context={"days": remaining},
                organization=org,
            )
            sub.trial_reminder_3d_sent_at = now
            sub.save(update_fields=["trial_reminder_3d_sent_at"])
            sent += 1
    return sent
