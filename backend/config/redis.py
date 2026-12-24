import redis
from django.conf import settings

_clients = {}


def client():
    """Shared synchronous Redis client (connection pooled)."""
    url = settings.REDIS_URL
    if url not in _clients:
        _clients[url] = redis.Redis.from_url(url, decode_responses=True, socket_timeout=3)
    return _clients[url]
