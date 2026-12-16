"""HTML and schema fragments built only from checked venue facts or event rows."""
import datetime as dt
import html
import re
import urllib.parse

import events as evs

e = html.escape
SITE = "https://nynightlife.com"

CAT_LABEL = {
    "music": "Music", "comedy": "Comedy", "club": "Dance", "nightlife": "Nightlife",
    "theatre": "Theatre", "parks": "Parks", "festival": "Festival", "tour": "Tour",
    "cruise": "Cruise",
}


# Real photographs for card frames. build.py fills PHOTOS from img/dims.json
# (one entry per licensed master: venues, guide places, event fallbacks) and
# BASE with its URL prefix. The Night Signal poster is only drawn when a
# slug has no photo at all, and build.py lists every place that falls back.
PHOTOS = {}
BASE = ""
# Event rows that arrive without an image get the venue's own photo first,
# then a photo of the named place, then a real photo for the category.
EVENT_PLACE_PHOTO = {"merchant's house museum": "merchants-house-museum"}
EVENT_CAT_PHOTO = {"festival": "event-festival", "parks": "event-parks"}
EVENT_DEFAULT_PHOTO = "home"
POSTER_FALLBACKS = []   # names that still got a poster in this build


def has_photo(slug):
    return bool(slug) and slug in PHOTOS


def card_img(slug, alt=""):
    """A licensed photo for a 3:2 card frame (.pcard-media)."""
    w, h = PHOTOS.get(slug) or [1280, 853]
    return (f'<img src="{BASE}/img/{slug}-640.webp" '
            f'srcset="{BASE}/img/{slug}-640.webp 640w, {BASE}/img/{slug}-960.webp 960w" '
            f'sizes="(min-width: 796px) 360px, 100vw" alt="{e(alt)}" width="{int(w)}" height="{int(h)}" '
            f'loading="lazy" decoding="async">')


def thumb_img(slug):
    """A licensed photo for the square venue thumb (.vthumb)."""
    return (f'<span class="vthumb"><picture>'
            f'<source type="image/webp" srcset="{BASE}/img/{slug}-thumb.webp">'
            f'<img src="{BASE}/img/{slug}-thumb.jpg" alt="" width="176" height="176" '
            f'loading="lazy" decoding="async"></picture></span>')


def event_photo(ev):
    """Slug of the best licensed photo for an event that has no image of its own."""
    for slug in (ev.get("venue_slug"),
                 EVENT_PLACE_PHOTO.get((ev.get("venue_name") or "").strip().lower()),
                 EVENT_CAT_PHOTO.get(ev.get("category") or ""),
                 EVENT_DEFAULT_PHOTO):
        if has_photo(slug):
            return slug
    return None


def fnv1a(text):
    """32-bit FNV-1a, same bit pattern as the client poster hash."""
    h = 2166136261
    for ch in str(text or ""):
        h ^= ord(ch)
        h = (h * 16777619) & 0xFFFFFFFF
    return h


def poster_metrics(title):
    h = fnv1a(title)
    return h % 6, 12 + (h % 76), 8 + ((h >> 8) % 70)


def signal_line(kind):
    """Neon category colour for a venue type or a poster vibe line."""
    k = (kind or "").lower()
    if "comedy" in k:
        return "#FFB86B"
    if "rooftop" in k or "festival" in k:
        return "#F0C14A"
    if "theatre" in k or "theater" in k:
        return "#C9B6FF"
    if "park" in k:
        return "#9DCF8A"
    if any(w in k for w in ("music", "jazz", "concert")):
        return "#6EA8FF"
    if any(w in k for w in ("cruise", "tour", "boat", "harbor", "sightseeing")):
        return "#8EB4FF"
    if any(w in k for w in ("cocktail", "speakeasy", "bar", "lounge")):
        return "#FFB86B"
    return "#7DDECF"


def night_poster(title, cat, meta):
    """Night Signal plate: category, title, and place. No letter tile."""
    shown = title or "Tonight"
    variant, px, py = poster_metrics(shown)
    parts = [
        f'<span class="poster pv{variant}" style="--px:{px}%;--py:{py}%" aria-hidden="true">',
        f'<span class="poster-cat">{e(cat or "Nightlife")}</span>',
        f'<span class="poster-t">{e(shown)}</span>',
    ]
    if meta:
        parts.append(f'<span class="poster-m">{e(meta)}</span>')
    parts.append("</span>")
    return "".join(parts)


def words(text):
    return re.findall(r"[A-Za-z0-9$][A-Za-z0-9'’&$–-]*", text or "")


def _one(fact, key):
    return ((fact or {}).get(key) or "").strip()


def short_answer(v):
    """40–60 words from fields already on the venue. No new claims."""
    if v.get("status") == "closed":
        note = (v.get("status_note") or "It is marked closed on this site.").strip()
        text = (f"{v['name']} in {v.get('neighborhood', 'New York')} is marked closed. {note} "
                f"This page does not list it as open. Facts checked {v.get('checked', '')}.")
    else:
        place = ", ".join(x for x in (v.get("neighborhood"), v.get("borough")) if x) or "New York"
        dress = _one(v.get("dress"), "answer")
        if not dress or dress.lower() == "none published":
            dress_bit = "No dress code is posted"
        else:
            dress_bit = "Dress code: " + dress.rstrip(".")
        cover = _one(v.get("cover"), "value")
        cover_bit = ("Cover: " + cover.rstrip(".")) if cover else "No cover is listed"
        hours = _one(v.get("hours"), "value")
        hours_bit = ("Hours: " + hours.rstrip(".")) if hours else "Fixed hours are not listed"
        gi = _one(v.get("getting_in"), "value")
        gi_bit = gi.split(".")[0].strip() if gi else ""
        text = (f"{v['name']} is a {v.get('type') or 'venue'} in {place}. {dress_bit}. {cover_bit}. "
                f"{hours_bit}.")
        if gi_bit:
            text += " " + gi_bit.rstrip(".") + "."
        text += f" Facts checked {v.get('checked', '')}."
    w = text.split()
    if len(w) > 60:
        # Drop the getting-in clause, which is the long one, then hard-cap.
        text = re.sub(r" Hours:.*", "", text)
        hours = _one(v.get("hours"), "value")
        if hours:
            text = text.rstrip(".") + ". Hours: " + hours.rstrip(".") + f". Facts checked {v.get('checked', '')}."
        w = text.split()
        if len(w) > 60:
            text = " ".join(w[:58]).rstrip(".,") + "."
    if len(text.split()) < 40:
        addr = (v.get("address") or "").strip()
        if addr:
            text = text.rstrip(".") + f". Address: {addr}."
        if len(text.split()) < 40:
            text += " Confirm with the venue before you go, because door rules change."
    return re.sub(r"\s+", " ", text).strip()


