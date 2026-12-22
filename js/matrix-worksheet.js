/* Consideration Matrix: the worksheet, and the folds that open when a link points inside them.
   Nothing typed here leaves the browser. It is saved only while "Keep this worksheet on this device"
   is ticked (localStorage, glasscase-matrix-worksheet), and unticking or clearing removes it. */
(function () {
  'use strict';
  var doc = document;

  /* A link to a fold opens it. Without this script the link still lands on the fold's title. */
  function openTarget() {
    var id = decodeURIComponent(location.hash.slice(1));
    var el = id && doc.getElementById(id);
    if (!el) return;
    for (var n = el; n; n = n.parentElement) if (n.tagName === 'DETAILS') n.open = true;
    if (el.tagName === 'DETAILS') el.scrollIntoView();
  }
  window.addEventListener('hashchange', openTarget);
  doc.addEventListener('click', function (e) {          // the same link twice does not change the hash
    var a = e.target.closest && e.target.closest('a[href^="#"]');
    if (a && a.getAttribute('href') === location.hash) openTarget();
  });
  openTarget();

  var ws = doc.getElementById('ws'), tpl = doc.getElementById('ws-matter');
  if (!ws || !tpl || !('content' in tpl)) return;

  var STORE = 'glasscase-matrix-worksheet';
  var $ = function (id) { return doc.getElementById(id); };
  var list = $('ws-matters'), rows = $('ws-rows'), sum = $('ws-sum'), status = $('ws-status'),
      keep = $('ws-keep'), confirmBox = $('ws-confirm'), count = 0;

  var LAW = { must: 'Must consider', may: 'May consider', not: 'Must not consider', unsure: 'Not sure yet' };
  var EV = { yes: 'Taken into account', weight: 'Taken into account, weight disputed', mention: 'Mentioned only',
             no: 'Left out', cant: 'Can’t tell' };
  var NEXT = 'Ask whether it could have changed the decision. Then check which kind of review applies to you, and its time limit.';
  var OPEN = 'if the law leaves the choice open', EVIDENCE = 'more evidence needed';
  /* Each result: title, why, what next, and the few words that go with the title in the table and on paper */
  var RESULT = {
    must: {
      yes: ['Requirement appears met', 'The law required this matter to be considered, and the record suggests it was.', 'On its own, this raises no consideration error. The decision could still be open to challenge for another reason.', 'on this matter only'],
      weight: ['A question of weight', 'It was considered, so this is not a failure to consider. How much it counts is generally for the decision-maker.', 'Check whether the Act says how much it must count. If it does not, the separate question is whether the decision is legally unreasonable.', 'not an error on its own'],
      mention: ['Look further', 'A mention does not settle it. The question is whether they understood the matter and dealt with it.', 'Read what the reasons do with it. Do they answer the point, or only list it?', 'a mention may not be enough'],
      no: ['Potential error', 'The law required this matter to be considered, and it appears to have been left out.', NEXT, 'left out a matter the law requires'],
      cant: ['Look further', 'You can’t tell yet whether the requirement was met.', 'Find out what the decision-maker had in front of them. Ask for written reasons if you can. Silence says more where the law required reasons.', EVIDENCE]
    },
    may: {
      yes: ['Permitted', 'If the law let them consider this matter without requiring it, they could take it into account.', 'On its own, this raises no consideration error.', OPEN],
      weight: ['A question of weight', 'If the law let them consider this matter, how much it counts is generally for the decision-maker.', 'The separate question is whether the decision is legally unreasonable. Disagreeing with the weight is not enough.', 'not an error on its own'],
      mention: ['Permitted', 'If the law let them consider this matter or leave it out, a bare mention is not an error.', 'On its own, this raises no consideration error.', OPEN],
      no: ['Permitted', 'If the law left the choice open, they were free to leave this matter out.', 'If it seems too important to leave out, go back to the Act. Ask whether the Act requires it, by its words or by implication.', OPEN],
      cant: ['Permitted either way', 'If the law allows either course, it makes no difference here whether the matter was considered.', 'Check that the law really leaves the choice open. Silence in the Act does not make a matter optional.', OPEN]
    },
    not: {
      yes: ['Potential error', 'The law ruled this matter out, and it appears to have been taken into account.', NEXT, 'took account of a matter the law rules out'],
      weight: ['Potential error', 'The law ruled this matter out, so it should not have counted at all, not even a little.', NEXT, 'took account of a matter the law rules out'],
      mention: ['Look further', 'Naming a matter is not the same as relying on it. They may have named it to say they put it aside.', 'Look at whether it did any work in the reasons.', 'naming a matter is not relying on it'],
      no: ['Requirement appears met', 'The law ruled this matter out, and the record suggests it was left out.', 'On its own, this raises no consideration error.', 'on this matter only'],
      cant: ['Look further', 'You can’t tell yet whether this matter played a part.', 'Look for signs in the reasons and in what was put to the decision-maker. Ask for written reasons if you can.', EVIDENCE]
    }
  };
  var UNSURE = ['Start with the law', 'You can’t judge what happened until you know what the law says about this matter.',
    'Read the section that gives the power. Look for words such as “must have regard to”, “may” or “must not be taken into account”. If it says nothing, don’t assume the matter was optional. The answer then depends on what the Act is about and what it is for.',
    'find out what the law says about this matter'];
  var NO_SOURCE = 'You have not said where the law says this. Check the Act and the relevant cases before you rely on this result.';

  function el(tag, text, cls) {
    var n = doc.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }
  function matters() { return [].slice.call(list.children); }
  function read(box) {
    var law = box.querySelector('input[data-r="law"]:checked'), ev = box.querySelector('input[data-r="ev"]:checked');
    var get = function (f) { return box.querySelector('[data-f="' + f + '"]').value.trim(); };
    return { matter: get('matter'), source: get('source'), where: get('where'), law: law ? law.value : '', ev: ev ? ev.value : '' };
  }
  function find(m) {
    if (m.law === 'unsure') return UNSURE;
    return m.law && m.ev ? RESULT[m.law][m.ev] : null;
  }
  function noSource(m) { return !!RESULT[m.law] && !m.source; }   // must, may or must not, with no section or case
  function used(m) { return !!(m.matter || m.source || m.where || m.law || m.ev); }

  function showResult(box) {
    var m = read(box), r = find(m), out = box.querySelector('.ws-result');
    var need = r && noSource(m);
    var key = r ? [m.law, m.ev, need].join() : '';
    if (out.getAttribute('data-key') === key) return;         // say it once, not on every keystroke
    out.setAttribute('data-key', key);
    out.textContent = '';
    out.hidden = !r;
    out.classList.toggle('is-error', !!r && r[0] === 'Potential error');
    if (!r) return;
    out.appendChild(el('p', 'On what you have entered', 'ws-result__pre'));
    out.appendChild(el('p', r[0], 'ws-result__title'));
    out.appendChild(el('p', r[1]));
    out.appendChild(el('p', r[2]));
    if (need) out.appendChild(el('p', NO_SOURCE, 'ws-result__need'));
  }
  function issue(m) {
    var r = find(m);
    return r ? r[0] + ': ' + r[3] + '.' + (noSource(m) ? ' ' + NO_SOURCE : '') : 'Not finished';
  }
  function evidence(m) { return [EV[m.ev] || 'Not answered', m.where].filter(Boolean).join('. '); }

  function showSummary() {
    var all = matters().map(read).filter(used);
    rows.textContent = '';
    all.forEach(function (m) {
      var tr = el('tr'); tr.setAttribute('role', 'row');
      var th = el('th', m.matter || 'Not named'); th.scope = 'row'; th.setAttribute('role', 'rowheader'); tr.appendChild(th);
      [['Source in the law', m.source || 'Not given'], ['What the law says', LAW[m.law] || 'Not answered'],
       ['What the record shows', evidence(m)], ['Possible issue', issue(m)]].forEach(function (c) {
        var td = el('td', c[1]); td.setAttribute('role', 'cell'); td.setAttribute('data-label', c[0]); tr.appendChild(td);
      });
      rows.appendChild(tr);
    });
    sum.hidden = !all.length;
  }

  function number() {
    var all = matters();
    all.forEach(function (box, i) {
      box.querySelector('h3').textContent = 'Matter ' + (i + 1);
      var b = box.querySelector('[data-remove]');
      b.hidden = all.length < 2;
      b.setAttribute('aria-label', 'Remove matter ' + (i + 1));
    });
  }
  function add(m) {
    var box = tpl.content.firstElementChild.cloneNode(true), n = ++count;
    box.querySelector('h3').id = 'ws-m' + n; box.setAttribute('aria-labelledby', 'ws-m' + n);
    ['matter', 'source', 'where'].forEach(function (f) {
      var input = box.querySelector('[data-f="' + f + '"]'), hint = box.querySelector('[data-hint="' + f + '"]');
      input.id = 'ws-' + f + n; box.querySelector('[data-for="' + f + '"]').htmlFor = input.id;
      hint.id = input.id + '-h'; input.setAttribute('aria-describedby', hint.id);
      if (m && m[f]) input.value = m[f];
    });
    [].forEach.call(box.querySelectorAll('input[type="radio"]'), function (r) {
      var group = r.name; r.setAttribute('data-r', group); r.name = 'ws-' + group + n;
      if (m && m[group] === r.value) r.checked = true;
    });
    list.appendChild(box); number(); showResult(box);
    return box;
  }

  function data() { return { decision: $('ws-decision').value, power: $('ws-power').value, matters: matters().map(read) }; }
  function save() {
    if (!keep.checked) return;
    try { localStorage.setItem(STORE, JSON.stringify(data())); }
    catch (e) {
      keep.checked = false;
      status.textContent = 'This browser would not save the worksheet. Print it or save it as a PDF instead.' + (forget() ? '' : ' ' + LEFT);
    }
  }
  /* True only when the browser confirms that no copy is left */
  var LEFT = 'It also would not confirm that an earlier copy is gone. If you kept one, clear this site’s data in your browser settings.';
  function forget() {
    try { localStorage.removeItem(STORE); return localStorage.getItem(STORE) === null; }
    catch (e) { return false; }
  }

  ws.addEventListener('input', function (e) {
    if (e.target === keep) return;
    var box = e.target.closest('.ws-matter');
    if (box) showResult(box);
    status.textContent = '';
    showSummary(); save();
  });
  keep.addEventListener('change', function () {
    if (keep.checked) { save(); if (keep.checked) status.textContent = 'Saved on this device. It saves again as you type.'; }
    else status.textContent = forget() ? 'The copy saved in this browser has been removed.' : 'This browser would not remove the saved copy, so it may still be on this device. Clear this site’s data in your browser settings to remove it.';
  });
  $('ws-add').addEventListener('click', function () { add().querySelector('[data-f="matter"]').focus(); save(); });
  list.addEventListener('click', function (e) {
    var b = e.target.closest('[data-remove]');
    if (!b) return;
    var gone = matters().indexOf(b.closest('.ws-matter')) + 1;
    b.closest('.ws-matter').remove();
    number(); showSummary(); save();
    var left = matters().length;   // the count keeps each message different, so a second removal is announced too
    status.textContent = 'Matter ' + gone + ' removed. ' + (left === 1 ? '1 matter' : left + ' matters') + ' left.';
    $('ws-add').focus();
  });
  $('ws-clear').addEventListener('click', function () { confirmBox.hidden = false; $('ws-confirm-t').focus(); });
  $('ws-clear-no').addEventListener('click', function () { confirmBox.hidden = true; $('ws-clear').focus(); });
  $('ws-clear-yes').addEventListener('click', function () {
    $('ws-decision').value = ''; $('ws-power').value = '';
    list.textContent = ''; keep.checked = false; var gone = forget(); add(); showSummary();
    confirmBox.hidden = true; status.textContent = gone ? 'Worksheet cleared. No copy is saved in this browser.' : 'Worksheet cleared on this page. This browser would not remove the saved copy, so if you kept one it may still be on this device. Clear this site’s data in your browser settings to remove it.';
    $('ws-decision').focus();
  });

  /* Printing. The worksheet is written into #ws-print, which only shows on paper, and the page is
     marked while it prints so that nothing else does. */
  var paper = $('ws-print');
  /* The paper sheet. It is built only when someone prints, and emptied afterwards. */
  function say(td, title, text) {
    td.appendChild(el('b', title));
    if (text) td.appendChild(el('span', text, 'p-more'));
    return td;
  }
  function capital(t) { return t.charAt(0).toUpperCase() + t.slice(1); }
  function fact(box, name, value, blank) {
    var d = el('div'); d.appendChild(el('dt', name));
    d.appendChild(el('dd', blank ? '\u00a0' : (value || 'Not given'), blank ? 'p-write' : ''));
    box.appendChild(d);
  }
  function ticks(td, map) { Object.keys(map).forEach(function (k) { td.appendChild(el('span', map[k], 'p-tick')); }); }
  function print(blank) {
    var d = data(), all = blank ? [] : d.matters.filter(used);
    var version = (doc.querySelector('.gc-status [data-version]') || {}).textContent || '';
    paper.textContent = '';
    var head = el('div', null, 'p-head'), brand = el('div', null, 'p-brand');
    head.appendChild(el('h1', 'Consideration Matrix worksheet', 'p-title'));
    ['.brand .mark', '.brand__name'].forEach(function (s) { var n = doc.querySelector(s); if (n) brand.appendChild(n.cloneNode(true)); });
    if (!brand.textContent.trim()) brand.appendChild(el('span', 'GlassCase'));
    head.appendChild(brand); paper.appendChild(head);
    var facts = el('dl', null, 'p-facts');
    fact(facts, 'Decision', d.decision, blank); fact(facts, 'Law that gives the power', d.power, blank);
    fact(facts, blank ? 'Date' : 'Printed', new Date().toLocaleDateString('en-AU', { day: 'numeric', month: 'long', year: 'numeric' }), blank);
    paper.appendChild(facts);
    var t = el('table', null, blank ? 'p-table p-blank' : 'p-table'), h = el('thead'), hr = el('tr'), b = el('tbody');
    ['Matter', 'Source in the law', 'What the law says', 'What the record shows', 'Possible issue'].forEach(function (x) { var th = el('th', x); th.scope = 'col'; hr.appendChild(th); });
    h.appendChild(hr); t.appendChild(h); t.appendChild(b);
    if (blank) for (var i = 1; i < 5; i++) {
      var r = el('tr'), n = el('th', String(i), 'p-num'); n.scope = 'row';
      var c = el('td'), e = el('td');
      ticks(c, LAW); ticks(e, EV); e.appendChild(el('span', 'Page or document', 'p-where'));
      [n, el('td', '\u00a0'), c, e, el('td', '\u00a0')].forEach(function (x) { r.appendChild(x); });
      b.appendChild(r);
    }
    else all.forEach(function (m) {
      var r = el('tr'), n = el('th', m.matter || 'Not named'), f = find(m), q = el('td'); n.scope = 'row';
      r.appendChild(n); r.appendChild(el('td', m.source || 'Not given')); r.appendChild(el('td', LAW[m.law] || 'Not answered'));
      r.appendChild(say(el('td'), EV[m.ev] || 'Not answered', m.where));
      if (f) say(q, f[0], capital(f[3]) + '.' + (noSource(m) ? ' ' + NO_SOURCE : '')); else say(q, 'Not finished');
      if (f && /^Potential error/.test(f[0])) q.className = 'p-flag';
      r.appendChild(q); b.appendChild(r);
    });
    paper.appendChild(t);
    if (blank) {
      var key = el('dl', null, 'p-key');
      [['Potential error', 'The law says must consider and it was left out, or the law says must not consider and it was taken into account.'],
       ['Look further', 'It was only mentioned, or you can\u2019t tell what happened.'],
       ['Permitted either way', 'The law says may consider, and really leaves the choice open.'],
       ['Not an error on its own', 'You disagree with how much weight it was given.']].forEach(function (x) {
        var d = el('div'); d.appendChild(el('dt', x[0])); d.appendChild(el('dd', x[1])); key.appendChild(d);
      });
      paper.appendChild(key);
    }
    var foot = el('div', null, 'p-foot'), credit = el('p');
    foot.appendChild(el('p', 'This worksheet lists possible issues to look into. It does not decide whether a decision was lawful, and it is not legal advice.'
      + (blank ? ' If you can\u2019t name a section or a case, check the law before you rely on any result.' : '')));
    credit.appendChild(el('b', 'GlassCase Consideration Matrix' + (version ? ' ' + version : '')));
    credit.appendChild(el('span', 'glasscase.org/consideration-matrix'));
    foot.appendChild(credit); paper.appendChild(foot);
    doc.documentElement.setAttribute('data-print', blank ? 'blank' : 'worksheet');
    window.print();
  }
  window.addEventListener('afterprint', function () { doc.documentElement.removeAttribute('data-print'); paper.textContent = ''; });
  $('ws-printit').addEventListener('click', function () {
    if (!matters().map(read).some(used)) { status.textContent = 'There is nothing to print yet. Fill in a matter, or print a blank worksheet.'; return; }
    status.textContent = ''; print(false);
  });
  $('ws-blank').addEventListener('click', function () { print(true); });

  /* Start: bring back a kept worksheet, or open with one empty matter */
  var saved = null;
  try { saved = JSON.parse(localStorage.getItem(STORE)); } catch (e) { saved = null; }
  if (saved && Array.isArray(saved.matters)) {
    $('ws-decision').value = String(saved.decision || ''); $('ws-power').value = String(saved.power || '');
    saved.matters.forEach(function (m) { if (m) add(m); });
    keep.checked = true;
  }
  if (!matters().length) add();
  showSummary();
  ws.hidden = false;
})();
