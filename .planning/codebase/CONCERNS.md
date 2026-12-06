# Codebase Concerns

**Analysis Date:** 2026-12-06

## Tech Debt

**Stale "exclusive posts / magic-link unlock" feature scattered through docs and env template:**
- Issue: The exclusive-post gate, email magic-link verification, `AlertSignup`, and `Unlock` model were removed from the code (`opportunities/migrations/0004_delete_alertsignup.py`, `opportunities/migrations/0005_remove_opportunitypage_is_exclusive.py`, `tracking/migrations/0003_delete_unlock.py`), but `README.md` still advertises the feature and `.env.example` still documents `UNLOCK_RATE_LIMIT`, `UNLOCK_LINK_TTL_MINUTES`, and SMTP variables for it.
- Files: `README.md:4-5`, `README.md:52-54`, `.env.example:9-17`, `opportunities/migrations/0004_delete_alertsignup.py`, `tracking/migrations/0003_delete_unlock.py`
- Impact: New contributors configure dead features, assume email delivery exists, and cannot tell which product capabilities are real. Migration history also carries an add-then-delete cycle for `Unlock` and `AlertSignup`.
- Fix approach: Delete the exclusive/unlock paragraphs from `README.md` and the dead `UNLOCK_*`/email-unlock block from `.env.example`; keep only email settings that are actually used, or re-document them as Django/Wagtail password-reset support.

**Team roster exists in two independent sources of truth:**
- Issue: The production roster is DB-backed via `TeamMember` snippets, but `team_view` also contains a full 16-person hardcoded fallback roster duplicated from `seed_team_members.py`.
- Files: `opportunities/views.py:130-217`, `opportunities/models.py:147-278`, `opportunities/management/commands/seed_team_members.py`, `templates/pages/team.html`
- Impact: Names, roles, bios, social links, photos, and academic year can drift between the fallback and CMS data. Editing either source leaves the other stale; the fallback founder is labelled `Namokar Raka` while the photo file is `president_pranav.png`.
- Fix approach: Keep one source (the DB snippet) and render an empty state when it is unpopulated, or generate the fallback from a fixture/serializer instead of duplicating it in the view.

**Academic year is hardcoded in many layers:**
- Issue: `2026–27` appears as a model default, a view fallback, page titles, and seed data.
- Files: `opportunities/models.py:221-225`, `opportunities/views.py:157`, `opportunities/views.py:174`, `templates/pages/team.html:4-10`, `templates/base.html:70`, `opportunities/management/commands/seed_team_members.py:23`
- Impact: The team page and footer become factually wrong at the next academic year unless every location is edited.
- Fix approach: Store the display year in `TeamMember.academic_year` only, compute the footer year from `timezone.localdate().year`, and remove hardcoded years from templates/fallback data.

**Search/filter logic duplicated and inconsistent between server render and API:**
- Issue: `opportunities_list_view` returns every matching page, while `search_posts` silently caps results at 12 and reports only the capped count. The ORM filter block is duplicated in both views.
- Files: `opportunities/views.py:15-42`, `opportunities/views.py:76-112`, `namolead/static/js/live-search.js:50-107`
- Impact: Users see different result sets/counts depending on whether they load `/opportunities/?q=` directly or type into the live search. Any filter change must be made twice.
- Fix approach: Extract one query helper (including pagination) used by both views; return `total_count` and page metadata from the API, and render pages through the same helper.

**Redundant admin surfaces expose the same data twice:**
- Issue: Both Django admin (`/django-admin/`) and Wagtail admin (`/admin/`) are mounted; `TeamMember` is registered in Django admin and as a Wagtail snippet.
- Files: `namolead/urls.py:13-14`, `opportunities/admin.py:6-18`, `opportunities/models.py:147-152`
- Impact: Editors can edit the same roster in two UIs with different validation/permissions, and the site exposes an extra authenticated attack surface for no product benefit.
- Fix approach: Remove the Django admin route and/or the `TeamMemberAdmin`, keeping the Wagtail snippet as the single editor UI.

**Repository hygiene / local artifacts:**
- Issue: The working tree contains ~1 MB `db.sqlite3`, ~17 MB `media/` (including many test-generated `img-1x2_*.png` renditions), and ~14 MB `staticfiles/`. They are correctly untracked and excluded from Docker (`git check-ignore` confirms `db.sqlite3`, `media/`, `staticfiles/`, `.env`; `git ls-files` contains none), but they accumulate locally.
- Files: `db.sqlite3`, `media/images/`, `staticfiles/`, `.gitignore:4-7`, `.dockerignore:9-10`
- Impact: Local test runs pollute `media/`; backups/copies of the project include large generated files; the 1 MB SQLite file may contain local data.
- Fix approach: Add a test settings module or `override_settings(MEDIA_ROOT=tempfile.mkdtemp())` so tests never write to the project `media/`; add a cleanup target for generated files.

**Unused/duplicate committed image assets and test artifacts:**
- Issue: Test-render images and an unused masked variant are committed under `static/`, and most roster portraits exist twice as both `.jpg` (used by the hardcoded fallback templates) and `.png` (used by `seed_team_members.py`).
- Files: `namolead/static/img/team/test_pranav_10.png`, `namolead/static/img/team/test_pranav_14.png`, `namolead/static/img/team/test_pranav_18.png`, `namolead/static/img/team/president_pranav_masked.png`, `namolead/static/img/team/*.jpg`, `namolead/static/img/team/*.png`
- Impact: Repo and Docker build context bloat; test artifacts look like real assets and can be shipped accidentally; paired formats can drift.
- Fix approach: Delete unreferenced images after a reference check, keep test fixtures outside `static/`, and standardize each roster portrait on one format (prefer a Wagtail rendition).

## Known Bugs

**`.env.example` blank `DATABASE_URL` breaks startup instead of falling back to SQLite:**
- Symptoms: Copying `.env.example` to `.env` as the README instructs sets `DATABASE_URL` to `'   # leave blank in dev (SQLite); set postgres://... in prod'`. `django-environ` 0.14.0 parses that into an empty/invalid DB config (`{}`), so Django raises `ImproperlyConfigured` / has no `ENGINE` instead of using the `default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}"` fallback.
- Files: `.env.example:6`, `namolead/settings.py:70-72`, `README.md:25-26`
- Trigger: `cp .env.example .env; python manage.py migrate` or `docker compose up` on a fresh checkout. Reproduced with `django-environ==0.14.0`: an empty/comment value returns `{}` and emits "Engine not recognized from url".
- Fix approach: Comment the variable out (`# DATABASE_URL=postgres://...`) and document that it must be absent for SQLite; or make settings fail with a clear message when `DATABASE_URL` is present but empty.

