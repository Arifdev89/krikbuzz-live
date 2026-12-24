from django.db import models

from matches.models import Ball, Match, Timestamped


class Notification(Timestamped):
    match = models.ForeignKey(Match, on_delete=models.CASCADE)
    ball = models.OneToOneField(Ball, on_delete=models.CASCADE)
    kind = models.CharField(max_length=16, default="wicket")
    title = models.CharField(max_length=100)
    body = models.CharField(max_length=200)

    class Meta:
        db_table = "notifications"
