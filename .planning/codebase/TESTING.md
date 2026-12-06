# Testing Patterns

**Analysis Date:** 2026-12-06

## Test Framework

**Runner:**
- Django's built-in test runner, built on `unittest`, using `django.test.TestCase`.
- Django `~=5.2` (`requirements.txt`). Tests are not pytest-based; there is no `pytest.ini`, `tox.ini`, `conftest.py`, `noxfile.py`, or custom test runner.
- Config: none. Tests run against `namolead/settings.py`; the default database is SQLite (`DATABASES["default"] = env.db("DATABASE_URL", default=sqlite:///db.sqlite3)`), and Django creates a disposable `test_...` database automatically.

**Assertion Library:**
- `unittest` assertions exposed through `TestCase` (`self.assertEqual`, `self.assertTrue`, `self.assertIn`).
- Django response assertions: `self.assertContains`, `self.assertNotContains`.
- JSON responses are parsed with `response.json()` and inspected with plain assertions (`opportunities/tests.py:112-115`).

**Run Commands:**
```bash
pip install -r requirements.txt            # prerequisite; no test deps beyond the app deps
python manage.py check                     # system checks; matches CI's first step
python manage.py test                      # full suite
python manage.py test -v 2                 # full suite, verbose
python manage.py test opportunities -v 2   # one app
python manage.py test tracking -v 2        # one app
python manage.py test tracking.tests.TrackingTests -v 2                      # one class
python manage.py test opportunities.tests.OpportunityTests.test_detail_page_renders  # one test
```

**Note:** The checked-out `.venv/` at the repo root contains no installed site-packages (it was created without dependencies), so `python manage.py test` fails until dependencies are installed into an active environment. Use the documented commands after `pip install -r requirements.txt`.

## Test File Organization

**Location:**
- App-level single modules, not a `tests/` package and not co-located `test_*.py` files:
  - `opportunities/tests.py` — 336 lines, 23 tests, one class.
  - `tracking/tests.py` — 85 lines, 8 tests, two classes.
- No tests exist for `namolead/` (project settings/health view other than the health test in `tracking/tests.py`), management commands, templatetags, or static JavaScript.

**Naming:**
- Test classes: `<Feature>Tests` — `OpportunityTests` (`opportunities/tests.py:33`), `HealthCheckTests` (`tracking/tests.py:18`), `TrackingTests` (`tracking/tests.py:26`).
- Test methods: `test_<behavior>` with a descriptive phrase, e.g. `test_opportunities_directory_search_respects_category_and_keeps_query`, `test_expired_post_is_tagged_not_hidden`, `test_invalid_source_falls_back_to_direct`.
- Helper functions are module-level and unprefixed: `seed_site`, `publish`, `make_png`.

**Structure:**
```text
opportunities/
└── tests.py          # OpportunityTests (Wagtail page rendering, search API, team/about/events pages)
tracking/
└── tests.py          # HealthCheckTests, TrackingTests (redirect logging, pageview beacon, analytics auth)
```

## Test Structure

**Suite Organization:**
```python
from django.test import TestCase

from .models import OpportunityIndexPage, OpportunityPage


def seed_site():
    root = Page.objects.filter(depth=1).first()
    index = root.add_child(instance=OpportunityIndexPage(title="Home"))
    site = Site.objects.first()
    site.root_page = index
    site.save()
    return index


def publish(parent, **kwargs):
    page = parent.add_child(instance=OpportunityPage(**kwargs))
    page.save_revision().publish()
    return page


class OpportunityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.index = seed_site()
        cls.intern = publish(cls.index, title="Internship A", category="internship", ...)
```

**Patterns:**
- Setup: `@classmethod def setUpTestData(cls)` for shared Wagtail page trees and users. There is no `setUp`, `tearDown`, or `setUpClass` usage.
- Wagtail bootstrapping: every test class that renders Wagtail pages creates the index under the root page (`Page.objects.filter(depth=1).first()`) and repoints `Site.objects.first().root_page` (`opportunities/tests.py:12-18`, `tracking/tests.py:9-15`). This helper is duplicated in both test modules; extract it to a shared module if a third suite needs it, but do not change one copy only.
- Publishing: `page.save_revision().publish()` is required for a Wagtail page to be visible through `.live()`; the `publish()` helper wraps this (`opportunities/tests.py:21-24`).
- Request/response: `self.client.get(url, data_dict)` for every HTTP test, asserting `response.status_code` before content.
- Isolation: Django `TestCase` wraps each test in a transaction and rolls it back; test data created inside a test does not leak. No manual database cleanup.
- Fixture reuse: tests share `setUpTestData` objects but mutate the database freely within individual tests; each test is independent because of rollback.

