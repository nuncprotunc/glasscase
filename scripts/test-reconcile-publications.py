#!/usr/bin/env python3
"""Test reconcile-publications.py against made-up public records, with no network.

It swaps the script's fetch() for canned answers shaped like Zenodo's, ORCID's and doi.org's, then
checks that each situation is reported: a version to deposit, a first deposit, files that match,
files that differ, a work missing from ORCID, and a single version's DOI listed on ORCID.

Usage: python3 scripts/test-reconcile-publications.py [--site lightkey=DIR --site jayspudvilas=DIR]
"""
import importlib.util
import json
import sys
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("rp", ROOT / "scripts" / "reconcile-publications.py")
rp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rp)

given = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a and not a.startswith("--"))
for i, a in enumerate(sys.argv):
    if a == "--site":
        k, v = sys.argv[i + 1].split("=", 1)
        given[k] = v
sites, problems = rp.find_sites(given)
if problems:
    sys.exit("\n".join(problems))
reg = rp.load(ROOT / "versions.json")
items = reg["items"]


def local_md5s(key):
    out = {}
    for ref in items[key].get("pdfs", []):
        for p in rp.resolve(ref, sites) or []:
            out[p.name] = rp.digest(p, "md5")
    return out


def record(key, rid, version, date, files, title=None, orcid=rp.ORCID):
    return {"id": rid, "conceptdoi": items[key]["doi"], "doi": f"10.5281/zenodo.{rid}", "created": date + "T02:00:00+00:00",
            "metadata": {"title": title or rp.publish_text().registered(items[key]["title"]), "version": version,
                         "publication_date": date, "creators": [{"name": "Spudvilas-Powell, Jayden", "orcid": orcid}],
                         "license": {"id": "cc-by-4.0"}, "resource_type": {"type": "publication", "subtype": "other"}},
            "files": [{"key": n, "checksum": "md5:" + m} for n, m in files.items()]}


# Two first deposits, whatever versions.json holds today: one work with no DOI yet,
# and one whose DOI is reserved on a Zenodo draft with nothing published
items["data-breach"].pop("doi", None)
items["privacy-complaint"]["doi"] = "10.5281/zenodo.777"
RESERVED = {"reserved": {"privacy-complaint": {"draft": "778"}}}

# One situation for each work that has a DOI
CASES = {
    "foi-request": [record("foi-request", 111, "Alpha 0.2.1", "2026-12-08", {"x.pdf": "0" * 32})],              # behind the site
    # same files, at the end of a history three pages long: the current version is only found if every page is read
    "challenging-foi": [record("challenging-foi", 1000 + n, f"Alpha 0.0.{n}", f"2025-{1 + n // 28:02d}-{1 + n % 28:02d}", {"old.pdf": "2" * 32})
                        for n in range(59)]
                       + [record("challenging-foi", 222, "Alpha " + items["challenging-foi"]["version"], "2026-12-21",
                                 local_md5s("challenging-foi"))],
    "going-to-tribunal": [record("going-to-tribunal", 333, items["going-to-tribunal"]["version"], "2026-12-21",
                                 {"a.pdf": "1" * 32})],                                                        # same version, other files
    "stress-mapper": [record("stress-mapper", 444, "v9.9", "2026-12-01", {})],                                 # ahead of the site
    "consideration-matrix": [record("consideration-matrix", 555, "v" + items["consideration-matrix"]["version"], "2026-12-06",
                                    {}, title="Another title", orcid="")],                                     # title and ORCID differ
}


def fake_fetch(url, accept="application/json"):
    if "zenodo.org/api/records?q=" in url:
        concept = url.split(":", 2)[2].split("&")[0]
        if concept == "777":
            return {"hits": {"hits": []}}, None                          # reserved, nothing published
        asked = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
        size, page = int(asked.get("size", ["25"])[0]), int(asked.get("page", ["1"])[0])
        if size > 25:
            return None, "HTTPError: BAD REQUEST"                         # as Zenodo answers without a sign-in
        for key, recs in CASES.items():
            if items[key]["doi"].endswith("." + concept):
                if concept == BROKEN and page > 1:
                    return None, "URLError: timed out"                    # Zenodo stops answering part-way
                newest = sorted(recs, key=lambda r: r["metadata"]["publication_date"], reverse=True)
                return {"hits": {"hits": newest[(page - 1) * size: page * size], "total": len(recs)}}, None
        key = next(k for k, it in items.items() if it.get("doi", "").endswith("." + concept))
        return {"hits": {"hits": [record(key, 900, "v" + items[key]["version"], "2026-12-06", local_md5s(key))]}}, None
    if "pub.orcid.org" in url:
        groups = []
        for key, it in items.items():
            if it.get("doi") and key != "redaction-taxonomy":            # one work is missing from ORCID
                groups.append({"external-ids": {"external-id": [{"external-id-type": "doi", "external-id-value": it["doi"]}]},
                               "work-summary": [{"title": {"title": {"value": it["title"]}}, "type": "report"}]})
        groups.append({"external-ids": {"external-id": [{"external-id-type": "doi", "external-id-value": "10.5281/zenodo.111"}]},
                       "work-summary": [{"title": {"title": {"value": "A single version"}}, "type": "report"}]})
        return {"group": groups}, None
    if url.endswith("/api/records/777"):
        return None, "404"
    if "doi.org/api/handles" in url:
        return {"values": [{"type": "URL", "data": {"value": "https://zenodo.org/records/1"}}]}, None
    if url.endswith("/versions.json"):
        return reg, None
    return None, "not expected in the test: " + url


