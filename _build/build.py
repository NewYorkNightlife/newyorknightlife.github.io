"""Build NY Nightlife v2 static pages into the site root (../).

Data:  _build/data/venues/*.json  (one per venue, fact-checked)
       _build/data/playbooks/*.json
Pages: generated from the templates in this file.
Images: masters in _build/img/, responsive copies in _build/img/gen/ (make_images.py).
Run:   python _build/make_images.py   (only after adding or replacing a photo)
       python _build/build.py         (from the site folder)
       python _build/test_nyla_data.py .  (Nyla's file must match the feed, venues, and guides)
       node _build/test_nyla.js .         (Nyla's answer tests; run it 3 times)
       python _build/nyla_audio.py        (Nyla's voice: render new sentences to audio/nyla/, needs
                                           pip install -r _build/requirements-audio.txt)
       python _build/test_nyla_audio.py   (every audio file listed, JS and Python hashes agree)
       node _build/test_nyla_voice.js .   (Nyla's voice: hold-to-talk, spoken answers)
"""
import hashlib
import html
import json
import os
import pathlib
import posixpath
import re
import urllib.parse

import affiliates
import events
import extras
import nye_line
import present

ROOT = pathlib.Path(__file__).resolve().parent
OUT = pathlib.Path(os.environ.get("NYN_OUT", ROOT.parent))  # the live site root
SITE = "https://nynightlife.com"
BASE = os.environ.get("NYN_BASE", "")  # path prefix for test builds; "" for the live site
RELATIVE = os.environ.get("NYN_RELATIVE") == "1"  # relative links for the private preview
CHECKED_FMT = "%b %-d, %Y"
SITE_EDITED = "2026-11-11"   # the day the fixed pages themselves last changed
def _ver(p):
    """Cache-bust from the file's own content, so it can never be forgotten.
    CRLF is normalised because git's autocrlf makes working copies differ."""
    return hashlib.md5(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:8] if p.exists() else "0"
GEN = ROOT / "img" / "gen"
_DIMS_F = ROOT / "img" / "dims.json"
DIMS = json.loads(_DIMS_F.read_text(encoding="utf-8")) if _DIMS_F.exists() else {}
present.PHOTOS = dict(DIMS)   # every licensed master make_images.py has sized
present.BASE = BASE
CSS_V = _ver(ROOT / "site.css")
JS_V = _ver(ROOT / "concierge.js")
VOICE_V = _ver(ROOT / "nyla-voice.js")
LIVE_V = _ver(ROOT / "live.js")
SIGNAL_V = _ver(ROOT / "signal.js")
TONIGHT_V = _ver(ROOT / "tonight.js")
NIGHT_V = _ver(ROOT / "night-map.js")
OG_DIR = ROOT / "img" / "og"
OG_DEFAULT = "/img/og/site.jpg"

e = html.escape


def u(path):
    return BASE + path


def fmt_date(iso):
    y, m, d = iso.split("-")
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    return f"{months[int(m) - 1]} {int(d)}, {y}"


# ---------------------------------------------------------------- shell

# Every page names its publisher and site. The home page carries the full
# Organization; other pages get this compact graph, so a page node's isPartOf and
# publisher @ids resolve on that page. freshness.content_hash ignores the block.
SITE_GRAPH_ID = "nyn-site"
PAGE_NODE_TYPES = ("WebPage", "AboutPage", "CollectionPage", "Article", "FAQPage")


def site_graph():
    return {"@context": "https://schema.org", "@graph": [
        {"@type": "Organization", "@id": SITE + "/#organization", "name": "NY Nightlife",
         "url": SITE + "/", "email": "hello@nynightlife.com",
         "logo": {"@type": "ImageObject", "url": SITE + "/assets/logo-square.png", "width": 512, "height": 512}},
        {"@type": "WebSite", "@id": SITE + "/#website", "name": "NY Nightlife", "url": SITE + "/",
         "inLanguage": "en-US", "publisher": {"@id": SITE + "/#organization"}},
    ]}


def link_page_nodes(items, path):
    """url, isPartOf and publisher on the page's own node, in that order (freshness strips them)."""
    for s in items:
        if isinstance(s, dict) and s.get("@type") in PAGE_NODE_TYPES and s.get("@type") != "FAQPage":
            s.setdefault("url", SITE + path)
            s.setdefault("isPartOf", {"@id": SITE + "/#website"})
            s.setdefault("publisher", {"@id": SITE + "/#organization"})
    return items


def head(title, desc, path, schema=None, robots="index,follow", image=None, img_alt=None):
    items = [s for s in (schema if isinstance(schema, list) else [schema]) if s] if schema else []
    if "noindex" not in robots:
        link_page_nodes(items, path)
    ld = "\n".join(
        f'<script type="application/ld+json">{json.dumps(s, ensure_ascii=False)}</script>' for s in items)
    have = {s.get("@id") for s in items if isinstance(s, dict)}
    graph = [n for n in site_graph()["@graph"] if n["@id"] not in have]
    if "noindex" not in robots and graph:
        ld += ("\n" if ld else "") + (f'<script type="application/ld+json" id="{SITE_GRAPH_ID}">'
                                     + json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)
                                     + '</script>')
    img = SITE + (image or OG_DEFAULT)
    img_alt = img_alt or "NY Nightlife \u2014 know before you go"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{SITE}{path}">
