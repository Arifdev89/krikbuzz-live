from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Count, F, Q, Sum

from matches.models import Ball, Match

from .models import Prediction, PredictionScore


class PredictionError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def bucket_for(runs):
    return "0-5" if runs <= 5 else "6-10" if runs <= 10 else "11+"


def points_for(bucket, actual_runs):
    distance = abs(Prediction.BUCKETS.index(bucket) - Prediction.BUCKETS.index(bucket_for(actual_runs)))
    return {0: 10, 1: 3}.get(distance, 0)


def open_overs(match):
    """Overs that can still be predicted, as (cycle, innings, over) tuples."""
    innings = match.innings_set.filter(cycle=match.cycle).order_by("-number").first()
    if innings is None:
        return []
    upcoming = []
    if not innings.is_complete:
        bowled = Ball.objects.filter(match=match, cycle=match.cycle, innings=innings.number)
        started = bowled.order_by("-seq").values_list("over_number", flat=True).first() or 0
        upcoming = [(match.cycle, innings.number, o) for o in range(started + 1, match.overs + 1)]
        if innings.number == 1:
            upcoming += [(match.cycle, 2, o) for o in range(1, match.overs + 1)]
    if not upcoming:
        # Last over of the match: the next one is over 1 of the replay, whose
        # first ball also creates it, so it must be predictable now.
        upcoming = [(match.cycle + 1, 1, 1)]
    return upcoming[: settings.PREDICTION_MAX_OVERS_AHEAD]


@transaction.atomic
def place_prediction(user, match_id, innings, over, bucket):
    # Same row lock as the engine: an over cannot start between check and insert.
    match = Match.objects.select_for_update().get(pk=match_id)
    target = next((t for t in open_overs(match) if t[1:] == (innings, over)), None)
    cycle = target[0] if target else match.cycle
    duplicate = PredictionError("You have already predicted this over.", 409)
    if Prediction.objects.filter(user=user, match=match, cycle=cycle, innings=innings, over=over).exists():
        raise duplicate
    if not target:
        if Ball.objects.filter(match=match, cycle=cycle, innings=innings, over_number__gte=over).exists():
            raise PredictionError("Too late: that over has already started.", 409)
        raise PredictionError("That over is not open for predictions yet.", 400)
    try:
        with transaction.atomic():
            return Prediction.objects.create(user=user, match=match, cycle=cycle,
                                             innings=innings, over=over, bucket=bucket)
    except IntegrityError:
        raise duplicate


def score_over(match, innings, over):
    """Called inside the engine transaction when an over (or innings) ends."""
    pending = list(Prediction.objects.filter(match=match, cycle=match.cycle, innings=innings.number,
                                             over=over, score__isnull=True))
    if not pending:
        return 0
    actual = Ball.objects.filter(innings_ref=innings, over_number=over).aggregate(
        total=Sum("total_runs"))["total"] or 0
    PredictionScore.objects.bulk_create(
        [PredictionScore(prediction=p, actual_runs=actual, points=points_for(p.bucket, actual))
         for p in pending], ignore_conflicts=True)
    return len(pending)


def leaderboard(match, limit=100):
    rows = (Prediction.objects.filter(match=match)
            .values("user_id", username=F("user__name"))
            .annotate(total_points=Sum("score__points", default=0),
                      correct_predictions=Count("score", filter=Q(score__points=10)),
                      prediction_count=Count("id"))
            .order_by("-total_points", "-correct_predictions", "prediction_count", "user_id")[:limit])
    return [{"rank": i, **row} for i, row in enumerate(rows, 1)]
