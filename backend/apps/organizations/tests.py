from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.billing.models import Plan
from apps.organizations.models import Membership, Organization


class TenantIsolationTests(APITestCase):
    def setUp(self):
        Plan.objects.create(slug="starter-monthly", name="Starter", amount_subunit=49900, entitlements={})
        self.client.post(
            "/api/v1/auth/register/",
            {"email": "one@example.com", "password": "Sup3rSecure!pass", "organization_name": "One"},
            format="json",
        )
        self.client.post(
            "/api/v1/auth/register/",
            {"email": "two@example.com", "password": "Sup3rSecure!pass", "organization_name": "Two"},
            format="json",
        )
        login = self.client.post(
            "/api/v1/auth/login/",
            {"email": "one@example.com", "password": "Sup3rSecure!pass"},
            format="json",
        )
        self.token_one = login.data["access"]
        login2 = self.client.post(
            "/api/v1/auth/login/",
            {"email": "two@example.com", "password": "Sup3rSecure!pass"},
            format="json",
        )
        self.token_two = login2.data["access"]
        self.org_two = Organization.objects.get(name="Two")

    def test_cannot_switch_to_foreign_org(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.token_one}")
        response = self.client.post(
            "/api/v1/organizations/switch/",
            {"organization_id": str(self.org_two.id)},
            format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_current_org_is_own(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.token_one}")
        response = self.client.get("/api/v1/organizations/current/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["name"], "One")
