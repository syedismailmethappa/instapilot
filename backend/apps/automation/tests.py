from django.test import TestCase

from apps.accounts.models import User
from apps.automation.engine import match_rule
from apps.automation.models import AutomationRule
from apps.billing.models import Plan
from apps.organizations.models import Organization
from apps.organizations.services import create_organization_for_owner


class AutomationMatchTests(TestCase):
    def setUp(self):
        Plan.objects.create(slug="starter-monthly", name="Starter", amount_subunit=1, entitlements={})
        self.user = User.objects.create_user(email="auto@example.com", password="Sup3rSecure!pass")
        self.org = create_organization_for_owner(self.user, "AutoCo")
        AutomationRule.objects.create(
            organization=self.org,
            name="Hours",
            trigger_type=AutomationRule.Trigger.KEYWORD,
            keyword="hours",
            static_response="9 to 5",
            use_ai=False,
            priority=1,
        )

    def test_keyword_match(self):
        rule = match_rule(self.org, "What are your hours?", is_first=False)
        self.assertIsNotNone(rule)
        self.assertEqual(rule.keyword, "hours")
