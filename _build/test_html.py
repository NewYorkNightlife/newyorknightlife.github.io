"""Hard checks on the built site. Run after build.py.

Fails on JSON-LD that does not parse, a missing local file a page links to,
or a page that is not an HTML document. Also locks the money pages' titles,
FAQ and breadcrumb schema, affiliate disclosure, and the stable bachelorette
sentence the birthday intent depends on.

Intent phrases are not checked here. Those live in test_nyla.js.
"""
import html
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
MONEY = {
    "/plans/nyc-boat-party.html": "NYC boat party and sunset cruise | NY Nightlife",
    "/plans/nyc-night-tours.html": "NYC Night Tours After Dark | NY Nightlife",
    "/plans/bachelor-party.html": "NYC Bachelor Party Ideas 2026 | NY Nightlife",
    "/plans/birthday-night.html": "NYC Birthday Party Ideas 2026 | NY Nightlife",
    "/guides/nyc-comedy-clubs.html": "NYC comedy clubs | NY Nightlife",
}
FAILS = 0


def fail(msg):
    global FAILS
    FAILS += 1
    print("FAIL", msg)


def local_refs(text):
    """Root-relative links, including ones that only appear inside JSON-LD."""
    refs = re.findall(r'(?:src|href)="(/[^"]+)"', text)
    refs += re.findall(r'https://nynightlife\.com(/[^"\s<]+)', text)
    for srcset in re.findall(r'srcset="([^"]+)"', text):
        refs += [c.strip().split()[0] for c in srcset.split(",") if c.strip().startswith("/")]
    return refs


