#!/usr/bin/env python3
"""Law watch: does a law a page relies on have a newer version than the one the page was checked against?

Each page that people use to act on the law shows, next to the date it was checked, one of:

  green   No change to the law since        every law it relies on is still the version in force
                                             when the page was checked
  amber   The law has changed since          a register shows a version that started or was
                                             published after the check. Someone has to read it.
  amber   Due for a fresh check              the check is older than reread_after_days
  amber   We could not confirm the law       a register has not been read for a week, or this watch
                                             has not run for a week (the page works that out itself)
  green   The law has changed since.         a newer version has been read and needs no change
          Checked: no effect on this page    to the page ("reviews" in currency.json)
  red     Out of date in part                set by hand in currency.json ("issues") after a
                                             reading finds the page wrong, until the fix is live

Green never means the page is accurate. It means only that no law it relies on has a newer
version. Regulators' pages, fees and phone numbers have no version numbers and are not watched:
the page's Sources section and its checked date cover them. Red is never set by this script:
a new version of an Act usually changes parts a page does not use, so only a reading can say a
page is wrong.

The laws a page relies on are the legislation links in its Sources section, for each state the
page covers (a block marked data-s), plus any listed for it in currency.json. Two registers turn
away automated readers (New South Wales and the ACT). This script does not try to get round that:
a state whose laws are all on those registers shows its checked date with no light.

Files
  currency.json      by hand: the pages, extra laws, the checked date of pages that do not show
                     one, and the issues that make a page red
  law-status.json    by this script: what each register showed the last time it was read

Usage
  python3 scripts/law-watch.py --read    read every register (needs the internet; the daily job
                                         .github/workflows/law-watch.yml runs it)
  python3 scripts/law-watch.py --write   write each page's light from the two files
  python3 scripts/law-watch.py           check that every page shows what the two files say
"""
import datetime as dt
import gzip
import hashlib
import html
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
CONF = ROOT / 'currency.json'
STATUS = ROOT / 'law-status.json'
TZ = ZoneInfo('Australia/Melbourne')
TODAY = dt.datetime.now(TZ).date()
UA = {'User-Agent': 'Mozilla/5.0 (compatible; LawWatch/1.0; +https://lightkey.org/legal/#law-watch)',
      'Accept': 'text/html,application/json'}
MONTHS = {m: i for i, m in enumerate(['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'], 1)}
REGISTERS = {'www.legislation.gov.au': 'cth', 'legislation.gov.au': 'cth', 'www.legislation.vic.gov.au': 'vic',
             'legislation.nsw.gov.au': 'nsw', 'www.legislation.nsw.gov.au': 'nsw', 'www.legislation.qld.gov.au': 'qld',
             'www.legislation.wa.gov.au': 'wa', 'www.legislation.sa.gov.au': 'sa', 'www.legislation.tas.gov.au': 'tas',
             'www.legislation.act.gov.au': 'act', 'legislation.nt.gov.au': 'nt'}
BY_HAND = {'nsw', 'act'}   # these registers turn away automated readers: no light, the checked date only
STALE_DAYS = 7             # a week without a reading turns a page amber (the pages apply the same rule to the watch itself)
START = '<!--law-->'
END = '<!--/law-->'


# ── Laws ────────────────────────────────────────────────────────────────────

