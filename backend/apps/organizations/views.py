from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.permissions import OwnerAdminPermission, OrganizationRolePermission

from .models import Membership
from .serializers import (
    InvitationSerializer,
    InviteSerializer,
    MembershipSerializer,
    OrganizationSerializer,
)
from .services import accept_invitation, invite_member, membership_for


class CurrentOrganizationView(APIView):
    permission_classes = [OrganizationRolePermission]

    def get(self, request):
        membership = membership_for(request.user, request.user.active_organization_id)
        return Response(OrganizationSerializer(membership.organization).data)

    def patch(self, request):
        membership = membership_for(request.user, request.user.active_organization_id)
        if membership.role not in (Membership.Role.OWNER, Membership.Role.ADMIN):
            return Response({"detail": "Forbidden"}, status=403)
        serializer = OrganizationSerializer(membership.organization, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class OrganizationListView(APIView):
    def get(self, request):
        orgs = [m.organization for m in request.user.memberships.filter(is_active=True).select_related("organization")]
        return Response(OrganizationSerializer(orgs, many=True).data)


class SwitchOrganizationView(APIView):
    def post(self, request):
        org_id = request.data.get("organization_id")
        membership = membership_for(request.user, org_id)
        if not membership:
            return Response({"detail": "Not a member of this organization"}, status=403)
        request.user.active_organization = membership.organization
        request.user.save(update_fields=["active_organization"])
        return Response(OrganizationSerializer(membership.organization).data)


class TeamListView(APIView):
    permission_classes = [OrganizationRolePermission]

    def get(self, request):
        members = Membership.objects.filter(
            organization_id=request.user.active_organization_id
        ).select_related("user")
        return Response(MembershipSerializer(members, many=True).data)


class InviteView(APIView):
    permission_classes = [OwnerAdminPermission]

    def post(self, request):
        serializer = InviteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        org = request.user.active_organization
        invitation = invite_member(
            org,
            request.user,
            serializer.validated_data["email"],
            serializer.validated_data["role"],
        )
        return Response(InvitationSerializer(invitation).data, status=status.HTTP_201_CREATED)


class AcceptInviteView(APIView):
    def post(self, request):
        token = request.data.get("token")
        try:
            membership = accept_invitation(request.user, token)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=400)
        return Response(MembershipSerializer(membership).data)


class MembershipDetailView(APIView):
    permission_classes = [OwnerAdminPermission]

    def patch(self, request, membership_id):
        membership = Membership.objects.filter(
            id=membership_id, organization_id=request.user.active_organization_id
        ).first()
        if not membership:
            return Response({"detail": "Not found"}, status=404)
        if membership.role == Membership.Role.OWNER:
            return Response({"detail": "Cannot change owner role"}, status=400)
        role = request.data.get("role")
        if role not in Membership.Role.values:
            return Response({"detail": "Invalid role"}, status=400)
        membership.role = role
        membership.save(update_fields=["role"])
        return Response(MembershipSerializer(membership).data)

    def delete(self, request, membership_id):
        membership = Membership.objects.filter(
            id=membership_id, organization_id=request.user.active_organization_id
        ).first()
        if not membership:
            return Response({"detail": "Not found"}, status=404)
        if membership.role == Membership.Role.OWNER:
            return Response({"detail": "Cannot remove owner"}, status=400)
        membership.is_active = False
        membership.save(update_fields=["is_active"])
        return Response(status=204)
