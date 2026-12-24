# Test results (22 December 2026)

Run from a fresh unzip with a new virtualenv, empty database and `npm ci`.
Environment: Ubuntu 24.04, 2 vCPU, Python 3.13, Node 22, MySQL 8.0.46, Redis 7.0.15.
Server, clients and database were all on one machine, so real network latency is not included.

| Check | Result |
|---|---|
| `python manage.py test` | 52 of 52 passed |
| Frontend production build | succeeded |
| `scripts/smoke_test.py` (development settings) | all checks passed |
| `scripts/smoke_test.py` against `start.sh` with `DEBUG=false` | all checks passed |
| Load test, 50 clients, 1 instance, 60 s | 1126 deliveries, 0 missing, 0 reordered; median 45 ms, p95 61, p99 699, max 701 |
| Load test, 50 clients, 2 instances, 40 s | 800 deliveries, 0 missing, 0 reordered; median 39 ms, p95 49, p99 52, max 52 |
| Headless Chromium walkthrough | signup, live updates, all tabs, chat moderation, offline reload, reconnect, admin, fan blocked from admin: passed |

**Not tested:** a real Groq API key (AI paths are tested with mocked replies; live runs used
fallback text), deployment to Render or Vercel, a managed MySQL with TLS, Docker and
docker-compose builds, real email delivery, voice input with a microphone, browser notification
pop-ups with permission granted, and real phones.