**Open Graph image URLs are malformed on most pages:**
- Symptoms: `og:image` is built as `{{ request.build_absolute_uri }}{% static 'img/og-cover.png' %}`, producing URLs like `https://host/internship-a//static/img/og-cover.png` instead of `https://host/static/img/og-cover.png`.
- Files: `templates/base.html:22`, `templates/pages/about.html:11`, `templates/pages/team.html:11`, `opportunities/templates/opportunities/opportunity_page.html:15`; `templates/pages/events.html:6-12` and `templates/pages/opportunities.html:6-12` omit `og:image` entirely.
- Impact: WhatsApp/Instagram/LinkedIn link previews—NamoLead's primary acquisition channels—show no or broken images; tests only assert the string `og-cover.png` exists (`opportunities/tests.py:186-193`).
- Fix approach: Use `{{ request.scheme }}://{{ request.get_host }}{% static 'img/og-cover.png' %}` (or `request.build_absolute_uri` with the static path as its argument) and add a test that asserts the full URL starts with the request host and has a single slash.

**Category breadcrumbs link back to the homepage and are silently ignored:**
- Symptoms: The detail-page breadcrumb for "Opportunities" and the category crumb use `request.build_absolute_uri("/")` (the homepage) rather than `/opportunities/`; the category crumb becomes `/?category=scholarship`. `OpportunityIndexPage.get_context` never reads `?category`, so clicking it shows the full homepage instead of a filtered directory.
- Files: `opportunities/models.py:119-128`, `opportunities/views.py:90-111`
- Impact: Category navigation from a post is broken; inbound links like `/?category=internship` silently show everything. Existing test only checks that `?category=scholarship` is present, not where it points (`opportunities/tests.py:170-184`).
- Fix approach: Build crumbs with `reverse("opportunities:opportunities") + "?category=" + urlencode(...)`; either implement category filtering in `OpportunityIndexPage` or redirect root category URLs to `/opportunities/?category=...`.

**Analytics "Today" range starts at UTC midnight, not IST midnight:**
- Symptoms: `timezone.now()` returns UTC; `now.replace(hour=0, ...)` produces 00:00 UTC, which is 05:30 Asia/Kolkata, so "Today" includes the previous evening's IST clicks and excludes the current morning's first 5.5 hours.
- Files: `tracking/views.py:56-63`, `namolead/settings.py:82`
- Impact: Daily analytics used for content/channel decisions are shifted by 5.5 hours; dashboards disagree with editors' local view.
- Fix approach: `timezone.localtime(now).replace(hour=0, minute=0, second=0, microsecond=0)` (or construct via `timezone.make_aware` in the configured zone).

**Per-post views/CTR collide when two opportunities share a title:**
- Symptoms: `views_by_title` is keyed on `opportunity__title`, then per-click rows look up views by title. Duplicate titles receive each other's view counts (or zero), producing wrong CTR.
- Files: `tracking/views.py:72-90`
- Impact: Reporting is wrong for duplicate/renamed titles; title changes orphan historical view counts.
- Fix approach: Key by `opportunity_id` (or a stable page ID) and display the title alongside it; use `opportunity_id__in`/prefetch or a single grouped query.

**Live-search count silently caps at 12 and disagrees with the server-rendered count:**
- Symptoms: `search_posts` slices to `SEARCH_LIMIT = 12` and returns `"count": len(results)`, while `opportunities_list_view` sets `result_count` to the full query count. The JS renders the API count, so "12 results" appears even when dozens match; category-only filtering shows no count at all.
- Files: `opportunities/views.py:12`, `opportunities/views.py:32-42`, `opportunities/views.py:94-111`, `namolead/static/js/live-search.js:85-93`
- Impact: Users cannot tell how many opportunities exist; no pagination or "show all" path from live search.
- Fix approach: Compute `qs.count()` before slicing, return `total_count` plus `has_more`/next page, and render the same count in both paths; add pagination.

**WhatsApp invite URL is a placeholder, not a valid invite:**
- Symptoms: Every "WhatsApp" CTA points to `https://chat.whatsapp.com/invite/namolead`, which is not a WhatsApp invite code and will not join a group.
- Files: `templates/components/nav.html:45`, `templates/base.html:60`, `templates/pages/about.html:220`
- Impact: The primary community conversion link is broken site-wide, including the footer and About page.
- Fix approach: Replace with the real invite URL (e.g. `https://chat.whatsapp.com/<code>`) or remove the CTA; add a link-check test.

**Partially populated team DB renders an empty founder section / broken images:**
- Symptoms: If `TeamMember` has active heads but no founder-tier row, `founder` is `None` and the template still renders the founder block with empty fields. `_member_dict` sets `"image": ""` for DB members, so a member without a `photo` falls back to `{% static member.image %}` with an empty name.
- Files: `opportunities/views.py:136-165`, `opportunities/views.py:141-158`, `templates/pages/team.html:31-35`, `templates/pages/team.html:90-94`
- Impact: A half-seeded CMS produces a visually broken team page; tests only cover empty DB or a complete founder+head set (`opportunities/tests.py:289-325`).
- Fix approach: Hide the founder section when `founder` is `None`; give DB members a real static fallback or render an initials placeholder; test a heads-only DB state.

**Health checks can fail with HTTP 400 because of `ALLOWED_HOSTS`:**
- Symptoms: The Docker `HEALTHCHECK` and CI smoke test request `http://localhost:8000/health/` / `http://localhost/health/`, sending `Host: localhost`. With `DEBUG=False` and `ALLOWED_HOSTS` set to the public domain (as documented), Django rejects the request before the view runs, so the container is unhealthy and the deploy job fails.
- Files: `Dockerfile:17`, `.github/workflows/ci.yml:40`, `namolead/settings.py:11-12`, `.env.example:5`
- Impact: A correctly configured public-domain deployment can never pass its own health gate.
- Fix approach: Include `localhost,127.0.0.1` in `ALLOWED_HOSTS` or make the checker send `Host: <public-domain>`; add a deploy test against a production-like settings module.

