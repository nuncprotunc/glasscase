#!/usr/bin/env python3
"""Once a week, reads what Google's own records say about the three sites, and keeps the history.

It asks Search Console, signed in the way the sitemap job is (no stored keys), and only reads:
  - the record of each sitemap: when it was submitted, when Google last read it, errors
  - the record of every address in each live sitemap: is it on Google, when Google last visited,
    and which address Google treats as the main one
  - the record of the page-not-found page's own address, which should never be listed. It is only
    kept, so that an email from Google about a "noindex" page can be answered from here
It opens every address in each live sitemap as well, and reads the answer itself: the page's robots
tags, the main address it names, its scripts, its headers and the site's robots.txt. A header or a
line can be added on the way out that is in none of our files. It reads scripts. It does not run them.
It also checks that the daily law watch is still running on GlassCase and LightKey. A job that has
stopped cannot report itself, so this one looks at the other from outside.

What it does with what it finds:
  RED          the job fails and the issue opens: Google cannot be read, a sitemap is missing,
               refused or has errors, a home page is not on Google, a page in a sitemap does not open
               normally or could not be read to the end, a page in a sitemap tells search engines to
               leave it out ("noindex") or told Google so on its last visit, robots.txt keeps Google
               off part of a site, or the law watch has stopped
  INVESTIGATE  the issue opens: a page that was on Google no longer is, or Google has not read a
               sitemap for two weeks after it was sent. Google's record can run days behind, so
               this is a question, not a finding
  MONITOR      kept in search-status.json only: a page Google has not listed yet
Numbers of searches and clicks are not read or kept here: this repository is public.

search-status.json holds the latest reading and, for each page, every change of state with its date.
Submitted, visited, listed and shown in searches are four different things. This job sees the first three.

  TOKEN=<access token> python3 scripts/search-watch.py --read     read Google and save
  python3 scripts/search-watch.py                                 say what the saved reading shows
  python3 scripts/search-watch.py --issue                         open, update or close the issue (on GitHub)
Tested by scripts/test-search-watch.py.
"""
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from redirects import Head, addresses, code_that_shuts, is_page, kept_off, stay_out, tags_that_shut

ROOT = Path(__file__).resolve().parent.parent
STATUS = ROOT / 'search-status.json'
API = 'https://searchconsole.googleapis.com'
ISSUE = 'Search watch: needs a person'
# The pages people come for. A legal notice or a corrections page that leaves Google is recorded only
SITES = {
    'glasscase.org': {'law': True, 'minor': r'/(legal|corrections|glossary)$|\.pdf$'},
    'lightkey.org': {'law': True, 'minor': r'/(legal|corrections|glossary)/$|\.pdf$'},
    'jayspudvilas.com': {'law': False, 'minor': r'/(legal|glossary)/$|\.pdf$'},
}
KEPT_OUT = ('/404', '/404.html')
UNREAD_DAYS, LAW_DAYS, KEEP = 14, 2, 40
UA = 'SearchWatch/1.0 (+https://glasscase.org/legal)'


def now():
    return dt.datetime.now(dt.timezone.utc)


def call(url, token=None, data=None, tries=3, wait=5):
    """Returns (status, text). status is None when there was no answer."""
    headers = {'User-Agent': UA, **({'Authorization': f'Bearer {token}'} if token else {}), **({'Content-Type': 'application/json'} if data else {})}
    for n in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=json.dumps(data).encode() if data else None, headers=headers), timeout=60) as r:
                return r.status, r.read().decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            status, text = e.code, e.read().decode('utf-8', 'replace')[:300]
            if status not in (429, 500, 502, 503, 504):
                return status, text
        except Exception as e:
            status, text = None, f'{type(e).__name__}: {e}'
        if n < tries - 1:
            time.sleep(wait)
    return status, text


class NoFollow(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):
        return None                 # an address in a sitemap should open, not pass you on


def in_scripts(url, text, seen):
    """What the site's own script files say that could shut a page, reading each file once."""
    out = []
    for src in Head(text).files:
        f = urllib.parse.urljoin(url, src)
        if urllib.parse.urlsplit(f).netloc != urllib.parse.urlsplit(url).netloc:
            continue
        if f not in seen:
            status, code = call(f)
            if status != 200:
                raise ValueError(f'its script {src} could not be read: {said(status, code)}')
            seen[f] = code_that_shuts(code)
        out += [f'the script {src}, which mentions "{w}"' for w in seen[f]]
    return out


