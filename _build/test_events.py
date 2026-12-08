"""Fetcher tests: parks/permits filters, de-dupe, New York time, fallback, Ticketmaster terms.

Run: python _build/test_events.py
"""
import datetime as dt
import json
import os
import pathlib
import re
import sys
import urllib.parse

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import events  # noqa: E402
import present  # noqa: E402

fails = 0
NY = events.NY


def check(name, cond):
    global fails
    if not cond:
        fails += 1
        print("FAIL", name)


def at(iso):
    return dt.datetime.fromisoformat(iso).replace(tzinfo=NY)


NOW = at("2026-11-11T21:00:00")


def test_filters():
    check("zumba dropped", not events.parks_keep({
        "title": "Zumba", "categories": "Fitness | Dance Classes | Exercise Classes"}))
    check("canceled dropped", not events.parks_keep({
        "title": "CANCELED: Jazz", "categories": "Concerts"}))
    check("concert kept", events.parks_keep({
        "title": "Stage Band", "categories": "Concerts | Art"}))
    check("kids theater dropped", not events.parks_keep({
        "title": "Three Bears", "categories": "Festivals | Best for Kids | Theater"}))
    check("dance show kept", events.parks_keep({
        "title": "LoopCurrent", "categories": "Dance | Art"}))
    check("health permit dropped", not events.permits_keep({
        "event_name": "Street Health Outreach", "event_type": "Street Event"}))
    check("festival kept", events.permits_keep({
        "event_name": "Veterans Day Festival", "event_type": "Street Festival"}))
    check("soccer dropped", not events.permits_keep({
        "event_name": "Soccer - Non Regulation", "event_type": "Street Festival"}))


def test_time():
    late = events.parse_when("2026-11-15T00:30:00.000")
    check("naive time is New York", late.tzinfo is not None and late.utcoffset() == dt.timedelta(hours=-5))
    check("past midnight stays 12:30am", late.hour == 0 and late.minute == 30)
    check("utc ticketmaster converts", events.parse_when("2026-11-15T05:30:00Z").hour == 0)
    check("1am is still tonight", events.in_tonight(at("2026-11-15T00:30:00"), at("2026-11-15T01:00:00")))
    check("10pm is that night", events.in_tonight(at("2026-11-14T22:00:00"), at("2026-11-15T01:00:00")))
    check("next evening is not tonight", not events.in_tonight(at("2026-11-15T18:00:00"), at("2026-11-15T01:00:00")))
    kept = events.drop_past([
        {"start": "2026-11-11T18:00:00-05:00", "end": "2026-11-11T19:00:00-05:00"},
        {"start": "2026-11-11T22:00:00-05:00", "end": "2026-11-11T23:00:00-05:00"},
    ], NOW)
    check("ended event dropped", len(kept) == 1 and kept[0]["start"].startswith("2026-11-11T22"))


