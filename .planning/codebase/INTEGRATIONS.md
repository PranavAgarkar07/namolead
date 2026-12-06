# External Integrations

**Analysis Date:** 2026-12-06

## APIs & External Services

**Email / SMTP:**
- Django email backend configured through `EMAIL_*` environment variables (`namolead/settings.py:110-116`).
  - Default: `django.core.mail.backends.console.EmailBackend` — messages print to stdout.
  - `.env.example:9-16` documents an SMTP relay at `smtp-relay.brevo.com:587` (`EMAIL_HOST`) with `EMAIL_HOST_USER` / `EMAIL_HOST_PASSWORD`.
  - No active code path sends email today; the historical unlock/magic-link flow was removed (`tracking/migrations/0003_delete_unlock.py`).
  - SDK/Client: Django `django.core.mail` only, no provider SDK.
  - Auth: optional `EMAIL_HOST_USER` / `EMAIL_HOST_PASSWORD`.

**Content embeds (Wagtail oEmbed):**
- `wagtail.embeds` is installed (`namolead/settings.py:25`) and `OpportunityPage.body` enables the `embed` rich-text feature (`opportunities/models.py:58-74`).
- Editors can embed supported providers (YouTube, Vimeo, etc.) through Wagtail's oEmbed provider registry.
- No provider API keys are configured.

**Browser-side CDNs:**
- Google Fonts — `fonts.googleapis.com` / `fonts.gstatic.com`, families Inter and Newsreader (`templates/base.html:11-13`).
- Font Awesome 6.5.1 — `cdnjs.cloudflare.com`, loaded with an integrity hash (`templates/base.html:14`).
- Chart.js — `cdn.jsdelivr.net/npm/chart.js`, used only on the staff analytics dashboard (`tracking/templates/tracking/dashboard.html:277`); loaded without an integrity hash.

**Social / outbound links (no API integration):**
- Instagram (`https://instagram.com/namoleads`), WhatsApp channel/invite, LinkedIn profile, and `mailto:namolead@gmail.com` across `templates/base.html`, `templates/components/nav.html`, `templates/pages/about.html`, `templates/pages/events.html`, and `templates/pages/team.html`.
- Opportunity `apply_url` values point to external destinations reached through the tracked redirect `/go/<slug>/` (`opportunities/views.py:46-63`).
- No OAuth, social posting API, or messaging API usage.

**Not present:**
- No payment processor, SMS gateway, push notification service, analytics SaaS, feature-flag service, or third-party error tracker.

## Data Storage

**Databases:**
- PostgreSQL 16 (`postgres:16-alpine`) in Docker Compose (`docker-compose.yml:18-37`).
  - Connection: `DATABASE_URL` (for example `postgres://...`); Compose also injects `POSTGRES_PASSWORD`, `POSTGRES_DB=namolead`, and `POSTGRES_USER=namolead`.
  - Client: Django ORM via `psycopg[binary]~=3.2`.
- SQLite for local development — default `sqlite:///<BASE_DIR>/db.sqlite3` (`namolead/settings.py:70-72`). `db.sqlite3` is gitignored and documented as a dev sandbox only (`README.md:30-31`).
- Models: Wagtail pages and snippets in `opportunities/models.py`; telemetry in `tracking/models.py` (`ClickEvent`, `PageView`).

**File Storage:**
- Local filesystem only. `django.core.files.storage.FileSystemStorage` is the default backend (`namolead/settings.py:89-91`); media lives under `media/` and in the named Docker volume `media` (`docker-compose.yml:13-14,41`).
- S3 is host-level backup infrastructure, not application storage: a nightly host cron runs `pg_dump` plus a media tar to bucket `namolead-backups` via the AWS CLI (`README.md:47-50`). No `boto3` or `django-storages` dependency exists in `requirements.txt`.

**Caching:**
- None configured. No Redis, Memcached, or CDN cache layer.

**Search:**
- Wagtail's default database search backend; no Elasticsearch/OpenSearch settings in `namolead/settings.py`.
- The public search endpoint uses ORM `icontains` filters rather than the Wagtail search index (`opportunities/views.py:15-42`).

