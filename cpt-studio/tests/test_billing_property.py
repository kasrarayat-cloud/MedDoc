"""Release 4, lane BC: billing's invariants over random sequences (seeded, so a failure names its sequence) of uploads,
round ends (done, failed, stopped), retries, resumes, answers, bonuses, payments, refunds, method changes, credit
limits, a document's destruction by the ruled act (studio.disposal.destroy: its rounds and jobs deleted, its billing
and audit rows kept - refutation BC-r2-3-2), billing's mode switched between off, record and enforce, and a CLOCK
(refutation BC-r3-3-2: every sequence had run inside one UTC month, so no bill ever closed, came due or paused
uploads). Each sequence starts at 2026-11-20 12:00 UTC, and its 'clock' act moves it forward by hours and days - across
month ends, due days and pause days, now and then straight to the first moments of the next pause day of a bill still
owing - then runs billing's sweep as the worker's tick would. Half the sequences start on the monthly method under
enforce with nothing paid (half of those never change method and are never paid); the others are half thrifty (three
in four of their money acts never happen - but in half of them a payment always does while two bills owe). So the
sequences reach closed, due, overdue and paid bills, uploads and restarts refused for an overdue bill, and a payment
across two bills. After every step, recomputed here from the rows and the dates and never through studio.billing's own
sums:

- the balance is the sum of the amounts not on a bill, and no bill is ever paid beyond what it asks;
- every bill's documents, amount (stored prices) and what it still owes are the rows'; its state is the rows' and the
  dates' (open in its month, paid once its rows sum to 0, overdue from its pause day, else due); the bills come newest
  first;
- a billable document has at most one charge, never a row after its charged round, and an unbillable one no row;
- what is held is the prepaid price of every billable document not charged whose latest round is queued or running, or
  one of whose rounds is written done (whatever a later round did, and when a destruction deleted it: this sequence
  knows); what was paid in total is the sum of the payments;
- a payment's parts are R4-3's split recomputed from the rows before it: the credit in use first, then the bills still
  owed in the order they pause (each one's pause day, then its month: the oldest first unless a reversal moved a pause
  day - round 1 of the integration's refutation, INT-r1-1-2), up to what each owes, the rest into the balance as one
  row;
- under enforce an upload, or a restart of a document not yet charged, is admitted only when no closed bill still owes
  past its pause day and (prepaid) what is available - without the document's own hold - covers its price; refused only
  when not, with the code the rows give ('bill_overdue', else 'funds'); what is available, the limit in force (the
  account's own, else its tier's by the payments) and whether a bill is overdue are recomputed here from the rows and
  the dates; and an admitted upload leaves a prepaid practice's balance - held + credit limit at 0 or more (PLAN 3.4's
  third invariant, with R4-3; refutations BC-r1-3-2, BC-r1-3-6 and BC-r3-3-2: the oracle had been billing's own figures,
  its overdue arm until round 3).

Once billing is on again at the end, the sweep leaves every billable document with a done round charged exactly once,
every stopped or interrupted round before it with exactly one not-charged row, and every failed one with exactly one
'failed' row (and at most its first end's beside it, when it was resumed before it failed). Each stopped or
interrupted row reads 'stopped' exactly when the sequence's own member Stop (a stop request on a code job of that
round, as studio.jobs records it) came in that round's life - judged once, when the row appears (refutation
BC-r2-3-0). Each assertion of round 3's oracles names its oracle, so a red run says which one caught it.

Release 4's lane INT (the lead's R4-19 and R4-20) adds two acts. 'reverse' reverses one recorded payment (any of its
parts names it) or one bonus not reversed, with a reason its kind allows; its oracle: each part of the act, in its
order, taken back whole from where its money now is, worked out here from the rows before the act (round 1 of the
integration's refutation, INT-r1-0-0 and INT-r1-1-1) - a part in the balance from the balance; a part on a bill first
from the balance, up to the act's money there - what refunds of that bill's charges written once the act was
recorded put there and the balance still holds (round 2, INT-r2-0-0; round 3: a document charged from the balance to
pay as you go spends other money first and the act's own last, until its own refund; the act's money nothing such
spent covers credit in use, which other money coming in repays first) - and the balance holds above zero once the
act's own balance parts are taken, less the credit they repaid (round 2, INT-r2-1-1: that credit never sat above zero;
round 3, INT-r3-1-2: up to what refunds of its bills' charges put there since it), with the act's money that covers
credit in use, then from the bill up to what it shows paid, any rest from the balance - in rows
naming the part, the whole act, once; a take reopens its bill when the bill owed nothing, or owed and had not reached
its pause day (INT-r1-1-3); and the preview lane BC draws the reverse form from equals the figures the act leaves.
'split' (round 1, in SPLIT_SEQUENCES sequences after the 32) makes the case that oracle exists for: a payment that
leaves a bill owing less than one of its charges' price, that charge's refund split between the bill and the balance,
then the payment's reversal. 'close' closes the
practice (studio.disposal.close) once, in the second half of half the sequences: the coding path then starts nothing
for it (no upload, retry, resume or answers - studio.intake and studio.jobs refuse a closed practice's), reviews running
at the close finish and are charged, a bonus, a credit limit and a method change are refused 'closed' writing nothing, a
payment is recorded only up to what the practice owes (the rows' balance below zero and bills still owed) and never adds
to the balance beyond the credit it repays, a refund only of a charge written after the close, and reversals stay open.
After every step, A CENT ORACLE recounts the money from the acts the sequence itself made - every payment and bonus at
the amount it asked, every refund at its charge's price, every reversal at the act's whole - against the rows: no
sequence creates or loses a cent, and each part a reversal names is taken back whole, on its own bill or from the
balance; every bill shows paid between nothing and what it asks (INT-r1-0-0: a reversal had left one paid below
nothing). The bill state, overdue and clock oracles read a bill's pause day as R4-19 (D509 9) moves it: the later of
its own and its newest reopening's date plus BILL_PAUSE_DAYS. Synthetic data only."""
from __future__ import annotations

import calendar
import collections
import random
import uuid
from datetime import date, datetime, timedelta, timezone as dt_timezone
from unittest import mock

from django.conf import settings
from django.db import transaction
from django.test import TestCase, override_settings
from django.utils import timezone

from studio import audit, billing, disposal, models
from tests.support import coding as f

Round = models.CodingRound
Ledger = models.LedgerEntry
UTC = dt_timezone.utc
SEQUENCES, STEPS = 32, 96
# weighted so that a practice runs out often enough to meet its refusals: uploads and failures many, money in rarer;
# and three clock acts among the 25 (refutation BC-r3-3-2)
ACTS = ('upload',) * 5 + ('done', 'done', 'fail', 'fail', 'stop', 'retry', 'retry', 'resume', 'answers', 'bonus', 'pay',
                          'refund', 'method', 'limit', 'mode', 'destroy') + ('clock',) * 3 + (
    'reverse', 'reverse', 'close', 'pay_owed')  # release 4's lane INT: R4-19's reversals, R4-20's close