<meta property="og:site_name" content="NY Nightlife">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{SITE}{path}">
<meta property="og:image" content="{e(img)}">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{e(img_alt)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(title)}">
<meta name="twitter:description" content="{e(desc)}">
<meta name="twitter:image" content="{e(img)}">
<meta name="twitter:image:alt" content="{e(img_alt)}">
<meta name="theme-color" content="#05070C">
<link rel="icon" href="{u('/favicon.ico')}" sizes="32x32">
<link rel="icon" type="image/png" href="{u('/assets/favicon-32.png')}">
<link rel="apple-touch-icon" href="{u('/assets/apple-touch-icon.png')}">
<link rel="manifest" href="{u('/site.webmanifest')}">
<meta name='impact-site-verification' value='59f0bf98-cda3-4aaf-9bd2-b750205147c8'>
<link rel="preload" as="font" type="font/woff2" crossorigin href="{u('/fonts/instrument-sans-normal-400_700-latin.woff2')}">
<link rel="preload" as="font" type="font/woff2" crossorigin href="{u('/fonts/fraunces-normal-600-latin.woff2')}">
<link rel="stylesheet" href="{u('/css/site.css')}?v={CSS_V}">
<link rel="stylesheet" href="{u('/css/concierge.css')}">
<script defer src="{u('/js/concierge.js')}?v={JS_V}"></script>
<script defer src="{u('/js/nyla-voice.js')}?v={VOICE_V}"></script>
<script defer src="{u('/analytics.js')}"></script>
{ld}
</head>
"""


MENU = [("/tonight/", "Tonight"), ("/beyond-the-bar/", "Beyond the bar"),
        ("/this-weekend/", "Weekend"), ("/venues/", "Venues"),
        ("/guides/", "Guides"),
        ("/plans/", "Group nights"), ("/plans/nyc-dinner-cruises.html", "Cruises"),
        ("/how-we-check.html", "How we check")]
# Cruises and How we check join the text nav only once the column is wide enough.
NAV_WIDE = {"/plans/nyc-dinner-cruises.html", "/how-we-check.html"}


# Header logo, 2026-12-18: Dan picked #23 "Empire State: 6s Dual-Tone Crown".
# It draws the building in signal blue, lights the windows, amber crown and
# beacon, holds 3s, fades and loops (see site.css). Decorative: the link text
# "NY Nightlife" is the accessible name.
BRAND_MARK = '<svg class="brand-mark esb" width="36" height="36" viewBox="0 0 48 48" aria-hidden="true" focusable="false"><defs><radialGradient id="esb-sky-g" cx="50%" cy="55%" r="55%"><stop offset="0" stop-color="#FFB86B" stop-opacity=".55"/><stop offset=".55" stop-color="#FFB86B" stop-opacity=".16"/><stop offset="1" stop-color="#FFB86B" stop-opacity="0"/></radialGradient><clipPath id="esb-clip"><path d="M9 46 V41.5 H12 V37.5 H14.5 V20 H17 V16.5 H19 V13.5 H21.5 V11 H23 V8.2 H25 V11 H26.5 V13.5 H29 V16.5 H31 V20 H33.5 V37.5 H36 V41.5 H39 V46 Z"/></clipPath><linearGradient id="esb-sweep-g" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#FFF4E2" stop-opacity="0"/><stop offset=".5" stop-color="#FFF4E2" stop-opacity=".85"/><stop offset="1" stop-color="#FFF4E2" stop-opacity="0"/></linearGradient></defs><ellipse class="esb-sky" cx="24" cy="27" rx="21" ry="22" fill="url(#esb-sky-g)"/><g class="esb-fill" fill="#FFB86B"><path d="M9 46 V41.5 H12 V37.5 H14.5 V20 H17 V16.5 H19 V13.5 H21.5 V11 H23 V8.2 H25 V11 H26.5 V13.5 H29 V16.5 H31 V20 H33.5 V37.5 H36 V41.5 H39 V46 Z"/></g><g class="esb-lines" stroke-width="1.15"><path class="esb-s esb-d0" fill="none" stroke-linecap="round" stroke-linejoin="round" pathLength="1" d="M6 46 H42"/><path class="esb-s esb-d1" fill="none" stroke-linecap="round" stroke-linejoin="round" pathLength="1" d="M9 46 V41.5 H39 V46"/><path class="esb-s esb-d2" fill="none" stroke-linecap="round" stroke-linejoin="round" pathLength="1" d="M12 41.5 V37.5 H36 V41.5"/><path class="esb-s esb-d3" fill="none" stroke-linecap="round" stroke-linejoin="round" pathLength="1" d="M14.5 37.5 V20 M33.5 37.5 V20 M14.5 20 H33.5"/><g class="esb-ribs" stroke-width=".75"><path class="esb-s esb-d4" fill="none" stroke-linecap="round" stroke-linejoin="round" pathLength="1" d="M17.3 37.5 V20.8"/><path class="esb-s esb-d4" fill="none" stroke-linecap="round" stroke-linejoin="round" pathLength="1" d="M19.6 37.5 V20.8"/><path class="esb-s esb-d4" fill="none" stroke-linecap="round" stroke-linejoin="round" pathLength="1" d="M28.4 37.5 V20.8"/><path class="esb-s esb-d4" fill="none" stroke-linecap="round" stroke-linejoin="round" pathLength="1" d="M30.7 37.5 V20.8"/></g><path class="esb-s esb-d5" fill="none" stroke-linecap="round" stroke-linejoin="round" pathLength="1" d="M17 20 V16.5 H31 V20"/><path class="esb-s esb-d6" fill="none" stroke-linecap="round" stroke-linejoin="round" pathLength="1" d="M19 16.5 V13.5 H29 V16.5"/><path class="esb-s esb-d7" fill="none" stroke-linecap="round" stroke-linejoin="round" pathLength="1" d="M21.5 13.5 V11 H26.5 V13.5"/><path class="esb-s esb-d7" fill="none" stroke-linecap="round" stroke-linejoin="round" pathLength="1" d="M23 11 V8.2 H25 V11"/><path class="esb-s esb-d8" fill="none" stroke-linecap="round" stroke-linejoin="round" pathLength="1" d="M24 8.2 V2"/></g><g class="esb-wins"><rect class="esb-w esb-f0" x="15.5" y="35" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f0" x="18.2" y="35" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f0" x="22.2" y="35" width="1.3" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f0" x="25" y="35" width="1.3" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f0" x="29.3" y="35" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f0" x="31.6" y="35" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f1" x="15.5" y="33.15" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f1" x="18.2" y="33.15" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f1" x="22.2" y="33.15" width="1.3" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f1" x="25" y="33.15" width="1.3" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f1" x="29.3" y="33.15" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f1" x="31.6" y="33.15" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f2" x="15.5" y="31.4" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f2" x="18.2" y="31.4" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f2" x="22.2" y="31.4" width="1.3" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f2" x="25" y="31.4" width="1.3" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f2" x="29.3" y="31.4" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f2" x="31.6" y="31.4" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f3" x="15.5" y="29.65" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f3" x="18.2" y="29.65" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f3" x="22.2" y="29.65" width="1.3" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f3" x="25" y="29.65" width="1.3" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f3" x="29.3" y="29.65" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f3" x="31.6" y="29.65" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f4" x="15.5" y="27.9" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f4" x="18.2" y="27.9" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f4" x="22.2" y="27.9" width="1.3" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f4" x="25" y="27.9" width="1.3" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f4" x="29.3" y="27.9" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f4" x="31.6" y="27.9" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f5" x="15.5" y="26.15" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f5" x="18.2" y="26.15" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f5" x="22.2" y="26.15" width="1.3" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f5" x="25" y="26.15" width="1.3" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f5" x="29.3" y="26.15" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f5" x="31.6" y="26.15" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f6" x="15.5" y="24.4" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f6" x="18.2" y="24.4" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f6" x="22.2" y="24.4" width="1.3" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f6" x="25" y="24.4" width="1.3" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f6" x="29.3" y="24.4" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f6" x="31.6" y="24.4" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f7" x="15.5" y="22.65" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f7" x="18.2" y="22.65" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f7" x="22.2" y="22.65" width="1.3" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f7" x="25" y="22.65" width="1.3" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f7" x="29.3" y="22.65" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f7" x="31.6" y="22.65" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f8" x="15.5" y="20.9" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f8" x="18.2" y="20.9" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f8" x="22.2" y="20.9" width="1.3" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f8" x="25" y="20.9" width="1.3" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f8" x="29.3" y="20.9" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-f8" x="31.6" y="20.9" width="1.1" height="1" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-fb" x="17" y="39" width="1.6" height="1.3" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-fb" x="23" y="39" width="1.6" height="1.3" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-fb" x="29" y="39" width="1.6" height="1.3" rx=".2" fill="#FFB86B"/><rect class="esb-w esb-fl" x="15.8" y="38.9" width="1.1" height="1.2" fill="#FFB86B"/><rect class="esb-w esb-fl" x="31.1" y="38.9" width="1.1" height="1.2" fill="#FFB86B"/></g><g class="esb-crown"><path class="esb-cl" d="M17.4 17 H30.6" stroke="#FFB86B" stroke-width="1" stroke-linecap="round" fill="none"/><path class="esb-cl" d="M19.4 14 H28.6" stroke="#FFB86B" stroke-width=".9" stroke-linecap="round" fill="none"/><path class="esb-cl" d="M21.8 11.5 H26.2" stroke="#FFB86B" stroke-width=".8" stroke-linecap="round" fill="none"/><path class="esb-cl esb-mast" d="M24 8 V3" stroke="#FFD9A8" stroke-width="1.1" stroke-linecap="round" fill="none"/></g><g class="esb-flare"><circle class="esb-beacon-glow" cx="24" cy="2.4" r="3.2" fill="#FFB86B"/><circle class="esb-beacon" cx="24" cy="2.4" r="1.15" fill="#FFF1DC"/></g><g clip-path="url(#esb-clip)"><rect class="esb-sweep" x="6" y="44" width="36" height="7" fill="url(#esb-sweep-g)" opacity="0"/></g></svg>'


def _nav_current(menu_path, path):
    """True when the page at `path` belongs to the menu item `menu_path`."""
    if menu_path == "/plans/":
        # Group nights owns /plans/ except the Cruises page, which has its own item.
        return path.startswith("/plans/") and path != "/plans/nyc-dinner-cruises.html"
    if menu_path.endswith("/") and menu_path != "/":
        return path.startswith(menu_path)
    return path == menu_path


def header(path=""):
    def link(p, t):
        cls = "txt" + (" nav-wide" if p in NAV_WIDE else "") + (" nav-tonight" if p == "/tonight/" else "")
        cur = ' aria-current="page"' if _nav_current(p, path) else ""
        dot = '<span class="live-dot" aria-hidden="true"></span>' if p == "/tonight/" else ""
        return f'<a class="{cls}" href="{u(p)}"{cur}>{dot}{e(t)}</a>'
    links = "".join(link(p, t) for p, t in MENU)

    def panel_link(i, p, t):
        cur = ' aria-current="page"' if _nav_current(p, path) else ""
        return (f'<a href="{u(p)}"{cur}><span class="mi" aria-hidden="true">{i:02d}</span>'
                f'<span class="mt">{e(t)}</span><span class="ma" aria-hidden="true"></span></a>')
    panel = "".join(panel_link(i, p, t) for i, (p, t) in enumerate(MENU, 1))
    return f"""<header class="site-head"><div class="wrap">
<a class="wordmark" href="{u('/')}">{BRAND_MARK}<span class="wm-ny">NY</span><span class="wm-div" aria-hidden="true"></span><span class="wm-name">Nightlife</span></a>
<nav class="head-nav" aria-label="Main">{links}
<details class="menu"><summary class="icon-btn" aria-label="Menu"><span class="burger" aria-hidden="true"><i></i><i></i></span></summary>
<div class="panel"><p class="panel-k">Explore</p>{panel}</div></details>
</nav></div></header>
"""


def footer():
    return f"""<footer class="site-foot"><div class="wrap">
