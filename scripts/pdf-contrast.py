#!/usr/bin/env python3
"""Measure text contrast in finished PDFs, from the PDF itself.

For every run of text on every page this reads the colour the text is actually
painted in and the colour actually behind it, from a rendering of the page, and
works out the WCAG contrast ratio. It reads no HTML and no stylesheet, so it
catches what a check of the web page cannot: a print stylesheet that changes
one colour and not its partner, a theme that did not take, a see-through layer.

    python3 scripts/pdf-contrast.py                 every PDF this site publishes
    python3 scripts/pdf-contrast.py a.pdf b.pdf     these files
    python3 scripts/pdf-contrast.py --level=AA ...  pass mark 4.5:1 (default AAA, 7:1)
    python3 scripts/pdf-contrast.py --list ...      print every failing run

Large text (18pt, or 14pt bold) needs 4.5:1 at AAA and 3:1 at AA, as WCAG sets.
Emoji are skipped: they are small pictures, not text in one ink.
Exit status is 1 when anything is below the pass mark.

Needs PyMuPDF: pip install pymupdf
"""
import collections
import glob
import os
import sys

import pymupdf

ZOOM = 4          # render scale: an 8pt letter is about 30 pixels tall
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def lin(c):
    c /= 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def lum(rgb):
    return 0.2126 * lin(rgb[0]) + 0.7152 * lin(rgb[1]) + 0.0722 * lin(rgb[2])


def ratio(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def hexc(rgb):
    return '#%02X%02X%02X' % tuple(rgb)


def dist(a, b):
    return sum((x - y) ** 2 for x, y in zip(a, b))


def pictures_only(text):
    """An emoji is a small picture in several colours, not text: it has no one ink to measure."""
    return all(ord(ch) >= 0x1F000 or ch in '\ufe0f\u200d' or ch.isspace() for ch in text)


def measure(path):
    """Every text run in the file: (page, text, size, bold, ink, ground, ratio)."""
    runs = []
    doc = pymupdf.open(path)
    for pno, page in enumerate(doc, 1):
        pix = page.get_pixmap(matrix=pymupdf.Matrix(ZOOM, ZOOM), alpha=False)
        w, h, n, buf = pix.width, pix.height, pix.n, pix.samples

        def px(x, y):
            i = (y * w + x) * n
            return (buf[i], buf[i + 1], buf[i + 2])

        for block in page.get_text('dict')['blocks']:
            for line in block.get('lines', []):
                for span in line['spans']:
                    text = span['text'].strip()
                    if not text or pictures_only(text):
                        continue
                    x0, y0, x1, y1 = (int(v * ZOOM) for v in span['bbox'])
                    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(w, x1), min(h, y1)
                    if x1 - x0 < 2 or y1 - y0 < 2:
                        continue
                    step = max(1, (x1 - x0) * (y1 - y0) // 60000)
                    seen = collections.Counter()
                    k = 0
                    for y in range(y0, y1):
                        for x in range(x0, x1):
                            k += 1
                            if k % step == 0:
                                seen[px(x, y)] += 1
                    # The ground is the commonest colour in the box. The ink is the
                    # colour furthest from it that covers real area (letter bodies,
                    # not the soft pixels on their edges).
                    ground = seen.most_common(1)[0][0]
                    total = sum(seen.values())
                    solid = [c for c, q in seen.items() if q >= max(2, total * 0.004)]
                    ink = max(solid, key=lambda c: dist(c, ground))
                    declared = span['color']
                    declared = ((declared >> 16) & 255, (declared >> 8) & 255, declared & 255)
                    # Trust the declared colour when the page shows it (it is exact);
                    # otherwise the rendering, which accounts for see-through text.
                    if dist(declared, ink) < 300:
                        ink = declared
                    runs.append((pno, text, span['size'], bool(span['flags'] & 16), ink, ground, ratio(ink, ground)))
    doc.close()
    return runs


def need(size, bold, level):
    large = size >= 17.9 or (bold and size >= 13.9)
    if level == 'AA':
        return 3.0 if large else 4.5
    return 4.5 if large else 7.0


def site_pdfs():
    out = sorted(glob.glob(os.path.join(ROOT, 'print', '*', '*.pdf')))
    out += sorted(glob.glob(os.path.join(ROOT, 'position', '*.pdf')))
    return out


def main(argv):
    level = 'AAA'
    listing = False
    files = []
    for a in argv:
        if a.startswith('--level='):
            level = a.split('=', 1)[1].upper()
        elif a == '--list':
            listing = True
        else:
            files.append(a)
    files = files or site_pdfs()
    bad_files = 0
    for f in files:
        runs = measure(f)
        fails = [r for r in runs if r[6] + 0.005 < need(r[2], r[3], level)]
        low = min((r[6] for r in runs), default=0)
        name = os.path.relpath(f, ROOT) if f.startswith(ROOT) else f
        if not fails:
            print(f'ok    {name}: {len(runs)} runs of text, lowest {low:.2f}:1')
            continue
        bad_files += 1
        print(f'FAIL  {name}: {len(fails)} of {len(runs)} runs below {level}, lowest {low:.2f}:1')
        kinds = collections.OrderedDict()
        for r in sorted(fails, key=lambda r: r[6]):
            key = (hexc(r[4]), hexc(r[5]))
            kinds.setdefault(key, []).append(r)
        for (ink, ground), rs in kinds.items():
            r = rs[0]
            print(f'        {r[6]:.2f}:1  {ink} on {ground}  x{len(rs)}  p{r[0]} {r[2]:.1f}pt  "{r[1][:48]}"')
            if listing:
                for r in rs[1:]:
                    print(f'                 p{r[0]} {r[2]:.1f}pt  "{r[1][:60]}"')
    print(f'\n{len(files)} files, {bad_files} with text below {level}')
    return 1 if bad_files else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
