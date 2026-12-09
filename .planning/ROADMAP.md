# Roadmap — NamoLead Opportunities

## Milestone 1: MVP (current)

**Target:** A working Wagtail site with opportunities CMS, click/view tracking, Instagram-follow soft gate, and staff analytics dashboard. All 11 tests passing. Deployable to PythonAnywhere free tier (no card) or Render (paid).

### Phase 1: Scaffold & CMS Models
**Source:** `.planning/plan/2026-08-02-namolead-mvp.md` Task 1–2  
**Goal:** Django + Wagtail project scaffolded, `OpportunityIndexPage` and `OpportunityPage` models with Wagtail admin, templates rendering, idempotent `seed_demo` command. Tests: 3 passing.

**Requirements covered:**
- Project structure, settings, urls, gitignore, env.example
- Wagtail Page models with category, organization, short_description, featured_image, apply_url, is_exclusive
- Index page with category filter, detail page with beacon
- Tailwind + Wagtail image tags in templates
- Seed command (idempotent, creates index + 2 demo posts)

**Verification:**
- `python manage.py check` — no issues
- `python manage.py test opportunities` — 3 tests pass
- `python manage.py seed_demo` twice — second prints "Already seeded."

---

### Phase 2: Tracking, Redirects, Soft Gate
**Source:** `.planning/plan/2026-08-02-namolead-mvp.md` Task 3  
**Goal:** `ClickEvent`, `PageView`, `Unlock` models; `hash_ip` utility; `/go/<slug>/` redirect (logs + 302 + source validation + 404); `/track/view/<slug>/` beacon; `/unlock/<slug>/` gate (valid email → Unlock row + session flag; invalid → error). Tests: 7 new passing (10 total).

**Requirements covered:**
- Cross-app FKs via string refs (`'opportunities.OpportunityPage'`)
- IP hashing with `IP_HASH_SALT`, missing IP → empty string
- Source validation: whatsapp/instagram/direct, fallback to direct
- Session flag `unlocked_<pk>` controls button visibility
- Email validation via Django's `validate_email`

**Verification:**
- `python manage.py test tracking` — 7 tests pass
- `python manage.py test` — 10 tests pass

---

### Phase 3: Analytics Dashboard
**Source:** `.planning/plan/2026-08-02-namolead-mvp.md` Task 4  
**Goal:** Staff-only `/analytics/` dashboard with Chart.js (bar: clicks/post, pie: traffic source, line: clicks/week) + per-post table. Context: totals (clicks, views, unlocks, CTR), per_post, per_category, by_source, weekly. Tests: 1 new passing (11 total).

**Requirements covered:**
- `staff_member_required` decorator, reuses Wagtail admin login (`LOGIN_URL = '/admin/login/'`)
- Aggregations via Django ORM (`Count`, `TruncWeek`)
- Data passed to template via `json_script` tags
- Chart.js from CDN, no build step

**Verification:**
- `python manage.py test` — 11 tests pass
- Staff user sees charts + table; non-staff redirected to login

---

### Phase 4: Deployment Artifacts & Polish
**Source:** `.planning/plan/2026-08-02-namolead-mvp.md` Task 5  
**Goal:** `Dockerfile`, `docker-compose.yml` (web + postgres), updated `README.md` with both PythonAnywhere (free) and Render (paid) paths. `python manage.py check --deploy` clean, `collectstatic` works.

**Requirements covered:**
- Multi-stage not needed; single `python:3.12-slim` image
- `docker-compose.yml` with named volumes (pgdata, static, media)
- README documents local dev, PythonAnywhere free (SQLite, limits), Render paid (Postgres, disk)
- Deploy env vars documented in `.env.example`

**Verification:**
- `python manage.py check --deploy` — no errors
- `python manage.py collectstatic --noinput` — staticfiles populated
- `docker compose config` — valid (if Docker available)
- Full test suite: 11 pass

---

## Milestone 2: Production Hardening (future)

### Phase 5: Custom Domain & HTTPS
- Register `namolead.in`
- Configure DNS → platform (PythonAnywhere / Render)
- Set `WAGTAILADMIN_BASE_URL=https://namolead.in`
- Force HTTPS (platform or Caddy)

### Phase 6: Production Data Migration
- Identify owner AWS account for EC2 `13.207.243.149`
- `pg_dump` + media tar from old server / S3
- Restore into Render Postgres or new Postgres
- Verify Wagtail admin content + images

### Phase 7: Observability & Backups
- Health endpoint `/health/` (already exists) → platform monitoring
- Nightly `pg_dump` + media backup to S3/R2
- Error logging (Sentry or platform logs)
- Uptime monitoring

### Phase 8: Enhancements (post-MVP)
- Deadlines/countdowns on posts
- Auto-archive expired posts (Django-Q2 + Redis)
- DRF API for external consumers
- WhatsApp bot webhook endpoint
- R2 object storage via django-storages
- Eligibility filtering (location, degree, etc.)

---

## Success Criteria for Milestone 1

| Criterion | Target |
|-----------|--------|
| All tests pass | 11/11 |
| `python manage.py check` | 0 issues |
| `python manage.py check --deploy` | 0 errors |
| Seed command idempotent | Yes |
| PythonAnywhere free deploy works | Verified manually |
| Render Blueprint deploys (if card added) | Verified manually |
| No raw IPs in DB | Verified by schema |
| Staff-only analytics | Verified by test |
| Cross-app FKs use string refs | Verified by code review |