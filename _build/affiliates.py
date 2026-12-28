"""Affiliate links.

Viator, approved 2026-11-09 (partner P00330813, mcid 42383). Ratings, review
counts and prices are copied from that list. Search links have none, and this
module never invents them.

Klook, approved 2026-11-26 (account AID 145278). Each href is a Link-converter
URL from the Klook portal, used exactly. This module does not add a price, a
rating, or any other Klook product URL.
"""
import html
import urllib.parse

e = html.escape

PID = "P00330813"
MCID = "42383"
PARTNER = "viator"

# Slugs whose own checked facts describe a speakeasy or a hidden-door bar.
# SpeakeasyGo (a ticketing site) does not count.
SPEAKEASY_SLUGS = ("employees-only", "the-back-room", "please-dont-tell")
# Closest checked venue to a drag night: costumes, "dress to express", cabaret tables.
DRAG_SLUGS = ("house-of-yes",)

OFFERS = (
    {
        "id": "night-tours",
        "title": "NYC night tours",
        "go": "See tours",
        "url": "https://www.viator.com/searchResults/all?text=New+York+City+night+tours",
    },
    {
        "id": "sunset-yacht",
        "title": "Sunset cocktail cruise",
        "detail": "Small yacht",
        "rating": "4.9",
        "reviews": "105",
        "from_price": "$86",
        "go": "Book",
        "url": "https://www.viator.com/tours/New-York-City/New-York-City-Sunset-Cruise-on-small-yacht/d687-6288P50",
    },
    {
        "id": "sunset-dinner",
        "title": "Sunset and dinner cruises",
        "go": "See cruises",
        "url": "https://www.viator.com/searchResults/all?text=New+York+City+sunset+dinner+cruise",
    },
    {
        "id": "sunset-cruise",
        "title": "Sunset cruises",
        "go": "See cruises",
        "url": "https://www.viator.com/searchResults/all?text=New+York+City+sunset+cruise",
    },
    {
        "id": "dinner-cruise",
        "title": "Dinner cruises",
        "go": "See cruises",
        "url": "https://www.viator.com/searchResults/all?text=New+York+City+dinner+cruise",
    },
    {
        "id": "jazz-brunch",
        "title": "Jazz and brunch cruises",
        "go": "See cruises",
        "url": "https://www.viator.com/searchResults/all?text=New+York+City+jazz+brunch+cruise",
    },
    {
        "id": "bar-crawls",
        "title": "NYC bar crawls",
        "go": "See crawls",
        "url": "https://www.viator.com/searchResults/all?text=NYC+bar+crawl",
    },
    {
        "id": "comedy",
        "title": "Comedy shows",
        "go": "See shows",
        "url": "https://www.viator.com/searchResults/all?text=New+York+City+comedy+show+tickets",
    },
    {
        "id": "rooftop-speakeasy",
        "title": "Rooftop and speakeasy tours",
        "go": "See tours",
        "url": "https://www.viator.com/searchResults/all?text=New+York+City+rooftop+tour+speakeasy+tour",
    },
    {
        "id": "drag",
        "title": "Drag bar crawl",
        "detail": "Fabulous Drag Night",
        "rating": "4.9",
        "reviews": "22",
        "from_price": "$49",
        "go": "Book",
        "url": "https://www.viator.com/tours/New-York-City/Fabulous-Drag-Night/d687-247404P1",
    },
    {
        "id": "nye",
        "title": "NYE cruises",
        "go": "See cruises",
        "url": "https://www.viator.com/searchResults/all?text=NYC+New+Years+Eve+cruise+open+bar+fireworks",
    },
    # Holiday guide, product pages opened 2026-11-25. No rating or from-price:
    # the dinner listing's from-price was not the same on two views that day,
    # and the lights tours did not both print a star rating.
    {
        "id": "dyker-lights",
        "title": "Dyker Heights lights",
        "detail": "Christmas lights bus tour",
        "go": "Book",
        "url": "https://www.viator.com/tours/New-York-City/Dyker-Heights-Christmas-Lights-Tour/d687-14061P2",
    },
    {
        "id": "holiday-lights-bus",
        "title": "Holiday lights bus",
        "detail": "NYC holiday lights tour",
        "go": "Book",
        "url": "https://www.viator.com/tours/New-York-City/New-York-City-Holiday-Lights-Tour/d687-2625HL",
    },
    {
        "id": "bateaux-dinner",
        "title": "Dinner cruise",
        "detail": "Bateaux New York",
        "go": "Book",
        "url": "https://www.viator.com/tours/New-York-City/Bateaux-New-York-Dinner-Cruise/d687-5042NYCBAT",
    },
)
BY_ID = {o["id"]: o for o in OFFERS}

