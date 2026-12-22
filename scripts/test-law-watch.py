#!/usr/bin/env python3
"""Tests scripts/law-watch.py when things go wrong, with stand-ins for the registers and for GitHub.

  python3 scripts/test-law-watch.py

It checks that a failed reading never moves a law's last good reading, never loses the readings that
worked, is reported the same day, and that a stopped watch cannot stay quiet. The page's own light is
tested in a browser by scripts/test-law-light.js. Run by the Checks workflow on every pull request.
"""
import contextlib, datetime as dt, importlib.util, io, json, sys, tempfile
from pathlib import Path

spec = importlib.util.spec_from_file_location('lw', Path(__file__).with_name('law-watch.py'))
lw = importlib.util.module_from_spec(spec); spec.loader.exec_module(lw)
REAL_READ, REAL_FETCH = lw.read_one, lw.fetch
DAY = dt.timedelta(days=1)
START = dt.date(2027, 3, 1)
tmp = Path(tempfile.mkdtemp())
lw.STATUS, lw.ROOT = tmp / 'law-status.json', tmp
SRC = ''.join(f'<a href="{u}">x</a>' for u in (
    'https://www.legislation.gov.au/C2004A02562/latest', 'https://www.legislation.vic.gov.au/in-force/acts/freedom-information-act-1982/115',
    'https://www.legislation.qld.gov.au/view/html/inforce/current/act-2009-013', 'https://legislation.nsw.gov.au/view/html/inforce/current/act-2009-052'))
(tmp / 'page.html').write_text('<p class="lk-checked__date">Checked 1 March 2027<</p><h2>Sources</h2>' + SRC + '<p id="version-title">')
CONF = {'pages': {'page.html': {'laws_from': 'sources'}}}
CTH, VIC, QLD, NSW = 'cth:C2004A02562', 'vic:freedom-information-act-1982', 'qld:act-2009-013', 'nsw:act-2009-052'
bad = []


def ok(name, cond, extra=''):
    print(('ok    ' if cond else 'FAILED') + ' ' + name)
    if not cond: bad.append(name); print('       ', extra)


def day(n, answers):
    """Run the reading n days after the start, with these answers. An Exception is a failure."""
    lw.TODAY = START + n * DAY
    def fake(key, reg, url):
        a = answers.get(key, ('Version 1', START - 30 * DAY))
        if isinstance(a, Exception): raise a
        return a
    lw.read_one = fake
    out = io.StringIO()
    with contextlib.redirect_stdout(out): lw.read_all(CONF)
    return json.loads(lw.STATUS.read_text())


def stale():
    """Exit of --stale: None when it passes, the message when it fails."""
    sys.argv = ['law-watch.py', '--stale']; lw.CONF = tmp / 'currency.json'; lw.CONF.write_text(json.dumps(CONF))
    try:
        with contextlib.redirect_stdout(io.StringIO()): lw.main()
    except SystemExit as e: return str(e)


def light(status):
    return lw.place_status(lw.page_checked('page.html', {}), lw.page_laws('page.html', CONF['pages']['page.html'])['all'], status, CONF, [])[0]


down = TimeoutError('timed out')
s = day(0, {}); g = lw.review(CONF, s)
ok('all well: three read, one by hand, nothing for a person', (len(g['read']), g['by_hand'], lw.issue_body(g), stale(), light(s)) == (3, [NSW], None, None, 'ok'), g)

s = day(1, {VIC: down}); g = lw.review(CONF, s)
ok('partial outage: the failed law keeps its last good date', s['laws'][VIC]['last_read'] == str(START), s['laws'][VIC])
ok('partial outage: the others are saved with today\'s date', s['laws'][CTH]['last_read'] == s['laws'][QLD]['last_read'] == str(START + DAY))
ok('partial outage: reported the same day, and says the rest was saved', 'Not read today' in lw.issue_body(g) and VIC in lw.issue_body(g) and 'timed out' in lw.issue_body(g))
ok('partial outage: the light stays green and the job stays green, for now', (light(s), stale()) == ('ok', None))

s = day(2, {k: down for k in (CTH, VIC, QLD)}); g = lw.review(CONF, s)
ok('complete outage: no last good date moves', [s['laws'][k]['last_read'] for k in (CTH, VIC, QLD)] == [str(START + DAY), str(START), str(START + DAY)])
ok('complete outage: the job fails at once', 'No register could be read' in (stale() or ''), stale())