def law_key(url):
    """One key per law, whatever form of its address a page links to."""
    u = urllib.parse.urlsplit(url)
    reg = REGISTERS.get(u.netloc)
    if not reg:
        return None, None
    p = u.path
    if reg == 'cth':
        m = re.match(r'/([CF]\d{4}[A-Z]\d{5})', p)
        return (f'cth:{m.group(1)}', reg) if m else (None, None)
    if reg == 'vic':
        m = re.match(r'/in-force/(acts|statutory-rules)/([^/]+)', p)
        return (f'vic:{m.group(2)}', reg) if m else (None, None)
    if reg in ('nsw', 'qld', 'tas'):
        m = re.search(r'/inforce/current/([a-z]+-\d{4}-\d+)', p)
        return (f'{reg}:{m.group(1)}', reg) if m else (None, None)
    if reg == 'wa':
        m = re.search(r'law_([as]\d+)\.html', p)
        return (f'wa:{m.group(1)}', reg) if m else (None, None)
    if reg == 'sa':
        if p.startswith('/lz'):
            q = urllib.parse.parse_qs(u.query).get('path', [''])[0]
            return f'sa:{q.lower().strip("/")}', reg
        m = re.search(r'/lz/c/([ar])/([^/]+)/current/', p)
        return (f'sa:pdf:{m.group(2)}', reg) if m else (None, None)
    if reg == 'act':
        m = re.match(r'/([a-z]+/\d{4}-\d+)', p)
        return (f'act:{m.group(1)}', reg) if m else (None, None)
    if reg == 'nt':
        m = re.search(r'/Legislation/([A-Z0-9-]+)', p)
        if m:
            return f'nt:{m.group(1)}', reg
        q = urllib.parse.parse_qs(u.query).get('id', [''])[0]
        return (f'nt:pdf:{q}', reg) if q else (None, None)
    return None, None


def page_laws(rel, entry):
    """{place: [(key, register, url)]} for one page. 'all' applies to every place."""
    s = (ROOT / rel).read_text()
    out = {}
    if entry.get('laws_from') == 'sources':
        i = s.find('>Sources</h2>')
        j = s.find('id="version-title"', i)
        src = s[i:j if j > 0 else len(s)]
        parts = re.split(r'<div class="(?:jx|trb|rv)-s" data-s="([a-z]+)">', src)
        if len(parts) > 1:
            for k in range(1, len(parts), 2):
                out.setdefault(parts[k], []).extend(re.findall(r'href="([^"]+)"', parts[k + 1]))
        else:
            out['all'] = re.findall(r'href="([^"]+)"', src)
    for place, urls in entry.get('laws', {}).items():
        out.setdefault(place, []).extend(urls)
    res = {}
    for place, urls in out.items():
        seen = {}
        for u in urls:
            key, reg = law_key(html.unescape(u))
            if key and key not in seen:
                seen[key] = (key, reg, html.unescape(u).split('#')[0])
        res[place] = list(seen.values())
    return res


def page_checked(rel, entry):
    if entry.get('checked'):
        return dt.date.fromisoformat(entry['checked'])
    s = (ROOT / rel).read_text()
    m = re.search(r'class="lk-checked__date">Checked ([^<]+)<', s)
    if not m:
        sys.exit(f'{rel}: no checked date (a .lk-checked__date line, or "checked" in currency.json)')
    t = html.unescape(m.group(1)).replace('\xa0', ' ')
    m = re.match(r'(\d{1,2})(?: to \d{1,2})? (\w+) (\d{4})', t)   # a range counts from its first day
    return dt.date(int(m.group(3)), MONTHS[m.group(2)[:3].lower()], int(m.group(1)))


# ── Reading the registers ───────────────────────────────────────────────────

def fetch(url):
    r = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=45)
    b = r.read()
    if r.headers.get('Content-Encoding') == 'gzip':
        b = gzip.decompress(b)
    return b


def words(b):
    t = b.decode('utf-8', 'replace')
    t = re.sub(r'(?s)<(script|style)\b.*?</\1>', ' ', t)
    return html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', t)))


def day(t):
    t = t.strip()
    m = re.match(r'(\d{4})-(\d{2})-(\d{2})', t)
    if m:
        return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    m = re.match(r'(\d{1,2}) (\w+) (\d{4})', t)
    return dt.date(int(m.group(3)), MONTHS[m.group(2)[:3].lower()], int(m.group(1)))


