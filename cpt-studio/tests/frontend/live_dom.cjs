'use strict';
// A small live DOM for the bulk page's tests (tests/frontend/bulk.test.cjs): markup parsed by mini_dom.cjs into elements
// that can be drawn again (innerHTML), queried (querySelector and querySelectorAll, with mini_dom's selectors), changed
// as a person changes them (value, checked, disabled), focused, and asked where they stand - the parts of the browser
// bulk.js uses - and app.js's own draws of the document page beside it (repair 13). Not a browser: no events of its own and no layout; a test fires the page's handlers as the browser
// would, and gives an element's place on the screen itself (``layout``) where it measures one. Every innerHTML written
// is recorded (``doc.writes``: the element's id, or its tag), so a test reads which parts of the view were drawn again.
const { dom, El, selectorSteps, matchSteps, VOID } = require('./mini_dom.cjs');

const escapeText = value => String(value).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const escapeAttr = value => escapeText(value).replace(/"/g, '&quot;');

function serialize(children) {
  return children.map(child => {
    if (typeof child === 'string') return escapeText(child);
    const attrs = Object.entries(child.attrs).map(([name, value]) => (value === '' ? ` ${name}` : ` ${name}="${escapeAttr(value)}"`)).join('');
    return VOID.has(child.tag) ? `<${child.tag}${attrs}>` : `<${child.tag}${attrs}>${serialize(child.children)}</${child.tag}>`;
  }).join('');
}

class LiveEl extends El {
  constructor(tag, attrs, parent, doc) {
    super(tag, attrs, parent);
    this.doc = doc;
  }

  get innerHTML() { return serialize(this.children); }

  set innerHTML(html) {
    this.doc.writes.push(this.attrs.id || this.tag);
    // the children replaced leave the page, as a browser's do: no longer connected, never ``contains``-ed
    for (const child of this.children) if (typeof child !== 'string') child.parent = null;
    this.children = dom(String(html)).children.map(child => (typeof child === 'string' ? child : live(child, this, this.doc)));
  }

  querySelector(selector) { return this.one(selector); }

  querySelectorAll(selector) { return this.all(selector); }

  getAttribute(name) { return this.attr(name); }

  hasAttribute(name) { return Object.hasOwn(this.attrs, name); }

  setAttribute(name, value) { this.attrs[name] = String(value); }

  removeAttribute(name) { delete this.attrs[name]; }

  toggleAttribute(name, on) { if (on ?? !this.hasAttribute(name)) this.attrs[name] = ''; else delete this.attrs[name]; }

  get id() { return this.attrs.id || ''; }

  get name() { return this.attrs.name || ''; }

  get value() { return this.typed !== undefined ? this.typed : (this.attrs.value ?? ''); }

  set value(value) { this.typed = String(value); }

  get checked() { return this.ticked !== undefined ? this.ticked : Object.hasOwn(this.attrs, 'checked'); }

  set checked(value) { this.ticked = Boolean(value); }

  get disabled() { return this.off !== undefined ? this.off : Object.hasOwn(this.attrs, 'disabled'); }

  set disabled(value) { this.off = Boolean(value); }

  get hidden() { return Object.hasOwn(this.attrs, 'hidden'); }

  set hidden(value) { if (value) this.attrs.hidden = ''; else delete this.attrs.hidden; }

  get textContent() { return this.text; }

  set textContent(value) { this.children = [String(value)]; }

  get className() { return this.attrs.class || ''; }

  set className(value) { this.attrs.class = String(value); }

  // whether ``other`` is this element or inside it
  contains(other) {
    for (let el = other; el; el = el.parent) if (el === this) return true;
    return false;
  }

  closest(selector) {
    const steps = selectorSteps(selector);
    for (let el = this; el instanceof El && el.tag !== '#root'; el = el.parent) if (matchSteps(el, steps)) return el;
    return null;
  }

  // in the page: reached from the page's own root through its parents
  get isConnected() {
    let el = this;
    while (el.parent) el = el.parent;
    return el === this.doc.root;
  }

  // the page's focus moved here: every call recorded with its options (``doc.focuses``: D612's first principle, every
  // focus() of the page's own passes preventScroll)
  focus(options) {
    this.doc.active = this;
    this.doc.focuses.push({ el: this, options: options === undefined ? null : options });
  }

  getBoundingClientRect() {
    const top = typeof this.doc.layout === 'function' ? this.doc.layout(this) : 0;
    return { top, bottom: top, left: 0, right: 0, width: 0, height: 0 };
  }
}

function live(el, parent, doc) {
  const out = new LiveEl(el.tag, { ...el.attrs }, parent, doc);
  out.children = el.children.map(child => (typeof child === 'string' ? child : live(child, out, doc)));
  return out;
}

// A page with one place for the view (``slot``, the registry's section#bulk), its focus (``active``), every innerHTML
// written (``writes``), and the screen as the page's ``screen`` part reads it (the focused control, the window's height,
// its scroll)
function page({ height = 720 } = {}) {
  const doc = { writes: [], active: null, scrollY: 0, scrolls: [], layout: null, focuses: [] };
  doc.root = new LiveEl('#root', {}, null, doc);
  doc.slot = new LiveEl('section', { id: 'bulk' }, doc.root, doc);
  doc.root.children.push(doc.slot);
  doc.screen = { active: () => doc.active, height: () => height,
    scrollBy: (x, y) => { doc.scrollY += y; doc.scrolls.push(y); }, find: selector => doc.root.querySelector(selector) };
  return doc;
}

module.exports = { LiveEl, live, page, serialize };
