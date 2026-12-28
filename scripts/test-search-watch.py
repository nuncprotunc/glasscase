#!/usr/bin/env python3
"""Tests scripts/search-watch.py against a stand-in for Google, the live sites and GitHub.

  python3 scripts/test-search-watch.py
"""
import contextlib
import datetime as dt
import http.server
import importlib.util
import io
import json
import os
import sys
import tempfile
import threading
import urllib.parse
from pathlib import Path

spec = importlib.util.spec_from_file_location('sw', Path(__file__).with_name('search-watch.py'))
sw = importlib.util.module_from_spec(spec); spec.loader.exec_module(sw)
sw.STATUS = Path(tempfile.mkdtemp()) / 'search-status.json'
real_call = sw.call
sw.call = lambda url, token=None, data=None: real_call(url, token, data, tries=2, wait=0)
real_open = sw.open_page
sw.open_page = lambda url, address=None, seen=None: real_open(url, tries=2, wait=0, address=address, seen=seen)
now = dt.datetime.now(dt.timezone.utc); iso = lambda **a: (now - dt.timedelta(**a)).isoformat().replace('+00:00', 'Z')
W, ISSUES, LOG, bad = {}, [], [], []
ON, SEEN, NEW = ('PASS', 'Submitted and indexed'), ('NEUTRAL', 'Crawled - currently not indexed'), ('NEUTRAL', 'URL is unknown to Google')


MAP = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">%s</urlset>'


class Stand(http.server.BaseHTTPRequestHandler):
    def reply(self, status, text):
        self.send_response(status); self.end_headers(); self.wfile.write((text if isinstance(text, str) else json.dumps(text)).encode())

    def do_GET(self):
        if self.path.startswith('/live/'):
            u = urllib.parse.unquote(self.path[6:]); site = u.split('/')[2]
            if u.endswith('sitemap.xml'):
                return self.reply(W.get('live_status', 200), W.get('live_map', {}).get(site) or MAP % ''.join(f'<url><loc>{p}</loc></url>' for p in W['pages'] if site in p))
            if u.endswith('robots.txt'):
                return self.reply(*W.get('robots', (200, 'User-agent: *\nAllow: /\n')))
            if not u.endswith('.json'):         # a page of the live site: status, extra headers, code
                status, extra, code = W.get('live', {}).get(u, (200, {}, '<html><head><title>A page</title></head></html>'))
                if status is None:
                    return self.connection.close()
                self.send_response(status)
                for k, v in {'Content-Type': 'text/html; charset=utf-8', **extra}.items():
                    if v: self.send_header(k, v)
                self.end_headers()
                return self.wfile.write(code if isinstance(code, bytes) else code.encode())
            return self.reply(200, {'read_at': (now - dt.timedelta(days=W.get('law_age', 0))).date().isoformat()})
        if self.path.startswith('/js/'):        # a script file of the live site
            return self.reply(*W.get('js', {}).get(self.path, (200, 'let a = 1')))
        if '/sitemaps/' in self.path:
            return self.reply(W.get('map_status', 200), W.get('map', {'lastSubmitted': iso(days=1), 'lastDownloaded': iso(hours=20), 'errors': '0', 'contents': [{'submitted': '3'}]}))
        if '/issues' in self.path:
            return self.reply(200, [i for i in ISSUES if i['state'] == 'open'])

    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        if self.path.endswith(':inspect'):
            if W.get('inspect_status', 200) != 200 and (not W.get('only') or W['only'] in d['inspectionUrl']):
                return self.reply(W['inspect_status'], {'error': 'no'})
            v, s, *more = {**W['pages'], **W.get('others', {})}.get(d['inspectionUrl'], NEW)
            field = more[0] if more else 'BLOCKED_BY_META_TAG' if 'noindex' in s else 'INDEXING_ALLOWED'
            return self.reply(200, {'inspectionResult': {'indexStatusResult': {'verdict': v, 'coverageState': s, 'indexingState': field, 'pageFetchState': 'SUCCESSFUL', 'lastCrawlTime': iso(days=3)}}})
        LOG.append(('POST', self.path))
        if self.path.endswith('/issues'):
            ISSUES.append({'number': len(ISSUES) + 1, 'state': 'open', 'title': d['title'], 'body': d['body']})
        self.reply(201, {})

    def do_PATCH(self):
        d = json.loads(self.rfile.read(int(self.headers['Content-Length']))); LOG.append(('PATCH', self.path))
        ISSUES[int(self.path.split('/')[-1]) - 1].update(d); self.reply(200, {})

    def log_message(self, *a): pass


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Stand); threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f'http://127.0.0.1:{srv.server_address[1]}'
os.environ.update(TOKEN='secret-token', GITHUB_API_URL=base + '/gh', GITHUB_REPOSITORY='a/b', GITHUB_TOKEN='x')
GUIDE = 'https://lightkey.org/pathways/a/'


