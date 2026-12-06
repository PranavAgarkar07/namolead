<!-- refreshed: 2026-12-06 -->
# Architecture

**Analysis Date:** 2026-12-06

## System Overview

```text
┌─────────────────────────────────────────────────────────────────────────────┐
│                         Browser / HTTP Client                                │
└───────────────┬──────────────────────────┬──────────────────┬───────────────┘
                │                          │                  │
                ▼                          ▼                  ▼
┌──────────────────────────┐  ┌──────────────────────┐  ┌──────────────────────┐
│  Wagtail page serving    │  │  Plain Django views  │  │  Telemetry endpoints │
│  `/`, `/<slug>/`         │  │  `/opportunities/`   │  │  `/go/<slug>/`       │
│  `opportunities/models`  │  │  `/about/`, `/team/` │  │  `/track/view/<slug>/`│
│  via `wagtail_urls`      │  │  `/events/`          │  │  `/analytics/`       │
└────────────┬─────────────┘  └──────────┬───────────┘  └──────────┬───────────┘
             │                           │                         │
             ▼                           ▼                         ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│         Shared presentation layer: `templates/base.html` + components       │
│         `templates/components/*.html`, `templates/pages/*.html`,             │
│         `opportunities/templates/opportunities/*.html`                       │
│         GOV.UK markup + `namolead/static/css/tokens.css`                     │
└───────────────────────────────────┬─────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  Data layer                                                                  │
│  Wagtail page tree: OpportunityIndexPage → OpportunityPage                  │
│  Snippets: TeamMember                                                        │
│  Events: tracking.ClickEvent, tracking.PageView                              │
│  DB via `DATABASE_URL` (SQLite dev / Postgres prod). Media on filesystem.    │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Component Responsibilities

| Component | Responsibility | File |
|-----------|----------------|------|
| Project settings | Env loading, apps, middleware, static/media, email, Wagtail config | `namolead/settings.py` |
| Root URL conf | Route ordering across health, admins, apps, Wagtail catch-all | `namolead/urls.py` |
| WSGI/ASGI entry | Production (gunicorn) and async entrypoints | `namolead/wsgi.py`, `namolead/asgi.py` |
| Health view | DB liveness probe returning 200/503 JSON | `namolead/views.py` |
| CMS page models | Wagtail page hierarchy, category enum, gallery, team snippet | `opportunities/models.py` |
| Public/functional views | Search API, tracked redirect, beacon, directory, about, team, events | `opportunities/views.py` |
| App routes | Public app URL patterns | `opportunities/urls.py` |
| Template filter | `days_left` deadline countdown filter | `opportunities/templatetags/opp_tags.py` |
| Django admin | Staff CRUD for `TeamMember` | `opportunities/admin.py` |
| Seed commands | Demo content and team roster seeding | `opportunities/management/commands/seed_demo.py`, `seed_team_members.py` |
| Tracking models | ClickEvent and PageView event records | `tracking/models.py` |
| Tracking views | Staff analytics dashboard with in-view aggregation | `tracking/views.py` |
| Tracking utilities | Salted SHA-256 IP hashing | `tracking/utils.py` |
| Tracking routes | `/analytics/` | `tracking/urls.py` |
| Base layout | Page shell, nav, phase banner, messages, footer, JS includes | `templates/base.html` |
| Shared partials | Card, breadcrumbs, nav, empty state, message, phase banner | `templates/components/` |
| Static assets | Design tokens, immersive/lightbox/live-search JS, images | `namolead/static/` |
| Deployment | Dockerfile, compose, CI/CD, deploy entrypoint | `Dockerfile`, `docker-compose.yml`, `.github/workflows/ci.yml`, `entrypoint.sh` |

## Pattern Overview

**Overall:** Hybrid Wagtail CMS + conventional Django MVT, server-rendered with progressive-enhancement JavaScript.

**Key Characteristics:**
- Content is modelled as Wagtail `Page` subclasses (`opportunities/models.py`), not as plain Django models, so editors publish through `/admin/` with revisions, scheduling, slugs, and image renditions.
- Non-CMS pages (`/opportunities/`, `/about/`, `/team/`, `/events/`) are ordinary Django function views rendering global templates under `templates/pages/`.
- Outbound application links never render `apply_url` directly; every apply action routes through `/go/<slug>/` for click telemetry (`opportunities/templates/opportunities/_post_body.html:2`).
- Telemetry is first-party: two append-only event tables and hashed IPs, no third-party analytics.
- No REST/GraphQL API. The only JSON surface is `GET /api/search/` returning rendered HTML card fragments (`opportunities/views.py:15`).
- Cross-app direction is `opportunities` → `tracking` only; `tracking` references opportunities by string FK `"opportunities.OpportunityPage"` to avoid import cycles.

## Layers

**Routing layer:**
- Purpose: Resolve every request to either a Wagtail page, a Django view, or an admin surface.
- Location: `namolead/urls.py`, `opportunities/urls.py`, `tracking/urls.py`
- Contains: `path()` declarations and namespaced includes (`opportunities`, `tracking`).
- Depends on: View functions and Wagtail URL modules.
- Used by: Django URL resolver.
- Ordering constraint: specific prefixes (`health/`, `django-admin/`, `admin/`, app routes) are declared before the Wagtail catch-all `path("", include(wagtail_urls))` at `namolead/urls.py:26`.

**View layer:**
- Purpose: Build context and render responses.
- Location: `opportunities/views.py`, `tracking/views.py`, `namolead/views.py`, plus `get_context()` on page models in `opportunities/models.py`.
- Contains: Function-based views, `Page.get_context()` overrides, `@staff_member_required` on the dashboard.
- Depends on: Models and templates.
- Used by: URL confs and Wagtail's page-serving pipeline.

**Model/domain layer:**
- Purpose: Persist content and events.
- Location: `opportunities/models.py`, `tracking/models.py`
- Contains: Wagtail pages (`OpportunityIndexPage`, `OpportunityPage`), an `Orderable` gallery child (`OpportunityGalleryImage`), a registered snippet (`TeamMember`), and event tables (`ClickEvent`, `PageView`).
- Depends on: Wagtail core/images/snippets and `modelcluster`.
- Used by: Views, templates, admin, management commands.

**Presentation layer:**
- Purpose: Render semantic GOV.UK-styled HTML.
- Location: `templates/` (global), `opportunities/templates/` (Wagtail page templates), `tracking/templates/` (dashboard).
- Contains: `base.html`, shared components, page templates, JSON-LD breadcrumbs, OG tags.
- Depends on: Context supplied by views and page models; `{% static %}` assets.
- Used by: All HTML responses.

**Static/asset layer:**
- Purpose: Ship CSS/JS/images.
- Location: `namolead/static/` (source), `staticfiles/` (collected output, generated).
- Contains: `tokens.css` design system, `immersive.js`, `lightbox.js`, `live-search.js`, brand/team imagery.
- Depends on: WhiteNoise in production.
- Used by: Templates via `{% static %}`.

## Data Flow

### Home Page (`/`)

1. Request hits `namolead/urls.py`; no earlier pattern matches, so it falls through to the Wagtail include (`namolead/urls.py:26`).
2. Wagtail resolves the site root to `OpportunityIndexPage` (set by `seed_demo`, `opportunities/management/commands/seed_demo.py:20-22`).
3. `OpportunityIndexPage.get_context()` queries live children, slices latest 4, computes radar/ticker/stats (`opportunities/models.py:26-43`).
4. Renders `opportunities/templates/opportunities/opportunity_index_page.html`, which includes `components/card.html` per post.

### Opportunity Detail and Page-View Beacon (`/<slug>/`)

1. Wagtail resolves the child `OpportunityPage` and calls its `get_context()` to add breadcrumbs (`opportunities/models.py:119-128`).
2. `opportunities/templates/opportunities/opportunity_page.html` renders hero image, `_post_body.html`, and quick links.
3. `_post_body.html` embeds a 1x1 tracking image pointing at `{% url 'opportunities:pageview' page.slug %}` (`opportunities/templates/opportunities/_post_body.html:76-77`).
4. The browser fetches `/track/view/<slug>/`; `pageview()` writes one `PageView` row with a salted hashed IP and returns empty 200 (`opportunities/views.py:66-73`).

### Outbound Apply Click (`/go/<slug>/`)

1. Apply buttons link to `{% url 'opportunities:go' page.slug %}` from card/detail templates (`opportunities/templates/opportunities/_post_body.html:2`, `:15`, `:81`).
2. `go_redirect()` looks up a live page by slug; unknown slug raises `Http404` (`opportunities/views.py:46-49`).
3. `utm_source` is validated against `VALID_SOURCES = {"whatsapp", "instagram", "direct"}`; anything else becomes `"direct"` (`opportunities/views.py:10`, `:53-55`).
4. A `ClickEvent` row is written with referrer, user agent (both truncated to 255), hashed IP, and source (`opportunities/views.py:56-62`).
5. Returns `HttpResponseRedirect(page.apply_url)` (`opportunities/views.py:63`).

### Live Search (`/opportunities/` → `/api/search/`)

1. `opportunities_list_view()` renders the directory with server-side filtered results, stats, and filter pills (`opportunities/views.py:76-112`).
2. `live-search.js` debounces input by 250 ms and `fetch`es `/api/search/?q=&category=` with abortable requests (`namolead/static/js/live-search.js:50-67`).
3. `search_posts()` builds a queryset, applies category whitelist and `icontains` filters across title/organization/short description/body, caps at 12, and renders `components/card.html` per result to an HTML string (`opportunities/views.py:15-36`).
4. Returns JSON `{query, category, count, html}`; JS replaces `#opportunity-grid` innerHTML and updates the URL with `history.replaceState` (`namolead/static/js/live-search.js:80-96`).

**State Management:**
- No client-side store. URL query params (`q`, `category`) are the canonical filter state; JS mirrors them with `replaceState`.
- Server state lives entirely in the DB (Wagtail pages, snippets, event rows).
- Session/messages framework is installed but no feature currently writes session flags or flash messages.

### Analytics Dashboard (`/analytics/`)

1. `@staff_member_required` gates the view; unauthenticated users are redirected to `LOGIN_URL = "/admin/login/"` (`tracking/views.py:53`, `namolead/settings.py:106`).
2. `range` is mapped to `today` / `7d` / `30d` or all-time cutoffs (`tracking/views.py:56-69`).
3. Aggregations run in Python/ORM: per-post click counts, view map keyed by title, category/source breakdowns, `TruncWeek`, `TruncHour` localized bucketing, UA-parsed device/browser counts, distinct hashed IPs, and last 20 clicks (`tracking/views.py:71-167`).
4. `tracking/templates/tracking/dashboard.html` serializes datasets with `json_script` and Chart.js (CDN) renders four charts; CSV export is built client-side.

### Team Page (`/team/`)

1. `team_view()` queries active `TeamMember` snippets ordered by `sort_order, id` (`opportunities/views.py:136-137`).
2. If any exist, members are split into founder/head/executive tiers (`opportunities/views.py:139-165`); otherwise a large hardcoded fallback roster is used (`opportunities/views.py:167-205`).
3. Renders `templates/pages/team.html`, which prefers `photo_url` from Wagtail Images and falls back to `{% static member.image %}`.

## Key Abstractions

**Wagtail Page hierarchy:**
- Purpose: Editors create/publish opportunity content without code changes.
- Examples: `OpportunityIndexPage` (`opportunities/models.py:22`), `OpportunityPage` (`opportunities/models.py:47`).
- Pattern: `max_count = 1` + `subpage_types` constrain the tree to one index with opportunity children; the index is the site root at `/`.

**Category enum:**
- Purpose: Controlled vocabulary for filtering, tagging, and analytics grouping.
- Examples: `Category` TextChoices in `opportunities/models.py:13-19`.
- Pattern: Whitelisted in every view via `category in Category.values` before filtering.

**Orderable gallery:**
- Purpose: Multi-image galleries attached to a page.
- Examples: `OpportunityGalleryImage` (`opportunities/models.py:131-144`), rendered in `_post_body.html:58-73`.
- Pattern: `ParentalKey` + `InlinePanel("gallery_images")` in `content_panels`.

**Snippet:**
- Purpose: Team roster editable outside the page tree.
- Examples: `TeamMember` (`opportunities/models.py:147-279`), `@register_snippet`.
- Pattern: Tier enum, sort order, active flag, optional social URLs; rendered with an in-view fallback.

**Hashed visitor identity:**
- Purpose: Unique-visitor counting without storing raw IPs.
- Examples: `tracking/utils.py:6-10`.
- Pattern: `sha256("<IP_HASH_SALT>:<REMOTE_ADDR>")`; returns empty string when no IP.

**Server-rendered search fragments:**
- Purpose: Live filtering without a JSON API or frontend framework.
- Examples: `search_posts` (`opportunities/views.py:15-42`), `live-search.js`.
- Pattern: Render partial template to string per result, return in JSON, swap DOM.

## Entry Points

**WSGI application:**
- Location: `namolead/wsgi.py`
- Triggers: `gunicorn namolead.wsgi` in `Dockerfile`
- Responsibilities: Exposes `application` with `DJANGO_SETTINGS_MODULE=namolead.settings`.

**ASGI application:**
- Location: `namolead/asgi.py`
- Triggers: Any ASGI server (not currently used by deployment).
- Responsibilities: Standard Django ASGI callable.

**Management CLI:**
- Location: `manage.py`
- Triggers: `python manage.py <command>`
- Responsibilities: Migrate, test, collectstatic, runserver, seed commands.

**URL conf:**
- Location: `namolead/urls.py`
- Triggers: Every HTTP request.
- Responsibilities: Health, Django admin (`/django-admin/`), Wagtail admin (`/admin/`), app routes, media serving, Wagtail page catch-all.

**Management commands:**
- `seed_demo` — creates the root index + two demo posts, sets `Site.root_page`; guarded by `SEED_DEMO=1` (`opportunities/management/commands/seed_demo.py`).
- `seed_team_members` — creates/updates 16 team members and their Wagtail images from `namolead/static/img/team/` (`opportunities/management/commands/seed_team_members.py`).

**Admin surfaces:**
- `/admin/` — Wagtail editor UI for pages, images, snippets (`namolead/urls.py:14`).
- `/django-admin/` — Django admin, used for `TeamMember` CRUD (`opportunities/admin.py:6`). `tracking/admin.py` registers nothing.

## Architectural Constraints

- **Rendering model:** Fully server-rendered HTML. JavaScript is progressive enhancement only; core browsing/search works with plain GET form submission (`templates/pages/opportunities.html:56`).
- **Routing precedence:** The Wagtail catch-all must remain last in `namolead/urls.py`; any new concrete route must be added before it.
- **Cross-app coupling:** `tracking` → `opportunities` uses string FK references; `opportunities/views.py` imports `tracking.models` inside functions (`opportunities/views.py:50-51`, `:69-70`) to avoid circular imports. New cross-app calls must preserve this direction.
- **Slug stability:** `OpportunityPage.slug` is both the public URL and the tracking key used by `/go/<slug>/` and `/track/view/<slug>/`. Renaming a slug changes live tracking URLs; historical events keep the FK but links built from old slugs 404.
- **Single site root:** `OpportunityIndexPage.max_count = 1` and the seed command sets `Site.root_page`; a second index cannot be created through the admin.
- **Database portability:** `DATABASE_URL` drives the DB (`namolead/settings.py:70-72`); code must avoid Postgres-only features if SQLite dev parity matters. Current ORM usage (`TruncWeek`, `TruncHour`, `Count`, `distinct`) is portable.
- **Static strategy:** Source assets live in `namolead/static/`; `STATIC_ROOT` is `staticfiles/` and is gitignored/generated. Production uses `CompressedManifestStaticFilesStorage`; a missing `{% static %}` reference will fail collectstatic/deploy, not just 404.
- **Media strategy:** Uploaded Wagtail images go to `MEDIA_ROOT=media/`. In `DEBUG` Django's static helper serves them; in production a dedicated `media_serve` route does (`namolead/urls.py:19-24`). The compose volume `media` is the persistence boundary.
- **Time zone:** `TIME_ZONE = "Asia/Kolkata"`, `USE_TZ = True`; the dashboard explicitly localizes `TruncHour` buckets (`tracking/views.py:123`).
- **Authentication:** Only staff auth exists. There are no public accounts, sessions-based gates, or OAuth; `LOGIN_URL` points at Wagtail admin.
- **Privacy:** Raw IPs must never be persisted; use `hash_ip()` from `tracking/utils.py`.
- **Deployment:** The runtime image expects Python 3.12 (`Dockerfile`) and runs gunicorn with 2 workers; container `HEALTHCHECK` and CI smoke tests depend on `/health/` returning 200.

## Anti-Patterns

### Duplicated Listing Query Logic

**What happens:** Three separate implementations build the same live-opportunity queryset and filters: `OpportunityIndexPage.get_context()` (`opportunities/models.py:26-43`), `opportunities_list_view()` (`opportunities/views.py:76-112`), and `search_posts()` (`opportunities/views.py:15-42`).
**Why it's wrong:** Category validation and the four-field `icontains` search must be changed in three places; the surfaces already diverge (`/` shows latest 4, `/opportunities/` shows all, API caps at 12).
**Do this instead:** Extract a shared helper (for example `opportunities/services.py` with `live_opportunities(query=None, category=None)`) and call it from the page model, directory view, and search view.

### Two Parallel Opportunity Indexes

**What happens:** `/` is the Wagtail `OpportunityIndexPage` (`opportunities/templates/opportunities/opportunity_index_page.html`), while `/opportunities/` is a plain view rendering `templates/pages/opportunities.html`. Both present cards, stats, and category filters with different markup and context keys.
**Why it's wrong:** Design or behaviour fixes must be applied twice; the page tree root has no single owner of the listing experience.
**Do this instead:** Keep one listing implementation. Either make `/opportunities/` a Wagtail `RoutablePageMixin` child or have the index page template reuse the directory partials and context helper.

### Domain Data Hardcoded in a View

**What happens:** `team_view()` embeds the entire fallback roster (founder, 11 heads, 4 executives) as Python dicts when the DB has no active members (`opportunities/views.py:167-205`), duplicating data also present in `seed_team_members.py`.
**Why it's wrong:** Names, bios, and image paths drift between code paths; the view becomes the source of truth only until someone seeds the DB.
**Do this instead:** Treat `TeamMember` as the only source. If empty-state content is required, render an empty state or ship a data fixture loaded by a management command.

### Dead Context and Unused Partials

**What happens:** `OpportunityIndexPage.get_context()` computes `radar`, `ticker_items`, and `categories` that its template never reads; `opportunities_list_view()` computes `total_count` and `ticker_items` that `templates/pages/opportunities.html` never reads. `brand.html`, `button.html`, `hero.html`, `section-heading.html`, `stat-card.html`, and `ticker.html` are never included.
**Why it's wrong:** Extra queries run on every request, and unused components mislead future implementers into thinking they are canonical.
**Do this instead:** Delete unused context keys and partials, or wire the partials into templates and document them. Keep only context that templates consume.

### Presentation Logic Repeated as Inline Styles

**What happens:** Nearly every template repeats long inline `style="..."` strings for layout, spacing, and colour instead of using classes from `namolead/static/css/tokens.css` (for example `templates/components/card.html`, `templates/pages/*.html`, `tracking/templates/tracking/dashboard.html`).
**Why it's wrong:** Visual changes require grepping many templates; responsive and accessibility behaviour cannot be tuned centrally.
**Do this instead:** Add BEM-style classes (the `nlc-*` convention already exists in `tokens.css`) and move styles out of templates.

### Unthrottled Tracking Writes on Public Endpoints

**What happens:** `/go/<slug>/` and `/track/view/<slug>/` insert a row on every request with no rate limit, bot filtering, or deduplication (`opportunities/views.py:56-62`, `:72`).
**Why it's wrong:** Crawlers, prefetchers, and refreshes inflate analytics; the beacon can be hit arbitrarily and write unbounded rows.
**Do this instead:** Add per-IP/per-slug throttling or a short dedup window (cache or DB constraint), and ignore obvious bots for `PageView`.

### Request-Path Analytics Computation

**What happens:** `dashboard()` loads every click's `user_agent` into Python and parses device/browser on each request (`tracking/views.py:127-137`), and builds 24 hourly buckets in Python (`tracking/views.py:114-125`).
**Why it's wrong:** Cost grows linearly with event volume and is paid by every staff page load; no caching.
**Do this instead:** Persist derived fields at write time (`device`, `browser`) on `ClickEvent`, or cache aggregate results per range for a short TTL.

### Stale Architecture Documentation

**What happens:** `README.md` and `docs/superpowers/specs/2026-08-02-namolead-design.md` describe an exclusive-post unlock gate, `Unlock` model, and `AlertSignup`; migrations `opportunities/migrations/0004_delete_alertsignup.py`, `0005_remove_opportunitypage_is_exclusive.py`, and `tracking/migrations/0003_delete_unlock.py` removed them. `docs/` is also listed in `.gitignore` yet partially tracked.
**Why it's wrong:** Implementers following the README will look for features that no longer exist.
**Do this instead:** Update the README to current behaviour (no gate, no email unlock), and either un-ignore `docs/` or move living documentation under a tracked path.

## Error Handling

**Strategy:** Minimal, relying on Django/Wagtail defaults; explicit handling only for the health probe and unknown tracking slugs.

**Patterns:**
- Unknown opportunity slug in `/go/` and `/track/view/` raises `Http404`; the beacon silently no-ops when the page is missing (`opportunities/views.py:46-49`, `:66-73`).
- `health()` catches any exception from `connection.ensure_connection()` and returns `{"status":"degraded","database":"error"}` with HTTP 503 (`namolead/views.py:5-15`).
- No custom `handler404`/`handler500` templates; Django defaults apply.
- No error handling around telemetry inserts: a DB failure while writing `ClickEvent` propagates and breaks the apply redirect (risk on the critical conversion path).
- No `try/except` around the search endpoint; ORM errors surface as 500s.
- Forms are absent (`forms.py` does not exist); validation is limited to view-level whitelists and model field validators.

## Cross-Cutting Concerns

**Logging:** Default Django logging; no custom handlers or structured logging. Unlock email settings remain in `namolead/settings.py:110-116` but no email-sending code exists.
**Validation:** Category whitelisted against `Category.values`; `utm_source` whitelisted against `VALID_SOURCES`; URLs and slugs validated by model fields and Django URL converters.
**Authentication:** `@staff_member_required` for analytics; Wagtail admin login is the identity source (`LOGIN_URL = "/admin/login/"`). Django admin is separately mounted at `/django-admin/`.
**SEO:** Per-page OG/Twitter meta in `templates/base.html:17-25` and `opportunity_page.html:6-21`; BreadcrumbList JSON-LD in `templates/components/breadcrumbs.html:15-26`. Wagtail sitemaps are not installed.
**Accessibility:** GOV.UK Design System markup, skip link (`templates/base.html:30`), `aria-current` nav state, labelled search form, ARIA dialog in `lightbox.js`, mobile nav `aria-expanded` toggle in `nav.html:66-78`.
**Privacy:** Salted hashing of IPs only (`tracking/utils.py`); no cookies written by application code.

---

*Architecture analysis: 2026-12-06*
