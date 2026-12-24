from datetime import date, timedelta
from io import BytesIO

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from PIL import Image as PILImage
from wagtail.models import Page, Site

from .models import Category, OpportunityIndexPage, OpportunityPage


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


def make_png(width, height):
    buf = BytesIO()
    PILImage.new("RGB", (width, height), (255, 107, 53)).save(buf, format="PNG")
    return SimpleUploadedFile(f"img-{width}x{height}.png", buf.getvalue(), content_type="image/png")


class OpportunityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.index = seed_site()
        cls.intern = publish(
            cls.index,
            title="Internship A",
            category="internship",
            organization="Acme",
            short_description="Great internship",
            apply_url="https://example.com/apply",
        )
        cls.scholar = publish(
            cls.index,
            title="Scholarship B",
            category="scholarship",
            short_description="Funded study",
            apply_url="https://example.com/scholarship",
        )

    def test_index_lists_latest_published_posts(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Internship A")
        self.assertContains(response, "Scholarship B")
        self.assertContains(response, "Latest Opportunities")
        self.assertContains(response, "See All Opportunities")
        self.assertContains(response, "/opportunities/")

    def test_index_hero_socials_and_footer_contact_credit(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "nlc-home-search")
        self.assertContains(response, "nlc-hero__social")
        self.assertContains(response, "nlc-social-btn--wa")
        self.assertContains(response, "nlc-social-btn--ig")
        self.assertContains(response, "nlc-social-btn--li")
        self.assertContains(response, "tel:+919371479131")
        self.assertContains(response, "+91 93714 79131")
        self.assertContains(response, "Pranav Agarkar")

    def test_opportunities_directory_lists_all_posts(self):
        response = self.client.get("/opportunities/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Internship A")
        self.assertContains(response, "Scholarship B")
        self.assertContains(response, "opportunities and career openings")
        self.assertContains(response, 'id="search-input"')

    def test_opportunities_directory_filters_by_category(self):
        response = self.client.get("/opportunities/", {"category": "scholarship"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Scholarship B")
        self.assertNotContains(response, "Internship A")

    def test_job_category_is_available_and_filters_directory(self):
        job = publish(
            self.index,
            title="Graduate Analyst",
            category=Category.JOB,
            organization="Acme",
            short_description="Entry-level role",
            apply_url="https://example.com/jobs/graduate-analyst",
        )

        response = self.client.get("/opportunities/", {"category": Category.JOB})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, job.title)
        self.assertNotContains(response, "Internship A")
        self.assertIn((Category.JOB, "Job"), Category.choices)

    def test_homepage_shows_job_category_tile(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "/opportunities/?category=job")
        self.assertContains(response, "Graduate and entry-level roles")

    def test_opportunities_directory_search_by_title(self):
        response = self.client.get("/opportunities/", {"q": "internship"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Internship A")
        self.assertNotContains(response, "Scholarship B")
        self.assertContains(response, 'id="search-count">1<')

    def test_opportunities_directory_search_by_organization(self):
        response = self.client.get("/opportunities/", {"q": "acme"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Internship A")
        self.assertNotContains(response, "Scholarship B")

    def test_opportunities_directory_search_by_description(self):
        response = self.client.get("/opportunities/", {"q": "funded"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Scholarship B")
        self.assertNotContains(response, "Internship A")

    def test_opportunities_directory_search_respects_category_and_keeps_query(self):
        response = self.client.get("/opportunities/", {"q": "study", "category": "scholarship"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Scholarship B")
        self.assertContains(response, 'value="study"')
        self.assertContains(response, "?category=internship&amp;q=study")

    def test_opportunities_directory_search_no_results_shows_empty_state(self):
        response = self.client.get("/opportunities/", {"q": "zzznomatch"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "No matches found")
        self.assertNotContains(response, "Internship A")

    def test_api_search_returns_card_fragments(self):
        response = self.client.get("/api/search/", {"q": "internship"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/json")
        data = response.json()
        self.assertEqual(data["count"], 1)
        self.assertIn("Internship A", data["html"])
        self.assertIn("/internship-a/", data["html"])

    def test_api_search_respects_category(self):
        response = self.client.get("/api/search/", {"q": "internship", "category": "scholarship"})
        self.assertEqual(response.json()["count"], 0)
        self.assertEqual(response.json()["html"], "")

    def test_api_search_without_query_returns_nothing(self):
        response = self.client.get("/api/search/")
        self.assertEqual(response.json()["count"], 0)

    def test_detail_page_renders(self):
        response = self.client.get("/internship-a/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Great internship")
        self.assertContains(response, "Apply on Official Website")

    def test_dm_post_shows_instagram_button_and_no_official_link(self):
        publish(
            self.index,
            title="Partner Role",
            category="internship",
            organization="Hitachi",
            short_description="Industry partner opening",
            apply_method="dm",
            is_industry_partner=True,
        )
        detail = self.client.get("/partner-role/").content.decode()
        self.assertIn("DM us on Instagram", detail)
        self.assertIn("Industry &amp; Career Partner", detail)
        self.assertIn("/dm/partner-role/", detail)
        self.assertNotIn("Apply on Official Website", detail)
        self.assertNotIn("/go/partner-role/", detail)

    def test_dm_post_badge_appears_on_list_card(self):
        publish(
            self.index,
            title="Partner Card",
            category="simulation",
            short_description="Partner card body",
            apply_method="dm",
            is_industry_partner=True,
        )
        card = self.client.get("/api/search/", {"q": "Partner Card"}).json()["html"]
        self.assertIn("Partner Card", card)
        self.assertIn("Industry &amp; Career Partner", card)

    def test_direct_post_requires_apply_url(self):
        page = OpportunityPage(
            title="No URL",
            slug="no-url",
            category="internship",
            short_description="Missing apply URL",
            apply_method="direct",
        )
        with self.assertRaises(ValidationError) as ctx:
            page.clean()
        self.assertIn("apply_url", ctx.exception.message_dict)

    def test_dm_post_does_not_require_apply_url(self):
        page = OpportunityPage(
            title="DM Valid",
            slug="dm-valid",
            category="internship",
            short_description="DM post without URL",
            apply_method="dm",
        )
        try:
            page.clean()
        except ValidationError as exc:
            self.assertNotIn("apply_url", exc.message_dict)

    def test_expired_post_is_tagged_not_hidden(self):
        from wagtail.images.models import Image as WagtailImage

        img = WagtailImage.objects.create(title="Wide", file=make_png(2, 1))
        expired = publish(
            self.index,
            title="Expired Post",
            category="internship",
            short_description="Too late",
            apply_url="https://example.com/expired",
            deadline=date.today() - timedelta(days=1),
            featured_image=img,
        )
        self.assertTrue(expired.is_expired)
        self.assertFalse(expired.is_portrait)
        card = self.client.get("/").content.decode()
        self.assertIn("Expired Post", card)
        self.assertIn('govuk-tag--red', card)  # GOV.UK red tag for closed/expired
        detail = self.client.get("/expired-post/").content.decode()
        self.assertIn("Deadline passed", detail)

    def test_portrait_image_uses_bounded_detail_viewer(self):
        from wagtail.images.models import Image as WagtailImage

        img = WagtailImage.objects.create(title="Tall", file=make_png(1, 2))
        portrait = publish(
            self.index,
            title="Portrait Post",
            category="hackathon",
            short_description="Tall image post",
            apply_url="https://example.com/tall",
            featured_image=img,
        )
        self.assertTrue(portrait.is_portrait)
        detail = self.client.get("/portrait-post/").content.decode()
        self.assertIn('class="nlc-opportunity-intro', detail)
        self.assertIn('class="nlc-opportunity-media"', detail)
        self.assertIn('class="nlc-opportunity-media__zoom"', detail)
        self.assertIn('class="nlc-opportunity-action"', detail)
        self.assertIn("data-lightbox", detail)  # Lightbox attribute present
        self.assertIn("data-lightbox-src=", detail)

    def test_breadcrumb_navigation(self):
        publish(
            self.index,
            title="Breadcrumb Post",
            category="scholarship",
            short_description="Crumb",
            apply_url="https://example.com/crumb",
        )
        detail = self.client.get("/breadcrumb-post/").content.decode()
        self.assertIn('aria-label="Breadcrumb"', detail)
        self.assertIn("?category=scholarship", detail)
        self.assertIn('aria-current="page"', detail)
        self.assertIn("BreadcrumbList", detail)
        opps = self.client.get("/opportunities/").content.decode()
        self.assertIn('aria-label="Breadcrumb"', opps)

    def test_logo_and_branding_everywhere(self):
        index = self.client.get("/").content.decode()
        # GOV.UK header contains logo SVG and NamoLead wordmark
        self.assertIn("govuk-header__logotype", index)
        self.assertIn("NamoLead", index)
        self.assertIn("apple-touch-icon.png", index)
        self.assertIn("og:image", index)
        self.assertIn("og-cover.png", index)

    def test_card_responsive_layout_for_image_orientation(self):
        from wagtail.images.models import Image as WagtailImage

        tall = WagtailImage.objects.create(title="Tall", file=make_png(1, 2))
        wide = WagtailImage.objects.create(title="Wide", file=make_png(2, 1))
        publish(
            self.index,
            title="Portrait Card",
            category="internship",
            short_description="Tall image",
            apply_url="https://example.com/tall",
            featured_image=tall,
        )
        publish(
            self.index,
            title="Landscape Card",
            category="internship",
            short_description="Wide image",
            apply_url="https://example.com/wide",
            featured_image=wide,
        )
        # GOV.UK card: both portrait and landscape show image + metadata + title
        portrait_card = self.client.get("/api/search/", {"q": "Portrait Card"}).json()["html"]
        self.assertIn("Portrait Card", portrait_card)
        self.assertIn("nlc-card", portrait_card)  # GOV.UK card class
        self.assertIn("govuk-tag", portrait_card)  # Category tag
        landscape_card = self.client.get("/api/search/", {"q": "Landscape Card"}).json()["html"]
        self.assertIn("Landscape Card", landscape_card)
        self.assertIn("nlc-card", landscape_card)
        self.assertIn("govuk-tag", landscape_card)

    def test_card_deadline_chips(self):
        from datetime import timedelta
        from django.utils import timezone

        local_today = timezone.localdate()
        publish(
            self.index,
            title="Closing Soon",
            category="scholarship",
            short_description="Chip urgent",
            apply_url="https://example.com/soon",
            deadline=local_today + timedelta(days=3),
        )
        publish(
            self.index,
            title="Closing Later",
            category="scholarship",
            short_description="Chip normal",
            apply_url="https://example.com/later",
            deadline=local_today + timedelta(days=30),
        )
        # GOV.UK card uses govuk-tag--red for urgent/closing soon, govuk-tag--grey for normal
        closing = self.client.get("/api/search/", {"q": "Closing Soon"}).json()["html"]
        self.assertIn("govuk-tag--red", closing)  # Red tag for imminent deadline
        target_date = local_today + timedelta(days=3)
        self.assertIn(f"Closes {target_date.day} {target_date.strftime('%b')}", closing)
        later = self.client.get("/api/search/", {"q": "Closing Later"}).json()["html"]
        self.assertIn("govuk-tag", later)  # Has a tag (grey for non-urgent)
        self.assertNotIn("govuk-tag--red", later)  # Not urgent

    def test_rich_body_renders(self):
        rich = publish(
            self.index,
            title="Rich Post",
            category="certification",
            short_description="Lead text",
            apply_url="https://example.com/rich",
            body="<p>Full <b>details</b> here</p>",
        )
        detail = self.client.get("/rich-post/").content.decode()
        self.assertIn("rich-text", detail)
        self.assertIn("Full <b>details</b> here", detail)

    def test_about_page_renders_successfully(self):
        response = self.client.get("/about/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "What is NamoLead?")
        self.assertContains(response, "Aim to Start NamoLead")
        self.assertContains(response, "Purpose &amp; Student Benefits")
        self.assertContains(response, "Our Future Aim &amp; Roadmap")
        self.assertContains(response, "AI Career &amp; Opportunity Chatbot")
        self.assertContains(response, "WhatsApp")

    def test_team_page_renders_successfully(self):
        response = self.client.get("/team/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Namokar Raka")
        self.assertContains(response, "Founder Spotlight")
        self.assertContains(response, "Core Team Members")
        self.assertContains(response, "Technical Head")
        # When founder has no github, github profile link should NOT be present
        self.assertNotContains(response, "GitHub Profile")

    def test_team_page_renders_with_database_team_members(self):
        from .models import TeamMember

        # Create founder with github and department head without github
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
        TeamMember.objects.create(
            name="Sarah Jenkins",
            role="AI Research Head",
            department="Machine Learning",
            tier=TeamMember.Tier.HEAD,
            bio="Directing AI programs.",
            linkedin_url="https://linkedin.com/in/sarah",
            sort_order=1,
            is_active=True,
        )
        response = self.client.get("/team/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Namokar Raka")
        self.assertContains(response, "Sarah Jenkins")
        self.assertContains(response, "AI Research Head")
        self.assertContains(response, "Machine Learning")
        # Since founder has github, GitHub link should appear
        self.assertContains(response, "https://github.com/example-user")
        self.assertContains(response, "fa-github")  # GitHub icon shown (GOV.UK button with icon)
        # Sarah Jenkins has LinkedIn
        self.assertContains(response, "https://linkedin.com/in/sarah")


    def test_events_page_renders_successfully(self):
        response = self.client.get("/events/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Events &amp; Campus Drives")
        self.assertContains(response, "the Horizon")  # 'Exciting Sessions Are on the Horizon'
        self.assertContains(response, "WhatsApp")
        self.assertContains(response, "Campus Orientation Drives")  # Event type listed


class SuccessStoryTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        from wagtail.images.models import Image as WagtailImage
        from .models import AchievementType, SuccessStoryIndexPage, SuccessStoryPage

        cls.index = seed_site()
        cls.story_index = cls.index.add_child(
            instance=SuccessStoryIndexPage(
                title="Student Success Stories",
                slug="success-stories",
                intro="Celebrating student selections.",
            )
        )
        cls.story_index.save_revision().publish()

        cls.opp = publish(
            cls.index,
            title="GIC Engineering Internship",
            category="internship",
            organization="GIC",
            short_description="Industrial automation internship.",
            apply_url="https://example.com/gic",
        )

        cls.portrait_img = WagtailImage.objects.create(title="Ananya Poster", file=make_png(4, 5))
        cls.story = cls.story_index.add_child(
            instance=SuccessStoryPage(
                title="Ananya Kandale - Internship at GIC",
                slug="ananya-kandale-gic-internship",
                student_name="Ananya Kandale",
                achievement_type=AchievementType.INTERNSHIP,
                role_or_program="Internship Selection",
                organization="GIC – General Industrial Controls Pvt. Ltd.",
                featured_image=cls.portrait_img,
                short_summary="Congratulations to Ananya Kandale on securing an internship at GIC!",
                story_body="<p>Facilitated through <b>NamoLead</b>.</p>",
                student_quote="Your Journey. Our Pride.",
                hashtags="#NamoLead #AnanyaKandale #StudentSuccess",
                is_featured=True,
                related_opportunity=cls.opp,
            )
        )
        cls.story.save_revision().publish()

        cls.second_story = cls.story_index.add_child(
            instance=SuccessStoryPage(
                title="Rohan Sharma - Hackathon Winner",
                slug="rohan-sharma-hackathon",
                student_name="Rohan Sharma",
                achievement_type=AchievementType.HACKATHON,
                role_or_program="First Prize",
                organization="Smart India Hackathon",
                short_summary="Won national track.",
                is_featured=False,
            )
        )
        cls.second_story.save_revision().publish()

    def test_nav_and_footer_link_to_success_stories(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'href="/success-stories/"')
        self.assertContains(response, "Student Success Stories")
        self.assertContains(response, "Ananya Kandale")

    def test_success_story_index_renders_unified_grid_latest_first(self):
        response = self.client.get("/success-stories/")
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertIn("Student Success Stories", html)
        self.assertIn("nlc-story-grid", html)
        self.assertIn("Ananya Kandale", html)
        self.assertIn("GIC – General Industrial Controls Pvt. Ltd.", html)
        self.assertIn("Rohan Sharma", html)
        self.assertIn("Looking for internships or job opportunities?", html)
        # Latest added story appears first in the unified grid
        self.assertLess(html.index("Rohan Sharma"), html.index("Ananya Kandale"))

    def test_success_story_index_filters_by_type(self):
        response = self.client.get("/success-stories/", {"type": "hackathon"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Rohan Sharma")
        self.assertNotContains(response, "Ananya Kandale")

        empty = self.client.get("/success-stories/", {"type": "scholarship"})
        self.assertEqual(empty.status_code, 200)
        self.assertContains(empty, "No stories in this category yet")

    def test_success_story_detail_page_renders_portrait_and_content(self):
        response = self.client.get("/success-stories/ananya-kandale-gic-internship/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ananya Kandale")
        self.assertContains(response, "GIC – General Industrial Controls Pvt. Ltd.")
        self.assertContains(response, "Facilitated through <b>NamoLead</b>.")
        self.assertContains(response, "Your Journey. Our Pride.")
        self.assertContains(response, "nlc-story-layout__media")
        self.assertNotContains(response, "data-lightbox")
        self.assertNotContains(response, "Click to enlarge")
        self.assertContains(response, "/gic-engineering-internship/")
        self.assertContains(response, 'aria-label="Breadcrumb"')
        self.assertContains(response, "BreadcrumbList")

    def test_success_story_detail_landscape_image_uses_sidebar_layout(self):
        from wagtail.images.models import Image as WagtailImage
        from .models import AchievementType, SuccessStoryPage

        wide_img = WagtailImage.objects.create(title="Wide Banner", file=make_png(2, 1))
        wide_story = self.story_index.add_child(
            instance=SuccessStoryPage(
                title="Landscape Story",
                slug="landscape-story",
                student_name="Meera Patel",
                achievement_type=AchievementType.PLACEMENT,
                organization="TechCorp",
                featured_image=wide_img,
                short_summary="Joined TechCorp.",
            )
        )
        wide_story.save_revision().publish()
        response = self.client.get("/success-stories/landscape-story/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "nlc-story-layout__media")
        self.assertNotContains(response, "data-lightbox")
        self.assertNotContains(response, "Click to enlarge")

    def test_seed_success_stories_command_is_idempotent(self):
        from django.core.management import call_command
        from .models import SuccessStoryIndexPage, SuccessStoryPage

        call_command("seed_success_stories")
        call_command("seed_success_stories")
        self.assertEqual(SuccessStoryIndexPage.objects.count(), 1)
        self.assertEqual(
            SuccessStoryPage.objects.filter(slug="ananya-kandale-gic-internship").count(),
            1,
        )

    def test_homepage_survives_unmigrated_success_story_tables(self):
        from unittest.mock import patch
        from django.db import OperationalError

        with patch(
            "opportunities.models.SuccessStoryIndexPage.objects.child_of",
            side_effect=OperationalError("no such table: opportunities_successstoryindexpage"),
        ):
            response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Latest Opportunities")


