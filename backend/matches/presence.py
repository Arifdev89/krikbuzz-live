"""Who is watching: a Redis sorted set of sockets scored by last heartbeat."""
import time

from config.redis import client

WINDOW = 75


def _key(match_id):
    return f"krik:presence:{match_id}"


def touch(match_id, channel, user_id):
    member = f"{user_id or 0}|{channel}"
    client().zadd(_key(match_id), {member: time.time()})


def leave(match_id, channel, user_id):
    client().zrem(_key(match_id), f"{user_id or 0}|{channel}")


def counts(match_id):
    conn = client()
    conn.zremrangebyscore(_key(match_id), 0, time.time() - WINDOW)
    members = conn.zrange(_key(match_id), 0, -1)
    fans = {m.split("|")[0] for m in members} - {"0"}
    return {"connections": len(members), "signed_in_fans": len(fans)}
