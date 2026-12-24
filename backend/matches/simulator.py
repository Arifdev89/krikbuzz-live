"""Always-on simulator with a Redis leader lock.

Every backend instance runs this loop, but only the lock holder bowls. If the
leader dies the lock expires and another instance takes over. The database row
lock plus `min_gap` protect correctness even if two ever believe they lead.
"""
import asyncio
import logging
import uuid

import redis.asyncio as aioredis
from channels.db import database_sync_to_async
from django.conf import settings

from .broadcast import publish
from .engine import DEMO_ID, bowl_next_ball, ensure_demo_match
from .models import Match

logger = logging.getLogger(__name__)
LOCK_KEY = "krik:simulator:leader"
LOCK_TTL_MS = 8000
# Compare-and-set so an instance only renews or releases its own lock.
RENEW = "if redis.call('get',KEYS[1])==ARGV[1] then return redis.call('pexpire',KEYS[1],ARGV[2]) end return 0"
RELEASE = "if redis.call('get',KEYS[1])==ARGV[1] then return redis.call('del',KEYS[1]) end return 0"


def _enable():
    ensure_demo_match()
    Match.objects.filter(pk=DEMO_ID).update(simulator_enabled=True)


def _enabled():
    return Match.objects.filter(pk=DEMO_ID, simulator_enabled=True).exists()


async def run_forever():
    token = uuid.uuid4().hex
    conn = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
    interval = settings.BALL_INTERVAL_SECONDS
    loop = asyncio.get_running_loop()
    ready = False
    try:
        while True:
            started = loop.time()
            try:
                leader = bool(await conn.eval(RENEW, 1, LOCK_KEY, token, LOCK_TTL_MS))
                if not leader:
                    leader = bool(await conn.set(LOCK_KEY, token, nx=True, px=LOCK_TTL_MS))
                    ready = False
                if leader:
                    if not ready:
                        await database_sync_to_async(_enable)()
                        ready = True
                        logger.info("This instance is now the simulator leader")
                    if await database_sync_to_async(_enabled)():
                        events = await database_sync_to_async(bowl_next_ball)(min_gap=interval * 0.8)
                        await publish(DEMO_ID, events)
            except asyncio.CancelledError:
                raise
            except Exception:  # DB or Redis blip: keep looping forever
                logger.exception("Simulator tick failed; retrying")
            await asyncio.sleep(max(0.1, interval - (loop.time() - started)))
    finally:
        try:
            await conn.eval(RELEASE, 1, LOCK_KEY, token)
            await conn.aclose()
        except Exception:
            pass