**`entrypoint.sh` health check targets a port that is not published and migrations run on the host:**
- Symptoms: Compose maps `80:8000`, so host port 8000 is closed; `python manage.py migrate` runs on the host, where project dependencies are not installed (the app runs in the container).
- Files: `entrypoint.sh:5-17`, `docker-compose.yml:5-6`, `README.md:42`
- Impact: Running the Drone entrypoint fails at `migrate` or the final `curl`, so it cannot be used for deployment.
- Fix approach: Remove the script or rewrite it as `docker compose run --rm web python manage.py migrate` plus `curl http://localhost/health/`; do not run Django/Python on the host.

**`.drone.yml` is invalid YAML and uses the wrong plugin for SSH:**
- Symptoms: The file ends with a stray `EOF` line; PyYAML fails with `ScannerError ... line 14, column 1`. It also uses `image: plugins/sh` with `server`/`host`/`username`/`key` settings, which is not an SSH deploy plugin.
- Files: `.drone.yml:1-14`
- Impact: Drone cannot parse or execute this pipeline; if someone relies on it, deployment is broken. It duplicates the working GitHub Actions deploy and hardcodes the EC2 IP `13.207.243.149`.
- Fix approach: Delete `.drone.yml` (GitHub Actions is the active deploy path) or rewrite it with valid Drone YAML and an actual SSH plugin, reading host/IP from secrets.

## Security Considerations

**Insecure defaults allow production to run in debug mode with forgeable sessions:**
- Risk: `SECRET_KEY` defaults to `dev-insecure-key`, `DEBUG` defaults to `True`, and `ALLOWED_HOSTS` becomes `["*"]` when debug is on. `.env.example` ships `DEBUG=True` and `DJANGO_SECRET_KEY=change-me`; `env_file: .env` overrides the Dockerfile's `ENV DEBUG=False`, so copying the example to the server can silently enable debug pages and a known signing key.
- Files: `namolead/settings.py:7-12`, `Dockerfile:8`, `docker-compose.yml:4`, `.env.example:1-5`, `README.md:52-54`
- Impact: Debug tracebacks (settings, SQL, environment) can be exposed publicly; with a known `SECRET_KEY`, session cookies/password-reset tokens can be forged; wildcard hosts allow Host-header attacks.
- Current mitigation: `Dockerfile` sets `ENV DEBUG=False` and the README tells operators to change defaults, but neither is enforced.
- Recommendations: Default `DEBUG=False`; require `DJANGO_SECRET_KEY`/`IP_HASH_SALT` to be non-default when `DEBUG=False` (fail fast in `settings.py`); validate `ALLOWED_HOSTS` is non-empty in production; remove `DEBUG=True` from `.env.example`; add `manage.py check --deploy` to CI.

**No TLS/secure-cookie configuration in the deployment stack:**
- Risk: `docker-compose.yml` publishes plain HTTP on port 80 and terminates at gunicorn; there is no Caddy/nginx/TLS service. Settings do not set `SECURE_SSL_REDIRECT`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_HSTS_SECONDS`, or `SECURE_PROXY_SSL_HEADER`.
- Files: `docker-compose.yml:5-6`, `namolead/settings.py:38-48`, `namolead/settings.py:86-100`, `README.md:55-56`
- Impact: Wagtail/Django admin credentials and session cookies travel in cleartext; once a TLS proxy is added, secure-cookie/HTTPS detection and absolute URLs will remain wrong until proxy settings are configured.
- Current mitigation: README mentions "HTTPS via Caddy/certbot or the platform's TLS terminator" (line 56), but no proxy, certificate, or secure-cookie configuration exists.
- Recommendations: Add a TLS-terminating proxy to compose (or document the platform terminator), enforce HTTPS redirect/HSTS, set secure cookies, and set `SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")` plus `CSRF_TRUSTED_ORIGINS`.

**Two admin interfaces exposed without rate limiting, lockout, or 2FA:**
- Risk: `/admin/` (Wagtail) and `/django-admin/` (Django) both accept password authentication; Django/Wagtail have no built-in login throttling or MFA. The only protection is Django's password validators.
- Files: `namolead/urls.py:13-14`, `namolead/settings.py:74-79`, `opportunities/admin.py:6-18`
- Impact: Credential stuffing/password spraying against a privileged editor account can take over content and user management; the duplicate Django admin increases the surface and may bypass Wagtail-specific permissions.
- Current mitigation: `AUTH_PASSWORD_VALIDATORS` configured; staff-only analytics view; no network restriction documented.
- Recommendations: Remove `/django-admin/`; add `django-axes` or equivalent lockout/rate limiting, require 2FA for staff, restrict admin paths by IP/VPN if operationally possible, and use strong unique passwords in the runbook.

**Unauthenticated tracking endpoints are side-effecting, unthrottled, and easy to poison:**
- Risk: Any GET to `/go/<slug>/` writes a `ClickEvent` and any GET to `/track/view/<slug>/` writes a `PageView`; there is no rate limit, bot filtering, deduplication, CSRF (GET), or auth. Bots/prefetchers/crawlers and arbitrary `<img>` tags can inflate or suppress analytics, and each request grows the database.
- Files: `opportunities/views.py:46-73`, `opportunities/urls.py:6-8`, `tracking/models.py:4-20`, `opportunities/templates/opportunities/_post_body.html:76-77`
- Impact: Analytics used for product decisions can be fabricated; unbounded rows degrade dashboard queries and disk usage; outbound clicks can be spammed without visiting the site.
- Current mitigation: `utm_source` is restricted to `{whatsapp, instagram, direct}` (`opportunities/views.py:10`, `53-55`); hashed IP instead of raw IP.
- Recommendations: Add per-IP/global rate limiting and bot filtering, deduplicate views per session/page, consider POST/beacon with a signed token, add retention cleanup, and expose aggregate-only stats where possible.