def test_weekend_window():
    wed = at("2026-11-18T18:00:00")
    begin, end = events.weekend_window(wed)
    check("wednesday points at coming friday 5am",
          begin.isoformat().startswith("2026-11-20") and begin.hour == 5)
    check("weekend ends monday 5am", end.isoformat().startswith("2026-11-23") and end.hour == 5)
    early = events.weekend_window(at("2026-11-20T03:00:00"))[0]
    check("friday 3am is still the coming friday", early.date().isoformat() == "2026-11-20")
    check("monday 1am stays on this weekend",
          events.weekend_window(at("2026-11-23T01:00:00"))[0].date().isoformat() == "2026-11-20")
    check("monday morning rolls forward",
          events.weekend_window(at("2026-11-23T10:00:00"))[0].date().isoformat() == "2026-11-27")
    rows = [
        {"title": "Fri night", "start": "2026-11-20T18:00:00-05:00", "category": "music"},
        {"title": "Thu tail", "start": "2026-11-20T03:00:00-05:00", "category": "music"},
        {"title": "Sun late", "start": "2026-11-23T01:00:00-05:00", "category": "music", "url": "https://example.com/sun"},
        {"title": "Mon day", "start": "2026-11-23T10:00:00-05:00", "category": "music"},
        {"title": "Ended", "start": "2026-11-20T12:00:00-05:00", "end": "2026-11-20T13:00:00-05:00"},
        {"title": "Listing", "listing": True, "source": "viator", "start": "2026-11-21T20:00:00-05:00"},
    ]
    now = at("2026-11-20T18:00:00")
    kept = present.weekend_events(rows, now)
    check("weekend keeps friday night and sunday night", [ev["title"] for ev in kept] == ["Fri night", "Sun late"])
    html_out = present.weekend_html(kept, now, "note")
    check("monday 1am is grouped on sunday",
          "Sunday Nov 22" in html_out and "as-h3\">Monday" not in html_out and "Sun late" in html_out)
    check("weekend line has no bare zero",
          present.weekend_line(now, 0) == "Fri–Sun Nov 20–22 · Nothing listed")
    check("weekend line counts events", present.weekend_line(now, 2) == "Fri–Sun Nov 20–22 · 2 events")
    empty = present.weekend_short(now, 0)
    check("empty weekend short answer avoids a zero", "0 event" not in empty and "No listing" in empty)
    check("weekend short answer names the days", "Friday Nov 20 through Sunday Nov 22" in present.weekend_short(now, 2))


def test_dedupe_and_fallback():
    rows = [
        {"id": "a", "title": "Stage Band", "venue_name": "Wave Hill", "start": "2026-11-15T14:00:00-05:00", "source": "nyc_parks"},
        {"id": "b", "title": "Stage Band!", "venue_name": "Wave Hill", "start": "2026-11-15T14:20:00-05:00", "source": "nyc_parks"},
        {"id": "c", "title": "Stage Band", "venue_name": "Wave Hill", "start": "2026-11-15T18:00:00-05:00", "source": "nyc_parks"},
    ]
    check("near-duplicate collapsed", len(events.dedupe(rows)) == 2)
    check("dedupe ignores input order",
          [ev["id"] for ev in events.dedupe(rows)] == [ev["id"] for ev in events.dedupe(list(reversed(rows)))])
    same_start = [
        {"id": "z", "title": "Late", "venue_name": "Hall", "start": "2026-11-15T20:00:00-05:00"},
        {"id": "m", "title": "Early id", "venue_name": "Room", "start": "2026-11-15T20:00:00-05:00"},
    ]
    check("same start sorts by id", [ev["id"] for ev in events.dedupe(same_start)] == ["m", "z"])
    route = present.route_html()
    check("route runs 5pm to 4am", 'data-hour="17"' in route and 'data-hour="28"' in route and ">4am<" in route)
    bare = present.route_html(heading=False)
    check("hero route is the line only", bare.startswith("<ol") and "<h2>" not in bare)
    previous = {"events": [
        {"id": "p", "source": "nyc_parks", "title": "Old", "venue_name": "Park", "start": "2026-11-11T22:00:00-05:00"},
        {"id": "t", "source": "ticketmaster", "title": "Show", "venue_name": "Hall",
         "start": "2026-11-12T20:00:00-05:00", "fetched_at": "2026-11-09T12:00:00-05:00"},
    ], "listings": []}
    events_out, listings, status = events.assemble(previous, {
        "nyc_parks": {"ok": False, "error": "timeout"},
        "nyc_permits": {"ok": True, "events": [], "fetched_at": "2026-11-11T21:00:00-05:00"},
        "ticketmaster": {"skipped": True, "reason": "no key"},
        "viator": {"skipped": True, "reason": "no key"},
    }, NOW)
    check("parks failure keeps last good", any(ev["id"] == "p" for ev in events_out))
    check("stale ticketmaster cache dropped", all(ev["source"] != "ticketmaster" for ev in events_out))
    check("permits success can be empty", status["nyc_permits"]["ok"] and status["nyc_permits"]["count"] == 0)
    fresh = dict(previous["events"][1], fetched_at="2026-11-11T20:00:00-05:00")
    kept, _, _ = events.assemble({"events": [fresh], "listings": []}, {
        "nyc_parks": {"ok": True, "events": []},
        "nyc_permits": {"ok": True, "events": []},
        "ticketmaster": {"ok": False, "error": "down"},
        "viator": {"skipped": True},
    }, NOW)
    check("fresh ticketmaster fallback kept", any(ev["id"] == "t" for ev in kept))
    check("no listings invented", listings == [])


