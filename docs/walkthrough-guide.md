# Walkthrough guide

## 1. How a reconnecting fan gets missed balls
The browser remembers the last `seq` it applied. On reconnect it opens `/ws?...&since=25`. The
consumer subscribes first, sends 26–30 from MySQL, then live balls, skipping anything already sent
and filling any gap from MySQL. Code: `matches/consumers.py`, `frontend/src/lib/useMatchFeed.js`.

## 2. How the simulator generates deliveries
An asyncio task started by the ASGI lifespan ticks every 2.5 s. It must hold a Redis lock
(`SET NX PX`, renewed each tick), so only one instance bowls. It picks a weighted random outcome
and `matches/engine.py` applies cricket rules inside one transaction. A `min_gap` check means even
two confused leaders cannot double the rate. Errors are logged and the loop continues.

## 3. How WebSocket broadcasts work
After commit, the ball is serialised and `group_send`-ed to `match.demo`. The Redis Pub/Sub layer
delivers it to every instance, and each consumer forwards it to its socket.

## 4. How predictions are locked and scored
Placing a prediction and bowling a ball lock the same match row, so they cannot interleave. Once
any delivery of over N exists (even a wide), N is closed. When the over or innings ends, the same
transaction writes one `prediction_scores` row each: exact 10, adjacent 3, else 0. The one-to-one
key makes double scoring impossible. During the last over of a match, over 1 of the replay opens.

## 5. How AI avoids inventing statistics
The question is classified by rules; unrecognised, off-topic or unknown-player questions are
refused without calling the model. Python computes the answer from MySQL. The model may only reword
that sentence, and the rewording is discarded unless its numbers and squad names match exactly.
Commentary receives only the delivery's fields and is checked for wrong outcomes, extra numbers and
other players. These checks reduce risk; they cannot judge every descriptive phrase.

## 6. When Groq is unavailable
No key, timeout, error or spent budget all return `None`. Commentary keeps its deterministic line,
Ask returns the database sentence, summaries use database text, and moderation applies the local
rules plus stricter caps and symbol checks. Failures are logged by type only.

## 7. How Redis enables multiple instances
Channel messages travel through Redis Pub/Sub, so a ball produced on instance A reaches sockets on
B. Redis also holds the simulator lock, rate limits, scorecard cache and Celery queue. Run
`uvicorn` on two ports against the same MySQL and Redis, then:
`python scripts/load_test.py --url ws://127.0.0.1:8000/ws --url ws://127.0.0.1:8001/ws`.

## 8. What could fail first at 100,000 concurrent fans
1. **ASGI memory and CPU.** Each ball fans out 100,000 sends about every 2.5 s. You need many
   instances behind a load balancer and should measure sockets per instance first.
2. **Reconnect storms.** A deploy sends every client to MySQL for replay at once. Add jittered
   backoff, serve recent balls from Redis, and drain instances gradually.
3. **Scoreboard refetches.** Clients fetch the scorecard after each ball. The Redis cache saves
   database work but not request volume; push the scorecard or put it on a CDN.
4. **Per-connection database calls** (presence, match lookup) and MySQL connection limits: pool
   connections and add read replicas.
5. **Redis Pub/Sub and hot keys**: shard by match; chat fan-out needs sampling or batching.
None of this has been tested beyond 50 clients.
