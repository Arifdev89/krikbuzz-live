import asyncio
import random

from asgiref.sync import async_to_sync, sync_to_async
from channels.testing import WebsocketCommunicator
from rest_framework_simplejwt.tokens import AccessToken

from config.asgi import application
from config.testing import ApiTestCase, RealtimeTestCase
from matches import broadcast
from matches.engine import bowl_next_ball, current_innings
from matches.models import Ball, Match
from matches.services import scoreboard


class EngineTests(ApiTestCase):
    def match_now(self):
        return Match.objects.get(pk="demo")

    def innings(self):
        return current_innings(self.match_now())

    def test_health_and_matches_contract(self):
        self.assertEqual(self.client.get("/api/health").json(), {"status": "ok"})
        self.assertEqual(self.client.get("/api/matches").json()[0]["id"], "demo")

    def test_ball_is_persisted_with_increasing_unique_seq(self):
        for _ in range(5):
            self.bowl()
        self.assertEqual(list(Ball.objects.values_list("seq", flat=True)), [1, 2, 3, 4, 5])

    def test_balls_since_returns_only_newer_in_order(self):
        for _ in range(6):
            self.bowl()
        res = self.client.get("/api/matches/demo/balls?since=3")
        self.assertEqual([b["seq"] for b in res.json()["balls"]], [4, 5, 6])
        ball = res.json()["balls"][0]
        for field in ("id", "match_id", "innings", "over_number", "ball_number", "batsman", "bowler",
                      "runs_batsman", "extras", "total_runs", "is_wicket", "wicket_type",
                      "is_legal_delivery", "commentary", "created_at"):
            self.assertIn(field, ball)
        self.assertEqual(self.client.get("/api/matches/demo/balls?since=abc").status_code, 400)
        self.assertEqual(self.client.get("/api/matches/nope/balls").status_code, 404)

    def test_wides_and_noballs_add_runs_but_no_legal_ball(self):
        self.bowl((0, 1, "wide", ""))
        self.bowl((4, 1, "noball", ""))
        self.bowl((0, 2, "legbye", ""))
        card = scoreboard(self.match_now())["innings"][0]
        self.assertEqual((card["runs"], card["overs"], card["extras"]["total"]), (8, "0.1", 4))
        self.assertEqual(card["batting"][0]["balls"], 2)  # no-ball and leg bye faced, wide not
        self.assertEqual(card["bowling"][0]["runs"], 6)   # leg byes not charged to the bowler

    def test_run_rate_wickets_and_score_match_stored_balls(self):
        self.bowl_over(9)
        self.bowl((0, 0, "", "bowled"))
        card = scoreboard(self.match_now())["innings"][0]
        self.assertEqual((card["runs"], card["wickets"], card["overs"]), (9, 1, "1.1"))
        self.assertEqual(card["run_rate"], round(9 * 6 / 7, 2))
        self.assertEqual((self.innings().runs, self.innings().wickets), (9, 1))

    def test_over_transition_rotates_bowler_and_numbering(self):
        self.bowl((0, 1, "wide", ""))
        self.bowl_over(0)
        self.bowl()
        balls = list(Ball.objects.all())
        self.assertEqual([(b.over_number, b.ball_number) for b in balls[:2]], [(1, 1), (1, 1)])
        self.assertEqual((balls[-1].over_number, balls[-1].ball_number), (2, 1))
        self.assertNotEqual(balls[-1].bowler, balls[0].bowler)

    def test_free_hit_blocks_non_run_out_dismissal(self):
        from matches.engine import random_delivery

        rng = random.Random(1)
        results = [random_delivery(rng, free_hit=True) for _ in range(500)]
        self.assertFalse(any(r[3] for r in results))

    def test_innings_and_match_loop_forever(self):
        Match.objects.filter(pk="demo").update(overs=1)
        rng = random.Random(7)
        for _ in range(60):
            bowl_next_ball(rng=rng)
        match = self.match_now()
        self.assertGreater(match.cycle, 2)
        self.assertEqual(list(Ball.objects.values_list("seq", flat=True)), list(range(1, 61)))
        for innings in match.innings_set.filter(is_complete=True):
            balls = innings.balls.all()
            self.assertEqual(sum(b.total_runs for b in balls), innings.runs)
            self.assertLessEqual(sum(b.is_legal_delivery for b in balls), 6)
            self.assertLessEqual(innings.wickets, 10)

    def test_chase_has_target_and_required_rate(self):
        Match.objects.filter(pk="demo").update(overs=1)
        self.bowl_over(12)
        self.bowl((1, 0, "", ""))
        card = scoreboard(self.match_now())["innings"][1]
        self.assertEqual(card["target"], 13)
        self.assertEqual(card["required"], {"runs": 12, "balls": 5, "rate": 14.4})

    def test_min_gap_stops_a_second_producer_doubling_the_rate(self):
        self.assertTrue(bowl_next_ball(min_gap=2))
        self.assertEqual(bowl_next_ball(min_gap=2), [])


