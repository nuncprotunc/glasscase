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

## Consistency for new pages and elements

Every new page or element reuses what the site already has, so the sites look and behave the same everywhere.

- Start a new page from an existing page of the same kind. Keep the shared header and footer from `js/components.js`, the fonts, and `css/style.css` with the same `?v=` as the other pages.
- Use the shared components in `css/style.css` instead of page-only styles: buttons are `.btn` with `.btn-primary` or `.btn-secondary`; pills, tags and status labels are `.pill` (the same look as `.pill-primary`) or `.chip`.
- Never centre pill text by nudging padding or line-height. The "Pill labels: optical centring" part of `css/style.css` (section 9) trims every pill label to its cap height and centres it. If a page really needs a new pill class, add it there.
- Use regular same-tab links within and between jayspudvilas.com, glasscase.org and lightkey.org. Keep email, phone and download links native. For a link to another website, use `target="_blank" rel="noopener noreferrer" aria-describedby="new-tab-note" title="Opens in a new tab."`. The WCAG badge in the footer is the one exception: it links to W3C's explanation in the same tab, so no arrow sits beside the logo. Each page keeps one hidden `<span id="new-tab-note" hidden>Opens in a new tab.</span>`, and `css/new-tab.css` draws the arrow from `fonts/link-mark.woff2`; the accessibility statement explains the arrow, so pages carry no visible key. Apply the same rule to links created by scripts. GitHub Pages also publishes Markdown documents. Use the same HTML attributes for third-party links there. Run `python3 scripts/check-link-targets.py` after editing links.
- Add every new page to `sitemap.xml`.
- Menus: every site menu follows one order on all three sites: Home, then the header's pages in the header's order, then Glossary, Corrections and Use, Privacy & Legal, then the sister sites in the header's order. A site menu is the footer in `js/components.js` or any `<nav>` in a page that repeats two or more header links (the 404 page, a no-script menu), and it must hold every header link. Other links (a home-page section, a pathway, a social site) can sit anywhere. When a page is added to the header, add it to the footer, the 404 page and any no-script menu. `python3 scripts/check-link-targets.py` fails if a menu is out of order or missing a link.\n- Sitemap: `sitemap.xml` lists every page that is not marked noindex, and each `<lastmod>` is no earlier than the last change to that page. Change the date when you change a page. The same check fails if a page is missing or a date is stale.
- Before pushing a page change, run `node scripts/check-pills.js`. It serves the site locally, checks every pill on every page in the sitemap at desktop and phone widths, and fails if any label sits more than 0.25px off centre.
- After changing `position/index.html` or its styles, run `node scripts/build-position-pdf.js`. It prints the position paper twice from the page itself, in the site's dark theme and its light theme, then checks both PDFs: every run of text at AA contrast or better (measured from the PDF by `scripts/pdf-contrast.py`, which reads the ink and the pixels behind it), tagged with its language for screen readers, and the same words in light and dark. The PDFs fall behind the page if this is skipped: in December 2026 they still carried colours the page had already fixed, as low as 1.5:1. The check also sees what a check of the web page misses, such as the letter a `::before` draws. Needs Playwright and Python with PyMuPDF (`pip install pymupdf`).


## Version history

- On a tool page the latest version, and the "Not yet a 1.0" note, stay in view. Every earlier version goes in one `<details class="vh-more">` under them, with the summary "Show the N earlier versions" (or "the earlier version" for one). The style is in `css/style.css`; on paper the whole record prints.

## Corrections

The public rule is on `/corrections` and in `/legal` section 2. In practice:

- **Fix the text where the error is.** Do not put boxes or notes inside the body of a piece.
- **One note at the foot.** If a fact, a citation or a quotation was wrong, add or extend the single
  `<p class="correction-note">` that sits just above the Sources block. Write it like a newspaper
  correction: the date, what the piece said, what is right. Link it to the entry on `/corrections`.
- **Log it.** Add the detail to `corrections.html` under the date, newest first.
- **Tools** record changes in their own Version History and take a new version number when how they
  work changes. A fix that changes no code or category takes a third digit (v0.3.1).
- **Updates are not corrections.** Something that happened after publication goes in an
  `update-box` labelled "Update" with the date. Keep it to one box and one paragraph.
- **Small edits are not listed**: clearer wording, an added source, a fixed link.
- **Read the primary source in full before writing a correction.** A correction written from a
  search snippet has already had to be corrected once.

## Versions

- `versions.json` is the one list of current versions and DOIs for all three sites. The master is the copy in the GlassCase repo (served at glasscase.org/versions.json); LightKey and jayspudvilas.com keep identical copies.
- To release a new version: change it in `versions.json` on GlassCase, copy the file to the other two sites, then run `python3 scripts/check-versions.py` on all three and fix every line it lists. Rebuild any PDF it names.
- Every version number in a page must sit inside an element marked `data-version="ITEM"` (it states the current version; the check compares it with the list), `data-version-history` (a past version, a dated update box, a correction note or a corrections page) or `data-version-ignore` (not one of ours: WCAG 2.2, a book edition, a glossary example). An unmarked version number fails the check, so a new mention cannot slip through.
- A page that belongs to an item (its home page in `versions.json`) may name only that item's current version in its title, meta tags and JSON-LD.
- Every Zenodo DOI on the site must be an all-versions DOI in the list.

