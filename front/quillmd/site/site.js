/* QuillMD front page for CPT Studio.
   The page works as a plain document. Where there is WebGL, room and no reduced-motion preference
   (desktop, tablet and upright phones) it switches to "immersive": the made-up note in the hero is scanned into points,
   and the scroll flies through it and reshapes the same points section by section. In the Dictation Studio
   section the finished page's writing lifts off into a sound wave and is written back, line by line.
   The point technique (shapes built from dots, an assemble/scatter blend per dot) follows
   HorizonX "Alder & Stone"; this is a fresh WebGL implementation with no library. */
(function () {
  'use strict';

  var root = document.documentElement;
  var $ = function (s, el) { return (el || document).querySelector(s); };
  var $$ = function (s, el) { return Array.prototype.slice.call((el || document).querySelectorAll(s)); };
  var clamp = function (x, a, b) { return Math.min(b === undefined ? 1 : b, Math.max(a === undefined ? 0 : a, x)); };
  var smooth = function (a, b, x) { var t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
  // One rectangle per line of an inline element (browsers may report one per word instead).
  var lineRects = function (el) {
    var out = [];
    Array.prototype.forEach.call(el.getClientRects(), function (r) {
      if (!r.width) return;
      var last = out[out.length - 1];
      if (last && Math.abs(last.top - r.top) < 4) { last.right = Math.max(last.right, r.right); last.left = Math.min(last.left, r.left); last.bottom = Math.max(last.bottom, r.bottom); last.top = Math.min(last.top, r.top); }
      else out.push({ left: r.left, right: r.right, top: r.top, bottom: r.bottom });
    });
    return out;
  };

  /* The canvas covers the viewport. Its width leaves out a classic scrollbar, and its height is what 100vh
     resolves to: on a phone that stays the same while the browser's bars slide in and out, where
     window.innerHeight does not. All 3D maths is measured against this size (CW x CH), so the dots land
     exactly on the page and the scene holds still when the bars move. "svh" is the part of the screen that
     stays visible with the bars showing. */
  var probe = document.createElement('div'), probeS = document.createElement('div');
  probe.style.cssText = 'position:fixed;left:0;top:0;width:100%;height:100vh;visibility:hidden;pointer-events:none;z-index:-1';
  probeS.style.cssText = 'position:fixed;left:0;top:0;width:0;height:100vh;height:100svh;visibility:hidden;pointer-events:none;z-index:-1';
  document.body.appendChild(probe); document.body.appendChild(probeS);
  var CW = window.innerWidth, CH = window.innerHeight;
  function readSize() { CW = probe.offsetWidth || window.innerWidth; CH = probe.offsetHeight || window.innerHeight; }
  var coarse = window.matchMedia('(pointer: coarse)').matches;

  /* ====================================================================
     1. Interactions that work in every mode
     ==================================================================== */

  var header = $('#siteHeader'), menuBtn = $('#menuBtn'), menuY = 0;
  // Small screens: the section links sit behind a Menu button.
  function setMenu(open) {
    header.classList.toggle('is-open', open); menuBtn.setAttribute('aria-expanded', String(open));
    if (open) menuY = window.scrollY;
  }
  function headerState() {
    header.classList.toggle('is-scrolled', window.scrollY > 24);
    if (header.classList.contains('is-open') && Math.abs(window.scrollY - menuY) > 60) setMenu(false);
  }
  window.addEventListener('scroll', headerState, { passive: true });
  headerState();
  menuBtn.addEventListener('click', function () { setMenu(!header.classList.contains('is-open')); });
  $('#siteNav').addEventListener('click', function (e) { if (e.target.closest('a')) setMenu(false); });
  document.addEventListener('click', function (e) { if (header.classList.contains('is-open') && !header.contains(e.target)) setMenu(false); });
  // WebKit (every browser on an iPhone) sends no click for a tap on plain text or empty space, only on links,
  // buttons and the like: so the touch itself closes the menu, wherever it lands outside the header.
  document.addEventListener(window.PointerEvent ? 'pointerdown' : 'touchstart', function (e) {
    if (header.classList.contains('is-open') && !header.contains(e.target)) setMenu(false);
  }, { passive: true });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && header.classList.contains('is-open')) { setMenu(false); menuBtn.focus(); }
  });

  // Step 3: the coder's answer decides whether a second code applies (made-up sample).
  var ANSWERS = {
    snare: { second: null, note: 'Same technique as the first polyp. No second code.' },
    hot: { second: ['45384-59', 'Second polyp, hot biopsy forceps (the coder’s answer)'], note: 'This answer adds a second code.' },
    cold: { second: ['45380-59', 'Second polyp, cold biopsy forceps (the coder’s answer)'], note: 'This answer adds a second code.' }
  };
  var answerButtons = $$('.answer');
  function setAnswer(key) {
    var a = ANSWERS[key]; if (!a) return;
    answerButtons.forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-answer') === key)); });
    $('#answerNote').textContent = a.note;
    var row = $('#summaryCodes [data-second]');
    if (a.second) {
      row.hidden = false;
      $('.code', row).textContent = a.second[0];
      $('.code-text', row).textContent = a.second[1];
    } else {
      row.hidden = true;
    }
  }
  answerButtons.forEach(function (b) { b.addEventListener('click', function () { setAnswer(b.getAttribute('data-answer')); }); });

  // Two ways in: book a demo, or try it with free credit. Each link is set once, in the href of its button in
  // the closing section (index.html), and every other button of that kind follows it. Until a link is set,
  // those buttons lead to the closing section, and the button there says its link is not connected.
  [['demo', 'Booking opens soon.'], ['try', 'The free-credit link is not connected yet.']].forEach(function (pair) {
    var main = $('#' + pair[0] + 'Btn');
    if (!main) return;
    var url = main.getAttribute('href') || '';
    if (url && url.charAt(0) !== '#') $$('a[data-go="' + pair[0] + '"]').forEach(function (a) { a.setAttribute('href', url); });
    else main.addEventListener('click', function (e) { e.preventDefault(); $('#demoStatus').textContent = pair[1]; });
  });

  // Margin notes: on wide screens each chip sits level with its sentence, joined by a hairline.
  var notesWide = window.matchMedia('(min-width: 1240px)');
  function placeNotes() {
    var notes = $('#marginNotes'), fig = $('#heroNote'), svg = $('#tether');
    var cf = $('#chipFound'), co = $('#chipOpen');
    if (!notesWide.matches) {
      notes.classList.remove('is-placed'); cf.style.top = ''; co.style.top = ''; svg.innerHTML = '';
      return;
    }
    var fr = fig.getBoundingClientRect(), nr = notes.getBoundingClientRect();
    var sr = $('#noteSheet').getBoundingClientRect();
    var f = lineRects($('#foundMark')), o = lineRects($('#openMark'));
    if (!f.length || !o.length) return;
    notes.classList.add('is-placed');
    var top1 = Math.max(0, f[0].top - nr.top - 16);
    cf.style.top = top1 + 'px';
    var top2 = Math.max(o[0].top - nr.top - 14, top1 + cf.offsetHeight + 14);
    co.style.top = top2 + 'px';

    function route(rects, chipTop, lane, cls) {
      var r = rects[0], multi = rects.length > 1;
      var sx = r.right + 4 - fr.left;
      var sy = (multi ? (r.top + r.bottom) / 2 : r.bottom + 4) - fr.top;
      var ex = nr.left - fr.left, ey = nr.top - fr.top + chipTop + 24;
      var mx = sr.right - fr.left + lane;
      var d = 'M' + sx.toFixed(1) + ' ' + sy.toFixed(1);
      if (Math.abs(ey - sy) < 1.5) d += ' H' + ex.toFixed(1);
      else {
        var rad = Math.min(6, Math.abs(ey - sy) / 2), dir = ey > sy ? 1 : -1;
        d += ' H' + (mx - rad).toFixed(1) + ' Q' + mx.toFixed(1) + ' ' + sy.toFixed(1) + ' ' + mx.toFixed(1) + ' ' + (sy + dir * rad).toFixed(1) +
          ' V' + (ey - dir * rad).toFixed(1) + ' Q' + mx.toFixed(1) + ' ' + ey.toFixed(1) + ' ' + (mx + rad).toFixed(1) + ' ' + ey.toFixed(1) + ' H' + ex.toFixed(1);
      }
      return '<path class="' + cls + '"' + (cls === 't-found' ? ' pathLength="1"' : '') + ' d="' + d + '"/><circle class="' + (cls === 't-open' ? 't-open-dot' : '') + '" cx="' + sx.toFixed(1) + '" cy="' + sy.toFixed(1) + '" r="2.5"/>';
    }
    svg.setAttribute('viewBox', '0 0 ' + fr.width.toFixed(1) + ' ' + fr.height.toFixed(1));
    svg.innerHTML = route(f, top1, 10, 't-found') + route(o, top2, 19, 't-open');
  }

  /* ====================================================================
     2. Immersive mode: the dot field
     ==================================================================== */

  var reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
  var canvas = $('#field');
  var gl = null, glFailed = false, listening = false, prog = null, U = {}, bufA = null;
  var running = false, raf = 0, ready = false, restN = 0, railMark = $('.rail i');

  // Dot budget, in draw order (lime first so ink sits on top of the highlighter).
  var N_LIME = 2600, N_GLYPH = 7000, N_OUT = 900, N_PAGE = 7500, N_AMB = 1100, N_FOREST = 900;
  var O_LIME = 0, O_GLYPH = O_LIME + N_LIME, O_OUT = O_GLYPH + N_GLYPH, O_PAGE = O_OUT + N_OUT, O_AMB = O_PAGE + N_PAGE, O_FOREST = O_AMB + N_AMB;
  var N = O_FOREST + N_FOREST;
  var A = new Float32Array(N * 3), B = new Float32Array(N * 3), C = new Float32Array(N * 3), D = new Float32Array(N * 3), M = new Float32Array(N * 4);
  var E = new Float32Array(N * 4), ORD = new Float32Array(N);   // the sound wave, and when each dot is written back

  var FOV = 35 * Math.PI / 180, D0 = 10, DIVE = 44, PAGES = 10, PAGE_GAP = 2.6;
  var ppu = 100, DIR = [0.2, 0.14, -0.97], S = [12, 8, -47], SR = S, CC = [0, 0, 0], LEAD = 10;

  function rng(seed) {
    var a = seed >>> 0;
    return function () { a |= 0; a = a + 0x6D2B79F5 | 0; var t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  }

  /* ---------- 2D shape helpers: every shape is a list of dots ---------- */
  function seg(out, x0, y0, x1, y1, step) {
    var n = Math.max(1, Math.round(Math.hypot(x1 - x0, y1 - y0) / step));
    for (var i = 0; i <= n; i++) out.push(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n);
  }
  function outline(out, x0, y0, x1, y1, step) { seg(out, x0, y0, x1, y0, step); seg(out, x1, y0, x1, y1, step); seg(out, x1, y1, x0, y1, step); seg(out, x0, y1, x0, y0, step); }
  function grid(out, x0, y0, x1, y1, step) {
    var row = 0;
    for (var y = y0; y <= y1 + 1e-6; y += step, row++) for (var x = x0 + (row & 1 ? step / 2 : 0); x <= x1 + 1e-6; x += step) out.push(x, y);
  }
  function disc(out, cx, cy, r, step) {
    var row = 0;
    for (var y = -r; y <= r; y += step, row++) for (var x = -r + (row & 1 ? step / 2 : 0); x <= r; x += step) if (x * x + y * y <= r * r) out.push(cx + x, cy + y);
  }
  function circle(out, cx, cy, r, step) {
    var n = Math.max(8, Math.round(2 * Math.PI * r / step));
    for (var i = 0; i < n; i++) out.push(cx + Math.cos(i / n * 6.2832) * r, cy + Math.sin(i / n * 6.2832) * r);
  }
  // A line of "words": dashes with gaps, two dot-rows thick.
  function words(out, rand, x0, x1, y, step, thick) {
    var x = x0;
    while (x < x1 - 0.08) {
      var len = Math.min(0.18 + rand() * 0.62, x1 - x);
      if (thick) { seg(out, x, y - thick, x + len, y - thick, step); seg(out, x, y + thick, x + len, y + thick, step); }
      else seg(out, x, y, x + len, y, step);
      x += len + 0.11;
    }
  }
  // Resample a list of pairs to exactly n pairs (keeps order: thins out or repeats neighbours).
  // "vals" is an optional value per point; it travels with its point and comes back as result.v.
  function take(list, n, rand, vals) {
    var m = list.length / 2, res = new Float32Array(n * 2), v = vals ? new Float32Array(n) : null, i, j;
    res.v = v;
    if (!m) return res;
    for (i = 0; i < n; i++) { j = Math.min(m - 1, Math.floor(i * m / n)); res[i * 2] = list[j * 2]; res[i * 2 + 1] = list[j * 2 + 1]; if (v) v[i] = vals[j]; }
    if (rand) for (i = n - 1; i > 0; i--) {
      j = Math.floor(rand() * (i + 1));
      var a = res[i * 2], b = res[i * 2 + 1]; res[i * 2] = res[j * 2]; res[i * 2 + 1] = res[j * 2 + 1]; res[j * 2] = a; res[j * 2 + 1] = b;
      if (v) { a = v[i]; v[i] = v[j]; v[j] = a; }
    }
    return res;
  }

  /* ---------- formations B, C, D: built once, centred on the origin ---------- */

  // B: the scatter. The note comes apart into shards, each a torn piece of a page, plus a little dust.
  function buildScatter() {
    var rand = rng(7), SHARDS = 24, j, i, r;
    var inkPer = Math.floor((N_GLYPH + N_OUT + N_PAGE) / SHARDS), inkAt = O_GLYPH;
    var marked = 8, limePer = N_LIME / marked, forestPer = Math.floor(N_FOREST / marked);
    for (j = 0; j < SHARDS; j++) {
      var u = rand() * 2 - 1, th = rand() * 6.2832, rr = 0.25 + 0.75 * Math.cbrt(rand()), q = Math.sqrt(1 - u * u);
      var cx = q * Math.cos(th) * rr * 5.0, cy = q * Math.sin(th) * rr * 3.5, cz = u * rr * 4.4;
      var yaw = (rand() - 0.5) * 0.9, pitch = (rand() - 0.5) * 0.7, roll = (rand() - 0.5) * 0.5;
      var cyw = Math.cos(yaw), syw = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch), cr = Math.cos(roll), sr = Math.sin(roll);
      var w = 1.5 + rand() * 1.5, rows = 2 + Math.floor(rand() * 4), h = 0.2 + rows * 0.2;
      var ink = [], lime = [], forest = [], hot = j % 3 === 0 ? Math.floor(rand() * rows) : -1;
      seg(ink, -w / 2, h / 2, w / 2, h / 2, 0.022); seg(ink, -w / 2, h / 2, -w / 2, -h / 2, 0.022);   // two torn edges
      for (r = 0; r < rows; r++) {
        var y = h / 2 - 0.2 - r * 0.2, x1 = w / 2 - 0.12 - (r === rows - 1 ? rand() * w * 0.5 : 0);
        if (r === hot) { grid(lime, -w / 2 + 0.12, y - 0.07, x1, y + 0.07, 0.034); words(forest, rand, -w / 2 + 0.14, x1 - 0.02, y, 0.02, 0.022); }
        else words(ink, rand, -w / 2 + 0.12, x1, y, 0.024, 0.022);
      }
      var place = function (list, at, n) {
        var pts = take(list, n, null);
        for (var k = 0; k < n; k++) {
          var x = pts[k * 2], yy = pts[k * 2 + 1], id = at + k;
          var X = x * cr - yy * sr, Y = x * sr + yy * cr, Z = 0;       // roll
          var Y2 = Y * cp - Z * sp, Z2 = Y * sp + Z * cp;              // pitch
          var X3 = X * cyw + Z2 * syw, Z3 = -X * syw + Z2 * cyw;       // yaw
          B[id * 3] = cx + X3; B[id * 3 + 1] = cy + Y2; B[id * 3 + 2] = cz + Z3;
        }
      };
      var n = j === SHARDS - 1 ? O_AMB - inkAt : inkPer;
      place(ink, inkAt, n); inkAt += n;
      if (hot >= 0) { var m = Math.floor(j / 3); place(lime, O_LIME + m * limePer, limePer); place(forest, O_FOREST + m * forestPer, m === marked - 1 ? N_FOREST - m * forestPer : forestPer); }
    }
    for (i = O_AMB; i < O_AMB + N_AMB; i++) {
      var u2 = rand() * 2 - 1, t2 = rand() * 6.2832, r2 = Math.cbrt(rand()), q2 = Math.sqrt(1 - u2 * u2);
      B[i * 3] = q2 * Math.cos(t2) * r2 * 5.6; B[i * 3 + 1] = q2 * Math.sin(t2) * r2 * 4.2; B[i * 3 + 2] = u2 * r2 * 5.6;
    }
  }

  // C: four sheets, one per step, stacked from the bottom up.
  var SHEET_W = 5.6, SHEET_D = 4.0, SHEET_GAP = 1.08;
  function buildStack() {
    var rand = rng(21), k, i;
    var limeN = [800, 900, 450, 450], forestN = [220, 240, 200, 240];
    var limeAt = O_LIME, forestAt = O_FOREST;
    var gAt = O_GLYPH, oAt = O_OUT, pAt = O_PAGE;
    for (k = 0; k < 4; k++) {
      var y = (k - 1.5) * SHEET_GAP, hw = SHEET_W / 2, hd = SHEET_D / 2;
      var ink = [], lime = [], forest = [];
      grid(ink, -hw + 0.12, -hd + 0.12, hw - 0.12, hd - 0.12, 0.17);
      outline(ink, -hw, -hd, hw, hd, 0.03); outline(ink, -hw + 0.04, -hd + 0.04, hw - 0.04, hd - 0.04, 0.03);
      var rows = [], r;
      if (k === 0) {            // the note: lines of text, one highlighted
        for (r = 0; r < 9; r++) rows.push([-2.35, r === 8 ? 0.6 : 2.35, -1.45 + r * 0.36]);
        grid(lime, -2.35, -1.45 + 3 * 0.36 - 0.13, 1.5, -1.45 + 3 * 0.36 + 0.13, 0.045);
        words(forest, rand, -2.3, 1.45, -1.45 + 3 * 0.36, 0.022, 0.035);
        rows.splice(3, 1);
      } else if (k === 1) {     // proposed codes: a code block, then its description
        for (r = 0; r < 3; r++) {
          var v = -1.05 + r * 0.95;
          grid(lime, -2.35, v - 0.2, -1.2, v + 0.2, 0.05);
          seg(forest, -2.2, v - 0.05, -1.35, v - 0.05, 0.022); seg(forest, -2.2, v + 0.05, -1.35, v + 0.05, 0.022);
          rows.push([-0.95, 2.35 - r * 0.5, v - 0.09]); rows.push([-0.95, 1.2 + r * 0.3, v + 0.17]);
        }
      } else if (k === 2) {     // the question: a mark and three answer pills
        rows.push([-2.35, -0.75, -1.25]); rows.push([0.95, 2.35, -1.25]); rows.push([-2.35, 2.35, -0.89]); rows.push([-2.35, 0.9, -0.53]);
        grid(lime, -0.62, -1.43, 0.82, -1.07, 0.05);
        outline(forest, -0.62, -1.43, 0.82, -1.07, 0.02); outline(forest, -0.58, -1.39, 0.78, -1.11, 0.02);
        for (r = 0; r < 3; r++) {
          var px = -2.35 + r * 1.62;
          if (r === 2) { grid(lime, px, 0.42, px + 1.4, 0.9, 0.05); outline(forest, px, 0.42, px + 1.4, 0.9, 0.02); seg(forest, px + 0.25, 0.66, px + 1.15, 0.66, 0.02); }
          else { outline(ink, px, 0.42, px + 1.4, 0.9, 0.025); seg(ink, px + 0.25, 0.66, px + 1.15, 0.66, 0.03); }
        }
      } else {                  // the finished summary: codes, a signature line and a check
        for (r = 0; r < 4; r++) rows.push([-2.35, r < 2 ? 1.7 : 0.4, -1.45 + r * 0.36]);
        seg(ink, -2.35, 1.35, 0.2, 1.35, 0.03);
        disc(lime, 1.6, 0.85, 0.78, 0.066);
        circle(forest, 1.6, 0.85, 0.78, 0.03);
        seg(forest, 1.22, 0.86, 1.5, 1.14, 0.022); seg(forest, 1.5, 1.14, 2.02, 0.5, 0.022);
        seg(forest, 1.22, 0.9, 1.5, 1.18, 0.022); seg(forest, 1.5, 1.18, 2.02, 0.54, 0.022);
      }
      for (r = 0; r < rows.length; r++) words(ink, rand, rows[r][0], rows[r][1], rows[r][2], 0.028, 0.035);

      var put = function (list, at, n, lift, shuffle) {
        var pts = take(list, n, shuffle ? rand : null);
        for (var j = 0; j < n; j++) {
          var id = at + j;
          C[id * 3] = pts[j * 2]; C[id * 3 + 1] = y + lift; C[id * 3 + 2] = pts[j * 2 + 1];
          M[id * 4 + 1] = k;
        }
      };
      var inkN = N_GLYPH / 4 + N_OUT / 4 + N_PAGE / 4, all = take(ink, inkN, rand), part = [];
      for (i = 0; i < all.length; i++) part.push(all[i]);
      put(part.slice(0, N_GLYPH / 2), gAt, N_GLYPH / 4, 0, false); gAt += N_GLYPH / 4;
      put(part.slice(N_GLYPH / 2, N_GLYPH / 2 + N_OUT / 2), oAt, N_OUT / 4, 0, false); oAt += N_OUT / 4;
      put(part.slice(N_GLYPH / 2 + N_OUT / 2), pAt, N_PAGE / 4, 0, false); pAt += N_PAGE / 4;
      put(lime, limeAt, limeN[k], -0.01, false); limeAt += limeN[k];
      put(forest, forestAt, forestN[k], 0.01, false); forestAt += forestN[k];
    }
    // the ambient dots become a loose halo around the stack
    for (i = O_AMB; i < O_AMB + N_AMB; i++) {
      var u = rand() * 2 - 1, th = rand() * 6.2832, rr = 3.6 + rand() * 2.8, qq = Math.sqrt(1 - u * u);
      C[i * 3] = qq * Math.cos(th) * rr; C[i * 3 + 1] = u * rr * 0.42; C[i * 3 + 2] = qq * Math.sin(th) * rr;
      M[i * 4 + 1] = -1;
    }
  }

  // D: one finished page facing the reader, with the highlighted line and an approval check.
  // Every point also gets a write order for the Dictation Studio section (see buildWave):
  //   -1      the sheet itself, which never moves
  //   0..1    writing that comes out of the sound wave, in reading order
  //   2 + o   appears in place when its turn comes (the highlighter, the seal)
  //   4 + o   appears out of the highlighted sentence (the codes)
  // Three phases, with a gap between them: the text (up to 0.71), the signature (0.78 to 0.85), the codes (from 0.915).
  function buildPage() {
    var rand = rng(33), hw = 2.7, hh = 3.6, r, i, n0;
    var ink = [], lime = [], forest = [], oInk = [], oLime = [], oForest = [];
    // order the points added since index "from": left to right between o0 and o1
    var tag = function (list, ord, from, base, o0, o1) {
      var n = list.length / 2, x0 = Infinity, x1 = -Infinity, k;
      for (k = from; k < n; k++) { x0 = Math.min(x0, list[k * 2]); x1 = Math.max(x1, list[k * 2]); }
      for (k = from; k < n; k++) ord[k] = base < 0 ? -1 : base + o0 + (o1 - o0) * (x1 > x0 ? (list[k * 2] - x0) / (x1 - x0) : 0.5);
    };
    grid(ink, -hw + 0.11, -hh + 0.11, hw - 0.11, hh - 0.11, 0.115);
    outline(ink, -hw, -hh, hw, hh, 0.025); outline(ink, -hw + 0.04, -hh + 0.04, hw - 0.04, hh - 0.04, 0.025);
    tag(ink, oInk, 0, -1);
    n0 = ink.length / 2;
    seg(ink, -2.2, 2.92, 0.4, 2.92, 0.02); seg(ink, -2.2, 3.0, 0.4, 3.0, 0.02); seg(ink, -2.2, 3.08, 0.4, 3.08, 0.02);
    tag(ink, oInk, n0, 0, 0, 0.04);
    n0 = ink.length / 2;
    seg(ink, -2.2, 2.5, 2.2, 2.5, 0.03);
    tag(ink, oInk, n0, 0, 0.04, 0.065);
    for (r = 0; r < 9; r++) {
      var y = 2.0 - r * 0.36, o0 = 0.07 + r * 0.072;
      if (r === 3) {
        n0 = lime.length / 2; grid(lime, -2.2, y - 0.14, 1.7, y + 0.14, 0.04); tag(lime, oLime, n0, 2, 0.915, 0.94);
        n0 = forest.length / 2; words(forest, rand, -2.15, 1.65, y, 0.02, 0.035); tag(forest, oForest, n0, 0, o0, o0 + 0.062);
      } else { n0 = ink.length / 2; words(ink, rand, -2.2, r === 8 ? 0.2 : 2.2, y, 0.024, 0.035); tag(ink, oInk, n0, 0, o0, o0 + 0.062); }
    }
    for (r = 0; r < 2; r++) {
      var v = -1.75 - r * 0.5;
      n0 = forest.length / 2;
      seg(forest, -2.2, v - 0.045, -1.35, v - 0.045, 0.02); seg(forest, -2.2, v + 0.045, -1.35, v + 0.045, 0.02);
      tag(forest, oForest, n0, 4, 0.93 + r * 0.012, 0.95 + r * 0.012);
      n0 = ink.length / 2;
      words(ink, rand, -1.05, 1.0 - r * 0.4, v, 0.024, 0.035);
      tag(ink, oInk, n0, 4, 0.94 + r * 0.012, 0.965 + r * 0.012);
    }
    n0 = ink.length / 2;
    seg(ink, -2.2, -3.05, -0.4, -3.05, 0.025);
    tag(ink, oInk, n0, 0, 0.78, 0.8);
    n0 = lime.length / 2;
    disc(lime, 1.55, -2.55, 0.74, 0.045);
    tag(lime, oLime, n0, 2, 0.805, 0.835);
    n0 = forest.length / 2;
    circle(forest, 1.55, -2.55, 0.74, 0.02); circle(forest, 1.55, -2.55, 0.7, 0.02);
    tag(forest, oForest, n0, 0, 0.8, 0.83);
    n0 = forest.length / 2;
    for (r = 0; r < 4; r++) { var o4 = r * 0.032; seg(forest, 1.15, -2.56 + o4, 1.45, -2.9 + o4, 0.016); seg(forest, 1.45, -2.9 + o4, 1.98, -2.22 + o4, 0.016); }
    tag(forest, oForest, n0, 0, 0.83, 0.85);

    var put = function (list, at, n, z, shuffle) {
      var pts = take(list, n, shuffle ? rand : null);
      for (var j = 0; j < n; j++) { var id = at + j; D[id * 3] = pts[j * 2]; D[id * 3 + 1] = pts[j * 2 + 1]; D[id * 3 + 2] = z; }
    };
    var inkN = N_GLYPH + N_OUT + N_PAGE + N_AMB, all = take(ink, inkN, rand, oInk), part = [];
    for (i = 0; i < all.length; i++) part.push(all[i]);
    put(part.slice(0, N_GLYPH * 2), O_GLYPH, N_GLYPH, 0, false);
    put(part.slice(N_GLYPH * 2, (N_GLYPH + N_OUT) * 2), O_OUT, N_OUT, 0, false);
    put(part.slice((N_GLYPH + N_OUT) * 2, (N_GLYPH + N_OUT + N_PAGE) * 2), O_PAGE, N_PAGE, 0, false);
    put(part.slice((N_GLYPH + N_OUT + N_PAGE) * 2), O_AMB, N_AMB, 0, false);
    put(lime, O_LIME, N_LIME, -0.01, false);
    put(forest, O_FOREST, N_FOREST, 0.01, false);
    var ol = take(lime, N_LIME, null, oLime).v, of = take(forest, N_FOREST, null, oForest).v;
    for (i = 0; i < inkN; i++) ORD[O_GLYPH + i] = all.v[i];
    for (i = 0; i < N_LIME; i++) ORD[O_LIME + i] = ol[i];
    for (i = 0; i < N_FOREST; i++) ORD[O_FOREST + i] = of[i];
  }

  // E: the same page with its writing lifted off into a sound wave. The sheet stays where it is. Each dot of
  // writing takes the place in the wave (left to right) that matches its place on the page (reading order),
  // so the wave is used up from the left while the note is written from the top.
  var WAVE_BARS = 51, WAVE_PITCH = 0.126, WAVE_H = 1.5, WAVE_Z = 0.6, ROW_Y = 2.0 - 3 * 0.36;
  function buildWave() {
    var rand = rng(57), ids = [], pts = [], amp = [], sum = 0, i, b, c, y;
    for (i = 0; i < N; i++) {
      var o = ORD[i], jit = o < 0 ? 0 : (rand() - 0.5) * 0.008;
      E[i * 4] = D[i * 3]; E[i * 4 + 1] = D[i * 3 + 1]; E[i * 4 + 2] = D[i * 3 + 2];
      if (o >= 4) { E[i * 4] = D[i * 3] * 0.8; E[i * 4 + 1] = ROW_Y; o -= 2; }
      else if (o >= 0 && o < 2) ids.push(i);
      E[i * 4 + 3] = o < 0 ? -1 : Math.floor(o) + clamp(o - Math.floor(o) + jit, 0.001, 0.995);
    }
    ids.sort(function (p, q) { return ORD[p] - ORD[q]; });
    for (b = 0; b < WAVE_BARS; b++) {
      var u = b / (WAVE_BARS - 1);
      var burst = Math.pow(Math.abs(Math.sin(u * Math.PI * 4.5 + 0.55)), 0.75);          // syllables
      var a = (0.16 + 0.84 * burst) * (0.5 + 0.5 * rand()) * (0.3 + 0.7 * Math.pow(Math.sin(u * Math.PI), 0.45));
      a = Math.max(0.07, a) * WAVE_H; amp.push(a); sum += a;
    }
    var sp = 4 * sum / Math.max(1, ids.length - 2 * WAVE_BARS);
    for (b = 0; b < WAVE_BARS; b++) {
      var x = (b - (WAVE_BARS - 1) / 2) * WAVE_PITCH;
      for (c = -0.5; c <= 0.5; c++) for (y = -amp[b]; y <= amp[b] + 1e-6; y += sp) pts.push(x + c * 0.036, y);
    }
    var w = take(pts, ids.length, null);
    for (i = 0; i < ids.length; i++) { var id = ids[i]; E[id * 4] = w[i * 2]; E[id * 4 + 1] = w[i * 2 + 1]; E[id * 4 + 2] = WAVE_Z; }
  }
  // Where the wave sits while the note is written: it sinks and shrinks ahead of the line being written,
  // and its last bars gather where the signature seal will be.
  function wavePose(W, o) {
    var row = clamp((W * 1.06 - 0.1) / 0.072, 0, 9), front = 2.0 - 0.36 * row;
    var s = smooth(0.08, 0.73, W), sy = 1 - 0.64 * s, yc = Math.min(0.1, front - 0.3 - WAVE_H * sy);
    o[0] = 1 - 0.2 * s; o[1] = sy; o[2] = yc + (-2.55 - yc) * smooth(0.62, 0.8, W); o[3] = -0.75 * smooth(0.25, 0.73, W);
    return o;
  }

  function buildMeta() {
    var rand = rng(3), i;
    for (i = 0; i < N; i++) {
      M[i * 4] = rand();
      M[i * 4 + 2] = i < O_GLYPH ? 2 : (i >= O_FOREST ? 1 : 0);                      // kind: 0 ink, 1 forest, 2 lime
      M[i * 4 + 3] = (i >= O_PAGE && i < O_AMB) ? 1 : (i >= O_AMB && i < O_FOREST ? 2 : 0); // role: 0 front note, 1 deep page, 2 ambient
    }
  }

  /* ---------- formation A: the note, scanned from the page itself ---------- */

  function wrapWords(el) {
    if (el.getAttribute('data-wrapped')) return;
    var walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, null), nodes = [], n;
    while ((n = walker.nextNode())) nodes.push(n);
    nodes.forEach(function (node) {
      var parts = node.nodeValue.split(/(\s+)/), frag = document.createDocumentFragment();
      parts.forEach(function (p) {
        if (!p) return;
        if (/^\s+$/.test(p)) frag.appendChild(document.createTextNode(p));
        else { var s = document.createElement('span'); s.className = 'w'; s.textContent = p; frag.appendChild(s); }
      });
      node.parentNode.replaceChild(frag, node);
    });
    el.setAttribute('data-wrapped', '1');
  }

  function buildNote() {
    var W = CW, H = CH;
    ppu = H / (2 * Math.tan(FOV / 2) * D0);
    var sheet = $('#noteSheet'), pin = $('.hero-pin');
    wrapWords(sheet);
    // relTop: where the sheet's top edge sits in the window while it is pinned
    var sr = sheet.getBoundingClientRect(), w = sr.width, h = sr.height, relTop;
    if (narrow) { var fig = $('#heroNote'); relTop = (parseFloat(getComputedStyle(fig).top) || 0) + sr.top - fig.getBoundingClientRect().top; }
    else relTop = sr.top - pin.getBoundingClientRect().top;
    var wx = function (px) { return (sr.left + px - W / 2) / ppu; };
    var wy = function (py) { return (H / 2 - (relTop + py)) / ppu; };

    // 1. draw every word where the browser put it, then keep the pixels that carry ink
    var sc = 2, cw = Math.ceil(w * sc), ch = Math.ceil(h * sc);
    var cv = document.createElement('canvas'); cv.width = cw; cv.height = ch;
    var ctx = cv.getContext('2d', { willReadFrequently: true });
    ctx.scale(sc, sc); ctx.fillStyle = '#000'; ctx.textBaseline = 'alphabetic';
    var wordEls = $$('.w', sheet), boxes = [];
    wordEls.forEach(function (el) {
      var r = el.getBoundingClientRect(); if (!r.width) return;
      var cs = getComputedStyle(el), size = parseFloat(cs.fontSize);
      ctx.font = cs.fontStyle + ' ' + cs.fontWeight + ' ' + cs.fontSize + ' ' + cs.fontFamily;
      var m = ctx.measureText(el.textContent);
      var asc = m.fontBoundingBoxAscent || size * 0.8, desc = m.fontBoundingBoxDescent || size * 0.2;
      var base = r.top - sr.top + (r.height - (asc + desc)) / 2 + asc;
      ctx.fillText(el.textContent, r.left - sr.left, base);
      boxes.push({ x0: r.left - sr.left - 1, y0: r.top - sr.top - 1, x1: r.right - sr.left + 1, y1: r.bottom - sr.top + 1, found: !!el.closest('#foundMark') });
    });
    var data = ctx.getImageData(0, 0, cw, ch).data, inkPts = [], forestPts = [], step = 3;
    boxes.forEach(function (b) {
      var X0 = Math.max(0, Math.floor(b.x0 * sc)), X1 = Math.min(cw, Math.ceil(b.x1 * sc));
      var Y0 = Math.max(0, Math.floor(b.y0 * sc)), Y1 = Math.min(ch, Math.ceil(b.y1 * sc));
      var out = b.found ? forestPts : inkPts;
      for (var y = Y0 - (Y0 % step); y < Y1; y += step) {
        if (y < 0) continue;
        for (var x = X0 - (X0 % step) + ((y / step) & 1 ? 1 : 0); x < X1; x += step) {
          if (x < 0 || x >= cw) continue;
          if (data[(y * cw + x) * 4 + 3] > 96) out.push(x / sc, y / sc);
        }
      }
    });

    // 2. the highlighter band, the sheet edge, the header rule and the dashed underline
    var band = [], edge = [], i, r;
    var fr = lineRects($('#foundMark'));
    for (i = 0; i < fr.length; i++) { r = fr[i]; grid(band, r.left - sr.left, r.top - sr.top + 1, r.right - sr.left, r.bottom - sr.top - 1, 2.6); }
    outline(edge, 0, 0, w, h, 3);
    var head = $('.sheet-head', sheet).getBoundingClientRect();
    seg(edge, head.left - sr.left, head.bottom - sr.top, head.right - sr.left, head.bottom - sr.top, 3);
    var or = lineRects($('#openMark'));
    for (i = 0; i < or.length; i++) { r = or[i]; seg(edge, r.left - sr.left, r.bottom - sr.top + 2, r.right - sr.left, r.bottom - sr.top + 2, 5); }

    var put = function (list, at, n) {
      var pts = take(list, n, null), cx = w / 2, cy = h / 2;
      for (var j = 0; j < n; j++) {
        var id = at + j, px = list.length ? pts[j * 2] : cx, py = list.length ? pts[j * 2 + 1] : cy;
        A[id * 3] = wx(px); A[id * 3 + 1] = wy(py); A[id * 3 + 2] = 0;
      }
    };
    put(band, O_LIME, N_LIME); put(inkPts, O_GLYPH, N_GLYPH); put(edge, O_OUT, N_OUT); put(forestPts, O_FOREST, N_FOREST);

    // 3. the pages behind it recede toward a point above the sheet's right shoulder
    CC = [wx(w / 2), wy(h / 2), 0];
    var vpx = Math.min(sr.left + w * 1.55, W - 120), vpy = Math.max(relTop - h * 1.35, 132);
    if (narrow) { vpx = sr.left + w * 0.5; vpy = relTop + h * 0.4; }   // no room beside the sheet: the pages sit straight behind it
    var dx = (vpx - W / 2) / (D0 * ppu), dy = (H / 2 - vpy) / (D0 * ppu), dl = Math.hypot(dx, dy, 1);
    DIR = [dx / dl, dy / dl, -1 / dl];
    LEAD = D0 / -DIR[2];                                   // camera distance to the note, measured along the trail
    // where the note comes apart: far down the line; in a narrow window, in the middle of the pages (see heroNarrow).
    // The loading intro's dots still come from far down the line (SR), so it looks the same at every width.
    var far = DIVE - LEAD + 16, sd = narrow ? 12 : far;
    S = [CC[0] + DIR[0] * sd, CC[1] + DIR[1] * sd, DIR[2] * sd];
    SR = [CC[0] + DIR[0] * far, CC[1] + DIR[1] * far, DIR[2] * far];
    var rand = rng(11), ww = w / ppu, hh = h / ppu, per = Math.floor(N_PAGE / PAGES), at = O_PAGE;
    for (var k = 1; k <= PAGES; k++) {
      var pg = [], rows = 7 + Math.floor(rand() * 4), n = k === PAGES ? O_AMB - at : per;
      outline(pg, -ww / 2, -hh / 2, ww / 2, hh / 2, 0.011);
      for (r = 0; r < rows; r++) words(pg, rand, -ww / 2 + 0.2, (r === rows - 1 ? 0.1 : ww / 2 - 0.2), hh / 2 - 0.42 - r * 0.2, 0.045, 0);
      var pts = take(pg, n, null), t = k * PAGE_GAP;
      for (var j = 0; j < n; j++) {
        var id = at + j;
        A[id * 3] = CC[0] + DIR[0] * t + pts[j * 2]; A[id * 3 + 1] = CC[1] + DIR[1] * t + pts[j * 2 + 1]; A[id * 3 + 2] = DIR[2] * t;
      }
      at += n;
    }
    // 4. sparse dust around the trail
    for (i = O_AMB; i < O_AMB + N_AMB; i++) {
      var d = rand() * (DIVE + 28), a = rand() * 6.2832, rad = 2.5 + rand() * 11;
      A[i * 3] = CC[0] + DIR[0] * d + Math.cos(a) * rad; A[i * 3 + 1] = CC[1] + DIR[1] * d + Math.sin(a) * rad * 0.7; A[i * 3 + 2] = D0 * 0.2 + DIR[2] * d;
    }
    gl.bindBuffer(gl.ARRAY_BUFFER, bufA);
    gl.bufferSubData(gl.ARRAY_BUFFER, 0, A);
  }

  /* ---------- WebGL ---------- */

  var VERT = [
    'precision highp float;',
    'attribute vec3 aA, aB, aC, aD;',
    'attribute vec4 aM;',                       // rand, sheet, kind, role
    'attribute vec4 aE;',                       // the sound wave: xyz, and when the dot is written back (see buildPage)
    'uniform mat4 uVP;',
    'uniform vec3 uS;',
    'uniform vec4 uWave;',                      // wave pose: x scale, y scale, y offset, x offset
    'uniform vec3 uClip;',                      // a window the object is seen through: bottom edge, top edge, strength
    'uniform float uTop;',                      // 1 on a phone, where the dots are drawn over the page instead of behind it
    'uniform float uDeep;',                     // 1 on a phone outside the loading intro: the pages behind the note at full strength
    'uniform vec2 uShift, uMouse, uAspect;',
    'uniform float uT, uStep, uTime, uGlyph, uAlpha, uSize, uDpr, uH, uMotion, uNoteY, uW;',
    'varying float vA;',
    'varying float vKind;',
    'float stag(float t, float r) { return smoothstep(r * 0.45, r * 0.45 + 0.55, t); }',
    'void main() {',
    '  float r = aM.x, g = aM.y, role = aM.w;',
    '  float t01 = stag(clamp(uT, 0.0, 1.0), r);',
    '  float t12 = stag(clamp(uT - 1.0, 0.0, 1.0), fract(r * 3.7));',
    '  float t23 = stag(clamp(uT - 2.0, 0.0, 1.0), fract(r * 7.3));',
    '  float join = g < -0.5 ? 1.0 : smoothstep(g + 0.06 + 0.3 * r, g + 0.5 + 0.42 * r, uStep);',
    '  vec3 b = aB + uS;',
    '  float up = clamp(uT - 1.0, 0.0, 1.0);',
    '  float hl = mix(0.6, 0.5, uTop);',          // on a phone the sheets still to come hover lower and closer, inside the stage
    '  vec3 hover = vec3(uS.x + (b.x - uS.x) * hl, uS.y + mix(3.2, 2.5, uTop) + (b.y - uS.y) * mix(0.4, 0.28, uTop), uS.z + (b.z - uS.z) * hl);',
    '  vec3 c = mix(mix(b, hover, up), aC + uS, join * t12);',
    '  vec3 p = uT < 1.0 ? mix(aA, b, t01) : mix(c, aD + uS, t23);',
    '  float loose = uT < 1.0 ? t01 : (1.0 - join * t12) * (1.0 - t23);',
    '  p += loose * uMotion * 0.16 * vec3(sin(uTime * 0.31 + aB.y * 0.9 + aB.z * 0.7), cos(uTime * 0.27 + aB.x * 0.8 + aB.z * 0.5), sin(uTime * 0.23 + aB.x * 0.6 + aB.y * 0.5));',
    '  if (role > 0.5 && role < 1.5) p.y += (1.0 - t01) * uMotion * 0.03 * sin(uTime * 0.5 + aA.z * 0.9);',
    '  float show = 1.0, inWave = 0.0;',
    '  if (uT > 3.0) {',                         // Dictation Studio: the page's writing is read out into a sound wave, then written back
    '    float hid = step(1.5, aE.w);',
    '    float o = fract(aE.w);',
    '    float key = (aE.w < 0.0 || hid > 0.5) ? r * 0.3 : o * 0.85;',     // the writing leaves the page in reading order
    '    float t34 = smoothstep(key, key + 0.25, clamp(uT - 3.0, 0.0, 1.0));',
    '    float wr = aE.w < 0.0 ? 1.0 : smoothstep(0.0, 1.0, (uW * 1.06 - o) / 0.06);',
    '    vec3 e = aE.xyz;',
    '    if (aE.w >= 0.0 && hid < 0.5) {',
    '      float bar = floor(aE.x / ' + WAVE_PITCH.toFixed(4) + ' + 0.5);',
    '      float live = 1.0 + 0.2 * sin(uTime * 2.3 + bar * 1.7) * sin(uTime * 0.83 + bar * 0.37);',
    '      e = vec3(e.x * uWave.x + uWave.w, e.y * uWave.y * live + uWave.z, e.z);',
    '    }',
    '    vec3 q = mix(e, aD, wr) + uS;',
    '    q.z += sin(wr * 3.14159) * 0.45 * (1.0 - hid);',     // a dot lifts toward the reader on its way to the page
    '    p = mix(p, q, t34);',
    '    p.z += sin(t34 * 3.14159) * 0.3 * (1.0 - hid) * step(0.0, aE.w);',
    '    show = mix(1.0, wr, hid * t34);',
    '    inWave = t34 * (1.0 - wr) * (1.0 - hid) * step(0.0, aE.w);',
    '  }',
    '  vec4 clip = uVP * vec4(p, 1.0);',
    '  float z = clip.w, yn = 0.0;',
    '  if (z > 0.05) {',
    '    vec2 ndc = clip.xy / z;',
    '    vec2 d = (ndc - uMouse) * uAspect;',
    '    float f = smoothstep(0.24, 0.0, length(d)) * uMotion;',
    '    ndc += normalize(d + vec2(0.0001)) * f * 0.03;',
    '    ndc.y += uNoteY * (1.0 - t01) * step(uT, 0.999);',    // before it is pinned, the note travels with the page
    '    clip.xy = (ndc + uShift) * z;',
    '    yn = ndc.y + uShift.y;',
    '  }',
    '  gl_Position = clip;',
    '  float kind = aM.z;',
    '  float settled = clamp(uT, 0.0, 1.0);',
    '  float hs = mix(role < 0.5 ? 1.0 : uH / 800.0, uH / 800.0, settled);',
    '  float km = kind > 1.5 ? mix(2.3, 1.7, settled) : (kind > 0.5 ? 1.2 : 1.0);',
    '  km = mix(km, 1.35, inWave);',                           // the bars of the wave are drawn a little heavier
    '  float sz = uSize * hs * km * (10.0 / max(z, 0.6));',
    '  gl_PointSize = clamp(sz * uDpr, 1.0, 8.0 * uDpr);',
    '  float front = max(uGlyph, clamp(uT * 8.0, 0.0, 1.0));',
    '  float ra = role < 0.5 ? front : (role < 1.5 ? mix(0.55, 0.85, max(settled, uDeep)) : mix(0.38, 0.6, settled)) * mix(1.0, front, uTop);',
    '  float ka = kind > 1.5 ? mix(0.95, 0.4, loose) : (kind > 0.5 ? 1.0 : 0.84);',
    '  ka = mix(ka, 0.95, inWave);',
    '  float fade = smoothstep(0.9, 4.0, z) * (1.0 - 0.9 * smoothstep(34.0, 80.0, z));',
    '  float win = smoothstep(uClip.x, uClip.x + 0.07, yn) * (1.0 - smoothstep(uClip.y - 0.07, uClip.y, yn));',
    '  vA = ra * ka * fade * uAlpha * show * mix(1.0, win, uClip.z);',
    '  vKind = kind;',
    '}'
  ].join('\n');

  var FRAG = [
    'precision mediump float;',
    'uniform vec3 uInk, uForest, uLime;',
    'varying float vA;',
    'varying float vKind;',
    'void main() {',
    '  float d = length(gl_PointCoord - 0.5);',
    '  float a = vA * smoothstep(0.5, 0.3, d);',
    '  if (a < 0.004) discard;',
    '  vec3 col = vKind < 0.5 ? uInk : (vKind < 1.5 ? uForest : uLime);',
    '  gl_FragColor = vec4(col * a, a);',
    '}'
  ].join('\n');

  function initGL() {
    if (gl || glFailed) return !!gl;
    try {
      var opts = { alpha: true, antialias: false, premultipliedAlpha: true, depth: false, stencil: false, powerPreference: 'high-performance' };
      gl = canvas.getContext('webgl', opts) || canvas.getContext('experimental-webgl', opts);
      if (!gl) throw new Error('no webgl');
      var sh = function (type, src) {
        var s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
        if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
        return s;
      };
      prog = gl.createProgram();
      gl.attachShader(prog, sh(gl.VERTEX_SHADER, VERT)); gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, FRAG));
      gl.linkProgram(prog);
      if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog));
      gl.useProgram(prog);
      ['uVP', 'uS', 'uShift', 'uMouse', 'uAspect', 'uT', 'uStep', 'uTime', 'uGlyph', 'uAlpha', 'uSize', 'uDpr', 'uH', 'uMotion', 'uNoteY', 'uW', 'uWave', 'uClip', 'uTop', 'uDeep', 'uInk', 'uForest', 'uLime']
        .forEach(function (n) { U[n] = gl.getUniformLocation(prog, n); });
      buildMeta(); buildScatter(); buildStack(); buildPage(); buildWave();
      var attr = function (name, arr, size, usage) {
        var b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, arr, usage);
        var loc = gl.getAttribLocation(prog, name); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, size, gl.FLOAT, false, 0, 0);
        return b;
      };
      bufA = attr('aA', A, 3, gl.DYNAMIC_DRAW);
      attr('aB', B, 3, gl.STATIC_DRAW); attr('aC', C, 3, gl.STATIC_DRAW); attr('aD', D, 3, gl.STATIC_DRAW); attr('aM', M, 4, gl.STATIC_DRAW);
      attr('aE', E, 4, gl.STATIC_DRAW);
      gl.disable(gl.DEPTH_TEST); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      gl.clearColor(0, 0, 0, 0);
      gl.uniform3f(U.uInk, 32 / 255, 45 / 255, 41 / 255);
      gl.uniform3f(U.uForest, 24 / 255, 61 / 255, 53 / 255);
      gl.uniform3f(U.uLime, 200 / 255, 224 / 255, 122 / 255);
      if (!listening) {
        listening = true;
        // a phone may take the graphics context away in the background: show the plain page until it returns
        canvas.addEventListener('webglcontextlost', function (e) { e.preventDefault(); glFailed = true; leave(); }, false);
        canvas.addEventListener('webglcontextrestored', function () { gl = null; prog = null; U = {}; glFailed = false; sync(); }, false);
      }
      return true;
    } catch (err) {
      gl = null; glFailed = true;
      return false;
    }
  }

  /* ---------- camera maths ---------- */
  var proj = new Float32Array(16), view = new Float32Array(16), vp = new Float32Array(16);
  function perspective(o, fovy, asp, n, f) {
    var t = 1 / Math.tan(fovy / 2);
    o[0] = t / asp; o[1] = 0; o[2] = 0; o[3] = 0; o[4] = 0; o[5] = t; o[6] = 0; o[7] = 0;
    o[8] = 0; o[9] = 0; o[10] = (f + n) / (n - f); o[11] = -1; o[12] = 0; o[13] = 0; o[14] = 2 * f * n / (n - f); o[15] = 0;
  }
  function lookAt(o, e, c) {
    var zx = e[0] - c[0], zy = e[1] - c[1], zz = e[2] - c[2], l = 1 / Math.hypot(zx, zy, zz); zx *= l; zy *= l; zz *= l;
    var xx = zz, xy = 0, xz = -zx; l = 1 / Math.hypot(xx, xy, xz); xx *= l; xz *= l;       // up = +y
    var yx = zy * xz - zz * xy, yy = zz * xx - zx * xz, yz = zx * xy - zy * xx;
    o[0] = xx; o[1] = yx; o[2] = zx; o[3] = 0; o[4] = xy; o[5] = yy; o[6] = zy; o[7] = 0; o[8] = xz; o[9] = yz; o[10] = zz; o[11] = 0;
    o[12] = -(xx * e[0] + xy * e[1] + xz * e[2]); o[13] = -(yx * e[0] + yy * e[1] + yz * e[2]); o[14] = -(zx * e[0] + zy * e[1] + zz * e[2]); o[15] = 1;
  }
  function mul(o, a, b) {
    for (var c = 0; c < 4; c++) for (var r = 0; r < 4; r++) o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3];
  }

  /* ---------- the scroll script ----------
     A state is 17 numbers: camera xyz, look-at xyz, T (0 note, 1 scatter, 2 stack, 3 page, 4 sound wave),
     step (sheets joined), shift xy (where the object sits on screen), alpha, glyph, dot size,
     W (how much of the dictated note is written, 0 to 1), the Dictation Studio step,
     follow (the camera tracks the line being written) and window (the object shows only inside its stage). */
  var hero = $('.hero'), stops = [], heroTop = 0, heroLen = 1, docLen = 1;
  var steps = $$('#steps .step'), specimens = $$('#steps .specimen'), stageSlot = $('#stageSlot'), dictSteps = $$('#dictSteps .step');
  var NS = 17, cur = new Float32Array(NS), ySmooth = 0, lastT = 0, mouse = [9, 9], mouseS = [0, 0], activeStep = 0, narrow = false;
  var dictCols = false, phone = false, activeDict = 0, pose = [1, 1, 0, 0], clipEl = null, reveal = null, parK = 1;
  // Phone scenes: "How it works" and "Dictation Studio" each pin a stage under the header. The 3D object stays
  // on top while the steps scroll up beneath it; where each step is on the screen decides what the object shows.
  var scenes = [
    { grid: $('.how-grid'), head: $('.how-head'), stage: $('#stage'), share: 0.44, pinned: false, y0: 0, yEnd: 0, zone: 0 },
    { grid: $('.dict-grid'), head: $('.dict-head'), stage: $('#dictStage'), share: 0.5, pinned: false, y0: 0, yEnd: 0, zone: 0 }
  ];
  var svh = CH;

  function heroState(h, o) {
    if (narrow) return heroNarrow(h, o);
    // The camera starts square-on in front of the screen, slides onto the line that runs through the
    // note and the pages behind it, then flies down that line.
    var s = clamp((h - 0.15) / 0.82); s = s * s * (3 - 2 * s);
    var e = smooth(0, 0.24, s), b = smooth(0, 0.22, s), d = DIVE * s;
    o[0] = (CC[0] - DIR[0] * LEAD) * e + DIR[0] * d;
    o[1] = (CC[1] - DIR[1] * LEAD) * e + DIR[1] * d;
    o[2] = D0 * (1 - e) + (-DIR[2] * LEAD) * e + DIR[2] * d;
    var lx = DIR[0] * b, ly = DIR[1] * b, lz = -1 + (DIR[2] + 1) * b;
    o[3] = o[0] + lx * 10; o[4] = o[1] + ly * 10; o[5] = o[2] + lz * 10;
    o[6] = smooth(0.36, 0.93, h); o[7] = 0; o[8] = 0; o[9] = 0; o[10] = 1; o[11] = smooth(0.03, 0.14, h); o[12] = 1.5;
    o[13] = 0; o[14] = 1; o[15] = 0; o[16] = 0;
    return o;
  }
  // Narrow windows and phones. Flying down the line is a tunnel on a narrow screen: the note grows past the edges,
  // then for a whole screen of scrolling there is nothing but outlines rushing by. Here the camera starts square-on
  // as above, backs away and rises until the note sits low on the screen and the pages behind it stand up the screen
  // as one stack, then comes down to face the middle of the stack while it comes apart, the shards framed to the
  // width of the screen. The dots grow a little as they go, toward the size they have in the next section.
  function heroNarrow(h, o) {
    var s = clamp((h - 0.15) / 0.82); s = s * s * (3 - 2 * s);
    var a = smooth(0, 0.42, s), c = smooth(0.34, 1, s);
    var f = DIR, fl = Math.hypot(f[0], f[2]), r = [-f[2] / fl, 0, f[0] / fl];             // along the line, right, up
    var u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]];
    var tf = Math.tan(FOV / 2), dEnd = Math.max(4 / (tf * CW / CH), 3.8 / tf), face = [-0.12, 0.06, 1], fn = Math.hypot(-0.12, 0.06, 1);
    for (var k = 0; k < 3; k++) {
      var e0 = k === 2 ? D0 : 0, l0 = k === 2 ? D0 - 10 : 0;                                // square-on, as at the top of the page
      var e1 = CC[k] - f[k] * 13.5 + r[k] * 1.2 + u[k] * 6, l1 = CC[k] + f[k] * 8 - u[k] * 0.8;  // over the stack, looking down it
      var e2 = S[k] + face[k] / fn * dEnd;                                                 // facing the shards
      o[k] = e0 + (e1 - e0) * a; o[k] += (e2 - o[k]) * c;
      o[3 + k] = l0 + (l1 - l0) * a; o[3 + k] += (S[k] - o[3 + k]) * c;
    }
    o[6] = smooth(0.5, 0.97, h); o[7] = 0; o[8] = 0; o[9] = 0; o[10] = 1; o[11] = smooth(0.03, 0.14, h); o[12] = 1.5 + 0.9 * smooth(0.5, 1, h);
    o[13] = 0; o[14] = 1; o[15] = 0; o[16] = 0;
    return o;
  }
  var K_FOV = 2 * Math.tan(FOV / 2);
  // How far back the camera sits so an object of the given size (world units) fits inside a slot.
  function fit(el, wo, ho, dMin) {
    var r = el.getBoundingClientRect(), vh = CH;
    return Math.max(dMin, wo * vh / (K_FOV * Math.max(80, r.width)), ho * vh / (K_FOV * Math.max(80, r.height)));
  }
  // A scene looks at the centre S from direction (dx, dy, dz) at distance d.
  function scene(dx, dy, dz, d, T, step, alpha, size, sx, sy, ly) {
    var l = Math.hypot(dx, dy, dz);
    return new Float32Array([S[0] + dx / l * d, S[1] + dy / l * d, S[2] + dz / l * d, S[0], S[1] + (ly || 0), S[2], T, step, sx || 0, sy || 0, alpha, 1, size, 0, 1, 0, 0]);
  }
  // Dictation Studio: the page seen from azimuth dx, with W of the note written, at step k.
  function dictScene(dx, dy, d, W, k, alpha) {
    var st = scene(dx, dy, 1, d, 4, 4, alpha, 2.2); st[13] = W; st[14] = k;
    return st;
  }
  function stackScene(k, d) {
    var az = 0.5 + (k - 1) * 0.17;
    return scene(Math.sin(az), 0.47, Math.cos(az), d, 2, k, 1, 2.5, 0, 0, 0.45);
  }
  // Each stop is a scroll position, a scene, and the slot (an empty box in the layout) the object is pinned to.
  // A pinned phone scene: where its stage reaches the header (y0), where it lets go again (yEnd),
  // and how far down the screen the room for the steps begins (zone).
  function placeScene(sc, top) {
    var cs = getComputedStyle(sc.stage), pin = parseFloat(cs.top) || 0;
    sc.zone = pin + sc.stage.offsetHeight;
    sc.y0 = top(sc.head) + sc.head.offsetHeight + (parseFloat(cs.marginTop) || 0) - pin;
    sc.yEnd = top(sc.grid) + sc.grid.offsetHeight - (parseFloat(getComputedStyle(sc.grid).paddingBottom) || 0) - sc.zone;
    // the scroll position at which a step comes onto the screen, and at which it sits right under the stage
    sc.enter = function (el) { return top(el) - svh + 10; };
    sc.arrive = function (el) { return top(el) - sc.zone - 16; };
  }
  function buildStops() {
    var vh = CH, sy = window.scrollY, k;
    var top = function (el) { return el.getBoundingClientRect().top + sy; };
    var mid = function (el) { return top(el) + el.offsetHeight / 2 - vh / 2; };
    var sP = $('#slotProblem'), sS = $('#slotStack'), sT = $('#slotTrust'), sC = $('#slotClose'), sD = $('#slotDict');
    var stage = $('#stage'), stageD = $('#dictStage'), how = scenes[0], dic = scenes[1];
    var windowed = function (st) { st[16] = 1; return st; };
    var kept = function (st) { if (phone) st[16] = 1; return st; };     // on a phone every object keeps inside its own slot
    if (narrow) {
      var track = $('#noteTrack'), fig = $('#heroNote');
      heroTop = top(track) - (parseFloat(getComputedStyle(fig).top) || 0); heroLen = Math.max(1, track.offsetHeight - fig.offsetHeight);
    } else { heroTop = top(hero); heroLen = Math.max(1, hero.offsetHeight - vh); }
    docLen = Math.max(1, document.documentElement.scrollHeight - vh);
    var dCloud = fit(sP, phone ? 8.8 : 12.4, 8.4, 14), dStack = how.pinned ? fit(sS, 7.0, 6.0, 15) : fit(sS, 8.3, 7.4, 15), dPage = fit(sT, 6.1, 8.0, 11);
    var away = function () { return scene(Math.sin(1.25), 0.5, Math.cos(1.25), dStack * 1.15, 2, 4, 0, 2.3); };
    stops = [{ y: heroTop + heroLen, s: heroState(1, new Float32Array(NS)), a: null }];
    stops.push({ y: mid(narrow ? sP : $('.problem')), s: kept(scene(-0.12, 0.03, 1, dCloud, 1, 0, 1, 2.6)), a: sP });

    // How it works: one sheet per step
    if (how.pinned) {
      // phone: the scatter leaves with its slot and gathers again, as the first sheet, in a stage pinned under
      // the header. Each later sheet joins while its step comes up the screen.
      placeScene(how, top);
      var gather = scene(Math.sin(0.33), 0.47, Math.cos(0.33), dStack * 1.2, 1.35, 0, 0, 2.5, 0, 0, 0.45);
      stops.push({ y: mid(sP) + vh * 0.5, s: kept(scene(-0.12, 0.03, 1, dCloud, 1, 0, 0, 2.6)), a: sP });
      stops.push({ y: how.y0 - vh * 0.85, s: windowed(gather), a: sS });
      stops.push({ y: how.y0 - vh * 0.2, s: windowed(stackScene(1, dStack)), a: sS });
      for (k = 2; k <= 4; k++) {
        stops.push({ y: how.enter(steps[k - 1]) - 40, s: windowed(stackScene(k - 1, dStack)), a: sS });
        stops.push({ y: how.arrive(steps[k - 1]), s: windowed(stackScene(k, dStack)), a: sS });
      }
      stops.push({ y: how.yEnd, s: windowed(stackScene(4, dStack)), a: sS });
      stops.push({ y: how.yEnd + vh * 0.45, s: away(), a: sS });
    } else {
      for (k = 1; k <= 4; k++) stops.push({ y: narrow ? top(stage) - vh * (0.82 - 0.17 * k) : mid(steps[k - 1]), s: stackScene(k, dStack), a: sS });
      stops.push({ y: narrow ? top($('#steps')) - vh * 0.1 : top($('.get')) - vh * 0.5, s: away(), a: sS });
    }

    // the approved page
    if (phone) stops.push({ y: mid(sT) - vh * 0.85, s: kept(scene(-0.3, 0.16, 1, dPage * 1.2, 2.45, 4, 0, 2.2)), a: sT });   // it forms in its slot as the slot comes up
    else stops.push({ y: mid($('.spec')), s: scene(Math.sin(0.9), 0.3, Math.cos(0.9), dPage * 1.3, 2.2, 4, 0, 2.2, 0.5, 0.2), a: null });
    stops.push({ y: mid(narrow ? sT : $('.trust')), s: kept(scene(-0.17, 0.035, 1, dPage, 3, 4, 1, 2.2)), a: sT });

    // Dictation Studio: wave, written, signed, coded
    var az = [-0.2, -0.09, 0.02, 0.12], written = [0, 0.73, 0.86, 1], at = [0.68, 0.42, 0.32, 0.22];
    // below desktop width the page leaves with the trust section and comes back, as a sound wave, in the Dictation stage
    if (narrow) stops.push({ y: mid(sT) + vh * 0.55, s: kept(scene(-0.17, 0.035, 1, dPage, 3, 4, 0, 2.2)), a: sT });
    if (dic.pinned) {
      // phone: a close-up. The wave fills the width, the camera follows the line being written down the page,
      // stays on the signature, moves to the highlighted sentence and its codes, then pulls back to the whole note.
      placeScene(dic, top);
      var y0 = dic.y0, e2 = dic.enter(dictSteps[1]) - svh * 0.42, a2 = dic.arrive(dictSteps[1]), a4 = dic.arrive(dictSteps[3]);
      var dWave = fit(sD, 6.3, 3.6, 9), dNear = fit(sD, 5.9, 3, 9), dCodes = fit(sD, 5.9, 4.7, 9), dFull = fit(sD, 6.0, 8.0, 11);
      var view = function (d, W, n, alpha, follow, a, lift) {
        var st = dictScene(a, 0.03, d, W, n, alpha);
        st[1] += lift || 0; st[4] += lift || 0; st[15] = follow;
        return windowed(st);
      };
      var wave = view(dWave, 0, 1, 1, 0, -0.12), text = view(dNear, 0.73, 2, 1, 1, -0.04), signed = view(dNear, 0.86, 3, 1, 1, 0.04);
      var coded = view(dCodes, 1, 4, 1, 0, 0.08, -1.1), whole = view(dFull, 1, 4, 1, 0, 0.12);
      // the camera pulls back to the whole note while the last step's sample card is on the screen
      var back = Math.min(Math.max(a4 + 60, top($('.specimen', dictSteps[3])) - dic.zone - (svh - dic.zone) * 0.55), dic.yEnd - vh * 0.3);
      stops.push({ y: y0 - vh * 0.85, s: view(dWave, 0, 1, 0, 0, -0.12), a: sD });
      stops.push({ y: y0 - vh * 0.3, s: wave, a: sD });
      stops.push({ y: e2, s: wave, a: sD });                                               // "Speak the visit"
      stops.push({ y: e2 + (a2 - e2) * 0.22, s: view(dNear, 0.1, 2, 1, 1, -0.1), a: sD });  // the camera goes to the top of the page
      stops.push({ y: a2, s: text, a: sD });                                               // "Dictation Studio writes the note"
      stops.push({ y: dic.enter(dictSteps[2]) - 40, s: text, a: sD });
      stops.push({ y: dic.arrive(dictSteps[2]), s: signed, a: sD });                       // "The doctor signs"
      stops.push({ y: dic.enter(dictSteps[3]) - 40, s: signed, a: sD });
      stops.push({ y: a4, s: coded, a: sD });                                              // "The signed note is already in CPT Studio"
      stops.push({ y: back, s: coded, a: sD });
      stops.push({ y: back + vh * 0.3, s: whole, a: sD });
      stops.push({ y: dic.yEnd, s: whole, a: sD });
      stops.push({ y: dic.yEnd + vh * 0.5, s: view(dFull, 1, 4, 0, 0, 0.12), a: sD });
    } else {
      // beside the steps (two columns) or in a block above them
      var dDict = fit(sD, 6.0, 8.0, 11), cD = 0;
      if (narrow) {
        cD = dictCols ? top($('.dict-grid')) + vh * 0.52 : top(stageD) + stageD.offsetHeight / 2;
        stops.push({ y: cD - vh * (dictCols ? 0.95 : 1.02), s: dictScene(az[0], 0.04, dDict, 0, 1, 0), a: sD });
      }
      for (k = 0; k < 4; k++) {
        var ds = dictScene(az[k], 0.04 - k * 0.012, dDict, written[k], k + 1, 1);
        if (dictCols) { stops.push({ y: mid(dictSteps[k]) - vh * 0.1, s: ds, a: sD }); stops.push({ y: mid(dictSteps[k]) + vh * 0.1, s: ds, a: sD }); }
        else stops.push({ y: cD - vh * at[k], s: ds, a: sD });
      }
      if (narrow) stops.push({ y: mid($('.close')), s: dictScene(0.17, -0.015, dDict, 1, 4, 0), a: sD });
      else stops.push({ y: mid($('.close')), s: dictScene(0.17, -0.015, fit(sC, 6.1, 8.0, 11), 1, 4, 1), a: sC });
    }
    for (k = 1; k < stops.length; k++) if (stops[k].y <= stops[k - 1].y) stops[k].y = stops[k - 1].y + 1;
  }
  var ndcA = [0, 0], ndcB = [0, 0];
  function slotNdc(el, st, o) {
    if (!el) { o[0] = st[8]; o[1] = st[9]; return; }
    var r = el.getBoundingClientRect();
    o[0] = (r.left + r.width / 2) / CW * 2 - 1; o[1] = 1 - (r.top + r.height / 2) / CH * 2;
  }
  function stateAt(y, o) {
    if (y < stops[0].y) { clipEl = null; return heroState(clamp((y - heroTop) / heroLen), o); }
    var i = 0; while (i < stops.length - 2 && y >= stops[i + 1].y) i++;
    var p0 = stops[i], p1 = stops[i + 1], t = clamp((y - p0.y) / (p1.y - p0.y)); t = t * t * (3 - 2 * t);
    for (var j = 0; j < NS; j++) o[j] = p0.s[j] + (p1.s[j] - p0.s[j]) * t;
    slotNdc(p0.a, p0.s, ndcA); slotNdc(p1.a, p1.s, ndcB);
    o[8] = ndcA[0] + (ndcB[0] - ndcA[0]) * t; o[9] = ndcA[1] + (ndcB[1] - ndcA[1]) * t;
    clipEl = p1.s[16] > 0 ? p1.a : (p0.s[16] > 0 ? p0.a : null);
    return o;
  }

  var lastVars = {};
  function setVar(el, name, v) {
    var key = name, s = v.toFixed(3);
    if (lastVars[key] !== s) { lastVars[key] = s; el.style.setProperty(name, s); }
  }

  function frame(now) {
    if (!running) return;
    raf = requestAnimationFrame(frame);
    // the easing runs in real time down to 4 frames a second, so after a slow frame (a phone busy painting the page)
    // the scene catches up with the scroll at once instead of showing a part of the page that has gone by
    var dt = Math.min(0.25, (now - lastT) / 1000 || 0.016); lastT = now;
    var y = window.scrollY;
    ySmooth += (y - ySmooth) * (1 - Math.exp(-dt * (coarse ? 20 : 10)));   // a finger already scrolls smoothly: follow it closely
    if (Math.abs(y - ySmooth) < 0.2) ySmooth = y;
    stateAt(ySmooth, cur);
    if (reveal) {
      // the loading intro's last act: the dots stream in along the trail of pages and assemble the note,
      // then the note becomes real text. Scrolling ends it at once.
      var q = (now - reveal.t0) / reveal.dur;
      if (q >= 1 || y > 6) reveal = null;
      else { cur[6] = 1 - smooth(0, 0.8, q); cur[11] = 1 - smooth(0.8, 1, q); parK = 0; }
    }

    // the page follows the same eased scroll position as the camera
    var h = clamp((ySmooth - heroTop) / heroLen);
    if (!narrow) setVar(hero, '--fade', smooth(0.01, 0.13, h));
    setVar(hero, '--melt', ySmooth < stops[0].y ? cur[11] : 1);
    hero.classList.toggle('is-away', h > 0.2);
    setVar(railMark, '--p', clamp(ySmooth / docLen));   // on the mark itself: changed on <html>, it restyles the whole page every frame
    var st = Math.round(clamp(cur[7], 1, 4));
    if (!narrow && st !== activeStep) {
      activeStep = st;
      steps.forEach(function (el, i) { el.classList.toggle('is-active', i + 1 === st); });
      specimens.forEach(function (el) { el.classList.toggle('is-on', +el.getAttribute('data-specimen') === st); });
    }
    var ds = Math.round(clamp(cur[14], 1, 4));
    if (dictCols && ds !== activeDict) {
      activeDict = ds;
      dictSteps.forEach(function (el, i) { el.classList.toggle('is-active', i + 1 === ds); });
    }

    var W = canvas.width, H = canvas.height, cssH = CH;
    perspective(proj, FOV, W / H, 0.1, 400);
    // a little parallax from the pointer once the note has let go of the page
    var par = ySmooth < stops[0].y ? Math.max(1 - smooth(0, 0.02, h), smooth(0.2, 0.5, h)) : 1;
    parK += (1 - parK) * 0.05; par *= parK;             // held still while the intro assembles the note
    // with a mouse the camera leans toward the pointer; with a finger there is none, so it sways slowly on its own
    var aimX = coarse ? Math.sin(now * 0.00041) * 1.5 : (mouse[0] > 2 ? 0 : mouse[0]), aimY = coarse ? Math.cos(now * 0.00033) * 1.2 : (mouse[1] > 2 ? 0 : mouse[1]);
    mouseS[0] += (aimX - mouseS[0]) * 0.05; mouseS[1] += (aimY - mouseS[1]) * 0.05;
    var pan = cur[15] ? cur[15] * followY(cur[13]) : 0;
    var eye = [cur[0] + mouseS[0] * 0.45 * par, cur[1] + mouseS[1] * 0.3 * par + pan, cur[2]];
    lookAt(view, eye, [cur[3], cur[4] + pan, cur[5]]);
    mul(vp, proj, view);

    if (ready && root.classList.contains('is-intro')) return;   // the loading intro covers the field: leave the graphics to its scan
    // A phone at rest: after half a second without scrolling, the slow sway and drift are drawn every other frame.
    // A skipped frame leaves the canvas alone, and the screen keeps the frame before it.
    restN = phone && ySmooth === y && !reveal ? restN + 1 : 0;
    if (restN > 30 && restN & 1) return;
    gl.viewport(0, 0, W, H);
    gl.clear(gl.COLOR_BUFFER_BIT);
    // The canvas is still cleared on every frame that is not skipped: a browser may show a frame only once the next
    // one is drawn (WebKit in testing does), so a canvas left alone after its last picture can keep that picture.
    // The field is up, even where this scroll position shows no object (a reload near the end of the page).
    if (!ready) { ready = true; root.classList.add('is-ready'); }
    if (cur[10] < 0.004) return;                         // nothing to draw while the object is faded out
    if (phone && cur[6] === 0 && cur[11] === 0) return;  // nor on a phone before the note starts to turn into dots: every dot is clear
    gl.uniformMatrix4fv(U.uVP, false, vp);
    var sc = reveal ? SR : S; gl.uniform3f(U.uS, sc[0], sc[1], sc[2]);
    gl.uniform2f(U.uShift, cur[8], cur[9]);
    gl.uniform2f(U.uMouse, mouse[0] - cur[8], mouse[1] - cur[9]);
    gl.uniform2f(U.uAspect, W / H, 1);
    gl.uniform1f(U.uT, cur[6]); gl.uniform1f(U.uStep, cur[7]);
    gl.uniform1f(U.uTime, now / 1000);
    // on a phone the objects are small, so their dots are drawn half as big again once the note has let go of the page
    gl.uniform1f(U.uGlyph, cur[11]); gl.uniform1f(U.uAlpha, cur[10]); gl.uniform1f(U.uSize, cur[12] * (phone ? 1 + 0.5 * clamp(cur[6]) : 1));
    gl.uniform1f(U.uDpr, W / CW); gl.uniform1f(U.uH, cssH); gl.uniform1f(U.uMotion, par);
    var cb = -9, ct = 9;
    if (cur[16] > 0.001 && clipEl) { var cr = clipEl.getBoundingClientRect(); ct = 1 - cr.top / CH * 2; cb = 1 - cr.bottom / CH * 2; }
    gl.uniform3f(U.uClip, cb, ct, cur[16]); gl.uniform1f(U.uTop, phone ? 1 : 0); gl.uniform1f(U.uDeep, phone && !reveal ? 1 : 0);
    gl.uniform1f(U.uNoteY, -Math.max(0, heroTop - y) * 2 / cssH);
    wavePose(cur[13], pose);
    if (narrow) pose[0] *= 0.88;                         // in a narrow column the wave stays clear of the progress ruler
    gl.uniform1f(U.uW, cur[13]); gl.uniform4f(U.uWave, pose[0], pose[1], pose[2], pose[3]);
    gl.drawArrays(gl.POINTS, 0, N);
  }

  function sizeCanvas() {
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(CW * dpr); canvas.height = Math.round(CH * dpr);
  }
  // Wide windows pin the whole hero and show each step's card beside the stack; narrower ones pin only the note.
  function applyLayout() {
    narrow = window.innerWidth < 1040;
    dictCols = window.innerWidth >= 760;
    phone = window.innerWidth < 640;
    root.classList.toggle('is-narrow', narrow);
    root.classList.toggle('dict-cols', dictCols);
    root.classList.toggle('is-phone', phone);
    specimens.forEach(function (el) {
      var home = narrow ? $('.step[data-step="' + el.getAttribute('data-specimen') + '"]') : stageSlot;
      if (el.parentNode !== home) home.appendChild(el);
      if (narrow) el.classList.remove('is-on');
    });
    activeStep = 0; activeDict = 0; lastVars = {};
    if (!dictCols) dictSteps.forEach(function (el, i) { el.classList.toggle('is-active', i === 0); });
    if (narrow) hero.style.removeProperty('--fade');
    layoutScenes();
  }
  // Phones: each pinned stage takes a share of the screen and leaves the steps room to be read under it.
  function layoutScenes() {
    var pin = header.offsetHeight, fig = $('#heroNote');
    svh = Math.min(probeS.offsetHeight || CH, CH);
    fig.classList.remove('chips-row');
    if (phone && (parseFloat(getComputedStyle(fig).top) || 0) + fig.offsetHeight > svh - 6) fig.classList.add('chips-row');
    scenes.forEach(function (sc) {
      var sh = Math.round(Math.min(svh * sc.share, svh - pin - 240));
      sc.pinned = phone && sh >= 150;
      sc.grid.classList.toggle('pinned', sc.pinned);
      if (!sc.pinned) { sc.grid.style.removeProperty('--pin'); sc.grid.style.removeProperty('--stage-h'); return; }
      sc.grid.style.setProperty('--pin', pin + 'px'); sc.grid.style.setProperty('--stage-h', sh + 'px');
    });
  }
  // The camera's height while it follows the writing: a little below the line being written.
  function followY(W) { return clamp(2.0 - 0.36 * clamp((W * 1.06 - 0.1) / 0.072, 0, 9) - 0.5, -1.25, 1.1); }
  function measure() { readSize(); applyLayout(); sizeCanvas(); placeNotes(); buildNote(); buildStops(); }

  // Reduced motion is respected unless the visitor turns the 3D scroll on themselves.
  var motionOptIn = false, noteHidden = false;
  try { motionOptIn = window.sessionStorage.getItem('quill-motion') === 'on'; } catch (e) {}
  function wantsImmersive() {
    var w = window.innerWidth, h = CH;
    return (!reduced.matches || motionOptIn) && !glFailed && w >= 320 && h >= 560 && h <= 2600;
  }
  // When the 3D scroll is off, say why in one line. Visitors on quillmd.com only see the reduced-motion
  // note, which lets them turn motion on; the WebGL and window-size notes are for previews and staging.
  function modeNote() {
    var box = $('#modeNote'), w = window.innerWidth, h = CH, msg = '', offer = false;
    var desktop = window.matchMedia('(hover: hover) and (pointer: fine)').matches;
    var live = /(^|\.)quillmd\.com$/i.test(window.location.hostname);
    if (!root.classList.contains('immersive') && !noteHidden) {
      if (glFailed) msg = live ? '' : 'The 3D scroll needs WebGL, which is not available in this browser.';
      else if (reduced.matches && !motionOptIn) { if (w >= 320 && h >= 560) { msg = 'Your system asks for reduced motion, so the 3D scroll is off.'; offer = true; } }
      else if (!live && desktop && (w < 320 || h < 560 || h > 2600)) msg = 'The 3D scroll is off at this window size.';
    }
    $('#modeText').textContent = msg; $('#motionOn').hidden = !offer; box.hidden = !msg;
  }
  $('#motionOn').addEventListener('click', function () {
    motionOptIn = true;
    try { window.sessionStorage.setItem('quill-motion', 'on'); } catch (e) {}
    sync();
  });
  $('#modeHide').addEventListener('click', function () { noteHidden = true; modeNote(); });
  function enter() {
    if (running) return;
    if (!initGL()) { leave(); return; }
    root.classList.add('immersive');
    measure();
    ySmooth = window.scrollY; lastT = performance.now();
    running = true; raf = requestAnimationFrame(frame);
  }
  function leave() {
    running = false; cancelAnimationFrame(raf); ready = false;
    root.classList.remove('immersive', 'is-ready', 'is-narrow', 'dict-cols', 'is-phone'); narrow = false; dictCols = false; phone = false;
    dictSteps.forEach(function (el, i) { el.classList.toggle('is-active', i === 0); });
    layoutScenes();
    specimens.forEach(function (el) {
      var home = $('.step[data-step="' + el.getAttribute('data-specimen') + '"]');
      if (home && el.parentNode !== home) home.appendChild(el);
      el.classList.remove('is-on');
    });
    steps.forEach(function (el, i) { el.classList.toggle('is-active', i === 0); });
    hero.classList.remove('is-away'); hero.style.removeProperty('--fade'); hero.style.removeProperty('--melt');
    lastVars = {};
    placeNotes();
  }
  var lastW = 0, lastH = 0;
  function sync() {
    readSize(); lastW = window.innerWidth; lastH = CH;
    if (lastW > 560) setMenu(false);
    if (wantsImmersive()) { if (running) measure(); else enter(); }
    else if (running || root.classList.contains('immersive')) leave();
    else placeNotes();
    modeNote();
  }

  var resizeTimer = 0;
  window.addEventListener('resize', function () {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(function () {
      // a phone's bars sliding in or out change window.innerHeight only: there is nothing to re-measure
      readSize();
      if (running && window.innerWidth === lastW && CH === lastH) return;
      sync();
    }, 140);
  });
  window.addEventListener('load', sync);
  var later = function () { clearTimeout(resizeTimer); resizeTimer = setTimeout(sync, 140); };
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(later);
  if (document.fonts && document.fonts.addEventListener) document.fonts.addEventListener('loadingdone', later);
  if (window.ResizeObserver) new ResizeObserver(later).observe($('#noteSheet'));
  if (reduced.addEventListener) reduced.addEventListener('change', sync);
  window.addEventListener('pointermove', function (e) {
    if (e.pointerType === 'touch') return;
    mouse[0] = e.clientX / CW * 2 - 1; mouse[1] = 1 - e.clientY / CH * 2;
  }, { passive: true });
  document.documentElement.addEventListener('mouseleave', function () { mouse[0] = 9; mouse[1] = 9; });
  document.addEventListener('visibilitychange', function () {
    if (document.hidden) { if (running) { running = false; cancelAnimationFrame(raf); } }
    else if (root.classList.contains('immersive') && !running) { running = true; lastT = performance.now(); raf = requestAnimationFrame(frame); }
  });

  sync();

  /* ====================================================================
     3. The loading intro (see the script in <head> for when it plays)
     ==================================================================== */
  // The intro plays on every page load, a reload too. The script in <head> (which cannot change without changing
  // the page's CSP) still skips it while this tab's sessionStorage holds "quill-intro", which earlier versions of
  // this file wrote once the intro had played: the flag is cleared here, and nothing writes it any more.
  try { window.sessionStorage.removeItem('quill-intro'); } catch (e) {}
  // When it ends, in ms since the page was first shown (the clock of performance.now(), less introAt below: for a
  // page on screen from the start, since the address was entered): at INTRO_END once the page, its fonts and the 3D
  // field are in, and never sooner than INTRO_SEEN after the intro was first painted (on a slow phone network much of
  // INTRO_END goes by before anything is on screen); on a slower connection as soon as they are in, and at INTRO_MAX
  // whatever has or has not arrived. A key, a wheel turn or a swipe ends it at once. The logo's glide into the
  // header follows.
  var INTRO_END = 3100, INTRO_MAX = 5200, INTRO_SEEN = 2600;
  var introEl = $('#intro'), introOn = root.classList.contains('is-intro'), introT0 = performance.now();
  var pageIn = document.readyState === 'complete', fontsIn = !(document.fonts && document.fonts.ready);
  var endAt = 0, endAll = false, fillFrom = null, level = 0, levelAt = 0;
  // A page Chrome prerendered (an address-bar prediction, speculation rules) or one opened in a background tab is
  // first seen later than it loaded: its intro waits for that moment (introShown) and is timed from it (introAt).
  var introAt = 0, introWait = introOn && (!!document.prerendering || document.visibilityState === 'hidden');
  // The highlighter fills steadily toward the end, never far ahead of what has really arrived ("level", which
  // creeps on while it waits). Each step goes to a linear CSS transition aimed 0.6 s ahead, so the fill keeps
  // moving while the page is busy starting up.
  function fillAt(t) {
    var ease = function (u) { return 0.5 * u + 0.5 * u * u * (3 - 2 * u); };
    if (endAt) return fillFrom[1] + (1 - fillFrom[1]) * ease(clamp((t - fillFrom[0]) / Math.max(1, endAt - fillFrom[0])));
    return Math.min(0.06 + 0.94 * ease(clamp(t / INTRO_END)), level + 0.06 * (1 - Math.exp((levelAt - t) / 1500)));
  }
  function setFill(now) {
    var ahead = endAt ? clamp(endAt - now, 80, 600) : 600;
    introEl.style.setProperty('--load-t', Math.round(ahead) + 'ms');
    introEl.style.setProperty('--load', fillAt(now + ahead).toFixed(3));
  }
  // The end: INTRO_END, or half a second from now if that is later, and not sooner than INTRO_SEEN after the first
  // paint; never after INTRO_MAX; a scan pass under way finishes first, and the intro ends as its logo is whole.
  // Planned at INTRO_MAX before everything was in, it is planned again once it is (introCheck).
  function planEnd(now, all) {
    var paint = performance.getEntriesByType ? performance.getEntriesByType('paint') : [];
    var seen = Math.max(0, (paint.length ? paint[0].startTime : introT0) - introAt);
    fillFrom = [now, fillAt(now)];
    endAt = Math.min(INTRO_MAX, Math.max(all ? Math.max(INTRO_END, seen + INTRO_SEEN, now + 500) : INTRO_MAX, passEnd(now)));
    endAll = all;
  }
  // The end moves later (to let a scan pass finish, never beyond INTRO_MAX): the fill goes on from where it is.
  function moveEnd(now, at) {
    if (!endAt || at <= endAt) return;
    fillFrom = [now, fillAt(now)];
    endAt = Math.min(INTRO_MAX, at);
  }
  function introCheck() {
    if (!introOn || introWait) return;
    var now = performance.now() - introAt, fieldIn = ready || !running, all = pageIn && fontsIn && fieldIn;
    if (!root.classList.contains('is-intro')) { introOn = false; introInputs(false); stopScan(); return; }   // a 7-second fallback got there first
    // how much has really arrived: the page itself, its fonts, its scripts and styles, the 3D field
    var lv = 0.3 + (fontsIn ? 0.3 : 0) + (pageIn ? 0.2 : 0) + (fieldIn ? 0.12 : 0);
    if (lv !== level) { level = lv; levelAt = now; }
    // planned at INTRO_MAX because something was missing: planned again (sooner) once everything is in
    if (endAt ? all && !endAll : all || now >= INTRO_MAX - 1200) planEnd(now, all);
    setFill(now);
    // a running scan ends the intro itself once its logo is whole (scanFrame); this is the backstop
    if (endAt && now >= endAt + (scan ? 400 : 0)) { introLeave(); return; }
    setTimeout(introCheck, 80);
  }
  // A visitor who acts during the intro is let in at once, so the page never moves or takes the focus unseen under
  // it: a key (not a modifier alone, nor a key still held down from the page before), a wheel turn, a finger that
  // moves more than 10 px (a swipe, beyond a tap's slop). Not a tap or a click: a tap's click is aimed once the
  // finger lifts, and with the intro gone it would land on the page under it. For the same reason the touch that
  // lets the visitor in still ends on the intro, its click included: the intro takes clicks until 0.4 s after it.
  var touchAt = null, INTRO_INPUTS = ['keydown', 'wheel', 'touchstart', 'touchmove'];
  var MODIFIER = /^(Shift|Control|Alt|AltGraph|Meta|OS|CapsLock|Fn|FnLock|Hyper|Super|Symbol|SymbolLock|NumLock|ScrollLock)$/;
  function introInput(e) {
    var p = e.touches && e.touches[0];
    if (e.type === 'keydown' && (e.repeat || MODIFIER.test(e.key))) return;
    if (e.type === 'touchstart') { touchAt = p ? [p.clientX, p.clientY] : null; return; }
    if (e.type === 'touchmove') {
      if (p && touchAt && Math.hypot(p.clientX - touchAt[0], p.clientY - touchAt[1]) <= 10) return;
      introEl.style.pointerEvents = 'auto';
      var release = function () {
        window.removeEventListener('touchend', release, true); window.removeEventListener('touchcancel', release, true);
        setTimeout(function () { introEl.style.pointerEvents = ''; }, 400);
      };
      window.addEventListener('touchend', release, true); window.addEventListener('touchcancel', release, true);
    }
    introLeave();
  }
  function introInputs(on) {
    INTRO_INPUTS.forEach(function (t) {
      if (on) window.addEventListener(t, introInput, { capture: true, passive: true });
      else window.removeEventListener(t, introInput, { capture: true });
    });
  }
  function introLeave() {
    if (!introOn) return;
    introOn = false;
    introInputs(false);
    stopScan();
    if (!root.classList.contains('is-intro')) return;
    introEl.style.setProperty('--load-t', '250ms'); introEl.style.setProperty('--load', '1');
    var logo = $('#introBrand'), home = $('.top .brand').getBoundingClientRect();
    // the logo glides to its place in the header: same left edge, same centre line, natural size
    logo.style.transform = 'translate(calc(-50% + ' + (home.left + logo.offsetWidth / 2 - CW / 2).toFixed(1) + 'px), calc(-50% + ' +
      (home.top + home.height / 2 - introEl.offsetHeight * 0.46).toFixed(1) + 'px)) scale(1)';
    root.classList.remove('is-intro'); root.classList.add('intro-out');
    if (running && window.scrollY < 4) reveal = { t0: performance.now(), dur: 1700 };
    setTimeout(function () { root.classList.remove('intro-out'); }, 900);
  }

  /* While the page loads the logo is "scanned": a band of highlighter-coloured cells sweeps across and the logo
     forms behind it. The effect is HorizonX "Pixel Scan" (itself after fand's CodePen recreation of a piece by
     Smertimba Graphics), re-tinted to this page's two colours, with three fixed grids, and run without a
     library on a small canvas of its own. Without WebGL the plain logo simply fades in. */
  var scan = null;
  var SCAN_FRAG = [
    '#ifdef GL_FRAGMENT_PRECISION_HIGH',
    'precision highp float;',
    '#else',
    'precision mediump float;',
    '#endif',
    'uniform sampler2D src;',
    'uniform vec2 res, off, uvs;',               // logo size and corner on the canvas (device px), and its share of the texture
    'uniform float t;',                          // where the band is: 0 nothing yet, 1 the whole logo
    'const float W = 0.22;',
    'const vec3 LIME = vec3(0.78, 0.88, 0.47), FOREST = vec3(0.094, 0.239, 0.208);',
    'vec4 tex(vec2 uv, float bias) {',
    '  if (uv.x < 0. || uv.x > 1. || uv.y < 0. || uv.y > 1.) return vec4(0.);',
    '  return texture2D(src, vec2(uv.x * uvs.x, 1. - (1. - uv.y) * uvs.y), bias);',
    '}',
    'float hash(vec2 p) { return fract(sin(dot(p, vec2(48.59, 39.85))) * 3984.); }',
    'float sdBox(vec2 p, float r) { vec2 q = abs(p) - r; return min(length(q), max(q.y, q.x)); }',
    'float along(vec2 p, float scale) { return p.x / (scale * 2.) + .5; }',
    'vec4 cell(vec2 p, vec2 pi, float scale, float tt, float edge) {',
    '  vec2 pc = pi + .5;',
    '  vec2 uvc = pc / scale; uvc.y /= res.y / res.x; uvc = uvc * .5 + .5;',
    '  if (uvc.x < 0. || uvc.x > 1. || uvc.y < 0. || uvc.y > 1.) return vec4(0.);',
    '  float alpha = smoothstep(.0, .1, tex(uvc, 3.).a);',
    '  vec3 col = mix(LIME, FOREST, step(.78, hash(pi + 7.3)));',
    '  float anim = smoothstep(W * 2., .0, abs(along(pi, scale) + hash(pi) * W - tt));',
    '  float a = anim * mix(1., clamp(.3 / abs(sdBox(p - pc, .5)), 0., 4.), edge * pow(anim, 10.));',
    '  return vec4(col, 1.) * a * alpha;',
    '}',
    'vec4 cells(vec2 p, float scale, float tt) {',
    '  vec2 pi = floor(p); vec2 d = vec2(0., 1.);',
    '  vec4 cc = cell(p, pi, scale, tt, .2) * 4.;',
    '  cc += cell(p, pi + d.xy, scale, tt, .9); cc += cell(p, pi - d.xy, scale, tt, .9);',
    '  cc += cell(p, pi + d.yx, scale, tt, .9); cc += cell(p, pi - d.yx, scale, tt, .9);',
    '  return cc / 8.;',
    '}',
    'vec4 grid(vec2 uv, vec2 p, float tt, float scale) {',
    '  vec4 c = tex(uv, 0.);',
    '  vec2 pi = floor(p * scale);',
    '  tt = tt * (1. + W * 5.) - W * 2.;',       // at 1 the band has left the far end and every cell has gone
    '  c *= smoothstep(tt, tt - W, along(pi, scale) + hash(pi) * W);',
    '  return c + cells(p * scale, scale, tt) * 1.5;',
    '}',
    'void main() {',
    '  vec2 uv = (gl_FragCoord.xy - off) / res;',
    '  vec2 p = uv * 2. - 1.; p.y *= res.y / res.x;',
    '  vec4 c = (grid(uv, p, t, 17.3) + grid(uv, p, t, 13.94) + grid(uv, p, t, 6.96)) / 3.;',
    '  c *= smoothstep(0., 0.01, t);',
    '  if (c.a > 1.) c /= c.a;',
    '  gl_FragColor = c;',
    '}'
  ].join('\n');
  // The logo, redrawn on a 2D canvas piece by piece exactly where the browser put it: the outlined parts
  // from their own path data, the hairline, and any plain type letter by letter.
  function drawLogo(c, logo, k) {
    var r, cs, i, j;
    for (i = 0; i < logo.children.length; i++) {
      var el = logo.children[i];
      if (!el.getClientRects().length) continue;                     // hidden at this width
      r = el.getBoundingClientRect(); cs = getComputedStyle(el);
      if (el.tagName.toLowerCase() === 'svg') {
        var use = el.querySelector('use'), sym = use && document.getElementById((use.getAttribute('href') || '').slice(1));
        if (!sym) continue;
        var vb = sym.viewBox.baseVal, sx = r.width / vb.width, sy = r.height / vb.height;
        c.save(); c.translate(r.left - vb.x * sx, r.top - vb.y * sy); c.scale(sx, sy);
        for (j = 0; j < sym.children.length; j++) {
          var p = sym.children[j], d = p.getAttribute('d'), ink = function (v) { return v === 'currentColor' ? cs.color : v; };
          if (!d) continue;
          var shape = new Path2D(d), alpha = parseFloat(p.getAttribute('opacity'));
          c.globalAlpha = isNaN(alpha) ? 1 : alpha;
          c.fillStyle = ink(p.getAttribute('fill') || '#000'); c.fill(shape);
          if (p.getAttribute('stroke')) {
            c.strokeStyle = ink(p.getAttribute('stroke')); c.lineWidth = parseFloat(p.getAttribute('stroke-width')) || 1;
            c.lineJoin = p.getAttribute('stroke-linejoin') || 'miter'; c.stroke(shape);
          }
        }
        c.restore();
      } else if (el.classList.contains('brand-sep')) {
        c.fillStyle = cs.backgroundColor; c.fillRect(r.left, r.top, r.width, r.height);
      }
    }
    var walker = document.createTreeWalker(logo, NodeFilter.SHOW_TEXT, null), node, range = document.createRange();
    c.textBaseline = 'alphabetic';
    while ((node = walker.nextNode())) {
      if (!node.nodeValue.trim() || !node.parentNode.getClientRects || !node.parentNode.getClientRects().length) continue;
      cs = getComputedStyle(node.parentNode);
      c.font = cs.fontStyle + ' ' + cs.fontWeight + ' ' + (parseFloat(cs.fontSize) * k) + 'px ' + cs.fontFamily; c.fillStyle = cs.color;
      for (i = 0; i < node.nodeValue.length; i++) {
        range.setStart(node, i); range.setEnd(node, i + 1); r = range.getBoundingClientRect(); if (!r.width) continue;
        var m = c.measureText(node.nodeValue[i]), asc = m.fontBoundingBoxAscent || parseFloat(cs.fontSize) * k * 0.8, desc = m.fontBoundingBoxDescent || parseFloat(cs.fontSize) * k * 0.2;
        c.fillText(node.nodeValue[i], r.left, r.top + (r.height - (asc + desc)) / 2 + asc);
      }
    }
  }
  // Is the plain logo on show, its CSS fade-in ("arrive") at least half way? Then a scan starts from the whole logo
  // and takes it apart before it forms again, instead of making it vanish.
  function logoShown() {
    var logo = $('#introBrand'), fade = logo.getAnimations ? logo.getAnimations().filter(function (a) { return a.animationName === 'arrive'; })[0] : null;
    return fade ? (fade.currentTime || 0) > 700 : performance.now() - introT0 > 620;
  }
  function startScan() {
    // a first pass that could not be whole before the intro must end never starts
    if (scan || !introOn || introWait || performance.now() - introAt + APART + FORM > (endAt || INTRO_MAX)) return;
    var logo = $('#introBrand'), cv = $('#introScan'), dpr = Math.min(window.devicePixelRatio || 1, 3), M = Math.round(26 * dpr) / dpr;
    try {
      var r = logo.getBoundingClientRect(); if (r.width < 20) return;
      // everything sits on whole screen pixels, so the canvas logo and the real one coincide when they change places
      var x0 = Math.floor(r.left * dpr) / dpr, y0 = Math.floor(r.top * dpr) / dpr;
      var W = Math.ceil((r.right - x0) * dpr) / dpr, H = Math.ceil((r.bottom - y0) * dpr) / dpr, pot = function (n) { var v = 1; while (v < n) v *= 2; return v; };
      var tw = pot(Math.round(W * dpr)), th = pot(Math.round(H * dpr));
      var srcCv = document.createElement('canvas'); srcCv.width = tw; srcCv.height = th;
      var c = srcCv.getContext('2d'); c.scale(dpr, dpr); c.translate(-x0, -y0);
      drawLogo(c, logo, r.width / logo.offsetWidth);
      cv.width = Math.round((W + 2 * M) * dpr); cv.height = Math.round((H + 2 * M) * dpr);
      cv.style.left = (x0 - M) + 'px'; cv.style.top = (y0 - M) + 'px'; cv.style.width = (cv.width / dpr) + 'px'; cv.style.height = (cv.height / dpr) + 'px';
      var g = cv.getContext('webgl', { alpha: true, premultipliedAlpha: true, antialias: false });
      if (!g) return;
      var sh = function (type, text) {
        var o = g.createShader(type); g.shaderSource(o, text); g.compileShader(o);
        if (!g.getShaderParameter(o, g.COMPILE_STATUS)) throw new Error(g.getShaderInfoLog(o));
        return o;
      };
      var pr = g.createProgram();
      g.attachShader(pr, sh(g.VERTEX_SHADER, 'attribute vec2 a; void main() { gl_Position = vec4(a, 0., 1.); }'));
      g.attachShader(pr, sh(g.FRAGMENT_SHADER, SCAN_FRAG)); g.linkProgram(pr);
      if (!g.getProgramParameter(pr, g.LINK_STATUS)) throw new Error(g.getProgramInfoLog(pr));
      g.useProgram(pr);
      g.bindBuffer(g.ARRAY_BUFFER, g.createBuffer()); g.bufferData(g.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), g.STATIC_DRAW);
      var loc = g.getAttribLocation(pr, 'a'); g.enableVertexAttribArray(loc); g.vertexAttribPointer(loc, 2, g.FLOAT, false, 0, 0);
      g.pixelStorei(g.UNPACK_FLIP_Y_WEBGL, true); g.pixelStorei(g.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
      g.bindTexture(g.TEXTURE_2D, g.createTexture()); g.texImage2D(g.TEXTURE_2D, 0, g.RGBA, g.RGBA, g.UNSIGNED_BYTE, srcCv);
      g.generateMipmap(g.TEXTURE_2D);
      g.texParameteri(g.TEXTURE_2D, g.TEXTURE_MIN_FILTER, g.LINEAR_MIPMAP_LINEAR); g.texParameteri(g.TEXTURE_2D, g.TEXTURE_MAG_FILTER, g.LINEAR);
      g.texParameteri(g.TEXTURE_2D, g.TEXTURE_WRAP_S, g.CLAMP_TO_EDGE); g.texParameteri(g.TEXTURE_2D, g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE);
      g.uniform2f(g.getUniformLocation(pr, 'res'), W * dpr, H * dpr); g.uniform2f(g.getUniformLocation(pr, 'off'), M * dpr, M * dpr);
      g.uniform2f(g.getUniformLocation(pr, 'uvs'), W * dpr / tw, H * dpr / th);
      g.enable(g.BLEND); g.blendFunc(g.ONE, g.ONE_MINUS_SRC_ALPHA); g.clearColor(0, 0, 0, 0); g.viewport(0, 0, cv.width, cv.height);
      // t0 and from -1: where the first pass starts from is decided with the scan's first frame, and its clock starts
      // with the next one (see scanFrame)
      scan = { g: g, ut: g.getUniformLocation(pr, 't'), t0: -1, t: -1, k: 1, on: false, raf: 0, from: -1, passes: 0, box: [r.left, r.top, r.width] };
      scan.raf = requestAnimationFrame(scanFrame);
    } catch (e) { scan = null; introEl.classList.remove('is-scanning'); }
  }
  /* One pass: (take the logo apart,) form it behind the band. The whole logo holds a moment between passes, and
     they repeat while the page loads. Once the end is known, the last pass is timed to finish with it (at 0.7 to 1
     times its usual speed, after a hold of at least 250 ms) and the whole logo then holds until the intro ends;
     with too little time left for a pass it simply holds. All times in ms. */
  var APART = 500, FORM = 950;
  function passEnd(now) {          // when the logo will next be whole (now, if it is)
    if (!scan) return now;
    return Math.max(now, (scan.t0 < 0 ? now : scan.t0) + ((scan.from !== 0 ? APART : 0) + FORM) * scan.k);
  }
  function nextPass(wholeAt, now) {   // 0: the logo holds; otherwise a pass starts now, at this speed
    var P = APART + FORM, R;
    if (!endAt) return now - wholeAt >= 450 && now + P <= INTRO_MAX ? 1 : 0;   // still loading: the usual rhythm
    R = endAt - wholeAt;
    if (R < 0.7 * P + 250) return 0;                                          // no room for another pass
    if (R > P + 1000) return now - wholeAt >= 450 ? 1 : 0;                    // room for more: the usual rhythm, then look again
    if (now - wholeAt < R - P * clamp((R - 300) / P, 0.7, 1)) return 0;       // the hold before the last pass
    return clamp((endAt - now) / P, 0.7, 1.05);
  }
  function scanFrame(now) {
    if (!scan) return;
    now -= introAt;
    var e, apart, built, t, k;
    // The first frame only shows where the pass starts from: the whole logo if it is on show, else nothing. The clock
    // starts with the next frame, so the cost of a new graphics context's first frame never shows as a jump; an end
    // planned meanwhile waits for this first pass. A pass that could no longer be whole before the last moment the
    // intro can end (INTRO_MAX and the backstop's 400 ms: a long stall since startScan) never starts: the canvas
    // still shows where it would start from, and the plain logo takes over from it.
    if (scan.t0 < 0) {
      if (scan.from < 0) scan.from = logoShown() ? 1 : 0;
      else if (now + (scan.from ? APART : 0) + FORM > INTRO_MAX + 400) { stopScan(); return; }
      else { scan.t0 = now; moveEnd(now, passEnd(now)); }
    }
    if (scan.t0 < 0) t = scan.from;
    else {
      e = now - scan.t0; apart = (scan.from ? APART : 0) * scan.k; built = apart + FORM * scan.k;
      if (e >= built) {
        if (endAt && now >= endAt) { introLeave(); return; }      // the logo is whole and the time has come
        k = nextPass(scan.t0 + built, now);
        if (k) { scan.t0 = now; scan.from = 1; scan.k = k; scan.passes++; e = 0; apart = APART * k; built = apart + FORM * k; }
      }
      t = e >= built ? 1 : (e < apart ? 1 - smooth(0, apart, e) : smooth(apart, built, e));
    }
    if (t !== scan.t) { scan.t = t; scan.g.uniform1f(scan.ut, t); scan.g.clear(scan.g.COLOR_BUFFER_BIT); scan.g.drawArrays(scan.g.TRIANGLE_STRIP, 0, 4); }
    if (!scan.on) { scan.on = true; introEl.classList.add('is-scanning'); }   // the canvas takes over from the plain logo with its first frame
    scan.raf = requestAnimationFrame(scanFrame);
  }
  function stopScan() {
    if (!scan) return;
    cancelAnimationFrame(scan.raf);
    introEl.classList.remove('is-scanning');                 // the real logo takes over for the glide to the header
    var lose = scan.g.getExtension('WEBGL_lose_context'); if (lose) lose.loseContext();
    scan = null;
  }
  // First shown (a prerendered page activated, a background tab brought forward): the intro starts over, as on any
  // other load, timed from here. The two 7-second fallbacks count from the navigation (the timer in <head>, pinned
  // by the page's CSP, and the animation on .intro in site.css): the CSS one starts again with the intro; the
  // head's removal, if it has not come yet, is put back once; and site.js keeps 7 seconds of its own from here.
  function introShown() {
    if (!introWait || document.prerendering || document.visibilityState === 'hidden') return;
    introWait = false;
    document.removeEventListener('visibilitychange', introShown);
    document.removeEventListener('prerenderingchange', introShown);
    var due = root.classList.contains('is-intro'), hold = null;
    root.classList.remove('is-intro'); void introEl.offsetWidth; root.classList.add('is-intro');
    introAt = introT0 = performance.now();
    if (due) {
      hold = new MutationObserver(function () {
        if (!introOn) hold.disconnect();
        else if (!root.classList.contains('is-intro')) { hold.disconnect(); root.classList.add('is-intro'); }
      });
      hold.observe(root, { attributes: true, attributeFilter: ['class'] });
    }
    setTimeout(function () { if (hold) hold.disconnect(); root.classList.remove('is-intro'); }, 7000);
    if (fontsIn) startScan();
    introCheck();
  }
  if (introWait) {
    document.addEventListener('visibilitychange', introShown);
    document.addEventListener('prerenderingchange', introShown);
  }
  if (introOn) {
    introInputs(true);
    // Back from the back/forward cache: the CSS failsafe's clock (the document timeline) ran on while the page was
    // stored, and may have hidden the intro under the glide this script is about to play. site.js ends it from here.
    window.addEventListener('pageshow', function (e) { if (e.persisted) introEl.style.animation = 'none'; });
    window.addEventListener('load', function () { pageIn = true; });
    window.addEventListener('resize', function () {
      // the scan is drawn where the logo stood when it began: if the logo has moved, the plain logo takes over
      if (!scan) return;
      var r = $('#introBrand').getBoundingClientRect();
      if (Math.abs(r.left - scan.box[0]) > 0.5 || Math.abs(r.top - scan.box[1]) > 0.5 || Math.abs(r.width - scan.box[2]) > 0.5) stopScan();
    });
    var fontsDone = function () { sync(); fontsIn = true; startScan(); };
    if (fontsIn) startScan(); else document.fonts.ready.then(fontsDone);
    introCheck();
  }
})();