class WebSocketTests(RealtimeTestCase):
    def step(self):
        events = bowl_next_ball()
        async_to_sync(broadcast.publish)("demo", events)

    async def astep(self):
        events = await sync_to_async(bowl_next_ball)()
        await broadcast.publish("demo", events)

    async def open(self, query="matchId=demo", **kwargs):
        ws = WebsocketCommunicator(application, f"/ws?{query}", **kwargs)
        connected, _ = await ws.connect()
        self.assertTrue(connected)
        return ws

    async def balls(self, ws, count):
        found = []
        while len(found) < count:
            message = await ws.receive_json_from(timeout=3)
            if message["type"] == "ball":
                found.append(message)
        return found

    async def assert_no_more_balls(self, ws):
        while not await ws.receive_nothing(timeout=0.3):
            self.assertNotEqual((await ws.receive_json_from())["type"], "ball")

    async def test_live_broadcast_message_shape(self):
        ws = await self.open()
        await asyncio.sleep(0.1)
        await self.astep()
        (message,) = await self.balls(ws, 1)
        self.assertEqual(set(message), {"type", "seq", "ball"})
        self.assertEqual((message["seq"], message["ball"]["seq"]), (1, 1))
        await ws.disconnect()

    async def test_reconnect_replays_missed_then_continues_live(self):
        for _ in range(30):
            await sync_to_async(bowl_next_ball)()
        ws = await self.open("matchId=demo&since=25")
        self.assertEqual([m["seq"] for m in await self.balls(ws, 5)], [26, 27, 28, 29, 30])
        await self.astep()
        self.assertEqual([m["seq"] for m in await self.balls(ws, 1)], [31])
        await self.assert_no_more_balls(ws)
        await ws.disconnect()

    async def test_balls_committed_during_replay_are_not_lost_or_duplicated(self):
        for _ in range(40):
            await sync_to_async(bowl_next_ball)()

        async def keep_bowling():
            for _ in range(15):
                await self.astep()

        ws, _ = await asyncio.gather(self.open("matchId=demo&since=0"), keep_bowling())
        self.assertEqual([m["seq"] for m in await self.balls(ws, 55)], list(range(1, 56)))
        await self.assert_no_more_balls(ws)
        await ws.disconnect()

    async def test_out_of_order_and_repeated_broadcasts_are_repaired(self):
        ws = await self.open("matchId=demo&since=0")
        first = await sync_to_async(bowl_next_ball)()
        second = await sync_to_async(bowl_next_ball)()
        await broadcast.publish("demo", second)  # later ball arrives first
        await broadcast.publish("demo", first)
        await broadcast.publish("demo", second)
        self.assertEqual([m["seq"] for m in await self.balls(ws, 2)], [1, 2])
        await self.assert_no_more_balls(ws)
        await ws.disconnect()

    async def test_fifty_simultaneous_clients_all_receive(self):
        sockets = await asyncio.gather(*[self.open() for _ in range(50)])
        await asyncio.sleep(0.2)
        await self.astep()
        results = await asyncio.gather(*[self.balls(ws, 1) for ws in sockets])
        self.assertEqual({r[0]["seq"] for r in results}, {1})
        for ws in sockets:
            await ws.disconnect()

    async def test_bad_match_token_origin_and_since(self):
        for query, code, kwargs in [("matchId=nope", 4404, {}), ("matchId=demo&since=x", 4400, {}),
                                    ("matchId=demo", 4401, {"subprotocols": ["bearer", "junk"]})]:
            ws = WebsocketCommunicator(application, f"/ws?{query}", **kwargs)
            await ws.connect()
            self.assertEqual((await ws.receive_output())["code"], code)
        ws = WebsocketCommunicator(application, "/ws?matchId=demo",
                                   headers=[(b"origin", b"https://evil.example")])
        connected, _ = await ws.connect()
        self.assertFalse(connected)

    async def test_chat_reaches_signed_in_sockets_only(self):
        user = await sync_to_async(self.make_user)()
        token = str(AccessToken.for_user(user))
        member = await self.open(subprotocols=["bearer", token])
        guest = await self.open()
        await sync_to_async(self.login_as)(user)
        res = await sync_to_async(self.client.post)("/api/matches/demo/chat", {"text": "Great shot!"},
                                                    format="json")
        self.assertEqual(res.status_code, 201)
        message = await member.receive_json_from(timeout=3)
        self.assertEqual((message["type"], message["message"]["text"]), ("chat", "Great shot!"))
        self.assertTrue(await guest.receive_nothing(timeout=0.3))
        await member.disconnect()
        await guest.disconnect()
