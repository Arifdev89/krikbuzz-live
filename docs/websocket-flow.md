# WebSocket flow

`GET /ws?matchId=<id>&since=<seq>` (`wss://` in production).

- Scores are public. To receive chat, open with subprotocols `["bearer", "<access token>"]`;
  the token stays out of URL logs.
- Without `since`, only new balls are sent. With `since=N`, all balls with seq > N come first.

## Events
| type | Payload |
|---|---|
| ball | `{"type":"ball","seq":N,"ball":{...}}` |
| commentary | `{"type":"commentary","seq":N,"commentary":"..."}` |
| chat | `{"type":"chat","message":{id,user_id,username,text,created_at}}` |
| leaderboard | `{"type":"leaderboard"}` (refetch) |
| summary | `{"type":"summary","innings":1,"cycle":1}` |
| pong | reply to `{"type":"ping"}` |

Close codes: 4400 bad `since`, 4401 bad token, 4403 origin not allowed, 4404 unknown match.

## Replay without loss or duplicates
1. Join the match group (subscribe) **before** reading the database.
2. Send `seq > since` from MySQL in order, remembering `last_seq`.
3. Broadcasts that arrived meanwhile are queued and handled afterwards.
4. For each: if `seq <= last_seq`, drop it. If `seq > last_seq + 1`, first load the gap from MySQL.

A ball committed before step 2's query is in the replay; one committed after is in the queue
(we had already subscribed). A lost or reordered Redis message is repaired at the next ball.