# Homepage strip: all-ages evergreen searches only. No bar-crawl, drag, or open-bar cards.
HOME = ("night-tours", "comedy")
# Tonight strip: same all-ages rule. Beyond the Bar is the crawl front door.
TONIGHT = ("comedy", "night-tours")
BACH = ("sunset-yacht", "sunset-dinner")
# Search links only. The priced yacht product stays on home and the bachelorette page.
CRUISES = ("sunset-cruise", "dinner-cruise", "nye", "jazz-brunch")
# Weekend, speakeasy, rooftop, and NYE guides. Search links only: no copied price.
WEEKEND = ("night-tours", "sunset-cruise", "dinner-cruise", "bar-crawls")
SPEAKEASY_GUIDE = ("rooftop-speakeasy", "bar-crawls")
ROOFTOP_GUIDE = ("rooftop-speakeasy", "sunset-cruise")
NYE_GUIDE = ("nye", "night-tours")
# Product pages, not searches. The dinner card is Bateaux's dinner cruise.
# A holiday-only menu was not on a product page we could verify.
HOLIDAY_GUIDE = ("dyker-lights", "holiday-lights-bus", "bateaux-dinner")
# /venues/ directory strip. Search links only: no copied price.
VENUES = ("rooftop-speakeasy", "night-tours")

# Open venues that had no affiliate card. One existing search link each.
# (offer id, placement prefix). Campaign is nynightlife-<slug>.
# Hidden-door and cocktail rooms → the speakeasy/rooftop tour search.
# Le Bain is a rooftop club. Dead Rabbit is a FiDi cocktail bar → bar crawl.
# Clubs, listening rooms, and ticketed halls → night tours.
# Comedy and the priced yacht/drag products are not used here: none of these
# pages are a comedy club or that specific tour.
EXTRA_VENUE = {
    "attaboy": ("rooftop-speakeasy", "speakeasy"),
    "beauty-and-essex": ("rooftop-speakeasy", "speakeasy"),
    "death-and-co": ("rooftop-speakeasy", "speakeasy"),
    "the-dead-rabbit": ("bar-crawls", "crawl"),
    "le-bain": ("rooftop-speakeasy", "rooftop"),
    "bossa-nova-civic-club": ("night-tours", "night"),
    "elsewhere": ("night-tours", "night"),
    "good-room": ("night-tours", "night"),
    "knockdown-center": ("night-tours", "night"),
    "marquee-new-york": ("night-tours", "night"),
    "musica-club": ("night-tours", "night"),
    "nebula": ("night-tours", "night"),
    "nowadays": ("night-tours", "night"),
    "pacha-new-york": ("night-tours", "night"),
    "paragon": ("night-tours", "night"),
    "public-records": ("night-tours", "night"),
    "the-box": ("night-tours", "night"),
}

NOTE = "We may earn a commission when you book through these links, at no extra cost to you."
NOTE_ONE = "We may earn a commission when you book through this link, at no extra cost to you."

# Exact portal links. Do not rebuild these, and do not add a price or a rating.
KLOOK_AID = "145278"
KLOOK_OFFERS = (
    {
        "id": "top-of-the-rock",
        "title": "Top of the Rock",
        "detail": "Observation deck",
        "go": "Book",
        "url": "https://affiliate.klook.com/redirect?aid=145278&aff_adid=1599974&k_site=https%3A%2F%2Fwww.klook.com%2Fen-US%2Factivity%2F2964-top-of-the-rock-new-york%2F",
    },
    {
        "id": "harbor-lights",
        "title": "Harbor Lights cruise",
        "detail": "Circle Line · evening",
        "go": "Book",
        "url": "https://affiliate.klook.com/redirect?aid=145278&aff_adid=1599975&k_site=https%3A%2F%2Fwww.klook.com%2Fen-US%2Factivity%2F10784-harbor-lights-cruise-new-york%2F",
    },
    {
        "id": "lion-king",
        "title": "The Lion King",
        "detail": "Broadway",
        "go": "Tickets",
        "url": "https://affiliate.klook.com/redirect?aid=145278&aff_adid=1599976&k_site=https%3A%2F%2Fwww.klook.com%2Fen-US%2Factivity%2F7705-lion-king-broadway-show-ticket-new-york%2F",
    },
    {
        "id": "citypass",
        "title": "New York CityPASS",
        "detail": "Attraction pass",
        "go": "Book",
        "url": "https://affiliate.klook.com/redirect?aid=145278&aff_adid=1599977&k_site=https%3A%2F%2Fwww.klook.com%2Fen-US%2Factivity%2F11167-new-york-city-pass-attractions-new-york%2F",
    },
    {
        "id": "gocity",
        "title": "Go City New York",
        "detail": "All-inclusive pass",
        "go": "Book",
        "url": "https://affiliate.klook.com/redirect?aid=145278&aff_adid=1599978&k_site=https%3A%2F%2Fwww.klook.com%2Fen-US%2Factivity%2F107217-new-york-all-inclusive-pass%2F",
    },
    {
        "id": "ny-destination",
        "title": "New York on Klook",
        "detail": "Destination page",
        "go": "Browse",
        "url": "https://affiliate.klook.com/redirect?aid=145278&aff_adid=1599979&k_site=https%3A%2F%2Fwww.klook.com%2Fen-US%2Fdestination%2Fc93-new-york%2F",
    },
)
KLOOK_BY_ID = {o["id"]: o for o in KLOOK_OFFERS}
# Visitor strip: night deck, evening cruise, a Broadway ticket, and the two passes.
KLOOK_AHEAD = ("top-of-the-rock", "harbor-lights", "lion-king", "citypass", "gocity")
# Home is the visitor start, so it also carries the New York destination page.
KLOOK_VISITOR = KLOOK_AHEAD + ("ny-destination",)
KLOOK_HARBOR = ("harbor-lights",)
KLOOK_SHOW = ("lion-king",)
# Tonight strip: Broadway ticket and the evening Harbor Lights cruise.
KLOOK_TONIGHT = ("lion-king", "harbor-lights")
# /venues/ directory strip: evening cruise and the night observation deck.
KLOOK_VENUES = ("harbor-lights", "top-of-the-rock")
# Homepage strip: same two all-ages Klook offers, Harbor Lights then Top of the Rock.
KLOOK_HOME = ("harbor-lights", "top-of-the-rock")


