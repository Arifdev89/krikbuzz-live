from celery import shared_task

from matches.broadcast import group_send

from .services import build_summary, commentate


def _push(match_id, payload):
    from asgiref.sync import async_to_sync

    async_to_sync(group_send)(match_id, {"type": "match.event", "payload": payload})


@shared_task(ignore_result=True, expires=60)
def generate_commentary(ball_id):
    ball = commentate(ball_id)
    if ball and ball.ai.status == "ai":
        _push(ball.match_id, {"type": "commentary", "seq": ball.seq, "commentary": ball.commentary})


@shared_task(ignore_result=True)
def generate_summary(summary_id):
    summary = build_summary(summary_id)
    _push(summary.match_id, {"type": "summary", "innings": summary.innings, "cycle": summary.cycle})
