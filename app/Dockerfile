
# ---- Stage 1: Build dependencies ----
FROM python:3.12-alpine AS builder

WORKDIR /build

COPY requirements.txt .

# Upgrade pip to the latest patched version and install dependencies
RUN pip install --no-cache-dir --upgrade pip \
    && pip install \
    --no-cache-dir \
    --default-timeout=120 \
    --retries=10 \
    --prefix=/install \
    -r requirements.txt


# ---- Stage 2: Production runtime ----
FROM python:3.12-alpine

# Update Alpine OS packages and remove pip (not needed at runtime)
RUN apk upgrade --no-cache \
    && python -m pip uninstall -y pip

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Copy Python dependencies
COPY --from=builder /install /usr/local

# Copy application source code
COPY app.py .

# Create a non-root user
RUN adduser -D -u 1001 appuser

USER 1001

EXPOSE 8000

CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "--access-logfile", "-", "app:app"]
