"""Template context shared by every page."""

from pathlib import Path

from django.conf import settings


def asset_version(request):
    """Return a cache-busting version for static assets.

    Browsers cache ``/static/css/tokens.css`` aggressively and keep showing
    an old stylesheet after a deploy. Appending the file's modification time
    forces a fresh fetch whenever the CSS changes.
    """

    css = Path(settings.BASE_DIR) / "namolead" / "static" / "css" / "tokens.css"
    try:
        version = int(css.stat().st_mtime)
    except OSError:
        version = 0
    return {"asset_version": version}