# round 1 of the integration's refutation: SPLIT_SEQUENCES more sequences, after the 32, whose acts add 'split' - a
# reversal after a split refund (INT-r1-0-0) - so the 32 draw their acts as before
SPLIT_SEQUENCES, SPLIT_ACTS = 8, ACTS + ('split',) * 3
START = datetime(2026, 11, 20, 12, tzinfo=UTC)  # every sequence's first moment
REAL_NOW = timezone.now  # bound before any patch: the sequences' clock keeps real elapsed time, so their order holds


def closes_at(period):
    """When the bill of ``period`` closes (R4-4: 00:00 UTC of the next month's first day) - computed here."""
    return datetime(period.year, period.month, calendar.monthrange(period.year, period.month)[1],
                    tzinfo=UTC) + timedelta(days=1)


def pauses_on(period):
    """The day an unpaid bill of ``period`` pauses uploads (R4-4: its month's last day + BILL_DUE_DAYS +
    BILL_PAUSE_DAYS, from that day's first moment) - computed here from settings."""
    last = date(period.year, period.month, calendar.monthrange(period.year, period.month)[1])
    return last + timedelta(days=settings.BILL_DUE_DAYS + settings.BILL_PAUSE_DAYS)


def reopened_pause(period, reversed_at):
    """A bill's pause day once a reversal made it owe again (R4-19, the owner's D509 9): the later of its own and the
    newest reversal's date (UTC) plus BILL_PAUSE_DAYS - computed here from settings, never by studio.billing."""
    own = pauses_on(period)
    if reversed_at is None:
        return own
    return max(own, reversed_at.astimezone(UTC).date() + timedelta(days=settings.BILL_PAUSE_DAYS))


def by_document(charges, documents):
    """``charges`` in the order their documents were made. A query with no order gives rows by their place in the table, and
    the database gives a removed row's place to a new one at moments of its own: that never decides which charge a seed
    takes, so a seed is the same history every time."""
    order = {enc.pk: number for number, enc in enumerate(documents)}
    return sorted(charges, key=lambda row: order[row.encounter_id])


class _Rolled(Exception):
    pass


