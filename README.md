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


## Architecture

```mermaid
flowchart TB
    U["Users — Desktop / Mobile"]
    PWA["React + Vite PWA"]

    subgraph BACKEND["Django ASGI — Uvicorn"]
        API["REST API"]
        WS["WebSocket — Django Channels"]
        SIM["Live Cricket Simulator"]
        AUTH["Authentication"]
        AI["AI Services"]
    end

    DB[("MySQL 8 — Persistent Database")]
    REDIS[("Redis — Pub/Sub, Cache, Locks")]
    CELERY["Celery Worker"]
    GROQ["Groq AI API"]

    U --> PWA
    PWA -->|"HTTPS"| API
    PWA <-->|"WebSocket"| WS

    API --> AUTH
    API <--> DB
    SIM -->|"Save match data"| DB
    SIM -->|"Publish live events"| REDIS
    WS <-->|"Live events"| REDIS

    API -->|"Background jobs"| REDIS
    REDIS --> CELERY
    CELERY --> AI
    AI <--> GROQ
    AI --> DB
```