<nav aria-label="Footer"><a href="{u('/this-weekend/')}">This weekend</a><a href="{u('/beyond-the-bar/')}">Beyond the bar</a><a href="{u('/guides/')}">All guides</a><a href="{u('/guides/nyc-speakeasies.html')}">Speakeasies</a><a href="{u('/guides/nyc-rooftop-bars.html')}">Rooftop bars</a><a href="{u('/guides/nyc-new-years-eve.html')}">New Year's Eve</a><a href="{u('/plans/nyc-dinner-cruises.html')}">Dinner cruises</a><a href="{u('/plans/nyc-boat-party.html')}">Boat party</a><a href="{u('/plans/bachelor-party.html')}">Bachelor party</a><a href="{u('/plans/birthday-night.html')}">Birthday night</a><a href="{u('/guides/nyc-comedy-clubs.html')}">Comedy clubs</a><a href="{u('/guides/nyc-bar-closing-time.html')}">Closing time</a><a href="{u('/guides/under-21-nyc-bars-clubs.html')}">Under 21</a><a href="{u('/changes/')}">What changed</a><a href="{u('/about.html')}">About</a><a href="{u('/how-we-check.html')}">How we check</a><a href="{u('/affiliate-disclosure.html')}">Affiliate disclosure</a><a href="{u('/privacy.html')}">Privacy</a><a href="{u('/contact.html')}">Contact</a></nav>
<p>NY Nightlife is an independent guide. Facts are checked against the sources listed on each page; always confirm with the venue before you go. 21+ venues are for adults of legal drinking age. We may earn a commission when you book through links on this site, at no extra cost to you. Concert, comedy, theatre, and nightlife listings from Ticketmaster, when shown, are refreshed daily and the ticket link is that event's page.</p>
<nav aria-label="More"><a href="{u('/image-credits.html')}">Image credits</a><a href="{u('/llms.txt')}">llms.txt</a></nav>
</div></footer>
"""


def actions(buttons, disclose=None, side_title=None):
    d = f'<p class="disclose">{disclose}</p>' if disclose else ""
    t = f'<p class="side-title">{e(side_title)}</p>' if side_title else ""
    return f'<div class="actions" role="region" aria-label="Actions"><div class="wrap">{t}{buttons}{d}</div></div>'


def _auto_crumbs(path, label):
    if path in ("/", "/index.html"):
        return [("Home", "/")]
    crumbs = [("Home", "/")]
    if path.startswith("/venues/") and path != "/venues/":
        crumbs.append(("Venues", "/venues/"))
    elif path.startswith("/plans/"):
        crumbs.append(("Group nights", "/plans/"))
    elif path.startswith("/guides/"):
        crumbs.append(("Guides", "/guides/"))
    if not crumbs or crumbs[-1][1] != path:
        crumbs.append((label, path))
    return crumbs


def page(title, desc, path, body, schema=None, body_class="", robots="index,follow", image=None, img_alt=None,
         crumbs=None, updated=None, crumb_label=None, updated_iso=None):
    label = crumb_label or title.split("|")[0].strip()
    trail = _auto_crumbs(path, label) if crumbs is None else crumbs
    blocks = [s for s in (schema if isinstance(schema, list) else [schema]) if s] if schema else []
    if trail:
        blocks.append(present.breadcrumb_schema(trail))
    crumb_html = "" if path in ("/", "/index.html") else present.crumbs_html(trail)
    if path.startswith("/guides/") and path != "/guides/":
        crumb_html += f'\n<p class="guides-back"><a href="{u("/guides/")}">All guides</a></p>'
    # Guide and plan pages carry the date inside the route hero, so the
    # automatic line above the crumbs would repeat it.
    guide = path.startswith("/guides/") or path.startswith("/plans/")
    if guide and "guide-page" not in body_class:
        body_class = (body_class + " guide-page").strip()
    if updated and not guide:
        extra = f' data-feed-updated="{e(updated_iso)}"' if updated_iso else ""
        upd = f'<p class="updated"{extra}>Updated {e(updated)}</p>'
    else:
        upd = ""
    signal = f'<script defer src="{u("/js/signal.js")}?v={SIGNAL_V}"></script>\n'
    nye = nye_line.markup(path, u)
    return (head(title, desc, path, blocks, robots, image, img_alt) +
            f'<body class="{body_class}">\n<div class="lamp" aria-hidden="true"></div>\n' + header(path) +
            nye +
            f'<main class="wrap">\n{upd}{crumb_html}\n{body}\n</main>\n' + footer() + signal + "</body>\n</html>\n")


def _rel(m, here):
    attr, target = m.group(1), m.group(2)
    t, _, frag = target.partition("#")
    if t.endswith("/"):
        t += "index.html"
    r = posixpath.relpath(t, posixpath.dirname(here)) if t else ""
    return f'{attr}="{r}{"#" + frag if frag else ""}"'


def write(path, text):
    if RELATIVE:
        here = path if not path.endswith("/") else path + "index.html"
        text = re.sub(r'(href|src)="(/(?!/)[^"]*)"', lambda m: _rel(m, here), text)
    p = OUT / path.lstrip("/")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8", newline="\n")


# ---------------------------------------------------------------- imagery
# Every venue shows a real, correctly-licensed photograph: the room, its door,
# the building it is in, or (kind "location") the block or station by the
# door, always captioned with what it actually shows. The Night Signal poster
# is a last resort for a venue with no photo at all; main() lists any.
SIZES_PLATE = ("(min-width: 1340px) 1116px, (min-width: 1040px) 1016px, "
               "(min-width: 796px) 724px, calc(100vw - 36px)")


def has_photo(v):
    return bool((v.get("photo") or {}).get("url")) and (ROOT / "img" / (v["slug"] + ".jpg")).exists()


def picture(slug, alt, sizes, eager=False):
    w, h = DIMS.get(slug, [1280, 853])
    srcset = ", ".join(f'{u("/img/" + slug + "-" + str(n) + ".webp")} {n}w' for n in (640, 960, 1280))
    load = 'loading="eager" fetchpriority="high"' if eager else 'loading="lazy"'
    return (f'<picture><source type="image/webp" srcset="{srcset}" sizes="{sizes}">'
            f'<img src="{u("/img/" + slug + ".jpg")}" alt="{e(alt)}" width="{w}" height="{h}" '
            f'{load} decoding="async"></picture>')


def plate(slug, name, eyebrow, title=None, credit=None, alt=None, style="", area="", category=""):
    """The title block. `credit` (already-escaped HTML) means: use the photo."""
    title = title or name
    st = f' style="{style}"' if style else ""
    eb = f'<p class="eyebrow">{eyebrow}</p>' if eyebrow else ""
    if credit:
        return (f'<div class="plate photo"{st}>{picture(slug, alt or name, SIZES_PLATE, eager=True)}'
                f'{eb}<h1>{e(title)}</h1></div><p class="credit">Photo: {credit}</p>')
    present.POSTER_FALLBACKS.append("page: " + name)
    kind = category or "Nightlife"
    variant, px, py = present.poster_metrics(title)
    line = present.signal_line(kind)
    extra = f"--line:{line}" + (f";{style}" if style else "")
    return (
        f'<div class="plate pattern is-poster" style="{extra}">'
        f'<span class="poster pv{variant}" style="--px:{px}%;--py:{py}%">'
        f'<span class="poster-cat">{e(kind)}</span>'
        f'<h1 class="poster-t">{e(title)}</h1>'
        f'<span class="poster-m">{e(area)}</span>'
        f'</span></div>'
    )


def vthumb(v):
    slug = v["slug"]
    if has_photo(v):
        return present.thumb_img(slug)
    present.POSTER_FALLBACKS.append("venue: " + v["name"])
    kind = v.get("type") or "Nightlife"
    area = v.get("neighborhood") or v.get("borough") or ""
    return (
        f'<span class="vthumb pattern is-poster" style="--line:{present.signal_line(kind)}" aria-hidden="true">'
        f'{present.night_poster(v["name"], kind, area)}</span>'
    )


def vcard(v, meta, answer):
    return (f'<a class="vcard" href="{u("/venues/" + v["slug"] + ".html")}">{vthumb(v)}'
            f'<span class="vtext"><span class="t">{e(v["name"])}</span>'
            f'<span class="m">{e(meta)}</span><span class="a">{answer}</span></span></a>')


def _fact_chip(status):
    return {"likely": ' <span class="chip">1 source</span>',
            "unconfirmed": ' <span class="chip">unconfirmed</span>'}.get(status or "", "")


def poster_card(v, detail_html):
    """Venue list item as a poster: neighborhood, hours, price, and vibe, then the page's own line."""
    def cell(label, shown):
        if not shown:
            return ""
        return f"<div><dt>{e(label)}</dt><dd>{shown}</dd></div>"

    def from_fact(fact):
        fact = fact or {}
        val = (fact.get("value") or "").strip()
        if not val:
            return ""
        return e(val) + _fact_chip(fact.get("status"))

    place = " · ".join(p for p in ((v.get("neighborhood") or "").strip(), (v.get("borough") or "").strip()) if p)
    hours = v.get("hours") or {}
    hours_html = from_fact(hours)
    note = (hours.get("note") or "").strip()
    if hours_html and note:
        hours_html += f'<br><span class="small">{e(note)}</span>'
    facts = (
        cell("Neighborhood", e(place) if place else "")
        + cell("Hours", hours_html)
        + cell("Price", from_fact(v.get("price") or {}))
        + cell("Vibe", e((v.get("type") or "").strip()))
    )
    detail = f'<span class="a">{detail_html}</span>' if detail_html else ""
    return (
        f'<a class="vcard poster-card" href="{u("/venues/" + v["slug"] + ".html")}">{vthumb(v)}'
        f'<span class="vtext"><span class="t">{e(v["name"])}</span>'
        f'<dl class="poster-facts">{facts}</dl>{detail}</span></a>'
    )


# ---------------------------------------------------------------- venues

STATUS_CHIP = {
    "confirmed": "",
    "likely": '<span class="chip">1 source</span>',
    "unconfirmed": '<span class="chip">unconfirmed</span>',
    "unknown": '<span class="chip">not found yet</span>',
}


def fact(label, f, big=False, full=False):
    f = f or {}
    val = (f.get("value") or "").strip()
    st = f.get("status") or ("unknown" if not val else "likely")
    shown = e(val) if val else "Not found yet"
    cls = "fact full" if full else "fact"
    dd = "big" if big and val and len(val) <= 8 else ""
    chip = STATUS_CHIP.get(st, "") if not (st == "unknown" and not val) else ""
    when = (f.get("checked") or "").strip()
    dated = f' <span class="small">checked {e(when)}</span>' if re.fullmatch(r"\d{4}-\d{2}-\d{2}", when) else ""
    return f'<div class="{cls}"><dt>{e(label)}</dt><dd class="{dd}">{shown}{chip}{dated}</dd></div>'


def all_sources(v):
    seen, out = set(), []
    for k in ("dress", "age", "cover", "getting_in", "hours", "price", "accessibility", "subway"):
        for s in (v.get(k) or {}).get("sources", []) or []:
            url = (s.get("url") or "").strip()
            if url and url not in seen:
                seen.add(url)
                out.append((s.get("name") or urllib.parse.urlparse(url).netloc, url))
    return out


def _geo_points():
    path = ROOT / "data" / "venue_geo.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    venues = data.get("venues") or {}
    return venues if isinstance(venues, dict) else {}


def _km(lat1, lng1, lat2, lng2):
    import math
    r = 6371.0
    p1, p2 = math.radians(float(lat1)), math.radians(float(lat2))
    dphi = math.radians(float(lat2) - float(lat1))
    dlmb = math.radians(float(lng2) - float(lng1))
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(a)))


def _night_span(v, now):
    """The checked span for this New York evening. Event-only rooms have no fixed week."""
    hours = v.get("hours") or {}
    if hours.get("kind") != "fixed":
        return None
    week = hours.get("week") or {}
    facts = events.night_facts(now)
    key = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"][facts["begin"].weekday()]
    span = week.get(key)
    if not span or "-" not in str(span):
        return None
    return facts, span


def _past_midnight(span):
    end = str(span).split("-", 1)[1]
    if end == "late" or ":" not in end:
        return False
    try:
        hour, minute = (int(part) for part in end.split(":", 1))
    except ValueError:
        return False
    return hour * 60 + minute > 24 * 60


def _chip(label, value, late=False):
    value = (value or "").strip()
    if not value:
        return ""
    klass = "door-chip is-late" if late else "door-chip"
    return (f'<li class="{klass}"><span class="door-k">{e(label)}</span>'
            f'<span class="door-v">{e(value)}</span></li>')


