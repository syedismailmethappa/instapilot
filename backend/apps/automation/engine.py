from apps.ai_engine.models import AISettings
from apps.ai_engine.services import suggest_reply
from apps.ai_engine.safety import validate_reply
from apps.billing.entitlements import feature_allowed
from apps.conversations.policy import can_send_message
from apps.conversations.send import send_outbound
from apps.messages.models import Message

from .models import AutomationLog, AutomationRule


def match_rule(organization, text: str, is_first: bool):
    rules = AutomationRule.objects.filter(organization=organization, is_active=True).order_by("priority")
    lowered = (text or "").lower()
    for rule in rules:
        if rule.trigger_type == AutomationRule.Trigger.WELCOME and is_first:
            return rule
        if rule.trigger_type == AutomationRule.Trigger.KEYWORD and rule.keyword.lower() in lowered:
            return rule
        if rule.trigger_type == AutomationRule.Trigger.FAQ and rule.keyword.lower() in lowered:
            return rule
        if rule.trigger_type == AutomationRule.Trigger.ALWAYS:
            return rule
    return None


def handle_incoming_message(message: Message):
    conversation = message.conversation
    organization = message.organization
    settings_obj, _ = AISettings.objects.get_or_create(organization=organization)
    is_first = conversation.messages.filter(direction=Message.Direction.IN).count() <= 1
    rule = match_rule(organization, message.body, is_first)

    if conversation.human_takeover:
        AutomationLog.objects.create(
            organization=organization,
            conversation=conversation,
            rule=rule,
            action="skipped_takeover",
            success=True,
        )
        return

    if settings_obj.automation_mode == AISettings.Mode.OFF:
        return

    if rule and not rule.use_ai and rule.static_response:
        _maybe_send_or_suggest(conversation, rule.static_response, settings_obj, rule, ai=False)
        return

    needs_advanced = rule is None or rule.use_ai
    if needs_advanced and not feature_allowed(organization, "basic_automation"):
        return

    try:
        generation = suggest_reply(conversation)
    except RuntimeError as exc:
        AutomationLog.objects.create(
            organization=organization,
            conversation=conversation,
            rule=rule,
            action="ai_error",
            success=False,
            detail=str(exc)[:255],
        )
        return

    if generation.safety_flags:
        AutomationLog.objects.create(
            organization=organization,
            conversation=conversation,
            rule=rule,
            action="blocked_safety",
            success=False,
            detail=",".join(generation.safety_flags)[:255],
        )
        return

    _maybe_send_or_suggest(conversation, generation.output_text, settings_obj, rule, ai=True, generation=generation)


def _maybe_send_or_suggest(conversation, text, settings_obj, rule, ai=True, generation=None):
    organization = conversation.organization
    if settings_obj.automation_mode == AISettings.Mode.SUGGEST:
        Message.objects.create(
            organization=organization,
            conversation=conversation,
            direction=Message.Direction.OUT,
            sender_type=Message.SenderType.AI,
            body=text,
            status=Message.Status.SUGGESTED,
        )
        AutomationLog.objects.create(
            organization=organization, conversation=conversation, rule=rule, action="suggested", success=True
        )
        return

    decision = can_send_message(conversation=conversation, organization=organization, is_ai=True)
    if not decision.allowed:
        AutomationLog.objects.create(
            organization=organization,
            conversation=conversation,
            rule=rule,
            action="blocked_policy",
            success=False,
            detail=decision.reason,
        )
        return
    try:
        send_outbound(conversation=conversation, body=text, sender_type=Message.SenderType.AI)
        if generation:
            generation.was_sent = True
            generation.save(update_fields=["was_sent"])
        AutomationLog.objects.create(
            organization=organization, conversation=conversation, rule=rule, action="sent", success=True
        )
    except Exception as exc:  # noqa: BLE001
        AutomationLog.objects.create(
            organization=organization,
            conversation=conversation,
            rule=rule,
            action="send_failed",
            success=False,
            detail=str(exc)[:255],
        )
