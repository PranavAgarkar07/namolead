# Codebase Structure

**Analysis Date:** 2026-12-06

## Directory Layout

```text
namolead-project/
├── manage.py                         # Django CLI entrypoint
├── requirements.txt                  # Pinned Python dependencies
├── README.md                         # Setup, deploy, backup, rollback notes
├── Dockerfile                        # Multi-stage Python 3.12 image, gunicorn
├── docker-compose.yml                # web + postgres services, media/pgdata volumes
├── entrypoint.sh                     # Pull, migrate, collectstatic, compose up, health check
├── .drone.yml                        # Alternative Drone SSH deploy pipeline
├── .env.example                      # Documented env vars (no secrets)
├── .github/workflows/ci.yml          # Test on PR/push, SSH deploy on main
├── .gitignore                        # Ignores .venv, db.sqlite3, .env, staticfiles/, media/
├── namolead/                         # Django project package
│   ├── settings.py                   # Env, apps, middleware, DB, static/media, email
│   ├── urls.py                       # Root URL conf; Wagtail catch-all last
│   ├── views.py                      # /health/ JSON probe
│   ├── wsgi.py                       # WSGI entrypoint (gunicorn target)
│   ├── asgi.py                       # ASGI entrypoint (unused by deploy)
│   └── static/                       # Source static assets
│       ├── css/tokens.css            # Full design system + GOV.UK aliases
│       ├── js/immersive.js           # Nav shadow, mobile drawer, reveal effects
│       ├── js/lightbox.js            # Accessible image lightbox with gallery nav
│       ├── js/live-search.js         # Debounced fetch of /api/search/ fragments
│       └── img/                      # Logo, favicons, OG cover, team portraits
├── opportunities/                    # CMS content + public page app
│   ├── models.py                     # Wagtail pages, gallery orderable, TeamMember snippet
│   ├── views.py                      # Search API, go redirect, beacon, directory, about, team, events
│   ├── urls.py                       # App routes (namespaced "opportunities")
│   ├── admin.py                      # TeamMember Django admin with photo preview
│   ├── apps.py                       # OpportunitiesConfig
│   ├── tests.py                      # 23 page/view/search tests
│   ├── templatetags/opp_tags.py      # days_left filter
│   ├── management/commands/
│   │   ├── seed_demo.py              # SEED_DEMO=1 guarded demo content
│   │   └── seed_team_members.py      # 16-member team + Wagtail image seeding
│   ├── migrations/                   # 0001–0007, including removed AlertSignup/is_exclusive
│   └── templates/opportunities/
│       ├── opportunity_index_page.html  # Wagtail home page template
│       ├── opportunity_page.html        # Detail page, OG tags, sticky apply bar
│       └── _post_body.html              # Shared detail body, gallery, beacon, CTAs
├── tracking/                         # First-party telemetry app
│   ├── models.py                     # ClickEvent, PageView
│   ├── views.py                      # Staff analytics dashboard + UA helpers
│   ├── urls.py                       # /analytics/
│   ├── utils.py                      # Salted SHA-256 IP hashing
│   ├── admin.py                      # Empty (no admin registration)
│   ├── apps.py                       # TrackingConfig
│   ├── tests.py                      # 8 health/tracking/analytics tests
│   ├── migrations/                   # 0001–0003, including removed Unlock
│   └── templates/tracking/dashboard.html  # KPI grid, 4 Chart.js charts, table, CSV
├── templates/                        # Global Django templates
│   ├── base.html                     # Shell: head/OG, nav, phase banner, messages, footer
│   ├── components/                   # Reusable partials
│   │   ├── nav.html                  # Header + service nav + mobile toggle
│   │   ├── breadcrumbs.html          # Visible breadcrumbs + BreadcrumbList JSON-LD
│   │   ├── card.html                 # Opportunity card used by both listings
│   │   ├── empty-state.html          # No-results block
│   │   ├── message.html              # Django messages to GOV.UK error/success
│   │   ├── phase-banner.html         # Beta banner
│   │   └── brand.html, button.html, hero.html,
│   │       section-heading.html, stat-card.html, ticker.html  # currently unused
│   └── pages/                        # Plain-view page templates
│       ├── opportunities.html        # Full directory with search + filters
│       ├── about.html                # Mission, FAQ, contact CTAs
│       ├── team.html                 # Founder spotlight + tier grids
│       └── events.html               # Coming-soon event programme
├── staticfiles/                      # collectstatic output (generated, gitignored)
├── media/                            # Uploaded Wagtail images (runtime, gitignored)
├── docs/superpowers/                 # Design spec and implementation plan (historical)
│   ├── specs/2026-08-02-namolead-design.md
│   └── plans/2026-08-02-namolead-mvp.md
├── .agents/skills/ui-ux-pro-max/     # Local UI/UX skill data (gitignored, untracked)
├── .planning/codebase/               # Generated codebase maps (this directory)
└── .venv/                            # Local virtualenv (gitignored)
```

