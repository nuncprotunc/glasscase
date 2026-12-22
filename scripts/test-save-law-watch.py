#!/usr/bin/env python3
"""Tests scripts/save-law-watch.py on small made-up sites with their own history and their own "GitHub".

The two questions that matter: can a failed date check ever publish a page change, and does a good
reading always survive? Run by the Checks workflow on every pull request.

  python3 scripts/test-save-law-watch.py
"""
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
TODAY = dt.datetime.now(ZoneInfo('Australia/Melbourne')).date()
YESTERDAY, OLD = TODAY - dt.timedelta(days=1), TODAY - dt.timedelta(days=20)
say = lambda d: f'{d.day} {d.strftime("%B %Y")}'
NOTICES = (HERE / 'expire-notices.py').is_file()       # only LightKey has notices that end
bad = []


def page(light='green', notice=True, text='The guide.', updated=OLD, until=TODAY):
    n = f'<!--until {until}--><p data-until="{until}">Closed for the holidays.</p><!--/until-->\n' if notice else ''
    return (f'<!DOCTYPE html><html><body><main><h1>Guide</h1>\n<p><!--law--><span class="law-watch">{light}</span><!--/law--></p>\n'
            f'{n}<p>{text}</p>\n<p data-updated="self">Last updated {say(updated)}</p></main></body></html>\n')


def reading(day=TODAY, label='Compilation 1'):
    return json.dumps({'read_at': day.isoformat(), 'laws': {'cth:A': {'register': 'cth', 'label': label, 'last_read': day.isoformat()}}}, indent=1) + '\n'


def sitemap(d):
    return f'<urlset>\n<url><loc>https://example.org/</loc>\n<lastmod>{d}</lastmod></url>\n</urlset>\n'


def site(break_dates=False, **kw):
    """A site whose history is three weeks old, cloned from a bare "GitHub"."""
    d = Path(tempfile.mkdtemp())
    git = lambda *a, cwd=d / 'work', **env: subprocess.run(['git', *a], cwd=cwd, check=True, capture_output=True, text=True, env={**os.environ, **env}).stdout
    subprocess.run(['git', 'init', '-q', '--bare', '-b', 'main', str(d / 'hub')], check=True)
    subprocess.run(['git', 'clone', '-q', str(d / 'hub'), str(d / 'work')], check=True, capture_output=True)
    w = d / 'work'
    git('config', 'user.name', 'Test'); git('config', 'user.email', 'test@example.org'); git('checkout', '-q', '-B', 'main')
    (w / 'scripts').mkdir()
    for f in ('save-law-watch.py', 'expire-notices.py', 'check-dates.py'):
        if (HERE / f).is_file():
            shutil.copy(HERE / f, w / 'scripts' / f)
    if break_dates:                                    # a date check that finds something it cannot fix
        f = w / 'scripts' / 'check-dates.py'
        f.write_text("import sys\nif '--fix' in sys.argv:\n    open('sitemap.xml', 'a').write('<!-- half done -->')\n    sys.exit(0)\nsys.exit('a date is wrong')\n")
    (w / 'index.html').write_text(page(**kw)); (w / 'sitemap.xml').write_text(sitemap(OLD))
    (w / 'law-status.json').write_text(reading(YESTERDAY)); (w / 'currency.json').write_text(json.dumps({'pages': {'index.html': {}}}))
    when = f'{OLD}T12:00:00+10:00'
    git('commit', '-q', '--allow-empty', '-m', 'Empty', GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when)
    git('add', '-A'); git('commit', '-q', '-m', 'Start', GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when); git('push', '-q', 'origin', 'main')
    return d, w, git


