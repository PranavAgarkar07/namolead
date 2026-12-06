from django.core.management.base import BaseCommand
from wagtail.models import Page, Site

from opportunities.models import OpportunityIndexPage


class Command(BaseCommand):
    help = "Create the opportunity index at / on a fresh database. Safe to re-run."

    def handle(self, *args, **options):
        if OpportunityIndexPage.objects.exists():
            self.stdout.write("Opportunity index already exists; nothing to do.")
            return

        root = Page.objects.filter(depth=1).first()
        if root is None:
            self.stderr.write("No Wagtail root page found; run migrations first.")
            return

        index = root.add_child(instance=OpportunityIndexPage(title="Home"))
        site = Site.objects.first()
        if site is None:
            Site.objects.create(
                hostname="localhost",
                port=80,
                site_name="NamoLead",
                root_page=index,
                is_default_site=True,
            )
        else:
            site.root_page = index
            site.save()

        self.stdout.write(
            self.style.SUCCESS(f"Created the home page at / (page id {index.id}).")
        )