def venue_faqs(v):
    """Visible Q&As. Empty facts stay 'not found', they are not filled in."""
    name = v["name"]
    out = []
    dress = v.get("dress") or {}
    ans = _one(dress, "answer")
    detail = _one(dress, "detail")
    if v.get("status") == "closed":
        out.append((f"Is {name} open?", (v.get("status_note") or "It is marked closed.").strip()))
    if not ans and not detail:
        dress_a = "We have not found a published dress code."
    elif ans.lower() == "none published":
        dress_a = "No dress code is posted. " + (detail or "Door staff still decide.")
    else:
        dress_a = ans if not detail or detail in ans else ans.rstrip(".") + ". " + detail
    out.append((f"What is the dress code at {name}?", dress_a))
    age = _one(v.get("age"), "value")
    out.append((f"How old do you have to be for {name}?",
                age or "We have not found a published age policy."))
    cover = _one(v.get("cover"), "value")
    out.append((f"Is there a cover at {name}?", cover or "No cover is listed in the sources we checked."))
    hours = _one(v.get("hours"), "value")
    out.append((f"What time does {name} close?",
                hours or "Fixed hours are not listed. Check the venue before you go."))
    gi = _one(v.get("getting_in"), "value")
    book = (v.get("getting_in") or {}).get("booking_url")
    if gi or book:
        extra = " Booking link is the venue's own page." if book else ""
        out.append((f"How do you get into {name}?", (gi or "See the venue's booking page.") + extra))
    return out[:6]


def faq_html(pairs):
    if not pairs:
        return ""
    rows = []
    for q, a in pairs:
        rows.append(f"<details class=\"qa\" open><summary>{e(q)}</summary><p>{e(a)}</p></details>")
    return '<section class="faq" id="questions"><h2>Questions</h2>' + "".join(rows) + "</section>"


def faq_schema(pairs):
    if not pairs:
        return None
    return {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q,
             "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in pairs
        ],
    }


def opening_hours(v):
    hours = v.get("hours") or {}
    week = hours.get("week") or {}
    if hours.get("kind") != "fixed" or not week:
        return None
    names = {"mon": "Monday", "tue": "Tuesday", "wed": "Wednesday", "thu": "Thursday",
             "fri": "Friday", "sat": "Saturday", "sun": "Sunday"}
    out = []
    for key, label in names.items():
        span = week.get(key)
        if not span or "late" in span:
            continue
        try:
            a, b = span.split("-")
            oh, om = (int(x) for x in a.split(":"))
            ch, cm = (int(x) for x in b.split(":"))
        except ValueError:
            continue
        out.append({
            "@type": "OpeningHoursSpecification",
            "dayOfWeek": label,
            "opens": f"{oh % 24:02d}:{om:02d}",
            "closes": f"{ch % 24:02d}:{cm:02d}",
        })
    return out or None


def breadcrumb_schema(crumbs):
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": name, "item": SITE + path}
            for i, (name, path) in enumerate(crumbs)
        ],
    }


def crumbs_html(crumbs):
    if len(crumbs) < 2:
        return ""
    bits = []
    for i, (name, path) in enumerate(crumbs):
        if i:
            bits.append('<span class="sep" aria-hidden="true">/</span>')
        if i == len(crumbs) - 1:
            bits.append(f'<span aria-current="page">{e(name)}</span>')
        else:
            bits.append(f'<a href="{e(path)}">{e(name)}</a>')
    return '<nav class="crumbs" aria-label="Breadcrumb">' + "".join(bits) + "</nav>"


def item_list(name, pairs):
    """None when there is nothing to list. An empty ItemList is invalid."""
    rows = [(n, path) for n, path in (pairs or []) if n and path]
    if not rows:
        return None
    return {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": name,
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "url": SITE + path}
            for i, (n, path) in enumerate(rows)
        ],
    }


_POSTAL = re.compile(
    r"^(?P<street>.*),\s*(?P<city>[^,]+),\s*(?P<region>[A-Z]{2})\s+(?P<zip>\d{5})(?:-\d{4})?\s*$"
)


def postal_address(raw):
    """PostalAddress from a checked address string. A trailing parenthetical
    (an alternate door, not the ZIP) is left off the structured fields.
    Unparsed text stays streetAddress. Nothing is guessed into a new street."""
    text = (raw or "").strip()
    if not text:
        return None
    core = re.sub(r"\s*\([^)]*\)\s*$", "", text).strip()
    match = _POSTAL.match(core)
    if match:
        return {
            "@type": "PostalAddress",
            "streetAddress": match.group("street").strip(),
            "addressLocality": match.group("city").strip(),
            "addressRegion": match.group("region"),
            "postalCode": match.group("zip"),
            "addressCountry": "US",
        }
    node = {"@type": "PostalAddress", "streetAddress": text, "addressCountry": "US"}
    if re.search(r"\bNY\b", text):
        node["addressRegion"] = "NY"
    return node


def profile_urls(v):
    """sameAs accepts URLs only. A stored @handle is not a URL, so it stays out."""
    out = []
    for raw in (v.get("website"), v.get("instagram")):
        url = (raw or "").strip()
        if url.startswith("https://") or url.startswith("http://"):
            out.append(url)
    return out


# Used only when the source event has no image of its own. It is this site's
# share card, not a photo of the event.
FALLBACK_IMAGE = SITE + "/img/og/site.jpg"


def _https(url):
    url = (url or "").strip()
    return url if url.startswith("https://") else ""


def _event_image(ev):
    """The source image when we have one, otherwise the site card."""
    local = ev.get("image_local") or ""
    if local.startswith("/"):
        return SITE + local
    if local.startswith("https://"):
        return local
    remote = _https(ev.get("image_url"))
    host = (urllib.parse.urlsplit(remote).hostname or "").lower() if remote else ""
    if ev.get("source") == "ticketmaster" and evs.tm_image_ok(remote):
        return remote
    if remote and (host == "nycgovparks.org" or host.endswith(".nycgovparks.org")):
        return remote
    return FALLBACK_IMAGE


def _event_description(ev):
    """A description the source wrote. The permit blurb and the Ticketmaster
    street address are not descriptions, so they stay out."""
    text = (ev.get("description") or "").strip()
    if not text and ev.get("source") == "nyc_parks":
        text = (ev.get("blurb") or "").strip()
    return text


