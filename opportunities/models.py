from django.core.exceptions import ValidationError
from django.db import OperationalError, ProgrammingError, models
from django.db.models import F, Q
from django.utils import timezone
from datetime import timedelta
from modelcluster.fields import ParentalKey
from wagtail.admin.panels import FieldPanel, InlinePanel, MultiFieldPanel
from wagtail.fields import RichTextField
from wagtail.models import Page, Orderable
from wagtail.search import index
from wagtail.snippets.models import register_snippet


class Category(models.TextChoices):
    INTERNSHIP = "internship", "Internship"
    SIMULATION = "simulation", "Virtual Job Simulation"
    GOVT_DEFENSE = "govt-defense", "Govt / Defense"
    SCHOLARSHIP = "scholarship", "Scholarship"
    HACKATHON = "hackathon", "Hackathon"
    CERTIFICATION = "certification", "Certification"


class ApplyMethod(models.TextChoices):
    DIRECT = "direct", "Direct official link"
    DM = "dm", "DM NamoLead on Instagram"


class OpportunityIndexPage(Page):
    max_count = 1
    subpage_types = ["OpportunityPage", "SuccessStoryIndexPage"]

    def get_context(self, request):
        ctx = super().get_context(request)
        all_live = OpportunityPage.objects.child_of(self).live().order_by("-first_published_at")
        week_ago = timezone.now() - timedelta(days=7)

        # Home page spotlights the latest 4 curated opportunities
        ctx["latest_opportunities"] = all_live[:4]
        ctx["opportunities"] = ctx["latest_opportunities"]
        ctx["radar"] = all_live[:3]
        ctx["ticker_items"] = all_live[:8]
        ctx["stats"] = {
            "live": all_live.count(),
            "categories": len(Category.choices),
            "this_week": all_live.filter(first_published_at__gte=week_ago).count(),
        }
        ctx["categories"] = Category.choices
        try:
            ctx["success_stories_page"] = (
                SuccessStoryIndexPage.objects.child_of(self).live().first()
            )
            ctx["success_stories"] = list(
                SuccessStoryPage.objects.live()
                .order_by("-is_featured", F("achieved_date").desc(nulls_last=True), "-first_published_at")[:2]
            )
        except (OperationalError, ProgrammingError):
            ctx["success_stories_page"] = None
            ctx["success_stories"] = []
        ctx["breadcrumbs"] = []
        return ctx



class OpportunityPage(Page):
    parent_page_types = ["OpportunityIndexPage"]
    subpage_types = []

    category = models.CharField(max_length=32, choices=Category.choices, default=Category.INTERNSHIP)
    organization = models.CharField(max_length=128, blank=True)
    short_description = models.TextField(
        max_length=2000,
        blank=True,
        help_text="The main paragraph shown on the card and post page.",
    )
    body = RichTextField(
        blank=True,
        features=[
            "h2",
            "h3",
            "bold",
            "italic",
            "ol",
            "ul",
            "link",
            "document-link",
            "image",
            "embed",
            "hr",
        ],
        help_text="The full post. Headings, lists, links, inline images and embeds are supported.",
    )
    deadline = models.DateField(
        null=True,
        blank=True,
        help_text="Optional application deadline. The post stays listed but is tagged as missed after this date.",
    )
    featured_image = models.ForeignKey(
        "wagtailimages.Image",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text="Card image. Landscape fills the page top; vertical images sit left of the content.",
    )
    apply_method = models.CharField(
        max_length=16,
        choices=ApplyMethod.choices,
        default=ApplyMethod.DIRECT,
        help_text=(
            "Direct: send visitors to the official application page. "
            "DM: show instructions to message @namoleads on Instagram instead."
        ),
    )
    apply_url = models.URLField(
        blank=True,
        help_text=(
            "Official application URL. Required for direct-apply posts; "
            "leave blank when the application method is DM."
        ),
    )
    dm_instructions = models.TextField(
        blank=True,
        default="",
        max_length=1000,
        help_text=(
            "Optional text shown above the DM button. Leave blank to use the "
            "default: message @namoleads with the role title and a short intro."
        ),
    )
    is_industry_partner = models.BooleanField(
        default=False,
        help_text="Show an 'Industry & Career Partner' badge on the card and post page.",
    )

    content_panels = Page.content_panels + [
        FieldPanel("category"),
        FieldPanel("organization"),
        FieldPanel("is_industry_partner"),
        FieldPanel("featured_image"),
        FieldPanel("deadline"),
        FieldPanel("body"),
        InlinePanel("gallery_images", heading="More images", label="Image"),
        FieldPanel("short_description"),
        MultiFieldPanel(
            [
                FieldPanel("apply_method"),
                FieldPanel("apply_url"),
                FieldPanel("dm_instructions"),
            ],
            heading="How to apply",
        ),
    ]

    search_fields = Page.search_fields + [
        index.SearchField("organization"),
        index.SearchField("short_description"),
        index.SearchField("body"),
    ]

    @property
    def is_dm_apply(self):
        return self.apply_method == ApplyMethod.DM

    def clean(self):
        super().clean()
        if self.apply_method == ApplyMethod.DIRECT and not self.apply_url:
            raise ValidationError(
                {"apply_url": "A direct-apply post needs an official application URL."}
            )

    @property
    def is_portrait(self):
        return bool(
            self.featured_image
            and self.featured_image.height
            and self.featured_image.height > self.featured_image.width
        )

    @property
    def is_expired(self):
        return bool(self.deadline and self.deadline < timezone.localdate())

    def get_context(self, request, *args, **kwargs):
        ctx = super().get_context(request, *args, **kwargs)
        base = request.build_absolute_uri("/")
        ctx["breadcrumbs"] = [
            {"title": "Home", "url": base},
            {"title": "Opportunities", "url": base},
            {"title": self.get_category_display(), "url": f"{base}?category={self.category}"},
            {"title": self.title, "url": ""},
        ]
        return ctx


