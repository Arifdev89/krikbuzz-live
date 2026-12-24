"""Turns committed engine events into channel-layer messages and background jobs."""
import logging

from asgiref.sync import async_to_sync
from channels.db import database_sync_to_async
from channels.layers import get_channel_layer

from .models import Ball
from .serializers import BallSerializer

logger = logging.getLogger(__name__)


def group_name(match_id):
    return f"match.{match_id}"


def ball_message(ball):
    """The wire format required by the API contract."""
    return {"type": "ball", "seq": ball.seq, "ball": dict(BallSerializer(ball).data)}


async def group_send(match_id, message):
    try:
        await get_channel_layer().group_send(group_name(match_id), message)
    except Exception:  # clients recover by gap-fill / reconnect replay
        logger.exception("Broadcast failed")


def _load(ball_id):
    ball = Ball.objects.get(pk=ball_id)
    return ball.match_id, ball_message(ball)


def _enqueue(task, *args):
    try:
        task.apply_async(args=args, retry=False)
    except Exception:  # deterministic fallback text is already stored
        logger.warning("Could not queue %s", task.name, exc_info=True)


async def publish(match_id, events):
    """Ball first, then slow or optional work, so AI never delays the broadcast."""
    from ai_engine.tasks import generate_commentary, generate_summary

    for event in events:
        if event["kind"] == "ball":
            _, payload = await database_sync_to_async(_load)(event["ball_id"])
            await group_send(match_id, {"type": "match.ball", "payload": payload})
            await database_sync_to_async(_enqueue)(generate_commentary, event["ball_id"])
        elif event["kind"] == "leaderboard":
            await group_send(match_id, {"type": "match.event", "payload": {"type": "leaderboard"}})
        elif event["kind"] == "summary":
            await database_sync_to_async(_enqueue)(generate_summary, event["summary_id"])


publish_sync = async_to_sync(publish)