def _stored_fact(fact, field):
    return ((fact or {}).get(field) or "").strip().rstrip(".")


def _dress_answer(v):
    """Visitor dress line from the venue's stored dress fields only."""
    fact = v.get("dress") or {}
    val = _stored_fact(fact, "answer")
    status = (fact.get("status") or "").strip()
    if (not val) or status == "unknown" or val.lower() == "none published":
        return "No dress code is posted"
    return f"Dress code: {val}"


def _cover_answer(v):
    """Visitor cover line from the venue's stored cover fields only."""
    fact = v.get("cover") or {}
    val = _stored_fact(fact, "value")
    status = (fact.get("status") or "").strip()
    if (not val) or status == "unknown" or val.lower() == "none listed":
        return "No cover is listed", ""
    return f"Cover: {val}", val


_CLIP_TAIL = {"a", "an", "the", "to", "of", "for", "and", "or", "by", "with", "on", "at", "in"}


def _balanced(text):
    return text.count("(") == text.count(")")


def _clip_stored(value, budget, min_len=0):
    """Readable prefix of a stored fact. Prefer a full sentence or clause."""
    value = (value or "").strip().rstrip(".")
    if budget <= 0:
        return ""
    if len(value) <= budget:
        return value
    window = value[:budget]

    def clause_at(sep):
        idx = window.rfind(sep)
        if idx < 12:
            return ""
        cand = window[:idx].rstrip(" ,;:.")
        return cand if cand and _balanced(cand) else ""

    sentence = clause_at(". ")
    if sentence and len(sentence) >= min_len:
        return sentence
    for sep in ("; ", ", "):
        cand = clause_at(sep)
        if cand and len(cand) >= min_len:
            return cand
    chunk = window
    backed_up = False
    while chunk and not _balanced(chunk):
        cut = chunk.rfind("(")
        chunk = chunk[:cut].rstrip(" ,;:.") if cut > 0 else ""
        backed_up = True
    # If the window ended mid-word, drop that partial word. A paren backup
    # already lands on a complete stored prefix.
    if (not backed_up) and budget < len(value) and value[budget] != " " and " " in chunk:
        chunk = chunk.rsplit(" ", 1)[0]
    chunk = chunk.rstrip(" ,;:.")
    words = chunk.split()
    while words and words[-1].lower().strip(".,;:()") in _CLIP_TAIL:
        words.pop()
    chunk = " ".join(words).rstrip(" ,;:.")
    if sentence and len(sentence) > len(chunk):
        return sentence
    return chunk or sentence


def venue_desc(v, name, hood, checked):
    """Answer the dress-code/cover query from this venue's stored fields.

    Format: Does <Venue> have a dress code or cover? <dress>. <cover>.
    Hours, door policy and how to get in, checked <YYYY-MM-DD>.
    Drop the trailing hours clause first when the snippet would run past
    160 characters. If the stored cover line is still too long, keep a
    readable prefix of that stored value. hood is unused; callers still pass it.
    """
    dress = _dress_answer(v)
    cover, cover_stored = _cover_answer(v)
    question = f"Does {name} have a dress code or cover?"
    tail = f" Hours, door policy and how to get in, checked {checked}."
    full = f"{question} {dress}. {cover}.{tail}"
    if len(full) <= 160:
        return full
    short = f"{question} {dress}. {cover}."
    if len(short) <= 160:
        return short
    prefix = f"{question} {dress}. Cover: "
    budget = 160 - len(prefix) - 1
    min_keep = max(12, 105 - len(prefix) - 1)
    clipped = _clip_stored(cover_stored, budget, min_len=min_keep)
    if not clipped:
        clipped = _clip_stored(cover_stored, budget)
    return f"{prefix}{clipped}."


def door_chips(v, now):
    """Glowing door facts. Empty fields are left off, not filled in."""
    items = []
    if v.get("status") == "closed":
        items.append(_chip("Status", "Closed"))
    elif v.get("status") == "unclear":
        items.append(_chip("Status", "Status unclear"))
    items.append(_chip("Cover", (v.get("cover") or {}).get("value")))
    items.append(_chip("Dress", (v.get("dress") or {}).get("answer")))
    items.append(_chip("Age", (v.get("age") or {}).get("value")))
    if v.get("status") == "open":
        found = _night_span(v, now)
        if found:
            facts, span = found
            items.append(_chip("Tonight", f'{facts["short"]} {extras.span_text(span)}'))
            if _past_midnight(span):
                items.append(_chip("Late", "Open past midnight", late=True))
    items = [item for item in items if item]
    if not items:
        return ""
    return f'<ul class="door-chips">{"".join(items)}</ul>'


def venue_hero(v, chips):
    """Full-bleed photo, name, place, and the door chips. No photo, no hero image."""
    name = v["name"]
    hood = (v.get("neighborhood") or "").strip()
    boro = (v.get("borough") or "").strip()
    place = " · ".join(part for part in (hood, boro) if part)
    kind = (v.get("type") or "").strip()
    checked = (v.get("checked") or "").strip()
    if not has_photo(v):
        block = plate(v["slug"], name, " · ".join(part for part in (hood, kind) if part),
                      area=hood, category=kind or "Nightlife")
        return block + chips
    photo = v.get("photo") or {}
    lic, lurl = photo.get("license", ""), photo.get("license_url", "")
    lic_html = f'<a href="{e(lurl)}" rel="license noopener">{e(lic)}</a>' if lurl else e(lic)
    who = e(photo.get("credit", ""))
    if photo.get("page"):
        who = f'<a href="{e(photo["page"])}" rel="noopener">{who}</a>'
    credit = (f'{who} · {lic_html} · resized and cropped by us'
              + (f'. {e(photo["depicts"])}' if photo.get("depicts") else ""))
    checked_html = ""
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", checked):
        checked_html = (f'<p class="venue-checked">Checked on '
                        f'<time datetime="{e(checked)}">{e(checked)}</time></p>')
    type_html = f'<p class="eyebrow">{e(kind)}</p>' if kind else ""
    place_html = f'<p class="venue-place">{e(place)}</p>' if place else ""
    return (
        f'<header class="venue-hero"><div class="plate photo">{picture(v["slug"], "", "100vw", eager=True)}'
        f'<div class="venue-hero-copy">{checked_html}{type_html}<h1>{e(name)}</h1>'
        f'{place_html}{chips}</div></div></header>'
        f'<p class="credit">Photo: {credit}</p>'
    )


def is_private_visit(v):
    """True when the checked getting-in facts say the room is members-only or has no walk-in door."""
    if v.get("walk_in") is False:
        return True
    text = " ".join((
        ((v.get("getting_in") or {}).get("value") or ""),
        (v.get("status_note") or ""),
    )).lower()
    return "private members club" in text or "no walk-in" in text or "no-walk-in" in text


def _event_rank(ev, v, here):
    """Tonight here only lists events matched to this venue. Nearby or same-borough
    fallback shows belong on /tonight/, not under a venue heading."""
    if ev.get("venue_slug") and ev.get("venue_slug") == v.get("slug"):
        return 0
    return None


def tonight_here(v, now):
    """Today's checked hours, plus up to three feed events matched to this venue tonight."""
    if v.get("status") != "open":
        return ""
    parts = []
    found = _night_span(v, now)
    if found:
        facts, span = found
        parts.append(
            f'<p class="tonight-hours"><span class="door-k">{e(facts["long"])}</span>'
            f'<time datetime="{e(facts["iso"])}">{e(facts["iso"])}</time>'
            f' · {e(extras.span_text(span))}</p>'
        )
    begin, end = events.night_window(now)
    here = _geo_points().get(v["slug"]) or {}
    ranked = []
    for ev in events.load_snapshot().get("events") or []:
        start = events.parse_when(ev.get("start"))
        title = (ev.get("title") or "").strip()
        if not title or not start or not (begin <= start < end) or events.has_ended(ev, now, start):
            continue
        rank = _event_rank(ev, v, here)
        if rank is None:
            continue
        ranked.append((rank, start.isoformat(), title, ev))
    # Tie on rank, start, and title must not compare the event dicts.
    ranked.sort(key=lambda row: row[:3])
    items = []
    for _rank, _iso, title, ev in ranked[:3]:
        when = present._when(ev)
        where = " · ".join(
            part for part in ((ev.get("venue_name") or "").strip(), (ev.get("borough") or "").strip()) if part)
        meta = " · ".join(part for part in (when, where) if part)
        href = (ev.get("url") or "").strip()
        if href.startswith("https://"):
            rel = ' rel="noopener" target="_blank"'
        else:
            href = u("/tonight/")
            rel = ""
        items.append(
            f'<li><a href="{e(href)}"{rel}>{e(title)}</a>'
            + (f'<span>{e(meta)}</span>' if meta else "") + "</li>"
        )
    if items:
        parts.append(f'<ul class="tonight-events">{"".join(items)}</ul>')
    if not parts:
        return ""
    return ('<section class="tonight-here" aria-labelledby="tonight-here">'
            '<h2 id="tonight-here">Tonight here</h2>' + "".join(parts) + "</section>")


def _nearby_venues(v, vs, limit=3):
    geo = _geo_points()
    here = geo.get(v["slug"]) or {}
    hood = (v.get("neighborhood") or "").strip()
    boro = (v.get("borough") or "").strip()
    rows = []
    for other in vs or []:
        if other.get("slug") == v.get("slug") or other.get("status") == "closed":
            continue
        if is_private_visit(other):
            continue
        if not has_photo(other):
            continue
        same_hood = bool(hood) and (other.get("neighborhood") or "").strip() == hood
        same_boro = bool(boro) and (other.get("borough") or "").strip() == boro
        dist = None
        point = geo.get(other["slug"]) or {}
        if here.get("lat") is not None and point.get("lat") is not None:
            try:
                dist = _km(here["lat"], here["lng"], point["lat"], point["lng"])
            except (TypeError, ValueError):
                dist = None
        if same_hood:
            rank = 0
        elif dist is not None and dist <= 2.0:
            rank = 1
        elif same_boro:
            rank = 2
        else:
            continue
        rows.append((rank, dist if dist is not None else 9999, (other.get("name") or "").lower(), other))
    rows.sort()
    return [row[3] for row in rows[:limit]]


