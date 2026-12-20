/* Click probe for analytics.js. Run from the repo root: node _build/test_analytics.js
   The listener is the document capture handler, so a link created after load is covered. */
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const root = path.resolve(__dirname, '..');
const src = fs.readFileSync(path.join(root, 'analytics.js'), 'utf8');
const clicks = [];
const listeners = [];
const store = {};
const document = {
  addEventListener(type, fn, capture) { listeners.push({type, fn, capture}); },
  querySelectorAll() { return []; },
  documentElement: {}
};
const window = {
  document,
  location: {
    hostname: 'nynightlife.com',
    pathname: '/tonight/',
    href: 'https://nynightlife.com/tonight/',
    search: ''
  },
  navigator: {sendBeacon() { return true; }},
  posthog: {
    __loaded: true,
    capture(name, props, opts) { clicks.push({name, props, opts}); }
  }
};
window.window = window;
const context = {
  window,
  document,
  navigator: window.navigator,
  localStorage: {
    getItem(k) { return Object.prototype.hasOwnProperty.call(store, k) ? store[k] : null; },
    setItem(k, v) { store[k] = String(v); },
    removeItem(k) { delete store[k]; }
  },
  URL,
  URLSearchParams,
  console
};
vm.createContext(context);
vm.runInContext(src, context);

const click = listeners.filter(l => l.type === 'click');
if (click.length !== 1 || click[0].capture !== true) {
  console.error('expected one capture click listener, got', click.length, click.map(l => l.capture));
  process.exit(1);
}

function link(href, text, extra) {
  const url = new URL(href, 'https://nynightlife.com/tonight/');
  const el = {
    tagName: 'A',
    hostname: url.hostname,
    href: url.href,
    textContent: text,
    dataset: extra || {},
    getAttribute(name) { return name === 'href' ? href : null; },
    closest(sel) { return sel === 'a,button' ? el : null; }
  };
  return el;
}

function fire(el) {
  const child = {closest(sel) { return sel === 'a,button' ? el : null; }};
  click[0].fn({target: child});
}

const affiliateCases = [
  ['https://www.viator.com/tours/New-York-City/x?pid=P00330813', 'NYC night tours', 'viator.com'],
  ['https://viator.com/searchResults/all?text=NYC', 'See tours', 'viator.com'],
  ['https://affiliate.klook.com/redirect?aid=145278&aff_adid=1599974', 'Top of the Rock', 'affiliate.klook.com'],
  ['https://www.klook.com/en-US/activity/2964/', 'Top of the Rock', 'klook.com']
];

const ticketCases = [
  ['https://www.ticketmaster.com/event/abc', 'Ten Oclock Show Tickets via Ticketmaster', 'ticketmaster.com'],
  ['https://concerts.ticketmaster.com/event/abc', 'Show', 'ticketmaster.com'],
  ['https://www.universe.com/events/daydream-air-XV56PW?ref=ticketmaster', 'Universe listing', 'universe.com']
];

const outboundCases = [
  ['https://www.getyourguide.com/new-york-l59/', 'New York'],
  ['https://www.feverup.com/m/776481', 'Fever listing'],
  ['https://fever.com/nyc', 'Fever'],
  ['https://www.google.com/maps/search/?api=1&query=Nebula', 'Directions']
];

let failed = 0;
function check(name, ok, extra) {
  if (!ok) {
    failed += 1;
    console.error('FAIL', name, extra === undefined ? '' : JSON.stringify(extra));
  }
}

function names() {
  return clicks.map(c => c.name);
}

affiliateCases.forEach(([href, text, partner]) => {
  clicks.length = 0;
  const el = link(href, '  ' + text + '  \n', {partner: 'ignored', placement: 'probe'});
  fire(el);
  const hit = clicks[0];
  check(partner + ' event', hit && hit.name === 'affiliate_click' && clicks.length === 1, clicks);
  check(partner + ' not ticket_click', names().indexOf('ticket_click') === -1, clicks);
  if (!hit) return;
  check(partner + ' partner', hit.props.partner === partner, hit.props);
  check(partner + ' href', hit.props.href === el.href, hit.props.href);
  check(partner + ' text', hit.props.link_text === text, hit.props.link_text);
  check(partner + ' path', hit.props.$pathname === '/tonight/', hit.props.$pathname);
  check(partner + ' placement kept', hit.props.placement === 'probe', hit.props.placement);
  check(partner + ' beacon', hit.opts && hit.opts.transport === 'sendBeacon' && hit.opts.send_instantly === true, hit.opts);
});

ticketCases.forEach(([href, text, partner]) => {
  clicks.length = 0;
  const el = link(href, '  ' + text + '  \n', {partner: 'ignored', placement: 'probe'});
  fire(el);
  const hit = clicks[0];
  check(partner + ' ticket event', hit && hit.name === 'ticket_click' && clicks.length === 1, clicks);
  check(partner + ' not affiliate_click', names().indexOf('affiliate_click') === -1, clicks);
  if (!hit) return;
  check(partner + ' ticket partner', hit.props.partner === partner, hit.props);
  check(partner + ' ticket href', hit.props.href === el.href, hit.props.href);
  check(partner + ' ticket text', hit.props.link_text === text, hit.props.link_text);
  check(partner + ' ticket path', hit.props.$pathname === '/tonight/', hit.props.$pathname);
  check(partner + ' ticket placement kept', hit.props.placement === 'probe', hit.props.placement);
  check(partner + ' ticket beacon', hit.opts && hit.opts.transport === 'sendBeacon' && hit.opts.send_instantly === true, hit.opts);
});

clicks.length = 0;
const late = link('https://www.ticketmaster.com/event/late', 'Added later');
fire(late);
check('dynamic ticketmaster', clicks.length === 1 && clicks[0].name === 'ticket_click' && clicks[0].props.partner === 'ticketmaster.com', clicks);
check('dynamic ticketmaster not affiliate', names().indexOf('affiliate_click') === -1, clicks);

outboundCases.forEach(([href, text]) => {
  clicks.length = 0;
  fire(link(href, text));
  check(text + ' stays outbound', clicks.length === 1 && clicks[0].name === 'outbound_click', clicks);
  check(text + ' not affiliate_click', names().indexOf('affiliate_click') === -1, clicks);
  check(text + ' not ticket_click', names().indexOf('ticket_click') === -1, clicks);
});
check('outbound still beacons', clicks[0] && clicks[0].opts && clicks[0].opts.transport === 'sendBeacon', clicks[0] && clicks[0].opts);

clicks.length = 0;
fire(link('https://example.com/out?next=https://www.viator.com/tours', 'Not Viator'));
check('substring is not a partner', clicks.length === 1 && clicks[0].name === 'outbound_click' && !clicks[0].props.partner, clicks);

clicks.length = 0;
fire(link('/venues/nebula.html', 'Nebula'));
check('internal link is quiet', clicks.length === 0, clicks);

clicks.length = 0;
fire(link('https://nynightlife.com/guides/nyc-dress-codes.html', 'Dress codes'));
check('own host is quiet', clicks.length === 0, clicks);

if (failed) {
  console.error(failed + ' failed');
  process.exit(1);
}
console.log('ok');
