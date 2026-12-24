"""/ws?matchId=<id>&since=<seq>

Ordering guarantee: the socket joins the group BEFORE reading the replay from
the database. Live messages that arrive meanwhile queue behind `connect` (a
consumer handles one message at a time). `last_seq` then drops duplicates and
any gap is filled from the database, so the client sees every seq once, in order.
"""
from urllib.parse import parse_qs

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer

from . import presence
from .broadcast import ball_message, group_name
from .models import Ball, Match

REPLAY_CHUNK = 500


def _replay(match_id, after, upto=None):
    query = Ball.objects.filter(match_id=match_id, seq__gt=after).order_by("seq")
    if upto is not None:
        query = query.filter(seq__lte=upto)
    return [ball_message(b) for b in query[:REPLAY_CHUNK]]


class MatchConsumer(AsyncJsonWebsocketConsumer):
    group = None

    async def connect(self):
        params = parse_qs(self.scope["query_string"].decode())
        self.match_id = params.get("matchId", [""])[0]
        raw_since = params.get("since", [None])[0]
        self.user = self.scope.get("user")
        subprotocol = "bearer" if "bearer" in self.scope.get("subprotocols", []) else None

        match = await database_sync_to_async(Match.objects.filter(pk=self.match_id).first)()
        if match is None or (raw_since is not None and not (raw_since.isdecimal() and len(raw_since) < 18)):
            await self.accept(subprotocol)
            await self.close(code=4404 if match is None else 4400)
            return
        if self.scope.get("auth_failed"):
            await self.accept(subprotocol)
            await self.close(code=4401)
            return

        self.group = group_name(self.match_id)
        await self.channel_layer.group_add(self.group, self.channel_name)  # subscribe first
        await self.accept(subprotocol)
        await database_sync_to_async(presence.touch)(self.match_id, self.channel_name, self._uid())

        if raw_since is None:  # live only: start from what is committed now
            match = await database_sync_to_async(Match.objects.get)(pk=self.match_id)
            self.last_seq = match.last_seq
        else:
            self.last_seq = int(raw_since)
            await self._send_from_db()

    async def disconnect(self, code):
        if self.group:
            await self.channel_layer.group_discard(self.group, self.channel_name)
            await database_sync_to_async(presence.leave)(self.match_id, self.channel_name, self._uid())

    async def receive_json(self, content, **kwargs):
        if isinstance(content, dict) and content.get("type") == "ping":
            await database_sync_to_async(presence.touch)(self.match_id, self.channel_name, self._uid())
            await self.send_json({"type": "pong"})

    async def receive(self, text_data=None, bytes_data=None, **kwargs):
        try:
            await super().receive(text_data=text_data, bytes_data=bytes_data, **kwargs)
        except ValueError:  # ignore malformed frames
            pass

    def _uid(self):
        return self.user.id if self.user else None

    async def _send_from_db(self, upto=None):
        while True:
            batch = await database_sync_to_async(_replay)(self.match_id, self.last_seq, upto)
            for message in batch:
                await self.send_json(message)
                self.last_seq = message["seq"]
            if len(batch) < REPLAY_CHUNK:
                return

    # --- channel layer handlers -------------------------------------------
    async def match_ball(self, event):
        payload = event["payload"]
        seq = payload["seq"]
        if seq <= self.last_seq:
            return
        if seq > self.last_seq + 1:  # a broadcast arrived early or was lost
            await self._send_from_db(upto=seq - 1)
        await self.send_json(payload)
        self.last_seq = seq

    async def match_event(self, event):
        await self.send_json(event["payload"])

    async def match_chat(self, event):
        if self.user:  # chat is for signed-in fans only
            await self.send_json(event["payload"])