def open_page(url, tries=3, wait=5, address=None, seen=None):
    """What anyone gets at an address now: its status, and anything in it that tells search engines to
    stay away. Raises if there is no answer, or none that reads like a page, so silence is never taken
    as good news. The whole page is read. Only a PDF is not looked into: it can only be shut by a header."""
    for n in range(tries):
        try:
            try:
                r = urllib.request.build_opener(NoFollow).open(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=60)
            except urllib.error.HTTPError as e:
                r = e
            with r:
                status = r.status if hasattr(r, 'status') else r.code
                if status not in (429, 500, 502, 503, 504) or n == tries - 1:
                    shut = [f'the header X-Robots-Tag: {v}' for v in r.headers.get_all('X-Robots-Tag') or [] if stay_out(v)]
                    kind = r.headers.get('Content-Type') or 'no type given'
                    if status == 200 and not kind.lower().startswith('application/pdf'):
                        text = r.read().decode(r.headers.get_content_charset() or 'utf-8', 'replace')
                        if not is_page(text):
                            raise ValueError(f'it does not read like a page ({kind}, {len(text)} characters)')
                        shut += [t if t.startswith('a script') else f'the tag {t}' for t in tags_that_shut(text, address or url)]
                        shut += in_scripts(url, text, {} if seen is None else seen)
                    return {'live': status, 'shut': shut}
        except Exception as e:
            if n == tries - 1:
                raise ValueError((str(e) if type(e) is ValueError else f'no answer ({type(e).__name__}: {e})')[:160])
        time.sleep(wait)


def when(s):
    try:
        t = dt.datetime.fromisoformat(s.replace('Z', '+00:00'))
        return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)
    except Exception:
        return None


def said(status, text):
    return ('no answer' if status is None else f'HTTP {status}') + (f' ({text.strip()[:120]})' if status is None else '')


def inspect(u, prop, token, api):
    """Google's own record of one address. Raises if there is no answer."""
    status, text = call(f'{api}/v1/urlInspection/index:inspect', token, {'inspectionUrl': u, 'siteUrl': prop, 'languageCode': 'en-AU'})
    if status != 200:
        raise ValueError(said(status, text))
    return json.loads(text)['inspectionResult']['indexStatusResult']