def _tm(name, segment, genre="", **extra):
    ev = {
        "id": extra.get("id", name),
        "name": name,
        "test": False,
        "url": extra.get("url", "https://www.ticketmaster.com/event/" + name.replace(" ", "")),
        "dates": {"start": {"dateTime": extra.get("when", "2026-11-12T01:00:00Z")}},
        "classifications": [{"segment": {"name": segment}, "genre": {"name": genre}, "subGenre": {"name": ""}}],
        "images": extra.get("images", [
            {"url": "https://s1.ticketm.net/dam/a/big.jpg", "width": 2048, "height": 1152},
            {"url": "https://s1.ticketm.net/dam/a/mid.jpg", "width": 640, "height": 360, "fallback": False},
            {"url": "https://evil.example/x.jpg", "width": 640, "height": 360},
        ]),
        "priceRanges": [{"min": 45}],
        "_embedded": {"venues": [{
            "name": extra.get("venue", "Brooklyn Steel"),
            "city": {"name": "Brooklyn"},
            "state": {"stateCode": "NY"},
            "location": {"latitude": "40.719", "longitude": "-73.957"},
        }]},
    }
    return ev


def test_ticketmaster():
    check("no seatgeek or RA", not (events.FETCH_HOSTS & events.BLOCKED_HOSTS))
    for bad in ("https://api.seatgeek.com/2/events", "https://ra.co/events"):
        try:
            events.fetch(bad)
            check("refused " + bad, False)
        except ValueError:
            pass
    music = events._tm_one(_tm("Band", "Music", "Rock"), "2026-11-11T21:00:00-05:00")
    comedy = events._tm_one(_tm("Comic", "Arts & Theatre", "Comedy"), "2026-11-11T21:00:00-05:00")
    theatre = events._tm_one(_tm("Play", "Arts & Theatre", "Theatre"), "2026-11-11T21:00:00-05:00")
    night = events._tm_one(_tm("DJ", "Music", "Dance/Electronic"), "2026-11-11T21:00:00-05:00")
    sport = events._tm_one(_tm("Knicks", "Sports", "Basketball"), "2026-11-11T21:00:00-05:00")
    check("music", music and music["category"] == "music")
    check("comedy", comedy and comedy["category"] == "comedy")
    check("theatre", theatre and theatre["category"] == "theatre")
    check("nightlife", night and night["category"] == "nightlife")
    check("sports dropped", sport is None)
    check("image hotlinked not stored", music["image_url"].endswith("/mid.jpg") and not music.get("image_local")
          and "_image_remote" not in music)
    check("off-cdn image refused", not events.tm_image_ok("https://evil.example/x.jpg"))
    check("ticket url has no affiliate", "pid=" not in music["url"] and "campaign=" not in music["url"]
          and music["url"].startswith("https://www.ticketmaster.com/event/"))
    check("http upgraded", events._tm_url("http://www.ticketmaster.com/e/1").startswith("https://"))
    check("javascript url dropped", events._tm_url("javascript:alert(1)") == "")
    jersey = _tm("NJ", "Music", "Rock", venue="Prudential Center")
    jersey["_embedded"]["venues"][0]["location"] = {"latitude": "40.733", "longitude": "-74.171"}
    jersey["_embedded"]["venues"][0]["city"] = {"name": "Newark"}
    jersey["_embedded"]["venues"][0]["state"] = {"stateCode": "NJ"}
    check("outside nyc dropped", events._tm_one(jersey, "2026-11-11T21:00:00-05:00") is None)

    os.environ["TICKETMASTER_API_KEY"] = "test-key-not-real"
    seen = []

    def get_json(url):
        seen.append(url)
        if "classificationName=dance" in url:
            raise ValueError("unknown classification")
        if "comedy" in url:
            return {"_embedded": {"events": [_tm("Comic", "Arts & Theatre", "Comedy")]}}
        if "Arts" in url or "Theatre" in url:
            return {"_embedded": {"events": [_tm("Play", "Arts & Theatre", "Theatre")]}}
        return {"_embedded": {"events": [_tm("Band", "Music", "Rock"), _tm("DJ", "Music", "Dance/Electronic")]}}

    try:
        rows = events.fetch_ticketmaster(get_json, NOW)
    finally:
        os.environ.pop("TICKETMASTER_API_KEY", None)
    check("four queries and a bad one is skipped", len(seen) == 4 and rows and len(rows) == 4)
    check("queries ask for music comedy theatre dance",
          any("classificationName=music" in u for u in seen)
          and any("comedy" in u for u in seen)
          and any("Arts" in u for u in seen)
          and any("classificationName=dance" in u for u in seen))
    check("no affiliate on the request", all("campaign=" not in u and "pid=" not in u for u in seen))
    check("key not echoed into rows", all("test-key-not-real" not in json_row(r) for r in rows))
    card = present.event_card(music)
    check("card hotlinks the event image", 'src="https://s1.ticketm.net/dam/a/mid.jpg"' in card)
    check("card links the event url", music["url"] in card and "sponsored" not in card)
    check("card attributes ticketmaster", "Ticketmaster" in card)
    os.environ.pop("TICKETMASTER_API_KEY", None)
    check("missing key skips", events.fetch_ticketmaster(get_json, NOW) is None)


