from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand
from django.utils import timezone
from wagtail.images import get_image_model
from wagtail.models import Page, Site

from opportunities.models import (
    AchievementType,
    OpportunityIndexPage,
    SuccessStoryIndexPage,
    SuccessStoryPage,
)


class Command(BaseCommand):
    help = "Seed the Wagtail Success Stories index page and Ananya Kandale's GIC internship story. Safe to re-run."

    def handle(self, *args, **options):
        home = OpportunityIndexPage.objects.first()
        if home is None:
            root = Page.objects.filter(depth=1).first()
            if root is None:
                self.stderr.write("No Wagtail root page found; run migrations first.")
                return
            home = root.add_child(instance=OpportunityIndexPage(title="Home"))
            site = Site.objects.first()
            if site is not None:
                site.root_page = home
                site.save()

        story_index = SuccessStoryIndexPage.objects.child_of(home).first()
        if story_index is None:
            story_index = home.add_child(
                instance=SuccessStoryIndexPage(
                    title="Student Success Stories",
                    slug="success-stories",
                    intro=(
                        "Celebrating NamoLead students who turned verified opportunities "
                        "into real internships, placements, and career milestones."
                    ),
                    cta_heading="Looking for internships or job opportunities?",
                    cta_body=(
                        "Connect with NamoLead for curated, verified openings — or refer "
                        "someone you know who is looking for opportunities."
                    ),
                )
            )
            story_index.save_revision().publish()
            self.stdout.write(self.style.SUCCESS(f"Created Success Stories index page at {story_index.url}"))
        else:
            self.stdout.write(f"Success Stories index page already exists at {story_index.url}")

        Image = get_image_model()
        poster_path = Path(settings.BASE_DIR) / "namolead" / "static" / "img" / "success" / "ananya-kandale-gic.jpg"
        wagtail_img = None
        if poster_path.exists():
            img_title = "Ananya Kandale - GIC Internship Success Story"
            wagtail_img = Image.objects.filter(title=img_title).first()
            if wagtail_img is None:
                with open(poster_path, "rb") as f:
                    wagtail_img = Image(title=img_title)
                    wagtail_img.file.save("ananya-kandale-gic.jpg", File(f), save=True)
                self.stdout.write(self.style.SUCCESS(f"Created Wagtail Image: {wagtail_img.title}"))
            else:
                self.stdout.write(f"Using existing Wagtail Image: {wagtail_img.title}")

        slug = "ananya-kandale-gic-internship"
        story = SuccessStoryPage.objects.child_of(story_index).filter(slug=slug).first()

        story_body_html = (
            "<p><strong>Another NamoLead Success Story!</strong></p>"
            "<p>A big congratulations to <strong>Ananya Kandale</strong> on successfully securing "
            "an internship at <strong>GIC – General Industrial Controls Pvt. Ltd.</strong>!</p>"
            "<p>We are proud to be a part of her journey and happy to have facilitated this "
            "industry opportunity through NamoLead.</p>"
            "<p>At NamoLead, we believe every student deserves access to the right opportunities, "
            "guidance, and exposure to grow professionally.</p>"
            "<blockquote>One achievement, one new beginning, and another step towards a brighter "
            "future! Your Journey. Our Pride.</blockquote>"
            "<h3>Looking for internships or job opportunities?</h3>"
            "<p>Connect with NamoLead! Know someone looking for opportunities? Refer them to us.</p>"
            "<p><em>NamoLead – Connecting Opportunities. Empowering Students.</em></p>"
        )

        story_fields = dict(
            title="Ananya Kandale — Internship at GIC (General Industrial Controls Pvt. Ltd.)",
            student_name="Ananya Kandale",
            achievement_type=AchievementType.INTERNSHIP,
            role_or_program="Internship Selection",
            organization="GIC – General Industrial Controls Pvt. Ltd.",
            achieved_date=timezone.localdate(),
            featured_image=wagtail_img,
            short_summary=(
                "A big congratulations to Ananya Kandale on successfully securing an internship "
                "at GIC – General Industrial Controls Pvt. Ltd.! Facilitated through NamoLead."
            ),
            story_body=story_body_html,
            student_quote=(
                "One achievement, one new beginning, and another step towards a brighter future! "
                "Your Journey. Our Pride."
            ),
            hashtags=(
                "#NamoLead #AnanyaKandale #StudentSuccess #InternshipSelection "
                "#GIC #CareerOpportunities #LearnLeadGrow"
            ),
            is_featured=True,
        )

        if story is None:
            story = story_index.add_child(
                instance=SuccessStoryPage(slug=slug, **story_fields)
            )
            story.save_revision().publish()
            self.stdout.write(self.style.SUCCESS(f"Published success story: {story.url}"))
        else:
            for key, value in story_fields.items():
                setattr(story, key, value)
            story.save_revision().publish()
            self.stdout.write(self.style.SUCCESS(f"Updated and published success story: {story.url}"))
