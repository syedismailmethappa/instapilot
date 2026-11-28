import hashlib
import hmac

from django.conf import settings

from .base import BillingProvider


class RazorpayProvider(BillingProvider):
    name = "razorpay"

    def _client(self):
        import razorpay

        if not settings.RAZORPAY_KEY_ID or not settings.RAZORPAY_KEY_SECRET:
            raise RuntimeError(
                "Razorpay credentials are not configured. Set RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET."
            )
        return razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))

    def create_subscription_checkout(self, *, plan, organization, customer_email: str) -> dict:
        if not plan.provider_plan_id:
            raise RuntimeError(
                "This plan has no Razorpay provider_plan_id. Create the plan in Razorpay and save the ID."
            )
        client = self._client()
        payload = {
            "plan_id": plan.provider_plan_id,
            "total_count": 120,
            "quantity": 1,
            "customer_notify": 1,
            "notes": {
                "organization_id": str(organization.id),
                "plan_slug": plan.slug,
            },
        }
        subscription = client.subscription.create(payload)
        return {
            "provider": self.name,
            "key_id": settings.RAZORPAY_KEY_ID,
            "subscription_id": subscription.get("id"),
            "raw": subscription,
        }

    def cancel_subscription(self, provider_subscription_id: str) -> dict:
        client = self._client()
        return client.subscription.cancel(provider_subscription_id)

    def verify_checkout_signature(self, payment_id: str, subscription_id: str, signature: str) -> bool:
        secret = settings.RAZORPAY_KEY_SECRET.encode()
        message = f"{payment_id}|{subscription_id}".encode()
        expected = hmac.new(secret, message, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, signature or "")

    def verify_webhook_signature(self, raw_body: bytes, signature: str) -> bool:
        secret = settings.RAZORPAY_WEBHOOK_SECRET.encode()
        expected = hmac.new(secret, raw_body, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, signature or "")
