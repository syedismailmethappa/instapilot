import hashlib

from django.db import transaction
from django.utils import timezone

from apps.audit_logs.services import log_event
from apps.billing.services import start_trial_for_organization
from apps.notifications.services import queue_email

from .models import Invitation, Membership, Organization, unique_slug


def email_fingerprint(email: str) -> str:
    return hashlib.sha256(email.lower().strip().encode()).hexdigest()


def is_trial_eligible(owner_email: str) -> bool:
    fp = email_fingerprint(owner_email)
    return not Organization.objects.filter(owner_email_fingerprint=fp, trial_eligible=False).exists()


@transaction.atomic
def create_organization_for_owner(user, name: str) -> Organization:
    eligible = is_trial_eligible(user.email)
    org = Organization.objects.create(
        name=name,
        slug=unique_slug(name),
        owner=user,
        trial_eligible=eligible,
        owner_email_fingerprint=email_fingerprint(user.email),
    )
    Membership.objects.create(
        organization=org, user=user, role=Membership.Role.OWNER, is_active=True
    )
    start_trial_for_organization(org, eligible=eligible)
    log_event(user=user, organization=org, action="organization.created")
    return org


def membership_for(user, organization_id):
    return (
        Membership.objects.select_related("organization")
        .filter(user=user, organization_id=organization_id, is_active=True)
        .first()
    )


def invite_member(organization, invited_by, email, role):
    invitation = Invitation.issue(organization, email, role, invited_by)
    queue_email(
        to=email,
        template="team_invite",
        context={"organization": organization.name, "token": invitation.token},
        organization=organization,
    )
    log_event(user=invited_by, organization=organization, action="member.invited", metadata={"email": email})
    return invitation


def accept_invitation(user, token: str) -> Membership:
    invitation = Invitation.objects.select_related("organization").filter(token=token).first()
    if not invitation or not invitation.is_valid():
        raise ValueError("Invalid invitation")
    if user.email.lower() != invitation.email.lower():
        raise ValueError("Invitation was issued to a different email")
    membership, _ = Membership.objects.get_or_create(
        organization=invitation.organization,
        user=user,
        defaults={"role": invitation.role, "is_active": True},
    )
    if not membership.is_active:
        membership.is_active = True
        membership.role = invitation.role
        membership.save(update_fields=["is_active", "role"])
    invitation.accepted_at = timezone.now()
    invitation.save(update_fields=["accepted_at"])
    if user.active_organization_id is None:
        user.active_organization = invitation.organization
        user.save(update_fields=["active_organization"])
    return membership
