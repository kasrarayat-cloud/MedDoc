'use strict';
// CPT Studio release 4: the customer page's billing - lane CB's file (the lead's R4-2 to R4-6; CONTRACT sections D and
// J; PLAN section 3.2). It fills the places the page draws for it - the sidebar's line #billingLine, the Overview's
// notice #overviewBilling, the upload dialog's price line #uploadPrice and the Billing view - through the page's
// registry, window.CPTStudio, and asks the server only through the registry's api, which names the page's build and
// the CSRF header and stays on this origin. Money is the server's: every figure and state comes from a billing block
// (the session's, or GET /api/billing's) and is formatted here, never computed - no balance, hold, available amount,
// documents-left figure or state is derived on the page, and a figure that is not a whole number of cents is not shown.
// A refused act shows the server's own sentence. Only an owner acts (the block's can_act); everyone else reads. While
// billing is off (the session's billing is null) nothing here draws, asks, registers or watches. No payment is taken on
// this site (R4-5): an owner asks CPT Studio to add funds, and CPT Studio records the payment it receives. Everything
// above "browser wiring" is pure and tested under node (tests/frontend/billing.test.cjs).

// Every name below stays in this block (strict, so its functions too): app.js and this file share the page's one
// global scope, where a name both declare would stop this script before it runs
{
  const BILLING_URL = '/api/billing';
  const CSV_URL = '/api/billing/activity.csv';
  const FUNDS_URL = '/api/billing/funds-request';
  const METHOD_URL = '/api/billing/method';
  const VIEW = 'billing';
  const VIEW_HASH = '#billing';
  const VIEW_TITLE = 'Billing';
  const DIALOG_ID = 'billingFundsDialog';
  // The places the page draws empty for this script (CONTRACT D), by the name the registry's slot() takes
  const SLOTS = ['billingLine', 'overviewBilling', 'uploadPrice'];
  // The four amounts an owner may choose, in documents: the design's $40, $80, $200 and $400 at $8.00 a document, so
  // each is a whole number of documents at whatever price the server serves; ten is chosen first
  const FUNDS_DOCUMENTS = [5, 10, 25, 50];
  const FUNDS_CHOSEN = 10;
  const METHODS = ['prepaid', 'monthly'];
  const METHOD_NAMES = { prepaid: 'Prepaid balance', monthly: 'Pay as you go' };
  const STATES = ['ok', 'low', 'paused'];
  const PAUSES = ['funds', 'bill_overdue'];
  const BILL_STATES = ['open', 'due', 'overdue', 'paid'];
  const CENTS_KEYS = ['price_cents', 'balance_cents', 'held_cents', 'credit_limit_cents', 'credit_used_cents'];
  const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
  const ISO_DAY = /^(\d{4})-(\d{2})-(\d{2})$/;
  const DOLLARS = /^(\d{1,7})(?:\.(\d{1,2}))?$/;
  // a code the server answers for the page to act on (client_outdated, signed_out), never a sentence to show
  const MACHINE_WORD = /^[a-z][a-z0-9_]*$/;
  const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October',
    'November', 'December'];
  const MINUS = '−';
  const HTML_ESCAPES = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#x27;', '`': '&#x60;' };
  // A block that is there but cannot be read: nothing of it is drawn as a figure
  const UNREADABLE = Object.freeze({ unreadable: true });

  const OFFLINE_TEXT = 'The server could not be reached. Check the connection and try again.';
  const OUTDATED_TEXT = 'CPT Studio was updated — reload the page to continue.';
  const LOADING_TEXT = 'Loading billing…';
  const OFF_TEXT = 'Billing is not on for this practice.';
  const UNREADABLE_TEXT = 'The billing figures could not be read. Reload the page and try again.';
  const OTHER_PRACTICE_TEXT = 'This page shows another practice than the one you are signed in to. Reload the page to see its billing.';
  const UNCONFIRMED_TEXT = 'The server did not confirm the request. Send it again now: it reaches the same request.';
  const UNCONFIRMED_CHANGE_TEXT = 'The server did not confirm the change. The Billing view shows what it says now.';
  const SWITCH_STALE_TEXT = 'Nothing was changed: the Billing view changed while you were asked. Read what it shows now, then choose again.';
  const ANSWERED_TEXT = 'Your earlier request for this amount is already answered: CPT Studio recorded its payment. Send the request '
    + 'again to ask for more.';
  const NEW_REQUEST_TEXT = 'A request you send now is a new one.';
  const AMOUNT_HELP = 'Type the amount in dollars, for example 80, or choose one of the amounts above.';
  const SENDING_TEXT = 'Sending your request…';
  // a refusal that may answer figures the page holds from before (another role, billing turned off, another method)
  const REREAD = [403, 404, 409];
  // The words for a member the server's can_act does not let act: true whether the role or a closed practice is why
  // (the server answers every act of a closed practice's members, its owners too, with can_act false)
  const READ_ONLY = "Only your practice's owners can add funds or change the method, and not while the practice is closed. "
    + 'You can read everything here.';
  const READ_ONLY_MONTHLY = "Only your practice's owners can change how it pays, and not while the practice is closed. You can read everything here.";
  const PAUSED_HEAD = 'Uploads, and retries of documents not yet charged, are paused.';  // the plan's R4-14 notice
  const PAUSED_HEAD_FUNDS = 'Uploads are paused, and so are retries of documents uploaded on your prepaid balance and not yet charged.';
  const PAUSED_FUNDS = 'What is available is below the price of one document. Documents already charged go on as before.';
  // lane BS holds an owner's switch to pay as you go while uploads are paused (409 METHOD_HELD): CB-r4-1-2
  const METHOD_HELD_TEXT = 'Your practice cannot switch to pay as you go while its uploads are paused. Ask CPT Studio to change how it pays.';
  // a rule, never a promise: paying the bill named need not end the pause
  const PAUSED_BILL = 'A monthly bill is unpaid past its due date. Uploads stay paused while any bill past its pause date is not paid in full.';
  const ASK_FUNDS = "Only your practice's owners can add funds, and not while the practice is closed.";
  const ASK_BILL = "Ask one of your practice's owners about the bill, unless the practice is closed.";
  // a switch to prepaid while a bill pauses uploads: BC keeps that pause, BS holds the switch back (CB-r4-0-3)
  const SWITCH_KEEPS_PAUSE = 'Uploads stay paused while any bill past its pause date is not paid in full: switching does not change that, and you cannot switch back to pay as you go while uploads are paused.';
  // A payment CPT Studio records repays a balance below zero first (R4-3), then the bills still owed in the order they
  // pause uploads (the oldest first unless a reversal moved a pause day), and
  // the rest goes into the balance (lane BC's record_payment)
  const NOTHING_PAID = 'Nothing is paid on this site. CPT Studio receives your request and sends your practice the payment '
    + 'details. Each payment it records first repays what your balance is below zero, then any monthly bill still owed, '
    + 'and the rest goes to your balance.';
  // The charge (the lead's R4-2 as CONTRACT P2 gives it): the first of a document's coding reviews to finish is charged,
  // whatever its number - a retry after a review that could not finish included - and only the reviews after it are free
  const KNOW = [
    'You are charged once per document, the first time one of its coding reviews finishes, whatever it found.',
    'Once a document is charged, its later coding reviews are free: after your answers, a retry, a date correction or an addendum.',
    'You are not charged when a coding review cannot finish, or when it is stopped before it finishes.',
    'A document reviewed before billing started is never charged.',
    'A bonus or a refund from CPT Studio shows in the list above, with its reason.',
    'There is no sales tax: the price is the whole price.',
    'Nothing is paid on this site: CPT Studio records each payment it receives, by bank transfer or check.',
  ];

  // --- pure helpers ------------------------------------------------------------------------------------------------------

  function escapeHtml(value) {
    return String(value ?? '').replace(/[&<>"'`]/g, ch => HTML_ESCAPES[ch]);
  }

  function isObject(value) {
    return Boolean(value) && typeof value === 'object' && !Array.isArray(value);
  }

  function isCents(value) {
    return Number.isSafeInteger(value);
  }

  function isCount(value) {
    return Number.isSafeInteger(value) && value >= 0;
  }

  // A whole number of cents as the page shows it: '$8.00', '−$8.00', '$0.00', '$2,000.00', '$0.01'. Anything that is not
  // a whole number of cents - a string, a fraction, a number too large to be exact - is not a figure: ''.
  function money(cents) {
    if (!isCents(cents)) return '';
    const whole = Math.abs(cents);
    const rest = whole % 100;
    const dollars = String((whole - rest) / 100).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
    return `${cents < 0 ? MINUS : ''}$${dollars}.${String(rest).padStart(2, '0')}`;
  }

  // A ledger amount: '+$80.00' or '−$8.00'; '' for nothing (the row reads "none") or for an amount that is not a figure
  function signedMoney(cents) {
    if (!isCents(cents) || cents === 0) return '';
    return cents > 0 ? `+${money(cents)}` : money(cents);
  }

  function documentsText(count) {
    if (!isCount(count)) return '';
    return `${count} ${count === 1 ? 'document' : 'documents'}`;
  }

  function parseDay(value) {
    const match = ISO_DAY.exec(String(value ?? ''));
    if (!match) return null;
    const [year, month, day] = match.slice(1).map(Number);
    const check = new Date(Date.UTC(year, month - 1, day));
    if (check.getUTCFullYear() !== year || check.getUTCMonth() !== month - 1 || check.getUTCDate() !== day) return null;
    return { year, month, day };
  }

  function dayText(value) {
    const day = parseDay(value);
    return day ? `${day.day} ${MONTHS[day.month - 1]} ${day.year}` : '';
  }

  // a day uploads pause from, with its zone: BC pauses from its first moment, 00:00 UTC - in the US the evening before
  function pauseDayText(value) {
    const day = dayText(value);
    return day ? `${day} (UTC)` : '';
  }

  function monthText(value) {
    const day = parseDay(value);
    return day ? `${MONTHS[day.month - 1]} ${day.year}` : '';
  }

  function whenText(value) {
    const time = typeof value === 'string' ? Date.parse(value) : NaN;
    if (Number.isNaN(time)) return '';
    const date = new Date(time);
    const clock = `${String(date.getUTCHours()).padStart(2, '0')}:${String(date.getUTCMinutes()).padStart(2, '0')}`;
    return `${date.getUTCDate()} ${MONTHS[date.getUTCMonth()].slice(0, 3)} ${date.getUTCFullYear()}, ${clock} UTC`;
  }

  // A bill of the block or of GET /api/billing (CONTRACT J1's `bill`), or null when it is not one
  function readBill(value) {
    if (!isObject(value)) return null;
    const ok = parseDay(value.period) && isCount(value.documents) && isCents(value.amount_cents) && isCents(value.paid_cents)
      && BILL_STATES.includes(value.state) && parseDay(value.due_on) && parseDay(value.pauses_on);
    return ok ? value : null;
  }

  function readRequest(value) {
    if (!isObject(value)) return null;
    const ok = typeof value.id === 'string' && isCents(value.amount_cents) && typeof value.at === 'string'
      && typeof value.by === 'string' && typeof value.answered === 'boolean';
    return ok ? value : null;
  }

  // The session's billing (CONTRACT J1): null while billing is off (or absent), UNREADABLE when it is there and any of
  // its figures, states or parts is not what the contract gives - a prepaid block's available amount and documents left
  // among them, which a prepaid practice is always shown - else the block as served
  function readBlock(value) {
    if (value === null || value === undefined) return null;
    if (!isObject(value)) return UNREADABLE;
    const optional = (part, reader) => part === null || reader(part) !== null;
    const prepaid = value.method === 'prepaid';
    const ok = METHODS.includes(value.method) && STATES.includes(value.state)
      && (value.paused === null || PAUSES.includes(value.paused))
      && CENTS_KEYS.every(key => isCents(value[key])) && value.price_cents > 0
      && (prepaid ? isCents(value.available_cents) : value.available_cents === null || isCents(value.available_cents))
      && (prepaid ? isCount(value.documents_left) : value.documents_left === null || isCount(value.documents_left))
      && typeof value.can_upload === 'boolean' && typeof value.can_act === 'boolean'
      && optional(value.bill, readBill) && optional(value.unpaid_bill, readBill) && optional(value.funds_request, readRequest);
    return ok ? value : UNREADABLE;
  }

  function isBlock(block) {
    return isObject(block) && block !== UNREADABLE;
  }

  // GET /api/billing's answer (CONTRACT J2), or null when it cannot be read
  function readPage(body) {
    if (!isObject(body)) return null;
    const block = readBlock(body.billing);
    if (!isBlock(block) || !Array.isArray(body.ledger) || !(body.next === null || typeof body.next === 'string')
      || !Array.isArray(body.bills) || !Array.isArray(body.funds_requests) || typeof body.workspace !== 'string') return null;
    return { billing: block, ledger: body.ledger.filter(isObject), next: body.next || null,
      bills: body.bills.map(readBill).filter(Boolean), requests: body.funds_requests.map(readRequest).filter(Boolean),
      workspace: body.workspace };
  }

  // The sentence a refused or failed call shows: the server's own customer sentence when it sends one, else a plain one
  // for the status - never the status code or a payload
  function answerText(status, body) {
    const served = typeof body?.error === 'string' ? body.error.trim() : '';
    if (status === 409 && body?.error_code === 'client_outdated') return OUTDATED_TEXT;
    if (served && !MACHINE_WORD.test(served)) return served;
    if (!status) return OFFLINE_TEXT;
    if (status === 400) return 'This could not be sent. Check the form and try again.';
    if (status === 401) return 'Your session has ended. Sign in again.';
    if (status === 403) return 'This action is not allowed for your account. Reload the page and try again.';
    if (status === 404) return 'Not found, or not in your practice.';
    if (status === 409) return 'This is not available right now. Reload the page to see the latest.';
    if (status === 429) return 'Too many requests in a short time. Wait a moment and try again.';
    return 'Something went wrong on our side. Try again in a moment.';
  }

  // Whether the same request sent again can be answered otherwise: after no answer, a limit, or the server's own failure.
  // Another page build (409), an ended session (401), a refusal or billing off answer the same again
  function retryable(status) {
    return status === 0 || status === 429 || status >= 500;
  }

  // An amount typed in dollars ('80', '$80', '1,000', '80.50') as cents, or null when it is not one. A comma counts only
  // after a digit (',800' is none: CB-r5-1-2), put back by a capture group: Safari before 16.4 cannot parse a look-behind
  function parseDollars(text) {
    const plain = String(text ?? '').trim().replace(/^\$/, '').replace(/(\d),(?=\d{3}(?:\D|$))/g, '$1');
    const match = DOLLARS.exec(plain);
    if (!match) return null;
    return Number(match[1]) * 100 + Number((match[2] || '0').padEnd(2, '0'));
  }

  // The four amounts an owner may choose, each a whole number of documents at the price the server serves
  function fundsChoices(priceCents) {
    if (!isCents(priceCents) || priceCents <= 0) return [];
    return FUNDS_DOCUMENTS.map(documents => ({ documents, cents: documents * priceCents }));
  }

  // A version-4 UUID from 16 random bytes: the key one request to add funds carries, so a request sent again after its
  // answer was lost reaches the same request instead of making a second one
  function newClientKey(randomBytes) {
    const bytes = randomBytes(16);
    bytes[6] = (bytes[6] & 0x0f) | 0x40;
    bytes[8] = (bytes[8] & 0x3f) | 0x80;
    const hex = [...bytes].map(byte => byte.toString(16).padStart(2, '0')).join('');
    return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
  }

  // --- markup: every value from the server passes through escapeHtml --------------------------------------------------

  function figure(name, cents) {
    return `<b class="billing-figure" data-billing-figure="${name}">${escapeHtml(money(cents))}</b>`;
  }

  // Uploads are paused only while the server's figures say so and it would refuse one: under the installer's "record"
  // billing the figures read paused while nothing is refused (can_upload true), and no place then says paused
  function pausedNow(block) {
    return block.state === 'paused' && block.can_upload !== true;
  }

  function toneOf(block) {
    return pausedNow(block) ? ' billing-bad' : block.state === 'low' || block.state === 'paused' ? ' billing-warn' : '';
  }

  function prepaidOwner(block) {
    return block.can_act === true && block.method === 'prepaid';
  }

  // "Using credit: $X of $Y" while the server's figure of it is above zero (never capped: it may pass the limit, R4-3)
  function inUseText(block) {
    if (!(block.credit_used_cents > 0)) return '';
    return `Using credit: ${money(block.credit_used_cents)} of ${money(block.credit_limit_cents)}.`;
  }

  function inUseSpan(block) {
    const inUse = inUseText(block);
    return inUse ? ` <span data-billing-figure="in-use">${escapeHtml(inUse)}</span>` : '';
  }

  // Whether the server's bill still has something owed on it: not paid, and what is paid on it below its amount (the
  // server keeps this month's bill open while its month runs, however much of it is paid) - two served figures compared
  function owed(bill) {
    return bill.state !== 'paid' && bill.paid_cents < bill.amount_cents;
  }

  function paidText(bill) {
    return bill.paid_cents > 0 ? ` ${money(bill.paid_cents)} of it is paid.` : '';
  }

  // An unpaid bill in words that hold before its due day and after it (the page compares no days): its amount, its due
  // day, what is paid, and - unless uploads are already paused - the day uploads pause while it is not paid in full
  function unpaidText(bill, paused = false) {
    if (!bill || bill.state === 'paid') return '';
    const head = bill.state === 'overdue'
      ? `The bill for ${monthText(bill.period)}, ${money(bill.amount_cents)}, was due on ${dayText(bill.due_on)}.`
      : `The bill for ${monthText(bill.period)} is ${money(bill.amount_cents)}, due on ${dayText(bill.due_on)}.`;
    return head + paidText(bill)
      + (paused ? '' : ` If it is still not paid in full on ${pauseDayText(bill.pauses_on)}, uploads pause from that day while it is not.`);
  }

  function notice(tone, inner, extra = '') {
    return `<div class="billing-notice billing-${tone}"${extra}><p>${inner}</p></div>`;
  }

  // The state's notices - paused, low, "Using credit:", an unpaid bill - from the server's state and figures alone (the
  // Overview's, and the Billing view's head)
  function noticesMarkup(block) {
    const parts = [];
    const unpaid = readBill(block.unpaid_bill);
    const paused = pausedNow(block);
    if (paused) {
      let inner = `<b>${escapeHtml(block.paused === 'funds' ? PAUSED_HEAD_FUNDS : PAUSED_HEAD)}</b>`;
      if (block.paused === 'funds') {
        inner += ` ${escapeHtml(PAUSED_FUNDS)} ${prepaidOwner(block)
          ? '<a href="#billing" data-billing-act="add-funds">Add funds</a>' : escapeHtml(ASK_FUNDS)}`;
      } else if (block.paused === 'bill_overdue') {
        inner += ` ${escapeHtml(PAUSED_BILL)}${unpaid ? ` ${escapeHtml(unpaidText(unpaid, true))}` : ''} ${block.can_act === true
          ? '<a href="#billing" data-billing-act="bills">See the bill</a>' : escapeHtml(ASK_BILL)}`;
      }
      parts.push(notice('bad', inner, ' data-billing-notice="paused"'));
    } else if (block.state === 'low' || (block.state === 'paused' && block.paused === 'funds')) {
      // under "record" a block paused for funds still admits uploads: warned of, never called paused
      const left = block.can_upload === true ? documentsText(block.documents_left) : '';
      const inner = `<b>${escapeHtml(block.state === 'paused' ? 'What is available is below the price of one document.'
        : left ? `What is available is low: ${left} left.` : 'What is available is low.')}</b> ${
        prepaidOwner(block) ? '<a href="#billing" data-billing-act="add-funds">Add funds</a>' : escapeHtml(ASK_FUNDS)}`;
      parts.push(notice('warn', inner, ' data-billing-notice="low"'));
    }
    // an unpaid bill the paused notice does not name (uploads open, or paused for another reason) has its own notice
    if (unpaid && unpaid.state !== 'paid' && !(paused && block.paused === 'bill_overdue')) {
      parts.push(notice('warn', escapeHtml(unpaidText(unpaid, block.state === 'paused')), ' data-billing-notice="bill"'));
    }
    // a monthly practice has no credit limit (CONTRACT P2): its balance below zero is named without one
    const inUse = block.method === 'prepaid' ? inUseText(block) : '';
    const owing = inUse ? `<span data-billing-figure="in-use">${escapeHtml(inUse)}</span>`
      : block.method === 'monthly' && block.balance_cents < 0 ? `Your balance is ${figure('balance', block.balance_cents)}.` : '';
    if (owing) parts.push(notice('info', `${owing} Your next payment first repays what your balance is below zero, then any monthly bill still owed, and the rest goes to your balance.`, ' data-billing-notice="in-use"'));
    return parts.join('');
  }

  // The sidebar's line, linking to the Billing view
  function lineMarkup(block) {
    const paused = pausedNow(block);
    let words;
    if (paused && block.paused === 'bill_overdue') words = '<b>Uploads paused</b>: a monthly bill is unpaid';
    else if (block.method === 'monthly') words = paused ? '<b>Uploads paused</b>' : `Pay as you go, ${figure('price', block.price_cents)} a document`;
    else {
      // no count of documents while the server would admit no upload (paused, or a closed practice)
      const left = block.can_upload !== true ? 'no upload possible' : documentsText(block.documents_left);
      words = `${figure('available', block.available_cents)} available${left ? `, ${escapeHtml(left)}` : ''}`;
    }
    return `<a class="billing-line${toneOf(block)}" href="#billing" data-billing-state="${escapeHtml(block.state)}">${words}</a>`;
  }

  // the balance is used first beyond a prepaid document's hold, kept by a switch (BC's settle; CB-r3-0-1)
  function usedFirst(block, show) {
    return `Your balance of ${show('balance', block.balance_cents)}${block.held_cents > 0 ? `, less the ${show('held', block.held_cents)}`
      + ' held for running reviews, is used first when that covers' : ' is used first when it covers'} the price`;
  }

  // The upload dialog's price line, or - while the server says uploads are paused - why, with its figures
  function priceMarkup(block) {
    const price = money(block.price_cents);
    if (pausedNow(block)) {
      let inner = '<b>Uploads are paused.</b>';
      if (block.paused === 'funds') {
        inner += ` What is available is ${figure('available', block.available_cents)}, and the price of one document is `
          + `${figure('price', block.price_cents)}.${inUseSpan(block)} ${escapeHtml(prepaidOwner(block) ? 'Add funds in Billing first.' : ASK_FUNDS)}`;
      } else if (block.paused === 'bill_overdue') {
        inner += ` ${escapeHtml(PAUSED_BILL)}${block.can_act === true ? '' : ` ${escapeHtml(ASK_BILL)}`}`;
      }
      return notice('bad', inner, ' data-billing-notice="paused"');
    }
    let inner = `<b>The price of this document is ${escapeHtml(price)}.</b>`;
    if (block.can_upload !== true) return `<p class="billing-price">${inner}</p>`;
    if (block.method === 'monthly') {
      // one rule, as BC's settle applies it: the balance beyond the holds when that covers the price, else the bill
      inner += block.balance_cents > 0
        ? ` The first time one of its coding reviews finishes, it is taken from your balance of ${figure('balance', block.balance_cents)}`
          + (block.held_cents > 0 ? `, less the ${figure('held', block.held_cents)} held for running reviews,` : '')
          + ' when that covers the price, and otherwise added to your monthly bill.'
        : ' It is added to your monthly bill the first time one of its coding reviews finishes.';
    } else {
      inner += ' It is held when you upload, taken the first time one of its coding reviews finishes, and released if a review cannot finish.';
      const left = block.documents_left === 0 ? 'not enough for one document' : documentsText(block.documents_left);
      inner += ` Available: ${figure('available', block.available_cents)}${left ? `, ${left === 'not enough for one document' ? left : `enough for ${left}`}` : ''}.`
        + inUseSpan(block);
    }
    return `<p class="billing-price">${inner}</p>`;
  }

  // What a slot holds for a block: its own root, which marks the slot as drawn for this block
  function slotMarkup(name, block) {
    const tag = name === 'billingLine' ? 'span' : 'div';
    let inner = '';
    if (isBlock(block)) {
      if (name === 'billingLine') inner = lineMarkup(block);
      else if (name === 'overviewBilling') inner = noticesMarkup(block);
      else if (name === 'uploadPrice') inner = priceMarkup(block);
    }
    return `<${tag} class="billing-slot" data-billing-slot="${name}"${inner ? '' : ' hidden'}>${inner}</${tag}>`;
  }

  function prepaidSummary(block) {
    // no count of documents while the server would admit no upload (the sidebar's rule)
    const left = block.documents_left === 0 ? 'not enough for one document'
      : block.can_upload !== true ? 'no upload possible'
      : documentsText(block.documents_left) ? `enough for ${documentsText(block.documents_left)}` : '';
    const inUse = inUseText(block);
    const bill = readBill(block.bill);
    return '<section class="billing-card billing-summary" aria-labelledby="billingSummaryTitle">'
      + `<h2 id="billingSummaryTitle">${METHOD_NAMES.prepaid}</h2>`
      + `<p class="billing-big"><span class="billing-label">Available</span> ${figure('available', block.available_cents)}`
      + `${left ? ` <span class="billing-muted">${escapeHtml(left)}</span>` : ''}</p>`
      + '<dl class="billing-figures">'
      + `<dt>Balance</dt><dd>${figure('balance', block.balance_cents)}</dd>`
      + `<dt>Held for running reviews</dt><dd>${figure('held', block.held_cents)}</dd>`
      + `<dt>Your credit limit</dt><dd>${figure('limit', block.credit_limit_cents)}</dd></dl>`
      + (inUse ? `<p class="billing-using" data-billing-figure="in-use">${escapeHtml(inUse)}</p>` : '')
      + '<p class="billing-small">Available is your balance, less what is held for running reviews, with your credit limit '
      + 'added. The price of a document is held when you upload it. It is taken the first time one of its coding reviews '
      + 'finishes, and released if a review cannot finish.</p>'
      // below zero needs a limit above $0 (available = balance - held + limit)
      + '<p class="billing-small">' + (block.credit_limit_cents > 0
        ? 'Your balance may go below zero, down to your credit limit, so your work is not stopped mid-way. ' : '')
      + 'Your next payment first repays what your balance is below zero, then any monthly bill still owed. Your '
      + 'credit limit grows with what your practice has paid in total, unless CPT Studio sets a limit of its own for your '
      + 'practice.</p>'
      + (bill && owed(bill)
        ? `<p class="billing-small">On your monthly bill: ${escapeHtml(money(bill.amount_cents))}, `
          + `${escapeHtml(documentsText(bill.documents))}, due on ${escapeHtml(dayText(bill.due_on))}.${escapeHtml(paidText(bill))}`
          + ` If it is still not paid in full on ${escapeHtml(pauseDayText(bill.pauses_on))}, uploads pause from that day while it is not.</p>` : '')
      + '</section>';
  }

  function monthlySummary(block) {
    const bill = readBill(block.bill);
    return '<section class="billing-card billing-summary" aria-labelledby="billingSummaryTitle">'
      + `<h2 id="billingSummaryTitle">${METHOD_NAMES.monthly}</h2>`
      + `<p class="billing-big"><span class="billing-label">On this month's bill</span> ${figure('bill', bill ? bill.amount_cents : 0)}`
      // the bill's own count of documents, never beside today's price: they need not have been charged at it
      + (bill ? ` <span class="billing-muted">${escapeHtml(documentsText(bill.documents))}</span>` : '') + '</p>'
      + (bill && (bill.documents > 0 || bill.amount_cents !== 0)
        ? `<p class="billing-small">This month's bill closes at the end of the month (UTC) and is due on ${escapeHtml(dayText(bill.due_on))}.`
          + escapeHtml(paidText(bill)) + (owed(bill) ? ` If it is still not paid in full on ${escapeHtml(pauseDayText(bill.pauses_on))}, uploads `
          + 'pause from that day while it is not.' : '') + '</p>'
        : "<p class=\"billing-small\">No document is on this month's bill yet. A bill closes at the end of its month (UTC).</p>")
      + (block.balance_cents !== 0 || block.held_cents > 0 ? '<dl class="billing-figures">'
        + (block.balance_cents !== 0 ? `<dt>Balance</dt><dd>${figure('balance', block.balance_cents)}</dd>` : '')
        + (block.held_cents > 0 ? `<dt>Held for running reviews</dt><dd>${figure('held', block.held_cents)}</dd>` : '') + '</dl>' : '')
      + (block.balance_cents > 0
        ? `<p class="billing-small">${usedFirst(block, (name, cents) => escapeHtml(money(cents)))}, before anything is added to the bill.</p>` : '')
      + '</section>';
  }

  // the server's own pause (its state and can_upload) holds a switch to pay as you go; never a rule of the page's
  const switchHeld = (block, method) => method === 'monthly' && pausedNow(block);

  function methodsMarkup(block) {
    const card = (method, words) => {
      const on = block.method === method;
      const held = !on && block.can_act === true && switchHeld(block, method);
      const act = on ? '<span class="billing-chip">Your method</span>'
        : block.can_act === true && !held ? `<button type="button" class="billing-button billing-quiet" data-billing-act="method" data-method="${method}">Switch to this</button>` : '';
      return `<div class="billing-method${on ? ' billing-on' : ''}" data-billing-method="${method}"><div class="billing-method-head">`
        + `<h3>${METHOD_NAMES[method]}</h3>${act}</div><p class="billing-price-tag">${figure('price', block.price_cents)} per document</p>`
        + `<p class="billing-small">${words}</p>${held ? `<p class="billing-small">${escapeHtml(METHOD_HELD_TEXT)}</p>` : ''}</div>`;
    };
    return '<section class="billing-methods" aria-labelledby="billingMethodsTitle"><h2 id="billingMethodsTitle">How you pay</h2>'
      + '<p class="billing-small">The price is the same with both. You choose when you pay.</p>'
      // the prepaid summary's rule: below zero only while prepaid with a limit above $0 (no limit is shown a monthly one)
      + card('prepaid', 'You pay before' + (block.method === 'prepaid' && block.credit_limit_cents > 0
        ? ', though your balance may go below zero, down to your credit limit' : '') + '. Each payment CPT Studio records first repays what your balance is below zero, then any '
        + 'monthly bill still owed, and the rest goes to your balance. Each document takes its price from the balance. Uploads '
        + 'pause when what is available is below the price of one document.')
      + card('monthly', 'You pay after. Each document is added to a monthly bill, which closes at the end of each month (UTC). '
        + 'Your balance, less anything held for running reviews, is used first when that covers the price, before anything is '
        + 'added to the bill.')
      + '</section>';
  }

  function ledgerRow(row) {
    const doc = isObject(row.document) ? row.document : null;
    const title = doc && typeof doc.title === 'string' ? doc.title : '';
    const linked = doc && typeof doc.id === 'string' && UUID.test(doc.id);
    const amount = isCents(row.amount_cents)
      ? (row.amount_cents === 0 ? '<span class="billing-muted">none</span>'
        : `<span class="billing-amount${row.amount_cents > 0 ? ' billing-plus' : ''}">${escapeHtml(signedMoney(row.amount_cents))}</span>`)
      : '';
    const detail = typeof row.detail === 'string' && row.detail ? `<span class="billing-sub">${escapeHtml(row.detail)}</span>` : '';
    return '<tr>'
      + `<td data-label="When">${escapeHtml(whenText(row.at))}</td>`
      + `<td data-label="What"><b>${escapeHtml(typeof row.text === 'string' ? row.text : '')}</b>${detail}</td>`
      + `<td data-label="Document">${linked ? `<a href="#doc/${escapeHtml(doc.id.toLowerCase())}">${escapeHtml(title)}</a>` : escapeHtml(title)}</td>`
      + `<td data-label="Amount" class="billing-r">${amount}${row.on_bill === true ? '<span class="billing-sub">on the monthly bill</span>' : ''}</td>`
      + `<td data-label="Balance after" class="billing-r">${escapeHtml(money(row.balance_after_cents))}</td>`
      + '</tr>';
  }

  function activityMarkup(rows, next, problem = '') {
    const body = rows.length
      ? '<table class="billing-table"><caption class="billing-sr">Account activity, newest first</caption><thead><tr>'
        + '<th scope="col">When</th><th scope="col">What</th><th scope="col">Document</th>'
        + '<th scope="col" class="billing-r">Amount</th><th scope="col" class="billing-r">Balance after</th></tr></thead>'
        + `<tbody>${rows.map(ledgerRow).join('')}</tbody></table>`
      : '<p class="billing-empty">Nothing yet. Your first upload or payment shows here.</p>';
    return '<section class="billing-card billing-activity" aria-labelledby="billingActivityTitle"><div class="billing-card-head">'
      + '<h2 id="billingActivityTitle">Account activity</h2>'
      + `<a class="billing-button billing-quiet" href="${CSV_URL}" download aria-label="Download the account activity as a spreadsheet file">Download</a></div>`
      + body
      + (next ? '<button type="button" class="billing-button billing-quiet" data-billing-act="more">Show more activity</button>' : '')
      + (problem ? `<p class="billing-error" role="alert">${escapeHtml(problem)}</p>` : '')
      + '<p class="billing-small">Newest first. Times are UTC. The Download is the whole list, as a file for a spreadsheet.</p>'
      + '</section>';
  }

  function billState(bill) {
    if (bill.state === 'paid') return 'Paid';
    if (bill.state === 'open') return 'Open';
    if (bill.state === 'overdue') return `Overdue: uploads pause from ${pauseDayText(bill.pauses_on)} while it is not paid in full`;
    return `Due: uploads pause from ${pauseDayText(bill.pauses_on)} if it is still not paid in full`;
  }

  function billsMarkup(bills) {
    if (!bills.length) return '';
    return '<section class="billing-card billing-bills" aria-labelledby="billingBillsTitle"><h2 id="billingBillsTitle">Monthly bills</h2>'
      + '<table class="billing-table"><thead><tr><th scope="col">Month</th><th scope="col">Documents</th>'
      + '<th scope="col" class="billing-r">Amount</th><th scope="col" class="billing-r">Paid</th><th scope="col">Due on</th>'
      + '<th scope="col">State</th></tr></thead><tbody>'
      + bills.map(bill => '<tr>'
        + `<td data-label="Month">${escapeHtml(monthText(bill.period))}</td>`
        + `<td data-label="Documents">${escapeHtml(String(bill.documents))}</td>`
        + `<td data-label="Amount" class="billing-r">${escapeHtml(money(bill.amount_cents))}</td>`
        + `<td data-label="Paid" class="billing-r">${escapeHtml(money(bill.paid_cents))}</td>`
        + `<td data-label="Due on">${escapeHtml(dayText(bill.due_on))}</td>`
        + `<td data-label="State">${escapeHtml(billState(bill))}</td></tr>`).join('')
      + '</tbody></table><p class="billing-small">A bill closes at the end of its month (UTC). One still not paid in full on '
      + 'its pause date keeps uploads paused while it is not.</p></section>';
  }

  function requestsMarkup(requests) {
    if (!requests.length) return '';
    return '<section class="billing-card billing-requests" aria-labelledby="billingRequestsTitle">'
      + '<h2 id="billingRequestsTitle">Requests to add funds</h2><table class="billing-table"><thead><tr>'
      + '<th scope="col">When</th><th scope="col" class="billing-r">Amount</th><th scope="col">Asked by</th>'
      + '<th scope="col">Payment</th></tr></thead><tbody>'
      + requests.map(item => '<tr>'
        + `<td data-label="When">${escapeHtml(whenText(item.at))}</td>`
        + `<td data-label="Amount" class="billing-r">${escapeHtml(money(item.amount_cents))}</td>`
        + `<td data-label="Asked by">${escapeHtml(item.by)}</td>`
        // the server knows only whether a payment it recorded names the request: one may be recorded naming none
        + `<td data-label="Payment">${item.answered ? 'Recorded' : 'No payment recorded for it yet'}</td></tr>`).join('')
      + '</tbody></table></section>';
  }

  function receivedText(request) {
    return `CPT Studio received your practice's request for ${money(request.amount_cents)} on ${whenText(request.at)}.`;
  }

  function requestNotice(block) {
    const request = readRequest(block.funds_request);
    if (!request || request.answered) return '';
    return notice('info', escapeHtml(`${receivedText(request)} It sends your practice the payment details. Each payment it records shows in Account activity.`),
    ' data-billing-notice="request"');
  }

  // The Billing view for one GET /api/billing answer and its ledger rows so far
  function viewMarkup(page, rows = page.ledger, next = page.next, problem = '') {
    const block = page.billing;
    const price = money(block.price_cents);
    return '<div class="billing-view" data-billing-view="shown"><div class="billing-head"><div><h1>Billing</h1>'
      + `<p class="billing-lead">What your practice pays for CPT Studio: one flat price of <b>${escapeHtml(price)}</b> per `
      + 'document. It covers every coding review of that document: the first one, and any after your answers, a retry, a '
      + 'date correction or an addendum.</p></div>'
      + (prepaidOwner(block) ? '<button type="button" class="billing-button" data-billing-act="add-funds">Add funds</button>' : '')
      + '</div>'
      + noticesMarkup(block)
      + (block.can_act === true ? '' : notice('info', escapeHtml(block.method === 'monthly' ? READ_ONLY_MONTHLY : READ_ONLY), ' data-billing-notice="read-only"'))
      + requestNotice(block)
      + '<div class="billing-grid">'
      + (block.method === 'monthly' ? monthlySummary(block) : prepaidSummary(block))
      + methodsMarkup(block)
      + '</div>'
      + activityMarkup(rows, next, problem)
      + billsMarkup(page.bills)
      + requestsMarkup(page.requests)
      + '<section class="billing-card billing-know" aria-labelledby="billingKnowTitle"><h2 id="billingKnowTitle">What to know</h2>'
      + `<ul>${KNOW.map(line => `<li>${escapeHtml(line)}</li>`).join('')}</ul></section>`
      + '</div>';
  }

  function messageMarkup(text, again = false) {
    return `<div class="billing-view" data-billing-view="message"><h1>Billing</h1><p class="billing-lead" role="status">${escapeHtml(text)}</p>`
      + (again ? '<button type="button" class="billing-button billing-quiet" data-billing-act="reload">Try again</button>' : '')
      + '</div>';
  }

  function fundsMarkup(block, chosenCents) {
    const choices = fundsChoices(block.price_cents);
    const ticked = choices.some(choice => choice.cents === chosenCents);
    // an amount typed before (none of the four) is drawn again as it was sent, in dollars, with no amount ticked beside it
    const typed = !ticked && isCents(chosenCents) && chosenCents > 0
      ? ` value="${(chosenCents - chosenCents % 100) / 100}.${String(chosenCents % 100).padStart(2, '0')}"` : '';
    const chosen = ticked ? chosenCents : typed ? null : (choices.find(choice => choice.documents === FUNDS_CHOSEN) || choices[0] || {}).cents;
    const price = money(block.price_cents);
    return '<form class="billing-dialog-form" method="dialog" data-billing-form="funds" novalidate>'
      + `<p class="billing-kicker">${escapeHtml(`Prepaid balance, ${price} per document`)}</p>`
      + '<h2 id="billingFundsTitle">Add funds</h2>'
      + '<fieldset class="billing-amounts"><legend class="billing-sr">Amount</legend>'
      + choices.map(choice => '<label class="billing-pick">'
        + `<input type="radio" name="billingAmount" value="${choice.cents}"${choice.cents === chosen ? ' checked' : ''}>`
        + `<span><b>${escapeHtml(money(choice.cents))}</b><small>${escapeHtml(documentsText(choice.documents))}</small></span></label>`).join('')
      + '</fieldset>'
      + '<label class="billing-field"><span>Or another amount, in dollars</span>'
      + `<input type="text" name="billingOther" inputmode="decimal" autocomplete="off" placeholder="${escapeHtml(`A multiple of ${price}`)}"${typed}></label>`
      + '<p class="billing-error" role="alert" hidden></p>'
      + notice('info', escapeHtml(NOTHING_PAID))
      + '<p class="billing-status" role="status" hidden></p>'
      + '<div class="billing-actions"><button type="button" class="billing-button billing-quiet" data-billing-act="close">Cancel</button>'
      + '<button type="submit" class="billing-button">Send the request</button></div></form>';
  }

  function methodConfirmText(block, method) {
    const price = money(block.price_cents);
    if (method === 'monthly') {
      return `Switch to pay as you go? The price stays ${price} per document. Each document is then added to a monthly bill, `
        + 'which closes at the end of each month (UTC).'
        + (block.balance_cents > 0 ? ` ${usedFirst(block, (name, cents) => money(cents))}.` : '');
    }
    const bill = readBill(block.bill);
    return `Switch to a prepaid balance? The price stays ${price} per document. It is then taken from your balance, and `
      + 'uploads pause when what is available is below the price of one document.'
      + (bill && bill.amount_cents > 0 && owed(bill)
        ? ` This month's bill is ${money(bill.amount_cents)}, due on ${dayText(bill.due_on)}.${paidText(bill)}` : '')
      + (pausedNow(block) && block.paused === 'bill_overdue' ? ` ${SWITCH_KEEPS_PAUSE}` : '');
  }

  // --- browser wiring: one instance per page, its registry and browser parts given ------------------------------------

  function isRegistry(registry) {
    return isObject(registry) && ['api', 'session', 'onSession', 'registerView', 'slot', 'toast', 'confirm']
      .every(name => typeof registry[name] === 'function');
  }

  function setBusy(button, busy) {
    if (!button) return;
    button.disabled = busy;
    if (typeof button.toggleAttribute === 'function') button.toggleAttribute('aria-busy', busy);
  }

  function createBilling({ registry, document: page, location: address, Observer, random } = {}) {
    const state = {
      registry: isRegistry(registry) ? registry : null,
      block: null, blockKey: 'off', version: 0, drawn: new WeakMap(), observer: null, registered: false, practice: null,
      // elsewhere: a practice a billing answer named that the page does not show (CB-r3-1-1)
      lastSession: null, elsewhere: null,
      view: { serial: 0, slot: null, page: null, rows: [], next: null, workspace: null, more: false, drawnFor: null, reloadedFor: null, bills: false },
      funds: { dialog: null, busy: false, rereading: false, key: null, keys: new Map(), chosen: null },
      method: { busy: false },
    };

    const shownPractice = () => {
      try { return state.registry.session()?.workspace?.id; } catch { return undefined; }
    };

    const slotElement = name => {
      try { return state.registry.slot(name) || null; } catch { return null; }
    };

    // A slot is drawn for this block when it still holds this script's root, drawn for this version
    const holdsDraw = (element, name) => {
      const root = element.firstElementChild;
      return Boolean(root) && typeof root.getAttribute === 'function' && root.getAttribute('data-billing-slot') === name
        && state.drawn.get(element) === state.version;
    };

    function fillSlots() {
      if (!state.registry || state.block === null) return;
      for (const name of SLOTS) {
        const element = slotElement(name);
        if (!element || holdsDraw(element, name)) continue;
        element.innerHTML = slotMarkup(name, state.block);
        state.drawn.set(element, state.version);
      }
    }

    // Billing turned off: what this script drew is taken away again; nothing else is touched
    function clearSlots() {
      for (const name of SLOTS) {
        const element = slotElement(name);
        if (!element || !state.drawn.has(element)) continue;
        element.innerHTML = '';
        state.drawn.delete(element);
      }
    }

    // The page draws its views again and again (the Overview's notice comes back empty with each drawing): every change
    // to the page is followed by one look at the three places, and a place this block has not been drawn in is drawn
    function watch() {
      if (state.observer || typeof Observer !== 'function' || !page?.body) return;
      state.observer = new Observer(() => fillSlots());
      state.observer.observe(page.body, { childList: true, subtree: true });
    }

    function unwatch() {
      if (!state.observer) return;
      state.observer.disconnect();
      state.observer = null;
    }

    function register() {
      if (state.registered) return;
      state.registered = true;
      state.registry.registerView(VIEW, { title: VIEW_TITLE, render: renderView });
    }

    const viewShown = () => Boolean(state.view.slot) && state.view.slot.isConnected !== false && address?.hash === VIEW_HASH;

    // A new billing block - the session's, or one an answer of the billing API carried. The view is read again for a
    // session's block that differs from the one it shows, once for each block (never for its own answer's).
    function setBlock(value, { fromView = false } = {}) {
      const block = readBlock(value);
      const key = block === null ? 'off' : block === UNREADABLE ? 'unreadable' : JSON.stringify(block);
      if (key === state.blockKey) return;
      state.block = block;
      state.blockKey = key;
      state.version += 1;
      const serial = state.view.serial;  // a render begun in this call (the registry may draw at once) reads this block
      if (block === null) {
        unwatch();
        clearSlots();
      } else {
        register();
        watch();
        fillSlots();
      }
      closeFundsIfBarred();
      if (!fromView && viewShown() && state.view.serial === serial && state.view.drawnFor !== key
        && state.view.reloadedFor !== key) {
        state.view.reloadedFor = key;
        renderView(state.view.slot);
      }
    }

    // A session of another practice than the one the page showed (the member's access moved in another tab): a request
    // being written for the first is never sent for the second, and the Billing view is read again even when the two
    // practices' blocks are alike
    function applySession(session) {
      // the registry's cached session handed again: its block may be older than an answer's since (CB-r3-1-0)
      if (session === state.lastSession) {
        fillSlots();
        return;
      }
      state.lastSession = session;
      const id = isObject(session) && isObject(session.workspace) ? session.workspace.id : null;
      const practice = typeof id === 'string' && id ? id : null;
      const moved = Boolean(practice && state.practice && practice !== state.practice);
      if (practice) state.practice = practice;
      if (practice && practice === state.elsewhere) state.elsewhere = null;
      if (moved) leavePractice();
      const serial = state.view.serial;
      setBlock(isObject(session) ? session.billing : null);
      if (moved && viewShown() && state.view.serial === serial) renderView(state.view.slot);
    }

    // A member the block no longer lets add funds (another role, another method, billing off) sees no form to do it. A
    // dialog whose request is being sent stays until its answer comes, and is closed then (submitFunds)
    function closeFundsIfBarred() {
      const dialog = state.funds.dialog;
      if (!dialog?.open || state.funds.busy || (isBlock(state.block) && prepaidOwner(state.block))) return false;
      dialog.close();
      return true;
    }

    // A confirmed new request, or a move to another practice, ends every kept key (C17)
    function forgetKeys() {
      state.funds.key = null;
      state.funds.keys.clear();
    }

    // an answer naming another practice: the server serves that one now (C22)
    function movedAway(practice) {
      state.elsewhere = practice;
      leavePractice();
    }

    function leavePractice() {
      const funds = state.funds;
      if (funds.busy) return;
      forgetKeys();
      funds.chosen = null;
      if (funds.dialog?.open) funds.dialog.close();
    }

    async function ask(path, options) {
      try {
        const answer = await state.registry.api(path, options);
        return { status: Number.isInteger(answer?.status) ? answer.status : 0, body: answer?.body ?? null };
      } catch {
        return { status: 0, body: null };
      }
    }

    const current = serial => serial === state.view.serial && viewShown();

    const drawView = markup => {
      state.view.slot.innerHTML = markup;
    };

    // The Billing view: nothing is asked while billing is off; else one GET /api/billing, drawn only while it is still
    // the view shown, and only for the practice the page shows
    function renderView(slot) {
      const view = state.view;
      const bills = view.bills;  // this drawing was led by "See the bill" from another view
      view.bills = false;
      view.serial += 1;
      view.slot = slot || null;
      if (!slot) return Promise.resolve();
      if (state.block === null) {
        slot.innerHTML = messageMarkup(OFF_TEXT);
        return Promise.resolve();
      }
      slot.innerHTML = messageMarkup(LOADING_TEXT);
      return loadView(view.serial, bills);
    }

    async function loadView(serial, bills) {
      const view = state.view;
      const answer = await ask(BILLING_URL);
      if (!current(serial)) return;
      if (answer.status !== 200) {
        drawView(messageMarkup(answer.status === 404 ? OFF_TEXT : answerText(answer.status, answer.body), retryable(answer.status)));
        return;
      }
      const pageRead = readPage(answer.body);
      if (!pageRead) {
        drawView(messageMarkup(UNREADABLE_TEXT, true));
        return;
      }
      const shown = shownPractice();
      if (typeof shown === 'string' && shown && pageRead.workspace !== shown) {
        movedAway(pageRead.workspace);
        drawView(messageMarkup(OTHER_PRACTICE_TEXT));
        return;
      }
      state.elsewhere = null;
      Object.assign(view, { page: pageRead, rows: pageRead.ledger, next: pageRead.next, workspace: pageRead.workspace, more: false });
      setBlock(pageRead.billing, { fromView: true });
      view.drawnFor = state.blockKey;
      drawView(viewMarkup(pageRead));
      if (bills) showBills();
    }

    // The Monthly bills brought into view, their heading focused
    function showBills() {
      const bills = viewShown() ? state.view.slot.querySelector?.('.billing-bills') : null;
      const heading = bills?.querySelector?.('h2');
      if (!heading) return;
      heading.setAttribute('tabindex', '-1');
      bills.scrollIntoView?.({ block: 'start' });
      heading.focus?.({ preventScroll: true });
    }

    // The ledger's next page, appended (a row already shown is not drawn twice); a page of another practice than the
    // first page's is never drawn
    async function moreActivity(button) {
      const view = state.view;
      if (view.more || !view.next || !view.page) return;
      view.more = true;
      setBusy(button, true);
      const serial = view.serial;
      const answer = await ask(`${BILLING_URL}?before=${encodeURIComponent(view.next)}`);
      if (!current(serial)) return;
      view.more = false;
      // billing turned off since the first page (a 404): the view's own read says what that means, as after an act's 404
      if (answer.status === 404) return renderView(view.slot);
      if (answer.status !== 200) {
        drawView(viewMarkup(view.page, view.rows, retryable(answer.status) ? view.next : null, answerText(answer.status, answer.body)));
        return;
      }
      const pageRead = readPage(answer.body);
      if (!pageRead || pageRead.workspace !== view.workspace) {
        if (pageRead) movedAway(pageRead.workspace);
        drawView(messageMarkup(pageRead ? OTHER_PRACTICE_TEXT : UNREADABLE_TEXT, !pageRead));
        return;
      }
      // a later page whose block is not the one the view drew: the figures moved since the first page was read, so the
      // view is read again from its first page - never newer figures above rows that miss the change (CB-r4-0-1)
      if (JSON.stringify(pageRead.billing) !== view.drawnFor) {
        setBlock(pageRead.billing, { fromView: true });
        return renderView(view.slot);
      }
      const seen = new Set(view.rows.map(row => row.id));
      view.rows = view.rows.concat(pageRead.ledger.filter(row => !seen.has(row.id)));
      view.next = pageRead.next;
      // the view's own block: the bills and requests are the server's newest; only the ledger follows the cursor
      view.page = { ...view.page, billing: pageRead.billing, bills: pageRead.bills, requests: pageRead.requests };
      setBlock(pageRead.billing, { fromView: true });
      view.drawnFor = state.blockKey;
      drawView(viewMarkup(view.page, view.rows, view.next));
      state.view.slot.querySelector?.('[data-billing-act="more"]')?.focus?.();
    }

    function refreshView() {
      if (viewShown()) return renderView(state.view.slot);
      return Promise.resolve();
    }

    function fundsDialog() {
      if (state.funds.dialog) return state.funds.dialog;
      if (!page || typeof page.createElement !== 'function' || !page.body) return null;
      const dialog = page.createElement('dialog');
      dialog.id = DIALOG_ID;
      dialog.className = 'billing-dialog';
      dialog.setAttribute('aria-labelledby', 'billingFundsTitle');
      dialog.addEventListener('cancel', event => { if (state.funds.busy) event.preventDefault(); });
      // one amount at a time: one typed unticks the four, one ticked empties what was typed (CB-r4-1-3)
      dialog.addEventListener('input', ({ target }) => {
        if (target?.name === 'billingOther' && String(target.value ?? '').trim()) {
          for (const radio of dialog.querySelectorAll?.('input[name="billingAmount"]') ?? []) radio.checked = false;
        } else if (target?.name === 'billingAmount' && target.checked) {
          const typed = dialog.querySelector?.('input[name="billingOther"]');
          if (typed) typed.value = '';
        }
      });
      page.body.appendChild(dialog);
      state.funds.dialog = dialog;
      return dialog;
    }

    // Add funds: an owner of a prepaid practice only, as the server's block says
    function openFunds() {
      const block = state.block;
      if (state.elsewhere || !isBlock(block) || !prepaidOwner(block)) return false;
      const dialog = fundsDialog();
      if (!dialog) return false;
      const funds = state.funds;
      if (!funds.busy) {
        const opening = !dialog.open;
        dialog.innerHTML = fundsMarkup(block, funds.chosen);
        // a key kept for an amount whose request the block now shows (the newest request, made after the key): that
        // request reached CPT Studio, so the key is dropped and the member is told that a request sent now is a new one
        const newest = readRequest(block.funds_request);
        const kept = opening && newest ? funds.keys.get(newest.amount_cents) : null;
        if (kept && kept.after !== newest.id) {
          funds.keys.delete(newest.amount_cents);
          showFormText(dialog, '.billing-status', `${receivedText(newest)} ${NEW_REQUEST_TEXT}`);
        }
      }
      if (!dialog.open) dialog.showModal();
      dialog.querySelector?.('input[name="billingAmount"]:checked')?.focus?.();
      return true;
    }

    function closeFunds() {
      if (state.funds.busy) return;
      if (state.funds.dialog?.open) state.funds.dialog.close();
    }

    const part = (form, selector) => (typeof form?.querySelector === 'function' ? form.querySelector(selector) : null);

    function showFormText(form, selector, text) {
      const element = part(form, selector);
      if (!element) return;
      element.textContent = text;
      element.hidden = !text;
    }

    // The amount chosen in the form: one typed in dollars, else the amount ticked - one of this price's four choices
    function chosenCents(form, block) {
      const typed = part(form, 'input[name="billingOther"]');
      if (typed && String(typed.value ?? '').trim()) return parseDollars(typed.value);
      const ticked = part(form, 'input[name="billingAmount"]:checked');
      const cents = ticked ? Number(ticked.value) : NaN;
      return fundsChoices(block.price_cents).some(choice => choice.cents === cents) ? cents : null;
    }

    // One request to add funds: a second click while one is sent starts nothing; a key is kept for each amount while its
    // answer is not known (no answer, a limit, or the server's own failure), so the request sent again - another amount
    // refused or unanswered in between or not - is the same request; a refusal ends its amount's key, and a confirmed
    // new request every key
    async function submitFunds(form) {
      const funds = state.funds;
      if (funds.busy || funds.rereading) return;
      const block = state.block;
      if (state.elsewhere || !isBlock(block) || !prepaidOwner(block)) return;
      const cents = chosenCents(form, block);
      if (cents === null) {
        showFormText(form, '.billing-error', AMOUNT_HELP);
        return;
      }
      // each key remembers the newest request the block showed when it was made (openFunds)
      if (!funds.keys.has(cents)) funds.keys.set(cents, { key: newClientKey(random), after: readRequest(block.funds_request)?.id ?? null });
      funds.key = funds.keys.get(cents).key;
      funds.chosen = cents;
      funds.busy = true;
      const practice = state.practice;
      const button = part(form, 'button[type="submit"]');
      setBusy(button, true);
      showFormText(form, '.billing-error', '');
      showFormText(form, '.billing-status', SENDING_TEXT);
      const answer = await ask(FUNDS_URL, { method: 'POST', json: { amount_cents: cents, client_key: funds.key } });
      funds.busy = false;
      setBusy(button, false);
      showFormText(form, '.billing-status', '');
      // the page moved to another practice while the request was sent (the move waited for its answer): what was written
      // for the first practice is forgotten and its dialog closed, so nothing of it is ever sent for the second
      if (state.practice !== practice || state.elsewhere) leavePractice();
      const request = answer.body?.funds_request;
      const confirmed = (answer.status === 201 || answer.status === 200) && readRequest(request) !== null
        && typeof answer.body?.message === 'string' && answer.body.message.trim() !== '';
      // a confirmation names the request made - unless the key reached one already answered (sent again after its answer
      // was lost, once CPT Studio recorded its payment): then no request was made, the member is told so below
      // (ANSWERED_TEXT), and the next Send is a new request
      if (confirmed && request.answered !== true) {
        forgetKeys();
        funds.chosen = null;
        closeFunds();
        state.registry.toast(answer.body.message);
        await refreshView();
        return;
      }
      const unknown = !confirmed && (retryable(answer.status) || (answer.status >= 200 && answer.status < 300));
      if (!unknown) funds.keys.delete(cents);
      const text = confirmed ? ANSWERED_TEXT
        : answer.status >= 200 && answer.status < 300 ? UNCONFIRMED_TEXT : answerText(answer.status, answer.body);
      // the right to add funds ended while the request was sent: its dialog closes now. A dialog no longer open - closed so,
      // by a move to another practice, or by a second Escape (a cancel the browser lets no page refuse) - cannot show its
      // answer, which is then the page's toast
      closeFundsIfBarred();
      const inForm = Boolean(funds.dialog?.open);
      if (inForm) showFormText(form, '.billing-error', text);
      else state.registry.toast(text);
      // such a refusal reads the view again, and a block that no longer lets this member add funds closes the dialog
      // (setBlock) - its sentence is then the toast
      if (REREAD.includes(answer.status)) {
        // no Send starts a request until that read answers: BS's 409 for a kept key of another practice is learned only
        // from it, and a request sent before then would be made in the practice the server serves now (CB-r5-0-2)
        funds.rereading = true;
        try {
          await refreshView();
        } finally {
          funds.rereading = false;
        }
        if (inForm && !funds.dialog?.open) state.registry.toast(text);
      }
    }

    // The method: an owner's switch, only after the member agrees to the sentence that says what changes - never while
    // a billing answer names another practice (CB-r4-1-0)
    async function switchMethod(method, button) {
      const block = state.block;
      if (state.method.busy || state.elsewhere !== null || !isBlock(block) || block.can_act !== true || !METHODS.includes(method)
        || method === block.method || switchHeld(block, method)) return;
      state.method.busy = true;
      setBusy(button, true);
      const practice = state.practice;
      let agreed = false;
      try {
        agreed = (await state.registry.confirm(methodConfirmText(block, method))) === true;
      } catch {
        agreed = false;
      }
      // the confirm does not block the page: once the page moved on while the member was asked (another practice, an
      // answer naming one, or another block - billing off, another role or method, other figures), the sentence agreed
      // to may no longer say what changes, so nothing is sent and the view is read again
      const stale = state.practice !== practice || state.block !== block || state.elsewhere !== null;
      if (!agreed || stale) {
        state.method.busy = false;
        setBusy(button, false);
        if (agreed) {
          state.registry.toast(SWITCH_STALE_TEXT);
          await refreshView();
        }
        return;
      }
      const answer = await ask(METHOD_URL, { method: 'POST', json: { method } });
      state.method.busy = false;
      setBusy(button, false);
      const accepted = answer.status >= 200 && answer.status < 300;
      const served = accepted && isBlock(readBlock(answer.body?.billing)) && typeof answer.body?.message === 'string'
        && answer.body.message.trim() !== '';
      if (!served) {
        // a success the page cannot read, no answer or the server's own failure may each be a change made: never "something
        // went wrong" for them. They, and a refusal of REREAD's, read the view again
        const unknown = accepted || !answer.status || answer.status >= 500;
        state.registry.toast(unknown ? UNCONFIRMED_CHANGE_TEXT : answerText(answer.status, answer.body));
        if (unknown || REREAD.includes(answer.status)) await refreshView();
        return;
      }
      state.registry.toast(answer.body.message);
      // J5 names no practice: once an answer named another practice, or a session of another arrived while it was sent,
      // its block is never drawn as the page's (CB-r5-0-0)
      if (state.elsewhere === null && state.practice === practice) setBlock(answer.body.billing, { fromView: true });
      await refreshView();
    }

    function onClick(event) {
      const target = event?.target;
      const near = selector => (typeof target?.closest === 'function' ? target.closest(selector) : null);
      // the second click of one gesture sends nothing of its own: one request per double click (CB-r4-1-1)
      if (event?.detail > 1 && near('[data-billing-form="funds"] [type="submit"]')) {
        event.preventDefault();
        return;
      }
      const act = near('[data-billing-act]');
      if (!act || !state.registry || state.block === null) return;
      const name = act.dataset?.billingAct;
      if (name === 'add-funds' || name === 'bills') {
        event.preventDefault();
        // clicked in another view, the act opens the Billing view first
        const away = Boolean(address) && address.hash !== VIEW_HASH;
        if (away) address.hash = VIEW;
        if (name === 'add-funds') openFunds();
        else if (away) state.view.bills = true;
        else showBills();
      } else if (name === 'close') {
        event.preventDefault();
        closeFunds();
      } else if (name === 'method') {
        event.preventDefault();
        switchMethod(act.dataset.method, act);
      } else if (name === 'more') {
        event.preventDefault();
        moreActivity(act);
      } else if (name === 'reload') {
        event.preventDefault();
        refreshView();
      }
    }

    function onSubmit(event) {
      const target = event?.target;
      const form = typeof target?.closest === 'function' ? target.closest('[data-billing-form="funds"]') : null;
      if (!form || !state.registry || state.block === null) return;
      event.preventDefault();
      submitFunds(form);
    }

    // The start: nothing at all without the page's registry; the view is registered, and the page watched, only once a
    // session carries a billing block
    function start() {
      if (!state.registry) return false;
      state.registry.onSession(applySession);
      if (page && typeof page.addEventListener === 'function') {
        page.addEventListener('click', onClick);
        page.addEventListener('submit', onSubmit);
      }
      let session = null;
      try { session = state.registry.session(); } catch { session = null; }
      if (session) applySession(session);
      return true;
    }

    return { state, start, applySession, setBlock, fillSlots, renderView, moreActivity, openFunds, closeFunds, submitFunds,
      switchMethod, onClick, onSubmit };
  }

  if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
      escapeHtml, money, signedMoney, documentsText, dayText, monthText, whenText, readBlock, readBill, readRequest, readPage,
      isBlock, answerText, parseDollars, fundsChoices, newClientKey, lineMarkup, noticesMarkup, priceMarkup, slotMarkup,
      prepaidSummary, monthlySummary, methodsMarkup, ledgerRow, activityMarkup, billsMarkup, requestsMarkup, viewMarkup,
      messageMarkup, fundsMarkup, methodConfirmText, createBilling, isRegistry, UNREADABLE, SLOTS, FUNDS_DOCUMENTS,
      FUNDS_CHOSEN, BILLING_URL, CSV_URL, FUNDS_URL, METHOD_URL, VIEW, VIEW_TITLE, DIALOG_ID, KNOW, READ_ONLY, READ_ONLY_MONTHLY, PAUSED_HEAD, PAUSED_HEAD_FUNDS,
      PAUSED_FUNDS, PAUSED_BILL, ASK_FUNDS, ASK_BILL, NOTHING_PAID, OFF_TEXT, LOADING_TEXT, UNREADABLE_TEXT,
      OTHER_PRACTICE_TEXT, UNCONFIRMED_TEXT, UNCONFIRMED_CHANGE_TEXT, AMOUNT_HELP, OFFLINE_TEXT, OUTDATED_TEXT, MINUS,
      SWITCH_STALE_TEXT, ANSWERED_TEXT, NEW_REQUEST_TEXT, SENDING_TEXT, receivedText,
    };
  }

  if (typeof window !== 'undefined' && typeof document !== 'undefined') {
    createBilling({ registry: window.CPTStudio, document, location: window.location, Observer: window.MutationObserver,
      random: count => window.crypto.getRandomValues(new Uint8Array(count)) }).start();
  }
}
