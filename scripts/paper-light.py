#!/usr/bin/env python3
"""GlassCase: make paper follow the light theme whatever theme the screen is in.

Dark is GlassCase's default theme and light is the override ([data-theme="light"] on <html>), so a
page printed from the dark theme kept dark-theme colours wherever a rule was written for light only.

For every style rule written for the light theme, this adds the same declarations again for paper,
straight after it:

    :root[data-theme="light"] .x { color: A; }
    @media print { :root[lang] .x { color: A; } }

[lang] is always on <html> and weighs the same as [data-theme="light"], so the paper rule wins and
loses against other rules exactly as the light rule does. A rule written for the dark theme only
(:root:not([data-theme="light"]) ...) is wrapped in @media screen.

Nothing is changed for the screen: every edit is either inside @media print or wraps a rule in
@media screen without altering it. Rules already inside @media print or @media screen are left.

  python3 scripts/paper-light.py --check            every stylesheet and page: fails if anything is missing
  python3 scripts/paper-light.py --write            adds what is missing
  python3 scripts/paper-light.py --write FILE...    only these files
  -v lists each rule

It cannot reach colours a script sets (the Redaction Logic Visualiser). scripts/check-print-theme.js
looks at the finished pages in a browser and is the test that paper really is the same from either
theme. Written on 30 December 2026.
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

LIGHT = '[data-theme="light"]'
MARK = '/* paper:light */'


def split_top(s, sep=','):
    """Split on sep outside brackets and quotes."""
    out, depth, cur, q = [], 0, '', None
    for ch in s:
        if q:
            cur += ch
            if ch == q:
                q = None
            continue
        if ch in '"\'':
            q = ch
            cur += ch
        elif ch in '([':
            depth += 1
            cur += ch
        elif ch in ')]':
            depth -= 1
            cur += ch
        elif ch == sep and depth == 0:
            out.append(cur)
            cur = ''
        else:
            cur += ch
    out.append(cur)
    return out


def paper_selector(sel):
    """The light-theme selector as an always-true one of the same weight, or None if it is not a light rule."""
    s = sel.strip()
    if LIGHT not in s or ':not(' + LIGHT + ')' in s.replace(' ', ''):
        return None
    if s == LIGHT:
        return ':root'
    s = s.replace(':root' + LIGHT, ':root[lang]').replace('html' + LIGHT, 'html[lang]')
    s = s.replace(LIGHT, '[lang]')
    return s


def transform(css):
    """Returns (new css, list of notes)."""
    out, notes = [], []
    i, n = 0, len(css)
    stack = []          # at-rule preludes we are inside
    buf_start = 0       # start of the current prelude (selector or at-rule)
    while i < n:
        ch = css[i]
        if css.startswith('/*', i):
            j = css.find('*/', i + 2)
            j = n if j < 0 else j + 2
            i = j
            continue
        if ch in '"\'':
            j = i + 1
            while j < n and css[j] != ch:
                j += 2 if css[j] == '\\' else 1
            i = j + 1
            continue
        if ch == '{':
            prelude = css[buf_start:i]
            pre = re.sub(r'/\*.*?\*/', '', prelude, flags=re.S).strip()
            if pre.startswith('@'):
                stack.append(pre)
                out.append(css[buf_start:i + 1])
                i += 1
                buf_start = i
                continue
            # a style rule: find its end (it may hold nested blocks only in theory; none here)
            depth, j = 1, i + 1
            while j < n and depth:
                if css.startswith('/*', j):
                    k = css.find('*/', j + 2)
                    j = n if k < 0 else k + 2
                    continue
                if css[j] in '"\'':
                    q = css[j]
                    j += 1
                    while j < n and css[j] != q:
                        j += 2 if css[j] == '\\' else 1
                    j += 1
                    continue
                if css[j] == '{':
                    depth += 1
                elif css[j] == '}':
                    depth -= 1
                j += 1
            body = css[i + 1:j - 1]
            rule_text = css[buf_start:j]
            in_print = any(re.match(r'@media\b[^{]*\bprint\b', a) for a in stack)
            in_screen = any(re.match(r'@media\s+screen\s*$', a) or re.match(r'@media\s+screen\b', a) for a in stack)
            sels = [s for s in split_top(pre)]
            papers = [paper_selector(s) for s in sels]
            dark_only = [':not(' + LIGHT + ')' in s.replace(' ', '') for s in sels]
            # leading whitespace/comments belong before the rule; keep them
            lead = re.match(r'(?:\s|/\*.*?\*/)*', rule_text, flags=re.S).group(0)
            core = rule_text[len(lead):]
            already = css[j:j + 200].lstrip().startswith('@media print { ' + MARK) or css[j:j + 200].lstrip().startswith(MARK)
            if any(papers) and not in_print and not in_screen and not already and '{' not in body:
                psel = ', '.join(p for p in papers if p)
                decl = ' '.join(body.split())
                out.append(css[buf_start if False else buf_start:j])
                indent = re.search(r'[ \t]*$', lead).group(0) if '\n' in lead else ''
                out.append('\n' + indent + '@media print { ' + MARK + ' ' + psel + ' { ' + decl + ' } }')
                notes.append(('paper', ' '.join(pre.split())[:110], ' > '.join(stack)[:60]))
                i = j
                buf_start = i
                continue
            if all(dark_only) and dark_only and not in_screen and not in_print and '{' not in body:
                out.append(lead + '@media screen { ' + core + ' }')
                notes.append(('screen', ' '.join(pre.split())[:110], ' > '.join(stack)[:60]))
                i = j
                buf_start = i
                continue
            if any(dark_only) and not all(dark_only) and not in_screen and not in_print:
                notes.append(('MIXED-LEFT', ' '.join(pre.split())[:110], ''))
            out.append(css[buf_start:j])
            i = j
            buf_start = i
            continue
        if ch == '}':
            out.append(css[buf_start:i + 1])
            if stack:
                stack.pop()
            i += 1
            buf_start = i
            continue
        if ch == ';' and not stack and css[buf_start:i].strip().startswith('@'):
            out.append(css[buf_start:i + 1])
            i += 1
            buf_start = i
            continue
        i += 1
    out.append(css[buf_start:])
    return ''.join(out), notes


def process(path, write):
    text = open(path, encoding='utf-8').read()
    notes_all = []
    if path.endswith('.css'):
        new, notes_all = transform(text)
    else:
        def repl(m):
            new_css, notes = transform(m.group(2))
            notes_all.extend(notes)
            return m.group(1) + new_css + m.group(3)
        new = re.sub(r'(<style\b[^>]*>)(.*?)(</style>)', repl, text, flags=re.S)
    if new != text and write:
        open(path, 'w', encoding='utf-8').write(new)
    return notes_all, new != text


if __name__ == '__main__':
    mode, files = sys.argv[1], [a for a in sys.argv[2:] if not a.startswith('-')]
    if mode not in ('--check', '--write'):
        sys.exit(__doc__)
    if not files:
        os.chdir(ROOT)
        listed = subprocess.run(['git', 'ls-files', '*.css', '*.html'], capture_output=True, text=True).stdout.split('\n')
        files = [f for f in listed if f and not f.startswith('_') and not f.startswith('print/')]
    total = {'paper': 0, 'screen': 0, 'MIXED-LEFT': 0}
    for f in files:
        notes, changed = process(f, mode == '--write')
        if not notes:
            continue
        c = {k: sum(1 for x in notes if x[0] == k) for k in total}
        for k in total:
            total[k] += c[k]
        print(f'{f}: {c["paper"]} light rule(s) repeated for paper, {c["screen"]} dark-only rule(s) kept to the screen' + (f', {c["MIXED-LEFT"]} MIXED LEFT ALONE' if c['MIXED-LEFT'] else ''))
        if '-v' in sys.argv:
            for kind, sel, where in notes:
                print(f'    {kind:6} {sel}' + (f'   [in {where}]' if where else ''))
    print(f'total: {total["paper"]} repeated for paper, {total["screen"]} kept to the screen, {total["MIXED-LEFT"]} mixed and left alone')
    if mode == '--check' and any(total.values()):
        print('A rule written for the light theme has no copy for paper, or a dark-only rule reaches paper. Run this script with --write on the file.')
        sys.exit(1)
    if mode == '--check':
        print('Paper follows the light theme: every light-theme rule has its copy for paper, and no dark-only rule reaches paper.')