def event_schema(ev):
    """Event JSON-LD only when we have a real start time from the source.

    endDate, description, price, currency, and availability are omitted when
    the source did not provide them. image falls back to the site card.
    """
    if not ev.get("start") or ev.get("listing") or ev.get("source") == "viator":
        return None
    place = ev.get("venue_name") or "New York"
    loc = {
        "@type": "Place",
        "name": place,
        "address": {
            "@type": "PostalAddress",
            "addressLocality": ev.get("borough") or "New York",
            "addressRegion": "NY",
            "addressCountry": "US",
        },
    }
    if ev.get("lat") is not None and ev.get("lng") is not None:
        loc["geo"] = {"@type": "GeoCoordinates", "latitude": ev["lat"], "longitude": ev["lng"]}
    data = {
        "@context": "https://schema.org",
        "@type": "Event",
        "name": ev.get("title"),
        "startDate": ev.get("start"),
        "eventStatus": "https://schema.org/EventScheduled",
        "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
        "location": loc,
        "image": _event_image(ev),
    }
    if ev.get("end"):
        data["endDate"] = ev["end"]
    desc = _event_description(ev)
    if desc:
        data["description"] = desc
    url = _https(ev.get("url"))
    if url:
        data["url"] = url
    org = {"nyc_parks": "NYC Parks", "nyc_permits": "NYC permitted event",
           "ticketmaster": "Ticketmaster"}.get(ev.get("source"))
    if org:
        organizer = {"@type": "Organization", "name": org}
        if url:
            organizer["url"] = url
        data["organizer"] = organizer
    if url:
        offer = {"@type": "Offer", "url": url}
        if ev.get("price_min") is not None:
            offer["price"] = ev["price_min"]
        currency = (ev.get("price_currency") or "").strip()
        if currency:
            offer["priceCurrency"] = currency
        availability = (ev.get("offer_availability") or "").strip()
        if availability.startswith("https://schema.org/"):
            offer["availability"] = availability
        data["offers"] = offer
    return data


def _when(ev):
    start = evs.parse_when(ev.get("start"))
    if not start:
        return ""
    hour = start.hour % 12 or 12
    minute = f":{start.minute:02d}" if start.minute else ""
    ap = "am" if start.hour < 12 else "pm"
    return start.strftime("%a %b ") + str(start.day) + f" · {hour}{minute}{ap}"


_WEEKDAY = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
_MONTH = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
# Hour bands on the 5pm–5am line. Hours before 5am are shifted +24.
SIGNAL_BANDS = (
    ("early", "Early", "5–7pm", "5", 17, 19),
    ("prime", "Prime", "7–11pm", "7", 19, 23),
    ("late", "Late", "11–2am", "11", 23, 26),
    ("after", "After 2", "2–5am", "2", 26, 29),
)
_BORO_LABEL = {
    "manhattan": "Manhattan",
    "brooklyn": "Brooklyn",
    "queens": "Queens",
    "bronx": "Bronx",
    "staten-island": "Staten Island",
}


def boro_slug(name):
    key = (name or "").strip().lower()
    if key in ("staten island", "staten-island"):
        return "staten-island"
    return key if key in _BORO_LABEL else ""


def night_hour(start):
    hour = start.astimezone(evs.NY).hour
    return hour + 24 if hour < 5 else hour


def band_key(hour):
    for key, _label, _span, _mark, lo, hi in SIGNAL_BANDS:
        if lo <= hour < hi:
            return key
    return ""


def band_state(now):
    """The lit stop. Daytime points at Early as the next station."""
    if now is None:
        return "", ""
    hour = now.astimezone(evs.NY).hour
    if hour < 5:
        hour += 24
    if 5 <= hour < 17:
        return "early", "is-soon"
    key = band_key(hour)
    return (key, "is-now") if key else ("", "")


def is_free_event(ev):
    """Parks programs and permitted street events are public. A $0 price is free too."""
    price = ev.get("price_min")
    if price is not None:
        try:
            return float(price) <= 0
        except (TypeError, ValueError):
            return False
    return (ev.get("source") or "") in ("nyc_parks", "nyc_permits")


def clock_bits(ev):
    start = evs.parse_when(ev.get("start"))
    if not start:
        return None
    start = start.astimezone(evs.NY)
    hour = start.hour
    h12 = hour % 12 or 12
    return {
        "hm": f"{h12}:{start.minute:02d}",
        "ap": "am" if hour < 12 else "pm",
        "day": f"{_WEEKDAY[start.weekday()]} {_MONTH[start.month - 1]} {start.day}",
        "iso": start.isoformat(),
        "late": hour >= 23 or hour < 5,
        "band": band_key(night_hour(start)),
    }


def line_chip(label, slug="", extra=""):
    if not label:
        return ""
    cls = "line-chip" + (f" {extra}" if extra else "")
    data = f' data-line="{e(slug)}"' if slug else ""
    return f'<span class="{cls}"{data}>{e(label)}</span>'


def _chips(ev, slug):
    hood = (ev.get("neighborhood") or "").strip()
    label = hood or _BORO_LABEL.get(slug, "")
    parts = []
    if label:
        parts.append(line_chip(label, slug))
    if is_free_event(ev):
        parts.append(line_chip("Free", "", "is-free"))
    if not parts:
        return ""
    return '<span class="line-chips">' + "".join(parts) + "</span>"


def when_block(clock):
    if not clock:
        return ""
    return (
        f'<span class="sig-when">'
        f'<time datetime="{e(clock["iso"])}">{e(clock["hm"])}</time>'
        f'<span class="sig-ap">{e(clock["ap"])}</span>'
        f'<span class="sig-day">{e(clock["day"])}</span>'
        f"</span>"
    )


