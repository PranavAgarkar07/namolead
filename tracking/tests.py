from django.contrib.auth import get_user_model
from django.test import TestCase
from wagtail.models import Page, Site

from opportunities.models import OpportunityIndexPage, OpportunityPage
from .models import ClickEvent, PageView


def seed_site():
    root = Page.objects.filter(depth=1).first()
    index = root.add_child(instance=OpportunityIndexPage(title="Home"))
    site = Site.objects.first()
    site.root_page = index
    site.save()
    return index


class HealthCheckTests(TestCase):
    def test_health_returns_ok(self):
        response = self.client.get("/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")
        self.assertEqual(response.json()["database"], "ok")


class TrackingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        index = seed_site()
        cls.index = index
        cls.opp = index.add_child(
            instance=OpportunityPage(
                title="Internship A",
                category="internship",
                short_description="Great internship",
                apply_url="https://example.com/apply",
            )
        )
        cls.opp.save_revision().publish()

    def test_go_redirect_logs_click_and_302s(self):
        response = self.client.get("/go/internship-a/?utm_source=whatsapp")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, "https://example.com/apply")
        self.assertEqual(ClickEvent.objects.count(), 1)
        self.assertEqual(ClickEvent.objects.first().utm_source, "whatsapp")

    def test_go_unknown_slug_404s(self):
        self.assertEqual(self.client.get("/go/nope/").status_code, 404)

    def test_invalid_source_falls_back_to_direct(self):
        self.client.get("/go/internship-a/?utm_source=spam")
        self.assertEqual(ClickEvent.objects.first().utm_source, "direct")

    def _publish_dm_post(self):
        page = self.index.add_child(
            instance=OpportunityPage(
                title="Partner Role",
                slug="partner-role",
                category="internship",
                short_description="DM-only partner role",
                apply_method="dm",
            )
        )
        page.save_revision().publish()
        return page

    def test_dm_redirect_logs_dm_click_and_opens_instagram(self):
        self._publish_dm_post()
        response = self.client.get("/dm/partner-role/")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, "https://ig.me/m/namoleads")
        event = ClickEvent.objects.get()
        self.assertEqual(event.click_type, "dm")

    def test_go_on_dm_post_redirects_to_dm_without_logging(self):
        self._publish_dm_post()
        response = self.client.get("/go/partner-role/")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, "/dm/partner-role/")
        self.assertEqual(ClickEvent.objects.count(), 0)

    def test_dm_on_direct_post_returns_to_post(self):
        response = self.client.get("/dm/internship-a/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/internship-a/", response.url)
        self.assertEqual(ClickEvent.objects.count(), 0)

    def test_dm_unknown_slug_404s(self):
        self.assertEqual(self.client.get("/dm/nope/").status_code, 404)

    def test_dashboard_breaks_down_apply_and_dm_clicks(self):
        self._publish_dm_post()
        User = get_user_model()
        user = User.objects.create_user("staff3", password="x", is_staff=True)
        self.client.force_login(user)
        self.client.get("/go/internship-a/")
        self.client.get("/dm/partner-role/")
        response = self.client.get("/analytics/")
        self.assertContains(response, "1 apply")
        self.assertContains(response, "1 DM")

    def test_pageview_beacon_logs(self):
        response = self.client.get("/track/view/internship-a/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(PageView.objects.count(), 1)

    def test_analytics_requires_staff(self):
        self.assertEqual(self.client.get("/analytics/").status_code, 302)
        User = get_user_model()
        user = User.objects.create_user("staff", password="x", is_staff=True)
        self.client.force_login(user)
        self.assertEqual(self.client.get("/analytics/").status_code, 200)

    def test_dashboard_shows_stats(self):
        User = get_user_model()
        user = User.objects.create_user("staff", password="x", is_staff=True)
        self.client.force_login(user)
        self.client.get("/go/internship-a/?utm_source=instagram")
        self.client.get("/track/view/internship-a/")
        response = self.client.get("/analytics/")
        self.assertContains(response, "Total clicks")
        self.assertContains(response, "1")

    def test_dashboard_filters_and_range(self):
        User = get_user_model()
        user = User.objects.create_user("staff2", password="x", is_staff=True)
        self.client.force_login(user)
        self.client.get("/go/internship-a/?utm_source=whatsapp")
        self.client.get("/track/view/internship-a/")
        for rng in ["today", "7d", "30d", "all"]:
            response = self.client.get(f"/analytics/?range={rng}")
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, "Real-Time Analytics Dashboard")
            self.assertContains(response, "Live Application Feed")