**Example of the dominant integration-test shape (`opportunities/tests.py:70-74`):**
```python
def test_opportunities_directory_filters_by_category(self):
    response = self.client.get("/opportunities/", {"category": "scholarship"})
    self.assertEqual(response.status_code, 200)
    self.assertContains(response, "Scholarship B")
    self.assertNotContains(response, "Internship A")
```

## Mocking

**Framework:** None. There are zero imports of `unittest.mock`, `patch`, `MagicMock`, or `monkeypatch` in the project tests. Every test exercises the real Django ORM, the real Wagtail page tree, the real URL router, and the real template rendering.

**Patterns:**
- Use `self.client` for integration tests rather than calling view functions directly.
- Image uploads use real Pillow-generated bytes through `SimpleUploadedFile`, not mocked file storage (`opportunities/tests.py:27-30`):
```python
def make_png(width, height):
    buf = BytesIO()
    PILImage.new("RGB", (width, height), (255, 107, 53)).save(buf, format="PNG")
    return SimpleUploadedFile(f"img-{width}x{height}.png", buf.getvalue(), content_type="image/png")
```
- Auth uses `self.client.force_login(user)` with a real `get_user_model().objects.create_user(...)` (`tracking/tests.py:59-64`), not a mocked session.
- Redirect destinations are asserted without following the outbound request: `self.assertEqual(response.url, "https://example.com/apply")` (`tracking/tests.py:43`). No external HTTP call is made.

**What to Mock (when adding tests):**
- Outbound email sending (the current code defaults to the console email backend; no email feature tests exist).
- Outbound HTTP requests, if any are added; the current redirect test only inspects the `Location` header.
- Time only if a test cannot be made deterministic with relative dates; current tests use `timezone.localdate()` / `date.today()` with offsets (`opportunities/tests.py:140, 230, 237`).

**What NOT to Mock:**
- The database, ORM, Wagtail page tree, `self.client`, or template rendering. The existing suite relies on real integration and exact rendered HTML.
- `hash_ip` when testing click logging; the suite asserts against a real `ClickEvent` row (`tracking/tests.py:40-45`).

## Fixtures and Factories

**Test Data:**
- No fixtures directory, no JSON/YAML fixtures, no `factory_boy`, `model_bakery`, or `Faker` dependency.
- Data is created inline through model constructors, the `publish()` helper, or `objects.create`:
```python
TeamMember.objects.create(
    name="Namokar Raka",
    role="Founder & President",
    department="Leadership",
    tier=TeamMember.Tier.FOUNDER,
    bio="Leading the founding team.",
    quote="Talent is evenly distributed.",
    github_url="https://github.com/example-user",
    instagram_url="https://instagram.com/namokar",
    sort_order=1,
    is_active=True,
)
```
(`opportunities/tests.py:293-304`)
- Dates are relative to `timezone.localdate()` or `date.today()` to avoid hardcoded expirations: `deadline=local_today + timedelta(days=3)` (`opportunities/tests.py:230-238`).
- Images are built per test with `make_png(width, height)` and attached to `wagtailimages.Image`.

**Location:**
- All test data lives inside the test modules. There is no shared `tests/factories.py` or `conftest.py`.
- `seed_site()` is duplicated across `opportunities/tests.py` and `tracking/tests.py`; the duplication is currently intentional isolation between apps, not a shared fixture layer.

## Coverage

**Requirements:** None enforced. No `.coveragerc`, no `coverage`/`pytest-cov` in `requirements.txt`, no coverage step in `.github/workflows/ci.yml`, and no coverage badge or threshold in `README.md`.

**View Coverage:**
```bash
# Not configured. To measure locally, install coverage separately:
pip install coverage
coverage run manage.py test
coverage report -m
```
Do not add a coverage dependency casually; it is not part of the project's dependency policy.

**Current coverage shape:** 31 tests total (23 in `opportunities/tests.py`, 8 in `tracking/tests.py`). Coverage is concentrated in HTTP rendering and tracking flows; helper functions, management commands, and JavaScript are untested (see gaps below).

## Test Types

**Unit Tests:**
- Very few true unit tests. Model properties are exercised indirectly through page rendering (`test_expired_post_is_tagged_not_hidden` asserts `expired.is_expired` and `expired.is_portrait` at `opportunities/tests.py:144-145`; `test_portrait_image_sits_left_of_content` asserts `portrait.is_portrait` at line 164).
- No direct unit tests for `hash_ip` (`tracking/utils.py`), `days_left` (`opportunities/templatetags/opp_tags.py`), `_detect_device`/`_detect_browser` (`tracking/views.py`), `photo_url` (`opportunities/models.py`), or the `seed_demo`/`seed_team_members` commands.

