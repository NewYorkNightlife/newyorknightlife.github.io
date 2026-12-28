"""Affiliate markup: real Viator facts only, exact Klook portal links, sponsored rel.

Run after build.py (the Daily build does). The page scan reads the HTML that
build just wrote.
"""
import html
import json
import pathlib
import re
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import affiliates  # noqa: E402
import build  # noqa: E402

REL = 'rel="sponsored nofollow noopener"'
PRICED = {"sunset-yacht": ("4.9", "105", "$86"), "drag": ("4.9", "22", "$49")}


def _fail(msg):
    print("FAIL", msg)
    return 1


def main():
    errors = 0
    u = lambda p: p
    if affiliates.HOME != ("night-tours", "comedy"):
        errors += _fail("HOME is not NYC night tours then Comedy shows")
    if affiliates.KLOOK_HOME != ("harbor-lights", "top-of-the-rock"):
        errors += _fail("KLOOK_HOME is not Harbor Lights then Top of the Rock")
    if affiliates.TONIGHT != ("comedy", "night-tours"):
        errors += _fail("TONIGHT is not Comedy shows then NYC night tours")
    if affiliates.KLOOK_TONIGHT != ("lion-king", "harbor-lights"):
        errors += _fail("KLOOK_TONIGHT is not The Lion King then Harbor Lights")
    home = affiliates.mixed_block(
        affiliates.HOME, affiliates.KLOOK_HOME,
        "nynightlife-home", "home", u, "Tickets and tours",
        klook_placement="klook:home")
    if home.count("<a ") != 5:
        errors += _fail(f"home block has {home.count('<a ')} anchors, want 4 offers + disclosure link")
    if home.count('class="card-link"') != 4 or home.count('href="/affiliate-disclosure.html"') != 1:
        errors += _fail("home block shape")
    if home.count('data-partner="viator"') != 2 or home.count('data-partner="klook"') != 2:
        errors += _fail("home mixed block should be 2 Viator and 2 Klook cards")
    if home.count('data-placement="home"') != 2 or home.count('data-placement="klook:home"') != 2:
        errors += _fail("home mixed block placement")
    if home.count(REL) != 4:
        errors += _fail("home mixed block missing sponsored rel")
    if "campaign=nynightlife-home" not in home or "pid=P00330813" not in home or "mcid=42383" not in home:
        errors += _fail("home mixed block lost the Viator campaign")
    if re.search(r"\$\d|4\.\d", home):
        errors += _fail("home mixed block invented a rating or price")
    if "bar+crawl" in home or "open+bar" in home or "Fabulous-Drag" in home:
        errors += _fail("home mixed block added a bar-crawl or open-bar link")
    tonight_block = affiliates.mixed_block(
        affiliates.TONIGHT, affiliates.KLOOK_TONIGHT,
        "nynightlife-tonight", "tonight", u, "Tickets and tours",
        klook_placement="klook:tonight")
    if tonight_block.count("<a ") != 5:
        errors += _fail(f"tonight block has {tonight_block.count('<a ')} anchors, want 4 offers + disclosure link")
    if tonight_block.count('class="card-link"') != 4 or tonight_block.count('href="/affiliate-disclosure.html"') != 1:
        errors += _fail("tonight block shape")
    if tonight_block.count('data-partner="viator"') != 2 or tonight_block.count('data-partner="klook"') != 2:
        errors += _fail("tonight mixed block should be 2 Viator and 2 Klook cards")
    if tonight_block.count('data-placement="tonight"') != 2 or tonight_block.count('data-placement="klook:tonight"') != 2:
        errors += _fail("tonight mixed block placement")
    if tonight_block.count(REL) != 4 or tonight_block.count('target="_blank"') != 4:
        errors += _fail("tonight mixed block missing sponsored rel or target")
    if "campaign=nynightlife-tonight" not in tonight_block or "pid=P00330813" not in tonight_block or "mcid=42383" not in tonight_block:
        errors += _fail("tonight mixed block lost the Viator campaign")
    if "aid=145278" not in tonight_block or "aff_adid=1599976" not in tonight_block or "aff_adid=1599975" not in tonight_block:
        errors += _fail("tonight mixed block lost a Klook portal link")
    if re.search(r"\$\d|4\.\d", tonight_block):
        errors += _fail("tonight mixed block invented a rating or price")
    if "bar+crawl" in tonight_block or "NYC bar crawls" in tonight_block or "open+bar" in tonight_block or "Fabulous-Drag" in tonight_block:
        errors += _fail("tonight mixed block added a bar-crawl or open-bar link")
    for offer in affiliates.OFFERS:
        url = affiliates.href(offer, "nynightlife-home")
        for key, val in (("pid", "P00330813"), ("mcid", "42383"), ("medium", "link"), ("campaign", "nynightlife-home")):
            if f"{key}={val}" not in url:
                errors += _fail(f"{offer['id']} missing {key}={val}: {url}")
        if "viator.com" not in url:
            errors += _fail(f"{offer['id']} left viator")
        card = affiliates.block((offer["id"],), "nynightlife-x", "x", u)
        if REL not in card or 'target="_blank"' not in card:
            errors += _fail(f"{offer['id']} rel/target")
        if 'data-partner="viator"' not in card or 'data-placement="x"' not in card:
            errors += _fail(f"{offer['id']} tracking attrs")
        if offer["id"] in PRICED:
            for bit in PRICED[offer["id"]]:
                if bit not in card:
                    errors += _fail(f"{offer['id']} dropped fact {bit}")
        else:
            if re.search(r"\$\d|4\.\d", card):
                errors += _fail(f"{offer['id']} invented a rating or price: {card}")
    roof = affiliates.venue_block({"slug": "mr-purple", "type": "rooftop bar", "status": "open"}, u)
    if "nynightlife-rooftop" not in roof or 'data-placement="rooftop:mr-purple"' not in roof:
        errors += _fail("rooftop venue card")
    speak = affiliates.venue_block({"slug": "please-dont-tell", "type": "cocktail bar", "status": "open"}, u)
    if "nynightlife-speakeasy" not in speak:
        errors += _fail("speakeasy venue card")
    drag = affiliates.venue_block({"slug": "house-of-yes", "type": "club", "status": "open"}, u)
    if "$49" not in drag or "nynightlife-drag" not in drag:
        errors += _fail("drag venue card")
    plain = affiliates.venue_block({"slug": "nebula", "type": "club", "status": "open"}, u)
    if "nynightlife-nebula" not in plain or "searchResults" not in plain or 'data-placement="night:nebula"' not in plain:
        errors += _fail("club venue card")
    if "affiliate-disclosure.html" not in plain or 'rel="sponsored nofollow noopener"' not in plain:
        errors += _fail("club venue card missing disclosure or rel")
    closed = affiliates.venue_block({"slug": "mr-purple", "type": "rooftop bar", "status": "closed"}, u)
    unknown = affiliates.venue_block({"slug": "not-a-venue", "type": "club", "status": "open"}, u)
    mirage = affiliates.venue_block({"slug": "brooklyn-mirage", "type": "club", "status": "closed"}, u)
    if closed or unknown or mirage:
        errors += _fail("unexpected venue card")
    if len(affiliates.EXTRA_VENUE) != 17:
        errors += _fail(f"expected 17 venue cards, got {len(affiliates.EXTRA_VENUE)}")
    for slug, (offer, kind) in affiliates.EXTRA_VENUE.items():
        card = affiliates.venue_block({"slug": slug, "type": "club", "status": "open"}, u)
        if f"nynightlife-{slug}" not in card or f'data-placement="{kind}:{slug}"' not in card:
            errors += _fail(f"{slug} campaign or placement")
        if "searchResults" not in card or "/tours/" in card:
            errors += _fail(f"{slug} should be a search link, not a product URL")
        if offer not in card and affiliates.BY_ID[offer]["title"] not in card:
            errors += _fail(f"{slug} missing offer {offer}")
    cruises = affiliates.block(affiliates.CRUISES, "nynightlife-nyc-dinner-cruises", "nyc-dinner-cruises", u, "Book a cruise")
    if cruises.count('class="card-link"') != 4 or "searchResults" not in cruises:
        errors += _fail("cruise guide block")
    if cruises.count("searchResults") != 4 or "/tours/" in cruises or re.search(r"\$\d", cruises):
        errors += _fail("cruise guide invented a product or a price")
    if "affiliate-disclosure.html" not in cruises or "nynightlife-nyc-dinner-cruises" not in cruises:
        errors += _fail("cruise guide disclosure or campaign")
    for name, ids in (
        ("weekend", affiliates.WEEKEND),
        ("speakeasy guide", affiliates.SPEAKEASY_GUIDE),
        ("rooftop guide", affiliates.ROOFTOP_GUIDE),
        ("nye guide", affiliates.NYE_GUIDE),
    ):
        card = affiliates.block(ids, "nynightlife-t", "t", u, "Book")
        if card.count('class="card-link"') != len(ids):
            errors += _fail(f"{name} card count")
        if re.search(r"\$\d", card) or "/tours/" in card:
            errors += _fail(f"{name} invented a price or a product url")
        if "searchResults" not in card or "pid=P00330813" not in card:
            errors += _fail(f"{name} lost the viator search tag")
    allowed = {
        "https://affiliate.klook.com/redirect?aid=145278&aff_adid=1599979&k_site=https%3A%2F%2Fwww.klook.com%2Fen-US%2Fdestination%2Fc93-new-york%2F",
        "https://affiliate.klook.com/redirect?aid=145278&aff_adid=1599975&k_site=https%3A%2F%2Fwww.klook.com%2Fen-US%2Factivity%2F10784-harbor-lights-cruise-new-york%2F",
        "https://affiliate.klook.com/redirect?aid=145278&aff_adid=1599974&k_site=https%3A%2F%2Fwww.klook.com%2Fen-US%2Factivity%2F2964-top-of-the-rock-new-york%2F",
        "https://affiliate.klook.com/redirect?aid=145278&aff_adid=1599976&k_site=https%3A%2F%2Fwww.klook.com%2Fen-US%2Factivity%2F7705-lion-king-broadway-show-ticket-new-york%2F",
        "https://affiliate.klook.com/redirect?aid=145278&aff_adid=1599977&k_site=https%3A%2F%2Fwww.klook.com%2Fen-US%2Factivity%2F11167-new-york-city-pass-attractions-new-york%2F",
        "https://affiliate.klook.com/redirect?aid=145278&aff_adid=1599978&k_site=https%3A%2F%2Fwww.klook.com%2Fen-US%2Factivity%2F107217-new-york-all-inclusive-pass%2F",
    }
    prefix = "https://affiliate.klook.com/redirect?aid=145278"
    if len(affiliates.KLOOK_OFFERS) != 6 or {o["url"] for o in affiliates.KLOOK_OFFERS} != allowed:
        errors += _fail("Klook offer list is not the six approved portal links")
    if affiliates.KLOOK_AID != "145278":
        errors += _fail("Klook AID")
    for offer in affiliates.KLOOK_OFFERS:
        if not offer["url"].startswith(prefix) or offer["url"] not in allowed:
            errors += _fail(f"{offer['id']} is not an approved Klook href")
        if "pid=" in offer["url"] or "mcid=" in offer["url"]:
            errors += _fail(f"{offer['id']} gained a Viator parameter")

    def klook_hrefs(markup):
        return [html.unescape(h) for h in re.findall(r'href="([^"]+)"', markup) if "affiliate-disclosure" not in h]

    groups = (
        ("visitor", affiliates.KLOOK_VISITOR),
        ("ahead", affiliates.KLOOK_AHEAD),
        ("harbor", affiliates.KLOOK_HARBOR),
        ("show", affiliates.KLOOK_SHOW),
        ("tonight", affiliates.KLOOK_TONIGHT),
        ("venues", affiliates.KLOOK_VENUES),
        ("home", affiliates.KLOOK_HOME),
    )
    for name, ids in groups:
        card = affiliates.klook_block(ids, "klook:test", u, "Book ahead")
        hrefs = klook_hrefs(card)
        want = [affiliates.KLOOK_BY_ID[i]["url"] for i in ids]
        if hrefs != want:
            errors += _fail(f"{name} hrefs {hrefs}")
        for url in hrefs:
            if not url.startswith(prefix) or url not in allowed:
                errors += _fail(f"{name} href left the approved set: {url}")
        if card.count('data-partner="klook"') != len(ids) or card.count('class="card-link"') != len(ids):
            errors += _fail(f"{name} card count")
        if REL not in card or 'target="_blank"' not in card or 'data-placement="klook:test"' not in card:
            errors += _fail(f"{name} rel, target, or placement")
        if "affiliate-disclosure.html" not in card:
            errors += _fail(f"{name} missing disclosure")
        if re.search(r"\$\d|\b[0-5]\.\d\b", card):
            errors += _fail(f"{name} invented a rating or price: {card}")
        if "viator.com" in card or "<img" in card:
            errors += _fail(f"{name} mixed in Viator or an image")
    root = pathlib.Path(__file__).resolve().parent.parent
    placed = {
        "index.html": affiliates.KLOOK_HOME,
        "this-weekend/index.html": affiliates.KLOOK_AHEAD,
        "plans/index.html": affiliates.KLOOK_AHEAD,
        "guides/nyc-holiday-nights.html": affiliates.KLOOK_AHEAD,
        "guides/free-things-to-do-nyc-at-night.html": ("top-of-the-rock", "harbor-lights"),
        "guides/nyc-new-years-eve.html": affiliates.KLOOK_AHEAD,
        "plans/nyc-dinner-cruises.html": affiliates.KLOOK_HARBOR,
        "plans/nyc-boat-party.html": affiliates.KLOOK_HARBOR,
        "plans/nyc-night-tours.html": ("harbor-lights", "top-of-the-rock", "harbor-lights", "top-of-the-rock"),
        "plans/bachelor-party.html": affiliates.KLOOK_SHOW,
        "plans/bachelorette-night.html": affiliates.KLOOK_HARBOR,
        "plans/birthday-night.html": affiliates.KLOOK_HARBOR,
        "guides/under-21-nyc-bars-clubs.html": ("top-of-the-rock", "harbor-lights", "lion-king", "citypass"),
        "guides/index.html": ("top-of-the-rock", "harbor-lights"),
        "beyond-the-bar/index.html": ("top-of-the-rock", "harbor-lights", "lion-king", "citypass"),
        "tonight/index.html": affiliates.KLOOK_TONIGHT,
        "venues/index.html": affiliates.KLOOK_VENUES,
    }
    venue_dir = pathlib.Path(__file__).resolve().parent / "data" / "venues"
    for vp in sorted(venue_dir.glob("*.json")):
        venue = json.loads(vp.read_text(encoding="utf-8"))
        if venue.get("status") != "open":
            continue
        placed[f"venues/{venue['slug']}.html"] = affiliates.KLOOK_HARBOR
    seen = []
    for path in sorted(root.rglob("*.html")):
        if "_build" in path.parts or ".git" in path.parts:
            continue
        rel = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8")
        found = [html.unescape(h) for h in re.findall(r'href="(https://affiliate\.klook\.com[^"]*)"', text)]
        if not found:
            continue
        seen.append(rel)
        for url in found:
            if not url.startswith(prefix) or url not in allowed:
                errors += _fail(f"{rel} klook href is not one of the six: {url}")
        if rel in placed:
            want = [affiliates.KLOOK_BY_ID[i]["url"] for i in placed[rel]]
            if found != want:
                errors += _fail(f"{rel} klook hrefs {found}")
            if 'data-partner="klook"' not in text or 'rel="sponsored nofollow noopener"' not in text:
                errors += _fail(f"{rel} klook card missing partner or rel")
            if "Affiliate disclosure." not in text:
                errors += _fail(f"{rel} klook card missing disclosure")
        else:
            errors += _fail(f"{rel} has a Klook link and was not a chosen page")
    missing = [rel for rel in placed if rel not in seen]
    if missing:
        errors += _fail("built pages missing Klook: " + ", ".join(missing))
    disclosure = (root / "affiliate-disclosure.html").read_text(encoding="utf-8")
    if "Klook" not in disclosure or "145278" not in disclosure or "Viator" not in disclosure or "P00330813" not in disclosure:
        errors += _fail("affiliate disclosure does not name Klook alongside Viator")
    redirect = root / "things-to-do" / "nyc-night-cruises-and-ferry-experiences.html"
    redir = redirect.read_text(encoding="utf-8")
    if "affiliate.klook.com" in redir or "noindex" not in redir:
        errors += _fail("night-cruise redirect should stay a noindex redirect; Harbor Lights belongs on the cruise guide")
    js = root.joinpath("analytics.js").read_text(encoding="utf-8")
    if 'AFFILIATE = ["viator.com", "affiliate.klook.com"]' not in js or "affiliate.placement" not in js or "affiliate.partner" not in js:
        errors += _fail("analytics.js does not record viator and klook partner and placement")
    for needle in (
        "affiliate.href", "affiliate.link_text", "affiliate.$pathname",
        "transport: 'sendBeacon'", "ticketmaster.com", "universe.com", "klook.com",
        "ticket_click", "TICKET_HOSTS",
        "document.addEventListener('click'",
    ):
        if needle not in js:
            errors += _fail(f"analytics.js missing {needle}")
    if affiliates.VENUES != ("rooftop-speakeasy", "night-tours"):
        errors += _fail("VENUES is not the two agreed Viator searches")
    if affiliates.KLOOK_VENUES != ("harbor-lights", "top-of-the-rock"):
        errors += _fail("KLOOK_VENUES is not Harbor Lights then Top of the Rock")
    mixed = affiliates.mixed_block(
        affiliates.VENUES, affiliates.KLOOK_VENUES,
        "nynightlife-venues", "venues-strip", u, "Book a night out")
    if mixed.count('class="card-link"') != 4 or mixed.count('data-partner="viator"') != 2 or mixed.count('data-partner="klook"') != 2:
        errors += _fail("venues mixed block should be 2 Viator and 2 Klook cards")
    if mixed.count('data-placement="venues-strip"') != 4 or mixed.count(REL) != 4:
        errors += _fail("venues mixed block placement or rel")
    if mixed.count('href="/affiliate-disclosure.html"') != 1 or "Affiliate disclosure." not in mixed:
        errors += _fail("venues mixed block should have one disclosure")
    if "campaign=nynightlife-venues" not in mixed or "pid=P00330813" not in mixed:
        errors += _fail("venues mixed block lost the Viator campaign")
    if re.search(r"\$\d|4\.\d", mixed):
        errors += _fail("venues mixed block invented a rating or price")
    venues_page = (root / "venues" / "index.html").read_text(encoding="utf-8")
    if venues_page.count('data-partner="viator"') != 2 or venues_page.count('data-partner="klook"') != 2:
        errors += _fail("venues index should have exactly 2 Viator and 2 Klook links")
    if venues_page.count('data-placement="venues-strip"') != 4:
        errors += _fail("venues index placement is not venues-strip on every affiliate link")
    strip_links = re.findall(r'<a class="card-link"[^>]*>', venues_page)
    if len(strip_links) != 4:
        errors += _fail(f"venues index has {len(strip_links)} affiliate cards, want 4")
    for tag in strip_links:
        if REL not in tag or 'data-placement="venues-strip"' not in tag or "data-track=" not in tag or "data-partner=" not in tag:
            errors += _fail(f"venues strip link missing rel, placement, partner, or track: {tag}")
    if "Affiliate disclosure." not in venues_page or 'href="/affiliate-disclosure.html"' not in venues_page:
        errors += _fail("venues index missing the visible affiliate disclosure")
    if "campaign=nynightlife-venues" not in venues_page:
        errors += _fail("venues index lost the Viator campaign")
    if "Check each listing's age policy on the booking page" not in venues_page:
        errors += _fail("venues index missing the age-policy note")
    last_borough = max(venues_page.rfind(f'id="{b}"') for b in ("brooklyn", "manhattan", "queens"))
    strip_at = venues_page.find("Book a night out")
    first_strip = venues_page.find('data-placement="venues-strip"')
    if last_borough < 0 or strip_at < 0 or first_strip < 0 or not (last_borough < strip_at < first_strip):
        errors += _fail("borough venue lists should appear before the affiliate strip")
    if venues_page.find('class="vlist two posters"', last_borough) > strip_at:
        errors += _fail("a borough venue list sits after the affiliate strip")
    home_page = (root / "index.html").read_text(encoding="utf-8")
    if home_page.count('data-partner="viator"') != 2 or home_page.count('data-partner="klook"') != 2:
        errors += _fail("homepage should have exactly 2 Viator and 2 Klook links")
    if home_page.count('data-placement="home"') != 2 or home_page.count('data-placement="klook:home"') != 2:
        errors += _fail("homepage placement is not home / klook:home on every affiliate link")
    home_links = re.findall(r'<a class="card-link"[^>]*>', home_page)
    if len(home_links) != 4:
        errors += _fail(f"homepage has {len(home_links)} affiliate cards, want 4")
    for tag in home_links:
        if REL not in tag or "data-track=" not in tag or "data-partner=" not in tag:
            errors += _fail(f"homepage strip link missing rel, partner, or track: {tag}")
        if 'data-placement="home"' not in tag and 'data-placement="klook:home"' not in tag:
            errors += _fail(f"homepage strip link missing placement: {tag}")
    if home_page.count(REL) != 4:
        errors += _fail("homepage sponsored rel count is not 4")
    if "Affiliate disclosure." not in home_page or 'href="/affiliate-disclosure.html"' not in home_page:
        errors += _fail("homepage missing the visible affiliate disclosure")
    if home_page.count('href="/affiliate-disclosure.html"') < 1 or home_page.count('class="aff-note"') != 1:
        errors += _fail("homepage should have one visible affiliate disclosure")
    if "campaign=nynightlife-home" not in home_page or "pid=P00330813" not in home_page:
        errors += _fail("homepage lost the Viator campaign")
    whats = home_page.find('class="whats-on"')
    book = home_page.find('id="book"')
    night = home_page.find('id="night-map"')
    if whats < 0 or book < 0 or night < 0 or not (whats < book < night):
        errors += _fail("homepage affiliate strip is not after Tonight / this week and before Night map")
    if "<h2>Book a night out</h2>" in home_page or "<h2 class=\"as-h3\">On Klook</h2>" in home_page or ">On Klook</h2>" in home_page:
        errors += _fail("old homepage Book a night out / On Klook blocks are still present")
    strip = home_page[book:night] if book >= 0 and night > book else ""
    if "bar+crawl" in strip or "NYC bar crawls" in strip or "open+bar" in strip or "Fabulous-Drag" in strip:
        errors += _fail("homepage strip still links a bar crawl or open-bar offer")
    if "$" in home_page or "4.9" in home_page or "reviews" in home_page:
        errors += _fail("homepage still shows a price, rating, or review count")
    tonight_page = (root / "tonight" / "index.html").read_text(encoding="utf-8")
    if tonight_page.count('data-partner="viator"') != 2 or tonight_page.count('data-partner="klook"') != 2:
        errors += _fail("tonight page should have exactly 2 Viator and 2 Klook links")
    if tonight_page.count('data-placement="tonight"') != 2 or tonight_page.count('data-placement="klook:tonight"') != 2:
        errors += _fail("tonight placement is not tonight / klook:tonight on every affiliate link")
    tonight_links = re.findall(r'<a class="card-link"[^>]*>', tonight_page)
    if len(tonight_links) != 4:
        errors += _fail(f"tonight page has {len(tonight_links)} affiliate cards, want 4")
    for tag in tonight_links:
        if REL not in tag or 'target="_blank"' not in tag or "data-track=" not in tag or "data-partner=" not in tag:
            errors += _fail(f"tonight strip link missing rel, target, partner, or track: {tag}")
        if 'data-placement="tonight"' not in tag and 'data-placement="klook:tonight"' not in tag:
            errors += _fail(f"tonight strip link missing placement: {tag}")
    if tonight_page.count(REL) != 4:
        errors += _fail("tonight sponsored rel count is not 4")
    if "Affiliate disclosure." not in tonight_page or 'href="/affiliate-disclosure.html"' not in tonight_page:
        errors += _fail("tonight page missing the visible affiliate disclosure")
    if tonight_page.count('class="aff-note"') != 1:
        errors += _fail("tonight page should have one visible affiliate disclosure")
    if "campaign=nynightlife-tonight" not in tonight_page or "pid=P00330813" not in tonight_page:
        errors += _fail("tonight page lost the Viator campaign")
    route = tonight_page.find('id="line"')
    tonight_book = tonight_page.find('id="book"')
    tonight_feed = tonight_page.find('data-night-page="tonight"')
    if route < 0 or tonight_book < 0 or tonight_feed < 0 or not (route < tonight_book < tonight_feed):
        errors += _fail("tonight affiliate strip is not after the route line and before the Tonight feed")
    if "<h2>Book a night out</h2>" in tonight_page or ">On Klook</h2>" in tonight_page:
        errors += _fail("old tonight Book a night out / On Klook blocks are still present")
    if tonight_page.count("<h2>Tickets and tours</h2>") != 1:
        errors += _fail("tonight page should have one Tickets and tours heading")
    tonight_strip = tonight_page[tonight_book:tonight_feed] if tonight_book >= 0 and tonight_feed > tonight_book else ""
    if "bar+crawl" in tonight_page or "NYC bar crawls" in tonight_page or "open+bar" in tonight_page or "Fabulous-Drag" in tonight_strip:
        errors += _fail("tonight strip still links a bar crawl or open-bar offer")
    if re.search(r"\$\d|4\.\d", tonight_strip) or "reviews" in tonight_strip:
        errors += _fail("tonight strip still shows a price, rating, or review count")
    if "text=New+York+City+comedy+show+tickets" not in tonight_strip or "text=New+York+City+night+tours" not in tonight_strip:
        errors += _fail("tonight strip missing Comedy shows or NYC night tours")
    if "aff_adid=1599976" not in tonight_strip or "aff_adid=1599975" not in tonight_strip:
        errors += _fail("tonight strip missing The Lion King or Harbor Lights")
    if "href.indexOf(AFFILIATE" in js:
        errors += _fail("analytics.js still matches affiliate links by substring")
    probe = subprocess.run(["node", str(root / "_build" / "test_analytics.js")], capture_output=True, text=True)
    if probe.returncode != 0:
        errors += _fail("analytics click probe\n" + (probe.stdout + probe.stderr)[-1500:])
    dress = (root / "guides" / "nyc-dress-codes.html").read_text(encoding="utf-8")
    dress_book = dress.split('id="book"', 1)[-1].split('id="questions"', 1)[0]
    if dress.count('class="aff-poster"') != 3 or "pid=P00330813" not in dress_book or "affiliate.klook.com" in dress:
        errors += _fail("dress-code page should be three Viator posters and no Klook")
    if "Book a night out" not in dress or "Affiliate disclosure." not in dress_book or 'rel="sponsored nofollow noopener"' not in dress_book:
        errors += _fail("dress-code poster row missing heading, disclosure, or rel")
    if re.search(r"\$\d", dress_book):
        errors += _fail("dress-code posters invented a price")
    under = (root / "guides" / "under-21-nyc-bars-clubs.html").read_text(encoding="utf-8")
    under_book = under.split('id="book"', 1)[-1].split('id="questions"', 1)[0]
    if under.find('id="admit"') > under.find('id="book"') or under.find('id="book"') > under.find('id="rest"'):
        errors += _fail("under-21 bookable nights should sit after who-gets-in and before the 21+ list")
    if under_book.count('class="aff-poster"') != 8 or "Not a bar" not in under:
        errors += _fail("under-21 page should be four Viator posters and four Klook posters")
    if under_book.count('data-partner="viator"') != 4 or under_book.count('data-partner="klook"') != 4:
        errors += _fail("under-21 posters should be four Viator and four Klook")
    if under_book.count('data-partner="viator" data-placement="under-21"') != 4:
        errors += _fail("under-21 Viator placement")
    if under_book.count('data-placement="klook:under-21"') != 4:
        errors += _fail("under-21 Klook placement")
    if under_book.count("campaign=nynightlife-under-21") != 4 or "pid=P00330813" not in under_book:
        errors += _fail("under-21 Viator campaign")
    if 'rel="sponsored nofollow noopener"' not in under_book or "Affiliate disclosure." not in under_book:
        errors += _fail("under-21 posters missing sponsored rel or disclosure")
    for needle in (
        "text=New+York+City+night+tours",
        "text=New+York+City+sunset+cruise",
        "text=New+York+City+comedy+show+tickets",
        "/New-York-City-Holiday-Lights-Tour/",
    ):
        if needle not in under_book:
            errors += _fail(f"under-21 page missing Viator link {needle}")
    for adid in ("1599974", "1599975", "1599976", "1599977"):
        if f"aff_adid={adid}" not in under_book:
            errors += _fail(f"under-21 page missing Klook ad {adid}")
    if "1599978" in under_book or "1599979" in under_book or re.search(r"\$\d", under_book):
        errors += _fail("under-21 posters added Go City, the destination link, or a price")
    if "bar+crawl" in under_book or "Fabulous-Drag" in under_book:
        errors += _fail("under-21 posters added a bar crawl or the drag night")
    venue_dir = pathlib.Path(__file__).resolve().parent / "data" / "venues"
    for vp in sorted(venue_dir.glob("*.json")):
        venue = json.loads(vp.read_text(encoding="utf-8"))
        slug = venue["slug"]
        page = (root / "venues" / f"{slug}.html").read_text(encoding="utf-8")
        closed = venue.get("status") == "closed"
        open_venue = venue.get("status") == "open"
        if closed:
            if "Make a night of it" in page or 'id="make-a-night"' in page or f'data-placement="make:{slug}"' in page:
                errors += _fail(f"{slug} closed page should not include the night strip")
            continue
        if not open_venue:
            continue
        if "Make a night of it" not in page or 'id="make-a-night"' not in page:
            errors += _fail(f"{slug} missing the night strip")
            continue
        strip = page.split('id="make-a-night"', 1)[1]
        for stop in ("Skip it if", 'id="questions"', 'id="sources"'):
            if stop in strip:
                strip = strip.split(stop, 1)[0]
                break
        under_21 = build.admits_under_21(venue)
        want_posters = 3
        if strip.count('class="aff-poster"') != want_posters:
            errors += _fail(f"{slug} night strip has {strip.count('class=\"aff-poster\"')} posters, want {want_posters}")
        if strip.count('data-partner="viator"') < 2 or strip.count('data-partner="klook"') < 1:
            errors += _fail(f"{slug} night strip missing Viator or Klook posters")
        if f'data-placement="make:{slug}"' not in strip or f'data-placement="klook:make:{slug}"' not in strip:
            errors += _fail(f"{slug} night strip placement")
        if "aff_adid=1599975" not in strip or "pid=P00330813" not in strip:
            errors += _fail(f"{slug} strip lost Harbor Lights or the Viator tag")
        posters = re.findall(r'<a class="aff-poster"[^>]*>', strip)
        if len(posters) != want_posters:
            errors += _fail(f"{slug} night strip poster tags {len(posters)}")
        for tag in posters:
            if REL not in tag or "data-track=" not in tag or "data-partner=" not in tag:
                errors += _fail(f"{slug} night strip link missing rel, partner, or track: {tag}")
            if f'data-placement="make:{slug}"' not in tag and f'data-placement="klook:make:{slug}"' not in tag:
                errors += _fail(f"{slug} night strip link missing placement: {tag}")
        if "Affiliate disclosure." not in strip or 'href="/affiliate-disclosure.html"' not in strip:
            errors += _fail(f"{slug} strip missing disclosure")
        if re.search(r"\$\d|4\.\d", strip):
            errors += _fail(f"{slug} night strip invented a rating or price")
        if under_21:
            if "bar+crawl" in strip or "NYC bar crawls" in strip or "bar-crawl" in strip:
                errors += _fail(f"{slug} admits under-21s and night strip still links a bar crawl")
            if "text=New+York+City+night+tours" not in strip or "text=New+York+City+comedy+show+tickets" not in strip:
                errors += _fail(f"{slug} under-21 night strip missing night-tours or comedy")
        facts = page.find('class="facts"')
        strip_at = page.find('id="make-a-night"')
        skip_at = page.find("Skip it if")
        if facts < 0 or strip_at < 0 or facts > strip_at:
            errors += _fail(f"{slug} night strip is not below the venue facts")
        if skip_at >= 0 and strip_at > skip_at:
            errors += _fail(f"{slug} night strip is not above Skip it if")
        venue_card = page.find('class="book-one"')
        if venue_card >= 0 and venue_card > strip_at:
            errors += _fail(f"{slug} night strip is not below the venue affiliate card")
    missing_js = []
    for path in sorted(root.rglob("*.html")):
        if "_build" in path.parts or ".git" in path.parts:
            continue
        text = path.read_text(encoding="utf-8")
        if 'http-equiv="refresh"' in text:
            continue
        if 'src="/analytics.js"' not in text:
            missing_js.append(path.relative_to(root).as_posix())
    if missing_js:
        errors += _fail("pages missing analytics.js: " + ", ".join(missing_js[:12]))
    if errors:
        print(f"{errors} failed")
        return 1
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
