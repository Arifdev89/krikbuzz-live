"""Scorecard derived entirely from persisted balls."""
from django.core.cache import cache

from .models import Ball
from .teams import TEAMS

BOWLER_WICKETS = {"bowled", "caught", "lbw", "stumped"}


def overs_text(legal_balls):
    return f"{legal_balls // 6}.{legal_balls % 6}"


def innings_scorecard(innings, balls, max_overs):
    batting, bowling, over_runs, fall = {}, {}, {}, []
    extras = {"wide": 0, "noball": 0, "bye": 0, "legbye": 0}
    runs = wickets = legal = 0

    def batter(name):
        return batting.setdefault(name, {"name": name, "runs": 0, "balls": 0, "fours": 0,
                                         "sixes": 0, "out": False, "how": "not out"})

    for ball in balls:
        bat = batter(ball.batsman)
        batter(ball.non_striker)
        bowl = bowling.setdefault(ball.bowler, {"name": ball.bowler, "balls": 0, "runs": 0,
                                                "wickets": 0})
        runs += ball.total_runs
        bat["runs"] += ball.runs_batsman
        bat["fours"] += ball.runs_batsman == 4
        bat["sixes"] += ball.runs_batsman == 6
        bat["balls"] += ball.extra_type != "wide"
        if ball.extra_type:
            extras[ball.extra_type] += ball.extras
        legal += ball.is_legal_delivery
        bowl["balls"] += ball.is_legal_delivery
        if ball.extra_type not in ("bye", "legbye"):  # byes are not charged to the bowler
            bowl["runs"] += ball.total_runs
        over = over_runs.setdefault(ball.over_number, {"over": ball.over_number, "runs": 0, "wickets": 0})
        over["runs"] += ball.total_runs
        if ball.is_wicket:
            wickets += 1
            over["wickets"] += 1
            out = batter(ball.dismissed)
            out["out"] = True
            out["how"] = ball.wicket_type if ball.wicket_type == "run out" else f"{ball.wicket_type} b {ball.bowler}"
            bowl["wickets"] += ball.wicket_type in BOWLER_WICKETS
            fall.append({"wicket": wickets, "runs": runs, "over": overs_text(legal),
                         "batter": ball.dismissed, "type": ball.wicket_type, "bowler": ball.bowler})

    for bat in batting.values():
        bat["strike_rate"] = round(bat["runs"] * 100 / bat["balls"], 1) if bat["balls"] else 0.0
    for bowl in bowling.values():
        bowl["overs"] = overs_text(bowl["balls"])
        bowl["economy"] = round(bowl["runs"] * 6 / bowl["balls"], 2) if bowl["balls"] else 0.0

    required = None
    if innings.target is not None:
        need = max(innings.target - runs, 0)
        remaining = max(max_overs * 6 - legal, 0)
        required = {"runs": need, "balls": remaining,
                    "rate": round(need * 6 / remaining, 2) if remaining else None}
    last = balls[-1] if balls else None
    crease = [innings.striker, innings.non_striker]
    return {
        "number": innings.number, "batting_team": innings.batting_team,
        "bowling_team": innings.bowling_team, "runs": runs, "wickets": wickets,
        "overs": overs_text(legal), "legal_balls": legal,
        "run_rate": round(runs * 6 / legal, 2) if legal else 0.0,
        "target": innings.target, "required": required, "complete": innings.is_complete,
        "striker": innings.striker, "non_striker": innings.non_striker,
        "current_batters": [batting.get(n) or {"name": n, "runs": 0, "balls": 0, "fours": 0,
                                               "sixes": 0, "strike_rate": 0.0, "out": False,
                                               "how": "not out"} for n in crease],
        "current_bowler": bowling.get(last.bowler) if last else None,
        "batting": list(batting.values()), "bowling": list(bowling.values()),
        "extras": {**extras, "total": sum(extras.values())},
        "fall_of_wickets": fall, "overs_summary": [over_runs[k] for k in sorted(over_runs)],
    }


def scoreboard(match):
    """Cached per (match, last_seq): many viewers cost one computation per ball."""
    key = f"scoreboard:{match.id}:{match.cycle}:{match.last_seq}"
    data = cache.get(key)
    if data is not None:
        return data
    innings_list = list(match.innings_set.filter(cycle=match.cycle).order_by("number"))
    balls = list(Ball.objects.filter(match=match, cycle=match.cycle, seq__lte=match.last_seq).order_by("seq"))
    cards = [innings_scorecard(i, [b for b in balls if b.innings == i.number], match.overs)
             for i in innings_list]
    # Show the innings being played; between innings that is the freshly opened chase.
    data = {
        "match": {"id": match.id, "title": match.title, "venue": match.venue, "overs": match.overs,
                  "status": match.status, "cycle": match.cycle, "result": match.result,
                  "teams": [{"name": n, "short": TEAMS[n]["short"], "color": TEAMS[n]["color"]}
                            for n in (match.team_a, match.team_b)]},
        "seq": match.last_seq,
        "cycle_start_seq": balls[0].seq - 1 if balls else match.last_seq,
        "current_innings": cards[-1]["number"] if cards else 1,
        "innings": cards,
        "last_six": [{"seq": b.seq, "runs": b.total_runs, "is_wicket": b.is_wicket,
                      "extra_type": b.extra_type} for b in balls[-6:]],
    }
    cache.set(key, data, 30)
    return data
