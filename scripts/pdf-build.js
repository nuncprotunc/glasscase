/* What makes a PDF come out the same, byte for byte, every time it is built from the same pages.

   A browser writes three things into a PDF that have nothing to do with the page:

     1. The minute it printed    stamp() writes the day the version came out instead, read from the
                                 page's own version history. Same length, so nothing else moves.
     2. Its own version          PIN (scripts/pdf-build.json) names the one browser whose PDFs go in
                                 the repository. pinned() says whether a PDF came from it.
     3. Whatever it remembers    Each PDF is printed in a new, empty browser profile (see the
                                 builders), so no PDF depends on the one built before it.
     4. The machine's fonts      launch() starts the browser so that it sees only the fonts in
                                 scripts/pdf-fonts and places letters without hinting. A page's
                                 own fonts are untouched. What they lack (a fixed-width face, an
                                 arrow) comes from DejaVu on every machine, not from whatever
                                 that machine has.

   The copies in the repository are built by GitHub with the pinned browser (WORKFLOW.md, "PDFs are
   built once, by one browser"). A build on any other machine is for checking only.

   Used by scripts/build-print.js and scripts/build-position-pdf.js. The same file on glasscase.org
   and lightkey.org. */
const fs = require('node:fs');
const path = require('node:path');

const { execFileSync } = require('node:child_process');

const root = path.resolve(__dirname, '..');

function playwright() {
  try { return require('playwright'); }
  catch { return require(path.join(execFileSync('npm', ['root', '-g'], { encoding: 'utf8' }).trim(), 'playwright')); }
}

// The browser every PDF is printed with: Chromium, seeing only the build's own fonts, and placing
// letters without hinting. A browser with no screen takes its hinting from this switch, not from
// the font settings, and by default it rounds every letter's width to a whole pixel: lines come
// out wider and break in other places. The published PDFs were made without that rounding.
const launch = () => playwright().chromium.launch({
  args: ['--font-render-hinting=none'],
  env: { ...process.env, FONTCONFIG_FILE: path.join(__dirname, 'pdf-fonts', 'fonts.conf') },
});
const PIN = JSON.parse(fs.readFileSync(path.join(__dirname, 'pdf-build.json'), 'utf8'));
const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
const DATES = /\/(CreationDate|ModDate) \(D:\d{14}[+-]\d\d'\d\d'\)/g;

// The work in versions.json whose home page this is. versions.json lists all three sites' works,
// and two sites have a page at the same address, so the site is part of the match
const SITES = { 'glasscase.org': 'glasscase', 'lightkey.org': 'lightkey', 'jayspudvilas.com': 'jayspudvilas' };
function work(page) {
  const site = SITES[fs.readFileSync(path.join(root, 'CNAME'), 'utf8').trim()];
  const reg = JSON.parse(fs.readFileSync(path.join(root, 'versions.json'), 'utf8')).items;
  const key = Object.keys(reg).find(k => reg[k].home === `${site}:${page}`);
  if (!key) throw new Error(`${page} is not the home page of any work in versions.json`);
  return { key, ...reg[key] };
}

// The day the page says its current version came out, as 2026-12-31. The page's version history is
// the only place that date is kept, and it is in front of the reader
function versionDay(page) {
  const item = work(page);
  const html = fs.readFileSync(path.join(root, page), 'utf8');
  const v = item.version.replace(/\./g, '\\.');
  const m = new RegExp(`(?:Alpha|Version)\\s+${v}(?![\\d.])\\s*(?:</[a-z0-9]+>)?\\s*,\\s*(\\d{1,2})(?:&nbsp;|\\s)+(${MONTHS.join('|')})(?:&nbsp;|\\s)+(\\d{4})`).exec(html);
  if (!m) throw new Error(`${page} does not give a date for ${item.name} ${item.version} in its version history, so its PDFs cannot be dated`);
  return `${m[3]}-${String(MONTHS.indexOf(m[2]) + 1).padStart(2, '0')}-${m[1].padStart(2, '0')}`;
}

// Melbourne's distance from UTC on that day, the way a PDF writes it: +11'00' in summer, +10'00' in winter
function offset(day) {
  const said = new Intl.DateTimeFormat('en-AU', { timeZone: 'Australia/Melbourne', timeZoneName: 'longOffset' }).format(new Date(day + 'T12:00:00Z'));
  const m = /GMT([+-])(\d\d):(\d\d)/.exec(said);
  if (!m) throw new Error(`could not work out Melbourne's time zone for ${day}`);
  return `${m[1]}${m[2]}'${m[3]}'`;
}

const when = day => `D:${day.replace(/-/g, '')}000000${offset(day)}`;

// The PDF with both its dates set to the start of that day in Melbourne. Nothing else changes
function stamp(pdf, day) {
  if (!/^\d{4}-\d\d-\d\d$/.test(day)) throw new Error(`not a day: ${day}`);
  let n = 0;
  const out = Buffer.from(pdf.toString('latin1').replace(DATES, (all, name) => { n += 1; return `/${name} (${when(day)})`; }), 'latin1');
  if (n !== 2) throw new Error(`a PDF from this browser has two dates. This one has ${n}, so it was not stamped`);
  if (out.length !== pdf.length) throw new Error('stamping changed the length of the PDF');
  return out;
}

// The PDF with its dates taken out: two prints of the same page by the same browser are equal after this
const undated = pdf => pdf.toString('latin1').replace(/\/(CreationDate|ModDate)\s*\(D:[^)]*\)/g, '');

const producer = pdf => (/\/Producer \(([^)]*)\)/.exec(pdf.toString('latin1')) || [])[1] || 'unknown';
const pinned = pdf => producer(pdf) === PIN.producer;
const dates = pdf => (pdf.toString('latin1').match(DATES) || []).map(d => d.slice(d.indexOf('(') + 1, -1));

module.exports = { PIN, launch, work, versionDay, when, stamp, undated, producer, pinned, dates };
