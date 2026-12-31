/**
 * GlassCase — shared component system
 *
 * Injects the header and footer into every page. A page only needs:
 *   <div id="shared-header"></div>
 *   <div id="shared-footer"></div>   (the whole footer, with its legal lines, is built here)
 *   <script src="/js/components.js"></script>
 *
 * Nav links, footer links and the marks are maintained here, in one place.
 * Styles are in /css/style.css.
 *
 * Rules for this file
 * 1. No hard-coded colours on injected elements, apart from the fixed colours
 *    inside the three marks. Everything else comes from the tokens in style.css.
 * 2. No inline style attributes.
 * 3. The theme toggle is wired by gcInitThemeToggle() after injection: every
 *    element with [data-theme-toggle] is picked up.
 * 4. Giscus comments load only on request (gcInitComments) and follow the site theme (gcSyncGiscusTheme). Light mode uses
 *    "light_high_contrast" so the metadata text stays readable.
 */

/* The GlassCase mark: one beam of plain light, a prism, three rays.
   Beam and prism take the page's ink colour; the rays are the brand's blue,
   cyan and gold. */
function gcMark(extraClass) {
  return `<svg class="mark${extraClass ? ' ' + extraClass : ''}" viewBox="0 0 100 100" aria-hidden="true" focusable="false">
    <path class="mark-beam" d="M6 50 H25" fill="none" stroke-width="9" stroke-linecap="round"/>
    <path class="mark-prism" d="M34 16 L62 50 L34 50 Z"/>
    <path class="mark-facet" d="M34 50 L62 50 L34 84 Z"/>
    <path d="M74.4 41.6 L92.7 29.3" fill="none" stroke="#4A9FD8" stroke-width="8" stroke-linecap="round"/>
    <path d="M77 50 H95" fill="none" stroke="#3ABEF9" stroke-width="8" stroke-linecap="round"/>
    <path d="M74.4 58.4 L92.7 70.7" fill="none" stroke="#F4C430" stroke-width="8" stroke-linecap="round"/>
  </svg>`;
}

