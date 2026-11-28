import secrets
from datetime import timedelta

from django.core.cache import cache
from django.utils import timezone

from apps.billing.entitlements import current_subscription, entitlements_for
from apps.instagram.client import (
    InstagramAPIError,
    authorization_url,
    exchange_code,
    exchange_long_lived,
    fetch_me,
    refresh_long_lived,
    subscribe_app,
)
from apps.notifications.services import queue_email

from .models import InstagramAccount


def start_oauth(organization, user) -> str:
    ents = entitlements_for(organization)
    connected = InstagramAccount.objects.filter(organization=organization, status=InstagramAccount.Status.ACTIVE).count()
    if connected >= int(ents.get("instagram_accounts") or 0):
        raise PermissionError("Instagram account limit reached for the current plan")
    state = secrets.token_urlsafe(24)
    cache.set(
        f"ig_oauth:{state}",
        {"organization_id": str(organization.id), "user_id": str(user.id)},
        timeout=600,
    )
    return authorization_url(state)


def complete_oauth(code: str, state: str) -> InstagramAccount:
    payload = cache.get(f"ig_oauth:{state}")
    if not payload:
        raise ValueError("Invalid or expired OAuth state")
    cache.delete(f"ig_oauth:{state}")
    from apps.organizations.models import Organization

    organization = Organization.objects.get(id=payload["organization_id"])
    short = exchange_code(code)
    short_token = short.get("access_token") or (short.get("data") or [{}])[0].get("access_token")
    if not short_token:
        raise InstagramAPIError("No access_token in exchange response", payload=short)
    long_lived = exchange_long_lived(short_token)
    token = long_lived.get("access_token")
    expires_in = int(long_lived.get("expires_in") or 5184000)
    profile = fetch_me(token)
    ig_user_id = str(profile.get("user_id") or profile.get("id") or "")
    account, _ = InstagramAccount.objects.update_or_create(
        organization=organization,
        ig_user_id=ig_user_id,
        defaults={
            "username": profile.get("username") or "",
            "name": profile.get("name") or "",
            "account_type": profile.get("account_type") or "",
            "token_expires_at": timezone.now() + timedelta(seconds=expires_in),
            "scopes": ",".join(short.get("permissions", "").split(",")) if isinstance(short.get("permissions"), str) else "",
            "status": InstagramAccount.Status.ACTIVE,
            "last_error": "",
        },
    )
    account.set_access_token(token)
    try:
        subscribe_app(ig_user_id, token)
        account.webhook_subscribed = True
    except InstagramAPIError as exc:
        account.last_error = str(exc)
        account.webhook_subscribed = False
    account.save()
    return account


def disconnect_account(organization, account_id) -> None:
    account = InstagramAccount.objects.filter(organization=organization, id=account_id).first()
    if not account:
        raise ValueError("Account not found")
    account.status = InstagramAccount.Status.DISCONNECTED
    account.encrypted_access_token = ""
    account.save(update_fields=["status", "encrypted_access_token", "updated_at"])
    queue_email(
        to=organization.owner.email,
        template="instagram_disconnected",
        context={},
        organization=organization,
    )


def refresh_account_token(account: InstagramAccount) -> None:
    token = account.get_access_token()
    data = refresh_long_lived(token)
    account.set_access_token(data["access_token"])
    expires_in = int(data.get("expires_in") or 5184000)
    account.token_expires_at = timezone.now() + timedelta(seconds=expires_in)
    account.status = InstagramAccount.Status.ACTIVE
    account.save()