BROKEN = None
rp.fetch = fake_fetch
online = rp.gather_online(reg, sites)
# A history of 30 versions where Zenodo answers the first page and then stops: an error, never a short list
BROKEN = "424242"
CASES["redaction-taxonomy"] = [record("redaction-taxonomy", 2000 + n, f"v0.{n}", f"2025-{1 + n // 28:02d}-{1 + n % 28:02d}", {}) for n in range(30)]
real_doi = items["redaction-taxonomy"]["doi"]
items["redaction-taxonomy"]["doi"] = "10.5281/zenodo." + BROKEN
part, part_err = rp.zenodo_versions(BROKEN)
items["redaction-taxonomy"]["doi"] = real_doi
del CASES["redaction-taxonomy"]
BROKEN = None
rows, extra, checks = rp.reconcile(reg, sites, RESERVED, online)
text = rp.report(reg, rows, extra, checks, online, [], "test")

expect = [
    (rows["foi-request"]["action"] == "new version", "a version behind on Zenodo is a new version to deposit"),
    (rows["challenging-foi"]["action"] == "in step" and not rows["challenging-foi"].get("files_differ"), "identical files are reported as identical"),
    (rows["going-to-tribunal"].get("files_differ"), "files that differ for the same version are reported"),
    (any("differ from the files on Zenodo" in a for a in rows["going-to-tribunal"]["ask"]), "and that needs a ruling"),
    (rows["stress-mapper"]["action"] == "site behind", "Zenodo ahead of the site is flagged"),
    (any("title differs" in a for a in rows["consideration-matrix"]["ask"]), "a different Zenodo title is flagged"),
    (any("ORCID iD" in a for a in rows["consideration-matrix"]["ask"]), "a record without the ORCID iD is flagged"),
    (rows["data-breach"]["action"] == "first deposit", "a work with no DOI needs a first deposit"),
    (rows["privacy-complaint"]["action"] == "first deposit" and "reserved" in rows["privacy-complaint"]["zenodo"],
     "a reserved DOI with nothing published is still a first deposit"),
    (rows["redaction-taxonomy"]["orcid"] == "missing", "a work missing from ORCID is reported"),
    (any("10.5281/zenodo.111" in e and "all-versions" in e for e in extra), "a single version's DOI on ORCID is reported"),
    (all(r.get("doi_ok") for r in rows.values() if r["doi"]), "DOIs that open Zenodo pass"),
    ("| Making an FOI Request |" in text and "New version" in text, "the report has the table"),
    (len(online["zenodo"]["challenging-foi"]["versions"] or []) == 60, "a history longer than one page is read in full (60 versions over 3 pages)"),
    (part is None and "page 2" in (part_err or ""), "a page that fails part-way is an error, not a short list"),
]
# The footer of a work's page: only the copyright line's last year is evened out. A work's own
# disclaimer and licence live there too, and a change to either must still be reported.
FOOT = ("<html><body><nav>Menu</nav><main><h1>A work</h1><p>Its words.</p></main><footer>"
        "<span>{copy} Jay Spudvilas. Built in Australia.</span>"
        "<a href='https://creativecommons.org/licenses/by/4.0/'><span>{licence}</span></a>"
        "<p><strong>Notice:</strong> {notice}</p></footer></body></html>")


def foot(copy="© 2025–2026", licence="CC BY 4.0", notice="This is a diagnostic tool. It is not legal advice."):
    return rp.visible(FOOT.format(copy=copy, licence=licence, notice=notice))


expect += [
    (foot(copy="© 2025–2027") == foot(), "a new copyright end year alone is not a change"),
    (foot(copy="&copy; 2025&ndash;2027") == foot(), "nor is it when the page writes the sign and the dash as codes"),
    (rp.visible("<body><p>© 2026 Jay</p></body>") == rp.visible("<body><p>© 2026–2027 Jay</p></body>"), "a single year that becomes a range reads the same"),
    (foot(copy="© 2024–2026") != foot(), "a changed copyright start year is a change"),
    (foot(notice="This tool gives legal advice.") != foot(), "a changed disclaimer in the footer is a change"),
    (foot(notice="") != foot(), "a disclaimer emptied out of the footer is a change"),
    (foot(licence="CC BY-NC 4.0") != foot(), "a changed licence in the footer is a change"),
    (rp.visible(FOOT.format(copy="© 2025–2026", licence="CC BY 4.0", notice="x").replace("Jay Spudvilas", "Someone Else")) != foot(notice="x"), "a changed name on the copyright line is a change"),
    (any("Notice:" in line for line in foot()) and any("CC BY 4.0" in line for line in foot()), "the footer's disclaimer and licence are read, not left out"),
]
failed = [what for ok, what in expect if not ok]
for ok, what in expect:
    print(("ok    " if ok else "FAIL  ") + what)
if failed:
    sys.exit(f"\n{len(failed)} of {len(expect)} failed.")
print(f"\nReconciliation test passed: {len(expect)} situations.")
