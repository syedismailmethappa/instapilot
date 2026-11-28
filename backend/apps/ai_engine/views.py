from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.permissions import AgentPlusPermission, OwnerAdminPermission
from apps.conversations.models import Conversation

from .models import AISettings
from .services import get_settings, suggest_reply


class AISettingsView(APIView):
    permission_classes = [OwnerAdminPermission]

    def get(self, request):
        obj = get_settings(request.user.active_organization)
        return Response(_serialize(obj))

    def patch(self, request):
        obj = get_settings(request.user.active_organization)
        for field in (
            "business_name",
            "business_description",
            "language",
            "tone",
            "personality",
            "custom_instructions",
            "response_length",
            "business_hours",
            "escalation_rules",
            "restricted_topics",
            "model",
            "automation_mode",
        ):
            if field in request.data:
                setattr(obj, field, request.data[field])
        obj.save()
        return Response(_serialize(obj))


class SuggestView(APIView):
    permission_classes = [AgentPlusPermission]

    def post(self, request):
        conversation_id = request.data.get("conversation_id")
        convo = Conversation.objects.filter(
            id=conversation_id, organization=request.user.active_organization
        ).first()
        if not convo:
            return Response({"detail": "Conversation not found"}, status=404)
        try:
            generation = suggest_reply(convo)
        except RuntimeError as exc:
            return Response({"detail": str(exc)}, status=503)
        return Response(
            {
                "id": str(generation.id),
                "text": generation.output_text,
                "safety_flags": generation.safety_flags,
            }
        )


def _serialize(obj: AISettings) -> dict:
    return {
        "id": str(obj.id),
        "business_name": obj.business_name,
        "business_description": obj.business_description,
        "language": obj.language,
        "tone": obj.tone,
        "personality": obj.personality,
        "custom_instructions": obj.custom_instructions,
        "response_length": obj.response_length,
        "business_hours": obj.business_hours,
        "escalation_rules": obj.escalation_rules,
        "restricted_topics": obj.restricted_topics,
        "model": obj.model,
        "automation_mode": obj.automation_mode,
    }