def href(offer, campaign):
    parts = urllib.parse.urlsplit(offer["url"])
    kept = [(k, v) for k, v in urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
            if k not in ("pid", "mcid", "medium", "campaign")]
    query = urllib.parse.urlencode(kept + [
        ("pid", PID), ("mcid", MCID), ("medium", "link"), ("campaign", campaign)])
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc, parts.path, query, ""))


def _sub(offer):
    bits = []
    if offer.get("detail"):
        bits.append(offer["detail"])
    if offer.get("rating"):
        bits.append(f'{offer["rating"]} · {offer["reviews"]} reviews · from {offer["from_price"]}')
    return " · ".join(bits) if bits else "Viator"


def _card(offer, campaign, placement):
    return (
        f'<a class="card-link" href="{e(href(offer, campaign))}" '
        f'rel="sponsored nofollow noopener" target="_blank" '
        f'data-partner="{PARTNER}" data-placement="{e(placement)}" data-track="{e(offer["title"])}">'
        f'<span>{e(offer["title"])}<span class="sub">{e(_sub(offer))}</span></span>'
        f'<span class="go">{e(offer["go"])} →</span></a>'
    )


def _group(links, n, u, heading, note, heading_id):
    if heading:
        hid = f' id="{e(heading_id)}"' if heading_id else ""
        h = f"<h2{hid}>{e(heading)}</h2>"
    else:
        h = ""
    cls = "book-grid" if n > 1 else "book-one"
    line = note or (NOTE if n > 1 else NOTE_ONE)
    return (
        f'{h}<div class="{cls}">{links}</div>'
        f'<p class="aff-note">{line} <a href="{u("/affiliate-disclosure.html")}">Affiliate disclosure.</a></p>'
    )


def block(ids, campaign, placement, u, heading=None, note=None, heading_id=None):
    """A compact group of existing card-links, plus the FTC line."""
    links = "".join(_card(BY_ID[i], campaign, placement) for i in ids)
    return _group(links, len(ids), u, heading, note, heading_id)


def _ksub(offer):
    return f'{offer["detail"]} · Klook' if offer.get("detail") else "Klook"


def _kcard(offer, placement):
    return (
        f'<a class="card-link" href="{e(offer["url"])}" '
        f'rel="sponsored nofollow noopener" target="_blank" '
        f'data-partner="klook" data-placement="{e(placement)}" data-track="{e(offer["title"])}">'
        f'<span>{e(offer["title"])}<span class="sub">{e(_ksub(offer))}</span></span>'
        f'<span class="go">{e(offer["go"])} →</span></a>'
    )


def klook_block(ids, placement, u, heading=None, note=None, heading_id=None):
    """Text-only Klook cards. The href is the portal URL, with nothing added."""
    links = "".join(_kcard(KLOOK_BY_ID[i], placement) for i in ids)
    return _group(links, len(ids), u, heading, note, heading_id)


def mixed_block(viator_ids, klook_ids, campaign, placement, u, heading=None, note=None, heading_id=None, klook_placement=None):
    """One compact Viator + Klook grid, plus a single FTC line."""
    kplace = placement if klook_placement is None else klook_placement
    links = "".join(_card(BY_ID[i], campaign, placement) for i in viator_ids)
    links += "".join(_kcard(KLOOK_BY_ID[i], kplace) for i in klook_ids)
    return _group(links, len(viator_ids) + len(klook_ids), u, heading, note, heading_id)


def venue_block(v, u):
    """One related Viator card on a venue page, or nothing."""
    if v.get("status") == "closed":
        return ""
    slug = v["slug"]
    if v.get("type") == "rooftop bar":
        return block(("rooftop-speakeasy",), "nynightlife-rooftop", f"rooftop:{slug}", u)
    if slug in SPEAKEASY_SLUGS:
        return block(("rooftop-speakeasy",), "nynightlife-speakeasy", f"speakeasy:{slug}", u)
    if slug in DRAG_SLUGS:
        return block(("drag",), "nynightlife-drag", f"drag:{slug}", u)
    extra = EXTRA_VENUE.get(slug)
    if extra:
        offer, kind = extra
        return block((offer,), f"nynightlife-{slug}", f"{kind}:{slug}", u)
    return ""