def read_one(key, reg, url):
    """(label, since) for the version in force now. since may be None when a register gives no date."""
    if reg == 'cth':
        tid = key.split(':')[1]
        j = json.loads(fetch(f"https://api.prod.legislation.gov.au/v1/versions/find(titleId='{tid}',asAtSpecification='Latest')"))
        since = max(day(j['start']), day(j['registeredAt'])) if j.get('registeredAt') else day(j['start'])
        label = f"Compilation {j['compilationNumber']}" if j.get('compilationNumber') else (j.get('registerId') or tid)
        return label, since
    if reg == 'vic':
        t = words(fetch(url))
        m = re.search(r'Version history Effective Version Status (.*?) Show all versions', t)
        rows = re.findall(r'(\d{1,2} [A-Z][a-z]+ \d{4}) (\d{3}) ([A-Za-z ]+?)(?= \d{1,2} [A-Z][a-z]+ \d{4}|$)', m.group(1))
        now = next(r for r in rows if r[2].strip().lower() == 'in force')
        return f'Version {now[1]}', day(now[0])
    if reg in ('qld', 'tas'):
        b = fetch(url)
        lid = key.split(':')[1]
        # Tasmania names the current version's start beside "Authorised Versions". Queensland
        # links to it. A link dated today is the register's view of today, not a new version.
        ds = re.findall(r'Authorised Versions (\d{4}-\d{2}-\d{2})', words(b))
        if not ds:
            ds = [x for x in re.findall(r'inforce/(\d{4}-\d{2}-\d{2})/' + re.escape(lid), b.decode('utf-8', 'replace'))
                  if day(x) < TODAY]
        d = max(day(x) for x in ds)
        return f'Version from {d.isoformat()}', d
    if reg == 'wa':
        t = words(fetch(url))
        m = re.search(r'Currency start Currency end Suffix Download Buy .*? (\d{1,2} \w{3} \d{4}) Current (\S+)', t)
        if m:
            return f'Version {m.group(2)}', day(m.group(1))
        m = re.search(r'Publish Date Suffix Download Buy .*? (\d{1,2} \w{3} \d{4}) (\S+)', t)
        return f'As made {m.group(2)}', day(m.group(1))
    if reg == 'sa' and not key.startswith('sa:pdf:'):
        t = words(fetch(url))
        m = re.search(r'Current \(Authorised\).*?Historical \((\d{1,2} \w+ \d{4}) - (\d{1,2} \w+ \d{4})', t)
        if m:
            d = day(m.group(2)) + dt.timedelta(days=1)
            return f'Current from {d.isoformat()}', d
        if 'Current (Authorised)' in t:
            return 'Current', None
        raise ValueError('no current version on the page')
    if reg == 'nt' and not key.startswith('nt:pdf:'):
        t = words(fetch(url))
        m = re.search(r'Reprint: (REP[A-Z0-9]+)', t)
        return f'Reprint {m.group(1)}', None
    # a file with no version on its page: watch its contents
    return 'File ' + hashlib.sha256(fetch(url)).hexdigest()[:12], None


def read_all(conf):
    old = json.loads(STATUS.read_text()) if STATUS.exists() else {'laws': {}}
    laws = {}
    for rel, entry in conf['pages'].items():
        for place, ls in page_laws(rel, entry).items():
            for key, reg, url in ls:
                laws.setdefault(key, (reg, url))
    out = {'about': 'Written by scripts/law-watch.py --read. What each register showed. Do not edit by hand.',
           'read_at': TODAY.isoformat(), 'laws': {}}
    problems = 0
    for key in sorted(laws):
        reg, url = laws[key]
        prev = old['laws'].get(key, {})
        rec = {'register': reg, 'url': url}
        if reg in BY_HAND:
            rec['by_hand'] = True
            out['laws'][key] = rec
            continue
        try:
            label, since = read_one(key, reg, url)
            rec.update(label=label, last_read=TODAY.isoformat())
            if since:
                rec['since'] = since.isoformat()
            elif prev.get('label') and prev['label'] != label:
                rec['since'] = TODAY.isoformat()          # a new version, first seen today
            else:
                rec['since'] = prev.get('since')
                rec['watched_from'] = prev.get('watched_from') or TODAY.isoformat()
            print(f'{key}: {label}' + (f', since {rec["since"]}' if rec.get('since') else ''))
        except Exception as e:                            # keep what was known, and say it was not read
            problems += 1
            rec.update({k: prev[k] for k in ('label', 'since', 'last_read', 'watched_from') if k in prev})
            rec['error'] = f'{type(e).__name__}: {e}'[:200]
            print(f'{key}: NOT READ ({rec["error"]})')
        out['laws'][key] = rec
    # Saved every day, even when nothing changed: the pages read read_at to say when the law was
    # last watched, and turn amber by themselves when it is more than two days old.
    STATUS.write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n')
    return problems


