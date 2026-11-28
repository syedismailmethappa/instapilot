from django.utils import timezone
from django.utils.dateparse import parse_datetime

from apps.billing.entitlements import increment_usage
from apps.instagram.models import InstagramAccount
from apps.messages.models import Message

from .models import Conversation


def ingest_instagram_payload(payload: dict) -> int:
    created = 0
    for entry in payload.get("entry", []):
        ig_id = str(entry.get("id") or "")
        account = InstagramAccount.objects.filter(ig_user_id=ig_id, status=InstagramAccount.Status.ACTIVE).first()
        if not account:
            continue
        for event in entry.get("messaging", []):
            sender_id = str((event.get("sender") or {}).get("id") or "")
            recipient_id = str((event.get("recipient") or {}).get("id") or "")
            message = event.get("message") or {}
            if not message or message.get("is_echo"):
                continue
            text = message.get("text") or ""
            mid = message.get("mid") or ""
            if mid and Message.objects.filter(instagram_message_id=mid).exists():
                continue
            participant_id = sender_id if sender_id != account.ig_user_id else recipient_id
            conversation, _ = Conversation.objects.get_or_create(
                organization=account.organization,
                instagram_account=account,
                participant_id=participant_id,
                defaults={"status": Conversation.Status.OPEN},
            )
            ts = timezone.now()
            raw_ts = event.get("timestamp")
            if raw_ts:
                try:
                    ts = timezone.datetime.fromtimestamp(int(raw_ts) / 1000, tz=timezone.utc)
                except Exception:
                    ts = timezone.now()
            msg = Message.objects.create(
                organization=account.organization,
                conversation=conversation,
                instagram_message_id=mid,
                direction=Message.Direction.IN,
                sender_type=Message.SenderType.CUSTOMER,
                body=text,
                status=Message.Status.DELIVERED,
            )
            conversation.last_customer_message_at = ts
            conversation.last_message_at = ts
            conversation.last_message_preview = text[:240]
            conversation.unread_count = conversation.unread_count + 1
            conversation.status = Conversation.Status.OPEN
            conversation.save()
            increment_usage(account.organization, "incoming_messages")
            created += 1
            from apps.automation.engine import handle_incoming_message

            handle_incoming_message(msg)
    return created
