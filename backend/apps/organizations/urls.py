from django.urls import path

from .views import (
    AcceptInviteView,
    CurrentOrganizationView,
    InviteView,
    MembershipDetailView,
    OrganizationListView,
    SwitchOrganizationView,
    TeamListView,
)

urlpatterns = [
    path("", OrganizationListView.as_view(), name="organization_list"),
    path("current/", CurrentOrganizationView.as_view(), name="organization_current"),
    path("switch/", SwitchOrganizationView.as_view(), name="organization_switch"),
    path("team/", TeamListView.as_view(), name="team_list"),
    path("team/invite/", InviteView.as_view(), name="team_invite"),
    path("team/accept/", AcceptInviteView.as_view(), name="team_accept"),
    path("team/<uuid:membership_id>/", MembershipDetailView.as_view(), name="team_membership"),
]
