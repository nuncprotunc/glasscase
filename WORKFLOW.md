# Workflow

## Commit + push after each change

Default rule for this repo: whenever a change is made, commit and push immediately (unless you explicitly request batching, or push is blocked by authentication).

### Steps

1. `git status`
2. `git add <files>`
3. `git commit -m "<message>"`
4. `git push`

### Notes

- If `git push` fails due to GitHub authentication, resolve auth (SSH recommended, or HTTPS token) and retry.
- Keep commits small and scoped to the change just made.
- `/Users/jsp-16/github-projects/private` is the canonical private workspace for JD/private material.
- Do not move/copy private study content into this repo unless explicitly requested.

## Who is the author of a commit (24 December 2026)

Jay is the author of this project. Git keeps two names on every commit and they mean different things.

- **Author:** `Jayden Spudvilas-Powell <jay@glasscase.org>`, on every commit, including those an AI tool makes at Jay's direction.
- **Committer:** whoever pushed it. When Claude pushes, leave the workspace's own name and signature here, so GitHub can still verify the commit.
- **Last line of the message:** `Assisted-by: Claude (Anthropic)`, or the name of the tool that helped. Never `Co-Authored-By` for a tool and never a link to a session.

In a fresh copy, set it once: `git config author.name "Jayden Spudvilas-Powell"` and `git config author.email jay@glasscase.org`. `.claude/settings.json` sets the same names for Claude sessions that read it.

`scripts/check-authors.py` fails a pull request if a new commit breaks this rule. The daily and weekly jobs (Law watch, Link watch, Search watch) keep their own names.

Commits from before this rule keep the names they have. Do not rewrite the history: corrections entries and files on Zenodo point to exact commits, and pull request pages would still show the old names.

## A check must never pass by hiding its failure (22 December 2026)

**Standing rule (Jay, 22 December 2026).** From 10 to 22 December 2026 the job that sends the sitemap to Google showed a green tick 45 times on three sites. Google had refused every one. The job had been told to treat the refusal as a warning, and nobody went back to it.

- **A refusal is a failure.** A job goes red when the thing it exists to do did not happen. Never turn an error into a warning to clear a red tick: fix the cause, or leave it red.
- **Prove the result, not the setup.** Where the other side keeps a record, read it before and after: the record has to change because of what was just done. A recent time is not proof, because it could belong to an earlier run (GPT found this hole in the first version of the fix, 22 December 2026). `scripts/submit-sitemap.py` compares Google's record from just before the submission with the one after it, on Google's own clock. A file that exists, or a job that ran, is not proof.
- **An early finish needs its reason.** `scripts/check-jobs.py` fails on `exit 0`, `|| true`, `continue-on-error`, `set +e` and `::warning` in a workflow unless the line above says `# may pass:` and why. It runs on every pull request.
- **Test the refusals.** `scripts/test-submit-sitemap.py` tries every kind of answer Google can give. A new job that talks to an outside service gets the same.
- **A check that needs history gets history.** `scripts/check-dates.py` compares pages with their past versions, so it stops if the copy it is given has only the latest commit, or if a git command fails. An empty answer is never read as "nothing changed". Any job that runs it sets `fetch-depth: 0`.
- **Save what is proved, separately from what is not.** `scripts/save-law-watch.py` saves the day's readings and lights first, in a commit of their own, and only if nothing else on the pages has changed. `scripts/test-save-law-watch.py` tests both.
- **The law watch keeps five results apart:** read, changed, not read, checked by hand and overdue. A reading that worked is saved whatever else fails. A failed reading never moves the date of the last good one. A failed reading or a changed law opens the issue "Law watch: needs a person" the same day, long before the seven days after which the light turns amber. The light is never green when nobody can confirm it, including when the file of readings cannot be loaded. `scripts/test-law-watch.py` and `scripts/test-law-light.js` test all of this.
- **A promise in a notice needs a test of what happens.** From 21 to 22 December 2026 the notices said the page-not-found page does not pass its address on. On GlassCase and jayspudvilas.com it did, because the instruction in the page was the ordinary one. `scripts/check-404.js` opens missing addresses in a real browser and reads the headers that go out, including after a click on Home. It runs on every pull request. After any change to `404.html` is live, run it on the live site too: `node scripts/check-404.js https://...`. The instruction comes first in the head, before anything loads. It cannot be sent as a response header for missing addresses only: the hosting sets headers by address, not by result.
- **Analytics gets as little as it can.** `js/consent-gate.js` gives Google each page's address with nothing after it, and only the name of the website a visitor came from. `scripts/check-analytics.js` loads the site with Google's real script, stops every transmission before it leaves and reads it. It covers analytics accepted, declined, not decided and accepted later; a missing address followed by Home, a footer link, another website, Back, Forward and Reload; and real pages opened with something private in the address. It fails if a made-up secret appears anywhere. Run it on the live site after any change to analytics or to `404.html`. Test with made-up secrets only.
- **The search watch.** Every Tuesday `.github/workflows/search-watch.yml` (in this repository, for all three sites) reads Google's own record of each sitemap and of every address in it, opens each of those addresses on the live site, and saves what it found in `search-status.json` with each change dated. **Red, fix now:** Google cannot be read, a sitemap is missing, refused or has errors, a home page is not on Google, an address in a sitemap does not open normally, gives no answer or does not read like a page, a page in a sitemap tells search engines to leave it out ("noindex" in its code, in its headers or in Google's own `indexingState` field, or another page named as its main address), a live `robots.txt` keeps Google off part of a site, or the daily law watch has stopped. **Look into it:** an important page that was on Google is not now, or Google has not read a sitemap for two weeks after it was sent. **Record only:** a new page waiting to be listed. Red and "look into it" open the issue "Search watch: needs a person". Google's record can run days behind, so check in Search Console before acting on a page. Searches and clicks are not kept there, because this repository is public. Ask Google to index a page once, by hand, and record it: asking again does not move it up.
- **Say what is known.** The sitemap job reports accepted, confirmed, pending and processed, and never one as another. After that, a page can be crawled, indexed and shown in searches: three more things, each with its own evidence. Report the one that was checked.
- **A step only a person can do is not done until it is done.** Say so plainly at the time, and keep it on the open list.

## Every content change is a design change

**Standing rule (Jay, 21 December 2026):** Every content change is potentially a design change. Whenever text is added, removed or materially altered, inspect the complete affected section in its rendered context at desktop and mobile widths. Reconsider its composition, hierarchy, spacing and relationship to neighbouring elements before accepting the change.