## Folding secondary material

Most readers skip references, source lists, citation lists, methodology detail and the detail of version changes. Keep them, but fold them so they don't push the main content down: use `details.vh-more` (with `vh-more__show` / `vh-more__hide` spans in the summary). Keep in view what a reader needs to trust the page: the current version and its caveats ("Not yet a 1.0"), when the information was last checked, and any limitation that changes how to use the tool. A fold's summary says what is inside and how many ("Show the 9 sources"). Folded content must print: the print styles hide the summary and show the contents.

## Tables, lists and grids

The same rules hold on GlassCase, LightKey and jayspudvilas.com. A shared
block in each site's `css/style.css` does the work, so a new table or list
needs no styles of its own.

- **Full width.** Every table, list, card grid and reference list fills the
  full width of the column it sits in. Never give one its own `max-width`.
- **One construction.** A heavy rule opens a list or table and means only
  that: "a list starts here". A light rule sits under every row. Prose
  sections and feature blocks get no opening rule. Colour does not replace
  the rule: a special item is marked with its pill, not a coloured rule.
- **One label column.** Every label-and-value list uses `--kv-label` (180px).
  On phones the label sits above the value.
- **Text reaches the edge.** Text inside a table, box, fold or legal section
  runs to the right edge of its row or box. Never shrink a table or box to fit
  its text, and never hold text back inside one. Only standalone intro
  paragraphs keep the reading measure (`--measure`).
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
  Privacy & Legal, Cookie settings; Elsewhere = social links, or Pathways on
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

Pages explain how a process generally works. They never apply the law to a
reader's own facts or tell a reader what to do in their own case. If a
statement of law turns out to be wrong in a way that could change what a
reader did, it goes on the corrections page with the date.

## Privacy notice and practice

The legal page must describe what the site actually does. Check both together whenever either changes.

- **Before consent:** no third-party request, no cookie and nothing in browser storage. Settings are saved only when someone picks one.
- **Analytics:** `js/consent-gate.js` sets Google consent mode (ad storage, ad user data and ad personalisation denied) and `allow_google_signals: false`, `allow_ad_personalization_signals: false`. Keep them.
- **Google Analytics admin** (checked 7 Dec 2026): Google signals off, no Google Ads links, enhanced measurement on (page views, scrolls, outbound clicks, site search, form interactions, video, file downloads). If a setting changes, update the legal page's Google Analytics row and retention sentence the same day.
- **Typed text never goes in the address.** Search and filter boxes may put a chosen filter (a letter, a type, a state) in the address, never the words someone types: Google Analytics records page addresses.
- **Comments (giscus):** load only when someone selects Show comments (`gcInitComments` in `js/components.js`). New comment pages keep the giscus script as `type="text/plain" data-giscus-src=…` with the Show comments button before it.
- **Privacy Act coverage** (last reviewed 7 Dec 2026): the legal page gives a dated view that the Act does not cover the site, on two separate grounds. Review each on its own facts: (a) the site is not run in the course of a business (section 7B(1)). This is a question of substance: selling nothing does not settle it, and a site that is also a professional portfolio or a public project may be part of a business; (b) if it is a business, the person who runs it is a small business operator (section 6D). This turns on that person's annual turnover from all the business they carry on, not on what the site earns, and on the exceptions in sections 6D and 6E. Review each December, and before any of these: selling anything or taking payment; income, clients or staff tied to the project; turnover nearing $3 million; collecting health information; giving or getting personal information in return for a benefit (lists, sponsorship, data sharing); a government contract; a change to the small-business exemption (check the OAIC small business page). Change the date in the notice at each review. The commitments in the notice hold whatever the answer.
- **Analytics review** (each December, with the Privacy Act review): Google Analytics 4 is the only analytics service; Ahrefs was removed on 8 December 2026. Check the GA4 property still matches the legal page: event and user data retention 2 months, reset user data on new activity off, Google signals off, granular location and device data off, ads personalisation off, account data-sharing options off, and enhanced measurement limited to page views and file downloads. `js/consent-gate.js` also sets `allow_google_signals: false`, `allow_ad_personalization_signals: false` and a 60-day `cookie_expires`. Change the `SETUP` date only if the analytics expand (a new service, more data, a new purpose or longer retention); reductions keep earlier acceptances valid.
- **Email retention:** the notice promises up to 24 months, longer only where work together or the law needs it, and deletion on request unless a record must be kept. Keep practice to that.
- **Storage:** list every key the site writes in the legal page's "Settings in your browser" row.

## Accessibility statement and practice

The accessibility statement on the legal page is a claim about the site as tested, with dates. Keep it true.

- **Before publishing a change:** run `node scripts/check-a11y.js` (every page, both themes, desktop and phone, folds closed and open; on a Level AAA site it also checks that Relaxed reading keeps lines to 80 characters). For a small change, pass the changed pages, such as `node scripts/check-a11y.js /legal/`.
- **Once a year, and after a major change:** repeat the hand checks the statement lists, then update both dates in the paragraph that begins "This is a claim about the site as it was tested".
- **New outside services** (an embed, a widget, a font from elsewhere): test them before they go live, and say in the statement if they do not conform.

