from django.db import models

from matches.models import Ball, Match, Timestamped


class AICommentary(Timestamped):
    ball = models.OneToOneField(Ball, on_delete=models.CASCADE, related_name="ai")
    status = models.CharField(max_length=10, default="pending")  # pending|processing|ai|fallback
    text = models.CharField(max_length=300, blank=True)
    model = models.CharField(max_length=80, blank=True)

    class Meta:
        db_table = "ai_commentary"


class MatchSummary(Timestamped):
    match = models.ForeignKey(Match, on_delete=models.CASCADE, related_name="summaries")
    cycle = models.PositiveIntegerField()
    innings = models.PositiveSmallIntegerField()
    status = models.CharField(max_length=10, default="pending")
    data = models.JSONField(default=dict)

    class Meta:
        db_table = "match_summaries"
        constraints = [models.UniqueConstraint(fields=["match", "cycle", "innings"], name="uniq_summary")]