def _bare_zero(text):
    return bool(re.search(r"(^|[^\d])0 (events|tonight|of those)\b", text) or re.search(r"\b(list|lists) 0\b", text))


def test_late_build_and_after_midnight():
    """The 2026-11-18 04:18Z build was 23:18 in New York. A visit at 1am is still that night."""
    built = at("2026-11-17T23:18:00")
    visit = at("2026-11-18T01:00:00")
    ten = {"title": "Ten Oclock Show", "start": "2026-11-17T22:00:00-05:00", "end": "2026-11-18T01:30:00-05:00"}
    seven = {"title": "Seven Ended", "start": "2026-11-17T19:00:00-05:00", "end": "2026-11-17T22:00:00-05:00"}
    afternoon = {"title": "Afternoon", "start": "2026-11-17T14:00:00-05:00", "end": "2026-11-17T16:00:00-05:00"}
    nxt = {"title": "Next Evening", "start": "2026-11-18T19:00:00-05:00"}
    rows = [afternoon, seven, ten, nxt]
    check("23:18 keeps 10pm in tonight", events.in_tonight(at(ten["start"]), built))
    check("23:18 excludes the next evening", not events.in_tonight(at(nxt["start"]), built))
    check("23:18 excludes 4pm", not events.in_tonight(at("2026-11-17T16:00:00"), built))
    check("1am visit keeps 10pm in tonight", events.in_tonight(at(ten["start"]), visit))
    check("1am visit excludes the next evening", not events.in_tonight(at(nxt["start"]), visit))
    check("1am night date is the previous evening", events.night_facts(visit)["iso"] == "2026-11-17")
    check("23:18 night date is that evening", events.night_facts(built)["iso"] == "2026-11-17")
    check("5am starts the coming night", events.night_facts(at("2026-11-18T05:00:00"))["iso"] == "2026-11-18")
    check("4:30am is still the previous night", events.in_tonight(at("2026-11-18T04:30:00"), at("2026-11-18T04:30:00")))
    check("10pm has not ended at 23:18", not events.has_ended(ten, built))
    check("7pm has ended at 23:18", events.has_ended(seven, built))
    check("10pm has not ended at 1am", not events.has_ended(ten, visit))
    check("7pm has ended at 1am", events.has_ended(seven, visit))
    kept = events.drop_past(rows, built)
    titles = [ev["title"] for ev in kept]
    check("ended 7pm show is not kept for the snapshot", "Seven Ended" not in titles and "Afternoon" not in titles)
    check("10pm show and the next evening stay in the snapshot", titles == ["Ten Oclock Show", "Next Evening"] or set(titles) == {"Ten Oclock Show", "Next Evening"})
    shown, later = present.split_events(rows, built)
    check("static tonight at 23:18 is the 10pm show", [ev["title"] for ev in shown] == ["Ten Oclock Show"])
    check("next evening is upcoming, not tonight", [ev["title"] for ev in later] == ["Next Evening"])
    shown_visit, later_visit = present.split_events(rows, visit)
    check("visit at 1am still shows the 10pm show", [ev["title"] for ev in shown_visit] == ["Ten Oclock Show"])
    check("visit at 1am does not pull in the next evening", [ev["title"] for ev in later_visit] == ["Next Evening"])
    start, _end = events.tm_range(built)
    check("ticketmaster starts at 5pm ET, not the build clock", start == "2026-11-17T22:00:00Z")
    check("the old UTC cutoff is not the lower bound", start != "2026-11-18T04:18:00Z")
    check("1am fetch still starts at the previous 5pm", events.tm_range(visit)[0] == "2026-11-17T22:00:00Z")
    check("daytime ticketmaster starts at the build clock", events.tm_range(at("2026-11-18T10:00:00"))[0] == "2026-11-18T15:00:00Z")
    window, _ = events._window(at("2026-11-18T03:00:00"))
    check("3am open-data window reaches back to 5pm", window == "2026-11-17T17:00:00")
    late_window, _ = events._window(built)
    check("23:18 open-data window includes 5pm", late_window <= "2026-11-17T17:00:00")
    os.environ["TICKETMASTER_API_KEY"] = "test-key-not-real"
    seen = []

    def get_json(url):
        seen.append(url)
        return {"_embedded": {"events": []}}

    try:
        events.fetch_ticketmaster(get_json, built)
    finally:
        os.environ.pop("TICKETMASTER_API_KEY", None)
    check("late build asks discovery from 5pm", len(seen) == 4)
    for url in seen:
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
        check("startDateTime is 5pm ET in UTC", q.get("startDateTime") == ["2026-11-17T22:00:00Z"])
        check("page is large enough to keep the rest of the week", q.get("size") == ["100"])
        check("build clock is not the lower bound", "2026-11-18T04:18:00Z" not in url)
    empty_hero = present.hero_line(built, 0, 88, 12)
    check("empty hero names the night without a bare zero",
          empty_hero == "Tue 2026-11-17 · Nothing listed tonight · 88 this week · 12 open past midnight" and not _bare_zero(empty_hero))
    one_hero = present.hero_line(visit, 1, 88, 12)
    check("1am hero is still Tuesday night", one_hero.startswith("Tue 2026-11-17 · 1 tonight · 88 this week"))
    check("empty tonight copy has no bare zero", not _bare_zero(present.tonight_short(built, 0, 88)))
    check("empty home copy has no bare zero", not _bare_zero(present.home_short(built, 29, 0, 12)))
    check("refresh stamp is the data time", events.refresh_stamp("2026-11-17T23:18:00-05:00") == "2026-11-17 11:18pm ET")
    feed = events.public_feed({"fetched_at": "2026-11-17T23:18:00-05:00", "events": rows + [
        {"title": "Secret", "start": ten["start"], "end": ten["end"], "apikey": "nope"}
    ]}, built)
    names = [ev["title"] for ev in feed["events"]]
    check("public feed keeps the week and drops ended rows", names == ["Ten Oclock Show", "Next Evening", "Secret"])
    check("public feed drops unknown keys", all("apikey" not in ev and "nope" not in str(ev) for ev in feed["events"]))
    check("public feed records the refresh time", feed["fetched_at"] == "2026-11-17T23:18:00-05:00")


