#!/usr/bin/env python3
"""Tests how the release ledger reads the words on a work's page (scripts/reconcile-publications.py).

It needs no other repository and no network, so it runs with the ordinary checks on every pull request.

The rule under test: a copyright line's last year is the one thing in a footer that is evened out. A work's
own disclaimer and licence live in the footer too, and a change to either must still be reported. On
1 January 2027 the first fix left the whole footer out, which hid exactly those changes.
"""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), ROOT / "scripts" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# The publication lock, where a repository has it, reads pages the same way and is held to the same cases.
READERS = [("ledger", load("reconcile-publications"))]
if (ROOT / "scripts" / "publication-lock.py").is_file():
    READERS.append(("lock", load("publication-lock")))

FOOT = ("<html><body><nav>Menu</nav><main><h1>A work</h1><p>Its words.</p></main><footer>"
        "<span>{copy} Jay Spudvilas. Built in Australia.</span>"
        "<a href='https://creativecommons.org/licenses/by/4.0/'><span>{licence}</span></a>"
        "<p><strong>Notice:</strong> {notice}</p></footer></body></html>")
NOTICE = ("<html><body><main><h1>A work</h1></main><footer class='page-notice' role='group'><p>{licence}</p>"
          "<p><strong>Notice:</strong> {notice}</p></footer><div id='shared-footer'></div></body></html>")


def cases(rp):
    def foot(copy="© 2025–2026", licence="CC BY 4.0", notice="This is a diagnostic tool. It is not legal advice."):
        return rp.visible(FOOT.format(copy=copy, licence=licence, notice=notice))


    def notice(licence="CC BY 4.0", words="This is a diagnostic tool."):
        return rp.visible(NOTICE.format(licence=licence, notice=words))


    return [
        (foot(copy="© 2025–2027") == foot(), "a new copyright end year alone is not a change"),
        (foot(copy="&copy; 2025&ndash;2027") == foot(), "nor is it when the page writes the sign and the dash as codes"),
        (rp.visible("<body><p>© 2026 Jay</p></body>") == rp.visible("<body><p>© 2026–2027 Jay</p></body>"), "a single year that becomes a range reads the same"),
        (rp.visible("<body><p>In 2025–2026 the backlog fell.</p></body>") != rp.visible("<body><p>In 2025–2027 the backlog fell.</p></body>"), "years that are not on a copyright line are never evened out"),
        (foot(copy="© 2024–2026") != foot(), "a changed copyright start year is a change"),
        (foot(notice="This tool gives legal advice.") != foot(), "a changed disclaimer in the footer is a change"),
        (foot(notice="") != foot(), "a disclaimer emptied out of the footer is a change"),
        (foot(licence="CC BY-NC 4.0") != foot(), "a changed licence in the footer is a change"),
        (rp.visible(FOOT.format(copy="© 2025–2026", licence="CC BY 4.0", notice="x").replace("Jay Spudvilas", "Someone Else")) != foot(notice="x"), "a changed name on the copyright line is a change"),
        (any("Notice:" in line for line in foot()) and any("CC BY 4.0" in line for line in foot()), "the footer's disclaimer and licence are read, not left out"),
        (notice(words="This tool gives legal advice.") != notice(), "a changed disclaimer in a page's own notice strip is a change"),
        (notice(licence="CC BY-NC 4.0") != notice(), "a changed licence in a page's own notice strip is a change"),
        (rp.visible("<body><nav>Menu</nav><p>a</p></body>") == rp.visible("<body><nav>Another menu</nav><p>a</p></body>"), "the site menu is still left out"),
    ]
expect = [(ok, f"{name}: {what}") for name, module in READERS for ok, what in cases(module)]
if len(READERS) > 1:
    page = FOOT.format(copy="© 2025–2027", licence="CC BY 4.0", notice="This is a diagnostic tool.")
    expect.append((READERS[0][1].visible(page) == READERS[1][1].visible(page), "the ledger and the lock read a footer the same way"))
for ok, what in expect:
    print(("ok    " if ok else "FAIL  ") + what)
failed = [what for ok, what in expect if not ok]
if failed:
    sys.exit(f"\n{len(failed)} of {len(expect)} failed.")
print(f"\nLedger reader test passed: {len(expect)} cases, for {len(READERS)} reader(s).")
