# Coding Conventions

**Analysis Date:** 2026-12-06

## Naming Patterns

**Files:**
- Python modules use lowercase `snake_case`: `namolead/settings.py`, `namolead/urls.py`, `opportunities/models.py`, `tracking/utils.py`.
- Django apps follow the standard layout: `models.py`, `views.py`, `urls.py`, `admin.py`, `apps.py`, `tests.py` (`opportunities/`, `tracking/`). There is no `forms.py` or `services.py` layer in either app.
- Test modules are single app-level `tests.py` files: `opportunities/tests.py`, `tracking/tests.py`.
- Templates are lowercase. Project-wide pages live in `templates/pages/` (`about.html`, `events.html`, `opportunities.html`, `team.html`); reusable partials live in `templates/components/` (`card.html`, `nav.html`, `breadcrumbs.html`); Wagtail page templates live in `<app>/templates/<app>/` (`opportunities/templates/opportunities/opportunity_page.html`).
- Template partials that are included, not rendered directly, are prefixed with an underscore: `opportunities/templates/opportunities/_post_body.html`.
- Management commands are named after the action they perform: `opportunities/management/commands/seed_demo.py`, `seed_team_members.py`.
- Migrations use Django's generated `<NNNN>_<description>.py` naming; do not rename them (e.g. `opportunities/migrations/0007_teammember_email_teammember_portfolio_url_and_more.py`).

**Functions:**
- Functions and methods use `snake_case`.
- Page-rendering views carry a `_view` suffix: `opportunities_list_view`, `about_view`, `team_view`, `events_view` in `opportunities/views.py`. API/telemetry/analytics handlers do not: `search_posts`, `go_redirect`, `pageview` (`opportunities/views.py`), `dashboard` (`tracking/views.py`).
- Private module helpers are prefixed with `_`: `_detect_device`, `_detect_browser` (`tracking/views.py`), `_member_dict` (nested in `team_view` in `opportunities/views.py`).
- Test methods are descriptive behavior statements: `test_opportunities_directory_filters_by_category`, `test_invalid_source_falls_back_to_direct`, `test_analytics_requires_staff`.
- Management command entry points are always `def handle(self, *args, **options):` (`opportunities/management/commands/seed_demo.py`).
- Template filters are lowercase verbs: `days_left` in `opportunities/templatetags/opp_tags.py`.

**Variables:**
- Variables and context keys use `snake_case`.
- Querysets use `qs` or a descriptive suffix: `qs`, `all_live`, `clicks_qs`, `views_qs` (`opportunities/views.py`, `tracking/views.py`).
- Render context dictionaries are named `ctx` and built as a single literal before `render(...)`.
- Module constants are `UPPER_SNAKE_CASE`: `VALID_SOURCES`, `SEARCH_LIMIT` (`opportunities/views.py`), `BASE_DIR` (`namolead/settings.py`).
- Short loop variables are common: `opp`, `p`, `ev`, `br`, `dev`, `dl`.
- Template context uses snake_case keys consumed directly in templates: `latest_opportunities`, `active_category`, `result_count`, `per_post`, `current_range`, `breadcrumbs`.

**Types:**
- Classes use `PascalCase`: `OpportunityIndexPage`, `OpportunityPage`, `TeamMember`, `ClickEvent`, `PageView`.
- Enumerations use Django `TextChoices` nested inside the owning model/class: `Category` (`opportunities/models.py:13`), `TeamMember.Tier` (`opportunities/models.py:154`).
- Admin classes use `<Model>Admin`: `TeamMemberAdmin` (`opportunities/admin.py`).
- App configs use `<App>Config`: `OpportunitiesConfig`, `TrackingConfig`.
- No dataclasses, `TypedDict`, `Protocol`, or custom exception classes exist in the project.
- Type hints are sparse and used only on pure string helpers: `def _detect_device(ua: str) -> str:` and `def _detect_browser(ua: str) -> str:` in `tracking/views.py`; `hash_ip(request)` in `tracking/utils.py` is untyped. Follow the local style: add hints where they clarify pure helpers, do not require them on views.

## Code Style