def json_row(row):
    return str(row)


def test_snapshot_write_is_idempotent():
    import tempfile
    snap = {"fetched_at": "2026-11-17T12:00:00-05:00", "sources": {}, "events": [
        {"id": "b", "start": "2026-11-17T22:00:00-05:00"},
        {"id": "a", "start": "2026-11-17T20:00:00-05:00"},
    ], "listings": []}
    with tempfile.TemporaryDirectory() as folder:
        path = pathlib.Path(folder) / "latest.json"
        events.write_snapshot(snap, path)
        first = path.read_bytes()
        events.write_snapshot(snap, path)
        check("snapshot rewrite matches", first == path.read_bytes() and first.startswith(b"{"))
        check("no temp file left behind", not (pathlib.Path(folder) / "latest.json.tmp").exists())


def test_match_and_words():
    venues = [{"slug": "house-of-yes", "name": "House of Yes", "borough": "Brooklyn", "neighborhood": "Bushwick"}]
    hit = events.match_venue("House of Yes", venues)
    check("venue match", hit and hit["slug"] == "house-of-yes")
    check("short name skipped", events.match_venue("Box", [{"slug": "the-box", "name": "The Box"}]) is None)
    sample = {
        "name": "Death & Co", "type": "cocktail bar", "neighborhood": "East Village", "borough": "Manhattan",
        "status": "open", "checked": "2026-10-18",
        "dress": {"answer": "None published", "detail": "The venue does not post one."},
        "cover": {"value": "None listed"},
        "hours": {"value": "Sun–Wed 6pm–1am; Thu–Sat 6pm–2am"},
        "getting_in": {"value": "Walk-ins welcome."},
        "address": "433 E 6th St, New York, NY 10009",
    }
    n = len(present.short_answer(sample).split())
    check(f"short answer length {n}", 40 <= n <= 60)
    faqs = present.venue_faqs(sample)
    check("faq count", 4 <= len(faqs) <= 6)
    music = music_public()
    schema = present.event_schema(music)
    check("event schema", schema["@type"] == "Event" and schema["startDate"] and schema["location"]["name"])
    check("ticketmaster image is the source image", schema["image"].endswith("/mid.jpg"))
    check("offer keeps the price and skips currency and stock we were not given",
          schema["offers"]["url"] == music["url"] and schema["offers"]["price"] == 45
          and "priceCurrency" not in schema["offers"] and "availability" not in schema["offers"])
    check("organizer url is the source url", schema["organizer"]["url"] == music["url"]
          and schema["organizer"]["name"] == "Ticketmaster")
    check("no endDate or description invented", "endDate" not in schema and "description" not in schema)
    bare = dict(music, image_url="https://evil.example/x.jpg", image_local="")
    check("unsafe image uses the site card", present.event_schema(bare)["image"].endswith("/img/og/site.jpg"))
    park = {
        "source": "nyc_parks", "title": "Fire Cider", "start": "2026-11-14T13:00:00-05:00",
        "end": "2026-11-14T15:00:00-05:00", "venue_name": "Randall's Island Park",
        "url": "https://www.nycgovparks.org/events/2026/11/14/fire-cider-workshop",
        "blurb": "Learn how to make fire cider.",
        "image_url": "https://www.nycgovparks.org/photo.jpg", "image_local": "",
    }
    ps = present.event_schema(park)
    check("parks end, description, image, and page url",
          ps["endDate"] == park["end"] and ps["description"] == park["blurb"]
          and ps["image"] == park["image_url"] and ps["organizer"]["url"] == park["url"]
          and ps["offers"] == {"@type": "Offer", "url": park["url"]})
    no_photo = dict(park, image_url="", image_local="")
    check("parks without a photo use the site card",
          present.event_schema(no_photo)["image"].endswith("/img/og/site.jpg"))
    permit = {
        "source": "nyc_permits", "title": "Fair", "start": "2026-11-12T10:00:00-05:00",
        "end": "2026-11-12T18:00:00-05:00", "venue_name": "Park Place",
        "url": events.PERMITS_PAGE, "blurb": "Parade · NYC permitted event listing",
    }
    permit_schema = present.event_schema(permit)
    check("permit end is kept and the made-up blurb is not a description",
          permit_schema["endDate"] == permit["end"] and "description" not in permit_schema
          and permit_schema["organizer"]["url"] == events.PERMITS_PAGE)
    raw = _tm("Band", "Music", "Rock")
    raw["dates"]["end"] = {"dateTime": "2026-11-12T03:00:00Z"}
    raw["dates"]["status"] = {"code": "onsale"}
    raw["priceRanges"] = [{"min": 45, "currency": "usd"}]
    raw["info"] = "<b>A loud show</b> downtown"
    rich = events._tm_one(raw, "2026-11-11T21:00:00-05:00")
    rs = present.event_schema(rich)
    check("ticketmaster end, description, currency, and onsale",
          rs.get("endDate") and rs["description"] == "A loud show downtown"
          and rs["offers"]["priceCurrency"] == "USD"
          and rs["offers"]["availability"] == "https://schema.org/InStock")


