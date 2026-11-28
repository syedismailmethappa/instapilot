from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.permissions import OwnerAdminPermission

from .models import AutomationLog, AutomationRule


class RuleListView(APIView):
    permission_classes = [OwnerAdminPermission]

    def get(self, request):
        qs = AutomationRule.objects.filter(organization=request.user.active_organization).order_by("priority")
        return Response([_rule(r) for r in qs])

    def post(self, request):
        org = request.user.active_organization
        rule = AutomationRule.objects.create(
            organization=org,
            name=request.data.get("name") or "Rule",
            trigger_type=request.data.get("trigger_type") or AutomationRule.Trigger.KEYWORD,
            keyword=request.data.get("keyword") or "",
            static_response=request.data.get("static_response") or "",
            use_ai=bool(request.data.get("use_ai", True)),
            is_active=bool(request.data.get("is_active", True)),
            priority=int(request.data.get("priority") or 100),
        )
        return Response(_rule(rule), status=status.HTTP_201_CREATED)


class RuleDetailView(APIView):
    permission_classes = [OwnerAdminPermission]

    def patch(self, request, rule_id):
        rule = AutomationRule.objects.filter(id=rule_id, organization=request.user.active_organization).first()
        if not rule:
            return Response({"detail": "Not found"}, status=404)
        for field in ("name", "trigger_type", "keyword", "static_response", "use_ai", "is_active", "priority"):
            if field in request.data:
                setattr(rule, field, request.data[field])
        rule.save()
        return Response(_rule(rule))

    def delete(self, request, rule_id):
        deleted, _ = AutomationRule.objects.filter(id=rule_id, organization=request.user.active_organization).delete()
        if not deleted:
            return Response({"detail": "Not found"}, status=404)
        return Response(status=204)


class AutomationLogView(APIView):
    permission_classes = [OwnerAdminPermission]

    def get(self, request):
        qs = AutomationLog.objects.filter(organization=request.user.active_organization).order_by("-created_at")[:100]
        return Response(
            [
                {
                    "id": str(row.id),
                    "action": row.action,
                    "success": row.success,
                    "detail": row.detail,
                    "created_at": row.created_at,
                }
                for row in qs
            ]
        )


def _rule(rule: AutomationRule) -> dict:
    return {
        "id": str(rule.id),
        "name": rule.name,
        "trigger_type": rule.trigger_type,
        "keyword": rule.keyword,
        "static_response": rule.static_response,
        "use_ai": rule.use_ai,
        "is_active": rule.is_active,
        "priority": rule.priority,
    }
