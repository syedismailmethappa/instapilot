from django.db.models import Count, Q
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.automation.models import AutomationLog
from apps.billing.entitlements import current_usage_period, entitlements_for
from apps.common.permissions import OrganizationRolePermission
from apps.conversations.models import Conversation
from apps.instagram.models import InstagramAccount
from apps.messages.models import Message


class OverviewView(APIView):
    permission_classes = [OrganizationRolePermission]

    def get(self, request):
        org = request.user.active_organization
        convos = Conversation.objects.filter(organization=org)
        messages = Message.objects.filter(organization=org)
        logs = AutomationLog.objects.filter(organization=org)
        success = logs.filter(success=True).count()
        total_logs = logs.count() or 1
        return Response(
            {
                "total_conversations": convos.count(),
                "unread_conversations": convos.filter(unread_count__gt=0).count(),
                "incoming_messages": messages.filter(direction=Message.Direction.IN).count(),
                "outgoing_messages": messages.filter(direction=Message.Direction.OUT).count(),
                "ai_replies": messages.filter(sender_type=Message.SenderType.AI, status=Message.Status.SENT).count(),
                "human_replies": messages.filter(sender_type=Message.SenderType.HUMAN).count(),
                "automation_success_rate": round(success / total_logs, 3),
                "active_instagram_accounts": InstagramAccount.objects.filter(
                    organization=org, status=InstagramAccount.Status.ACTIVE
                ).count(),
                "entitlements": entitlements_for(org),
                "usage": _usage(org),
            }
        )


class UsageView(APIView):
    permission_classes = [OrganizationRolePermission]

    def get(self, request):
        return Response(_usage(request.user.active_organization))


class ConversationAnalyticsView(APIView):
    permission_classes = [OrganizationRolePermission]

    def get(self, request):
        org = request.user.active_organization
        qs = (
            Conversation.objects.filter(organization=org)
            .values("status")
            .annotate(count=Count("id"))
        )
        return Response(list(qs))


def _usage(org):
    period = current_usage_period(org)
    return {
        "ai_replies": period.ai_replies,
        "incoming_messages": period.incoming_messages,
        "outgoing_messages": period.outgoing_messages,
        "claude_input_tokens": period.claude_input_tokens,
        "claude_output_tokens": period.claude_output_tokens,
        "period_start": period.period_start,
        "period_end": period.period_end,
    }