## Directory Purposes

**`namolead/`:**
- Purpose: Django project configuration and source static assets.
- Contains: Settings, root URL conf, WSGI/ASGI, health view, `static/`.
- Key files: `namolead/settings.py`, `namolead/urls.py`, `namolead/views.py`, `namolead/static/css/tokens.css`.

**`opportunities/`:**
- Purpose: Owns all CMS content models and all public-facing non-Wagtail pages.
- Contains: Wagtail page models, snippet, views, URLs, admin, template tags, management commands, migrations, page templates, tests.
- Key files: `opportunities/models.py`, `opportunities/views.py`, `opportunities/urls.py`, `opportunities/templatetags/opp_tags.py`.

**`tracking/`:**
- Purpose: Owns append-only telemetry and staff analytics.
- Contains: Event models, dashboard view, hashing util, URL, dashboard template, tests.
- Key files: `tracking/models.py`, `tracking/views.py`, `tracking/utils.py`, `tracking/templates/tracking/dashboard.html`.

**`templates/`:**
- Purpose: Global template root configured via `TEMPLATES["DIRS"]`; holds the shared shell and plain-page views.
- Contains: `base.html`, reusable components, page templates.
- Key files: `templates/base.html`, `templates/components/card.html`, `templates/components/breadcrumbs.html`.

**`namolead/static/`:**
- Purpose: Source static files collected by `collectstatic`.
- Contains: One CSS file (`tokens.css`), three JS modules, brand/team images.
- Key files: `namolead/static/css/tokens.css`, `namolead/static/js/live-search.js`.

**`staticfiles/`:**
- Purpose: Generated `collectstatic` target (`STATIC_ROOT`); also contains Wagtail/admin assets.
- Contains: Copied app/static assets plus `admin/`, `wagtailadmin/`, `wagtailimages/`, etc.
- Generated: Yes. Committed: No (gitignored). Never edit by hand.

**`media/`:**
- Purpose: Runtime storage for Wagtail image uploads and renditions.
- Contains: `original_images/` and `images/`.
- Generated: Yes. Committed: No (gitignored). Persisted via the compose `media` volume in production.

**`docs/superpowers/`:**
- Purpose: Historical design spec and MVP implementation plan.
- Contains: Two Markdown documents describing the original scope.
- Note: Predates later feature removals; not a current source of truth. Listed in `.gitignore` (`docs/`) but files are tracked.

**`.agents/skills/`:**
- Purpose: Local project skill (`ui-ux-pro-max`) with design/UX datasets.
- Contains: `SKILL.md` plus CSV/JSON data and per-stack data.
- Generated: No. Committed: No (gitignored, local tooling only).

## Key File Locations

**Entry Points:**
- `manage.py`: Django CLI (`runserver`, `migrate`, `test`, `collectstatic`).
- `namolead/wsgi.py`: Gunicorn target used by `Dockerfile` (`gunicorn namolead.wsgi`).
- `namolead/asgi.py`: ASGI callable (available, not used in deploy).
- `namolead/urls.py`: Request routing root.
- `opportunities/management/commands/seed_demo.py`: Creates root page + demo posts.
- `opportunities/management/commands/seed_team_members.py`: Seeds team snippets and images.

**Configuration:**
- `namolead/settings.py`: All runtime configuration via `django-environ`; env read from `.env` at project root.
- `requirements.txt`: Django ~=5.2, Wagtail ~=6.4, gunicorn, whitenoise, psycopg, pinned transitive deps.
- `.env.example`: Documents required variables without values.
- `Dockerfile`, `docker-compose.yml`: Production image and service topology.
- `.github/workflows/ci.yml`: `manage.py check` + `manage.py test`, then SSH deploy.
- `.drone.yml`: Alternate deploy pipeline.
- `entrypoint.sh`: Server-side deploy script.