## Authentication & Identity

**Auth Provider:**
- Django authentication and sessions only (`django.contrib.auth`, `django.contrib.sessions` in `namolead/settings.py:14-36`).
- Editor/admin login: Wagtail admin at `/admin/` (`namolead/urls.py:14`); Django admin at `/django-admin/` (`namolead/urls.py:13`).
- Analytics dashboard is staff-only via `@staff_member_required`, reusing `LOGIN_URL="/admin/login/"` (`tracking/views.py:53`, `namolead/settings.py:106`).
- No OAuth/SSO/SAML, external identity provider, public registration, or API token auth.
- Privacy: visitor IPs are salted-SHA-256 hashed before storage (`tracking/utils.py:6-10`, `IP_HASH_SALT`); raw IPs are never persisted.

## Monitoring & Observability

**Error Tracking:**
- None (no Sentry, Rollbar, Datadog, or equivalent).

**Logs:**
- Application logs go to container stdout/stderr through Gunicorn/Django (`PYTHONUNBUFFERED=1`, `Dockerfile:8`).
- The default console email backend prints messages to the server log.
- Health probe: `GET /health/` returns `{"status":"ok","database":"ok"}` (200) or `{"status":"degraded","database":"error"}` (503) (`namolead/views.py:5-15`); wired to Docker `HEALTHCHECK` (`Dockerfile:17`), CI deploy (`.github/workflows/ci.yml:40`), and `entrypoint.sh:17`.
- First-party analytics dashboard at `/analytics/` reports clicks, page views, CTR, channels, devices, browsers, and a live feed (`tracking/views.py:53-184`).

## CI/CD & Deployment

**Hosting:**
- Docker Compose on an Ubuntu host. The repository references an EC2 server at `13.207.243.149` (`.drone.yml:5-8`); `README.md:19` documents EC2 free tier or Railway.

**CI Pipeline:**
- GitHub Actions `.github/workflows/ci.yml`: `test` job on Ubuntu with Python 3.12 runs `manage.py check` and `manage.py test`; `deploy` job on pushes to `main` uses `appleboy/ssh-action` to run `git pull`, `docker compose up -d --build`, migrations, and a health curl in `/srv/namolead`.
- Drone `.drone.yml`: legacy SSH pipeline using `plugins/sh` to `ubuntu@13.207.243.149`, executing `entrypoint.sh`.
- `entrypoint.sh`: `git pull --ff-only`, migrate, collectstatic, `docker compose up -d --build`, then `curl /health/`.

## Environment Configuration

**Required env vars (production):**
- `DJANGO_SECRET_KEY`
- `DEBUG=False`
- `ALLOWED_HOSTS`
- `IP_HASH_SALT`
- `DATABASE_URL` (`postgres://...`)
- `POSTGRES_PASSWORD` (Compose `db` service)
- `WAGTAILADMIN_BASE_URL` (recommended so Wagtail generates correct admin URLs)
- Optional email: `EMAIL_BACKEND`, `DEFAULT_FROM_EMAIL`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`
- Development only: `SEED_DEMO=1`

**Secrets location:**
- Server: `.env` file at the project root (gitignored), loaded by django-environ.
- CI/CD: GitHub Actions secrets `DEPLOY_HOST`, `DEPLOY_USER`, `DEPLOY_KEY`; Drone secret `DEPLOY_KEY`.
- No secrets are committed; `.env.example` contains placeholders only. An `.env` file is present locally but its contents were not read.

## Webhooks & Callbacks

**Incoming:**
- None. No webhook endpoints, signature verification, or inbound event handlers exist.

**Outgoing:**
- None server-to-third-party. The only outbound flows are:
  - User redirect from `/go/<slug>/` to the opportunity's external `apply_url` (`opportunities/views.py:46-63`).
  - First-party 1×1 tracking pixel at `/track/view/<slug>/` embedded in opportunity pages (`opportunities/templates/opportunities/_post_body.html:76-77`).
  - Browser requests to the CDNs listed above.

---

*Integration audit: 2026-12-06*
