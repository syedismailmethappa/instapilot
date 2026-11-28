from django.urls import path

from .views import AISettingsView, SuggestView

urlpatterns = [
    path("settings/", AISettingsView.as_view(), name="ai_settings"),
    path("suggest/", SuggestView.as_view(), name="ai_suggest"),
]
