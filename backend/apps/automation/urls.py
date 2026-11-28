from django.urls import path

from .views import AutomationLogView, RuleDetailView, RuleListView

urlpatterns = [
    path("rules/", RuleListView.as_view(), name="automation_rules"),
    path("rules/<uuid:rule_id>/", RuleDetailView.as_view(), name="automation_rule_detail"),
    path("logs/", AutomationLogView.as_view(), name="automation_logs"),
]
