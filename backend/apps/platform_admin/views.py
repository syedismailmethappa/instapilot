from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.billing.models import Payment, Plan, Subscription
from apps.instagram.models import InstagramAccount
from apps.organizations.models import Organization
from apps.webhooks.models import WebhookEvent


class AdminOverviewView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        return Response(
            {
                "organizations": Organization.objects.count(),
                "subscriptions": list(
                    Subscription.objects.values("status").order_by("status")
                ),
                "plans": Plan.objects.count(),
                "payments": Payment.objects.count(),
                "instagram_accounts": InstagramAccount.objects.filter(status=InstagramAccount.Status.ACTIVE).count(),
                "webhook_failures": WebhookEvent.objects.filter(status=WebhookEvent.Status.FAILED).count(),
            }
        )


class AdminOrganizationView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        rows = Organization.objects.select_related("owner").order_by("-created_at")[:200]
        return Response(
            [
                {
                    "id": str(o.id),
                    "name": o.name,
                    "owner": o.owner.email,
                    "trial_eligible": o.trial_eligible,
                    "created_at": o.created_at,
                }
                for o in rows
            ]
        )