def test_public_feed_is_one_clock():
    """The 2026-12-08 daily build wrote 212 events, then Nyla kept 211.

    public_feed() drops a row at the instant it ends. Two calls with two
    clocks disagree. write_public_feed returns the feed it wrote, and Nyla's
    compact list keeps a row even when the title is blank.
    """
    import tempfile
    end = "2026-12-08T13:00:00-05:00"
    snap = {"fetched_at": "2026-12-08T12:59:37-05:00", "events": [
        {"id": "park:1", "title": "Lunch", "start": "2026-12-08T12:00:00-05:00",
         "end": end, "source": "nyc_parks"},
        {"id": "tm:2", "title": "Tonight", "start": "2026-12-08T20:00:00-05:00",
         "source": "ticketmaster"},
    ]}
    before = dt.datetime(2026, 12, 8, 12, 59, 59, tzinfo=events.NY)
    after = dt.datetime(2026, 12, 8, 13, 0, 1, tzinfo=events.NY)
    early = [ev["id"] for ev in events.public_feed(snap, before)["events"]]
    late = [ev["id"] for ev in events.public_feed(snap, after)["events"]]
    check("a later clock drops the row that just ended", early == ["park:1", "tm:2"] and late == ["tm:2"])
    with tempfile.TemporaryDirectory() as folder:
        path = pathlib.Path(folder) / "events.json"
        written = events.write_public_feed(snap, path, before)
        on_disk = json.loads(path.read_text(encoding="utf-8"))
        check("written feed is the returned feed",
              [ev["id"] for ev in written["events"]] == early
              and [ev["id"] for ev in on_disk["events"]] == early)
        import nyla
        check("Nyla keeps every written row",
              [ev.get("id") for ev in nyla.compact_events(written)] == early)
        blank = {"fetched_at": snap["fetched_at"], "events": [
            {"id": "blank", "title": "", "start": "2026-12-08T20:00:00-05:00", "source": "nyc_parks"},
        ]}
        published = events.public_feed(blank, before)
        check("a blank title is still in the public feed and in Nyla",
              len(published["events"]) == 1
              and [ev.get("id") for ev in nyla.compact_events(published)] == ["blank"])


def music_public():
    return events._tm_one(_tm("Band", "Music", "Rock"), "2026-11-11T21:00:00-05:00")


if __name__ == "__main__":
    test_filters()
    test_time()
    test_weekend_window()
    test_late_build_and_after_midnight()
    test_dedupe_and_fallback()
    test_snapshot_write_is_idempotent()
    test_public_feed_is_one_clock()
    test_ticketmaster()
    test_match_and_words()
    print(f"{'OK' if not fails else str(fails) + ' FAILED'}: event fetcher tests")
    sys.exit(1 if fails else 0)