/* The three sites as badges, each on its own ground colour */
const GC_FAMILY = {
  jay: `<svg viewBox="0 0 60 60" aria-hidden="true" focusable="false">
    <circle cx="30" cy="30" r="30" fill="#F6F6F2"/>
    <g transform="translate(30 30) scale(0.98)">
      <rect x="-5.5" y="-21" width="11" height="42" rx="5.5" fill="#2F5DF5"/>
      <rect x="-5.5" y="-21" width="11" height="42" rx="5.5" fill="#FFC933" transform="rotate(60)"/>
      <rect x="-5.5" y="-21" width="11" height="42" rx="5.5" fill="#F9477E" transform="rotate(120)"/>
      <path d="M11 0 L5.5 3.175 L5.5 -3.175 Z M-11 0 L-5.5 3.175 L-5.5 -3.175 Z" fill="#FF7A2F"/>
      <path d="M5.5 9.526 L5.5 3.175 L0 6.351 Z M-5.5 -9.526 L-5.5 -3.175 L0 -6.351 Z" fill="#8B3DEB"/>
      <path d="M-5.5 9.526 L0 6.351 L-5.5 3.175 Z M5.5 -9.526 L0 -6.351 L5.5 -3.175 Z" fill="#1DB86A"/>
      <path d="M5.5 3.175 L0 6.351 L-5.5 3.175 L-5.5 -3.175 L0 -6.351 L5.5 -3.175 Z" fill="#2E1418"/>
    </g>
  </svg>`,
  glasscase: `<svg viewBox="0 0 60 60" aria-hidden="true" focusable="false">
    <circle cx="30" cy="30" r="28.5" fill="#0F1730" stroke="#4A9FD8" stroke-width="3"/>
    <g transform="translate(9 9) scale(0.42)">
      <path d="M6 50 H25" fill="none" stroke="#E8F4F8" stroke-width="9" stroke-linecap="round"/>
      <path d="M34 16 L62 50 L34 50 Z" fill="#E8F4F8"/>
      <path d="M34 50 L62 50 L34 84 Z" fill="#8FB4D6"/>
      <path d="M74.4 41.6 L92.7 29.3" fill="none" stroke="#4A9FD8" stroke-width="8" stroke-linecap="round"/>
      <path d="M77 50 H95" fill="none" stroke="#3ABEF9" stroke-width="8" stroke-linecap="round"/>
      <path d="M74.4 58.4 L92.7 70.7" fill="none" stroke="#F4C430" stroke-width="8" stroke-linecap="round"/>
    </g>
  </svg>`,
  lightkey: `<svg viewBox="0 0 60 60" aria-hidden="true" focusable="false">
    <circle cx="30" cy="30" r="30" fill="#F5F0E8"/>
    <svg x="9" y="8.5" width="42" height="42" viewBox="6 5 88 88">
      <path d="M31 85V46A19 19 0 0 1 69 46V85Z" fill="#F1D4AE"/>
      <path d="M17 83V46A33 33 0 0 1 83 46V83H69V46A19 19 0 0 0 31 46V83Z" fill="#8B7355"/>
      <path d="M14.5 83a2 2 0 0 1 2-2h13a2 2 0 0 1 2 2v4a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2zM68.5 83a2 2 0 0 1 2-2h13a2 2 0 0 1 2 2v4a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2z" fill="#5C4D3A"/>
      <path d="M37.5 84h25a2.5 2.5 0 0 1 0 5h-25a2.5 2.5 0 0 1 0-5z" fill="#3D7A8A"/>
      <path d="M46.12 31.51 L40.42 10.26 L59.58 10.26 L53.88 31.51Z" fill="#9A5530"/>
    </svg>
  </svg>`
};