**Integration Tests:**
- Dominant style: full Django test client requests through URL routing, views, ORM, and templates.
- Covers: index page listing, directory filtering/search, search JSON API (`/api/search/`), detail rendering, expired/portrait card states, breadcrumbs, branding, rich text, about/team/events pages, `/go/<slug>/` click logging and source fallback, `/track/view/<slug>/` pageview logging, `/health/`, `/analytics/` staff auth and range filters.
- Tests assert rendered HTML, often exact strings/classes:
```python
self.assertContains(response, 'id="search-input"')
self.assertIn("govuk-tag--red", closing)
self.assertIn('aria-label="Breadcrumb"', detail)
self.assertIn("BreadcrumbList", detail)
```
(`opportunities/tests.py:68, 249, 179-182`)
- This is intentionally markup-aware but brittle: changing a GOV.UK class or visible copy breaks tests. Update the assertion and the implementation together when the copy/class is intentionally changed.

**E2E Tests:**
- None. No Playwright, Cypress, Selenium, or browser test configuration exists in the project.
- The `.agents/skills/webapp-testing/` and `.agents/skills/e2e-testing`-style skill assets are generic vendored skill material, not a project test suite. Do not treat them as coverage.
- JavaScript behavior (live search debounce/fetch, lightbox, nav toggle, dashboard Chart.js rendering, CSV export) is untested. If adding browser coverage, create a separate `e2e/` suite and document its runner; do not mix it into `manage.py test`.

## Common Patterns

**Async Testing:**
- Not used. All views are synchronous and tested with the synchronous Django test client. There are no `async def` tests, `AsyncClient`, or event-loop fixtures.

**Error Testing:**
```python
def test_go_unknown_slug_404s(self):
    self.assertEqual(self.client.get("/go/nope/").status_code, 404)
```
(`tracking/tests.py:47-48`)

- For validation fallback, assert the persisted value rather than the HTTP status:
```python
def test_invalid_source_falls_back_to_direct(self):
    self.client.get("/go/internship-a/?utm_source=spam")
    self.assertEqual(ClickEvent.objects.first().utm_source, "direct")
```
(`tracking/tests.py:50-52`)

**Auth Testing:**
```python
def test_analytics_requires_staff(self):
    self.assertEqual(self.client.get("/analytics/").status_code, 302)
    User = get_user_model()
    user = User.objects.create_user("staff", password="x", is_staff=True)
    self.client.force_login(user)
    self.assertEqual(self.client.get("/analytics/").status_code, 200)
```
(`tracking/tests.py:59-64`)

- Anonymous access is asserted as a 302 redirect (to `LOGIN_URL = "/admin/login/"`), not a 403. Test both anonymous and staff-authenticated states for protected pages.
- `get_user_model()` is imported inside the test module and called inside the test; usernames must be unique across the class because `setUpTestData` and individual tests share the test database namespace. Existing tests use `"staff"` and `"staff2"`.

**JSON API Testing:**
```python
def test_api_search_returns_card_fragments(self):
    response = self.client.get("/api/search/", {"q": "internship"})
    self.assertEqual(response.status_code, 200)
    self.assertEqual(response["Content-Type"], "application/json")
    data = response.json()
    self.assertEqual(data["count"], 1)
    self.assertIn("Internship A", data["html"])
    self.assertIn("/internship-a/", data["html"])
```
(`opportunities/tests.py:108-115`)

- The API returns HTML fragments, so tests assert both the JSON envelope (`query`, `category`, `count`, `html`) and substrings inside `html`.
- Use `self.assertContains(response, ...)` only for HTML responses; it checks the rendered body and is not appropriate for JSON payload fields.

**Lazy imports in tests:**
- Tests import models locally when only one test needs them: `from wagtail.images.models import Image as WagtailImage` inside `test_expired_post_is_tagged_not_hidden` (`opportunities/tests.py:132`), `from .models import TeamMember` inside the DB-team test (`opportunities/tests.py:290`), and `from datetime import timedelta` / `from django.utils import timezone` inside `test_card_deadline_chips` (`opportunities/tests.py:227-228`). Follow this pattern for one-off test dependencies, or add top-level imports if multiple tests need them.

## CI and Test Gates