**Tracking data is pseudonymous but effectively re-identifiable and retained indefinitely:**
- Risk: `ClickEvent` stores hashed IP, full user agent, referrer, and UTM source forever; `PageView` stores hashed IP. `IP_HASH_SALT` defaults to `dev-salt`, and a SHA-256 of a 32-bit IPv4 space with a known/default salt is trivial to brute-force. No retention window, consent, privacy policy, or deletion process is implemented.
- Files: `tracking/utils.py:6-10`, `namolead/settings.py:108`, `tracking/models.py:4-20`, `tracking/views.py:127-140`
- Impact: Re-identification and cross-site profiling risk; growing personal-data store; potential DPDP/GDPR compliance exposure for an India-focused student audience.
- Current mitigation: IP is hashed (not raw) and salt is configurable via env.
- Recommendations: Use a high-entropy secret salt (fail if default), truncate/anonymize user agents, document retention and purpose, add a management command to delete events older than N days, and publish a privacy note.

**Uploaded media is served publicly through Django in production:**
- Risk: `namolead/urls.py` serves every file under `MEDIA_ROOT` at `/media/...` with `django.views.static.serve` when `DEBUG=False`; Wagtail documents and images are therefore public if the URL is known. Uploaded HTML/SVG (documents or images, depending on allowed extensions) are served same-origin and can execute script when opened directly.
- Files: `namolead/urls.py:19-24`, `namolead/settings.py:99-100`, `.dockerignore:10`
- Impact: Accidental publication of internal documents; stored XSS/session theft if an editor uploads active content; gunicorn workers spend time streaming files.
- Current mitigation: Django's `serve` uses `safe_join` (path traversal is blocked); only staff can upload.
- Recommendations: Serve media via nginx/Caddy/object storage with safe `Content-Type`/`Content-Disposition` and no-sniff headers; restrict upload extensions; keep private documents out of `MEDIA_ROOT` or behind auth; add cache headers.

**Unpinned third-party Chart.js runs in an authenticated staff page without SRI:**
- Risk: `https://cdn.jsdelivr.net/npm/chart.js` has no version, no integrity hash, and no CSP; a compromised CDN or a breaking latest release runs arbitrary JS with the staff user's session on `/analytics/`.
- Files: `tracking/templates/tracking/dashboard.html:277`, `tracking/templates/tracking/dashboard.html:401-421`, `templates/base.html:11-14`
- Impact: Supply-chain compromise can exfiltrate analytics/admin actions; an upstream major release can break the dashboard without a code change. Google Fonts (no SRI) and FontAwesome (SRI-pinned) are also external dependencies.
- Current mitigation: FontAwesome is version/SRI pinned; all content templates autoescape and the search API inserts server-rendered HTML.
- Recommendations: Pin Chart.js to an exact version with an SRI hash (or self-host it), add a CSP that permits only required CDNs/inline blocks (or remove inline scripts/styles), and consider self-hosting fonts.

**Account recovery is effectively non-functional in production:**
- Risk: `EMAIL_BACKEND` defaults to the console backend, `WAGTAILADMIN_BASE_URL` defaults to `http://127.0.0.1:8000`, and neither is required by `.env.example`. Wagtail password-reset emails print to container logs and link to localhost.
- Files: `namolead/settings.py:104-116`, `.env.example:9-17`, `README.md:52-54`
- Impact: Locked-out editors cannot recover accounts; admins may resort to shared credentials or manual shell resets; Wagtail-generated links/previews point at localhost.
- Current mitigation: SMTP variables exist but are commented out and tied to the removed unlock feature.
- Recommendations: Configure a real transactional email provider in production, set `WAGTAILADMIN_BASE_URL` to the public origin, add both to the documented required env list, and test a password-reset flow in staging.

**Repository secret hygiene is currently good:**
- Risk: A real `.env`, database, or private key could be committed and leak credentials/content.
- Files: `.gitignore:4-7`, `.dockerignore:6-11`, `.env.example:1-17`
- Impact: None detected at this time.
- Current mitigation: `git ls-files` contains no `db.sqlite3`, `media/`, `staticfiles/`, or `.env`; `git rev-list --all --objects` shows no `.env` blob; the settings commits inspected read `SECRET_KEY` from the environment rather than a literal value; `.dockerignore` also excludes those artifacts. `db.sqlite3`/media/staticfiles exist only in the local working tree.
- Recommendations: Keep this invariant; add a pre-commit secret scanner and enable GitHub secret scanning/push protection.

## Performance Bottlenecks

**Analytics dashboard scans every click row and parses user agents in Python:**
- Problem: `clicks_qs.values_list("user_agent", flat=True)` materializes every user-agent string for the selected range and runs regex-substring classification in Python; the same request also runs multiple `TruncWeek`/`TruncHour` aggregations. There is no date default, so `range=all` is the default.
- Files: `tracking/views.py:53-167`, `tracking/templates/tracking/dashboard.html:277-421`
- Cause: Device/browser are derived at read time instead of stored at write time; no index on `utm_source`; growing event tables.
- Impact: Memory and CPU grow linearly with all-time clicks; in the 512 MB container, a few hundred thousand rows can OOM gunicorn, taking the public site down with the dashboard.
- Improvement path: Store `device`/`browser` (or a compact UA family) when writing `ClickEvent`, aggregate in SQL, default dashboards to 30 days, add indexes on `(timestamp)`, `utm_source`, and opportunity, and add a retention job.

**Opportunity search uses four unindexed substring scans on every keystroke:**
- Problem: `/api/search/` runs `icontains` across `title`, `organization`, `short_description`, and `body` with no trigram/full-text index and no query-length limit; the live-search sends a request every 250 ms while typing.
- Files: `opportunities/views.py:15-42`, `namolead/static/js/live-search.js:142-148`
- Cause: ORM `icontains` on large text fields; no Postgres `pg_trgm`/`SearchVector`; no caching or throttle.
- Impact: As the catalog grows, each keystroke triggers full-table scans; an unauthenticated client can send long queries to consume DB CPU (also a DoS vector).
- Improvement path: Use Wagtail/Postgres full-text search or trigram GIN indexes, cap `q` length, debounce longer, cache common queries, add pagination, and rate-limit the endpoint.

