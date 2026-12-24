from rest_framework import serializers

from .models import Ball, Match


class BallSerializer(serializers.ModelSerializer):
    match_id = serializers.CharField(read_only=True)

    class Meta:
        model = Ball
        fields = ["id", "match_id", "innings", "over_number", "ball_number", "seq", "batsman",
                  "non_striker", "bowler", "runs_batsman", "extras", "extra_type", "total_runs",
                  "is_wicket", "wicket_type", "dismissed", "is_legal_delivery", "commentary",
                  "commentary_source",
                  "cycle", "score_after", "created_at"]


class MatchSerializer(serializers.ModelSerializer):
    class Meta:
        model = Match
        fields = ["id", "title", "team_a", "team_b", "venue", "overs", "status", "cycle",
                  "last_seq", "result"]


class SimulateSerializer(serializers.Serializer):
    balls = serializers.IntegerField(min_value=1, max_value=36, default=1)


class SimulatorControlSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=["start", "stop"])
