# Architecture

## Applications
| App | Responsibility |
|---|---|
| accounts | Custom user, JWT, roles, password reset |
| matches | Models, engine, simulator, WebSocket consumer, scorecard, admin endpoints |
| predictions | Locking, scoring, leaderboard |
| chat | Rate limit, moderation, persistence, broadcast |
| ai_engine | Groq client and budget, commentary, summaries, grounded Q&A, guardrails |
| notifications | Wicket records |

## One delivery, end to end
1. The simulator leader calls `bowl_next_ball`.
2. In one MySQL transaction: lock the match row, create the ball (next `seq`), update the innings,
   create the pending commentary row, score predictions if an over ended.
3. After commit: publish the ball to the Redis channel layer.
4. Only then queue the Celery commentary job, so AI never delays delivery.
5. When AI text is accepted, a `commentary` event updates the line in place.

## Consistency
- A single writer path, serialised by `SELECT ... FOR UPDATE` on the match row.
- `unique(match, seq)`, `unique(user, match, cycle, innings, over)`, one-to-one score and commentary rows.
- `READ COMMITTED` isolation, so reads after taking a lock are current.

## Looping
`seq` never resets. `cycle` increases each time the demo match restarts, keeping innings and
predictions from different replays apart. The scorecard shows the current cycle.
