'use strict';
// Release 4, lane CU's round 1 repair (CU-r1-0-2): every selector ops/walk.cjs hands the page and every selector
// CORE-UX-DESIGN.md section 8 names, matched STRUCTURALLY - its tag, id, classes and attributes on one element, and each
// descendant and child step - against the pages the customer page draws: the shell with each view in its #main and the
// export dialog's options in their place, and the sign-in page. The views are drawn by app.js's own functions over the
// list fixtures, every encounter fixture and the release-3 document (tests/frontend/r3_document.cjs), in the states a
// selector needs (a date correction open, a passage chosen, two answers found). The account page is left out on purpose:
// its two login forms would hide a broken sign-in form, and the walk never reads it.
//
// tests/test_frontend.py hands it the selectors on stdin, as JSON {"selectors": [...]}, and holds the selectors it
// prints as matching nothing to exactly the ones drawn at run time. A list (a, b) misses only when each of its
// selectors misses; a ${...} value is given at run time, so it asks for the attribute's presence only, as a value
// holding "<" (section 8's D<n>) does; section 8's a|b|c asks for each value; Playwright's :visible and a :not(...)
// are left out. A selector this reader cannot parse is printed as unreadable, never as drawn.
//
// usage: node tests/frontend/hooks_drawn.cjs [--app <app.js>] [--templates <dir holding index.html and login.html>]
const fs = require('node:fs');
const path = require('node:path');
const { El, dom, selectorSteps, matchSteps } = require('./mini_dom.cjs');
const { r3Doc } = require('./r3_document.cjs');

const ROOT = path.join(__dirname, '..', '..');
const FIXTURES = path.join(ROOT, 'tests', 'fixtures', 'customer');
const preview = require(path.join(ROOT, 'ops', 'dev_preview_server.cjs'));
const fixture = name => preview.withContractKeys(name, JSON.parse(fs.readFileSync(path.join(FIXTURES, name), 'utf8')));

function option(name, fallback) {
  const at = process.argv.indexOf(name);
  return at > 0 ? path.resolve(process.argv[at + 1]) : fallback;
}

// A template as the browser receives it, near enough for its markup: template tags dropped, a value written as "x".
function template(file) {
  return fs.readFileSync(file, 'utf8').replace(/\{%[\s\S]*?%\}/g, '').replace(/\{\{[\s\S]*?\}\}/g, 'x');
}

// `html` with the text `placeholder` - asserted to occur once, so a view whose markup moved fails here, never matching
// less - replaced by `markup`.
function fill(html, placeholder, markup) {
  const count = html.split(placeholder).length - 1;
  if (count !== 1) throw new Error(`a placeholder occurs ${count} times: ${placeholder.slice(0, 80)}`);
  return html.replace(placeholder, () => markup);
}