**Formatting:**
- No formatter is configured. There is no `pyproject.toml`, `setup.cfg`, `tox.ini`, `ruff.toml`, `.flake8`, `.editorconfig`, `black`/`isort` config, or `Makefile` at the repo root.
- Indentation is 4 spaces in Python and 2 spaces in HTML/JS templates.
- PEP 8 is followed loosely: two blank lines between top-level definitions, but some classes are separated by three blank lines (`opportunities/models.py:44-47`).
- Line length is not enforced. Hand-written code contains lines over 100 characters; the longest are the hardcoded fallback team data in `opportunities/views.py:185-202` (up to 325 characters) and model help text in `opportunities/models.py`. Do not treat long fallback/template-data lines as license to write long logic lines; wrap function calls and model fields with trailing commas as done in `OpportunityPage.content_panels` and `TeamMember.panels`.
- Hand-written Python uses double quotes: `opportunities/views.py`, `tracking/views.py`, `tracking/models.py`, `namolead/settings.py`, `namolead/urls.py`. Single quotes appear in Django-generated scaffolding (`manage.py`, `opportunities/apps.py`, `tracking/apps.py`, migrations). Use double quotes for new application code and leave generated files alone.
- Migrations are Django-generated and use single quotes; never hand-edit generated migrations.
- Templates use the GOV.UK Design System class vocabulary (`govuk-*`) plus project-specific `nlc-*` classes and extensive inline `style="..."` attributes. There is no utility CSS framework and no Tailwind build. See `templates/components/card.html` and `templates/pages/opportunities.html`.
- Template section markers use HTML comments: `<!-- Hero Section -->`, `<!-- Stats -->`, `<!-- Search & Directory Section -->`.
- JavaScript uses modern browser JavaScript (IIFE/ES module pattern, `const`/`let`, arrow functions, `async`/`await`, double quotes, semicolons, 2-space indent): `namolead/static/js/live-search.js`, `namolead/static/js/lightbox.js`, `namolead/static/js/immersive.js`.

**Linting:**
- No linter is configured or run. A search found no ESLint, Ruff, Flake8, Pylint, djLint, or Prettier configuration.
- CI's only static gate is `python manage.py check` (`.github/workflows/ci.yml`). Run it before committing.
- Keep imports and code PEP 8-shaped even though no tool enforces it.

## Import Organization

**Order:**
1. Standard library: `datetime`, `hashlib`, `re`, `pathlib`, `io`.
2. Django: `django.db`, `django.http`, `django.shortcuts`, `django.urls`, `django.utils`, `django.core.*`.
3. Third-party/Wagtail: `wagtail.*`, `modelcluster`, `environ`, `PIL`.
4. Local: relative imports within an app and absolute imports across apps.

**Examples:**
```python
# opportunities/views.py
from datetime import timedelta
from django.db.models import Q
from django.http import Http404, HttpResponse, HttpResponseRedirect, JsonResponse
from django.shortcuts import render
from django.template.loader import render_to_string
from django.utils import timezone

from .models import Category, OpportunityPage
```

```python
# tracking/views.py
import re
from datetime import timedelta

from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Count
from django.db.models.functions import TruncHour, TruncWeek
from django.shortcuts import render
from django.utils import timezone

from .models import ClickEvent, PageView
```

**Caveats:**
- The order is conventional, not mechanically enforced. `opportunities/models.py` places `datetime` after Django imports (`from django.db import models` then `from datetime import timedelta`), so match surrounding imports rather than reordering files gratuitously.
- Cross-app imports are absolute (`from opportunities.models import OpportunityIndexPage, OpportunityPage` in `tracking/tests.py`); same-app imports are relative (`from .models import ClickEvent, PageView`).
- Some imports are intentionally deferred inside functions to avoid circular or unnecessary loading: `from tracking.models import ClickEvent` and `from tracking.utils import hash_ip` inside `go_redirect`/`pageview` (`opportunities/views.py:50-51, 69-70`), and `from .models import TeamMember` inside `team_view` (`opportunities/views.py:131`). Preserve this pattern when a module-level import would create a cycle.

**Path Aliases:**
- None. Import Django apps by their package names (`opportunities`, `tracking`, `namolead`).

## Error Handling

**Patterns:**
- Raise `Http404` when a requested Wagtail page is missing and the response should be a 404: `go_redirect` in `opportunities/views.py:46-49`.
- For telemetry endpoints, fail open: `pageview` returns HTTP 200 even when the slug does not exist and writes nothing (`opportunities/views.py:66-73`).
- Health checks catch broad `Exception`, convert it to `{"status": "degraded", "database": "error"}` with HTTP 503, and do not re-raise or log (`namolead/views.py:5-15`).
- Validate by whitelist/fallback rather than raising: `utm_source` is normalized against `VALID_SOURCES` and defaults to `"direct"` (`opportunities/views.py:10, 53-55`); category filters only apply when `category in Category.values` (`opportunities/views.py:20, 80`).
- Cap untrusted request metadata by slicing before persistence: `request.META.get("HTTP_REFERER", "")[:255]`, `request.META.get("HTTP_USER_AGENT", "")[:255]` (`opportunities/views.py:58-59`).
- Normal views do not wrap database work in `try/except`; unexpected errors intentionally surface as Django 500s.
- JSON endpoints return `JsonResponse` with an explicit payload and rely on Django's default 200: `search_posts` in `opportunities/views.py:37-42`.

**Do:**
```python
page = OpportunityPage.objects.live().filter(slug=slug).first()
if page is None:
    raise Http404
```

