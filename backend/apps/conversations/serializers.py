from rest_framework import serializers

from apps.messages.models import Message

from .models import Conversation


class ConversationSerializer(serializers.ModelSerializer):
    instagram_username = serializers.CharField(source="instagram_account.username", read_only=True)

    class Meta:
        model = Conversation
        fields = (
            "id",
            "participant_id",
            "participant_username",
            "instagram_username",
            "status",
            "unread_count",
            "last_message_at",
            "last_message_preview",
            "assigned_to",
            "human_takeover",
            "notes",
        )


class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = (
            "id",
            "direction",
            "sender_type",
            "body",
            "status",
            "error",
            "created_at",
        )
