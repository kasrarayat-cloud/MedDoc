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
  owed, oldest first, up to what each owes, the rest into the balance as one row;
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
BC-r2-3-0). Each assertion of round 3's oracles names its oracle, so a red run says which one caught it. Synthetic
data only."""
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
                          'refund', 'method', 'limit', 'mode', 'destroy') + ('clock',) * 3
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

    def overdue_by_rows(self, account):
        """Whether a closed bill still owes on or after its pause day (R4-4), from the rows and the dates - never
        billing's figures (refutation BC-r3-3-2: the overdue oracle had been billing's own answer)."""
        moment = timezone.now()
        current = date(moment.year, moment.month, 1)
        return any(period < current and total < 0 and moment.date() >= pauses_on(period)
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

    def pay(self):
        account = billing.account_for(self.ws, create=billing.enabled())
        if account is None:
            return
        amount = self.rng.choice((100, 800, 1500, 4000))
        balance = sum(Ledger.objects.filter(account_id=account.pk, on_bill=False).values_list('amount_cents', flat=True))
        owed = self.owed_by_rows(account)
        repay, expected = min(amount, max(0, -balance)), []
        left = amount - repay
        for period in sorted(period for period, total in owed.items() if total < 0):
            if not left:
                break
            take = min(left, -owed[period])
            expected.append((take, period))
            left -= take
        if repay + left:
            expected.append((repay + left, None))
        payment = billing.record_payment(account, amount_cents=amount, paid_by='check', reference='Check 77',
                                         received_on=timezone.now().date(), **self.acts())
        self.assertEqual([(part.amount_cents, part.bill_period) for part in payment.parts], expected,
                         'ALLOCATION ORACLE: the credit first, then the bills oldest first, the rest the balance')
        if len({part.bill_period for part in payment.parts if part.on_bill}) > 1:
            self.seen['payment across two bills'] += 1

    def clock(self):
        """The clock moves on - by 1 to 47 hours and 0 to 17 days, or (one time in three, a bill owing whose pause day
        is ahead) to the first moments of that pause day - then the worker's tick sweeps at the new moment."""
        moment = timezone.now()
        waiting = sorted(pauses_on(period) for period, total in
                         self.owed_by_rows(billing.account_for(self.ws)).items()
                         if total < 0 and closes_at(period) <= moment and pauses_on(period) > moment.date())
        if waiting and self.rng.random() < 0.34:
            target = datetime.combine(waiting[0], datetime.min.time(), tzinfo=UTC)
            self.offset += target - moment + timedelta(minutes=self.rng.randrange(1, 300))
            self.seen['clock to a pause day'] += 1
        else:
            self.offset += timedelta(hours=self.rng.randrange(1, 48), days=self.rng.choice((0, 2, 6, 11, 17)))
        self.seen['clock'] += 1
        if billing.enabled():
            billing.sweep()

    def step(self, act, documents):
        if act == 'clock':
            return self.clock()
        if act == 'method' and self.stay_monthly:
            self.seen['stayed monthly'] += 1
            return
        if act in ('bonus', 'pay') and self.stay_monthly:  # its bills are left to come due, close and pause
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
            if candidates:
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
            if candidates:
                enc = rng.choice(candidates)
                disposal.destroy(disposal.document_scope(enc.pk))
                self.destroyed.add(enc.pk)
                self.seen['destroyed'] += 1
        elif account is None:
            return
        elif act == 'bonus':
            billing.give_bonus(account, amount_cents=rng.choice(billing.BONUS_AMOUNTS), reason='goodwill', note='',
                               **self.acts())
        elif act == 'refund':
            refunded = set(Ledger.objects.filter(kind='refund').values_list('refund_of_id', flat=True))
            charges = [row for row in Ledger.objects.filter(kind='document_charge') if row.pk not in refunded]
            if charges:
                billing.refund_document(account, entry=rng.choice(charges), reason='review_failed', **self.acts())
        elif act == 'method':
            billing.change_method(account, method='monthly' if account.method == 'prepaid' else 'prepaid',
                                  by=self.owner)
        elif act == 'limit':  # raised only: a lowered limit is the one way an admitted credit can exceed it
            current = billing.figures(account).credit_limit_cents
            billing.set_credit_limit(account, limit_cents=current + rng.choice((0, 800)),
                                     reason='payment_history', **self.acts())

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
        self.judge_endings()
        # the bills in order, and each one's state from the rows and the dates (refutation BC-r3-3-2)
        moment, owed = timezone.now(), self.owed_by_rows(account)
        answered = billing.bills(account, limit=1000)
        self.assertEqual([bill.period for bill in answered], sorted(owed, reverse=True),
                         'ORDER ORACLE: the bills, newest first')
        for bill in answered:
            total = owed[bill.period]
            expected = ('open' if moment < closes_at(bill.period) else 'paid' if total >= 0
                        else 'overdue' if moment.date() >= pauses_on(bill.period) else 'due')
            self.assertEqual(bill.state, expected, f'BILL STATE ORACLE: {bill.period}')
            self.seen[('bill', bill.state)] += 1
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
            for seed in range(SEQUENCES):
                with self.subTest(seed=seed):
                    self.rng = random.Random(seed)
                    self.offset, self.began = timedelta(0), REAL_NOW()
                    self.stopped, self.judged = set(), set()  # (encounter, round) a member stopped; rows judged
                    self.destroyed, self.done_docs = set(), set()  # documents destroyed; documents with a done round
                    try:
                        with transaction.atomic():
                            documents, mode = [], self.rng.choice(('record', 'enforce', 'enforce'))
                            self.thrifty, self.stay_monthly = self.rng.random() < 0.5, False
                            self.pay_when_owing = self.rng.random() < 0.5
                            if self.rng.random() < 0.5:  # half start on a monthly bill, nothing paid yet
                                self.thrifty, self.stay_monthly = True, self.rng.random() < 0.5
                                billing.change_method(billing.account_for(self.ws, create=True), method='monthly',
                                                      by=self.owner)
                                self.seen['started monthly'] += 1
                                mode = 'enforce'
                            for _ in range(STEPS):
                                act = self.rng.choice(ACTS)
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
                   ('bill', 'due'), ('bill', 'overdue'), ('bill', 'paid'), 'two closed bills owing'}
        self.assertEqual({key for key in reached if not self.seen[key]}, set(), dict(self.seen))
