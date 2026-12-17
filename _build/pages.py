"""Hand-written pages for NY Nightlife v2: home, group playbooks, trust pages."""
import datetime as dt
import html
import json
import pathlib
import re
import urllib.parse

import affiliates

e = html.escape
ROOT = pathlib.Path(__file__).resolve().parent
SITE = "https://nynightlife.com"
FEATURED = ["death-and-co", "attaboy", "nebula", "ophelia-lounge", "the-back-room", "mr-purple"]
HARBOR_ALT = "Lower Manhattan skyline at sunset from New York Harbor"
PIER83_ALT = "The Circle Line terminal at Pier 83."
PIER16_ALT = "Pier 16 at the South Street Seaport."


def _require_words(label, text, low=40, high=60):
    n = len(text.split())
    if not low <= n <= high:
        raise SystemExit(f"{label} short answer is {n} words, want {low}-{high}")
    return text


def _venue_cards(H, vs, slugs):
    by = {v["slug"]: v for v in vs}
    missing = [s for s in slugs if s not in by]
    if missing:
        raise SystemExit("route venue missing: " + ", ".join(missing))
    return "".join(H["poster"](by[s], "") for s in slugs)


def _offer(i, campaign, placement, photos, partner="viator"):
    if partner == "klook":
        o = affiliates.KLOOK_BY_ID[i]
        href, sub = o["url"], affiliates._ksub(o)
    else:
        o = affiliates.BY_ID[i]
        href, sub = affiliates.href(o, campaign), affiliates._sub(o)
    slug, alt = photos[i]
    return o, href, sub, slug, alt


def _offer_posters(ids, campaign, placement, photos, partner="viator"):
    import present
    cards = []
    for i in ids:
        o, href, sub, slug, alt = _offer(i, campaign, placement, photos, partner)
        cards.append(present.sponsored_poster(
            href, o["title"], sub, o["go"], slug, alt, partner, placement, o["title"]))
    return "".join(cards)


def _vibe_posters(specs, campaign, photos):
    """specs: (tier, tone, offer id, placement, why, partner). Href and tracking stay on the offer."""
    import present
    cards = []
    for tier, tone, i, placement, why, partner in specs:
        o, href, sub, slug, alt = _offer(i, campaign, placement, photos, partner)
        cards.append(present.vibe_card(
            tier, tone, href, o["title"], sub, o["go"], slug, alt, partner, placement, o["title"], why))
    return "".join(cards)


def _night_stop(vs, u, slug, role):
    """One stop from a venue already in the dataset. Neighborhood and borough are copied."""
    v = next(item for item in vs if item["slug"] == slug)
    hood, boro = (v.get("neighborhood") or "").strip(), (v.get("borough") or "").strip()
    where = f"{hood} · {boro}" if hood and boro else (hood or boro)
    return (role, v["name"], where, u(f"/venues/{slug}.html"), slug, "")


def playbook(page, write, u, actions, fmt_date, pb, H, vs):
    path = f"/plans/{pb['slug']}.html"
    checked = fmt_date(pb["checked"])
    ph = pb["photo"]
    mx = pb["scale_max"]
    posters = ""
    srcs = []
    for o in pb["options"]:
        left, width = o["low"] / mx * 100, (o["high"] - o["low"]) / mx * 100
        tag = f'<span class="tag">{e(o["tag"])}</span>' if o.get("tag") else ""
        chip = '<span class="chip">1 source each</span>' if o.get("status") == "likely" else ""
        posters += f"""<div class="poster {e(o['style'])}"><div class="row"><span class="name">{e(o['name'])}{tag}</span>
<span class="price">${o['low']}–{o['high']}<span class="pp"> /person</span></span></div>
<div class="pbar" role="img" aria-label="${o['low']} to ${o['high']} per person on a $0 to ${mx} scale"><i style="left:{left:.1f}%;width:{max(width, 1.5):.1f}%"></i></div>
<div class="meta">{e(o['meta'])}</div>{chip}</div>"""
        srcs += [(o["name"], s["name"], s["url"]) for s in o["sources"]]
    c = pb["combo"]
    faqs = [
        (f"How much is {o['name']} per person for {pb['group']}?",
         f"${o['low']}–{o['high']} per person. {o['meta']} Checked {checked}.")
        for o in pb["options"]
    ]
    faqs.append((
        f"What does {c['label'].lower()} cost each for a group of {pb['group']}?",
        f"About ${c['low']}–{c['high']} per person, using the listing prices above. Those prices change by date and season, so confirm the total before you pay.",
    ))
    share_text = f"{pb['title']}: {c['label'].lower()} is about ${c['low']}–{c['high']} each. {SITE}{path}"
    credit = f'<a href="{e(ph["page"])}" rel="noopener">{e(ph["credit"])}</a> · {e(ph["license"])}'
    import present
    if pb["slug"] != "bachelorette-night":
        body = present.guide_hero(pb["title"], f"Group playbook · party of {pb['group']}", pb["checked"], [], "") + f"""
{present.answer_box(f"Real prices from listings we checked, split per person for a group of {pb['group']}. Pick one or stack two.")}
<div class="scale" aria-hidden="true"><span>Per person</span><span>$0 · ${mx // 2} · ${mx}</span></div>
<div class="posters" id="prices">{posters}</div>
<div class="total"><span>{e(c['label'])}<span class="small" style="display:block">your night, each</span></span><b>${c['low']}–{c['high']}</b></div>
<h2 id="worked">How we worked it out</h2>
<p>Cruise prices are per ticket. Bus and yacht prices are the whole booking divided by {pb['group']} people, before tip, tolls and fees unless noted.</p>
{'' if pb.get('group') == 6 else f'<p>With 6 people the bus and yacht cost more per head, and the cruise price does not change.</p>'}
{present.faq_html(faqs)}
<h2 id="sources">Sources</h2>
<p class="small">Checked {checked}.</p>
<ol class="sources">{''.join(f'<li>{e(o)}: <a href="{e(url)}" rel="nofollow noopener">{e(n)}</a></li>' for o, n, url in srcs)}</ol>"""
        title = f"{pb['title']} for {pb['group']}: prices | NY Nightlife"
        write(path, page(title, f"Listing prices split per person for a group of {pb['group']}.",
                         path, body, [
                             {"@context": "https://schema.org", "@type": "Article", "headline": pb["title"],
                              "dateModified": pb["checked"], "author": {"@type": "Person", "name": "Dan Herlehy"}},
                             present.faq_schema(faqs),
                         ], "tall-bar"))
        return
    route_slugs = ("beauty-and-essex", "230-fifth-rooftop", "mr-purple", "marquee-new-york")
    cards = _venue_cards(H, vs, route_slugs)
    photos = {
        "sunset-yacht": (pb["slug"], HARBOR_ALT),
        "sunset-dinner": (pb["slug"], HARBOR_ALT),
        "dinner-cruise": ("pier-16-seaport", PIER16_ALT),
        "sunset-cruise": ("circle-line-pier-83", PIER83_ALT),
        "harbor-lights": ("circle-line-pier-83", PIER83_ALT),
    }
    vibe = _vibe_posters((
        ("Good", "good", "sunset-cruise", "bach",
         "A sunset-cruise search, not a private boat.", "viator"),
        ("Better", "better", "harbor-lights", "klook:bachelorette-night",
         "Circle Line's evening Harbor Lights cruise.", "klook"),
        ("Best", "best", "sunset-yacht", "bach",
         "The small-yacht listing, separate from the checked prices.", "viator"),
    ), "nynightlife-bach", photos)
    book = _offer_posters(
        ("sunset-dinner", "dinner-cruise"),
        "nynightlife-bach", "bach", photos)
    faqs = faqs + [
        ("What changes if the group is 6 instead of 10?",
         "With 6 people the bus and yacht cost more per head, and the cruise price does not change. The cruise is a per-ticket price. The bus and the yacht are the whole booking divided by the group."),
        ("Which checked rooms book a group, and which turn a bachelorette away?",
         "Beauty & Essex takes OpenTable parties up to 14, and 15 or more email the venue. It is closed Mondays. 230 Fifth takes reservations only for parties of 10 or more, and lists a cover of $15 on Friday and $20 on Saturday from 8pm. The Back Room's page says bachelor and bachelorette parties are not allowed. The short route is dinner at Beauty & Essex, 230 Fifth, then Marquee."),
    ]
    if len(faqs) < 5 or len(faqs) > 6:
        raise SystemExit(f"bachelorette FAQ count {len(faqs)}")
    short = _require_words(
        "bachelorette",
        "For a group of 10, a public sunset or harbor cruise is $48–$55 a person, a 10–14 seat party bus is $80–$120, "
        "and a small yacht is $120–$170. Cruise plus party bus is about $130–$175 each. Listings were checked "
        f"{checked}. With 6 people the bus and yacht cost more per head, and the cruise price does not change.")
    media = H["picture"](pb["slug"], HARBOR_ALT, "100vw", eager=True)
    quick = (
        _night_stop(vs, u, "beauty-and-essex", "Dinner"),
        _night_stop(vs, u, "230-fifth-rooftop", "Main event"),
        _night_stop(vs, u, "marquee-new-york", "Late"),
    )
    stops = (
        ("D", "Dinner", "Essex", u("/venues/beauty-and-essex.html")),
        ("R", "Rooftop", "230 Fifth", u("/venues/230-fifth-rooftop.html")),
        ("B", "Bar", "Mr. Purple", u("/venues/mr-purple.html")),
        ("L", "Late", "Marquee", u("/venues/marquee-new-york.html")),
    )
    tips = present.tip_row((
        ("Group of 10",
         "The prices below are split for 10. Beauty & Essex takes parties up to 14 on OpenTable; 15 or more email the venue. 230 Fifth takes reservations only for parties of 10 or more."),
        ("Cost",
         f"Cruise ${pb['options'][0]['low']}–{pb['options'][0]['high']} a ticket. Bus ${pb['options'][1]['low']}–{pb['options'][1]['high']} a person for 10. Yacht ${pb['options'][2]['low']}–{pb['options'][2]['high']}. {c['label']} is about ${c['low']}–{c['high']} each. Beauty & Essex lists an optional $86 a person set menu (one source), and the whole table has to join."),
        ("Booking",
         "Beauty & Essex is closed Mondays and asks for 24 hours' notice to cancel. Mr. Purple is walk-in, and the door host decides. Marquee lists Wednesday, Friday, and Saturday, 11pm to 4am. The Back Room does not allow bachelor or bachelorette parties."),
    ))
    related = present.related_links((
        ("Dinner cruises", u("/plans/nyc-dinner-cruises.html")),
        ("Boat party", u("/plans/nyc-boat-party.html")),
        ("Birthday night", u("/plans/birthday-night.html")),
        ("Bachelor party", u("/plans/bachelor-party.html")),
        ("Comedy clubs", u("/guides/nyc-comedy-clubs.html")),
        ("Dress codes", u("/guides/nyc-dress-codes.html")),
        ("The Back Room", u("/venues/the-back-room.html")),
    ))
    body = present.guide_hero(
        "NYC bachelorette party ideas", f"Group of {pb['group']} · listing prices", pb["checked"],
        ["Pier 83", "Pier 36", "Lower East Side", "Chelsea"], media) + f"""
<p class="credit">Photo: {credit}</p>
{present.sixty_block(present.answer_box(short), quick, "Bachelorette night in three stops")}
{present.route_stops(stops, "Bachelorette night from dinner to late")}
{present.jump_nav([("sixty", "60 seconds"), ("route", "Route"), ("stops", "Stops"), ("prices", "Prices"), ("vibe", "Vibe"), ("tips", "Tips"), ("book", "Book"), ("questions", "Questions"), ("related", "Related"), ("sources", "Sources")])}
<h2 id="stops">Stops on the route</h2>
<p class="lede">Dinner, a rooftop that books parties of 10 or more, a bar, then a club. The cards repeat the door facts already on each venue page. They are not next door to each other, and the harbor cruise is a ticket, not one of these rooms.</p>
<div class="vlist two posters">{cards}</div>
<h2 id="prices">Prices for {pb['group']}</h2>
<div class="scale" aria-hidden="true"><span>Per person</span><span>$0 · ${mx // 2} · ${mx}</span></div>
<div class="posters">{posters}</div>
<div class="total"><span>{e(c['label'])}<span class="small" style="display:block">your night, each</span></span><b>${c['low']}–{c['high']}</b></div>
<p class="small"><a href="sms:?&amp;body={urllib.parse.quote(share_text)}">Text the split to the group</a></p>
<h2 id="worked">How we worked it out</h2>
<p>Cruise prices are per ticket. Bus and yacht prices are the whole booking divided by {pb['group']} people, before tip, tolls and fees unless noted. Listing prices change by date and season, so confirm the total before you pay.</p>
<p>These prices are for a group of {pb['group']}. With 6 people the bus and yacht cost more per head, and the cruise price does not change.</p>
{present.vibe_row(vibe)}
{tips}
{present.poster_row(book, "Book a cruise", "More Viator listings, separate from the checked prices and the three cards above. " + affiliates.NOTE, u("/affiliate-disclosure.html"), "book")}
{present.faq_html(faqs)}
{related}
<h2 id="sources">Sources</h2>
<p class="small">Checked {checked}. Venue door facts stay on the venue pages, which name their own sources.</p>
<ol class="sources">{''.join(f'<li>{e(o)}: <a href="{e(url)}" rel="nofollow noopener">{e(n)}</a></li>' for o, n, url in srcs)}</ol>"""
    btns = (f'<a class="btn primary" href="#book">See cruise listings</a>'
            f'<a class="btn quiet" href="{e(pb["primary"]["url"])}" rel="nofollow noopener">{e(pb["primary"]["label"])}</a>')
    disclose = f'Links go to the listings we checked. Any affiliate link is labeled. Prices checked {checked}.'
    schema = [
        {"@context": "https://schema.org", "@type": "Article", "headline": "NYC bachelorette party ideas",
         "dateModified": pb["checked"], "author": {"@type": "Person", "name": "Dan Herlehy"}, "image": ph["url"]},
        present.faq_schema(faqs),
    ]
    title = "NYC Bachelorette Party Ideas 2026 | NY Nightlife"
    if len(title) > 60:
        raise SystemExit(f"title over 60 characters ({len(title)}): {title}")
    desc = ("NYC bachelorette party ideas for 10: a sunset cruise at $48–$55, a party bus at $80–$120, "
            "or a small yacht at $120–$170 a person. Listings checked Oct 18, 2026.")
    write(path, page(title, desc, path, body + actions(btns, disclose), schema, "tall-bar plan-night",
                     image="/img/og/" + pb["slug"] + ".jpg",
                     img_alt="NYC bachelorette party ideas"))


def age_bit(v):
    a = (v.get("age") or {}).get("value") or ""
    return f" · Age: {e(a)}" if a else ""


HOME_PHOTO = {"url": "https://commons.wikimedia.org/wiki/Special:FilePath/East_Village_Sidewalk_After_Dark_(New_York,_NY)_(5720189120).jpg?width=1200",
              "page": "https://commons.wikimedia.org/wiki/File:East_Village_Sidewalk_After_Dark_(New_York,_NY)_(5720189120).jpg",
              "credit": "takomabibelot, Wikimedia Commons", "license": "CC BY 2.0"}


def home(page, write, u, vs, H):
    import events
    import present
    by = {v["slug"]: v for v in vs}
    feat = [by[s] for s in FEATURED if s in by and by[s].get("status") != "closed"]
    cards = "".join(
        H["vcard"](v, v.get("neighborhood", ""),
                   "Dress: " + e((v.get("dress") or {}).get("answer") or "not found yet") + age_bit(v))
        for v in feat)
    n = len([v for v in vs if v.get("status") != "closed"])
    credit = f'<a href="{e(HOME_PHOTO["page"])}" rel="noopener">{e(HOME_PHOTO["credit"])}</a> · {e(HOME_PHOTO["license"])}'
    import extras
    snap = events.load_snapshot()
    now = events.local_now()
    tonight, week = present.split_events(snap.get("events") or [], now)
    late_rows, posters = extras.late_posters(vs, now)
    late = len(late_rows)
    fetched_at = snap.get("fetched_at") or ""
    fetched = fetched_at[:10] or now.date().isoformat()
    active = [ev for ev in (snap.get("events") or []) if ev.get("start") and not events.has_ended(ev, now)]
    week_n = len(active)
    live = present.hero_line(now, len(tonight), week_n, late)
    hero = H["picture"]("home", "An East Village sidewalk at night",
                        "(min-width: 900px) 1100px, 100vw", eager=True)
    note = ("NYC Parks events and permitted street festivals are from NYC Open Data. "
            "Music, comedy, theatre, and nightlife are added from Ticketmaster when that key is set. "
            "Ticketmaster images sit only beside that event, and the link is the event page. "
            f"Feed checked {fetched}.")
    short = present.home_short(now, n, len(tonight), late)
    attrs = present.night_attrs("home")
    import night_map
    night_map.write_svg(H["OUT"])
    night = night_map.markup(vs, u, H["night_js"])
    shown = (tonight + week)[:6]
    if tonight:
        events_block = present.events_html(shown, "What's on in NYC tonight / this week", note,
                                           "No evening parks, festival, or ticketed listings are in the latest feed.", attrs)
    else:
        events_block = present.empty_night(week[:6], posters, note, attrs)
    body = f"""<section class="hero route-hero">{hero}<div class="hero-copy"><p class="eyebrow"><span class="line-mark" aria-hidden="true">N</span>New York City</p><h1>Tonight in New York</h1>
<p class="hero-live" data-night-line>{e(live)}</p>
<div class="inline-actions"><a class="btn primary" href="{u('/tonight/')}">What's on tonight</a><a class="btn ghost" href="{u('/beyond-the-bar/')}">Beyond the bar</a><a class="btn ghost" href="{u('/this-weekend/')}">This weekend</a><a class="btn ghost" href="{u('/plans/')}">Plan a group night</a></div>
{present.route_html(heading=False)}
</div></section>
<p class="credit">Photo: {credit}</p>
{present.answer_box(short, "home", n)}
{events_block}
{night}
{present.signal_section_beyond(u, n)}
{present.signal_section_group(u)}
{H['home_box']()}
<script defer src="{H['tonight_js']}"></script>
<h2>Most asked about</h2>
<div class="vlist two posters">{cards}</div>
{affiliates.block(affiliates.HOME, "nynightlife-home", "home", u, "Book a night out")}
{affiliates.klook_block(affiliates.KLOOK_VISITOR, "klook:home", u, "Book ahead", "Klook listings for a New York visit, separate from the Viator links above. " + affiliates.NOTE)}
<h2>Why trust this</h2>
<div class="card"><ul class="clean">
<li>Each fact is checked against the venue's own site or two independent sources.</li>
<li>If we can't confirm something, we say so, with an "unconfirmed" label.</li>
<li>Every page shows the date it was checked. We never pretend it's fresher.</li></ul>
<p><a href="{u('/how-we-check.html')}">How we check →</a></p></div>"""
    schema = [
        organization(),
        {"@context": "https://schema.org", "@type": "WebSite", "@id": SITE + "/#website",
         "name": "NY Nightlife", "url": SITE + "/", "dateModified": fetched,
         "publisher": {"@id": SITE + "/#organization"}},
        present.item_list("What's on", [(ev["title"], "/tonight/") for ev in shown]),
    ]
    schema += [s for s in (present.event_schema(ev) for ev in shown) if s]
    write("/index.html", page("Tonight in NYC: bars, events, door facts | NY Nightlife",
                              "What's on in NYC tonight and this week: comedy, music, cruises and late bars, plus dress code, age and cover for checked NYC bars and clubs.",
                              "/", body, schema, "no-bar", image="/img/og/site.jpg",
                              img_alt="Tonight in New York",
                              updated=events.refresh_stamp(fetched_at) or fetched,
                              updated_iso=fetched_at or fetched))


def organization():
    """The publisher. sameAs is the public GitHub repository. There is no social profile to add."""
    return {
        "@context": "https://schema.org",
        "@type": "Organization",
        "@id": SITE + "/#organization",
        "name": "NY Nightlife",
        "url": SITE + "/",
        "email": "hello@nynightlife.com",
        "founder": {"@type": "Person", "name": "Dan Herlehy", "url": f"{SITE}/about.html"},
        "publishingPrinciples": f"{SITE}/how-we-check.html",
        "logo": {"@type": "ImageObject", "url": f"{SITE}/assets/logo-square.png", "width": 512, "height": 512},
        "sameAs": ["https://github.com/NewYorkNightlife/newyorknightlife.github.io"],
    }


def simple(page, write, path, title, desc, h1, html_body, schema=None):
    body = f'<p class="eyebrow" style="margin-top:20px">NY Nightlife</p><h1>{e(h1)}</h1>{html_body}'
    write(path, page(title, desc, path, body, schema, "no-bar"))


def trust_pages(page, write, u):
    import present
    about_faqs = [
        ("Who runs NY Nightlife?",
         "Dan Herlehy. Research and drafting are done with AI tools; every fact is tied to a source you can click, and Dan reviews changes before they go live."),
        ("Does NY Nightlife take payment for coverage?",
         "No. Some links may earn a commission; those are labeled. Commissions do not decide what a page says."),
    ]
    simple(page, write, "/about.html",
           "About NY Nightlife | who checks the facts",
           "NY Nightlife is Dan Herlehy's independent guide to NYC bar and club doors: dress, age, cover, and how to get in.",
           "About",
           present.answer_box("NY Nightlife is an independent guide to getting into New York bars and clubs: what to wear, how old you need to be, whether there's a cover, and how the door works. It is run by Dan Herlehy.")
           + f"""<p class="lede">NY Nightlife is a small, independent guide to getting into New York bars and clubs: what to wear, how old you need to be, whether there's a cover, and how the door works.</p>
<p>It's run by Dan Herlehy. Research and drafting are done with AI tools; every fact is tied to a source you can click, and Dan reviews changes before they go live. Pages that haven't had that review yet say "editor review pending".</p>
<p>We don't take payment for coverage. Some links may earn us a commission; those are labeled. See <a href="{u('/affiliate-disclosure.html')}">affiliate disclosure</a> and <a href="{u('/how-we-check.html')}">how we check</a>.</p>
{present.faq_html(about_faqs)}
<p>Spot something wrong? <a href="mailto:hello@nynightlife.com">hello@nynightlife.com</a>.</p>""",
           [
               {"@context": "https://schema.org", "@type": "AboutPage", "name": "About NY Nightlife",
                "url": SITE + "/about.html", "dateModified": "2026-10-18",
                "about": {"@id": SITE + "/#organization"}},
               organization(),
               present.faq_schema(about_faqs),
           ])
    method_faqs = [
        ("What does confirmed mean?",
         "Stated by the venue itself, or two independent sources agree."),
        ("What does 1 source mean?",
         "One decent source says so. Treat it as likely."),
        ("What does unconfirmed mean?",
         "Sources disagree or are weak."),
        ("What happens when a fact is not found?",
         "We leave it blank instead of inventing it."),
    ]
    simple(page, write, "/how-we-check.html", "How we check facts | NY Nightlife",
           "A fact is confirmed when the venue states it or two sources agree. Otherwise NY Nightlife says not found instead of guessing.",
           "How we check",
           present.answer_box('We would rather say "not found" than guess. Confirmed means the venue stated it, or two independent sources agree.')
           + """<p class="lede">The short version: we'd rather say "not found" than guess.</p>
<h2>What counts as checked</h2>
<ul class="clean"><li><b>Confirmed</b>: stated by the venue itself, or two independent sources agree.</li>
<li><b>1 source</b>: one decent source says so. Treat it as likely.</li>
<li><b>Unconfirmed</b>: sources disagree or are weak.</li>
<li><b>Not found yet</b>: we couldn't find it. We leave it blank instead of inventing it.</li></ul>
<h2>Dates</h2><p>Every page shows when it was checked. The date changes only when we re-check, never automatically.</p>
<h2>Who reviews</h2><p>AI tools help gather and draft facts. "Reviewed by Dan" appears only on pages Dan has approved; others say "editor review pending".</p>
<h2>Door reports</h2><p>If you went and something was different, email us. We never hide negative reports, only spam.</p>
<h2>Prices</h2><p>Prices come from the listing or venue on the date shown, include fees where the seller shows them, and change often. Confirm before you pay.</p>"""
           + present.faq_html(method_faqs),
           [
               {"@context": "https://schema.org", "@type": "WebPage", "name": "How we check facts",
                "url": SITE + "/how-we-check.html", "dateModified": "2026-10-18",
                "publisher": {"@id": SITE + "/#organization"}},
               present.faq_schema(method_faqs),
           ])
    simple(page, write, "/affiliate-disclosure.html", "Affiliate disclosure | NY Nightlife",
           "Viator (partner ID P00330813) and Klook (AID 145278) links may earn a commission. You pay the price the seller shows.",
           "Affiliate disclosure",
           present.answer_box("Some links on NY Nightlife may be affiliate links. If you book through one, we may earn a commission at no extra cost to you. Viator partner ID is P00330813. Klook account AID is 145278.")
           + """<p class="lede">Some links on NY Nightlife may be affiliate links. If you book through one, we may earn a commission at no extra cost to you.</p>
<p>Booking links to Viator are affiliate links (partner ID P00330813). They are marked sponsored. You pay the price Viator shows; we don't add a fee.</p>
<p>Booking links to Klook are affiliate links (account AID 145278). They are marked sponsored. You pay the price Klook shows; we don't add a fee.</p>
<p>Affiliate links are labeled where they appear. Commissions never decide what a page says: dress codes, ages and prices are reported as the sources show them, including when that's bad news for a venue.</p>
<p>We don't accept payment for reviews or rankings. If we ever sell a sponsored placement, it will be labeled "Sponsored".</p>""")
    simple(page, write, "/privacy.html", "Privacy policy: cookieless visit counts | NY Nightlife",
           "NY Nightlife counts visits without cookies, runs no ad trackers, and keeps the chat helper in your browser. Opt out of counting with ?notrack=1.",
           "Privacy",
           present.answer_box("We count page visits without cookies and without identifying you. We don't run ad trackers. Nyla, the chat helper, runs in your browser and does not save what you type.")
           + """<p class="lede">We keep this simple.</p>
<ul class="clean"><li>We count page visits and link clicks with privacy-friendly analytics that don't set cookies or identify you.</li>
<li>We don't run ad trackers.</li>
<li>Nyla, our chat helper, runs in your browser. What you type isn't sent or saved anywhere. If you ask her out loud, your browser's own speech service (Google in Chrome, Apple in Safari) turns your voice into text; we never receive or keep your audio. Her spoken answers are short recordings made ahead of time and loaded from this site like a picture, so playing one tells our host no more than opening a page does. She only remembers when she last said hello and whether her voice is on.</li>
<li>Our fonts are served from this site, so loading a page no longer sends your IP address to Google.</li>
<li>Our analytics provider, PostHog, does receive page views and clicks from US servers. It sets no cookies, doesn't identify you, and honours Do Not Track. Add <code>?notrack=1</code> to any URL to opt out.</li>
<li>The Tonight page and the home page's tonight box load their data from this site and from GitHub (raw.githubusercontent.com), where our scheduled job saves it. GitHub sees your IP address like any web host. The job fetches the forecast (National Weather Service), headlines and liquor-license data itself, so your browser never contacts those services.</li>
<li>The weekly email, once it starts, will be sent with Kit (kit.com). If you sign up, Kit stores your email address to send it; you confirm by email first, every email has an unsubscribe link, and we delete your address on request.</li>
<li>If you click through to a booking site, that site has its own privacy policy and may set its own cookies.</li>
<li>When the build has a Ticketmaster key, concert, comedy, theatre, and nightlife listings on the homepage and Tonight page come from the Ticketmaster Discovery API. They are refreshed about daily and past events are dropped. Ticket links go to that event's page. Event images are loaded from Ticketmaster beside that listing and are not kept as a photo library. Continuing to Ticketmaster is covered by Ticketmaster's own privacy policy.</li>
<li>If you email us, we use your email only to reply.</li></ul>
<p>Questions: <a href="mailto:privacy@nynightlife.com">privacy@nynightlife.com</a>.</p>""")
    simple(page, write, "/contact.html", "Contact NY Nightlife | door reports",
           "Corrections, door reports and venue fixes for NY Nightlife's NYC bar and club pages: email hello@nynightlife.com with a link to the source.",
           "Contact",
           present.answer_box("Corrections, door reports, and everything else go to hello@nynightlife.com. Venues should include a link to where the fact is stated.")
           + """<p class="lede">Corrections, door reports and everything else: <a href="mailto:hello@nynightlife.com">hello@nynightlife.com</a>.</p>
<p>Venues: if something on your page is wrong, tell us with a link to where it's stated and we'll fix it.</p>""")
    miss = f"""<header class="guide-hero">
<div class="route-glow" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i><i></i></div>
<div class="guide-hero-copy">
<p class="eyebrow">404 · off the route</p>
<h1>Not on this line.</h1>
<p class="lede">That page moved or never existed.</p>
</div></header>
<nav class="jump-nav miss-links" aria-label="Keep going">
<a href="{u('/tonight/')}">Tonight</a>
<a href="{u('/beyond-the-bar/')}">Beyond the bar</a>
<a href="{u('/this-weekend/')}">This weekend</a>
<a href="{u('/guides/nyc-speakeasies.html')}">Speakeasies</a>
<a href="{u('/guides/nyc-rooftop-bars.html')}">Rooftop bars</a>
<a href="{u('/guides/nyc-new-years-eve.html')}">New Year's Eve</a>
<a href="{u('/guides/nyc-holiday-nights.html')}">Holiday nights</a>
<a href="{u('/guides/free-things-to-do-nyc-at-night.html')}">Free at night</a>
<a href="{u('/guides/')}">All guides</a>
<a href="{u('/guides/nyc-dress-codes.html')}">Dress codes</a>
</nav>"""
    write("/404.html", page("Page not found | NY Nightlife", "This page doesn't exist.", "/404.html",
                            miss, None, "no-bar signal-404", "noindex"))