- **Look at the section, not the sentence.** After any change of words, open the page at about 1280px and 390px, in both themes, and look at the whole section the words sit in, and the ones above and below it.
- **Ask whether it still reads as one composition.** Is the main thing to do the most prominent? Is supplementary text set apart from it? Has anything been left stranded, squeezed or floating?
- **Redesign when the content has outgrown the layout.** Do not append.
- **Run the checks, then look again.** The checks (`node scripts/check-fit.js`, `node scripts/check-spacing.js` and the others) find candidates. They do not judge whether a section looks composed: a person still looks.
- **Leave breathing space.** Text never sits within 10px of a line that separates it from the next block (a heading may sit 6px above its own underline). A box (a note, a callout, a card) keeps 11px clear of what is around it, or 8px under the heading that introduces it. A set of choices (the state picker, view buttons) keeps 24px clear of the text above it, unless that text is its own question. Two items never share a box with only a bare `<br>` between them: give each its own line block or paragraph. `node scripts/check-spacing.js` fails on each of these at 390, 768 and 1280px, with every fold open and every state chosen. Mark a deliberate exception with `data-spacing-ok` (a paper-form grid, the tags under a display title) and say why in the commit. Added 21 December 2026, after Jay found text crowding a table rule, two items jammed into one box and the state picker crowding the notes above it.
- **Every page people act on ends the same way, and shows its currency at the top.** Under the title: the DOI and the day the page was checked (LightKey: `Checked …` beside the DOI; GlassCase: version, DOI and `Checked …` or `Updated …`). At the end: the version history (what changed in each version, in a fold), then the last updated date, how to cite it and the licence or ORCID, then how to tell us something is wrong. When a new pathway or tool is added, copy this top and end from an existing one. Added 21 December 2026, after Jay found the endings of the pathways did not match.
- **The law-watch light.** Pages listed in `currency.json` show, beside their checked date, whether a law they rely on has a newer version (`scripts/law-watch.py`; the job `.github/workflows/law-watch.yml` reads the registers each day and commits `law-status.json` and any page whose light changed). Green never means accurate: only that no watched law has changed. When a page is checked again, change its checked date and run `python3 scripts/law-watch.py --write`. When a reading finds a page wrong, add an issue to `currency.json` (the page turns red) and remove it when the fix is live. Do not try to get round a register that turns automated readers away (NSW and the ACT do): those places show the date with no light. Added 21 December 2026.
- **Punctuation after a no-wrap run goes inside it.** A phone number, or a link or phrase set not to wrap, keeps its comma or full stop with it: `<span class="nb"><a href="/corrections">All corrections</a>.</span>`. Left outside, the mark can start the next line, because the site lets a long word break anywhere. `node scripts/check-fit.js` fails on it.

## The main part comes first (22 December 2026)

**Standing rule (Jay, 22 December 2026):** Every page gets a reader to its main part quickly on a phone. The main part is what the page is for: the worksheet, the first step, the search box, the list, the essay. The aim is within **one phone screen** (390 × 844px). The limit is **one and a half**. It applies to every new page and every change that adds something above the main part. Added after Jay found the Consideration Matrix worksheet seven phone screens down, under 743 words.

- **Name the main part before laying the page out.** Add the page to `page-order.json` with `main` (how to find that part) and `what` (its name in plain words). If the main part is hard to name, the page is trying to do too much.
- **Only four things may come before it:** the title, a sentence or two on what the page is, a warning the reader needs before they act (a deadline, a cost, a risk), and a choice that changes what they see (such as the state picker). Keep each one short.
- **Everything else comes after it:** how it was made, who made it, definitions, policy, limits, sources, related pages and version history. If it has to be near the top, fold it or link to it.
- **Order it in the page, never with CSS.** `order`, `row-reverse` and absolute positioning move what people see but not what a keyboard or screen reader follows. Three LightKey pathways did this: on a phone, Tab went to step 7 and then jumped about 1,400px back up (WCAG 1.3.2 and 2.4.3, both Level A).
- **Never bury a warning to win a number.** A deadline someone could miss stays above the steps, even if the steps start lower.
- **An exception needs a reason.** A page that cannot meet the limit gets its own `max` and a `why` in `page-order.json`. Move, fold or shorten first. Never raise a limit just to make the check pass.
- **Check it:** `node scripts/check-depth.js` measures every page in the sitemap and fails if one is over its limit, is missing from `page-order.json`, or jumps back up for a keyboard. `--list` prints every figure: run it before and after a change of order and put both in the pull request. It also runs on GitHub on every pull request. It measures distance, not whether the right thing comes first: a person judges that.

## Paper is light, and printing leaves the screen alone (30 December 2026)

- **Rule:** a page prints the same from the dark theme as from the light one, and nothing switches the theme while a page prints (the browser redraws the page behind the print dialog, so the reader sees it change).
- **How:** dark is this site's default and light is the override, so every rule written for the light theme has a copy for paper straight after it, marked `/* paper:light */`. A rule for the dark theme only sits inside `@media screen`. `python3 scripts/paper-light.py --write` adds whatever is missing, in the stylesheets and in each page's own styles. It changes nothing on the screen.
- **Why:** until this date a page printed from the dark theme kept dark-theme colours wherever a rule had been written for light only: links in pale blue, thin rules almost white, the Redaction Taxonomy's "Illustrative example" label invisible and its codes pale.
- **Check it:** `python3 scripts/paper-light.py --check` fails if a light rule has no copy for paper. `node scripts/check-print-theme.js` opens every page in a browser, starts printing, and fails if the screen changes or if paper differs between the two themes. GitHub runs both on every pull request.
- **Not covered:** the Redaction Logic Visualiser sets its colours in its script, so it still prints pale from the dark theme, on its own page and inside the Redaction Taxonomy page. Moving its colours into the stylesheet would fix it. The check runs in Chromium and cannot see Safari.

## One order everywhere (22 December 2026)

Every menu, footer and list of guides or tools follows `site-order.json`. The three sites hold the same copy.

- **What it covers.** The header menu; the footer's columns; the three-sites strip; the page-not-found page's list; the backup menu for a browser without JavaScript; cards and lists of guides or tools; the list that search engines read; jump menus; the numbered parts of the legal notice; and lists that run by date (newest first). The same page has the same name in all of them (WCAG 3.2.3 and 3.2.4).
- **LightKey's guides go by topic:** freedom of information, then privacy, then the tribunal guide, because both topics can lead to it. A new guide joins its topic. It does not go at the end because it is new.
- **To add, rename or move something,** change `site-order.json` first, copy it to the other two sites, then fix what `python3 scripts/check-order.py` lists. It fails on every pull request until the pages agree, and it fails if a guide exists that no list shows.
- **Every page keeps a backup menu** inside the empty header: `<noscript><nav class="nav-fallback" aria-label="Site links">` with Home, the header's pages, Glossary, Corrections, Use, Privacy & Legal and the sister sites. `js/components.js` replaces it with the full header.
- **Sentences are left alone.** A list in its own order for a reason, such as the steps of a process, is named with that reason under `own_order`.
- **Never loosen the check to get past it.** `scripts/test-check-order.py` breaks each rule on purpose and proves that the check notices. If a rule is wrong, change `site-order.json` and say why.

Once a week the search watch on GlassCase compares the three sites' copies of `site-order.json`, `versions.json` and `shared-text.json`, and fails if they differ.

## Consistency for new pages and elements

Every new page or element reuses what the site already has, so the sites look and behave the same everywhere.

