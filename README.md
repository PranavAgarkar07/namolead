# NamoLead Opportunities

Wagtail CMS site: editors publish opportunities (image + paragraph + apply link),
outbound clicks tracked via /go/<slug>/, exclusive posts gated behind an
Instagram-follow soft gate + email magic-link verification, staff analytics at
/analytics/.
 
## Local dev

    python3 -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    python manage.py migrate
    SEED_DEMO=1 python manage.py seed_demo   # demo content, dev only
    python manage.py createsuperuser   # editor + analytics access
    python manage.py runserver

Editor UI: http://127.0.0.1:8000/admin/  ·  Dashboard: /analytics/

## Deploy on Render (Blueprint)

`render.yaml` defines the Docker web service, a Postgres 16 database, and a
1 GB persistent media disk mounted at `/app/media`. The service auto-deploys
from `main` after CI passes.

1. Push `render.yaml` to GitHub.
2. In Render: **New → Blueprint**, select this repo, and apply.
3. When prompted, enter `EMAIL_HOST_USER` / `EMAIL_HOST_PASSWORD` (Brevo SMTP).
4. The first successful deploy creates the home page automatically. Open the
   service **Shell** and run `python manage.py createsuperuser` (Wagtail admin:
   `/admin/`), then publish opportunities.
5. The service is live at its `*.onrender.com` address immediately. `namolead.in`
   is not currently registered, so only add it as a custom domain after
   registering it; then set `WAGTAILADMIN_BASE_URL=https://namolead.in` in the
   dashboard.

Checked-in plans: web `0.5c-512mb` ($7/mo), Postgres `0.1c-256mb` ($6/mo),
1 GB disk ($0.25/mo). Free plans sleep, lose uploaded media on restart, and
block outbound SMTP, so they are not suitable for production. To move existing
content, restore a Postgres dump into the Render database and copy `media/`
to the disk (see Render's disk/SCP docs). Existing production data lives on the
old EC2 server / its S3 backups; Render starts with an empty database.


## Deploy (EC2 free tier or Railway)

    docker compose up -d --build
    docker compose run web python manage.py migrate
    docker compose run web python manage.py createsuperuser

A `.env` file must exist with POSTGRES_PASSWORD set before `docker compose up`
(copy .env.example and fill it in).

Content (opportunity posts, images) is authored in the Wagtail admin on the
server — production is the single source of truth. The local SQLite database
is a dev sandbox only; it is gitignored and never deployed. CI runs migrations
on deploy automatically. A daily pg_dump + media backup is installed by the
server bootstrap script.

Health check: GET /health/ returns 200 `{"status":"ok","database":"ok"}` when the
app and database are healthy; 503 otherwise. The container HEALTHCHECK hits it.

## Rollback

1. `git fetch origin && git log --oneline origin/main` to pick the previous good SHA
2. `git checkout <previous-sha>` (detached HEAD is fine on the server)
3. `docker compose up -d --build --force-recreate`
4. Verify: `curl -i http://localhost:8000/health/` returns 200
5. If a schema migration was part of the broken release, restore the DB from the
   S3 backup first (see below) — never roll back code across a non-reversible
   migration.

## Backups

Nightly cron on the host: `pg_dump` + media tar → S3 bucket (`namolead-backups`).
Restore: `aws s3 cp s3://namolead-backups/<date>/db.sql / - | docker compose exec -T db psql -U namolead -d namolead`

Production env vars (see .env.example): DJANGO_SECRET_KEY, DEBUG=False,
ALLOWED_HOSTS, IP_HASH_SALT, DATABASE_URL (Postgres), POSTGRES_PASSWORD, and
EMAIL_* (unlock emails; default console backend prints to the server log).
Media files live on the `media` volume; swap to R2 via django-storages when the
site grows. HTTPS via Caddy/certbot or the platform's TLS terminator.