HARBOR_PHOTO = {
    "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Sunset_over_the_Lower_Manhattan_skyline_as_seen_from_New_York_Harbor_-_20200904.jpg?width=1200",
    "page": "https://commons.wikimedia.org/wiki/File:Sunset_over_the_Lower_Manhattan_skyline_as_seen_from_New_York_Harbor_-_20200904.jpg",
    "credit": "Andre Carrotflower, Wikimedia Commons",
    "license": "CC BY-SA 4.0",
}


def cruise_guide(page, write, u, actions, fmt_date, H):
    """Dinner, sunset, jazz/brunch, and NYE cruises. Facts only from pages we opened
    or from the Oct 18 bachelorette check. No prices beyond that check."""
    path = "/plans/nyc-dinner-cruises.html"
    checked = "2026-11-11"
    ph = HARBOR_PHOTO
    credit = f'<a href="{e(ph["page"])}" rel="noopener">{e(ph["credit"])}</a> · {e(ph["license"])}'
    book = affiliates.block(
        affiliates.CRUISES, "nynightlife-nyc-dinner-cruises", "nyc-dinner-cruises", u,
        "Book a cruise",
        "Viator listings, separate from the facts above. " + affiliates.NOTE,
        heading_id="book")
    book += affiliates.klook_block(
        affiliates.KLOOK_HARBOR, "klook:nyc-dinner-cruises", u, "Harbor Lights on Klook",
        "Klook listing for Circle Line's evening Harbor Lights cruise, separate from the facts above. " + affiliates.NOTE_ONE,
        heading_id="harbor-lights")
    import present
    media = H["picture"]("bachelorette-night", "Lower Manhattan skyline at sunset from New York Harbor",
                         "(min-width: 1040px) 1016px, calc(100vw - 36px)", eager=True)
    sailings = (
        present.static_poster(
            "Harbor Lights", "",
            [("Place", "Pier 83, Midtown"), ("Hours", "2 hours, 7pm most of the year"), ("Vibe", "Sightseeing, full bar")],
            "2 hours from Pier 83, Midtown (83 North River Piers, New York, NY 10036). Live narration, a full bar, and concessions. It leaves at 7pm for most of the year and at 6pm from January through March.",
            "H", photo="circle-line-pier-83")
        +         present.static_poster(
            "Statue at Sunset", "",
            [("Place", "Pier 16, South Street Seaport"), ("Hours", "About 90 minutes"), ("Vibe", "Music and drinks")],
            "About 90 minutes from Pier 16 at the South Street Seaport (89 South Street, New York, NY 10038). Music and drinks, no narration. Departure time moves with sunset.",
            "S", photo="pier-16-seaport")
        +         present.static_poster(
            "Sip 'N Groove", "",
            [("Place", "Pier 83"), ("Hours", "2 hours"), ("Vibe", "18+ DJ cruise")],
            "2 hours from Pier 83, with a live DJ and a full bar. 18+.",
            "G", photo="circle-line-pier-83")
    )
    cruise_faqs = [
        ("Where do the sunset cruises on this page leave from?",
         "Circle Line Harbor Lights leaves from Pier 83 in Midtown for 2 hours, at 7pm for most of the year and at 6pm from January through March. Statue at Sunset leaves from Pier 16 at the South Street Seaport for about 90 minutes. Sip 'N Groove leaves from Pier 83 for 2 hours and is 18 and older."),
        ("Is a dinner cruise the same ticket as a sunset cruise?",
         "No. A dinner cruise is a different ticket from a sightseeing cruise that happens to sell drinks. NYC Tourism lists City Cruises Signature Dining at Pier 61, Chelsea Piers. That tourism page does not say how long the cruise runs or what to wear."),
        ("Does this page publish a dinner-cruise price?",
         "No. We are not publishing a dinner-cruise price. On Oct 18, 2026 two public sunset and harbor tickets, Circle Line Harbor Lights and the Grande Mariner DJ sunset cruise from Pier 36, were about $48–$55 a person. That number is not a dinner-cruise price."),
    ]
    body = present.guide_hero("NYC Dinner & Sunset Cruises", "Guide · New York Harbor", checked,
                              ["Pier 83", "Pier 16", "Pier 61", "Midtown"], media) + f"""
<p class="credit">Photo: {credit}</p>
{present.answer_box("Where sunset, dinner, jazz, brunch, and New Year's Eve cruises leave from, and how long the sailings we could verify actually run. If a fact is missing, we did not confirm it.")}
{present.jump_nav([("sunset", "Sunset"), ("dinner", "Dinner"), ("jazz", "Jazz and brunch"), ("nye", "New Year's Eve"), ("book", "Book"), ("harbor-lights", "Harbor Lights"), ("sources", "Sources")])}
<h2 id="sunset">Sunset cruises</h2>
<p>Circle Line publishes three evening cruises. Checked on the operator's pages, Nov 11, 2026.</p>
<div class="vlist two posters">{sailings}</div>
<p>Circle Line says Harbor Lights and Statue at Sunset can work for families comfortable with an evening departure. Sip 'N Groove is 18 and older. Those three pages do not publish a dress code. Harbor Lights has open-air decks, so bring a layer for that sailing.</p>
<p>On Oct 18, 2026 we checked two public sunset and harbor tickets, Circle Line Harbor Lights and the Grande Mariner DJ sunset cruise from Pier 36 (21+), at about $48–$55 a person. That number is from those listings on that date. It is not a dinner-cruise price. The same check is on <a href="{u('/plans/bachelorette-night.html')}">Bachelorette Night for 10</a>. The party cruise and the dinner boat are on <a href="{u('/plans/nyc-boat-party.html')}">NYC boat party</a>. A night that pairs an observation deck with this harbor is on <a href="{u('/plans/nyc-night-tours.html')}">NYC night tours</a>.</p>
<h2 id="dinner">Dinner cruises</h2>
<p>A dinner cruise is a different ticket from a sightseeing cruise that happens to sell drinks. NYC Tourism lists City Cruises Signature Dining at Pier 61, Chelsea Piers, West 23rd Street and 12th Avenue, and marks that listing wheelchair accessible. The tourism page does not say how long the cruise runs or what to wear.</p>
<p>Other dinner boats leave from other piers and set their own dress codes. Read the listing for the boat you book. We are not publishing a dinner-cruise price.</p>
<h2 id="jazz">Jazz and brunch cruises</h2>
<p>Jazz cruises and brunch cruises are separate listings. Pier, length, what is included, and dress code change by boat. We have not confirmed one jazz or brunch sailing's details on this page.</p>
<h2 id="nye">New Year's Eve 2026</h2>
<p>New Year's Eve 2026 is Thursday, December 31. A sunset or dinner cruise on another night is not a New Year's Eve ticket. Boats that night are sold as their own sailings.</p>
<p>The pier, the hours, the dress code, and the price belong to that sailing's listing. We have not checked one NYE boat's price for this page. Book the NYE listing and read it, including whether fireworks are included or only a view when conditions allow.</p>
<p>Alcohol is 21+ in New York on every boat. <a href="{u('/guides/under-21-nyc-bars-clubs.html')}">Under 21 in NYC</a> explains the rule. Boarding age is separate and is printed on the ticket.</p>
{present.faq_html(cruise_faqs)}
{book}
<h2 id="sources">Sources</h2>
<p class="small">Circle Line and NYC Tourism checked {fmt_date(checked)}. The $48–$55 tickets were checked Oct 18, 2026.</p>
<ol class="sources">
<li>Circle Line Harbor Lights: <a href="https://www.circleline.com/sightseeing-cruises/harbor-lights" rel="nofollow noopener">Harbor Lights cruise</a></li>
<li>Circle Line evening cruises: <a href="https://www.circleline.com/about/nyc-cruise-guide/NYC-Sunset-and-Night-Cruises-Compared" rel="nofollow noopener">Sunset and night cruises compared</a></li>
<li>City Cruises Signature Dining: <a href="https://www.nyctourism.com/restaurants/city-cruises-signature-dining/" rel="nofollow noopener">NYC Tourism listing, Pier 61</a></li>
<li>Public sunset or harbor ticket, Oct 18, 2026: <a href="https://www.tripster.com/detail/circle-line-harbor-lights-sightseeing-cruise-new-york" rel="nofollow noopener">Tripster: Circle Line Harbor Lights</a></li>
<li>Public sunset or harbor ticket, Oct 18, 2026: <a href="https://www.travelocity.com/things-to-do/circle-line-new-york-harbor-lights-evening-cruise.a255366.activity-details" rel="nofollow noopener">Travelocity: Circle Line Harbor Lights</a></li>
<li>Public sunset or harbor ticket, Oct 18, 2026: <a href="https://boomertravel.tripster.com/detail/nyc-sunset-cruise-grande-mariner.md" rel="nofollow noopener">Tripster: Grande Mariner sunset cruise</a></li>
</ol>"""
    btns = (f'<a class="btn primary" href="#book">See cruise listings</a>'
            f'<a class="btn quiet" href="{u("/plans/bachelorette-night.html")}">Bachelorette prices</a>')
    disclose = f"Affiliate links are labeled. Listing prices change. Facts checked {fmt_date(checked)}."
    schema = [
        {"@context": "https://schema.org", "@type": "Article",
         "headline": "NYC Dinner & Sunset Cruises", "dateModified": checked,
         "author": {"@type": "Person", "name": "Dan Herlehy"}, "image": ph["url"]},
        present.faq_schema(cruise_faqs),
    ]
    write(path, page("NYC Dinner & Sunset Cruises | NY Nightlife",
                     "Sunset, dinner, and New Year's Eve cruises in NYC: piers and timing we could verify, plus Viator listings. Checked Nov 11, 2026.",
                     path, body + actions(btns, disclose), schema, "tall-bar",
                     image="/img/og/nyc-dinner-cruises.jpg",
                     img_alt="NYC Dinner & Sunset Cruises"))
    return path, checked


def plans_hub(page, write, u, H):
    import present
    faqs = [
        ("Where are the bachelorette prices?",
         "Bachelorette Night for 10 prices a cruise, a party bus, or a yacht per person. Those listing prices were checked Oct 18, 2026."),
        ("Where do the cruises leave from?",
         "The dinner and sunset cruise guide covers piers and timing. It was checked Nov 11, 2026, and it does not publish a dinner-cruise price."),
        ("What else is on this page?",
         "A birthday night page, a boat party page, a bachelor party page, and a night tours page. The boat and bachelor pages were checked Nov 16, 2026. Comedy clubs are the rooms the clubs publish. The night tours page links an observation deck, Harbor Lights, and a night-tour search. It does not print a package price."),
        ("Is there a birthday or bachelor package price?",
         "No. The birthday page and the bachelor page do not publish a package price. The only per-person split is Bachelorette Night for a group of 10."),
        ("Which checked room turns a bachelor or bachelorette party away?",
         "The Back Room's page says bachelor and bachelorette parties are not allowed. The other rooms linked from the party pages do not print that ban."),
    ]
    short = _require_words(
        "plans hub",
        "Group Nights HQ is checked pages for a birthday night, a bachelorette night, a bachelor night, a boat party, harbor cruises, and night tours. "
        "The bachelorette split is for 10 people, from listings checked Oct 18, 2026. The boat and bachelor pages were "
        "checked Nov 16, 2026. None of these pages invents a package price.")
    credit = f'<a href="{e(HOME_PHOTO["page"])}" rel="noopener">{e(HOME_PHOTO["credit"])}</a> · {e(HOME_PHOTO["license"])}'
    media = H["picture"]("home", "An East Village sidewalk at night", "100vw", eager=True)
    posters = "".join((
        present.plan_poster("/plans/bachelorette-night.html", "Bachelorette night",
                            "Cruise, party bus, or yacht, priced for 10. Checked Oct 18, 2026.",
                            "See prices", "bachelorette-night", HARBOR_ALT),
        present.plan_poster("/plans/bachelor-party.html", "Bachelor party",
                            "A boat, a comedy room, or a checked club. Checked Nov 16, 2026.",
                            "See ideas", "marquee-new-york", "Marquee nightclub in New York"),
        present.plan_poster("/plans/birthday-night.html", "Birthday night",
                            "A dinner cruise, a show, a speakeasy, or a rooftop. No package price.",
                            "See ideas", "comedy-cellar", "Comedy Cellar"),
        present.plan_poster("/plans/nyc-boat-party.html", "Boat party",
                            "DJ cruise, sunset sail, and the dinner boat. Checked Nov 16, 2026.",
                            "Read", "circle-line-pier-83", PIER83_ALT),
        present.plan_poster("/plans/nyc-night-tours.html", "Night tours",
                            "Observation deck, Harbor Lights, then a tour search. No package price.",
                            "See the route", "rockefeller-tree",
                            "The Rockefeller Center Christmas tree at night on December 2, 2023. Not the observation deck."),
        present.plan_poster("/plans/nyc-dinner-cruises.html", "Dinner cruises",
                            "Piers and timing we could verify. Checked Nov 11, 2026.",
                            "Read", "pier-16-seaport", PIER16_ALT),
        present.plan_poster("/guides/nyc-comedy-clubs.html", "Comedy clubs",
                            "Rooms the clubs publish, plus comedy in the feed.",
                            "Read", "comedy-cellar", "Comedy Cellar"),
        present.plan_poster("/this-weekend/", "This weekend",
                            "Friday through Sunday, from the same feeds as Tonight.",
                            "See the weekend", "home", "An East Village sidewalk at night"),
    ))
    quick = (
        ("For 10", "Bachelorette", "Cruise, party bus, or yacht", u("/plans/bachelorette-night.html"),
         "bachelorette-night", HARBOR_ALT),
        ("Group", "Bachelor party", "Boat, comedy, or a checked club", u("/plans/bachelor-party.html"),
         "marquee-new-york", "Marquee nightclub in New York"),
        ("Harbor", "Boat party", "DJ cruise from Pier 83", u("/plans/nyc-boat-party.html"),
         "circle-line-pier-83", PIER83_ALT),
    )
    body = present.guide_hero(
        "Group Nights HQ", "Plans · New York", "2026-11-16",
        ["Bachelorette", "Bachelor", "Harbor", "Comedy"], media) + f"""
<p class="credit">Photo: {credit}</p>
{present.sixty_block(present.answer_box(short), quick, "Three group nights")}
{present.jump_nav([("sixty", "60 seconds"), ("plans", "Plans"), ("weekend", "This weekend"), ("bach", "Bachelorette"), ("birthday", "Birthday"), ("cruises", "Cruises"), ("boat", "Boat party"), ("tours", "Night tours"), ("bachelor", "Bachelor party"), ("comedy", "Comedy"), ("book-ahead", "Book ahead"), ("questions", "Questions")])}
<h2 id="plans">Pick a plan</h2>
<div class="aff-row" id="weekend">{posters}</div>
<p class="small">The same doors: <a id="bach" href="/plans/bachelorette-night.html">bachelorette prices</a>, <a id="birthday" href="/plans/birthday-night.html">birthday night</a>, <a id="cruises" href="/plans/nyc-dinner-cruises.html">dinner cruises</a>, <a id="boat" href="/plans/nyc-boat-party.html">boat party</a>, <a id="tours" href="/plans/nyc-night-tours.html">night tours</a>, <a id="bachelor" href="/plans/bachelor-party.html">bachelor party</a>, <a id="comedy" href="/guides/nyc-comedy-clubs.html">comedy clubs</a>, and <a href="/this-weekend/">this weekend</a>.</p>
""" + affiliates.klook_block(
        affiliates.KLOOK_AHEAD, "klook:plans", u, "Book ahead",
        "Klook listings for a New York visit, separate from the guides above. " + affiliates.NOTE,
        heading_id="book-ahead") + present.faq_html(faqs)
    write("/plans/index.html", page("NYC Group Nights HQ | NY Nightlife",
                                    "Group nights in NYC: birthday ideas, bachelorette prices for 10, a bachelor night, a boat party, dinner cruises, and night tours. Only checked facts.",
                                    "/plans/", body, [
                                        {"@context": "https://schema.org", "@type": "WebPage",
                                         "name": "NYC Group Nights HQ", "url": SITE + "/plans/",
                                         "dateModified": "2026-11-16"},
                                        present.faq_schema(faqs),
                                    ], "no-bar plan-night", updated="2026-11-16"))


def image_credits(page, write):
    import json
    import pathlib
    rows = []
    root = pathlib.Path(__file__).resolve().parent
    for f in sorted((root / "data" / "venues").glob("*.json")):
        v = json.loads(f.read_text(encoding="utf-8"))
        ph = v.get("photo") or {}
        if not ph.get("credit"):
            continue
        rows.append((v["name"], ph.get("credit", ""), ph.get("license", ""), ph.get("license_url", ""), ph.get("page") or ph.get("url", ""), ph.get("depicts", "")))
    places = root / "data" / "place_photos.json"
    if places.exists():
        for ph in json.loads(places.read_text(encoding="utf-8"))["places"].values():
            rows.append((ph["name"], ph.get("credit", ""), ph.get("license", ""), ph.get("license_url", ""), ph.get("page") or ph.get("url", ""), ph.get("depicts", "")))
    rows.append(("Homepage hero", HOME_PHOTO["credit"], HOME_PHOTO["license"], "https://creativecommons.org/licenses/by/2.0/", HOME_PHOTO["page"], "East Village sidewalk at night"))
    rows.append(("Harbor photograph", HARBOR_PHOTO["credit"], HARBOR_PHOTO["license"], "https://creativecommons.org/licenses/by-sa/4.0/", HARBOR_PHOTO["page"], "Lower Manhattan skyline from the harbor"))
    items = ""
    for name, credit, lic, lurl, src, depicts in rows:
        bit = f"<li><b>{e(name)}</b>: {e(credit)}"
        if lic:
            bit += f' · <a href="{e(lurl)}" rel="license noopener">{e(lic)}</a>' if lurl else f" · {e(lic)}"
        if src:
            bit += f' · <a href="{e(src)}" rel="noopener">source page</a>'
        if depicts:
            bit += f" · {e(depicts)}"
        items += bit + "</li>"
    body = f"""<p class="eyebrow">Credits</p><h1>Image credits</h1>
<p class="lede">Photographs on this site are ones we have a license to store, from Wikimedia Commons and Flickr under the Creative Commons licenses linked below. Each one is credited to its author, resized and cropped by us. Where a photo shows the building or the street outside rather than the room, the note says so. Ticketmaster event images, when a listing has one, are loaded from Ticketmaster next to that event and are not saved here.</p>
<h2>Map data</h2>
<p>Borough outlines on the homepage night map are simplified from the Department of City Planning borough boundaries on <a href="https://data.cityofnewyork.us/" rel="noopener">NYC Open Data</a>. The city publishes that file as public data. A room is placed only when the house number, street, borough, and ZIP on its page match an address point from <a href="https://geosearch.planninglabs.nyc/" rel="noopener">NYC Planning Labs GeoSearch</a>, which reads the Department of City Planning PAD. Rooms that do not match are left off the map.</p>
<ul class="clean">{items}</ul>"""
    write("/image-credits.html", page("Image credits and photo licenses | NY Nightlife",
                                     "Photograph credits and Creative Commons licenses for every image stored on NY Nightlife, plus the NYC Open Data sources behind the night map.",
                                     "/image-credits.html", body, None, "no-bar", updated="2026-11-21"))


MONEY_CHECKED = "2026-11-16"


def _money_page(page, write, path, title, desc, body, faqs, image_alt, checked=None, body_class="tall-bar",
                 extra_schema=None):
    import present
    checked = checked or MONEY_CHECKED
    schema = [
        {"@context": "https://schema.org", "@type": "Article", "headline": title.split("|")[0].strip(),
         "dateModified": checked, "author": {"@type": "Person", "name": "Dan Herlehy"}},
        present.faq_schema(faqs),
    ]
    schema.extend(s for s in (extra_schema or []) if s)
    if len(title) > 60:
        raise SystemExit(f"title over 60 characters ({len(title)}): {title}")
    write(path, page(title, desc, path, body, schema, body_class, img_alt=image_alt, updated=checked))


def comedy_events(rows, now, parse_when):
    """Showtime rows that are comedy and have not already ended. Listings with no
    real start (Viator products) stay out. `now` is timezone-aware."""
    kept = []
    cutoff = now - dt.timedelta(hours=6)
    for ev in rows or []:
        if ev.get("listing") or not ev.get("start"):
            continue
        cat = (ev.get("category") or "").lower()
        blob = f"{ev.get('title') or ''} {ev.get('venue_name') or ''}".lower()
        if cat != "comedy" and not re.search(r"\bcomedy\b", blob):
            continue
        start = parse_when(ev.get("start"))
        if not start or start < cutoff:
            continue
        kept.append(ev)
    kept.sort(key=lambda r: r.get("start") or "")
    return kept[:8]


def _comedy_feed():
    import events
    snap = events.load_snapshot()
    rows = comedy_events(snap.get("events") or [], events.local_now(), events.parse_when)
    return rows, (snap.get("fetched_at") or "")[:10] or "unknown"