function pages(app, templates) {
  const shell = template(path.join(templates, 'index.html'));
  const ui = (doc, extra = {}) => ({ open: new Set(), answers: new Map(), ack: null, reconnecting: false,
    nowMs: Date.parse(doc?.progress?.server_time || '2026-11-20T00:00:00Z'), clock: 0, ...extra });
  const inShell = (main, exportsDrawn = '') => {
    const page = shell.replace(/(<main id="main"[^>]*>)[\s\S]*?(<\/main>)/, (_, open, close) => `${open}${main}${close}`);
    if (page === shell) throw new Error('the shell has no <main id="main">');
    return exportsDrawn ? fill(page, '<div id="exportOptions"></div>', `<div id="exportOptions">${exportsDrawn}</div>`) : page;
  };
  const list = fixture('encounters.json');
  const rows = list.encounters;
  const states = fixture('session.json').counts.states;
  const loading = '<p class="empty-state">Loading documents…</p>';
  const view = { state: '', sort: '-uploaded' };
  // #listMore once the automatic loads are spent (drawListMore, the page's own); a registered view's place (showView)
  const drawn = (selector, draw) => {
    const box = { hidden: true, innerHTML: '' };
    const saved = global.document;
    global.document = { querySelector: wanted => (wanted === selector ? box : null), querySelectorAll: () => [] };
    try {
      draw();
    } finally {
      global.document = saved;
    }
    return box.innerHTML;
  };
  const savedList = app.state.list;
  app.state.list = { loaded: true, loading: false, refused: '', found: null, browse: { next: 'c50', button: true, problem: '' } };
  const more = drawn('#listMore', () => app.drawListMore());
  app.state.list = savedList;
  app.state.views.set('billing', { title: 'Billing', render() {} });
  const billing = drawn('#main', () => app.showView('billing'));
  app.state.views.delete('billing');
  let overview = fill(app.overviewView(), `${app.LIST_HEADER}${loading}`, app.listBody('workspace', rows));
  overview = fill(overview, '<div class="state-tiles" id="stateTiles" hidden></div>', `<div class="state-tiles" id="stateTiles">${app.stateTiles(states)}</div>`);
  overview = fill(overview, '<div class="notice ok finished-since" id="finishedSince" role="status" hidden></div>',
    `<div class="notice ok finished-since" id="finishedSince" role="status">${app.finishedMarkup(rows, rows.length)}</div>`);
  overview = fill(overview, `<div class="sample-invite" id="recentInvite">${app.inviteMarkup(null)}</div>`, `<div class="sample-invite" id="recentInvite">${app.inviteMarkup(rows)}</div>`);
  let documents = fill(app.documentsView('documents', view), `${app.listHeader('documents', view)}${loading}`, app.listBody('documents', rows, view));
  documents = fill(documents, '<div class="list-more" id="listMore" hidden></div>', `<div class="list-more" id="listMore">${more}</div>`);
  const queue = fill(app.documentsView('queue'), `${app.LIST_HEADER}${loading}`, app.listBody('queue', rows, null, states));
  const out = { overview: inShell(overview), documents: inShell(documents), queue: inShell(queue), how: inShell(app.howItWorksView()),
    billing: inShell(billing), login: template(path.join(templates, 'login.html')) };
  for (const name of fs.readdirSync(FIXTURES).filter(file => /^encounter-.+\.json$/.test(file)).sort()) {
    const doc = fixture(name);
    out[name] = inShell(app.reviewView(doc, ui(doc)), app.exportOptions(doc));
    out[`${name} open`] = inShell(app.reviewView(doc, ui(doc, { open: new Set(['activity']), dateOpen: true })), app.exportOptions(doc, { kind: 'draft', fmt: 'pdf' }));
  }
  const r3 = r3Doc();
  const conflict = String(r3.questions[1].id);
  const both = r3Doc();  // two answers found: "Use all found answers"
  both.questions[1].found = { ...both.questions[0].found, id: 'f9800000-0000-4000-8000-0000000000a2' };
  const automatic = r3Doc();
  Object.assign(automatic.round, { automatic: true, found_used: 2 });
  out.r3 = inShell(app.reviewView(r3, ui(r3)), app.exportOptions(r3));
  out['r3 date'] = inShell(app.reviewView(r3, ui(r3, { dateOpen: true, date: '2026-11-07' })));
  out['r3 chosen'] = inShell(app.reviewView(r3, ui(r3, { picks: new Map([[conflict, 'option:0']]) })));
  out['r3 other'] = inShell(app.reviewView(r3, ui(r3, { picks: new Map([[conflict, 'other']]) })));
  out['r3 changes'] = inShell(app.reviewView(r3, ui(r3, { changes: new Map([['f9800000-0000-4000-8000-000000000003', 'His words.']]) })));
  out['r3 both found'] = inShell(app.reviewView(both, ui(both)));
  out['r3 automatic'] = inShell(app.reviewView(automatic, ui(automatic)));
  return out;
}

// One selector as this reader asks it: [alternatives (a list's), each [its variants (section 8's a|b|c), each a
// selector this reader's matcher takes]].
function readSelector(selector) {
  return selector.replace(/\$\{[^}]*\}/g, '\u0000').split(',').map(part => part.trim()).filter(Boolean).map(part => {
    const plain = part.replace(/:visible/g, '').replace(/:not\([^)]*\)/g, '')
      .replace(/\[([\w-]+)=("?)([^\]"]*)\2\]/g, (_, name, quote, value) => (!value || /[\u0000<]/.test(value) ? `[${name}]` : `[${name}="${value}"]`))
      .replace(/\u0000/g, '');
    const listed = /\[([\w-]+)="([^"]*\|[^"]*)"\]/.exec(plain);
    return listed ? listed[2].split('|').map(value => plain.replace(listed[0], `[${listed[1]}="${value}"]`)) : [plain];
  });
}

function unmatched(selectors, roots) {
  const elements = roots.flatMap(root => [...root.walk()]);
  const drawn = steps => elements.some(el => el instanceof El && matchSteps(el, steps));
  const missing = [];
  const unreadable = [];
  for (const selector of selectors) {
    let alternatives;
    try {
      alternatives = readSelector(selector).map(variants => variants.map(selectorSteps));
    } catch (error) {
      unreadable.push(`${selector}: ${error.message}`);
      continue;
    }
    if (!alternatives.length || !alternatives.some(variants => variants.every(drawn))) missing.push(selector);
  }
  return { missing, unreadable };
}

if (require.main === module) {
  const app = require(option('--app', path.join(ROOT, 'studio', 'static', 'studio', 'app.js')));
  const templates = option('--templates', path.join(ROOT, 'studio', 'templates', 'studio'));
  const asked = JSON.parse(fs.readFileSync(0, 'utf8'));
  const drawnPages = pages(app, templates);
  const roots = Object.values(drawnPages).map(dom);
  const result = unmatched(asked.selectors, roots);
  process.stdout.write(`${JSON.stringify({ pages: Object.keys(drawnPages).length, elements: roots.reduce((sum, root) => sum + [...root.walk()].length, 0), ...result })}\n`);
}

module.exports = { pages, readSelector, unmatched, template };