- Start a new page from an existing page of the same kind. Keep the shared header and footer from `js/components.js`, the fonts, and `css/style.css` with the same `?v=` as the other pages.
- Use the shared components in `css/style.css` instead of page-only styles: buttons are `.btn` with `.btn-primary` or `.btn-secondary`; pills, tags and status labels are `.pill` (the same look as `.pill-primary`) or `.chip`.
- Never centre pill text by nudging padding or line-height. The "Pill labels: optical centring" part of `css/style.css` (section 9) trims every pill label to its cap height and centres it. If a page really needs a new pill class, add it there.
- Use regular same-tab links within and between jayspudvilas.com, glasscase.org and lightkey.org. Keep email, phone and download links native. For a link to another website, use `target="_blank" rel="noopener noreferrer" aria-describedby="new-tab-note" title="Opens in a new tab."`. The WCAG badge in the footer is the one exception: it links to W3C's explanation in the same tab, so no arrow sits beside the logo. Each page keeps one hidden `<span id="new-tab-note" hidden>Opens in a new tab.</span>`, and `css/new-tab.css` draws the arrow from `fonts/link-mark.woff2`; the accessibility statement explains the arrow, so pages carry no visible key. Apply the same rule to links created by scripts. Markdown files are served as plain text, not as web pages, so keep reader-facing content in HTML. Run `python3 scripts/check-link-targets.py` after editing links.
- Add every new page to `sitemap.xml` and to `page-order.json` (see "The main part comes first").
- Share image: every page points to `og-image.png?v=<date>` in `og:image`, `twitter:image` and its structured data. When the image changes, change that date on every page. LinkedIn and other sites keep their copy of an image under its address for months, so a new picture at the same address never reaches their link previews. After the change, ask LinkedIn's Post Inspector to read each page again.
- Menus: every site menu follows one order on all three sites: Home, then the header's pages in the header's order, then Glossary, Corrections and Use, Privacy & Legal, then the sister sites in the header's order. A site menu is the footer in `js/components.js` or any `<nav>` in a page that repeats two or more header links (the 404 page, a no-script menu), and it must hold every header link. Other links (a home-page section, a pathway, a social site) can sit anywhere. When a page is added to the header, add it to the footer, the 404 page and any no-script menu. `python3 scripts/check-link-targets.py` fails if a menu is out of order or missing a link. The header itself follows one pattern on all three sites, so a visitor can predict it: the site's own content sections first, then Position Paper (where the site has one), then Contact (where it has one), then the sister sites after the divider.
- Sitemap: `sitemap.xml` lists every page that is not marked noindex, and each `<lastmod>` is no earlier than the last change to that page. Change the date when you change a page. The same check fails if a page is missing or a date is stale.
- Hosting: Cloudflare Workers serves the site straight from this repository (`wrangler.jsonc`) and redeploys on every push to `main`. `_headers` sets the security headers on every response (HSTS, `nosniff`, `X-Frame-Options`, referrer and permissions policies). `_redirects` sends old page addresses (`/about.html`, `/legal/index.html`, `/legal`) to the clean address with a permanent 301, which search engines need; Cloudflare's own redirects for these are temporary 307s. After adding, moving or deleting a page, run `python3 scripts/redirects.py` and commit `_redirects`; `python3 scripts/redirects.py --check` fails if it is out of date. `.assetsignore` lists files that must never be served: hidden and underscore files and folders, `scripts/`, `src/`, README and WORKFLOW files. Add any new private file or folder there. Extensionless addresses serve the matching `.html` file, and a `.html` address redirects to the extensionless one, so always link without `.html`.
- **HSTS preload (31 December 2026).** `_headers` sends `Strict-Transport-Security: max-age=31536000; includeSubDomains; preload`, and the domain was submitted to the browsers' preload list at hstspreload.org that day. This is a standing commitment: every subdomain must serve HTTPS, so do not point a subdomain at a service that cannot. Do not shorten `max-age` or drop either word: the domain would fall off the list. Coming off the list on purpose takes months. The legal page says this in one paragraph under Security settings (block `security-preload` in `shared-text.json`) and in its history, so if the header ever changes, change those too.
- Content security policy: `scripts/csp.py` sets it in two places, and browsers apply both. Each page carries its own policy in a `<meta http-equiv="Content-Security-Policy">` near the top of `<head>`, with a referrer policy beside it. `_headers` sends one policy for the whole site, which also stops other sites framing these pages (`frame-ancestors`) and is left off PDFs. Never edit that line in `_headers` by hand. Both policies start from `default-src 'none'`, so anything not listed in `policy()` in `scripts/csp.py` is blocked: if a page needs a new kind of content (video, audio, a font or script from another site), add it there first. Inline scripts run only if their hash is in the policy, so after you add or edit any inline `<script>`, run `python3 scripts/csp.py` and commit the result, including `_headers`. Never use inline handlers (`onclick="…"`) or `javascript:` links: give the element `data-on-click="functionName"` (or `data-on-input`, `data-on-change`) and `js/components.js` runs that global function. `python3 scripts/csp.py --check` fails if any page's policy or `_headers` is out of date.
- Redaction Logic Visualiser: its source is `src/redaction-logic-visualiser.jsx`. Browsers cannot run JSX, so after editing it run `node scripts/build-visualiser.js` to rebuild `js/redaction-logic-visualiser.js`. Never edit the built file. `python3 scripts/csp.py --check` fails if the built file is older than its source.
- Before pushing a page change, run `node scripts/check-pills.js`. It serves the site locally, checks every pill on every page in the sitemap at desktop and phone widths, and fails if any label sits more than 0.25px off centre.
- After changing `position/index.html` or its styles, run `node scripts/build-position-pdf.js`. It prints the position paper twice from the page itself, in the site's dark theme and its light theme, then checks both PDFs: every run of text at AA contrast or better (measured from the PDF by `scripts/pdf-contrast.py`, which reads the ink and the pixels behind it), tagged with its language for screen readers, and the same words in light and dark. The PDFs fall behind the page if this is skipped: in December 2026 they still carried colours the page had already fixed, as low as 1.5:1. The check also sees what a check of the web page misses, such as the letter a `::before` draws. Needs Playwright and Python with PyMuPDF (`pip install pymupdf`).


## Version history

- On a tool page the latest version, and the status line ("An early version" and its limits), stay in view. Every earlier version goes in one `<details class="vh-more">` under them, with the summary "Show the N earlier versions" (or "the earlier version" for one). The style is in `css/style.css`; on paper the whole record prints.

## Corrections

The public rule is on `/corrections` and in `/legal` section 2. In practice:

- **Fix the text where the error is.** Do not put boxes or notes inside the body of a piece.
- **One note at the foot.** If a fact, a citation or a quotation was wrong, add or extend the single
  `<p class="correction-note">` that sits just above the Sources block. Write it like a newspaper
  correction: the date, what the piece said, what is right. Link it to the entry on `/corrections`.