def boat_party(page, write, u, actions, H, vs):
    """Boat party and sunset cruise. Facts opened on the operators' sites on MONEY_CHECKED."""
    import present
    path = "/plans/nyc-boat-party.html"
    book = affiliates.block(
        ("sunset-cruise", "dinner-cruise", "jazz-brunch"),
        "nynightlife-nyc-boat-party", "nyc-boat-party", u, "Book a boat",
        "Viator listings, separate from the facts above. " + affiliates.NOTE,
        heading_id="book")
    book += affiliates.klook_block(
        affiliates.KLOOK_HARBOR, "klook:nyc-boat-party", u, "Harbor Lights on Klook",
        "Klook listing for Circle Line's evening Harbor Lights cruise, separate from the facts above. " + affiliates.NOTE_ONE,
        heading_id="harbor-lights")
    faqs = [
        ("What counts as an NYC boat party?",
         "Circle Line describes Sip 'N Groove as an 18+ live-DJ party cruise from Pier 83, built for groups, birthdays, and a night out. Harbor Lights and Statue at Sunset are sightseeing cruises. City Cruises' Signature Dinner Cruise is a 2.5-hour dinner with a live DJ from Pier 61."),
        ("Where do the sunset cruises leave from?",
         "Circle Line's Harbor Lights leaves from Pier 83, 83 North River Piers, New York, NY 10036. Statue at Sunset leaves from Pier 16, 89 South Street, New York, NY 10038. City Cruises' Signature Dinner Cruise boards at Pier 61, Chelsea Piers, West 23rd Street and 12th Avenue."),
        ("What time is sunset on the boat?",
         "Circle Line's schedule lists Harbor Lights at 7pm in off-peak, shoulder, and peak seasons, and at 5pm in the winter season it dates January 5 to March 5. Its comparison page instead says 6pm from January through March. Statue at Sunset is the sailing timed near sunset, and that departure moves with the season. Check the operator's calendar for the date you want."),
        ("Can a group book together?",
         "Circle Line's Harbor Lights page says groups of 15 or more can ask for special pricing, and that drinks and catered food can be added. It does not publish the group rate. City Cruises says the dinner cruise holds a table for the party size and that children are welcome, with infants under three cruising free."),
    ]
    by = {v["slug"]: v for v in vs}
    land = "".join(H["poster"](by[slug], "") for slug in ("marquee-new-york", "le-bain", "the-dead-rabbit") if slug in by)
    body = present.guide_hero("NYC boat party", "Guide · New York Harbor", MONEY_CHECKED,
                              ["Pier 83", "Pier 16", "Pier 61", "Midtown"]) + f"""
{present.answer_box("For an NYC boat party, Circle Line's Sip 'N Groove is the 18+ DJ cruise from Pier 83. Harbor Lights (Pier 83, 2 hours) and Statue at Sunset (Pier 16, about 90 minutes) are sightseeing cruises. City Cruises' Signature Dinner Cruise is 2.5 hours from Pier 61 with a dinner buffet, a live DJ, and a casual dress code. We are not publishing a ticket price. Checked " + MONEY_CHECKED + ".")}
{present.jump_nav([("party", "The party cruise"), ("sunset", "Sunset"), ("dinner", "Dinner"), ("land", "On land"), ("book", "Book"), ("harbor-lights", "Harbor Lights"), ("questions", "Questions"), ("sources", "Sources")])}
<p class="lede">A ticketed night on the harbor, not a private yacht quote. These are the sailings the operators describe, checked {MONEY_CHECKED}.</p>
<h2 id="party">The party cruise</h2>
<p>Circle Line's own comparison of its evening cruises calls Sip 'N Groove a two-hour 18+ party cruise from Pier 83 with a live DJ and a full bar. The same page says it fits birthdays, bachelorette weekends, and groups of friends. It does not list a clock time or a dress code. Alcohol service is still 21+ in New York. <a href="{u('/guides/under-21-nyc-bars-clubs.html')}">Under 21 in NYC</a> cites the statute. Boarding age is the 18+ rule printed for this sailing.</p>
<h2 id="sunset">Sunset and night sightseeing</h2>
<p>Harbor Lights is a two-hour narrated cruise from Pier 83 with open-air decks, a full bar, and concessions. Circle Line's Harbor Lights page says groups of 15 or more can get special pricing, and that cocktails, beer, wine, soft drinks, and catered food can be added. It does not print that price.</p>
<p>On the schedule page, Harbor Lights is 7pm in the off-peak, shoulder, and peak seasons, and 5pm in the winter season dated January 5 to March 5. The evening-cruise comparison instead says 7pm most of the year and 6pm from January through March. Both pages say the calendar is what to book against, and the schedule page says times can change and that holiday sailings replace the regular cruise.</p>
<p>Statue at Sunset is about 90 minutes from Pier 16 at the South Street Seaport, with music and drinks and no narration. Its departure is the one Circle Line moves to stay near sunset. The schedule lists it as limited in winter, about 4:00–5:30pm off-peak, about 6:00–7:00pm in the shoulder, and about 7:30pm at peak.</p>
<p>The same comparison says Harbor Lights and Statue at Sunset can work for families who are fine with an evening departure. Sip 'N Groove is 18 and older. None of those three write a dress code.</p>
<p>A Holiday Harbor Lights cruise is listed on the Harbor Lights page for November 27, 2026 through January 3, 2027. That is a separate sailing from the regular Harbor Lights cruise.</p>
<p>Public sunset tickets we priced on October 18, 2026, and the piers we had already written up, are on <a href="{u('/plans/nyc-dinner-cruises.html')}">NYC dinner and sunset cruises</a> and <a href="{u('/plans/bachelorette-night.html')}">Bachelorette Night for 10</a>. A bachelor group using the same boats is on <a href="{u('/plans/bachelor-party.html')}">bachelor party ideas</a>. A birthday group using the same boats is on <a href="{u('/plans/birthday-night.html')}">birthday night ideas</a>. A route that starts at an observation deck, takes this harbor cruise, and ends at a comedy room or a night-tour search is on <a href="{u('/plans/nyc-night-tours.html')}">NYC night tours</a>.</p>
<h2 id="dinner">Dinner cruise</h2>
<p>City Cruises' Signature Dinner Cruise page says the sailing is 2.5 hours from Pier 61, Chelsea Piers, West 23rd Street and 12th Avenue, New York, NY. Boarding is 30 minutes before the start. The page lists a dinner buffet, a live DJ, alcoholic drinks for sale, a casual dress code, a table for the party, and an open-air rooftop lounge. Children are welcome and infants under three cruise free. The page shows a starting price that changes with the date, so this guide does not print a number.</p>
<h2 id="land">If the night continues on land</h2>
<p>Door facts for clubs and bars we have checked, including dress and cover, are on the venue pages. Nothing here claims they are next to a pier.</p>
<div class="vlist two posters">{land}</div>
<p><a href="{u('/guides/nyc-dress-codes.html')}">Dress codes</a> for the venues on this site</p>
{book}
{present.faq_html(faqs)}
<h2 id="sources">Sources</h2>
<p class="small">Checked {MONEY_CHECKED}.</p>
<ol class="sources">
<li>Circle Line Harbor Lights: <a href="https://www.circleline.com/sightseeing-cruises/harbor-lights" rel="nofollow noopener">Harbor Lights cruise</a></li>
<li>Circle Line evening cruises: <a href="https://www.circleline.com/about/nyc-cruise-guide/NYC-Sunset-and-Night-Cruises-Compared" rel="nofollow noopener">Sunset and night cruises compared</a></li>
<li>Circle Line schedule: <a href="https://www.circleline.com/schedule" rel="nofollow noopener">2026 cruise schedule</a></li>
<li>City Cruises Signature Dinner Cruise: <a href="https://citycruises.com/tickets/new-york-city/new-york-signature-dinner-cruise" rel="nofollow noopener">Signature Dinner Cruise</a></li>
</ol>"""
    btns = (f'<a class="btn primary" href="#book">See boat listings</a>'
            f'<a class="btn quiet" href="{u("/plans/nyc-dinner-cruises.html")}">Cruise guide</a>')
    disclose = f"Affiliate links are labeled. Listing prices change. Facts checked {MONEY_CHECKED}."
    _money_page(page, write, path,
                "NYC boat party and sunset cruise | NY Nightlife",
                "NYC boat party and sunset cruise: Circle Line's DJ cruise, Harbor Lights, Statue at Sunset, and City Cruises' dinner boat. Checked 2026-11-16.",
                body + actions(btns, disclose), faqs,
                "NYC boat party and sunset cruise")
    return path, MONEY_CHECKED


def bachelor_party(page, write, u, actions, H, vs):
    """Bachelor party ideas limited to operator facts and pages already on this site."""
    import present
    path = "/plans/bachelor-party.html"
    photos = {
        "bar-crawls": ("employees-only", "Employees Only"),
        "comedy": ("comedy-cellar", "Comedy Cellar"),
        "sunset-cruise": ("circle-line-pier-83", PIER83_ALT),
        "night-tours": ("home", "An East Village sidewalk at night"),
        "lion-king": ("home", "An East Village sidewalk at night"),
    }
    vibe = _vibe_posters((
        ("Good", "good", "comedy", "bachelor-party",
         "A show is a simpler group plan than a club door.", "viator"),
        ("Better", "better", "sunset-cruise", "bachelor-party",
         "A harbor boat. We are not printing a ticket price.", "viator"),
        ("Best", "best", "lion-king", "klook:bachelor-party",
         "A Broadway ticket. The photo is not the show.", "klook"),
    ), "nynightlife-bachelor-party", photos)
    book = _offer_posters(
        ("bar-crawls", "night-tours"),
        "nynightlife-bachelor-party", "bachelor-party", photos)
    faqs = [
        ("What are NYC bachelor party ideas you actually checked?",
         "A harbor boat, a comedy club, or a nightclub that already has a fact page here. Circle Line's Sip 'N Groove is an 18+ DJ cruise. Comedy Cellar, Gotham Comedy Club, The Stand, and New York Comedy Club publish their rooms on their own sites. This page does not sell a package or a price."),
        ("Is a boat a good bachelor plan?",
         "Sip 'N Groove is the Circle Line sailing written for groups and birthdays. It is 18+, two hours, from Pier 83, with a live DJ and a full bar. The dinner cruise from Pier 61 is a separate ticket with a casual dress code. Details and sources are on the boat party page."),
        ("Where do the per-person prices live?",
         "The only per-person split on this site is Bachelorette Night for a group of 10, checked October 18, 2026. With 6 people the bus and yacht on that page cost more per head. This bachelor page does not repeat those listing prices."),
        ("What should the group wear?",
         "City Cruises prints a casual dress code for its Signature Dinner Cruise. Circle Line's evening pages we checked do not print one. Clubs are different: use the dress-code table and the venue page before you go."),
        ("Where can the night go on land?",
         "Employees Only takes dinner reservations from 6pm to 11pm, and the bar is open until 4am. Magic Hour is 21+ at night, with walk-ins at the bar and no cover listed. House of Yes is 21+ and says to dress to express. Marquee lists Wednesday, Friday, and Saturday, 11pm to 4am. The short route is dinner at Employees Only, House of Yes, then Marquee. Read the venue page before you promise the group a yes at the door."),
        ("Will every bar take a bachelor party?",
         "No. The Back Room's checked page says bachelor and bachelorette parties are not allowed. The rooms on this route do not print that ban. They still set their own door rules."),
    ]
    if len(faqs) < 5 or len(faqs) > 6:
        raise SystemExit(f"bachelor FAQ count {len(faqs)}")
    route_slugs = ("employees-only", "magic-hour-rooftop", "house-of-yes", "marquee-new-york")
    cards = _venue_cards(H, vs, route_slugs)
    marquee = next(v for v in vs if v["slug"] == "marquee-new-york")
    mph = marquee["photo"]
    credit = f'<a href="{e(mph["page"])}" rel="noopener">{e(mph["credit"])}</a> · {e(mph["license"])}'
    media = H["picture"]("marquee-new-york", "Marquee nightclub in New York", "100vw", eager=True)
    short = _require_words(
        "bachelor",
        "NYC bachelor party ideas here are a harbor boat, a comedy room, or a checked club. "
        "Sip 'N Groove is Circle Line's 18+ DJ cruise from Pier 83. Comedy Cellar, Gotham, The Stand, and "
        "New York Comedy Club publish their own rooms. Covers and dress codes stay on the venue pages. "
        f"Checked {MONEY_CHECKED}.")
    quick = (
        _night_stop(vs, u, "employees-only", "Dinner"),
        _night_stop(vs, u, "house-of-yes", "Main event"),
        _night_stop(vs, u, "marquee-new-york", "Late"),
    )
    stops = (
        ("D", "Dinner", "Employees Only", u("/venues/employees-only.html")),
        ("B", "Bar", "Magic Hour", u("/venues/magic-hour-rooftop.html")),
        ("C", "Club", "House of Yes", u("/venues/house-of-yes.html")),
        ("L", "Late", "Marquee", u("/venues/marquee-new-york.html")),
    )
    tips = present.tip_row((
        ("Group",
         "Employees Only takes dinner reservations from 6pm to 11pm, then the bar is walk-in until 4am. Magic Hour has no cover listed and no fee to reserve, with a $30 no-show fee on the card. House of Yes sells tickets per event."),
        ("Cost",
         "This page has no bachelor package price. Bachelorette Night for 10 is the only per-person split, from listings checked October 18, 2026. With 6 people the bus and yacht on that page cost more per head, and a per-ticket cruise does not."),
        ("Booking",
         "Book the boat on the boat party page, and comedy on the clubs' own sites. Marquee is Wednesday, Friday, and Saturday, 11pm to 4am. Guides cited on its page say the door can turn a ticket holder away. The Back Room does not allow bachelor or bachelorette parties."),
    ))
    related = present.related_links((
        ("Boat party", u("/plans/nyc-boat-party.html")),
        ("Dinner cruises", u("/plans/nyc-dinner-cruises.html")),
        ("Bachelorette prices", u("/plans/bachelorette-night.html")),
        ("Birthday night", u("/plans/birthday-night.html")),
        ("Comedy clubs", u("/guides/nyc-comedy-clubs.html")),
        ("Dress codes", u("/guides/nyc-dress-codes.html")),
        ("Closing time", u("/guides/nyc-bar-closing-time.html")),
    ))
    body = present.guide_hero("NYC bachelor party ideas", "Guide · group night", MONEY_CHECKED,
                              ["Pier 83", "West Village", "Times Square", "Chelsea"], media) + f"""
<p class="credit">Photo: {credit}</p>
{present.sixty_block(present.answer_box(short), quick, "Bachelor night in three stops")}
{present.route_stops(stops, "Bachelor night from dinner to late")}
{present.jump_nav([("sixty", "60 seconds"), ("route", "Route"), ("stops", "Stops"), ("water", "On the water"), ("comedy", "Comedy"), ("vibe", "Vibe"), ("tips", "Tips"), ("book", "Book"), ("questions", "Questions"), ("related", "Related"), ("sources", "Sources")])}
<h2 id="stops">Stops on the route</h2>
<p class="lede">Dinner, a rooftop bar, a club, then late. These rooms are not a walking route, and they are not a ranking. The boat and the comedy rooms are the other plans we could verify. They are linked below, because they are not venue pages on this site.</p>
<div class="vlist two posters">{cards}</div>
<h2 id="water">On the water</h2>
<p>Sip 'N Groove is Circle Line's 18+ DJ cruise from Pier 83, and City Cruises runs a 2.5-hour dinner with a DJ from Pier 61. Read <a href="{u('/plans/nyc-boat-party.html')}">NYC boat party</a> and <a href="{u('/plans/nyc-dinner-cruises.html')}">dinner and sunset cruises</a>. We are not printing a ticket price.</p>
<h2 id="comedy">Comedy</h2>
<p>A show is a simpler group plan than a club door. Addresses, Comedy Cellar's published prices, and any comedy row in the events feed are on <a href="{u('/guides/nyc-comedy-clubs.html')}">NYC comedy clubs</a>.</p>
{present.vibe_row(vibe)}
{tips}
{present.poster_row(book, "Book a piece of the night", "More Viator listings, separate from the checked pages and the three cards above. The sidewalk photo is not a tour. " + affiliates.NOTE, u("/affiliate-disclosure.html"), "book")}
{present.faq_html(faqs)}
{related}
<h2 id="sources">Sources</h2>
<p class="small">Checked {MONEY_CHECKED}. Club door facts stay on the venue pages, which name their own sources.</p>
<ol class="sources">
<li>Circle Line evening cruises: <a href="https://www.circleline.com/about/nyc-cruise-guide/NYC-Sunset-and-Night-Cruises-Compared" rel="nofollow noopener">Sunset and night cruises compared</a></li>
<li>City Cruises Signature Dinner Cruise: <a href="https://citycruises.com/tickets/new-york-city/new-york-signature-dinner-cruise" rel="nofollow noopener">Signature Dinner Cruise</a></li>
<li>Comedy Cellar: <a href="https://www.comedycellar.com/" rel="nofollow noopener">showtimes and prices</a> and <a href="https://www.comedycellar.com/contact-us/" rel="nofollow noopener">entrances</a></li>
<li>Gotham Comedy Club: <a href="https://gothamcomedyclub.com/" rel="nofollow noopener">Gotham Comedy Club</a></li>
<li>The Stand: <a href="https://www.thestandnyc.com/" rel="nofollow noopener">The Stand</a></li>
<li>New York Comedy Club: <a href="https://www.newyorkcomedyclub.com/" rel="nofollow noopener">New York Comedy Club</a></li>
</ol>"""
    btns = (f'<a class="btn primary" href="{u("/plans/nyc-boat-party.html")}">Boat party</a>'
            f'<a class="btn quiet" href="{u("/guides/nyc-comedy-clubs.html")}">Comedy clubs</a>')
    disclose = f"Affiliate links are labeled. We did not invent a bachelor package price. Facts checked {MONEY_CHECKED}."
    _money_page(page, write, path,
                "NYC Bachelor Party Ideas 2026 | NY Nightlife",
                "NYC bachelor party ideas we could verify: an 18+ DJ cruise from Pier 83, comedy clubs, and nightclubs with checked door facts. No package price.",
                body + actions(btns, disclose), faqs,
                "NYC bachelor party ideas",
                body_class="tall-bar plan-night")
    return path, MONEY_CHECKED


