from django.urls import path

from .views import ConversationAnalyticsView, OverviewView, UsageView

urlpatterns = [
    path("overview/", OverviewView.as_view(), name="analytics_overview"),
    path("usage/", UsageView.as_view(), name="analytics_usage"),
    path("conversations/", ConversationAnalyticsView.as_view(), name="analytics_conversations"),
]
