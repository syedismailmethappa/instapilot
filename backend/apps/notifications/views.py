from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.permissions import OrganizationRolePermission

from .models import Notification


class NotificationListView(APIView):
    permission_classes = [OrganizationRolePermission]

    def get(self, request):
        qs = Notification.objects.filter(organization=request.user.active_organization).order_by("-created_at")[:50]
        return Response(
            [
                {
                    "id": str(n.id),
                    "template": n.template,
                    "subject": n.subject,
                    "sent_at": n.sent_at,
                    "created_at": n.created_at,
                }
                for n in qs
            ]
        )