def read_site(site, token, old, api, live):
    """What Google and the live site say now. Anything that could not be read is an error, never an empty answer."""
    out, prop = {'errors': [], 'sitemap': {}, 'pages': {}}, f'sc-domain:{site}'
    address = f'https://{site}/sitemap.xml'
    status, text = call(live(address))
    try:
        urls, why = addresses(text) if status == 200 else [], said(status, text)
        if urls and not urls[0].startswith(f'https://{site}/'):
            urls, why = [], f'it lists {urls[0]}, which is not on this site'
    except ValueError as e:
        urls, why = [], e
    if not urls:
        out['errors'].append(f'The live sitemap could not be read: {why}.')
    status, text = call(live(f'https://{site}/robots.txt'))
    if status == 200:
        out['errors'] += [f'The live robots.txt keeps search engines off part of the site: {x}.' for x in kept_off(text)]
    elif status != 404:         # none at all lets everyone in. Google takes an error as "keep out"
        out['errors'].append(f'The live robots.txt could not be read: {said(status, text)}.')
    status, text = call(f"{api}/webmasters/v3/sites/{urllib.parse.quote(prop, safe='')}/sitemaps/{urllib.parse.quote(address, safe='')}", token)
    try:
        if status != 200:
            raise ValueError(said(status, text))
        r = json.loads(text)
        out['sitemap'] = {'submitted': r['lastSubmitted'], 'read': r.get('lastDownloaded'), 'pending': bool(r.get('isPending')),
                          'errors': int(r.get('errors') or 0), 'warnings': int(r.get('warnings') or 0),
                          'addresses': sum(int(c.get('submitted') or 0) for c in r.get('contents') or [])}
    except Exception as e:
        out['errors'].append(f"Google's record of the sitemap could not be read: {e}.")
    today, failed, shy, scripts = now().date().isoformat(), [], [], {}
    for u in urls:
        was = {k: v for k, v in old.get('pages', {}).get(u, {}).items() if k not in ('live', 'shut', 'not_opened')}
        try:
            seen = open_page(live(u), address=u, seen=scripts)
        except Exception as e:
            shy.append(f'{u}: {e}')
            seen = {'not_opened': today}
        try:
            r = inspect(u, prop, token, api)
            rec = {'on_google': r['verdict'] == 'PASS', 'state': r['coverageState'], 'indexing': r.get('indexingState'), 'last_visit': r.get('lastCrawlTime'),
                   'fetch': r.get('pageFetchState'), 'main_address': r.get('googleCanonical'), 'read_at': today, **seen}
        except Exception as e:
            failed.append(f'{u}: {e}')
            out['pages'][u] = {**was, 'not_read': today, **seen}       # what was known stays, with its own date
            continue
        hist = list(was.get('history') or [])
        if not hist or hist[-1]['state'] != rec['state']:
            hist.append({'date': today, 'state': rec['state'], 'on_google': rec['on_google']})
        rec['history'] = hist[-KEEP:]
        out['pages'][u] = rec
    if failed:
        out['errors'].append(f'{len(failed)} of {len(urls)} addresses could not be read from Google. First: {failed[0]}')
    if shy:
        out['errors'].append(f'{len(shy)} of {len(urls)} addresses could not be opened on the live site, so nobody can say what they tell search engines. First: {shy[0]}')
    out['kept_out'] = {}
    for u in (f'https://{site}{p}' for p in KEPT_OUT):
        try:
            r = inspect(u, prop, token, api)
            out['kept_out'][u] = {'state': r['coverageState'], 'indexing': r.get('indexingState'), 'last_visit': r.get('lastCrawlTime'), 'found_on': r.get('referringUrls') or [], 'read_at': today}
        except Exception as e:
            out['kept_out'][u] = {**old.get('kept_out', {}).get(u, {}), 'not_read': f'{today}: {e}'}
    if SITES[site]['law']:
        status, text = call(live(f'https://{site}/law-status.json'))
        try:
            out['law_read'] = json.loads(text)['read_at'] if status == 200 else None
        except Exception:
            out['law_read'] = None
    return out


def review(st):
    """Sorts a saved reading into red, investigate and monitor."""
    red, look, wait = [], [], []
    at = when(st.get('read_at') or '')
    if not at or not st.get('sites'):
        return {'red': ['Nothing has been read yet.'], 'look': [], 'wait': [], 'read_at': None}
    for site in SITES:
        s = st['sites'].get(site)
        if not s:
            red.append(f'{site}: not read.')
            continue
        red += [f'{site}: {e}' for e in s['errors']]
        m = s['sitemap']
        if m.get('errors'):
            red.append(f"{site}: Google reports {m['errors']} error(s) in the sitemap.")
        sent, seen = when(m.get('submitted') or ''), when(m.get('read') or '')
        if sent and (not seen or seen < sent) and (at - sent).days >= UNREAD_DAYS:
            look.append(f"{site}: Google has not read the sitemap since it was sent on {sent.date()}.")
        if SITES[site]['law']:
            d = when((s.get('law_read') or '') + 'T12:00:00Z') if s.get('law_read') else None
            if not d or (at - d).days > LAW_DAYS:
                red.append(f"{site}: the daily law watch " + (f'last ran on {d.date()}.' if d else 'left no reading that could be opened.'))
        for u, p in s['pages'].items():
            # What the page says today comes first. It does not depend on Google, or on how Google words things
            if p.get('live') not in (None, 200):
                red.append(f"An address in the sitemap does not open normally. {u}: HTTP {p['live']}")
            red += [f'This page tells search engines to leave it out. {u}: {x}' for x in p.get('shut') or []]
            if 'on_google' not in p or p.get('not_read'):
                continue
            home, had = u == f'https://{site}/', any(h['on_google'] for h in p['history'][:-1])
            line = f"{u}: {p['state']}" + (f", last visited {p['last_visit'][:10]}" if p.get('last_visit') else ', not visited yet')
            # Google's own field for it. The wording of 'state' can change, so it is only the second sign
            if str(p.get('indexing') or '').startswith('BLOCKED') or 'noindex' in p['state'].lower():
                red.append(f"This page told Google to leave it out ({p.get('indexing') or 'in its wording'}). {line}")
                continue
            if p['on_google']:
                continue
            if 'indexing' in p and p.get('last_visit') and p['indexing'] != 'INDEXING_ALLOWED':
                line += '. Google did not say whether it may be listed'
            if home:
                red.append(f'The home page is not on Google. {line}')
            elif had and not re.search(SITES[site]['minor'], u):
                look.append(f'Was on Google, and is not now. {line}')
            else:
                wait.append(line)
    return {'red': red, 'look': look, 'wait': wait, 'read_at': st['read_at'][:10]}


