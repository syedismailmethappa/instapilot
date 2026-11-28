from django.urls import path

from .views import (
    AssignView,
    ConversationDetailView,
    ConversationListView,
    MessageListView,
    TakeoverView,
)

urlpatterns = [
    path("", ConversationListView.as_view(), name="conversation_list"),
    path("<uuid:conversation_id>/", ConversationDetailView.as_view(), name="conversation_detail"),
    path("<uuid:conversation_id>/messages/", MessageListView.as_view(), name="conversation_messages"),
    path("<uuid:conversation_id>/assign/", AssignView.as_view(), name="conversation_assign"),
    path("<uuid:conversation_id>/takeover/", TakeoverView.as_view(), name="conversation_takeover"),
]