const COMPONENTS = {
  header: `
    <header class="site-header" id="top">
      <div class="site-header__inner">
        <a href="/" class="brand">
          ${gcMark()}
          <span class="brand__name">Glass<i aria-hidden="true">/</i>Case</span>
        </a>
        <button type="button" class="toggle menu-button" aria-expanded="false" aria-controls="siteNav" data-on-click="toggleMobileMenu">Menu</button>
        <nav class="site-nav" id="siteNav" aria-label="Primary">
          <a href="/tools" data-nav="tools">Tools</a>
          <a href="/findings" data-nav="findings">Findings</a>
          <a href="/commentary" data-nav="commentary">Commentary</a>
          <a href="/submissions" data-nav="submissions">Submissions</a>
          <a href="/position/" data-nav="position">Position Paper</a>
          <span class="site-nav__rule" aria-hidden="true"></span>
          <a href="https://lightkey.org">LightKey</a>
        </nav>
        <div class="site-header__tools">
          <button type="button" class="toggle" id="gcReadingToggle"
                  aria-pressed="false"
                  title="Wider line spacing for easier reading">
            <b aria-hidden="true">Aa</b> <span class="toggle__label">Relaxed reading</span>
          </button>
          <button type="button" class="toggle" id="theme-toggle" data-theme-toggle
                  aria-pressed="false"
                  title="Switch between the dark and light themes">
            <svg class="toggle__icon" viewBox="0 0 20 20" aria-hidden="true" focusable="false"><circle cx="10" cy="10" r="3.9" fill="currentColor"/><path d="M10 1.6v2.3M10 16.1v2.3M1.6 10h2.3M16.1 10h2.3M4.1 4.1l1.6 1.6M14.3 14.3l1.6 1.6M4.1 15.9l1.6-1.6M14.3 5.7l1.6-1.6" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" fill="none"/></svg><span class="toggle__label">Light</span>
          </button>
        </div>
      </div>
    </header>
  `,

  footer: `
    <footer class="site-footer">
    <div class="stripe" aria-hidden="true"><i></i><i></i><i></i></div>
    <div class="site-footer__inner" id="contact">
      <div class="site-footer__top">
        <div>
          ${gcMark()}
          <p class="site-footer__title">Get in touch</p>
          <a class="site-footer__email" href="mailto:research@glasscase.org">research@glasscase.org</a>
          <p class="site-footer__tagline">GlassCase®. Making integrity visible.</p>
          <p class="site-footer__wcag"><a class="site-footer__wcag-badge" href="https://www.w3.org/WAI/WCAG2AA-Conformance" title="Explanation of WCAG 2 Level AA conformance"><img src="/badges/wcag2.2AA.png" width="88" height="31" alt="Level AA conformance, W3C Web Content Accessibility Guidelines 2.2"></a><a href="/legal#conformance">Accessibility statement</a></p>
        </div>
        <nav class="site-footer__cols" aria-label="Footer links">
          <div class="site-footer__col site-footer__col--tall">
            <h2>Site</h2>
            <a href="/">Home</a>
            <a href="/tools">Tools</a>
            <a href="/findings">Findings</a>
            <a href="/commentary">Commentary</a>
            <a href="/submissions">Submissions</a>
            <a href="/position/">Position Paper</a>
          </div>
          <div class="site-footer__col">
            <h2>More</h2>
            <a href="/glossary">Glossary</a>
            <a href="/corrections">Corrections</a>
            <a href="/legal">Use, Privacy &amp; Legal</a>
            <a href="#" data-on-click="resetAnalyticsConsent">Cookie Settings</a>
          </div>
          <div class="site-footer__col">
            <h2>Elsewhere</h2>
            <a href="https://linkedin.com/company/glasscase-org" target="_blank" rel="noopener noreferrer" aria-describedby="new-tab-note" title="Opens in a new tab.">LinkedIn</a>
            <a href="https://glasscase.substack.com/" target="_blank" rel="noopener noreferrer" aria-describedby="new-tab-note" title="Opens in a new tab.">Substack</a>
            <a href="https://bsky.app/profile/glasscase.org" target="_blank" rel="noopener noreferrer" aria-describedby="new-tab-note" title="Opens in a new tab.">Bluesky</a>
          </div>
        </nav>
      </div>
      <div class="family">
        <span class="family__label">The three sites</span>
        <a href="https://jayspudvilas.com/">${GC_FAMILY.jay}<span>Jay Spudvilas</span></a>
        <a href="/" aria-current="true">${GC_FAMILY.glasscase}<span>GlassCase</span></a>
        <a href="https://lightkey.org/">${GC_FAMILY.lightkey}<span>LightKey</span></a>
        <a class="site-footer__totop" href="#top">Back to top<svg width="11" height="11" viewBox="0 0 10 10" aria-hidden="true" focusable="false"><path d="M5 9 V1.5 M1.5 5 L5 1.5 L8.5 5" fill="none" stroke="currentColor" stroke-width="1.6"/></svg></a>
      </div>
      <div class="site-footer__bottom">
        <p class="site-footer__copyright">&copy; 2025&ndash;2027 Jay Spudvilas. Built in Australia.</p>
        <p class="site-footer__legal">Information only, not legal advice. GlassCase® is a <a href="https://search.ipaustralia.gov.au/trademarks/search/view/2622499" target="_blank" rel="noopener noreferrer" aria-describedby="new-tab-note" title="Opens in a new tab.">registered trade mark<span class="visually-hidden">: the GlassCase record on IP Australia</span></a> of Jayden Spudvilas-Powell.</p>
      </div>
    </div>
    </footer>
  `
};

function gcStore(key, value) {
  try {
    if (value === undefined) return localStorage.getItem(key);
    localStorage.setItem(key, value);
  } catch (e) { /* storage blocked: preferences just won't persist */ }
  return null;
}

