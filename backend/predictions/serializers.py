from rest_framework import serializers

from .models import Prediction


class PredictionInputSerializer(serializers.Serializer):
    innings = serializers.IntegerField(min_value=1, max_value=2)
    over = serializers.IntegerField(min_value=1, max_value=50)
    bucket = serializers.ChoiceField(choices=Prediction.BUCKETS)


class PredictionSerializer(serializers.ModelSerializer):
    points = serializers.SerializerMethodField()
    actual_runs = serializers.SerializerMethodField()

    class Meta:
        model = Prediction
        fields = ["id", "cycle", "innings", "over", "bucket", "points", "actual_runs", "created_at"]

    def get_points(self, obj):
        return obj.score.points if hasattr(obj, "score") else None

    def get_actual_runs(self, obj):
        return obj.score.actual_runs if hasattr(obj, "score") else None