def event_card(ev):
    cat = ev.get("category") or "parks"
    label = CAT_LABEL.get(cat, "Event")
    where = " · ".join(x for x in (ev.get("venue_name"), ev.get("borough")) if x)
    title = ev.get("title") or "Event"
    alt = e(title + (" at " + ev["venue_name"] if ev.get("venue_name") else ""))
    src = ev.get("image_local") or ""
    if not src and ev.get("source") == "ticketmaster" and evs.tm_image_ok(ev.get("image_url") or ""):
        src = ev["image_url"]
    poster_meta = ev.get("venue_name") or ev.get("borough") or ""
    fallback = None if src else event_photo(ev)
    if src:
        w, h = ev.get("image_w") or 640, ev.get("image_h") or 360
        media = (f'<img src="{e(src)}" alt="{alt}" width="{int(w)}" height="{int(h)}" '
                 f'loading="lazy" decoding="async">')
        media_cls = f"pcard-media cat-{e(cat)}"
    elif fallback:
        media = card_img(fallback)
        media_cls = f"pcard-media cat-{e(cat)} has-place-photo"
    else:
        POSTER_FALLBACKS.append("event: " + title)
        media = night_poster(title, label, poster_meta)
        media_cls = f"pcard-media cat-{e(cat)} is-poster"
    price = ""
    if ev.get("price_min") is not None:
        width = max(4, min(100, float(ev["price_min"]) / 150 * 100))
        price = (f'<span class="pbar" role="img" aria-label="from ${ev["price_min"]:.0f} on a $0 to $150 scale">'
                 f'<i style="left:0;width:{width:.1f}%"></i></span>'
                 f'<span class="price">from ${ev["price_min"]:.0f}</span>')
    elif ev.get("source") == "nyc_parks":
        price = '<span class="price">NYC Parks listing</span>'
    source = ""
    if ev.get("source") == "ticketmaster":
        source = '<span class="price">Tickets via Ticketmaster</span>'
    href = ev.get("url") or "/tonight/"
    external = href.startswith("http")
    rel = ' rel="noopener" target="_blank"' if external else ""
    clock = clock_bits(ev)
    slug = boro_slug(ev.get("borough"))
    chips = _chips(ev, slug)
    if chips:
        where = ev.get("venue_name") or ""
    free = "1" if is_free_event(ev) else "0"
    late = "1" if clock and clock["late"] else "0"
    band = f' data-band="{e(clock["band"])}"' if clock else ""
    data = f' data-boro="{e(slug)}" data-free="{free}" data-late="{late}"{band}'
    return (
        f'<a class="pcard rise" data-cat="{e(cat)}"{data} href="{e(href)}"{rel}>'
        f'<span class="{media_cls}">{media}</span>'
        f'<span class="pcard-body">{when_block(clock)}'
        f'<span class="kicker">{e(label)}</span>'
        f'<span class="t">{e(ev.get("title") or "Event")}</span>'
        f'<span class="m">{e(where)}</span>{chips}{price}{source}</span></a>'
    )


def _section_open(attrs):
    extra = f" {attrs}" if attrs else ""
    return f'<section class="whats-on"{extra}>'


def events_html(rows, heading, note, empty, attrs=""):
    if not rows:
        return (_section_open(attrs) + f"<h2>{e(heading)}</h2><p>{e(empty)}</p>"
                f"<p class=\"small\">{e(note)}</p></section>")
    cards = "".join(event_card(ev) for ev in rows)
    return (_section_open(attrs) + f"<h2>{e(heading)}</h2>"
            f"<p class=\"small\">{e(note)}</p><div class=\"pcards\">{cards}</div></section>")


def _filter_bar():
    buttons = (
        ("all", "All", True),
        ("manhattan", "Manhattan", False),
        ("brooklyn", "Brooklyn", False),
        ("queens", "Queens", False),
        ("bronx", "Bronx", False),
        ("staten-island", "Staten Island", False),
        ("free", "Free", False),
        ("late", "Late night", False),
    )
    parts = ['<div class="signal-filters" role="toolbar" aria-label="Filter tonight">']
    for key, label, on in buttons:
        cls = "sig-f is-on" if on else "sig-f"
        pressed = "true" if on else "false"
        parts.append(
            f'<button type="button" class="{cls}" data-sig="{key}" aria-pressed="{pressed}">{e(label)}</button>'
        )
    parts.append("</div>")
    return "".join(parts)


def _stop(key, label, span, mark, state):
    cls = "signal-stop" + (f" {state}" if state else "")
    return (
        f'<li class="{cls}" data-band="{e(key)}">'
        f'<div class="stop-head"><b aria-hidden="true">{e(mark)}</b>'
        f"<div><span class=\"stop-k\">{e(label)}</span>"
        + (f"<time>{e(span)}</time>" if span else "")
        + "</div></div>"
    )


def signal_board(rows, heading, note, empty, attrs="", now=None):
    """Tonight, as stations on the 5pm–5am line. The week grid stays events_html."""
    if not rows:
        return events_html(rows, heading, note, empty, attrs)
    groups = {key: [] for key, *_rest in SIGNAL_BANDS}
    rest = []
    for ev in rows:
        clock = clock_bits(ev)
        key = clock["band"] if clock else ""
        if key in groups:
            groups[key].append(ev)
        else:
            rest.append(ev)
    state_key, state_name = band_state(now)
    n = len(rows)
    count = "1 on the line" if n == 1 else f"{n} on the line"
    open_tag = _section_open(attrs).replace('class="whats-on"', 'class="whats-on signal-board"', 1)
    parts = [open_tag, f"<h2>{e(heading)}</h2>", f'<p class="small">{e(note)}</p>',
             _filter_bar(),
             f'<p class="signal-meta"><span data-signal-count>{e(count)}</span></p>',
             '<ol class="signal-line" aria-label="Tonight by hour">']
    for key, label, span, mark, _lo, _hi in SIGNAL_BANDS:
        band_rows = groups[key]
        if not band_rows:
            continue
        state = state_name if key == state_key else ""
        parts.append(_stop(key, label, span, mark, state))
        parts.append('<div class="pcards">' + "".join(event_card(ev) for ev in band_rows) + "</div></li>")
    if rest:
        parts.append(_stop("other", "Also listed", "", "•", ""))
        parts.append('<div class="pcards">' + "".join(event_card(ev) for ev in rest) + "</div></li>")
    parts.append("</ol></section>")
    return "".join(parts)


def venue_poster(v, when):
    """A checked venue in the same poster frame as an event card."""
    slug = v.get("slug") or ""
    href = "/venues/" + slug + ".html" if slug else "/venues/"
    area = v.get("neighborhood") or v.get("hood") or ""
    where = " · ".join(x for x in (area, when) if x)
    name = v.get("name") or "Venue"
    if has_photo(slug):
        media = f'<span class="pcard-media cat-nightlife">{card_img(slug)}</span>'
    else:
        POSTER_FALLBACKS.append("venue: " + name)
        media = f'<span class="pcard-media cat-nightlife is-poster">{night_poster(name, "Nightlife", area)}</span>'
    boro = boro_slug(v.get("borough"))
    chip = line_chip(_BORO_LABEL.get(boro, ""), boro)
    chips = f'<span class="line-chips">{chip}</span>' if chip else ""
    return (
        f'<a class="pcard rise" data-cat="nightlife" data-boro="{e(boro)}" href="{e(href)}">'
        f'{media}'
        f'<span class="pcard-body"><span class="kicker">Open past midnight</span>'
        f'<span class="t">{e(name)}</span>'
        f'<span class="m">{e(where)}</span>{chips}</span></a>'
    )


def empty_night(next_rows, posters, note, attrs):
    """No bare zero. The night section shows what is next and who is open late."""
    parts = [_section_open(attrs), "<h2>Tonight</h2>",
             '<div class="signal-clear" aria-hidden="true"><i></i><i></i><i></i><i></i></div>',
             "<p>Nothing in the 5pm–5am window is still ahead in the latest feed.</p>",
             f'<p class="small">{e(note)}</p>']
    if next_rows:
        parts.append('<h2 class="as-h3">Next up</h2>')
        parts.append('<div class="pcards">' + "".join(event_card(ev) for ev in next_rows) + "</div>")
    if posters:
        parts.append('<h2 class="as-h3">Open past midnight</h2>')
        parts.append(f'<div class="pcards">{posters}</div>')
    parts.append("</section>")
    return "".join(parts)