function gcGetGiscusTheme() {
  return document.documentElement.getAttribute('data-theme') === 'light'
    ? 'light_high_contrast'
    : 'dark';
}

// Comments load only when someone asks. Until then the page holds the giscus
// settings in an inert script, and nothing is sent to giscus or GitHub.
function gcInitComments() {
  const btn = document.querySelector('.comments-show');
  const inert = document.querySelector('script[data-giscus-src]');
  if (!btn || !inert) return;
  btn.hidden = false;
  btn.addEventListener('click', function() {
    const s = document.createElement('script');
    Array.prototype.forEach.call(inert.attributes, function(a) {
      if (a.name !== 'type' && a.name !== 'data-giscus-src') s.setAttribute(a.name, a.value);
    });
    s.setAttribute('data-theme', gcGetGiscusTheme());
    s.src = inert.getAttribute('data-giscus-src');
    s.async = true;
    const section = btn.closest('section');
    const heading = section && section.querySelector('h2');
    inert.replaceWith(s);
    btn.remove();
    gcInitGiscusThemeBridge();
    // The button is gone, so focus moves to the section heading (WCAG 2.4.3)
    if (heading) { heading.setAttribute('tabindex', '-1'); heading.focus(); }
  });
}

function gcSyncGiscusTheme() {
  const giscusScript = document.querySelector('script[src="https://giscus.app/client.js"]');
  if (!giscusScript) return;

  const theme = gcGetGiscusTheme();
  if (giscusScript.getAttribute('data-theme') !== theme) {
    giscusScript.setAttribute('data-theme', theme);
  }

  const giscusFrame = document.querySelector('iframe.giscus-frame');
  if (giscusFrame && giscusFrame.contentWindow) {
    giscusFrame.contentWindow.postMessage(
      { giscus: { setConfig: { theme: theme } } },
      'https://giscus.app'
    );
  }
}

function gcInitGiscusThemeBridge() {
  const giscusScript = document.querySelector('script[src="https://giscus.app/client.js"]');
  if (!giscusScript) return;

  gcSyncGiscusTheme();

  // Giscus iframe is async; retry briefly so the first render picks up site theme.
  let attempts = 0;
  const retryTimer = setInterval(function() {
    attempts += 1;
    gcSyncGiscusTheme();
    if (document.querySelector('iframe.giscus-frame') || attempts >= 20) {
      clearInterval(retryTimer);
    }
  }, 150);
}

function gcCurrentSection() {
  const path = window.location.pathname;
  if (path.includes('tools') || path.includes('consideration-matrix') || path.includes('redaction-taxonomy') || path.includes('stress-mapper')) return 'tools';
  if (path.includes('findings') || path.includes('/articles/')) return 'findings';
  if (path.includes('commentary')) return 'commentary';
  if (path.includes('submissions')) return 'submissions';
  if (path.includes('position')) return 'position';
  return '';
}

function injectComponents() {
  const headerEl = document.getElementById('shared-header');
  const mobileMenuEl = document.getElementById('shared-mobile-menu');
  const footerEl = document.getElementById('shared-footer');

  if (headerEl) headerEl.outerHTML = COMPONENTS.header;
  if (mobileMenuEl) mobileMenuEl.remove();   // the menu now opens inside the header
  if (footerEl) footerEl.outerHTML = COMPONENTS.footer;
  // Pages with a giscus comments box only partly conform (see the accessibility
  // statement), so the conformance logo is left off them; the statement link stays.
  if (document.querySelector('script[src*="giscus.app"], .comments-note')) {
    const badge = document.querySelector('.site-footer__wcag-badge');
    if (badge) badge.remove();
  }

  // Mark the current section in the nav
  const section = gcCurrentSection();
  if (section) {
    const link = document.querySelector(".site-nav [data-nav='" + section + "']");
    if (link) link.setAttribute('aria-current', 'page');
  }
  // The footer menu marks the current page too, as LightKey and jayspudvilas.com do (WCAG 2.4.8)
  const here = window.location.pathname.replace(/index\.html$/, '').replace(/\.html$/, '');
  document.querySelectorAll('.site-footer__col a[href^="/"]').forEach(function (a) {
    const href = a.getAttribute('href');
    if (href === here) a.setAttribute('aria-current', 'page');
    else if (href !== '/' && here.startsWith(href + '/')) a.setAttribute('aria-current', 'true');
  });

  gcInitThemeToggle();
  gcInitReadingToggle();
  gcInitGiscusThemeBridge();
  gcInitComments();
}

