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

## Deploy on PythonAnywhere (free, no card)

PythonAnywhere's free tier is the no-card path. It runs this app on **SQLite**
because free accounts created after January 2026 no longer include MySQL or
Postgres. Free-tier limits: **100 CPU seconds/day**, **512 MiB disk**, **one web
worker**, and unused web apps expire after **one month of inactivity**. That is
enough for a demo or a small low-traffic site; it is not production capacity.

1. Create a free account at <https://www.pythonanywhere.com/>, then open a
   **Bash console** and clone the repo:

       git clone https://github.com/PranavAgarkar07/namolead.git
       cd namolead
       python3.13 -m venv ~/.virtualenvs/namolead
       source ~/.virtualenvs/namolead/bin/activate
       pip install -r requirements.txt

2. Create `.env` from the template and fill it in (replace `USERNAME`):

       cp deploy/pythonanywhere.env.example .env
       python -c "import secrets; print(secrets.token_urlsafe(50))"   # run twice

   At minimum set `DJANGO_SECRET_KEY`, `IP_HASH_SALT`,
   `PYTHONANYWHERE_HOST=USERNAME.pythonanywhere.com`, `DEBUG=False`, and the
   Brevo values if unlock emails should work.

3. Build the database and static files, create the home page, and add an admin:

       python manage.py migrate
       python manage.py collectstatic --noinput
       python manage.py bootstrap_site
       python manage.py createsuperuser

4. In the **Web** tab: **Add a new web app → Manual configuration → Python 3.13**.
   Then set:

   - **Source code:** `/home/USERNAME/namolead`
   - **Virtualenv:** `/home/USERNAME/.virtualenvs/namolead`
   - **WSGI file:** replace its contents with `deploy/pythonanywhere_wsgi.py`
     (replace `USERNAME`). PythonAnywhere ignores `namolead/wsgi.py`.
   - **Static files:**
     - URL `/static/` → `/home/USERNAME/namolead/staticfiles/`
     - URL `/media/` → `/home/USERNAME/namolead/media/`
   - Turn on **Force HTTPS**, then click **Reload**.

5. Open `https://USERNAME.pythonanywhere.com/` (Wagtail admin at `/admin/`).
   `namolead.in` is not registered, so the free `pythonanywhere.com` address is
   the public URL for now.

### Email on PythonAnywhere

Free accounts can only reach allowlisted hosts. `api.brevo.com` and
`smtp-relay.brevo.com` are both allowlisted, but the repo uses Brevo's HTTPS API
through `django-anymail`, which avoids SMTP port issues:

    EMAIL_BACKEND=anymail.backends.brevo.EmailBackend
    BREVO_API_KEY=<Brevo API v3 key>
    DEFAULT_FROM_EMAIL=NamoLead <verified-sender@example.com>

The sender must be verified in Brevo. Without a key the console email backend
is used and unlock links are only written to the server log, so the magic-link
gate will not work for visitors.

### Disk usage on the free tier

The 512 MB quota covers everything in `/home/USERNAME`, and the site's content
is usually the smallest part of it. A typical breakdown after setup is:

- `~/.virtualenvs/namolead/` (or `.venv/`): **120-180 MB** — normal
- `~/.cache/pip/`: **60-150 MB** — downloaded wheels you no longer need
- `.git/` plus the working tree: **15-30 MB**
- `staticfiles/`: **10-15 MB**
- `media/` plus `db.sqlite3`: **a few MB to ~30 MB**

Run the cleanup helper after pulling or installing packages:

    bash deploy/cleanup_pythonanywhere.sh --dry-run   # report only
    bash deploy/cleanup_pythonanywhere.sh             # free the safe items

It purges the pip cache, removes `__pycache__`/`.pyc` files, compacts `.git`
with `git gc`, and vacuums SQLite. It leaves `media/original_images/`,
`db.sqlite3`, and your code alone. Add `--drop-renditions` to also clear
Wagtail's generated image renditions (they are rebuilt on demand, at the cost
of a little CPU).

To avoid refilling the cache on future installs:

    pip install --no-cache-dir -r requirements.txt

Never delete `media/original_images/` or `db.sqlite3` — those are the site's
actual content. If two copies of the repo exist in your home directory,
delete the one the web app does not point at.

### Backups on PythonAnywhere

There is no managed backup. Periodically download `db.sqlite3` and the `media/`
directory from the **Files** tab (or `tar` them in a console). Moving to a paid
host later means loading a Postgres dump and copying `media/`; the Render
blueprint below is the paid alternative.

## Deploy on Render (paid Blueprint)

`render.yaml` defines the Docker web service, a Postgres 16 database, and a
1 GB persistent media disk mounted at `/app/media`. This path **requires a
payment method**: web `0.5c-512mb` ($7/mo), Postgres `0.1c-256mb` ($6/mo), and
1 GB disk ($0.25/mo). The service auto-deploys from `main` after CI passes.

1. Push `render.yaml` to GitHub.
2. In Render: **New → Blueprint**, select this repo, and apply.
3. When prompted, enter `EMAIL_HOST_USER` / `EMAIL_HOST_PASSWORD` (Brevo SMTP).
4. The first successful deploy creates the home page automatically. Open the
   service **Shell** and run `python manage.py createsuperuser` (Wagtail admin:
   `/admin/`), then publish opportunities.
5. The service is live at its `*.onrender.com` address immediately. Add
   `namolead.in` as a custom domain only after registering it; then set
   `WAGTAILADMIN_BASE_URL=https://namolead.in` in the dashboard.

To move existing content, restore a Postgres dump into the Render database and
copy `media/` to the disk (see Render's disk/SCP docs). Existing production data
lives on the old EC2 server / its S3 backups; Render starts with an empty
database.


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
