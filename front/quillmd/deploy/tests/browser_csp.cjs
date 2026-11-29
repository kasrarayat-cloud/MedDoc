// browser_csp.cjs <https-port> <out.json> - the page under its real headers in headless Chromium.
// quillmd.com and www.quillmd.com are mapped to 127.0.0.1:<https-port> (a test host started by e2e.sh,
// serving the act's vhost, snippet and release; its certificate is the test CA's, hence
// ignoreHTTPSErrors). Fails on: any securitypolicyviolation event, any console error, any page
// error, any failed request or answer >= 400, any request to another origin, a font not loaded
// from /fonts/, or the inline script not having run.
// The playwright package: QF_PLAYWRIGHT=<path to it>, or resolvable as "playwright".
const path = require('path');
const fs = require('fs');
const { chromium } = require(process.env.QF_PLAYWRIGHT || 'playwright');
const [port, out] = process.argv.slice(2);
(async () => {
  const browser = await chromium.launch({
    headless: true, chromiumSandbox: false,
    args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader',
           `--host-resolver-rules=MAP quillmd.com 127.0.0.1:${port}, MAP www.quillmd.com 127.0.0.1:${port}`],
  });
  const report = { runs: [] };
  let bad = 0;
  for (const [name, w, h, mobile, host] of [['desktop', 1440, 900, false, 'quillmd.com'], ['phone', 390, 844, true, 'www.quillmd.com']]) {
    const ctx = await browser.newContext({ viewport: { width: w, height: h }, isMobile: mobile, hasTouch: mobile, ignoreHTTPSErrors: true });
    await ctx.addInitScript(() => {
      window.__csp = [];
      document.addEventListener('securitypolicyviolation', e => window.__csp.push(`${e.violatedDirective} ${e.blockedURI} ${e.sourceFile || ''}:${e.lineNumber || ''}`));
    });
    const page = await ctx.newPage();
    const errors = [], failed = [], foreign = [], fonts = [];
    page.on('console', m => { if (m.type() === 'error') errors.push(m.text().slice(0, 300)); });
    page.on('pageerror', e => errors.push('PAGEERROR ' + e.message.slice(0, 300)));
    page.on('requestfailed', r => failed.push(r.url().slice(0, 160) + ' ' + ((r.failure() || {}).errorText || '')));
    page.on('response', r => {
      const u = new URL(r.url());
      if (r.status() >= 400) failed.push(r.status() + ' ' + r.url().slice(0, 160));
      if (u.pathname.startsWith('/fonts/') && u.pathname.endsWith('.woff2')) fonts.push(r.status() + ' ' + u.pathname);
    });
    page.on('request', r => {
      const u = new URL(r.url());
      if (!['data:', 'blob:'].includes(u.protocol) && u.hostname !== host) foreign.push(r.url().slice(0, 160));
    });
    await page.goto(`https://${host}/`, { waitUntil: 'load', timeout: 60000 });
    await page.waitForTimeout(5000);
    await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight / 3));
    await page.waitForTimeout(1500);
    const state = await page.evaluate(async () => {
      await document.fonts.ready;
      return {
        csp: window.__csp,
        htmlClass: document.documentElement.className,
        loadedFamilies: [...new Set([...document.fonts].filter(f => f.status === 'loaded').map(f => f.family.replace(/"/g, '')))],
        canvases: document.querySelectorAll('canvas').length,
      };
    });
    const run = { name, host, errors, failed, foreign, fontResponses: fonts, ...state };
    const problems = [];
    if (state.csp.length) problems.push('CSP violations: ' + state.csp.join(' | '));
    if (errors.length) problems.push('console errors: ' + errors.join(' | '));
    if (failed.length) problems.push('failed requests: ' + failed.join(' | '));
    if (foreign.length) problems.push('requests to another origin: ' + foreign.join(' | '));
    if (!fonts.length || fonts.some(f => !f.startsWith('200 '))) problems.push('fonts from /fonts/: ' + (fonts.join(', ') || 'none requested'));
    if (!state.loadedFamilies.length) problems.push('no web font loaded');
    if (!/\bjs\b/.test(state.htmlClass)) problems.push('the inline <head> script did not run (no "js" class on <html>)');
    run.problems = problems;
    bad += problems.length;
    console.log(`${problems.length ? 'FAIL' : 'ok  '} ${name} https://${host}/  csp-violations=${state.csp.length} console-errors=${errors.length} failed=${failed.length} foreign=${foreign.length} woff2=${fonts.length} families=${state.loadedFamilies.join('/')} canvases=${state.canvases} html.class="${state.htmlClass}"`);
    for (const p of problems) console.log('     ' + p);
    report.runs.push(run);
    await ctx.close();
  }
  await browser.close();
  if (out) fs.writeFileSync(out, JSON.stringify(report, null, 1));
  process.exit(bad ? 1 : 0);
})().catch(e => { console.error('ERR', e.message); process.exit(2); });
