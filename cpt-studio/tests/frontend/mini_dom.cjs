'use strict';
// A small DOM over the customer page's own markup - tag, #id, .class, [attr], [attr="value"], descendant and child -
// shared by tests/frontend/app.test.cjs and the structural hook reader tests/frontend/hooks_drawn.cjs, so the two read
// a page with one matcher (release 4, lane CU's round 1 repair, CU-r1-0-2; moved from app.test.cjs byte for byte).

const VOID = new Set(['area', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track', 'wbr']);
const ENTITIES = { '&amp;': '&', '&lt;': '<', '&gt;': '>', '&quot;': '"', '&#x27;': "'", '&#x60;': '`' };
const decode = value => value.replace(/&(?:amp|lt|gt|quot|#x27|#x60);/g, entity => ENTITIES[entity]);

class El {
  constructor(tag, attrs, parent) {
    this.tag = tag;
    this.attrs = attrs;
    this.parent = parent;
    this.children = [];
  }

  get text() { return this.children.map(child => (typeof child === 'string' ? child : child.text)).join(''); }

  attr(name) { return Object.hasOwn(this.attrs, name) ? this.attrs[name] : null; }

  * walk() {
    for (const child of this.children) {
      if (child instanceof El) {
        yield child;
        yield* child.walk();
      }
    }
  }

  all(selector) {
    const parsed = selectorSteps(selector);
    return [...this.walk()].filter(el => matchSteps(el, parsed));
  }

  one(selector) { return this.all(selector)[0] || null; }
}

function compound(part) {
  const out = { tag: null, id: null, classes: [], attrs: [] };
  let rest = part;
  const tag = /^[a-z][a-z0-9-]*/i.exec(rest);
  if (tag) {
    out.tag = tag[0].toLowerCase();
    rest = rest.slice(tag[0].length);
  }
  while (rest) {
    let m;
    if ((m = /^#([\w-]+)/.exec(rest))) out.id = m[1];
    else if ((m = /^\.([\w-]+)/.exec(rest))) out.classes.push(m[1]);
    else if ((m = /^\[([\w-]+)(?:="([^"]*)")?\]/.exec(rest))) out.attrs.push([m[1], m[2]]);
    else throw new Error(`selector part not understood: ${rest}`);
    rest = rest.slice(m[0].length);
  }
  return out;
}

function selectorSteps(selector) {
  const out = [];
  let combinator = ' ';
  for (const token of selector.trim().replace(/\s*>\s*/g, ' > ').split(/\s+/)) {
    if (token === '>') {
      combinator = '>';
      continue;
    }
    out.push([combinator, compound(token)]);
    combinator = ' ';
  }
  return out;
}

function matchCompound(el, part) {
  if (part.tag && el.tag !== part.tag) return false;
  if (part.id && el.attrs.id !== part.id) return false;
  const classes = (el.attrs.class || '').split(/\s+/);
  if (part.classes.some(name => !classes.includes(name))) return false;
  return part.attrs.every(([name, value]) => Object.hasOwn(el.attrs, name) && (value === undefined || el.attrs[name] === value));
}

function matchSteps(el, parsed, index = parsed.length - 1) {
  const [combinator, part] = parsed[index];
  if (!(el instanceof El) || el.tag === '#root' || !matchCompound(el, part)) return false;
  if (index === 0) return true;
  if (combinator === '>') return matchSteps(el.parent, parsed, index - 1);
  for (let up = el.parent; up; up = up.parent) if (matchSteps(up, parsed, index - 1)) return true;
  return false;
}

function dom(html) {
  const root = new El('#root', {}, null);
  let node = root;
  const token = /<(\/?)([a-zA-Z][a-zA-Z0-9-]*)((?:\s+[^\s=>/]+(?:\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+))?)*)\s*(\/?)>|([^<]+)/g;
  for (const m of html.matchAll(token)) {
    if (m[5] !== undefined) {
      node.children.push(decode(m[5]));
      continue;
    }
    const tag = m[2].toLowerCase();
    if (m[1]) {
      let open = node;
      while (open && open.tag !== tag) open = open.parent;
      if (open && open.parent) node = open.parent;
      continue;
    }
    const attrs = {};
    for (const a of m[3].matchAll(/([^\s=]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+)))?/g)) attrs[a[1].toLowerCase()] = decode(a[2] ?? a[3] ?? a[4] ?? '');
    const el = new El(tag, attrs, node);
    node.children.push(el);
    if (!VOID.has(tag) && !m[4]) node = el;
  }
  return root;
}

module.exports = { VOID, ENTITIES, decode, El, compound, selectorSteps, matchCompound, matchSteps, dom };