**Do not:** introduce custom exception hierarchies or swallow errors silently outside the health/telemetry endpoints.

## Logging

**Framework:** None. There is no `logging` import, logger declaration, or `LOGGING` setting in the project.

**Patterns:**
- Management commands report progress to stdout with Django styling: `self.stdout.write(self.style.SUCCESS(...))` and `self.style.NOTICE(...)` in `opportunities/management/commands/seed_team_members.py`, `self.stdout.write("Skipped...")` in `seed_demo.py`.
- No `print()` calls exist in application code.
- The health endpoint deliberately suppresses exception details; do not add exception text to its JSON body because it is public.
- Template JavaScript contains no `console.log`; the only browser-side alert is the dashboard CSV export's `alert('No data available to export.')` in `tracking/templates/tracking/dashboard.html:406`.
- If logging is added, use Python `logging` with module-level `logger = logging.getLogger(__name__)` rather than `print`.

## Comments

**When to Comment:**
- Use section banners for long modules and data-heavy views. Two styles exist: ASCII separators (`# ---------------------------------------------------------------------------` in `tracking/views.py`) and Unicode box-drawing prefixes (`# ── Core identity ───` in `opportunities/models.py`, `# --- Time-range filtering ---` in `tracking/views.py`). Match the file you are editing.
- Use inline comments to explain domain rules, not syntax: expired-vs-hidden behavior (`opportunities/models.py:78`), the soft-gate caveat in migration help text, DB-vs-fallback team loading (`opportunities/views.py:135, 168`), and telemetry intent (`_post_body.html:75`).
- Use HTML comments to title major template regions (`<!-- Stats -->`, `<!-- Per-Opportunity Breakdown Table -->`).

**Docstrings:**
- Docstrings are rare. Existing examples are the `TeamMember` class docstring (`opportunities/models.py:149-152`), the `photo_url` property docstring (`opportunities/models.py:275-276`), and Django's generated `manage.py` docstrings.
- Do not add boilerplate docstrings to every view; add one when behavior or a side effect is non-obvious.
- There is no JSDoc/TSDoc usage; JavaScript comments are plain `//` section labels.

## Function Design

**Size:**
- Views are function-based and generally small (5-60 lines). The largest is `dashboard` in `tracking/views.py:54-184`, which keeps all aggregation inline. If extending it, extract aggregation helpers rather than growing it further.
- `team_view` (`opportunities/views.py:130-217`) mixes DB loading, a nested mapper, and a hardcoded fallback dataset; treat that dataset as content, not logic, and prefer moving new team data into `TeamMember` rather than adding more fallback dicts.

**Parameters:**
- The first parameter is always `request` for views and the Django test client callbacks.
- URL keyword arguments use the URL converter name (`slug`) and are passed positionally: `def go_redirect(request, slug):`.
- Wagtail overrides accept and forward `*args, **kwargs`: `def get_context(self, request, *args, **kwargs):` in `opportunities/models.py:119`.
- Avoid boolean flag parameters in views; use query parameters (`?all=1`, `?range=7d`) as in `opportunities/views.py:18` and `tracking/views.py:56`.

**Return Values:**
- Views return `render(...)`, `JsonResponse(...)`, `HttpResponse(...)`, or `HttpResponseRedirect(...)`; never return raw strings.
- Model convenience properties return primitives with sentinels: `is_expired`/`is_portrait` return `bool` (`opportunities/models.py:107-117`), `photo_url` returns `""` when no photo (`opportunities/models.py:274-279`), and the `days_left` filter returns `None` for empty input (`opportunities/templatetags/opp_tags.py`).
- Management commands return `None` and communicate via stdout.

## Module Design

**Exports:**
- No `__all__`, barrel files, or package re-exports. Import concrete modules directly (`from .models import Category, OpportunityPage`).
- Models own their admin panels and Wagtail configuration in the same module (`content_panels`, `search_fields`, `panels` in `opportunities/models.py`).
- No service/repository layer. Business rules live on model properties (`is_expired`, `is_portrait`) or directly in views.
- Wagtail snippets are registered at definition time with `@register_snippet` (`opportunities/models.py:147`); there is no separate `wagtail_hooks.py`.

**App boundaries:**
- `tracking` references `opportunities` only through the string FK `"opportunities.OpportunityPage"` (`tracking/models.py:6, 17`). Preserve the string reference to avoid import cycles.
- Cross-app behavior is mediated by URLs and models, not by importing view functions.

## Django-Specific Patterns

