from django.conf import settings
from django.db import models

from matches.models import Match, Timestamped


class ChatMessage(Timestamped):
    match = models.ForeignKey(Match, on_delete=models.CASCADE)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    text = models.CharField(max_length=300)
    moderated_by = models.CharField(max_length=8)  # ai | rules

    class Meta:
        db_table = "chat_messages"
        indexes = [models.Index(fields=["match", "created_at"], name="chat_match_time_idx")]


class ModerationLog(Timestamped):
    match = models.ForeignKey(Match, on_delete=models.CASCADE)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    text = models.CharField(max_length=300)
    category = models.CharField(max_length=24)
    source = models.CharField(max_length=8)

    class Meta:
        db_table = "moderation_logs"