**Card rendering causes N+1 queries and on-demand image renditions:**
- Problem: Search/list querysets do not `select_related("featured_image")` or prefetch galleries; each card renders `post.url`, `post.featured_image`, and a `{% image ... width-800 %}` rendition. First view of a new image generates files synchronously.
- Files: `opportunities/views.py:32-42`, `opportunities/views.py:90-105`, `templates/components/card.html:2-3`, `opportunities/templates/opportunities/opportunity_page.html:26-31`, `opportunities/templates/opportunities/_post_body.html:58-70`
- Cause: Per-object relation fetches and on-demand Wagtail rendition generation under gunicorn workers.
- Impact: Search response time grows with result count; image generation competes with page requests for CPU/memory; 512 MB limit makes concurrent rendition generation risky.
- Improvement path: `select_related("featured_image")`, `prefetch_related("gallery_images__image")`, pre-generate common renditions, cache rendered card fragments, and consider a CDN/object storage for media.

**Media is streamed through gunicorn in production:**
- Problem: `/media/<path>` is served by `django.views.static.serve` from a 2-worker gunicorn process rather than a web server or WhiteNoise.
- Files: `namolead/urls.py:19-24`, `Dockerfile:18`
- Cause: No nginx/Caddy in compose; media volume is mounted into the app container.
- Impact: Large image/document downloads occupy workers and slow the public site; no HTTP caching/range optimization; 2 workers can be saturated by a handful of slow clients.
- Improvement path: Serve media through nginx/Caddy, WhiteNoise with `WHITENOISE_ROOT`, or object storage (R2/S3); set long cache headers and range support.

**Team photos serve originals instead of sized renditions:**
- Problem: `TeamMember.photo_url` returns `self.photo.file.url`; the team template uses it directly for founder/head/executive avatars.
- Files: `opportunities/models.py:274-278`, `templates/pages/team.html:31-35`, `templates/pages/team.html:90-94`
- Cause: No `{% image %}` rendition in the template for DB-backed photos.
- Impact: Mobile users download 200–350 KB originals for circular thumbnails; slower LCP and more bandwidth on the media volume.
- Improvement path: Render a `fill-...`/`width-...` rendition in the template and add `width`/`height`/`loading="lazy"`.

**Homepage computes multiple overlapping queries per request:**
- Problem: `OpportunityIndexPage.get_context` runs slices for latest, radar, ticker, plus two counts and a category count; `opportunities_list_view` repeats similar work.
- Files: `opportunities/models.py:26-43`, `opportunities/views.py:90-111`
- Cause: No caching and separate querysets for overlapping page lists.
- Impact: At current scale this is small, but every homepage request does 5+ queries and cannot benefit from caching during traffic spikes.
- Improvement path: Cache stats/ticker fragments for a short TTL, reuse one queryset for slices, and add query-count tests for the homepage.

## Fragile Areas

**Production configuration is a matrix of fail-open and fail-closed defaults:**
- Files: `namolead/settings.py:10-12`, `namolead/settings.py:70-72`, `namolead/settings.py:104-116`, `.env.example:1-6`, `docker-compose.yml:4`
- Why fragile: Missing `DEBUG`/`SECRET_KEY`/`IP_HASH_SALT` fails open with insecure defaults; a present-but-empty `DATABASE_URL` fails closed with an opaque error; missing `ALLOWED_HOSTS` fails closed and breaks health checks; `.env` overrides the Dockerfile's safer `DEBUG=False`. There is no startup validation that production has Postgres, a non-default secret, or an allowed host.
- Safe modification: Introduce a `settings_prod.py` or startup checks that assert `not DEBUG`, non-default secrets, non-empty `ALLOWED_HOSTS`, and a non-SQLite `DATABASE_URL` when `DEBUG=False`; document a single canonical env file.
- Test coverage: No tests instantiate production settings; CI runs only `DEBUG=True`/SQLite.

**Deployment starts the new app before migrations finish:**
- Files: `.github/workflows/ci.yml:34-40`, `docker-compose.yml:15-17`
- Why fragile: CI runs `docker compose up -d --build` (gunicorn starts against the old schema), then `docker compose run --rm web python manage.py migrate`, then `sleep 10` and curls. New code can serve 500s during the migration window; if migration fails, the new container is already live. There is no `concurrency` group, so two pushes to `main` can build/migrate/restart concurrently on the same host.
- Safe modification: Run migrations before starting the web container (one-off job), gate on health, add a GitHub Actions `concurrency` group, and fail/rollback automatically.
- Test coverage: None; CI tests do not exercise Docker Compose or Postgres.

**The `media` named volume likely mounts root-owned while gunicorn runs as UID 1001:**
- Files: `Dockerfile:14-15`, `docker-compose.yml:13-14`, `.dockerignore:10`
- Why fragile: `.dockerignore` excludes `media/`, so `/app/media` is absent from the image and is not created/chowned in the Dockerfile. On a fresh host, Docker creates the named volume mountpoint as root; gunicorn runs as `appuser` (UID 1001), so Wagtail image/document uploads and rendition writes can fail with `PermissionError` (HTTP 500) until someone chowns the volume manually. Existing hosts may already have a writable volume, hiding the issue.
- Safe modification: Add `RUN mkdir -p /app/media && chown -R appuser:appuser /app/media` before `USER appuser`, or use an init container/entrypoint that fixes ownership; verify upload + rendition generation on a fresh volume.
- Test coverage: No Docker upload test; unit tests write to the local `media/` as the host user, masking permissions.

**Analytics failure can block the core outbound-application action:**
- Files: `opportunities/views.py:46-63`, `tracking/utils.py:6-10`
- Why fragile: `go_redirect` creates a `ClickEvent` synchronously with no `try/except`; a DB timeout, missing table, or hash/salt error raises 500 before `HttpResponseRedirect(page.apply_url)`. Analytics is best-effort by nature but is on the critical path.
- Safe modification: Wrap event creation in `try/except Exception` with logging, always redirect; optionally queue/batch writes.
- Test coverage: Only the happy path (`tracking/tests.py:40-52`); no DB-failure test.

**Test runs write into the real project media directory:**
- Files: `opportunities/tests.py:4-5`, `opportunities/tests.py:27-30`, `opportunities/tests.py:133-143`, `opportunities/tests.py:195-215`, `media/images/img-1x2_*.png`
- Why fragile: Tests create `WagtailImage` files without overriding `MEDIA_ROOT`; every run leaves new `img-1x2_*` renditions in `media/images/` (observable in the working tree). If tests ever run on a server with the production media volume mounted, they can pollute or overwrite production assets.
- Safe modification: Use `@override_settings(MEDIA_ROOT=tempfile.mkdtemp())` or a dedicated `settings_test.py`; add cleanup.
- Test coverage: The test suite itself is the source; no isolation test.

