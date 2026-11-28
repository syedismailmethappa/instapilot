from django.conf import settings
from django.shortcuts import redirect
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.permissions import AgentPlusPermission, OwnerAdminPermission

from .models import InstagramAccount
from .services import complete_oauth, disconnect_account, start_oauth


class ConnectView(APIView):
    permission_classes = [OwnerAdminPermission]

    def get(self, request):
        try:
            url = start_oauth(request.user.active_organization, request.user)
        except PermissionError as exc:
            return Response({"detail": str(exc)}, status=403)
        return Response({"authorization_url": url})


class CallbackView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        error = request.query_params.get("error")
        if error:
            return redirect(f"{settings.FRONTEND_URL}/instagram?error={error}")
        code = request.query_params.get("code")
        state = request.query_params.get("state")
        try:
            complete_oauth(code, state)
        except Exception:
            return redirect(f"{settings.FRONTEND_URL}/instagram?error=oauth_failed")
        return redirect(f"{settings.FRONTEND_URL}/instagram?connected=1")


class AccountListView(APIView):
    permission_classes = [AgentPlusPermission]

    def get(self, request):
        qs = InstagramAccount.objects.filter(organization=request.user.active_organization).exclude(
            status=InstagramAccount.Status.DISCONNECTED
        )
        return Response(
            [
                {
                    "id": str(a.id),
                    "ig_user_id": a.ig_user_id,
                    "username": a.username,
                    "name": a.name,
                    "status": a.status,
                    "token_expires_at": a.token_expires_at,
                    "webhook_subscribed": a.webhook_subscribed,
                }
                for a in qs
            ]
        )


class AccountDeleteView(APIView):
    permission_classes = [OwnerAdminPermission]

    def delete(self, request, account_id):
        try:
            disconnect_account(request.user.active_organization, account_id)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=404)
        return Response(status=204)