def birthday_night(page, write, u, actions, H, vs):
    """Birthday night ideas from operator pages and venue facts already on this site.

    No birthday package price. The only per-person split stays on the bachelorette page.
    """
    import events as evmod
    import present
    path = "/plans/birthday-night.html"
    photos = {
        "dinner-cruise": ("pier-16-seaport", PIER16_ALT),
        "comedy": ("comedy-cellar", "Comedy Cellar"),
        "bar-crawls": ("employees-only", "Employees Only"),
        "rooftop-speakeasy": ("magic-hour-rooftop", "The Moxy Times Square, home of Magic Hour"),
    }
    book = _offer_posters(
        ("dinner-cruise", "comedy", "bar-crawls", "rooftop-speakeasy"),
        "nynightlife-birthday-night", "birthday-night", photos)
    book += _offer_posters(
        affiliates.KLOOK_HARBOR, "nynightlife-birthday-night", "klook:birthday-night",
        {"harbor-lights": ("circle-line-pier-83", PIER83_ALT)}, partner="klook")
    faqs = [
        ("What are NYC birthday party ideas for adults that you actually checked?",
         "A harbor boat, a comedy room, a speakeasy crawl, or a rooftop and then a checked club. Circle Line's comparison says Sip 'N Groove fits birthdays. It is an 18+ DJ cruise from Pier 83. City Cruises runs a 2.5-hour dinner with a DJ from Pier 61. This page does not sell a package or a price."),
        ("Is a dinner cruise a birthday dinner?",
         "A dinner cruise is a boat ticket, not a restaurant reservation. City Cruises' Signature Dinner Cruise is 2.5 hours from Pier 61, with a dinner buffet, a live DJ, and a casual dress code. Beauty & Essex is a Lower East Side lounge that takes OpenTable parties up to 14 and is closed Mondays. We are not printing a dinner-cruise price."),
        ("Where do the per-person prices live?",
         "The only per-person split on this site is Bachelorette Night for a group of 10, checked October 18, 2026. With 6 people the bus and yacht on that page cost more per head. This birthday page does not repeat those listing prices."),
        ("Can a birthday group book a speakeasy?",
         "It depends on the room. Please Don't Tell says to book on Resy, and those reservations fill fast. Attaboy takes OpenTable parties of 6 and under. Death & Co takes parties up to 8 and has no standing room. Employees Only takes dinner reservations from 6pm to 11pm, and the bar is walk-in. The Back Room's page says bachelor and bachelorette parties are not allowed. It does not mention birthday parties."),
        ("What should the group wear, and how late can the night go?",
         "Dress is on each venue page and in the dress-code guide. Magic Hour says fun, casual, no athletic wear. Ophelia says smart casual. Marquee does not publish a dress code and lists Wednesday, Friday, and Saturday, 11pm to 4am. On-premises alcohol service in New York still stops at 4am. The closing-time guide cites that rule."),
        ("Can someone under 21 come to a birthday night?",
         "Most of these rooms are 21+ at night, and alcohol service is 21+. Westlight is all ages until 6pm and 21+ after. The Dead Rabbit allows under-21s in the Taproom before 9pm only with a parent or guardian, seated at a table. 230 Fifth allows under-21s with their own parent except Friday and Saturday after 7pm. Sip 'N Groove boards at 18+, and alcohol on board is still 21+."),
    ]
    if len(faqs) < 5 or len(faqs) > 6:
        raise SystemExit(f"birthday FAQ count {len(faqs)}")
    roof_slugs = ("beauty-and-essex", "230-fifth-rooftop", "magic-hour-rooftop", "marquee-new-york")
    comedy_slugs = ("death-and-co", "attaboy", "please-dont-tell")
    speak_slugs = ("please-dont-tell", "attaboy", "employees-only", "death-and-co")
    quiet_slugs = ("employees-only", "ophelia-lounge", "westlight", "the-dead-rabbit")
    roof_cards = _venue_cards(H, vs, roof_slugs)
    comedy_cards = _venue_cards(H, vs, comedy_slugs)
    speak_cards = _venue_cards(H, vs, speak_slugs)
    quiet_cards = _venue_cards(H, vs, quiet_slugs)
    snap = evmod.load_snapshot()
    now = evmod.local_now()
    tonight_rows, later_rows = present.split_events(snap.get("events") or [], now)
    feed_rows = (tonight_rows + later_rows)[:6]
    fetched = (snap.get("fetched_at") or "")[:10] or "unknown"
    feed_note = ("Rows are listings in the latest feed that have not already ended. "
                 "Ticketmaster links, when a row has one, are that event's page, with no affiliate tag. "
                 f"Feed checked {fetched}.")
    ph = HARBOR_PHOTO
    credit = f'<a href="{e(ph["page"])}" rel="noopener">{e(ph["credit"])}</a> · {e(ph["license"])}'
    media = H["picture"]("bachelorette-night", HARBOR_ALT, "100vw", eager=True)
    short = _require_words(
        "birthday",
        "NYC birthday party ideas here are a harbor boat, a comedy room, a speakeasy crawl, or a rooftop and a club. "
        "Sip 'N Groove is Circle Line's 18+ DJ cruise from Pier 83, and the operator says it fits birthdays. "
        f"No package price. Checked {MONEY_CHECKED}.")
    roof_stops = (
        ("D", "Dinner", "Beauty & Essex", u("/venues/beauty-and-essex.html")),
        ("R", "Rooftop", "230 Fifth", u("/venues/230-fifth-rooftop.html")),
        ("B", "Bar", "Magic Hour", u("/venues/magic-hour-rooftop.html")),
        ("L", "Late", "Marquee", u("/venues/marquee-new-york.html")),
    )
    comedy_stops = (
        ("D", "After", "Death & Co", u("/venues/death-and-co.html")),
        ("A", "Bar", "Attaboy", u("/venues/attaboy.html")),
        ("P", "Booth", "PDT", u("/venues/please-dont-tell.html")),
    )
    speak_stops = (
        ("P", "Booth", "PDT", u("/venues/please-dont-tell.html")),
        ("A", "First-come", "Attaboy", u("/venues/attaboy.html")),
        ("E", "Dinner", "Employees Only", u("/venues/employees-only.html")),
        ("D", "Drinks", "Death & Co", u("/venues/death-and-co.html")),
    )
    quiet_stops = (
        ("D", "Dinner", "Employees Only", u("/venues/employees-only.html")),
        ("O", "Lounge", "Ophelia", u("/venues/ophelia-lounge.html")),
        ("W", "View", "Westlight", u("/venues/westlight.html")),
        ("T", "Taproom", "Dead Rabbit", u("/venues/the-dead-rabbit.html")),
    )
    tips = present.tip_row((
        ("Group",
         "Beauty & Essex takes OpenTable parties up to 14, and 15 or more email the venue. Attaboy's reservations are parties of 6 and under. Death & Co takes parties up to 8. 230 Fifth takes reservations only for parties of 10 or more."),
        ("Cost",
         "This page has no birthday package price. Bachelorette Night for 10 is the only per-person split, from listings checked October 18, 2026. With 6 people the bus and yacht on that page cost more per head, and a per-ticket cruise does not. Beauty & Essex lists an optional $86 a person set menu, and the whole table has to join."),
        ("Booking",
         "Book the boat on the boat party page, and comedy on the clubs' own sites. Marquee is Wednesday, Friday, and Saturday, 11pm to 4am. Guides cited on its page say the door can turn a ticket holder away. The Back Room does not allow bachelor or bachelorette parties."),
    ))
    related = present.related_links((
        ("Dinner cruises", u("/plans/nyc-dinner-cruises.html")),
        ("Boat party", u("/plans/nyc-boat-party.html")),
        ("Comedy clubs", u("/guides/nyc-comedy-clubs.html")),
        ("Speakeasies", u("/guides/nyc-speakeasies.html")),
        ("Rooftop bars", u("/guides/nyc-rooftop-bars.html")),
        ("Dress codes", u("/guides/nyc-dress-codes.html")),
        ("Closing time", u("/guides/nyc-bar-closing-time.html")),
        ("Under 21", u("/guides/under-21-nyc-bars-clubs.html")),
        ("Tonight", u("/tonight/")),
        ("This weekend", u("/this-weekend/")),
        ("Bachelorette prices", u("/plans/bachelorette-night.html")),
        ("Bachelor party", u("/plans/bachelor-party.html")),
    ))
    body = present.guide_hero("NYC birthday party ideas", "Guide · group night", MONEY_CHECKED,
                              ["Pier 83", "Pier 61", "East Village", "Lower East Side"], media) + f"""
<p class="credit">Photo: {credit}</p>
{present.answer_box(short)}
{present.route_stops(roof_stops, "Birthday night from dinner to a club")}
{present.jump_nav([("route", "Route"), ("roof", "Rooftop"), ("boat", "Dinner cruise"), ("comedy", "Comedy"), ("speak", "Speakeasy"), ("quiet", "Low-key"), ("feed", "Ahead"), ("tips", "Tips"), ("book", "Book"), ("questions", "Questions")])}
<h2 id="roof">Rooftop, then a club</h2>
<p class="lede">Dinner, a rooftop that books parties of 10 or more, another rooftop bar, then a club. These rooms are not next door to each other, and this is not a ranking. The cards repeat the door facts already on each venue page.</p>
<div class="vlist two posters">{roof_cards}</div>
<p>Beauty &amp; Essex is closed Mondays, takes OpenTable parties up to 14, and asks for 24 hours' notice to cancel. 15 or more email the venue. It lists an optional $86 a person set menu, and the whole table has to join. 230 Fifth takes reservations only for parties of 10 or more, and lists a cover of $15 on Friday and $20 on Saturday from 8pm. It is 21+ Friday and Saturday after 7pm. At other times, under-21s are allowed with their own parent. Magic Hour is 21+ at night, with walk-ins at the bar, no cover listed, and a $30 no-show fee on a reserved card. Dress there is fun and casual, with no athletic wear. Marquee lists Wednesday, Friday, and Saturday, 11pm to 4am. It is 21+. Guides cited on its page say the door can turn a ticket holder away. <a href="{u('/venues/house-of-yes.html')}">House of Yes</a> is another checked club: 21+, and it says to dress to express. <a href="{u('/guides/nyc-rooftop-bars.html')}">Rooftop bars</a> and <a href="{u('/guides/nyc-dress-codes.html')}">dress codes</a> have the rest.</p>
<h2 id="boat">Dinner cruise and boat night</h2>
<p>Sip 'N Groove is Circle Line's 18+ DJ cruise from Pier 83, with a live DJ and a full bar. Circle Line's comparison of its evening cruises says that sailing fits birthdays, bachelorette weekends, and groups of friends. It does not list a clock time or a dress code. Alcohol service is still 21+ in New York. Boarding age is the 18+ rule printed for this sailing.</p>
<p>City Cruises' Signature Dinner Cruise is 2.5 hours from Pier 61, Chelsea Piers. The operator's page lists a dinner buffet, a live DJ, a casual dress code, and a table for the party. The page shows a starting price that changes with the date, so this guide does not print a number. Read <a href="{u('/plans/nyc-boat-party.html')}">NYC boat party</a> and <a href="{u('/plans/nyc-dinner-cruises.html')}">dinner and sunset cruises</a>.</p>
<h2 id="comedy">Comedy show night</h2>
<p>A show is a simpler group plan than a club door. Addresses, Comedy Cellar's published prices, and any comedy row in the events feed are on <a href="{u('/guides/nyc-comedy-clubs.html')}">NYC comedy clubs</a>. The rooms below are checked bars near those clubs. They are not comedy venues.</p>
{present.route_stops(comedy_stops, "Bars after a comedy show", "comedy-line", "After the show, stop by stop")}
<div class="vlist two posters">{comedy_cards}</div>
<h2 id="speak">Speakeasy crawl</h2>
<p>Please Don't Tell is the phone booth inside Crif Dogs, and it says to book on Resy. The Back Room's site describes a speakeasy through an alleyway, and it takes walk-ins and reservations. Attaboy takes limited reservations for parties of 6 and under, and everyone else is first-come, first-served. Its visit page does not describe the door. Employees Only and Death &amp; Co are walk-in cocktail bars. Death &amp; Co takes parties up to 8 and has no standing room. <a href="{u('/venues/the-back-room.html')}">The Back Room</a>'s page says bachelor and bachelorette parties are not allowed. It does not mention birthday parties, so it is not a stop on this route. The full door list is <a href="{u('/guides/nyc-speakeasies.html')}">NYC speakeasies</a>.</p>
{present.route_stops(speak_stops, "Speakeasy crawl", "speak-line", "Speakeasy crawl, stop by stop")}
<div class="vlist two posters">{speak_cards}</div>
<h2 id="quiet">Low-key, beyond the club</h2>
<p>A smaller night skips the club door. Employees Only takes dinner reservations from 6pm to 11pm, then the bar is walk-in until 4am. Ophelia says smart casual and closes earlier than a club: Sunday to Wednesday 5pm to 11pm, Thursday 5pm to midnight, Friday and Saturday 5pm to 2am. Westlight is all ages until 6pm and 21+ after, and its Friday hours end at 1am. The Dead Rabbit allows under-21s in the Taproom before 9pm only with a parent or guardian, seated at a table. The Parlor is 21+. These rooms are not a walking route. <a href="{u('/guides/under-21-nyc-bars-clubs.html')}">Under 21</a> and <a href="{u('/guides/nyc-bar-closing-time.html')}">the 4am rule</a> are the limits that still apply. <a href="{u('/this-weekend/')}">This weekend</a> is the feed for Friday through Sunday.</p>
{present.route_stops(quiet_stops, "Low-key birthday night", "quiet-line", "Low-key, stop by stop")}
<div class="vlist two posters">{quiet_cards}</div>
<div id="feed">
{present.events_html(feed_rows, "What's still ahead", feed_note, "No upcoming listing is in the latest feed. That means the feed did not include one, not that the night is empty.")}
</div>
<p><a href="{u('/tonight/')}">Tonight</a> is the rest of the feed.</p>
{tips}
{present.poster_row(book, "Book a piece of the night", "Viator searches for a dinner cruise, comedy tickets, a bar crawl, and a rooftop or speakeasy tour, plus Circle Line Harbor Lights on Klook. Separate from the checked pages above. The pier photo is Pier 16, not the dinner boat. The rooftop photo is the Moxy Times Square building, not the roof. The comedy photo is the Comedy Cellar building. " + affiliates.NOTE, u("/affiliate-disclosure.html"), "book")}
{present.faq_html(faqs)}
{related}
<h2 id="sources">Sources</h2>
<p class="small">Boat facts checked {MONEY_CHECKED}. Comedy rooms were written down the same day. Venue door facts stay on the venue pages, which name their own sources. Checked {MONEY_CHECKED}.</p>
<ol class="sources">
<li>Circle Line evening cruises: <a href="https://www.circleline.com/about/nyc-cruise-guide/NYC-Sunset-and-Night-Cruises-Compared" rel="nofollow noopener">Sunset and night cruises compared</a></li>
<li>City Cruises Signature Dinner Cruise: <a href="https://citycruises.com/tickets/new-york-city/new-york-signature-dinner-cruise" rel="nofollow noopener">Signature Dinner Cruise</a></li>
<li>Comedy Cellar: <a href="https://www.comedycellar.com/" rel="nofollow noopener">showtimes and prices</a></li>
<li>Gotham Comedy Club: <a href="https://gothamcomedyclub.com/" rel="nofollow noopener">Gotham Comedy Club</a></li>
<li>The Stand: <a href="https://www.thestandnyc.com/" rel="nofollow noopener">The Stand</a></li>
<li>New York Comedy Club: <a href="https://www.newyorkcomedyclub.com/" rel="nofollow noopener">New York Comedy Club</a></li>
</ol>"""
    btns = (f'<a class="btn primary" href="{u("/plans/nyc-boat-party.html")}">Boat party</a>'
            f'<a class="btn quiet" href="{u("/guides/nyc-comedy-clubs.html")}">Comedy clubs</a>')
    disclose = f"Affiliate links are labeled. We did not invent a birthday package price. Facts checked {MONEY_CHECKED}."
    schema = [
        {"@context": "https://schema.org", "@type": "Article",
         "headline": "NYC birthday party ideas",
         "dateModified": MONEY_CHECKED, "author": {"@type": "Person", "name": "Dan Herlehy"},
         "image": ph["url"]},
        present.faq_schema(faqs),
        present.item_list("NYC birthday night plans", [
            ("Dinner cruise and boat night", path + "#boat"),
            ("Comedy show night", path + "#comedy"),
            ("Speakeasy crawl", path + "#speak"),
            ("Rooftop and club", path + "#roof"),
            ("Low-key night", path + "#quiet"),
        ]),
    ]
    title = "NYC Birthday Party Ideas 2026 | NY Nightlife"
    if len(title) > 60:
        raise SystemExit(f"title over 60 characters ({len(title)}): {title}")
    desc = ("Birthday night out in NYC for adults: a dinner cruise, a comedy show, a speakeasy crawl, "
            "or a rooftop and a club. No package price.")
    write(path, page(title, desc, path, body + actions(btns, disclose), schema, "tall-bar plan-night",
                     image="/img/og/birthday-night.jpg", img_alt="NYC birthday party ideas"))
    return path, MONEY_CHECKED


def comedy_clubs(page, write, u, actions, H, vs):
    """Comedy rooms from the clubs' own sites, plus comedy rows in the events feed."""
    import present
    path = "/guides/nyc-comedy-clubs.html"
    rows, fetched = _comedy_feed()
    note = ("Comedy rows are events in the latest feed whose category or title says comedy. "
            "Ticketmaster links are that event's page, with no affiliate tag. "
            f"Feed checked {fetched}.")
    book = affiliates.block(
        ("comedy",), "nynightlife-nyc-comedy-clubs", "nyc-comedy-clubs", u, "Book a comedy show",
        "Viator search, separate from the clubs above. " + affiliates.NOTE_ONE,
        heading_id="book")
    faqs = [
        ("Which comedy clubs did you verify?",
         "Comedy Cellar (117 MacDougal Street, plus Village Underground and Fat Black Pussycat at 130 West 3rd Street), Gotham Comedy Club at 208 West 23rd Street, The Stand at 116 East 16th Street and The Stand West at 407 West 15th Street, and New York Comedy Club at 241 East 24th Street, 85 East 4th Street, and 236 West 78th Street. This page does not rank them."),
        ("What does Comedy Cellar charge?",
         "On 2026-11-16 the Comedy Cellar homepage listed a two-item minimum per person (food, a drink, or a bottle of water). Friday and Saturday shows were $25, Thursday and Sunday shows $18, and Monday to Wednesday shows $15, with New Joke Night at $10 and Hot Soup Comedy at $20. Holidays and special events were $25. Check the homepage before you go."),
        ("Does The Stand have a drink minimum?",
         "The Stand's homepage says its cocktails do not come with a two-drink minimum. That is the club's line, not a price. The site lists hours of Monday to Thursday 12pm to 12am, Friday 12pm to 2am, Saturday 11am to 2am, and Sunday 11am to 12am."),
        ("Where are tonight's comedy shows?",
         "The list on this page is whatever the events feed marked as comedy, or titled as comedy, and that has not already ended. If it is empty, the feed did not include one. Lineups on the club sites change and are not copied here."),
    ]
    by = {v["slug"]: v for v in vs}
    nearby = "".join(
        H["poster"](by[slug], "")
        for slug in ("death-and-co", "attaboy", "please-dont-tell") if slug in by)
    rooms = (
        present.static_poster(
            "Comedy Cellar", "https://www.comedycellar.com/",
            [("Place", "117 MacDougal Street"), ("Price", "Fri and Sat $25"), ("Vibe", "Stand-up")],
            "Two-item minimum per person. Friday and Saturday shows were $25 on " + MONEY_CHECKED + ".",
            "C", external=True, photo="comedy-cellar")
        + present.static_poster(
            "Gotham Comedy Club", "https://gothamcomedyclub.com/",
            [("Place", "208 West 23rd Street"), ("Price", "Not published on the pages we opened"), ("Vibe", "Stand-up")],
            "208 West 23rd Street, between 7th and 8th Avenues. No cover or dress code on the pages we opened.",
            "G", external=True, photo="gotham-comedy-club")
        + present.static_poster(
            "The Stand", "https://www.thestandnyc.com/",
            [("Place", "East 16th Street and West 15th Street"), ("Hours", "Friday 12pm to 2am"), ("Vibe", "Stand-up")],
            "No two-drink minimum. Monday to Thursday 12pm to 12am, Friday 12pm to 2am, Saturday 11am to 2am, Sunday 11am to 12am.",
            "S", external=True, photo="the-stand-nyc")
        + present.static_poster(
            "New York Comedy Club", "https://www.newyorkcomedyclub.com/",
            [("Place", "Midtown, East Village, Upper West Side"), ("Vibe", "Stand-up")],
            "Three rooms: 241 East 24th Street, 85 East 4th Street, and 236 West 78th Street.",
            "N", external=True, photo="new-york-comedy-club")
    )
    body = present.guide_hero("NYC comedy clubs", "Guide · stand-up", MONEY_CHECKED,
                              ["MacDougal St", "West 23rd St", "East 16th St", "East 24th St"]) + f"""
{present.answer_box("Comedy Cellar, Gotham Comedy Club, The Stand, and New York Comedy Club all publish a New York room on their own sites. Comedy Cellar prints show prices and a two-item minimum. The Stand says it has no two-drink minimum. This page does not call any of them the best. Comedy events from the live feed are listed when the feed has them. Checked " + MONEY_CHECKED + ".")}
{present.jump_nav([("rooms", "The rooms"), ("cellar", "Comedy Cellar"), ("gotham", "Gotham"), ("stand", "The Stand"), ("nycc", "New York Comedy Club"), ("feed", "In the feed"), ("book", "Book"), ("questions", "Questions"), ("sources", "Sources")])}
<p class="lede">Four clubs, using only what their own sites said on {MONEY_CHECKED}. No ranking, and no copied lineup.</p>
<div class="vlist two posters" id="rooms">{rooms}</div>
<h2 id="cellar">Comedy Cellar</h2>
<p>The homepage is the price list. On {MONEY_CHECKED} it said every show has a two-item minimum per person, and that the item can be food, a drink, or a bottle of water. Friday and Saturday shows were $25. Thursday and Sunday shows were $18. Monday to Wednesday shows were $15, except New Joke Night at $10 and Hot Soup Comedy at $20. Holidays and special events were $25.</p>
<p>The contact page gives two entrances. 117 MacDougal Street is the Comedy Cellar and the Olive Tree Cafe. 130 West 3rd Street is the Village Underground and Fat Black Pussycat, which has a bar and a lounge. The phone on that page is 212-254-3480. It tells ticket holders to bring the QR code from the reservation email to the entrance named in that email.</p>
<h2 id="gotham">Gotham Comedy Club</h2>
<p>Gotham's site lists the club at 208 West 23rd Street, between 7th and 8th Avenues, New York, NY 10011, phone 212-367-9000. The same pages describe pub food, a liquor selection that includes 30 kinds of vodka, and a wine list. The schedule names the main room and The Vintage Lounge, including a Kids 'N Comedy show. It does not publish a cover or a dress code on the pages we opened, so those are omitted.</p>
<h2 id="stand">The Stand</h2>
<p>The Stand's site lists two rooms: 116 East 16th Street, New York, NY 10003 (212-677-2600) and The Stand West at 407 West 15th Street, New York, NY 10011. Under hours it lists Monday to Thursday 12pm–12am, Friday 12pm–2am, Saturday 11am–2am, and Sunday 11am–12am. The cocktails line says they do not need a two-drink minimum. The contact page points private-party questions to a private parties page. We did not copy that page's packages.</p>
<h2 id="nycc">New York Comedy Club</h2>
<p>New York Comedy Club's site lists three rooms and three phones: Midtown at 241 East 24th Street, New York, NY 10010, (212) 696-5233; East Village at 85 East 4th Street, New York, NY 10003, (212) 994-9828; Upper West Side at 236 West 78th Street, New York, NY 10024, (973) 222-7422. The homepage is a changing lineup, so this guide does not repeat the bill.</p>
<h2 id="feed">Comedy in the events feed</h2>
{present.events_html(rows, "Comedy coming up", note, "No upcoming comedy listing is in the latest feed. That means the feed did not include one, not that the clubs are dark.")}
<h2 id="around">Around the show</h2>
<p>These are checked bars and the rules that actually apply after you leave the club. They are not comedy venues. Death &amp; Co, Attaboy, and Please Don't Tell:</p>
<div class="vlist two posters">{nearby}</div>
<p><a href="{u('/guides/nyc-dress-codes.html')}">Dress codes</a>, <a href="{u('/guides/nyc-bar-closing-time.html')}">the 4am rule</a>, and <a href="{u('/guides/under-21-nyc-bars-clubs.html')}">under 21</a></p>
<p><a href="{u('/tonight/')}">Tonight</a> for the rest of the feed, and <a href="{u('/plans/bachelor-party.html')}">bachelor party ideas</a> or <a href="{u('/plans/birthday-night.html')}">a birthday night</a> if the show is the group's plan</p>
{book}
{present.faq_html(faqs)}
<h2 id="sources">Sources</h2>
<p class="small">Checked {MONEY_CHECKED}. Show bills on these sites change; the addresses and the Comedy Cellar price list are what we wrote down.</p>
<ol class="sources">
<li>Comedy Cellar showtimes and prices: <a href="https://www.comedycellar.com/" rel="nofollow noopener">comedycellar.com</a></li>
<li>Comedy Cellar entrances: <a href="https://www.comedycellar.com/contact-us/" rel="nofollow noopener">contact page</a></li>
<li>Gotham Comedy Club: <a href="https://gothamcomedyclub.com/" rel="nofollow noopener">gothamcomedyclub.com</a> and <a href="https://gothamcomedyclub.com/contact/" rel="nofollow noopener">contact</a></li>
<li>The Stand: <a href="https://www.thestandnyc.com/" rel="nofollow noopener">thestandnyc.com</a> and <a href="https://thestandnyc.com/contact-us" rel="nofollow noopener">contact</a></li>
<li>New York Comedy Club: <a href="https://www.newyorkcomedyclub.com/" rel="nofollow noopener">newyorkcomedyclub.com</a></li>
</ol>"""
    btns = (f'<a class="btn primary" href="#book">Comedy tickets</a>'
            f'<a class="btn quiet" href="{u("/tonight/")}">Tonight</a>')
    disclose = f"Affiliate links are labeled. Club prices are copied only where the club printed them. Facts checked {MONEY_CHECKED}."
    _money_page(page, write, path,
                "NYC comedy clubs | NY Nightlife",
                "Comedy Cellar, Gotham Comedy Club, The Stand, and New York Comedy Club from their own sites, plus comedy events in the live feed.",
                body + actions(btns, disclose), faqs,
                "NYC comedy clubs")
    return path, MONEY_CHECKED


def _field(v, key, field):
    """A checked fact plus the same chip the venue page uses. Empty stays empty."""
    f = v.get(key) or {}
    val = (f.get(field) or "").strip()
    if not val:
        return ""
    chip = {"likely": ' <span class="chip">1 source</span>',
            "unconfirmed": ' <span class="chip">unconfirmed</span>'}.get(f.get("status") or "", "")
    return e(val) + chip


def _pick(vs, slugs):
    by = {v["slug"]: v for v in vs}
    missing = [s for s in slugs if s not in by or by[s].get("status") == "closed"]
    if missing:
        raise SystemExit("guide is missing an open venue: " + ", ".join(missing))
    return [by[s] for s in slugs]


def _checked(venues):
    return max((v.get("checked") or "2026-10-18") for v in venues)


def _posters(H, venues, answer_fn):
    card = H.get("poster") or H["vcard"]
    cards = "".join(card(v, answer_fn(v)) for v in venues)
    return f'<div class="vlist two posters">{cards}</div>'


def _notes(venues):
    rows = [v for v in venues if (v.get("status_note") or "").strip()]
    if not rows:
        return ""
    bits = "".join(f'<p><b>{e(v["name"])}.</b> {e(v["status_note"])}</p>' for v in rows)
    return f'<div class="card">{bits}</div>'


_DOOR_MARKS = (
    ("phone booth", "Phone booth"),
    ("alley", "Alley"),
    ("unmarked", "Unmarked door"),
    ("buzzer", "Unmarked door"),
    ("gate", "Gate"),
    ("walk-in", "Walk-in"),
    ("walk-ins", "Walk-in"),
)
_WALK_IN = re.compile(
    r"walk-ins are (?:always )?welcome|are walk-in|first-come|first come",
    re.I,
)
_RESERVE = re.compile(r"reserv|\bbook\b", re.I)
_CLOSE_DAYS = (
    ("sun", "Sun"), ("mon", "Mon"), ("tue", "Tue"), ("wed", "Wed"),
    ("thu", "Thu"), ("fri", "Fri"), ("sat", "Sat"),
)
_DOOR_SHORT = {
    "please-dont-tell": "PDT",
    "the-back-room": "Back Room",
    "attaboy": "Attaboy",
    "employees-only": "Employees Only",
    "death-and-co": "Death & Co",
}


def _chip_html(status):
    return {"likely": ' <span class="chip">1 source</span>',
            "unconfirmed": ' <span class="chip">unconfirmed</span>'}.get(status or "", "")


def _fact_day(fact):
    day = ((fact or {}).get("checked") or "").strip()
    return day if re.fullmatch(r"\d{4}-\d{2}-\d{2}", day) else ""


def _recheck_day(venues):
    days = []
    for v in venues:
        for key in ("getting_in", "hours", "price"):
            day = _fact_day(v.get(key))
            if day:
                days.append(day)
    return max(days) if days else ""


def _door_label(value):
    low = (value or "").lower()
    for needle, label in _DOOR_MARKS:
        if needle in low:
            return label
    return ""


def _booking_label(value):
    text = value or ""
    walk = bool(_WALK_IN.search(text))
    reserve = bool(_RESERVE.search(text))
    if walk and reserve:
        return "Walk-in and reservation"
    if walk:
        return "Walk-in"
    if reserve:
        return "Reservation"
    return ""


def _glance_pair(fact, reader):
    """Shown text plus a chip status. No confirmed text becomes not published or unconfirmed."""
    fact = fact or {}
    value = (fact.get("value") or "").strip()
    status = fact.get("status") or ""
    if status not in ("confirmed", "likely"):
        if value or status == "unconfirmed":
            return "unconfirmed", ""
        return "not published", ""
    shown = reader(value)
    if not shown:
        return "not published", ""
    return shown, ("likely" if status == "likely" else "")


def _close_phrase(week):
    import extras
    groups = []
    for key, label in _CLOSE_DAYS:
        span = (week or {}).get(key)
        token = None
        if span and "-" in str(span):
            token = str(span).split("-", 1)[1]
        if groups and groups[-1][0] == token:
            groups[-1][1].append(label)
        else:
            groups.append([token, [label]])
    if len(groups) == 1 and groups[0][0]:
        return extras._t(groups[0][0]) + " daily"
    parts = []
    for token, days in groups:
        when = days[0] if len(days) == 1 else f"{days[0]}–{days[-1]}"
        clock = "not published" if not token else extras._t(token)
        parts.append(f"{clock} {when}")
    return " · ".join(parts)


def _door_cell(v):
    return _glance_pair(v.get("getting_in"), _door_label)


def _booking_cell(v):
    return _glance_pair(v.get("getting_in"), _booking_label)


def _closes_cell(v):
    hours = v.get("hours") or {}
    status = hours.get("status") or ""
    week = hours.get("week") or {}
    if status not in ("confirmed", "likely"):
        if week or (hours.get("value") or "").strip() or status == "unconfirmed":
            return "unconfirmed", ""
        return "not published", ""
    if hours.get("kind") != "fixed" or not week:
        return "not published", ""
    phrase = _close_phrase(week)
    if not phrase:
        return "not published", ""
    return phrase, ("likely" if status == "likely" else "")


def _price_cell(v):
    def reader(value):
        if re.search(r"aren['’]t published|not published|no price", value, re.I):
            return ""
        head = re.split(r"[;(]", value, maxsplit=1)[0].strip()
        if "$" not in head and not re.search(r"\d", head):
            return ""
        return head
    return _glance_pair(v.get("price"), reader)


def _glance_table(venues, u):
    rows = []
    for v in venues:
        door, door_st = _door_cell(v)
        book, book_st = _booking_cell(v)
        closes, close_st = _closes_cell(v)
        price, price_st = _price_cell(v)
        hood = (v.get("neighborhood") or "").strip() or "not published"
        rows.append(
            "<tr>"
            f'<td data-label="Venue"><a href="{u("/venues/" + v["slug"] + ".html")}">{e(v["name"])}</a></td>'
            f'<td data-label="Neighborhood">{e(hood)}</td>'
            f'<td data-label="The door">{e(door)}{_chip_html(door_st)}</td>'
            f'<td data-label="Booking">{e(book)}{_chip_html(book_st)}</td>'
            f'<td data-label="Closes">{e(closes)}{_chip_html(close_st)}</td>'
            f'<td data-label="Price">{e(price)}{_chip_html(price_st)}</td>'
            "</tr>"
        )
    return (
        '<h2 id="glance">At a glance</h2>'
        '<p class="small">One row per room already on this page, read from its venue file. '
        'Not published means that file has no confirmed fact. Unconfirmed means the sources do not settle it.</p>'
        '<div class="scroll-x"><table class="compare door-compare"><thead><tr>'
        "<th>Venue</th><th>Neighborhood</th><th>The door</th><th>Booking</th><th>Closes</th><th>Price</th>"
        f"</tr></thead><tbody>{''.join(rows)}</tbody></table></div>"
    )