def body(g):
    if not (g['red'] or g['look']):
        return None
    out = [f"As at {g['read_at']}.", '']
    if g['red']:
        out += ['**Needs fixing now**', *[f'- {x}' for x in g['red']], '']
    if g['look']:
        out += ["**Look into it.** Google's record can run days behind, so check it in Search Console before acting on it.", *[f'- {x}' for x in g['look']], '']
    return '\n'.join(out) + '\nThis issue updates itself every week, and closes when nothing needs a person.'


def github(method, path, data=None):
    req = urllib.request.Request(os.environ.get('GITHUB_API_URL', 'https://api.github.com') + '/repos/' + os.environ['GITHUB_REPOSITORY'] + path, method=method,
                                 data=json.dumps(data).encode() if data is not None else None,
                                 headers={'Authorization': 'Bearer ' + os.environ['GITHUB_TOKEN'], 'Accept': 'application/vnd.github+json'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read() or b'null')


def update_issue(g):
    text = body(g)
    found = [i for i in github('GET', '/issues?state=open&per_page=100') if i['title'] == ISSUE and 'pull_request' not in i]
    if text is None:
        for i in found:
            github('POST', f"/issues/{i['number']}/comments", {'body': f"Nothing needs a person ({g['read_at']})."})
            github('PATCH', f"/issues/{i['number']}", {'state': 'closed'})
        print('Nothing needs a person.' + (' Closed the open issue.' if found else ''))
    elif not found:
        github('POST', '/issues', {'title': ISSUE, 'body': text})
        print('Opened the issue.')
    else:
        i = found[0]
        strip = lambda s: re.sub(r'As at \S+|last visited \S+', '', (s or '').replace('\r', '')).strip()
        github('PATCH', f"/issues/{i['number']}", {'body': text})
        if strip(i.get('body')) != strip(text):
            github('POST', f"/issues/{i['number']}/comments", {'body': 'What needs a person has changed. The list above is up to date.'})
        print('Updated the issue.')


def main(argv, api=API, live=lambda u: u):
    st = json.loads(STATUS.read_text()) if STATUS.exists() else {}
    if '--read' in argv:
        token = os.environ.get('TOKEN', '')
        if not token:
            print('::error::No access token (TOKEN is empty). The sign-in step did not produce one. Nothing was read or saved.')
            return 1
        new = {'about': "Written by scripts/search-watch.py. What Google's own records showed. Do not edit by hand.",
               'read_at': now().isoformat(timespec='seconds'), 'sites': {}}
        for site in SITES:
            new['sites'][site] = read_site(site, token, st.get('sites', {}).get(site, {}), api, live)
        STATUS.write_text(json.dumps(new, indent=1, ensure_ascii=False) + '\n')
        st = new
    g = review(st)
    if '--issue' in argv:
        update_issue(g)
        return 0
    for site, s in st.get('sites', {}).items():
        on = sum(1 for p in s['pages'].values() if p.get('on_google'))
        m = s['sitemap']
        print(f"{site}: {on} of {len(s['pages'])} addresses in the sitemap are on Google. Sitemap sent {(m.get('submitted') or 'never')[:16]}, "
              f"read by Google {(m.get('read') or 'never')[:16]}{', still being processed' if m.get('pending') else ''}, {m.get('addresses', 0)} addresses, {m.get('errors', 0)} error(s), {m.get('warnings', 0)} warning(s).")
    for name, key in (('RED', 'red'), ('INVESTIGATE', 'look'), ('MONITOR', 'wait')):
        for x in g[key]:
            print(f'{name}: {x}')
    if g['red']:
        print(f"::error::{len(g['red'])} thing(s) need fixing now.")
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
