import json

from django.conf import settings

from matches import presence
from matches.models import Ball, Innings
from matches.services import innings_scorecard

from .groq_client import complete
from .guardrails import answer_is_supported, commentary_is_supported
from .models import AICommentary, MatchSummary

COMMENTARY_PROMPT = (
    "You are a cricket commentator. Write ONE lively sentence (max 25 words) about this delivery. "
    "Use only the JSON facts. No statistics, scores, history, field positions you were not given, "
    "or player names other than those listed."
)


def commentate(ball_id):
    """Upgrade one ball's commentary. Returns the ball if its text is final."""
    # Atomic claim: a redelivered or duplicate task does nothing.
    if not AICommentary.objects.filter(ball_id=ball_id, status="pending").update(status="processing"):
        return None
    ball = Ball.objects.get(pk=ball_id)
    facts = {"over": ball.over_number, "ball": ball.ball_number, "batter": ball.batsman,
             "bowler": ball.bowler, "runs_off_bat": ball.runs_batsman, "extras": ball.extras,
             "extra_type": ball.extra_type or None, "wicket": ball.wicket_type or None,
             "dismissed": ball.dismissed or None}
    line = None
    watched = not settings.AI_ONLY_WHEN_WATCHED or presence.counts(ball.match_id)["connections"]
    if settings.GROQ_API_KEY and watched:
        # Dots and singles may use half the minute budget; big moments may use all of it.
        share = 1.0 if ball.is_wicket or ball.runs_batsman >= 4 else 0.5
        line = complete(settings.GROQ_MODEL_COMMENTARY, COMMENTARY_PROMPT, json.dumps(facts),
                        share=share, temperature=0.8)
    if line:
        line = line.strip().strip('"')
    if line and commentary_is_supported(line, ball):
        status, model = "ai", settings.GROQ_MODEL_COMMENTARY
        ball.commentary, ball.commentary_source = line, "ai"
        ball.save(update_fields=["commentary", "commentary_source", "updated_at"])
    else:
        status, model = "fallback", ""
    AICommentary.objects.filter(ball_id=ball_id).update(status=status, text=ball.commentary, model=model)
    return ball


def build_summary(summary_id):
    """Every figure comes from the database; the AI only writes the overview prose."""
    summary = MatchSummary.objects.get(pk=summary_id)
    innings = Innings.objects.get(match=summary.match_id, cycle=summary.cycle, number=summary.innings)
    balls = list(innings.balls.order_by("seq"))
    card = innings_scorecard(innings, balls, summary.match.overs)
    top = max(card["batting"], key=lambda b: (b["runs"], -b["balls"]), default=None)
    best = max(card["bowling"], key=lambda b: (b["wickets"], -b["economy"]), default=None)
    big = max(card["overs_summary"], key=lambda o: o["runs"], default=None)
    sixes = sum(b["sixes"] for b in card["batting"])
    fours = sum(b["fours"] for b in card["batting"])
    highlights = []
    if top:
        highlights.append(f"{top['name']} top-scored with {top['runs']} off {top['balls']} balls.")
    if best:
        highlights.append(f"{best['name']} returned {best['wickets']}/{best['runs']} in {best['overs']} overs.")
    if big:
        highlights.append(f"Over {big['over']} was the most expensive, costing {big['runs']} runs.")
    final = f"{card['batting_team']} {card['runs']}/{card['wickets']} in {card['overs']} overs"
    overall = (f"{final}, a run rate of {card['run_rate']}. The innings included {fours} fours "
               f"and {sixes} sixes.")
    reply = complete(settings.GROQ_MODEL_ASK,
                     "Rewrite this cricket innings summary as two natural sentences. Keep every "
                     "number and name exactly; add no new facts.", overall, max_tokens=500)
    source = "database"
    if reply and answer_is_supported(reply, overall):
        overall, source = reply, "ai"
    summary.data = {"overall": overall, "highlights": highlights, "top_scorer": top,
                    "best_bowler": best, "wickets": card["fall_of_wickets"], "final_score": final,
                    "source": source}
    summary.status = "ready"
    summary.save()
    return summary
