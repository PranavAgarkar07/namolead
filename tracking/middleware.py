from opportunities.models import OpportunityPage

from .models import PageView
from .utils import extract_telemetry, resolve_utm_source

SKIP_PREFIXES = (
    "/admin/",
    "/django-admin/",
    "/analytics/",
    "/static/",
    "/media/",
    "/health/",
    "/track/",
    "/api/",
    "/go/",
    "/dm/",
    "/favicon.ico",
)


class AnalyticsMiddleware:
    """Record site-wide HTML page views and preserve UTM attribution in session."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method == "GET" and not request.path.startswith(SKIP_PREFIXES):
            source = resolve_utm_source(request)
            if source != "direct" and hasattr(request, "session"):
                request.session["utm_source"] = source

        response = self.get_response(request)

        if (
            request.method == "GET"
            and response.status_code == 200
            and "text/html" in response.get("Content-Type", "")
            and not request.path.startswith(SKIP_PREFIXES)
        ):
            telemetry = extract_telemetry(request)
            opp = None
            slug = request.path.strip("/")
            if slug and "/" not in slug:
                opp = OpportunityPage.objects.live().filter(slug=slug).first()

            PageView.objects.create(
                opportunity=opp,
                path=request.path[:255],
                hashed_ip=telemetry["hashed_ip"],
                ip_group=telemetry["ip_group"],
                visitor_id=telemetry["visitor_id"],
                device_type=telemetry["device_type"],
                os_name=telemetry["os_name"],
                browser=telemetry["browser"],
                is_bot=telemetry["is_bot"],
                utm_source=telemetry["utm_source"],
            )

        return response
