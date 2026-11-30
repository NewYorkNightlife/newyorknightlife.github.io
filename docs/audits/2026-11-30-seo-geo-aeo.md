# SEO / GEO / AEO audit — 2026-11-30

Audited the generator in `_build/`, the committed pages, and the live site at https://nynightlife.com (GitHub Actions Pages). The Daily build workflow regenerates HTML from `main`, so the fixes are in the generator, the templates, and the tests. No prices, hours, reviews, or ratings were invented. The Night Signal / Route design, Night Map, Nyla, Viator (`pid=P00330813`, `mcid=42383`), and Klook (`aid=145278`) links are unchanged. The Impact verification meta tag is still `59f0bf98-cda3-4aaf-9bd2-b750205147c8`. Every card still uses a real photo (the build printed `poster fallbacks: none`).

## What was already true

- `robots.txt` allows `*` plus GPTBot, OAI-SearchBot, PerplexityBot, ClaudeBot, Google-Extended, and Bingbot, and declares the sitemap.
- Sitemap XML is valid: 53 `<url>` entries, each with one `<loc>` and one `YYYY-MM-DD` `<lastmod>`. Canonicals on those URLs match the sitemap. The 404 and the redirect stubs are excluded.
- PR #123's freshness ledger is working. On 2026-11-23, 36 of 52 URLs still showed `lastmod` 2026-10-18. Live on 2026-11-30, before this change, that count was **3 of 53** (`/about.html`, `/contact.html`, `/how-we-check.html`). Those three were honest: their body inputs had not changed since 2026-10-18. Unchanged guides (speakeasies, rooftops, comedy, NYE, holiday nights, boat party, bachelor party, image credits, the venues index) kept their previous dates in this rebuild.
- JSON-LD on the committed pages parsed (0 `JSONDecodeError`s) for Event, FAQPage, BarOrPub, NightClub, BreadcrumbList, WebSite, Article, and ItemList.
- Visible `Updated` dates on guide and plan pages matched `dateModified` and the sitemap `lastmod`.
- Internal links: 0 targets missing on disk. Every indexable content page is reachable within 2 clicks of home (header, footer, or a hub). About 90 old URLs are noindex refresh stubs, not orphans.
- Fonts are `font-display: swap` and preloaded. Page scripts use `defer`. Card images are lazy WebP with a 640/960 srcset. Heroes use `fetchpriority="high"`.

## Ranked findings

### Fixed in this change

1. **Venue places used a street string as `address`.** All 28 open BarOrPub and NightClub pages (the `about` node and the business node, 56 fields) failed the PostalAddress shape Google expects. Each checked address now parses into `streetAddress`, `addressLocality`, `addressRegion`, `postalCode`, and `addressCountry: US`. A trailing parenthetical stays off the ZIP. 0 of 30 venue addresses failed to parse a ZIP. The phone number already stored on the venue is `telephone` when the page shows a call button. Latitude and longitude already in `_build/data/venue_geo.json` (NYC PAD) are `geo`.
2. **14 `sameAs` values were `@handles`, not URLs.** Those are omitted. Stored `http://` and `https://` profiles stay. Example: House of Yes no longer emits `@houseofyesnyc`.
3. **No Organization, and WebSite had no publisher.** Home and About now carry an Organization: name NY Nightlife, url, email `hello@nynightlife.com`, founder Dan Herlehy, `publishingPrinciples` pointing at `/how-we-check.html`, and `sameAs` the public GitHub repository. There is no social profile to add. WebSite `publisher` points at that `@id`.
4. **Answer-first gaps on money, guide, and method pages.** Short answer plus FAQPage, copied from text already on the page, added to dress codes, closing time, under 21, the plans hub, bachelorette prices, dinner cruises, About, and How we check. Affiliate, privacy, and contact pages gained a short answer and a description in the 105–125 character range (they were 21–52).
5. **`llms.txt` skipped 6 sitemap URLs** (about, affiliate disclosure, contact, privacy, bachelorette, dinner cruises). `llms-full.txt` was venues only. Both files now list the guides, plans, and trust pages. The index line says the event-feed date, and tells readers that a venue's checked date is on its own line. It states that this site does not publish an aggregate rating.
6. **Empty ItemList.** The committed home and tonight snapshots each contained `"itemListElement": []` when the feed window had no rows. An empty list is invalid. `item_list()` now returns nothing in that case. Tonight's baked no-JS copy also follows the build clock (Monday 2026-11-30 in this run). Production still replaces that block from `data/events.json`.
7. **The three stale sitemap dates moved because the pages changed.** After the rebuild, **0 of 53** URLs have `lastmod` 2026-10-18. 44 URLs are 2026-11-30 (venue schema, the new FAQs, home, tonight, this weekend, the trust pages). Nine URLs kept an older November date because their inputs did not change.

### Left for a later pass

1. **Event `Offer` with a URL and no price.** Parks and some Ticketmaster rows emit `offers.url` only. `test_events.py` locks that. Google may warn that `price` is missing. Filling it would mean inventing a price, so it stays.
2. **A few hero WebPs are heavy.** `img/somewhere-nowhere-1280.webp` is about 527KB; several others sit between 300KB and 450KB. Cards request 640w and 960w. `make_images.py` already encodes WebP at quality 72. Worth a Lighthouse pass before lowering quality.
3. **`/changes/` stays `noindex` until the log has 8 entries**, so it is not in the sitemap. That is the existing thin-content rule. `llms.txt` links it and says so.
4. **No social profile for the publisher.** `sameAs` is only the GitHub repository. Add a real profile later if one exists. Do not invent one.
5. **Overnight hours** are `opens` in the evening and `closes` after midnight (`04:00`). That matches the checked week table. Some rich-result testers warn when `closes` is earlier than `opens`.
6. **The committed event feed is still `fetched_at` 2026-11-10.** A local build with no Ticketmaster key therefore says nothing is listed tonight, while the live Daily build (with the key) shows shows. The generator is fine. The feed date is a deploy secret, not a template bug.
7. **A few guide meta descriptions are under 120 characters.** They are unique. Lengthening them is optional.

## Numbers

| Check | Before (live or committed snapshot, 2026-11-30) | After this build |
| --- | --- | --- |
| Sitemap URLs | 53 | 53 |
| `lastmod` 2026-10-18 | 3 (was 36 of 52 on 2026-11-23) | 0 |
| JSON-LD parse errors | 0 | 0 |
| BarOrPub/NightClub address stored as a string | 28 pages, 56 fields | 0 |
| `sameAs` values that are not URLs | 14 | 0 |
| Empty ItemList blocks | 2 | 0 |
| Organization nodes | 0 | 2 (home, about) |
| Sitemap URLs missing from `llms.txt` | 6 | 0 |
| Broken internal links | 0 | 0 |
| Content pages more than 2 clicks from home | 0 | 0 |

## Checks run locally

`python _build/build.py`, then `test_live.py`, `test_affiliates.py`, `test_events.py`, `test_html.py`, `test_nyla_data.py`, `test_nyla_audio.py` (after `nyla_audio.py --no-render`, which dropped 169 sentences the current pages no longer say; 6 new sentences stay text-only until the Daily build renders them, 811/817 covered), `node _build/test_tonight.js`, `node _build/test_nyla.js . --links`, `node _build/test_nyla_voice.js .`, and `node _build/test_night_map_close.js` (desktop and phone, mouse and touch). All passed.