**Core Logic:**
- `opportunities/models.py`: Page tree, category enum, gallery, team snippet.
- `opportunities/views.py`: All public functional views and search API.
- `tracking/models.py`: Event schema.
- `tracking/views.py`: Analytics aggregation and UA classification.
- `tracking/utils.py`: IP hashing.
- `opportunities/templatetags/opp_tags.py`: `days_left` filter.

**Presentation:**
- `templates/base.html`: Global shell with OG defaults, nav, footer, JS includes.
- `templates/components/`: Shared partials (`card`, `breadcrumbs`, `nav`, `empty-state`, `message`, `phase-banner`).
- `opportunities/templates/opportunities/`: Wagtail page templates.
- `templates/pages/`: Plain-view templates.
- `tracking/templates/tracking/dashboard.html`: Analytics UI with embedded Chart.js.
- `namolead/static/css/tokens.css`: Design tokens and component classes.
- `namolead/static/js/`: Vanilla ES modules.

**Testing:**
- `opportunities/tests.py`: 23 tests covering listings, search, detail rendering, expiry, portraits, branding, team, and static pages.
- `tracking/tests.py`: 8 tests covering health, click logging, source fallback, beacon, staff gating, dashboard ranges.

## Naming Conventions

**Files:**
- Python modules: `snake_case.py` (`models.py`, `views.py`, `opp_tags.py`, `seed_team_members.py`).
- Templates: `snake_case.html`; Wagtail page templates follow `<app_label>/<model_name_snake>.html` (`opportunities/templates/opportunities/opportunity_index_page.html`).
- Partial templates: leading underscore for non-page fragments (`_post_body.html`); descriptive kebab/single-word names for shared components (`empty-state.html`, `phase-banner.html`).
- JavaScript: `kebab-case.js` (`live-search.js`, `lightbox.js`, `immersive.js`).
- CSS: one global `tokens.css`; no per-page CSS files.
- Migrations: Django-generated `NNNN_description.py` (`0007_teammember_email_teammember_portfolio_url_and_more.py`).
- Management commands: command name matches the module (`seed_demo.py` → `manage.py seed_demo`).

**Directories:**
- Django app labels: lowercase plural (`opportunities`, `tracking`).
- Template namespacing: one directory per app under that app's `templates/` (`opportunities/templates/opportunities/`, `tracking/templates/tracking/`).
- Global templates split by role: `templates/components/` for partials, `templates/pages/` for full plain pages.
- Static assets split by type: `static/css/`, `static/js/`, `static/img/`, with `static/img/team/` for portraits.

**Python symbols:**
- Models: `PascalCase` (`OpportunityIndexPage`, `OpportunityPage`, `OpportunityGalleryImage`, `TeamMember`, `ClickEvent`, `PageView`).
- Enums: `Category` and nested `TeamMember.Tier`, both `TextChoices`.
- Views: `snake_case` with `_view` suffix for full pages (`opportunities_list_view`, `about_view`, `team_view`, `events_view`) and verb names for endpoints (`search_posts`, `go_redirect`, `pageview`, `health`).
- URL names: lowercase, namespaced (`opportunities:go`, `opportunities:pageview`, `opportunities:search_posts`, `tracking:analytics`).
- Private helpers: leading underscore (`_member_dict`, `_detect_device`, `_detect_browser`).
- Template filters: lowercase with underscores (`days_left`).

**HTML/CSS:**
- Brand-specific classes: `nlc-*` BEM-style (`nlc-card`, `nlc-stat`, `nlc-filter-tag`, `nlc-hero__title`).
- GOV.UK classes used directly for structure (`govuk-grid-row`, `govuk-heading-l`, `govuk-button`, `govuk-tag`).
- CSS custom properties: `--kebab-case` tokens (`--ink`, `--surface-3`, `--govuk-brand`).

## Where to Add New Code