class OpportunityGalleryImage(Orderable):
    page = ParentalKey("opportunities.OpportunityPage", related_name="gallery_images")
    image = models.ForeignKey(
        "wagtailimages.Image",
        on_delete=models.CASCADE,
        related_name="+",
        verbose_name="Image",
    )
    caption = models.CharField(max_length=255, blank=True)

    panels = [
        FieldPanel("image"),
        FieldPanel("caption"),
    ]


@register_snippet
class TeamMember(models.Model):
    """
    A team member managed via the Wagtail CMS snippets interface.
    Go to /cms/snippets/opportunities/teammember/ to add / edit / reorder.
    """

    class Tier(models.TextChoices):
        FOUNDER = "founder", "Founder / President"
        HEAD = "head", "Department Head"
        EXECUTIVE = "executive", "Operations Executive"

    # ── Core identity ───────────────────────────────────────────────────────
    name = models.CharField(
        max_length=128,
        help_text="Full name (e.g. Pranav Agarkar) or role title (e.g. Technical Head).",
    )
    role = models.CharField(
        max_length=128,
        help_text="Displayed designation label below the name.",
    )
    department = models.CharField(
        max_length=64,
        blank=True,
        help_text="Short department tag shown on the card (e.g. 'Engineering & Tech').",
    )
    tier = models.CharField(
        max_length=16,
        choices=Tier.choices,
        default=Tier.HEAD,
        help_text="Controls which section this member appears in on the team page.",
    )

    # ── Photo ────────────────────────────────────────────────────────────────
    photo = models.ForeignKey(
        "wagtailimages.Image",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text="Upload a portrait photo. Will be displayed as a circle crop; square or portrait images work best.",
    )

    # ── Bio ──────────────────────────────────────────────────────────────────
    bio = models.TextField(
        max_length=400,
        blank=True,
        help_text="Short one- or two-sentence description shown on the card.",
    )
    quote = models.TextField(
        max_length=500,
        blank=True,
        help_text="Optional pull-quote (displayed only on the Founder spotlight).",
    )

    # ── Social links ─────────────────────────────────────────────────────────
    instagram_url = models.URLField(
        blank=True,
        help_text="Instagram profile URL. Leave blank if none.",
    )
    linkedin_url = models.URLField(blank=True, help_text="LinkedIn profile URL. Leave blank if none.")
    github_url = models.URLField(blank=True, help_text="GitHub profile URL. Leave blank if none (button will be hidden).")
    portfolio_url = models.URLField(blank=True, help_text="Personal website or portfolio URL. Leave blank if none.")
    email = models.EmailField(blank=True, help_text="Public contact email address. Leave blank if none.")

    # ── Display control ───────────────────────────────────────────────────────
    sort_order = models.PositiveSmallIntegerField(
        default=0,
        help_text="Lower numbers appear first within their tier section.",
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Uncheck to hide this member from the public team page without deleting.",
    )
    academic_year = models.CharField(
        max_length=16,
        default="2026–27",
        help_text="Academic year label (e.g. 2026–27).",
    )

    # ── Wagtail admin panels ─────────────────────────────────────────────────
    panels = [
        MultiFieldPanel(
            [
                FieldPanel("name"),
                FieldPanel("role"),
                FieldPanel("department"),
                FieldPanel("tier"),
                FieldPanel("academic_year"),
            ],
            heading="Identity",
        ),
        FieldPanel("photo"),
        MultiFieldPanel(
            [
                FieldPanel("bio"),
                FieldPanel("quote"),
            ],
            heading="Content",
        ),
        MultiFieldPanel(
            [
                FieldPanel("instagram_url"),
                FieldPanel("linkedin_url"),
                FieldPanel("github_url"),
                FieldPanel("portfolio_url"),
                FieldPanel("email"),
            ],
            heading="Social Links (Only filled links are displayed on the website)",
        ),
        MultiFieldPanel(
            [
                FieldPanel("sort_order"),
                FieldPanel("is_active"),
            ],
            heading="Display Settings",
        ),
    ]

    class Meta:
        ordering = ["sort_order", "id"]
        verbose_name = "Team Member"
        verbose_name_plural = "Team Members"

    def __str__(self):
        return f"{self.name} - {self.role}"

    @property
    def photo_url(self):
        """Returns the URL of the photo, or an empty string if not set."""
        if self.photo:
            return self.photo.file.url
        return ""


