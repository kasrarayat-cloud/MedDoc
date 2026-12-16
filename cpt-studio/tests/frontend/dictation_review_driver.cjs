'use strict';
// Dictation Studio's sign repair (DICT-R-4, DICT-R-5): the page's own code - the shipped dictation.js, required as is -
// driven over one real detail answer, for tests/test_dictation_sign_path.py, as tests/frontend/row_text.cjs drives
// app.js for release 2's search test. It reads one JSON object on stdin:
//   {"detail": <GET /api/dictations/<id>'s answer>, "dataset": <the page shell's body data-* attributes>, "action": A}
// and writes one JSON object on stdout. A is one of:
//   {"kind": "draw"}   -> {"lines": [each line's text as the page reads back what it drew (its own drawnLines: a line's
//                         drawn text; a table row's line rebuilt from the cells and column titles it drew, lane B's T8),
//                         or null when what it drew cannot be read as the note's lines], "tables": [each table the review
//                         screen draws, read from its markup: {"titles": [its column headers' texts], "numbers": [its
//                         row headers' texts, lane B's B6e: D843 (C)], "rows": [[each row's cells' words, in its
//                         order]]}], "buttons": [{"dataset": {...}, "label": "..."} for every
//                         button the review screen draws], "count": openCount(review), "sign_box": signBoxText(review)}
//   {"kind": "click", "dataset": {...}, "typed": "..."}
//                      -> the page's own click on a button with that dataset (and, when the click opens a box, the
//                         typed words then its Save): {"requests": [{"url", "method", "headers", "body"} for every
//                         request it sent but the detail read it then makes], "ask": [entry ids] or null}
//   {"kind": "digest"} -> {"body": the sign request's body as the page builds it (signGo), sent or not}
//   {"kind": "signed"} -> {"html": signedView(detail)}
//   {"kind": "swap-cells", "line": n, "cells": [a, b]}
//                      -> lane B's T8 (N12): the drawn row of review line n with its cells a and b drawn swapped (a
//                         value drawn under another column), then the page's own Sign and its box's Sign: {"swapped":
//                         whether the drawing held those two cells, "drawn": drawnNote(review) over that drawing, or
//                         null, "requests": [...], "error": the note's error box's words}
//   {"kind": "edit-then-sign", "dataset": {...}, "typed": "..."}
//                      -> the review repair's ID-1 and PAGE-2: the page's own click on that Edit button, the typed
//                         words left in its box unsaved, then Sign and the dialog's Sign: {"requests": [...], "lines":
//                         [the line texts then drawn], "sign_disabled": the drawn Sign button's disabled attribute,
//                         "box": the box's words, "error": the note's error box's words}
// The document is the page's own drawing (tests/frontend/mini_dom.cjs over what the page last drew into #main), so the
// page reads back exactly what it drew: its Sign hashes the drawn lines (drawnNote), never the payload's.
// Every request is answered 200 here (a POST with {}, the detail read with the detail given): the Python test sends
// each recorded request to the real server itself and reads the next detail from it. Synthetic data only; nothing is
// written anywhere.
const fs = require('fs');
const path = require('path');

const D = require(path.join(__dirname, '..', '..', 'dictation', 'static', 'dictation', 'dictation.js'));
const { dom } = require(path.join(__dirname, 'mini_dom.cjs'));

