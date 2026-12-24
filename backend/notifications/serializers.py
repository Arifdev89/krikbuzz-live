from rest_framework import serializers

from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    seq = serializers.IntegerField(source="ball.seq", read_only=True)

    class Meta:
        model = Notification
        fields = ["id", "kind", "title", "body", "seq", "created_at"]
