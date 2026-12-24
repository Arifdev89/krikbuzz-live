from django.conf import settings
from django.db import models

from matches.models import Match, Timestamped


class Prediction(Timestamped):
    BUCKETS = ["0-5", "6-10", "11+"]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    match = models.ForeignKey(Match, on_delete=models.CASCADE)
    cycle = models.PositiveIntegerField()
    innings = models.PositiveSmallIntegerField()
    over = models.PositiveSmallIntegerField()
    bucket = models.CharField(max_length=4, choices=[(b, b) for b in BUCKETS])

    class Meta:
        db_table = "predictions"
        constraints = [models.UniqueConstraint(
            fields=["user", "match", "cycle", "innings", "over"], name="uniq_prediction")]
        indexes = [models.Index(fields=["user", "innings", "over"], name="pred_user_over_idx"),
                   models.Index(fields=["match", "cycle", "innings", "over"], name="pred_match_over_idx")]


class PredictionScore(Timestamped):
    # One-to-one: the database itself forbids scoring a prediction twice.
    prediction = models.OneToOneField(Prediction, on_delete=models.CASCADE, related_name="score")
    actual_runs = models.PositiveSmallIntegerField()
    points = models.PositiveSmallIntegerField()

    class Meta:
        db_table = "prediction_scores"
