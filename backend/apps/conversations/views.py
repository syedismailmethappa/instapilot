from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.permissions import AgentPlusPermission
from apps.messages.models import Message

from .models import Conversation, ConversationEvent
from .send import send_outbound
from .serializers import ConversationSerializer, MessageSerializer


def org_conversations(user):
    return Conversation.objects.filter(organization_id=user.active_organization_id)


class ConversationListView(APIView):
    permission_classes = [AgentPlusPermission]

    def get(self, request):
        qs = org_conversations(request.user).select_related("instagram_account").order_by("-last_message_at")
        status_filter = request.query_params.get("status")
        search = request.query_params.get("search")
        if status_filter:
            qs = qs.filter(status=status_filter)
        if search:
            qs = qs.filter(last_message_preview__icontains=search)
        unread = request.query_params.get("unread")
        if unread == "1":
            qs = qs.filter(unread_count__gt=0)
        page = int(request.query_params.get("page") or 1)
        page_size = 25
        start = (page - 1) * page_size
        items = qs[start : start + page_size]
        return Response(
            {
                "results": ConversationSerializer(items, many=True).data,
                "count": qs.count(),
                "page": page,
            }
        )


class ConversationDetailView(APIView):
    permission_classes = [AgentPlusPermission]

    def get(self, request, conversation_id):
        convo = org_conversations(request.user).filter(id=conversation_id).first()
        if not convo:
            return Response({"detail": "Not found"}, status=404)
        convo.unread_count = 0
        convo.save(update_fields=["unread_count"])
        return Response(ConversationSerializer(convo).data)

    def patch(self, request, conversation_id):
        convo = org_conversations(request.user).filter(id=conversation_id).first()
        if not convo:
            return Response({"detail": "Not found"}, status=404)
        notes = request.data.get("notes")
        if notes is not None:
            convo.notes = notes
        convo_status = request.data.get("status")
        if convo_status in Conversation.Status.values:
            convo.status = convo_status
        convo.save()
        return Response(ConversationSerializer(convo).data)


class MessageListView(APIView):
    permission_classes = [AgentPlusPermission]

    def get(self, request, conversation_id):
        convo = org_conversations(request.user).filter(id=conversation_id).first()
        if not convo:
            return Response({"detail": "Not found"}, status=404)
        qs = convo.messages.order_by("-created_at")
        page = int(request.query_params.get("page") or 1)
        page_size = 50
        start = (page - 1) * page_size
        items = list(reversed(list(qs[start : start + page_size])))
        return Response({"results": MessageSerializer(items, many=True).data, "page": page})

    def post(self, request, conversation_id):
        convo = org_conversations(request.user).filter(id=conversation_id).first()
        if not convo:
            return Response({"detail": "Not found"}, status=404)
        body = (request.data.get("body") or "").strip()
        if not body:
            return Response({"detail": "Message body required"}, status=400)
        try:
            message = send_outbound(
                conversation=convo,
                body=body,
                user=request.user,
                sender_type=Message.SenderType.HUMAN,
            )
        except PermissionError as exc:
            return Response({"detail": str(exc)}, status=403)
        return Response(MessageSerializer(message).data, status=status.HTTP_201_CREATED)


class AssignView(APIView):
    permission_classes = [AgentPlusPermission]

    def post(self, request, conversation_id):
        convo = org_conversations(request.user).filter(id=conversation_id).first()
        if not convo:
            return Response({"detail": "Not found"}, status=404)
        convo.assigned_to_id = request.data.get("user_id") or request.user.id
        convo.save(update_fields=["assigned_to"])
        ConversationEvent.objects.create(
            organization=convo.organization,
            conversation=convo,
            kind="assigned",
            actor=request.user,
            data={"user_id": str(convo.assigned_to_id)},
        )
        return Response(ConversationSerializer(convo).data)


class TakeoverView(APIView):
    permission_classes = [AgentPlusPermission]

    def post(self, request, conversation_id):
        convo = org_conversations(request.user).filter(id=conversation_id).first()
        if not convo:
            return Response({"detail": "Not found"}, status=404)
        from apps.billing.entitlements import feature_allowed

        if not feature_allowed(convo.organization, "human_takeover"):
            return Response({"detail": "Human takeover is not included in the current plan"}, status=403)
        resume = bool(request.data.get("resume"))
        convo.human_takeover = not resume
        convo.takeover_by = None if resume else request.user
        convo.save(update_fields=["human_takeover", "takeover_by"])
        ConversationEvent.objects.create(
            organization=convo.organization,
            conversation=convo,
            kind="takeover_resume" if resume else "takeover",
            actor=request.user,
        )
        return Response(ConversationSerializer(convo).data)
