'use strict';
/*
 * A doctor sets up a passkey and signs with it, in Chromium with a virtual device of its own (tests/
 * test_dictation_passkeys_browser.py starts the server and reads what is printed). The way in, its input and what it prints
 * are dictation_walk_browser.cjs's.
 */
const path = require('node:path');
const { base, INPUT, DESK, PHONE, step, browse, textsOf, saidIn, tooWide } = require('./dictation_walk_browser.cjs');

// A device of the doctor's that holds passkeys and answers at once; `recognizes`, whether it knows them (a fingerprint).
async function device(tab) {
  const browser = await tab.context().newCDPSession(tab);
  await browser.send('WebAuthn.enable');
  const { authenticatorId } = await browser.send('WebAuthn.addVirtualAuthenticator', { options: { protocol: 'ctap2', transport: 'internal',
    hasResidentKey: true, hasUserVerification: true, isUserVerified: true, automaticPresenceSimulation: true } });
  return { recognizes: isUserVerified => browser.send('WebAuthn.setUserVerified', { authenticatorId, isUserVerified }) };
}

browse(async tab => {
  const wide = {};
  const both = async name => {
    for (const size of [DESK, PHONE]) {
      await tab.setViewportSize(size);
      await tab.waitForTimeout(100);
      if (INPUT.shots) await tab.screenshot({ path: path.join(INPUT.shots, `passkeys_${name}_${size.width}.png`), fullPage: true });
    }
    wide[name] = await tooWide(tab);
    await tab.setViewportSize(DESK);
  };
  const said = async () => {
    await tab.waitForSelector('#main .form-error:not([hidden])');
    return saidIn(tab);
  };
  const laptop = await device(tab);

  await tab.goto(`${base}/dictation/#d/${INPUT.id}`);
  await tab.waitForSelector('#noteTitle');
  step('waits', { open: await textsOf(tab, '#stillOpen li'), can_sign: await tab.isEnabled('#signButton') });
  await both('waits');
  await tab.click('#stillOpen [data-action="passkeys"]');
  await tab.waitForSelector('#passkeysTitle');
  await both('first');
  await tab.fill('#passkeyPassword', 'not the password');
  await tab.fill('#passkeyName', 'Office computer');
  await tab.click('[data-action="add-passkey"]');
  step('refused', await said());
  await tab.fill('#passkeyPassword', process.env.DICTATION_WALK_PASSWORD || '');
  await tab.press('#passkeyPassword', 'Enter');
  await tab.waitForSelector('.rows li');
  step('made', { said: await textsOf(tab, '.notice'), rows: (await tab.$$('.rows li')).length, asks_password: Boolean(await tab.$('#passkeyPassword')) });
  await both('made');
  await tab.click('[data-action="add-passkey"]');  // the passkey it has is used first; the device then makes no second one
  step('again', await said());

  await tab.click('[data-action="open"]');
  await tab.waitForSelector('#signButton:not([disabled])');
  await tab.click('#signButton');
  await tab.waitForSelector('#signDialog[open]');
  step('box', await tab.innerText('#signText'));
  await both('box');
  await laptop.recognizes(false);
  await tab.click('[data-action="sign-go"]');
  const unused = await said();
  step('unchecked', { said: unused, can_sign: await tab.isEnabled('#signButton') });
  await both('unchecked');
  await laptop.recognizes(true);
  await tab.click('#signButton');
  await tab.click('[data-action="sign-go"]');
  await tab.waitForSelector('#signedTitle');
  step('signed', await tab.innerText('#signedTitle'));
  step('wide', wide);
});