def nearby_map(v, vs):
    """Up to three real-photo cards. A room with no photo is skipped, not drawn."""
    cards = []
    for other in _nearby_venues(v, vs, 3):
        if not has_photo(other):
            continue
        place = " · ".join(
            part for part in ((other.get("neighborhood") or "").strip(), (other.get("borough") or "").strip()) if part)
        dress = ((other.get("dress") or {}).get("answer") or "").strip()
        line = f'<span class="m">Dress: {e(dress)}</span>' if dress else ""
        cards.append(
            f'<a class="pcard nearby-card" href="{u("/venues/" + other["slug"] + ".html")}">'
            f'<span class="pcard-media">{present.card_img(other["slug"], "")}</span>'
            f'<span class="pcard-body"><span class="kicker">{e(place)}</span>'
            f'<span class="t">{e(other["name"])}</span>{line}</span></a>'
        )
    if not cards:
        return ""
    return ('<section class="nearby-map" aria-labelledby="nearby-map">'
            '<h2 id="nearby-map">Nearby on the Night Map</h2>'
            f'<p class="small">Other checked rooms in this area. <a href="{u("/#night-map")}">Open the night map</a>.</p>'
            f'<div class="pcards">{"".join(cards)}</div></section>')


def place_about(v, geo=None):
    """The place node shared by the page's about block and the business node.
    Address, phone, profiles, and coordinates come only from checked fields."""
    type_ = v.get("type") or ""
    if v.get("status") in ("closed", "unclear"):
        kind = "Place"
    elif "club" in type_:
        kind = "NightClub"
    else:
        kind = "BarOrPub"
    about = {"@type": kind, "name": v["name"]}
    address = present.postal_address(v.get("address") or "")
    if address:
        about["address"] = address
    phone = (v.get("phone") or "").strip()
    if phone and v.get("status") not in ("closed", "unclear"):
        about["telephone"] = phone
    hours_spec = present.opening_hours(v)
    if hours_spec and kind != "Place":
        about["openingHoursSpecification"] = hours_spec
    same = present.profile_urls(v)
    if same:
        about["sameAs"] = same
    if geo and geo.get("lat") is not None and geo.get("lng") is not None:
        about["geo"] = {
            "@type": "GeoCoordinates",
            "latitude": geo["lat"],
            "longitude": geo["lng"],
        }
    return about


def business_node(v, path, answer, shot, geo=None):
    """BarOrPub / NightClub (both LocalBusiness) or Place. Description is the visible short answer."""
    about = place_about(v, geo)
    node = {
        "@context": "https://schema.org",
        "@type": about["@type"],
        "name": v["name"],
        "description": answer,
        "url": SITE + path,
    }
    for key in ("address", "telephone", "openingHoursSpecification", "sameAs", "geo"):
        if key in about:
            node[key] = about[key]
    if shot:
        node["image"] = SITE + f"/img/{v['slug']}.jpg"
        about["image"] = node["image"]
    return node, about


def admits_under_21(v):
    """True unless the checked age line requires 21+ with no under-21 exception.

    Empty age, all-ages, 16+/18+, and mixed policies all count as admitting
    under-21s, so the night strip stays off 21+ bar-crawl searches.
    """
    age = ((v.get("age") or {}).get("value") or "").strip().lower()
    if not age:
        return True
    for token in ("under-21", "under 21", "all ages", "all-ages", "18+", "16+",
                  "minimum age not stated"):
        if token in age:
            return True
    return "21+" not in age


def night_strip(v, url_for):
    """Viator + Klook poster row on an open venue page."""
    import pages
    slug = v["slug"]
    campaign = f"nynightlife-{slug}-night"
    if admits_under_21(v):
        photos = {
            "night-tours": ("home", "An East Village sidewalk at night. Not a tour."),
            "comedy": ("comedy-cellar", "The Comedy Cellar building"),
        }
        klook_photos = {
            "harbor-lights": ("circle-line-pier-83", "The Circle Line terminal at Pier 83."),
        }
        cards = pages._offer_posters(
            ("night-tours", "comedy"), campaign, f"make:{slug}", photos)
        cards += pages._offer_posters(
            ("harbor-lights",), campaign, f"klook:make:{slug}",
            klook_photos, partner="klook")
        note = (
            "A night-tour search, a comedy search, and Circle Line Harbor Lights. "
            "Separate from this venue. "
            "The comedy photo is the Comedy Cellar building. "
            "The pier photo is Pier 83. "
            + affiliates.NOTE
        )
    else:
        photos = {
            "comedy": ("comedy-cellar", "Comedy Cellar"),
            "bar-crawls": ("employees-only", "Employees Only"),
        }
        cruise = {"harbor-lights": ("circle-line-pier-83", "The Circle Line terminal at Pier 83.")}
        cards = pages._offer_posters(
            ("comedy", "bar-crawls"), campaign, f"make:{slug}", photos)
        cards += pages._offer_posters(
            ("harbor-lights",), campaign, f"klook:make:{slug}", cruise, partner="klook")
        note = (
            "A comedy search, a bar-crawl search, and Circle Line Harbor Lights. Separate from this venue. "
            "The comedy photo is the Comedy Cellar building. The bar photo is Employees Only. The pier photo is Pier 83. "
            + affiliates.NOTE
        )
    return present.poster_row(
        cards, "Make a night of it", note,
        url_for("/affiliate-disclosure.html"), "make-a-night")


def venue_page(v, vs=None):
    slug = v["slug"]
    path = f"/venues/{slug}.html"
    checked_iso = v.get("checked", "2026-10-18")
    checked = fmt_date(checked_iso)
    srcs = all_sources(v)
    dress = v.get("dress") or {}
    gi = v.get("getting_in") or {}
    hood = v.get("neighborhood", "")
    name = v["name"]
    closed = v.get("status") == "closed"
    shot = has_photo(v)
    now = events.local_now()
    answer = present.short_answer(v)
    # The hero photo is decorative: the name is the h1, and the credit sits under it.
    head_block = venue_hero(v, door_chips(v, now))
    lead = present.answer_box(answer) + tonight_here(v, now)

    if closed:
        body = f"""<div class="answer"><div class="label">Status</div><div class="value">Closed</div><p>{e(v.get('status_note', ''))}</p></div>
<a class="stamp" href="#sources">Checked on {e(checked_iso)} · {len(srcs)} sources<span class="go">Sources ↓</span></a>"""
    else:
        dchip = STATUS_CHIP.get(dress.get("status", ""), "")
        warn = ""
        if v.get("status") == "unclear":
            warn = f'<div class="card" style="border:1px solid var(--bronze)"><b>Status unclear.</b> {e(v.get("status_note", ""))} Check the venue before heading out.</div>'
        body = warn + f"""<section class="answer" aria-labelledby="dc"><div class="label" id="dc">Dress code</div>
<div class="value">{e(dress.get('answer') or 'Not found yet')}</div><p>{e(dress.get('detail', ''))}</p>{dchip}</section>
<a class="stamp" href="#sources">Checked on {e(checked_iso)} · {len(srcs)} sources · editor review pending<span class="go">Sources ↓</span></a>
<dl class="facts">
{fact('Age', v.get('age'), big=True)}
{fact('Cover', v.get('cover'))}
{fact('Getting in', gi)}
{fact('Hours', v.get('hours'))}
{fact('Drinks', v.get('price'))}
{fact('Nearest subway', v.get('subway'))}
{fact('Accessibility', v.get('accessibility'), full=True)}
</dl>""" + extras.week_table(v)
        if gi.get("booking_url"):
            if is_private_visit(v):
                body += f'<a class="card-link" href="{e(gi["booking_url"])}" rel="nofollow noopener">' \
                        f'<span>Membership inquiry<span class="sub">{e(gi.get("booking_platform", "").title())} · venue&#39;s own inquiry page</span></span><span class="go">Open →</span></a>'
            else:
                body += f'<a class="card-link" href="{e(gi["booking_url"])}" rel="nofollow noopener">' \
                        f'<span>Book or check availability<span class="sub">{e(gi.get("booking_platform", "").title())} · venue&#39;s own booking page</span></span><span class="go">Open →</span></a>'
        # Stay22 is not an approved partner, so the hotel card (href="#") is not
        # rendered. hotel_bar stays on the venue JSON for when a real URL exists.
        # if v.get("hotel_bar"):
        #     body += f'<a class="card-link" href="#" data-affiliate="stay22" rel="sponsored nofollow noopener">' \
        #             f'<span>Stay upstairs or nearby<span class="sub">Hotels within a short walk (affiliate link)</span></span><span class="go">See rates →</span></a>'
        body += affiliates.venue_block(v, u)
        if v.get("status") == "open":
            body += night_strip(v, u)
        skip = [s for s in (v.get("skip_if") or []) if s]
        if skip:
            body += "<h2>Skip it if</h2><ul class=\"clean skip\">" + "".join(f"<li>{e(s)}</li>" for s in skip) + "</ul>"

    faqs = present.venue_faqs(v)
    body += present.faq_html(faqs)
    mine = [ev for ev in (events.load_snapshot().get("events") or []) if ev.get("venue_slug") == slug][:4]
    if mine:
        body += present.events_html(
            mine, "Upcoming here",
            "Matched from the daily event feed. Ticketmaster links go to that event's page.",
            "")
    body += f"""<h2 id="sources">Sources</h2>
<p class="small">We checked these on {e(checked_iso)}. Facts change; confirm with the venue before you go. Something wrong at the door? <a href="mailto:hello@nynightlife.com?subject={urllib.parse.quote('Door report: ' + name)}">Tell us</a>.</p>
<ol class="sources">{''.join(f'<li><a href="{e(url)}" rel="nofollow noopener">{e(n)}</a></li>' for n, url in srcs) or '<li>No sources recorded yet.</li>'}</ol>
<p class="small"><a href="{u('/venues/')}">← All venues</a> · <a href="{u('/guides/nyc-dress-codes.html')}">NYC dress codes</a> · <a href="{u('/guides/nyc-bar-closing-time.html')}">What time NYC bars close</a> · <a href="{u('/guides/under-21-nyc-bars-clubs.html')}">Under 21 in NYC</a> · <a href="{u('/tonight/')}">Open tonight</a></p>"""

    btns = ""
    if not closed:
        if v.get("phone"):
            tel = "".join(c for c in v["phone"] if c.isdigit() or c == "+")
            btns += f'<a class="btn primary" href="tel:{e(tel)}">Call</a>'
        if v.get("address"):
            q = urllib.parse.quote(f"{name}, {v['address']}")
            btns += f'<a class="btn ghost" href="https://www.google.com/maps/search/?api=1&amp;query={q}" rel="noopener">Directions</a>'
    bar = actions(btns, disclose=f"Checked on {e(checked_iso)}", side_title="Go there") if btns else ""
    if bar:
        body = lead + f'<div class="vgrid"><div class="vmain">{body}</div><div class="vside">{bar}</div></div>'
    else:
        body = lead + body
    body = head_block + body + nearby_map(v, vs)
    # Only a venue we believe is trading is marked up as a business; a closed or
    # unclear one is a plain Place, so the machine-readable page cannot say
    # "open" where the visible page says otherwise.
    point = _geo_points().get(slug) or {}
    node, about = business_node(v, path, answer, shot, point)
    schema = [{"@context": "https://schema.org", "@type": "WebPage", "name": f"{name}: dress code, age & how to get in",
              "url": SITE + path, "dateModified": v.get("checked"),
              "author": {"@type": "Person", "name": "Dan Herlehy"}, "about": about},
             present.faq_schema(faqs),
             node]
    schema += [s for s in (present.event_schema(ev) for ev in mine) if s]
    if closed:
        lead_in, note = f"{name} ({hood}) has closed. ", (v.get("status_note") or "").strip()
        if len(lead_in + note) > 160:   # cut at a word, never mid-word
            note = note[:159 - len(lead_in)].rsplit(" ", 1)[0].rstrip(",;:(") + "…"
        desc = (lead_in + note).strip()
    elif v.get("status") == "unclear":
        boro = (v.get("borough") or "").strip()
        desc = f"{name} ({hood}{', ' + boro if boro else ''}): we could not confirm this venue is still operating. Checked {checked}."
    else:
        desc = venue_desc(v, name, hood, checked_iso)
    # Keep the descriptive title, then drop clauses until it is 60 characters or under.
    title = next(t for t in (
        f"{name} dress code, age & cover | NY Nightlife",
        f"{name} dress code & cover | NY Nightlife",
        f"{name}: dress code | NY Nightlife",
        f"{name} | NY Nightlife",
    ) if len(t) <= 60)
    boro = v.get("borough") or ""
    crumbs = [("Home", "/"), ("Venues", "/venues/")]
    if boro:
        crumbs.append((boro, "/venues/#" + re.sub(r"[^a-z0-9]+", "-", boro.lower()).strip("-")))
    crumbs.append((name, path))
    write(path, page(title, desc, path, body, schema, "venue-page" if btns else "venue-page no-bar",
                     image=f"/img/og/{slug}.jpg",   # make_og.py draws one per venue; check_output() enforces it
                     img_alt=f"{name}, {hood}: dress code, age and cover",
                     crumbs=crumbs, updated=v.get("checked"), crumb_label=name))
    return v