def _door_route(venues, u):
    import present
    stops = []
    for v in venues:
        label, _status = _door_cell(v)
        letter = label[:1].upper() if label[:1].isalpha() else "–"
        stops.append((
            letter, label, _DOOR_SHORT.get(v["slug"], v["name"]),
            u(f"/venues/{v['slug']}.html"),
        ))
    return present.route_stops(
        stops, "Door types on this page", "doors", "The door route",
        "Each stop is the door type in that room's checked getting-in line. "
        "Not published means the venue page did not describe the door. This is not a walking map.",
        "route is-doors",
    )


def _walkin_line(v):
    gi = v.get("getting_in") or {}
    val = (gi.get("value") or "").strip()
    name = v["name"]
    if gi.get("status") != "confirmed" or not val:
        return f"{name} is unconfirmed."
    if re.search(r"walk-in", val, re.I):
        return f"{name} describes a walk-in."
    if _WALK_IN.search(val):
        return f"{name} says first-come, first-served for people without a reservation."
    if _RESERVE.search(val):
        return f"{name} says to reserve, and does not say walk-ins are welcome."
    return f"{name} does not publish a walk-in line."


def speakeasies(page, write, u, actions, H, vs):
    """Hidden-door facts copied from venue pages. No venue is called a speakeasy unless the door fact says so."""
    import present
    order = ("please-dont-tell", "the-back-room", "attaboy", "employees-only", "death-and-co")
    venues = _pick(vs, order)
    checked = _checked(venues)
    recheck = _recheck_day(venues) or checked
    path = "/guides/nyc-speakeasies.html"

    def answer(v):
        # Hours sit on the poster facts. This line is the door, which is the guide's point.
        return _field(v, "getting_in", "value")

    pdt = next(v for v in venues if v["slug"] == "please-dont-tell")
    pdt_in = pdt.get("getting_in") or {}
    pdt_how = (pdt_in.get("value") or "").strip()
    if pdt_in.get("status") == "confirmed" and pdt_how:
        pdt_faq = pdt_how
    else:
        pdt_faq = "The getting-in line is unconfirmed. Read the venue page before you go."
    book_bits = []
    close_bits = []
    for v in venues:
        label, _st = _booking_cell(v)
        book_bits.append(f"{v['name']}: {label}")
        text, _st = _closes_cell(v)
        if text in ("unconfirmed", "not published"):
            close_bits.append(f"{v['name']}: {text}")
        else:
            close_bits.append(f"{v['name']} closes {text}")
    book = affiliates.block(
        affiliates.SPEAKEASY_GUIDE, "nynightlife-nyc-speakeasies", "nyc-speakeasies", u,
        "Book a tour",
        "Viator search, separate from the bars above. " + affiliates.NOTE,
        heading_id="book")
    faqs = [
        ("How do you get into PDT?", pdt_faq),
        ("Which NYC speakeasies take walk-ins?",
         "From the checked getting-in lines. " + " ".join(_walkin_line(v) for v in venues)),
        ("Which doors are actually hidden?",
         "Please Don't Tell's site says you enter through the phone booth inside Crif Dogs. "
         "The Back Room's site describes the entrance as a speakeasy through an alleyway. "
         "Haute Living (2026-07-19) says that gate reads Lower East Side Toy Company. The venue page does not print that name, so it is one source. "
         "Attaboy's Visit Us page does not describe the door. A 2020-01-16 NYC Tourism article says to ring a buzzer labeled AB 134, and that article also says there are no reservations, which the venue page no longer says. "
         f"OpenTable did not load on {recheck}, so the AB 134 line stays unconfirmed. "
         "Employees Only and Death & Co describe walk-in service. Their pages do not describe a hidden door."),
        ("Is Mr. Purple a speakeasy?",
         "No. Mr. Purple's checked type is rooftop bar. Its getting-in line names SpeakeasyGo as the events booking page. This site does not treat that ticketing link as a speakeasy. The rooftop guide has the door facts."),
        ("Do these bars take reservations?",
         "The booking column is the checked getting-in line, shortened. " + ". ".join(book_bits) + "."),
        ("What time do they close?",
         ". ".join(close_bits) + ". Closes are read from checked weekly hours. State law still stops on-premises alcohol sales at 4am. Holiday hours can differ. Confirm on the venue page before you go."),
    ]
    short = (
        "Please Don't Tell is entered through the phone booth inside Crif Dogs, and its site says to book on Resy. "
        "The Back Room describes the entrance as a speakeasy through an alleyway and takes walk-ins and reservations. "
        "Attaboy takes limited reservations for parties of 6 and under and is otherwise first-come; its visit page does not describe the door. "
        "Employees Only and Death & Co are walk-in cocktail bars. "
        "Mr. Purple is a rooftop bar, so it is not listed here. "
        f"Door and booking were rechecked {recheck}."
    )
    body = present.guide_hero("NYC speakeasies", f"Guide · doors rechecked {recheck}", checked, present.place_chips(venues)) + f"""
<p class="lede">Hidden doors the venue sites still describe, then the walk-in cocktail bars on the same list. Mr. Purple is a rooftop, so it is not here. Nothing on this page is a ranking.</p>
{present.answer_box(short)}
{present.jump_nav([("glance", "At a glance"), ("doors", "Door route"), ("book", "Book a tour"), ("line", "The night"), ("rooms", "The rooms"), ("questions", "Questions"), ("sources", "Sources")])}
{_glance_table(venues, u)}
{_door_route(venues, u)}
<p class="small">The Back Room alley is the venue's own description. Haute Living (2026-07-19) says the gate reads Lower East Side Toy Company.{_chip_html("likely")} Attaboy's visit page does not describe the door. The AB 134 buzzer line stays unconfirmed{_chip_html("unconfirmed")}: a 2020-01-16 NYC Tourism article still says it, and that article also says there are no reservations, which the venue no longer says. OpenTable did not load on {e(recheck)}. Please Don't Tell does not publish hours on its site, so that close stays unconfirmed.</p>
{book}
{present.route_html()}
<h2 id="rooms">The rooms</h2>
<p class="small">Getting in, then hours. Both lines are copied from the venue page. Dress, age, cover, and the source links stay on that page.</p>
{_posters(H, venues, answer)}
<p>Mr. Purple is a rooftop bar in the checked data, not a hidden-door room. It is on the <a href="{u('/guides/nyc-rooftop-bars.html')}">rooftop guide</a>. <a href="{u('/venues/mr-purple.html')}">Mr. Purple door facts</a>.</p>
<p>The same checked set, for a different question: <a href="{u('/guides/nyc-dress-codes.html')}">dress codes</a>, <a href="{u('/guides/nyc-bar-closing-time.html')}">the 4am rule</a>, <a href="{u('/tonight/')}">tonight</a>, and <a href="{u('/this-weekend/')}">this weekend</a>.</p>
{present.faq_html(faqs)}
<h2 id="sources">Sources</h2>
<p class="small">Door and booking rechecked {recheck} on each venue's own site, for the lines that site published. Please Don't Tell's hours stay on the earlier unconfirmed check because the official site still does not publish them. Attaboy's OpenTable page did not load, so the AB 134 door line was not confirmed. Other facts on the venue pages keep their earlier dates. We did not add a door, a price, or a ranking that those pages do not already state.</p>"""
    btns = (f'<a class="btn primary" href="#book">See tours</a>'
            f'<a class="btn quiet" href="{u("/guides/nyc-rooftop-bars.html")}">Rooftop bars</a>')
    items = present.item_list(
        "NYC speakeasies",
        [(v["name"], f"/venues/{v['slug']}.html") for v in venues],
    )
    _money_page(page, write, path,
                "NYC speakeasies | NY Nightlife",
                "Please Don't Tell's phone booth, The Back Room's alley, and the walk-in lines beside them. Door and booking rechecked on the venue sites.",
                body + actions(btns, f"Affiliate links are labeled. Door and booking rechecked {recheck}."),
                faqs, "NYC speakeasies", checked=checked, extra_schema=[items])
    return path, checked


def rooftop_bars(page, write, u, actions, H, vs):
    """Every open rooftop in the venue data, plus Le Bain, which is a club with a rooftop tag."""
    import present
    order = ("230-fifth-rooftop", "harriets-rooftop", "le-bain", "magic-hour-rooftop", "mr-purple",
             "ophelia-lounge", "phd-rooftop-lounge", "somewhere-nowhere", "westlight")
    venues = _pick(vs, order)
    checked = _checked(venues)
    path = "/guides/nyc-rooftop-bars.html"

    def answer(v):
        # Hours, including a weather note, are on the poster. Dress stays as the line under them.
        dress = _field(v, "dress", "answer")
        return ("Dress: " + dress) if dress else ""

    book = affiliates.block(
        affiliates.ROOFTOP_GUIDE, "nynightlife-nyc-rooftop-bars", "nyc-rooftop-bars", u,
        "Book a rooftop tour",
        "Viator search, separate from the rooftops above. " + affiliates.NOTE,
        heading_id="book")
    faqs = [
        ("Which rooftop bars did you check?",
         "230 Fifth, Harriet's Rooftop, Le Bain, Magic Hour, Mr. Purple, Ophelia Lounge, PHD Rooftop Lounge, Somewhere Nowhere, and Westlight. Le Bain is filed as a club with a rooftop tag. The others are rooftop bars. This page does not rank them."),
        ("Is there a cover?",
         "It is not one number. 230 Fifth publishes $15 on Friday and $20 on Saturday from 8pm, checked " + checked + ". Le Bain lists no cover for the standing room and a minimum on tables. PHD's cover is unconfirmed. The other pages say none listed, a table minimum, or that a ticket price is not published. Read the venue page."),
        ("What if the weather is bad?",
         "Harriet's hours say the rooftop opens weather permitting. We do not have a weather rule for the others. 230 Fifth's hours are unconfirmed and say Friday has no published closing time."),
        ("Are they 21+?",
         "Not all of them, and not all night. 230 Fifth is 21+ Friday and Saturday after 7pm. Westlight is all ages until 6pm and 21+ after. Magic Hour is 21+ except weekend brunch. Several pages publish no age. The age line on the venue page is the one we checked."),
    ]
    body = present.guide_hero("NYC rooftop bars", f"Guide · checked {checked}", checked, present.place_chips(venues)) + f"""
<p class="lede">The rooftop bars in the checked set, plus Le Bain. Hours and dress on each card are copied from that venue's page. This is not a best-of list.</p>
{present.answer_box("Nine checked places are rooftops: 230 Fifth, Harriet's Rooftop, Le Bain, Magic Hour, Mr. Purple, Ophelia Lounge, PHD Rooftop Lounge, Somewhere Nowhere, and Westlight. Le Bain is a club with a rooftop tag. The others are rooftop bars. Hours and dress on the cards are copied from those pages. This is not a ranking. Checked " + checked + ".")}
{present.jump_nav([("line", "The night"), ("roofs", "The rooftops"), ("book", "Book a tour"), ("questions", "Questions"), ("sources", "Sources")])}
{present.route_html()}
<h2 id="roofs">The rooftops</h2>
<p class="small">Hours, then dress. A chip means the venue page did not confirm that line. Age, cover, and sources stay on the venue page.</p>
{_posters(H, venues, answer)}
{_notes(venues)}
<p>Hidden doors, separate from rooftops: <a href="{u('/guides/nyc-speakeasies.html')}">NYC speakeasies</a>. Also <a href="{u('/guides/nyc-dress-codes.html')}">dress codes</a>, <a href="{u('/tonight/')}">tonight</a>, and <a href="{u('/this-weekend/')}">this weekend</a>.</p>
{book}
{present.faq_html(faqs)}
<h2 id="sources">Sources</h2>
<p class="small">Venue facts checked {checked}. Each venue page lists the links behind the lines above.</p>"""
    btns = (f'<a class="btn primary" href="#book">See tours</a>'
            f'<a class="btn quiet" href="{u("/guides/nyc-speakeasies.html")}">Speakeasies</a>')
    _money_page(page, write, path,
                "NYC rooftop bars | NY Nightlife",
                "NYC rooftop bars we have checked: hours and dress for 230 Fifth, Westlight, Magic Hour, PHD, Harriet's, Le Bain, and the others.",
                body + actions(btns, f"Affiliate links are labeled. Rooftop facts checked {checked}."),
                faqs, "NYC rooftop bars", checked=checked)
    return path, checked


NYE_CHECKED = "2026-11-19"
LAW_106 = "https://www.nysenate.gov/legislation/laws/ABC/106"
SLA_HOURS = "https://sla.ny.gov/county-closing-hours"
TSQ_FAQ = "https://www.timessquarenyc.org/nye/nye-faq"
MOME_NYE = "https://www.nyc.gov/site/mome/press-card/press-card-nye-2027.page"
CIRCLE_NYE = "https://www.circleline.com/nyc-new-years-eve-cruises"


def new_years_eve(page, write, u, actions, H, vs):
    """NYE 2026 from pages opened on NYE_CHECKED, plus venue facts already in the repo. No prices."""
    import present
    _pick(vs, ("magic-hour-rooftop", "phd-rooftop-lounge", "employees-only"))
    path = "/guides/nyc-new-years-eve.html"
    book = affiliates.block(
        affiliates.NYE_GUIDE, "nynightlife-nyc-new-years-eve", "nyc-new-years-eve", u,
        "Book an NYE cruise or tour",
        "Viator search, separate from the operator pages above. " + affiliates.NOTE,
        heading_id="book")
    book += affiliates.klook_block(
        affiliates.KLOOK_AHEAD, "klook:nyc-new-years-eve", u, "Book ahead",
        "Klook listings for a New York visit, separate from the operator pages above. This page does not copy a price from them. " + affiliates.NOTE,
        heading_id="book-ahead")
    faqs = [
        ("When is New Year's Eve 2026?",
         "Thursday, December 31, 2026. New York City's Mayor's Office of Media and Entertainment dates the 2027 Times Square ball drop that day. The Times Square Alliance FAQ, checked the same day as this page, calls the season New Year's Eve 2027."),
        ("What time is the ball drop?",
         "The Times Square Alliance FAQ says the celebration begins shortly before 6:00pm EST, the ball is raised at about 6:00pm EST, and at 11:59pm EST it starts a 60-second descent from the flagpole at One Times Square. Viewing areas open at 3pm, first come, first served, with no ticket. The same FAQ also tells people to watch a webcast at 6pm on December 31 and calls that stream the NYE 2026 celebration."),
        ("What time do NYC bars close on New Year's Eve?",
         "4am, according to the closing-time guide on this site. That guide cites New York ABC Law section 106(5): no on-premises alcohol sales from 4am to 8am, and no drinking on the premises more than half an hour after 4am. The guide's citation does not describe a New Year's Eve exception. December 31, 2026 is a Thursday, so the Sunday-morning rule in that section is not the one in effect that night. Many venues close earlier. Weekly hours on a venue page are not an NYE schedule."),
        ("How much is an NYE cruise?",
         "Circle Line's New Year's Eve page does not print a price, and this guide does not invent one. The page describes two Pier 83 sailings for ringing in 2027 and does not print a calendar date. Read the operator's listing. Viator links below are a separate search. Klook cards below are separate labeled booking links, and this page does not copy a price from them."),
    ]
    body = present.guide_hero("New Year's Eve 2026", f"Guide · official pages checked {NYE_CHECKED}", NYE_CHECKED,
                              ["Times Square", "Midtown", "Pier 83"]) + f"""
<p class="lede">The ball drop, two cruises, and the 4am rule. Only what an official page or a checked venue page actually says. No prices.</p>
<p>The weeks before this, from Thanksgiving through New Year's Day, are on <a href="{u('/guides/nyc-holiday-nights.html')}">holiday nights 2026</a>.</p>
{present.answer_box("New Year's Eve 2026 is Thursday, December 31. New York City dates the Times Square ball drop that night. The Alliance FAQ says the ball goes up around 6:00pm EST and starts a 60-second descent at 11:59pm EST, and that the outdoor viewing areas open at 3pm with no ticket. On-premises alcohol sales still stop at 4am. This page does not publish a cruise or party price. Official pages checked " + NYE_CHECKED + ".")}
{present.jump_nav([("line", "The night"), ("ball", "Ball drop"), ("cruises", "Cruises"), ("parties", "Parties and bars"), ("close", "4am"), ("book", "Book"), ("book-ahead", "Book ahead"), ("questions", "Questions"), ("sources", "Sources")])}
{present.route_html()}
<h2 id="ball">Times Square ball drop</h2>
<p>New York City's <a href="{MOME_NYE}" rel="nofollow noopener">press-card page</a> titles the event the 2027 New Year's Eve ball drop and dates it Thursday, Dec. 31, 2026. That page is about press credentials, not about public viewing.</p>
<p>The <a href="{TSQ_FAQ}" rel="nofollow noopener">Times Square Alliance FAQ</a>, checked {NYE_CHECKED}, opens with New Year's Eve 2027. It says the ball descends from a flagpole at the top of One Times Square, best seen along Broadway from 43rd Street to 50th Street and along Seventh Avenue as far north as 59th Street. The celebration begins shortly before 6:00pm EST. At about 6:00pm EST the ball is raised. At 11:59pm EST it makes a 60-second descent. Viewing areas open at 3pm on a first-come, first-served basis. The FAQ says no ticket is needed and that no public viewing space is for sale. Access points it lists: 45th, 49th, 52nd, and 56th Streets, from 6th Avenue and from 8th Avenue.</p>
<p>The same FAQ says all bags are searched. It says backpacks, large bags, umbrellas, lawn chairs, alcohol, drones, and weapons are not permitted, and that there are no portable restrooms in Times Square during the celebration. The designated viewing area for people with disabilities is at 44th Street and Broadway, reached from the southwest corner of 44th Street and 6th Avenue.</p>
<p>One line on that FAQ does not match the heading. It says to join the webcast at 6pm on December 31 for the NYE 2026 celebration. The City page above dates the drop December 31, 2026. Read the Alliance page again before you go. This guide does not copy the performer list on the FAQ. The FAQ does not date that list to December 31, 2026.</p>
<p>The FAQ also says Notify NYC takes the keyword NEWYEARSEVE at 692692 for weather and street alerts. It says message and data rates may apply.</p>
<h2 id="cruises">Cruises</h2>
<p><a href="{CIRCLE_NYE}" rel="nofollow noopener">Circle Line's New Year's Eve page</a>, checked {NYE_CHECKED}, describes two sailings for ringing in 2027. Both board at Pier 83, Midtown, 83 North River Piers, New York, NY 10036, at 9:00pm, and run 10:00pm to 1:00am. The dinner cruise is all ages and lists a buffet, an open bar, a dessert display, a live DJ, a champagne toast, and fireworks views. The party cruise is 21+ and lists a live DJ, an open standard bar, passed appetizers, a champagne toast at midnight, and fireworks views near the Statue of Liberty. That page does not print a calendar date or a ticket price, so this guide does not either. <a href="{u('/plans/nyc-dinner-cruises.html')}">Dinner and sunset cruises</a> has the other piers we have checked, and says a sunset cruise on another night is not an NYE ticket.</p>
<h2 id="parties">Parties and bars</h2>
<p>The Alliance FAQ says some restaurants and hotels in Times Square hold private parties that need a ticket bought ahead. It warns that multi-venue, pay-one-price, all-access passes have advertised movement through Times Square that police checkpoints have not allowed. This page does not list those parties and does not repeat a price.</p>
<p>Checked rooms, if the night continues indoors. Their weekly hours are not an NYE schedule. Holiday hours can differ, and we have not re-checked them for December 31.</p>
<ul class="clean">
<li><a href="{u('/venues/magic-hour-rooftop.html')}">Magic Hour</a>, the Times Square rooftop we have checked</li>
<li><a href="{u('/venues/phd-rooftop-lounge.html')}">PHD Rooftop Lounge</a>. When we checked it on 2026-10-18, a New Year's Eve 2026 ticket-terms page was one source for the 21+ line. This guide does not copy that ticket's price or start time. The venue page also notes a generic closed-for-the-season pop-up that does not name the venue.</li>
<li><a href="{u('/venues/employees-only.html')}">Employees Only</a>, which lists a bar open daily until 4am on the weekly hours we checked</li>
<li><a href="{u('/guides/nyc-rooftop-bars.html')}">Rooftop bars</a>, <a href="{u('/guides/nyc-speakeasies.html')}">speakeasies</a>, and <a href="{u('/guides/nyc-dress-codes.html')}">dress codes</a></li>
</ul>
<h2 id="close">Last call is still 4am</h2>
<p>The <a href="{u('/guides/nyc-bar-closing-time.html')}">closing-time guide</a> cites <a href="{LAW_106}" rel="noopener">NY ABC Law §106(5)</a>: no on-premises alcohol sales from 4am to 8am, or from 4am to 10am on Sunday, and no drinking on the premises more than half an hour after 4am. It says the State Liquor Authority's <a href="{SLA_HOURS}" rel="noopener">county closing hours</a> list 4am for all five boroughs. That guide checked the law text on 2026-10-23. Its citation of section 106(5) does not describe a New Year's Eve exception. A venue can close earlier. <a href="{u('/this-weekend/')}">This weekend</a> is the Friday-to-Sunday feed, which is a different night from December 31.</p>
{book}
{present.faq_html(faqs)}
<h2 id="sources">Sources</h2>
<p class="small">Times Square Alliance, NYC Media and Entertainment, and Circle Line checked {NYE_CHECKED}. The alcohol statute was checked 2026-10-23 on the closing-time guide. Venue pages were checked 2026-10-18. No price from any of those pages is reprinted here.</p>
<ol class="sources">
<li>Times Square Alliance, New Year's Eve FAQ: <a href="{TSQ_FAQ}" rel="nofollow noopener">timessquarenyc.org/nye/nye-faq</a></li>
<li>NYC Mayor's Office of Media and Entertainment, 2027 ball drop press cards: <a href="{MOME_NYE}" rel="nofollow noopener">nyc.gov, dated Thursday, Dec. 31, 2026</a></li>
<li>Circle Line, New Year's Eve cruises: <a href="{CIRCLE_NYE}" rel="nofollow noopener">circleline.com/nyc-new-years-eve-cruises</a></li>
<li>NY ABC Law §106: <a href="{LAW_106}" rel="noopener">nysenate.gov</a></li>
<li>State Liquor Authority county closing hours: <a href="{SLA_HOURS}" rel="noopener">sla.ny.gov/county-closing-hours</a></li>
</ol>"""
    btns = (f'<a class="btn primary" href="#book">NYE cruises</a>'
            f'<a class="btn quiet" href="{u("/guides/nyc-bar-closing-time.html")}">4am rule</a>')
    _money_page(page, write, path,
                "NYC New Year's Eve 2026 | NY Nightlife",
                "New Year's Eve 2026 in NYC: Times Square ball drop basics, Circle Line's NYE cruises, and the 4am close. No invented prices.",
                body + actions(btns, f"Affiliate links are labeled. Official pages checked {NYE_CHECKED}. No prices copied."),
                faqs, "New Year's Eve in NYC", checked=NYE_CHECKED)
    return path, NYE_CHECKED


HOLIDAY_CHECKED = "2026-11-25"
ROCK_TREE = "https://www.rockefellercenter.com/christmas-tree/"
ROCK_LIGHTING = "https://www.rockefellercenter.com/events/2026-rockefeller-center-christmas-tree-lighting-ceremony/"
SAKS_RELEASE = "https://www.prnewswire.com/news-releases/saks-fifth-avenue-unveils-main-character-energy-holiday-campaign-celebrating-the-joy-and-magic-of-the-season-302906341.html"
BRYANT_RINK = "https://bryantpark.org/activities/bank-of-america-winter-village-at-bryant-park/ice-skating"
BRYANT_LODGE = "https://bryantpark.org/shop-eat/the-lodge"
BRYANT_SHOPS = "https://bryantpark.org/activities/holiday-shops"
UNION_SQ = "https://urbanspacemarkets.com/pages/union-square"
UNION_MADE = "https://www.madeinnyc.org/news-events/made-in-nyc-at-union-square-holiday-market"
COLUMBUS = "https://urbanspacemarkets.com/pages/columbus-circle"
DYKER_TO = "https://www.timeout.com/newyork/things-to-do/dyker-heights-christmas-lights"
DEAD_RABBIT = "https://www.thedeadrabbit.com/"
SOMEWHERE = "https://www.somewherenowherenyc.com/"
THANKSGIVING = "https://www.timeanddate.com/holidays/us/thanksgiving-day"
HERO_PHOTO = {
    "url": "https://commons.wikimedia.org/wiki/Special:FilePath/BofA_Winter_Village_at_Bryant_Park.jpg?width=1200",
    "page": "https://commons.wikimedia.org/wiki/File:BofA_Winter_Village_at_Bryant_Park.jpg",
    "credit": "ClyneKP, Wikimedia Commons",
    "license": "CC BY-SA 4.0",
}


