# ---- Stage 1: build Python wheels ----
FROM python:3.12-alpine AS builder

WORKDIR /build

COPY requirements.txt .
RUN pip wheel --no-cache-dir --wheel-dir /wheels -r requirements.txt


# ---- Stage 2: production runtime ----
FROM python:3.12-alpine

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    DJANGO_SETTINGS_MODULE=config.settings

# Patch the base image, add the IANA timezone database (Django TIME_ZONE), and
# create the unprivileged runtime user plus /data.
RUN apk upgrade --no-cache \
    && apk add --no-cache tzdata \
    && addgroup -g 1001 -S appuser \
    && adduser -D -u 1001 -G appuser -h /home/appuser -s /sbin/nologin appuser \
    && mkdir -p /data \
    && chown -R 1001:1001 /data

WORKDIR /app

COPY --from=builder /wheels /wheels
COPY requirements.txt .
RUN pip install --no-cache-dir --no-index --find-links=/wheels -r requirements.txt \
    && rm -rf /wheels

COPY . .

# Collect static assets at build time so the runtime filesystem can be read-only.
RUN python manage.py collectstatic --noinput

USER 1001

EXPOSE 8000

# Run migrations against the mounted PVC, then start Gunicorn.
CMD ["sh", "-c", "python manage.py migrate --noinput && exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 2 --access-logfile -"]
