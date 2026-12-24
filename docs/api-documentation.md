# API

Base path `/api`. JSON in and out. Protected routes need `Authorization: Bearer <token>`.

| Method and path | Auth | Success | Errors |
|---|---|---|---|
| GET /health | none | 200 `{"status":"ok"}` | |
| POST /auth/signup `{email,password,name}` | none | 201 `{token,refresh,user}` | 400, 429 |
| POST /auth/login `{email,password}` | none | 200 `{token,refresh,user}` | 401, 429 |
| POST /auth/refresh `{refresh}` | none | 200 `{access,refresh}` | 401 |
| POST /auth/logout `{refresh}` | user | 204 | 400, 403 |
| GET /auth/me | user | 200 user | 401 |
| POST /auth/forgot-password `{email}` | none | 200 (same whether or not the account exists) | |
| POST /auth/reset-password `{uid,token,password}` | none | 200 | 400 |
| GET /matches | none | 200 array | |
| GET /matches/:id/balls?since=N | none | 200 `{balls:[...]}`, seq > N ascending | 400, 404 |
| GET /matches/:id/scoreboard | none | 200 derived scorecard | 404 |
| GET /matches/:id/predictions | user | 200 `{cycle,open,predictions}` | |
| POST /matches/:id/predictions `{innings,over,bucket}` | user | 201 | 400, 409 duplicate or late |
| GET /matches/:id/leaderboard | none | 200 `{leaderboard:[{rank,username,total_points,correct_predictions,prediction_count}]}` | |
| GET /matches/:id/chat?before=id | user | 200 `{messages}` (latest 50) | |
| POST /matches/:id/chat `{text}` | user | 201 message | 400, 422 moderation, 429 with Retry-After |
| POST /matches/:id/ask `{question}` | user | 200 `{answer,source}` | 400, 429 |
| GET /matches/:id/summaries | none | 200 `{summaries}` | |
| GET /matches/:id/notifications | none | 200 `{notifications}` | |
| POST /matches/:id/simulate `{balls:1..36}` | admin | 201 `{balls}` | 401, 403 |
| POST /matches/:id/simulator `{action:start\|stop}` | admin | 200 `{running}` | 401, 403 |
| GET /admin/overview | admin | 200 stats, users, moderation, health | 401, 403 |

`bucket` is `0-5`, `6-10` or `11+`. `over` is 1-based. Predictions are accepted for the next over
that has not started (`PREDICTION_MAX_OVERS_AHEAD` widens this).

A ball has: `id, match_id, innings, over_number, ball_number, seq, batsman, non_striker, bowler,
runs_batsman, extras, extra_type, total_runs, is_wicket, wicket_type, dismissed,
is_legal_delivery, commentary, commentary_source, cycle, score_after, created_at`.
`ball_number` is the legal ball within the over; a wide or no-ball shares it with the re-bowled ball.
