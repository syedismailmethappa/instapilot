from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import AuditLog


class AuditLogListView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        qs = AuditLog.objects.order_by("-created_at")[:200]
        data = [
            {
                "id": str(row.id),
                "action": row.action,
                "user": getattr(row.user, "email", None),
                "organization": str(row.organization_id) if row.organization_id else None,
                "created_at": row.created_at,
                "metadata": row.metadata,
            }
            for row in qs
        ]
        return Response(data)
