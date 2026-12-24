# Krikbuzz Live

A mobile-first, real-time cricket match centre: an always-running simulated T20 match, ball-by-ball
updates over WebSocket with replay, over predictions and a leaderboard, moderated fan chat, and an
"Ask the Match" assistant that answers only from stored match data.

## Features

| Area | What works |
|---|---|
| Auth (M1) | Signup, login, JWT access + refresh, logout blacklist, password reset, fan/admin roles |
| Match engine (M2) | Demo match `demo`, one ball every 2.5 s, extras, wickets, free hits, innings and match looping |
| Realtime (M3) | `/ws?matchId=&since=` with ordered, gap-free, duplicate-free replay and live delivery |
| Predictions (M4) | Server-locked next-over predictions, 10/3/0 scoring, leaderboard |
| Chat (M5) | Persisted, broadcast, 5 per 10 s, rules + Groq moderation, HTTP 422 |
| AI (M6) | Async commentary per ball with fallback; database-grounded Q&A |
| Good to have | Redis Pub/Sub channel layer (multi-instance), innings summaries |
| Bonus | Wicket browser notifications, PWA with stale-marked offline scorecard, voice questions |
| Admin | Statistics, users, active fans, simulator start/stop/step, moderation log, health |

## Architecture

```
 React (Vite, PWA) â”€â”€RESTâ”€â”€â–¶ â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€ ASGI instance (Uvicorn) â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
        â–²                    â”‚ Django REST API â”‚ Channels consumer â”‚ Simulator â”‚
        â””â”€â”€â”€â”€â”€â”€WebSocketâ”€â”€â”€â”€â”€â”¤                 â””â”€â”€â”€â”€â”€â”€â”€â”¬â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”´â”€â”€â”€â”€â”€â”¬â”€â”€â”€â”€â”€â”˜
                             â””â”€â”€â”€â”€â”€â”€â”¬â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”‚â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”‚â”€â”€â”€â”€â”€â”˜
                                    â–¼                  â–¼                â–¼
                                 MySQL 8   â—€â”€â”€  Redis (Pub/Sub, leader lock, cache,
                                    â–²                  rate limits, Celery broker)
                                    â”‚                  â”‚
                                    â””â”€â”€â”€â”€ Celery worker â”˜ â”€â”€â–¶ Groq API
```