**Settings (`namolead/settings.py`):**
- All environment configuration goes through `django-environ`:
```python
env = environ.Env()
environ.Env.read_env(BASE_DIR / ".env")

SECRET_KEY = env("DJANGO_SECRET_KEY", default="dev-insecure-key")
DEBUG = env.bool("DEBUG", default=True)
ALLOWED_HOSTS = ["*"] if DEBUG else env.list("ALLOWED_HOSTS", default=[])
DATABASES = {"default": env.db("DATABASE_URL", default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}")}
```
- Add new configuration as an `env(...)` call with a development-safe default; never hardcode secrets. Document the variable in `.env.example` (names only in docs; never commit values).
- Installed apps are listed with plain string labels. Apps are registered without `AppConfig` paths (`"opportunities"`, `"tracking"`), relying on Django app auto-discovery.
- Time zone is `Asia/Kolkata` with `USE_TZ = True`; use `django.utils.timezone` (`timezone.now()`, `timezone.localdate()`, `timezone.localtime(...)`) instead of naive `datetime` values.
- WhiteNoise serves static files; the storage backend switches on `DEBUG` (`STORAGES["staticfiles"]`).

**URLs:**
- Root URLConf is `namolead/urls.py`. App URLConfs are included with an explicit namespace:
```python
path("", include(("opportunities.urls", "opportunities"), namespace="opportunities")),
path("", include(("tracking.urls", "tracking"), namespace="tracking")),
```
- URL names are `snake_case` and match the view's purpose: `search_posts`, `go`, `pageview`, `opportunities`, `analytics` (`opportunities/urls.py`, `tracking/urls.py`).
- In templates, reverse namespaced URLs into a variable before use:
```django
{% url 'opportunities:go' page.slug as go_url %}
<a href="{{ go_url }}" class="govuk-button">Apply now</a>
```
- Wagtail's catch-all is mounted last: `urlpatterns += [path("", include(wagtail_urls))]` (`namolead/urls.py:26`).

**Views and context:**
- Use function-based views for non-Wagtail pages.
- Build one `ctx` dict, including `breadcrumbs` as a list of `{"title": ..., "url": ...}`, then call `render(request, "pages/<page>.html", ctx)` (`opportunities/views.py:94-112`).
- Wagtail page views override `get_context` and extend `super().get_context(...)` (`opportunities/models.py:26-43, 119-128`).
- Staff-only pages use `@staff_member_required` (`tracking/views.py:53`).

**Templates:**
- Every page template starts with `{% extends "base.html" %}` and loads only the tag libraries it uses (`{% load static wagtailcore_tags wagtailimages_tags opp_tags %}`).
- Blocks available from `templates/base.html`: `title`, `og_tags`, `content`, `extra_js`.
- Include reusable components with explicit context instead of copying markup:
```django
{% include "components/card.html" with post=opp %}
{% include "components/empty-state.html" with title="No matches found" body="..." action_label="View all listings" action_url="/opportunities/" %}
```
- Use `{% empty %}` on every list loop that renders user-visible content (`templates/pages/opportunities.html:91`, `tracking/templates/tracking/dashboard.html:145`).
- Preference order for styles: GOV.UK classes first, then `nlc-*` project classes, inline styles only for one-off layout/color tweaks. New reusable visual patterns belong in `namolead/static/css/tokens.css` (the global stylesheet) rather than another inline block.
- Escape user-facing text normally; use `|escapejs` inside the JSON-LD block (`templates/components/breadcrumbs.html:21`) and `|urlencode` in query strings (`templates/pages/opportunities.html:73`).
- Accessibility attributes are part of the convention: `aria-label`, `aria-current="page"`, `aria-hidden="true"` on decorative icons, and `role="status"`/`role="alert"` on messages (`templates/components/nav.html`, `templates/components/message.html`, `templates/components/breadcrumbs.html`).

**JavaScript:**
- Static scripts live in `namolead/static/js/` and are loaded with `{% static %}` plus `type="module" defer` (`templates/base.html:77-79`) or in a page's `{% block extra_js %}` (`templates/pages/opportunities.html:121-123`).
- Dashboard charts receive server data through `{{ value|json_script:"id" }}` and parse it in a `DOMContentLoaded` handler (`tracking/templates/tracking/dashboard.html:278-290`). Reuse this instead of embedding raw JSON in JS.
- Guard DOM lookups before binding (`if (!grid) return;` in `namolead/static/js/live-search.js:15`) because scripts are shared across pages.

## Commit Messages

- The repository history predominantly uses Conventional Commit prefixes in the imperative mood: `feat: add LinkedIn link to navbar`, `fix: keep original icon colours, surround in square`, `design: warm editorial system — paper, not AI`.
- Use `feat:`, `fix:`, `design:`, `refactor:`, `test:`, `docs:`, or `chore:` followed by a lowercase imperative summary. Avoid vague messages such as `trigger` or `CICD`, which exist in the history but are not the intended pattern.
- Reference issue numbers when relevant: `fix: replace NamoLead icon with graduation logo (issue #3)`.

---

*Convention analysis: 2026-12-06*
