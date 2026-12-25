'use strict';
/*
 * An addendum to a signed document in a browser, from the document's page to both documents' links and the coded
 * document's page in CPT Studio (tests/test_dictation_addendum_browser.py starts the server and reads what is printed).
 * The way in, its input and what it prints are dictation_walk_browser.cjs's.
 */
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const { base, INPUT, DESK, PHONE, step, ask, browse, textsOf, tooWide, hold, posted,
  written } = require('./dictation_walk_browser.cjs');

browse(async tab => {
  const wide = {};
  const both = async name => {
    for (const size of [DESK, PHONE]) {
      await tab.setViewportSize(size);
      await tab.waitForTimeout(100);
      const picture = path.join(INPUT.shots, `addendum_${name}_${size.width}.png`);
      if (INPUT.shots) await tab.screenshot({ path: picture, fullPage: true });
    }
    wide[name] = await tooWide(tab);
    await tab.setViewportSize(DESK);
  };
  const sign = async () => {
    await tab.click('#signButton');
    await tab.waitForSelector('#signDialog[open]');
    const says = await tab.innerText('#signText');
    await posted(tab, '/sign', () => tab.click('[data-action="sign-go"]'));
    await tab.waitForSelector('#signedTitle');
    return says;
  };
  const taken = async press => {
    const [download] = await Promise.all([tab.waitForEvent('download'), press()]);
    const bytes = fs.readFileSync(await download.path());
    return [download.suggestedFilename(), crypto.createHash('sha256').update(bytes).digest('hex')];
  };
  const aboutAddenda = async () => (await textsOf(tab, '.signed > p')).filter(words => /addendum/i.test(words));
  const LEAD = '.signed [data-action="open"]';

  // the first document is signed, and its page begins an addendum
  await tab.goto(`${base}/dictation/#d/${INPUT.id}`);
  await tab.waitForSelector('#noteTitle');
  await sign();
  const coded = await tab.getAttribute('.signed a.link', 'href');
  await both('first');
  await tab.click('[data-action="add"]');
  await tab.waitForSelector('#dictateTitle');
  step('form', { title: await tab.innerText('#dictateTitle'), about: await tab.innerText('.dictate > p'),
    lines: await textsOf(tab, '.dictate-line'), header: await textsOf(tab, '.note-fields dd'),
    asks: await tab.$$eval('#main input, #main select, #main textarea', all => all.map(each => each.id)) });
  await both('form');

  // dictated, its words confirmed, written and checked while the steps are on the screen
  await tab.check('#attest');
  await tab.waitForSelector('#talk:not([disabled])');
  await tab.waitForTimeout(1000);
  const start = tab.waitForResponse(response => response.request().method() === 'POST'
    && new URL(response.url()).pathname === '/api/dictations');
  await hold(tab, 3000);
  const { id } = await (await start).json();
  await posted(tab, '/finish', () => tab.click('#finishButton'));
  await tab.waitForSelector('#listTitle');
  await ask({ ask: 'transcribe', id });
  await tab.waitForFunction(() => /Words ready to check/.test(document.querySelector('.rows')?.innerText || ''));
  step('list', await textsOf(tab, '.rows .link'));
  await both('list');
  await tab.click(`.row[data-action="open"][data-id="${id}"]`);
  await tab.waitForSelector('#wordsTitle');
  await posted(tab, '/transcript', () => tab.click('[data-action="confirm-words"]'));
  await tab.waitForSelector('#statusWords');
  const steps = await written(tab);
  step('review', { steps, kind: await tab.innerText('#noteTitle'), title: await tab.innerText('#docTitle'),
    lines: await textsOf(tab, '.paper .line'), last: (await textsOf(tab, '.note-fields > div')).at(-1),
    kinds: (await tab.$$('.kind, #newType')).length,
    header: (await tab.$$('.note-fields [data-action="edit"]')).length });
  await both('review');

  // signed, both files taken, and each document leads to the other
  step('box', await sign());
  step('signed', { title: await tab.innerText('#signedTitle'), about: await aboutAddenda(),
    coded: (await tab.$$('.signed a[href*="#doc/"]')).length });
  await both('signed');
  step('files', Object.fromEntries([await taken(() => tab.click('.downloads a:has-text("Download PDF")')),
    await taken(() => tab.click('.downloads a:has-text("Download Word")'))]));
  await tab.click(LEAD);
  await tab.waitForSelector(`${LEAD}[data-id="${id}"]`);
  step('first', { at: new URL(tab.url()).hash, title: await tab.innerText('#signedTitle'),
    about: await aboutAddenda() });
  await both('first_added');
  await tab.click(LEAD);
  await tab.waitForSelector(`${LEAD}[data-id="${INPUT.id}"]`);

  // the practice's signed documents, and the coded document's own page, for every member
  await tab.goto(`${base}/signed/`);
  step('practice', await tab.$$eval('.signed-row span a:not(.button)',
    all => all.map(link => [link.innerText, link.getAttribute('href')])));
  await both('practice');
  await tab.click('.signed-row a:has-text("Adds to")');
  await tab.waitForSelector('#addendaNotice');
  step('coded', { at: new URL(tab.url()).hash, coded, says: (await tab.innerText('#addendaNotice')).trim(),
    leads: await tab.$$eval('#addendaNotice a', all => all.map(link => link.getAttribute('href'))) });
  await both('coded');
  step('opened', await taken(() => tab.click('#addendaNotice a')));
  step('wide', wide);
});
