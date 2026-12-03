'use strict';
// Dictation Studio's sign repair (DICT-R-4, DICT-R-5): the page's own code - the shipped dictation.js, required as is -
// driven over one real detail answer, for tests/test_dictation_sign_path.py, as tests/frontend/row_text.cjs drives
// app.js for release 2's search test. It reads one JSON object on stdin:
//   {"detail": <GET /api/dictations/<id>'s answer>, "dataset": <the page shell's body data-* attributes>, "action": A}
// and writes one JSON object on stdout. A is one of:
//   {"kind": "draw"}   -> {"lines": [each line's text exactly as noteView draws it, its markup taken away and its
//                         characters decoded], "buttons": [{"dataset": {...}, "label": "..."} for every button the
//                         review screen draws], "count": openCount(review), "sign_box": signBoxText(review)}
//   {"kind": "click", "dataset": {...}, "typed": "..."}
//                      -> the page's own click on a button with that dataset (and, when the click opens a box, the
//                         typed words then its Save): {"requests": [{"url", "method", "headers", "body"} for every
//                         request it sent but the detail read it then makes], "ask": [entry ids] or null}
//   {"kind": "digest"} -> {"body": the sign request's body as the page builds it (signGo), sent or not}
//   {"kind": "signed"} -> {"html": signedView(detail)}
// Every request is answered 200 here (a POST with {}, the detail read with the detail given): the Python test sends
// each recorded request to the real server itself and reads the next detail from it. Synthetic data only; nothing is
// written anywhere.
const fs = require('fs');
const path = require('path');

const D = require(path.join(__dirname, '..', '..', 'dictation', 'static', 'dictation', 'dictation.js'));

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
  const doc = { cookie: '', querySelector: selector => (selector === '#lineEdit' ? box : null), querySelectorAll: () => [] };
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
  const action = input.action || {};
  const review = detail.review || {};
  let out;
  if (action.kind === 'draw') {
    const html = D.noteView(D.page.shell, detail, D.page);
    out = {
      lines: [...html.matchAll(/<span class="line-text">([^<]*)<\/span>/g)].map(match => decode(match[1])),
      buttons: buttonsOf(html), count: D.openCount(review), sign_box: D.signBoxText(review),
    };
  } else if (action.kind === 'click') {
    D.onClick({ target: { closest: () => ({ dataset: action.dataset }) } });
    await settle();
    if (D.page.editing && typeof action.typed === 'string') {
      box.value = action.typed;
      D.onClick({ target: { closest: () => ({ dataset: { action: 'save-line' } }) } });
      await settle();
    }
    out = { requests: requests.filter(request => request.method !== 'GET'), ask: D.page.ask ? D.page.ask.entries.map(entry => entry.id) : null };
  } else if (action.kind === 'digest') {
    out = { body: JSON.stringify({ shown_sha256: D.textDigest(D.shownText(review)) }) };
  } else if (action.kind === 'signed') {
    out = { html: D.signedView(detail) };
  } else {
    throw new Error('an action this driver does not know');
  }
  process.stdout.write(JSON.stringify(out));
}

main().catch(error => {
  process.stderr.write(String(error && error.stack ? error.stack : error));
  process.exit(1);
});
