import time
import uuid

from config.redis import client
from matches.broadcast import group_send

from .models import ChatMessage, ModerationLog
from .moderation import moderate

LIMIT, WINDOW_MS = 5, 10_000
# Atomic sliding window: returns 0 if allowed, else milliseconds to wait.
SLIDING_WINDOW = """
redis.call('ZREMRANGEBYSCORE', KEYS[1], 0, ARGV[1] - ARGV[2])
if redis.call('ZCARD', KEYS[1]) >= tonumber(ARGV[3]) then
  local oldest = redis.call('ZRANGE', KEYS[1], 0, 0, 'WITHSCORES')
  return math.ceil(tonumber(oldest[2]) + ARGV[2] - ARGV[1])
end
redis.call('ZADD', KEYS[1], ARGV[1], ARGV[4])
redis.call('PEXPIRE', KEYS[1], ARGV[2])
return 0
"""


def retry_after(user_id):
    now = int(time.time() * 1000)
    wait = client().eval(SLIDING_WINDOW, 1, f"krik:chatrate:{user_id}", now, WINDOW_MS, LIMIT,
                         uuid.uuid4().hex)
    return int(wait)


def submit_message(user, match, text):
    """Moderate, persist and broadcast. Returns (message, rejected_category)."""
    allowed, category, source = moderate(text)
    if not allowed:
        ModerationLog.objects.create(match=match, user=user, text=text, category=category, source=source)
        return None, category
    message = ChatMessage.objects.create(match=match, user=user, text=text, moderated_by=source)
    from asgiref.sync import async_to_sync

    from .serializers import ChatMessageSerializer

    payload = {"type": "chat", "message": dict(ChatMessageSerializer(message).data)}
    async_to_sync(group_send)(match.id, {"type": "match.chat", "payload": payload})
    return message, None
