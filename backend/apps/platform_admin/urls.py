from django.urls import path

from .views import AdminOrganizationView, AdminOverviewView

urlpatterns = [
    path("overview/", AdminOverviewView.as_view(), name="platform_overview"),
    path("organizations/", AdminOrganizationView.as_view(), name="platform_organizations"),
]
