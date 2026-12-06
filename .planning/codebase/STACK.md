# Technology Stack

**Analysis Date:** 2026-12-06

## Languages

**Primary:**
- Python 3.12 — Django/Wagtail application, settings, views, models, and management commands. Production and CI pin Python 3.12 (`Dockerfile:1`, `.github/workflows/ci.yml:16`); the documented minimum is Python 3.12+ (`docs/superpowers/plans/2026-08-02-namolead-mvp.md`). The local `.venv` currently resolves to system Python 3.15.2.

**Secondary:**
- JavaScript (browser ES modules, no framework) — `namolead/static/js/live-search.js`, `namolead/static/js/immersive.js`, `namolead/static/js/lightbox.js`, plus inline Chart.js configuration in `tracking/templates/tracking/dashboard.html`.
- HTML/Django templates — `templates/`, `opportunities/templates/`, `tracking/templates/`.
- CSS — hand-written design system in `namolead/static/css/tokens.css` (1,992 lines) using GOV.UK class conventions.
- Shell — deployment script `entrypoint.sh`.
- YAML — `docker-compose.yml`, `.github/workflows/ci.yml`, `.drone.yml`.

## Runtime

**Environment:**
- Python 3.12 in the Docker image and CI (`Dockerfile:1`, `.github/workflows/ci.yml:14-17`).
- WSGI application `namolead.wsgi:application`; Gunicorn 26.0.0 serves 2 workers on port 8000 (`Dockerfile:18`).
- ASGI entry point exists at `namolead/asgi.py` but is not used by the container.
- Server timezone `Asia/Kolkata` (`namolead/settings.py:82`).

**Package Manager:**
- pip + virtualenv for local development (`README.md:10-12`).
- `uv` inside the Docker builder stage to install requirements (`Dockerfile:3-5`).
- Lockfile: none. `requirements.txt` is fully pinned with `==`, with `~=` for Django, Wagtail, and psycopg.

## Frameworks

**Core:**
- Django ~=5.2 (LTS) — web framework, ORM, auth, admin, templates, sessions.
- Wagtail ~=6.4 (LTS) — CMS, page tree, editor admin at `/admin/`, images, documents, snippets, embeds, search.
- django-environ 0.14.0 — `.env` loading and typed environment access (`namolead/settings.py:3-12`).
- Whitenoise 6.12.0 — static file serving; `CompressedManifestStaticFilesStorage` in non-DEBUG mode (`namolead/settings.py:89-98`).
- Gunicorn 26.0.0 — production WSGI server (`Dockerfile:18`).
- psycopg[binary] ~=3.2 — PostgreSQL driver.
- Pillow 11.3.0 + Willow 1.12.0 — image handling for Wagtail.

**Testing:**
- Django's built-in `django.test.TestCase`; suites in `opportunities/tests.py` and `tracking/tests.py`.
- CI runs `python manage.py check` and `python manage.py test` (`.github/workflows/ci.yml:18-20`). No pytest, coverage, or lint configuration is present.

**Build/Dev:**
- Multi-stage Docker build on `python:3.12-slim` (`Dockerfile:1-17`).
- Docker Compose with `web` and `db` services (`docker-compose.yml`).
- No frontend build step: no Node, `package.json`, bundler, or CSS preprocessor. CSS/JS files are served as-is.
- GOV.UK Design System structure and class names are reimplemented locally in `namolead/static/css/tokens.css`; the `govuk-frontend` package is not installed.

## Key Dependencies

**Critical:**
- `Django~=5.2` — application framework.
- `wagtail~=6.4` — all content modeling and editor UX.
- `django-environ==0.14.0` — configuration from `.env`.
- `whitenoise==6.12.0` — production static serving.
- `gunicorn==26.0.0` — container process.
- `psycopg[binary]~=3.2` — production PostgreSQL connectivity.
- `Pillow==11.3.0` — image processing.

