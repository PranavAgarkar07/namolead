import hashlib
import re
from datetime import date
from urllib.parse import urlparse

from django.conf import settings

BOT_RE = re.compile(
    r"(bot|crawler|spider|crawling|slurp|facebookexternalhit|whatsapp|"
    r"telegrambot|slackbot|discordbot|curl|wget|python-requests|headless|"
    r"lighthouse|pingdom|uptime)",
    re.IGNORECASE,
)

VALID_SOURCES = {"whatsapp", "instagram", "linkedin", "google", "direct"}


def get_client_ip(request) -> str:
    """Return the real client IP, checking X-Forwarded-For before REMOTE_ADDR."""
    xff = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "")


def hash_ip(request) -> str:
    ip = get_client_ip(request)
    if not ip:
        return ""
    return hashlib.sha256(f"{settings.IP_HASH_SALT}:{ip}".encode()).hexdigest()


def anonymize_ip_group(ip: str) -> str:
    """Mask IPv4 to /24 (x.x.x.0/24) and IPv6 to /64 so networks group without raw PII."""
    if not ip:
        return "unknown"
    if "." in ip:
        parts = ip.split(".")
        if len(parts) == 4:
            return f"{parts[0]}.{parts[1]}.{parts[2]}.0/24"
    if ":" in ip:
        parts = ip.split(":")
        if len(parts) >= 4:
            return ":".join(parts[:4]) + "::/64"
    return "unknown"


def daily_visitor_id(ip: str, ua: str) -> str:
    """Daily rotating 12-char hash for unique visitor counting without cookies."""
    if not ip and not ua:
        return ""
    raw = f"{settings.IP_HASH_SALT}:{date.today().isoformat()}:{ip}:{ua}"
    return hashlib.sha256(raw.encode()).hexdigest()[:12]


def classify_ua(ua: str) -> dict:
    """Extract bot flag, device form factor, OS, and browser/in-app WebView."""
    u = (ua or "").lower()
    is_bot = bool(u and BOT_RE.search(u))

    if is_bot:
        device_type = "Bot"
    elif any(k in u for k in ("ipad", "tablet", "kindle")) or (
        "android" in u and "mobile" not in u
    ):
        device_type = "Tablet"
    elif any(k in u for k in ("mobile", "iphone", "ipod", "android")):
        device_type = "Mobile"
    else:
        device_type = "Desktop"

    if "android" in u:
        os_name = "Android"
    elif any(k in u for k in ("iphone", "ipad", "ipod")):
        os_name = "iOS"
    elif "windows" in u:
        os_name = "Windows"
    elif "macintosh" in u or "mac os" in u:
        os_name = "macOS"
    elif "linux" in u:
        os_name = "Linux"
    else:
        os_name = "Other"

    if "instagram" in u:
        browser = "Instagram In-App"
    elif "whatsapp" in u:
        browser = "WhatsApp"
    elif "fban" in u or "fbav" in u:
        browser = "Facebook In-App"
    elif "edg/" in u:
        browser = "Edge"
    elif "samsungbrowser" in u:
        browser = "Samsung"
    elif "opr/" in u or "opera" in u:
        browser = "Opera"
    elif "chrome" in u and "chromium" not in u:
        browser = "Chrome"
    elif "firefox" in u:
        browser = "Firefox"
    elif "safari" in u and "chrome" not in u:
        browser = "Safari"
    else:
        browser = "Other"

    return {
        "is_bot": is_bot,
        "device_type": device_type,
        "os_name": os_name,
        "browser": browser,
    }


def resolve_utm_source(request) -> str:
    """Resolve traffic source from ?utm_source=, session, or HTTP_REFERER."""
    explicit = request.GET.get("utm_source", "").strip().lower()
    if explicit in VALID_SOURCES:
        return explicit

    if hasattr(request, "session"):
        saved = request.session.get("utm_source", "")
        if saved in VALID_SOURCES and saved != "direct":
            return saved

    referer = request.META.get("HTTP_REFERER", "")
    if referer:
        host = urlparse(referer).netloc.lower()
        if "instagram.com" in host:
            return "instagram"
        if "whatsapp.com" in host or "wa.me" in host:
            return "whatsapp"
        if "linkedin.com" in host or "lnkd.in" in host:
            return "linkedin"
        if "google." in host:
            return "google"

    return "direct"


def extract_telemetry(request) -> dict:
    """Build a normalized telemetry dict for PageView and ClickEvent creation."""
    ip = get_client_ip(request)
    ua = request.META.get("HTTP_USER_AGENT", "")[:255]
    ua_info = classify_ua(ua)
    return {
        "user_agent": ua,
        "hashed_ip": hash_ip(request),
        "ip_group": anonymize_ip_group(ip),
        "visitor_id": daily_visitor_id(ip, ua),
        "device_type": ua_info["device_type"],
        "os_name": ua_info["os_name"],
        "browser": ua_info["browser"],
        "is_bot": ua_info["is_bot"],
        "utm_source": resolve_utm_source(request),
    }
