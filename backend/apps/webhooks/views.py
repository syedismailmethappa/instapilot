from django.conf import settings
from django.http import HttpResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import WebhookEvent
from .signatures import verify_meta_signature


@csrf_exempt
@api_view(["GET", "POST"])
@permission_classes([AllowAny])
def instagram_webhook(request):
    if request.method == "GET":
        mode = request.GET.get("hub.mode")
        token = request.GET.get("hub.verify_token")
        challenge = request.GET.get("hub.challenge", "")
        if mode == "subscribe" and token == settings.INSTAGRAM_WEBHOOK_VERIFY_TOKEN:
            return HttpResponse(challenge, content_type="text/plain")
        return HttpResponse("forbidden", status=403)

    raw = request.body
    signature = request.headers.get("X-Hub-Signature-256", "")
    if not verify_meta_signature(raw, signature):
        return Response({"detail": "Invalid signature"}, status=403)

    import hashlib
    import json

    payload = json.loads(raw.decode() or "{}")
    event_key = hashlib.sha256(raw).hexdigest()
    event, created = WebhookEvent.objects.get_or_create(
        event_key=event_key,
        defaults={"provider": "instagram", "payload": payload, "headers": {"sig": signature[:16]}},
    )
    if not created:
        event.status = WebhookEvent.Status.DUPLICATE
        event.save(update_fields=["status"])
        return Response({"status": "duplicate"})
    from apps.webhooks.tasks import process_instagram_event

    process_instagram_event.delay(str(event.id))
    return Response({"status": "accepted"})
import os
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt

@csrf_exempt
def instagram_webhook(request):

    if request.method == "GET":
        mode = request.GET.get("hub.mode")
        token = request.GET.get("hub.verify_token")
        challenge = request.GET.get("hub.challenge")

        verify_token = os.environ.get(
            "INSTAGRAM_WEBHOOK_VERIFY_TOKEN"
        )

        if mode == "subscribe" and token == verify_token:
            return HttpResponse(challenge, status=200)

        return HttpResponse("Verification failed", status=403)

    if request.method == "POST":
        return HttpResponse("EVENT_RECEIVED", status=200)

    return HttpResponse(status=405)