**GitHub Actions (`.github/workflows/ci.yml`):**
- Triggers: `pull_request` to `main` and `push` to `main`.
- `test` job: Ubuntu, Python `3.12` with pip cache, `pip install -r requirements.txt`, `python manage.py check`, `python manage.py test`.
- `deploy` job: `needs: test`, runs only on `main`, SSHes to the server and runs `git pull --ff-only origin main`, `docker compose up -d --build`, `docker compose run --rm web python manage.py migrate --noinput`, then `curl -fsS http://localhost/health/` (deploy fails if health fails).
- There is **no lint step, no format check, no static type check, and no coverage upload** in CI. Tests and `manage.py check` are the only quality gates.

**Drone (`.drone.yml`):**
- A separate `ssh-deploy` pipeline runs `entrypoint.sh` on a remote host. It does not install dependencies, run tests, or lint; it is deployment-only. Do not rely on it as a test gate.
- `entrypoint.sh` runs `python manage.py migrate`, `collectstatic`, `docker compose up -d --build`, and a `/health/` curl. It assumes a provisioned server.

**Local pre-merge checklist:**
```bash
python manage.py check
python manage.py test
python manage.py makemigrations --check --dry-run   # not run in CI; recommended when models change
```
`makemigrations --check` is not part of CI, but the repo has hand-maintained migrations (`opportunities/migrations/`, `tracking/migrations/`), so verify no migration is missing before merging model changes.

## Test Coverage Gaps

**Health failure path (High):**
- What's not tested: the 503/`degraded` branch of `health` when `connection.ensure_connection()` raises (`namolead/views.py:5-15`).
- Files: `namolead/views.py`; current test only covers the healthy path in `tracking/tests.py:18-23`.
- Risk: a broken database could return the wrong status and mislead the Docker/CI health check.

**Tracking helper units (High):**
- What's not tested: `hash_ip` empty-IP return, salt sensitivity, and deterministic output (`tracking/utils.py:6-10`); `_detect_device` and `_detect_browser` branches (`tracking/views.py:17-46`).
- Files: `tracking/utils.py`, `tracking/views.py`.
- Risk: UA parsing errors silently misreport device/browser analytics; hashing regressions break unique-visitor counts.

**Management commands (Medium):**
- What's not tested: `seed_demo` guard behavior when `SEED_DEMO` is unset or the index already exists (`opportunities/management/commands/seed_demo.py`); `seed_team_members` create/update/image attachment paths (`seed_team_members.py`).
- Files: `opportunities/management/commands/seed_demo.py`, `opportunities/management/commands/seed_team_members.py`.
- Risk: a botched seed can duplicate or overwrite team content; commands are run manually against environments.

**Template filter and model properties (Medium):**
- What's not tested: `days_left` with `None`, past dates, and today (`opportunities/templatetags/opp_tags.py`); `TeamMember.photo_url` with and without a photo (`opportunities/models.py:274-279`); `is_expired`/`is_portrait` with missing image/deadline combinations.
- Files: `opportunities/templatetags/opp_tags.py`, `opportunities/models.py`.
- Risk: deadline chips and portrait layouts can regress without a failing test.

**Telemetry edge cases (Medium):**
- What's not tested: `pageview` for a missing slug (should return 200 and write nothing), `go_redirect` with a missing referrer/user agent, and category-only or `all=1` search API requests.
- Files: `opportunities/views.py:46-73`, `opportunities/views.py:15-42`.
- Risk: silent logging regressions and search API behavior drift.

**Dashboard calculations (Medium):**
- What's not tested: CTR rounding/division-by-zero, `top_source`/`top_category` selection, range-filter boundaries (`today`, `7d`, `30d`, `all`), and device/browser aggregation. Existing tests assert status 200 and a few labels (`tracking/tests.py:66-86`).
- Files: `tracking/views.py:54-184`.
- Risk: analytics numbers can be wrong while the page still renders and tests pass.

**JavaScript and templates (Low unless UI changes are planned):**
- What's not tested: live search fetch/debounce/abort behavior (`namolead/static/js/live-search.js`), lightbox (`lightbox.js`), background effects (`immersive.js`), Chart.js rendering and CSV export (`tracking/templates/tracking/dashboard.html:284-424`).
- Files: `namolead/static/js/*.js`, `tracking/templates/tracking/dashboard.html`.
- Risk: client-side regressions are only caught manually. Browser-based tests would be a new test type; add them outside `manage.py test` if the project adopts Playwright.

**404/detail edge cases (Low):**
- What's not tested: requesting a non-existent Wagtail page path (the Wagtail 404 template), and `OpportunityPage` with no featured image or no deadline on the detail page.
- Files: `opportunities/models.py:107-128`, `opportunities/templates/opportunities/opportunity_page.html`.
- Risk: template branches can fail on `None` values without a test.

---

*Testing analysis: 2026-12-06*