**Seeding team members is not atomic and mutates its input data:**
- Files: `opportunities/management/commands/seed_team_members.py:233-275`
- Why fragile: The command `pop`s `image_file` from each dict, saves Wagtail images before the `update_or_create`, and runs without a transaction. A failure after an image save leaves an orphaned image and a partial roster; `update_or_create` is keyed on `(name, role)`, so changing someone's role creates a second row instead of updating the first. Duplicate names/roles are not DB-unique.
- Safe modification: Use a transaction, copy dicts instead of mutating, add a uniqueness constraint on a stable key (or use `update_or_create` with a slug), and make the command idempotent/dry-runnable.
- Test coverage: None; `seed_demo` is also untested.

**Production static-file behavior is untested:**
- Files: `namolead/settings.py:89-98`, `Dockerfile:13`, `templates/base.html`, `opportunities/templates/opportunities/opportunity_page.html`
- Why fragile: With `DEBUG=False`, `CompressedManifestStaticFilesStorage` raises `ValueError` when a template references a file missing from `staticfiles.json`; tests run with `DEBUG=True` and use the plain storage, so missing/misnamed static files or a stale manifest only surface in production. A rollback to code with different static hashes can 500 until `collectstatic` regenerates.
- Safe modification: Add a CI job that runs `collectstatic` + `manage.py check`/a smoke test with `DEBUG=False`, and a template test with the manifest storage.
- Test coverage: No test exercises `CompressedManifestStaticFilesStorage`.

**Health endpoint swallows the reason it is degraded:**
- Files: `namolead/views.py:5-15`
- Why fragile: `except Exception` catches every DB error and returns `{"database": "error"}` without logging or exception detail; operators cannot distinguish a transient outage from a misconfiguration/migration problem.
- Safe modification: Log the exception with stack trace (`logger.exception`) while keeping the public response generic; add a readiness check that verifies migrations/schema where appropriate.
- Test coverage: Only the healthy path (`tracking/tests.py:18-23`); no degraded-path assertion.

**No staging environment or production smoke test:**
- Files: `.github/workflows/ci.yml:9-20`, `README.md:19-54`
- Why fragile: Tests run on SQLite with `DEBUG=True` and then deploy directly to the single production EC2 host. Production-only failures (Postgres search semantics, `ALLOWED_HOSTS`, manifest static, volume permissions, TLS/proxy headers) cannot be caught before users see them.
- Safe modification: Add a staging compose stack or ephemeral Postgres service in CI, run `manage.py check --deploy` and a production-settings smoke test, and deploy to staging before production.
- Test coverage: None for production settings/compose/Docker.

## Scaling Limits

**Unbounded tracking tables:**
- Current capacity: `ClickEvent` and `PageView` have timestamp indexes and auto-increment IDs, but no retention job or partitioning; local data volume is still small.
- Limit: Dashboard aggregations and the Python UA loop become slow/OOM as rows grow; disk on the single EC2 instance fills; backups/restores slow down.
- Scaling path: Add retention/archival (e.g. delete/rollup after 90–365 days), store derived device/browser columns, aggregate into daily tables, and index `(opportunity, timestamp)`/`utm_source`.

**Search and directory growth:**
- Current capacity: Full catalog is rendered on `/opportunities/`; live search is capped at 12; no pagination.
- Limit: Hundreds/thousands of live opportunities make the directory page heavy and `icontains`/`%LIKE%` searches slow.
- Scaling path: Add DB full-text/trigram indexes, paginate both server and API, cache counts, and move to Wagtail's search backend.

**Single 2-worker / 512 MB web container:**
- Current capacity: `gunicorn` with 2 workers and a 512 MB memory limit (`docker-compose.yml:8-12`, `Dockerfile:18`).
- Limit: Concurrent image uploads, on-demand renditions, and dashboard aggregation can exhaust memory/CPU; a single EC2 host has no horizontal scaling or failover.
- Scaling path: Increase workers/memory with load tests, pre-generate renditions, move media to object storage/CDN, and separate the analytics workload from the public web tier.

**SQLite fallback is one env mistake away:**
- Current capacity: `settings.py` falls back to `sqlite:///db.sqlite3` when `DATABASE_URL` is absent; the container filesystem is ephemeral.
- Limit: If production omits/misconfigures `DATABASE_URL` (including the blank example value), the app may run on SQLite inside the container; all content/users vanish on rebuild, and the Postgres service sits unused. `db.sqlite3` is also excluded by `.dockerignore`, so a fresh container starts with an empty DB.
- Scaling path: Fail fast when `DEBUG=False` and the DB engine is SQLite; assert Postgres connectivity at startup; add a compose health/readiness check that inspects the actual backend.

**No caching layer:**
- Current capacity: No `CACHES` configuration, no page/fragment cache, no CDN for HTML.
- Limit: Every homepage/search/dashboard request recomputes queries and renditions; traffic spikes hit Postgres and gunicorn directly.
- Scaling path: Add Redis/memcached for stats/search fragments, HTTP cache headers, and a CDN for static/media.

**Email is console-only:**
- Current capacity: Default `EMAIL_BACKEND` prints messages to stdout.
- Limit: Password resets and any future notifications are lost; no delivery monitoring/bounce handling.
- Scaling path: Configure SMTP/API provider, verify domain (SPF/DKIM), and add delivery tests/monitoring.

## Dependencies at Risk

**Wagtail 6.4.x is an old, non-LTS line (current release is 8.1):**
- Risk: Security fixes are no longer guaranteed for 6.4; it also constrains Django/Pillow/Willow and admin APIs. `requirements.txt` pins `wagtail~=6.4`, which allows any 6.x release (only 6.4.x currently exists, but it will never move to 7.x/8.x without a requirements change).
- Files: `requirements.txt:1-2`, `namolead/settings.py:14-36`
- Impact: Unpatched CMS vulnerabilities and a growing upgrade gap; upgrading to Wagtail 7.x/8.x may require template/API/migration changes (e.g. admin/search changes) and should be planned, not rushed.
- Migration plan: Create an upgrade branch, review Wagtail release notes for 7.0→7.2 LTS/8.x, run migrations/tests against Postgres and production settings, then deploy behind a staging check.

