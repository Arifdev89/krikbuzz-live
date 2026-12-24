"""The match engine. `bowl_next_ball` is the single writer of match state.

Concurrency: every write locks the Match row (SELECT ... FOR UPDATE), so two
producers (simulator, admin endpoint, a second instance) are serialised and
`seq` stays unique, gapless and increasing.
"""
import random
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from ai_engine.models import AICommentary, MatchSummary
from notifications.services import record_wicket
from predictions.services import score_over

from .commentary import fallback_commentary
from .models import Ball, Innings, Match
from .teams import bowlers, players

DEMO_ID = "demo"
# outcome, weight
OUTCOMES = [("0", 30), ("1", 32), ("2", 8), ("3", 1), ("4", 12), ("6", 6), ("W", 5),
            ("wide", 3), ("noball", 1), ("bye", 1), ("legbye", 1)]


def ensure_demo_match():
    match, created = Match.objects.get_or_create(
        id=DEMO_ID,
        defaults={"title": "Krikbuzz Demo T20", "team_a": "Bengaluru Blazers",
                  "team_b": "Mumbai Mariners", "venue": "Demo Oval, Bengaluru",
                  "overs": settings.MATCH_OVERS},
    )
    with transaction.atomic():
        match = Match.objects.select_for_update().get(pk=match.pk)
        if not match.innings_set.filter(cycle=match.cycle).exists():
            _open_innings(match, 1)
    return match


def _open_innings(match, number, target=None):
    batting, bowling = (match.team_a, match.team_b) if number == 1 else (match.team_b, match.team_a)
    xi = players(batting)
    return Innings.objects.create(match=match, cycle=match.cycle, number=number,
                                  batting_team=batting, bowling_team=bowling, target=target,
                                  striker=xi[0], non_striker=xi[1])


def current_innings(match):
    return match.innings_set.filter(cycle=match.cycle).order_by("-number").first()


def random_delivery(rng, free_hit=False):
    """Return (runs_batsman, extras, extra_type, wicket_type)."""
    kind = rng.choices([o for o, _ in OUTCOMES], weights=[w for _, w in OUTCOMES])[0]
    if kind == "wide":
        return 0, 1, "wide", ""
    if kind == "noball":
        return rng.choices([0, 1, 2, 4, 6], weights=[35, 30, 10, 15, 10])[0], 1, "noball", ""
    if kind in ("bye", "legbye"):
        return 0, rng.choices([1, 2, 4], weights=[75, 15, 10])[0], kind, ""
    if kind == "W":
        if free_hit:  # only a run out can dismiss a batter on a free hit
            return rng.choice([0, 1]), 0, "", ""
        wicket = rng.choices(["caught", "bowled", "lbw", "run out", "stumped"],
                             weights=[50, 22, 14, 9, 5])[0]
        return 0, 0, "", wicket
    return int(kind), 0, "", ""


@transaction.atomic
def bowl_next_ball(match_id=DEMO_ID, rng=None, outcome=None, min_gap=None):
    """Create one delivery and return the list of realtime events to publish.

    `outcome` forces a delivery (tests). `min_gap` (seconds) makes the call a
    no-op if another producer bowled very recently.
    """
    rng = rng or random.SystemRandom()
    match = Match.objects.select_for_update().get(pk=match_id)
    now = timezone.now()
    if min_gap and match.last_ball_at and now - match.last_ball_at < timedelta(seconds=min_gap):
        return []

    innings = current_innings(match)
    if innings is None or (innings.is_complete and innings.number == 2):
        if innings is not None:  # previous match finished: loop into a new one
            match.cycle += 1
            match.result = ""
        innings = _open_innings(match, 1)

    over_no = innings.legal_balls // 6 + 1
    ball_no = innings.legal_balls % 6 + 1
    bowler = bowlers(innings.bowling_team)[(over_no - 1) % 5]
    runs, extras, extra_type, wicket_type = outcome or random_delivery(rng, innings.free_hit)

    legal = extra_type not in ("wide", "noball")
    total = runs + extras
    striker, non_striker = innings.striker, innings.non_striker

    innings.runs += total
    if legal:
        innings.legal_balls += 1
        innings.free_hit = False
    elif extra_type == "noball":
        innings.free_hit = True

    # Strike rotates on odd runs actually run (the 1-run wide/no-ball penalty is not run).
    ran = runs + (extras if extra_type in ("bye", "legbye") else 0)
    if extra_type == "wide":
        ran = extras - 1
    if ran % 2 == 1:
        innings.striker, innings.non_striker = non_striker, striker

    dismissed = ""
    if wicket_type:
        dismissed = striker
        innings.wickets += 1
        xi = players(innings.batting_team)
        if innings.wickets < 10:
            incoming = xi[innings.next_batter]
            innings.next_batter += 1
            if innings.striker == dismissed:
                innings.striker = incoming
            else:
                innings.non_striker = incoming

    over_finished = legal and innings.legal_balls % 6 == 0
    if over_finished:
        innings.striker, innings.non_striker = innings.non_striker, innings.striker

    innings_over = (innings.wickets >= 10 or innings.legal_balls >= match.overs * 6
                    or (innings.target is not None and innings.runs >= innings.target))
    innings.is_complete = innings_over
    innings.save()

    match.last_seq += 1
    match.last_ball_at = now
    ball = Ball(match=match, innings_ref=innings, cycle=match.cycle, innings=innings.number,
                over_number=over_no, ball_number=ball_no, seq=match.last_seq, batsman=striker,
                non_striker=non_striker, bowler=bowler, runs_batsman=runs, extras=extras,
                extra_type=extra_type, total_runs=total, is_wicket=bool(wicket_type),
                wicket_type=wicket_type, dismissed=dismissed, is_legal_delivery=legal)
    ball.commentary = fallback_commentary(ball)
    ball.score_after = {
        "runs": innings.runs, "wickets": innings.wickets,
        "overs": f"{innings.legal_balls // 6}.{innings.legal_balls % 6}",
        "batting_team": innings.batting_team, "target": innings.target,
        "striker": innings.striker, "non_striker": innings.non_striker,
        "innings_complete": innings_over,
    }
    ball.save()
    AICommentary.objects.create(ball=ball)  # one row (and so one job) per ball

    events = [{"kind": "ball", "ball_id": ball.id}]
    if wicket_type:
        record_wicket(ball)
    if (over_finished or innings_over) and score_over(match, innings, over_no):
        events.append({"kind": "leaderboard"})

    if innings_over:
        summary, _ = MatchSummary.objects.get_or_create(match=match, cycle=match.cycle,
                                                        innings=innings.number)
        events.append({"kind": "summary", "summary_id": summary.id})
        if innings.number == 1:
            _open_innings(match, 2, target=innings.runs + 1)
        else:
            match.result = _result(match, innings)
    match.save()
    return events


def _result(match, second):
    if second.runs >= second.target:
        margin = 10 - second.wickets
        return f"{second.batting_team} won by {margin} wicket{'s' if margin != 1 else ''}"
    if second.runs == second.target - 1:
        return "Match tied"
    margin = second.target - 1 - second.runs
    return f"{second.bowling_team} won by {margin} run{'s' if margin != 1 else ''}"
