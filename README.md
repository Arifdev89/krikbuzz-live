# KrikBuzz Live

A mobile-first, real-time cricket match centre featuring a simulated T20 match, ball-by-ball WebSocket updates with replay, over predictions, a leaderboard, moderated fan chat, and an AI assistant grounded in stored match data.

## Features

| Area | What works |
|---|---|
| Auth (M1) | Signup, login, JWT access + refresh, logout blacklist, password reset, fan/admin roles |
| Match engine (M2) | Demo match `demo`, configurable ball interval, extras, wickets, free hits, innings and match looping |
| Realtime (M3) | `/ws?matchId=&since=` with ordered replay and live delivery |
| Predictions (M4) | Server-locked next-over predictions, 10/3/0 scoring, leaderboard |
| Chat (M5) | Persisted and broadcast messages, rate limiting, rules and Groq moderation |
| AI (M6) | Asynchronous commentary with fallback; database-grounded match Q&A |
| Good to have | Redis Pub/Sub channel layer, innings summaries |
| Bonus | Wicket browser notifications, PWA with stale-marked offline scorecard, voice questions |
| Admin | Statistics, users, active fans, simulator controls, moderation log, health |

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

See [ARCHITECTURE.md](ARCHITECTURE.md) for the detailed design, data model, consistency strategy and engineering trade-offs.

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React, Vite, JavaScript |
| Backend | Python, Django, Django REST Framework |
| Real-time | Django Channels, WebSockets |
| Database | MySQL |
| Cache and messaging | Redis |
| Background jobs | Celery |
| AI | Groq API |
| ASGI server | Uvicorn |
| Deployment | Docker, Render |

## Local Development Setup

### Prerequisites

- Python compatible with the backend dependencies
- Node.js and npm
- MySQL
- Redis

### 1. Clone the repository

```bash
git clone https://github.com/Arifdev89/krikbuzz-live.git
cd krikbuzz-live
```

### 2. Configure backend environment

```bash
cd backend
```

Create a local environment file from the example:

```bash
cp .env.example .env
```

On Windows PowerShell, use:

```powershell
Copy-Item .env.example .env
```

Configure the database, Redis, Django secret, allowed hosts and optional Groq API key in `backend/.env`.

### 3. Install backend dependencies

```bash
python -m venv .venv
```

Activate the virtual environment.

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install packages:

```bash
pip install -r requirements.txt
```

### 4. Prepare the database

Create a MySQL database matching `DB_NAME` in your environment file.

Run migrations:

```bash
python manage.py migrate
```

### 5. Install frontend dependencies

Open another terminal at the repository root:

```bash
cd frontend
npm install
```

Create the frontend environment file:

```powershell
Copy-Item .env.example .env
```

Configure `VITE_API_URL` and `VITE_WS_URL` if using a separate backend.

### 6. Run the application

Start the frontend development server:

```bash
npm run dev
```

Start the Django ASGI server from the backend directory:

```bash
python manage.py runserver
```

Redis must be running for real-time messaging and background infrastructure. Run the Celery worker and simulator according to the backend configuration.

## Environment Configuration

Backend configuration is documented in `backend/.env.example`.

Important settings include:

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Django secret key |
| `DEBUG` | Development/debug mode |
| `ALLOWED_HOSTS` | Allowed hostnames |
| `DB_NAME` | MySQL database name |
| `DB_USER` / `DB_PASSWORD` | MySQL credentials |
| `DB_HOST` / `DB_PORT` | MySQL connection |
| `REDIS_URL` | Redis connection |
| `GROQ_API_KEY` | Optional Groq API access |
| `ADMIN_EMAIL` / `ADMIN_PASSWORD` | Initial admin provisioning |
| `AUTOSTART_SIMULATOR` | Simulator startup configuration |
| `BALL_INTERVAL_SECONDS` | Simulator delivery interval |

Frontend configuration is documented in `frontend/.env.example`.

Never commit real `.env` files, passwords, tokens or API keys.

## API Reference

REST endpoints are served under `/api/`.

| Feature | Endpoint |
|---|---|
| Health | `/api/health` |
| Match list | `/api/matches` |
| Match balls | `/api/matches/{match_id}/balls` |
| Scoreboard | `/api/matches/{match_id}/scoreboard` |
| Simulator | `/api/matches/{match_id}/simulator` |
| Authentication | `/api/auth/signup`, `/api/auth/login` |
| Token refresh | `/api/auth/refresh` |
| Logout | `/api/auth/logout` |
| Current user | `/api/auth/me` |
| Password reset | `/api/auth/forgot-password`, `/api/auth/reset-password` |
| Predictions | `/api/matches/{match_id}/predictions` |
| Leaderboard | `/api/matches/{match_id}/leaderboard` |
| Chat | `/api/matches/{match_id}/chat` |
| Ask the Match | `/api/matches/{match_id}/ask` |
| Match summaries | `/api/matches/{match_id}/summaries` |
| Notifications | `/api/matches/{match_id}/notifications` |
| Admin overview | `/api/admin/overview` |

### WebSocket

```text
/ws?matchId=demo&since=<sequence>
```

The `since` parameter allows clients to resume from their last received sequence.

## Testing and Build Verification

Backend tests:

```powershell
cd backend
python manage.py test
```

Verified locally:
- 52 backend tests passed.
- Django system checks reported no issues.

Frontend production build:

```powershell
cd frontend
npm run build
```

Verified locally:
- Vite production build completed successfully.
- 2,909 modules transformed.

These are local verification results, not a claim that every production integration has passed.

## Deployment

Production deployment uses Docker on Render.

- The frontend is built into static assets.
- Django ASGI serves the application and WebSocket connections.
- MySQL stores persistent application data.
- Redis supports real-time messaging and background infrastructure.
- Celery processes background tasks.
- Groq provides AI inference.

Production secrets and connection settings must be configured through the Render environment settings.

### Live Application

https://krikbuzz-api-7xjm.onrender.com

Health endpoint:

https://krikbuzz-api-7xjm.onrender.com/api/health

Availability of the live service depends on its hosting plan and configured external services.

## Demo Accounts

No public test credentials are published in this repository.

An administrator can be provisioned using the configured `ADMIN_EMAIL` and `ADMIN_PASSWORD` environment variables. Do not expose production credentials in this README.

## AI Usage Log

AI-assisted development was used for:

- Architecture planning and technical documentation.
- Debugging and troubleshooting backend and frontend integration.
- Reviewing WebSocket reconnection and event replay behaviour.
- Improving database transaction and consistency handling.
- Preparing deployment configuration and verification steps.

Groq integration in the application supports:

- Asynchronous ball-by-ball commentary.
- Chat moderation.
- Match questions grounded in stored match information.
- Fallback behaviour when AI generation is unavailable.

AI-generated content does not replace the database as the source of truth for match scores.

## Repository

GitHub: https://github.com/Arifdev89/krikbuzz-live

For detailed technical design, see [ARCHITECTURE.md](ARCHITECTURE.md).