def holiday_nights(page, write, u, actions, H, vs):
    """Thanksgiving 2026 through New Year's Day. Only pages opened on HOLIDAY_CHECKED."""
    import present
    _pick(vs, ("the-dead-rabbit", "somewhere-nowhere"))
    path = "/guides/nyc-holiday-nights.html"
    book = affiliates.block(
        affiliates.HOLIDAY_GUIDE, "nynightlife-nyc-holiday-nights", "nyc-holiday-nights", u,
        "Book a lights tour or a dinner cruise",
        "Viator product pages, separate from the facts above. The dinner card is Bateaux New York's dinner cruise. "
        "A holiday-only menu was not on a product page we could verify, so this card does not call it a Christmas sailing. "
        + affiliates.NOTE,
        heading_id="book")
    book += affiliates.klook_block(
        affiliates.KLOOK_AHEAD, "klook:nyc-holiday-nights", u, "Book ahead",
        "Klook listings for a New York visit, including Top of the Rock, separate from the facts above. This page does not copy a price from them. " + affiliates.NOTE,
        heading_id="book-ahead")
    faqs = [
        ("When are the Dyker Heights lights best?",
         "Time Out's Dyker Heights guide, dated November 20, 2026, says most homeowners put the lights up the weekend after Thanksgiving, and that the best time to see them is mid-December through New Year's Eve, between dusk and 9pm if you are walking. Most houses turn the displays off after 9pm. Some leave them on later. The decor usually stays up until the end of the first week of January. There is no official switch-on. The blocks that guide names are 11th to 13th Avenues, from 83rd to 86th Street, in Dyker Heights, Brooklyn. Walking them is free. The D train to 79th Street leaves about a 15-minute walk, and the guide calls the walk hilly."),
        ("When is the Rockefeller Center tree lighting, and what are the hours?",
         "Rockefeller Center's ceremony page dates the 2026 lighting to Wednesday, December 2, from 7:00 to 10:00 p.m. There is no public ticket. Spectators watch from the surrounding streets, first come, first served. The page says to expect security checkpoints, street closures, and a crowd from early afternoon. The broadcast starts at 7 p.m. ET on select NBC stations, and the main celebration airs at 8 p.m. ET on NBC and Peacock. The tree page says this year's tree arrived November 7, a 76-foot Norway spruce from West Edmeston, New York, with more than 50,000 multicolored LED lights, on view through mid-January 2027. That page says to check back for visiting hours beyond the ceremony. It lists Holiday Top of the Rock timed admission from $49. That is an observation-deck ticket, not a ticket for the street."),
        ("What are Bryant Park Winter Village hours?",
         "Bryant Park's Winter Village pages date the rink and The Lodge from October 28, 2026 through February 28, 2027. The rink is 8am to 10pm daily, 8am to midnight from November 19 through January 3, and 8am to 8pm on January 31. The Lodge is 10am to 10pm, and 10am to midnight from November 19, 2026 through January 3, 2027, with last call at 11pm. Holiday shops run October 28, 2026 through January 3, 2027, 11am to 8pm Monday to Friday and 10am to 8pm Saturday and Sunday. The shops page says holiday hours may vary. Skate admission is listed as free. This guide does not copy skate-rental prices. The same rink page still points those tickets at the 2025-2026 season."),
        ("What is Thanksgiving Eve bar night in 2026?",
         "Thanksgiving Day 2026 is Thursday, November 26, so Thanksgiving Eve is Wednesday, November 25. timeanddate calls the next day, November 27, Black Friday. There is no citywide Thanksgiving Eve bar calendar. Somewhere Nowhere, at 112 West 25th Street, lists a Thanksgiving Eve Party 2026 at 10:00pm on November 25, and lists Wednesday hours of 5pm to 1am. The same page lists a Friday, November 27 party at 11:00pm. Other rooms keep the hours they post. Tonight and this weekend are the event feeds."),
        ("What is open late on Christmas Eve?",
         "The Dead Rabbit's homepage, checked the same day as this page, lists Christmas Eve as 11am to 2am and Christmas Day as closed. That is one bar at 30 Water Street, not a city schedule. Its holiday pop-up, Jingle Jangle, is listed from November 16 through January 3, and the page says walk-ins only after 6pm during that run. The closing-time guide on this site cites the state rule that on-premises alcohol sales stop at 4am. A venue can close earlier. If a room has not published a Christmas Eve hour, check the venue."),
    ]
    ph = HERO_PHOTO
    credit = f'<a href="{e(ph["page"])}" rel="noopener">{e(ph["credit"])}</a> · {e(ph["license"])}'
    media = H["picture"](
        "bryant-winter-village", "Skaters on the rink at Bryant Park's Winter Village at night, with a lit tree and the library behind",
        "(min-width: 1040px) 1016px, calc(100vw - 36px)", eager=True)
    stops = (
        ("1", "Dyker", "Brooklyn"),
        ("2", "Tree", "Dec 2"),
        ("3", "Village", "Midnight"),
        ("4", "Bars", "Pop-up"),
        ("5", "Eve", "Nov 25"),
        ("6", "NYE", "Dec 31"),
    )
    route = "".join(
        f'<li><b>{n}</b><span>{e(label)}</span><time>{e(when)}</time></li>'
        for n, label, when in stops)
    dyker = present.static_poster(
        "Dyker Heights", DYKER_TO,
        [("Place", "83rd–86th St, 11th–13th Ave"), ("Hours", "Dusk–9pm, best mid-Dec"), ("Vibe", "House lights, free")],
        "Time Out, dated November 20, 2026: most houses light up the weekend after Thanksgiving. Best from mid-December through New Year's Eve. Most displays go off after 9pm.",
        "D", external=True, photo="dyker-heights")
    tree = present.static_poster(
        "Rockefeller tree", ROCK_TREE,
        [("Place", "Rockefeller Center"), ("Hours", "Lighting Dec 2, 7–10pm"), ("Vibe", "No public ticket")],
        "Ceremony page: Wednesday, December 2, 2026, 7:00–10:00 p.m. Watch from the surrounding streets. The tree page says it stays up through mid-January 2027 and to check back for other visiting hours.",
        "R", external=True, photo="rockefeller-tree")
    saks = present.static_poster(
        "Saks light show", SAKS_RELEASE,
        [("Place", "Fifth Avenue flagship"), ("Hours", "Unveiled Nov 23"), ("Vibe", "Windows and lights")],
        "Saks' October 13, 2026 release says the windows and light show unveil November 23. It does not print daily showtimes or a closing date. The photo is the 2020 show, not this year's.",
        "S", external=True, photo="saks-light-show")
    bryant = present.static_poster(
        "Bryant Park Winter Village", BRYANT_RINK,
        [("Place", "Bryant Park"), ("Hours", "Rink and Lodge to midnight"), ("Vibe", "Skate, shops, a bar")],
        "Rink and Lodge: October 28, 2026–February 28, 2027. Peak hours November 19–January 3 run until midnight. Lodge last call is 11pm in that stretch. Shops close earlier.",
        "B", external=True, photo="bryant-winter-village")
    union = present.static_poster(
        "Union Square market", UNION_SQ,
        [("Place", "Union Square Park"), ("Hours", "To 8 or 9pm"), ("Vibe", "Early evening")],
        "Urbanspace: November 12–December 24, Sunday–Wednesday 11am–8pm, Thursday and Friday 11am–9pm, Saturday 10am–9pm. Made in NYC adds the year 2026 and says it is closed Thanksgiving.",
        "U", external=True, photo="union-square-market")
    columbus = present.static_poster(
        "Columbus Circle market", COLUMBUS,
        [("Place", "Columbus Circle"), ("Hours", "To 7 or 8pm"), ("Vibe", "Early evening")],
        "Urbanspace: December 1–31, 2026. Monday–Thursday 11am–7pm. Friday–Sunday 10am–8pm. Not a late stop. The photo is the Christmas lanterns in the Columbus Circle complex, not the stalls.",
        "C", external=True, photo="columbus-circle-holiday")
    rabbit = present.static_poster(
        "The Dead Rabbit", u("/venues/the-dead-rabbit.html"),
        [("Place", "30 Water Street"), ("Hours", "Christmas Eve to 2am"), ("Vibe", "Jingle Jangle")],
        "The venue's homepage lists Jingle Jangle from November 16 through January 3, Christmas Eve 11am–2am, and Christmas Day closed. Walk-ins only after 6pm during the pop-up.",
        "J", photo="the-dead-rabbit")
    somewhere = present.static_poster(
        "Somewhere Nowhere", u("/venues/somewhere-nowhere.html"),
        [("Place", "112 W 25th Street"), ("Hours", "Eve party 10pm"), ("Vibe", "Thanksgiving Eve")],
        "The venue's site lists a Thanksgiving Eve Party 2026 on Wednesday, November 25 at 10:00pm, and a Friday, November 27 party at 11:00pm. Wednesday hours on that page are 5pm–1am.",
        "N", photo="somewhere-nowhere")
    short = (
        "Time Out's November 20, 2026 guide says Dyker Heights is best from mid-December through New Year's Eve, between dusk and 9pm, and the walk is free. "
        "Rockefeller Center lights the tree on Wednesday, December 2, 2026, from 7:00 to 10:00 p.m., with no public ticket. "
        "Bryant Park's rink and The Lodge stay open until midnight from November 19 through January 3, and the only Christmas Eve close we could verify is The Dead Rabbit at 2am."
    )
    body = present.guide_hero(
        "NYC holiday nights 2026", "Guide · Thanksgiving through New Year's Day", HOLIDAY_CHECKED,
        ["Dyker Heights", "Rockefeller Center", "Bryant Park", "FiDi"], media) + f"""
<p class="credit">Photo: {credit}. The rink at Bank of America Winter Village. The Rockefeller card is the tree on December 2, 2023, not the 2026 lighting.</p>
{present.answer_box(short)}
{present.jump_nav([("line", "The route"), ("dyker", "Dyker Heights"), ("tree", "Tree and Saks"), ("markets", "Markets"), ("bars", "Festive bars"), ("eve", "Thanksgiving Eve"), ("nye", "New Year's Eve"), ("book", "Book"), ("book-ahead", "Book ahead"), ("questions", "Questions"), ("sources", "Sources")])}
<section class="route-block" id="line"><h2>Six stops after dark</h2>
<p class="small">A route, not a timetable. Each stop is a place with a page we opened on {HOLIDAY_CHECKED}. The lit hour-line on Tonight is a different clock.</p>
<ol class="route" aria-label="Holiday nights, stop by stop">{route}</ol></section>
<h2 id="dyker">Dyker Heights</h2>
<p><a href="{DYKER_TO}" rel="nofollow noopener">Time Out's 2026 guide</a>, dated Friday, November 20, 2026, is the source for this stop. The displays are private houses, not a ticketed event, and that guide does not name an official organizer or a switch-on night.</p>
<div class="vlist two posters">{dyker}</div>
<h2 id="tree">Rockefeller Center and Saks</h2>
<p>The <a href="{ROCK_LIGHTING}" rel="nofollow noopener">ceremony page</a> and the <a href="{ROCK_TREE}" rel="nofollow noopener">tree page</a> agree on Wednesday, December 2, 2026. Saks is across the avenue. Its <a href="{SAKS_RELEASE}" rel="nofollow noopener">October 13, 2026 release</a> says the flagship windows and light show, themed Main Character Energy, unveil on November 23. Daily showtimes and a closing date are not in that release. Check Saks before you count on a show.</p>
<div class="vlist two posters">{tree}{saks}</div>
<h2 id="markets">Winter Village and the markets</h2>
<p>Three markets, three clocks. Bryant Park is the one that runs late. Union Square and Columbus Circle close in the evening. Pages: <a href="{BRYANT_RINK}" rel="nofollow noopener">the rink</a>, <a href="{BRYANT_LODGE}" rel="nofollow noopener">The Lodge</a>, <a href="{BRYANT_SHOPS}" rel="nofollow noopener">the shops</a>, <a href="{UNION_SQ}" rel="nofollow noopener">Union Square</a>, <a href="{UNION_MADE}" rel="nofollow noopener">Made in NYC</a>, and <a href="{COLUMBUS}" rel="nofollow noopener">Columbus Circle</a>.</p>
<div class="vlist two posters">{bryant}{union}{columbus}</div>
<h2 id="bars">A festive bar we could check</h2>
<p><a href="{DEAD_RABBIT}" rel="nofollow noopener">The Dead Rabbit</a> publishes a holiday pop-up on its own homepage. We did not find a second pop-up, on a venue site we already check, with 2026 dates printed. If a bar's holiday hours are not on this page, they were not on a page we opened.</p>
<div class="vlist two posters">{rabbit}</div>
<p>Door facts we had already checked for that room are on <a href="{u('/venues/the-dead-rabbit.html')}">The Dead Rabbit</a>. <a href="{u('/guides/nyc-dress-codes.html')}">Dress codes</a> and <a href="{u('/guides/nyc-bar-closing-time.html')}">the 4am rule</a> are separate pages. Weekly hours are not a holiday schedule.</p>
<h2 id="eve">Thanksgiving Eve and the Black Friday weekend</h2>
<p><a href="{THANKSGIVING}" rel="nofollow noopener">timeanddate</a> dates Thanksgiving Day 2026 as Thursday, November 26, and calls November 27 Black Friday. Thanksgiving Eve is Wednesday, November 25. Nothing we opened is a city calendar of bar nights for that Wednesday.</p>
<div class="vlist two posters">{somewhere}</div>
<p><a href="{SOMEWHERE}" rel="nofollow noopener">Somewhere Nowhere</a> is the listing behind that card. <a href="{u('/venues/somewhere-nowhere.html')}">Its venue page</a> has the weekly hours we had already checked, which are not this holiday poster. <a href="{u('/tonight/')}">Tonight</a> is the feed for the night you are in. <a href="{u('/this-weekend/')}">This weekend</a> is Friday 5am through Monday 5am.</p>
<p>The Black Friday weekend is Friday, November 27 through Sunday, November 29. Bryant Park's midnight hours cover those nights. Columbus Circle's market does not open until December 1. Time Out says Dyker Heights is fullest from mid-December, so the weekend after Thanksgiving can be early for every house. Union Square's Friday hours are the ordinary Friday hours above. Made in NYC says the market is closed on Thanksgiving itself, November 26.</p>
<h2 id="nye">New Year's Eve</h2>
<p>December 31, 2026 is its own page. The ball drop, the two Circle Line sailings, and the 4am rule are on <a href="{u('/guides/nyc-new-years-eve.html')}">New Year's Eve 2026</a>. This guide does not repeat them. The Dead Rabbit's holiday block also lists New Year's Eve as 11am–2am. That line is the venue's, and it is not a Times Square plan.</p>
<p>The ferry, the free walk, and the free skate admission are on <a href="{u('/guides/free-things-to-do-nyc-at-night.html')}">free things to do in NYC at night</a>.</p>
{book}
{present.faq_html(faqs)}
<h2 id="sources">Sources</h2>
<p class="small">Every page below was opened {HOLIDAY_CHECKED}, except Time Out's Dyker Heights guide, which prints its own date of November 20, 2026, and the Saks release, which prints October 13, 2026. The 4am statute was not re-read for this page. It is cited on the closing-time guide.</p>
<ol class="sources">
<li>Time Out, Dyker Heights Christmas Lights 2026: <a href="{DYKER_TO}" rel="nofollow noopener">timeout.com, dated November 20, 2026</a></li>
<li>Rockefeller Center, 2026 tree lighting: <a href="{ROCK_LIGHTING}" rel="nofollow noopener">rockefellercenter.com ceremony page</a></li>
<li>Rockefeller Center, the tree: <a href="{ROCK_TREE}" rel="nofollow noopener">rockefellercenter.com/christmas-tree</a></li>
<li>Saks Fifth Avenue, holiday release, October 13, 2026: <a href="{SAKS_RELEASE}" rel="nofollow noopener">PR Newswire</a></li>
<li>Bryant Park, Winter Village rink: <a href="{BRYANT_RINK}" rel="nofollow noopener">bryantpark.org ice skating</a></li>
<li>Bryant Park, The Lodge: <a href="{BRYANT_LODGE}" rel="nofollow noopener">bryantpark.org/the-lodge</a></li>
<li>Bryant Park, holiday shops: <a href="{BRYANT_SHOPS}" rel="nofollow noopener">bryantpark.org holiday shops</a></li>
<li>Urbanspace, Union Square Holiday Market: <a href="{UNION_SQ}" rel="nofollow noopener">urbanspacemarkets.com/union-square</a></li>
<li>Made in NYC at Union Square, posted October 20, 2026: <a href="{UNION_MADE}" rel="nofollow noopener">madeinnyc.org</a></li>
<li>Urbanspace, Columbus Circle Holiday Market: <a href="{COLUMBUS}" rel="nofollow noopener">urbanspacemarkets.com/columbus-circle</a></li>
<li>The Dead Rabbit: <a href="{DEAD_RABBIT}" rel="nofollow noopener">thedeadrabbit.com</a></li>
<li>Somewhere Nowhere: <a href="{SOMEWHERE}" rel="nofollow noopener">somewherenowherenyc.com</a></li>
<li>Thanksgiving Day 2026: <a href="{THANKSGIVING}" rel="nofollow noopener">timeanddate.com</a></li>
</ol>"""
    btns = (f'<a class="btn primary" href="#book">See tours</a>'
            f'<a class="btn quiet" href="{u("/guides/nyc-new-years-eve.html")}">New Year\'s Eve</a>')
    schema = [
        {"@context": "https://schema.org", "@type": "Article",
         "headline": "NYC holiday nights 2026", "dateModified": HOLIDAY_CHECKED,
         "author": {"@type": "Person", "name": "Dan Herlehy"}, "image": ph["url"]},
        present.faq_schema(faqs),
        present.item_list("NYC holiday nights", [
            ("Dyker Heights Christmas lights", path + "#dyker"),
            ("Rockefeller Center tree and Saks", path + "#tree"),
            ("Bryant Park, Union Square, Columbus Circle", path + "#markets"),
            ("Festive bars", path + "#bars"),
            ("Thanksgiving Eve and Black Friday weekend", path + "#eve"),
            ("New Year's Eve", "/guides/nyc-new-years-eve.html"),
        ]),
    ]
    title = "NYC holiday nights 2026 | NY Nightlife"
    if len(title) > 60:
        raise SystemExit(f"title over 60 characters ({len(title)}): {title}")
    write(path, page(
        title,
        "Dyker Heights lights, the December 2 Rockefeller tree lighting, Bryant Park's late rink and lodge, and Christmas Eve hours we could verify. Checked 2026-11-25.",
        path, body + actions(btns, f"Affiliate links are labeled. Official pages checked {HOLIDAY_CHECKED}. No guessed hours."),
        schema, "tall-bar", image="/img/og/nyc-holiday-nights.jpg",
        img_alt="NYC holiday nights 2026"))
    return path, HOLIDAY_CHECKED


# Staten Island Ferry, read 2026-12-12:
# https://www.nyc.gov/html/dot/html/ferrybus/siferryschedule.shtml
#   "It is free to ride the ferry." Service every day, year-round. About 25 minutes.
# https://www.nyc.gov/html/dot/html/ferrybus/ferry-facts.shtml
#   "The Ferry runs 24 hours a day, 365 days a year."
# https://www.nyc.gov/html/dot/html/ferrybus/sif-traveler-info.shtml
#   Whitehall Terminal, 4 South Street; St. George Terminal, 1 Bay Street.
#   Waiting rooms may close 1am–4:30am for a security sweep. The boats still run.
# Bryant Park skate admission and midnight hours: the rink page already cited
# on the holiday guide (opened 2026-11-25).
# https://bryantpark.org/activities/bank-of-america-winter-village-at-bryant-park/ice-skating
# Dyker Heights free walk: Time Out, dated November 20, 2026, already cited there.
# https://www.timeout.com/newyork/things-to-do/dyker-heights-christmas-lights
# Rockefeller tree through mid-January 2027, and no public ticket for the
# December 2 ceremony: the tree and ceremony pages already cited on that guide.
# Museum late hours are not on this page. No museum's official hours were opened for it.
FREE_CHECKED = "2026-12-12"
FERRY_SCHEDULE = "https://www.nyc.gov/html/dot/html/ferrybus/siferryschedule.shtml"
FERRY_FACTS = "https://www.nyc.gov/html/dot/html/ferrybus/ferry-facts.shtml"
FERRY_RIDER = "https://www.nyc.gov/html/dot/html/ferrybus/sif-traveler-info.shtml"
FREE_LIMIT = 12
_BOROUGH_RINGS = None


def _borough_rings():
    """Borough outlines already stored for the night map. Loaded once."""
    global _BOROUGH_RINGS
    if _BOROUGH_RINGS is None:
        data = json.loads((ROOT / "data" / "boroughs.geojson").read_text(encoding="utf-8"))
        rings = []
        for feature in data.get("features") or []:
            name = ((feature.get("properties") or {}).get("name") or "").strip()
            geom = feature.get("geometry") or {}
            if not name or geom.get("type") != "Polygon":
                continue
            for ring in geom.get("coordinates") or []:
                if len(ring) >= 3:
                    rings.append((name, ring))
        _BOROUGH_RINGS = rings
    return _BOROUGH_RINGS


def _ring_contains(ring, lng, lat):
    """Ray cast. A horizontal edge does not cross, so the division stays safe."""
    inside = False
    j = len(ring) - 1
    for i, point in enumerate(ring):
        xi, yi = point[0], point[1]
        xj, yj = ring[j][0], ring[j][1]
        if (yi > lat) != (yj > lat):
            cross = (xj - xi) * (lat - yi) / (yj - yi) + xi
            if lng < cross:
                inside = not inside
        j = i
    return inside


def borough_at(lat, lng):
    """Borough name when a point sits inside an outline. Empty when it does not.

    A point on a shared edge can hit two rings. The tighter ring wins, so a
    small island is not swallowed by the mainland ring next to it.
    """
    try:
        lat_f, lng_f = float(lat), float(lng)
    except (TypeError, ValueError):
        return ""
    best, best_box = "", None
    for name, ring in _borough_rings():
        if not _ring_contains(ring, lng_f, lat_f):
            continue
        xs = [p[0] for p in ring]
        ys = [p[1] for p in ring]
        box = (max(xs) - min(xs)) * (max(ys) - min(ys))
        if best_box is None or box < best_box:
            best, best_box = name, box
    return best


def _with_borough(ev):
    """Copy a row so a filled-in borough does not change the public feed object."""
    if (ev.get("borough") or "").strip():
        return ev
    name = borough_at(ev.get("lat"), ev.get("lng"))
    if not name:
        return ev
    out = dict(ev)
    out["borough"] = name
    return out


def free_night_events(rows, now):
    """Free listings that start at 5pm or later, New York time, across 7 days.

    Parks programs and permitted street events with no price count as free,
    and so does a price of zero. A positive price stays out. Viator products
    stay out. Rows that have already ended stay out. `now` is timezone-aware
    and must be the same clock that wrote the public feed. The caller passes
    that feed's rows, so this does not read the snapshot a second time.
    """
    import events
    import present
    if now is None:
        return []
    now_ny = now.astimezone(events.NY)
    horizon = now_ny + dt.timedelta(days=7)
    earliest = now_ny - dt.timedelta(days=7)
    kept = []
    for ev in rows or []:
        if ev.get("listing") or ev.get("source") == "viator" or not ev.get("start"):
            continue
        if not present.is_free_event(ev):
            continue
        start = events.parse_when(ev.get("start"))
        if not start or events.has_ended(ev, now_ny, start):
            continue
        start = start.astimezone(events.NY)
        # 5:00pm or later on the New York clock. A 1am start is a different night
        # window; Tonight keeps those. This list does not.
        if start.hour < 17:
            continue
        if start < earliest or start >= horizon:
            continue
        kept.append(ev)
    kept.sort(key=lambda r: (r.get("start") or "", str(r.get("id") or "")))
    return kept


def _free_feed_html(rows, note, u, total):
    import present
    heading = "Free tonight & this week"
    links = (f'<p>The rest of the feed is on <a href="{u("/tonight/")}">tonight</a> '
             f'and <a href="{u("/this-weekend/")}">this weekend</a>.</p>')
    if not rows:
        empty = ("No free listing in the latest feed starts at 5pm or later, New York time, "
                 "in the next 7 days, and is still ahead.")
        return (f'<section class="whats-on" id="live"><h2>{heading}</h2>'
                f"<p>{empty}</p><p class=\"small\">{e(note)}</p>{links}</section>")
    block = present.events_html(rows, heading, note, "")
    block = block.replace('class="whats-on"', 'class="whats-on" id="live"', 1)
    extra = ""
    if total > len(rows):
        extra = f"<p class=\"small\">Showing the next {len(rows)} of {total}.</p>"
    return block.replace("</section>", extra + links + "</section>", 1)


