from datetime import timedelta

from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Count, Max
from django.db.models.functions import TruncHour, TruncWeek
from django.shortcuts import render
from django.utils import timezone

from .models import ClickEvent, PageView
from .utils import classify_ua


def _human_percent(part: int, total: int) -> float:
    return round((part / total) * 100, 1) if total else 0.0


@staff_member_required
def dashboard(request):
    current_range = request.GET.get("range", "all")
    now = timezone.now()
    range_map = {
        "today": now.replace(hour=0, minute=0, second=0, microsecond=0),
        "7d": now - timedelta(days=7),
        "30d": now - timedelta(days=30),
    }
    since = range_map.get(current_range)

    all_clicks = ClickEvent.objects.all()
    all_views = PageView.objects.all()
    if since:
        all_clicks = all_clicks.filter(timestamp__gte=since)
        all_views = all_views.filter(timestamp__gte=since)

    bot_views = all_views.filter(is_bot=True).count()
    bot_clicks = all_clicks.filter(is_bot=True).count()

    clicks_qs = all_clicks.filter(is_bot=False)
    views_qs = all_views.filter(is_bot=False)

    # --- Per-opportunity breakdown (keyed by opportunity_id, includes 0-click viewed posts) ---
    opp_stats: dict = {}
    for row in (
        views_qs.filter(opportunity__isnull=False)
        .values("opportunity_id", "opportunity__title", "opportunity__category")
        .annotate(views=Count("id"))
    ):
        opp_stats[row["opportunity_id"]] = {
            "title": row["opportunity__title"] or "-",
            "category": row["opportunity__category"] or "",
            "views": row["views"],
            "clicks": 0,
        }

    for row in (
        clicks_qs.filter(opportunity__isnull=False)
        .values("opportunity_id", "opportunity__title", "opportunity__category")
        .annotate(clicks=Count("id"))
    ):
        entry = opp_stats.setdefault(
            row["opportunity_id"],
            {
                "title": row["opportunity__title"] or "-",
                "category": row["opportunity__category"] or "",
                "views": 0,
                "clicks": 0,
            },
        )
        entry["clicks"] = row["clicks"]

    per_post = []
    for item in opp_stats.values():
        views = item["views"]
        clicks = item["clicks"]
        item["ctr"] = round((clicks / views) * 100, 1) if views else 0.0
        per_post.append(item)
    per_post.sort(key=lambda x: (-x["clicks"], -x["views"]))
    per_post = per_post[:15]

    # --- Top pages (site-wide) ---
    top_pages = list(
        views_qs.exclude(path="")
        .values("path")
        .annotate(views=Count("id"), visitors=Count("visitor_id", distinct=True))
        .order_by("-views")[:10]
    )

    # --- Category & source breakdown ---
    per_category = [
        {"name": row["opportunity__category"] or "uncategorized", "clicks": row["clicks"]}
        for row in clicks_qs.values("opportunity__category").annotate(clicks=Count("id"))
    ]
    by_source = [
        {"source": row["utm_source"] or "direct", "clicks": row["clicks"]}
        for row in clicks_qs.values("utm_source").annotate(clicks=Count("id")).order_by("-clicks")
    ]
    view_sources = [
        {"source": row["utm_source"] or "direct", "views": row["views"]}
        for row in views_qs.values("utm_source").annotate(views=Count("id")).order_by("-views")
    ]

    # --- Weekly & hourly click trends ---
    weekly = [
        {"week": row["week"].strftime("%Y-%m-%d"), "clicks": row["clicks"]}
        for row in (
            clicks_qs.annotate(week=TruncWeek("timestamp"))
            .values("week")
            .annotate(clicks=Count("id"))
            .order_by("week")
        )
    ]

    hour_map = {h: 0 for h in range(24)}
    for row in (
        clicks_qs.annotate(hr=TruncHour("timestamp"))
        .values("hr")
        .annotate(clicks=Count("id"))
    ):
        if row["hr"]:
            local_hr = timezone.localtime(row["hr"]).hour
            hour_map[local_hr] = hour_map.get(local_hr, 0) + row["clicks"]
    hourly = [{"hour": f"{h:02d}:00", "clicks": hour_map[h]} for h in range(24)]

    # --- Device-wise bifurcations (Form Factor, OS, Browser across views + clicks) ---
    # Prefer views when available; combine with clicks for events before middleware existed.
    device_source = views_qs if views_qs.exists() else clicks_qs
    device_total = device_source.count()

    by_device_type = []
    for row in (
        device_source.values("device_type")
        .annotate(count=Count("id"))
        .order_by("-count")
    ):
        label = row["device_type"] or "Unknown"
        by_device_type.append({
            "device_type": label,
            "count": row["count"],
            "pct": _human_percent(row["count"], device_total),
        })

    by_os = [
        {
            "os": row["os_name"] or "Other",
            "count": row["count"],
            "pct": _human_percent(row["count"], device_total),
        }
        for row in device_source.values("os_name").annotate(count=Count("id")).order_by("-count")
    ]

    by_browser = [
        {
            "browser": row["browser"] or "Other",
            "count": row["count"],
            "pct": _human_percent(row["count"], device_total),
        }
        for row in device_source.values("browser").annotate(count=Count("id")).order_by("-count")
    ]

    # --- IP-wise bifurcation (/24 & /64 network groups) ---
    ip_clicks = {
        row["ip_group"]: row["clicks"]
        for row in clicks_qs.exclude(ip_group="")
        .values("ip_group")
        .annotate(clicks=Count("id"))
    }
    ip_rows_map: dict = {}
    for row in (
        views_qs.exclude(ip_group="")
        .values("ip_group")
        .annotate(
            views=Count("id"),
            visitors=Count("visitor_id", distinct=True),
            last_seen=Max("timestamp"),
        )
        .order_by("-views")[:20]
    ):
        grp = row["ip_group"]
        sample = (
            views_qs.filter(ip_group=grp)
            .values("device_type", "os_name", "browser", "utm_source")
            .order_by("-timestamp")
            .first()
        ) or {}
        ip_rows_map[grp] = {
            "ip_group": grp,
            "visitors": row["visitors"] or 1,
            "views": row["views"],
            "clicks": ip_clicks.get(grp, 0),
            "device": f"{sample.get('device_type') or '-'} · {sample.get('os_name') or '-'}",
            "browser": sample.get("browser") or "-",
            "source": sample.get("utm_source") or "direct",
            "last_seen": row["last_seen"],
        }

    # Include click-only IP groups (e.g. legacy rows before middleware)
    for row in (
        clicks_qs.exclude(ip_group="")
        .values("ip_group")
        .annotate(
            clicks=Count("id"),
            visitors=Count("visitor_id", distinct=True),
            last_seen=Max("timestamp"),
        )
        .order_by("-clicks")[:20]
    ):
        grp = row["ip_group"]
        if grp not in ip_rows_map:
            sample = (
                clicks_qs.filter(ip_group=grp)
                .values("device_type", "os_name", "browser", "utm_source")
                .order_by("-timestamp")
                .first()
            ) or {}
            ip_rows_map[grp] = {
                "ip_group": grp,
                "visitors": row["visitors"] or 1,
                "views": 0,
                "clicks": row["clicks"],
                "device": f"{sample.get('device_type') or '-'} · {sample.get('os_name') or '-'}",
                "browser": sample.get("browser") or "-",
                "source": sample.get("utm_source") or "direct",
                "last_seen": row["last_seen"],
            }

    ip_breakdown = sorted(
        ip_rows_map.values(),
        key=lambda x: (-(x["views"] + x["clicks"]), -x["clicks"]),
    )[:20]

    # --- Unique visitors across views + clicks ---
    view_visitors = set(
        views_qs.exclude(visitor_id="").values_list("visitor_id", flat=True).distinct()
    )
    click_visitors = set(
        clicks_qs.exclude(visitor_id="").values_list("visitor_id", flat=True).distinct()
    )
    unique_visitors = len(view_visitors | click_visitors)
    if unique_visitors == 0:
        # Fallback for legacy rows that only have hashed_ip
        unique_visitors = clicks_qs.exclude(hashed_ip="").values("hashed_ip").distinct().count()

    # --- Recent live feed (last 20 human clicks) ---
    recent_events = []
    for ev in clicks_qs.select_related("opportunity").order_by("-timestamp")[:20]:
        ua_info = classify_ua(ev.user_agent) if not ev.device_type else {
            "device_type": ev.device_type,
            "os_name": ev.os_name,
            "browser": ev.browser,
        }
        recent_events.append({
            "title": ev.opportunity.title if ev.opportunity else "-",
            "source": ev.utm_source,
            "ip_group": ev.ip_group or "-",
            "device": f"{ua_info['device_type']} ({ua_info['os_name']})",
            "browser": ua_info["browser"],
            "click_type": ev.click_type,
            "timestamp": ev.timestamp,
        })

    # --- Totals ---
    total_clicks = clicks_qs.count()
    total_views = views_qs.count()
    top_source_row = max(by_source, key=lambda x: x["clicks"], default=None) or (
        max(view_sources, key=lambda x: x["views"], default=None)
    )
    top_cat_row = max(per_category, key=lambda x: x["clicks"], default=None)
    top_device_row = by_device_type[0] if by_device_type else None

    totals = {
        "clicks": total_clicks,
        "views": total_views,
        "ctr_pct": round((total_clicks / total_views) * 100, 1) if total_views else 0.0,
        "unique_visitors": unique_visitors,
        "top_source": (top_source_row["source"] or "direct").capitalize() if top_source_row else "-",
        "top_category": (top_cat_row["name"] or "").replace("-", " ").title() if top_cat_row else "-",
        "top_device": f"{top_device_row['device_type']} ({top_device_row['pct']}%)" if top_device_row else "-",
        "apply_clicks": clicks_qs.filter(click_type=ClickEvent.ClickType.APPLY).count(),
        "dm_clicks": clicks_qs.filter(click_type=ClickEvent.ClickType.DM).count(),
        "bot_hits": bot_views + bot_clicks,
    }

    return render(
        request,
        "tracking/dashboard.html",
        {
            "totals": totals,
            "per_post": per_post,
            "top_pages": top_pages,
            "per_category": per_category,
            "by_source": by_source,
            "weekly": weekly,
            "hourly": hourly,
            "by_device_type": by_device_type,
            "by_os": by_os,
            "by_browser": by_browser,
            "ip_breakdown": ip_breakdown,
            "recent_events": recent_events,
            "current_range": current_range,
        },
    )
