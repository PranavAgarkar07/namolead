FROM python:3.12-slim AS builder
WORKDIR /app
RUN pip install --no-cache-dir uv
COPY requirements.txt .
RUN uv pip install --system --no-cache -r requirements.txt

FROM python:3.12-slim AS runner
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DEBUG=False
WORKDIR /app
COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin
COPY . .
RUN python manage.py collectstatic --noinput
RUN useradd -r -m -u 1001 appuser \
    && mkdir -p /app/media \
    && chown -R appuser:appuser /app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=15s --retries=3 CMD python -c "import os, urllib.request; urllib.request.urlopen('http://localhost:' + os.environ.get('PORT', '8000') + '/health/', timeout=3)" || exit 1
# The master process stays root so it can fix ownership of a mounted media
# volume (Render mounts disks as root); Gunicorn workers run as appuser.
# PORT defaults to 8000 for Docker Compose/EC2; Render injects its own PORT.
CMD ["sh", "-c", "chown -R appuser:appuser /app/media && exec gunicorn namolead.wsgi --bind 0.0.0.0:${PORT:-8000} --workers ${WEB_CONCURRENCY:-2} --user appuser --group appuser"]