function gcInitThemeToggle() {
  const btns = Array.from(document.querySelectorAll('[data-theme-toggle]'));
  if (!btns.length) return;

  let transitionTimer = null;

  function applyTheme(theme, animate) {
    const root = document.documentElement;
    if (animate) {
      root.setAttribute('data-theme-transitioning', '');
      if (transitionTimer) clearTimeout(transitionTimer);
    } else {
      root.removeAttribute('data-theme-transitioning');
    }

    const light = theme === 'light';
    if (light) root.setAttribute('data-theme', 'light');
    else root.removeAttribute('data-theme');

    btns.forEach(function(btn) {
      btn.setAttribute('aria-pressed', String(light));
    });
    // Saved only when someone picks a theme, so a first visit stores nothing
    if (animate) gcStore('glasscase-theme', light ? 'light' : 'dark');

    if (animate) {
      transitionTimer = setTimeout(function() {
        root.removeAttribute('data-theme-transitioning');
      }, 300);
    }

    gcSyncGiscusTheme();
  }

  const saved = gcStore('glasscase-theme');
  const initial = saved === 'light' || (saved === null && document.documentElement.getAttribute('data-theme') === 'light') ? 'light' : 'dark';
  applyTheme(initial, false);

  // Until someone picks a theme, the page follows the device's light or dark setting (the
  // <head> applies it before the first paint) and keeps following it if the setting changes.
  const mq = window.matchMedia ? window.matchMedia('(prefers-color-scheme: light)') : null;
  if (mq && mq.addEventListener) mq.addEventListener('change', function(e) { if (gcStore('glasscase-theme') === null) applyTheme(e.matches ? 'light' : 'dark', false); });

  btns.forEach(function(btn) {
    btn.addEventListener('click', function() {
      const current = document.documentElement.getAttribute('data-theme');
      applyTheme(current === 'light' ? 'dark' : 'light', true);
    });
  });
}

function gcInitReadingToggle() {
  const btn = document.getElementById('gcReadingToggle');
  if (!btn) return;

  function apply(on) {
    btn.setAttribute('aria-pressed', String(on));
    document.body.classList.toggle('reading-relaxed', on);
    // The <head> of each page sets data-reading before the first paint; this keeps it in step
    if (on) document.documentElement.setAttribute('data-reading', 'relaxed');
    else document.documentElement.removeAttribute('data-reading');
  }

  apply(gcStore('glasscase-reading') === 'relaxed');
  btn.addEventListener('click', function() {
    const on = btn.getAttribute('aria-pressed') !== 'true';
    apply(on);
    gcStore('glasscase-reading', on ? 'relaxed' : 'standard');
  });
}

// On most pages this script sits at the end of <body>, so the placeholders
// already exist: build the header straight away to avoid a layout jump.
if (document.getElementById('shared-header') || document.readyState !== 'loading') injectComponents();
else document.addEventListener('DOMContentLoaded', injectComponents);

/* Buttons and links name the function they run in a data-on-click,
   data-on-input or data-on-change attribute. The content security policy
   blocks inline onclick="…" handlers, so one listener here runs them. */