for n in range(3, 9): s = day(n, {VIC: down})
g = lw.review(CONF, s)
ok('a week and a day without a reading: overdue, amber, and the job fails', g['overdue'] == [VIC] and light(s) == 'unconfirmed' and 'not read for more than 7 days' in (stale() or ''), (g, light(s), stale()))

s = day(9, {}); g = lw.review(CONF, s)
ok('recovery: the date moves, the error goes, all clear', s['laws'][VIC]['last_read'] == str(START + 9 * DAY) and 'error' not in s['laws'][VIC] and lw.issue_body(g) is None and stale() is None and light(s) == 'ok')

s = day(10, {CTH: ('Compilation 120', START + 10 * DAY)}); g = lw.review(CONF, s)
ok('a changed law: amber, and named for a person to read', light(s) == 'changed' and any(CTH in c for c in g['changed']) and 'A law has changed' in lw.issue_body(g), g['changed'])
s2 = json.loads(json.dumps(CONF)); s2['reviews'] = [{'page': 'page.html', 'law': CTH, 'since': str(START + 10 * DAY)}]
ok('once a person has read it, it is no longer on the list', lw.review(s2, s)['changed'] == [])
s = day(11, {CTH: down})
ok('a failed reading after a change does not hide the change', light(s) == 'changed' and s['laws'][CTH]['label'] == 'Compilation 120')

lw.TODAY = START + 15 * DAY
ok('the watch itself has stopped: the job fails and says so', 'The watch has stopped' in (stale() or '') and 'The watch has stopped' in lw.issue_body(lw.review(CONF, s)), stale())

# Malformed answers, through the real readers: each must be an error, never a version
lw.read_one = REAL_READ
for name, key, reg, body in (
        ('an empty page', VIC, 'vic', b''), ('an error page with a normal answer', VIC, 'vic', b'<html><h1>Service unavailable</h1></html>'),
        ('Commonwealth: not JSON', CTH, 'cth', b'<html>'), ('Commonwealth: JSON with nothing in it', CTH, 'cth', b'{}'),
        ('Queensland: no versions listed', QLD, 'qld', b'<html>x</html>'), ('WA: no table', 'wa:s100', 'wa', b'<html>x</html>'),
        ('SA: no current version', 'sa:c/a/x', 'sa', b'<html>x</html>'), ('NT: no reprint', 'nt:FREEDOM', 'nt', b'<html>x</html>'),
        ('a web page where a PDF should be', 'sa:pdf:x', 'sa', b'<html>x</html>'), ('NT: a web page where a PDF should be', 'nt:pdf:1', 'nt', b'<html>x</html>')):
    lw.fetch = lambda url, body=body: body
    try: got = lw.read_one(key, reg, 'https://example.org/x')
    except Exception as e: got = e
    ok(f'malformed: {name}', isinstance(got, Exception), got)
lw.fetch = lambda url: b'%PDF-1.7 x'
ok('a real PDF is read', lw.read_one('sa:pdf:x', 'sa', 'https://example.org/x')[0].startswith('File '))

# The issue: opened once, updated without noise, commented on when something new goes wrong, closed when clear
db, log = [], []
def gh(method, path, data=None):
    log.append((method, path.split('?')[0]))
    if method == 'GET': return [i for i in db if i['state'] == 'open']
    if path == '/issues': db.append({'number': 7, 'state': 'open', **data})
    if method == 'PATCH': db[0].update(data)
lw.github = gh
def issue(status):
    log.clear()
    with contextlib.redirect_stdout(io.StringIO()): lw.update_issue(CONF, status)
    return [m + ' ' + p for m, p in log if m != 'GET']
db.clear(); (tmp / 'law-status.json').unlink()
day(0, {}); a = day(1, {VIC: down})
ok('issue: opened on the first failed reading', issue(a) == ['POST /issues'])
ok('issue: the same problem the next day updates it quietly', issue(day(2, {VIC: down})) == ['PATCH /issues/7'])
ok('issue: something new gets a comment', issue(day(3, {VIC: down, QLD: down})) == ['PATCH /issues/7', 'POST /issues/7/comments'])
ok('issue: closed when everything is read', issue(day(4, {})) == ['POST /issues/7/comments', 'PATCH /issues/7'] and db[0]['state'] == 'closed')
ok('issue: nothing is opened when all is well', issue(day(5, {})) == [])

if bad: sys.exit(f'\n{len(bad)} test(s) failed: ' + '; '.join(bad))
print('\nLaw watch tests passed. A failed reading is reported the same day, moves no date and loses no other reading.')