def free_at_night(page, write, u, actions, H, rows, now, fetched):
    """Evergreen free nights, plus the free evening slice of the events feed.

    `rows` and `now` are the public feed and the clock that wrote it. Do not
    call local_now() here. A second clock can drop a row that ends while the
    sitemap is still being walked.
    """
    import present
    path = "/guides/free-things-to-do-nyc-at-night.html"
    matched = free_night_events(rows, now)
    shown = [_with_borough(ev) for ev in matched[:FREE_LIMIT]]
    places = json.loads((ROOT / "data" / "place_photos.json").read_text(encoding="utf-8"))["places"]
    rink = places["bryant-winter-village"]
    credit = f'<a href="{e(rink["page"])}" rel="noopener">{e(rink["credit"])}</a> · {e(rink["license"])}'
    note = (
        "Free here means a NYC Parks program or a permitted street event with no price on the row, "
        "or any listing whose price is zero. A Ticketmaster row with a price stays off this list. "
        "Each card is a start at 5pm or later, New York time, inside the next 7 days, that has not ended. "
        "The borough is the one on the row, or the borough outline the coordinates fall inside. "
        f"Feed checked {fetched}."
    )
    live = _free_feed_html(shown, note, u, len(matched))
    viator_photos = {
        "night-tours": ("home", "An East Village sidewalk at night"),
        "sunset-cruise": ("circle-line-pier-83", PIER83_ALT),
    }
    klook_photos = {
        "top-of-the-rock": ("rockefeller-tree",
                            "The Rockefeller Center Christmas tree at night on December 2, 2023. Not the observation deck."),
        "harbor-lights": ("circle-line-pier-83", PIER83_ALT),
    }
    pay = present.poster_row(
        _offer_posters(("night-tours", "sunset-cruise"),
                       "nynightlife-free-at-night", "free-at-night", viator_photos)
        + _offer_posters(("top-of-the-rock", "harbor-lights"),
                         "nynightlife-free-at-night", "klook:free-at-night", klook_photos, partner="klook"),
        "Worth paying for",
        "Viator searches for a night tour and a sunset cruise, and Klook listings for Top of the Rock and Harbor Lights. "
        "Separate from the free stops above. This strip does not copy a price. "
        "The sidewalk photo is not a tour. The pier photo is Pier 83, not the Staten Island Ferry and not the observation deck. "
        "The tree photo is the 2023 Rockefeller Center Christmas tree, not Top of the Rock. " + affiliates.NOTE,
        u("/affiliate-disclosure.html"), "pay")
    faqs = [
        ("What is free to do in NYC at night?",
         "The Staten Island Ferry is free and runs 24 hours a day between Whitehall Terminal and St. George Terminal. In December, Time Out's November 20, 2026 guide says the Dyker Heights lights are a free walk, best from dusk to 9pm, and Bryant Park's rink page lists skate admission as free with the rink open until midnight from November 19 through January 3. The list on this page adds free events from the city feed that start at 5pm or later. This page does not rank them."),
        ("Is the Staten Island Ferry free at night?",
         "Yes. NYC DOT's ferry facts page says the Staten Island Ferry runs 24 hours a day, 365 days a year, between St. George Terminal and Whitehall Terminal. The schedule page says it is free to ride, it runs every day year-round, and the crossing takes about 25 minutes. The traveler page puts Whitehall Terminal at 4 South Street in Manhattan and St. George Terminal at 1 Bay Street on Staten Island. That page also says waiting rooms may close between 1am and 4:30am for a security sweep. The schedule page says times can change."),
        ("Is ice skating at Bryant Park free?",
         "Bryant Park's rink page lists skate admission as free. The rink and The Lodge run from October 28, 2026 through February 28, 2027. From November 19 through January 3 the rink is open 8am to midnight, and on January 31 it closes at 8pm. This page does not copy skate-rental prices. The same rink page still points those tickets at the 2025-2026 season."),
        ("Where can you see Christmas lights for free at night in NYC?",
         "Time Out's Dyker Heights guide, dated November 20, 2026, says walking the lights is free. The best time it names is mid-December through New Year's Eve, between dusk and 9pm, on 11th to 13th Avenues from 83rd to 86th Street in Brooklyn. Rockefeller Center's tree page says the tree stays up through mid-January 2027. The ceremony page said the December 2 lighting had no public ticket and that spectators watched from the surrounding streets. That tree page lists a paid Top of the Rock ticket. This guide does not state plaza hours after the ceremony."),
        ("Where are tonight's free events?",
         "The list on this page is the latest events feed, kept to rows that are free, start at 5pm or later in New York, fall in the next 7 days, and have not ended. NYC Parks programs and permitted street events with no price count as free. A Ticketmaster row with a price does not. If the list is empty, the feed did not include one. Tonight and this weekend show the rest of the feed, including paid listings."),
    ]
    ferry = present.static_poster(
        "Staten Island Ferry", FERRY_SCHEDULE,
        [("Place", "Whitehall and St. George"), ("Hours", "24 hours, every day"), ("Vibe", "Free")],
        "NYC DOT: free, 24 hours a day, 365 days a year, about 25 minutes. Waiting rooms may close 1am to 4:30am for a security sweep. The photo is the harbor skyline, not the ferry.",
        "F", external=True, photo="bachelorette-night")
    dyker = present.static_poster(
        "Dyker Heights lights", DYKER_TO,
        [("Place", "83rd–86th St, 11th–13th Ave"), ("Hours", "Dusk to 9pm"), ("Vibe", "Free walk")],
        "Time Out, dated November 20, 2026: a free walk, best from mid-December through New Year's Eve. Most houses turn the displays off after 9pm.",
        "D", external=True, photo="dyker-heights")
    bryant = present.static_poster(
        "Bryant Park skating", BRYANT_RINK,
        [("Place", "Bryant Park"), ("Hours", "To midnight through Jan 3"), ("Vibe", "Admission free")],
        "The rink page lists skate admission as free. From November 19 through January 3 the rink is open until midnight. This card does not copy a rental price.",
        "B", external=True, photo="bryant-winter-village")
    tree = present.static_poster(
        "Rockefeller tree", ROCK_TREE,
        [("Place", "Rockefeller Center"), ("Hours", "Up through mid-January"), ("Vibe", "Street, not the deck")],
        "The tree page says it stays up through mid-January 2027. The ceremony had no public ticket. The photo is the tree on December 2, 2023, not the observation deck.",
        "R", external=True, photo="rockefeller-tree")
    stops = (
        ("1", "Ferry", "24 hours", "#ferry"),
        ("2", "Lights", "Dusk", "#dyker"),
        ("3", "Skate", "Midnight", "#bryant"),
        ("4", "Tree", "Street", "#tree"),
        ("5", "Feed", "5pm", "#live"),
    )
    route = "".join(
        f'<li><a href="{href}"><b>{n}</b><span>{e(label)}</span><time>{e(when)}</time></a></li>'
        for n, label, when, href in stops)
    short = (
        "The Staten Island Ferry is free and runs 24 hours a day between Whitehall and St. George. "
        "In December, the Dyker Heights lights are a free walk and Bryant Park lists skate admission as free, with the rink open until midnight through January 3. "
        "The list below is free events in the city feed that start at 5pm or later and have not ended."
    )
    media = H["picture"](
        "bryant-winter-village",
        "The rink at Bank of America Winter Village in Bryant Park, with the New York Public Library behind it.",
        "(min-width: 1040px) 1016px, calc(100vw - 36px)", eager=True)
    body = present.guide_hero(
        "Free things to do in NYC at night", "Guide · free after 5pm", FREE_CHECKED,
        ["Staten Island", "Dyker Heights", "Bryant Park", "The feed"], media) + f"""
<p class="credit">Photo: {credit}. The rink at Bank of America Winter Village. Skate admission is the free part. The photo is not a clock.</p>
{present.answer_box(short)}
{present.jump_nav([("line", "The route"), ("ferry", "Ferry"), ("dyker", "Dyker Heights"), ("bryant", "Bryant Park"), ("tree", "The tree"), ("live", "Free tonight"), ("pay", "Worth paying for"), ("questions", "Questions"), ("sources", "Sources")])}
<section class="route-block" id="line"><h2>Five free stops after dark</h2>
<p class="small">A route, not a timetable. The ferry runs all night. The lights and the rink are December. The feed is whatever is still ahead.</p>
<ol class="route" aria-label="Free things to do in NYC at night">{route}</ol></section>
<h2 id="ferry">Staten Island Ferry</h2>
<p><a href="{FERRY_FACTS}" rel="nofollow noopener">NYC DOT's facts page</a> says the ferry runs 24 hours a day, 365 days a year, between St. George and Whitehall. <a href="{FERRY_SCHEDULE}" rel="nofollow noopener">The schedule page</a> says the ride is free, service is every day year-round, and the crossing takes about 25 minutes. <a href="{FERRY_RIDER}" rel="nofollow noopener">The traveler page</a> puts Whitehall Terminal at 4 South Street and St. George Terminal at 1 Bay Street, and says waiting rooms may close between 1am and 4:30am for a security sweep. The schedule page says times can change. This guide does not copy the grid.</p>
<div class="vlist two posters">{ferry}</div>
<h2 id="dyker">Dyker Heights</h2>
<p><a href="{DYKER_TO}" rel="nofollow noopener">Time Out's 2026 guide</a>, dated November 20, 2026, says the walk is free. The blocks it names are 11th to 13th Avenues, from 83rd to 86th Street. Most displays go off after 9pm. There is no official switch-on.</p>
<div class="vlist two posters">{dyker}</div>
<h2 id="bryant">Bryant Park</h2>
<p><a href="{BRYANT_RINK}" rel="nofollow noopener">The rink page</a> lists skate admission as free. From November 19 through January 3 the rink is open until midnight. <a href="{BRYANT_LODGE}" rel="nofollow noopener">The Lodge</a> has last call at 11pm in that stretch. Rental prices are not copied here. The holiday guide has the shops and the other markets, which are not this list.</p>
<div class="vlist two posters">{bryant}</div>
<h2 id="tree">The tree, from the street</h2>
<p>The <a href="{ROCK_TREE}" rel="nofollow noopener">tree page</a> says the tree stays up through mid-January 2027. The <a href="{ROCK_LIGHTING}" rel="nofollow noopener">ceremony page</a> said December 2 had no public ticket. This guide does not add plaza hours after that night. A paid observation-deck ticket is the Klook card below, not a free stop. December hours we could verify for bars are on <a href="{u('/guides/nyc-holiday-nights.html')}">holiday nights 2026</a>. A paid route that pairs that deck, Harbor Lights, and a night-tour search is on <a href="{u('/plans/nyc-night-tours.html')}">NYC night tours</a>. It is not one of the free stops.</p>
<div class="vlist two posters">{tree}</div>
{live}
{pay}
{present.faq_html(faqs)}
<h2 id="sources">Sources</h2>
<p class="small">Ferry pages read {FREE_CHECKED}. Dyker Heights is Time Out's own date, November 20, 2026. Bryant Park, the tree, and the ceremony are the pages the holiday guide opened on 2026-11-25. The feed date is the line on the live list, not this date.</p>
<ol class="sources">
<li>NYC DOT, Staten Island Ferry schedule: <a href="{FERRY_SCHEDULE}" rel="nofollow noopener">siferryschedule.shtml</a></li>
<li>NYC DOT, Staten Island Ferry facts: <a href="{FERRY_FACTS}" rel="nofollow noopener">ferry-facts.shtml</a></li>
<li>NYC DOT, Staten Island Ferry traveler information: <a href="{FERRY_RIDER}" rel="nofollow noopener">sif-traveler-info.shtml</a></li>
<li>Time Out, Dyker Heights Christmas Lights 2026: <a href="{DYKER_TO}" rel="nofollow noopener">timeout.com, dated November 20, 2026</a></li>
<li>Bryant Park, Winter Village rink: <a href="{BRYANT_RINK}" rel="nofollow noopener">bryantpark.org ice skating</a></li>
<li>Bryant Park, The Lodge: <a href="{BRYANT_LODGE}" rel="nofollow noopener">bryantpark.org/the-lodge</a></li>
<li>Rockefeller Center, the tree: <a href="{ROCK_TREE}" rel="nofollow noopener">rockefellercenter.com/christmas-tree</a></li>
<li>Rockefeller Center, 2026 tree lighting: <a href="{ROCK_LIGHTING}" rel="nofollow noopener">ceremony page</a></li>
<li>Events feed: <a href="{u('/tonight/')}">tonight</a> and <a href="https://data.cityofnewyork.us/Recreation/NYC-Parks-Public-Events-Upcoming-14-Days/w3wp-dpdi" rel="nofollow noopener">NYC Parks public events</a></li>
</ol>"""
    btns = (f'<a class="btn primary" href="#pay">Worth paying for</a>'
            f'<a class="btn quiet" href="{u("/tonight/")}">Tonight</a>')
    schema = [
        {"@context": "https://schema.org", "@type": "Article",
         "headline": "Free things to do in NYC at night", "dateModified": FREE_CHECKED,
         "author": {"@type": "Person", "name": "Dan Herlehy"}},
        present.faq_schema(faqs),
        present.item_list("Free things to do in NYC at night", [
            ("Staten Island Ferry", path + "#ferry"),
            ("Dyker Heights Christmas lights", path + "#dyker"),
            ("Bryant Park skating", path + "#bryant"),
            ("Rockefeller Center tree", path + "#tree"),
            ("Free tonight and this week", path + "#live"),
        ]),
    ]
    title = "Free things to do in NYC at night | NY Nightlife"
    if len(title) > 60:
        raise SystemExit(f"title over 60 characters ({len(title)}): {title}")
    desc = ("Free NYC nights we could verify: the Staten Island Ferry runs all night, "
            "Dyker Heights is a free walk, and Bryant Park lists free skate admission.")
    write(path, page(
        title, desc, path, body + actions(
            btns, f"Affiliate links are labeled. Ferry pages read {FREE_CHECKED}. No guessed museum hours."),
        schema, "tall-bar", image="/img/og/free-at-night.jpg",
        img_alt="Free things to do in NYC at night"))
    print(f"free at night: {len(matched)} events in the next 7 days")
    return path, FREE_CHECKED


def beyond_events(rows, now):
    """Night picks that are not a bar listing.

    Comedy, music, theatre, tours, and cruises stay. So does a title that names
    jazz, a museum, karaoke, bowling, an arcade, or skating. Daytime rows,
    Viator products, and bar or club rows stay out. `now` is timezone-aware.
    """
    import events
    kept = []
    for ev in rows or []:
        if ev.get("listing") or ev.get("source") == "viator" or not ev.get("start"):
            continue
        start = events.parse_when(ev.get("start"))
        if not start or events.has_ended(ev, now, start):
            continue
        start = start.astimezone(events.NY)
        if not (start.hour >= 17 or start.hour < 5):
            continue
        cat = (ev.get("category") or "").lower()
        blob = f"{ev.get('title') or ''} {ev.get('venue_name') or ''}".lower()
        named = re.search(r"\b(comedy|jazz|cruise|museum|karaoke|bowling|arcade|skating)\b", blob)
        if cat not in ("comedy", "music", "theatre", "tour", "cruise") and not named:
            continue
        kept.append(ev)
    kept.sort(key=lambda r: (r.get("start") or "", r.get("id") or ""))
    return kept[:12]


def beyond_the_bar(page, write, u, actions, H):
    """Hub for a New York night that is not a bar.

    Facts are only the ones already on the comedy, cruise, holiday, and venue
    pages. A category with no checked page says so. The feed slice is whatever
    beyond_events keeps from the snapshot.
    """
    import events
    import present
    path = "/beyond-the-bar/"
    places = json.loads((ROOT / "data" / "place_photos.json").read_text(encoding="utf-8"))["places"]
    rink = places["bryant-winter-village"]
    credit = f'<a href="{e(rink["page"])}" rel="noopener">{e(rink["credit"])}</a> · {e(rink["license"])}'
    snap = events.load_snapshot()
    now = events.local_now()
    rows = beyond_events(snap.get("events") or [], now)
    fetched = (snap.get("fetched_at") or "")[:10] or "unknown"
    note = ("Night listings whose category is comedy, music, theatre, a tour, or a cruise, "
            "or whose title names jazz, a museum, karaoke, bowling, an arcade, or skating. "
            "Daytime rows stay off this board. Bar and club rows stay on Tonight. "
            "Ticketmaster links, when a listing has one, are the event URL. "
            f"Feed checked {fetched}.")
    picks = present.events_html(
        rows, "Still ahead in the feed", note,
        "No comedy, music, theatre, tour, or cruise listing in the latest feed is still ahead after 5pm. "
        "That means the feed did not include one, not that the city is dark.",
    ).replace('class="whats-on"', 'class="whats-on" id="picks"', 1)
    answer = _require_words(
        "beyond the bar",
        "A night in New York that is not a bar can be a comedy room, live music, a harbor cruise, "
        "the December lights, or an observation deck. This page links guides already on this site "
        "and feed events that are still ahead. It does not rank a room or invent a price, an hour, or a rating.")
    faqs = [
        ("What can you do at night in NYC that isn't a bar?",
         "Comedy rooms, live music, a harbor cruise, December lights, and an observation deck are the non-bar nights this site can point to. Comedy Cellar, Gotham Comedy Club, The Stand, and New York Comedy Club publish their own rooms. Circle Line evening cruises leave from Pier 83 and Pier 16. The holiday guide covers Dyker Heights, the Rockefeller tree, and Bryant Park. This page does not rank them and does not invent a price."),
        ("Is there NYC nightlife without drinking?",
         "A comedy ticket, a sightseeing cruise, Bryant Park's rink, and the Dyker Heights lights do not require you to drink. Harbor Lights has a full bar on board, and alcohol service in New York is 21 and over. The under-21 guide lists which checked rooms let some people under 21 in. This page does not certify any place as dry."),
        ("Which NYC comedy clubs are on this site?",
         "Comedy Cellar at 117 MacDougal Street, plus Village Underground and Fat Black Pussycat at 130 West 3rd Street. Gotham Comedy Club at 208 West 23rd Street. The Stand at 116 East 16th Street and The Stand West at 407 West 15th Street. New York Comedy Club at 241 East 24th Street, 85 East 4th Street, and 236 West 78th Street. The comedy guide does not rank them. Prices and the two-item minimum are on that guide, from the clubs' own sites on November 16, 2026."),
        ("What is there to do late in NYC in December?",
         "Time Out's November 20, 2026 guide says Dyker Heights is best from mid-December through New Year's Eve, between dusk and 9pm, and the walk is free. Bryant Park's rink and The Lodge stay open until midnight from November 19 through January 3. The Rockefeller tree page says the tree stays up through mid-January 2027. The lighting ceremony was December 2, 2026, from 7:00 to 10:00 p.m., with no public ticket."),
        ("Are museums or observation decks open at night?",
         "This site has not checked a late-museum schedule. Rockefeller Center's tree page, opened for the holiday guide, lists Holiday Top of the Rock timed admission from $49. That is an observation-deck ticket, not a ticket for the street. That page says to check back for visiting hours beyond the December 2 ceremony. The Klook card is a booking link. This page does not copy an hour from it."),
        ("Where are karaoke, arcades, and bowling at night in NYC?",
         "This site has not checked a karaoke room, an arcade, or a bowling alley, so none is recommended here. If the events feed includes one that has not already ended, it appears in the picks on this page. A missing listing means the feed did not include it."),
    ]
    stops = (
        ("C", "Comedy", "Rooms", u("/guides/nyc-comedy-clubs.html")),
        ("J", "Jazz", "Live", u("/venues/public-records.html")),
        ("I", "Immersive", "Theme", u("/venues/house-of-yes.html")),
        ("H", "Harbor", "Pier 83", u("/plans/nyc-dinner-cruises.html")),
        ("D", "Deck", "Ticket", u("/guides/nyc-holiday-nights.html") + "#tree"),
        ("G", "Games", "Unchecked", "#games"),
        ("W", "Winter", "December", u("/guides/nyc-holiday-nights.html")),
    )
    route = "".join(
        f'<li><a href="{href}"><b>{letter}</b><span>{e(label)}</span><time>{e(when)}</time></a></li>'
        for letter, label, when, href in stops
    )
    board = "".join((
        present.plan_poster(
            u("/guides/nyc-comedy-clubs.html"), "Comedy clubs",
            "Four rooms the clubs publish. The guide does not rank them.",
            "Read", "comedy-cellar", "The Comedy Cellar building"),
        present.plan_poster(
            u("/venues/public-records.html"), "Jazz and live music",
            "Public Records, Gowanus: a Sound Room and a listening bar.",
            "Open", "public-records", "The Westerlies at Public Records, June 2025"),
        present.plan_poster(
            u("/venues/house-of-yes.html"), "Immersive",
            "House of Yes, Bushwick. Themed parties. Dress to express.",
            "Open", "house-of-yes", "A performance at House of Yes in Bushwick"),
        present.plan_poster(
            u("/plans/nyc-dinner-cruises.html"), "Harbor cruises",
            "Pier 83 and Pier 16. Timing is on the cruise guide.",
            "Read", "circle-line-pier-83", PIER83_ALT),
        present.plan_poster(
            u("/guides/nyc-holiday-nights.html") + "#tree", "Observation deck",
            "No late-museum hours here. The tree page lists a Top of the Rock ticket.",
            "Read", "rockefeller-tree",
            "The Rockefeller Center Christmas tree at night on December 2, 2023. Not the observation deck."),
        present.plan_poster(
            u("/guides/nyc-holiday-nights.html"), "December nights",
            "Dyker lights, the tree, and Bryant Park until midnight.",
            "Read", "bryant-winter-village",
            "The rink at Bank of America Winter Village in Bryant Park, with the New York Public Library behind it."),
    ))
    viator_photos = {
        "comedy": ("comedy-cellar", "The Comedy Cellar building"),
        "night-tours": ("home", "An East Village sidewalk at night"),
        "sunset-cruise": ("circle-line-pier-83", PIER83_ALT),
        "dyker-lights": ("dyker-heights", "Christmas decorations on a Dyker Heights street, December 2025."),
    }
    klook_photos = {
        "top-of-the-rock": ("rockefeller-tree", "The Rockefeller Center Christmas tree at night on December 2, 2023. Not the observation deck."),
        "harbor-lights": ("circle-line-pier-83", PIER83_ALT),
        "lion-king": ("home", "An East Village sidewalk at night"),
        "citypass": ("bachelorette-night", HARBOR_ALT),
    }
    book = present.poster_row(
        _offer_posters(("comedy", "night-tours", "sunset-cruise", "dyker-lights"),
                       "nynightlife-beyond-the-bar", "beyond-the-bar", viator_photos),
        "Book a night that is not a bar",
        "Viator searches for comedy tickets, night tours, and a sunset cruise, plus the Dyker Heights lights tour. "
        "Separate from the guides above. The comedy photo is the Comedy Cellar building. The sidewalk photo is not a tour. "
        "The pier photo is Pier 83. The Dyker photo is a decorated street in December 2025, not the bus. " + affiliates.NOTE,
        u("/affiliate-disclosure.html"), "book")
    ahead = present.poster_row(
        _offer_posters(("top-of-the-rock", "harbor-lights", "lion-king", "citypass"),
                       "nynightlife-beyond-the-bar", "klook:beyond-the-bar", klook_photos, partner="klook"),
        "Book ahead",
        "Klook listings for Top of the Rock, Harbor Lights, The Lion King, and New York CityPASS. "
        "This page does not copy a price or an hour from them. The tree photo is the 2023 Rockefeller Center Christmas tree, not the observation deck. "
        "The pier photo is Pier 83. The sidewalk photo is not the show. The skyline photo is not the pass. " + affiliates.NOTE,
        u("/affiliate-disclosure.html"), "book-ahead")
    media = H["picture"](
        "bryant-winter-village",
        "The rink at Bank of America Winter Village in Bryant Park, with the New York Public Library behind it.",
        "(min-width: 1040px) 1016px, calc(100vw - 36px)", eager=True)
    chips = "".join(f"<li>{e(c)}</li>" for c in ("Comedy", "Jazz", "Harbor", "December"))
    hero = f"""<header class="guide-hero has-photo">
<div class="route-glow" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i><i></i></div>
<div class="guide-hero-media">{media}</div>
<div class="guide-hero-copy">
<p class="eyebrow">New York City · not a bar</p>
<h1>Beyond the bar</h1>
<ul class="hood-chips">{chips}</ul>
</div></header>"""
    answer_html = (
        f'<aside class="short-answer" id="short"><p class="label">Short answer</p><p>{e(answer)}</p>'
        f'<p class="fresh">Updated <time datetime="2026-12-08">2026-12-08</time></p></aside>'
    )
    body = f"""{hero}
<p class="credit">Photo: {credit}. The rink at Bank of America Winter Village. Not a bar, and not a December 2026 hour.</p>
{answer_html}
{present.jump_nav([("board", "The board"), ("games", "Games"), ("picks", "In the feed"), ("book", "Book"), ("book-ahead", "Book ahead"), ("questions", "Questions")])}
<section class="route-block" id="board"><h2>Seven ways off the bar</h2>
<p class="small">A route, not a ranking and not a show time. Harbor Lights leaves Pier 83 at 7pm for most of the year, and at 6pm from January through March. That fact is on the cruise guide. The other stops are kinds of night.</p>
<ol class="route" aria-label="Nights that are not a bar">{route}</ol>
<div class="aff-row">{board}</div>
<article class="tip" id="games"><span class="chip">Karaoke, arcades, bowling</span><p>This site has not checked a karaoke room, an arcade, or a bowling alley, so none is recommended here. If the events feed lists one that has not ended, it shows in the picks below.</p></article>
<p class="small">Same doors: <a href="{u('/plans/nyc-night-tours.html')}">night tours</a>, <a href="{u('/plans/nyc-boat-party.html')}">boat party</a>, <a href="{u('/guides/under-21-nyc-bars-clubs.html')}">under 21</a>, <a href="{u('/guides/free-things-to-do-nyc-at-night.html')}">free at night</a>, <a href="{u('/tonight/')}">tonight</a>, and <a href="{u('/this-weekend/')}">this weekend</a>.</p>
</section>
{picks}
{book}
{ahead}
{present.faq_html(faqs)}
{present.related_links([
    ("Comedy clubs", u("/guides/nyc-comedy-clubs.html")),
    ("Night tours", u("/plans/nyc-night-tours.html")),
    ("Dinner cruises", u("/plans/nyc-dinner-cruises.html")),
    ("Boat party", u("/plans/nyc-boat-party.html")),
    ("Holiday nights", u("/guides/nyc-holiday-nights.html")),
    ("Free at night", u("/guides/free-things-to-do-nyc-at-night.html")),
    ("Under 21", u("/guides/under-21-nyc-bars-clubs.html")),
    ("Tonight", u("/tonight/")),
    ("This weekend", u("/this-weekend/")),
    ("Public Records", u("/venues/public-records.html")),
    ("House of Yes", u("/venues/house-of-yes.html")),
])}"""
    schema = [
        {"@context": "https://schema.org", "@type": "WebPage",
         "name": "Beyond the bar", "url": SITE + path,
         "description": "Comedy, live music, harbor cruises, and December lights for a New York night that is not a bar. Guides we checked, plus the events feed. No invented prices or hours.",
         "dateModified": "2026-12-08"},
        present.faq_schema(faqs),
        present.item_list("NYC nights that are not a bar", [
            ("Comedy clubs", "/guides/nyc-comedy-clubs.html"),
            ("Jazz and live music", "/venues/public-records.html"),
            ("Immersive nights", "/venues/house-of-yes.html"),
            ("Harbor and skyline cruises", "/plans/nyc-dinner-cruises.html"),
            ("NYC night tours", "/plans/nyc-night-tours.html"),
            ("Boat party", "/plans/nyc-boat-party.html"),
            ("December lights and skating", "/guides/nyc-holiday-nights.html"),
            ("Free at night", "/guides/free-things-to-do-nyc-at-night.html"),
            ("Under 21", "/guides/under-21-nyc-bars-clubs.html"),
            ("Tonight", "/tonight/"),
            ("This weekend", "/this-weekend/"),
        ] + [(ev.get("title") or "Event", "/beyond-the-bar/#picks") for ev in rows]),
    ]
    schema += [s for s in (present.event_schema(ev) for ev in rows) if s]
    title = "Beyond the bar: NYC nights that aren't bars | NY Nightlife"
    if len(title) > 60:
        raise SystemExit(f"title over 60 characters ({len(title)}): {title}")
    desc = ("Comedy, live music, harbor cruises, and December lights for a New York night that is not a bar. "
            "Guides we checked, plus the events feed. No invented prices or hours.")
    write("/beyond-the-bar/index.html", page(
        title, desc, path, body,
        schema, "no-bar beyond-page",
        image="/img/og/beyond-the-bar.jpg",
        img_alt="Beyond the bar: a New York night that is not a bar",
        crumb_label="Beyond the bar"))
    return path, "2026-12-08"