def run(w, *args):
    r = subprocess.run([sys.executable, 'scripts/save-law-watch.py', *args], cwd=w, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def live(d, f):
    """What visitors would get: the file as it is on the "GitHub" side."""
    return subprocess.run(['git', 'show', f'main:{f}'], cwd=d / 'hub', capture_output=True, text=True).stdout


def check(name, ok, out=''):
    print(('ok    ' if ok else 'FAILED') + ' ' + name)
    if not ok:
        bad.append(name); print(out)


# ── The readings ────────────────────────────────────────────────────────────
d, w, git = site()
(w / 'law-status.json').write_text(reading()); code, out = run(w, '--readings')
check('a good reading is saved', code == 0 and live(d, 'law-status.json') == reading(), out)

d, w, git = site()
(w / 'law-status.json').write_text(reading(label='Compilation 2')); (w / 'index.html').write_text(page(light='amber')); code, out = run(w, '--readings')
check('a changed law and its light are saved together', code == 0 and 'Compilation 2' in live(d, 'law-status.json') and 'amber' in live(d, 'index.html'), out)

d, w, git = site()
(w / 'law-status.json').write_text(reading()); (w / 'index.html').write_text(page(light='amber', text='Changed words.')); code, out = run(w, '--readings')
check('a page changed outside its light: nothing is saved', code and 'outside the light' in out and 'Changed words' not in live(d, 'index.html') and live(d, 'law-status.json') == reading(YESTERDAY), out)

d, w, git = site()
(w / 'law-status.json').write_text(reading()); (w / 'sitemap.xml').write_text(sitemap(TODAY)); code, out = run(w, '--readings')
check('the sitemap changed too: nothing is saved', code and live(d, 'sitemap.xml') == sitemap(OLD), out)

d, w, git = site()
code, out = run(w, '--readings')
check("yesterday's reading is not passed off as today's", code and "not today's" in out, out)

for what, text in (('cut short', reading()[:40]), ('empty', ''), ('without any laws', json.dumps({'read_at': TODAY.isoformat(), 'laws': {}}))):
    d, w, git = site()
    (w / 'law-status.json').write_text(text); code, out = run(w, '--readings')
    check(f'a readings file that is {what} is not saved', code and live(d, 'law-status.json') == reading(YESTERDAY), out)

# ── Notices and dates ───────────────────────────────────────────────────────
if NOTICES:
    d, w, git = site()
    code, out = run(w, '--pages'); p = live(d, 'index.html')
    check('an ended notice goes, and the dates move with it', code == 0 and 'Closed for' not in p and say(TODAY) in p and TODAY.isoformat() in live(d, 'sitemap.xml'), out)

    d, w, git = site(until=TODAY + dt.timedelta(days=5))
    code, out = run(w, '--pages')
    check('a notice still running is left alone', code == 0 and 'Closed for' in live(d, 'index.html') and 'No notice has ended' in out, out)

    d, w, git = site(break_dates=True)
    (w / 'law-status.json').write_text(reading()); first, out1 = run(w, '--readings'); code, out = run(w, '--pages')
    check('the date check fails: no page change is published', code and 'Closed for' in live(d, 'index.html') and live(d, 'sitemap.xml') == sitemap(OLD) and 'half done' not in live(d, 'sitemap.xml'), out)
    check('  and the reading made that day is safe', first == 0 and live(d, 'law-status.json') == reading(), out1)
    check('  and the pages are put back as they were', git('status', '--porcelain') == '', git('status', '--porcelain'))

    d, w, git = site()
    (w / 'law-status.json').write_text(reading()); (w / 'index.html').write_text(page(text='Changed words.')); run(w, '--readings'); code, out = run(w, '--pages')
    check('a reading that could not be saved stops the page step too', code and 'not saved' in out and 'Changed words' not in live(d, 'index.html'), out)

# ── The job itself ──────────────────────────────────────────────────────────
job = (HERE.parent / '.github' / 'workflows' / 'law-watch.yml').read_text()
steps = [s for s in job.split('\n      - ')]
direct = [s.split('\n')[0] for s in steps if 'git push' in s or 'git commit' in s]
check('the job saves only through this script', not direct and 'save-law-watch.py --readings' in job and (not NOTICES or 'save-law-watch.py --pages' in job), str(direct))
check('the readings are saved before any notice or date is touched', not NOTICES or job.index('--readings') < job.index('--pages'))

if bad:
    sys.exit(f'\n{len(bad)} test(s) failed: ' + '; '.join(bad))
print('\nSaving tests passed. A failed date check cannot publish a page change, and a good reading is kept.')