class PropertyTests(TestCase):
    def setUp(self):
        self.ws = f.workspace('Synthetic property practice')
        self.owner = f.member(self.ws, role=models.Membership.OWNER)
        self.reviewer = f.member(self.ws)
        self.operator = f.user('synthetic-property-operator')

    def now(self):
        """The sequence's clock (django.utils.timezone.now while the sequences run): START, moved by its clock acts,
        plus the real time elapsed since it began."""
        return START + self.offset + (REAL_NOW() - self.began)

    def acts(self):
        return dict(by=self.operator, requested_by='Dr Synthetic, by phone', nonce=str(uuid.uuid4()))

    def latest(self, enc):
        return Round.objects.filter(encounter=enc).order_by('-number').first()

    def ended(self, enc, state):
        round_ = self.latest(enc)
        # half the cancelled rounds a member's Stop, as studio.jobs records one: a stop request on a code job of the
        # round, made in its own life and before its end (refutation BC-r2-3-0: the encounter's Stop, which billing
        # no longer reads, stood here - so every cancelled round read 'interrupted', and a rule that never charged a
        # stopped document that still finished passed every sequence). The other half are interrupted.
        if state == Round.CANCELLED and self.rng.random() < 0.5:
            now = timezone.now()
            models.Job.objects.create(encounter=enc, revision=enc.current_revision, kind='code',
                                      idempotency_key=f'code:{round_.pk}:stopped:{uuid.uuid4()}',
                                      state=models.Job.CANCELLED, deadline_at=now, stop_requested_at=now,
                                      finished_at=now)
            self.stopped.add((enc.pk, round_.number))
        Round.objects.filter(pk=round_.pk).update(state=state, finished_at=timezone.now())
        if state == Round.DONE:  # its audit row, as studio.jobs writes it after the done write
            audit.record(self.ws, 'coding.round_done', encounter=enc, round=str(round_.pk), codes=0, questions=0)
            self.done_docs.add(enc.pk)
        if billing.enabled():
            billing.settle_soon(enc.pk)  # what state.refresh's on_commit hook runs

    def judge_endings(self):
        """Each stopped or interrupted row, once, when it first appears: 'stopped' exactly when a member's Stop came in
        that round's life so far (a resumed round keeps its number, so its life spans its runs), else 'interrupted' -
        the oracle the sequences keep of their own Stops, never billing's reading."""
        for row in Ledger.objects.filter(kind='not_charged').exclude(reason='failed').exclude(pk__in=self.judged):
            expected = 'stopped' if (row.encounter_id, row.round_number) in self.stopped else 'interrupted'
            self.assertEqual(row.reason, expected, (row.encounter_id, row.round_number))
            self.judged.add(row.pk)
            self.seen[('ended', row.reason)] += 1

    def limit(self, account, rows):
        """The credit limit in force, from the rows: the account's own, else its tier's by what was paid (settings')."""
        own = models.BillingAccount.objects.get(pk=account.pk).credit_limit_cents
        paid = sum(row.amount_cents for row in rows if row.kind == 'payment')
        return own if own is not None else max(limit for at_least, limit in settings.BILLING_CREDIT_TIERS
                                               if paid >= at_least)

    def room(self, account, own=0):
        """What is available, recomputed from the rows and never read from billing's figures: the balance off the
        bills, less what is held but ``own``, plus the limit in force."""
        rows = list(Ledger.objects.filter(account_id=account.pk))
        balance = sum(row.amount_cents for row in rows if not row.on_bill)
        return balance - (sum(self.held_now(account).values()) - own) + self.limit(account, rows)

    def open_room(self, document):
        """What is available for ``document``'s next round: the prepaid figure without its own hold."""
        account = billing.account_for(self.ws)
        own = document.price_cents if (document.method_at_upload == 'prepaid' and self.held_now(account).get(
            document.encounter_id)) else 0
        return self.room(account, own)

    def held_now(self, account):
        """{encounter: price} held, recomputed from the rows: not charged, and the latest round queued or running, or
        any round written done (its charge owed, whatever a later round did - refutation BC-r1-0-0)."""
        charged = set(Ledger.objects.filter(kind='document_charge').values_list('encounter_id', flat=True))
        held = {}
        for document in models.BillableDocument.objects.filter(account=account, method_at_upload='prepaid'):
            states = list(Round.objects.filter(encounter=document.encounter).order_by('number')
                          .values_list('state', flat=True))
            # a destroyed document's rounds are gone: one of them was written done (this sequence knows) - still owed
            owed = Round.DONE in states or (document.encounter_id in self.destroyed
                                            and document.encounter_id in self.done_docs)
            if document.encounter_id not in charged and ((states and states[-1] in (Round.QUEUED, Round.RUNNING))
                                                         or owed):
                held[document.encounter_id] = document.price_cents
        return held

    def owed_by_rows(self, account):
        """{period: the total of its on-bill rows}; a total below 0 is what that bill still owes."""
        owed = collections.Counter()
        if account is not None:
            for period, cents in (Ledger.objects.filter(account_id=account.pk, on_bill=True)
                                  .values_list('bill_period', 'amount_cents')):
                owed[period] += cents
        return owed

    def pause_day(self, account, period):
        """A bill's pause day: its own, or - once a reversal made it owe again after it was paid - the later of its own
        and that reversal's date plus BILL_PAUSE_DAYS, from the sequence's own record of its reopenings (self.reopened,
        judged before each reversal from the rows: never billing's mark)."""
        return reopened_pause(period, self.reopened.get(period))

    def overdue_by_rows(self, account):
        """Whether a closed bill still owes on or after its pause day (R4-4; with a reversal's, R4-19 D509 9), from
        the rows and the dates - never billing's figures (refutation BC-r3-3-2: the overdue oracle had been billing's
        own answer)."""
        moment = timezone.now()
        current = date(moment.year, moment.month, 1)
        return any(period < current and total < 0 and moment.date() >= self.pause_day(account, period)
                   for period, total in self.owed_by_rows(account).items())

    def restart(self, enc, make):
        document = models.BillableDocument.objects.filter(encounter=enc).first()
        uncharged = document is not None and not Round.objects.filter(encounter=enc, state=Round.DONE).exists()
        before_room = self.open_room(document) if uncharged else None
        overdue = self.overdue_by_rows(billing.account_for(self.ws)) if uncharged else False
        try:
            with billing.restart_guard(enc):
                make()
        except billing.Refused as refused:
            self.seen['restart refused'] += 1
            self.seen[('restart refused', refused.code)] += 1
            self.assertTrue(billing.enforced() and uncharged, 'refused a restart billing never refuses')
            self.assertTrue(overdue or (document.method_at_upload == 'prepaid' and before_room < document.price_cents),
                            'OVERDUE ORACLE: refused a restart the rows admit')
            self.assertEqual(refused.code, 'bill_overdue' if overdue else 'funds', 'OVERDUE ORACLE: the restart code')
            return
        if billing.enforced() and uncharged:
            self.assertFalse(overdue, 'OVERDUE ORACLE: admitted a restart while the rows hold a bill overdue')
            if document.method_at_upload == 'prepaid':
                self.assertGreaterEqual(before_room, document.price_cents)

    def upload(self, documents):
        if self.closed_at is not None:  # studio.intake refuses a closed practice's upload before billing is asked
            self.seen['closed: nothing started'] += 1
            return
        account = billing.account_for(self.ws, create=billing.enabled())
        membership = models.Membership.objects.get(user=self.reviewer, workspace=self.ws)
        overdue = self.overdue_by_rows(account)
        short = (account is not None and account.method == 'prepaid'
                 and self.room(account) < settings.DOCUMENT_PRICE_CENTS)
        try:
            with transaction.atomic():
                admission = billing.check_upload(membership)
                enc = f.encounter(self.ws, self.reviewer)
                f.paste(enc, self.reviewer)
                billing.record_billable(enc, admission)
                Round.objects.create(encounter=enc, revision=enc.current_revision, number=1, context={},
                                     trigger=Round.UPLOAD)
        except billing.Refused as refused:
            self.seen['upload refused'] += 1
            self.seen[('upload refused', refused.code)] += 1
            self.assertTrue(billing.enforced() and (overdue or short), 'OVERDUE ORACLE: refused an upload the rows admit')
            self.assertEqual(refused.code, 'bill_overdue' if overdue else 'funds', 'OVERDUE ORACLE: the refusal code')
            return
        if billing.enforced():
            self.assertFalse(overdue, 'OVERDUE ORACLE: admitted an upload while the rows hold a bill overdue')
            self.assertFalse(short, 'admitted an upload the rows refuse')
            if account.method == 'prepaid':
                self.assertGreaterEqual(self.room(account), 0, 'an admission went past the credit limit')
        documents.append(enc)

    def pay(self, everything=False):
        account = billing.account_for(self.ws, create=billing.enabled())
        if account is None:
            return
        balance = sum(Ledger.objects.filter(account_id=account.pk, on_bill=False).values_list('amount_cents', flat=True))
        owed = self.owed_by_rows(account)
        owes = max(0, -balance) + sum(-total for total in owed.values() if total < 0)
        amount = self.rng.choice((100, 800, 1500, 4000))
        if everything:  # release 4's lane INT: 'pay_owed' - the practice pays what it owes (R4-20's most, closed)
            if not owes:
                return
            amount = owes
            self.seen['paid what it owed'] += 1
        repay, expected = min(amount, max(0, -balance)), []
        left = amount - repay
        # the bills in the order they pause: each one's pause day, then its month (round 1, INT-r1-1-2)
        for period in sorted((period for period, total in owed.items() if total < 0),
                             key=lambda period: (self.pause_day(account, period), period)):
            if not left:
                break
            take = min(left, -owed[period])
            expected.append((take, period))
            left -= take
        if repay + left:
            expected.append((repay + left, None))
        if self.closed_at is not None:  # R4-20: what a closed practice owes, and no more
            if amount > owes:
                before = Ledger.objects.count()
                with self.assertRaises(billing.ActRefused) as refused:
                    billing.record_payment(account, amount_cents=amount, paid_by='check', reference='Check 77',
                                           received_on=timezone.now().date(), **self.acts())
                self.assertEqual((refused.exception.code, Ledger.objects.count()), ('closed', before),
                                 'CLOSED ORACLE: a closed practice paid beyond what it owes')
                self.seen['closed: payment refused'] += 1
                return
            self.assertEqual(left, 0, 'CLOSED ORACLE: a closed practice\'s payment added to its balance')
            self.seen['closed: payment recorded'] += 1
        payment = billing.record_payment(account, amount_cents=amount, paid_by='check', reference='Check 77',
                                         received_on=timezone.now().date(), **self.acts())
        self.cents['paid'] += amount
        self.payments.append(payment)
        self.repaid[payment.pk] = repay  # the credit it repaid, from the rows before it (round 2, INT-r2-1-1)
        self.assertEqual([(part.amount_cents, part.bill_period) for part in payment.parts], expected,
                         'ALLOCATION ORACLE: the credit first, then the bills in the order they pause, the rest '
                         'the balance')
        if len({part.bill_period for part in payment.parts if part.on_bill}) > 1:
            self.seen['payment across two bills'] += 1

    def clock(self):
        """The clock moves on - by 1 to 47 hours and 0 to 17 days, or (one time in three, a bill owing whose pause day
        is ahead) to the first moments of that pause day - then the worker's tick sweeps at the new moment."""
        moment = timezone.now()
        account = billing.account_for(self.ws)
        days = {period: self.pause_day(account, period) for period in self.owed_by_rows(account)}
        waiting = sorted(days[period] for period, total in self.owed_by_rows(account).items()
                         if total < 0 and closes_at(period) <= moment and days[period] > moment.date())
        if waiting and self.rng.random() < 0.34:
            target = datetime.combine(waiting[0], datetime.min.time(), tzinfo=UTC)
            self.offset += target - moment + timedelta(minutes=self.rng.randrange(1, 300))
            self.seen['clock to a pause day'] += 1
        else:
            self.offset += timedelta(hours=self.rng.randrange(1, 48), days=self.rng.choice((0, 2, 6, 11, 17)))
        self.seen['clock'] += 1
        if billing.enabled():
            billing.sweep()

    def reverse(self, account, entry=None):
        """R4-19: one recorded payment (named by any of its parts) or one bonus not reversed - ``entry``, else one
        chosen - reversed whole with a reason its kind allows: each part taken back whole from where its money now is
        (expected_takes), the preview the figures it leaves."""
        reversed_ids = set(Ledger.objects.filter(reverses__isnull=False).values_list('reverses_id', flat=True))
        open_acts = [act for act in self.payments + self.bonuses if act.pk not in reversed_ids]
        if not open_acts:
            return
        entry = entry or self.rng.choice(open_acts)
        parts = list(getattr(entry, 'parts', None) or [entry])
        named = self.rng.choice(parts)
        reason = self.rng.choice(billing.REVERSIBLE[entry.kind])
        preview = billing.reversal(account, named)
        # where each part is taken back from, and which bills it reopens - judged here before the act from the rows: a
        # take from a bill that owed nothing, or that owed and had not reached its pause day today (D509 9; INT-r1-1-3)
        takes = self.expected_takes(account, parts)
        owed, today = self.owed_by_rows(account), timezone.now().astimezone(UTC).date()
        reopens = [on_bill and (owed[period] >= 0 or today < self.pause_day(account, period))
                   for _pk, _cents, on_bill, period in takes]
        writer = billing.reverse_payment if entry.kind == 'payment' else billing.reverse_bonus
        reversal = writer(account, entry=named, reason=reason, **self.acts())
        self.assertEqual([row.reopens for row in reversal.parts], reopens,
                         'REVERSAL ORACLE: a bill reopened is one a take makes owe again after it was paid, or before '
                         'its pause day')
        for take, row, reopened in zip(takes, reversal.parts, reopens):
            if reopened:
                self.reopened[take[3]] = row.created_at
                self.seen['reversal reopened a paid bill' if owed[take[3]] >= 0
                          else 'reversal reopened a bill before its pause day'] += 1
            elif take[2]:
                self.seen['reversal on a bill still owing'] += 1
        self.assertEqual([(row.kind, row.reverses_id, -row.amount_cents, row.on_bill, row.bill_period)
                          for row in reversal.parts], [(entry.kind, *take) for take in takes],
                         'REVERSAL ORACLE: each part taken back whole from where its money now is, the whole act')
        self.assertEqual([(take.pk, take.amount_cents, take.on_bill, take.bill_period) for take in preview.parts],
                         takes, 'REVERSAL ORACLE: the preview takes what the act takes')
        on_bills = {part.pk for part in parts if part.on_bill}
        if any(pk in on_bills and not on_bill for pk, _cents, on_bill, _period in takes):
            self.seen['reversal taken back from the balance'] += 1  # a part on a bill, its money a refund moved
        self.assertEqual(preview.after, billing.figures(account), 'REVERSAL ORACLE: the preview is what it does')
        self.cents['reversed'] += sum(part.amount_cents for part in parts)
        self.seen[('reversal', entry.kind)] += 1
        if any(part.on_bill for part in parts):
            self.seen['reversal reopened a bill'] += 1
        if self.closed_at is not None:
            self.seen['closed: reversal'] += 1

    def expected_takes(self, account, parts):
        """[(the part, the cents taken back, on its bill, the bill's month)] a reversal of ``parts`` (an act's rows, in
        the order written) writes, worked out here from the rows before it - never billing's figures (round 1,
        INT-r1-0-0 and INT-r1-1-1): a part in the balance from the balance; a part on a bill first from the balance, up
        to the act's money there (self.walk: what refunds of that bill's charges put there once the act was recorded,
        the balance still holds - round 2, INT-r2-0-0; round 3, INT-r3-1-3) and up to the balance above zero once the
        act's own balance parts are taken, less the credit they repaid (this sequence's own record, self.repaid, up to
        what refunds of the act's bills' charges put there since it: round 2, INT-r2-1-1; round 3, INT-r3-1-2), plus the
        act's money that covers credit in use (round 3); then from the bill, up to what the bill shows paid (its
        charges' stored prices less those refunded on it, plus its rows); any rest from the balance. The walk is the
        code's rule written again from the rows: the unit tests beside their controls
        (test_billing_reversal.WhereItsMoneyIsTests) are what judge the rule itself."""
        rows = sorted(Ledger.objects.filter(account_id=account.pk), key=lambda row: (row.created_at, row.pk))
        by_pk = {row.pk: row for row in rows}
        balance = sum(row.amount_cents for row in rows if not row.on_bill)
        periods = {part.bill_period for part in parts if part.on_bill}
        since = min(part.created_at for part in parts)
        later = sum(row.amount_cents for row in rows if row.kind == 'refund' and not row.on_bill
                    and row.created_at >= since and by_pk[row.refund_of_id].on_bill
                    and by_pk[row.refund_of_id].bill_period in periods)
        repaid = min(self.repaid.get(parts[0].pk, 0), max(0, later)) if periods else 0
        moved, below = self.walk(rows, by_pk, parts) if periods else ({}, 0)
        free = max(0, balance - sum(part.amount_cents for part in parts if not part.on_bill) + repaid) + below
        paid = collections.Counter()
        for row in rows:
            if row.on_bill:
                paid[row.bill_period] += row.amount_cents  # its rows ...
                if row.kind == 'document_charge':
                    paid[row.bill_period] -= row.amount_cents  # ... with its charges at their stored prices ...
                elif row.kind == 'refund':
                    paid[row.bill_period] += by_pk[row.refund_of_id].amount_cents  # ... less those refunded on it
        moved, takes = collections.Counter(moved), []
        for part in parts:
            if not part.on_bill:
                takes.append((part.pk, part.amount_cents, False, None))
                continue
            period = part.bill_period
            back = min(part.amount_cents, max(0, moved[period]), free)
            on_bill = min(part.amount_cents - back, max(0, paid[period]))
            back = part.amount_cents - on_bill
            moved[period] -= back
            paid[period] -= on_bill
            free = max(0, free - back)
            takes += ([(part.pk, on_bill, True, period)] if on_bill else []) + (
                [(part.pk, back, False, None)] if back else [])
        return takes

    @staticmethod
    def walk(rows, by_pk, parts):
        """({bill month: the act's money in the balance}, what of it covers credit in use) - the code's walk written
        again from the rows (round 3 of the integration's refutation), one moment's rows by their keys: each refund of
        a bill's charge into the balance a lot (its month, its moment), the act's own when it refunds a charge of a bill
        the act paid and was written once the act was recorded; the act's own part in the balance followed too, less
        the credit it repaid; after each instant what that money exceeds of the balance above zero is spent - other
        money first, then the act's own lots (the newest month first), then its balance part, then - for a spend before
        an earlier reversal that took a part on a bill back from the balance - the lots that reversal took (the latest
        reversed first) - by that instant's
        charges from the balance of documents uploaded to pay as you go, each up to its price, given back with that
        charge's refund; the act's lots no such charge spent cover credit in use, and other money that comes into the
        balance (a payment's part there, a bonus, another lot, what a refunded charge gives back of other money) repays
        that credit first; an earlier reversal's row taking a part on a bill back from the balance takes the lots it
        took - that month's refunds into the balance written once its act was recorded and before it, the earliest first
        up to the part (each less what an earlier reversal took of it), the newest of those first up to its cents -
        then, for what those no longer hold, that month's lots since its act, those that cannot be the act's money
        first, the newest first; and one taking a part in the balance back takes, of what the money above the lots
        cannot cover, the lots of its act's own months, those that cannot be the act's money first (round 4 of the
        integration's refutation)."""
        own = {part.bill_period for part in parts if part.on_bill}
        since, mine_pks = min(part.created_at for part in parts), {part.pk for part in parts}
        rows = sorted((row for row in rows if not row.on_bill or row.kind == 'payment'),
                      key=lambda row: (row.created_at, row.idem_key))
        key = lambda row: row.idem_key[:len('nonce:') + 36]
        started, paid, taken, order, written, cuts = {}, {}, {}, {}, collections.Counter(), {}
        for row in rows:
            if row.reverses_id is None and row.kind in ('payment', 'bonus') and row.amount_cents > 0:
                started.setdefault(key(row), row.created_at)
                if row.on_bill:
                    paid.setdefault(key(row), set()).add(row.bill_period)
            elif row.reverses_id is not None and not row.on_bill and by_pk[row.reverses_id].on_bill:
                named = by_pk[row.reverses_id]  # its act's money: the month's refunds since it, the earliest first, up
                begun, room, owned = started.get(key(named)), named.amount_cents, []  # to the part; what it took: the
                for lot in sorted(written):  # newest of them first, up to its cents
                    if room > 0 and written[lot] > 0 and lot[0] == named.bill_period and (
                            begun is None or lot[1] >= begun):
                        owned.append((lot, min(room, written[lot])))
                        room -= written[lot]
                index, left, cuts[row.pk] = order.setdefault(key(row), len(order)), -row.amount_cents, []
                for lot, cents in reversed(owned):
                    if left > 0:
                        cuts[row.pk].append((lot, min(left, cents)))
                        taken.setdefault(lot, []).append((index, row.created_at))
                        written[lot], left = written[lot] - min(left, cents), left - min(left, cents)
            elif row.kind == 'refund' and not row.on_bill and by_pk[row.refund_of_id].on_bill:
                written[(by_pk[row.refund_of_id].bill_period, row.created_at)] += row.amount_cents
        mine = lambda lot: lot[0] in own and lot[1] >= since
        later = lambda lot, instant: [index for index, ended in taken.get(lot, ()) if instant < ended]
        rank = lambda lot, instant: (1, 0, lot) if mine(lot) else (0, max(later(lot, instant)), lot) if later(
            lot, instant) else (2, 0, lot)
        above = lambda lots, below: sum(max(c, 0) for lot, c in lots.items() if mine(lot)) - below
        tracked = lambda lots, below, kept: sum(max(c, 0) for c in lots.values()) - below + kept
        lots, spent_by, held, below, kept, spenders = collections.Counter(), {}, 0, 0, 0, []
        for index, row in enumerate(rows):
            if not row.on_bill:
                named = by_pk.get(row.refund_of_id if row.kind == 'refund' else row.reverses_id)
                if row.pk in mine_pks:
                    kept += row.amount_cents - min(row.amount_cents, max(0, -held))
                elif row.kind == 'refund' and named.on_bill:
                    lot, cents = (named.bill_period, row.created_at), row.amount_cents
                    if not mine(lot):
                        pay = min(below, cents)
                        below, cents = below - pay, cents - pay
                    lots[lot] += cents
                elif row.kind == 'refund':
                    spent = spent_by.pop(named.pk, {})
                    kept += spent.pop(None, 0)
                    below -= min(below, row.amount_cents - sum(spent.values()))
                    for lot, share in spent.items():
                        if not mine(lot):
                            pay = min(below, share)
                            below, share = below - pay, share - pay
                        lots[lot] += share
                elif row.reverses_id is not None:
                    take = -row.amount_cents
                    if not named.on_bill:
                        take = max(0, take - max(0, held - tracked(lots, below, kept)))
                    months = {named.bill_period} if named.on_bill else paid.get(key(named), set())
                    window = list(cuts.get(row.pk, ())) + [
                        (lot, take) for lot in sorted(lots, key=lambda lot: (not mine(lot), lot), reverse=True)
                        if lot[0] in months and lot[1] >= started.get(key(named), lot[1])]
                    for lot, most in window:
                        if take and lots[lot] > 0:
                            cut = min(take, most, lots[lot])
                            lots[lot], take = lots[lot] - cut, take - cut
                    below = min(below, max(0, above(lots, 0)))
                elif row.kind == 'document_charge':
                    method = models.BillableDocument.objects.get(encounter_id=row.encounter_id).method_at_upload
                    if method != 'prepaid':
                        spenders.append([row.pk, -row.amount_cents])
                elif row.kind in ('payment', 'bonus') and row.amount_cents > 0:
                    below -= min(below, row.amount_cents)
                held += row.amount_cents  # the balance as written, instant by instant
            if index + 1 < len(rows) and rows[index + 1].created_at == row.created_at:
                continue
            over = tracked(lots, below, kept) - max(0, held)
            ranks = {lot: rank(lot, row.created_at) for lot in lots}
            ordered = sorted(lots, key=ranks.get, reverse=True)
            ordered = [lot for lot in ordered if ranks[lot][0]] + [None] + [lot for lot in ordered if not ranks[lot][0]]
            for lot in ordered:
                if over <= 0:
                    break
                room = kept if lot is None else min(max(lots[lot], 0), above(lots, below)) if mine(lot) else max(
                    lots[lot], 0)
                piece = min(over, max(room, 0))
                over -= piece
                for spender in spenders:
                    share = min(piece, spender[1])
                    if share > 0:
                        spent_by.setdefault(spender[0], collections.Counter())[lot] += share
                        spender[1], piece = spender[1] - share, piece - share
                        if lot is None:
                            kept -= share
                        else:
                            lots[lot] -= share
                if piece > 0 and lot is None:
                    kept -= piece
                elif piece > 0 and mine(lot):
                    below += piece
                elif piece > 0:
                    lots[lot] -= piece
            spenders = []
        moved = collections.Counter()
        for lot, cents in lots.items():
            if mine(lot):
                moved[lot[0]] += cents
        return moved, below

    def split(self, account, documents):
        """Round 1 (INT-r1-0-0, INT-r1-1-1, INT-r1-1-3): a payment that leaves a bill owing less than the price of one of
        its charges - or nothing at all - then, one time in two, that charge's refund - split, its bill's part off the
        bill and the rest into the balance; or, the bill paid, all of it into the balance - then the payment's reversal,
        each act under its own oracles (the allocation's, the refund's, the reversal's)."""
        if self.closed_at is not None or account is None:
            return
        rows = list(Ledger.objects.filter(account_id=account.pk))
        refunded = {row.refund_of_id for row in rows if row.kind == 'refund'}
        owed = self.owed_by_rows(account)
        charges = by_document([row for row in rows if row.kind == 'document_charge' and row.on_bill
                               and row.pk not in refunded and owed[row.bill_period] < -100], documents)
        if not charges:
            return
        charge = self.rng.choice(charges)
        period, price = charge.bill_period, -charge.amount_cents
        left = self.rng.choice([0] + [cents for cents in (100, 300, 700) if cents < min(price, -owed[period])])
        balance = sum(row.amount_cents for row in rows if not row.on_bill)
        before = sum(-total for other, total in owed.items() if total < 0 and (
            self.pause_day(account, other), other) < (self.pause_day(account, period), period))
        amount = max(0, -balance) + before + (-owed[period] - left)  # the credit, the bills first, then all but left
        payment = billing.record_payment(account, amount_cents=amount, paid_by='check', reference='Check 78',
                                         received_on=timezone.now().date(), **self.acts())
        self.cents['paid'] += amount
        self.payments.append(payment)
        self.repaid[payment.pk] = min(amount, max(0, -balance))  # the credit it repaid (round 2, INT-r2-1-1)
        self.assertEqual(self.owed_by_rows(account)[period], -left, 'SPLIT: the payment leaves the bill owing left')
        if self.rng.random() < 0.5:
            refund = billing.refund_document(account, entry=charge, reason='review_failed', **self.acts())
            self.cents['refunded'] += price
            self.assertEqual([(part.amount_cents, part.bill_period) for part in refund.parts],
                             [(left, period), (price - left, None)] if left else [(price, None)],
                             'SPLIT: the refund is split (or, the bill paid, all of it into the balance)')
            self.seen['split refund' if left else 'refund of a paid bill into the balance'] += 1
        self.reverse(account, entry=payment)

    def close(self):
        """R4-20's practice: closed once, in the second half of the sequences allowed to."""
        if self.closed_at is not None or not self.may_close or self.steps_done < STEPS // 2:
            return
        disposal.close(self.ws.pk, by='Synthetic Operator', reason='Synthetic: the practice asked to close.')
        self.closed_at = models.Workspace.objects.get(pk=self.ws.pk).closed_at
        self.seen['closed'] += 1

    def refused_closed(self, act):
        """A closed practice's act R4-20 still refuses: 'closed', writing nothing."""
        before = (Ledger.objects.count(), models.FundsRequest.objects.count())
        with self.assertRaises(billing.ActRefused) as refused:
            act()
        self.assertEqual((refused.exception.code, (Ledger.objects.count(), models.FundsRequest.objects.count())),
                         ('closed', before), 'CLOSED ORACLE: a closed practice\'s act was not refused')
        self.seen['closed: act refused'] += 1

    def step(self, act, documents):
        if act == 'clock':
            return self.clock()
        if act == 'close':
            return self.close()
        if act == 'reverse':
            account = billing.account_for(self.ws)
            return self.reverse(account) if account is not None else None
        if act == 'split':
            return self.split(billing.account_for(self.ws), documents)
        if act == 'method' and self.stay_monthly:
            self.seen['stayed monthly'] += 1
            return
        if act in ('bonus', 'pay', 'pay_owed') and self.stay_monthly:  # its bills are left to come due, close, pause
            self.seen['never paid'] += 1
            return
        owing = sum(1 for total in self.owed_by_rows(billing.account_for(self.ws)).values() if total < 0)
        if act in ('bonus', 'pay') and self.thrifty and not (act == 'pay' and owing >= 2 and self.pay_when_owing) \
                and self.rng.random() < 0.75:
            self.seen['thrift'] += 1  # a thrifty sequence: three in four of its money acts never happen
            return
        if act == 'upload':
            return self.upload(documents)
        if act == 'pay':
            return self.pay()
        if act == 'pay_owed':  # what it owes, whatever the sequence's thrift (a payment across bills; a closed one's)
            return self.pay(everything=True)
        rng = self.rng
        account = billing.account_for(self.ws, create=billing.enabled())
        pick = lambda states: [enc for enc in documents if (self.latest(enc) and self.latest(enc).state in states)]
        if act in ('done', 'fail', 'stop'):
            candidates = pick((Round.QUEUED, Round.RUNNING))
            if candidates:
                self.ended(rng.choice(candidates), {'done': Round.DONE, 'fail': Round.FAILED,
                                                    'stop': Round.CANCELLED}[act])
        elif act in ('retry', 'resume', 'answers'):
            candidates = pick({'retry': (Round.FAILED,), 'resume': (Round.CANCELLED,), 'answers': (Round.DONE,)}[act])
            if candidates and self.closed_at is not None:  # the coding path refuses a closed practice's restart
                self.seen['closed: nothing started'] += 1
            elif candidates:
                enc = rng.choice(candidates)
                round_ = self.latest(enc)
                if act == 'resume':
                    make = lambda: Round.objects.filter(pk=round_.pk).update(state=Round.QUEUED, finished_at=None)
                else:
                    make = lambda: Round.objects.create(encounter=enc, revision=enc.current_revision, context={},
                                                        number=round_.number + 1, trigger=Round.RETRY)
                self.restart(enc, make)
        elif act == 'destroy':
            # a misfiled document destroyed by the ruled act - never while a round of it is queued or running, which
            # the disposal refuses (refutation BC-r2-3-2): its rounds and jobs deleted, its billing and audit rows kept
            candidates = pick((Round.DONE, Round.FAILED, Round.CANCELLED))
            if candidates and self.closed_at is None:
                enc = rng.choice(candidates)
                disposal.destroy(disposal.document_scope(enc.pk))
                self.destroyed.add(enc.pk)
                self.seen['destroyed'] += 1
        elif account is None:
            return
        elif act == 'bonus':
            amount = rng.choice(billing.BONUS_AMOUNTS)
            give = lambda: billing.give_bonus(account, amount_cents=amount, reason='goodwill', note='', **self.acts())
            if self.closed_at is not None:
                return self.refused_closed(give)
            self.bonuses.append(give())
            self.cents['bonus'] += amount
        elif act == 'refund':
            refunded = set(Ledger.objects.filter(kind='refund').values_list('refund_of_id', flat=True))
            charges = by_document([row for row in Ledger.objects.filter(kind='document_charge') if row.pk not in refunded],
                                  documents)
            if charges:
                charge = rng.choice(charges)
                refund = lambda: billing.refund_document(account, entry=charge, reason='review_failed', **self.acts())
                if self.closed_at is not None and not charge.created_at > self.closed_at:
                    return self.refused_closed(refund)  # R4-20: only a charge written after the close
                refund()
                self.cents['refunded'] += -charge.amount_cents
                if self.closed_at is not None:
                    self.seen['closed: refund of a later charge'] += 1
        elif act == 'method':
            change = lambda: billing.change_method(account, method='monthly' if account.method == 'prepaid'
                                                   else 'prepaid', by=self.owner)
            if self.closed_at is not None:
                return self.refused_closed(change)
            change()
        elif act == 'limit':  # raised only: a lowered limit is the one way an admitted credit can exceed it
            current = billing.figures(account).credit_limit_cents
            limit = lambda: billing.set_credit_limit(account, limit_cents=current + rng.choice((0, 800)),
                                                     reason='payment_history', **self.acts())
            if self.closed_at is not None:
                return self.refused_closed(limit)
            limit()

    def check(self, documents):
        rows = list(Ledger.objects.all())
        account = billing.account_for(self.ws)
        if account is None:
            self.assertEqual(rows, [])
            return
        current = billing.figures(account)
        self.assertEqual(current.balance_cents, sum(row.amount_cents for row in rows if not row.on_bill))
        self.assertEqual(current.paid_total_cents, sum(row.amount_cents for row in rows if row.kind == 'payment'))
        self.assertEqual(current.held_cents, sum(self.held_now(account).values()))
        self.assertEqual(current.credit_limit_cents, self.limit(account, rows))
        bills = {bill.period: bill for bill in billing.bills(account, limit=1000)}
        price_of = {row.pk: -row.amount_cents for row in rows if row.kind == 'document_charge'}
        for period in {row.bill_period for row in rows if row.on_bill}:
            billed = [row for row in rows if row.on_bill and row.bill_period == period]
            asked = -sum(row.amount_cents for row in billed if row.kind in ('document_charge', 'refund'))
            paid = sum(row.amount_cents for row in billed if row.kind == 'payment')
            self.assertGreaterEqual(asked, 0)
            self.assertLessEqual(paid, asked, f'the bill of {period} is paid beyond what it asks')
            # the bill's own figures: its documents at their stored prices (a refund split off it included), and
            # what it still owes (refutation BC-r1-0-4)
            kept = [row for row in billed if row.kind == 'document_charge']
            refunded = [row for row in billed if row.kind == 'refund']
            bill = bills[period]
            stored = sum(price_of[row.pk] for row in kept) - sum(price_of[row.refund_of_id] for row in refunded)
            self.assertEqual((bill.documents, bill.amount_cents, bill.amount_cents - bill.paid_cents),
                             (len(kept) - len(refunded), stored, asked - paid))
            # what it shows paid is never below nothing nor beyond what it asks (round 1, INT-r1-0-0: a reversal after
            # a split refund had left a bill of no document 'paid' -$4.00 and owing $4.00)
            self.assertTrue(0 <= bill.paid_cents <= bill.amount_cents,
                            f'BILL ORACLE: the bill of {period} shows {bill.paid_cents} paid of {bill.amount_cents}')
        billable = set(models.BillableDocument.objects.values_list('encounter_id', flat=True))
        for enc in documents:
            mine = [row for row in rows if row.encounter_id == enc.pk]
            charges = [row for row in mine if row.kind == 'document_charge']
            self.assertLessEqual(len(charges), 1)
            if enc.pk not in billable:
                self.assertEqual(mine, [])
            if charges and charges[0].round_number is not None:  # a destroyed document's: no round after it
                # a resumed round keeps its number: its stop's row and its charge share it; no row comes after it
                later = [row for row in mine if row.kind == 'not_charged' and row.round_number > charges[0].round_number]
                self.assertEqual(later, [])
        for charge in (row for row in rows if row.kind == 'document_charge'):
            self.assertIn(sum(row.amount_cents for row in rows if row.refund_of_id == charge.pk),
                          (0, -charge.amount_cents))  # refunded once, in full, or not at all
        # A CENT ORACLE (R4-19, R4-20): the money the sequence's own acts moved, recounted against the rows - every
        # payment and bonus at the amount it asked, every refund at its charge's price, every reversal at its act's
        # whole - and the ledger's sum is exactly that less what the charges took: no cent made or lost
        by_rows, reversing = collections.Counter(), collections.defaultdict(list)
        for row in rows:
            if row.reverses_id is not None:
                by_rows['reversed'] -= row.amount_cents
                reversed_row = next(other for other in rows if other.pk == row.reverses_id)
                # of the part's own practice and kind, on the part's own bill or in the balance (round 1, INT-r1-0-0:
                # a part is taken back from where its money now is, in one row or two)
                self.assertEqual((reversed_row.account_id, reversed_row.kind), (row.account_id, row.kind),
                                 'CENT ORACLE: a reversal row names a part of another practice or kind')
                self.assertTrue(row.amount_cents < 0 and (not row.on_bill or (
                    reversed_row.on_bill and row.bill_period == reversed_row.bill_period)),
                    'CENT ORACLE: a reversal row is neither on its part\'s bill nor in the balance')
                reversing[row.reverses_id].append(row)
            elif row.kind in ('payment', 'bonus', 'refund'):
                by_rows[{'payment': 'paid', 'bonus': 'bonus', 'refund': 'refunded'}[row.kind]] += row.amount_cents
        self.assertEqual({key: by_rows[key] for key in ('paid', 'bonus', 'refunded', 'reversed')},
                         {key: self.cents[key] for key in ('paid', 'bonus', 'refunded', 'reversed')},
                         'CENT ORACLE: the rows moved money the acts never asked for')
        charged = sum(row.amount_cents for row in rows if row.kind == 'document_charge')
        self.assertEqual(sum(row.amount_cents for row in rows),
                         self.cents['paid'] + self.cents['bonus'] + self.cents['refunded'] - self.cents['reversed']
                         + charged, 'CENT ORACLE: the ledger does not add up')
        for part_pk, found in reversing.items():  # each part taken back whole, at most one row a place
            part = next(other for other in rows if other.pk == part_pk)
            self.assertEqual(sum(row.amount_cents for row in found), -part.amount_cents,
                             'CENT ORACLE: a part is not taken back whole')
            self.assertEqual(len({row.on_bill for row in found}), len(found), 'CENT ORACLE: two rows of one place')
        for act in self.payments:  # a payment is reversed whole or not at all
            parts = list(act.parts)
            reversed_parts = [part for part in parts if any(row.reverses_id == part.pk for row in rows)]
            self.assertIn(len(reversed_parts), (0, len(parts)), 'REVERSAL ORACLE: a payment reversed in part')
        self.judge_endings()
        # the bills in order, and each one's state from the rows and the dates (refutation BC-r3-3-2)
        moment, owed = timezone.now(), self.owed_by_rows(account)
        answered = billing.bills(account, limit=1000)
        self.assertEqual([bill.period for bill in answered], sorted(owed, reverse=True),
                         'ORDER ORACLE: the bills, newest first')
        for bill in answered:
            total, pause = owed[bill.period], self.pause_day(account, bill.period)
            expected = ('open' if moment < closes_at(bill.period) else 'paid' if total >= 0
                        else 'overdue' if moment.date() >= pause else 'due')
            self.assertEqual((bill.state, bill.pauses_on), (expected, pause), f'BILL STATE ORACLE: {bill.period}')
            self.seen[('bill', bill.state)] += 1
            if pause != pauses_on(bill.period):
                self.seen['a pause day a reversal moved'] += 1
        if sum(1 for period, total in owed.items() if total < 0 and closes_at(period) <= moment) >= 2:
            self.seen['two closed bills owing'] += 1

    def final(self, documents):
        with override_settings(BILLING='record'):
            billing.sweep()
        self.judge_endings()  # the rows the sweep wrote for rounds whose settle never ran (billing off)
        rows = list(Ledger.objects.all())
        for row in rows:  # what the sequences reached, so a sequence that reaches nothing cannot pass for one that held
            self.seen[(row.kind, row.on_bill)] += 1
        self.seen['unbillable'] += len(documents) - models.BillableDocument.objects.count()
        billable = set(models.BillableDocument.objects.values_list('encounter_id', flat=True))
        for enc in documents:
            if enc.pk not in billable:
                continue
            rounds = list(Round.objects.filter(encounter=enc).order_by('number'))
            done = next((round_.number for round_ in rounds if round_.state == Round.DONE), None)
            # destroyed after a round of it was written done: its rounds are gone, its charge owed all the same
            traced = enc.pk in self.destroyed and enc.pk in self.done_docs
            charges = [row for row in rows if row.encounter_id == enc.pk and row.kind == 'document_charge']
            self.assertEqual(len(charges), 1 if (done or traced) else 0)
            if charges and charges[0].round_number is None:  # charged after its destruction, from its audit row
                self.seen['charged from the trace'] += 1
            if charges and (enc.pk, charges[0].round_number) in self.stopped:  # a Stop, a Resume, then done
                self.seen['stopped then charged'] += 1
            for round_ in rounds:
                if round_.state in (Round.FAILED, Round.CANCELLED) and (done is None or round_.number < done):
                    reasons = [row.reason for row in rows if row.encounter_id == enc.pk and row.kind == 'not_charged'
                               and row.round_number == round_.number]
                    if round_.state == Round.CANCELLED:  # one row: its first end's (a stop, or an interruption)
                        self.assertEqual(len(reasons), 1, reasons)
                    else:  # its failure's row, beside its first end's when it was resumed (refutation BC-r1-2-5)
                        self.assertEqual((reasons.count('failed'), len(reasons) <= 2), (1, True), reasons)
        if models.MonthlyBill.objects.exists():
            self.seen['bill closed'] += 1
        moment = billing.bill_period(timezone.now())
        self.seen['months crossed'] += moment.year * 12 + moment.month - (START.year * 12 + START.month)

    def test_every_sequence_keeps_the_invariants(self):
        self.seen = collections.Counter()
        with mock.patch('django.utils.timezone.now', new=self.now):
            for seed in range(SEQUENCES + SPLIT_SEQUENCES):
                with self.subTest(seed=seed):
                    self.rng = random.Random(seed)
                    self.offset, self.began = timedelta(0), REAL_NOW()
                    self.stopped, self.judged = set(), set()  # (encounter, round) a member stopped; rows judged
                    self.destroyed, self.done_docs = set(), set()  # documents destroyed; documents with a done round
                    # R4-19 and R4-20: the acts a reversal may name, the money the acts moved, the close
                    self.payments, self.bonuses, self.cents = [], [], collections.Counter()
                    self.reopened = {}  # {period: when a reversal last made it owe again after it was paid}
                    self.repaid = {}  # {a payment's first row: the credit it repaid, from the rows before it}
                    self.closed_at, self.may_close, self.steps_done = None, self.rng.random() < 0.5, 0
                    try:
                        with transaction.atomic():
                            documents, mode = [], self.rng.choice(('record', 'enforce', 'enforce'))
                            self.thrifty, self.stay_monthly = self.rng.random() < 0.5, False
                            self.pay_when_owing = self.rng.random() < 0.5
                            # half start on a monthly bill, nothing paid yet - and every 'split' sequence, which
                            # needs bills: it stays monthly and only 'split' pays, so its bills owe and close before a
                            # part payment of one is reversed (none of the 40 reverses a part payment of a bill still
                            # owing on or past its pause day: round 1's R1, round 2's INT-r2-2-2 - the unit tests hold
                            # that day, test_billing_reversal.ReopenedBillTests)
                            if self.rng.random() < 0.5 or seed >= SEQUENCES:
                                self.thrifty, self.stay_monthly = True, self.rng.random() < 0.5 or seed >= SEQUENCES
                                billing.change_method(billing.account_for(self.ws, create=True), method='monthly',
                                                      by=self.owner)
                                self.seen['started monthly'] += 1
                                mode = 'enforce'
                            for _ in range(STEPS):
                                act = self.rng.choice(ACTS if seed < SEQUENCES else SPLIT_ACTS)
                                self.steps_done += 1
                                if act == 'mode':
                                    mode = self.rng.choice(('off', 'record', 'enforce', 'enforce'))
                                    continue
                                with override_settings(BILLING=mode):
                                    self.step(act, documents)
                                    self.check(documents)
                            self.final(documents)
                            raise _Rolled  # each sequence starts from the same practice
                    except _Rolled:
                        pass
        reached = {'upload refused', 'restart refused', 'unbillable', ('document_charge', False),
                   ('document_charge', True), ('not_charged', False), ('payment', True), ('payment', False),
                   ('refund', False), ('bonus', False), ('method_changed', False), ('credit_limit_changed', False),
                   ('ended', 'stopped'), ('ended', 'interrupted'), 'stopped then charged', 'destroyed',
                   'charged from the trace',
                   # round 3 (refutation BC-r3-3-2): the clock, the bills it closes, and what they pause
                   'clock', 'bill closed', ('upload refused', 'bill_overdue'), 'payment across two bills',
                   ('bill', 'due'), ('bill', 'overdue'), ('bill', 'paid'), 'two closed bills owing',
                   # release 4's lane INT (R4-19, R4-20): reversals of both kinds, a bill one reopened and a pause day
                   # it moved, the close and each of a closed practice's arms
                   ('reversal', 'payment'), ('reversal', 'bonus'), 'reversal reopened a bill',
                   'reversal reopened a paid bill',
                   'a pause day a reversal moved', 'closed', 'closed: nothing started', 'closed: act refused',
                   'closed: payment refused', 'closed: payment recorded', 'closed: reversal',
                   # round 1 of the integration's refutation: a split refund's reversal taking a part on a bill back
                   # from the balance (INT-r1-0-0), and a bill a reversal reopened before its pause day (INT-r1-1-3)
                   'split refund', 'refund of a paid bill into the balance', 'reversal taken back from the balance',
                   'reversal reopened a bill before its pause day'}
        self.assertEqual({key for key in reached if not self.seen[key]}, set(), dict(self.seen))