def guides_hub(page, write, u, vs):
    """Index of the nine checked guides. Hooks and FAQ lines are copied from those pages.

    Tile dates are the date each guide already prints (a venue check, a statute
    check, or the guide's own updated line). This page does not add a fact.
    """
    import extras
    import present
    path = "/guides/"
    open_vs = [v for v in vs if v.get("status") != "closed"]
    dress_day = max((v.get("checked") or "2026-10-18") for v in open_vs)
    close_day = max(dress_day, extras.LAW_CHECKED)
    speak_vs = _pick(vs, (
        "please-dont-tell", "the-back-room", "attaboy", "employees-only", "death-and-co"))
    speak_day = max(_checked(speak_vs), _recheck_day(speak_vs) or "2026-10-18")
    roof_day = _checked(_pick(vs, (
        "230-fifth-rooftop", "harriets-rooftop", "le-bain", "magic-hour-rooftop", "mr-purple",
        "ophelia-lounge", "phd-rooftop-lounge", "somewhere-nowhere", "westlight")))
    # guide_under21 stamps the page 2026-12-07. Venue rows on that page keep their own checks.
    under_day = "2026-12-07"
    answer = _require_words(
        "guides hub",
        "Nine checked guides cover the door, the room, and the season. Dress, age, and the 4am close are the door. "
        "Speakeasies, rooftops, comedy, and free nights are where to go. Holiday nights and New Year's Eve are the season. "
        "Each page only states what we could verify. This page does not rank them.")
    faqs = [
        ("What time do NYC bars close?",
         "4am. New York State law stops on-premises alcohol sales at 4am in all five boroughs, and drinks must be finished by 4:30am. Many places close earlier. The closing-time guide cites that rule. Its citation does not describe a New Year's Eve exception."),
        ("Can you drink in a NYC bar under 21?",
         "No. New York law says no one may sell or give alcohol to anyone under 21, and under-21s may not possess it intending to drink. Some checked bars and clubs still let some under-21s in, at some times, with conditions. That list is the under-21 guide."),
        ("Which comedy clubs are in these guides?",
         "Comedy Cellar, Gotham Comedy Club, The Stand, and New York Comedy Club. The comedy guide copies what those clubs published on their own sites on November 16, 2026, and it does not rank them."),
        ("What can you do for free in NYC at night?",
         "The Staten Island Ferry is free and runs 24 hours a day between Whitehall and St. George. In December, the Dyker Heights lights are a free walk and Bryant Park lists skate admission as free, with the rink open until midnight through January 3. The free-at-night guide does not invent museum hours."),
    ]
    tiles = (
        ("door", "t-dress", "art-hatch", "Door", "Dress codes",
         "Dress, age, and cover, in one table.", dress_day, "Checked", "DR",
         present.signal_line("bar"), "/guides/nyc-dress-codes.html"),
        ("door", "t-age", "art-ring", "21+", "Under 21",
         "Some rooms let you in. A drink is still 21.", under_day, "Updated", "21",
         present.signal_line("nightlife"), "/guides/under-21-nyc-bars-clubs.html"),
        ("door", "t-close", "art-scan", "4am", "Closing time",
         "Sales stop at 4am. Finish by 4:30.", close_day, "Checked", "4A",
         present.signal_line("music"), "/guides/nyc-bar-closing-time.html"),
        ("rooms", "t-speak", "art-slit", "Hidden", "Speakeasies",
         "Phone booth, an alley, and walk-in bars.", speak_day, "Checked", "AB",
         present.signal_line("theatre"), "/guides/nyc-speakeasies.html"),
        ("rooms", "t-roof", "art-sky", "Roof", "Rooftop bars",
         "Nine checked places with a roof. Not a ranking.", roof_day, "Checked", "RF",
         present.signal_line("rooftop"), "/guides/nyc-rooftop-bars.html"),
        ("rooms", "t-comedy", "art-spot", "Comedy", "Comedy clubs",
         "Four clubs, from their own sites.", MONEY_CHECKED, "Checked", "CC",
         present.signal_line("comedy"), "/guides/nyc-comedy-clubs.html"),
        ("rooms", "t-free", "art-wave", "Free", "Free at night",
         "The ferry runs all night, and it is free.", FREE_CHECKED, "Checked", "24",
         present.signal_line("park"), "/guides/free-things-to-do-nyc-at-night.html"),
        ("season", "t-holiday", "art-spark", "Dec", "Holiday nights",
         "Dyker lights, the tree, Bryant Park.", HOLIDAY_CHECKED, "Checked", "DEC",
         present.signal_line("festival"), "/guides/nyc-holiday-nights.html"),
        ("season", "t-nye", "art-dial", "Dec 31", "New Year's Eve",
         "Ball drop is December 31, 2026. No price copied.", NYE_CHECKED, "Checked", "31",
         present.signal_line("cruise"), "/guides/nyc-new-years-eve.html"),
    )
    by_rail = {"door": [], "rooms": [], "season": []}
    for n, (rail, slot, art, chip, title, hook, day, stamp, glyph, line, href) in enumerate(tiles, 1):
        by_rail[rail].append(
            f'<a class="g-tile {e(slot)} {e(art)}" href="{u(href)}" style="--line:{line}">'
            f'<span class="g-art" aria-hidden="true"><b>{e(glyph)}</b></span>'
            f'<span class="g-chip">{e(chip)}</span>'
            f'<span class="g-idx" aria-hidden="true">{n:02d}</span>'
            f'<span class="g-copy"><span class="g-t">{e(title)}</span>'
            f'<span class="g-hook">{e(hook)}</span>'
            f'<time class="g-fresh" datetime="{e(day)}">{e(stamp)} {e(day)}</time></span>'
            f'<span class="route-sweep" aria-hidden="true"><i></i></span></a>'
        )
    def rail(section_id, letter, kicker, heading, kind):
        cards = "\n".join(by_rail[kind])
        return (
            f'<section class="g-rail-block" id="{e(section_id)}">'
            f'<p class="eyebrow"><span class="line-mark" aria-hidden="true">{e(letter)}</span>{e(kicker)}</p>'
            f"<h2>{e(heading)}</h2>"
            f'<div class="g-rail is-{e(kind)}">{cards}</div></section>'
        )
    book = affiliates.block(
        ("comedy", "rooftop-speakeasy", "night-tours"),
        "nynightlife-guides-hub", "guides-hub", u, "Book a night",
        "Viator searches for comedy, a rooftop or speakeasy tour, and night tours. "
        "Separate from the guides above. " + affiliates.NOTE,
        heading_id="book")
    book += affiliates.klook_block(
        ("top-of-the-rock", "harbor-lights"),
        "klook:guides-hub", u, "Book ahead",
        "Klook listings for Top of the Rock and Harbor Lights. Separate from the guides above. "
        "This page does not copy a price or an hour from them. " + affiliates.NOTE,
        heading_id="book-ahead")
    route = (
        '<ol class="route" aria-label="Three guide rails">'
        '<li><a href="#door"><b>1</b><span>Door</span><time>Get in</time></a></li>'
        '<li><a href="#rooms"><b>2</b><span>Rooms</span><time>Where</time></a></li>'
        '<li><a href="#season"><b>3</b><span>Season</span><time>Now</time></a></li>'
        "</ol>"
    )
    hero = f"""<header class="guide-hero guides-hero">
<div class="route-glow" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i><i></i></div>
<div class="guide-hero-copy">
<p class="fresh">Updated <time datetime="{FREE_CHECKED}">{FREE_CHECKED}</time></p>
<p class="eyebrow">New York City · nine guides</p>
<h1>NYC nightlife<br><span>guides</span></h1>
{route}
</div></header>"""
    answer_html = present.answer_box(answer).replace(
        'class="short-answer"', 'class="short-answer" id="short"', 1)
    body = f"""{hero}
{answer_html}
{present.jump_nav([("door", "Get in"), ("rooms", "Where"), ("season", "Season"), ("book", "Book"), ("questions", "Questions")])}
{rail("door", "1", "The door", "Get in the door", "door")}
{rail("rooms", "2", "The room", "Where to go", "rooms")}
{rail("season", "3", "The season", "Seasonal", "season")}
{book}
{present.faq_html(faqs)}
{present.related_links([
    ("Tonight", u("/tonight/")),
    ("This weekend", u("/this-weekend/")),
    ("Venues", u("/venues/")),
    ("Beyond the bar", u("/beyond-the-bar/")),
    ("Group nights", u("/plans/")),
])}"""
    title = "NYC nightlife guides | NY Nightlife"
    if len(title) > 60:
        raise SystemExit(f"title over 60 characters ({len(title)}): {title}")
    desc = ("Nine checked NYC nightlife guides: dress codes, the 4am close, under 21, "
            "speakeasies, rooftops, comedy, free nights, holidays, and New Year's Eve.")
    schema = [
        {"@context": "https://schema.org", "@type": "CollectionPage",
         "name": "NYC nightlife guides", "url": SITE + path,
         "description": desc, "dateModified": FREE_CHECKED},
        present.item_list("NYC nightlife guides", [
            ("Dress codes", "/guides/nyc-dress-codes.html"),
            ("Under 21", "/guides/under-21-nyc-bars-clubs.html"),
            ("Closing time", "/guides/nyc-bar-closing-time.html"),
            ("Speakeasies", "/guides/nyc-speakeasies.html"),
            ("Rooftop bars", "/guides/nyc-rooftop-bars.html"),
            ("Comedy clubs", "/guides/nyc-comedy-clubs.html"),
            ("Free at night", "/guides/free-things-to-do-nyc-at-night.html"),
            ("Holiday nights", "/guides/nyc-holiday-nights.html"),
            ("New Year's Eve", "/guides/nyc-new-years-eve.html"),
        ]),
        present.faq_schema(faqs),
    ]
    write("/guides/index.html", page(
        title, desc, path, body, schema, "no-bar guides-hub",
        image="/img/og/site.jpg",
        img_alt="NYC nightlife guides",
        crumb_label="Guides"))
    return path, FREE_CHECKED


TREE_ALT = "The Rockefeller Center Christmas tree at night on December 2, 2023. Not the observation deck."
SAKS_ALT = "Saks Fifth Avenue holiday light show. The photo is the 2020 show, not this year's."
NIGHT_TOURS_CAMPAIGN = "nynightlife-night-tours"


def night_tours(page, write, u, actions, H):
    """Night tours after dark. Links are existing Viator searches and Klook portal URLs.

    No new product id, price, rating, duration, or schedule. Harbor and deck facts
    stay the ones already written on the boat and holiday pages.
    """
    import present
    path = "/plans/nyc-night-tours.html"
    photos = {
        "night-tours": ("home", "An East Village sidewalk at night. Not a tour."),
        "holiday-lights-bus": ("saks-light-show", SAKS_ALT),
        "bar-crawls": ("employees-only", "Employees Only"),
        "rooftop-speakeasy": ("230-fifth-rooftop", "230 Fifth Rooftop"),
        "comedy": ("comedy-cellar", "The Comedy Cellar building"),
        "sunset-cruise": ("pier-16-seaport", PIER16_ALT),
        "harbor-lights": ("circle-line-pier-83", PIER83_ALT),
        "top-of-the-rock": ("rockefeller-tree", TREE_ALT),
    }
    vibe = _vibe_posters((
        ("Good", "good", "night-tours", "night-tours",
         "A Viator search for New York City night tours. Not one named bus, walk, or flight.", "viator"),
        ("Better", "better", "harbor-lights", "klook:night-tours",
         "Circle Line's evening Harbor Lights cruise.", "klook"),
        ("Best", "best", "top-of-the-rock", "klook:night-tours",
         "An observation-deck ticket. The photo is the 2023 tree, not the deck.", "klook"),
    ), NIGHT_TOURS_CAMPAIGN, photos)
    book = _offer_posters(
        ("night-tours", "holiday-lights-bus", "bar-crawls", "rooftop-speakeasy", "comedy", "sunset-cruise"),
        NIGHT_TOURS_CAMPAIGN, "night-tours", photos)
    book += _offer_posters(
        ("harbor-lights", "top-of-the-rock"),
        NIGHT_TOURS_CAMPAIGN, "klook:night-tours", photos, partner="klook")
    faqs = [
        ("What is a simple way to see New York after dark?",
         "Start at an observation deck, then Circle Line's Harbor Lights cruise from Pier 83, then a comedy room or the NYC night tours search. Harbor Lights is a two-hour sightseeing cruise from Pier 83. The holiday guide's tree page lists Holiday Top of the Rock timed admission from $49, and it says to check back for visiting hours beyond the December 2, 2026 ceremony. This page does not add a clock time for the deck."),
        ("Where do Harbor Lights and Top of the Rock book from this page?",
         "Harbor Lights is the Klook listing for Circle Line's evening cruise. Top of the Rock is the Klook observation-deck listing. The other cards are Viator searches, plus the holiday lights bus already in our catalog. This page does not copy a price or an hour from the Klook cards."),
        ("Do you list a night bus, a ghost walk, a helicopter flight, or the Brooklyn Bridge?",
         "Not as a separate checked product. The NYC night tours card is a Viator search. Use it for a night bus, a ghost walk, a helicopter flight, or the Brooklyn Bridge. The holiday lights bus card is the NYC holiday lights tour, not a year-round night-bus timetable. Read the listing before you pay. This page does not print a price or a schedule for those."),
        ("What time does Harbor Lights leave?",
         "Circle Line's schedule lists Harbor Lights at 7pm in off-peak, shoulder, and peak seasons, and at 5pm in the winter season it dates January 5 to March 5. Its comparison page instead says 6pm from January through March. Check the operator's calendar. The boat party page has the sources. Checked 2026-11-16."),
        ("Can you do this night without drinking?",
         "A comedy ticket and a sightseeing cruise do not require you to drink. Harbor Lights has a full bar on board, and alcohol service in New York is 21 and over. The under-21 guide lists which checked rooms let some people under 21 in. This page does not certify any tour as dry."),
        ("What can you do after dark without paying for a tour?",
         "The free-at-night guide covers the Staten Island Ferry, the Dyker Heights lights walk, and Bryant Park skate admission. Those are not tickets on this page. A paid deck, cruise, or tour search is a different booking."),
    ]
    if len(faqs) < 5 or len(faqs) > 6:
        raise SystemExit(f"night tours FAQ count {len(faqs)}")
    short = _require_words(
        "night tours",
        "Start with an observation deck, then Circle Line Harbor Lights from Pier 83, then a comedy room or the NYC night tours search. "
        "Use that search for a night bus, a ghost walk, a helicopter flight, or the Brooklyn Bridge. "
        "This page names no product, price, or schedule for those.")
    credit = f'<a href="{e(HARBOR_PHOTO["page"])}" rel="noopener">{e(HARBOR_PHOTO["credit"])}</a> · {e(HARBOR_PHOTO["license"])}'
    media = H["picture"]("bachelorette-night", HARBOR_ALT, "100vw", eager=True)
    quick = (
        ("Deck", "Observation deck", "Rockefeller Center", u("/guides/nyc-holiday-nights.html") + "#tree",
         "rockefeller-tree", TREE_ALT),
        ("Cruise", "Harbor Lights", "Pier 83", u("/plans/nyc-boat-party.html"),
         "circle-line-pier-83", PIER83_ALT),
        ("Late", "Comedy clubs", "Or a night-tour search", u("/guides/nyc-comedy-clubs.html"),
         "comedy-cellar", "The Comedy Cellar building"),
    )
    stops = (
        ("D", "Deck", "Tree page", u("/guides/nyc-holiday-nights.html") + "#tree"),
        ("H", "Harbor", "Pier 83", u("/plans/nyc-boat-party.html")),
        ("L", "Late", "Comedy", u("/guides/nyc-comedy-clubs.html")),
    )
    tips = present.tip_row((
        ("Route",
         "Deck, then Harbor Lights from Pier 83, then a comedy room or the night-tours search. These stops are not next door to each other, and this is not a walking map."),
        ("Cost",
         "This page does not print a tour price. The holiday guide quotes Holiday Top of the Rock from $49 on the tree page. Harbor Lights groups of 15 or more can ask Circle Line for special pricing. That rate is not printed."),
        ("Booking",
         "Book Harbor Lights and Top of the Rock on the labeled cards. Night buses, ghost walks, helicopter flights, and the Brooklyn Bridge are not separate products here. Read the listing the search opens."),
    ))
    related = present.related_links((
        ("Boat party", u("/plans/nyc-boat-party.html")),
        ("Dinner cruises", u("/plans/nyc-dinner-cruises.html")),
        ("Free at night", u("/guides/free-things-to-do-nyc-at-night.html")),
        ("Comedy clubs", u("/guides/nyc-comedy-clubs.html")),
        ("Holiday nights", u("/guides/nyc-holiday-nights.html")),
        ("Beyond the bar", u("/beyond-the-bar/")),
        ("Under 21", u("/guides/under-21-nyc-bars-clubs.html")),
        ("Group nights", u("/plans/")),
    ))
    body = present.guide_hero(
        "NYC night tours", "After dark · not a ranking", "2026-12-16",
        ["Rockefeller Center", "Pier 83", "Comedy", "Harbor"], media) + f"""
<p class="credit">Photo: {credit}. Lower Manhattan at sunset from the harbor. Not a tour bus, and not the observation deck.</p>
{present.sixty_block(present.answer_box(short), quick, "Night tours in three stops")}
{present.route_stops(stops, "Night tours from the deck to late", note="A route line, not a walking map. Each stop is a page on this site.")}
{present.jump_nav([("sixty", "60 seconds"), ("route", "Route"), ("stops", "Stops"), ("vibe", "Vibe"), ("tips", "Tips"), ("book", "Book"), ("questions", "Questions"), ("related", "Related"), ("sources", "Sources")])}
<h2 id="stops">Three stops</h2>
<p class="lede">An observation deck, Harbor Lights, then comedy or a night-tour search. These are not next door to each other, and this is not a ranking. The third stop is comedy clubs, or a night-tour search. The tree photo is the 2023 Rockefeller Center Christmas tree, not the observation deck. The pier photo is Pier 83. The comedy photo is the Comedy Cellar building.</p>
<p>Harbor Lights facts are on <a href="{u('/plans/nyc-boat-party.html')}">NYC boat party</a>. Piers for the other evening boats are on <a href="{u('/plans/nyc-dinner-cruises.html')}">dinner and sunset cruises</a>. The tree page's deck ticket is on <a href="{u('/guides/nyc-holiday-nights.html')}#tree">holiday nights</a>. A night that does not need a ticket is on <a href="{u('/guides/free-things-to-do-nyc-at-night.html')}">free things to do in NYC at night</a>.</p>
{present.vibe_row(vibe)}
{tips}
{present.poster_row(book, "Night tour options", "Viator searches for night tours, bar crawls, a rooftop or speakeasy tour, comedy, and a sunset cruise, plus the holiday lights bus already in the catalog, and Klook listings for Harbor Lights and Top of the Rock. Night buses, ghost walks, helicopter flights, and the Brooklyn Bridge are not separate products on this page. Use the NYC night tours search for those. The holiday lights card is that bus tour, not a year-round night-bus timetable. The sidewalk photo is not a tour. The tree photo is the 2023 Rockefeller Center Christmas tree, not the deck. The pier photo is Pier 83. The Saks photo is the 2020 light show, not the bus. The Comedy Cellar photo is the building. " + affiliates.NOTE, u("/affiliate-disclosure.html"), "book")}
{present.faq_html(faqs)}
{related}
<h2 id="sources">Sources</h2>
<p class="small">Checked 2026-11-16. That date is the Harbor Lights check on the boat party page. The tree page was opened on 2026-11-25. This page adds no price or clock time of its own.</p>
<ol class="sources">
<li>Circle Line Harbor Lights: <a href="https://www.circleline.com/sightseeing-cruises/harbor-lights" rel="nofollow noopener">Harbor Lights cruise</a></li>
<li>Circle Line evening cruises: <a href="https://www.circleline.com/about/nyc-cruise-guide/NYC-Sunset-and-Night-Cruises-Compared" rel="nofollow noopener">Sunset and night cruises compared</a></li>
<li>Circle Line schedule: <a href="https://www.circleline.com/schedule" rel="nofollow noopener">2026 cruise schedule</a></li>
<li>Rockefeller Center, the tree: <a href="{ROCK_TREE}" rel="nofollow noopener">rockefellercenter.com/christmas-tree</a></li>
<li>Boat write-up: <a href="{u('/plans/nyc-boat-party.html')}">NYC boat party</a></li>
<li>Comedy rooms: <a href="{u('/guides/nyc-comedy-clubs.html')}">NYC comedy clubs</a></li>
</ol>"""
    btns = (f'<a class="btn primary" href="#book">See night tours</a>'
            f'<a class="btn quiet" href="{u("/plans/nyc-boat-party.html")}">Boat party</a>')
    disclose = "Affiliate links are labeled. We did not invent a tour price or a schedule. Harbor Lights facts checked 2026-11-16."
    _money_page(
        page, write, path,
        "NYC Night Tours After Dark | NY Nightlife",
        "See New York after dark: an observation deck, Harbor Lights from Pier 83, then comedy or a night-tour search. No invented price or schedule.",
        body + actions(btns, disclose), faqs,
        "NYC night tours after dark",
        body_class="tall-bar plan-night",
        extra_schema=[present.item_list("NYC night tours", [
            ("Observation deck", "/guides/nyc-holiday-nights.html#tree"),
            ("Harbor Lights", "/plans/nyc-boat-party.html"),
            ("Comedy clubs", "/guides/nyc-comedy-clubs.html"),
            ("Night tour options", path + "#book"),
            ("Free at night", "/guides/free-things-to-do-nyc-at-night.html"),
            ("Dinner cruises", "/plans/nyc-dinner-cruises.html"),
            ("Beyond the bar", "/beyond-the-bar/"),
        ])])
    return path, "2026-12-16"


def build(page, write, u, actions, fmt_date, vs, H):
    for f in sorted((ROOT / "data" / "playbooks").glob("*.json")):
        playbook(page, write, u, actions, fmt_date, json.loads(f.read_text(encoding="utf-8")), H, vs)
    cruise = cruise_guide(page, write, u, actions, fmt_date, H)
    boat = boat_party(page, write, u, actions, H, vs)
    bachelor = bachelor_party(page, write, u, actions, H, vs)
    birthday = birthday_night(page, write, u, actions, H, vs)
    tours = night_tours(page, write, u, actions, H)
    comedy = comedy_clubs(page, write, u, actions, H, vs)
    speak = speakeasies(page, write, u, actions, H, vs)
    roofs = rooftop_bars(page, write, u, actions, H, vs)
    nye = new_years_eve(page, write, u, actions, H, vs)
    holiday = holiday_nights(page, write, u, actions, H, vs)
    plans_hub(page, write, u, H)
    image_credits(page, write)
    home(page, write, u, vs, H)
    trust_pages(page, write, u)
    beyond = beyond_the_bar(page, write, u, actions, H)
    guides = guides_hub(page, write, u, vs)
    return [cruise, boat, bachelor, birthday, tours, comedy, speak, roofs, nye, holiday, beyond, guides,
            ("/plans/", MONEY_CHECKED), ("/image-credits.html", "2026-11-11")]
