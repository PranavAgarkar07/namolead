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

    def test_x_forwarded_for_and_ip_device_bifurcations(self):
        User = get_user_model()
        user = User.objects.create_user("staff4", password="x", is_staff=True)

        mobile_ua = (
            "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/124.0.0.0 Mobile Safari/537.36 Instagram 320.0"
        )
        desktop_ua = (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        )
        bot_ua = "WhatsApp/2.23.20.0 A"

        # Mobile user lands on homepage with utm_source=instagram, then clicks apply
        self.client.get(
            "/?utm_source=instagram",
            HTTP_X_FORWARDED_FOR="203.0.113.45, 10.0.0.1",
            HTTP_USER_AGENT=mobile_ua,
        )
        self.client.get(
            "/go/internship-a/",
            HTTP_X_FORWARDED_FOR="203.0.113.45, 10.0.0.1",
            HTTP_USER_AGENT=mobile_ua,
        )
        # Desktop user views opportunity page (0 clicks)
        self.client.get(
            "/internship-a/",
            HTTP_X_FORWARDED_FOR="198.51.100.12",
            HTTP_USER_AGENT=desktop_ua,
        )
        # Bot hits opportunity page and should be filtered from human stats
        self.client.get(
            "/internship-a/",
            HTTP_X_FORWARDED_FOR="192.0.2.99",
            HTTP_USER_AGENT=bot_ua,
        )

        self.client.force_login(user)
        response = self.client.get("/analytics/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "203.0.113.0/24")
        self.assertContains(response, "198.51.100.0/24")
        self.assertNotContains(response, "192.0.2.0/24")
        self.assertContains(response, "Mobile")
        self.assertContains(response, "Desktop")
        self.assertContains(response, "Instagram In-App")
        self.assertContains(response, "1 bot hit filtered")
        # Session preserved utm_source=instagram onto /go/internship-a/
        self.assertEqual(ClickEvent.objects.first().utm_source, "instagram")

    def test_zero_click_viewed_opportunity_appears_in_table(self):
        User = get_user_model()
        user = User.objects.create_user("staff5", password="x", is_staff=True)
        self.client.get(
            "/internship-a/",
            HTTP_X_FORWARDED_FOR="203.0.113.10",
            HTTP_USER_AGENT="Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0",
        )
        self.client.force_login(user)
        response = self.client.get("/analytics/")
        self.assertContains(response, "Internship A")
        self.assertContains(response, "1 listings analyzed")