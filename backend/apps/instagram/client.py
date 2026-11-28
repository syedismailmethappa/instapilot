"""Official Instagram API with Instagram Login client (graph.instagram.com)."""

from urllib.parse import urlencode

import httpx
from django.conf import settings


class InstagramAPIError(Exception):
    def __init__(self, message, status_code=None, payload=None):
        super().__init__(message)
        self.status_code = status_code
        self.payload = payload


def graph_base() -> str:
    return f"https://graph.instagram.com/{settings.INSTAGRAM_GRAPH_API_VERSION}"


def authorization_url(state: str) -> str:
    params = {
        "client_id": settings.INSTAGRAM_APP_ID,
        "redirect_uri": settings.INSTAGRAM_REDIRECT_URI,
        "scope": settings.INSTAGRAM_OAUTH_SCOPES,
        "response_type": "code",
        "state": state,
    }
    return f"https://www.instagram.com/oauth/authorize?{urlencode(params)}"


def exchange_code(code: str) -> dict:
    with httpx.Client(timeout=30) as client:
        response = client.post(
            "https://api.instagram.com/oauth/access_token",
            data={
                "client_id": settings.INSTAGRAM_APP_ID,
                "client_secret": settings.INSTAGRAM_APP_SECRET,
                "grant_type": "authorization_code",
                "redirect_uri": settings.INSTAGRAM_REDIRECT_URI,
                "code": code,
            },
        )
    if response.status_code >= 400:
        raise InstagramAPIError("Token exchange failed", response.status_code, response.text)
    return response.json()


def exchange_long_lived(short_token: str) -> dict:
    with httpx.Client(timeout=30) as client:
        response = client.get(
            "https://graph.instagram.com/access_token",
            params={
                "grant_type": "ig_exchange_token",
                "client_secret": settings.INSTAGRAM_APP_SECRET,
                "access_token": short_token,
            },
        )
    if response.status_code >= 400:
        raise InstagramAPIError("Long-lived token exchange failed", response.status_code, response.text)
    return response.json()


def refresh_long_lived(token: str) -> dict:
    with httpx.Client(timeout=30) as client:
        response = client.get(
            "https://graph.instagram.com/refresh_access_token",
            params={"grant_type": "ig_refresh_token", "access_token": token},
        )
    if response.status_code >= 400:
        raise InstagramAPIError("Token refresh failed", response.status_code, response.text)
    return response.json()


def fetch_me(access_token: str) -> dict:
    with httpx.Client(timeout=30) as client:
        response = client.get(
            f"{graph_base()}/me",
            params={"fields": "user_id,username,name,account_type", "access_token": access_token},
        )
    if response.status_code >= 400:
        raise InstagramAPIError("Profile fetch failed", response.status_code, response.text)
    return response.json()


def subscribe_app(ig_user_id: str, access_token: str) -> dict:
    with httpx.Client(timeout=30) as client:
        response = client.post(
            f"{graph_base()}/{ig_user_id}/subscribed_apps",
            params={
                "subscribed_fields": "messages,messaging_postbacks,messaging_seen,message_reactions",
                "access_token": access_token,
            },
        )
    if response.status_code >= 400:
        raise InstagramAPIError("Webhook subscription failed", response.status_code, response.text)
    return response.json()


def send_text(ig_user_id: str, recipient_id: str, text: str, access_token: str) -> dict:
    with httpx.Client(timeout=30) as client:
        response = client.post(
            f"{graph_base()}/{ig_user_id}/messages",
            params={"access_token": access_token},
            json={"recipient": {"id": recipient_id}, "message": {"text": text}},
        )
    if response.status_code >= 400:
        raise InstagramAPIError("Send message failed", response.status_code, response.text)
    return response.json()
