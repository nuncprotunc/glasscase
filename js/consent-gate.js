/* consent-gate.js — GlassCase
   Lightweight analytics consent gate.
   No scripts load before explicit consent. Default = decline. */
(function () {
  'use strict';

  var GA_ID = 'G-NQYBDXY248';
  var AHREFS_KEY = '5ak5S54IdTWG1s2khqZLcg';
  var STORE = 'analytics_consent';

  /* ── state ── */
  function get()  { try { return localStorage.getItem(STORE); } catch (e) { return null; } }
  function set(v) { try { localStorage.setItem(STORE, v); }    catch (e) {} }

  /* Withdrawing consent also removes the cookies Google Analytics has set. */
  function clearGaCookies() {
    try {
      var host = location.hostname.replace(/^www\./, '');
      var scopes = ['', '; domain=' + host, '; domain=.' + host];
      document.cookie.split(';').forEach(function (c) {
        var name = c.split('=')[0].trim();
        if (name.indexOf('_ga') !== 0 && name !== '_gid' && name !== '_gat') return;
        scopes.forEach(function (d) {
          document.cookie = name + '=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/' + d;
        });
      });
    } catch (e) {}
  }

  /* ── loaders ── */
  function loadGA() {
    if (document.querySelector('script[src*="googletagmanager"]')) return;
    var s = document.createElement('script');
    s.async = true;
    s.src = 'https://www.googletagmanager.com/gtag/js?id=' + GA_ID;
    document.head.appendChild(s);
    window.dataLayer = window.dataLayer || [];
    function gtag() { dataLayer.push(arguments); }
    window.gtag = gtag;
    gtag('js', new Date());
    gtag('config', GA_ID);
  }

  function loadAhrefs() {
    if (!AHREFS_KEY || document.querySelector('script[src*="ahrefs"]')) return;
    var s = document.createElement('script');
    s.async = true;
    s.src = 'https://analytics.ahrefs.com/analytics.js';
    s.setAttribute('data-key', AHREFS_KEY);
    document.head.appendChild(s);
  }

  function loadAll() { loadGA(); loadAhrefs(); }

  /* ── banner ── */
  function css() {
    var el = document.createElement('style');
    el.textContent =
      '#cg-banner{position:fixed;bottom:0;left:0;right:0;z-index:10000;' +
      'background:rgba(15,20,30,.97);color:#e2e8f0;font-family:-apple-system,BlinkMacSystemFont,sans-serif;' +
      'font-size:14px;line-height:1.5;padding:16px 24px;display:flex;align-items:center;' +
      'justify-content:center;gap:16px;flex-wrap:wrap;box-shadow:0 -2px 12px rgba(0,0,0,.3)}' +
      '#cg-banner a{color:inherit;text-decoration:underline;text-underline-offset:3px;font-weight:600;white-space:nowrap}' +
      '#cg-banner p{margin:0;flex:1 1 320px}' +
      '.cg-btn{border:none;border-radius:6px;padding:8px 20px;font-size:13px;font-weight:600;' +
      'cursor:pointer;transition:opacity .2s}' +
      '.cg-btn--accept{background:#3b82f6;color:#fff}' +
      '.cg-btn--decline{background:transparent;color:#94a3b8;border:1px solid #475569}' +
      '.cg-btn:hover{opacity:.85}' +
      '@media(max-width:600px){#cg-banner{flex-direction:column;text-align:center;gap:12px}' +
      '#cg-banner p{flex:none}}';
    document.head.appendChild(el);
  }

  /* Keep keyboard focus in view above the banner (WCAG 2.2, 2.4.11).
     While the banner is open, the page keeps the banner's height free at
     its foot, and a control that takes focus behind the banner scrolls up. */
  function reserveSpace(b) {
    var root = document.documentElement, body = document.body, before = body.style.paddingBottom;
    function fit() {
      root.style.scrollPaddingBottom = (b.offsetHeight + 16) + 'px';
      body.style.paddingBottom = b.offsetHeight + 'px';
    }
    function onFocus(e) {
      var t = e.target;
      if (!t || !t.getBoundingClientRect || b.contains(t)) return;
      var r = t.getBoundingClientRect(), top = b.getBoundingClientRect().top;
      if (r.bottom > top - 8) window.scrollBy({ top: r.bottom - top + 16, behavior: 'instant' });
    }
    fit();
    window.addEventListener('resize', fit);
    document.addEventListener('focusin', onFocus);
    return function release() {
      window.removeEventListener('resize', fit);
      document.removeEventListener('focusin', onFocus);
      root.style.scrollPaddingBottom = '';
      body.style.paddingBottom = before;
    };
  }

  function show() {
    css();
    var b = document.createElement('div');
    b.id = 'cg-banner';
    b.setAttribute('role', 'dialog');
    b.setAttribute('aria-label', 'Analytics consent');
    b.innerHTML =
      '<p>This site uses Google Analytics and Ahrefs to see which pages are read, and only if you accept. Google Analytics sets cookies. <a href="/legal#s4">What is collected</a></p>' +
      '<button class="cg-btn cg-btn--decline" id="cg-decline">Decline</button>' +
      '<button class="cg-btn cg-btn--accept" id="cg-accept">Accept analytics</button>';
    document.body.appendChild(b);
    var release = reserveSpace(b);
    document.getElementById('cg-accept').addEventListener('click', function () {
      set('accepted'); loadAll(); release(); b.remove();
    });
    document.getElementById('cg-decline').addEventListener('click', function () {
      set('declined'); clearGaCookies(); release(); b.remove();
    });
  }

  /* ── public: footer "Cookie settings" link ── */
  window.resetAnalyticsConsent = function () {
    try { localStorage.removeItem(STORE); } catch (e) {}
    clearGaCookies();
    location.reload();
  };

  /* ── init ── */
  var c = get();
  if (c === 'accepted') { loadAll(); }
  else if (!c) {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', show);
    else show();
  }
})();
