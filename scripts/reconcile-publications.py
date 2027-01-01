#!/usr/bin/env python3
"""Reconcile every published work across the three sites, Zenodo, ORCID and the DOI system.

versions.json says what each work's current version is. This script works out everything that
follows from it, so a release is approved once and nothing is found by memory:

  inventory     every registered work, its current version, files and checksums
  changes       whether the words on a work's pages have changed since its version number was
                set or it went on Zenodo (git). Menus, citations, version history and dated
                lines are left out; text held inside scripts is not seen.
  Zenodo        the versions deposited, their files, and whether the site's files are the same
  DOIs          that each all-versions DOI resolves to its Zenodo record
  ORCID         works missing from the public record, version DOIs listed by mistake, titles
  sites         scripts/check-versions.py on each site, and the three live copies of versions.json
  profiles      which LinkedIn entries need a look (they carry a title and a description only)
  packs         with --apply, an upload folder for each work that needs a Zenodo deposit
  history       with --apply, release/ledger.json records what was seen and done

It reads public records only and holds no passwords, keys or tokens. It never publishes: a Zenodo
deposit, an ORCID edit and a LinkedIn edit are made by hand in the browser, with Jay's approval,
from the upload pack and PUBLISHING.md. Running it twice changes nothing the second time.

Usage:
  python3 scripts/reconcile-publications.py --dry-run          report only; changes nothing
  python3 scripts/reconcile-publications.py --apply            also: copy versions.json to the
                                                               other sites, rewrite generated text,
                                                               build upload packs, update the ledger
Options:
  --site NAME=DIR      where another site's checkout is (lightkey, jayspudvilas); may repeat.
                       Otherwise sibling folders are searched, and VERSIONS_PEERS (':' separated).
  --offline            skip Zenodo, ORCID, DOI and live-site checks
  --online-from FILE   use the online results saved by an earlier run's --json FILE
  --report FILE        write the report (Markdown) to FILE as well as the screen
  --json FILE          write every result as JSON
  --packs DIR          where --apply builds upload packs (default: ../release-packs)
  --reviewed ITEM=VERDICT[:NOTE]   with --apply, record that ITEM's text changes up to now were
                       read and are 'presentation' (no new version) or 'substantive'
  --linkedin-checked ITEM[,ITEM]|all   with --apply, record that these LinkedIn entries were
                       checked in the browser and match versions.json
"""
import argparse
import datetime
import glob
import hashlib
import html
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / "release" / "ledger.json"
HOSTS = {"glasscase": "glasscase.org", "lightkey": "lightkey.org", "jayspudvilas": "jayspudvilas.com"}
ORCID = "0009-0000-0945-0380"
AGENT = "glasscase-reconcile-publications/1.0 (+https://glasscase.org)"
TODAY = datetime.date.today().isoformat()


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def publish_text():
    spec = importlib.util.spec_from_file_location("publish_text", ROOT / "scripts" / "publish-text.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run(cmd, cwd):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)


def git(repo, *args):
    r = run(["git", *args], repo)
    return r.stdout if r.returncode == 0 else None


# ---------------------------------------------------------------- sites

def find_sites(given):
    """Map each site name to its checkout, told apart by the host in its CNAME file."""
    found = {"glasscase": [ROOT]}
    by_host = {v: k for k, v in HOSTS.items()}
    looked = [Path(p) for p in os.environ.get("VERSIONS_PEERS", "").split(":") if p]
    for base in (ROOT.parent, ROOT.parent.parent):
        looked += [d for d in sorted(base.iterdir()) if d.is_dir()] if base.is_dir() else []
        looked += [d for d in sorted(base.glob("*/*")) if d.is_dir()] if base == ROOT.parent else []
    for d in looked:
        cname = d / "CNAME"
        if cname.is_file() and (d / "versions.json").is_file():
            name = by_host.get(cname.read_text(encoding="utf-8").strip())
            if name and d.resolve() not in [p.resolve() for p in found.setdefault(name, [])]:
                found[name].append(d)
    sites, problems = {"glasscase": ROOT}, []
    for name in ("lightkey", "jayspudvilas"):
        if name in given:
            sites[name] = Path(given[name]).resolve()
        elif len(found.get(name, [])) == 1:
            sites[name] = found[name][0].resolve()
        elif found.get(name):
            problems.append(f"More than one checkout of {name} was found ({', '.join(map(str, found[name]))}). "
                            f"Say which with --site {name}=DIR.")
        else:
            problems.append(f"No checkout of {name} was found. Say where it is with --site {name}=DIR.")
    return sites, problems


def resolve(ref, sites):
    """'lightkey:print/x/*.pdf' -> the files it names, or None when that site is not at hand."""
    site, _, rel = ref.partition(":")
    if site not in sites:
        return None
    base = sites[site]
    return sorted(Path(p) for p in glob.glob(str(base / rel))) if "*" in rel else [base / rel]


def digest(path, kind):
    h = hashlib.new(kind)
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


# ---------------------------------------------------------------- change detection

BLOCKS = {"p", "li", "h1", "h2", "h3", "h4", "h5", "h6", "div", "section", "tr", "td", "th", "dt", "dd",
          "summary", "figcaption", "label", "button", "option", "br", "article", "header", "footer",
          "nav", "aside", "main", "ul", "ol", "dl", "table", "details", "blockquote", "caption"}


VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
LEAVE_OUT_TAGS = {"script", "style", "template", "noscript", "nav"}
# A copyright line's last year changes every January and is not part of any work. On 1 January 2027
# a new year in the footer read as a change to four deposited works. Only that year is evened out:
# "© 2025–2026" and "© 2025–2027" read the same, and so does "© 2026" once it becomes "© 2026–2027".
# The first year, the name and every other word still count. The footer as a whole is NOT left out:
# it can hold a work's own disclaimer and licence, and a change to either must still be reported.
COPYRIGHT_YEARS = re.compile(r"(?:©|\([cC]\))\s*(\d{4})(?:\s*[–—-]\s*\d{4})?")


def even_out_copyright_year(line):
    return COPYRIGHT_YEARS.sub(lambda m: "© " + m.group(1) + "–(latest year)", line)
LEAVE_OUT_ATTRS = {"data-cite", "data-version-history", "data-updated"}


class Visible(HTMLParser):
    """The words a reader sees in the page body, one line per block. Left out: site menus, and text
    that is generated or dated on purpose (citations, version history, "Last updated" lines), so a
    difference means the work's own words changed."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lines, self.buf, self.body, self.skip, self.stack = [], [], False, 0, []

    def flush(self):
        line = re.sub(r"\s+", " ", "".join(self.buf)).strip()
        if line and not line.startswith("Cite as"):
            self.lines.append(even_out_copyright_year(line))
        self.buf = []

    def handle_starttag(self, tag, attrs):
        if tag == "body":
            self.body = True
        if tag in BLOCKS:
            self.flush()
        if tag in VOID:
            return
        a = dict(attrs)
        out = tag in LEAVE_OUT_TAGS or bool(LEAVE_OUT_ATTRS & set(a)) or "vh-more" in (a.get("class") or "").split()
        self.stack.append((tag, out))
        self.skip += out

    def handle_endtag(self, tag):
        if tag in BLOCKS:
            self.flush()
        if any(t == tag for t, _ in self.stack):
            while self.stack:
                t, out = self.stack.pop()
                self.skip -= out
                if t == tag:
                    break

    def handle_data(self, data):
        if self.body and not self.skip:
            self.buf.append(data)


def visible(text):
    v = Visible()
    v.feed(text or "")
    v.flush()
    return v.lines


def declared(repo, key, version):
    """The commit in this site's history where the work's current version was set."""
    log = git(repo, "log", "--format=%H %cs", "--", "versions.json")
    first = None
    for line in (log or "").splitlines():
        sha, day = line.split()
        try:
            item = json.loads(git(repo, "show", f"{sha}:versions.json") or "{}").get("items", {}).get(key)
        except json.JSONDecodeError:
            item = None
        if not item or item.get("version") != version:
            break
        first = (sha, day)
    return first


def text_changes(item, key, sites, ledger, deposited=None):
    """Lines of visible text that differ between the baseline commit and now, on the work's pages.
    The baseline is the latest of: the commit that set this version, the last commit before this
    version went on Zenodo (deposited, an ISO time), and the last recorded review."""
    site = item["home"].partition(":")[0]
    if site not in sites:
        return {"state": "not checked", "why": f"no checkout of {site}"}
    repo = sites[site]
    review = ledger.get("reviews", {}).get(key)
    base = declared(repo, key, item["version"])
    if not base:
        return {"state": "not checked", "why": "this version is not committed yet"}
    since, day, verdict = base[0], base[1], None
    if deposited:
        at = (git(repo, "log", "-1", "--format=%H %cs", f"--before={deposited}") or "").split()
        if at and git(repo, "merge-base", "--is-ancestor", since, at[0]) is not None:
            since, day = at[0], at[1]
    if review and review.get("version") == item["version"] and git(repo, "cat-file", "-e", review["through"] + "^{commit}") is not None:
        since, day, verdict = review["through"], review["date"], review
    added, removed = Counter(), Counter()
    for ref in [item["home"]] + [r for r in item.get("also", []) if r.partition(":")[0] == site]:
        rel = ref.partition(":")[2]
        new = Counter(visible((repo / rel).read_text(encoding="utf-8") if (repo / rel).is_file() else ""))
        was = git(repo, "show", f"{since}:{rel}")
        if was is None:   # the page was added after the version was set: compare from its first commit
            born = (git(repo, "log", "--diff-filter=A", "--format=%H", "--", rel) or "").split()
            was = git(repo, "show", f"{born[-1]}:{rel}") if born else ""
        old = Counter(visible(was))
        added += new - old
        removed += old - new
    head = (git(repo, "rev-parse", "HEAD") or "").strip()
    return {"state": "changed" if added or removed else "same", "since": since[:7], "since_date": day,
            "head": head[:7], "added": sum(added.values()), "removed": sum(removed.values()),
            "examples": [s[:140] for s in list(added)[:5]], "added_lines": list(added.elements()),
            "removed_lines": list(removed.elements()), "earlier_review": verdict}


# ---------------------------------------------------------------- public records

def fetch(url, accept="application/json"):
    req = urllib.request.Request(url, headers={"Accept": accept, "User-Agent": AGENT})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return json.loads(r.read().decode("utf-8")), None
    except (urllib.error.URLError, TimeoutError, ValueError, OSError) as e:
        return None, f"{type(e).__name__}: {getattr(e, 'reason', e)}"[:160]


def vnum(text):
    m = re.search(r"\d+(?:\.\d+)+|\d+", str(text or ""))
    return m.group(0) if m else ""


def vkey(text):
    return tuple(int(p) for p in vnum(text).split(".")) if vnum(text) else ()


def zenodo_record(r):
    md = r.get("metadata", {})
    files = r.get("files") or []
    if isinstance(files, dict):
        files = list((files.get("entries") or {}).values())
    lic = md.get("license") or {}
    rtype = md.get("resource_type") or {}
    return {
        "record": str(r.get("id") or r.get("recid") or ""),
        "created": r.get("created") or "",
        "doi": r.get("doi") or md.get("doi") or "",
        "concept_doi": r.get("conceptdoi") or "",
        "version": md.get("version") or "",
        "published": md.get("publication_date") or "",
        "title": md.get("title") or "",
        "creators": [{"name": c.get("name", ""), "orcid": c.get("orcid", "")} for c in md.get("creators", [])],
        "licence": lic.get("id") if isinstance(lic, dict) else str(lic),
        "type": " / ".join(x for x in (rtype.get("type"), rtype.get("subtype")) if x) or rtype.get("title", ""),
        "keywords": md.get("keywords") or [],
        "related": [x.get("identifier", "") for x in md.get("related_identifiers", [])],
        "files": {(f.get("key") or f.get("filename") or ""): (f.get("checksum") or "").replace("md5:", "") for f in files},
    }


ZENODO_PAGE = 25     # Zenodo answers 400 to a larger page without a sign-in
ZENODO_PAGES = 40    # stop after this many pages (1,000 versions): past that, something is wrong


def zenodo_pages(q):
    """Every record for a search, one page at a time. Returns (records, error, began).
    'began' is True when Zenodo answered the first page. After that, a page that fails, or a count
    that does not add up, makes the whole search fail: part of a history would read as all of it."""
    seen, total = {}, None
    for page in range(1, ZENODO_PAGES + 1):
        data, err = fetch(f"https://zenodo.org/api/records?q={q}&all_versions=true&sort=mostrecent"
                          f"&size={ZENODO_PAGE}&page={page}")
        box = data.get("hits") if isinstance(data, dict) else None
        hits = box.get("hits") if isinstance(box, dict) else None
        if hits is None:
            return None, (err or "no answer") + f" (page {page})", page > 1
        if isinstance(box.get("total"), int):
            total = box["total"]
        for h in hits:
            seen[str(h.get("id") or h.get("recid") or len(seen))] = h
        if len(hits) < ZENODO_PAGE or (total is not None and len(seen) >= total):
            break
    else:
        return None, f"more than {ZENODO_PAGES} pages of versions: not read", True
    if total is not None and len(seen) != total:
        return None, f"Zenodo says {total} versions but its pages gave {len(seen)}", True
    return list(seen.values()), None, True


def zenodo_versions(concept):
    """Every published version under an all-versions DOI, oldest first."""
    errors = []
    # On 24 December 2026 this asked for 50 a page. Zenodo refused, the search fell through to the
    # single record below, and one version was reported whatever the record held. It now reads every
    # page. A search that Zenodo starts to answer and cannot finish is an error, not a short list.
    for q in (f"parent.id:{concept}", f"conceptrecid:{concept}"):
        hits, err, began = zenodo_pages(q)
        if hits:
            return sorted((zenodo_record(h) for h in hits), key=lambda v: (v["published"], int(v["record"] or 0))), None
        if err and began:
            return None, err
        errors.append(err or "no records found")
    data, err = fetch(f"https://zenodo.org/api/records/{concept}")
    if data and data.get("id"):
        return [zenodo_record(data)], None
    return None, "; ".join(errors + [err or "no record"])


def orcid_works():
    data, err = fetch(f"https://pub.orcid.org/v3.0/{ORCID}/works")
    if not data:
        return None, err
    works = []
    for g in data.get("group", []):
        ids = [x.get("external-id-value", "").lower() for x in (g.get("external-ids") or {}).get("external-id", [])
               if x.get("external-id-type") == "doi"]
        s = (g.get("work-summary") or [{}])[0]
        works.append({"dois": ids, "title": ((s.get("title") or {}).get("title") or {}).get("value", ""),
                      "type": s.get("type", ""), "source": ((s.get("source") or {}).get("source-name") or {}).get("value", ""),
                      "entries": len(g.get("work-summary") or [])})
    return works, None


def doi_target(doi):
    data, err = fetch(f"https://doi.org/api/handles/{doi}")
    for v in (data or {}).get("values", []):
        if v.get("type") == "URL":
            return v.get("data", {}).get("value"), None
    return None, err or "no address recorded"


def gather_online(reg, sites):
    out = {"fetched": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
           "zenodo": {}, "doi": {}, "live": {}}
    for key, it in reg["items"].items():
        if it.get("doi"):
            concept = it["doi"].rsplit(".", 1)[1]
            versions, err = zenodo_versions(concept)
            out["zenodo"][key] = {"versions": versions, "error": err}
            target, err = doi_target(it["doi"])
            out["doi"][key] = {"target": target, "error": err}
    works, err = orcid_works()
    out["orcid"] = {"works": works, "error": err}
    for name, host in HOSTS.items():
        data, err = fetch(f"https://{host}/versions.json")
        out["live"][name] = {"same": data == reg if data else None, "error": err}
    return out


# ---------------------------------------------------------------- reconciliation

def reconcile(reg, sites, ledger, online):
    pt = publish_text()
    rows = {}
    our_concepts = {it["doi"].lower(): k for k, it in reg["items"].items() if it.get("doi")}
    version_dois = {}
    for key, it in reg["items"].items():
        row = {"name": it["name"], "label": pt.short_label(it), "version": it["version"], "doi": it.get("doi"),
               "type": it["type"], "released": it["released"], "url": it["url"], "notes": [], "todo": [], "ask": []}
        rows[key] = row

        # files
        files = []
        for ref in it.get("pdfs", []):
            got = resolve(ref, sites)
            if got is None:
                row["notes"].append(f"Files not checked: no checkout of {ref.partition(':')[0]}.")
            for p in got or []:
                if p.is_file():
                    files.append({"name": p.name, "path": str(p), "md5": digest(p, "md5"), "sha256": digest(p, "sha256"),
                                  "bytes": p.stat().st_size})
                else:
                    row["todo"].append(f"A registered file is missing: {ref}.")
        row["files"] = files

        # Zenodo
        known = ledger.get("deposits", {}).get(key, [])
        z = (online or {}).get("zenodo", {}).get(key) if it.get("doi") else None
        versions = (z or {}).get("versions")
        row["zenodo_checked"] = bool(versions)
        if not it.get("doi"):
            row["zenodo"] = "no deposit"
            row["todo"].append(f"First Zenodo deposit of {row['label']}. Then put its all-versions DOI in versions.json.")
            row["action"] = "first deposit"
        else:
            if versions:
                for v in versions:
                    version_dois[v["doi"].lower()] = key
                latest = versions[-1]
            elif known:
                latest = dict(known[-1], files=known[-1].get("files", {}))
                row["notes"].append("Zenodo was not reached: this is the last deposit on record in the ledger.")
            else:
                latest = None
                row["notes"].append("Zenodo was not reached" + (f" ({z['error']})" if z and z.get("error") else "")
                                    + " and the ledger has no deposit on record.")
            row["zenodo_latest"] = latest
            row["zenodo_all"] = versions
            reserved = ledger.get("reserved", {}).get(key)
            if latest is None and reserved:
                # A first deposit whose DOI is reserved on a Zenodo draft: nothing is published yet, so it still needs its pack
                row["zenodo"] = f"DOI reserved on draft {reserved.get('draft', '?')}, not published"
                row["action"] = "first deposit"
                row["todo"].append(f"First Zenodo deposit of {row['label']}: the DOI is reserved (draft {reserved.get('draft', '?')}). "
                                   "Upload the pack, then publish with Jay's approval.")
            elif latest is None:
                row["zenodo"], row["action"] = "not checked", "not checked"
            else:
                row["zenodo"] = f"{vnum(latest['version'])} ({latest.get('published', '?')}, record {latest.get('record') or '?'})"
                site_v, zen_v = vkey(it["version"]), vkey(latest["version"])
                if zen_v < site_v:
                    row["action"] = "new version"
                    row["todo"].append(f"New Zenodo version: the site is at {row['label']}, Zenodo holds {vnum(latest['version'])}.")
                elif zen_v > site_v:
                    row["action"] = "site behind"
                    row["ask"].append(f"Zenodo holds {vnum(latest['version'])}, later than the site's {it['version']}. Check versions.json.")
                else:
                    row["action"] = "in step"
                    theirs = set(latest.get("files", {}).values()) - {""}
                    if files and theirs:
                        differ = [f["name"] for f in files if f["md5"] not in theirs]
                        row["files_differ"] = differ
                        if not differ:
                            row["notes"].append(f"All {len(files)} site files are byte-for-byte the files on Zenodo.")
                        else:
                            row["files_note"] = (f"{len(differ)} of {len(files)} site files differ from the files on Zenodo for the same version "
                                                 f"({', '.join(differ[:4])}{'…' if len(differ) > 4 else ''}).")
                    elif not files:
                        row["notes"].append("Deposit files are not kept in the repository, so they were not compared.")
                if versions:
                    if latest["concept_doi"] and latest["concept_doi"].lower() != it["doi"].lower():
                        row["ask"].append(f"Zenodo gives the all-versions DOI as {latest['concept_doi']}, not {it['doi']}.")
                    if latest["title"] not in (it["title"], pt.registered(it["title"])):
                        row["ask"].append(f"Zenodo title differs: “{latest['title']}”.")
                    if not any(c["orcid"].replace("-", "") == ORCID.replace("-", "") for c in latest["creators"]):
                        row["ask"].append("The Zenodo record does not carry the author's ORCID iD.")
                    row["notes"].append(f"Zenodo: {len(versions)} version(s); licence {latest['licence'] or 'not shown'}; type {latest['type'] or 'not shown'}.")

        # text changed after the version was set, or after it went on Zenodo
        same = row.get("zenodo_latest") if row.get("action") == "in step" else None
        when = (same.get("created") or (same.get("published") or "") + "T23:59:59+00:00") if same else None
        t = row["text"] = text_changes(it, key, sites, ledger, when if when and when[0].isdigit() else None)
        if row.get("files_note"):
            row["ask"].append(row["files_note"] + (" The page's words changed too." if t["state"] == "changed"
                              else " The page's words are the same, so the difference is presentation only."))
        if t["state"] == "changed":
            where = f"since {t['since_date']} (commit {t['since']})"
            if row.get("action") in ("new version", "first deposit"):
                row["notes"].append(f"Page text changed {where}: {t['added']} added, {t['removed']} removed (lines). "
                                    "That version is not on Zenodo yet, so the deposit will carry the current text.")
            elif row.get("action") == "not checked":
                row["notes"].append(f"Page text changed {where}: {t['added']} added, {t['removed']} removed (lines). "
                                    "Whether that needs a new version depends on what Zenodo holds, which was not checked.")
            else:
                row["ask"].append(f"Page text changed {where} with no new version number: {t['added']} added, {t['removed']} removed (lines). "
                                  "Read the changes and record a ruling with --reviewed, or release a new version.")

        # DOI resolves
        d = (online or {}).get("doi", {}).get(key)
        if it.get("doi"):
            if d and d.get("target"):
                row["doi_ok"] = "zenodo.org" in d["target"]
                if not row["doi_ok"]:
                    row["ask"].append(f"The DOI opens {d['target']}, not a Zenodo record.")
            else:
                row["doi_ok"] = None

        # where it is cited on the sites
        needles = [x.lower() for x in (it.get("doi"), it["url"]) if x]
        cited = {}
        for name, base in sites.items():
            n = 0
            for p in base.rglob("*.html"):
                if {"node_modules", "vendor", ".git", "templates"} & set(p.relative_to(base).parts):
                    continue
                page = p.read_text(encoding="utf-8", errors="ignore").lower()
                if any(x in page for x in needles):
                    n += 1
            cited[name] = n
        row["cited"] = cited
        if "jayspudvilas" in sites:
            for page in ("cv/index.html", "work/index.html"):
                f = sites["jayspudvilas"] / page
                if f.is_file() and not any(x in f.read_text(encoding="utf-8", errors="ignore").lower() for x in needles):
                    row["notes"].append(f"Not named on jayspudvilas.com/{page.split('/')[0]}/ (by DOI or address).")
                elif f.is_file() and it.get("doi") and needles[0] not in f.read_text(encoding="utf-8", errors="ignore").lower() and page.startswith("work"):
                    row["todo"].append("The Work page on jayspudvilas.com lists this work without its DOI. Add the DOI link.")

        # LinkedIn: entries hold a title and a description only
        mark = hashlib.sha256((it["title"] + "\n" + it["summary"]).encode()).hexdigest()[:16]
        seen = ledger.get("linkedin", {}).get(key)
        row["linkedin_mark"] = mark
        row["linkedin"] = ("checked " + seen["date"]) if seen and seen.get("mark") == mark else (
            "title or description changed since it was checked" if seen else "not on record as checked")

    # ORCID
    orc = (online or {}).get("orcid") or {}
    extra = []
    if orc.get("works") is not None:
        listed = {}
        for w in orc["works"]:
            for d in w["dois"]:
                listed[d] = w
        for key, it in reg["items"].items():
            row = rows[key]
            if not it.get("doi"):
                row["orcid"] = "after the first deposit"
                continue
            w = listed.get(it["doi"].lower())
            if not w:
                row["orcid"] = "missing"
                row["todo"].append("Add this work to ORCID with its all-versions DOI (text in PUBLISHING.md).")
            else:
                row["orcid"] = "listed"
                if w["title"] not in (it["title"], pt.registered(it["title"])):
                    row["orcid"] = "listed, title differs"
                    row["ask"].append(f"ORCID title differs: “{w['title']}”.")
        for d, w in listed.items():
            if "zenodo" in d and d not in our_concepts:
                owner = version_dois.get(d)
                extra.append(f"ORCID lists {d} (“{w['title']}”): "
                             + (f"a single version of {reg['items'][owner]['name']}. It should be the all-versions DOI."
                                if owner else "a Zenodo work that is not in versions.json."))
    else:
        for key, it in reg["items"].items():
            rows[key]["orcid"] = "not checked"

    # sites
    site_checks = {}
    for name, base in sites.items():
        r = run([sys.executable, "scripts/check-versions.py"], base)
        tail = (r.stdout.strip().splitlines() or r.stderr.strip().splitlines() or [""])[-1]
        site_checks[name] = {"ok": r.returncode == 0, "line": tail[:200],
                             "problems": [] if r.returncode == 0 else r.stderr.strip().splitlines()[:8],
                             "same_register": load(base / "versions.json") == reg,
                             "live": ((online or {}).get("live", {}).get(name) or {}).get("same")}
    return rows, extra, site_checks


# ---------------------------------------------------------------- report

def report(reg, rows, extra, site_checks, online, problems, mode):
    out = [f"# Publication reconciliation, {TODAY} ({mode})", ""]
    if not online:
        out += ["Zenodo, ORCID, DOIs and the live sites were **not checked** (offline). Deposit facts come from the ledger.", ""]
    else:
        reached = sum(1 for r in rows.values() if r.get("zenodo_checked"))
        out += [f"Public records read {online['fetched']}: Zenodo answered for {reached} of "
                f"{sum(1 for r in rows.values() if r['doi'])} works; ORCID "
                f"{'answered' if (online.get('orcid') or {}).get('works') is not None else 'did not answer'}.", ""]
    for p in problems:
        out.append(f"- **Not checked:** {p}")
    out += ["", "| Work | Site | Zenodo | Next step | DOI opens | ORCID | LinkedIn |", "|---|---|---|---|---|---|---|"]
    step = {"first deposit": "First deposit", "new version": "New version", "in step": "None", "site behind": "Check",
            "not checked": "Not checked"}
    for key, r in rows.items():
        doi_ok = {True: "Yes", False: "No", None: "Not checked"}[r.get("doi_ok")] if r["doi"] else "No DOI yet"
        nxt = step.get(r.get("action"), "")
        if r["ask"] and nxt == "None":
            nxt = "Needs a ruling"
        out.append(f"| {r['name']} | {r['label']} | {r.get('zenodo', '')} | {nxt} | {doi_ok} | {r.get('orcid', '')} | {r['linkedin']} |")
    out += ["", "## Sites", ""]
    for name, c in site_checks.items():
        live = {True: "live copy of versions.json matches", False: "live copy of versions.json differs (not deployed yet?)",
                None: "live copy not checked"}[c["live"]]
        out.append(f"- **{HOSTS[name]}**: version check {'passes' if c['ok'] else 'FAILS'}; "
                   f"versions.json {'matches' if c['same_register'] else 'DIFFERS from'} the master; {live}.")
        out += [f"  - {p}" for p in c["problems"]]
    for heading, field in (("To do", "todo"), ("Needs Jay's ruling", "ask"), ("Notes", "notes")):
        lines = [f"- **{r['name']}**: {x}" for r in rows.values() for x in r[field]]
        if field == "ask":
            lines += [f"- {x}" for x in extra]
        if lines:
            out += ["", f"## {heading}", ""] + lines
    out += ["", "## By hand, in the browser", "",
            "- Zenodo deposits, ORCID edits and LinkedIn edits. This script never makes them.",
            "- LinkedIn has no public record to read. After checking an entry there, record it with "
            "`--apply --linkedin-checked ITEM`.", ""]
    return "\n".join(out)


# ---------------------------------------------------------------- apply

def build_pack(key, it, row, sites, ledger, dest, pt):
    """An upload folder: the files named the way the Zenodo record names them, README.txt, MANIFEST.txt."""
    rule = ledger.get("packs", {}).get(key, {})
    folder = dest / f"{it['name']} {pt.short_label(it)}"
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    manifest = []
    for f in row["files"]:
        src = Path(f["path"])
        name = rule.get("rename", "{name}").format(name=src.name, stem=src.stem, STEM=src.stem.upper(), version=it["version"])
        shutil.copyfile(src, folder / name)
        manifest.append(f"{f['md5']}  {f['sha256']}  {name}")
    template = ROOT / "release" / "readme" / f"{key}.txt"
    made = []
    if template.is_file():
        changes = ROOT / "release" / "changes" / f"{key}.md"
        body = ""
        if changes.is_file():
            m = re.search(rf"^## {re.escape(pt.short_label(it))}\s*\n(.*?)(?=^## |\Z)", changes.read_text(encoding="utf-8"), re.S | re.M)
            body = m.group(1).strip() if m else ""
        if not body:
            made.append(f"release/changes/{key}.md has no section for {pt.short_label(it)}: the README has no 'what changed' text.")
        site = it["home"].partition(":")[0]
        commit = (git(sites[site], "rev-parse", "--short", "HEAD") or "").strip() if site in sites else ""
        plain = lambda s: html.unescape(re.sub(r"<[^>]+>", "", s))
        when = datetime.date.today()
        text = template.read_text(encoding="utf-8")
        for token, value in {"label": pt.short_label(it), "LABEL": pt.short_label(it).upper(),
                             "date": f"{when.day} {when.strftime('%B %Y')}", "commit": commit, "changes": body,
                             "count": str(len(row["files"])), "aglc": plain(pt.aglc(it)), "apa": plain(pt.apa(it))}.items():
            text = text.replace("{{" + token + "}}", value)
        left = re.findall(r"\{\{\w+\}\}", text)
        if left:
            made.append(f"release/readme/{key}.txt has unknown tokens: {', '.join(sorted(set(left)))}.")
        (folder / "README.txt").write_text(text, encoding="utf-8")
    (folder / "MANIFEST.txt").write_text(
        "Not for upload. md5, sha256 and name of each file in this pack, to compare with the Zenodo record.\n\n"
        + "\n".join(manifest) + "\n", encoding="utf-8")
    return folder, made


def apply(reg, rows, sites, ledger, online, args, pt):
    """Returns what changed for good (recorded in the ledger) and the packs built (rebuilt every run)."""
    done, packs = [], []
    master = (ROOT / "versions.json").read_bytes()
    for name, base in sites.items():
        if name != "glasscase" and (base / "versions.json").read_bytes() != master:
            (base / "versions.json").write_bytes(master)
            done.append(f"Copied versions.json to {name}.")
    for name, base in sites.items():
        before = git(base, "status", "--porcelain") or ""
        r = run([sys.executable, "scripts/publish-text.py", "--write"], base)
        after = git(base, "status", "--porcelain") or ""
        if r.returncode:
            done.append(f"publish-text.py failed on {name}: {(r.stderr or r.stdout).strip()[:200]}")
        elif before != after:
            done.append(f"Rewrote generated citations and version labels on {name}.")
    dest = Path(args.packs).resolve() if args.packs else ROOT.parent / "release-packs"
    for key, row in rows.items():
        if row.get("action") in ("first deposit", "new version") and row["files"]:
            folder, warnings = build_pack(key, reg["items"][key], row, sites, ledger, dest, pt)
            packs.append(f"{folder} ({len(row['files'])} files)")
            packs += warnings
    # ledger: what Zenodo shows now
    for key, row in rows.items():
        have = {d.get("record") for d in ledger.setdefault("deposits", {}).setdefault(key, []) if not d.get("source")}
        for v in row.get("zenodo_all") or []:
            if v["record"] not in have:
                # an entry made by hand for this version gives way to what Zenodo shows
                ledger["deposits"][key] = [d for d in ledger["deposits"][key]
                                           if not (d.get("source") and vnum(d["version"]) == vnum(v["version"]))]
                ledger["deposits"][key].append({k: v[k] for k in ("version", "record", "published", "files")} | {"seen": TODAY})
                done.append(f"Ledger: recorded {row['name']} {vnum(v['version'])} (Zenodo record {v['record']}).")
        if not ledger["deposits"][key]:
            del ledger["deposits"][key]
    for spec in args.reviewed or []:
        key, _, rest = spec.partition("=")
        verdict, _, note = rest.partition(":")
        if key not in rows or verdict not in ("presentation", "substantive"):
            sys.exit(f"--reviewed {spec}: use ITEM=presentation[:NOTE] or ITEM=substantive[:NOTE] with an item from versions.json.")
        site = reg["items"][key]["home"].partition(":")[0]
        head = (git(sites[site], "rev-parse", "HEAD") or "").strip()
        entry = {"version": reg["items"][key]["version"], "through": head, "date": TODAY, "verdict": verdict, "note": note}
        if ledger.setdefault("reviews", {}).get(key) != entry:
            ledger["reviews"][key] = entry
            done.append(f"Ledger: {rows[key]['name']} text changes up to {head[:7]} recorded as {verdict}.")
    if args.linkedin_checked:
        keys = list(rows) if args.linkedin_checked == "all" else args.linkedin_checked.split(",")
        for key in keys:
            if key not in rows:
                sys.exit(f"--linkedin-checked: {key} is not an item in versions.json.")
            entry = {"mark": rows[key]["linkedin_mark"], "date": TODAY}
            if (ledger.setdefault("linkedin", {}).get(key) or {}).get("mark") != entry["mark"]:
                ledger["linkedin"][key] = entry
                done.append(f"Ledger: LinkedIn entry for {rows[key]['name']} recorded as checked.")
    if done:
        ledger.setdefault("runs", []).append({"date": TODAY, "online": bool(online), "done": done})
        LEDGER.parent.mkdir(exist_ok=True)
        LEDGER.write_text(json.dumps(ledger, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return done, packs


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--apply", action="store_true")
    ap.add_argument("--site", action="append", default=[])
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--online-from")
    ap.add_argument("--report")
    ap.add_argument("--json")
    ap.add_argument("--packs")
    ap.add_argument("--reviewed", action="append")
    ap.add_argument("--linkedin-checked")
    args = ap.parse_args()

    reg = load(ROOT / "versions.json")
    ledger = load(LEDGER) if LEDGER.is_file() else {}
    sites, problems = find_sites(dict(s.split("=", 1) for s in args.site))
    if args.apply and problems:
        sys.exit("\n".join(problems) + "\n--apply needs all three sites.")
    if args.offline:
        online = None
    elif args.online_from:
        online = load(args.online_from).get("online")
    else:
        online = gather_online(reg, sites)
    rows, extra, site_checks = reconcile(reg, sites, ledger, online)
    done, packs = apply(reg, rows, sites, ledger, online, args, publish_text()) if args.apply else ([], [])
    if done:   # what was just changed can change the picture
        rows, extra, site_checks = reconcile(reg, sites, load(LEDGER), online)
    text = report(reg, rows, extra, site_checks, online, problems, "apply" if args.apply else "dry run")
    if args.apply:
        text += "\n## Changed in this run\n\n" + ("\n".join(f"- {d}" for d in done) if done else "- Nothing needed changing.") + "\n"
        if packs:
            text += "\n## Upload packs (rebuilt every run)\n\n" + "\n".join(f"- {p}" for p in packs) + "\n"
    print(text)
    if args.report:
        Path(args.report).write_text(text, encoding="utf-8")
    if args.json:
        Path(args.json).write_text(json.dumps({"date": TODAY, "online": online, "rows": rows, "extra": extra,
                                               "sites": site_checks, "done": done, "packs": packs}, indent=1, default=str), encoding="utf-8")
    bad = [n for n, c in site_checks.items() if not c["ok"] or not c["same_register"]]
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
