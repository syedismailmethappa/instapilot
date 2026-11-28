import hashlib
import hmac
import json

from django.test import override_settings
from rest_framework.test import APITestCase

from apps.webhooks.models import WebhookEvent


class InstagramWebhookTests(APITestCase):
    def test_verify_challenge(self):
        response = self.client.get(
            "/api/v1/webhooks/instagram/",
            {"hub.mode": "subscribe", "hub.verify_token": "test-verify-token", "hub.challenge": "12345"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content.decode(), "12345")

    def test_rejects_bad_verify_token(self):
        response = self.client.get(
            "/api/v1/webhooks/instagram/",
            {"hub.mode": "subscribe", "hub.verify_token": "wrong", "hub.challenge": "1"},
        )
        self.assertEqual(response.status_code, 403)

    @override_settings(META_APP_SECRET="test_meta_secret")
    def test_signature_and_persist(self):
        body = json.dumps({"object": "instagram", "entry": []}).encode()
        sig = hmac.new(b"test_meta_secret", body, hashlib.sha256).hexdigest()
        response = self.client.post(
            "/api/v1/webhooks/instagram/",
            data=body,
            content_type="application/json",
            HTTP_X_HUB_SIGNATURE_256=f"sha256={sig}",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(WebhookEvent.objects.count(), 1)
