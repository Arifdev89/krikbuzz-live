from rest_framework import serializers

from .models import ChatMessage, ModerationLog


class ChatInputSerializer(serializers.Serializer):
    text = serializers.CharField(max_length=300)


class ChatMessageSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.name", read_only=True)
    user_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = ChatMessage
        fields = ["id", "user_id", "username", "text", "created_at"]


class ModerationLogSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.name", read_only=True)

    class Meta:
        model = ModerationLog
        fields = ["id", "username", "text", "category", "source", "created_at"]
