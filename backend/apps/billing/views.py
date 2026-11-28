import json

from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.permissions import OwnerAdminPermission, OrganizationRolePermission

from .entitlements import current_subscription
from .models import Invoice, Payment, Plan
from .providers import get_provider
from .serializers import InvoiceSerializer, PaymentSerializer, PlanSerializer, SubscriptionSerializer
from .services import (
    apply_razorpay_event,
    create_checkout,
    record_billing_event,
    verify_and_record_checkout,
)


class PlanListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        plans = Plan.objects.filter(is_active=True, is_public=True)
        return Response(PlanSerializer(plans, many=True).data)


class SubscriptionView(APIView):
    permission_classes = [OrganizationRolePermission]

    def get(self, request):
        sub = current_subscription(request.user.active_organization)
        if not sub:
            return Response({"detail": "No subscription"}, status=404)
        return Response(SubscriptionSerializer(sub).data)


class CheckoutView(APIView):
    permission_classes = [OwnerAdminPermission]

    def post(self, request):
        plan_id = request.data.get("plan_id")
        plan = Plan.objects.filter(id=plan_id, is_active=True).first()
        if not plan:
            return Response({"detail": "Unknown plan"}, status=400)
        try:
            result = create_checkout(request.user.active_organization, plan, request.user.email)
        except RuntimeError as exc:
            return Response({"detail": str(exc)}, status=400)
        return Response(
            {
                "key_id": result["key_id"],
                "subscription_id": result["subscription_id"],
                "provider": result["provider"],
            }
        )


class CheckoutVerifyView(APIView):
    permission_classes = [OwnerAdminPermission]

    def post(self, request):
        try:
            sub = verify_and_record_checkout(
                request.user.active_organization,
                request.data.get("razorpay_payment_id", ""),
                request.data.get("razorpay_signature", ""),
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=400)
        return Response(SubscriptionSerializer(sub).data)


class CancelSubscriptionView(APIView):
    permission_classes = [OwnerAdminPermission]

    def post(self, request):
        sub = current_subscription(request.user.active_organization)
        if not sub or not sub.provider_subscription_id:
            sub.status = sub.Status.CANCELLED
            sub.cancelled_at = timezone.now()
            sub.save()
            return Response(SubscriptionSerializer(sub).data)
        try:
            get_provider(sub.provider).cancel_subscription(sub.provider_subscription_id)
        except RuntimeError as exc:
            return Response({"detail": str(exc)}, status=400)
        sub.cancel_at_period_end = True
        sub.save(update_fields=["cancel_at_period_end"])
        return Response(SubscriptionSerializer(sub).data)


class PaymentListView(APIView):
    permission_classes = [OwnerAdminPermission]

    def get(self, request):
        qs = Payment.objects.filter(organization=request.user.active_organization).order_by("-created_at")
        return Response(PaymentSerializer(qs, many=True).data)


class InvoiceListView(APIView):
    permission_classes = [OwnerAdminPermission]

    def get(self, request):
        qs = Invoice.objects.filter(organization=request.user.active_organization).order_by("-issued_at")
        return Response(InvoiceSerializer(qs, many=True).data)


@csrf_exempt
@api_view(["POST"])
@permission_classes([AllowAny])
def razorpay_webhook(request):
    raw = request.body
    signature = request.headers.get("X-Razorpay-Signature", "")
    event_id = request.headers.get("X-Razorpay-Event-Id") or request.headers.get("X-Razorpay-Event-ID") or ""
    provider = get_provider("razorpay")
    if not provider.verify_webhook_signature(raw, signature):
        return Response({"detail": "Invalid signature"}, status=400)
    try:
        payload = json.loads(raw.decode() or "{}")
    except json.JSONDecodeError:
        return Response({"detail": "Invalid JSON"}, status=400)
    event_type = payload.get("event", "")
    if not event_id:
        event_id = payload.get("id") or f"{event_type}:{hash(raw)}"
    event, created = record_billing_event(event_id, event_type, payload, provider="razorpay")
    if not created:
        return Response({"status": "duplicate"})
    apply_razorpay_event(event_type, payload)
    event.processed_at = timezone.now()
    event.save(update_fields=["processed_at"])
    return Response({"status": "ok"})
