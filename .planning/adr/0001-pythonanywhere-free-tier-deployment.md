---
title: "Use PythonAnywhere free tier for no-card deployment"
date: "2026-12-06"
status: "Accepted"
supersedes: []
---

# ADR 0001: Use PythonAnywhere free tier for no-card deployment

## Context

The user explicitly does not want to add payment information. The existing `render.yaml` Blueprint uses paid plans (web $7/mo + Postgres $6/mo + disk $0.25/mo), which triggers a payment prompt on Render and blocks deployment.

## Decision

Add a PythonAnywhere free-tier deployment path as the primary no-card option. Keep the Render Blueprint for when a payment method is available.

### PythonAnywhere free tier constraints (accounts created after Jan 2026):
- **Database:** SQLite only (no MySQL/Postgres on new free accounts)
- **Compute:** 100 CPU seconds/day, 1 web worker
- **Storage:** 512 MiB total (code + SQLite + media + static)
- **Expiry:** Unused web apps expire after 1 month of inactivity
- **Network:** Allowlisted outbound only; `api.brevo.com` and `smtp-relay.brevo.com` are allowlisted
- **Custom domains:** Supported on free tier
- **HTTPS:** Free certs via Let's Encrypt, "Force HTTPS" toggle in UI

### Code changes for PythonAnywhere:
1. `settings.py`: `PYTHONANYWHERE_HOST` env var → auto-added to `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `WAGTAILADMIN_BASE_URL`; SQLite timeout 20s for writer locks
2. `requirements.txt`: add `django-anymail[brevo]~=14.0` for Brevo HTTPS API (avoids SMTP port issues)
3. `deploy/pythonanywhere_wsgi.py`: WSGI template for PythonAnywhere Web tab (platform ignores `namolead/wsgi.py`)
4. `deploy/pythonanywhere.env.example`: free-tier env template with Anymail config
5. `.env.example`: documents PythonAnywhere + Anymail options
6. `README.md`: documents free PythonAnywhere path with limits; keeps Render as paid alternative

### Email on PythonAnywhere free:
- SMTP blocked on free accounts
- Use Brevo HTTPS API via `anymail.backends.brevo.EmailBackend` (`api.brevo.com` is allowlisted)
- Requires Brevo API v3 key + verified sender address
- Fallback: console backend (unlock links only in server log)

## Consequences

### Positive
- Zero cost, no payment method required
- Django/Wagtail runs natively (no Docker, no container build)
- Custom domain supported
- Brevo API works for transactional email

### Negative
- SQLite only — no Postgres features, no concurrent writers, 512 MiB cap includes DB
- 100 CPU seconds/day — not suitable for production traffic
- 1 web worker — no concurrency
- 1-month inactivity expiry — must visit or ping monthly to keep alive
- No managed backups — manual `db.sqlite3` + `media/` downloads
- No Shell/SSH on free tier — all management via web console or scheduled tasks (paid only)

## Alternatives Considered

| Option | Card? | Database | Media | Email | Effort |
|--------|-------|----------|-------|-------|--------|
| PythonAnywhere free | No | SQLite | Local (ephemeral) | Anymail/Brevo API | Low |
| Render free web + free Postgres | No | Postgres (30-day expiry) | Ephemeral | Blocked (SMTP) | Low |
| Render free + Neon free Postgres | No | Neon Postgres (permanent free) | External (R2/Cloudinary) | Anymail/Brevo API | Medium |
| Self-host + Cloudflare Tunnel | No | Postgres (local) | Local (persistent) | Anymail/Brevo API | High (always-on machine) |

## Related

- SPEC: `.planning/spec/2026-08-02-namolead-design.md` (Ops section)
- PLAN: `.planning/plan/2026-08-02-namolead-mvp.md` Task 5 (deployment artifacts)
- Branch: `pythonanywhere-setup` (CI passing, PR #6)