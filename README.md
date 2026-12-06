# GlassCase®

**Making Integrity Visible.**

GlassCase is an Australian civic-tech lab building open tools that map administrative and legal pathways — including the Consideration Matrix, Redaction Taxonomy and Institutional Stress Mapper. This repository contains the source for [glasscase.org](https://glasscase.org).

## What's here

- `index.html` — Homepage
- `consideration-matrix.html`, `redaction-taxonomy.html`, `redaction-logic-visualiser.html`, `stress-mapper.html`, `stress-mapper-methodology.html` — Open tools and the Stress Mapper's methodology note
- `tools.html`, `findings.html`, `submissions.html`, `commentary.html` — Index pages
- `/articles/`, `/commentary/` — Articles and commentary
- `/position/` — The position paper, with its light and dark PDFs
- `/templates/`, `template.html` — Reusable templates
- `*.pdf` — Regulatory submissions
- `/css/`, `/js/` — Stylesheets and scripts
- `/fonts/`, `/vendor/` — Self-hosted fonts and vendored libraries (React, Babel)
- `/badges/`, `/new-logos/` — DOI badges and the GlassCase mark
- `/scripts/` — Build and check scripts (see WORKFLOW.md)
- `versions.json` — Current versions and DOIs (see below)
- `legal.html` — Use, Privacy & Legal
- `corrections.html` — Corrections policy and dated list of corrections
- `glossary.html` — Glossary of terms and abbreviations
- `404.html`, `sitemap.xml`, `robots.txt`, `_layouts/` — Site infrastructure
- `WORKFLOW.md` — Internal build notes

## Versions and DOIs

`versions.json` lists the current version and Zenodo DOI of every GlassCase and LightKey tool, paper and pathway. The master copy is [glasscase.org/versions.json](https://glasscase.org/versions.json), and each of the three sites keeps an identical copy. `python3 scripts/check-versions.py` checks every page, PDF and DOI on the site against it. Every DOI on the site is the Zenodo "all versions" DOI, which always opens the latest deposit.

## License

Code: MIT (see [LICENSE](LICENSE)). Content: CC BY 4.0 (see [LICENSE-CONTENT.md](LICENSE-CONTENT.md)).

Individual tools and papers may carry their own DOIs — cite the specific work where one is provided.

## Author

Jay Spudvilas (Jayden Spudvilas-Powell) — ORCID [0009-0000-0945-0380](https://orcid.org/0009-0000-0945-0380)

GlassCase® is a registered trade mark of Jayden Spudvilas-Powell (Australian trade mark no. 2622499).
