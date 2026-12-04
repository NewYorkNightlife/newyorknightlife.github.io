/* Re-slice the week snapshot for the visitor's New York night.

The HTML is the no-JS fallback for the night of the build. This script does not
trust that clock. America/New_York comes from Intl. The night is 5pm to 5am;
from midnight until 5am it is still the previous evening. Events that have
already ended (real end, or three hours after the start) are hidden.

The route line stays the 5pm-to-4am Night Signal. js/signal.js lights the stop
from the same New York clock. "Updated" stays the feed's own timestamp.

data-night-page="weekend" uses the same clock for Friday 5am through Monday
5am. Keep weekendShort() in step with present.weekend_short.
*/
(function () {
  'use strict';
  var section = document.querySelector('[data-night-events]');
  if (!section) return;
  var SRC = (document.currentScript && document.currentScript.src) || '';
  var ROOT = /js\/tonight\.js/.test(SRC) ? SRC.replace(/js\/tonight\.js.*$/, '') : '/';
  var MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  var LONG = { Sun: 'Sunday', Mon: 'Monday', Tue: 'Tuesday', Wed: 'Wednesday', Thu: 'Thursday', Fri: 'Friday', Sat: 'Saturday' };
  var LABEL = { music: 'Music', comedy: 'Comedy', club: 'Dance', nightlife: 'Nightlife', theatre: 'Theatre', parks: 'Parks', festival: 'Festival', tour: 'Tour', cruise: 'Cruise' };
  var BORO_LABEL = { manhattan: 'Manhattan', brooklyn: 'Brooklyn', queens: 'Queens', bronx: 'Bronx', 'staten-island': 'Staten Island' };
  var BANDS = [
    ['early', 'Early', '5\u20137pm', '5', 17, 19],
    ['prime', 'Prime', '7\u201311pm', '7', 19, 23],
    ['late', 'Late', '11\u20132am', '11', 23, 26],
    ['after', 'After 2', '2\u20135am', '2', 26, 29]
  ];
  var IMG_HOSTS = ['ticketm.net', 'ticketmaster.com', 'nycgovparks.org'];
  var THREE_H = 3 * 60 * 60 * 1000;
  // Real photos for cards without an image of their own: the venue's photo
  // (from /data/venues.json), then the named place, then the category.
  // Keep in step with present.EVENT_PLACE_PHOTO / EVENT_CAT_PHOTO.
  var VENUE_PHOTO = {};
  var PLACE_PHOTO = { "merchant's house museum": 'img/merchants-house-museum-640.webp' };
  var CAT_PHOTO = { festival: 'img/event-festival-640.webp', parks: 'img/event-parks-640.webp' };
  var DEFAULT_PHOTO = 'img/home-640.webp';

  function R(p) { return ROOT + String(p || '').replace(/^\//, ''); }
  function get(url) {
    return fetch(R(url), { cache: 'no-cache' }).then(function (r) {
      if (!r.ok) throw new Error('bad');
      return r.json();
    }).catch(function () { return null; });
  }
  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }
  function clear(node) {
    while (node.children && node.children.length) node.removeChild(node.children[0]);
  }
  function nyParts(date) {
    var fmt = new Intl.DateTimeFormat('en-US', {
      timeZone: 'America/New_York',
      year: 'numeric', month: '2-digit', day: '2-digit',
      hour: '2-digit', minute: '2-digit', second: '2-digit',
      weekday: 'short', hourCycle: 'h23'
    });
    var o = {};
    fmt.formatToParts(date).forEach(function (p) { if (p.type !== 'literal') o[p.type] = p.value; });
    var hour = parseInt(o.hour, 10);
    if (hour === 24) hour = 0;
    o.hour = String(hour);
    o.weekday = String(o.weekday || '').replace(/\./g, '');
    return o;
  }
  function nyOffset(ms) {
    var p = nyParts(new Date(ms));
    var asUTC = Date.UTC(+p.year, +p.month - 1, +p.day, parseInt(p.hour, 10) % 24, +p.minute, +p.second);
    return asUTC - ms;
  }
  function nyInstant(y, m, d, hh, mm) {
    var utc = Date.UTC(y, m - 1, d, hh, mm, 0);
    var guess = utc - nyOffset(utc);
    return new Date(utc - nyOffset(guess));
  }
  function nightBounds(now) {
    var p = nyParts(now);
    var y = +p.year, m = +p.month, d = +p.day;
    if ((parseInt(p.hour, 10) % 24) < 5) {
      var prev = nyParts(new Date(nyInstant(y, m, d, 12, 0).getTime() - 24 * 60 * 60 * 1000));
      y = +prev.year; m = +prev.month; d = +prev.day;
    }
    var begin = nyInstant(y, m, d, 17, 0);
    return { begin: begin, end: new Date(begin.getTime() + 12 * 60 * 60 * 1000) };
  }
  function factsFrom(begin) {
    var p = nyParts(begin);
    return {
      short: p.weekday,
      long: LONG[p.weekday] || p.weekday,
      mon: MONTHS[+p.month - 1] || '',
      day: parseInt(p.day, 10),
      iso: p.year + '-' + p.month + '-' + p.day
    };
  }
  function eventEnd(ev) {
    var start = new Date(ev.start);
    if (isNaN(start.getTime())) return null;
    if (ev.end) {
      var end = new Date(ev.end);
      if (!isNaN(end.getTime())) return end;
    }
    return new Date(start.getTime() + THREE_H);
  }
  function ended(ev, now) {
    var end = eventEnd(ev);
    return !end || end.getTime() <= now.getTime();
  }
  function partition(events, now) {
    var bounds = nightBounds(now);
    var tonight = [], upcoming = [], earlier = [];
    (events || []).forEach(function (ev) {
      if (!ev || !ev.start) return;
      var start = new Date(ev.start);
      if (isNaN(start.getTime()) || ended(ev, now)) return;
      if (start >= bounds.begin && start < bounds.end) tonight.push(ev);
      else if (start >= bounds.end) upcoming.push(ev);
      else earlier.push(ev);
    });
    function byStart(a, b) { return new Date(a.start) - new Date(b.start); }
    tonight.sort(byStart);
    upcoming.sort(byStart);
    earlier.sort(byStart);
    return { bounds: bounds, tonight: tonight, week: upcoming.concat(earlier) };
  }
  function heroLine(facts, tonightN, weekN, lateN) {
    var bits = [facts.short + ' ' + facts.iso];
    bits.push(tonightN ? (tonightN + ' tonight') : 'Nothing listed tonight');
    if (weekN) bits.push(weekN + ' this week');
    if (lateN) bits.push(lateN + ' open past midnight');
    return bits.join(' · ');
  }
  function homeShort(nVenues, tonightN, lateN, facts) {
    var base = 'Tonight in New York, this site lists ' + nVenues + ' checked bars and clubs and the public events we could pull for this week. ';
    var mid;
    if (tonightN && lateN) {
      mid = tonightN + " of those events fall in tonight's 5pm to 5am window, and " + lateN + ' venues list hours past midnight on ' + facts.long + '. ';
    } else if (tonightN) {
      mid = tonightN + " of those events fall in tonight's 5pm to 5am window. ";
    } else {
      mid = "None of those events start in tonight's 5pm to 5am window. The next listings are below, with the venues that stay open past midnight" + (lateN ? (' on ' + facts.long) : '') + '. ';
    }
    return base + mid + 'Dress code, age, and cover stay on each venue page with the date we checked them.';
  }
  function tonightShort(facts, tonightN, moreN) {
    var phrase = facts.long + ' ' + facts.mon + ' ' + facts.day;
    var lead;
    if (tonightN && moreN) {
      lead = 'On ' + phrase + ', the feeds we checked list ' + tonightN + ' events between 5pm and 5am New York time, and ' + moreN + ' more through the coming week. ';
    } else if (tonightN) {
      lead = 'On ' + phrase + ', the feeds we checked list ' + tonightN + ' events between 5pm and 5am New York time. ';
    } else {
      lead = 'On ' + phrase + ', no listing in the feeds starts between 5pm and 5am New York time and is still ahead. The next events are below, with the venues that list hours past midnight. ';
    }
    return lead + "Below that, the open-now list uses each venue's checked weekly hours. Bar service in the city still stops at 4am under state law. A missing listing means the feed did not include it, not that the night is empty.";
  }
  function refreshStamp(iso) {
    var d = new Date(iso);
    if (isNaN(d.getTime())) return '';
    var p = nyParts(d);
    var hour = parseInt(p.hour, 10) % 24;
    var ap = hour < 12 ? 'am' : 'pm';
    var h12 = hour % 12 || 12;
    return p.year + '-' + p.month + '-' + p.day + ' ' + h12 + ':' + p.minute + ap + ' ET';
  }
  function whenLabel(date) {
    var p = nyParts(date);
    var hour = parseInt(p.hour, 10) % 24;
    var min = parseInt(p.minute, 10) || 0;
    var ap = hour < 12 ? 'am' : 'pm';
    var h12 = hour % 12 || 12;
    var day = parseInt(p.day, 10);
    return p.weekday + ' ' + (MONTHS[+p.month - 1] || '') + ' ' + day + ' · ' + h12 + (min ? ':' + (min < 10 ? '0' : '') + min : '') + ap;
  }
  function boroSlug(name) {
    var key = String(name || '').trim().toLowerCase();
    if (key === 'staten island' || key === 'staten-island') return 'staten-island';
    return BORO_LABEL[key] ? key : '';
  }
  function bandKey(hour) {
    var h = hour < 5 ? hour + 24 : hour;
    for (var i = 0; i < BANDS.length; i++) {
      if (h >= BANDS[i][4] && h < BANDS[i][5]) return BANDS[i][0];
    }
    return '';
  }
  function isFree(ev) {
    if (ev.price_min != null && isFinite(+ev.price_min)) return +ev.price_min <= 0;
    return ev.source === 'nyc_parks' || ev.source === 'nyc_permits';
  }
  function clockOf(date, iso) {
    var p = nyParts(date);
    var hour = parseInt(p.hour, 10) % 24;
    var min = parseInt(p.minute, 10) || 0;
    var h12 = hour % 12 || 12;
    return {
      hm: h12 + ':' + (min < 10 ? '0' : '') + min,
      ap: hour < 12 ? 'am' : 'pm',
      day: p.weekday + ' ' + (MONTHS[+p.month - 1] || '') + ' ' + parseInt(p.day, 10),
      iso: iso || '',
      late: hour >= 23 || hour < 5,
      band: bandKey(hour)
    };
  }
  function chipEl(label, slug, extra) {
    var node = el('span', 'line-chip' + (extra ? ' ' + extra : ''), label);
    if (slug) node.setAttribute('data-line', slug);
    return node;
  }
  function qsa(node, attr) {
    var out = [];
    (function rec(n) {
      if (n && n.getAttribute && n.getAttribute(attr) != null) out.push(n);
      ((n && n.children) || []).forEach(rec);
    })(node);
    return out;
  }
  function safeHref(url) {
    if (!url) return R('tonight/');
    if (url.charAt(0) === '/' && url.charAt(1) !== '/') return R(url);
    if (/^https:\/\/[a-z0-9.-]+(\/|$)/i.test(url)) return url;
    return R('tonight/');
  }
  function hostOk(host) {
    for (var i = 0; i < IMG_HOSTS.length; i++) {
      var h = IMG_HOSTS[i];
      if (host === h || (host.length > h.length && host.slice(-(h.length + 1)) === '.' + h)) return true;
    }
    return false;
  }
  function safeImage(ev) {
    var local = ev.image_local || '';
    if (local.charAt(0) === '/' && local.indexOf('//') !== 0 && local.indexOf('\\') < 0) return R(local);
    var remote = ev.image_url || '';
    if (!/^https:\/\//i.test(remote)) return '';
    var host = '';
    try { host = new URL(remote).hostname.toLowerCase(); } catch (err) { return ''; }
    if (hostOk(host)) return remote;
    return '';
  }
  function fnv1a(text) {
    var h = 2166136261;
    var s = String(text || '');
    for (var i = 0; i < s.length; i++) {
      h ^= s.charCodeAt(i);
      h = Math.imul(h, 16777619);
    }
    return h >>> 0;
  }
  function hasClass(node, cls) {
    return (' ' + (node.className || '') + ' ').indexOf(' ' + cls + ' ') >= 0;
  }
  function isImg(node) {
    return String(node.tagName || node.tag || '').toLowerCase() === 'img';
  }
  function posterEl(title, cat, meta) {
    var h = fnv1a(title);
    var node = el('span', 'poster pv' + (h % 6));
    node.style.setProperty('--px', (12 + (h % 76)) + '%');
    node.style.setProperty('--py', (8 + ((h >>> 8) % 70)) + '%');
    node.setAttribute('aria-hidden', 'true');
    node.appendChild(el('span', 'poster-cat', cat || 'Nightlife'));
    node.appendChild(el('span', 'poster-t', title || 'Tonight'));
    if (meta) node.appendChild(el('span', 'poster-m', meta));
    return node;
  }
  function usePoster(media, title, cat, meta) {
    if (!hasClass(media, 'is-poster')) media.className += ' is-poster';
    var kids = media.children || [];
    for (var i = kids.length - 1; i >= 0; i--) {
      var child = kids[i];
      if (isImg(child) || hasClass(child, 'poster')) media.removeChild(child);
    }
    media.appendChild(posterEl(title, cat, meta));
  }
  function attachImage(media, src, alt, w, h, title, cat, meta) {
    var img = el('img');
    img.src = src;
    img.alt = alt;
    img.width = w || 640;
    img.height = h || 360;
    img.setAttribute('loading', 'lazy');
    img.setAttribute('decoding', 'async');
    var swapped = false;
    img.addEventListener('error', function () {
      if (swapped) return;
      swapped = true;
      if (img.parentNode) img.parentNode.removeChild(img);
      usePoster(media, title, cat, meta);
    });
    media.appendChild(img);
  }
  function fallbackPhoto(ev) {
    var p = (ev.venue_slug && VENUE_PHOTO[ev.venue_slug])
      || PLACE_PHOTO[String(ev.venue_name || '').trim().toLowerCase()]
      || CAT_PHOTO[ev.category || '']
      || DEFAULT_PHOTO;
    return p ? R(p) : '';
  }
  function eventCard(ev) {
    var cat = ev.category || 'parks';
    var title = ev.title || 'Event';
    var catLabel = LABEL[cat] || 'Event';
    var posterMeta = ev.venue_name || ev.borough || '';
    var a = el('a', 'pcard');
    a.setAttribute('data-cat', cat);
    a.href = safeHref(ev.url);
    if (/^https:\/\//i.test(a.href)) { a.rel = 'noopener'; a.target = '_blank'; }
    var media = el('span', 'pcard-media cat-' + cat);
    var src = safeImage(ev);
    if (src) {
      attachImage(media, src, title + (ev.venue_name ? ' at ' + ev.venue_name : ''), ev.image_w || 640, ev.image_h || 360, title, catLabel, posterMeta);
    } else if ((src = fallbackPhoto(ev))) {
      media.className += ' has-place-photo';
      attachImage(media, src, '', 640, 427, title, catLabel, posterMeta);
    } else {
      usePoster(media, title, catLabel, posterMeta);
    }
    var body = el('span', 'pcard-body');
    var start = new Date(ev.start);
    var clock = isNaN(start.getTime()) ? null : clockOf(start, ev.start);
    var slug = boroSlug(ev.borough);
    var hood = String(ev.neighborhood || '').trim();
    var chipLabel = hood || BORO_LABEL[slug] || '';
    a.setAttribute('data-boro', slug);
    a.setAttribute('data-free', isFree(ev) ? '1' : '0');
    a.setAttribute('data-late', clock && clock.late ? '1' : '0');
    if (clock) a.setAttribute('data-band', clock.band);
    if (clock) {
      var when = el('span', 'sig-when');
      var time = el('time', null, clock.hm);
      if (clock.iso) time.setAttribute('datetime', clock.iso);
      when.appendChild(time);
      when.appendChild(el('span', 'sig-ap', clock.ap));
      when.appendChild(el('span', 'sig-day', clock.day));
      body.appendChild(when);
    }
    body.appendChild(el('span', 'kicker', catLabel));
    body.appendChild(el('span', 't', ev.title || 'Event'));
    var where = chipLabel ? (ev.venue_name || '') : [ev.venue_name, ev.borough].filter(Boolean).join(' · ');
    if (where) body.appendChild(el('span', 'm', where));
    if (chipLabel || isFree(ev)) {
      var chips = el('span', 'line-chips');
      if (chipLabel) chips.appendChild(chipEl(chipLabel, slug));
      if (isFree(ev)) chips.appendChild(chipEl('Free', '', 'is-free'));
      body.appendChild(chips);
    }
    if (ev.price_min != null && isFinite(+ev.price_min)) {
      var price = +ev.price_min;
      var width = Math.max(4, Math.min(100, price / 150 * 100));
      var bar = el('span', 'pbar');
      bar.setAttribute('role', 'img');
      bar.setAttribute('aria-label', 'from $' + Math.round(price) + ' on a $0 to $150 scale');
      var tick = el('i');
      tick.style.width = width.toFixed(1) + '%';
      bar.appendChild(tick);
      body.appendChild(bar);
      body.appendChild(el('span', 'price', 'from $' + Math.round(price)));
    } else if (ev.source === 'nyc_parks') {
      body.appendChild(el('span', 'price', 'NYC Parks listing'));
    }
    if (ev.source === 'ticketmaster') body.appendChild(el('span', 'price', 'Tickets via Ticketmaster'));
    a.appendChild(media);
    a.appendChild(body);
    return a;
  }
  function tlabel(hm) {
    if (hm === 'late') return 'late';
    var bits = String(hm || '0:0').split(':');
    var h = parseInt(bits[0], 10);
    var m = parseInt(bits[1], 10) || 0;
    if (isNaN(h)) return '';
    h %= 24;
    if (h === 0 && m === 0) return 'midnight';
    var ap = h < 12 ? 'am' : 'pm';
    var hh = h % 12 === 0 ? 12 : h % 12;
    return hh + (m ? ':' + (m < 10 ? '0' : '') + m : '') + ap;
  }
  function spanText(span) {
    var parts = String(span).split('-');
    return tlabel(parts[0]) + '–' + tlabel(parts[1]);
  }
  function closeMins(span) {
    var b = String(span).split('-')[1];
    if (b === 'late') return 9999;
    var bits = String(b || '').split(':');
    return parseInt(bits[0], 10) * 60 + (parseInt(bits[1], 10) || 0);
  }
  function lateVenues(doc, begin) {
    var day = String(nyParts(begin).weekday || '').toLowerCase().slice(0, 3);
    var out = [];
    ((doc && doc.venues) || []).forEach(function (v) {
      if (!v || v.status === 'closed' || v.hours_kind === 'event') return;
      var span = v.week && v.week[day];
      if (!span) return;
      var mins = closeMins(span);
      if (mins >= 24 * 60) out.push({ v: v, mins: mins, span: span });
    });
    out.sort(function (a, b) {
      return b.mins - a.mins || String(a.v.name || '').localeCompare(String(b.v.name || ''));
    });
    return out;
  }
  function venueCard(row) {
    var v = row.v;
    var a = el('a', 'pcard');
    a.setAttribute('data-cat', 'nightlife');
    a.href = safeHref(v.url ? ('/' + String(v.url).replace(/^\//, '')) : ('/venues/' + v.slug + '.html'));
    var media = el('span', 'pcard-media cat-nightlife');
    var area = v.hood || v.neighborhood || v.borough || '';
    var photo = typeof v.photo === 'string' && /^img\/[a-z0-9-]+\.webp$/.test(v.photo) ? R(v.photo) : '';
    if (photo) attachImage(media, photo, '', 640, 427, v.name || 'Venue', 'Nightlife', area);
    else usePoster(media, v.name || 'Venue', 'Nightlife', area);
    var slug = boroSlug(v.borough);
    a.setAttribute('data-boro', slug);
    var body = el('span', 'pcard-body');
    body.appendChild(el('span', 'kicker', 'Open past midnight'));
    body.appendChild(el('span', 't', v.name || 'Venue'));
    var where = [v.hood || v.neighborhood, spanText(row.span)].filter(Boolean).join(' · ');
    if (where) body.appendChild(el('span', 'm', where));
    if (BORO_LABEL[slug]) {
      var chips = el('span', 'line-chips');
      chips.appendChild(chipEl(BORO_LABEL[slug], slug));
      body.appendChild(chips);
    }
    a.appendChild(media);
    a.appendChild(body);
    return a;
  }
  function grid(nodes) {
    var d = el('div', 'pcards');
    nodes.forEach(function (n) { d.appendChild(n); });
    return d;
  }
  function setPressed(btn, on) {
    btn.setAttribute('aria-pressed', on ? 'true' : 'false');
    var cls = String(btn.className || '').replace(/\bis-on\b/g, '').replace(/\s+/g, ' ').trim();
    btn.className = on ? (cls + ' is-on').trim() : cls;
  }
  function applySignal(board) {
    var boro = board.getAttribute('data-boro') || '';
    var free = board.getAttribute('data-free') === '1';
    var late = board.getAttribute('data-late') === '1';
    var shown = 0;
    qsa(board, 'data-boro').forEach(function (card) {
      if (!hasClass(card, 'pcard')) return;
      var ok = true;
      if (boro && card.getAttribute('data-boro') !== boro) ok = false;
      if (free && card.getAttribute('data-free') !== '1') ok = false;
      if (late && card.getAttribute('data-late') !== '1') ok = false;
      var cls = String(card.className || '').replace(/\bis-off\b/g, '').replace(/\s+/g, ' ').trim();
      card.className = ok ? cls : (cls + ' is-off').trim();
      if (ok) shown += 1;
    });
    qsa(board, 'data-band').forEach(function (stop) {
      if (!hasClass(stop, 'signal-stop')) return;
      var on = false;
      (stop.children || []).forEach(function (child) {
        if (!hasClass(child, 'pcards')) return;
        (child.children || []).forEach(function (card) {
          if (hasClass(card, 'pcard') && !hasClass(card, 'is-off')) on = true;
        });
      });
      var cls = String(stop.className || '').replace(/\bis-empty\b/g, '').replace(/\s+/g, ' ').trim();
      stop.className = on ? cls : (cls + ' is-empty').trim();
    });
    var count = qsa(board, 'data-signal-count')[0];
    if (count) count.textContent = shown ? (shown === 1 ? '1 on the line' : shown + ' on the line') : 'Nothing on this line';
    qsa(board, 'data-signal-empty').forEach(function (node) {
      var cls = String(node.className || '').replace(/\bis-shown\b/g, '').replace(/\s+/g, ' ').trim();
      node.className = shown ? cls : (cls + ' is-shown').trim();
    });
  }
  function filterBar() {
    var bar = el('div', 'signal-filters');
    bar.setAttribute('role', 'toolbar');
    bar.setAttribute('aria-label', 'Filter tonight');
    [
      ['all', 'All', true],
      ['manhattan', 'Manhattan'],
      ['brooklyn', 'Brooklyn'],
      ['queens', 'Queens'],
      ['bronx', 'Bronx'],
      ['staten-island', 'Staten Island'],
      ['free', 'Free'],
      ['late', 'Late night']
    ].forEach(function (row) {
      var button = el('button', 'sig-f' + (row[2] ? ' is-on' : ''), row[1]);
      button.setAttribute('type', 'button');
      button.setAttribute('data-sig', row[0]);
      button.setAttribute('aria-pressed', row[2] ? 'true' : 'false');
      bar.appendChild(button);
    });
    return bar;
  }
  function wireSignal(board) {
    board.setAttribute('data-boro', '');
    board.setAttribute('data-free', '0');
    board.setAttribute('data-late', '0');
    qsa(board, 'data-sig').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var key = btn.getAttribute('data-sig');
        if (key === 'all') {
          board.setAttribute('data-boro', '');
          board.setAttribute('data-free', '0');
          board.setAttribute('data-late', '0');
        } else if (key === 'free') {
          board.setAttribute('data-free', board.getAttribute('data-free') === '1' ? '0' : '1');
        } else if (key === 'late') {
          board.setAttribute('data-late', board.getAttribute('data-late') === '1' ? '0' : '1');
        } else {
          board.setAttribute('data-boro', board.getAttribute('data-boro') === key ? '' : key);
        }
        var boro = board.getAttribute('data-boro') || '';
        var freeOn = board.getAttribute('data-free') === '1';
        var lateOn = board.getAttribute('data-late') === '1';
        qsa(board, 'data-sig').forEach(function (b) {
          var k = b.getAttribute('data-sig');
          var on = k === 'all' ? (!boro && !freeOn && !lateOn) : (k === 'free' ? freeOn : (k === 'late' ? lateOn : k === boro));
          setPressed(b, on);
        });
        applySignal(board);
      });
    });
  }
  function bandState(now) {
    var hour = parseInt(nyParts(now).hour, 10) % 24;
    if (hour < 5) hour += 24;
    if (hour >= 5 && hour < 17) return { key: 'early', cls: 'is-soon' };
    var key = bandKey(hour);
    return { key: key, cls: key ? 'is-now' : '' };
  }
  function fillSignal(node, heading, note, rows) {
    clear(node);
    if (!hasClass(node, 'signal-board')) node.className = ((node.className || '') + ' signal-board').trim();
    node.appendChild(el('h2', null, heading));
    node.appendChild(el('p', 'small', note));
    node.appendChild(filterBar());
    var meta = el('p', 'signal-meta');
    var count = el('span', null, rows.length === 1 ? '1 on the line' : (rows.length + ' on the line'));
    count.setAttribute('data-signal-count', '');
    meta.appendChild(count);
    node.appendChild(meta);
    var empty = el('p', 'signal-empty', 'Nothing on this line.');
    empty.setAttribute('data-signal-empty', '');
    node.appendChild(empty);
    var groups = { early: [], prime: [], late: [], after: [], other: [] };
    rows.forEach(function (ev) {
      var start = new Date(ev.start);
      var key = isNaN(start.getTime()) ? '' : bandKey(parseInt(nyParts(start).hour, 10) % 24);
      (groups[key] || groups.other).push(ev);
    });
    var ol = el('ol', 'signal-line');
    ol.setAttribute('aria-label', 'Tonight by hour');
    var state = bandState(new Date());
    BANDS.forEach(function (band) {
      if (!groups[band[0]].length) return;
      var li = el('li', 'signal-stop' + (state.key === band[0] && state.cls ? ' ' + state.cls : ''));
      li.setAttribute('data-band', band[0]);
      var head = el('div', 'stop-head');
      var mark = el('b', null, band[3]);
      mark.setAttribute('aria-hidden', 'true');
      head.appendChild(mark);
      var copy = el('div');
      copy.appendChild(el('span', 'stop-k', band[1]));
      copy.appendChild(el('time', null, band[2]));
      head.appendChild(copy);
      li.appendChild(head);
      li.appendChild(grid(groups[band[0]].map(eventCard)));
      ol.appendChild(li);
    });
    if (groups.other.length) {
      var extra = el('li', 'signal-stop');
      extra.setAttribute('data-band', 'other');
      var head = el('div', 'stop-head');
      var mark = el('b', null, '\u2022');
      mark.setAttribute('aria-hidden', 'true');
      head.appendChild(mark);
      var copy = el('div');
      copy.appendChild(el('span', 'stop-k', 'Also listed'));
      head.appendChild(copy);
      extra.appendChild(head);
      extra.appendChild(grid(groups.other.map(eventCard)));
      ol.appendChild(extra);
    }
    node.appendChild(ol);
    wireSignal(node);
  }
  function fillEvents(node, heading, note, rows, emptyText) {
    clear(node);
    node.appendChild(el('h2', null, heading));
    if (!rows.length) {
      node.appendChild(el('p', null, emptyText));
      node.appendChild(el('p', 'small', note));
      return;
    }
    node.appendChild(el('p', 'small', note));
    node.appendChild(grid(rows.map(eventCard)));
  }
  function fillEmpty(node, nextRows, venues, note) {
    clear(node);
    node.appendChild(el('h2', null, 'Tonight'));
    var rail = el('div', 'signal-clear');
    rail.setAttribute('aria-hidden', 'true');
    for (var i = 0; i < 4; i++) rail.appendChild(el('i'));
    node.appendChild(rail);
    node.appendChild(el('p', null, 'Nothing in the 5pm–5am window is still ahead in the latest feed.'));
    node.appendChild(el('p', 'small', note));
    if (nextRows.length) {
      node.appendChild(el('h2', 'as-h3', 'Next up'));
      node.appendChild(grid(nextRows.map(eventCard)));
    }
    if (venues.length) {
      node.appendChild(el('h2', 'as-h3', 'Open past midnight'));
      node.appendChild(grid(venues.slice(0, 8).map(venueCard)));
    }
  }
  function feedNote(iso, home) {
    var day = String(iso || '').slice(0, 10) || 'the last build';
    if (home) {
      return 'NYC Parks events and permitted street festivals are from NYC Open Data. Music, comedy, theatre, and nightlife are added from Ticketmaster when that key is set. Ticketmaster images sit only beside that event, and the link is the event page. Feed checked ' + day + '.';
    }
    return 'Listings come from NYC Open Data (Parks events and permitted street festivals) and, when a key is configured, Ticketmaster Discovery for music, comedy, theatre, and nightlife. Ticketmaster links are the event URL, with no affiliate tag. Images from Ticketmaster are loaded beside that event only. Feed checked ' + day + '.';
  }
  function bareZero(text) {
    return /(^|[^\d])0 (events|tonight|of those)\b/.test(text) || /\b(list|lists) 0\b/.test(text);
  }
  var WD_INDEX = { Mon: 0, Tue: 1, Wed: 2, Thu: 3, Fri: 4, Sat: 5, Sun: 6 };
  function weekendBounds(now) {
    var night = nightBounds(now);
    var p = nyParts(night.begin);
    var wd = WD_INDEX[p.weekday];
    var noon = nyInstant(+p.year, +p.month, +p.day, 12, 0).getTime();
    var friday = nyParts(new Date(noon + (4 - wd) * 24 * 60 * 60 * 1000));
    var begin = nyInstant(+friday.year, +friday.month, +friday.day, 5, 0);
    var end = nyInstant(+friday.year, +friday.month, +friday.day + 3, 5, 0);
    return { begin: begin, end: end };
  }
  function eveningParts(date) {
    var p = nyParts(date);
    if ((parseInt(p.hour, 10) % 24) < 5) {
      var noon = nyInstant(+p.year, +p.month, +p.day, 12, 0);
      p = nyParts(new Date(noon.getTime() - 24 * 60 * 60 * 1000));
    }
    return p;
  }
  function weekendPartition(events, now) {
    var bounds = weekendBounds(now);
    var rows = [];
    (events || []).forEach(function (ev) {
      if (!ev || !ev.start || ev.listing || ev.source === 'viator') return;
      var start = new Date(ev.start);
      if (isNaN(start.getTime()) || ended(ev, now)) return;
      if (start >= bounds.begin && start < bounds.end) rows.push(ev);
    });
    rows.sort(function (a, b) { return new Date(a.start) - new Date(b.start); });
    var groups = [];
    var index = {};
    rows.forEach(function (ev) {
      var p = eveningParts(new Date(ev.start));
      var key = p.year + '-' + p.month + '-' + p.day;
      if (!index[key]) {
        index[key] = {
          label: (LONG[p.weekday] || p.weekday) + ' ' + (MONTHS[+p.month - 1] || '') + ' ' + parseInt(p.day, 10),
          rows: []
        };
        groups.push(index[key]);
      }
      index[key].rows.push(ev);
    });
    return { bounds: bounds, groups: groups, count: rows.length };
  }
  function weekendFacts(bounds) {
    var fp = nyParts(bounds.begin);
    var sp = nyParts(nyInstant(+fp.year, +fp.month, +fp.day + 2, 12, 0));
    var friDay = parseInt(fp.day, 10);
    var sunDay = parseInt(sp.day, 10);
    var friMon = MONTHS[+fp.month - 1] || '';
    var sunMon = MONTHS[+sp.month - 1] || '';
    var span = fp.month === sp.month ? (friMon + ' ' + friDay + '\u2013' + sunDay)
      : (friMon + ' ' + friDay + '\u2013' + sunMon + ' ' + sunDay);
    return {
      span: span,
      when: (LONG[fp.weekday] || fp.weekday) + ' ' + friMon + ' ' + friDay + ' through ' +
        (LONG[sp.weekday] || sp.weekday) + ' ' + sunMon + ' ' + sunDay
    };
  }
  function weekendLine(facts, n) {
    var count = !n ? 'Nothing listed' : (n === 1 ? '1 event' : (n + ' events'));
    return 'Fri\u2013Sun ' + facts.span + ' \u00b7 ' + count;
  }
  function weekendShort(facts, n) {
    var mid;
    if (n === 1) mid = 'The feeds list 1 event in that window that has not already ended. ';
    else if (n) mid = 'The feeds list ' + n + ' events in that window that have not already ended. ';
    else mid = 'No listing in the feeds starts in that window and is still ahead. Venues that list hours past midnight are below. ';
    return 'This weekend in New York is ' + facts.when + ', from Friday at 5am through Monday at 5am. ' + mid +
      'Listings come from NYC Open Data and Ticketmaster when a key is set. ' +
      'A missing show means the feed did not include it. Bar service still stops at 4am under state law.';
  }
  function weekendNote(iso) {
    var day = String(iso || '').slice(0, 10) || 'the last build';
    return 'Events that start between Friday at 5am and Monday at 5am New York time. A start after midnight is shown on the previous night, same as Tonight. Listings come from NYC Open Data and, when a key is configured, Ticketmaster Discovery. Ticketmaster links are the event URL. Feed checked ' + day + '.';
  }
  function fillWeekend(node, groups, note) {
    clear(node);
    node.appendChild(el('h2', null, 'This weekend'));
    if (!groups.length) {
      node.appendChild(el('p', null, 'No listing in the Friday-through-Sunday window is still ahead in the latest feed.'));
      node.appendChild(el('p', 'small', note));
      return;
    }
    node.appendChild(el('p', 'small', note));
    groups.forEach(function (g) {
      node.appendChild(el('h2', 'as-h3', g.label));
      node.appendChild(grid(g.rows.map(eventCard)));
    });
  }
  function applyWeekend(feed, now) {
    var part = weekendPartition(feed.events || [], now);
    var facts = weekendFacts(part.bounds);
    var line = weekendLine(facts, part.count);
    var lineNode = document.querySelector('[data-night-line]');
    if (lineNode && !bareZero(line)) lineNode.textContent = line;
    var summary = document.querySelector('[data-night-summary]');
    if (summary && summary.children && summary.children.length) {
      var text = weekendShort(facts, part.count);
      if (text && !bareZero(text)) summary.children[summary.children.length - 1].textContent = text;
    }
    var stamp = document.querySelector('[data-feed-updated]');
    var refresh = refreshStamp(feed.fetched_at);
    if (stamp && refresh) stamp.textContent = 'Updated ' + refresh;
    fillWeekend(section, part.groups, weekendNote(feed.fetched_at));
  }
  function apply(feed, venuesDoc) {
    ((venuesDoc && venuesDoc.venues) || []).forEach(function (v) {
      if (v && v.slug && typeof v.photo === 'string' && /^img\/[a-z0-9-]+\.webp$/.test(v.photo)) VENUE_PHOTO[v.slug] = v.photo;
    });
    var now = new Date();
    if ((section.getAttribute('data-night-page') || '') === 'weekend') {
      applyWeekend(feed, now);
      return;
    }
    var part = partition(feed.events || [], now);
    var facts = factsFrom(part.bounds.begin);
    var late = lateVenues(venuesDoc, part.bounds.begin);
    var active = part.tonight.length + part.week.length;
    var line = heroLine(facts, part.tonight.length, active, late.length);
    var lineNode = document.querySelector('[data-night-line]');
    if (lineNode && !bareZero(line)) lineNode.textContent = line;
    var summary = document.querySelector('[data-night-summary]');
    var kind = summary ? summary.getAttribute('data-night-summary') : '';
    var home = (section.getAttribute('data-night-page') || kind) !== 'tonight';
    var note = feedNote(feed.fetched_at, home);
    if (summary && summary.children && summary.children.length) {
      var nVenues = venuesDoc ? 0 : parseInt(summary.getAttribute('data-checked') || '', 10);
      if (venuesDoc) ((venuesDoc.venues) || []).forEach(function (v) { if (v && v.status !== 'closed') nVenues++; });
      if (!venuesDoc) nVenues = parseInt(summary.getAttribute('data-checked') || '', 10);
      var text = '';
      if (kind === 'tonight') text = tonightShort(facts, part.tonight.length, part.week.length);
      else if (nVenues) text = homeShort(nVenues, part.tonight.length, late.length, facts);
      if (text && !bareZero(text)) summary.children[summary.children.length - 1].textContent = text;
    }
    var stamp = document.querySelector('[data-feed-updated]');
    var refresh = refreshStamp(feed.fetched_at);
    if (stamp && refresh) stamp.textContent = 'Updated ' + refresh;
    var weekNote = 'The next listings after tonight, from the same feeds.';
    var weekSection = document.querySelector('[data-week-events]');
    if (home) {
      if (part.tonight.length) {
        fillEvents(section, "What's on in NYC tonight / this week", note, part.tonight.concat(part.week).slice(0, 6), 'No evening parks, festival, or ticketed listings are in the latest feed.');
      } else {
        fillEmpty(section, part.week.slice(0, 6), late, note);
      }
    } else if (part.tonight.length) {
      fillSignal(section, 'Tonight', note, part.tonight.slice(0, 80));
      if (weekSection) fillEvents(weekSection, 'This week', weekNote, part.week.slice(0, 24), 'No later listings in this feed.');
    } else {
      fillEmpty(section, part.week.slice(0, 6), late, note);
      if (weekSection) fillEvents(weekSection, 'Later this week', weekNote, part.week.slice(6, 30), 'No later listings in this feed.');
    }
  }

  var eventsUrl = section.getAttribute('data-events') || '/data/events.json';
  var venuesUrl = section.getAttribute('data-venues') || '/data/venues.json';
  Promise.all([get(eventsUrl), get(venuesUrl)]).then(function (pair) {
    if (!pair[0] || !pair[0].events) return;
    apply(pair[0], pair[1]);
  });
})();
