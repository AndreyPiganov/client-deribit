FROM node:22-bookworm-slim AS frontend-build

WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends nginx \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --system --create-home tracker

WORKDIR /srv/backend
COPY backend/requirements.txt ./
RUN python -m pip install --no-cache-dir --disable-pip-version-check -r requirements.txt

COPY backend/alembic.ini ./
COPY backend/deribit_tracker/ ./deribit_tracker/
COPY backend/migrations/ ./migrations/
COPY --from=frontend-build /frontend/dist/ /srv/frontend/
COPY infra/nginx/nginx.conf /etc/nginx/tracker.conf
COPY infra/start.sh /usr/local/bin/start-deribit

USER tracker
EXPOSE 8080
CMD ["bash", "/usr/local/bin/start-deribit"]
