from django.db import models


class ClickEvent(models.Model):
    class ClickType(models.TextChoices):
        APPLY = "apply", "Apply"
        DM = "dm", "DM"

    opportunity = models.ForeignKey(
        "opportunities.OpportunityPage", null=True, on_delete=models.SET_NULL, related_name="clicks"
    )
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)
    referrer = models.CharField(max_length=255, blank=True)
    user_agent = models.CharField(max_length=255, blank=True)
    hashed_ip = models.CharField(max_length=64, blank=True)
    utm_source = models.CharField(max_length=32, blank=True, default="direct")
    click_type = models.CharField(
        max_length=16,
        choices=ClickType.choices,
        default=ClickType.APPLY,
        help_text="Official application click or Instagram DM click.",
    )


class PageView(models.Model):
    opportunity = models.ForeignKey(
        "opportunities.OpportunityPage", null=True, on_delete=models.SET_NULL, related_name="views"
    )
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)
    hashed_ip = models.CharField(max_length=64, blank=True)