**New Wagtail page type (e.g., an Events page):**
- Model: add a `Page` subclass in `opportunities/models.py` with `parent_page_types`/`subpage_types`, fields, and `content_panels`.
- Template: create `opportunities/templates/opportunities/<model_name_snake>.html` extending `templates/base.html`.
- Migration: run `python manage.py makemigrations opportunities && python manage.py migrate`.
- Admin exposure: Wagtail picks it up automatically; no `admin.py` registration needed.
- Tests: add to `opportunities/tests.py` using the `seed_site()` / `publish()` helpers at the top of that file.

**New plain public page:**
- View: add a function to `opportunities/views.py`; build breadcrumbs in context (see `opportunities/views.py:115-127`).
- Route: add `path("<name>/", views.<name>_view, name="<name>")` to `opportunities/urls.py`; it is namespaced as `opportunities:<name>`.
- Template: create `templates/pages/<name>.html` extending `templates/base.html`.
- Navigation: add the link to `templates/components/nav.html` and `templates/base.html` footer.

**New tracking event or field:**
- Model: add to `tracking/models.py`; reference opportunities with the string `"opportunities.OpportunityPage"`, not an import.
- Migration: `python manage.py makemigrations tracking`.
- Write path: record via `tracking.utils.hash_ip(request)` and create in the relevant view in `opportunities/views.py` (or a new endpoint in `tracking/views.py` plus a route in `tracking/urls.py`).
- Admin browsing: register in `tracking/admin.py` if staff need raw records (currently empty).
- Dashboard: add aggregates in `tracking/views.py` and a metric/chart in `tracking/templates/tracking/dashboard.html`.

**New reusable UI component:**
- Template: create `templates/components/<name>.html` with explicit context variables, then include with `{% include "components/<name>.html" with ... %}`.
- Styles: add `nlc-*` classes and tokens to `namolead/static/css/tokens.css`; avoid new inline styles.
- Note: `brand.html`, `button.html`, `hero.html`, `section-heading.html`, `stat-card.html`, and `ticker.html` exist but are unused — prefer wiring one of these over duplicating markup.

**New JavaScript behaviour:**
- File: add an ES module under `namolead/static/js/<name>.js` and load it in `templates/base.html` (`extra_js` block) or a page template's `{% block extra_js %}` with `<script type="module" defer>`.
- Pattern: guard all DOM queries (`if (!element) return;`) and use `AbortController` for fetch, following `live-search.js`.

**New management command:**
- File: `opportunities/management/commands/<command_name>.py` subclassing `BaseCommand`.
- Guard destructive/seed commands with an environment variable check (see `seed_demo.py:11-14`) and make them idempotent (`update_or_create` or existence checks).

**Tests:**
- Add to the owning app's `tests.py` (`opportunities/tests.py` or `tracking/tests.py`); there is no separate `tests/` package.
- Reuse `seed_site()` and `publish()` helpers in `opportunities/tests.py` and `tracking/tests.py`; use `make_png()` for image-rendition tests.
- Run with `python manage.py test` (CI runs `python manage.py check` first).

**New static assets:**
- Place under `namolead/static/{css,js,img}/`; reference with `{% static 'path' %}`. Never place source assets in `staticfiles/`.

## Special Directories

**`staticfiles/`:**
- Purpose: `collectstatic` output, including copied `namolead/static/` and all Wagtail/admin assets (849 files currently).
- Generated: Yes (`python manage.py collectstatic`).
- Committed: No; ignored by `.gitignore` and rebuilt in `Dockerfile` and CI deploy.

**`media/`:**
- Purpose: Runtime Wagtail uploads and renditions.
- Generated: Yes (by editors and image renditions).
- Committed: No; mounted as a named volume in `docker-compose.yml` and backed up per README.

**`.planning/codebase/`:**
- Purpose: Generated architecture/structure maps for planning agents.
- Generated: Yes (by this mapper). Committed: Typically yes as project metadata.

**`docs/superpowers/`:**
- Purpose: Historical spec and plan.
- Generated: No. Committed: Tracked, despite `docs/` appearing in `.gitignore`.

**`.agents/` and `.superpowers/`:**
- Purpose: Local tooling/skill data and SDD workspace.
- Generated: No. Committed: No (listed in `.gitignore`).

**`.venv/`:**
- Purpose: Local Python virtual environment.
- Generated: Yes. Committed: No.

---

*Structure analysis: 2026-12-06*