**Floating version ranges and no lockfile/hashes:**
- Risk: `Django~=5.2`, `wagtail~=6.4`, and `psycopg[binary]~=3.2` allow new patch/minor resolutions on every build; `uv pip install` runs without `uv.lock` or `--require-hashes`. Docker rebuilds are not reproducible.
- Files: `requirements.txt:1-5`, `requirements.txt:28`, `Dockerfile:3-5`
- Impact: A future patch can silently change behavior or break a deploy; supply-chain compromise of a transitive package is harder to detect.
- Migration plan: Generate and commit a `uv.lock` (or pip-compile lock with hashes), install with `--frozen`/`--require-hashes`, and add Dependabot/Renovate plus `pip-audit` to CI.

**Docker base images and build tool are unpinned:**
- Risk: `python:3.12-slim`, `postgres:16-alpine`, and `pip install uv` (no version) float; a new base image or uv release can change runtime behavior or break the build.
- Files: `Dockerfile:1`, `Dockerfile:3`, `docker-compose.yml:19`
- Impact: "Works today, fails tomorrow" rebuilds; non-reproducible production images.
- Migration plan: Pin image digests or at least patch tags (e.g. `python:3.12.x-slim`), pin the uv version, and rebuild on a schedule with a test gate.

**Third-party JavaScript is not fully pinned:**
- Risk: `tracking/templates/tracking/dashboard.html:277` loads `chart.js` from jsDelivr with no version/SRI; Google Fonts CSS is unversioned.
- Files: `tracking/templates/tracking/dashboard.html:277`, `templates/base.html:11-14`
- Impact: A CDN compromise or major Chart.js release breaks the staff dashboard or executes code in an authenticated session.
- Migration plan: Self-host Chart.js or pin an exact version + SRI; keep FontAwesome version/SRI pinned; add CSP.

**Local Python differs from production/CI:**
- Risk: `.venv` was created with Python 3.14.6 (`/home/pranav/Desktop/Projects/django/.venv/pyvenv.cfg`), while Docker and CI use Python 3.12 (`Dockerfile:1`, `.github/workflows/ci.yml:16`); Wagtail 6.4's supported/tested Python range may not include 3.14.
- Files: `.venv/pyvenv.cfg`, `Dockerfile:1`, `.github/workflows/ci.yml:16`
- Impact: Tests can pass locally on an untested interpreter and behave differently in production; some wheels may be unavailable.
- Migration plan: Standardize on Python 3.12 via `.python-version`/tooling, recreate `.venv`, and add a note to the README.

**No dependency vulnerability scanning or update automation:**
- Risk: There is no `pip-audit`, Dependabot, Renovate, or scheduled rebuild; the pinned set (including an EOL Wagtail) will age silently.
- Files: `.github/workflows/ci.yml:9-20`, `requirements.txt`
- Impact: Known CVEs in Django/Wagtail/Pillow/requests can remain deployed indefinitely.
- Migration plan: Add `pip-audit` to CI, enable Dependabot/Renovate, and schedule monthly dependency/rebuild reviews.

## Missing Critical Features

**Production email delivery and a correct public admin origin:**
- Problem: The console email backend and `WAGTAILADMIN_BASE_URL` default (`http://127.0.0.1:8000`) mean password resets and Wagtail notifications cannot work; `.env.example` does not list the base URL.
- Blocks: Self-service editor account recovery, Wagtail notifications, any future transactional email.
- Fix: Configure SMTP/API credentials and `WAGTAILADMIN_BASE_URL` in production env, add them to the documented required vars, and test a reset in staging.

**TLS termination / HTTPS configuration:**
- Problem: No TLS proxy or certificate automation in the repo; compose publishes plain HTTP on port 80.
- Blocks: Safe admin login, secure cookies, trustworthy analytics referrers, and compliance with basic web-security expectations.
- Fix: Add Caddy/nginx with automatic certificates (or use a platform TLS terminator), enable HTTPS redirect/HSTS/secure cookies/proxy headers, and document the deployment.

**Automated backups in the repository / restore verification:**
- Problem: The README claims a nightly `pg_dump` + media backup to S3 via a server bootstrap script, but no backup script, cron unit, lifecycle policy, or restore test exists in the repo.
- Blocks: Recovering from DB/media loss or a bad migration; proving RPO/RTO.
- Fix: Commit the backup script/systemd timer (without secrets), document S3 lifecycle/retention, and run a scheduled restore drill.

**Abuse protection and admin MFA:**
- Problem: No rate limits on search, tracking, or login; no 2FA; no bot protection.
- Blocks: Reliable analytics, protection against credential stuffing, and resistance to trivial DB-growth/CPU DoS.
- Fix: Add rate limiting (`django-axes`/proxy limits), 2FA for staff, bot filtering on tracking, and endpoint quotas.

**Pagination and complete search results:**
- Problem: The directory renders all live opportunities and the live search caps at 12 with no next page or total count.
- Blocks: Usable browsing as the catalog grows; accurate result counts.
- Fix: Add server-side pagination and a paginated API, with total counts and "load more"/page links.

**CMS-managed events:**
- Problem: `events_view` always passes `"events": []`; `templates/pages/events.html` is static marketing copy.
- Blocks: Editors cannot publish events without code changes, despite the site advertising events/workshops.
- Fix: Add a Wagtail `EventPage`/snippet model with start/end dates, location, registration URL, and an index page; render from the CMS.

**Privacy/retention tooling for analytics data:**
- Problem: No retention policy, deletion command, consent notice, or privacy policy page for the hashed-IP/UA/referrer data.
- Blocks: Compliance with privacy expectations for a student audience; safe long-term growth of the event tables.
- Fix: Publish a privacy note, document purpose/retention, add a scheduled purge/rollup command, and minimize stored fields.

**Production monitoring, error tracking, and request logging:**
- Problem: No `LOGGING` config, no Sentry/error tracker, no gunicorn access log, and the health endpoint swallows exceptions.
- Blocks: Detecting 500s, slow queries, failed uploads, and unhealthy deployments before users report them.
- Fix: Add structured logging (JSON to stdout), gunicorn access/error logs, Sentry or equivalent, uptime checks, and alerting on `/health/`/5xx rates.