const DECODED = { '&amp;': '&', '&lt;': '<', '&gt;': '>', '&quot;': '"', '&#x27;': "'", '&#x60;': '`' };
const decode = value => value.replace(/&(?:amp|lt|gt|quot|#x27|#x60);/g, entity => DECODED[entity]);

function buttonsOf(html) {
  return [...html.matchAll(/<button\b([^>]*)>([\s\S]*?)<\/button>/g)].map(([, attributes, label]) => {
    const dataset = {};
    for (const [, name, value] of attributes.matchAll(/\bdata-([a-z]+)="([^"]*)"/g)) dataset[name] = decode(value);
    return { dataset, label: decode(label.replace(/<[^>]*>/g, '')) };
  });
}

async function settle(rounds = 12) {
  for (let i = 0; i < rounds; i++) await new Promise(resolve => setImmediate(resolve));
}

async function main() {
  const input = JSON.parse(fs.readFileSync(0, 'utf8'));
  const detail = input.detail;
  const requests = [];
  const box = { value: '', focus() {} };
  // the drawn page: #main's markup, parsed again at every draw; an element as the page reads one (its text, its
  // disabled and hidden state, the error box's words); a selector mini_dom does not read finds nothing
  let root = dom('');
  const shown = { error: '' };
  const main = { html: '', set innerHTML(html) { this.html = String(html); root = dom(this.html); }, get innerHTML() { return this.html; } };
  const wrap = element => (element ? {
    get textContent() { return element.text; },
    set textContent(value) { if (element.attrs.id === 'noteError') shown.error = String(value); },
    get disabled() { return element.attr('disabled') !== null; }, set disabled(value) { if (value) element.attrs.disabled = ''; else delete element.attrs.disabled; },
    hidden: element.attr('hidden') !== null, focus() {}, setAttribute() {},
    // an element's own scoped query, as a browser's (release 4.5, D958: the page reads a cell's drawn bold run back)
    querySelector(selector) { try { return wrap(element.one(selector)); } catch { return null; } },
  } : null);
  const find = selector => { try { return root.all(selector); } catch { return []; } };
  const doc = { cookie: '', querySelector: selector => (selector === '#lineEdit' ? box : selector === '#main' ? main : wrap(find(selector)[0])),
    querySelectorAll: selector => find(selector).map(wrap) };
  Object.assign(D.env, {
    fetch: (url, init = {}) => {
      const method = init.method || 'GET';
      requests.push({ url, method, headers: { ...(init.headers || {}) }, body: init.body === undefined ? null : init.body });
      return Promise.resolve({
        status: 200, ok: true, redirected: false, url,
        headers: { get: name => (String(name).toLowerCase() === 'content-type' ? 'application/json' : null) },
        json: async () => (method === 'GET' ? detail : {}),
        arrayBuffer: async () => new ArrayBuffer(0),
      });
    },
    document: () => doc, setTimeout: () => 0, clearTimeout: () => {}, listen: () => {},
    storage: () => null, BroadcastChannel: () => null,
  });
  D.page.shell = D.readShell(input.dataset || {});
  D.page.dictation = detail;
  D.page.dictationId = detail.id;
  D.page.screen = 'note';
  main.innerHTML = D.noteView(D.page.shell, detail, D.page);  // the screen as the page drew it
  const action = input.action || {};
  const review = detail.review || {};
  let out;
  if (action.kind === 'draw') {
    const html = D.noteView(D.page.shell, detail, D.page);
    out = {
      // the page's own reading of its drawing (a page before T8 reads it by its drawnNote, whose lines are each a span)
      lines: typeof D.drawnLines === 'function' ? D.drawnLines(review) : (D.drawnNote(review)?.split('\n') ?? null),
      tables: find('#noteLines table').map(table => ({ titles: table.all('th[scope="col"]').map(th => th.text),
        numbers: table.all('th[scope="row"]').map(th => th.text),
        rows: table.all('tbody tr').map(row => row.all('.cell-text').map(span => span.text)) })),
      buttons: buttonsOf(html), count: D.openCount(review), sign_box: D.signBoxText(review),
      // release 4.5 (D958): the digest the page's Sign carries of this drawing - its drawn note and its bold runs
      digest: D.textDigest((typeof D.signedText === 'function' ? D.signedText(review) : D.drawnNote(review)) ?? ''),
    };
  } else if (action.kind === 'click') {
    // the Sign box's own Sign is clicked as the doctor reaches it: Sign opens the box first (its Sign signs the drawing
    // the box named, and nothing without it: SG-1, PA-8 of the review repair's own attack)
    if (action.dataset && action.dataset.action === 'sign-go') {
      D.onClick({ target: { closest: () => ({ dataset: { action: 'sign' } }) } });
      await settle();
    }
    D.onClick({ target: { closest: () => ({ dataset: action.dataset }) } });
    await settle();
    if (D.page.editing && typeof action.typed === 'string') {
      box.value = action.typed;
      D.onClick({ target: { closest: () => ({ dataset: { action: 'save-line' } }) } });
      await settle();
    }
    out = { requests: requests.filter(request => request.method !== 'GET'), ask: D.page.ask ? D.page.ask.entries.map(entry => entry.id) : null };
  } else if (action.kind === 'digest') {
    // release 4.5 (D958): what the page signs - the drawn note and its bold runs (signedText) - on a page that has it
    const signed = typeof D.signedText === 'function' ? D.signedText(review) : D.drawnNote(review);
    out = { body: JSON.stringify({ shown_sha256: D.textDigest(signed ?? D.shownText(review)) }) };
  } else if (action.kind === 'edit-then-sign') {
    D.onClick({ target: { closest: () => ({ dataset: action.dataset }) } });
    await settle();
    box.value = String(action.typed ?? '');  // typed, never saved
    for (const step of ['sign', 'sign-go']) {
      D.onClick({ target: { closest: () => ({ dataset: { action: step } }) } });
      await settle();
    }
    const sign = find('#signButton')[0];
    out = { requests: requests.filter(request => request.method !== 'GET'), lines: find('#noteLines .line-text').map(el => el.text),
      sign_disabled: sign ? sign.attr('disabled') !== null : null, box: box.value, error: shown.error };
  } else if (action.kind === 'signed') {
    out = { html: D.signedView(detail) };
  } else if (action.kind === 'swap-cells') {
    const spans = find(`#noteLines tr[data-line="${action.line}"] .cell-text`);
    const [a, b] = (action.cells || []).map(at => spans[at]);
    const swapped = Boolean(a && b && a !== b);
    if (swapped) [a.children, b.children] = [b.children, a.children];  // the drawing changed under the page
    for (const step of ['sign', 'sign-go']) {
      D.onClick({ target: { closest: () => ({ dataset: { action: step } }) } });
      await settle();
    }
    out = { swapped, drawn: D.drawnNote(review), requests: requests.filter(request => request.method !== 'GET'), error: shown.error };
  } else {
    throw new Error('an action this driver does not know');
  }
  process.stdout.write(JSON.stringify(out));
}

main().catch(error => {
  process.stderr.write(String(error && error.stack ? error.stack : error));
  process.exit(1);
});