# ── The light on each page ──────────────────────────────────────────────────

TEXT = {
    'ok': 'No change to the law since',
    'changed': 'The law has changed since. We are checking this page',
    'reviewed': 'The law has changed since. Checked: no effect on this page',
    'due': 'Due for a fresh check',
    'unconfirmed': 'We could not confirm the law this week',
    'red': 'Out of date in part',
}


def place_status(checked, laws, status, conf, issues, reviewed=()):
    if issues:
        return 'red', issues[0]
    watched = [k for k, reg, u in laws if reg not in BY_HAND]
    if not watched:
        return None, None
    read_at = dt.date.fromisoformat(status.get('read_at', '2000-01-01'))
    worst = 'ok'
    for k in watched:
        rec = status['laws'].get(k)
        # One bad night is not a problem: a law counts as unconfirmed only when it has not been read
        # for a week (a register down for maintenance, or a change to its page that needs a new reader)
        if not rec or not rec.get('last_read') or (read_at - dt.date.fromisoformat(rec['last_read'])).days > STALE_DAYS:
            worst = 'unconfirmed' if worst == 'ok' else worst
            continue
        if rec.get('since') and dt.date.fromisoformat(rec['since']) > checked:
            if (k, rec['since']) in reviewed:      # read since, and found to need no change
                worst = 'reviewed' if worst == 'ok' else worst
            else:
                worst = 'changed'
    if worst == 'ok' and (read_at - checked).days > conf.get('reread_after_days', 183):
        worst = 'due'
    return worst, None


def render(rel, entry, conf, status):
    checked = page_checked(rel, entry)
    places = page_laws(rel, entry)
    explain = conf.get('explain', '/legal/#law-watch')
    allp = places.get('all', [])
    spans = []
    order = [p for p in ['all', 'cth', 'vic', 'nsw', 'qld', 'wa', 'sa', 'tas', 'act', 'nt'] if p in places] or ['all']
    for place in order:
        if place == 'all' and len(places) > 1:
            continue
        laws = places.get(place, []) + (allp if place != 'all' else [])
        issues = [i['says'] for i in conf.get('issues', []) if i['page'] == rel and i.get('place', 'all') in (place, 'all')]
        reviewed = {(r['law'], r['since']) for r in conf.get('reviews', []) if r['page'] == rel}
        st, note = place_status(checked, laws, status, conf, issues, reviewed)
        if not st:
            continue
        ds = '' if place == 'all' else f' data-s="{place}"'
        words_ = TEXT[st] + (f': {note}' if note else '')
        spans.append(f'<a class="law-watch__s law-watch--{st}"{ds} href="{explain}">'
                     f'<span class="law-watch__dot" aria-hidden="true"></span>{words_}</a>')
    return (f'{START}<span class="law-watch" data-law-read="{status.get("read_at", "")}">' + ''.join(spans) + f'</span>{END}') if spans else f'{START}{END}'


def main():
    conf = json.loads(CONF.read_text())
    if '--read' in sys.argv:
        n = read_all(conf)
        print(f'{n} law(s) could not be read.' if n else 'Every watched register was read.')
    status = json.loads(STATUS.read_text()) if STATUS.exists() else {'laws': {}}
    write = '--write' in sys.argv
    if '--read' in sys.argv and not write:
        return
    problems = []
    for rel, entry in conf['pages'].items():
        f = ROOT / rel
        s = f.read_text()
        i, j = s.find(START), s.find(END)
        if i < 0 or j < 0:
            problems.append(f'{rel}: no {START}{END} slot for the light')
            continue
        new = s[:i] + render(rel, entry, conf, status) + s[j + len(END):]
        if new != s:
            if write:
                f.write_text(new)
                print(f'{rel}: light updated')
            else:
                problems.append(f'{rel}: the light does not match law-status.json. Run python3 scripts/law-watch.py --write')
    for p in problems:
        print(p)
    if problems:
        sys.exit(1)
    if not write and '--read' not in sys.argv:
        print(f'Law watch: {len(conf["pages"])} pages show what law-status.json says (read {status.get("read_at", "never")}).')


if __name__ == '__main__':
    main()