class AchievementType(models.TextChoices):
    INTERNSHIP = "internship", "Internship Selection"
    PLACEMENT = "placement", "Full-Time / Placement"
    SCHOLARSHIP = "scholarship", "Scholarship / Fellowship"
    HACKATHON = "hackathon", "Hackathon / Competition"
    CERTIFICATION = "certification", "Certification / Program"


class SuccessStoryIndexPage(Page):
    """Wagtail-managed index page at /success-stories/ listing student achievements."""

    max_count = 1
    parent_page_types = ["OpportunityIndexPage"]
    subpage_types = ["SuccessStoryPage"]

    intro = models.TextField(
        blank=True,
        max_length=1000,
        default=(
            "Celebrating NamoLead students who turned verified opportunities "
            "into real internships, placements, and career milestones."
        ),
        help_text="Lead paragraph shown at the top of the Success Stories page.",
    )
    cta_heading = models.CharField(
        max_length=160,
        blank=True,
        default="Looking for internships or job opportunities?",
        help_text="Heading for the connect & referral call-to-action at the bottom of the page.",
    )
    cta_body = models.TextField(
        blank=True,
        max_length=600,
        default=(
            "Connect with NamoLead for curated, verified opportunities, or refer "
            "someone you know who is looking for their next break."
        ),
        help_text="Supporting copy in the bottom call-to-action banner.",
    )

    content_panels = Page.content_panels + [
        FieldPanel("intro"),
        MultiFieldPanel(
            [
                FieldPanel("cta_heading"),
                FieldPanel("cta_body"),
            ],
            heading="Bottom Call to Action",
        ),
    ]

    class Meta:
        verbose_name = "Success Stories Index Page"

    def get_context(self, request, *args, **kwargs):
        ctx = super().get_context(request, *args, **kwargs)
        active_type = request.GET.get("type", "").strip()
        all_stories = (
            SuccessStoryPage.objects.child_of(self)
            .live()
            .order_by("-is_featured", F("achieved_date").desc(nulls_last=True), "-first_published_at")
        )
        filtered = all_stories
        if active_type in AchievementType.values:
            filtered = all_stories.filter(achievement_type=active_type)
        else:
            active_type = ""

        featured_story = None
        grid_stories = filtered
        if not active_type and filtered.exists():
            featured_story = filtered.first()
            grid_stories = filtered.exclude(pk=featured_story.pk)

        base = request.build_absolute_uri("/")
        ctx.update(
            {
                "stories": filtered,
                "featured_story": featured_story,
                "grid_stories": grid_stories,
                "total_stories": all_stories.count(),
                "achievement_types": AchievementType.choices,
                "active_type": active_type,
                "breadcrumbs": [
                    {"title": "Home", "url": base},
                    {"title": self.title, "url": ""},
                ],
            }
        )
        return ctx


