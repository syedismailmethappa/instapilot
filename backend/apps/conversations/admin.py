from django.contrib import admin

from apps.messages.models import Message

from .models import Conversation


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ("participant_id", "organization", "status", "human_takeover", "unread_count")


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ("conversation", "direction", "sender_type", "status", "created_at")
