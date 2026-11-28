from django.utils import timezone

from apps.billing.entitlements import increment_usage
from apps.instagram.client import InstagramAPIError, send_text
from apps.messages.models import Message

from .models import Conversation
from .policy import can_send_message


def send_outbound(*, conversation: Conversation, body: str, user=None, sender_type=Message.SenderType.HUMAN) -> Message:
    is_ai = sender_type == Message.SenderType.AI
    decision = can_send_message(conversation=conversation, organization=conversation.organization, is_ai=is_ai)
    if not decision.allowed:
        raise PermissionError(decision.reason)
    account = conversation.instagram_account
    token = account.get_access_token()
    message = Message.objects.create(
        organization=conversation.organization,
        conversation=conversation,
        direction=Message.Direction.OUT,
        sender_type=sender_type,
        body=body,
        status=Message.Status.PENDING,
        sent_by=user,
    )
    try:
        result = send_text(account.ig_user_id, conversation.participant_id, body, token)
        message.status = Message.Status.SENT
        message.instagram_message_id = str(result.get("message_id") or result.get("id") or "")
        message.metadata = {"provider": result}
        message.save()
    except InstagramAPIError as exc:
        message.status = Message.Status.FAILED
        message.error = str(exc)
        message.save(update_fields=["status", "error"])
        raise
    conversation.last_message_at = timezone.now()
    conversation.last_message_preview = body[:240]
    conversation.save(update_fields=["last_message_at", "last_message_preview"])
    increment_usage(conversation.organization, "outgoing_messages")
    if is_ai:
        increment_usage(conversation.organization, "ai_replies")
    return message
