from datetime import timedelta

from django.utils import timezone
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.billing.models import Plan
from apps.conversations.ingest import ingest_instagram_payload
from apps.conversations.models import Conversation
from apps.conversations.policy import can_send_message
from apps.instagram.models import InstagramAccount
from apps.messages.models import Message
from apps.organizations.models import Organization


class InboxPipelineTests(APITestCase):
    def setUp(self):
        Plan.objects.create(
            slug="starter-monthly",
            name="Starter",
            amount_subunit=49900,
            entitlements={
                "instagram_accounts": 1,
                "ai_replies_per_period": 500,
                "basic_automation": True,
                "human_takeover": True,
            },
        )
        self.client.post(
            "/api/v1/auth/register/",
            {"email": "inbox@example.com", "password": "Sup3rSecure!pass", "organization_name": "InboxCo"},
            format="json",
        )
        self.org = Organization.objects.get(name="InboxCo")
        self.account = InstagramAccount.objects.create(
            organization=self.org,
            ig_user_id="ig_biz",
            username="biz",
            encrypted_access_token="",
            status=InstagramAccount.Status.ACTIVE,
        )

    def test_ingest_creates_conversation(self):
        payload = {
            "entry": [
                {
                    "id": "ig_biz",
                    "messaging": [
                        {
                            "sender": {"id": "customer1"},
                            "recipient": {"id": "ig_biz"},
                            "timestamp": int(timezone.now().timestamp() * 1000),
                            "message": {"mid": "m1", "text": "Hello there"},
                        }
                    ],
                }
            ]
        }
        created = ingest_instagram_payload(payload)
        self.assertEqual(created, 1)
        self.assertEqual(Conversation.objects.filter(organization=self.org).count(), 1)
        self.assertEqual(Message.objects.filter(organization=self.org).count(), 1)

    def test_tenant_cannot_list_foreign_conversations(self):
        ingest_instagram_payload(
            {
                "entry": [
                    {
                        "id": "ig_biz",
                        "messaging": [
                            {
                                "sender": {"id": "c1"},
                                "recipient": {"id": "ig_biz"},
                                "timestamp": int(timezone.now().timestamp() * 1000),
                                "message": {"mid": "m2", "text": "Hi"},
                            }
                        ],
                    }
                ]
            }
        )
        self.client.post(
            "/api/v1/auth/register/",
            {"email": "other@example.com", "password": "Sup3rSecure!pass", "organization_name": "Other"},
            format="json",
        )
        login = self.client.post(
            "/api/v1/auth/login/",
            {"email": "other@example.com", "password": "Sup3rSecure!pass"},
            format="json",
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        response = self.client.get("/api/v1/conversations/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 0)

    def test_takeover_blocks_ai_send(self):
        convo = Conversation.objects.create(
            organization=self.org,
            instagram_account=self.account,
            participant_id="c9",
            last_customer_message_at=timezone.now(),
            human_takeover=True,
        )
        decision = can_send_message(conversation=convo, organization=self.org, is_ai=True)
        self.assertFalse(decision.allowed)
        self.assertEqual(decision.reason, "human_takeover")

    def test_messaging_window(self):
        convo = Conversation.objects.create(
            organization=self.org,
            instagram_account=self.account,
            participant_id="c10",
            last_customer_message_at=timezone.now() - timedelta(hours=25),
        )
        decision = can_send_message(conversation=convo, organization=self.org, is_ai=False)
        self.assertEqual(decision.reason, "messaging_window_closed")