def main():
    pages = sorted(ROOT.rglob("*.html"))
    if not pages:
        fail("no html")
    for f in pages:
        rel = "/" + f.relative_to(ROOT).as_posix()
        text = f.read_text(encoding="utf-8")
        if not text.lstrip().lower().startswith("<!doctype html"):
            fail(f"{rel} missing doctype")
        if text.lower().count("<html") != 1 or "</html>" not in text.lower():
            fail(f"{rel} is not one html document")
        if text.lower().count("<script") != text.lower().count("</script>"):
            fail(f"{rel} has an unclosed script")
        blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S)
        types = set()
        for i, raw in enumerate(blocks):
            try:
                data = json.loads(raw)
            except json.JSONDecodeError as ex:
                fail(f"{rel} JSON-LD #{i} {ex}")
                continue
            items = data if isinstance(data, list) else [data]
            for item in items:
                if isinstance(item, dict):
                    types.add(item.get("@type"))
        for ref in local_refs(text):
            target = ref.split("?")[0].split("#")[0]
            if target.endswith("/"):
                target += "index.html"
            if not (ROOT / target.lstrip("/")).exists():
                fail(f"{rel} broken link {ref}")
        if rel in MONEY:
            m = re.search(r"<title>(.*?)</title>", text)
            title = m.group(1) if m else ""
            if title != MONEY[rel]:
                fail(f"{rel} title {title!r}")
            if len(title) > 60:
                fail(f"{rel} title length {len(title)}")
            if "FAQPage" not in types or "BreadcrumbList" not in types:
                fail(f"{rel} schema types {types}")
            if 'class="short-answer"' not in text:
                fail(f"{rel} missing answer box")
            if "affiliate-disclosure.html" not in text or "pid=P00330813" not in text or "mcid=42383" not in text:
                fail(f"{rel} missing affiliate disclosure or partner ids")
            if "Checked 2026-11-16" not in text:
                fail(f"{rel} missing checked date")
            if 'rel="sponsored nofollow noopener"' not in text:
                fail(f"{rel} affiliate link missing sponsored rel")
    sitemap = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
    for path in MONEY:
        if f"https://nynightlife.com{path}" not in sitemap:
            fail(f"sitemap missing {path}")
    venues_index = (ROOT / "venues" / "index.html").read_text(encoding="utf-8")
    if venues_index.count('data-partner="viator"') != 2 or venues_index.count('data-partner="klook"') != 2:
        fail("venues index should have exactly 2 Viator and 2 Klook links")
    if venues_index.count('data-placement="venues-strip"') != 4:
        fail("venues index affiliate placement")
    strip_links = re.findall(r'<a class="card-link"[^>]*>', venues_index)
    if len(strip_links) != 4 or any('rel="sponsored nofollow noopener"' not in tag for tag in strip_links):
        fail("venues index affiliate links missing sponsored rel")
    if "Affiliate disclosure." not in venues_index or 'href="/affiliate-disclosure.html"' not in venues_index:
        fail("venues index missing the visible affiliate disclosure")
    last_borough = max(venues_index.rfind(f'id="{b}"') for b in ("brooklyn", "manhattan", "queens"))
    strip_at = venues_index.find("Book a night out")
    if last_borough < 0 or strip_at < 0 or last_borough > strip_at:
        fail("venues index borough lists should appear before the affiliate strip")
    if 'class="venues-book"' not in venues_index or "venues-index" not in venues_index:
        fail("venues index booking strip is missing its layout wrapper")
    bach = (ROOT / "plans/bachelorette-night.html").read_text(encoding="utf-8")
    if "with 6 people" not in bach.lower() and "With 6 people" not in bach:
        fail("bachelorette page missing stable 'With 6 people' sentence")
    m = re.search(r"<title>(.*?)</title>", bach)
    bach_title = html.unescape(m.group(1)) if m else ""
    if bach_title != "NYC Bachelorette Party Ideas 2026 | NY Nightlife" or len(bach_title) > 60:
        fail(f"bachelorette title {bach_title!r}")
    # hubs that should point at the new pages
    for hub, needle in (
        ("plans/index.html", "/plans/nyc-boat-party.html"),
        ("plans/index.html", "/plans/nyc-night-tours.html"),
        ("beyond-the-bar/index.html", "/plans/nyc-night-tours.html"),
        ("index.html", "/plans/nyc-night-tours.html"),
        ("plans/nyc-boat-party.html", "/plans/nyc-night-tours.html"),
        ("plans/nyc-dinner-cruises.html", "/plans/nyc-night-tours.html"),
        ("guides/free-things-to-do-nyc-at-night.html", "/plans/nyc-night-tours.html"),
        ("plans/index.html", "/plans/bachelor-party.html"),
        ("plans/index.html", "/plans/birthday-night.html"),
        ("index.html", "/plans/birthday-night.html"),
        ("plans/index.html", "/guides/nyc-comedy-clubs.html"),
        ("plans/index.html", "/this-weekend/"),
        ("index.html", "/plans/nyc-boat-party.html"),
        ("index.html", "/this-weekend/"),
        ("index.html", "/guides/nyc-speakeasies.html"),
        ("index.html", "/guides/nyc-rooftop-bars.html"),
        ("index.html", "/guides/nyc-new-years-eve.html"),
        ("index.html", "/guides/nyc-holiday-nights.html"),
        ("tonight/index.html", "/guides/nyc-holiday-nights.html"),
        ("tonight/index.html", "/guides/free-things-to-do-nyc-at-night.html"),
        ("beyond-the-bar/index.html", "/guides/free-things-to-do-nyc-at-night.html"),
        ("index.html", "/guides/free-things-to-do-nyc-at-night.html"),
        ("this-weekend/index.html", "/guides/nyc-holiday-nights.html"),
        ("tonight/index.html", "/guides/nyc-comedy-clubs.html"),
        ("tonight/index.html", "/this-weekend/"),
    ):
        if needle not in (ROOT / hub).read_text(encoding="utf-8"):
            fail(f"{hub} does not link to {needle}")
    guide_pages = {
        "/this-weekend/": "NYC this weekend | NY Nightlife",
        "/guides/nyc-speakeasies.html": "NYC speakeasies | NY Nightlife",
        "/guides/nyc-rooftop-bars.html": "NYC rooftop bars | NY Nightlife",
        "/guides/nyc-new-years-eve.html": "New Year's Eve NYC 2026: Cruises & Ball Drop | NY Nightlife",
        "/guides/nyc-holiday-nights.html": "NYC holiday nights 2026 | NY Nightlife",
    }
    for path, want in guide_pages.items():
        if f"https://nynightlife.com{path}" not in sitemap:
            fail(f"sitemap missing {path}")
        target = ROOT / (path.strip("/") + ("/index.html" if path.endswith("/") else ""))
        text = target.read_text(encoding="utf-8")
        m = re.search(r"<title>(.*?)</title>", text)
        title = html.unescape(m.group(1)) if m else ""
        if title != want:
            fail(f"{path} title {title!r}")
        if len(title) > 60:
            fail(f"{path} title length {len(title)}")
        blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S)
        types = set()
        for raw in blocks:
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                continue
            for item in (data if isinstance(data, list) else [data]):
                if isinstance(item, dict):
                    types.add(item.get("@type"))
        if "FAQPage" not in types or "BreadcrumbList" not in types:
            fail(f"{path} schema types {types}")
        if 'class="short-answer"' not in text or 'class="route"' not in text:
            fail(f"{path} missing answer box or route line")
        if "pid=P00330813" not in text or "mcid=42383" not in text:
            fail(f"{path} missing viator partner ids")
        if 'rel="sponsored nofollow noopener"' not in text:
            fail(f"{path} affiliate link missing sponsored rel")
        if "59f0bf98-cda3-4aaf-9bd2-b750205147c8" not in text:
            fail(f"{path} lost the impact verification tag")
        if "dateModified" not in text:
            fail(f"{path} missing dateModified")
    weekend = (ROOT / "this-weekend" / "index.html").read_text(encoding="utf-8")
    if "js/tonight.js" not in weekend or 'data-night-page="weekend"' not in weekend:
        fail("weekend page missing the weekend client")
    if "ItemList" not in weekend or '"@type": "Event"' not in weekend and '"@type":"Event"' not in weekend:
        # Event schema is omitted when the feed has no weekend rows. ItemList still has venues.
        if "ItemList" not in weekend:
            fail("weekend page missing ItemList")
    speak = (ROOT / "guides" / "nyc-speakeasies.html").read_text(encoding="utf-8")
    for slug in ("please-dont-tell", "the-back-room", "attaboy", "employees-only", "death-and-co", "mr-purple"):
        if f"/venues/{slug}.html" not in speak:
            fail(f"speakeasy guide missing {slug}")
    if "phone booth inside Crif Dogs" not in speak or "Toy Company" not in speak or "AB 134" not in speak:
        fail("speakeasy guide dropped a checked door fact")
    if "At a glance" not in speak or "ItemList" not in speak or 'class="compare door-compare"' not in speak:
        fail("speakeasy guide missing the at-a-glance table or ItemList")
    if 'class="route is-doors"' not in speak:
        fail("speakeasy guide missing the door route")
    if "not published" not in speak or "unconfirmed" not in speak:
        fail("speakeasy guide is missing an unconfirmed or unpublished cell")
    if "rooftop bar" not in speak:
        fail("speakeasy guide does not say Mr. Purple is a rooftop")
    roofs = (ROOT / "guides" / "nyc-rooftop-bars.html").read_text(encoding="utf-8")
    for slug in ("230-fifth-rooftop", "westlight", "magic-hour-rooftop", "phd-rooftop-lounge",
                 "harriets-rooftop", "le-bain", "mr-purple", "ophelia-lounge", "somewhere-nowhere"):
        if f"/venues/{slug}.html" not in roofs:
            fail(f"rooftop guide missing {slug}")
    nye = (ROOT / "guides" / "nyc-new-years-eve.html").read_text(encoding="utf-8")
    for needle in ("December 31, 2026", "11:59", "timessquarenyc.org/nye/nye-faq",
                   "circleline.com/nyc-new-years-eve-cruises", "4am"):
        if needle not in nye:
            fail(f"NYE guide missing {needle}")
    if re.search(r"\$\d", nye):
        fail("NYE guide invented a price")
    holiday = (ROOT / "guides" / "nyc-holiday-nights.html").read_text(encoding="utf-8")
    for needle in ("December 2, 2026", "7:00", "mid-December", "Dyker Heights",
                   "d687-14061P2", "d687-2625HL", "d687-5042NYCBAT",
                   "pid=P00330813", "mcid=42383", "FAQPage", "ItemList",
                   "Christmas Eve", "November 25", "last call",
                   "/guides/nyc-new-years-eve.html", "the-dead-rabbit",
                   "somewhere-nowhere"):
        if needle not in holiday:
            fail(f"holiday guide missing {needle}")
    if "every 10 minutes" in holiday or "5pm to 11pm" in holiday or "5 to 11" in holiday:
        fail("holiday guide used unverified Saks showtimes")
    if holiday.count('data-partner="viator"') != 3:
        fail("holiday guide should have 3 Viator cards")
    if "is-poster" in holiday:
        fail("holiday guide drew a poster")
    free = (ROOT / "guides" / "free-things-to-do-nyc-at-night.html").read_text(encoding="utf-8")
    free_title = html.unescape(re.search(r"<title>(.*?)</title>", free).group(1))
    if free_title != "Free things to do in NYC at night | NY Nightlife" or len(free_title) > 60:
        fail(f"free guide title {free_title!r} ({len(free_title)})")
    for needle in (
        "FAQPage", "BreadcrumbList", "ItemList", "dateModified",
        "Staten Island Ferry", "siferryschedule.shtml", "ferry-facts.shtml",
        "24 hours", "Dyker Heights", "mid-December", "Bryant Park",
        "skate admission", "pid=P00330813", "mcid=42383",
        "campaign=nynightlife-free-at-night", "aid=145278",
        'data-partner="viator"', 'data-partner="klook"',
        'data-placement="free-at-night"', 'data-placement="klook:free-at-night"',
        'data-track="', 'rel="sponsored nofollow noopener"',
        "Worth paying for", "Affiliate disclosure.",
        'id="live"', 'class="route"', 'class="short-answer"',
        'class="guide-hero', 'loading="lazy"', 'loading="eager"',
        "/tonight/", "/this-weekend/",
    ):
        if needle not in free:
            fail(f"free guide missing {needle}")
    live = free.split('id="live"', 1)[1].split("</section>", 1)[0]
    if "/tonight/" not in live or "/this-weekend/" not in live:
        fail("free guide live section missing tonight or weekend")
    if "pcard" not in live and "No free listing" not in live:
        fail("free guide live section has neither cards nor the empty note")
    if free.count('data-partner="viator"') != 2 or free.count('data-partner="klook"') != 2:
        fail("free guide should have 2 Viator and 2 Klook posters")
    if "is-poster" in free:
        fail("free guide drew a poster")
    if re.search(r"MoMA|pay-what-you-wish|free Friday", free):
        fail("free guide invented a museum hour")
    for slug in ("magic-hour-rooftop", "phd-rooftop-lounge", "employees-only"):
        if f"/venues/{slug}.html" not in nye:
            fail(f"NYE guide missing {slug}")
    import datetime as dt
    sys.path.insert(0, str(ROOT / "_build"))
    import events
    import pages
    now = dt.datetime(2026, 11, 16, 18, 0, tzinfo=events.NY)
    sample = [
        {"category": "comedy", "title": "Late set", "venue_name": "Gotham", "start": "2026-11-16T20:00:00-05:00"},
        {"category": "music", "title": "A band", "venue_name": "Hall", "start": "2026-11-16T20:00:00-05:00"},
        {"category": "nightlife", "title": "Comedy night", "venue_name": "Bar", "start": "2026-11-17T21:00:00-05:00"},
        {"category": "comedy", "title": "Last week", "start": "2026-11-01T20:00:00-05:00"},
        {"listing": True, "category": "comedy", "title": "Comedy tour", "start": "2026-11-16T20:00:00-05:00"},
        {"category": "comedy", "title": "No time"},
    ]
    picked = pages.comedy_events(sample, now, events.parse_when)
    titles = [ev["title"] for ev in picked]
    if titles != ["Late set", "Comedy night"]:
        fail(f"comedy feed filter returned {titles}")
    beyond_now = dt.datetime(2026, 12, 8, 18, 0, tzinfo=events.NY)
    beyond_sample = [
        {"category": "comedy", "title": "Late set", "start": "2026-12-08T21:00:00-05:00"},
        {"category": "music", "title": "Jazz quartet", "start": "2026-12-08T20:00:00-05:00"},
        {"category": "nightlife", "title": "Club night", "start": "2026-12-08T23:00:00-05:00"},
        {"category": "parks", "title": "Day concert", "start": "2026-12-08T14:00:00-05:00"},
        {"category": "festival", "title": "Karaoke in the park", "start": "2026-12-08T19:00:00-05:00"},
        {"listing": True, "category": "comedy", "title": "Product", "start": "2026-12-08T20:00:00-05:00"},
        {"source": "viator", "category": "tour", "title": "Night tour", "start": "2026-12-08T19:00:00-05:00"},
        {"category": "comedy", "title": "Already over", "start": "2026-11-01T20:00:00-05:00", "end": "2026-11-01T22:00:00-05:00"},
    ]
    beyond_titles = [ev["title"] for ev in pages.beyond_events(beyond_sample, beyond_now)]
    if beyond_titles != ["Karaoke in the park", "Jazz quartet", "Late set"]:
        fail(f"beyond feed filter returned {beyond_titles}")
    # Fixed clock. Do not re-filter the built page with a new local_now(): a row
    # can end between the build and this test, which is the feed-count miss.
    free_now = dt.datetime(2026, 12, 12, 18, 0, tzinfo=events.NY)
    free_sample = [
        {"source": "nyc_parks", "title": "Evening concert", "start": "2026-12-12T17:00:00-05:00", "borough": "Manhattan"},
        {"source": "nyc_parks", "title": "Afternoon class", "start": "2026-12-12T16:00:00-05:00"},
        {"source": "nyc_permits", "title": "Night fair", "start": "2026-12-13T19:30:00-05:00", "borough": "Brooklyn"},
        {"source": "ticketmaster", "title": "Priced show", "start": "2026-12-12T20:00:00-05:00", "price_min": 35},
        {"source": "ticketmaster", "title": "Zero cover", "start": "2026-12-12T21:00:00-05:00", "price_min": 0},
        {"source": "nyc_parks", "title": "After midnight", "start": "2026-12-13T01:00:00-05:00"},
        {"source": "nyc_parks", "title": "Next week plus", "start": "2026-12-20T18:00:00-05:00"},
        {"source": "nyc_parks", "title": "Already over", "start": "2026-12-12T17:00:00-05:00", "end": "2026-12-12T17:30:00-05:00"},
        {"source": "viator", "title": "Viator product", "start": "2026-12-12T19:00:00-05:00"},
        {"listing": True, "source": "nyc_parks", "title": "Listing", "start": "2026-12-12T19:00:00-05:00"},
        {"source": "nyc_parks", "title": "Still going", "start": "2026-12-12T17:30:00-05:00", "end": "2026-12-12T20:00:00-05:00"},
    ]
    free_titles = [ev["title"] for ev in pages.free_night_events(free_sample, free_now)]
    if free_titles != ["Evening concert", "Still going", "Zero cover", "Night fair"]:
        fail(f"free night filter returned {free_titles}")
    if pages.borough_at(40.7829, -73.9654) != "Manhattan":
        fail("borough outline missed Central Park")
    if pages.borough_at(40.6782, -73.9442) != "Brooklyn":
        fail("borough outline missed central Brooklyn")
    home = (ROOT / "index.html").read_text(encoding="utf-8")
    tonight = (ROOT / "tonight" / "index.html").read_text(encoding="utf-8")
    home_title = "NYC nightlife: dress code, age, cover | NY Nightlife"
    home_desc = ("Dress code, cover, age policy and hours for checked NYC bars and clubs. "
                 "Know before you go, with each door fact listed beside the date it was last checked.")
    tonight_title = "Tonight in NYC: things to do tonight | NY Nightlife"
    tonight_desc = ("Things to do in NYC tonight: events from NYC Open Data and Ticketmaster, plus "
                    "which checked bars and clubs are open tonight. Listings refresh daily.")
    tonight_intro = ("This page shows what's on in New York tonight and later this week, with events "
                     "from NYC Open Data and Ticketmaster. It also lists which checked bars and clubs "
                     "are open tonight. The listings refresh daily.")
    for label, text, title, desc in (
        ("home", home, home_title, home_desc),
        ("tonight", tonight, tonight_title, tonight_desc),
    ):
        got_title = html.unescape(re.search(r"<title>(.*?)</title>", text).group(1))
        if got_title != title:
            fail(f"{label} title {got_title!r}")
        if label == "home" and "tonight" in got_title.lower():
            fail("homepage title still targets tonight queries")
        for attr, pattern in (
            ("description", r'<meta name="description" content="([^"]*)"'),
            ("og:title", r'<meta property="og:title" content="([^"]*)"'),
            ("og:description", r'<meta property="og:description" content="([^"]*)"'),
            ("twitter:title", r'<meta name="twitter:title" content="([^"]*)"'),
            ("twitter:description", r'<meta name="twitter:description" content="([^"]*)"'),
        ):
            m = re.search(pattern, text)
            got = html.unescape(m.group(1)) if m else ""
            want = title if attr.endswith("title") else desc
            if got != want:
                fail(f"{label} {attr} {got!r}")
    if f'<p class="lede">{tonight_intro}</p>' not in tonight:
        fail("tonight page missing the evergreen intro paragraph")
    if 'href="/tonight/"' not in home:
        fail("homepage lost its link to /tonight/")
    if "59f0bf98-cda3-4aaf-9bd2-b750205147c8" not in home or "59f0bf98-cda3-4aaf-9bd2-b750205147c8" not in tonight:
        fail("impact site verification missing")
    if "js/tonight.js" not in home or "data-events=" not in home or "data-night-line" not in home:
        fail("home missing the tonight client")
    whats = home.find('class="whats-on"')
    home_book = home.find('id="book"')
    night = home.find('id="night-map"')
    beyond = home.find("<h2>Beyond the bar</h2>")
    if whats < 0 or home_book < 0 or night < 0 or beyond < 0 or not (whats < home_book < night < beyond):
        fail("homepage affiliate strip is not after Tonight / this week and before Night map")
    if "is-poster" in home[night:beyond]:
        fail("night map drew a poster")
    if 'id="night-map-pins"' not in home or "/img/night-map.svg" not in home:
        fail("night map is missing its pin data or borough drawing")
    map_html = home[night:beyond]
    stage = re.search(r'<div class="night-map-stage"[^>]*>', map_html)
    if not stage or 'tabindex="0"' not in stage.group(0):
        fail("night map stage is not keyboard focusable")
    for token in ('data-zoom="in"', 'data-zoom="out"', 'data-zoom="reset"', 'data-hint', "Use two fingers to move the map"):
        if token not in map_html:
            fail(f"night map missing {token}")
    for guide in ("/venues/#manhattan", "/venues/#brooklyn", "/venues/#queens"):
        if guide not in home:
            fail(f"night map missing borough link {guide}")
    import gzip
    svg_path = ROOT / "img" / "night-map.svg"
    if not svg_path.is_file():
        fail("missing img/night-map.svg")
    else:
        draws = "".join(re.findall(r'\sd="([^"]*)"', svg_path.read_text(encoding="utf-8")))
        zipped = len(gzip.compress(draws.encode("utf-8")))
        if zipped > 40_000:
            fail(f"borough paths gzip to {zipped} bytes")
        if zipped < 500:
            fail("borough paths look empty")
    pin_match = re.search(r'<script type="application/json" id="night-map-pins">(.*?)</script>', home, re.S)
    if not pin_match:
        fail("night map pin JSON missing")
    else:
        try:
            pin_rows = json.loads(pin_match.group(1))
        except json.JSONDecodeError as ex:
            fail(f"night map pin JSON {ex}")
            pin_rows = []
        slugs = []
        for row in pin_rows:
            slug = row.get("slug")
            slugs.append(slug)
            photo = row.get("photo") or ""
            if not re.fullmatch(r"/img/[a-z0-9-]+-thumb\.webp", photo):
                fail(f"night map pin {slug} has no real photo")
            elif not (ROOT / photo.lstrip("/")).is_file():
                fail(f"night map pin {slug} photo missing {photo}")
            if not isinstance(row.get("lat"), (int, float)) or not isinstance(row.get("lng"), (int, float)):
                fail(f"night map pin {slug} has no coordinates")
            href = f"/venues/{slug}.html"
            if href not in home:
                fail(f"night map list missing {href}")
        if len(slugs) != len(set(slugs)):
            fail("night map repeated a venue")
        if len(slugs) < 1:
            fail("night map plotted no venues")
    if "js/tonight.js" not in tonight or 'data-night-page="tonight"' not in tonight:
        fail("tonight page missing the tonight client")
    if not (ROOT / "data" / "events.json").is_file():
        fail("missing data/events.json")
    else:
        feed = json.loads((ROOT / "data" / "events.json").read_text(encoding="utf-8"))
        if "events" not in feed or "fetched_at" not in feed:
            fail("events.json is not the week snapshot")
        blob = json.dumps(feed)
        if "apikey" in blob.lower() or "test-key" in blob:
            fail("events.json contains a key")
    if "pid=P00330813" not in tonight or "mcid=42383" not in tonight:
        fail("tonight page lost the viator affiliate")
    tonight_sec = tonight.find('data-night-page="tonight"')
    route = tonight.find('id="line"')
    book = tonight.find('id="book"')
    week = tonight.find("data-week-events")
    questions = tonight.find('id="questions"')
    open_now = tonight.find("Open now, from checked hours")
    good = tonight.find("<h2>Good to know</h2>")
    if min(route, book, tonight_sec, week, questions, open_now, good) < 0 or not (route < book < tonight_sec < week < questions < open_now < good):
        fail("tonight affiliate strip is not after the route line and before the Tonight feed")
    if "<h2>Book a night out</h2>" in tonight or ">On Klook</h2>" in tonight:
        fail("old tonight Book a night out / On Klook blocks are still present")
    if tonight.count("<h2>Tickets and tours</h2>") != 1:
        fail("tonight page should have one Tickets and tours heading")
    book_html = tonight[book:tonight_sec]
    if book_html.count('class="card-link"') != 4:
        fail(f"tonight strip should have exactly 4 sponsored cards, got {book_html.count('class=\"card-link\"')}")
    if book_html.count('data-partner="viator"') != 2 or book_html.count('data-partner="klook"') != 2:
        fail("tonight strip should be two Viator cards and two Klook cards")
    if book_html.count('data-placement="tonight"') != 2 or book_html.count('data-placement="klook:tonight"') != 2:
        fail("tonight booking placement")
    tonight_links = re.findall(r'<a class="card-link"[^>]*>', book_html)
    if len(tonight_links) != 4 or any('rel="sponsored nofollow noopener"' not in tag or 'target="_blank"' not in tag for tag in tonight_links):
        fail("tonight affiliate links missing sponsored rel or target")
    if book_html.count('rel="sponsored nofollow noopener"') != 4 or "Affiliate disclosure." not in book_html:
        fail("tonight booking block missing sponsored rel or disclosure")
    if book_html.count('class="aff-note"') != 1 or 'href="/affiliate-disclosure.html"' not in book_html:
        fail("tonight strip should have one visible affiliate disclosure")
    if "affiliate.klook.com" not in book_html or "campaign=nynightlife-tonight" not in book_html:
        fail("tonight booking block lost a Klook portal link or the Viator campaign")
    if "text=New+York+City+comedy+show+tickets" not in book_html or "text=New+York+City+night+tours" not in book_html:
        fail("tonight strip missing Comedy shows or NYC night tours")
    if "aff_adid=1599976" not in book_html or "aff_adid=1599975" not in book_html or "aid=145278" not in book_html:
        fail("tonight strip missing The Lion King or Harbor Lights")
    if "bar+crawl" in tonight or "NYC bar crawls" in tonight or "open+bar" in tonight:
        fail("tonight page still links a bar crawl")
    if tonight.find('id="book"', book + 1) != -1:
        fail("tonight page repeated the booking block")
    for label, text in (("home", home), ("tonight", tonight)):
        if re.search(r"\b(list|lists) 0\b", text) or re.search(r"\b0 events\b", text) or re.search(r"\b0 tonight\b", text):
            fail(f"{label} shows a bare zero count")
    speak = (ROOT / "guides" / "nyc-speakeasies.html").read_text(encoding="utf-8")
    bach_page = (ROOT / "plans" / "bachelor-party.html").read_text(encoding="utf-8")
    for label, text in (("speakeasies", speak), ("bachelor", bach_page)):
        for needle in ('class="guide-hero', 'class="jump-nav"', 'class="hood-chips"', 'class="fresh"',
                       'class="short-answer"', "59f0bf98-cda3-4aaf-9bd2-b750205147c8"):
            if needle not in text:
                fail(f"{label} missing {needle}")
    if "poster-facts" not in speak or "poster-card" not in bach_page:
        fail("guide posters missing fact rows")
    for rel in ("plans/bachelorette-night.html", "plans/bachelor-party.html", "plans/birthday-night.html", "plans/index.html"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        visible = re.search(
            r'<aside class="short-answer"[^>]*>\s*<p class="label">Short answer</p><p>(.*?)</p>',
            text, re.S)
        plain = html.unescape(visible.group(1)) if visible else ""
        count = len(plain.split())
        if not 40 <= count <= 60:
            fail(f"{rel} short answer is {count} words")
        if 'class="route"' not in text and rel != "plans/index.html":
            fail(f"{rel} missing the route line")
        posters = len(re.findall(r'class="[^"]*\baff-poster\b', text))
        if rel == "plans/index.html":
            if posters < 4:
                fail(f"{rel} has {posters} plan posters")
        else:
            if not 3 <= posters <= 6:
                fail(f"{rel} has {posters} affiliate posters")
            if text.count('rel="sponsored nofollow noopener"') < 3:
                fail(f"{rel} affiliate posters missing sponsored rel")
            faqs = text.count('<details class="qa"')
            if not 5 <= faqs <= 6:
                fail(f"{rel} FAQ count {faqs}")
            if "FAQPage" not in text or "BreadcrumbList" not in text or "dateModified" not in text:
                fail(f"{rel} missing FAQ, breadcrumb, or dateModified")
            if 'loading="eager"' not in text or 'fetchpriority="high"' not in text:
                fail(f"{rel} hero image is not prioritized")
        if 'loading="lazy"' not in text:
            fail(f"{rel} missing lazy images")
        if rel in ("plans/bachelorette-night.html", "plans/bachelor-party.html", "plans/index.html"):
            if "Plan it in 60 seconds" not in text or 'class="sixty-line"' not in text:
                fail(f"{rel} missing the 60-second route")
            if text.count('class="sixty-card"') != 3:
                fail(f"{rel} 60-second route is not 3 stops")
            if 'loading="lazy"' not in text.split('class="sixty-line"', 1)[-1][:4000]:
                fail(f"{rel} 60-second photos are not lazy")
        if rel in ("plans/bachelorette-night.html", "plans/bachelor-party.html"):
            if "Pick your vibe" not in text or text.count("vibe-card") != 3:
                fail(f"{rel} missing the vibe row")
            for tier in ("Good", "Better", "Best"):
                if f'class="tier">{tier}<' not in text:
                    fail(f"{rel} missing the {tier} card")
            visible_q = [html.unescape(q) for q in re.findall(
                r'<details class="qa"[^>]*>\s*<summary>(.*?)</summary>', text, re.S)]
            schema_q = []
            for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
                try:
                    data = json.loads(raw)
                except json.JSONDecodeError as ex:
                    fail(f"{rel} FAQ JSON-LD {ex}")
                    continue
                if isinstance(data, dict) and data.get("@type") == "FAQPage":
                    schema_q = [q.get("name") for q in data.get("mainEntity") or []]
                    for q in data.get("mainEntity") or []:
                        if q.get("@type") != "Question" or not (q.get("acceptedAnswer") or {}).get("text"):
                            fail(f"{rel} FAQ item is not a Question with an answer")
            if visible_q != schema_q:
                fail(f"{rel} FAQPage does not match the visible questions")
        if rel == "plans/bachelorette-night.html":
            for needle in ("campaign=nynightlife-bach", 'data-placement="bach"',
                           'data-placement="klook:bachelorette-night"', 'data-partner="viator"',
                           'data-partner="klook"', 'data-track="'):
                if needle not in text:
                    fail(f"{rel} lost affiliate tracking {needle}")
        if rel == "plans/bachelor-party.html":
            for needle in ("campaign=nynightlife-bachelor-party", 'data-placement="bachelor-party"',
                           'data-placement="klook:bachelor-party"', 'data-partner="viator"',
                           'data-partner="klook"'):
                if needle not in text:
                    fail(f"{rel} lost affiliate tracking {needle}")
    tours = (ROOT / "plans" / "nyc-night-tours.html").read_text(encoding="utf-8")
    tours_visible = re.search(
        r'<aside class="short-answer"[^>]*>\s*<p class="label">Short answer</p><p>(.*?)</p>',
        tours, re.S)
    tours_plain = html.unescape(tours_visible.group(1)) if tours_visible else ""
    if not 40 <= len(tours_plain.split()) <= 60:
        fail(f"night tours short answer is {len(tours_plain.split())} words")
    if "Plan it in 60 seconds" not in tours or tours.count('class="sixty-card"') != 3:
        fail("night tours missing the 3-stop 60-second route")
    if "Pick your vibe" not in tours or tours.count("vibe-card") != 3:
        fail("night tours missing the vibe row")
    for tier in ("Good", "Better", "Best"):
        if f'class="tier">{tier}<' not in tours:
            fail(f"night tours missing the {tier} card")
    book = tours.split('id="book"', 1)[-1].split('id="questions"', 1)[0]
    book_posters = book.count('class="aff-poster"')
    if not 6 <= book_posters <= 8:
        fail(f"night tours book strip has {book_posters} posters")
    for needle in (
        "ItemList", "FAQPage", "BreadcrumbList",
        "campaign=nynightlife-night-tours", "pid=P00330813", "mcid=42383",
        "aff_adid=1599974", "aff_adid=1599975", "aid=145278",
        'data-placement="night-tours"', 'data-placement="klook:night-tours"',
        'data-partner="viator"', 'data-partner="klook"', 'data-track="',
        'rel="sponsored nofollow noopener"', "Affiliate disclosure.",
        'class="route"', 'class="fresh"', "Updated <time datetime=",
        'loading="lazy"', 'loading="eager"', 'fetchpriority="high"',
    ):
        if needle not in tours:
            fail(f"night tours missing {needle}")
    if tours.count("<details class=\"qa\"") < 5 or tours.count("<details class=\"qa\"") > 6:
        fail(f"night tours FAQ count {tours.count('<details class=\"qa\"')}")
    if "4.9" in tours or "$86" in tours:
        fail("night tours copied a Viator rating or yacht price")
    if "is-poster" in tours:
        fail("night tours drew a poster fallback")
    lazy_imgs = re.findall(r"<img\b[^>]*>", tours)
    if not lazy_imgs:
        fail("night tours has no images")
    for img in lazy_imgs:
        if "width=" not in img or "height=" not in img or "loading=" not in img:
            fail(f"night tours image missing width, height, or loading: {img[:120]}")
    visible_q = [html.unescape(q) for q in re.findall(
        r'<details class="qa"[^>]*>\s*<summary>(.*?)</summary>', tours, re.S)]
    schema_q = []
    for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>', tours, re.S):
        data = json.loads(raw)
        if isinstance(data, dict) and data.get("@type") == "FAQPage":
            schema_q = [q.get("name") for q in data.get("mainEntity") or []]
        if isinstance(data, dict) and data.get("@type") == "ItemList" and not data.get("itemListElement"):
            fail("night tours ItemList is empty")
    if visible_q != schema_q:
        fail("night tours FAQPage does not match the visible questions")
    bday = (ROOT / "plans" / "birthday-night.html").read_text(encoding="utf-8")
    for needle in (
        "ItemList", "FAQPage", "BreadcrumbList",
        "/guides/nyc-speakeasies.html", "/guides/nyc-rooftop-bars.html",
        "/guides/nyc-comedy-clubs.html", "/guides/nyc-bar-closing-time.html",
        "/guides/under-21-nyc-bars-clubs.html", "/guides/nyc-dress-codes.html",
        "/plans/nyc-dinner-cruises.html", "/plans/nyc-boat-party.html",
        "/tonight/", "/this-weekend/",
        "pid=P00330813", "mcid=42383", "affiliate.klook.com",
        'data-partner="viator"', 'data-partner="klook"',
        "nynightlife-birthday-night", "klook:birthday-night",
    ):
        if needle not in bday:
            fail(f"birthday page missing {needle}")
    hub_path = ROOT / "beyond-the-bar" / "index.html"
    if not hub_path.is_file():
        fail("missing beyond-the-bar/index.html")
        hub = ""
    else:
        hub = hub_path.read_text(encoding="utf-8")
    for needle in (
        "WebPage", "ItemList", "FAQPage", "BreadcrumbList",
        "/guides/nyc-comedy-clubs.html", "/plans/nyc-boat-party.html",
        "/plans/nyc-dinner-cruises.html", "/guides/nyc-holiday-nights.html",
        "/guides/under-21-nyc-bars-clubs.html", "/tonight/", "/this-weekend/",
        "/venues/public-records.html", "/venues/house-of-yes.html",
        "pid=P00330813", "mcid=42383", "campaign=nynightlife-beyond-the-bar",
        "affiliate.klook.com", 'data-partner="viator"', 'data-partner="klook"',
        'data-placement="beyond-the-bar"', 'data-placement="klook:beyond-the-bar"',
        'rel="sponsored nofollow noopener"', "Affiliate disclosure.",
        'src="/analytics.js"', 'loading="lazy"', 'loading="eager"',
        'class="route"', 'class="short-answer"', 'class="fresh"',
        "Updated <time datetime=",
    ):
        if needle not in hub:
            fail(f"beyond the bar missing {needle}")
    if hub.count('rel="sponsored nofollow noopener"') < 8:
        fail("beyond the bar is missing Viator or Klook posters")
    if "is-poster" in hub:
        fail("beyond the bar drew a poster")
    if "4.9" in hub or "$86" in hub:
        fail("beyond the bar copied a Viator rating or yacht price")
    if 'href="/beyond-the-bar/"' not in home:
        fail("home missing the beyond-the-bar link")
    if 'class="signal-rail is-beyond"' not in home or 'class="signal-rail is-group"' not in home:
        fail("home signal rails missing")
    group = home.find("<h2>Group nights</h2>")
    guides = home.find("<h2>Guides</h2>")
    if not (beyond < group < guides):
        fail("home sections are out of order")
    if home.count('class="sig-tile') != 9:
        fail(f"home signal tiles {home.count('class=\"sig-tile')}")
    if 'id="tonight-box"' in home or "<h2>Most asked about</h2>" in home or "<h2>Why trust this</h2>" in home:
        fail("removed homepage section came back")
    if "<h2>Book ahead</h2>" in home or "<h2>Book a night out</h2>" in home or ">On Klook</h2>" in home:
        fail("old homepage Book a night out / On Klook blocks are still present")
    if home.count('class="card-link"') != 4:
        fail(f"homepage should have exactly 4 sponsored cards, got {home.count('class=\"card-link\"')}")
    if home.count('data-partner="viator"') != 2 or home.count('data-placement="home"') != 2:
        fail("homepage should have exactly 2 Viator cards with data-placement=home")
    if home.count('data-partner="klook"') != 2 or home.count('data-placement="klook:home"') != 2:
        fail("homepage should have exactly 2 Klook cards with data-placement=klook:home")
    home_links = re.findall(r'<a class="card-link"[^>]*>', home)
    if len(home_links) != 4 or any('rel="sponsored nofollow noopener"' not in tag for tag in home_links):
        fail("homepage affiliate links missing sponsored rel")
    if home.count('rel="sponsored nofollow noopener"') != 4:
        fail("homepage sponsored rel count is not 4")
    if "Affiliate disclosure." not in home or 'href="/affiliate-disclosure.html"' not in home:
        fail("homepage missing the visible affiliate disclosure")
    if home.count('class="aff-note"') != 1:
        fail("homepage should have one visible affiliate disclosure")
    if "campaign=nynightlife-home" not in home or 'data-partner="viator"' not in home:
        fail("home lost the Viator block")
    if 'data-placement="klook:home"' not in home or "affiliate.klook.com" not in home or 'data-partner="klook"' not in home:
        fail("home lost the Klook block")
    strip = home[home_book:night]
    if "bar+crawl" in strip or "NYC bar crawls" in strip or "open+bar" in strip or "Fabulous-Drag" in strip:
        fail("homepage strip still links a bar crawl or open-bar offer")
    if "$" in home or "4.9" in home or "reviews" in home:
        fail("homepage still shows a price, rating, or review count")
    if "text=New+York+City+night+tours" not in home or "text=New+York+City+comedy+show+tickets" not in home:
        fail("homepage strip missing NYC night tours or Comedy shows")
    if "aff_adid=1599975" not in home or "aff_adid=1599974" not in home:
        fail("homepage strip missing Harbor Lights or Top of the Rock")
    posters = home[beyond:guides]
    if posters.count('loading="lazy"') < 9 or posters.count('width="') < 9:
        fail("signal tiles missing lazy images with dimensions")
    if re.search(r'<img[^>]+src="https?://', posters):
        fail("signal tiles hotlinked an image")
    if "https://nynightlife.com/beyond-the-bar/" not in sitemap:
        fail("sitemap missing beyond the bar")
    ghub_path = ROOT / "guides" / "index.html"
    if not ghub_path.is_file():
        fail("missing guides/index.html")
        ghub = ""
    else:
        ghub = ghub_path.read_text(encoding="utf-8")
    if 'http-equiv="refresh"' in ghub or "location.replace" in ghub:
        fail("guides hub is still a redirect")
    for needle in (
        "CollectionPage", "ItemList", "FAQPage", "BreadcrumbList",
        'rel="canonical" href="https://nynightlife.com/guides/"',
        'property="og:url" content="https://nynightlife.com/guides/"',
        'property="og:title"', 'name="description"',
        'src="/analytics.js"', 'class="short-answer"', 'class="route"',
        'class="g-rail is-door"', 'class="g-rail is-rooms"', 'class="g-rail is-season"',
        "Get in the door", "Where to go", "Seasonal",
        "campaign=nynightlife-guides-hub", "pid=P00330813", "mcid=42383",
        "affiliate.klook.com", 'data-placement="guides-hub"', 'data-placement="klook:guides-hub"',
        'rel="sponsored nofollow noopener"', "Affiliate disclosure.",
        "/guides/nyc-dress-codes.html", "/guides/under-21-nyc-bars-clubs.html",
        "/guides/nyc-bar-closing-time.html", "/guides/nyc-speakeasies.html",
        "/guides/nyc-rooftop-bars.html", "/guides/nyc-comedy-clubs.html",
        "/guides/free-things-to-do-nyc-at-night.html", "/guides/nyc-holiday-nights.html",
        "/guides/nyc-new-years-eve.html",
    ):
        if needle not in ghub:
            fail(f"guides hub missing {needle}")
    if "is-poster" in ghub:
        fail("guides hub drew a photo fallback poster")
    if ghub.count('class="g-tile') != 9:
        fail(f"guides hub tile count {ghub.count('class=\"g-tile')}")
    gtitle = re.search(r"<title>(.*?)</title>", ghub)
    gtitle = html.unescape(gtitle.group(1)) if gtitle else ""
    if gtitle != "NYC nightlife guides | NY Nightlife" or len(gtitle) > 60:
        fail(f"guides hub title {gtitle!r}")
    if "https://nynightlife.com/guides/" not in sitemap:
        fail("sitemap missing /guides/")
    if "https://nynightlife.com/guides/" not in (ROOT / "llms.txt").read_text(encoding="utf-8"):
        fail("llms.txt missing /guides/")
    for slug in (
        "nyc-dress-codes", "under-21-nyc-bars-clubs", "nyc-bar-closing-time",
        "nyc-speakeasies", "nyc-rooftop-bars", "nyc-comedy-clubs",
        "free-things-to-do-nyc-at-night", "nyc-holiday-nights", "nyc-new-years-eve",
    ):
        gtext = (ROOT / "guides" / f"{slug}.html").read_text(encoding="utf-8")
        if 'class="guides-back"' not in gtext or ">All guides</a>" not in gtext:
            fail(f"{slug} missing the All guides link")
    if 'href="/guides/">Guides' not in home:
        fail("nav missing the guides hub")
    if "phone booth inside Crif Dogs" not in speak:
        fail("speakeasy door fact dropped while restyling")
    moved = (ROOT / "tonight" / "friday-night-nyc.html").read_text(encoding="utf-8")
    if "location.replace" not in moved or 'rel="canonical" href="https://nynightlife.com/tonight/"' not in moved:
        fail("friday-night redirect is not a noindex refresh to /tonight/")
    if "noindex" not in moved:
        fail("friday-night redirect is indexable")
    sys.path.insert(0, str(ROOT / "_build"))
    import redirects
    legacy = {
        "things-to-do/nyc-helicopter-tours-guide.html": "/plans/nyc-night-tours.html",
        "tools/nyc-nightlife-map.html": "/#night-map",
        "plan/uber-lyft-vs-subway-nyc-night.html": "/guides/",
    }
    for rel, target in legacy.items():
        if redirects.REDIRECTS.get(rel) != target:
            fail(f"{rel} is not registered to {target}")
        page = ROOT / rel
        if not page.is_file():
            fail(f"missing redirect file {rel}")
            continue
        text = page.read_text(encoding="utf-8")
        if text != redirects.redirect_html(target):
            fail(f"{rel} is not the generated redirect to {target}")
        path_only = target.split("#", 1)[0]
        canon = "https://nynightlife.com" + path_only
        if f'rel="canonical" href="{canon}"' not in text:
            fail(f"{rel} canonical is not {canon}")
        if f'content="0; url={target}"' not in text or f'location.replace("{target}")' not in text:
            fail(f"{rel} does not send visitors to {target}")
        if "noindex" not in text or "59f0bf98-cda3-4aaf-9bd2-b750205147c8" not in text:
            fail(f"{rel} dropped noindex or the impact verification tag")
        if f"https://nynightlife.com/{rel}" in sitemap:
            fail(f"sitemap lists redirect {rel}")
    map_redirect = (ROOT / "tools" / "nyc-nightlife-map.html").read_text(encoding="utf-8")
    if 'rel="canonical" href="https://nynightlife.com/#night-map"' in map_redirect:
        fail("night-map redirect kept the hash on the canonical URL")
    nye_old = (ROOT / "seasonal" / "new-years-eve-nyc-nightlife.html").read_text(encoding="utf-8")
    if "/guides/nyc-new-years-eve.html" not in nye_old:
        fail("old NYE URL does not point at the new guide")
    miss = (ROOT / "404.html").read_text(encoding="utf-8")
    for needle in ("/tonight/", "/this-weekend/", "/guides/nyc-speakeasies.html",
                   "/guides/nyc-rooftop-bars.html", 'content="noindex"'):
        if needle not in miss:
            fail(f"404 page missing {needle}")
    if "https://nynightlife.com/404.html" in sitemap:
        fail("sitemap lists the 404 page")
    if "friday-night-nyc" in sitemap or "new-years-eve-nyc-nightlife" in sitemap:
        fail("sitemap lists a redirect")
    # Real photos, not posters: every venue page leads with a licensed photo
    # and no built page draws the Night Signal poster for a venue or place.
    sys.path.insert(0, str(ROOT / "_build"))
    import build
    for vp in sorted((ROOT / "venues").glob("*.html")):
        if vp.name == "index.html":
            continue
        text = vp.read_text(encoding="utf-8")
        if 'class="plate photo"' not in text:
            fail(f"{vp.name} has no photo plate")
        if 'class="venue-hero"' not in text:
            fail(f"{vp.name} missing the full-bleed venue hero")
        if not re.search(r'Checked on <time datetime="(\d{4}-\d{2}-\d{2})">\1</time>', text):
            fail(f"{vp.name} missing the checked ISO date")
        if 'class="door-chips"' not in text:
            fail(f"{vp.name} missing door-fact chips")
        if 'class="short-answer"' not in text:
            fail(f"{vp.name} missing the short answer")
        if 'id="dc"' in text and text.find('class="short-answer"') > text.find('id="dc"'):
            fail(f"{vp.name} short answer is below the dress block")
        if 'class="tonight-here"' in text:
            strip = text.split('class="tonight-here"', 1)[1].split("</section>", 1)[0]
            if "tonight-hours" not in strip and "tonight-events" not in strip:
                fail(f"{vp.name} shows an empty tonight strip")
        if "Nearby on the Night Map" in text:
            row = text.split("Nearby on the Night Map", 1)[1].split("</section>", 1)[0]
            if "<img " not in row or "is-poster" in row:
                fail(f"{vp.name} nearby row is not real photos")
        visible = re.search(
            r'<aside class="short-answer"[^>]*>\s*<p class="label">Short answer</p><p>(.*?)</p>',
            text, re.S)
        visible = html.unescape(visible.group(1)) if visible else ""
        described = False
        for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                fail(f"{vp.name} JSON-LD does not parse")
                continue
            for item in (data if isinstance(data, list) else [data]):
                if not isinstance(item, dict):
                    continue
                if item.get("@type") in ("BarOrPub", "NightClub", "Place") and "description" in item:
                    described = True
                    if item.get("description") != visible:
                        fail(f"{vp.name} JSON-LD description does not match the short answer")
                    if item.get("@type") == "Place" and item.get("openingHoursSpecification"):
                        fail(f"{vp.name} marks a closed or unclear place as open")
        if not described:
            fail(f"{vp.name} missing BarOrPub, NightClub, or Place JSON-LD")
        if "FAQPage" not in text:
            fail(f"{vp.name} missing FAQ JSON-LD")
        slug = vp.stem
        venue_json = ROOT / "_build" / "data" / "venues" / f"{slug}.json"
        if venue_json.is_file():
            venue = json.loads(venue_json.read_text(encoding="utf-8"))
            closed = venue.get("status") == "closed"
            if closed:
                if "Make a night of it" in text or 'id="make-a-night"' in text:
                    fail(f"{vp.name} closed page should not include the night strip")
            elif venue.get("status") == "open":
                if "Make a night of it" not in text or 'id="make-a-night"' not in text:
                    fail(f"{vp.name} missing the Make a night of it strip")
                else:
                    strip = text.split('id="make-a-night"', 1)[1]
                    for stop in ("Skip it if", 'id="questions"', 'id="sources"'):
                        if stop in strip:
                            strip = strip.split(stop, 1)[0]
                            break
                    if 'data-partner="viator"' not in strip or 'data-partner="klook"' not in strip:
                        fail(f"{vp.name} night strip missing Viator or Klook")
                    if f'data-placement="make:{slug}"' not in strip or f'data-placement="klook:make:{slug}"' not in strip:
                        fail(f"{vp.name} night strip placement")
                    posters = re.findall(r'<a class="aff-poster"[^>]*>', strip)
                    if not posters or any('rel="sponsored nofollow noopener"' not in tag or "data-track=" not in tag for tag in posters):
                        fail(f"{vp.name} night strip missing sponsored rel or data-track")
                    if "Affiliate disclosure." not in strip or 'href="/affiliate-disclosure.html"' not in strip:
                        fail(f"{vp.name} night strip missing disclosure")
                    if re.search(r"\$\d|4\.\d", strip):
                        fail(f"{vp.name} night strip invented a rating or price")
                    if build.admits_under_21(venue) and ("bar+crawl" in strip or "NYC bar crawls" in strip):
                        fail(f"{vp.name} admits under-21s and night strip still links a bar crawl")
                    if build.admits_under_21(venue) and ("night+tours" not in strip or "comedy+show" not in strip):
                        fail(f"{vp.name} under-21 night strip missing night-tours or comedy")
                    if strip.count('class="aff-poster"') != 3:
                        fail(f"{vp.name} night strip should have 3 posters")
                    facts = text.find('class="facts"')
                    strip_at = text.find('id="make-a-night"')
                    skip_at = text.find("Skip it if")
                    if facts < 0 or strip_at < 0 or facts > strip_at:
                        fail(f"{vp.name} night strip is not below the venue facts")
                    if skip_at >= 0 and strip_at > skip_at:
                        fail(f"{vp.name} night strip is not above Skip it if")
    for hp in ROOT.rglob("*.html"):
        if "_build" in hp.parts or ".git" in hp.parts:
            continue
        if "is-poster" in hp.read_text(encoding="utf-8"):
            fail(f"{hp.relative_to(ROOT)} still draws a poster; add a licensed photo")
    sys.path.insert(0, str(ROOT / "_build"))
    home_types = set()
    for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>', home, re.S):
        data = json.loads(raw)
        for item in data if isinstance(data, list) else [data]:
            if isinstance(item, dict):
                home_types.add(item.get("@type"))
                if item.get("@type") == "Organization":
                    same = item.get("sameAs") or []
                    if "https://github.com/NewYorkNightlife/newyorknightlife.github.io" not in same:
                        fail(f"home Organization sameAs {same}")
                    if item.get("name") != "NY Nightlife" or not item.get("email"):
                        fail("home Organization missing name or email")
                if item.get("@type") == "WebSite" and (item.get("publisher") or {}).get("@id") != "https://nynightlife.com/#organization":
                    fail("home WebSite missing publisher")
                if item.get("@type") == "ItemList" and not item.get("itemListElement"):
                    fail("home ItemList is empty")
    if "Organization" not in home_types:
        fail(f"home schema types {home_types}")
    if '"itemListElement": []' in home or '"itemListElement": []' in tonight:
        fail("empty ItemList JSON-LD")
    llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
    full = (ROOT / "llms-full.txt").read_text(encoding="utf-8")
    for url in (
        "https://nynightlife.com/about.html",
        "https://nynightlife.com/how-we-check.html",
        "https://nynightlife.com/plans/bachelorette-night.html",
        "https://nynightlife.com/plans/birthday-night.html",
        "https://nynightlife.com/plans/nyc-dinner-cruises.html",
        "https://nynightlife.com/plans/nyc-night-tours.html",
        "https://nynightlife.com/llms-full.txt",
        "https://nynightlife.com/beyond-the-bar/",
        "https://nynightlife.com/guides/free-things-to-do-nyc-at-night.html",
    ):
        if url not in llms:
            fail(f"llms.txt missing {url}")
    if "aggregateRating" in llms or "aggregateRating" in full:
        fail("llms invented a rating")
    if "https://nynightlife.com/guides/nyc-dress-codes.html" not in full:
        fail("llms-full.txt missing guides")
    for path in (
        "/guides/nyc-dress-codes.html",
        "/guides/nyc-bar-closing-time.html",
        "/guides/under-21-nyc-bars-clubs.html",
        "/plans/bachelorette-night.html",
        "/plans/nyc-dinner-cruises.html",
        "/plans/",
        "/about.html",
        "/how-we-check.html",
    ):
        target = ROOT / (path.strip("/") + ("/index.html" if path.endswith("/") else ""))
        text = target.read_text(encoding="utf-8")
        if "FAQPage" not in text or 'class="short-answer"' not in text:
            fail(f"{path} missing FAQ or short answer")
        blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S)
        for raw in blocks:
            json.loads(raw)
    under = (ROOT / "guides" / "under-21-nyc-bars-clubs.html").read_text(encoding="utf-8")
    visible_faq = [
        (html.unescape(q), html.unescape(a))
        for q, a in re.findall(r'<details class="qa"[^>]*>\s*<summary>(.*?)</summary><p>(.*?)</p>', under, re.S)
    ]
    schema_faq = []
    article_dates = []
    for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>', under, re.S):
        data = json.loads(raw)
        if data.get("@type") == "FAQPage":
            schema_faq = [
                (item.get("name"), (item.get("acceptedAnswer") or {}).get("text"))
                for item in data.get("mainEntity") or []
            ]
        if data.get("@type") == "Article":
            article_dates.append(data.get("dateModified"))
    if visible_faq != schema_faq:
        fail(f"under-21 FAQPage does not match the visible questions: {visible_faq!r} vs {schema_faq!r}")
    if not any(q.startswith("Can you go to bars or clubs in NYC under 21?") for q, _a in visible_faq):
        fail("under-21 page is missing the answer-first question")
    short = re.search(r'<aside class="short-answer"[^>]*>\s*<p class="label">Short answer</p><p>(.*?)</p>', under, re.S)
    short_text = html.unescape(short.group(1)) if short else ""
    matched = [a for q, a in visible_faq if q.startswith("Can you go to bars or clubs in NYC under 21?")]
    if not matched or matched[0] != short_text:
        fail("under-21 short answer does not match the FAQ answer")
    if article_dates != ["2026-12-31"]:
        fail(f"under-21 dateModified {article_dates}")
    if 'datetime="2026-12-31"' not in under:
        fail("under-21 visible Updated date is not 2026-12-31")
    if under.find('id="admit"') > under.find('id="book"') or under.find('id="book"') > under.find('id="rest"'):
        fail("under-21 bookable nights are not between who-gets-in and the other-venues list")
    if '<details class="checked-rest"' not in under or " checked venues</summary>" not in under:
        fail("under-21 21+ list is not a closed disclosure")
    if '<details class="checked-rest" open' in under:
        fail("under-21 21+ list should start closed")
    if under.count('data-partner="viator"') != 4 or under.count('data-partner="klook"') != 4:
        fail("under-21 page lost a Viator or Klook sponsored link")
    for vp in sorted((ROOT / "venues").glob("*.html")):
        if vp.name == "index.html":
            continue
        text = vp.read_text(encoding="utf-8")
        for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
            data = json.loads(raw)
            for item in data if isinstance(data, list) else [data]:
                if not isinstance(item, dict):
                    continue
                if item.get("@type") not in ("BarOrPub", "NightClub", "Place"):
                    about = item.get("about") if item.get("@type") in ("WebPage", "AboutPage") else None
                    if isinstance(about, dict) and about.get("@type") in ("BarOrPub", "NightClub", "Place"):
                        item = about
                    else:
                        continue
                addr = item.get("address")
                if not isinstance(addr, dict) or addr.get("@type") != "PostalAddress" or addr.get("addressCountry") != "US":
                    fail(f"{vp.name} address is not a US PostalAddress")
                for url in item.get("sameAs") or []:
                    if not str(url).startswith(("https://", "http://")):
                        fail(f"{vp.name} sameAs is not a URL: {url}")
    for rel in ("about.html", "contact.html", "privacy.html", "affiliate-disclosure.html", "how-we-check.html"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        desc = re.search(r'<meta name="description" content="([^"]*)"', text)
        n = len(html.unescape(desc.group(1))) if desc else 0
        if n < 70 or n > 160:
            fail(f"{rel} description length {n}")
    venue_meta_question_checks()
    seo_checks()
    import build
    try:
        build.audit_urls(ROOT)
    except SystemExit as ex:
        fail(str(ex))
    if FAILS:
        print(f"{FAILS} failed")
        return 1
    print("ok")
    return 0


def venue_meta_question_checks():
    """Venue snippets answer the dress-code/cover query from stored fields."""
    cases = {
        "death-and-co": (
            "Does Death & Co have a dress code or cover? No dress code is posted. "
            "No cover is listed. Hours, door policy and how to get in, checked 2026-10-18."
        ),
        "mr-purple": (
            "Does Mr. Purple have a dress code or cover? Dress code: Upscale / smart casual. "
            "Cover: None listed; walk-ins welcome, and the door host has final say."
        ),
    }
    for slug, expected in cases.items():
        path = ROOT / "venues" / f"{slug}.html"
        text = path.read_text(encoding="utf-8")
        found = {}
        for attr, pattern in (
            ("description", r'<meta name="description" content="([^"]*)"'),
            ("og:description", r'<meta property="og:description" content="([^"]*)"'),
            ("twitter:description", r'<meta name="twitter:description" content="([^"]*)"'),
        ):
            m = re.search(pattern, text)
            got = html.unescape(m.group(1)) if m else ""
            found[attr] = got
            if got != expected:
                fail(f"{slug} {attr} {got!r} != {expected!r}")
        if len(set(found.values())) != 1:
            fail(f"{slug} meta/og/twitter descriptions differ: {found}")
        blob = " ".join(found.values()).lower()
        for banned in ("not a listing", "we don't invent", "no prices", "none published"):
            if banned in blob:
                fail(f"{slug} description still has internal wording {banned!r}")


def seo_checks():
    """Search and AI-answer basics for every sitemap URL (2026-12-17 audit).
    A page that loses its snippet, icon, publisher graph or crawler access fails the build."""
    import build
    sm = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
    titles, descs = {}, {}
    for loc in re.findall(r"<loc>(.*?)</loc>", sm):
        rel = loc.replace("https://nynightlife.com/", "")
        rel = (rel + "index.html") if (not rel or rel.endswith("/")) else rel
        text = (ROOT / rel).read_text(encoding="utf-8")
        head_html = text.split("</head>", 1)[0]
        m = re.search(r"<title>(.*?)</title>", head_html)
        title = html.unescape(m.group(1)) if m else ""
        if not 30 <= len(title) <= 65:
            fail(f"{rel} title length {len(title)}: {title!r}")
        if title in titles:
            fail(f"{rel} duplicate title with {titles[title]}")
        titles[title] = rel
        m = re.search(r'<meta name="description" content="([^"]*)"', head_html)
        desc = html.unescape(m.group(1)) if m else ""
        if not 105 <= len(desc) <= 165:
            fail(f"{rel} meta description length {len(desc)}")
        if desc and desc[-1] not in ".!?…)":
            fail(f"{rel} meta description ends mid-sentence: {desc[-20:]!r}")
        if desc in descs:
            fail(f"{rel} duplicate description with {descs[desc]}")
        descs[desc] = rel
        if len(re.findall(r"<h1[\s>]", text)) != 1:
            fail(f"{rel} needs exactly one h1")
        if f'<link rel="canonical" href="{loc}">' not in head_html:
            fail(f"{rel} canonical is not its sitemap URL")
        for needle in ('<html lang="en">', 'name="viewport"', 'property="og:image"', 'name="twitter:card"',
                       'rel="icon"', 'rel="apple-touch-icon"', 'rel="manifest"'):
            if needle not in text[:len(head_html) + 40]:
                fail(f"{rel} head is missing {needle}")
        og = re.search(r'<meta property="og:image" content="https://nynightlife\.com(/[^"]+)"', head_html)
        if not og or not (ROOT / og.group(1).lstrip("/")).is_file():
            fail(f"{rel} og:image file is missing")
        nodes, ids = [], set()
        for raw in re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', head_html, re.S):
            data = json.loads(raw)
            for item in (data.get("@graph") if isinstance(data, dict) and "@graph" in data else
                         data if isinstance(data, list) else [data]):
                if isinstance(item, dict):
                    nodes.append(item)
                    if item.get("@id"):
                        ids.add(item["@id"])
        if "https://nynightlife.com/#organization" not in ids or "https://nynightlife.com/#website" not in ids:
            fail(f"{rel} JSON-LD lacks the site Organization and WebSite")
        page_nodes = [n for n in nodes if n.get("@type") in ("WebPage", "AboutPage", "CollectionPage", "Article")]
        for n in page_nodes:
            for key in ("isPartOf", "publisher"):
                ref = (n.get(key) or {}).get("@id")
                if ref not in ids:
                    fail(f"{rel} {n.get('@type')} {key} does not resolve on the page")
        for img in re.findall(r"<img\b[^>]*>", text):
            if " alt=" not in img or " width=" not in img or " height=" not in img:
                fail(f"{rel} image without alt, width or height: {img[:90]}")
    robots = (ROOT / "robots.txt").read_text(encoding="utf-8")
    for bot in build.AI_CRAWLERS + ("*",):
        if f"User-agent: {bot}\nAllow: /\n" not in robots:
            fail(f"robots.txt does not allow {bot}")
    if "Disallow: /\n" in robots or "Sitemap: https://nynightlife.com/sitemap.xml" not in robots:
        fail("robots.txt blocks the site or drops the sitemap")
    if not (ROOT / "favicon.ico").is_file():
        fail("favicon.ico is missing")
    manifest = json.loads((ROOT / "site.webmanifest").read_text(encoding="utf-8"))
    for icon in manifest.get("icons", []):
        if not (ROOT / icon["src"].lstrip("/")).is_file():
            fail(f"manifest icon missing {icon['src']}")
    key_file = ROOT / f"{build.INDEXNOW_KEY}.txt"
    if not key_file.is_file() or key_file.read_text(encoding="utf-8").strip() != build.INDEXNOW_KEY:
        fail("IndexNow key file is missing or wrong")


if __name__ == "__main__":
    sys.exit(main())