def night_attrs(page):
    return (f'data-night-events data-night-page="{page}" '
            'data-events="/data/events.json" data-venues="/data/venues.json"')


def hero_line(now, tonight_n, week_n, late_n):
    facts = evs.night_facts(now)
    bits = [f"{facts['short']} {facts['iso']}"]
    bits.append(f"{tonight_n} tonight" if tonight_n else "Nothing listed tonight")
    if week_n:
        bits.append(f"{week_n} this week")
    if late_n:
        bits.append(f"{late_n} open past midnight")
    return " · ".join(bits)


def home_short(now, venues_n, tonight_n, late_n):
    facts = evs.night_facts(now)
    base = (f"Tonight in New York, this site lists {venues_n} checked bars and clubs "
            "and the public events we could pull for this week. ")
    if tonight_n and late_n:
        mid = (f"{tonight_n} of those events fall in tonight's 5pm to 5am window, "
               f"and {late_n} venues list hours past midnight on {facts['long']}. ")
    elif tonight_n:
        mid = f"{tonight_n} of those events fall in tonight's 5pm to 5am window. "
    else:
        mid = ("None of those events start in tonight's 5pm to 5am window. "
               "The next listings are below, with the venues that stay open past midnight"
               + (f" on {facts['long']}" if late_n else "") + ". ")
    return base + mid + "Dress code, age, and cover stay on each venue page with the date we checked them."


def weekend_events(rows, now):
    """Fri 5am through Mon 5am, minus anything that has already ended.

    Viator product rows stay off this list. The page has its own labeled
    Viator cards, and a product is not a show time.
    """
    begin, end = evs.weekend_window(now)
    kept = []
    for ev in rows or []:
        if ev.get("listing") or ev.get("source") == "viator" or not ev.get("start"):
            continue
        start = evs.parse_when(ev.get("start"))
        if not start or evs.has_ended(ev, now, start):
            continue
        start = start.astimezone(evs.NY)
        if begin <= start < end:
            kept.append(ev)
    kept.sort(key=lambda r: (r.get("start") or "", r.get("id") or ""))
    return kept


def _evening_day(start):
    start = start.astimezone(evs.NY)
    if start.hour < 5:
        start -= dt.timedelta(days=1)
    return start.date()


def weekend_html(rows, now, note, attrs=""):
    """Day groups for the baked weekend page. JS replaces this for the visitor's clock."""
    if not rows:
        return (_section_open(attrs) + "<h2>This weekend</h2>"
                "<p>No listing in the Friday-through-Sunday window is still ahead in the latest feed.</p>"
                f'<p class="small">{e(note)}</p></section>')
    groups, order = {}, []
    for ev in rows:
        day = _evening_day(evs.parse_when(ev.get("start")))
        if day not in groups:
            groups[day] = []
            order.append(day)
        groups[day].append(ev)
    parts = [_section_open(attrs), "<h2>This weekend</h2>", f'<p class="small">{e(note)}</p>']
    for day in order:
        label = f"{evs.WD_LONG[day.weekday()]} {evs.MONTHS[day.month - 1]} {day.day}"
        cards = "".join(event_card(ev) for ev in groups[day])
        parts.append(f'<h2 class="as-h3">{e(label)}</h2><div class="pcards">{cards}</div>')
    parts.append("</section>")
    return "".join(parts)


def weekend_line(now, n):
    facts = evs.weekend_facts(now)
    count = "Nothing listed" if not n else (f"{n} event" if n == 1 else f"{n} events")
    return f"Fri–Sun {facts['span']} · {count}"


def weekend_short(now, n):
    """Keep the wording in step with weekendShort() in tonight.js."""
    facts = evs.weekend_facts(now)
    when = (f"{facts['fri_long']} {facts['fri_mon']} {facts['fri_day']} through "
            f"{facts['sun_long']} {facts['sun_mon']} {facts['sun_day']}")
    if n == 1:
        mid = "The feeds list 1 event in that window that has not already ended. "
    elif n:
        mid = f"The feeds list {n} events in that window that have not already ended. "
    else:
        mid = ("No listing in the feeds starts in that window and is still ahead. "
               "Venues that list hours past midnight are below. ")
    return (f"This weekend in New York is {when}, from Friday at 5am through Monday at 5am. "
            + mid
            + "Listings come from NYC Open Data and Ticketmaster when a key is set. "
            "A missing show means the feed did not include it. Bar service still stops at 4am under state law.")


def tonight_short(now, tonight_n, more_n):
    facts = evs.night_facts(now)
    phrase = f"{facts['long']} {facts['mon']} {facts['day']}"
    if tonight_n and more_n:
        lead = (f"On {phrase}, the feeds we checked list {tonight_n} events between 5pm and 5am New York time, "
                f"and {more_n} more through the coming week. ")
    elif tonight_n:
        lead = f"On {phrase}, the feeds we checked list {tonight_n} events between 5pm and 5am New York time. "
    else:
        lead = (f"On {phrase}, no listing in the feeds starts between 5pm and 5am New York time and is still ahead. "
                "The next events are below, with the venues that list hours past midnight. ")
    return (lead + "Below that, the open-now list uses each venue's checked weekly hours. "
            "Bar service in the city still stops at 4am under state law. "
            "A missing listing means the feed did not include it, not that the night is empty.")


def route_html(heading=True):
    """Clock of the night, 5pm to the 4am close. Not a listing of shows."""
    line = """<ol class="route" data-live aria-label="Tonight from 5pm to 4am">
<li data-hour="17"><b>5</b><span>Early</span><time>5pm</time></li>
<li data-hour="20"><b>M</b><span>Music</span><time>8pm</time></li>
<li data-hour="22"><b>C</b><span>Comedy</span><time>10pm</time></li>
<li data-hour="24"><b>S</b><span>Bars</span><time>12am</time></li>
<li data-hour="26"><b>L</b><span>Late</span><time>2am</time></li>
<li data-hour="28"><b>4</b><span>Close</span><time>4am</time></li>
</ol>"""
    if not heading:
        return line
    return """<section class="route-block" id="line"><h2>The night, as a line</h2>
<p class="small">A route line, not a listing. Stops run from 5pm to the 4am close. The lit stop is the current part of the evening in New York.</p>
""" + line + "</section>"


