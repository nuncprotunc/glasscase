#!/usr/bin/env python3
"""Saves what the daily Law watch job did, in two separate commits, each with its own test.

  --readings   law-status.json and the lights on the pages. Saved whenever they are sound, whatever
               happens to anything else, so a good reading is never lost to someone else's fault.
               Sound means: law-status.json can be read and holds today's reading, and in each
               watched page nothing outside the light's own slot has changed. If anything else has
               changed, nothing is saved and the job fails.
  --pages      Temporary notices that have ended, and the dates of the pages they were on. Saved only
               if every page date then passes scripts/check-dates.py --pages. If one does not, the
               pages are put back as they were, nothing is saved and the job fails.

The readings and the lights go together: a new reading without its light could leave a page saying
"confirmed" on the day its law changed. If neither can be saved, the lights turn amber by themselves
once the last reading is two days old, and the job is red on the first day.

`--no-push` commits without pushing. Tested by scripts/test-save-law-watch.py.
"""
import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(os.environ.get('LAW_WATCH_ROOT') or Path(__file__).resolve().parent.parent)
START, END = '<!--law-->', '<!--/law-->'      # the same slot as scripts/law-watch.py
STATUS = 'law-status.json'


def git(*args):
    return subprocess.run(['git', *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def today():
    return dt.datetime.now(ZoneInfo('Australia/Melbourne')).date()


def changed():
    """Every tracked file that differs from the last commit."""
    return [f for f in git('diff', '--name-only', 'HEAD').split('\n') if f]


def without_light(html):
    i, j = html.find(START), html.find(END)
    return html if i < 0 or j < i else html[:i] + START + html[j:]


def commit(files, message, push):
    git('add', '--', *files)
    # may pass: the registers were read and nothing had changed
    if subprocess.run(['git', 'diff', '--cached', '--quiet'], cwd=ROOT).returncode == 0:
        print('Nothing to save.')
        return
    git('commit', '-q', '-m', f'{message}: {today().isoformat()}')
    if push:
        git('pull', '-q', '--rebase', 'origin', 'main')
        git('push', '-q', 'origin', 'HEAD:main')
    print(f'Saved {len(files)} file(s): {", ".join(files)}')


def readings(push):
    try:
        status = json.loads((ROOT / STATUS).read_text(encoding='utf-8'))
        read_at = dt.date.fromisoformat(status['read_at'])
        assert isinstance(status['laws'], dict) and status['laws']
    except Exception as e:
        sys.exit(f'::error::{STATUS} cannot be read ({type(e).__name__}: {e}). Nothing was saved.')
    if read_at != today():
        sys.exit(f"::error::{STATUS} holds the reading of {read_at}, not today's. Nothing was saved.")
    pages = json.loads((ROOT / 'currency.json').read_text(encoding='utf-8'))['pages']
    files = changed()
    wrong = [f for f in files if f != STATUS and f not in pages]
    for f in files:
        if f in pages and without_light(git('show', f'HEAD:{f}')) != without_light((ROOT / f).read_text(encoding='utf-8')):
            wrong.append(f'{f} (outside the light)')
    if wrong:
        sys.exit('::error::The law watch may change only the readings and the lights, but these changed too: '
                 + ', '.join(wrong) + '. Nothing was saved.')
    commit(files or [STATUS], 'Law watch', push)


def page_changes(push):
    if changed():
        sys.exit('::error::There are changes that were not saved, so notices and dates were left alone: ' + ', '.join(changed()))
    scripts = ROOT / 'scripts'
    for step in (['expire-notices.py', '--write'], ['check-dates.py', '--pages', '--fix'], ['check-dates.py', '--pages'], ['expire-notices.py']):
        r = subprocess.run([sys.executable, str(scripts / step[0]), *step[1:]], cwd=ROOT, capture_output=True, text=True)
        print(r.stdout + r.stderr)
        if r.returncode:
            tried = changed()
            if tried:
                git('checkout', 'HEAD', '--', *tried)
            sys.exit(f'::error::{" ".join(step)} failed, so no page change was saved'
                     + (f' ({len(tried)} file(s) put back as they were).' if tried else '.'))
    files = changed()
    wrong = [f for f in files if f != 'sitemap.xml' and not f.endswith('.html')]
    if wrong:
        git('checkout', 'HEAD', '--', *files)
        sys.exit('::error::Only pages and the sitemap may change here, but these did too: ' + ', '.join(wrong) + '. Nothing was saved.')
    if not files:
        print('No notice has ended, and every date is right.')
        return
    commit(files, 'Notices ended', push)


if __name__ == '__main__':
    push = '--no-push' not in sys.argv
    if '--readings' in sys.argv:
        readings(push)
    elif '--pages' in sys.argv:
        page_changes(push)
    else:
        sys.exit(__doc__)
