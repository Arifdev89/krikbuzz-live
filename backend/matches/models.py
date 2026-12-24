from django.db import models


class Timestamped(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Match(Timestamped):
    id = models.CharField(primary_key=True, max_length=32)
    title = models.CharField(max_length=120)
    team_a = models.CharField(max_length=60)
    team_b = models.CharField(max_length=60)
    venue = models.CharField(max_length=120, blank=True)
    overs = models.PositiveSmallIntegerField(default=20)
    status = models.CharField(max_length=12, default="live")
    # The demo loops forever: `cycle` counts replays; `last_seq` never resets.
    cycle = models.PositiveIntegerField(default=1)
    last_seq = models.PositiveBigIntegerField(default=0)
    last_ball_at = models.DateTimeField(null=True, blank=True)
    simulator_enabled = models.BooleanField(default=True)
    result = models.CharField(max_length=160, blank=True)

    class Meta:
        db_table = "matches"


class Innings(Timestamped):
    match = models.ForeignKey(Match, on_delete=models.CASCADE, related_name="innings_set")
    cycle = models.PositiveIntegerField()
    number = models.PositiveSmallIntegerField()
    batting_team = models.CharField(max_length=60)
    bowling_team = models.CharField(max_length=60)
    target = models.PositiveIntegerField(null=True, blank=True)
    runs = models.PositiveIntegerField(default=0)
    wickets = models.PositiveSmallIntegerField(default=0)
    legal_balls = models.PositiveSmallIntegerField(default=0)
    striker = models.CharField(max_length=60)
    non_striker = models.CharField(max_length=60)
    next_batter = models.PositiveSmallIntegerField(default=2)
    free_hit = models.BooleanField(default=False)
    is_complete = models.BooleanField(default=False)

    class Meta:
        db_table = "innings"
        constraints = [
            models.UniqueConstraint(fields=["match", "cycle", "number"], name="uniq_innings"),
        ]


class Ball(Timestamped):
    match = models.ForeignKey(Match, on_delete=models.CASCADE, related_name="balls")
    innings_ref = models.ForeignKey(Innings, on_delete=models.CASCADE, related_name="balls")
    cycle = models.PositiveIntegerField()
    innings = models.PositiveSmallIntegerField()
    over_number = models.PositiveSmallIntegerField()  # 1-based
    ball_number = models.PositiveSmallIntegerField()  # legal ball in the over (1-6)
    seq = models.PositiveBigIntegerField()
    batsman = models.CharField(max_length=60)
    non_striker = models.CharField(max_length=60)
    bowler = models.CharField(max_length=60)
    runs_batsman = models.PositiveSmallIntegerField(default=0)
    extras = models.PositiveSmallIntegerField(default=0)
    extra_type = models.CharField(max_length=8, blank=True)  # wide | noball | bye | legbye
    total_runs = models.PositiveSmallIntegerField(default=0)
    is_wicket = models.BooleanField(default=False)
    wicket_type = models.CharField(max_length=12, blank=True)
    dismissed = models.CharField(max_length=60, blank=True)
    is_legal_delivery = models.BooleanField(default=True)
    commentary = models.CharField(max_length=300, blank=True)
    commentary_source = models.CharField(max_length=8, default="auto")  # auto | ai
    # Innings totals right after this ball, so live clients need no extra request.
    score_after = models.JSONField(default=dict)

    class Meta:
        db_table = "balls"
        ordering = ["seq"]
        constraints = [models.UniqueConstraint(fields=["match", "seq"], name="uniq_ball_seq")]
        indexes = [
            models.Index(fields=["match", "innings", "over_number"], name="ball_over_idx"),
            models.Index(fields=["match", "cycle", "innings", "seq"], name="ball_cycle_idx"),
        ]
