from datetime import timedelta

from django.utils import timezone

from apps.billing.entitlements import can_consume_ai_reply, entitlements_for
from apps.instagram.models import InstagramAccount

MESSAGING_WINDOW = timedelta(hours=24)


class SendDecision:
    def __init__(self, allowed: bool, reason: str = ""):
        self.allowed = allowed
        self.reason = reason


def can_send_message(*, conversation, organization, is_ai: bool) -> SendDecision:
    account = conversation.instagram_account
    if account.status != InstagramAccount.Status.ACTIVE:
        return SendDecision(False, "instagram_account_inactive")
    if not conversation.last_customer_message_at:
        return SendDecision(False, "no_customer_message")
    if timezone.now() - conversation.last_customer_message_at > MESSAGING_WINDOW:
        return SendDecision(False, "messaging_window_closed")
    ents = entitlements_for(organization)
    if not ents.get("status") in {"trialing", "active"}:
        return SendDecision(False, "subscription_inactive")
    if is_ai:
        if conversation.human_takeover:
            return SendDecision(False, "human_takeover")
        if not can_consume_ai_reply(organization):
            return SendDecision(False, "ai_reply_limit")
    return SendDecision(True)
