#!/usr/bin/env node
/* Prints the position paper as two PDFs, light and dark, from the page itself.

     node scripts/build-position-pdf.js              print both and check them
     node scripts/build-position-pdf.js --check      check the PDFs already in position/
     node scripts/build-position-pdf.js --out=built  print both under built/position/ and check those

   Each PDF is the real page in the site's own theme (dark by default, light
   with data-theme="light"), never a set of colours laid over the other theme:
   an overlay changes the backgrounds and leaves the wrong inks on them.
   Reprint after any change to position/index.html or its styles, so the PDFs
   do not fall behind the page.

   After printing, each PDF has to pass:
     1. Readable    every run of text at the contrast below, measured from the
                    PDF by scripts/pdf-contrast.py
     2. Accessible  tagged, with its language, so a screen reader gets the
                    headings and the reading order
     3. Same paper  the light and dark PDFs have the same pages and words

   The same page always gives the same PDF, byte for byte (scripts/pdf-build.js says how): a new,
   empty browser profile for each PDF, every font loaded before anything is printed, each link
   drawn as one box, and both dates set to the day the version came out. GitHub runs this with
   the pinned browser. Those are the copies that go in the repository.

   Needs Playwright (npm i -g playwright) and Python with PyMuPDF. */
const fs = require('node:fs');
const path = require('node:path');
const { execFileSync, spawnSync } = require('node:child_process');
const build = require('./pdf-build.js');

const SITE = {
  origin: 'https://glasscase.test',
  themeKey: 'glasscase-theme',
  level: 'AA',
  scale: 0.8,
  out: { light: 'position/GlassCase_Position_Paper_Light.pdf', dark: 'position/GlassCase_Position_Paper_Dark.pdf' },
  page: { light: '#FFFFFF', dark: '#0F1730' },
  css: `
    /* Cover: one centred column, mark a little smaller, author line at the foot of the page */
    :root .hero { position: relative; min-height: calc((297mm - 26mm) / GCSC - 4px); align-content: center; justify-items: center; text-align: center; padding: 0 var(--gutter) 96px; grid-template-columns: minmax(0, 1fr); }
    :root .hero .pos-mark { grid-column: 1; grid-row: auto; order: -1; width: 240px; max-width: 240px; margin: 0 0 40px; }
    :root .hero h1 { font-size: 86px; text-align: center; }
    :root .hero-sub { max-width: 620px; text-align: center; }
    :root .keyword-strip { margin-top: 36px; }
    :root .hero-meta { position: absolute; left: 0; right: 0; bottom: 0; margin: 0; text-align: center; }
    :root .s, :root .closing { break-before: page; padding-top: 8px; }
    :root .s + .s { border-top: 0; }
    :root .s > .s-label { padding-top: 14px; border-top: 3px solid var(--heavy); }
    details.ev > *:not(summary) { display: block; }
    :root .ev-box, :root .ev-box p { font-size: 12.5px; line-height: 1.5; }
    :root .s { padding-bottom: 0; }
    .pre-footer-meta { break-before: avoid; }
    /* Reading aids were added to the web page after the paper was published. The PDF stays as published. */
    .plain-summary, .reading-aid { display: none !important; }
  `,
};

// What the paper leaves out of the page, and how it breaks across sheets
const COMMON = `
  @page { size: A4; margin: 14mm 0 12mm; background: PAGEBG; }
  html, body { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  #shared-header, #shared-mobile-menu, #lk-nav, .site-header, header.site-header, footer, #shared-footer, #lk-footer,
  .consent-banner, [class*="consent"], .skip-link, .pdf-downloads, .hero-doi, .pos-cover__doi, .scroll-cue,
  .progress-bar, .evidence-toggle, .nav-hint, .sibling, .back-to-top { display: none !important; }
  *, *::before, *::after { animation-duration: 0.01ms !important; animation-delay: 0s !important; transition: none !important; }
  .evidence-content { display: block !important; }
  a { text-decoration-thickness: 1px; }
  /* The new-tab arrow means nothing on paper */
  a[target="_blank"]::after { content: none !important; }
  /* Each link is one clickable box. Without this the browser sometimes drew a link that holds
     italics as one box and sometimes as two (about one print in four), so two prints of the same
     page were different files. An outline nobody can see makes the browser treat every link as one
     box. Nothing moves, nothing looks different, and the words stay in the same order inside the
     file. (position: relative also worked, and moved every link's words to the end of its page
     inside the file, so it was not used.) */
  a[href] { outline: 1px solid transparent; }
`;

const root = path.resolve(__dirname, '..');
const TYPES = { '.html': 'text/html', '.css': 'text/css', '.js': 'application/javascript', '.json': 'application/json', '.svg': 'image/svg+xml',
  '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.woff2': 'font/woff2', '.ico': 'image/x-icon' };

function playwright() {
  try { return require('playwright'); }
  catch { return require(path.join(execFileSync('npm', ['root', '-g'], { encoding: 'utf8' }).trim(), 'playwright')); }
}

