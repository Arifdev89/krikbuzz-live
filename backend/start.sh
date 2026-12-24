#!/usr/bin/env bash
# Production start: migrate, seed, run the Celery worker and the ASGI server.
set -euo pipefail
cd "$(dirname "$0")"
python manage.py migrate --noinput
python manage.py create_admin --if-configured
python manage.py seed_demo
if [ "${RUN_WORKER:-true}" = "true" ]; then
  # One small web instance can host the worker too; set RUN_WORKER=false if it runs separately.
  celery -A config worker --loglevel=warning --concurrency="${CELERY_CONCURRENCY:-2}" &
fi
exec uvicorn config.asgi:application --host 0.0.0.0 --port "${PORT:-8000}" \
  --lifespan on --proxy-headers --forwarded-allow-ips='*'
