import hashlib
import hmac
import json

from django.core.management import call_command
from django.test import override_settings
from django.test import TestCase
from django.utils import timezone
from datetime import timedelta
from rest_framework.test import APITestCase

from apps.billing.models import BillingEvent, Plan, Subscription
from apps.billing.providers.razorpay_provider import RazorpayProvider
from apps.billing.services import expire_due_trials
from apps.organizations.models import Organization


class SeedPlansCommandTests(TestCase):
    def test_seed_does_not_overwrite_existing_plan_customizations(self):
        Plan.objects.create(
            slug="starter-monthly",
            name="Custom Starter",
            amount_subunit=77700,
            is_active=False,
        )

        call_command("seed_plans")

        plan = Plan.objects.get(slug="starter-monthly")
        self.assertEqual(plan.name, "Custom Starter")
        self.assertEqual(plan.amount_subunit, 77700)
        self.assertFalse(plan.is_active)


class BillingTests(APITestCase):
    def setUp(self):
        Plan.objects.create(
            slug="starter-monthly",
            name="Starter",
            amount_subunit=49900,
            entitlements={"ai_replies_per_period": 500, "instagram_accounts": 1, "basic_automation": True},
        )
        self.client.post(
            "/api/v1/auth/register/",
            {"email": "bill@example.com", "password": "Sup3rSecure!pass", "organization_name": "BillCo"},
            format="json",
        )
        login = self.client.post(
            "/api/v1/auth/login/",
            {"email": "bill@example.com", "password": "Sup3rSecure!pass"},
            format="json",
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")

    def test_plans_public(self):
        self.client.credentials()
        response = self.client.get("/api/v1/billing/plans/")
        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(len(response.data), 1)

    def test_trial_expiration(self):
        org = Organization.objects.get(name="BillCo")
        sub = Subscription.objects.get(organization=org)
        sub.trial_ends_at = timezone.now() - timedelta(minutes=1)
        sub.save()
        expire_due_trials()
        sub.refresh_from_db()
        self.assertEqual(sub.status, Subscription.Status.EXPIRED)

    def test_checkout_signature(self):
        provider = RazorpayProvider()
        payment_id = "pay_test"
        sub_id = "sub_test"
        secret = "test_razorpay_secret"
        sig = hmac.new(secret.encode(), f"{payment_id}|{sub_id}".encode(), hashlib.sha256).hexdigest()
        self.assertTrue(provider.verify_checkout_signature(payment_id, sub_id, sig))
        self.assertFalse(provider.verify_checkout_signature(payment_id, sub_id, "nope"))

    @override_settings(RAZORPAY_WEBHOOK_SECRET="test_webhook_secret")
    def test_webhook_idempotency(self):
        body = json.dumps({"event": "subscription.activated", "payload": {"subscription": {"entity": {"id": "sub_x"}}}}).encode()
        sig = hmac.new(b"test_webhook_secret", body, hashlib.sha256).hexdigest()
        first = self.client.post(
            "/api/v1/billing/webhooks/razorpay/",
            data=body,
            content_type="application/json",
            HTTP_X_RAZORPAY_SIGNATURE=sig,
            HTTP_X_RAZORPAY_EVENT_ID="evt_1",
        )
        second = self.client.post(
            "/api/v1/billing/webhooks/razorpay/",
            data=body,
            content_type="application/json",
            HTTP_X_RAZORPAY_SIGNATURE=sig,
            HTTP_X_RAZORPAY_EVENT_ID="evt_1",
        )
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(second.data["status"], "duplicate")
        self.assertEqual(BillingEvent.objects.filter(event_id="evt_1").count(), 1)