def world(**kw):
    W.clear(); W['pages'] = {f'https://{s}/': ON for s in sw.SITES} | {GUIDE: ON, 'https://lightkey.org/legal/': ON}
    W['pages'].update(kw.pop('pages', {})); W.update(kw)


def run(*args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = sw.main(list(args), api=base, live=lambda u: f'{base}/live/{urllib.parse.quote(u, safe="")}')
    assert 'secret-token' not in out.getvalue() + (sw.STATUS.read_text() if sw.STATUS.exists() else '')
    return code, out.getvalue()


def check(name, ok, out=''):
    print(('ok    ' if ok else 'FAILED') + ' ' + name)
    if not ok: bad.append(name); print(out)


saved = lambda u: json.loads(sw.STATUS.read_text())['sites'][u.split('/')[2]]['pages'][u]

world(pages={GUIDE: NEW}); c, o = run('--read')
check('a new page Google has not found: recorded, no alarm', c == 0 and 'MONITOR: ' + GUIDE in o and 'RED' not in o and 'INVESTIGATE' not in o, o)
world(); c, o = run('--read')
check('it gets listed: the change is dated in the history', c == 0 and [h['on_google'] for h in saved(GUIDE)['history']] == [False, True], o)
c, o = run('--read')
check('nothing changed: no new line in the history', len(saved(GUIDE)['history']) == 2, o)
world(pages={GUIDE: SEEN}); c, o = run('--read')
check('an important page leaves Google: look into it, not red', c == 0 and 'INVESTIGATE: Was on Google' in o, o)
with contextlib.redirect_stdout(io.StringIO()): run('--issue')
check('  and the issue opens', len(ISSUES) == 1 and ISSUES[0]['state'] == 'open' and GUIDE in ISSUES[0]['body'])
LOG.clear(); run('--read'); run('--issue')
check('  the same finding a week later: no second issue and no new comment', len(ISSUES) == 1 and not any(m == 'POST' for m, _ in LOG), str(LOG))
world(); run('--read'); run('--issue')
check('  it comes back: the issue closes', ISSUES[0]['state'] == 'closed')
world(pages={'https://lightkey.org/legal/': SEEN}); c, o = run('--read')
check('a legal page leaves Google: recorded only', c == 0 and 'INVESTIGATE' not in o and 'MONITOR: https://lightkey.org/legal/' in o, o)
world(pages={'https://glasscase.org/': SEEN}); c, o = run('--read')
check('a home page is not on Google: red', c == 1 and 'RED: The home page is not on Google' in o and '::error::' in o, o)
OUT = ('NEUTRAL', 'Excluded by \u2018noindex\u2019 tag')
world(pages={GUIDE: OUT}); c, o = run('--read')
check('a guide told Google to leave it out: red', c == 1 and 'RED: This page told Google to leave it out (BLOCKED_BY_META_TAG). ' + GUIDE in o, o)
world(pages={GUIDE: ('NEUTRAL', 'Left out at the owner\u2019s request', 'BLOCKED_BY_HTTP_HEADER')}); c, o = run('--read')
check('  Google words it another way: still red, from its own field', c == 1 and '(BLOCKED_BY_HTTP_HEADER). ' + GUIDE in o, o)
world(pages={GUIDE: ('PASS', 'Submitted and indexed', 'BLOCKED_BY_META_TAG')}); c, o = run('--read')
check('  it is still listed, but on its way out: red', c == 1 and '(BLOCKED_BY_META_TAG). ' + GUIDE in o, o)
world(pages={GUIDE: ('NEUTRAL', 'Crawled - currently not indexed', 'INDEXING_STATE_UNSPECIFIED')}); c, o = run('--read')
check('  Google does not say either way: the record says so', c == 0 and 'did not say whether it may be listed' in o, o)
HEAD = '<html><head><title>A page</title>%s</head></html>'
world(live={GUIDE: (200, {}, HEAD % '<meta name = robots content = noindex>')}); c, o = run('--read')
check('the live page has the tag, before Google has seen it: red', c == 1 and 'RED: This page tells search engines to leave it out. ' + GUIDE + ': the tag robots: noindex' in o, o)
world(live={GUIDE: (200, {'X-Robots-Tag': 'googlebot: noindex'}, HEAD % '')}); c, o = run('--read')
check('the live page has the header, which is in none of our files: red', c == 1 and ': the header X-Robots-Tag: googlebot: noindex' in o, o)
world(live={GUIDE: (200, {'X-Robots-Tag': 'max-snippet:50'}, HEAD % '<meta name="robots" content="index, follow">')}); c, o = run('--read')
check('a header and a tag that shut nothing out: no alarm', c == 0 and 'RED' not in o, o)
SHUT = '<meta name="robots" content="noindex">'
for name, answer in [('after three million characters', (200, {}, HEAD % ('<!-- ' + 'x' * 3_100_000 + ' -->' + SHUT))),
                     ('sent as TEXT/HTML', (200, {'Content-Type': 'TEXT/HTML'}, HEAD % SHUT)),
                     ('sent as another kind of page', (200, {'Content-Type': 'application/XHTML+xml'}, HEAD % SHUT)),
                     ('sent with no type at all', (200, {'Content-Type': ''}, HEAD % SHUT)),
                     ('sent in another alphabet code', (200, {'Content-Type': 'text/html; charset=UTF-16'}, (HEAD % SHUT).encode('utf-16')))]:
    world(live={GUIDE: answer}); c, o = run('--read')
    check(f'the live page has the tag {name}: red', c == 1 and GUIDE + ': the tag robots: noindex' in o, o)
world(live={GUIDE: (200, {}, HEAD % '<link rel=canonical href="https://lightkey.org/">')}); c, o = run('--read')
check('the live page names another as the main address: red', c == 1 and GUIDE + ': the tag main address: https://lightkey.org/' in o, o)
ADDS = "const m = document.createElement('meta'); m.name = 'robots'; m.content = 'noindex'; document.head.append(m)"
world(live={GUIDE: (200, {}, HEAD % f'<script>{ADDS}</script>')}); c, o = run('--read')
check('a script in the live page adds the tag: red', c == 1 and GUIDE + ': a script in the page mentions "noindex"' in o, o)
USES = {GUIDE: (200, {}, HEAD % '<script src="/js/a.js?v=2"></script>')}
world(live=USES, js={'/js/a.js?v=2': (200, ADDS)}); c, o = run('--read')
check('a script file on the live site adds the tag: red', c == 1 and GUIDE + ': the script /js/a.js?v=2, which mentions "noindex"' in o, o)
world(live=USES, js={'/js/a.js?v=2': (404, 'none')}); c, o = run('--read')
check('a script file cannot be read: red, not taken as good news', c == 1 and 'its script /js/a.js?v=2 could not be read' in o, o)
world(live=USES); c, o = run('--read')
check('a script file that has nothing to do with it: no alarm', c == 0 and 'RED' not in o, o)
for name, answer in [('squeezed in a way this job cannot open', (200, {'Content-Encoding': 'gzip'}, b'\x1f\x8b\x08\x00\x00\x00')), ('empty', (200, {}, ''))]:
    world(live={GUIDE: answer}); c, o = run('--read')
    check(f'the live page comes back {name}: red, not taken as good news', c == 1 and 'does not read like a page' in o, o)
world(live={GUIDE: (200, {'Content-Type': 'application/pdf'}, '%PDF noindex')}); c, o = run('--read')
check('a PDF is not read as a page: no alarm', c == 0 and 'RED' not in o, o)
for name, text, words in [('writes one address with a prefix', MAP.replace('xmlns', 'xmlns:s="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns') % f'<url><loc>https://lightkey.org/</loc></url><s:url><s:loc>{GUIDE}</s:loc></s:url>', GUIDE + ': the tag robots: noindex'),
                          ('writes one address inside CDATA', MAP % f'<url><loc>https://lightkey.org/</loc></url><url><loc><![CDATA[{GUIDE}]]></loc></url>', GUIDE + ': the tag robots: noindex'),
                          ('is cut off half way', (MAP % f'<url><loc>https://lightkey.org/</loc></url><url><loc>{GUIDE}</loc></url>')[:-20], 'live sitemap could not be read: it is not sound XML'),
                          ('is really a page', HEAD % '', 'live sitemap could not be read: it is not a sitemap of pages'),
                          ('is for another site', MAP % '<url><loc>https://glasscase.org/</loc></url>', 'which is not on this site')]:
    world(live={GUIDE: (200, {}, HEAD % SHUT)}, live_map={'lightkey.org': text}); c, o = run('--read')
    check(f'the live sitemap {name}: red', c == 1 and words in o, o)
world(robots=(200, 'User-agent: *\nDisallow: /\n')); c, o = run('--read')
check('the live robots.txt keeps everyone off: red', c == 1 and 'robots.txt keeps search engines off part of the site: Disallow: / for *' in o, o)
world(robots=(503, 'no')); c, o = run('--read')
check('the live robots.txt cannot be read: red', c == 1 and 'robots.txt could not be read: HTTP 503' in o, o)
world(robots=(404, 'none')); c, o = run('--read')
check('a site with no robots.txt lets everyone in: no alarm', c == 0 and 'RED' not in o, o)
world(live={GUIDE: (404, {}, HEAD % '')}); c, o = run('--read')
check('an address in the sitemap is missing on the live site: red', c == 1 and 'does not open normally. ' + GUIDE + ': HTTP 404' in o, o)
world(live={GUIDE: (301, {'Location': 'https://lightkey.org/'}, '')}); c, o = run('--read')
check('an address in the sitemap passes you on: red', c == 1 and 'HTTP 301' in o, o)
world(live={GUIDE: (None, {}, '')}); c, o = run('--read')
check('the live page gives no answer: red, not taken as good news', c == 1 and '1 of 3 addresses could not be opened on the live site' in o and saved(GUIDE)['not_opened'], o)
world(live={GUIDE: (200, {}, HEAD % '<meta name="robots" content="none">')}, inspect_status=500, only='pathways'); c, o = run('--read')
check('the live page has the tag and Google cannot be read: both are red', c == 1 and 'the tag robots: none' in o and 'could not be read from Google' in o, o)
world(others={'https://lightkey.org/404': OUT}); c, o = run('--read')
check('the page-not-found page does: kept, no alarm', c == 0 and '/404' not in o and 'noindex' in json.loads(sw.STATUS.read_text())['sites']['lightkey.org']['kept_out']['https://lightkey.org/404']['state'], o)
for s in (401, 403, 429, 500):
    world(map_status=s); c, o = run('--read')
    check(f'Google answers {s} about the sitemap: red', c == 1 and f'HTTP {s}' in o, o)
world(inspect_status=403); c, o = run('--read')
check('Google refuses every page: red, and what was known stays', c == 1 and 'could not be read from Google' in o and saved(GUIDE)['on_google'] is True and saved(GUIDE)['not_read'], o)
world(inspect_status=500, only='pathways'); c, o = run('--read')
check('Google fails on one page: red, the others are saved', c == 1 and '1 of 3' in o and 'not_read' not in saved('https://lightkey.org/'), o)
world(map={'lastSubmitted': iso(days=1), 'errors': '3'}); c, o = run('--read')
check('errors in the sitemap: red', c == 1 and '3 error(s) in the sitemap' in o, o)
world(map={'lastSubmitted': iso(days=1), 'lastDownloaded': iso(days=12)}); c, o = run('--read')
check('sent yesterday and not read yet: no alarm', c == 0 and 'INVESTIGATE' not in o, o)
world(map={'lastSubmitted': iso(days=20), 'lastDownloaded': iso(days=30)}); c, o = run('--read')
check('not read for 20 days after it was sent: look into it', c == 0 and 'has not read the sitemap' in o, o)
world(live_status=503); c, o = run('--read')
check('the live sitemap cannot be opened: red', c == 1 and 'live sitemap could not be read' in o, o)
world(law_age=4); c, o = run('--read')
check('the law watch stopped four days ago: red', c == 1 and 'law watch last ran on' in o, o)
os.environ['TOKEN'] = ''; before = sw.STATUS.read_text(); world(); c, o = run('--read')
check('not signed in: red, nothing saved', c == 1 and 'No access token' in o and sw.STATUS.read_text() == before, o)
srv.shutdown()
if bad: sys.exit(f'\n{len(bad)} test(s) failed: ' + '; '.join(bad))
print('\nSearch watch tests passed. An answer that could not be read is never taken as good news.')
