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
    ip_group = models.CharField(max_length=48, blank=True, default="", db_index=True)
    visitor_id = models.CharField(max_length=16, blank=True, default="", db_index=True)
    device_type = models.CharField(max_length=16, blank=True, default="", db_index=True)
    os_name = models.CharField(max_length=24, blank=True, default="", db_index=True)
    browser = models.CharField(max_length=32, blank=True, default="", db_index=True)
    is_bot = models.BooleanField(default=False, db_index=True)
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
    path = models.CharField(max_length=255, blank=True, default="", db_index=True)
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)
    hashed_ip = models.CharField(max_length=64, blank=True)
    ip_group = models.CharField(max_length=48, blank=True, default="", db_index=True)
    visitor_id = models.CharField(max_length=16, blank=True, default="", db_index=True)
    device_type = models.CharField(max_length=16, blank=True, default="", db_index=True)
    os_name = models.CharField(max_length=24, blank=True, default="", db_index=True)
    browser = models.CharField(max_length=32, blank=True, default="", db_index=True)
    is_bot = models.BooleanField(default=False, db_index=True)
    utm_source = models.CharField(max_length=32, blank=True, default="direct")