**Infrastructure / transitively used:**
- Wagtail page tree and relations: `django-modelcluster==6.5`, `django-treebeard==4.8.0`, `django-taggit==6.1.0`.
- Wagtail editor/admin support: `django-filter==26.1`, `django-permissionedforms==0.1`, `draftjs_exporter==5.2.0`, `telepath==0.3.1`, `laces==0.1.2`, `django-tasks==0.6.1`.
- Content/import helpers: `beautifulsoup4==4.15.0`, `openpyxl==3.1.5`, `filetype==1.2.0`, `anyascii==0.3.3`.
- `requests==2.34.2` — installed (Wagtail dependency) but no direct outbound HTTP calls exist in project code.
- `djangorestframework==3.17.1` — pinned/installed but not imported; the only JSON endpoint is a plain `JsonResponse` in `opportunities/views.py:15-42`.
- Django runtime: `asgiref==3.12.1`, `sqlparse==0.5.5`, `packaging==26.2`, `django-stubs-ext==6.0.7`.

## Configuration

**Environment:**
- `.env` is loaded by `django-environ` from the project root (`namolead/settings.py:7-8`); `.env` is gitignored.
- Template: `.env.example`.
- Variables read by code:
  - `DJANGO_SECRET_KEY` (default `dev-insecure-key`)
  - `DEBUG` (default `True`)
  - `ALLOWED_HOSTS` (comma list; `*` when DEBUG, else parsed as a list)
  - `DATABASE_URL` (default `sqlite:///<BASE_DIR>/db.sqlite3`)
  - `IP_HASH_SALT` (default `dev-salt`)
  - `WAGTAILADMIN_BASE_URL` (default `http://127.0.0.1:8000`)
  - `EMAIL_BACKEND`, `DEFAULT_FROM_EMAIL`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`
  - `SEED_DEMO` (read by `opportunities/management/commands/seed_demo.py:12`)
  - `POSTGRES_PASSWORD` (consumed by Docker Compose for the `db` service)
- `.env.example` also documents `UNLOCK_RATE_LIMIT` and `UNLOCK_LINK_TTL_MINUTES`; no current code reads these — the unlock flow/model was removed in `tracking/migrations/0003_delete_unlock.py`.

**Build / Database / Static:**
- Database configuration: `env.db("DATABASE_URL", default="sqlite:///.../db.sqlite3")` (`namolead/settings.py:70-72`).
- Compose database: `postgres:16-alpine`, database/user `namolead`, password from `${POSTGRES_PASSWORD}` (`docker-compose.yml:18-37`).
- Static: `STATIC_ROOT=staticfiles/`, `STATICFILES_DIRS=namolead/static/` (`namolead/settings.py:86-98`); collected during image build (`Dockerfile:13`).
- Media: `MEDIA_ROOT=media/`, served by Django in production (`namolead/urls.py:19-24`) and stored in Docker volume `media` (`docker-compose.yml:13-14,41`).
- Build/config files: `Dockerfile`, `docker-compose.yml`, `.dockerignore`, `entrypoint.sh`, `.github/workflows/ci.yml`, `.drone.yml`.

## Platform Requirements

**Development:**
- Python 3.12+ and pip; SQLite requires no external service.
- `python manage.py migrate`, optional `SEED_DEMO=1 python manage.py seed_demo`, `python manage.py runserver` (`README.md:8-17`).
- Docker/Compose optional for a production-like run.

**Production:**
- Linux host — deploy targets an Ubuntu EC2 instance (`.drone.yml:5-8`, `13.207.243.149`); `README.md:19` also lists Railway.
- Docker + Docker Compose; PostgreSQL 16 container.
- Host port 80 mapped to container port 8000 (`docker-compose.yml:5-6`); Gunicorn runs 2 workers (`Dockerfile:18`).
- Health endpoint `GET /health/` used by the Docker `HEALTHCHECK`, CI deploy, and rollback verification (`namolead/views.py:5-15`).
- Resource limits: web 0.75 CPU / 512 MB, db 0.75 CPU / 384 MB (`docker-compose.yml:8-12,21-25`).
- CI/CD: GitHub Actions (`.github/workflows/ci.yml`) is the active pipeline; `.drone.yml` is a legacy SSH deploy pipeline.

---

*Stack analysis: 2026-12-06*