async function print(browser, theme) {
  const ctx = await browser.newContext({ viewport: { width: Math.round(794 / SITE.scale), height: Math.round(1123 / SITE.scale) }, reducedMotion: 'reduce' });
  // The site's own files, and nothing from anywhere else
  await ctx.route('**/*', async route => {
    const url = new URL(route.request().url());
    if (url.origin !== SITE.origin) return route.abort();
    let file = path.join(root, decodeURIComponent(url.pathname));
    if (url.pathname.endsWith('/')) file = path.join(file, 'index.html');
    try { await route.fulfill({ body: fs.readFileSync(file), contentType: TYPES[path.extname(file)] || 'application/octet-stream' }); }
    catch { await route.fulfill({ status: 404, body: '' }); }
  });
  await ctx.addInitScript(([key, value]) => {
    try { localStorage.setItem(key, value); localStorage.setItem('analytics_consent', 'declined'); } catch (e) {}
  }, [SITE.themeKey, theme]);
  const p = await ctx.newPage();
  await p.goto(SITE.origin + '/position/', { waitUntil: 'networkidle' });
  await p.emulateMedia({ media: 'screen', reducedMotion: 'reduce' });
  await p.evaluate(() => document.fonts.ready);
  await p.evaluate(() => document.querySelectorAll('details').forEach(d => { d.open = true; }));
  const set = await p.evaluate(() => document.documentElement.getAttribute('data-theme') === 'light' ? 'light' : 'dark');
  if (set !== theme) throw new Error(`asked for the ${theme} theme, the page is in ${set}`);
  await p.addStyleTag({ content: (COMMON.replace('PAGEBG', SITE.page[theme]) + SITE.css).replace(/GCSC/g, String(SITE.scale)) });
  // Every font the page declares is loaded, and the page has drawn twice, before anything is printed
  await p.evaluate(async () => {
    await Promise.all([...document.fonts].map(f => f.load().catch(() => {})));
    await document.fonts.ready;
    await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)));
  });
  await p.waitForTimeout(600);
  const pdf = await p.pdf({ format: 'A4', printBackground: true, preferCSSPageSize: true, scale: SITE.scale, tagged: true, outline: true });
  await ctx.close();
  return build.stamp(pdf, build.versionDay('position/index.html'));
}

function words(file) {
  const out = spawnSync('pdftotext', ['-layout', file, '-'], { encoding: 'utf8', maxBuffer: 1 << 26 });
  return out.status === 0 ? out.stdout.replace(/\s+/g, ' ').trim() : null;
}

(async () => {
  const check = process.argv.includes('--check');
  // --out=DIR writes the PDFs under DIR instead of this folder
  const out = path.resolve((process.argv.find(a => a.startsWith('--out=')) || '').slice(6) || root);
  const files = { light: path.join(out, SITE.out.light), dark: path.join(out, SITE.out.dark) };
  const problems = [];
  if (!check) {
    const browser = await playwright().chromium.launch();
    try {
      for (const theme of ['light', 'dark']) {
        const pdf = await print(browser, theme);
        const same = fs.existsSync(files[theme]) && pdf.equals(fs.readFileSync(files[theme]));
        fs.mkdirSync(path.dirname(files[theme]), { recursive: true });
        if (!same) fs.writeFileSync(files[theme], pdf);
        console.log(`${SITE.out[theme]}: ${same ? 'unchanged' : 'written'}, by ${build.producer(pdf)}`);
        if (!build.pinned(pdf)) console.log(`  Not the pinned browser (${build.PIN.producer}): for checking only. GitHub builds the copies that go in the repository.`);
      }
    } finally { await browser.close(); }
  }
  // 1. Readable
  const run = spawnSync('python3', [path.join(__dirname, 'pdf-contrast.py'), `--level=${SITE.level}`, files.light, files.dark], { encoding: 'utf8', maxBuffer: 1 << 26 });
  const said = (run.stdout || '').split('\n').filter(Boolean);
  if (run.error || (run.status !== 0 && !said.some(l => l.startsWith('FAIL')))) problems.push('could not measure contrast: scripts/pdf-contrast.py needs python3 with PyMuPDF (pip install pymupdf)');
  for (const line of said) { if (/^(ok|FAIL)/.test(line)) console.log(line); else if (/^\s+[\d.]+:1/.test(line)) problems.push(`hard to read (needs ${SITE.level}): ${line.trim()}`); }
  // 2. Accessible
  for (const theme of ['light', 'dark']) {
    const raw = fs.readFileSync(files[theme]).toString('latin1');
    if (!/\/StructTreeRoot/.test(raw)) problems.push(`${SITE.out[theme]} is not tagged`);
    if (!/\/Lang\s*\(/.test(raw)) problems.push(`${SITE.out[theme]} does not say its language`);
  }
  // 3. Same paper
  const light = words(files.light), dark = words(files.dark);
  if (light === null || dark === null) problems.push('could not read the words in the PDFs: needs pdftotext (poppler-utils)');
  else if (light !== dark) problems.push('the light and dark PDFs do not have the same words');

  if (problems.length) { console.error(`${problems.length} problems:\n` + problems.join('\n')); process.exitCode = 1; }
  else console.log(`Both papers pass: text at ${SITE.level} contrast, tagged with their language, same words in light and dark.`);
})().catch(error => { console.error(error); process.exitCode = 1; });
