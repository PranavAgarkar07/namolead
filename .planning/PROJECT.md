# NamoLead Opportunities Platform

## Project Overview

A Wagtail CMS site where non-technical editors publish career opportunities (image + paragraph + apply link), visitors' outbound clicks and page views are tracked, exclusive posts unlock behind an Instagram-follow soft gate, and staff see a Chart.js analytics dashboard.

**Origin:** Migrated from a WhatsApp-only funnel to a searchable, SEO-indexed website.

## Tech Stack

- **Framework:** Django ~5.2 (LTS), Wagtail ~6.4 (LTS)
- **Apps:** `opportunities` (CMS content, public views), `tracking` (event models, analytics)
- **Frontend:** Server-rendered Wagtail templates + Tailwind CSS (CDN) + Chart.js (CDN)
- **Database:** SQLite (dev), PostgreSQL (prod via `DATABASE_URL`)
- **Static/Media:** WhiteNoise for static, local filesystem for media (R2 deferred)
- **Deployment:** Docker + docker-compose (EC2 free tier, Railway, or Render paid)
- **No-card free option:** PythonAnywhere free tier (SQLite, 100 CPU sec/day, 512 MiB, 1 worker, 1-month expiry)

## Key Design Decisions (from SPEC)

1. **Two-app split:** `opportunities` (read-mostly CMS) and `tracking` (write-mostly events) scale independently; cross-app FKs use string refs.
2. **Simple Post model:** plain fields only — featured image, short description, apply URL, category, organization, is_exclusive. No StreamField.
3. **Soft exclusivity gate:** Instagram follow (self-asserted) + email capture → session flag unlocks apply button. No OAuth, no accounts.
4. **Tracking first-class:** `/go/<slug>/` redirect logs ClickEvent; 1×1 beacon at `/track/view/<slug>/` logs PageView; `/unlock/<slug>/` logs Unlock.
5. **Privacy:** raw IPs never stored — only `sha256(IP_HASH_SALT + ":" + ip)`.
6. **Staff-only analytics:** `/analytics/` behind `staff_member_required`, reuses Wagtail admin login.
7. **Deferred for MVP:** deadlines/countdowns, auto-archiving, Django-Q2/Redis, DRF API, WhatsApp bot, R2, eligibility filtering.

## Current State

- **Codebase mapped:** 7 documents in `.planning/codebase/` (ARCHITECTURE, CONCERNS, CONVENTIONS, INTEGRATIONS, STACK, STRUCTURE, TESTING)
- **SPEC ingested:** `.planning/spec/2026-08-02-namolead-design.md`
- **PLAN ingested:** `.planning/plan/2026-08-02-namolead-mvp.md` (5 tasks, ~11 tests total)
- **Repo:** `PranavAgarkar07/namolead` (unarchived, writable)
- **CI:** GitHub Actions on `main` and PRs — Python 3.12, `python manage.py check`, `python manage.py test`
- **Deploy branches:**
  - `main`: Render Blueprint (paid, requires card) — `render.yaml` defines Docker web + Postgres + 1 GB disk
  - `pythonanywhere-setup`: PythonAnywhere free tier (no card) — settings, Anymail/Brevo, WSGI template, docs

## Open Questions / Risks

1. **Production database access:** The old EC2 instance (`13.207.243.149`) is inaccessible from the local AWS account (724822233696). Owner account unknown. SSH key exists at `~/.ssh/namolead.pem`. Production data lives there / its S3 backups.
2. **Domain:** `namolead.in` is unregistered. Free deploys only get `*.pythonanywhere.com` or `*.onrender.com`.
3. **Email on PythonAnywhere free:** SMTP blocked, but `api.brevo.com` allowlisted. Uses Anymail Brevo HTTPS API backend. Requires Brevo API key + verified sender.
4. **CI passes** on `pythonanywhere-setup` branch (run 47633011378 — 31 tests pass).
5. **No Docker locally** — CI is the reliable test path.
6. **Local venv broken** — Python 3.15 with 3.14 packages, missing Pillow/django.

## Immediate Next Steps

1. Merge `pythonanywhere-setup` to `main` after review, or keep as alternative deploy path.
2. Register `namolead.in` if custom domain needed.
3. Recover production data when owner AWS account is identified.
4. Execute MVP plan tasks (currently all 5 tasks are pending — codebase exists but was not built from this plan).