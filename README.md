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
 React (Vite, PWA) ──REST──▶ ┌──────────── ASGI instance (Uvicorn) ────────────┐
        ▲                    │ Django REST API │ Channels consumer │ Simulator │
        └──────WebSocket─────┤                 └───────┬───────────┴─────┬─────┘
                             └──────┬──────────────────│────────────────│─────┘
                                    ▼                  ▼                ▼
                                 MySQL 8   ◀──  Redis (Pub/Sub, leader lock, cache,
                                    ▲                  rate limits, Celery broker)
                                    │                  │
                                    └──── Celery worker ┘ ──▶ Groq API
```

## Stack

React 19, Vite, Tailwind CSS 4, React Router, Axios, native WebSocket, Lucide, Recharts ·
Python 3.12+, Django 5.2, DRF, Channels, SimpleJWT, Celery · MySQL 8 · Redis 7 · Groq SDK.

## Folder structure

```
backend/   config/ accounts/ matches/ predictions/ chat/ ai_engine/ notifications/
frontend/  src/{pages,tabs,components,lib}  public/
scripts/   smoke_test.py  load_test.py
docs/      architecture, API, WebSocket flow, database schema, walkthrough
```

## Run locally

Prerequisites: Python 3.12+, Node 20+, MySQL 8, Redis 6+.
(Ubuntu build packages: `sudo apt install build-essential pkg-config libmysqlclient-dev`.)

### 1. MySQL
```sql
CREATE DATABASE krikbuzz CHARACTER SET utf8mb4;
CREATE USER 'krik'@'127.0.0.1' IDENTIFIED BY 'choose-a-password';
GRANT ALL ON krikbuzz.* TO 'krik'@'127.0.0.1';
GRANT ALL ON test_krikbuzz.* TO 'krik'@'127.0.0.1';
```

### 2. Redis
`redis-server` (or `docker run -p 6379:6379 redis:7-alpine`). Tests use database 15 and flush it.

### 3. Backend
```bash
cd backend
python -m venv venv && source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env                                 # set SECRET_KEY, DB_PASSWORD, ADMIN_*
python manage.py migrate
python manage.py create_admin
uvicorn config.asgi:application --reload --port 8000
```
In a second terminal: `celery -A config worker -l info` (on Windows add `--pool=solo`).

**Simulator:** starts with Uvicorn. To run it separately set `AUTOSTART_SIMULATOR=false` and run
`python manage.py run_simulator`. A Redis lock ensures only one process bowls.
Use Uvicorn, not `manage.py runserver`: the latter serves neither WebSockets nor the simulator.

### 4. Frontend
```bash
cd frontend && npm install && npm run dev            # http://localhost:5173
```
The service worker and offline mode work in the production build: `npm run build && npm run preview`.

### Groq
Create a key at console.groq.com and set `GROQ_API_KEY` in `backend/.env`. Without a key everything
works with deterministic text, labelled **Auto** in the UI.

> **Quota.** Groq's published base limits (December 2026) are about 10 requests/minute and 100/day
> per model. The match produces about 24 balls/minute, so live AI commentary for *every* ball needs
> a higher limit. Krikbuzz budgets calls (`GROQ_RPM`, `GROQ_RPD`), favours wickets and boundaries,
> skips AI when nobody is watching, and falls back for the rest. Model IDs are environment
> variables; check Groq's current model list, as models are retired often.

### Docker (optional, not verified by the author's test run)
`SECRET_KEY=... DB_PASSWORD=... docker compose up --build`, then start the frontend.

## Testing
```bash
cd backend && python manage.py test                  # needs MySQL and Redis
python ../scripts/smoke_test.py http://127.0.0.1:8000 admin@example.com 'password'
python ../scripts/load_test.py --clients 50 --seconds 60
```

## Deployment

**MySQL**: create a managed MySQL 8 database (Aiven, Railway, etc.) and note host, port, user,
password, name. TLS: `DB_SSL_REQUIRED=true` or `DB_SSL_CA=/path/ca.pem`.

**Backend on Render**: push this folder to Git, then New → Blueprint (`render.yaml`). It creates a
Docker web service (API + simulator + Celery worker) and a Redis instance. Enter the `sync: false`
variables when asked. `start.sh` migrates, creates the admin and seeds the match. If you use a
custom domain, add it to `ALLOWED_HOSTS`. Free instances sleep when idle, which pauses the match;
use an always-on plan for judging.

**Frontend on Vercel**: import the repo, set root directory `frontend`, then set
`VITE_API_URL=https://<api-host>` and `VITE_WS_URL=wss://<api-host>/ws`. Put the Vercel URL in the
backend's `CORS_ALLOWED_ORIGINS` (also used to check WebSocket origins) and `FRONTEND_URL`.

**Other hosts**: `Procfile` defines `web` and `worker` processes. Any ASGI host with lifespan and
WebSocket support works.

**After deploying**: run `scripts/smoke_test.py https://<api-host>` and open the site on a phone.

## Known limitations
- Live AI text is bounded by the Groq quota above.
- Wicket notifications need the app open in a tab or installed window; there is no server Web Push.
- Voice input depends on browser speech recognition (Chrome, Edge, some Safari).
- Balls are never pruned (about 35,000 a day at the default speed). Add archiving for long runs;
  `GET /balls?since=0` is deliberately complete and therefore grows.
- "Ask the Match" covers the current match and a fixed set of question types; others are refused.
- Moderation word lists are small and English/Hinglish only; AI moderation widens coverage.
- Stopping the simulator lasts until a restart or leader failover, which resumes it.
- JWTs are kept in `localStorage`; a hardened version would use HttpOnly cookies.

See [docs/](docs/) for details.
