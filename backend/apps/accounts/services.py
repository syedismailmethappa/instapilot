from django.conf import settings
from django.utils import timezone
from rest_framework_simplejwt.tokens import RefreshToken

from apps.audit_logs.services import log_event
from apps.notifications.services import queue_email

from .models import EmailVerificationToken, PasswordResetToken, User


def issue_tokens(user: User) -> dict:
    refresh = RefreshToken.for_user(user)
    return {"access": str(refresh.access_token), "refresh": str(refresh)}


def send_verification_email(user: User) -> EmailVerificationToken:
    token = EmailVerificationToken.issue(user)
    verify_url = f"{settings.FRONTEND_URL}/verify-email?token={token.token}"
    queue_email(
        to=user.email,
        template="email_verification",
        context={"url": verify_url, "name": user.display_name or user.email},
    )
    return token


def verify_email(token_value: str) -> User:
    token = EmailVerificationToken.objects.select_related("user").filter(token=token_value).first()
    if not token or not token.is_valid():
        raise ValueError("Invalid or expired verification token")
    token.used_at = timezone.now()
    token.save(update_fields=["used_at"])
    user = token.user
    user.email_verified_at = timezone.now()
    user.save(update_fields=["email_verified_at"])
    log_event(user=user, action="email.verified", organization=user.active_organization)
    return user


def request_password_reset(email: str) -> None:
    user = User.objects.filter(email__iexact=email).first()
    if not user:
        return
    token = PasswordResetToken.issue(user)
    url = f"{settings.FRONTEND_URL}/reset-password?token={token.token}"
    queue_email(
        to=user.email,
        template="password_reset",
        context={"url": url, "name": user.display_name or user.email},
    )


def confirm_password_reset(token_value: str, password: str) -> User:
    token = PasswordResetToken.objects.select_related("user").filter(token=token_value).first()
    if not token or not token.is_valid():
        raise ValueError("Invalid or expired reset token")
    token.used_at = timezone.now()
    token.save(update_fields=["used_at"])
    user = token.user
    user.set_password(password)
    user.save(update_fields=["password"])
    log_event(user=user, action="password.reset", organization=user.active_organization)
    return user