def answer_box(text, summary="", checked=None):
    bits = []
    if summary:
        bits.append(f'data-night-summary="{e(summary)}"')
    if checked is not None:
        bits.append(f'data-checked="{int(checked)}"')
    attr = (" " + " ".join(bits)) if bits else ""
    return f'<aside class="short-answer"{attr}><p class="label">Short answer</p><p>{e(text)}</p></aside>'


def split_events(rows, now):
    """Tonight is the 5pm–5am window, minus anything that has already ended.

    The rest of the week follows. A long-running listing that started before
    tonight sorts after the events that have not started yet, so it does not
    lead "Next up".
    """
    tonight, upcoming, earlier = [], [], []
    begin, end = evs.night_window(now)
    for ev in rows or []:
        start = evs.parse_when(ev.get("start"))
        if not start or evs.has_ended(ev, now, start):
            continue
        if begin <= start < end:
            tonight.append(ev)
        elif start >= end:
            upcoming.append(ev)
        else:
            earlier.append(ev)
    tonight.sort(key=lambda r: r.get("start") or "")
    upcoming.sort(key=lambda r: r.get("start") or "")
    earlier.sort(key=lambda r: r.get("start") or "")
    return tonight, upcoming + earlier


def place_chips(venues, limit=6):
    """Neighborhoods first, then boroughs. Empty and duplicate labels are dropped."""
    hoods, boros, seen = [], [], set()
    for v in venues:
        hood = (v.get("neighborhood") or "").strip()
        boro = (v.get("borough") or "").strip()
        if hood and hood not in seen:
            seen.add(hood)
            hoods.append(hood)
        if boro and boro not in seen:
            seen.add(boro)
            boros.append(boro)
    return (hoods + boros)[:limit]


def guide_hero(title, eyebrow, updated, chips, media=""):
    """Dark route hero for a guide or plan. `media` is optional already-built picture HTML."""
    chip_html = "".join(f"<li>{e(c)}</li>" for c in chips if c)
    klass = "guide-hero has-photo" if media else "guide-hero"
    media_html = f'<div class="guide-hero-media">{media}</div>' if media else ""
    return (
        f'<header class="{klass}">'
        f'<div class="route-glow" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i><i></i></div>'
        f"{media_html}"
        f'<div class="guide-hero-copy">'
        f'<p class="fresh">Updated <time datetime="{e(updated)}">{e(updated)}</time></p>'
        f'<p class="eyebrow">{e(eyebrow)}</p>'
        f"<h1>{e(title)}</h1>"
        f'<ul class="hood-chips">{chip_html}</ul>'
        f"</div></header>"
    )


def jump_nav(items):
    """In-page links. Sticky on desktop, a sideways chip row on a phone."""
    links = "".join(f'<a href="#{e(i)}">{e(n)}</a>' for i, n in items)
    return f'<nav class="jump-nav" aria-label="On this page">{links}</nav>'


def _poster_fact(facts):
    area, cat = "", ""
    for label, value in facts:
        lab = (label or "").strip().lower()
        val = (value or "").strip()
        if not val:
            continue
        if lab in ("place", "neighborhood", "area") and not area:
            area = val.split("·")[0].strip()
        if lab == "vibe" and not cat:
            cat = val
    return cat or "Nightlife", area


def static_poster(name, href, facts, blurb, initial, external=False, photo=None):
    """A poster for a place that is not one of our venue pages. Facts are copied, not invented.

    A missing href keeps the same card without a link, for a sailing described on this page.
    `initial` is unused: the plate shows the name, area, and category instead of a letter.
    `photo` is the key of a licensed photo in data/place_photos.json; with one, the
    thumb is that photo and the poster is not drawn.
    """
    del initial
    cells = "".join(f"<div><dt>{e(label)}</dt><dd>{e(value)}</dd></div>" for label, value in facts if value)
    text = f'<span class="a">{e(blurb)}</span>' if blurb else ""
    cat, area = _poster_fact(facts)
    if has_photo(photo):
        thumb = thumb_img(photo)
    else:
        POSTER_FALLBACKS.append("place: " + name)
        thumb = (f'<span class="vthumb pattern is-poster" style="--line:{signal_line(cat)}" aria-hidden="true">'
                 f'{night_poster(name, cat, area)}</span>')
    inner = (
        f'{thumb}'
        f'<span class="vtext"><span class="t">{e(name)}</span>'
        f'<dl class="poster-facts">{cells}</dl>{text}</span>'
    )
    if not href:
        return f'<article class="vcard poster-card">{inner}</article>'
    rel = ' rel="nofollow noopener"' if external else ""
    return f'<a class="vcard poster-card" href="{e(href)}"{rel}>{inner}</a>'


def poster_shot(slug, alt, sizes="(min-width: 900px) 340px, 78vw"):
    """A licensed photo cropped by CSS to 4:5. Empty only when the slug has no file."""
    if not has_photo(slug):
        POSTER_FALLBACKS.append("shot: " + str(slug))
        return ""
    w, h = PHOTOS.get(slug) or [1280, 853]
    return (
        f'<img src="{BASE}/img/{slug}-640.webp" '
        f'srcset="{BASE}/img/{slug}-640.webp 640w, {BASE}/img/{slug}-960.webp 960w" '
        f'sizes="{sizes}" alt="{e(alt)}" width="{int(w)}" height="{int(h)}" '
        f'loading="lazy" decoding="async">'
    )


def route_stops(stops, label, section_id="route", heading="The night, stop by stop", note=None, line_class="route"):
    """MTA-style route. Each stop is (letter, name, when, href) and href is a page on this site.

    The defaults match the single route on the bachelorette and bachelor pages.
    A page with several plans passes its own section_id and heading.
    `note` replaces the default caption. `line_class` adds a modifier, such as a door route.
    """
    blurb = note or "A route line, not a walking map. Each stop is a venue page on this site."
    items = []
    for letter, name, when, href in stops:
        items.append(
            f'<li><a href="{e(href)}"><b>{e(letter)}</b>'
            f'<span>{e(name)}</span><time>{e(when)}</time></a></li>'
        )
    return (
        f'<section class="route-block" id="{e(section_id)}"><h2>{e(heading)}</h2>'
        f'<p class="small">{e(blurb)}</p>'
        f'<ol class="{e(line_class)}" aria-label="{e(label)}">{"".join(items)}</ol></section>'
    )


def plan_poster(href, title, sub, cta, photo, alt):
    """Internal poster: 4:5 photo, scrim, glass panel, one link."""
    shot = poster_shot(photo, alt)
    if not shot:
        raise SystemExit(f"plan poster missing photo {photo}")
    return (
        f'<a class="aff-poster" href="{e(href)}">'
        f'<span class="shot">{shot}</span>'
        f'<span class="panel"><span class="t">{e(title)}</span>'
        f'<span class="sub">{e(sub)}</span><span class="go">{e(cta)}</span></span></a>'
    )


