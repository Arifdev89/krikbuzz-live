# Stage 1: Build the React frontend
FROM node:22-bookworm-slim AS frontend-build

WORKDIR /frontend

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

COPY frontend/ ./
RUN npm run build


# Stage 2: Build the Django application
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential pkg-config default-libmysqlclient-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ ./

# Include the compiled React application
COPY --from=frontend-build /frontend/dist ./frontend_dist

RUN SECRET_KEY=build-only python manage.py collectstatic --noinput

RUN useradd --create-home krik
RUN chown -R krik:krik /app

USER krik

CMD ["bash", "start.sh"]
