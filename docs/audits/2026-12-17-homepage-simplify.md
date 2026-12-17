# Homepage simplify, 2026-12-17

Mobile pass on the generated homepage (`_build/pages.py` `home()`, `_build/present.py`, `_build/site.css`). No new pages, modules, or widgets. The Night Map pinch, drag, and keyboard behavior is unchanged. Viator and Klook stay on the page with the same partner attributes and campaign parameters.

Screenshots are the first screen at the sizes below. Document scroll height at 390px went from 12,490px to 8,585px. At both 390px and 1440px, `documentElement.scrollWidth` equals the viewport, and every link, button, and summary on the page measures at least 44px.

## Sections before (11 in `main`)

1. Hero. Photo, live line, four buttons (Tonight, Beyond the bar, This weekend, Plan a group night), and the 5pm–4am route.
2. Photo credit.
3. Short answer.
4. Tonight board. Feed note, then up to eight open-past-midnight posters when the 5pm–5am window is empty.
5. Night map. Pinch and drag, borough filters, room list.
6. Beyond the bar. Eleven posters, plus a text line that repeated the free-at-night guide and the night-tours page.
7. Group nights. Five posters.
8. Tonight in NYC. A second tonight list filled by `live.js` (`#tonight-box`), linking again to `/tonight/`.
9. Most asked about. Six venue cards that repeated rooms already on the map and the late board.
10. Book a night out. Eight Viator cards.
11. Book ahead. Six Klook cards, a second affiliate strip.

Footer after that, with How we check, the guide links, and the group-night links.

## Sections after (9 in `main`)

1. Hero. Same photo, live line, and route. One button: What's on tonight.
2. Photo credit.
3. Short answer.
4. Tonight board. Same feed and late posters.
5. Night map. Unchanged.
6. Beyond the bar. Four posters: the hub, comedy, dinner cruises, night tours.
7. Group nights. The same five posters.
8. Guides. Text chips for the guide and weekend links that used to be extra posters.
9. Book a night out. One section. The eight Viator cards, then On Klook with the six Klook cards.

The footer is unchanged except for a 44px tap height.

Reading order is hero and tonight, Night map, Beyond the bar, Group nights, Guides, one affiliate block, footer.

## What was removed or merged

- The three hero buttons that pointed at hubs the page already shows lower down.
- The homepage tonight box and the `live.js` branch that only filled it. The Tonight page still loads open hours, the forecast, headlines, and licenses. The privacy page now says that.
- Most asked about. Those venue pages stay on the map, the late board, and `/venues/`.
- Why trust this. The same promise stays in the footer and on How we check.
- Seven Beyond posters (speakeasies, rooftops, holiday nights, New Year's Eve, this weekend, dress codes, the 4am rule) and the repeated free-at-night / night-tours sentence. Those URLs are the Guides chips. Nothing was deleted from the site.
- The second affiliate heading. Viator `campaign=nynightlife-home`, `data-placement="home"`, `data-partner="viator"`, `pid=P00330813`, and `mcid=42383` are intact. Klook `data-placement="klook:home"`, `data-partner="klook"`, and the portal URLs are intact.

## Mobile

At 390px the nav is the wordmark and the menu button. Poster rails snap one card at a time. Below-fold images stay `loading="lazy"` with width and height. The hero photo stays eager. JSON-LD is still Organization, WebSite, and BreadcrumbList, and an ItemList when the feed has rows.

## Screenshots

Before, 390×844:

![Homepage before, mobile](2026-12-17-homepage-before-mobile.png)

After, 390×844:

![Homepage after, mobile](2026-12-17-homepage-after-mobile.png)

Before, 1440×900:

![Homepage before, desktop](2026-12-17-homepage-before-desktop.png)

After, 1440×900:

![Homepage after, desktop](2026-12-17-homepage-after-desktop.png)