**Readiness/migration checks in health and CI:**
- Problem: `/health/` only checks a DB connection; CI does not run `makemigrations --check` or `manage.py check --deploy`.
- Blocks: Catching missing migrations, schema drift, and insecure production settings before deploy.
- Fix: Add `manage.py makemigrations --check --dry-run`, `check --deploy`, and a migration/readiness gate to CI; optionally verify the applied migration set in health.

## Test Coverage Gaps

**Production settings and Postgres behavior are entirely untested:**
- What's not tested: `DEBUG=False`, `ALLOWED_HOSTS`, `CompressedManifestStaticFilesStorage`, `MEDIA` serving, Postgres `icontains`/search semantics, TLS/proxy headers, and `.env` parsing.
- Files: `.github/workflows/ci.yml:18-20`, `namolead/settings.py:10-12`, `namolead/settings.py:89-98`, `namolead/urls.py:19-24`
- Risk: Deployments pass CI but fail at the healthcheck, static rendering, search, or media upload; the `.env.example` SQLite bug is a concrete example.
- Priority: High — add a `settings_prod`/Postgres CI job and a `check --deploy` step.

**Error/degraded paths are untested:**
- What's not tested: `/health/` returning 503 when the DB is down; `go_redirect` behavior when `ClickEvent.objects.create` raises; `pageview` for an unknown slug; DB timeouts during tracking.
- Files: `tracking/tests.py:18-23`, `opportunities/views.py:46-73`, `tracking/views.py:53-167`
- Risk: A tracking outage silently turns every apply link into a 500; health degradation is unverified.
- Priority: High — add mocked DB-failure tests and assert redirects still happen.

**Navigation/metadata URL correctness is not asserted:**
- What's not tested: Breadcrumb targets, category links, absolute `og:image`/`og:url` values, `WAGTAILADMIN_BASE_URL` links.
- Files: `opportunities/tests.py:170-193`, `opportunities/models.py:119-128`, `templates/base.html:22`, `templates/pages/about.html:11`, `templates/pages/team.html:11`
- Risk: The current breadcrumb and OG-image bugs pass CI; social previews and category navigation break unnoticed.
- Priority: Medium — assert parsed URLs start with the request host and point to `/opportunities/`.

**Search edge cases and pagination are untested:**
- What's not tested: >12 matches, total count vs capped count, long query strings, Unicode/case-insensitive search on Postgres, category-only count display, XSS escaping of `q`.
- Files: `opportunities/tests.py:108-127`, `opportunities/views.py:12-42`, `namolead/static/js/live-search.js:85-93`
- Risk: Users see incorrect counts/missing results; a future template change could introduce reflected XSS.
- Priority: Medium — add API tests for total_count/pagination and a long-query test.

**Analytics correctness is only smoke-tested:**
- What's not tested: IST "today" boundary, duplicate-title CTR collision, zero-click opportunities, missing/deleted opportunity references, large UA sets, weekly/hour bucketing across DST-free Asia/Kolkata.
- Files: `tracking/tests.py:66-86`, `tracking/views.py:53-167`
- Risk: Reported CTR/views can be wrong without any failing test.
- Priority: Medium — add fixed-time tests with `freezegun`/`unittest.mock`, duplicate titles, and null FKs.

**Team page partial states are untested:**
- What's not tested: Heads/executives present with no founder, DB member without a photo, `TeamMember.photo_url` with a missing file, mixed fallback/DB data.
- Files: `opportunities/tests.py:279-325`, `opportunities/views.py:136-165`, `templates/pages/team.html:31-35`
- Risk: A partially seeded production roster renders an empty founder spotlight/broken avatar with no test failure.
- Priority: Medium — add a heads-only test and a no-photo test.

**Seed commands and idempotency are untested:**
- What's not tested: `seed_demo` guard behavior, `seed_team_members` reruns, transaction rollback after an image save failure, duplicate names/roles.
- Files: `opportunities/management/commands/seed_demo.py`, `opportunities/management/commands/seed_team_members.py`
- Risk: Seed commands can leave partial/orphaned data or create duplicates; operators run them manually against production-like environments.
- Priority: Medium — add command tests with a temporary media root and transaction assertions.

**Media isolation and Docker integration are untested:**
- What's not tested: Tests write into the real `media/` directory; the `media` volume permissions on a fresh host; uploads/renditions as UID 1001; production media serving.
- Files: `opportunities/tests.py:133-143`, `opportunities/tests.py:195-215`, `docker-compose.yml:13-14`, `Dockerfile:14-15`
- Risk: CI passes while production uploads fail; local media accumulates test artifacts.
- Priority: High — override `MEDIA_ROOT` in tests and add a Docker smoke test that uploads an image as `appuser`.

**Deployment scripts and CI/CD paths are untested:**
- What's not tested: `entrypoint.sh`, `.drone.yml`, Compose service startup/migration ordering, healthcheck Host behavior, rollback commands, backup/restore.
- Files: `entrypoint.sh`, `.drone.yml`, `.github/workflows/ci.yml:22-40`, `docker-compose.yml`
- Risk: The repo currently contains a broken entrypoint and invalid Drone YAML; neither is caught by tests.
- Priority: High — delete or fix the broken scripts and add a shell/YAML lint step plus a compose smoke test.

**No coverage measurement or quality gate:**
- What's not tested: Overall coverage, query counts, performance regressions; tests are copy-coupled to marketing text.
- Files: `opportunities/tests.py:58-68`, `opportunities/tests.py:272-277`, `.github/workflows/ci.yml:18-20`
- Risk: Coverage can regress invisibly; copy edits break tests without indicating a real regression; N+1/performance bugs are not detected.
- Priority: Low–Medium — add `coverage.py` with a threshold, `assertNumQueries` for key pages, and avoid asserting exact marketing copy where the behavior is what matters.

**Time-sensitive test uses `date.today()` in an IST project:**
- What's not tested: Boundary behavior around midnight UTC/IST.
- Files: `opportunities/tests.py:141`, `namolead/settings.py:82`
- Risk: `test_expired_post_is_tagged_not_hidden` can be flaky near midnight depending on the host timezone vs `TIME_ZONE`.
- Priority: Low — use `timezone.localdate()` (as other tests do) and freeze time.

---

*Concerns audit: 2026-12-06*
