from django.core import mail
from rest_framework.test import APITestCase

from apps.accounts.models import EmailVerificationToken, User
from apps.audit_logs.models import AuditLog
from apps.billing.models import Plan, Subscription
from apps.organizations.models import Membership, Organization


class AuthFlowTests(APITestCase):
    def setUp(self):
        Plan.objects.create(
            slug="starter-monthly",
            name="Starter",
            amount_subunit=49900,
            entitlements={"instagram_accounts": 1, "ai_replies_per_period": 500, "basic_automation": True},
        )

    def test_register_creates_org_and_trial(self):
        response = self.client.post(
            "/api/v1/auth/register/",
            {
                "email": "owner@example.com",
                "password": "Sup3rSecure!pass",
                "organization_name": "Acme",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.assertIn("access", response.data)
        user = User.objects.get(email="owner@example.com")
        self.assertTrue(Organization.objects.filter(owner=user).exists())
        org = Organization.objects.get(owner=user)
        self.assertTrue(
            AuditLog.objects.filter(
                action="account.registered", user=user, organization=org
            ).exists()
        )
        sub = Subscription.objects.get(organization=org)
        self.assertEqual(sub.status, Subscription.Status.TRIALING)
        self.assertTrue(Membership.objects.filter(user=user, role=Membership.Role.OWNER).exists())
        self.assertTrue(mail.outbox)

    def test_login_and_me(self):
        self.client.post(
            "/api/v1/auth/register/",
            {"email": "a@example.com", "password": "Sup3rSecure!pass", "organization_name": "A"},
            format="json",
        )
        login = self.client.post(
            "/api/v1/auth/login/",
            {"email": "a@example.com", "password": "Sup3rSecure!pass"},
            format="json",
        )
        self.assertEqual(login.status_code, 200)
        user = User.objects.get(email="a@example.com")
        login_event = AuditLog.objects.get(action="account.login", user=user)
        self.assertEqual(login_event.organization_id, user.active_organization_id)
        self.assertEqual(login_event.metadata, {})
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        me = self.client.get("/api/v1/auth/me/")
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.data["email"], "a@example.com")

    def test_public_auth_endpoints_ignore_invalid_bearer_token(self):
        self.client.credentials(HTTP_AUTHORIZATION="Bearer invalid")
        registration = self.client.post(
            "/api/v1/auth/register/",
            {
                "email": "stale-token@example.com",
                "password": "Sup3rSecure!pass",
                "organization_name": "Stale Token",
            },
            format="json",
        )
        self.assertEqual(registration.status_code, 201, registration.data)

        password_reset = self.client.post(
            "/api/v1/auth/password/reset/",
            {"email": "stale-token@example.com"},
            format="json",
        )
        self.assertEqual(password_reset.status_code, 200, password_reset.data)

        refresh = self.client.post(
            "/api/v1/auth/token/refresh/",
            {"refresh": registration.data["refresh"]},
            format="json",
        )
        self.assertEqual(refresh.status_code, 200, refresh.data)
        self.assertIn("access", refresh.data)

    def test_verify_email_token(self):
        self.client.post(
            "/api/v1/auth/register/",
            {"email": "v@example.com", "password": "Sup3rSecure!pass", "organization_name": "V"},
            format="json",
        )
        token = EmailVerificationToken.objects.get(user__email="v@example.com")
        response = self.client.post("/api/v1/auth/verify-email/", {"token": token.token}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(User.objects.get(email="v@example.com").email_verified_at)

    def test_health(self):
        response = self.client.get("/api/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "ok")