def signal_rail(tiles, rail):
    """Homepage signal posters. Each tile links to a page already on this site.

    tile keys: href, chip, title, hook, cta, photo, alt, line, slot.
    Optional: lead (bool), pos (object-position). `line` is a Night Signal hex.
    `photo` must be a licensed master already in PHOTOS. The whole tile is the link.
    """
    cards = []
    for i, t in enumerate(tiles, 1):
        shot = poster_shot(t["photo"], t["alt"], "(min-width: 900px) 460px, 78vw")
        if not shot:
            raise SystemExit(f"signal tile missing photo {t['photo']}")
        lead = " is-lead" if t.get("lead") else ""
        pos = t.get("pos") or "50% 38%"
        cards.append(
            f'<a class="sig-tile{lead} {e(t["slot"])}" href="{e(t["href"])}" '
            f'style="--line:{t["line"]};--pos:{pos}">'
            f'<span class="sig-shot">{shot}</span>'
            f'<span class="sig-chip">{e(t["chip"])}</span>'
            f'<span class="sig-idx" aria-hidden="true">{i:02d}</span>'
            f'<span class="sig-copy"><span class="sig-t">{e(t["title"])}</span>'
            f'<span class="sig-hook">{e(t["hook"])}</span>'
            f'<span class="sig-go">{e(t["cta"])}</span></span>'
            f'<span class="route-sweep" aria-hidden="true"><i></i></span></a>'
        )
    return f'<div class="signal-rail is-{e(rail)}">\n' + "\n".join(cards) + "\n</div>"


def signal_section_beyond(u, venues_n):
    """Homepage 'Beyond the bar'. Same destinations as the old link list, as posters.

    Photos and alts are ones already used on /beyond-the-bar/ or the guide pages.
    """
    tiles = [
        {"lead": True, "slot": "t-hub", "href": u("/beyond-the-bar/"), "chip": "Not a bar",
         "title": "Beyond the bar", "hook": "And the gaps we have not checked", "cta": "Open →",
         "photo": "bryant-winter-village", "line": signal_line("nightlife"), "pos": "50% 42%",
         "alt": "The rink at Bank of America Winter Village in Bryant Park, with the New York Public Library behind it."},
        {"slot": "t-comedy", "href": u("/guides/nyc-comedy-clubs.html"), "chip": "Comedy",
         "title": "NYC comedy clubs", "hook": "Rooms we could verify, plus the feed", "cta": "Read →",
         "photo": "comedy-cellar", "line": signal_line("comedy"), "pos": "50% 28%",
         "alt": "The Comedy Cellar building"},
        {"slot": "t-speak", "href": u("/guides/nyc-speakeasies.html"), "chip": "Hidden door",
         "title": "NYC speakeasies", "hook": "Hidden doors, and the walk-in bars", "cta": "Read →",
         "photo": "the-back-room", "line": signal_line("theatre"), "pos": "50% 22%",
         "alt": "The Back Room"},
        {"slot": "t-roofs", "href": u("/guides/nyc-rooftop-bars.html"), "chip": "Rooftop",
         "title": "NYC rooftop bars", "hook": "Hours and dress we have checked", "cta": "Read →",
         "photo": "230-fifth-rooftop", "line": signal_line("rooftop"), "pos": "50% 40%",
         "alt": "230 Fifth Rooftop"},
        {"slot": "t-cruise", "href": u("/plans/nyc-dinner-cruises.html"), "chip": "Harbor",
         "title": "Dinner and sunset cruises", "hook": "Piers and timing we could verify", "cta": "Read →",
         "photo": "pier-16-seaport", "line": signal_line("cruise"), "pos": "50% 45%",
         "alt": "Pier 16 at the South Street Seaport."},
        {"slot": "t-tours", "href": u("/plans/nyc-night-tours.html"), "chip": "After dark",
         "title": "NYC night tours", "hook": "Deck, Harbor Lights, then a search", "cta": "See the route →",
         "photo": "bachelorette-night", "line": signal_line("cruise"), "pos": "50% 42%",
         "alt": "Lower Manhattan skyline at sunset from New York Harbor"},
        {"slot": "t-holiday", "href": u("/guides/nyc-holiday-nights.html"), "chip": "December",
         "title": "Holiday nights 2026", "hook": "Winter villages, bars after dark", "cta": "Read →",
         "photo": "rockefeller-tree", "line": signal_line("festival"), "pos": "50% 30%",
         "alt": "The Rockefeller Center Christmas tree at night on December 2, 2023. Not the observation deck."},
        {"slot": "t-nye", "href": u("/guides/nyc-new-years-eve.html"), "chip": "Dec 31",
         "title": "New Year's Eve 2026", "hook": "Only what the official pages say", "cta": "Read →",
         "photo": "saks-light-show", "line": signal_line("music"), "pos": "50% 40%",
         "alt": "Saks Fifth Avenue holiday light show. The photo is the 2020 show, not this year's."},
        {"slot": "t-weekend", "href": u("/this-weekend/"), "chip": "Fri–Sun",
         "title": "This weekend", "hook": "Friday through Sunday, same feeds", "cta": "See the weekend →",
         "photo": "public-records", "line": signal_line("music"), "pos": "50% 42%",
         "alt": "The Westerlies at Public Records, June 2025"},
        {"slot": "t-dress", "href": u("/guides/nyc-dress-codes.html"), "chip": "Door",
         "title": "Dress codes", "hook": f"What {venues_n} venues say, or nothing", "cta": "Read →",
         "photo": "death-and-co", "line": signal_line("bar"), "pos": "50% 55%",
         "alt": "Death & Co"},
        {"slot": "t-close", "href": u("/guides/nyc-bar-closing-time.html"), "chip": "4am",
         "title": "The 4am rule", "hook": "When service stops, who lists later", "cta": "Read →",
         "photo": "employees-only", "line": signal_line("nightlife"), "pos": "50% 40%",
         "alt": "Employees Only"},
    ]
    lede = ("The front door for a New York night that is not a bar: comedy, live music, cruises, "
            "December lights, and the door facts. Each page only states what we could verify.")
    return (
        '<section class="signal-posters">'
        '<p class="eyebrow"><span class="line-mark" aria-hidden="true">B</span>Not a bar</p>'
        '<h2>Beyond the bar</h2>'
        f'<p class="lede">{e(lede)}</p>'
        f'{signal_rail(tiles, "beyond")}'
        f'<p class="small">Free after dark: <a href="{u("/guides/free-things-to-do-nyc-at-night.html")}">free things to do in NYC at night</a>. After dark for a fee: <a href="{u("/plans/nyc-night-tours.html")}">NYC night tours</a>.</p>'
        '</section>'
    )


