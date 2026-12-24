from rest_framework import serializers

from .models import MatchSummary


class AskSerializer(serializers.Serializer):
    question = serializers.CharField(max_length=300, min_length=2)


class MatchSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = MatchSummary
        fields = ["cycle", "innings", "status", "data", "created_at"]