- **Log it.** Add the detail to `corrections.html` under the date, newest first.
- **Copies.** Fix the text in two places only: this site (the canonical copy) and the newsletter of
  record, the Governance by Design edition on LinkedIn (its foot line reads "Corrected <date>: <n>
  fixes, listed at glasscase.org/corrections", linked). A fix that changes a deposited file goes out
  as a new Zenodo version (see "Releasing a new version"). Every other copy (the Substack article,
  LinkedIn and Bluesky posts, a page on another site) gets one dated line that links to
  `/corrections`, and nothing else: no rewrite, no second note.
- **Tools** record changes in their own Version History and take a new version number when how they
  work changes. A fix that changes no code or category takes a third digit (v0.3.1).
- **Updates are not corrections.** Something that happened after publication goes in an
  `update-box` labelled "Update" with the date. Keep it to one box and one paragraph.
- **Small edits are not listed**: clearer wording, an added source, a fixed link.
- **Read the primary source in full before writing a correction.** A correction written from a
  search snippet has already had to be corrected once.

## Versions

- `versions.json` is the one list of current versions and DOIs for all three sites. The master is the copy in the GlassCase repo (served at glasscase.org/versions.json); LightKey and jayspudvilas.com keep identical copies.
- `versions.json` also holds each work's title, APA title, document type, citation year, first-release date, summary and live address. `python3 scripts/publish-text.py --write` writes everything that repeats them: version labels in `data-version` elements and in the item's own title, meta tags and JSON-LD, every `data-cite="apa"`/`"aglc"` citation, every `data-summary` line on the Work page, README lines that name the item, and (on GlassCase) `PUBLISHING.md`, the text to paste into Zenodo, LinkedIn and ORCID. Without `--write` it checks, and `check-versions.py` runs that check too.
- To release a new version: change it in `versions.json` on GlassCase, copy the file to the other two sites, run `python3 scripts/publish-text.py --write` on all three, then `python3 scripts/check-versions.py` on all three and fix what it still lists (usually a PDF to rebuild).
- Every version number in a page must sit inside an element marked `data-version="ITEM"` (it states the current version; the check compares it with the list), `data-version-history` (a past version, a dated update box, a correction note or a corrections page) or `data-version-ignore` (not one of ours: WCAG 2.2, a book edition, a glossary example). An unmarked version number fails the check, so a new mention cannot slip through.
- A page that belongs to an item (its home page in `versions.json`) may name only that item's current version in its title, meta tags and JSON-LD.
- Every Zenodo DOI on the site must be an all-versions DOI in the list.

### Releasing a new version: every place to change

Do these in order, for every release (a corrections release such as Alpha 0.1.1 included). Tick each one off.

1. **`versions.json`.** Change `version` (and `year`, if the release falls in a new year) in the GlassCase master and copy the file to LightKey and jayspudvilas.com.
2. **Pages.** Run `python3 scripts/publish-text.py --write` on all three sites. It sets the version labels, the item's title and meta tags, every "Cite as" line, the Work page citations and summaries, the README lines and `PUBLISHING.md` from `versions.json`. Then run `python3 scripts/check-versions.py` on all three and fix what it still lists.
3. **What the check cannot see.** Search all three repos for the old version and change by hand the feedback email subjects, where the version is URL-encoded (`Alpha%200.2`).
4. **Printouts.** For a pathway, run `node scripts/build-print.js --only=<pathway>` and then `python3 scripts/pdf-contrast.py print/<pathway>/*.pdf`. Every PDF must name the new version. Bump `pathway-print.css?v=` if the scales changed.
5. **Corrections.** If the release fixes mistakes, list them on `/corrections/` under the rules in "Corrections" above. Name the version that carries the fixes and link to its Zenodo record page (`zenodo.org/records/<id>`). A version DOI fails the version check, which allows only all-versions DOIs.
6. **Dates.** For every page that changed, set the "Last updated" line on the page (the corrections page included), its JSON-LD `dateModified`, and its `lastmod` in the sitemap. Change a "Checked" date only if the page was checked against its sources again. `python3 scripts/check-dates.py` finds any date older than the page's last change of text, and `--fix` sets them. It also runs on GitHub for every pull request. Mark a new "Last updated" line with `data-updated="self"`, or `data-updated="/page"` when it gives another page's date (a card on an index).
7. **Publish the sites.** Commit, open a PR and merge on each site that changed, then check the live pages.
8. **Zenodo.** Open the item's latest record and select **New version**. Old files do not carry over.
   - **Files.** Upload the new files, named the way that record already names them:
     - Challenging an FOI Decision: `act.pdf` … `wa.pdf` plus `README.txt`;
     - Making an FOI Request: `LightKey_FOI_Pathway_Alpha_<version>_<JX>.pdf`;
     - Going to a Tribunal: the PDFs for each state and topic plus `README.txt`.
   - **README.txt.** Update the version, the date, the commit, the "Checked" sentence, a "What changed" section and the citation.
   - **Form fields.** Copy **Title** and **Version** from the item's section of `PUBLISHING.md` (glasscase repo) and set **Publication date** (the release date).
   - **Description.** The first paragraph is in `PUBLISHING.md`. Update the "Checked" date and add a "Changes in Alpha x.y.z" paragraph with a link to `/corrections/`.
   - **Before you publish.** Check that the licence (CC BY 4.0), the author and the related works carried over.
   - **Publish.** Files cannot be changed after that. The all-versions DOI on the sites stays the same and now opens the new version.
9. **ORCID and LinkedIn: nothing to change.** Their entries carry no version number, are dated by first release and link to the all-versions DOI, so a new version needs no edit. This covers ORCID Works, LinkedIn Publications, the "Selected work" lines in the GlassCase® Founder Experience entry and the "Available tools" list in the GlassCase page About. Change them only for a new work, a new title or a new description, and then copy the entry from `PUBLISHING.md`. ORCID auto-update through DataCite stays off: it would add a separate entry for every version DOI.
10. **Zenodo is not linked to GitHub.** Zenodo's GitHub link archives a whole repository as one record, and the GlassCase repo holds four works, so new versions are deposited by hand (step 8) from `PUBLISHING.md`.

    Publications loads further down the profile page, so open `linkedin.com/in/jayspudvilas/details/publications/` rather than reading the main profile. Turn **Notify network** off before saving an Experience edit.
11. **Zenodo upload pack.** `python3 scripts/reconcile-publications.py --apply` builds it (see "Reconciling a release" below). If Jay is uploading by hand, give him a zip of the pack and these steps.

### Reconciling a release: one command

`scripts/reconcile-publications.py` works out everything that follows from `versions.json`, so no one has to remember where a work is mentioned. Run it before a release to see what is out of step, and after it to confirm nothing is. To have Claude do it: "Run the publication reconciliation workflow for this release."

- **Dry run.** `python3 scripts/reconcile-publications.py --dry-run` changes nothing. It reports, for every work in `versions.json`:
  - the version on the site, the latest version on Zenodo, and the next step (none, new version, first deposit);
  - whether the site's files are byte for byte the files on Zenodo (it compares checksums and downloads nothing);
  - whether the words on the work's pages changed after its version was set or deposited (from git);
  - whether the all-versions DOI opens a Zenodo record;
  - whether ORCID lists the work, with the right title and the all-versions DOI;
  - whether each site passes `check-versions.py` and its live `versions.json` matches the master;
  - which LinkedIn entries have not been checked since their title or description changed.
- **It needs the internet** for Zenodo, ORCID, DOIs and the live sites. On GitHub: Actions > "Reconcile publications (dry run)" > Run workflow (or `gh workflow run reconcile-publications.yml` in the glasscase repo). The report is the run's summary page. Where there is no internet, add `--offline`, or `--online-from FILE` with the JSON a GitHub run printed.
- **Apply.** `python3 scripts/reconcile-publications.py --apply` also copies `versions.json` to the other two sites, runs `publish-text.py --write` on all three, builds an upload pack for every work that needs a Zenodo deposit (in `../release-packs/`), and records what it saw and did in `release/ledger.json`. Commit the results on each site as usual. Running it twice changes nothing the second time.
- **It never publishes.** It holds no passwords, keys or tokens. A Zenodo deposit, an ORCID edit and a LinkedIn edit are made in the browser, by Jay or with his approval, from the upload pack and `PUBLISHING.md`. A new DOI is permanent, so Jay approves every deposit before **Publish**.
- **Upload packs.** A pack holds the files named the way the Zenodo record names them (`release/ledger.json`, "packs"), `README.txt` and `MANIFEST.txt` (checksums; not for upload). The README comes from `release/readme/<item>.txt`, and its "what changed" text from the section for that version in `release/changes/<item>.md`. Write that section before building the pack.
- **A first deposit** has no DOI to print. On Zenodo, start the upload and reserve the DOI. Zenodo shows the version's DOI. The all-versions DOI ends in the draft's parent id: read it from the draft, do not guess it (signed in, `zenodo.org/api/records/<draft id>/draft` shows `"parent": {"id": …}`). Put the all-versions DOI in `versions.json`, and record the reservation in `release/ledger.json` under "reserved" (the draft's id and both DOIs): until the record is published, that entry is how the script knows the work still needs its first deposit. Run `--apply`, rebuild that pathway's PDFs so they carry the DOI, run `--apply` again for the final pack, then upload and publish. Keep the DOI off the live sites until the record is published, because the link does not open before then.
- **Rulings.** When a page's words changed with no new version number, the report asks for a ruling. Read the changes. If they are presentation only, record it: `--apply --reviewed ITEM=presentation:"why"`. If they change what the work says, release a new version (the steps above).
- **LinkedIn** has no public record to read. After checking an entry in the browser, record it with `--apply --linkedin-checked ITEM` (or `all`). The report then stays quiet until that work's title or description changes.
- **Statuses in a report to Jay:** done, verified (the public record was read and matches), pending (waiting on a step named in the report), blocked (say by what), and unnecessary.

## What is published is locked (31 December 2026)

`publication-lock.json` lists every published file on this site with its checksum, and every work with its version, a checksum of the words on its pages and what Zenodo holds. `python3 scripts/publication-lock.py` checks it, and GitHub runs it on every pull request. The first lines of the script give every rule.

- **A version that is on Zenodo is frozen.** Its files here are byte for byte the files in its Zenodo record, and the words on its pages stay as they were. To change either, give the work a new version number first ("Releasing a new version", above).
- **A presentation-only change to a frozen page** (a new label, a reset card) still changes the words the check reads. If Jay rules that it needs no new version, record that: `python3 scripts/publication-lock.py --rule <work> --note "what changed and why"`. A ruling is Jay's to make. It names the exact words before and after, and it is never edited later.
- **A version that is not on Zenodo yet** may still change. After any change to its files or its words, run `python3 scripts/publication-lock.py --write` and commit the lock with the change. The lock's diff then shows exactly which published files changed.
- **After a Zenodo deposit**, run `python3 scripts/publication-lock.py --deposited` and send the changed lock as a pull request of its own. The check then asks Zenodo's public record whether it holds those exact files. If Zenodo cannot be reached, the check fails: run it again.
- **Zenodo is the outside record.** Nothing in this repository can change a published Zenodo record, so the lock cannot be edited to agree with a mistake. Once a week GitHub compares every work with Zenodo (Actions > Publication lock).
- **A pull request cannot loosen its own marking.** GitHub also runs the copy of the check that is already on main, with main's pinned browser, against the pull request's files (`.github/workflows/publication-lock.yml`). To change `scripts/publication-lock.py`, the pinned browser or that workflow, send that change alone. It marks the pull requests that come after it.
- **Kept as lodged.** A file under "kept" in the lock never changes and never leaves.
- **It fails on purpose when broken.** `python3 scripts/test-publication-lock.py` makes a small site and breaks it in every way the check is meant to stop, including changing a published PDF and the lock together, changing the lock's list of Zenodo's files to match, and deleting the lock.
- **What it cannot do.** It cannot tell who wrote a ruling. It reads the words of a page the way `reconcile-publications.py` always has: menus, citations, version history, dated lines and the law-watch light are left out, so new words placed inside those are not seen. (The law watch rewrites its light by itself the day a law changes. That is a status, not the work's words.) And until required checks are switched on in the repository's settings, which only Jay can do, a failed check does not by itself stop a merge.

## PDFs are built once, by one browser (31 December 2026)

The same pages must always give the same PDF, byte for byte. Then anyone can rebuild a published file, and a changed checksum always means a changed file.

- **One pinned browser.** `scripts/pdf-build.json` names one Playwright, which brings one Chromium. A PDF says which browser made it. Until 31 December 2026 the PDFs were built in whatever browser the working machine had, and that browser went from Chromium 158 to 159 within a week without anyone choosing it.
- **GitHub builds the copies that go in the repository.** On every pull request the job "The PDFs are the files the pinned browser builds" builds every PDF twice, side by side, checks that the two builds are the same files, and keeps them for 30 days as "built-pdfs". A build on your own machine is for checking only, and says so.
- **Taking GitHub's build.** Download "built-pdfs" from the pull request's checks, unzip it, and run `python3 scripts/publication-lock.py --take <folder>`. It copies the build over every PDF whose version is not on Zenodo yet, leaves deposited PDFs alone and rewrites the lock. Commit and push. The job then passes.
- **What makes a build repeatable** (`scripts/pdf-build.js`): a new, empty browser profile for each PDF; both dates inside the PDF set to the day its version came out, read from the page's own version history; a browser that sees only the three DejaVu fonts in `scripts/pdf-fonts`, with hinting off, so that whatever the site's own fonts lack (an arrow, a cross) is drawn the same on every machine, and lines break in the same places; every font loaded before printing; and each link drawn as one clickable box, because the browser otherwise drew a link that holds italics as one box or as two, about one print in four.
- **If a version's date changes** (a merge on a later Melbourne day), the dates inside its PDFs change with it. Take GitHub's build again.
- **A deposited PDF is never rebuilt.** If the page has been restyled since, a fresh build has the same words set out differently, and the check says so. If the words differ, the check fails and the work needs a new version.
- **Moving to a newer browser.** Change `playwright` and `producer` in `scripts/pdf-build.json` in a pull request of its own. Every PDF that is not on Zenodo yet will change. Take the new build.

## Folding secondary material

Most readers skip references, source lists, citation lists, methodology detail and the detail of version changes. Keep them, but fold them so they don't push the main content down: use `details.vh-more` (with `vh-more__show` / `vh-more__hide` spans in the summary). Keep in view what a reader needs to trust the page: the current version and its caveats (the "An early version" status line and its limits), when the information was last checked, and any limitation that changes how to use the tool. A fold's summary says what is inside and how many ("Show the 9 sources"). Folded content must print: the print styles hide the summary and show the contents.

## Tables, lists and grids

The same rules hold on GlassCase, LightKey and jayspudvilas.com. A shared
block in each site's `css/style.css` does the work, so a new table or list
needs no styles of its own.

- **Full width.** Every table, list, card grid and reference list fills the
  full width of the column it sits in. Never give one its own `max-width`.
- **One construction.** A heavy rule opens a list or table and means only
  that: "a list starts here". A light rule sits under every row. Prose
  sections and feature blocks get no opening rule: a heading and the space
  above it are enough. Colour does not replace the rule: a special item is
  marked with its pill, not a coloured rule.
- **One rule per edge.** Two lines never stack with nothing between. A box's
  own edge is the only line it needs above it.
- **One label column.** Every label-and-value list uses `--kv-label` (180px).
  On phones the label sits above the value.
- **Text reaches the edge.** Running text (any sentence that wraps) runs to
  the right edge of its section, table, box or fold. Never give it a
  `max-width` in `ch`, and never use `text-wrap: balance` on it: balance
  breaks a paragraph into short, even lines with half the page empty beside
  them. Balance is for headings, labels and the short line under a page title.
  This is a design rule, not an accessibility one. The 80-character limit
  belongs to Relaxed reading, below.
- **Relaxed reading.** It narrows text inside tables, boxes and sections to
  `--measure` too, so no line passes 80 characters there. That setting is how
  the sites meet WCAG 1.4.8, which allows a mechanism the reader chooses.
- **Check.** `node scripts/check-widths.js` opens every page with its folds
  open, at desktop and phone widths, and lists any table, list or grid that
  ends short of its column, any ruled row shorter than its list, and any
  table, box or fold whose text has been given its own narrower width.

## Footer and logs

- **Footer.** The same on all three sites: contact block; then three short
  columns (Site = the header's pages; More = Glossary, Corrections, Use,
  Privacy & Legal, Cookie Settings; Elsewhere = social links, or Pathways on
  LightKey); then the three-sites strip with "Back to top"; then the legal
  lines. Keep each column to six links or fewer. On phones the mark is hidden
  and the columns sit two across.
- **Logs.** Corrections and version histories are one row per item: the date
  (or version) as the label, a one-line summary, and the detail folded under
  "Show the N fixes". A link to a row opens its fold (js/folds.js).
- **Legal pages.** Each numbered section folds behind its heading and runs
  the full width of the page, like the "At a glance" box above it.

## Statutory fidelity (every statement of law)

Plain English may simplify the wording of a provision, never its legal
effect. Before a statement of law goes on a page, check it in this order:

1. **Provision.** The exact Act, section, subsection and paragraph.
2. **Operation.** Who holds the power or duty, what triggers it, and the
   conditions on it. Keep "must" and "may" apart.
3. **Meaning.** Read the text in context and with its purpose, not one
   word on its own.
4. **Plain English.** Say what it means without dropping a condition,
   exception, time-limit rule or limit on review.
5. **Consequence.** What the reader can expect, what is discretionary, and
   what they must check for themselves.
6. **Currency.** Check amendments, commencement and transitional provisions
   against the authorised text (Federal Register of Legislation or the
   state's own register), not only AustLII.

Then do the second look: `REVIEW.md` in the LightKey repository. It asks what
a person in trouble would do after reading the page, which the steps above do
not.

Pages explain how a process generally works. They never apply the law to a
reader's own facts or tell a reader what to do in their own case. If a
statement of law turns out to be wrong in a way that could change what a
reader did, it goes on the corrections page with the date.

## Citing cases and law (22 December 2026)

The house style is the *Australian Guide to Legal Citation*, 4th edition (AGLC4). It applies to the tools, the position paper and Governance by Design.

- **Read the judgment before citing a paragraph.** Never take a page or paragraph from memory, a search result or an automated summary. If a page cannot be confirmed, leave it out and record it under `unresolved` in `citations.json`.
- **The authorised report comes first.** Cite the Commonwealth Law Reports (CLR) or Federal Court Reports (FCR) where the case is reported, not the court's own number (`[2013] HCA 18`). Use the court's number only for a case that is not reported.
- **Give the page, then the paragraph:** `(2013) 249 CLR 332, 364 [68] (Hayne, Kiefel and Bell JJ)`. For a case that is not reported, the paragraph alone is enough.
- **Every case is in `citations.json` once.** Add a new case there first, with what was read and when. The copy in the glasscase repository is the master: copy the file to the other two sites when it changes.
- **The title is the link.** Web addresses show only on paper, after the citation.
- **Case names and Acts are in italics.** The jurisdiction after an Act, such as (Cth), is not. Bills are not in italics.
- **Leave alone** submissions as they were lodged, titles as they were published, and correction notes that repeat what was first printed. Education research on jayspudvilas.com stays in APA 7.
- **A fifth edition of the guide is coming, with no date announced.** When it is published, change the parts in `citations.json` and make one pass over the pages. Do not guess at its rules.
- **Check it:** `python3 scripts/check-citations.py` compares every citation with the register: the year, volume, report, first page, case name, paragraph and page. It runs on GitHub with the other checks. Passing means the citations are consistent. It never means that a case supports the point, or that a lawyer has reviewed the page.

## Privacy notice and practice

The legal page must describe what the site actually does. Check both together whenever either changes.

- **Email authentication.** jayspudvilas.com and glasscase.org publish SPF (Google only), DKIM (Google Workspace, selector "google") and DMARC at p=quarantine, with reports to Cloudflare DMARC Management; lightkey.org sends no email (SPF -all, DMARC p=reject). A test from jay@glasscase.org passed SPF, DKIM and DMARC with both aligned on 11 Dec 2026. The "email-checks" block in `shared-text.json` says fakes are put in spam: if DMARC moves to p=reject, change it to say they are refused. Any new service that sends email as one of these domains must be added to SPF and sign with DKIM first, or its mail will go to spam.
- **Facts check.** `python3 scripts/check-privacy-facts.py` fails if the notice's list of what is saved in the browser (the fold "The technical details of what is saved", rows marked `data-store` and `data-key`) does not match what the site's scripts save, or if the cookie lifetime in the notice is not the one `js/consent-gate.js` sets (`cookie_expires`, 60 days). Run it after any change to a script that uses `localStorage`, `sessionStorage` or cookies, and after any change to the notice.
- **Cookie lifetime is not data retention.** The cookies are set to expire 60 days after the last visit (a number of days in `js/consent-gate.js`). Google Analytics keeps visit details for 2 months (a setting in the property) and deletes them in a monthly clean-up. Totals in standard reports are kept longer. Keep the three apart in the notice.
- **History of changes to this page.** The notice has a fold "History of changes to this page" under "Changes to this notice". Add a dated row for every material change, newest first, and tag it as a change to what we do or to what we say. Use the Australian date the change went live.
- **Every "Last updated" date needs its entry.** A page that shows "Last updated" must show, in its own history, a change with the same date: the legal page in "History of changes to this page", a guide in "What changed", the corrections page in its list. This covers small changes too, such as a renamed label. `scripts/check-updated-shown.py` fails the pull request when the date and the newest entry differ, when the text changed and no entry was added, or when a published entry was reworded or removed. The date of the last accessibility tests and the law-watch light are written by machines and do not move "Last updated".
- **Shared wording.** Paragraphs that say the same thing on all three sites (analytics, security grades, automated decisions, your rights, changes to the notice and the cookie-settings paragraph) are marked `data-shared="KEY"` and come from `shared-text.json`. The GlassCase copy is the master; each site keeps an identical copy. Change a block there, copy the file to the other two sites and run `python3 scripts/publish-text.py --write` on all three. Each site's line in that file sets its words for {We}, {Site}, {email} and so on (jayspudvilas.com writes "I", "me" and "my"). A paragraph that should differ between sites is left unmarked and edited on its page. `check-versions.py` fails if a marked paragraph or a copy of the file is out of step.

- **Before consent:** no third-party request, no cookie and nothing in browser storage. Settings are saved only when someone picks one.
- **Analytics:** `js/consent-gate.js` sets Google consent mode (ad storage, ad user data and ad personalisation denied) and `allow_google_signals: false`, `allow_ad_personalization_signals: false`. Keep them.
- **Google Analytics admin:** keep the GA4 property matching the settings listed under **Analytics review** below. If a setting changes, update the legal page's Google Analytics row and retention sentence the same day.
- **Typed text never goes in the address.** Search and filter boxes may put a chosen filter (a letter, a type, a state) in the address, never the words someone types: Google Analytics records page addresses.
- **Comments (giscus):** load only when someone selects Show comments (`gcInitComments` in `js/components.js`). New comment pages keep the giscus script as `type="text/plain" data-giscus-src=…` with the Show comments button before it.
- **Privacy Act coverage** (last reviewed 7 Dec 2026): the legal page gives a dated view that the Act does not cover the site, on two separate grounds. Review each on its own facts: (a) the site is not run in the course of a business (section 7B(1)). This is a question of substance: selling nothing does not settle it, and a site that is also a professional portfolio or a public project may be part of a business; (b) if it is a business, the person who runs it is a small business operator (section 6D). This turns on that person's annual turnover from all the business they carry on, not on what the site earns, and on the exceptions in sections 6D and 6E. Review each December, and before any of these: selling anything or taking payment; income, clients or staff tied to the project; turnover nearing $3 million; collecting health information; giving or getting personal information in return for a benefit (lists, sponsorship, data sharing); a government contract; a change to the small-business exemption (check the OAIC small business page). Change the date in the notice at each review. The commitments in the notice hold whatever the answer.
- **Readers under 18 (31 December 2026).** The site does not ask anyone's age, so every visitor gets the same protections. The legal page's part "If you are under 18" says so in words for a reader aged about 10 to 12: the blocks `young-read`, `young-analytics`, `young-write`, `young-ask` and `young-code` in `shared-text.json`, plus one unmarked sentence about who this site is written for. It replaced the sentence "not directed at children under 16". The *Privacy (Children's Online Privacy) Code 2026* (Cth) starts on 10 December 2027. It binds only APP entities (*Privacy Act 1988* (Cth) s 26GC(5)) and cannot cover what an individual does outside a business (ss 26GC(4), 7B(1)), so the Privacy Act coverage view above decides whether it applies. The site uses the Code as a guide and does not claim to meet it. Review this each December with the Privacy Act coverage, and whenever the site starts to collect anything new.
- **An acceptance of analytics lasts 12 months (31 December 2026).** `js/consent-gate.js` saves `accepted:<set-up date>:<day accepted>` and stops counting the acceptance a year on from that day: nothing loads, the Google Analytics cookies are removed and the banner asks again, saying that the previous choice has expired. It names no length of time, because an older save does not record when it was given. A save from before this change carries no day and is counted from the set-up date. A decline has no end. A page listed in `privacy-protected.json` never shows the banner by itself (`"banner": "only on request"`); Cookie Settings still brings it up. `scripts/check-consent-expiry.js` proves all of this in a browser with dates worked out from today, and `scripts/check-protected-pages.js` proves the quiet pages. Twelve months is the cap in the Children's Online Privacy Code s 18(4), used here for every visitor because the site asks no one's age. The legal page's storage table, "Your choice" and history must say the same.
- **Analytics review** (each December, with the Privacy Act review): Google Analytics 4 is the only analytics service; Ahrefs was removed on 8 December 2026. Check the GA4 property still matches the legal page: event and user data retention 2 months, reset user data on new activity off, Google signals off, granular location and device data off, ads personalisation off, account data-sharing options off, and enhanced measurement limited to page views and file downloads. `js/consent-gate.js` also sets `allow_google_signals: false`, `allow_ad_personalization_signals: false` and a 60-day `cookie_expires`. Change the `SETUP` date only if the analytics expand (a new service, more data, a new purpose or longer retention); reductions keep earlier acceptances valid.
- **Email retention:** the notice promises up to 24 months, longer only where work together or the law needs it, and deletion on request unless a record must be kept. Keep practice to that.
- **Storage:** list every key the site writes in the legal page's "Settings in your browser" row.

## Accessibility statement and practice

The accessibility statement on the legal page is a claim about the site as tested, with dates. Keep it true.

- **Before publishing a change:** run `node scripts/check-a11y.js` (every page, both themes, desktop and phone, folds closed and open; on a Level AAA site it also checks that Relaxed reading keeps lines to 80 characters). For a small change, pass the changed pages, such as `node scripts/check-a11y.js /legal/`.
- **The date of the automated tests.** A pass on every page writes its date to `scripts/a11y-last-run.json`. `scripts/check-dates.py`, which runs before every merge, fails if the statement shows a different date, or if any page changed after that pass. So the statement can only show the date of a real run, and it cannot fall behind the pages. `python3 scripts/check-dates.py --fix` copies the date into the statement.
- **The script must be able to run.** `check-a11y.js` opens pages with `bypassCSP: true`, because the site's content security policy blocks the test script otherwise. Without it the run stops with an error and no pass is recorded.
- **Once a year, and after a major change:** repeat the hand checks the statement lists, then update both dates in the paragraph that begins "This is a claim about the site as it was tested".
- **New outside services** (an embed, a widget, a font from elsewhere): test them before they go live, and say in the statement if they do not conform.

## Words a reader may not know (WCAG 3.1.3, 3.1.4, 3.1.5)

Every content change is also a vocabulary change. Before a change goes live, run:

```
python3 scripts/check-vocabulary.py     # every unusual word and abbreviation has a findable meaning
python3 scripts/check-reading.py        # every section reads at year 9 or under, or has a plain summary
```

Both read the pages through `scripts/page-text.js` (Playwright), so they see folds, every state view and the cookie notice. `check-vocabulary.py` also needs `pip install wordfreq`.

- **Explain the idea first, then name it.** "Your browser remembers some settings between visits. It keeps them in a place called local storage." Not the other way round.
- **A new word fails the check until someone decides.** The decision goes in `vocabulary.json`: in the glossary (B), explained where it is used (A, with the explaining words quoted, so the check fails if they are later removed), or ordinary with a reason (E).
- **After a page changes what it says, read the glossary entries for its legal words.** Does each meaning still fit how the page now uses the word, and does a new phrase have an entry? The check finds new single words only. It cannot tell when a meaning has gone out of date.
- **Add glossary entries with `python3 scripts/glossary-add.py changes.json`.** It keeps the alphabetical order, the list search engines read, the term count and the A to Z row in step.
- **One meaning to an entry.** An abbreviation with two meanings on the site gets an entry for each fuller term ("IP address", "IP Australia") and never appears alone.
- **A section over year 9 needs a plain summary**: a paragraph with the class `plain-summary` and an id, recorded under `reading.summaries` in `vocabulary.json`. Nothing is removed from the full text.
- **A reading aid added to a published paper's web page is hidden from its PDF** (`.plain-summary, .reading-aid` in `scripts/build-position-pdf.js`), so the PDF stays as published.
- **The reading method is ours, not W3C's.** The score is the middle one of three formulas (Flesch-Kincaid, ARI, Coleman-Liau), with names removed. A section passes under 10.0, because a text written for year 9 scores 9.0 to 9.9. Parts under 40 words are judged together under their heading. A group still under 40 words is not judged, and the run lists any that score year 10 or above so a person reads them.
- **A summary is recorded only after someone reads it against the section.** `vocabulary.json` needs a `covers` note saying what the summary takes in. The check fails without it. It cannot tell whether the summary is faithful or complete.
- **Counting cannot find an everyday word used in a special sense** ("property" in Google Analytics, "determination" in a tribunal). Those go in `phrases` in `vocabulary.json` when a person spots them.
- **These checks find candidates. They do not show a reader understands.** A formula counts letters and full stops. Do not describe either check as a reading test with people, and do not move the date of the hand checks because they passed.

GlassCase is built to Level AA and does not claim the Level AAA language criteria. So `vocabulary.json` limits the word check to the legal notice and the not-found page (`scope`), and `check-reading.py` is a measuring tool here, not a pass or fail. Abbreviations are checked on every page, because the site says its glossary explains them.

## Search and sitemap rules (21 December 2026)

- **A sitemap date is the day the page's text last changed.** `python3 scripts/check-dates.py` fails a `<lastmod>` that is later than the page's last change of text, as well as one that is earlier. A menu, a style, a title or a daily automated reading does not move it.
- **Every page is reachable by ordinary links.** `node scripts/check-crawl.js` crawls from the home page and compares what it reaches with `sitemap.xml` and the files in the repository. `crawl.json` lists each thing left out on purpose, with the reason.
- **Nothing we want found may say "noindex".** `python3 scripts/redirects.py --check` runs on every push. It fails if a page in `sitemap.xml` tells search engines to leave it out, however the tag is written, or names another page as its main address. It fails if a rule in `_headers` or `robots.txt` does the same. It also fails if nobody can say: the file behind an address cannot be found, or the sitemap cannot be read. The sitemap is read as XML, so an address counts however it is written. **Write each address plainly all the same:** `<loc>https://…</loc>`. The checks for accessibility, dates, links and spacing look for that form, and any other would drop a page out of all of them, so the check fails on it. `scripts/test-redirects.py` plants each of these mistakes and expects the check to fail. The check reads our files, not the live site. The weekly search watch in the glasscase repository opens the live pages of all three sites, whole, and reads their tags, headers and `robots.txt`. The page-not-found page keeps the tag on purpose. Its own addresses, `/404`, `/404/` and `/404.html`, answer with that page and a real 404. They do not go to the home page: Google treats a missing address that goes to the home page as a soft 404. On 27 December 2026 Google sent an "Excluded by 'noindex' tag" email about jayspudvilas.com that did not name the address. The page-not-found page was the only public address found with the tag, and no page we want found was affected. Something left out on purpose needs no fix.
- **One searchable edition of each PDF.** Where a paper has a light and a dark PDF, the sitemap lists the light one, and `_headers` gives the dark one a `Link: <…>; rel="canonical"` header that names it.
- **The page-not-found page never loads analytics and does not pass its address on.** Its `<html>` carries the site's `data-…-no-analytics` mark, and its referrer policy is `no-referrer`. The privacy notice says so; keep the two in step.
- **The legal page gives two dates above the folded history.** The line marked `data-latest-change` says when what the site does last changed (the newest "do changed" entry) and when the page last changed (the newest entry of any kind). It is one line, not a copy of an entry: until 31 December 2026 it repeated the newest "do changed" entry under that entry's date, directly above a list that opened with a later date, and read as a mistake. After adding a history entry, run `python3 scripts/check-latest-change.py --write`; the plain command fails when the line and the history differ.
- **The legal page's jump links use the headings' own words (31 December 2026).** The links under "At a glance" and "On this page" open parts of the page further down. Each must read exactly as the heading or table caption it opens, so a reader lands where the link said. An "At a glance" link to a numbered section reads "Section N", with the heading after it for screen readers. `scripts/check-jump-links.py` fails the checks if a link and its heading part company, so change the heading and its links together. Before this, some links were shortened, and the last link ("Complaints, changes and contact") named what its section holds better than the heading did, so that heading became "Governing law, complaints, changes & contact" on all three sites.
- **Search titles say what the page covers.** The `<title>` is written for someone who has never heard of the site. The heading on the page keeps its formal name, edition and version.

- Status wording: never "Not yet a 1.0". A tool or guide that is not final says "An early version" in its Status row, then its limits in plain words.

## The footer

One footer design is shared by GlassCase, LightKey and jayspudvilas.com. Each site keeps its own colours, fonts, mark, links, heading weight and copyright start year. Sizes, small-text weights, spacing, alignment and layout are the same.

- The footer is built in one place per site, `js/components.js`. A page has only the empty element the script fills. Never write a footer into a page.
- The shared styles are the `footer-family` block at the end of `css/style.css`. It is the same, character for character, in all three repositories. Change it in all three together, then update `block_sha256` in `scripts/footer-spec.json`.
- `scripts/footer-spec.json` is also the same in all three. It holds the sizes and spacing, and each site's copyright and legal lines.
- A notice or licence that belongs to one page goes in `<footer class="page-notice" role="group" aria-label="Notice and licence for this page">`, directly before the footer's empty element. Its words stay in the page, so the release checks still read them.
- A licence is stated once. Where the page's own details already give it (the Licence row on a GlassCase tool page), the strip holds only the notice and is labelled `Notice for this page`.
- `node scripts/check-footer.js --self-test` opens every page at 1440, 1280, 1024, 768, 430, 390, 375 and 320 pixels (and in the dark theme at three of them) and fails if the footer changes shape between pages, drifts from the spec, or is written by hand. It runs on every pull request.
- The mark takes the same 76px square on every site, so "Get in touch" and the lines under it start at the same height. A site may scale its own drawing with `--footer-mark-scale` on `.site-footer`; that moves nothing.
- Between the phone layout and 1280px a column of links is at most 240px wide and long names wrap evenly. Without that, one long name squeezes all three columns.
- The link for the current page has a thicker underline. It is not bold: bold text is wider, and on 1 January 2027 that width pushed LightKey's link columns under "Get in touch" on some pages.

## The shared design outside the footer

The three sites keep their own colours, fonts and marks, and share proportions. `node scripts/check-design.js --self-test` holds the ones that had drifted. It opens every page at the same eight widths and fails if:

- the header is not 74.5px tall from 1280px and 72px below it;
- on a phone or tablet the page title does not start at the header's left edge;
- a page scrolls sideways;
- any text is set under 12px;
- a main button is not one of the shared sizes (50px tall with 28px at the sides, or 44px with 20px).

`scripts/check-design.js` and `scripts/design-spec.json` are the same in all three repositories. An exception goes in the spec with the page it applies to, never in the check. A pass is a pass of these measures. It does not show that a page looks good: look at the page.