(function () {
  function run(e) {
    var attr = 'data-on-' + e.type;
    var el = e.target && e.target.closest ? e.target.closest('[' + attr + ']') : null;
    if (!el) return;
    var fn = window[el.getAttribute(attr)];
    if (typeof fn !== 'function') return;
    if (e.type === 'click' && el.tagName === 'A') e.preventDefault();
    fn.call(el, el, e);
  }
  /* The 404 page's Go Back button. Without a previous page it goes home. */
  window.goBack = function () { if (history.length > 1) history.back(); else location.href = '/'; };
  ['click', 'input', 'change'].forEach(function (type) {
    document.addEventListener(type, run);
  });
})();

/* Law watch (scripts/law-watch.py). The light is written into the page when it changes. This adds
   when the legislation behind each light was last confirmed, from law-status.json on this site: the
   oldest last reading among that light's own laws, not the day the watch last ran. If any of them
   has not been read for a week, the light turns amber, so a stopped or failing watch never passes
   for green. */
(function () {
  'use strict';
  var box = document.querySelector('.law-watch');
  if (!box) return;
  var DAY = 864e5;
  function words(day) {
    var then = new Date(day + 'T12:00:00');
    var days = Math.round((Date.now() - then.getTime()) / DAY);
    if (isNaN(days)) return null;
    return { days: days, text: days <= 0 ? 'today' : days === 1 ? 'yesterday'
      : then.toLocaleDateString('en-AU', { day: 'numeric', month: 'long' }) };
  }
  function show(status) {
    // No reading to hand (the file is missing or broken, or this is a saved copy): never green. A
    // light that cannot be confirmed says so
    var none = !status || !status.laws;
    var links = box.querySelectorAll('.law-watch__s');
    for (var i = 0; i < links.length; i++) {
      var a = links[i];
      if (/law-watch--red/.test(a.className)) continue;
      if (none) {
        a.className = a.className.replace(/law-watch--[a-z]+/, 'law-watch--unconfirmed');
        a.lastChild.nodeValue = 'We could not load today’s reading of the legislation';
        continue;
      }
      // Keys are separated by spaces, but a key can contain spaces too (South Australian ones name the Act,
      // 'sa:c/a/freedom of information act 1991'), so split only before the next register prefix
      var keys = (a.getAttribute('data-laws') || '').split(/\s+(?=[a-z]+:)/).filter(Boolean);
      if (!keys.length) continue;
      var reads = keys.map(function (k) { return (status.laws[k] || {}).last_read || ''; });
      var day = reads.indexOf('') === -1 ? reads.sort()[0] : '';
      var w = day ? words(day) : null;
      if (!w || w.days > 7) {
        a.className = a.className.replace(/law-watch--[a-z]+/, 'law-watch--unconfirmed');
        a.lastChild.nodeValue = w ? 'We could not confirm the legislation: last confirmed ' + w.text
          : 'We could not confirm the legislation this week';
        continue;
      }
      if (!/law-watch--(ok|from|reviewed)/.test(a.className)) continue;
      var s = a.querySelector('.law-watch__when') || a.appendChild(document.createElement('span'));
      s.className = 'law-watch__when';
      s.textContent = '. Confirmed ' + w.text;
    }
  }
  if (!window.fetch) return show(null);
  fetch('/law-status.json', { cache: 'no-cache' })
    .then(function (r) { return r.ok ? r.json() : null; })
    .then(show)
    .catch(function () { show(null); });
})();

/* The light's key on the legal page: amber and red pulse twice each time the key comes into view,
   as they do at the top of a page, so a reader sees what the pulse means. No motion for people who
   ask for less (the CSS keeps the dots still). */
(function () {
  'use strict';
  var key = document.querySelector('.lw-key');
  if (!key || !window.IntersectionObserver) return;
  new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      if (!e.isIntersecting) return;
      key.classList.remove('lw-key--play');
      void key.offsetWidth;
      key.classList.add('lw-key--play');
    });
  }, { threshold: 0.6 }).observe(key);
})();