class SuccessStoryPage(Page):
    """Individual student success story managed in Wagtail CMS."""

    parent_page_types = ["SuccessStoryIndexPage"]
    subpage_types = []

    student_name = models.CharField(
        max_length=128,
        help_text="Full name of the student (e.g. Ananya Kandale).",
    )
    achievement_type = models.CharField(
        max_length=32,
        choices=AchievementType.choices,
        default=AchievementType.INTERNSHIP,
    )
    role_or_program = models.CharField(
        max_length=160,
        blank=True,
        default="Internship Selection",
        help_text="Role, selection title, or program name (e.g. Internship Selection, Software Intern).",
    )
    organization = models.CharField(
        max_length=160,
        help_text="Company or organization name (e.g. GIC – General Industrial Controls Pvt. Ltd.).",
    )
    college_or_city = models.CharField(
        max_length=128,
        blank=True,
        help_text="Optional college, branch, or city.",
    )
    achieved_date = models.DateField(
        null=True,
        blank=True,
        help_text="Date of selection or announcement.",
    )
    featured_image = models.ForeignKey(
        "wagtailimages.Image",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text="Success story poster or student photo. Portrait posters sit beside the story; landscape banners span the top.",
    )
    short_summary = models.TextField(
        max_length=600,
        blank=True,
        help_text="Short congratulations summary shown on cards and at the top of the story.",
    )
    story_body = RichTextField(
        blank=True,
        features=[
            "h2",
            "h3",
            "bold",
            "italic",
            "ol",
            "ul",
            "link",
            "blockquote",
            "image",
            "hr",
        ],
        help_text="Full success story post content.",
    )
    student_quote = models.TextField(
        max_length=600,
        blank=True,
        help_text="Optional highlighted quote or reflection.",
    )
    hashtags = models.CharField(
        max_length=255,
        blank=True,
        help_text="Optional hashtags (e.g. #NamoLead #StudentSuccess #LearnLeadGrow).",
    )
    is_featured = models.BooleanField(
        default=False,
        help_text="Highlight this story as the featured spotlight on the Success Stories page.",
    )
    related_opportunity = models.ForeignKey(
        "opportunities.OpportunityPage",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="success_stories",
        help_text="Optional link to the NamoLead opportunity listing that led to this selection.",
    )

    content_panels = Page.content_panels + [
        MultiFieldPanel(
            [
                FieldPanel("student_name"),
                FieldPanel("achievement_type"),
                FieldPanel("role_or_program"),
                FieldPanel("organization"),
                FieldPanel("college_or_city"),
                FieldPanel("achieved_date"),
                FieldPanel("is_featured"),
            ],
            heading="Student & Achievement",
        ),
        MultiFieldPanel(
            [
                FieldPanel("featured_image"),
                InlinePanel("gallery_images", heading="More photos", label="Photo"),
            ],
            heading="Media",
        ),
        MultiFieldPanel(
            [
                FieldPanel("short_summary"),
                FieldPanel("story_body"),
                FieldPanel("student_quote"),
                FieldPanel("hashtags"),
                FieldPanel("related_opportunity"),
            ],
            heading="Story Content",
        ),
    ]

    search_fields = Page.search_fields + [
        index.SearchField("student_name"),
        index.SearchField("organization"),
        index.SearchField("role_or_program"),
        index.SearchField("short_summary"),
        index.SearchField("story_body"),
    ]

    class Meta:
        verbose_name = "Success Story Page"
        verbose_name_plural = "Success Story Pages"

    @property
    def is_portrait(self):
        return bool(
            self.featured_image
            and self.featured_image.height
            and self.featured_image.height > self.featured_image.width
        )

    @property
    def hashtag_list(self):
        if not self.hashtags:
            return []
        raw = [part.strip().lstrip(",") for part in self.hashtags.replace(",", " ").split()]
        return [tag if tag.startswith("#") else f"#{tag}" for tag in raw if tag]

    def get_context(self, request, *args, **kwargs):
        ctx = super().get_context(request, *args, **kwargs)
        base = request.build_absolute_uri("/")
        parent = self.get_parent()
        parent_title = parent.title if parent else "Success Stories"
        parent_url = parent.get_url(request) if parent else f"{base}success-stories/"
        ctx["breadcrumbs"] = [
            {"title": "Home", "url": base},
            {"title": parent_title, "url": parent_url},
            {"title": self.student_name or self.title, "url": ""},
        ]
        return ctx


class SuccessStoryGalleryImage(Orderable):
    page = ParentalKey("opportunities.SuccessStoryPage", related_name="gallery_images")
    image = models.ForeignKey(
        "wagtailimages.Image",
        on_delete=models.CASCADE,
        related_name="+",
        verbose_name="Image",
    )
    caption = models.CharField(max_length=255, blank=True)

    panels = [
        FieldPanel("image"),
        FieldPanel("caption"),
    ]