def venues_index(vs):
    open_vs = [v for v in vs if v.get("status") != "closed"]
    by_b = {}
    for v in sorted(open_vs, key=lambda x: x["name"].lower()):
        by_b.setdefault(v.get("borough") or "Other", []).append(v)
    body = '<p class="eyebrow" style="margin-top:16px">All venues</p><h1>Know before you go</h1>' \
           + present.answer_box("This is every NYC bar and club we have checked. Open a page for the dress code, age, cover, and how to get in, each with its sources and the date. If a fact was not found, the page says so instead of guessing. Closed places stay marked closed.") \
           + '<p class="lede">Dress code, age and how to get in for NYC bars and clubs, each with its sources and the date we checked.</p>'
    for b in sorted(by_b):
        anchor = re.sub(r"[^a-z0-9]+", "-", b.lower()).strip("-")
        body += f'<h2 id="{e(anchor)}">{e(b)}</h2><div class="vlist two posters">'
        for v in by_b[b]:
            age = (v.get("age") or {}).get("value")
            answer = "Dress: " + e((v.get("dress") or {}).get("answer") or "not found yet")
            body += vcard(v, f'{v.get("neighborhood", "")} · {v.get("type", "")}',
                          answer + (f" · Age: {e(age)}" if age else ""))
        body += "</div>"
    body += (
        '<style>'
        '@media (min-width:768px){body.venues-index .venues-book{padding-right:150px}}'
        '@media (min-width:1041px){body.venues-index .venues-book{padding-right:280px}}'
        '</style>'
        '<section class="venues-book">'
        '<h2>Book a night out</h2>'
        '<p class="small">Check each listing\'s age policy on the booking page. '
        'Rooftop and speakeasy tours are typically 21+; observation decks and cruises are all-ages options.</p>'
        + affiliates.mixed_block(
            affiliates.VENUES, affiliates.KLOOK_VENUES,
            "nynightlife-venues", "venues-strip", u)
        + '</section>'
    )
    pairs = [(v["name"], f"/venues/{v['slug']}.html") for v in open_vs]
    schema = [present.item_list("NYC bars and clubs", pairs),
              {"@context": "https://schema.org", "@type": "CollectionPage",
               "name": "NYC bars and clubs", "dateModified": max(v.get("checked", "2026-10-18") for v in vs)}]
    write("/venues/index.html", page("NYC bars & clubs: dress code, age, cover | NY Nightlife",
                                     f"Checked, sourced door facts for {len(open_vs)} NYC bars and clubs: dress code, age, cover and how to get in, each with the date we checked it.",
                                     "/venues/", body, schema, body_class="no-bar venues-index",
                                     updated=max(v.get("checked", "2026-10-18") for v in vs)))


def dress_hub(vs):
    open_vs = sorted([v for v in vs if v.get("status") != "closed"], key=lambda x: x["name"].lower())
    rows = "".join(
        f'<tr><td data-label="Venue"><a href="{u("/venues/" + v["slug"] + ".html")}">{e(v["name"])}</a><div class="small">{e(v.get("neighborhood", ""))}</div></td>'
        f'<td data-label="Dress code">{e((v.get("dress") or {}).get("answer") or "Not found yet")}</td>'
        f'<td data-label="Age">{e((v.get("age") or {}).get("value") or "Not found yet")}</td>'
        f'<td data-label="Cover">{e((v.get("cover") or {}).get("value") or "Not found yet")}</td></tr>' for v in open_vs)
    checked_iso = max(v.get("checked", "2026-10-18") for v in vs)
    checked = fmt_date(checked_iso)
    chips = present.place_chips(open_vs)
    import pages
    dress_photos = {
        "night-tours": ("home", "An East Village sidewalk at night"),
        "bar-crawls": ("employees-only", "Employees Only"),
        "rooftop-speakeasy": ("magic-hour-rooftop", "The Moxy Times Square, home of Magic Hour"),
    }
    dress_book = pages._offer_posters(
        ("night-tours", "bar-crawls", "rooftop-speakeasy"),
        "nynightlife-nyc-dress-codes", "nyc-dress-codes", dress_photos)
    dress_row = present.poster_row(
        dress_book, "Book a night out",
        "Viator searches for night tours, a bar crawl, and a rooftop or speakeasy tour, separate from the dress-code table. "
        + affiliates.NOTE,
        u("/affiliate-disclosure.html"), "book")
    faqs = [
        ("What should you wear to a NYC cocktail bar?",
         'Most cocktail bars publish no dress code. "Smart casual" is the safe default.'),
        ("Where do sneakers and athletic wear get turned away?",
         "Clubs and rooftops are where sneakers, athletic wear and hats get turned away."),
        ("What age are the venues in this table?",
         "Almost every venue here is 21+ at night. Bring a physical ID."),
    ]
    body = present.guide_hero("NYC bar & club dress codes", "The roundup", checked_iso, chips) + f"""
<p class="lede">What {len(open_vs)} New York bars and clubs say about dress code, age and cover, and what sources report when the venue says nothing. Checked {checked}.</p>
{present.jump_nav([("short", "The short version"), ("table", "Venue by venue"), ("book", "Book"), ("questions", "Questions"), ("sources", "Sources")])}
<aside class="short-answer" id="short"><p class="label">Short answer</p><ul class="clean">
<li>Most cocktail bars publish no dress code. "Smart casual" is the safe default.</li>
<li>Clubs and rooftops are where sneakers, athletic wear and hats get turned away.</li>
<li>Almost every venue here is 21+ at night. Bring a physical ID.</li></ul></aside>
<h2 id="table">Venue by venue</h2>
<div class="scroll-x"><table class="compare"><thead><tr><th>Venue</th><th>Dress code</th><th>Age</th><th>Cover</th></tr></thead><tbody>{rows}</tbody></table></div>
{dress_row}
{present.faq_html(faqs)}
<p class="small" id="sources">Each venue page lists its sources. <a href="{u('/how-we-check.html')}">How we check</a>. Seasonal route: <a href="{u('/guides/nyc-holiday-nights.html')}">NYC holiday nights 2026</a>. <a href="{u('/guides/free-things-to-do-nyc-at-night.html')}">Free at night</a>.</p>"""
    schema = [
        {"@context": "https://schema.org", "@type": "Article", "headline": "NYC bar & club dress codes",
         "dateModified": max(v.get("checked", "2026-10-18") for v in vs), "author": {"@type": "Person", "name": "Dan Herlehy"}},
        present.faq_schema(faqs),
    ]
    write("/guides/nyc-dress-codes.html", page("NYC bar & club dress codes (checked) | NY Nightlife",
                                                f"Dress code, age and cover for {len(vs)} NYC bars and clubs in one table, with the source for each fact and the date we checked it.",
                                                "/guides/nyc-dress-codes.html", body, schema, "no-bar"))