def signal_section_group(u):
    """Homepage 'Group nights'. Hub plus the birthday, bachelorette, bachelor, and boat pages."""
    tiles = [
        {"lead": True, "slot": "t-hub", "href": u("/plans/"), "chip": "Plans",
         "title": "Group nights", "hook": "Birthday, bachelorette, and cruises", "cta": "Open →",
         "photo": "house-of-yes", "line": signal_line("nightlife"), "pos": "50% 40%",
         "alt": "A performance at House of Yes in Bushwick"},
        {"slot": "t-birthday", "href": u("/plans/birthday-night.html"), "chip": "Birthday",
         "title": "Birthday night", "hook": "Dinner, comedy, speakeasy, or rooftop", "cta": "See ideas →",
         "photo": "magic-hour-rooftop", "line": signal_line("theatre"), "pos": "50% 30%",
         "alt": "The Moxy Times Square, home of Magic Hour"},
        {"slot": "t-bach", "href": u("/plans/bachelorette-night.html"), "chip": "For 10",
         "title": "Bachelorette Night for 10", "hook": "Cruise, party bus, or yacht", "cta": "See prices →",
         "photo": "bachelorette-night", "line": signal_line("cruise"), "pos": "50% 45%",
         "alt": "Lower Manhattan skyline at sunset from New York Harbor"},
        {"slot": "t-bachelor", "href": u("/plans/bachelor-party.html"), "chip": "Bachelor",
         "title": "Bachelor party ideas", "hook": "A boat, comedy, or a checked club", "cta": "See ideas →",
         "photo": "marquee-new-york", "line": signal_line("bar"), "pos": "50% 42%",
         "alt": "Marquee nightclub in New York"},
        {"slot": "t-boat", "href": u("/plans/nyc-boat-party.html"), "chip": "Boat",
         "title": "NYC boat party", "hook": "DJ cruise, sunset sail, dinner boat", "cta": "Read →",
         "photo": "circle-line-pier-83", "line": signal_line("music"), "pos": "50% 35%",
         "alt": "The Circle Line terminal at Pier 83."},
    ]
    return (
        '<section class="signal-posters">'
        '<p class="eyebrow"><span class="line-mark" aria-hidden="true">G</span>For a group</p>'
        '<h2>Group nights</h2>'
        f'{signal_rail(tiles, "group")}'
        '</section>'
    )


def sponsored_poster(href, title, sub, cta, photo, alt, partner, placement, track):
    """Affiliate poster. The href is an existing offer URL. One card, one CTA."""
    shot = poster_shot(photo, alt)
    if not shot:
        raise SystemExit(f"sponsored poster missing photo {photo}")
    return (
        f'<a class="aff-poster" href="{e(href)}" rel="sponsored nofollow noopener" target="_blank" '
        f'data-partner="{e(partner)}" data-placement="{e(placement)}" data-track="{e(track)}">'
        f'<span class="shot">{shot}</span>'
        f'<span class="panel"><span class="chip">Sponsored</span>'
        f'<span class="t">{e(title)}</span><span class="sub">{e(sub)}</span>'
        f'<span class="go">{e(cta)} →</span></span></a>'
    )


def sixty_block(answer_html, stops, label):
    """Answer-first plan: the short answer, then three stops already on this site.

    Each stop is (role, name, where, href, photo, alt). Photos are licensed files.
    `where` is a neighborhood or a line already printed on the page. No new facts.
    """
    if len(stops) != 3:
        raise SystemExit(f"sixty route wants 3 stops, got {len(stops)}")
    items = []
    for n, (role, name, where, href, photo, alt) in enumerate(stops, 1):
        shot = poster_shot(photo, alt, "(min-width: 900px) 380px, 78vw")
        if not shot:
            raise SystemExit(f"sixty stop missing photo {photo}")
        items.append(
            f'<li><a class="sixty-card" href="{e(href)}">'
            f'<span class="shot">{shot}</span>'
            f'<span class="panel"><b aria-hidden="true">{n}</b>'
            f'<span class="role">{e(role)}</span>'
            f'<span class="t">{e(name)}</span>'
            f'<span class="where">{e(where)}</span></span></a></li>'
        )
    return (
        '<section class="sixty" id="sixty">'
        '<div class="sixty-panel">'
        '<p class="sixty-kicker">Plan it in 60 seconds</p>'
        f'{answer_html}'
        '</div>'
        f'<ol class="sixty-line" aria-label="{e(label)}">{"".join(items)}</ol>'
        '</section>'
    )


def vibe_card(tier, tone, href, title, sub, cta, photo, alt, partner, placement, track, why):
    """One good/better/best card. Same affiliate href and data attributes as the book row."""
    shot = poster_shot(photo, alt)
    if not shot:
        raise SystemExit(f"vibe card missing photo {photo}")
    return (
        f'<a class="aff-poster vibe-card is-{e(tone)}" href="{e(href)}" rel="sponsored nofollow noopener" target="_blank" '
        f'data-partner="{e(partner)}" data-placement="{e(placement)}" data-track="{e(track)}">'
        f'<span class="shot">{shot}</span>'
        f'<span class="panel"><span class="tier">{e(tier)}</span>'
        f'<span class="chip">Sponsored</span>'
        f'<span class="t">{e(title)}</span><span class="sub">{e(sub)}</span>'
        f'<span class="why">{e(why)}</span>'
        f'<span class="go">{e(cta)} →</span></span></a>'
    )


def vibe_row(cards):
    """Three existing listings. The tier is a reading order, not a new ranking of rooms."""
    return (
        '<section class="vibe" id="vibe"><h2>Pick your vibe</h2>'
        '<p class="small">Good, better, and best are three listings already on this page. Not a ranking of rooms.</p>'
        f'<div class="vibe-row">{cards}</div></section>'
    )


def poster_row(cards, heading, note, disclosure_href, heading_id=None):
    hid = f' id="{e(heading_id)}"' if heading_id else ""
    h = f"<h2{hid}>{e(heading)}</h2>" if heading else ""
    return (
        f'{h}<div class="aff-row">{cards}</div>'
        f'<p class="aff-note">{e(note)} <a href="{e(disclosure_href)}">Affiliate disclosure.</a></p>'
    )


def tip_row(items):
    """Glass cards. Each item is (kicker, text) copied from data already on the site."""
    cards = "".join(
        f'<article class="tip"><span class="chip">{e(kicker)}</span><p>{e(text)}</p></article>'
        for kicker, text in items
    )
    return f'<section class="tip-row" id="tips"><h2>Group size, cost, booking</h2><div class="tips">{cards}</div></section>'


def related_links(pairs):
    links = "".join(f'<a href="{e(href)}">{e(name)}</a>' for name, href in pairs)
    return f'<nav class="related" id="related" aria-label="Related pages"><h2>Related</h2>{links}</nav>'
