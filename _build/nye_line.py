"""Slim New Year's Eve line for / and /tonight/.

The line points at the existing NYE guide booking block. It is an internal
link, not an affiliate card. Build time in America/New_York decides whether
the HTML is written. A tiny inline check then hides the line if a visitor
opens a cached page at or after 2027-01-01 00:00 America/New_York.

Tests inject the build clock with NYN_BUILD_NOW (ISO-8601). Leave it unset
for a normal build.
"""
from __future__ import annotations

import datetime as dt
import os

try:
    from zoneinfo import ZoneInfo
    NY = ZoneInfo("America/New_York")
except Exception:
    NY = dt.timezone(dt.timedelta(hours=-5))

# Hide at exactly 2027-01-01 00:00 America/New_York. January is EST, so the
# offset is -05:00. The client-side constant must stay this exact string.
CUTOFF_ISO = "2027-01-01T00:00:00-05:00"
CUTOFF = dt.datetime.fromisoformat(CUTOFF_ISO)
HREF = "/guides/nyc-new-years-eve.html#book"
COPY = "New Year's Eve: book a cruise or tour →"
PAGES = ("/", "/tonight/")
ELEMENT_ID = "nye-line"


def parse_now(value):
    """Parse an injected clock. Naive values are America/New_York."""
    if isinstance(value, dt.datetime):
        parsed = value
    else:
        parsed = dt.datetime.fromisoformat(str(value).strip())
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=NY)
    return parsed.astimezone(NY)


def build_now(now=None):
    """Build clock in America/New_York. `now` or NYN_BUILD_NOW overrides."""
    if now is not None:
        return parse_now(now)
    raw = os.environ.get("NYN_BUILD_NOW", "").strip()
    if raw:
        return parse_now(raw)
    return dt.datetime.now(NY)


def show_at_build(now=None):
    """True when the build clock is still before the New York cutoff."""
    return build_now(now) < CUTOFF


def markup(path, u, now=None):
    """HTML for the line, or empty after the cutoff / on other pages."""
    if path not in PAGES or not show_at_build(now):
        return ""
    href = u(HREF)
    return (
        f'<p class="nye-line" id="{ELEMENT_ID}">'
        f'<a href="{href}">{COPY}</a></p>\n'
        "<script>"
        "(function(){var n=document.getElementById(\"" + ELEMENT_ID + "\");"
        "if(n&&Date.now()>=Date.parse(\"" + CUTOFF_ISO + "\"))n.hidden=true;})();"
        "</script>\n"
    )