# ---------------------------------------------------------------- run

# Files the pages need that live outside the generator: the Ledger CSS and photos
# from _build, and Nyla's chatbot files from the site root (kept byte-for-byte).
CHATBOT = ["css/concierge.css", "assets/nyla-full-welcome.webp", "assets/nyla-full-welcome.png", "assets/nyla-head.png"]


def sitemap(vs, pbs, extra=()):
    """Generated, not hand-maintained. lastmod, dateModified, and the visible
    Updated line come from freshness.py (git history, or the day the listings changed)."""
    paths = ["/", "/venues/", "/guides/", "/guides/nyc-dress-codes.html"]
    paths += [f"/venues/{v['slug']}.html" for v in vs]
    paths += [f"/plans/{p['slug']}.html" for p in pbs]
    paths += [p for p, _date in extra]
    paths += ["/about.html", "/how-we-check.html", "/affiliate-disclosure.html",
              "/privacy.html", "/contact.html"]
    import freshness
    freshness.publish(OUT, paths)


def copy_static():
    import shutil
    site = ROOT.parent
    # Nyla's updated script lives in _build until cutover, so the old live site keeps the old one
    pairs = [(ROOT / "site.css", OUT / "css" / "site.css"), (ROOT / "concierge.js", OUT / "js" / "concierge.js"),
             (ROOT / "nyla-voice.js", OUT / "js" / "nyla-voice.js"),
             (ROOT / "live.js", OUT / "js" / "live.js"), (ROOT / "signal.js", OUT / "js" / "signal.js"),
             (ROOT / "tonight.js", OUT / "js" / "tonight.js"),
             (ROOT / "night-map.js", OUT / "js" / "night-map.js")]
    # the responsive set from make_images.py; its <slug>.jpg replaces the master
    pairs += [(f, OUT / "img" / f.name) for f in sorted(GEN.glob("*.jpg"))]
    pairs += [(f, OUT / "img" / f.name) for f in sorted(GEN.glob("*.webp"))]
    pairs += [(f, OUT / "img" / "og" / f.name) for f in sorted(OG_DIR.glob("*.jpg"))]
    pairs += [(f, OUT / "fonts" / f.name) for f in sorted((site / "fonts").glob("*.woff2"))]
    if OUT.resolve() != site.resolve():
        pairs += [(site / c, OUT / c) for c in CHATBOT]
    for src, dst in pairs:
        if src.exists() and src.resolve() != dst.resolve():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)


def _local_target(ref):
    target = ref.split("?")[0].split("#")[0]
    if not target.startswith("/"):
        return None
    if target.endswith("/"):
        target += "index.html"
    return target.lstrip("/")


def _refs_in(text):
    refs = re.findall(r'(?:src|href)="(/[^"]+)"', text)
    refs += re.findall(r'https://nynightlife\.com(/[^"\s)<]+)', text)
    for srcset in re.findall(r'srcset="([^"]+)"', text):
        refs += [c.strip().split()[0] for c in srcset.split(",") if c.strip().startswith("/")]
    return refs


def audit_urls(root):
    """Sitemap entries must be real, indexable, canonical pages with a lastmod.
    Internal links in HTML and llms.txt must point at a file that exists."""
    root = pathlib.Path(root)
    problems = []
    missing = set()
    for f in list(root.rglob("*.html")) + [root / "llms.txt", root / "llms-full.txt"]:
        if not f.is_file():
            continue
        rel = f.relative_to(root).as_posix()
        if rel.startswith("_build/") or "/.git/" in f.as_posix():
            continue
        text = f.read_text(encoding="utf-8")
        for ref in _refs_in(text):
            target = _local_target(ref)
            if target and not (root / target).exists():
                missing.add(f"{rel} -> /{target}")
    if missing:
        problems.append("broken internal links:\n  " + "\n  ".join(sorted(missing)))
    sm_path = root / "sitemap.xml"
    sm = sm_path.read_text(encoding="utf-8") if sm_path.exists() else ""
    blocks = re.findall(r"<url>(.*?)</url>", sm, re.S)
    if not blocks:
        problems.append("sitemap.xml has no <url> entries")
    seen = set()
    for block in blocks:
        loc_m = re.search(r"<loc>\s*https://nynightlife\.com([^<]*?)\s*</loc>", block)
        mod_m = re.search(r"<lastmod>\s*(\d{4}-\d{2}-\d{2})\s*</lastmod>", block)
        if not loc_m:
            problems.append("sitemap url missing a loc")
            continue
        path = loc_m.group(1) or "/"
        if not path.startswith("/"):
            path = "/" + path
        if path in seen:
            problems.append(f"sitemap repeats {path}")
        seen.add(path)
        if not mod_m:
            problems.append(f"sitemap {path} missing lastmod YYYY-MM-DD")
        target = _local_target(path)
        page = root / target if target else None
        if page is None or not page.exists():
            problems.append(f"sitemap {path} does not exist")
            continue
        html_txt = page.read_text(encoding="utf-8")
        robots_m = re.search(r'<meta name="robots" content="([^"]*)"', html_txt)
        robots = robots_m.group(1) if robots_m else "index,follow"
        if "noindex" in robots:
            problems.append(f"sitemap lists noindex URL {path}")
        if 'http-equiv="refresh"' in html_txt:
            problems.append(f"sitemap lists a redirect {path}")
        canon_m = re.search(r'<link rel="canonical" href="([^"]+)"', html_txt)
        canon = canon_m.group(1) if canon_m else ""
        want = "https://nynightlife.com" + path
        if canon != want:
            problems.append(f"sitemap {path} canonical is {canon or 'missing'}, expected {want}")
    import freshness
    problems.extend(freshness.problems(root))
    if problems:
        raise SystemExit("URL audit failed:\n  " + "\n  ".join(problems)
                         + "\n(if these are images, run: python _build/make_images.py && python _build/make_og.py)")
    return True


def check_output():
    """Every local file the pages ask for must exist, and the sitemap may only
    list indexable canonical URLs. A missing derivative used to ship as an
    empty hero and a 404 share image, with no warning."""
    return audit_urls(OUT)


# Search and AI crawlers named explicitly, so a later blanket rule cannot shut them out by accident.
AI_CRAWLERS = ("Googlebot", "Bingbot", "GPTBot", "OAI-SearchBot", "ChatGPT-User",
               "PerplexityBot", "Perplexity-User", "ClaudeBot", "Claude-SearchBot", "Claude-User",
               "Google-Extended", "Applebot", "Applebot-Extended", "DuckDuckBot")
# IndexNow (Bing, Yandex, Seznam, Naver): the key file proves we own the host.
INDEXNOW_KEY = "40baafd86b39bcff5ee06b570a9016c3"


def write_icons():
    """favicon.ico for browsers that ask for it by name, the web manifest, and the IndexNow key file."""
    manifest = {"name": "NY Nightlife", "short_name": "NY Nightlife", "start_url": "/",
                "display": "browser", "background_color": "#05070C", "theme_color": "#05070C",
                "icons": [{"src": "/assets/apple-touch-icon.png", "sizes": "180x180", "type": "image/png"},
                          {"src": "/assets/logo-square.png", "sizes": "512x512", "type": "image/png"}]}
    (OUT / "site.webmanifest").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8", newline="\n")
    (OUT / f"{INDEXNOW_KEY}.txt").write_text(INDEXNOW_KEY, encoding="utf-8", newline="\n")
    ico = OUT / "favicon.ico"
    if not ico.exists():
        from PIL import Image
        Image.open(OUT / "assets" / "favicon-32.png").save(ico, sizes=[(16, 16), (32, 32)])


