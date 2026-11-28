from celery import shared_task
from django.utils import timezone

from .models import WebhookEvent


@shared_task(bind=True, max_retries=5)
def process_instagram_event(self, event_id: str):
    event = WebhookEvent.objects.filter(id=event_id).first()
    if not event or event.status == WebhookEvent.Status.PROCESSED:
        return
    try:
        from apps.conversations.ingest import ingest_instagram_payload

        ingest_instagram_payload(event.payload)
        event.status = WebhookEvent.Status.PROCESSED
        event.processed_at = timezone.now()
        event.error = ""
        event.save()
    except Exception as exc:
        event.status = WebhookEvent.Status.FAILED
        event.error = str(exc)
        event.save(update_fields=["status", "error"])
        raise self.retry(exc=exc, countdown=20)
