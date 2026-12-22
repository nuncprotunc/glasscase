#!/usr/bin/env node
/* Tests the law-watch light the way a reader sees it, in a browser, when the daily reading is late,
   missing, broken or unreachable. The light must never stay green when nobody can confirm it.
     node scripts/test-law-light.js      Needs Playwright with Chromium. Run by the Checks workflow. */
const http = require('http'), fs = require('fs'), path = require('path');
let chromium;
try { ({ chromium } = require('playwright')); } catch (e) { ({ chromium } = require(path.join(require('child_process').execSync('npm root -g').toString().trim(), 'playwright'))); }
const ROOT = path.resolve(__dirname, '..');
const TYPES = { '.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript', '.svg': 'image/svg+xml', '.png': 'image/png', '.woff2': 'font/woff2', '.json': 'application/json' };
const PAGE = '/' + Object.keys(JSON.parse(fs.readFileSync(path.join(ROOT, 'currency.json'))).pages)[0].replace(/index\.html$/, '').replace(/\.html$/, '');
const real = JSON.parse(fs.readFileSync(path.join(ROOT, 'law-status.json')));
const iso = d => new Date(Date.now() - d * 864e5).toISOString().slice(0, 10);
const aged = (days, only) => { const s = JSON.parse(JSON.stringify(real)); let n = 0; for (const k in s.laws) if (s.laws[k].last_read) s.laws[k].last_read = iso(only && n++ ? 0 : days); return JSON.stringify(s); };
const send = body => r => r.fulfill({ status: 200, contentType: 'application/json', body });
const CASES = [
  ['read today', send(aged(0)), 'green'], ['read six days ago', send(aged(6)), 'green'],
  ['the daily job stopped nine days ago', send(aged(9)), 'amber'],
  ['the file of readings is missing', r => r.fulfill({ status: 404, body: 'no' }), 'amber'],
  ['the file is broken', send('{"laws": '), 'amber'], ['the file is empty', send('{}'), 'amber'],
  ['a web page came back in its place', r => r.fulfill({ status: 200, contentType: 'text/html', body: '<h1>x</h1>' }), 'amber'],
  ['the connection dropped', r => r.abort(), 'amber'], ['a server error', r => r.fulfill({ status: 503, body: '' }), 'amber'],
];
(async () => {
  const server = http.createServer((q, r) => { const p = decodeURIComponent(q.url.split('?')[0]); for (const c of [p, p + '.html', path.join(p, 'index.html')]) { const f = path.join(ROOT, c); if (f.startsWith(ROOT) && fs.existsSync(f) && fs.statSync(f).isFile()) { r.writeHead(200, { 'Content-Type': TYPES[path.extname(f)] || 'application/octet-stream' }); return fs.createReadStream(f).pipe(r); } } r.writeHead(404); r.end(); });
  await new Promise(ok => server.listen(0, '127.0.0.1', ok));
  const at = `http://127.0.0.1:${server.address().port}`, b = await chromium.launch(), bad = [];
  const see = p => p.evaluate(() => [...document.querySelectorAll('.law-watch__s')].filter(e => e.getClientRects().length).map(e => ({ green: /law-watch--(ok|from|reviewed)/.test(e.className), red: /law-watch--red/.test(e.className), text: e.innerText.trim() })));
  for (const [name, answer, want] of CASES) {
    const p = await b.newPage(); await p.route('**/law-status.json*', answer); await p.goto(at + PAGE, { waitUntil: 'load' }); await p.waitForTimeout(400);
    const l = (await see(p)).filter(x => !x.red), good = l.length && (want === 'green' ? l.every(x => /Confirmed/.test(x.text) || !x.green) : l.every(x => !x.green));
    console.log(`${good ? 'ok    ' : 'FAILED'} ${name}: ${want}. "${(l[0] || { text: 'no light' }).text}"`); if (!good) bad.push(name); await p.close();
  }
  const c = await b.newContext({ javaScriptEnabled: false }), p = await c.newPage(); await p.goto(at + PAGE, { waitUntil: 'load' });
  const t = (await p.content()).match(/today’s reading needs JavaScript/); console.log(`${t ? 'ok    ' : 'FAILED'} without JavaScript, the light says it cannot check today's reading`); if (!t) bad.push('no JavaScript');
  await b.close(); server.close();
  if (bad.length) { console.log(`\n${bad.length} test(s) failed.`); process.exit(1); }
  console.log(`\nLight tests passed on ${PAGE}. It is never green when nobody can confirm it.`);
})();
