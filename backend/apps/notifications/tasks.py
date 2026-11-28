from celery import shared_task

from .models import Notification
from .services import deliver


@shared_task(bind=True, max_retries=3)
def deliver_notification(self, notification_id: str):
    notification = Notification.objects.filter(id=notification_id).first()
    if not notification or notification.sent_at:
        return
    try:
        deliver(notification)
    except Exception as exc:
        raise self.retry(exc=exc, countdown=30)