def write_meta(live_day):
    (OUT / "robots.txt").write_text(
        "User-agent: *\nAllow: /\n\n"
        + "".join(f"User-agent: {bot}\nAllow: /\n\n" for bot in AI_CRAWLERS)
        + "Sitemap: https://nynightlife.com/sitemap.xml\n",
        encoding="utf-8", newline="\n")
    write_icons()
    (OUT / "llms.txt").write_text(
        "# NY Nightlife\n\n"
        "> Know before you go for New York bars and clubs: dress code, age, cover, hours, and what is on tonight. "
        "Facts are sourced and dated. Event listings come from NYC Open Data and, when configured, Ticketmaster Discovery. "
        "Every fact is sourced and dated. There is no aggregate rating on this site.\n\n"
        "## Start here\n"
        "- [Home](https://nynightlife.com/): tonight in New York, the night map, and the checked door facts\n"
        "- [Tonight](https://nynightlife.com/tonight/): what's on tonight and this week, plus which checked venues are open\n"
        "- [Beyond the bar](https://nynightlife.com/beyond-the-bar/): comedy, live music, harbor cruises, December lights, and observation decks for a New York night that is not a bar. Hours, dress, and door details come from each venue's own sources\n"
        "- [This weekend](https://nynightlife.com/this-weekend/): Friday 5am through Monday 5am in New York, from the same feeds\n"
        "- [Venues](https://nynightlife.com/venues/): door facts for the checked bars and clubs\n"
        "- [Group nights](https://nynightlife.com/plans/): Group Nights HQ, with poster cards for a birthday night, a bachelorette night, a bachelor night, a boat party, and harbor cruises\n"
        "- [Guides](https://nynightlife.com/guides/): nine checked guides for the door, where to go, and the season. Dress codes, the 4am close, under 21, speakeasies, rooftops, comedy, free nights, holiday nights, and New Year's Eve.\n"
        "- [NYC speakeasies](https://nynightlife.com/guides/nyc-speakeasies.html): hidden doors and walk-in cocktail bars from checked venue pages\n"
        "- [NYC rooftop bars](https://nynightlife.com/guides/nyc-rooftop-bars.html): hours and dress for the rooftops we have checked\n"
        "- [Dress codes](https://nynightlife.com/guides/nyc-dress-codes.html): dress, age, and cover for every checked venue, in one table\n"
        "- [Closing time](https://nynightlife.com/guides/nyc-bar-closing-time.html): the 4am on-premises rule, and who lists later hours\n"
        "- [Under 21](https://nynightlife.com/guides/under-21-nyc-bars-clubs.html): the drinking age, and which checked rooms admit some under-21s\n"
        "- [Comedy clubs](https://nynightlife.com/guides/nyc-comedy-clubs.html): rooms the clubs publish, plus comedy in the feed\n"
        "- [New Year's Eve 2026](https://nynightlife.com/guides/nyc-new-years-eve.html): Times Square ball drop, Circle Line NYE cruises, and the 4am last call\n"
        "- [Holiday nights 2026](https://nynightlife.com/guides/nyc-holiday-nights.html): Dyker Heights lights, the Rockefeller tree, winter villages, and festive bars\n"
        "- [Free at night](https://nynightlife.com/guides/free-things-to-do-nyc-at-night.html): the Staten Island Ferry, Dyker Heights, Bryant Park skate admission, and free evening events from the feed\n"
        "- [Bachelorette night](https://nynightlife.com/plans/bachelorette-night.html): NYC bachelorette party ideas for 10. Cruise, party bus, or yacht, priced per person from listings checked October 18, 2026. The route links venue pages\n"
        "- [NYC dinner and sunset cruises](https://nynightlife.com/plans/nyc-dinner-cruises.html): piers and timing for sunset, dinner, and New Year's Eve cruises\n"
        "- [NYC boat party](https://nynightlife.com/plans/nyc-boat-party.html): the 18+ DJ cruise and the dinner boat\n"
        "- [NYC night tours](https://nynightlife.com/plans/nyc-night-tours.html): an observation deck, Harbor Lights from Pier 83, then comedy or a night-tour search\n"
        "- [Bachelor party](https://nynightlife.com/plans/bachelor-party.html): NYC bachelor party ideas. A boat, a comedy room, or a checked club\n"
        "- [Birthday night](https://nynightlife.com/plans/birthday-night.html): NYC birthday party ideas for adults. A dinner cruise, a comedy room, a speakeasy crawl, or a rooftop and a club\n"
        "- [How we check](https://nynightlife.com/how-we-check.html): confirmed, one source, unconfirmed, and not found\n"
        "- [About](https://nynightlife.com/about.html): independent guide run by Dan Herlehy. No payment for coverage\n"
        "- [Affiliate disclosure](https://nynightlife.com/affiliate-disclosure.html): Viator partner ID P00330813 and Klook AID 145278\n"
        "- [What changed](https://nynightlife.com/changes/): dated log of door-fact edits. Thin logs stay noindex\n"
        "- [Image credits](https://nynightlife.com/image-credits.html): photograph licenses, plus the night-map data sources\n"
        "- [Contact](https://nynightlife.com/contact.html): hello@nynightlife.com\n"
        "- [Privacy](https://nynightlife.com/privacy.html): cookieless counts, no ad trackers, chat stays in the browser\n"
        "- [Full index](https://nynightlife.com/llms-full.txt): every checked venue, plus the guides and plans\n\n"
        f"Event feed dated {live_day}. A venue's checked date is on its line in llms-full.txt, not this index date.\n",
        encoding="utf-8", newline="\n")
    lines = ["# NY Nightlife, full index\n",
             "Each venue page repeats only the facts checked for that place. "
             "Guides and plans state only what a cited source said. "
             "We do not publish reviews or ratings.\n",
             "\n## Guides and plans\n"]
    for label, url in (
        ("Home", "https://nynightlife.com/"),
        ("Tonight", "https://nynightlife.com/tonight/"),
        ("Beyond the bar", "https://nynightlife.com/beyond-the-bar/"),
        ("This weekend", "https://nynightlife.com/this-weekend/"),
        ("Venues", "https://nynightlife.com/venues/"),
        ("Group nights", "https://nynightlife.com/plans/"),
        ("Guides", "https://nynightlife.com/guides/"),
        ("NYC speakeasies", "https://nynightlife.com/guides/nyc-speakeasies.html"),
        ("NYC rooftop bars", "https://nynightlife.com/guides/nyc-rooftop-bars.html"),
        ("Dress codes", "https://nynightlife.com/guides/nyc-dress-codes.html"),
        ("Closing time", "https://nynightlife.com/guides/nyc-bar-closing-time.html"),
        ("Under 21", "https://nynightlife.com/guides/under-21-nyc-bars-clubs.html"),
        ("Comedy clubs", "https://nynightlife.com/guides/nyc-comedy-clubs.html"),
        ("New Year's Eve 2026", "https://nynightlife.com/guides/nyc-new-years-eve.html"),
        ("Holiday nights 2026", "https://nynightlife.com/guides/nyc-holiday-nights.html"),
        ("Free at night", "https://nynightlife.com/guides/free-things-to-do-nyc-at-night.html"),
        ("Bachelorette night", "https://nynightlife.com/plans/bachelorette-night.html"),
        ("NYC dinner and sunset cruises", "https://nynightlife.com/plans/nyc-dinner-cruises.html"),
        ("NYC boat party", "https://nynightlife.com/plans/nyc-boat-party.html"),
        ("NYC night tours", "https://nynightlife.com/plans/nyc-night-tours.html"),
        ("Bachelor party", "https://nynightlife.com/plans/bachelor-party.html"),
        ("Birthday night", "https://nynightlife.com/plans/birthday-night.html"),
        ("How we check", "https://nynightlife.com/how-we-check.html"),
        ("About", "https://nynightlife.com/about.html"),
        ("Affiliate disclosure", "https://nynightlife.com/affiliate-disclosure.html"),
        ("What changed", "https://nynightlife.com/changes/"),
        ("Image credits", "https://nynightlife.com/image-credits.html"),
        ("Contact", "https://nynightlife.com/contact.html"),
        ("Privacy", "https://nynightlife.com/privacy.html"),
    ):
        lines.append(f"- [{label}]({url})\n")
    lines.append("\n## Venues\n")
    for f in sorted((ROOT / "data" / "venues").glob("*.json")):
        v = json.loads(f.read_text(encoding="utf-8"))
        lines.append(f"- [{v['name']}](https://nynightlife.com/venues/{v['slug']}.html): {v.get('type', 'venue')} in {v.get('neighborhood', '')}, {v.get('borough', '')}. Checked {v.get('checked', '')}.\n")
    (OUT / "llms-full.txt").write_text("".join(lines), encoding="utf-8", newline="\n")


def main():
    loaded = [json.loads(f.read_text(encoding="utf-8")) for f in sorted((ROOT / "data" / "venues").glob("*.json"))]
    vs = [venue_page(raw, loaded) for raw in loaded]
    venues_index(vs)
    dress_hub(vs)
    import pages
    tonight_js = f"{u('/js/tonight.js')}?v={TONIGHT_V}"
    XH = {"u": u, "page": page, "write": write, "fmt_date": fmt_date, "OUT": OUT, "LIVE_V": LIVE_V,
          "tonight_js": tonight_js, "night_js": f"{u('/js/night-map.js')}?v={NIGHT_V}"}
    plan_rows = pages.build(page, write, u, actions, fmt_date, vs,
                            {"plate": plate, "vcard": vcard, "poster": poster_card, "picture": picture,
                             "newsletter": lambda: extras.newsletter_block(XH), "tonight_js": tonight_js,
                             "night_js": XH["night_js"], "OUT": OUT})
    extras.tonight_page(XH, vs)
    extras.weekend_page(XH, vs)
    changed = extras.changes_pages(XH, vs)   # None while the log is too thin to index
    extra = [extras.guide_under21(XH, vs), extras.guide_closing(XH, vs)] + ([("/changes/", changed)] if changed else [])
    extra += [("/tonight/", "2026-11-11"), ("/this-weekend/", "2026-11-11")] + list(plan_rows or [])
    import nyla
    pbs = [json.loads(f.read_text(encoding="utf-8")) for f in sorted((ROOT / "data" / "playbooks").glob("*.json"))]
    copy_static()
    snap = events.load_snapshot()
    # Freeze the clock. The sitemap walk below can cross the second an event
    # ends. A later public_feed() would drop that row, and Nyla would no
    # longer match data/events.json (211 vs 212 on the 2026-12-08 daily build).
    feed_now = events.local_now()
    feed = events.write_public_feed(snap, OUT / "data" / "events.json", feed_now)
    # The free-night list uses this feed and this clock. A later public_feed()
    # can drop a row that ends during the sitemap walk (the 211 vs 212 miss).
    fetched = (snap.get("fetched_at") or "")[:10] or "unknown"
    extra.append(pages.free_at_night(
        page, write, u, actions, {"picture": picture},
        feed.get("events") or [], feed_now, fetched))
    live_day = (snap.get("fetched_at") or SITE_EDITED)[:10]
    extra = [(p, live_day if p in ("/tonight/", "/", "/this-weekend/") else d) for p, d in extra]
    write_meta(live_day)
    sitemap(vs, pbs, extra)
    # Rebuild Nyla after the public feed and guide pages exist, so her file
    # carries the same fetched_at and the same canonical guides as the site.
    # events_feed is the object just written, not a second filter of the snapshot.
    nyla.build(
        write, fmt_date, vs, pbs, events.iso(feed_now),
        guides=nyla.collect_guides(OUT),
        events_feed=feed,
        extra_plans=nyla.collect_html_plans(OUT, pbs),
    )
    import redirects
    redirects.write_redirects(OUT)
    check_output()
    posters = sorted(set(present.POSTER_FALLBACKS))
    if posters:
        print(f"poster fallbacks ({len(posters)}), add a licensed photo for: " + "; ".join(posters))
    else:
        print("poster fallbacks: none, every venue, place and event card has a real photo")
    print(f"built {len(vs)} venue pages + hubs into {OUT}")


if __name__ == "__main__":
    main()
