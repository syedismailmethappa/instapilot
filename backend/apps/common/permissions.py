from rest_framework.permissions import BasePermission

from apps.organizations.models import Membership


class HasOrganization(BasePermission):
    message = "An organization context is required."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and getattr(request.user, "active_organization_id", None))


class OrganizationRolePermission(BasePermission):
    allowed_roles: tuple[str, ...] = (
        Membership.Role.OWNER,
        Membership.Role.ADMIN,
        Membership.Role.AGENT,
        Membership.Role.VIEWER,
    )

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        org_id = getattr(request.user, "active_organization_id", None)
        if not org_id:
            return False
        return Membership.objects.filter(
            user=request.user,
            organization_id=org_id,
            is_active=True,
            role__in=self.allowed_roles,
        ).exists()


class OwnerAdminPermission(OrganizationRolePermission):
    allowed_roles = (Membership.Role.OWNER, Membership.Role.ADMIN)


class AgentPlusPermission(OrganizationRolePermission):
    allowed_roles = (Membership.Role.OWNER, Membership.Role.ADMIN, Membership.Role.AGENT)
