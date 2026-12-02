"""Release 4, lane INT (the lead's R4-19 and R4-20, recorded in the rulings at 8a0d4d644; CONTRACT P2 as amended
2026-12-01): an operator's reversal of one recorded payment or one bonus, and a closed practice's money - on
studio.billing's real tables, each rule beside its control.

R4-19 (with the owner's D509 additions): a reversal writes correcting rows, the exact inverse of the act (a bill it paid
owes again, credit it repaid is in use again, a bonus is taken back even if spent); reasons entered_in_error (either)
and returned_unpaid (a payment); at most once, never a reversal, never a charge, a refund or any other row, only the
whole act; the credit tier counts payments net of their reversals; one audit event an act; a bill a reversal reopens
pauses uploads no sooner than the reversal's date plus 15 days (its due day unchanged), while a prepaid practice whose
money a reversal takes pauses for funds at once; the reverse form's preview is what the act then does.

R4-20: a closed practice's payment is recorded up to what it still owes and refused 'closed' above it; a charge written
after its close is refundable and an earlier one is not; its payments and bonuses are reversible; every other act stays
refused; an act on a practice already closed takes no practice or encounter row lock.

Synthetic data only; nothing is sent."""
from __future__ import annotations

import html
import io
import json
import os
import re
import tempfile
import threading
import uuid
from datetime import date
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.core.management import call_command
from django.db import IntegrityError, connection, transaction
from django.db.models.signals import post_save
from django.test import Client, TestCase, TransactionTestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from studio import billing, billing_api, billing_console, console, disposal, models, record_bundle, request_meta
from tests.support import coding as f
from tests.support import operator as ops
from tests.support import rounds as r
from tests.test_billing_core import BillingCase, at, now_at
from tests.test_billing_races import Held, lock_waits, started
from tests.test_frontend import PLAIN_STATIC

Round = models.CodingRound
Ledger = models.LedgerEntry
OCTOBER, NOVEMBER, DECEMBER = date(2026, 10, 1), date(2026, 11, 1), date(2026, 12, 1)


def parts_of(entry):
    """(kind, amount, on_bill, bill_period, the row it reverses) of every row of an act, as its writer answered them."""
    return [(row.kind, row.amount_cents, row.on_bill, row.bill_period, row.reverses_id) for row in entry.parts]


def when(month, day, hour=9, minute=0, year=2026):
    """A moment for ReversalCase.played's steps (UTC)."""
    return year, month, day, hour, minute


class ReversalCase(BillingCase):
    def reverse(self, entry, reason='entered_in_error', **kwargs):
        writer = billing.reverse_payment if entry.kind == billing.PAYMENT else billing.reverse_bonus
        given = {**self.acts(), **kwargs}
        return writer(self.account(), entry=entry, reason=reason, **given)

    def snapshot(self, now=None):
        """The figures a reversal must give back exactly: the balance, the hold, the credit in use, what is available,
        the pause and the bills still owed (each period, what it asks, what is paid and its pause day)."""
        current = self.figs(now=now)
        owed = [(bill.period, bill.amount_cents, bill.paid_cents, bill.pauses_on)
                for bill in billing.bills(self.account(), now=now) if bill.paid_cents < bill.amount_cents]
        return (current.balance_cents, current.held_cents, current.credit_used_cents, current.available_cents,
                current.paused, owed)

    def events(self, event):
        return list(models.AuditEvent.objects.filter(event=event).order_by('created_at', 'pk'))

    def written(self):
        return (Ledger.objects.count(), models.AuditEvent.objects.filter(event__startswith='billing.').count())

    def practice(self, name, *, monthly=True):
        """A new practice for one run (its owner and a reviewer) - pay as you go from 1 October unless ``monthly`` is
        False: a case and its control side by side."""
        self.ws = f.workspace(name)
        self.owner = f.member(self.ws, role=models.Membership.OWNER)
        self.reviewer = f.member(self.ws)
        if monthly:
            with now_at(2026, 10, 1, 9):
                self.monthly()

    def owes(self, *moment):
        """Money only, at ``moment``: each bill's period, what it still owes, its state and its pause day; the balance,
        the credit in use, what is owed and the pause - never a bill's document count (round 1's R2: a bill whose
        document's refund went into the balance keeps listing it)."""
        with now_at(*moment):
            current = self.figs()
            return ([(bill.period, bill.amount_cents - bill.paid_cents, bill.state, bill.pauses_on)
                     for bill in billing.bills(self.account())], current.balance_cents, current.credit_used_cents,
                    billing.owed_cents(self.account()), current.paused)

    def monthly_with_october_owed(self):
        """A practice that used $8 of credit before it switched to pay as you go, and whose October bill ($8) closed
        unpaid on 1 November (its due day 15 November, its pause day 30 November)."""
        with now_at(2026, 10, 5, 9):
            self.end(self.upload(), Round.DONE)  # prepaid: from the balance, which goes below zero
            self.monthly()
        with now_at(2026, 10, 10, 9):
            self.end(self.upload(), Round.DONE)  # pay as you go: on October's bill
        with now_at(2026, 11, 1, 0, 1):
            self.assertEqual(billing.sweep()['bills_closed'], 1)

    def played(self, name, steps, *, drop=(), monthly=True, at=((2026, 12, 31, 0, 2),)):
        """Round 3 of the integration's refutation: one scripted practice, for a case and its control. ``steps`` are
        (moment, act, name, cents): 'charge' (a document uploaded and charged), 'pay' and 'bonus', 'refund' (of a
        charge, by its name), 'reverse' (a payment or a bonus, by its name, with its kind's last reason), 'sweep',
        'monthly' and 'prepaid'; the acts named in ``drop`` and their reversals are left out - the same practice with
        them never recorded. Each reversal's preview is checked against what the act leaves. Answers ({name: its
        reversal's rows as (kind, cents, on its bill, the bill's month)}, [(owes(), an upload admitted) at each of
        ``at``, that moment's sweep run first])."""
        self.practice(name, monthly=monthly)
        acts, back, ends = {}, {}, []
        for moment, act, label, cents in steps:
            if label in drop:
                continue
            with now_at(*moment):
                if act == 'charge':
                    enc = self.upload()
                    self.end(enc, Round.DONE)
                    acts[label] = Ledger.objects.get(kind=billing.DOCUMENT_CHARGE, encounter=enc)
                elif act == 'pay':
                    acts[label] = self.pay(cents, reference=f'Check {label} 1')
                elif act == 'bonus':
                    acts[label] = self.bonus(cents)
                elif act == 'refund':
                    billing.refund_document(self.account(), entry=acts[label], reason='review_failed', **self.acts())
                elif act == 'reverse':
                    preview = billing.reversal(self.account(), acts[label])
                    reversal = self.reverse(acts[label], reason=billing.REVERSIBLE[acts[label].kind][-1])
                    back[label] = [row[:4] for row in parts_of(reversal)]
                    self.assertEqual(preview.after, self.figs(), label)
                elif act == 'sweep':
                    billing.sweep()
                else:
                    billing.change_method(self.account(), method=act, by=self.owner)
        for moment in at:
            with now_at(*moment):
                billing.sweep()
                try:
                    admitted = bool(billing.check_upload(self.membership()))
                except billing.Refused:
                    admitted = False
            ends.append((self.owes(*moment), admitted))
        return back, ends


# --- R4-19: what a reversal writes ------------------------------------------------------------------------------------

class ReversalTests(ReversalCase):
    def test_a_payment_in_parts_is_reversed_whole_its_exact_inverse(self):
        self.monthly_with_october_owed()
        with now_at(2026, 11, 10, 9):
            before = self.snapshot()
            payment = self.pay(4000)  # the credit first, then October's bill, the rest into the balance
            self.assertEqual([(part.amount_cents, part.bill_period) for part in payment.parts],
                             [(800, OCTOBER), (3200, None)])
            self.assertEqual((self.figs().balance_cents, self.figs().paid_total_cents), (2400, 4000))
        with now_at(2026, 11, 12, 9):
            # named by its second part: the whole payment is reversed, part by part, in the order it was written
            reversal = self.reverse(payment.parts[1], reason='returned_unpaid')
            after = self.snapshot()
        self.assertEqual(parts_of(reversal), [
            (billing.PAYMENT, -800, True, OCTOBER, payment.parts[0].pk),
            (billing.PAYMENT, -3200, False, None, payment.parts[1].pk)])
        # October was paid before it: its part reopens it (D509 9's mark); the balance's part reopens nothing
        self.assertEqual([row.reopens for row in reversal.parts], [True, False])
        self.assertEqual({(row.reason, row.requested_by, row.actor_id) for row in reversal.parts},
                         {('returned_unpaid', 'Dr Synthetic, by phone', self.operator.pk)})
        self.assertFalse(reversal.replayed)
        # the exact inverse: October owes its $8 again (its own due and pause days), the $8 of credit is in use again,
        # and nothing was ever paid
        self.assertEqual(after, before)
        self.assertEqual(after[5], [(OCTOBER, 800, 0, date(2026, 11, 30))])
        self.assertEqual((after[0], after[2], self.figs().paid_total_cents), (-800, 800, 0))
        # no row was edited or deleted: the payment's rows are as written, the reversal's are new ones
        self.assertEqual(sorted(Ledger.objects.filter(kind=billing.PAYMENT).values_list('amount_cents', flat=True)),
                         [-3200, -800, 800, 3200])

    def test_a_bonus_is_taken_back_even_if_spent_and_a_prepaid_practice_pauses_for_funds_at_once(self):
        bonus = self.bonus(1600, reason='welcome')
        for _ in range(2):
            self.end(self.upload(), Round.DONE)  # the bonus spent
        self.assertEqual((self.figs().balance_cents, self.figs().paused), (0, None))
        reversal = self.reverse(bonus)
        self.assertEqual(parts_of(reversal), [(billing.BONUS, -1600, False, None, bonus.pk)])
        current = self.figs()
        # below zero, into credit, as any charge can take it - and the money is not there: paused for funds now, no
        # grace (D509, 9's parenthesis)
        self.assertEqual((current.balance_cents, current.credit_used_cents, current.available_cents, current.paused),
                         (-1600, 1600, 0, billing.NO_FUNDS))
        with self.assertRaises(billing.Refused) as refused:
            billing.check_upload(self.membership())
        self.assertEqual(refused.exception.code, billing.NO_FUNDS)

    def test_a_reversal_is_offered_and_accepted_only_on_a_payment_or_bonus_never_reversed(self):
        payment, bonus = self.pay(4000), self.bonus(800)
        enc = self.upload()
        self.end(enc, Round.DONE)
        charge = Ledger.objects.get(kind=billing.DOCUMENT_CHARGE)
        refund = billing.refund_document(self.account(), entry=charge, reason='review_failed', **self.acts())
        failed = self.upload()
        self.end(failed, Round.FAILED)
        not_charged = Ledger.objects.get(kind=billing.NOT_CHARGED)
        billing.set_credit_limit(self.account(), limit_cents=4000, reason='practice_asked', **self.acts())
        request = billing.request_funds(self.account(), amount_cents=800, by=self.owner, client_key=uuid.uuid4())
        other_ws = f.workspace('Synthetic other practice')
        other = billing.record_payment(billing.account_for(other_ws, create=True), amount_cents=800, paid_by='check',
                                       reference='Check 9', received_on=timezone.now().date(), **self.acts())
        rows = {'a charge': charge, 'a refund': refund, 'a not-charged row': not_charged,
                'a credit limit change': Ledger.objects.get(kind=billing.CREDIT_LIMIT_CHANGED),
                'a funds request': Ledger.objects.get(funds_request=request), "another practice's payment": other,
                'no row at all': uuid.uuid4(), 'a bonus, by the payment form': bonus}
        before = self.written()
        for label, row in rows.items():
            with self.subTest(label), self.assertRaises(billing.ActRefused) as refused:
                billing.reverse_payment(self.account(), entry=row, reason='entered_in_error', **self.acts())
            self.assertEqual(refused.exception.code, 'not_reversible')
            if row is not bonus:  # a bonus is reversible, by its own form
                self.assertIsNone(billing.reversal(self.account(), row))
        with self.assertRaises(billing.ActRefused) as refused:  # a payment, by the bonus form
            billing.reverse_bonus(self.account(), entry=payment, reason='entered_in_error', **self.acts())
        self.assertEqual(refused.exception.code, 'not_reversible')
        self.assertEqual(self.written(), before)  # refused: nothing written
        reversal = self.reverse(payment)
        once = self.written()
        for label, row, reason in (('the same payment again', payment, 'entered_in_error'),
                                   ('the reversal itself', reversal, 'entered_in_error')):
            with self.subTest(label), self.assertRaises(billing.ActRefused) as refused:
                self.reverse(payment if label.startswith('the same') else reversal, reason=reason)
            self.assertEqual(refused.exception.code, 'reversed' if label.startswith('the same') else 'not_reversible')
        self.assertIsNone(billing.reversal(self.account(), payment))
        self.assertIsNone(billing.reversal(self.account(), reversal))
        self.assertEqual(self.written(), once)

    def test_each_kind_takes_only_its_own_reasons(self):
        payment, bonus = self.pay(800), self.bonus(800)
        for entry, reason in ((bonus, 'returned_unpaid'), (payment, 'because'), (bonus, ''), (payment, None)):
            with self.subTest(kind=entry.kind, reason=reason), self.assertRaises(billing.ActRefused) as refused:
                self.reverse(entry, reason=reason)
            self.assertEqual(refused.exception.code, 'reason')
        self.assertEqual(Ledger.objects.filter(reverses__isnull=False).count(), 0)
        self.assertEqual(billing.REVERSIBLE, {billing.PAYMENT: ('entered_in_error', 'returned_unpaid'),
                                              billing.BONUS: ('entered_in_error',)})
        self.assertEqual(self.reverse(payment, reason='returned_unpaid').reason, 'returned_unpaid')
        self.assertEqual(self.reverse(bonus).reason, 'entered_in_error')

    def test_the_same_reversal_posted_again_is_replayed_and_its_nonce_names_no_other_act(self):
        payment, bonus, other = self.pay(4000), self.bonus(800), self.pay(4000, reference='Check 1002')
        acts = self.acts()
        first = self.reverse(payment, **acts)
        written = self.written()
        again = self.reverse(payment, **acts)
        self.assertEqual((again.replayed, [row.pk for row in again.parts]), (True, [row.pk for row in first.parts]))
        self.assertEqual(self.written(), written)
        for label, changes in (('another reason', {'reason': 'returned_unpaid'}),
                               ('another Requested by', {'requested_by': 'Someone else'}),
                               ('another operator', {'by': self.owner})):
            with self.subTest(label), self.assertRaises(ValueError) as caught:
                self.reverse(payment, **{**acts, **changes})
            self.assertEqual(str(caught.exception), 'That key names another act.')
        # all else the same (the reason, Requested by, the operator), naming no part of the act: another payment of the
        # practice, or an id naming no row of it, is no replay (the clause 'a part of the same act'; round 1 of the
        # integration's refutation, INT-r1-6-3: no test held it, and deleting it reversed nothing silently)
        for label, call in (('another payment', lambda: self.reverse(other, **acts)),
                            ('no row of the practice', lambda: billing.reverse_payment(
                                self.account(), entry=uuid.uuid4(), reason='entered_in_error', **acts))):
            with self.subTest(label), self.assertRaisesMessage(ValueError, 'That key names another act.'):
                call()
        with self.assertRaises(ValueError):  # the nonce of the payment itself, as a reversal's
            self.reverse(bonus, nonce=payment.idem_key.split(':')[1])
        with self.assertRaises(ValueError):  # the reversal's nonce, as a payment's
            self.pay(4000, nonce=acts['nonce'])
        for label, kwargs in (('a nonce that is no UUID', {'nonce': 'not-a-uuid'}),
                              ('no Requested by', {'requested_by': '  '})):
            with self.subTest(label), self.assertRaises(ValueError):
                self.reverse(bonus, **kwargs)
        self.assertEqual(self.written(), written)

    def test_one_audit_event_an_act_names_the_operator_requested_by_the_reason_and_the_entry(self):
        self.monthly_with_october_owed()
        with now_at(2026, 11, 10, 9):
            payment = self.pay(4000)
            bonus = self.bonus(1600)
            self.reverse(payment, reason='returned_unpaid')
            self.reverse(bonus)
        reversed_payment, = self.events('billing.payment_reversed')
        reversed_bonus, = self.events('billing.bonus_reversed')
        self.assertEqual((reversed_payment.actor_id, reversed_payment.encounter_id, reversed_payment.data),
                         (self.operator.pk, None, {'amount_cents': -4000, 'reason': 'returned_unpaid',
                                                   'reverses': str(payment.pk), 'parts': 2,
                                                   'requested_by': 'Dr Synthetic, by phone'}))
        self.assertEqual(reversed_bonus.data, {'amount_cents': -1600, 'reason': 'entered_in_error',
                                               'reverses': str(bonus.pk), 'parts': 1,
                                               'requested_by': 'Dr Synthetic, by phone'})
        self.assertEqual(len(self.events('billing.payment_recorded')), 2)  # the payment's own, one a part, untouched

    def test_the_credit_tier_counts_payments_net_of_their_reversals(self):
        payment = self.pay(4000)
        self.assertEqual((self.figs().paid_total_cents, self.figs().credit_limit_cents), (4000, 4000))
        self.reverse(payment, reason='returned_unpaid')
        self.assertEqual((self.figs().paid_total_cents, self.figs().credit_limit_cents), (0, 1600))
        self.pay(800)
        self.assertEqual((self.figs().paid_total_cents, self.figs().credit_limit_cents), (800, 1600))

    def test_a_reversed_payments_funds_request_reads_unanswered_and_can_be_answered_again(self):
        request = billing.request_funds(self.account() or billing.account_for(self.ws, create=True),
                                        amount_cents=4000, by=self.owner, client_key=uuid.uuid4())
        payment = self.pay(4000, funds_request=request)
        self.assertTrue(billing.funds_requests(self.account())[0].answered)
        self.reverse(payment, reason='returned_unpaid')
        self.assertEqual(Ledger.objects.filter(reverses__isnull=False, funds_request__isnull=False).count(), 0)
        self.assertFalse(billing.funds_requests(self.account())[0].answered)
        self.pay(4000, funds_request=request, reference='Check 1002')
        self.assertTrue(billing.funds_requests(self.account())[0].answered)

    def test_the_reverse_forms_preview_is_what_the_act_then_does(self):
        self.monthly_with_october_owed()
        with now_at(2026, 11, 10, 9):
            payment = self.pay(4000)
            bonus = self.bonus(800)
        with now_at(2026, 11, 12, 9):
            preview = billing.reversal(self.account(), payment.parts[1])
            self.assertEqual((preview.kind, preview.entry.pk, preview.amount_cents, preview.reasons),
                             (billing.PAYMENT, payment.pk, 4000, ('entered_in_error', 'returned_unpaid')))
            self.assertEqual([(row.pk, row.amount_cents, row.bill_period) for row in preview.parts],
                             [(payment.parts[0].pk, 800, OCTOBER), (payment.parts[1].pk, 3200, None)])
            self.assertEqual(preview.before, self.figs())
            self.assertEqual([(bill.period, bill.amount_cents, bill.paid_cents, bill.state, bill.pauses_on)
                              for bill in preview.bills], [(OCTOBER, 800, 0, 'due', date(2026, 11, 30))])
            self.reverse(payment)
            self.assertEqual(preview.after, self.figs())
            self.assertEqual(preview.bills, [bill for bill in billing.bills(self.account())
                                             if bill.period == OCTOBER])
            taken = billing.reversal(self.account(), bonus)
            self.assertEqual((taken.kind, taken.amount_cents, taken.reasons, taken.bills),
                             (billing.BONUS, 800, ('entered_in_error',), []))
            self.reverse(bonus)
            self.assertEqual(taken.after, self.figs())


# --- R4-19 (D509, 9): no surprise pause ------------------------------------------------------------------------------

class ReopenedBillTests(ReversalCase):
    def october_part_paid(self, name):
        """A new pay-as-you-go practice (round 2): October's $16 bill (two documents) closed on 1 November and $8 of it
        paid on 10 November - so it still owes $8, and pauses uploads from its own 30 November. Answers the payment."""
        self.practice(name)
        with now_at(2026, 10, 10, 9):
            for _ in range(2):
                self.end(self.upload(), Round.DONE)
        with now_at(2026, 11, 1, 0, 1):
            billing.sweep()
        with now_at(2026, 11, 10, 9):
            return self.pay(800)

    def october_paid(self):
        """Pay as you go: October's $8 bill closed on 1 November and paid on 10 November."""
        with now_at(2026, 10, 1, 9):
            self.monthly()
        with now_at(2026, 10, 10, 9):
            self.end(self.upload(), Round.DONE)
        with now_at(2026, 11, 1, 0, 1):
            billing.sweep()
        with now_at(2026, 11, 10, 9):
            return self.pay(800)

    def test_a_bill_a_reversal_reopens_pauses_no_sooner_than_the_reversals_date_plus_15_days(self):
        payment = self.october_paid()
        with now_at(2026, 12, 20, 15):  # October's own pause day (30 November) is long past
            self.reverse(payment, reason='returned_unpaid')
            bill, = billing.bills(self.account())
            self.assertEqual((bill.state, bill.due_on, bill.pauses_on), ('due', date(2026, 11, 15), date(2027, 1, 4)))
            self.assertEqual((self.figs().paused, self.figs().unpaid_bill.pauses_on), (None, date(2027, 1, 4)))
            billing.check_upload(self.membership())  # admitted
        with now_at(2027, 1, 3, 23, 59, 59):
            self.assertIsNone(self.figs().paused)
        with now_at(2027, 1, 4):
            self.assertEqual((self.figs().paused, billing.bills(self.account())[-1].state),
                             (billing.BILL_OVERDUE, 'overdue'))
            with self.assertRaises(billing.Refused) as refused:
                billing.check_upload(self.membership())
            self.assertEqual(refused.exception.code, billing.BILL_OVERDUE)
        with now_at(2027, 1, 5, 9):  # paid again, reversed again: the newest reversal's date decides
            again = self.pay(800, reference='Check 1002')
            self.assertIsNone(self.figs().paused)
        with now_at(2027, 1, 9, 9):
            self.reverse(again)
            self.assertEqual(billing.bills(self.account())[-1].pauses_on, date(2027, 1, 24))
            self.assertIsNone(self.figs().paused)

    def test_a_reversal_on_a_bill_still_owing_moves_no_pause_day_and_lifts_no_pause(self):
        # D509 9 keeps a bill that owes AGAIN - one that had been paid - from a surprise pause; a bill that still owed
        # was owing all along: reversing a part payment of it moves no pause day, and a pause it had reached stands (a
        # correction never lifts it for fifteen days). Its control, a bill paid in full, is the test above
        with now_at(2026, 10, 1, 9):
            self.monthly()
        with now_at(2026, 10, 10, 9):
            for _ in range(2):
                self.end(self.upload(), Round.DONE)  # October: $16.00
        with now_at(2026, 11, 1, 0, 1):
            billing.sweep()
        with now_at(2026, 11, 10, 9):
            part = self.pay(800)  # $8.00 of $16.00: October still owes $8.00
        with now_at(2026, 11, 30, 0, 1):
            self.assertEqual((billing.sweep()['bills_overdue'], self.figs().paused), (1, billing.BILL_OVERDUE))
        with now_at(2026, 12, 5, 9):
            preview = billing.reversal(self.account(), part)
            reversal = self.reverse(part)
            bill, = billing.bills(self.account())
            self.assertEqual((reversal.reopens, bill.amount_cents - bill.paid_cents, bill.state, bill.pauses_on),
                             (False, 1600, 'overdue', date(2026, 11, 30)))
            self.assertEqual(preview.bills, [bill])
            self.assertEqual(self.figs().paused, billing.BILL_OVERDUE)  # still paused: no fifteen days given
            with self.assertRaises(billing.Refused):
                billing.check_upload(self.membership())
            self.assertEqual(billing.sweep()['bills_overdue'], 0)  # the same overdue, recorded once

    def test_a_bill_whose_own_pause_day_is_later_keeps_it(self):
        with now_at(2026, 10, 1, 9):
            self.monthly()
        with now_at(2026, 10, 10, 9):
            self.end(self.upload(), Round.DONE)
        with now_at(2026, 11, 1, 0, 1):
            billing.sweep()
        with now_at(2026, 11, 2, 9):
            payment = self.pay(800)
        with now_at(2026, 11, 12, 9):  # 12 November + 15 days is before October's own 30 November
            self.reverse(payment)
            bill, = billing.bills(self.account())
            self.assertEqual((bill.state, bill.pauses_on), ('due', date(2026, 11, 30)))

    def test_any_bill_past_its_pause_day_pauses_and_the_unpaid_bill_named_is_that_one(self):
        payment = self.october_paid()
        with now_at(2026, 11, 20, 9):
            self.end(self.upload(), Round.DONE)  # November's bill, left unpaid: pauses from 30 December
        with now_at(2026, 12, 1, 0, 1):
            billing.sweep()
        with now_at(2027, 1, 2, 9):  # October reopened: it pauses from 17 January - November is past its own day
            self.reverse(payment)
            current = self.figs()
            self.assertEqual([(bill.period, bill.state, bill.pauses_on) for bill in billing.bills(self.account())],
                             [(NOVEMBER, 'overdue', date(2026, 12, 30)), (OCTOBER, 'due', date(2027, 1, 17))])
            self.assertEqual((current.paused, current.unpaid_bill.period), (billing.BILL_OVERDUE, NOVEMBER))
            with self.assertRaises(billing.Refused):
                billing.check_upload(self.membership())
            # the bill that pauses first is paid first (round 1, INT-r1-1-2: the oldest first had paid October, and
            # November - the one pausing uploads - stayed owed): November, so the pause lifts; October is named next
            paid = self.pay(800, reference='Check 2001')
            self.assertEqual([(part.amount_cents, part.bill_period) for part in paid.parts], [(800, NOVEMBER)])
            current = self.figs()
            self.assertEqual((current.paused, current.unpaid_bill.period, current.unpaid_bill.pauses_on),
                             (None, OCTOBER, date(2027, 1, 17)))
            self.pay(800, reference='Check 2002')
            self.assertEqual((self.figs().paused, self.figs().unpaid_bill), (None, None))

    def test_the_sweep_records_the_overdue_bill_at_its_reopened_pause_day_and_again_after_a_reopening(self):
        payment = self.october_paid()
        swept = {}
        with now_at(2026, 12, 20, 15):
            self.reverse(payment)
            swept['the reversal'] = billing.sweep()['bills_overdue']  # its own pause day passed: not overdue yet
        with now_at(2027, 1, 3, 23, 59):
            swept['the eve'] = billing.sweep()['bills_overdue']
        with now_at(2027, 1, 4, 0, 1):
            swept['its pause day'] = billing.sweep()['bills_overdue']
            swept['the next tick'] = billing.sweep()['bills_overdue']
        with now_at(2027, 1, 5, 9):
            again = self.pay(800, reference='Check 1002')
        with now_at(2027, 1, 10, 9):
            self.reverse(again)
        with now_at(2027, 1, 25, 0, 1):
            swept['the second reopening'] = billing.sweep()['bills_overdue']
            swept['and its next tick'] = billing.sweep()['bills_overdue']
        self.assertEqual(swept, {'the reversal': 0, 'the eve': 0, 'its pause day': 1, 'the next tick': 0,
                                 'the second reopening': 1, 'and its next tick': 0})
        self.assertEqual([(event.data, event.created_at) for event in self.events('billing.bill_overdue')],
                         [({'period': '2026-10-01', 'amount_cents': 800}, at(2027, 1, 4, 0, 1)),
                          ({'period': '2026-10-01', 'amount_cents': 800}, at(2027, 1, 25, 0, 1))])

    def test_a_bill_reopened_months_after_its_own_pause_day_is_recorded_when_its_new_day_comes(self):
        payment = self.october_paid()
        with now_at(2027, 2, 1, 9):
            self.reverse(payment)
        with now_at(2027, 2, 16, 0, 1):
            self.assertEqual(billing.sweep()['bills_overdue'], 1)
        self.assertEqual(len(self.events('billing.bill_overdue')), 1)

    def test_a_part_payment_reversed_before_its_bills_pause_day_owes_again_no_sooner_than_15_days_later(self):
        # round 1 of the integration's refutation, INT-r1-1-3 (D509 9: "a bill that owes again because of a reversal
        # does not pause uploads sooner than 15 days after the reversal"): October's $16.00 bill, $8.00 of it paid, the
        # payment reversed two days before October's own pause day - the $8.00 it makes owe again gets its fifteen
        # days, as a bill paid in full would (the test above). On or after the pause day nothing moves: a pause the bill
        # reached stands (the still-owing test above)
        with now_at(2026, 10, 1, 9):
            self.monthly()
        with now_at(2026, 10, 10, 9):
            for _ in range(2):
                self.end(self.upload(), Round.DONE)  # October: $16.00
        with now_at(2026, 11, 1, 0, 1):
            billing.sweep()
        with now_at(2026, 11, 10, 9):
            part = self.pay(800)  # October still owes $8.00
        with now_at(2026, 11, 28, 9):
            preview = billing.reversal(self.account(), part)
            reversal = self.reverse(part, reason='returned_unpaid')
            bill, = billing.bills(self.account())
            self.assertEqual((reversal.reopens, bill.amount_cents - bill.paid_cents, bill.state, bill.pauses_on),
                             (True, 1600, 'due', date(2026, 12, 13)))
            self.assertEqual(preview.bills, [bill])
            self.assertEqual(preview.after, self.figs())
        with now_at(2026, 11, 29, 9):
            self.pay(800, reference='Check 1002')  # the practice's own other $8.00: what is owed is the reversal's
        with now_at(2026, 11, 30, 0, 1):
            self.assertEqual((billing.sweep()['bills_overdue'], self.figs().paused), (0, None))
            billing.check_upload(self.membership())  # admitted
        with now_at(2026, 12, 12, 23, 59, 59):
            self.assertIsNone(self.figs().paused)
        with now_at(2026, 12, 13, 0, 1):
            self.assertEqual((billing.sweep()['bills_overdue'], self.figs().paused), (1, billing.BILL_OVERDUE))
            with self.assertRaises(billing.Refused):
                billing.check_upload(self.membership())

    def test_a_part_payment_reversed_on_its_bills_pause_day_itself_lifts_no_pause_and_on_its_eve_gets_its_days(self):
        # round 2 of the integration's refutation, INT-r2-2-2 (C6; amendment (3): "a bill on or past its pause day
        # while it owed keeps its day"): the still-owing test above reverses five days past October's pause day and the
        # test before this one two days before it. On the day itself - after the 00:01 sweep recorded the pause, and
        # at its last second - the part payment's reversal moves nothing (never <=): the pause reached stands and is
        # recorded once. At the eve's last second it gets its fifteen days (14 December)
        for moment, expected in (((2026, 11, 30, 9), (False, 'overdue', date(2026, 11, 30), billing.BILL_OVERDUE)),
                                 ((2026, 11, 30, 23, 59, 59),
                                  (False, 'overdue', date(2026, 11, 30), billing.BILL_OVERDUE)),
                                 ((2026, 11, 29, 23, 59, 59), (True, 'due', date(2026, 12, 14), None))):
            part = self.october_part_paid(f'Synthetic part payment reversed at {moment}')
            if moment >= (2026, 11, 30):
                with now_at(2026, 11, 30, 0, 1):
                    billing.sweep()
                    self.assertEqual(self.figs().paused, billing.BILL_OVERDUE)  # reached
            with now_at(*moment):
                preview = billing.reversal(self.account(), part)
                reversal = self.reverse(part, reason='returned_unpaid')
                bill, = billing.bills(self.account())
                self.assertEqual((reversal.reopens, bill.state, bill.pauses_on, self.figs().paused), expected, moment)
                self.assertEqual((bill.amount_cents - bill.paid_cents, preview.bills), (1600, [bill]), moment)
                billing.sweep()
            self.assertEqual(models.AuditEvent.objects.filter(workspace=self.ws, event='billing.bill_overdue').count(),
                             1 if moment >= (2026, 11, 30) else 0, moment)  # the pause reached, recorded once

    def test_a_part_payment_reversed_on_a_reopened_bill_before_its_moved_pause_day_gets_its_fifteen_days(self):
        # round 2 of the integration's refutation, INT-r2-2-1: "had not reached its pause day" (CONTRACT P2 (3)) is the
        # day an earlier reopening moved, not the bill's own - October, reopened on 20 December (its day moved to 4
        # January, its own 30 November long past), $4.00 of it paid and that payment reversed on 24 December: the $4.00
        # it makes owe again gets its fifteen days (8 January, D509 9), not a pause 11 days later
        payment = self.october_paid()
        with now_at(2026, 12, 20, 15):
            self.reverse(payment)
        with now_at(2026, 12, 22, 9):
            part = self.pay(400, reference='Check 1002')  # October still owes $4.00
        with now_at(2026, 12, 24, 9):
            preview = billing.reversal(self.account(), part)
            reversal = self.reverse(part)
            bill, = billing.bills(self.account())
            self.assertEqual((reversal.reopens, bill.amount_cents - bill.paid_cents, bill.state, bill.pauses_on),
                             (True, 800, 'due', date(2027, 1, 8)))
            self.assertEqual(preview.bills, [bill])
        with now_at(2027, 1, 4, 0, 1):  # the earlier reopening's day: not paused
            self.assertEqual((billing.sweep()['bills_overdue'], self.figs().paused), (0, None))
            billing.check_upload(self.membership())  # admitted
        with now_at(2027, 1, 8, 0, 1):
            self.assertEqual((billing.sweep()['bills_overdue'], self.figs().paused), (1, billing.BILL_OVERDUE))

    def test_a_reversal_whose_clock_crosses_midnight_into_its_bills_pause_day_is_judged_on_its_rows_day(self):
        # round 2 of the integration's refutation, INT-r2-1-2: the reversal judged "before the pause day" on one clock
        # read and dated its rows from a later one. October owes $16.00, $8.00 of it paid; the part payment's reversal
        # begins a millisecond before October's pause day (30 November) and its row is written on the day itself (a
        # clock that reads the eve until the act's first judgement, the day itself after it). Judged on its row's day,
        # it moves no pause day - a pause the bill reached stands (C6) - never a row on its pause day marked reopens,
        # nor fifteen more days
        payment = self.october_part_paid('Synthetic reversal across midnight')
        judged = []  # the day (UTC) each of the act's judgements was made on: billing._reopens' today

        def judging(take, group, today, reopens=billing._reopens):
            judged.append(today)
            return reopens(take, group, today)

        def ticking():  # the eve's last millisecond until the act's first judgement, then the pause day: the midnight
            return at(2026, 11, 29, 23, 59, 59, 999000) if not judged else at(2026, 11, 30)  # falls between the two

        with mock.patch('django.utils.timezone.now', new=ticking), mock.patch.object(billing, '_reopens', new=judging):
            reversal = self.reverse(payment, reason='returned_unpaid')
        # judged on the eve, then again on its row's day (round 3, INT-r3-2-1: the eve read this test asserted held by
        # construction, so one more clock read before the judgement left it passing a code that judged once)
        self.assertEqual(judged, [date(2026, 11, 29), date(2026, 11, 30)])
        self.assertEqual(reversal.created_at.date(), date(2026, 11, 30))  # its row is dated the pause day
        self.assertEqual((reversal.reopens, [row.pk for row in reversal.parts]), (False, [reversal.pk]))
        self.assertEqual((Ledger.objects.filter(reverses__isnull=False).count(),
                          len(self.events('billing.payment_reversed'))), (1, 1))  # no row of a judgement undone stays
        with now_at(2026, 11, 30, 12):
            bill, = billing.bills(self.account())
            self.assertEqual((bill.amount_cents - bill.paid_cents, bill.state, bill.pauses_on, self.figs().paused),
                             (1600, 'overdue', date(2026, 11, 30), billing.BILL_OVERDUE))

    def test_a_two_row_reversal_whose_clock_crosses_midnight_between_its_rows_is_judged_on_their_day(self):
        # round 3 of the integration's refutation, INT-r3-2-2: the test above is a one-row act, so a check of its first
        # row's day alone passed it. October $8.00 and November $16.00, $16.00 paid on 10 December in parts October
        # $8.00 and November $8.00 (November still owes $8.00 and pauses from 30 December); the act's clock reads the
        # eve until its first row is written and the day itself after it - October's row is stamped on the eve,
        # November's on its pause day. Judged again on their day, both rows are dated 30 December and November's
        # reopens nothing: its pause reached stands - never a row on its pause day marked reopens (14 January)
        self.practice('Synthetic two-row reversal across midnight')
        with now_at(2026, 10, 10, 9):
            self.end(self.upload(), Round.DONE)  # October: $8.00
        with now_at(2026, 11, 1, 0, 1):
            billing.sweep()
        with now_at(2026, 11, 20, 9):
            for _ in range(2):
                self.end(self.upload(), Round.DONE)  # November: $16.00
        with now_at(2026, 12, 1, 0, 1):
            billing.sweep()
        with now_at(2026, 12, 10, 9):
            payment = self.pay(1600)
        self.assertEqual([(part.amount_cents, part.bill_period) for part in payment.parts],
                         [(800, OCTOBER), (800, NOVEMBER)])
        eve, day, stamped = at(2026, 12, 29, 23, 59, 59, 998000), at(2026, 12, 30, 0, 0, 0, 1000), []

        def written(sender, instance, created, **kwargs):  # each reversal row written, kept or rolled back
            if created and instance.reverses_id is not None:
                stamped.append((instance.bill_period, instance.created_at))

        post_save.connect(written, sender=Ledger, weak=False, dispatch_uid=self.id())
        self.addCleanup(post_save.disconnect, sender=Ledger, dispatch_uid=self.id())
        with mock.patch('django.utils.timezone.now', new=lambda: day if stamped else eve):
            reversal = self.reverse(payment, reason='returned_unpaid')
        self.assertEqual(stamped[:2], [(OCTOBER, eve), (NOVEMBER, day)])  # the midnight fell between the act's rows
        self.assertEqual([(row.bill_period, row.created_at, row.reopens) for row in reversal.parts],
                         [(OCTOBER, day, True), (NOVEMBER, day, False)])
        self.assertEqual((Ledger.objects.filter(reverses__isnull=False).count(),
                          len(self.events('billing.payment_reversed'))), (2, 1))  # no row of a judgement undone stays
        with now_at(2026, 12, 30, 12):
            november = {bill.period: bill for bill in billing.bills(self.account())}[NOVEMBER]
            self.assertEqual((november.state, november.pauses_on, self.figs().paused),
                             ('overdue', date(2026, 12, 30), billing.BILL_OVERDUE))

    def test_the_bill_named_and_paid_first_is_the_one_that_pauses_first(self):
        # round 1, INT-r1-1-2: October, paid on 10 November, is reopened on 20 December (its pause day moves to 4
        # January) while November, unpaid, pauses on 30 December. The practice is told of November and its day - its
        # session's unpaid bill as the console's - and $8.00 paid on 29 December pays November, so no surprise pause
        # comes on 30 December (D509 9); October pauses on its own moved day
        payment = self.october_paid()
        with now_at(2026, 11, 20, 9):
            self.end(self.upload(), Round.DONE)  # November's bill, left unpaid: pauses from 30 December
        with now_at(2026, 12, 1, 0, 1):
            billing.sweep()
        with now_at(2026, 12, 20, 9):
            self.reverse(payment, reason='returned_unpaid')
            named = self.figs().unpaid_bill
            self.assertEqual((named.period, named.pauses_on), (NOVEMBER, date(2026, 12, 30)))
            block = billing_api.session_block(self.membership())
            self.assertEqual((block['unpaid_bill']['period'], block['unpaid_bill']['pauses_on']),
                             ('2026-11-01', '2026-12-30'))
        with now_at(2026, 12, 29, 9):
            paid = self.pay(800, reference='Check 1002')
            self.assertEqual([(part.amount_cents, part.bill_period) for part in paid.parts], [(800, NOVEMBER)])
        with now_at(2026, 12, 30, 0, 1):
            current = self.figs()
            self.assertEqual((current.paused, current.unpaid_bill.period, current.unpaid_bill.pauses_on),
                             (None, OCTOBER, date(2027, 1, 4)))
            billing.check_upload(self.membership())  # admitted
        with now_at(2027, 1, 4, 0, 1):
            self.assertEqual(self.figs().paused, billing.BILL_OVERDUE)


# --- R4-19, round 1 of the integration's refutation: each part taken back from where its money now is -----------------

class WhereItsMoneyIsTests(ReversalCase):
    """INT-r1-0-0 and INT-r1-1-1 (and INT-r1-1-0's refund variant): a refund of a charge on a bill that a payment had
    paid - in full, or so that the bill owed less than the refund - put the money the payment had freed into the
    balance (BC NEEDS 2.2). Reversing the payment then wrote each part's exact inverse onto its bill: the bill owed what
    the payment no longer paid while the balance held the refund's money - a $0.00 bill of no document paused a
    practice that owed nothing net, a bill owed more than it asked, and a closed practice was told it owed $16 for $8.
    Each part is now taken back from where its money is: from the balance first, up to what refunds of that bill's
    charges moved there and the balance still holds above zero, then from the bill up to what it shows paid, and any
    rest from the balance. Each case beside its control - the same practice with no payment at all - ending alike.

    Round 2 (INT-r2-0-0, INT-r2-1-0, INT-r2-0-1, INT-r2-1-1, INT-r2-2-0): the refunds' money is what the balance still
    holds of it - spent once the balance fell below it (the newest bill's first), back with the refund of the charge
    that spent it, and never a later payment's or bonus's - and the act's own balance parts above zero are taken first,
    less the credit they repaid, which never sat above zero.

    Round 3 (INT-r3-0-0 to INT-r3-2-0): the act's money is what refunds of its bills' charges written once it was
    recorded put into the balance; a document charged from the balance to pay as you go spends other money first and
    the act's own last; and the act's money that no such document spent - credit in use when its refund came, a
    prepaid document's charge, another act taken back - covers credit in use, which other money coming in repays
    first, so its reversal takes it from the balance and that credit is in use again. Scripted beside their controls
    (played: the same practice with the act never recorded)."""

    def charged(self, *moment):
        with now_at(*moment):
            enc = self.upload()
            self.end(enc, Round.DONE)
        return Ledger.objects.get(kind=billing.DOCUMENT_CHARGE, encounter=enc)

    def refund(self, charge, *moment):
        with now_at(*moment):
            return billing.refund_document(self.account(), entry=charge, reason='review_failed', **self.acts())

    def money(self, *moment):
        """At ``moment``: each bill (its period, documents, amount, paid, state), the balance, what is owed and the
        pause."""
        with now_at(*moment):
            current = self.figs()
            return ([(bill.period, bill.documents, bill.amount_cents, bill.paid_cents, bill.state)
                     for bill in billing.bills(self.account())], current.balance_cents,
                    billing.owed_cents(self.account()), current.paused)

    def test_a_part_payment_reversed_after_a_split_refund_ends_as_if_never_paid(self):
        # INT-r1-0-0 (a): one $8.00 document on November's bill, $4.00 paid against it, the document refunded ($4.00 off
        # the bill, $4.00 into the balance), the bill closed, then the payment returned unpaid
        ends = {}
        for paid in (True, False):
            self.practice(f'Synthetic split refund, paid {paid}')
            charge = self.charged(2026, 11, 20, 9)
            if paid:
                with now_at(2026, 11, 21, 9):
                    payment = self.pay(400)
            refund = self.refund(charge, 2026, 11, 22, 9)
            self.assertEqual([(part.amount_cents, part.bill_period) for part in refund.parts],
                             [(400, NOVEMBER), (400, None)] if paid else [(800, NOVEMBER)])
            with now_at(2026, 12, 1, 0, 1):
                billing.sweep()
            if paid:
                with now_at(2026, 12, 5, 9):
                    preview = billing.reversal(self.account(), payment)
                    reversal = self.reverse(payment, reason='returned_unpaid')
                    # from the balance, where the refund put the money the payment had freed: November is untouched
                    self.assertEqual(parts_of(reversal), [(billing.PAYMENT, -400, False, None, payment.pk)])
                    self.assertEqual([(take.pk, take.amount_cents, take.on_bill, take.bill_period)
                                      for take in preview.parts], [(payment.pk, 400, False, None)])
                    self.assertEqual((preview.after, preview.bills), (self.figs(), []))
            ends[paid] = self.money(2026, 12, 30, 0, 1)
            with now_at(2026, 12, 30, 0, 1):
                billing.check_upload(self.membership())  # admitted: nothing is owed
        self.assertEqual(ends[True], ([(NOVEMBER, 0, 0, 0, 'paid')], 0, 0, None))
        self.assertEqual(ends[True], ends[False])

    def test_a_payment_beyond_a_split_refund_reversed_owes_exactly_what_the_bill_asks(self):
        # INT-r1-0-0 (b): two $8.00 documents, $10.00 paid, one refunded ($6.00 off the bill, $2.00 into the balance);
        # the payment reversed, the bill's stated $8.00 then pays it - no $2.00 left owing beside $2.00 held
        ends = {}
        for paid in (True, False):
            self.practice(f'Synthetic split refund beyond, paid {paid}')
            first = self.charged(2026, 11, 20, 9)
            self.charged(2026, 11, 20, 10)
            if paid:
                with now_at(2026, 11, 21, 9):
                    payment = self.pay(1000)
            refund = self.refund(first, 2026, 11, 22, 9)
            self.assertEqual([(part.amount_cents, part.bill_period) for part in refund.parts],
                             [(600, NOVEMBER), (200, None)] if paid else [(800, NOVEMBER)])
            with now_at(2026, 12, 1, 0, 1):
                billing.sweep()
            if paid:
                with now_at(2026, 12, 5, 9):
                    preview = billing.reversal(self.account(), payment)
                    reversal = self.reverse(payment, reason='returned_unpaid')
                    self.assertEqual(parts_of(reversal), [(billing.PAYMENT, -800, True, NOVEMBER, payment.pk),
                                                          (billing.PAYMENT, -200, False, None, payment.pk)])
                    self.assertEqual([row.reopens for row in reversal.parts], [True, False])
                    self.assertEqual(preview.after, self.figs())
                    self.assertEqual(preview.bills, [bill for bill in billing.bills(self.account())])
            self.assertEqual(self.money(2026, 12, 5, 12), ([(NOVEMBER, 1, 800, 0, 'due')], 0, 800, None))
            with now_at(2026, 12, 10, 9):
                stated = self.pay(800, reference='Check 1002')  # the bill's stated amount
                self.assertEqual([(part.amount_cents, part.bill_period) for part in stated.parts], [(800, NOVEMBER)])
            ends[paid] = self.money(2026, 12, 30, 0, 1)
        self.assertEqual(ends[True], ([(NOVEMBER, 1, 800, 800, 'paid')], 0, 0, None))
        self.assertEqual(ends[True], ends[False])

    def test_within_its_month_the_bill_closes_at_what_it_asks_and_never_pauses(self):
        # INT-r1-0-0 (c): the same as (a) on 2 to 4 December, the month still open; the bill closes on 1 January
        ends = {}
        for paid in (True, False):
            self.practice(f'Synthetic split refund in its month, paid {paid}')
            charge = self.charged(2026, 12, 2, 9)
            if paid:
                with now_at(2026, 12, 2, 10):
                    payment = self.pay(400)
            self.refund(charge, 2026, 12, 3, 9)
            if paid:
                with now_at(2026, 12, 4, 9):
                    self.reverse(payment, reason='returned_unpaid')
                    self.assertEqual(self.figs().open_bill.paid_cents, 0)  # never a bill paid below nothing
            with now_at(2027, 1, 1, 0, 1):
                billing.sweep()
            bill = models.MonthlyBill.objects.get(account=self.account(), period=DECEMBER)
            ends[paid] = ((bill.documents, bill.amount_cents), self.money(2027, 1, 30, 0, 1))
        self.assertEqual(ends[True], ((0, 0), ([(DECEMBER, 0, 0, 0, 'paid')], 0, 0, None)))
        self.assertEqual(ends[True], ends[False])

    def test_a_paid_bills_refunded_document_and_its_reversed_payment_leave_nothing_owed(self):
        # INT-r1-1-0's refund variant and INT-r1-1-1's open practice: October paid on 10 November, its document refunded
        # on 11 November (all of it into the balance: October owed nothing), the payment returned unpaid on 12 November.
        # The control - the refund alone - leaves October owing nothing and the balance at $0.00; so must the case: no
        # pause on 30 November while the balance holds the bill's $8.00
        ends = {}
        for paid in (True, False):
            self.practice(f'Synthetic paid bill refunded, paid {paid}')
            charge = self.charged(2026, 10, 10, 9)
            with now_at(2026, 11, 1, 0, 1):
                billing.sweep()
            if paid:
                with now_at(2026, 11, 10, 9):
                    payment = self.pay(800)
            refund = self.refund(charge, 2026, 11, 11, 9)
            self.assertEqual([(part.amount_cents, part.bill_period) for part in refund.parts],
                             [(800, None)] if paid else [(800, OCTOBER)])
            if paid:
                with now_at(2026, 11, 12, 9):
                    reversal = self.reverse(payment, reason='returned_unpaid')
                    self.assertEqual(parts_of(reversal), [(billing.PAYMENT, -800, False, None, payment.pk)])
            bills, balance, owed, paused = self.money(2026, 11, 30, 0, 1)
            ends[paid] = (balance, owed, paused)
            with now_at(2026, 11, 30, 0, 1):
                billing.check_upload(self.membership())  # admitted
        self.assertEqual(ends[True], (0, 0, None))
        self.assertEqual(ends[True], ends[False])

    def test_two_payments_reversed_in_turn_after_the_refund_leave_nothing_owed(self):
        # November's $8.00 paid by two $4.00 checks, its document refunded into the balance, then both checks returned
        # unpaid, one after the other: each comes back from the refund's money in the balance, never onto the bill
        self.practice('Synthetic two checks')
        charge = self.charged(2026, 11, 20, 9)
        with now_at(2026, 11, 21, 9):
            first, second = self.pay(400), self.pay(400, reference='Check 1002')
        self.assertEqual([(part.amount_cents, part.bill_period) for part in self.refund(charge, 2026, 11, 22, 9).parts],
                         [(800, None)])
        with now_at(2026, 12, 1, 0, 1):
            billing.sweep()
        with now_at(2026, 12, 5, 9):
            for payment in (first, second):
                self.assertEqual(parts_of(self.reverse(payment, reason='returned_unpaid')),
                                 [(billing.PAYMENT, -400, False, None, payment.pk)])
        _bills, balance, owed, paused = self.money(2026, 12, 30, 0, 1)
        self.assertEqual((balance, owed, paused), (0, 0, None))

    def test_a_refund_already_spent_leaves_the_debt_on_the_bill_never_in_credit(self):
        # the refund's money spent on the next document before the payment comes back: what is owed stays on the bill
        # the payment paid (a pay-as-you-go practice is never paused for credit, so it must not move there)
        self.practice('Synthetic refund spent')
        charge = self.charged(2026, 11, 20, 9)
        with now_at(2026, 11, 21, 9):
            payment = self.pay(800)
        self.refund(charge, 2026, 11, 22, 9)
        spent = self.charged(2026, 11, 23, 9)
        self.assertEqual((spent.on_bill, self.figs().balance_cents), (False, 0))  # from the balance
        with now_at(2026, 12, 5, 9):
            reversal = self.reverse(payment, reason='returned_unpaid')
        self.assertEqual(parts_of(reversal), [(billing.PAYMENT, -800, True, NOVEMBER, payment.pk)])
        self.assertEqual(self.money(2026, 12, 6, 9), ([(NOVEMBER, 1, 800, 0, 'due')], 0, 800, None))

    def test_a_split_refunds_balance_part_spent_comes_back_from_the_balance_never_a_bill_paid_below_nothing(self):
        # the $4.00 a split refund put into the balance is spent (the practice switched to prepaid, and its next
        # document's charge took the balance below zero); the $4.00 payment returned unpaid: November shows nothing
        # paid of nothing asked, never -$4.00 - what is owed is the credit in use, which the payment's return adds to
        self.practice('Synthetic split refund spent')
        charge = self.charged(2026, 11, 20, 9)
        with now_at(2026, 11, 21, 9):
            payment = self.pay(400)
        self.refund(charge, 2026, 11, 22, 9)
        with now_at(2026, 11, 23, 9):
            billing.change_method(self.account(), method=billing.PREPAID, by=self.owner)
        self.charged(2026, 11, 24, 9)
        self.assertEqual(self.figs().balance_cents, -400)
        with now_at(2026, 12, 5, 9):
            reversal = self.reverse(payment, reason='returned_unpaid')
        self.assertEqual(parts_of(reversal), [(billing.PAYMENT, -400, False, None, payment.pk)])
        self.assertEqual(self.money(2026, 12, 6, 9), ([(NOVEMBER, 0, 0, 0, 'paid')], -800, 800, None))

    def test_the_refunds_money_is_taken_back_once_and_a_bonus_beside_it_never_pays_the_bill(self):
        # two documents on November, $8.00 then $4.00 paid, the first document refunded ($4.00 off the bill, $4.00
        # into the balance), an $8.00 bonus given: reversing the $8.00 takes its $4.00 of the refund's money and puts
        # $4.00 back on the bill; reversing the $4.00 finds none of the refund's money left - it owes again on the bill,
        # and the bonus stays the practice's, as it would had neither payment been recorded
        self.practice('Synthetic refund money once')
        first = self.charged(2026, 11, 20, 9)
        self.charged(2026, 11, 20, 10)
        with now_at(2026, 11, 21, 9):
            eight, four = self.pay(800), self.pay(400, reference='Check 1002')
        self.assertEqual([(part.amount_cents, part.bill_period) for part in self.refund(first, 2026, 11, 22, 9).parts],
                         [(400, NOVEMBER), (400, None)])
        with now_at(2026, 11, 23, 9):
            self.bonus(800)
        with now_at(2026, 12, 5, 9):
            self.assertEqual(parts_of(self.reverse(eight, reason='returned_unpaid')),
                             [(billing.PAYMENT, -400, True, NOVEMBER, eight.pk),
                              (billing.PAYMENT, -400, False, None, eight.pk)])
            self.assertEqual(parts_of(self.reverse(four, reason='returned_unpaid')),
                             [(billing.PAYMENT, -400, True, NOVEMBER, four.pk)])
        self.assertEqual(self.money(2026, 12, 6, 9), ([(NOVEMBER, 1, 800, 0, 'due')], 800, 800, None))

    def test_the_acts_own_balance_part_is_taken_first_and_a_spent_refund_leaves_the_debt_on_the_bill(self):
        # $16.00 paid on November's one $8.00 document ($8.00 to the bill, $8.00 into the balance), the document
        # refunded into the balance, $8.00 of the balance spent on the next document: reversing the payment takes its
        # own $8.00 from the balance, and with nothing above zero left there November owes again - never a balance
        # below zero, where a practice that pays as it goes is never paused
        self.practice('Synthetic own balance part')
        charge = self.charged(2026, 11, 20, 9)
        with now_at(2026, 11, 21, 9):
            payment = self.pay(1600)
        self.assertEqual([(part.amount_cents, part.bill_period) for part in payment.parts],
                         [(800, NOVEMBER), (800, None)])
        self.refund(charge, 2026, 11, 22, 9)
        self.assertEqual(self.charged(2026, 11, 23, 9).on_bill, False)  # from the balance: $8.00 left there
        with now_at(2026, 12, 5, 9):
            reversal = self.reverse(payment, reason='returned_unpaid')
        self.assertEqual(parts_of(reversal), [(billing.PAYMENT, -800, True, NOVEMBER, payment.parts[0].pk),
                                              (billing.PAYMENT, -800, False, None, payment.parts[1].pk)])
        self.assertEqual(self.money(2026, 12, 6, 9), ([(NOVEMBER, 1, 800, 0, 'due')], 0, 800, None))

    def refund_paid(self, paid, name):
        """Round 2 (INT-r2-0-0): a new pay-as-you-go practice; document A on November's bill on 20 November; with
        ``paid``, an $8.00 check on 21 November pays November; A refunded on 22 November - all of it into the balance
        once November was paid, else off the bill. Answers the check (None without it)."""
        self.practice(name)
        first = self.charged(2026, 11, 20, 9)
        payment = None
        if paid:
            with now_at(2026, 11, 21, 9):
                payment = self.pay(800)
        self.assertEqual([(part.amount_cents, part.bill_period) for part in self.refund(first, 2026, 11, 22, 9).parts],
                         [(800, None)] if paid else [(800, NOVEMBER)])
        return payment

    def test_a_bonus_after_the_refunds_money_was_spent_never_pays_the_bill_whenever_it_came(self):
        # round 2 of the integration's refutation, INT-r2-0-0 (S1) and INT-r2-1-0: the refund's $8.00 in the balance is
        # spent on document B (23 November), then an $8.00 goodwill bonus comes - on 24 November, or on 6 December
        # after the check came back unpaid (5 December). The refund's money is gone, so the check's part goes back on
        # November's bill: the bonus never pays it (CONTRACT P2, NEEDS 2.9: a bill is paid only by payments), and once
        # the bonus is reversed (30 December) November still owes - never a pay-as-you-go debt in credit, which no
        # pause asks for. Either order ends as the control, the same practice with no check at all
        ends = {}
        for paid in (True, False):
            for given in ('24 November', '6 December'):
                payment = self.refund_paid(paid, f'Synthetic spent refund, bonus on {given}, paid {paid}')
                self.assertEqual(self.charged(2026, 11, 23, 9).on_bill, not paid)  # the check: from the refund's money
                bonus = None
                if given == '24 November':
                    with now_at(2026, 11, 24, 9):
                        bonus = self.bonus(800)
                with now_at(2026, 12, 1, 0, 1):
                    billing.sweep()
                if paid:
                    with now_at(2026, 12, 5, 9):
                        preview = billing.reversal(self.account(), payment)
                        reversal = self.reverse(payment, reason='returned_unpaid')
                        self.assertEqual(preview.after, self.figs())
                    self.assertEqual(parts_of(reversal), [(billing.PAYMENT, -800, True, NOVEMBER, payment.pk)])
                if given == '6 December':
                    with now_at(2026, 12, 6, 9):
                        bonus = self.bonus(800)
                with now_at(2026, 12, 30, 0, 1):
                    billing.sweep()
                    with self.assertRaises(billing.Refused):  # paused beside the bonus: a bill is paid by payments
                        billing.check_upload(self.membership())
                beside = self.owes(2026, 12, 30, 0, 2)
                with now_at(2026, 12, 30, 9):
                    self.reverse(bonus)
                ends[paid, given] = (beside, self.owes(2026, 12, 31, 9), self.owes(2027, 3, 20, 9))
        owed = [(NOVEMBER, 800, 'overdue', date(2026, 12, 30))]
        self.assertEqual(ends[True, '24 November'][:2], ((owed, 800, 0, 800, billing.BILL_OVERDUE),
                                                         (owed, 0, 0, 800, billing.BILL_OVERDUE)))
        for key, end in ends.items():
            self.assertEqual(end, ends[False, '24 November'], key)

    def test_a_later_payment_into_the_balance_is_never_taken_for_the_spent_refund(self):
        # round 2, INT-r2-0-0 (S2): the same spent refund, then a second $8.00 check, Q, on 24 November - with the first
        # check November owes nothing, so Q goes into the balance; without it, Q pays November. The first check returned
        # unpaid (5 December) goes back on November's bill and never takes Q's money; Q returned unpaid (6 December)
        # takes its own back. As the control: November owes $8.00 with nothing in the balance or in credit, paused from
        # 30 December - never the debt in credit of a practice that pays as it goes
        ends = {}
        for paid in (True, False):
            payment = self.refund_paid(paid, f'Synthetic spent refund and a later check, paid {paid}')
            self.charged(2026, 11, 23, 9)
            with now_at(2026, 11, 24, 9):
                later = self.pay(800, reference='Check 1002')
            self.assertEqual([(part.amount_cents, part.bill_period) for part in later.parts],
                             [(800, None)] if paid else [(800, NOVEMBER)])
            with now_at(2026, 12, 1, 0, 1):
                billing.sweep()
            if paid:
                with now_at(2026, 12, 5, 9):
                    self.assertEqual(parts_of(self.reverse(payment, reason='returned_unpaid')),
                                     [(billing.PAYMENT, -800, True, NOVEMBER, payment.pk)])
            with now_at(2026, 12, 6, 9):
                self.assertEqual(parts_of(self.reverse(later, reason='returned_unpaid')),
                                 [(billing.PAYMENT, -800, not paid, None if paid else NOVEMBER, later.pk)])
            ends[paid] = (self.owes(2026, 12, 31, 0, 1), self.owes(2027, 3, 1, 9))
        self.assertEqual(ends[True][0], ([(NOVEMBER, 800, 'overdue', date(2026, 12, 30))], 0, 0, 800,
                                         billing.BILL_OVERDUE))
        self.assertEqual(ends[True], ends[False])

    def test_the_refunds_money_a_refunded_charge_spent_comes_back_with_its_refund(self):
        # round 2, INT-r2-0-0 (S4, S5): the charge that spent the refund's money - document B, from the balance with the
        # check, on November's bill without it - is itself refunded (24 November), alone or beside $4.00 of another
        # check in the balance: the refund's money is back, so the first check returned unpaid comes back from the
        # balance and November stays paid, as the control owes nothing
        ends = {}
        for beside in (0, 400):
            for paid in (True, False):
                payment = self.refund_paid(paid, f'Synthetic refunded spender, {beside} beside, paid {paid}')
                if beside:
                    with now_at(2026, 11, 22, 12):  # November owes nothing either way: into the balance
                        self.assertEqual([(part.amount_cents, part.bill_period) for part in
                                          self.pay(beside, reference='Check 1002').parts], [(beside, None)])
                spender = self.charged(2026, 11, 23, 9)
                self.assertEqual(spender.on_bill, not paid)
                self.refund(spender, 2026, 11, 24, 9)
                with now_at(2026, 12, 1, 0, 1):
                    billing.sweep()
                if paid:
                    with now_at(2026, 12, 5, 9):
                        self.assertEqual(parts_of(self.reverse(payment, reason='returned_unpaid')),
                                         [(billing.PAYMENT, -800, False, None, payment.pk)])
                ends[beside, paid] = self.owes(2026, 12, 31, 0, 1)
            self.assertEqual(ends[beside, True], ([(NOVEMBER, 0, 'paid', date(2026, 12, 30))], beside, 0, 0, None))
            self.assertEqual(ends[beside, True], ends[beside, False])

    def test_a_bonus_spent_first_or_given_back_by_a_refund_is_never_mistaken_for_the_refunds_money(self):
        # round 2, INT-r2-1-0's guards on its repair: (a) an $8.00 bonus given between the refund and document B, which
        # B spends first - the refund's money is still in the balance, so the check returned unpaid takes it back and
        # nothing is owed; (b) the bonus given after B spent the refund's money, spent itself on document C and C
        # refunded - the money back in the balance is the bonus's, never the refund's: November owes again beside it,
        # paused from 30 December. Each as its control
        ends = {}
        for shape in ('bonus spent first', 'bonus given back'):
            for paid in (True, False):
                payment = self.refund_paid(paid, f'Synthetic {shape}, paid {paid}')
                if shape == 'bonus spent first':
                    with now_at(2026, 11, 22, 12):
                        self.bonus(800)
                    self.assertFalse(self.charged(2026, 11, 23, 9).on_bill)  # either way from the balance
                else:
                    self.assertEqual(self.charged(2026, 11, 23, 9).on_bill, not paid)
                    with now_at(2026, 11, 24, 9):
                        self.bonus(800)
                    third = self.charged(2026, 11, 24, 10)
                    self.assertFalse(third.on_bill)  # the bonus's money
                    self.refund(third, 2026, 11, 24, 11)
                with now_at(2026, 12, 1, 0, 1):
                    billing.sweep()
                if paid:
                    with now_at(2026, 12, 5, 9):
                        reversal = self.reverse(payment, reason='returned_unpaid')
                    self.assertEqual(parts_of(reversal), [
                        (billing.PAYMENT, -800, shape == 'bonus given back',
                         NOVEMBER if shape == 'bonus given back' else None, payment.pk)])
                ends[shape, paid] = self.owes(2026, 12, 30, 0, 1)
            self.assertEqual(ends[shape, True], ends[shape, False], shape)
        self.assertEqual(ends['bonus spent first', True], ([(NOVEMBER, 0, 'paid', date(2026, 12, 30))], 0, 0, 0, None))
        self.assertEqual(ends['bonus given back', True], ([(NOVEMBER, 800, 'overdue', date(2026, 12, 30))], 800, 0, 800,
                                                          billing.BILL_OVERDUE))

    def test_a_two_bill_payment_reversed_after_both_refunds_and_a_spend_owes_again_on_the_newer_bill(self):
        # round 2, INT-r2-2-0 (and INT-r2-0-0 across two bills): one check pays October's $8.00 and November's $8.00 -
        # $16.00, or $24.00 with $8.00 more into the balance; both documents are refunded into the balance; $8.00 of it
        # is spent on the next document (8 November); then the check comes back. The money spent is the newer bill's
        # (without the check that document would have gone on November's bill): October's part takes its refund's
        # $8.00 back from the balance and November's goes back on its bill, pausing from its own 30 December. With
        # $24.00 the check's own $8.00 comes back from the balance first, and what October's part took is gone for
        # November's (the running free): never a balance below zero, where a practice that pays as it goes is never
        # paused. Each as the control, the same practice with no check
        ends = {}
        for paid in (1600, 2400, 0):
            self.practice(f'Synthetic two-bill check, {paid}')
            october = self.charged(2026, 10, 20, 9)
            with now_at(2026, 11, 1, 0, 1):
                billing.sweep()
            november = self.charged(2026, 11, 5, 9)
            if paid:
                with now_at(2026, 11, 6, 9):
                    payment = self.pay(paid)
                self.assertEqual([(part.amount_cents, part.bill_period) for part in payment.parts],
                                 [(800, OCTOBER), (800, NOVEMBER)] + ([(800, None)] if paid > 1600 else []))
            self.refund(october, 2026, 11, 7, 9)
            self.refund(november, 2026, 11, 7, 10)
            self.assertEqual(self.charged(2026, 11, 8, 9).on_bill, not paid)  # the check: from the refunds' money
            if paid:
                with now_at(2026, 11, 9, 9):
                    reversal = self.reverse(payment, reason='returned_unpaid')
                self.assertEqual(parts_of(reversal), [(billing.PAYMENT, -800, False, None, payment.parts[0].pk),
                                                      (billing.PAYMENT, -800, True, NOVEMBER, payment.parts[1].pk)] + (
                    [(billing.PAYMENT, -800, False, None, payment.parts[2].pk)] if paid > 1600 else []))
            ends[paid] = (self.owes(2026, 12, 29, 9), self.owes(2027, 1, 5, 9))
        october_paid = (OCTOBER, 0, 'paid', date(2026, 11, 30))
        self.assertEqual(ends[0], (([(NOVEMBER, 800, 'due', date(2026, 12, 30)), october_paid], 0, 0, 800, None),
                                   ([(NOVEMBER, 800, 'overdue', date(2026, 12, 30)), october_paid], 0, 0, 800,
                                    billing.BILL_OVERDUE)))
        for paid in (1600, 2400):
            self.assertEqual(ends[paid], ends[0], paid)

    def test_a_payment_that_repaid_credit_its_bills_refund_and_its_reversal_put_the_credit_in_use_again(self):
        # round 2, INT-r2-1-1 and INT-r2-0-1: monthly_with_october_owed ($8.00 of credit used before the switch to pay
        # as you go, October's $8.00 closed unpaid); $16.00 recorded on 10 November - $8.00 for October, and $8.00 into
        # the balance, which repays the credit - or $24.00, with $8.00 more into the balance; October's document
        # refunded (all of it into the balance: October was paid) and the check returned unpaid, in either order. The
        # credit the check's balance part repaid never sat above zero, so the refund's money above it takes October's
        # part back: October owes nothing, the credit is in use again (R4-19 3) and no pause comes on 30 November - as
        # the control, the same practice with no check
        ends = {}
        for paid, order in ((0, 'control'), (1600, 'refund first'), (1600, 'reversal first'), (2400, 'refund first'),
                            (2400, 'reversal first')):
            self.practice(f'Synthetic repaid credit, {paid} {order}', monthly=False)
            self.monthly_with_october_owed()
            charge = Ledger.objects.get(account=self.account(), kind=billing.DOCUMENT_CHARGE, on_bill=True)
            if not paid:
                self.refund(charge, 2026, 11, 11, 9)
            else:
                with now_at(2026, 11, 10, 9):
                    payment = self.pay(paid)
                self.assertEqual([(part.amount_cents, part.bill_period) for part in payment.parts],
                                 [(800, OCTOBER), (paid - 800, None)])
                acts = ('refund', 'reverse') if order == 'refund first' else ('reverse', 'refund')
                for day, act in zip((11, 12), acts):
                    if act == 'refund':
                        self.refund(charge, 2026, 11, day, 9)
                        continue
                    with now_at(2026, 11, day, 9):
                        preview = billing.reversal(self.account(), payment)
                        reversal = self.reverse(payment, reason='returned_unpaid')
                        self.assertEqual(preview.after, self.figs())
                    if order == 'refund first':  # both parts from the balance: the refund's money, then the credit
                        self.assertEqual(parts_of(reversal), [
                            (billing.PAYMENT, -800, False, None, payment.parts[0].pk),
                            (billing.PAYMENT, 800 - paid, False, None, payment.parts[1].pk)])
            ends[paid, order] = self.owes(2026, 11, 30, 0, 1)
            with now_at(2026, 11, 30, 0, 1):
                billing.check_upload(self.membership())  # admitted
        self.assertEqual(ends[0, 'control'], ([(OCTOBER, 0, 'paid', date(2026, 11, 30))], -800, 800, 800, None))
        for key, end in ends.items():
            self.assertEqual(end, ends[0, 'control'], key)

    def test_a_closed_practice_owes_the_same_whichever_came_first_the_refund_or_the_reversal(self):
        # INT-r1-1-1: BC-r5-1-0's closed practice - November's $8.00 unpaid, closed on 3 December, December's $8.00
        # charged on 5 December - pays $16.00 on 12 December; December's charge is refunded and the payment returned
        # unpaid. Whichever came first, it owes $8.00 (November's) with nothing in its balance - never $16.00 owed beside
        # $8.00 no act can pay out
        ends = {}
        for order in ('refund first', 'reversal first'):
            self.practice(f'Synthetic closed practice, {order}')
            self.charged(2026, 11, 20, 9)
            with now_at(2026, 12, 1, 0, 1):
                billing.sweep()
            with now_at(2026, 12, 2, 9):
                running = self.upload()
            with now_at(2026, 12, 3, 9):
                disposal.close(self.ws.pk, by='Synthetic Operator', reason='Synthetic: the practice asked to close.')
            with now_at(2026, 12, 5, 9):
                self.end(running, Round.DONE)
            december = Ledger.objects.get(kind=billing.DOCUMENT_CHARGE, encounter=running)
            with now_at(2026, 12, 12, 9):
                payment = self.pay(1600)
                self.assertEqual([(part.amount_cents, part.bill_period) for part in payment.parts],
                                 [(800, NOVEMBER), (800, DECEMBER)])
            with now_at(2026, 12, 12, 10):
                if order == 'refund first':
                    self.refund(december, 2026, 12, 12, 10)
                    reversal = self.reverse(payment, reason='returned_unpaid')
                    self.assertEqual(parts_of(reversal), [(billing.PAYMENT, -800, True, NOVEMBER, payment.parts[0].pk),
                                                          (billing.PAYMENT, -800, False, None, payment.parts[1].pk)])
                else:
                    self.reverse(payment, reason='returned_unpaid')
                    self.refund(december, 2026, 12, 12, 10)
            _bills, balance, owed, paused = self.money(2027, 2, 1, 9)
            ends[order] = (balance, owed, paused)
        self.assertEqual(ends['refund first'], (0, 800, billing.BILL_OVERDUE))
        self.assertEqual(ends['refund first'], ends['reversal first'])

    def test_a_split_reversal_posted_again_is_replayed_and_the_database_holds_one_row_a_part_a_place(self):
        self.practice('Synthetic split replay')
        first = self.charged(2026, 11, 20, 9)
        self.charged(2026, 11, 20, 10)
        with now_at(2026, 11, 21, 9):
            payment = self.pay(1000)
        self.refund(first, 2026, 11, 22, 9)
        acts = self.acts()
        with now_at(2026, 12, 5, 9):
            reversal = self.reverse(payment, **acts)
            again = self.reverse(payment, **acts)
        self.assertEqual((again.replayed, [row.pk for row in again.parts]), (True, [row.pk for row in reversal.parts]))
        self.assertEqual(Ledger.objects.filter(reverses=payment).count(), 2)  # the bill's part and the balance's
        for on_bill, period in ((True, NOVEMBER), (False, None)):  # a second row of either place: refused
            with self.subTest(on_bill=on_bill), self.assertRaises(IntegrityError), transaction.atomic():
                Ledger.objects.create(account=self.account(), kind=billing.PAYMENT, amount_cents=-1, on_bill=on_bill,
                                      bill_period=period, reverses=payment, actor_kind='system',
                                      idem_key=f'nonce:{uuid.uuid4()}')

    # --- round 3 of the integration's refutation -----------------------------------------------------------------

    TWO_BILLS = [(when(10, 20), 'charge', 'A', None), (when(11, 1, 0, 1), 'sweep', None, None),
                 (when(11, 5), 'charge', 'B', None), (when(11, 6, 9), 'pay', 'P_oct', 800),
                 (when(11, 6, 10), 'pay', 'P_nov', 800), (when(11, 7, 9), 'refund', 'A', None),
                 (when(11, 7, 10), 'refund', 'B', None), (when(11, 8), 'charge', 'C', None),
                 (when(12, 1, 0, 1), 'sweep', None, None)]

    def test_one_check_a_bill_returned_takes_its_own_refund_money_and_never_reopens_its_bill_beside_another(self):
        # round 3, INT-r3-0-0 and INT-r3-1-1: October's document A and November's B, each bill paid by its own check
        # (P_oct, P_nov), both documents refunded into the balance, C charged from it. One check returned: C spent the
        # other check's refund money - without the returned check C would have spent exactly that - so the returned
        # check's own comes back from the balance and nothing is owed, as the control (the check never recorded). Both
        # returned with C refunded between, in either order: both from the balance, nothing owed. Both returned with
        # nothing between: the older first ends as the control (November owes from 30 December); the newer first is the
        # recorded trade-off - October owes from 21 December (D509 9's fifteen days), the same total on the bill the
        # payment paid, because once the first reversal took November's money back C can only have spent October's
        nothing = ([(NOVEMBER, 0, 'paid', date(2026, 12, 30)), (OCTOBER, 0, 'paid', date(2026, 11, 30))], 0, 0, 0,
                   None)
        for returned in ('P_nov', 'P_oct'):
            back, ends = self.played(f'Synthetic one check a bill, {returned}',
                                     self.TWO_BILLS + [(when(12, 5), 'reverse', returned, None)])
            self.assertEqual(back[returned], [(billing.PAYMENT, -800, False, None)], returned)
            self.assertEqual(ends, [(nothing, True)], returned)
            self.assertEqual(self.played(f'Synthetic one check a bill, {returned}, control',
                                         self.TWO_BILLS, drop={returned})[1], ends, returned)
        for first, second in (('P_oct', 'P_nov'), ('P_nov', 'P_oct')):
            back, ends = self.played(f'Synthetic both, {first} first, C refunded', self.TWO_BILLS + [
                (when(12, 5), 'reverse', first, None), (when(12, 5, 12), 'refund', 'C', None),
                (when(12, 6), 'reverse', second, None)])
            self.assertEqual(back, {first: [(billing.PAYMENT, -800, False, None)],
                                    second: [(billing.PAYMENT, -800, False, None)]})
            self.assertEqual(ends, [(nothing, True)], first)
        control = self.played('Synthetic both returned, control', self.TWO_BILLS, drop={'P_oct', 'P_nov'})[1]
        self.assertEqual(control, [(([(NOVEMBER, 800, 'overdue', date(2026, 12, 30)),
                                      (OCTOBER, 0, 'paid', date(2026, 11, 30))], 0, 0, 800, billing.BILL_OVERDUE),
                                    False)])
        back, ends = self.played('Synthetic both returned, the older first', self.TWO_BILLS + [
            (when(12, 5), 'reverse', 'P_oct', None), (when(12, 6), 'reverse', 'P_nov', None)])
        self.assertEqual((back['P_nov'], ends), ([(billing.PAYMENT, -800, True, NOVEMBER)], control))
        back, ends = self.played('Synthetic both returned, the newer first', self.TWO_BILLS + [
            (when(12, 5), 'reverse', 'P_nov', None), (when(12, 6), 'reverse', 'P_oct', None)])
        self.assertEqual((back['P_oct'], ends), ([(billing.PAYMENT, -800, True, OCTOBER)], [(
            ([(NOVEMBER, 0, 'paid', date(2026, 12, 30)), (OCTOBER, 800, 'overdue', date(2026, 12, 21))], 0, 0, 800,
             billing.BILL_OVERDUE), False)]))

    def test_one_check_across_two_bills_beside_an_older_bills_refund_money_and_two_part_checks_on_one_bill(self):
        # round 3, INT-r3-0-0's wider shapes: G - September paid by its own check, then one check across October and
        # November, all three documents refunded into the balance, C charged from it: the two-bill check returned
        # takes both its parts from the balance (C spent September's money), nothing owed. V - October paid by one
        # check, November by two $4.00 checks: one of them returned, then the other, each from the balance. Each as the
        # control, the returned checks never recorded
        september = [(when(9, 20), 'charge', 'S', None), (when(10, 1, 0, 1), 'sweep', None, None),
                     (when(10, 20, 8), 'pay', 'Q_sep', 800)]
        steps = september + self.TWO_BILLS[:3] + [(when(11, 6), 'pay', 'P_two', 1600),
                                                  (when(11, 7, 8), 'refund', 'S', None)] + self.TWO_BILLS[5:]
        back, ends = self.played('Synthetic one check two bills', steps + [(when(12, 5), 'reverse', 'P_two', None)],
                                 at=((2026, 12, 31, 0, 2),))
        self.assertEqual(back['P_two'], [(billing.PAYMENT, -800, False, None), (billing.PAYMENT, -800, False, None)])
        self.assertEqual(ends, self.played('Synthetic one check two bills, control', steps, drop={'P_two'})[1])
        steps = self.TWO_BILLS[:3] + [(when(11, 6, 9), 'pay', 'P3', 800), (when(11, 6, 10), 'pay', 'P1', 400),
                                      (when(11, 6, 11), 'pay', 'P2', 400)] + self.TWO_BILLS[5:]
        back, ends = self.played('Synthetic two part checks', steps + [
            (when(12, 5), 'reverse', 'P1', None), (when(12, 6), 'reverse', 'P2', None)])
        self.assertEqual(back, {'P1': [(billing.PAYMENT, -400, False, None)],
                                'P2': [(billing.PAYMENT, -400, False, None)]})
        self.assertEqual(ends, self.played('Synthetic two part checks, control', steps, drop={'P1', 'P2'})[1])
        self.assertEqual(ends[0][0][1:], (0, 0, 0, None))

    def test_a_credit_repaid_by_its_own_check_or_bonus_returned_first_is_in_use_again_beneath_the_refunds_money(self):
        # round 3, INT-r3-0-1: INT-r2-1-1's money in two acts - P0 (9 November) repays the credit, its one part in the
        # balance, or an $8.00 bonus does; P1 (10 November) pays October - October's document refunded on 11 November
        # (all of it into the balance: October was paid); then P0 or the bonus comes back before P1 - or P1 first, or
        # P0 before the refund, or after a check Q went into the balance and came back - before P0 came back or after
        # it (Q, reversed, counts as never recorded). The credit P0 repaid never sat above zero, so its reversal puts
        # it in use again beneath the refund's money and P1's part comes back from the balance: October owes nothing,
        # the credit is in use and no pause comes on 30 November - as the control, the same practice with neither
        ends = {}
        for shape in ('control', 'P0 first', 'P1 first', 'bonus first', 'P0 before the refund', 'Q in and back first',
                      'Q in and back after P0'):
            self.practice(f'Synthetic credit repaid apart, {shape}', monthly=False)
            self.monthly_with_october_owed()
            charge = Ledger.objects.get(account=self.account(), kind=billing.DOCUMENT_CHARGE, on_bill=True)
            if shape == 'control':
                self.refund(charge, 2026, 11, 11, 9)
            else:
                with now_at(2026, 11, 9, 9):
                    first = self.bonus(800) if shape == 'bonus first' else self.pay(800)
                with now_at(2026, 11, 10, 9):
                    second = self.pay(800, reference='Check 1002')
                self.assertEqual([(part.amount_cents, part.bill_period) for part in second.parts], [(800, OCTOBER)])
                acts = {'P0 first': ('refund', first, second), 'P1 first': ('refund', second, first),
                        'bonus first': ('refund', first, second), 'P0 before the refund': (first, 'refund', second),
                        'Q in and back first': ('refund', first, second),
                        'Q in and back after P0': ('refund', first, second)}
                for day, act in zip((11, 12, 13), acts[shape]):
                    if act == 'refund':
                        self.refund(charge, 2026, 11, day, 9)
                        if shape == 'Q in and back first':
                            with now_at(2026, 11, day, 12):
                                later = self.pay(800, reference='Check 1003')
                            with now_at(2026, 11, day, 15):
                                self.reverse(later, reason='returned_unpaid')
                        continue
                    with now_at(2026, 11, day, 9):
                        preview = billing.reversal(self.account(), act)
                        reversal = self.reverse(act, reason=billing.REVERSIBLE[act.kind][-1])
                        self.assertEqual(preview.after, self.figs())
                    self.assertEqual(parts_of(reversal), [(act.kind, -800, False, None, act.pk)])  # from the balance
                    if shape == 'Q in and back after P0' and act is first:
                        with now_at(2026, 11, day, 12):
                            later = self.pay(800, reference='Check 1003')
                        with now_at(2026, 11, day, 15):
                            self.reverse(later, reason='returned_unpaid')
            ends[shape] = self.owes(2026, 11, 30, 0, 1)
            with now_at(2026, 11, 30, 0, 1):
                billing.check_upload(self.membership())  # admitted
        self.assertEqual(ends['control'], ([(OCTOBER, 0, 'paid', date(2026, 11, 30))], -800, 800, 800, None))
        for key, end in ends.items():
            self.assertEqual(end, ends['control'], key)

    MWOO = [(when(10, 5), 'charge', 'pre', None), (when(10, 5, 9, 1), 'monthly', None, None),
            (when(10, 10), 'charge', 'octdoc', None), (when(11, 1, 0, 1), 'sweep', None, None)]

    def test_money_in_after_a_credit_check_leaves_its_credit_in_use_whichever_of_the_two_checks_returns_first(self):
        # round 3, INT-r3-0-1's guards, as this round reads them: money that came in after P0 - a bonus spent on a
        # document, a check S paying November's document, a check S paying half of October's two - stands where it was
        # recorded. P0's return puts the credit it repaid in use again (R4-19 3) and P1's return takes back the refund
        # money its check freed; so in either order the practice ends with $8.00 of credit in use and nothing on a bill
        # - never a bill reopened for a refunded document - and owes what the practice with neither check owes. (Read
        # as the practice with neither check, the later money would have repaid that credit and the debt would sit on
        # a bill; a reversal can reach that reading in one order only - P1 returned first finds P0's credit still
        # repaid - so it is not the rule: the two orders must end alike, INT-r3-0-2)
        guards = {
            'a bonus after P0, spent': [(when(11, 9), 'pay', 'P0', 800), (when(11, 9, 12), 'bonus', 'G', 800),
                                        (when(11, 10), 'pay', 'P1', 800), (when(11, 11), 'refund', 'octdoc', None),
                                        (when(11, 11, 15), 'charge', 'D', None)],
            'S pays November between': [(when(11, 9), 'pay', 'P0', 800), (when(11, 10, 8), 'charge', 'N', None),
                                        (when(11, 10), 'pay', 'P1', 800), (when(11, 10, 15), 'pay', 'S', 800),
                                        (when(11, 11), 'refund', 'octdoc', None)]}
        for shape, steps in guards.items():
            ends = {}
            for first, second in (('P0', 'P1'), ('P1', 'P0')):
                back, ends[first] = self.played(
                    f'Synthetic credit check guard, {shape}, {first} first', self.MWOO + steps + [
                        (when(11, 12), 'reverse', first, None), (when(11, 13), 'reverse', second, None)],
                    monthly=False, at=((2026, 11, 30, 0, 1), (2026, 12, 30, 0, 1)))
                self.assertEqual(back, {'P0': [(billing.PAYMENT, -800, False, None)],
                                        'P1': [(billing.PAYMENT, -800, False, None)]}, (shape, first))
            self.assertEqual(ends['P0'], ends['P1'], shape)
            (_bills, balance, credit, owed, paused), admitted = ends['P0'][-1]
            self.assertEqual((balance, credit, owed, paused, admitted), (-800, 800, 800, None, True), shape)
            neither = self.played(f'Synthetic credit check guard, {shape}, neither', self.MWOO + steps,
                                  drop={'P0', 'P1'}, monthly=False, at=((2026, 12, 30, 0, 1),))[1]
            self.assertEqual(neither[0][0][3], owed, shape)  # what is owed: the same as with neither check

    def test_money_spent_first_and_reversed_first_never_uses_up_the_refunds_money(self):
        # round 3, INT-r3-0-2: an $8.00 bonus (or a second check, Q) comes after the refund's money is in the balance,
        # and document B spends it first (other money first). Taken back first, it takes the balance into credit - the
        # bonus is taken back even if spent, the check's money never came (R4-19 3) - beneath the refund's money, so the
        # first check's return still takes that money: in either order the practice ends with $8.00 of credit in use,
        # as the control - the same practice with no first check (the bonus or Q given and taken back)
        ends = {}
        for extra in ('bonus', 'check'):
            why = 'entered_in_error' if extra == 'bonus' else 'returned_unpaid'
            for order in ('control', 'extra first', 'check first'):
                payment = self.refund_paid(order != 'control', f'Synthetic spent first, {extra}, {order}')
                with now_at(2026, 11, 22, 12):
                    money = self.bonus(800) if extra == 'bonus' else self.pay(800, reference='Check 1002')
                self.assertFalse(self.charged(2026, 11, 23, 9).on_bill)  # from the balance either way
                with now_at(2026, 12, 1, 0, 1):
                    billing.sweep()
                acts = {'control': [(money, why)], 'extra first': [(money, why), (payment, 'returned_unpaid')],
                        'check first': [(payment, 'returned_unpaid'), (money, why)]}[order]
                for day, (entry, reason) in zip((5, 6), acts):
                    with now_at(2026, 12, day, 9):
                        preview = billing.reversal(self.account(), entry)
                        reversal = self.reverse(entry, reason=reason)
                        self.assertEqual(preview.after, self.figs())
                    self.assertEqual(parts_of(reversal), [(entry.kind, -800, False, None, entry.pk)], (extra, order))
                ends[extra, order] = self.owes(2026, 12, 31, 0, 1)
                with now_at(2026, 12, 31, 0, 1):
                    billing.check_upload(self.membership())  # admitted: a practice that pays as it goes, in credit
        self.assertEqual(ends['bonus', 'control'], ([(NOVEMBER, 0, 'paid', date(2026, 12, 30))], -800, 800, 800, None))
        for key, end in ends.items():
            self.assertEqual(end, ends['bonus', 'control'], key)

    def test_money_that_comes_in_after_a_reversal_into_credit_repays_that_credit_first(self):
        # round 3, INT-r3-0-2's reach: a second $8.00 bonus given between the two reversals (5 December 15:00) repays
        # the credit the first bonus's return put in use, beneath the refund's money - so the check's return takes that
        # money and nothing is owed: never November owing again beside $8.00 in the balance. In either order, as the
        # control with no check
        ends = {}
        for order in ('control', 'bonus first', 'check first'):
            payment = self.refund_paid(order != 'control', f'Synthetic credit repaid, {order}')
            with now_at(2026, 11, 22, 12):
                bonus = self.bonus(800)
            self.assertFalse(self.charged(2026, 11, 23, 9).on_bill)
            with now_at(2026, 12, 1, 0, 1):
                billing.sweep()
            first, second = (payment, bonus) if order == 'check first' else (bonus, payment)
            with now_at(2026, 12, 5, 9):
                self.reverse(first, reason='returned_unpaid' if first is payment else 'entered_in_error')
            with now_at(2026, 12, 5, 15):
                self.bonus(800)
            if second is not None:
                with now_at(2026, 12, 6, 9):
                    reversal = self.reverse(second, reason='returned_unpaid' if second is payment else
                                            'entered_in_error')
                self.assertEqual(parts_of(reversal), [(second.kind, -800, False, None, second.pk)], order)
            ends[order] = self.owes(2026, 12, 31, 0, 1)
            with now_at(2026, 12, 31, 0, 1):
                billing.check_upload(self.membership())  # admitted: nothing is owed
        self.assertEqual(ends['control'], ([(NOVEMBER, 0, 'paid', date(2026, 12, 30))], 0, 0, 0, None))
        for key, end in ends.items():
            self.assertEqual(end, ends['control'], key)

    def spent_after(self, paid, name, *, second_bonus):
        """A, the check (with ``paid``) and A's refund as refund_paid; an $8.00 bonus (22 November 12:00); with
        ``second_bonus`` B spends it (23 November) before it is reversed (24 November) and a second $8.00 bonus comes
        (25 November), else it is reversed unspent (23 November); then document C (26 November) - from the balance
        with the check, on November's bill without it; the sweep (1 December); the check returned (5 December)."""
        payment = self.refund_paid(paid, name)
        with now_at(2026, 11, 22, 12):
            bonus = self.bonus(800)
        if second_bonus:
            self.assertFalse(self.charged(2026, 11, 23, 9).on_bill)
            with now_at(2026, 11, 24, 9):
                self.reverse(bonus)
            with now_at(2026, 11, 25, 9):
                self.bonus(800)
        else:
            with now_at(2026, 11, 23, 9):
                self.reverse(bonus)
        self.assertEqual(self.charged(2026, 11, 26, 9).on_bill, not paid)
        with now_at(2026, 12, 1, 0, 1):
            billing.sweep()
        if paid:
            with now_at(2026, 12, 5, 9):
                reversal = self.reverse(payment, reason='returned_unpaid')
            self.assertEqual(parts_of(reversal), [(billing.PAYMENT, -800, True, NOVEMBER, payment.pk)])
        return self.owes(2026, 12, 31, 0, 1)

    def test_a_bonus_taken_back_before_a_charge_spends_the_refunds_money_leaves_the_debt_on_the_bill(self):
        # round 3, INT-r3-0-2's guards: a bonus reversed unspent takes the money above the refund's first; a bonus
        # spent and reversed, then a second bonus that repays the credit - in both, document C then spends the refund's
        # money (nothing else is left), so the check's return goes back on November's bill, as the control
        for second_bonus in (False, True):
            ends = {paid: self.spent_after(paid, f'Synthetic bonus back then C, {second_bonus}, paid {paid}',
                                           second_bonus=second_bonus) for paid in (True, False)}
            self.assertEqual(ends[True], ([(NOVEMBER, 800, 'overdue', date(2026, 12, 30))], 0, 0, 800,
                                          billing.BILL_OVERDUE), second_bonus)
            self.assertEqual(ends[True], ends[False], second_bonus)

    def test_refund_money_that_repaid_credit_or_a_spent_bonus_taken_back_comes_back_with_the_money_that_comes_in(self):
        # round 3, INT-r3-1-0: November's document A paid by P1. (a) The practice switches to prepaid, document X goes
        # on credit, A is refunded into the balance - its money repays X's credit - and then $8.00 comes in: a check P2,
        # a bonus, or X refunded. (b) A refunded into the balance, a bonus spent first by document X and taken back -
        # the refund's money covers it - then P2. (c) prepaid: A's refund money spent by a prepaid document Y, then P2.
        # Without P1 that money would have repaid X's credit (or the bonus's, or Y's), so P1's return takes A's refund
        # money from the balance and November is never reopened beside it - with P2 also returned, the credit is in use
        # again. Each as the control, P1 never recorded
        prepaid = [(when(11, 20), 'charge', 'A', None), (when(11, 21), 'pay', 'P1', 800),
                   (when(11, 22, 12), 'prepaid', None, None), (when(11, 23), 'charge', 'X', None),
                   (when(11, 25), 'refund', 'A', None)]
        bonus = [(when(11, 20), 'charge', 'A', None), (when(11, 21), 'pay', 'P1', 800),
                 (when(11, 22, 9), 'refund', 'A', None), (when(11, 22, 12), 'bonus', 'G', 800),
                 (when(11, 23), 'charge', 'X', None), (when(11, 24), 'reverse', 'G', None)]
        spender = [(when(11, 20), 'charge', 'A', None), (when(11, 21), 'pay', 'P1', 800),
                   (when(11, 22, 9), 'prepaid', None, None), (when(11, 22, 12), 'refund', 'A', None),
                   (when(11, 23), 'charge', 'Y', None)]
        sweep, p1, p2 = (when(12, 1, 0, 1), 'sweep', None, None), (when(12, 5), 'reverse', 'P1', None), (
            when(12, 6), 'reverse', 'P2', None)
        shapes = {'credit, a check': prepaid + [(when(11, 26), 'pay', 'P2', 800), sweep, p1],
                  'credit, a check, both returned': prepaid + [(when(11, 26), 'pay', 'P2', 800), sweep, p1, p2],
                  'credit, a bonus': prepaid + [(when(11, 26), 'bonus', 'G', 800), sweep, p1],
                  'credit, X refunded': prepaid + [(when(11, 26), 'refund', 'X', None), sweep, p1],
                  'a bonus taken back': bonus + [(when(11, 25), 'pay', 'P2', 800), sweep, p1],
                  'a bonus taken back, both returned': bonus + [(when(11, 25), 'pay', 'P2', 800), sweep, p1, p2],
                  'a prepaid spender': spender + [(when(11, 24), 'pay', 'P2', 800), sweep, p1],
                  'a prepaid spender, both returned': spender + [(when(11, 24), 'pay', 'P2', 800), sweep, p1, p2]}
        for shape, steps in shapes.items():
            back, ends = self.played(f'Synthetic refund money repaid credit, {shape}', steps,
                                     at=((2026, 12, 30, 0, 1),))
            self.assertEqual(back['P1'], [(billing.PAYMENT, -800, False, None)], shape)
            self.assertEqual(ends, self.played(f'Synthetic refund money repaid credit, {shape}, control', steps,
                                               drop={'P1'}, at=((2026, 12, 30, 0, 1),))[1], shape)
            self.assertEqual(ends[0][0][1:], (-800, 800, 800, None) if shape.endswith('both returned') else (
                0, 0, 0, None), shape)

    def test_a_closed_practice_is_never_told_to_pay_a_refunded_bill_beside_the_money_it_holds(self):
        # round 3, INT-r3-1-0's closed practice (R4-20): the credit shape with P2, P1 returned, the practice closed on 6
        # December; on 12 December it pays what it is told it owes. Told nothing - never $8.00 that would then sit in a
        # closed balance no act pays out - as the control
        steps = [(when(11, 20), 'charge', 'A', None), (when(11, 21), 'pay', 'P1', 800),
                 (when(11, 22, 12), 'prepaid', None, None), (when(11, 23), 'charge', 'X', None),
                 (when(11, 25), 'refund', 'A', None), (when(11, 26), 'pay', 'P2', 800),
                 (when(12, 1, 0, 1), 'sweep', None, None), (when(12, 5), 'reverse', 'P1', None)]
        ends = {}
        for drop in ((), ('P1',)):
            self.played(f'Synthetic closed after the return, {drop}', steps, drop=drop, at=())
            with now_at(2026, 12, 6, 9):
                disposal.close(self.ws.pk, by='Synthetic Operator', reason='Synthetic: the practice asked to close.')
            with now_at(2026, 12, 12, 9):
                told = billing.owed_cents(self.account())
                if told:
                    self.pay(told, reference='Check 1004')
                ends[drop] = (told, self.figs().balance_cents, billing.owed_cents(self.account()))
        self.assertEqual(ends[()], (0, 0, 0))
        self.assertEqual(ends[()], ends[('P1',)])

    def test_another_checks_freed_money_given_back_by_a_refund_is_never_taken_for_a_later_payments_bill_part(self):
        # round 3, INT-r3-1-2: November's A paid by P1 and refunded into the balance; a bonus (or two documents while
        # prepaid) spends that money, the bonus is taken back, so the balance is $8.00 below zero; D goes on November's
        # bill; P3 ($16.00) puts $8.00 on November and repays the credit; Y, which had spent A's refund money, is
        # refunded - giving back money P1 freed, written before P3 was recorded, never P3's. P3's return takes its
        # November part back off November's bill, which owes again - never the debt left in credit, where a practice
        # that pays as it goes is never paused - as the control, P3 never recorded; and P3 then P1 returned end as the
        # practice with neither check
        start = [(when(11, 20), 'charge', 'A', None), (when(11, 21), 'pay', 'P1', 800),
                 (when(11, 22, 9), 'refund', 'A', None)]
        spend = {'a bonus': [(when(11, 22, 12), 'bonus', 'G', 800), (when(11, 23, 9), 'charge', 'X', None),
                             (when(11, 23, 10), 'charge', 'Y', None), (when(11, 24), 'reverse', 'G', None)],
                 'prepaid': [(when(11, 23, 8), 'prepaid', None, None), (when(11, 23, 9), 'charge', 'Y', None),
                             (when(11, 23, 10), 'charge', 'Z', None), (when(11, 23, 11), 'monthly', None, None)]}
        rest = [(when(11, 25), 'charge', 'D', None), (when(11, 26), 'pay', 'P3', 1600),
                (when(11, 27), 'refund', 'Y', None), (when(12, 1, 0, 1), 'sweep', None, None),
                (when(12, 5), 'reverse', 'P3', None)]
        for shape, steps in spend.items():
            back, ends = self.played(f'Synthetic later payment, {shape}', start + steps + rest,
                                     at=((2026, 12, 30, 0, 1),))
            self.assertEqual(back['P3'], [(billing.PAYMENT, -800, True, NOVEMBER),
                                          (billing.PAYMENT, -800, False, None)], shape)
            self.assertEqual(ends, self.played(f'Synthetic later payment, {shape}, control', start + steps + rest,
                                               drop={'P3'}, at=((2026, 12, 30, 0, 1),))[1], shape)
            self.assertEqual(ends[0][0][1:], (0, 0, 800, billing.BILL_OVERDUE), shape)
        steps = start + spend['a bonus'] + rest + [(when(12, 6), 'reverse', 'P1', None)]
        self.assertEqual(self.played('Synthetic later payment, both', steps, at=((2026, 12, 30, 0, 1),))[1],
                         self.played('Synthetic later payment, neither', steps, drop={'P1', 'P3'},
                                     at=((2026, 12, 30, 0, 1),))[1])

    def test_a_payment_recorded_after_a_split_refund_is_never_taken_back_from_that_refunds_money(self):
        # round 3, INT-r3-1-3: November's A ($8.00) part paid by P1, then refunded (what November still owed off the
        # bill, P1's freed money into the balance); D ($8.00) on November's bill; P3 pays November; P3 entered in error.
        # No refund came after P3, so none of P3 is in the balance: all of it goes back on November and P1's money stays
        # where the refund put it - as the control, P3 never recorded. (P1 $6.00, P2 $4.00, P3 $4.00: P3 had come back
        # from the balance alone, November never owed again, and nothing paused where the control pauses)
        for p1, p2, p3 in ((400, None, 800), (600, 400, 400)):
            ends = {}
            for paid in (True, False):
                self.practice(f'Synthetic later payment, P1 {p1}, paid {paid}')
                charge = self.charged(2026, 11, 20, 9)
                with now_at(2026, 11, 21, 9):
                    self.pay(p1)
                self.refund(charge, 2026, 11, 22, 9)
                self.charged(2026, 11, 23, 9)
                if p2:
                    with now_at(2026, 11, 23, 12):
                        self.pay(p2, reference='Check 1002')
                if paid:
                    with now_at(2026, 11, 24, 9):
                        payment = self.pay(p3, reference='Check 1003')
                with now_at(2026, 12, 1, 0, 1):
                    billing.sweep()
                if paid:
                    with now_at(2026, 12, 5, 9):
                        preview = billing.reversal(self.account(), payment)
                        reversal = self.reverse(payment)
                        self.assertEqual(parts_of(reversal), [(billing.PAYMENT, -p3, True, NOVEMBER, payment.pk)])
                        self.assertEqual(preview.after, self.figs())
                ends[paid] = self.owes(2026, 12, 30, 0, 1)
            self.assertEqual(ends[True], ends[False])

    def test_the_credit_a_payment_repaid_counts_only_beside_a_refund_of_its_own_bill_since_it(self):
        # round 3, INT-r3-1-2's repair of _repaid: October holds two documents; P ($16.00) repays the $8.00 of credit
        # and pays $8.00 of October; S ($4.00) pays $4.00 more of it; one document refunded - $4.00 off October, $4.00
        # into the balance; P returned. Its balance part repaid $8.00 of credit, but only $4.00 of refund money came
        # after it: October owes again $8.00 beside a balance of -$4.00, as the control (without P, S repaid that much
        # of the credit) - never the credit the payment repaid weighed in full, which took $4.00 of S's place from the
        # balance
        steps = [(when(10, 5), 'charge', 'pre', None), (when(10, 5, 9, 1), 'monthly', None, None),
                 (when(10, 10), 'charge', 'D1', None), (when(10, 12), 'charge', 'D2', None),
                 (when(11, 1, 0, 1), 'sweep', None, None), (when(11, 9), 'pay', 'P', 1600),
                 (when(11, 10), 'pay', 'S', 400), (when(11, 11), 'refund', 'D1', None)]
        back, ends = self.played('Synthetic repaid capped', steps + [(when(11, 12), 'reverse', 'P', None)],
                                 monthly=False, at=((2026, 11, 30, 0, 1),))
        self.assertEqual(back['P'], [(billing.PAYMENT, -800, True, OCTOBER), (billing.PAYMENT, -800, False, None)])
        self.assertEqual(ends, self.played('Synthetic repaid capped, control', steps, drop={'P'}, monthly=False,
                                           at=((2026, 11, 30, 0, 1),))[1])
        self.assertEqual(ends[0][0][1:], (-400, 400, 1200, billing.BILL_OVERDUE))
        # INT-r4-2-2: each of the cap's two filters alone decides. A refund of another bill's charge since P (October's
        # K1, paid by R; its money then spent by a prepaid C), or of P's own bill's charge before P (November's D0, paid
        # by R; its money then spent by two prepaid documents, the second into the credit P repays), never moved P's
        # money into the balance: November owes again $8.00 beside a balance of -$4.00, as each control - never $4.00
        # of November's debt moved into credit
        shapes = {
            'another bill since it': [
                (when(10, 3), 'charge', 'K1', None), (when(10, 4), 'pay', 'R', 800),
                (when(11, 1, 0, 1), 'sweep', None, None), (when(11, 2, 9), 'prepaid', None, None),
                (when(11, 2, 10), 'charge', 'pre', None), (when(11, 2, 11), 'monthly', None, None),
                (when(11, 10), 'charge', 'D1', None), (when(11, 12), 'charge', 'D2', None),
                (when(11, 15), 'pay', 'P', 1600), (when(11, 16), 'pay', 'S', 400),
                (when(11, 17), 'refund', 'D1', None), (when(11, 18), 'refund', 'K1', None),
                (when(11, 19, 9), 'prepaid', None, None), (when(11, 19, 10), 'charge', 'C', None),
                (when(11, 19, 11), 'monthly', None, None), (when(12, 1, 0, 1), 'sweep', None, None)],
            'its own bill before it': [
                (when(11, 3), 'charge', 'D0', None), (when(11, 4), 'pay', 'R', 800),
                (when(11, 5, 9), 'refund', 'D0', None), (when(11, 5, 12), 'prepaid', None, None),
                (when(11, 5, 13), 'charge', 'pre1', None), (when(11, 5, 14), 'charge', 'pre2', None),
                (when(11, 5, 15), 'monthly', None, None), (when(11, 10), 'charge', 'D1', None),
                (when(11, 12), 'charge', 'D2', None), (when(11, 15), 'pay', 'P', 1600),
                (when(11, 16), 'pay', 'S', 400), (when(11, 17), 'refund', 'D1', None),
                (when(12, 1, 0, 1), 'sweep', None, None)]}
        for name, shape in shapes.items():
            back, ends = self.played(f'Synthetic repaid capped, {name}', shape + [(when(12, 5), 'reverse', 'P', None)],
                                     at=((2026, 12, 30, 0, 1),))
            self.assertEqual(back['P'], [(billing.PAYMENT, -800, True, NOVEMBER), (billing.PAYMENT, -800, False, None)],
                             name)
            self.assertEqual(ends, self.played(f'Synthetic repaid capped, {name}, control', shape, drop={'P'},
                                               at=((2026, 12, 30, 0, 1),))[1], name)
            self.assertEqual(ends[0][0][1:], (-400, 400, 1200, billing.BILL_OVERDUE), name)

    def other_money_shape(self, shape, paid):
        """The refund's $8.00 in the balance (refund_paid); then, by ``shape``, other money and the charges that spend
        it, that money taken back on 24 November (no charge in that moment), and a refund or a bonus on 25 November.
        Answers the first check (None without it)."""
        payment = self.refund_paid(paid, f'Synthetic other money taken back, {shape}, paid {paid}')
        if shape == 'a charge before it':  # C0 spends a second check's money before the bonus comes
            with now_at(2026, 11, 22, 10):
                self.pay(800, reference='Check 1003')
            self.charged(2026, 11, 22, 11)
        with now_at(2026, 11, 22, 12):
            other = self.bonus(800) if shape in ('bonus', 'a charge before it', 'a bonus after it') else self.pay(
                800, reference='Check 1002')
        spent = [self.charged(2026, 11, 23, 9)]
        if shape in ('C1 refunded', 'C2 refunded'):
            with now_at(2026, 11, 23, 10):
                self.bonus(800)
            spent.append(self.charged(2026, 11, 23, 11))
        self.assertEqual([charge.on_bill for charge in spent], [False] * len(spent))  # all from the balance
        with now_at(2026, 11, 24, 9):
            self.reverse(other, reason='entered_in_error' if other.kind == billing.BONUS else 'returned_unpaid')
        if shape == 'a bonus after it':
            with now_at(2026, 11, 25, 9):
                self.bonus(800)
        else:
            self.refund(spent[1] if shape == 'C2 refunded' else spent[0], 2026, 11, 25, 9)
        with now_at(2026, 12, 1, 0, 1):
            billing.sweep()
        return payment

    def test_money_taken_back_after_a_charge_spent_it_leaves_the_refunds_money_to_its_check(self):
        # round 3, INT-r3-2-0: other money in the balance beside the refund's $8.00 (an $8.00 bonus or a second check),
        # spent first by the next document (other money first); that money taken back (24 November) takes the balance
        # into credit beneath the refund's money (a bonus is taken back even if spent; a returned check's money never
        # came, R4-19 3), and the money that comes in next - the spending document's refund, or a bonus - repays that
        # credit first. Every movement but the first check nets to nothing, so its return (5 December) takes the $8.00
        # from the balance: nothing owed, never paused - as the control, the same practice with no first check. Of two
        # charges since the money taken back, either may be the one refunded; a charge made before that money came
        # never spent it
        ends = {}
        for shape in ('bonus', 'check', 'a charge before it', 'C1 refunded', 'C2 refunded', 'a bonus after it'):
            for paid in (True, False):
                payment = self.other_money_shape(shape, paid)
                if paid:
                    with now_at(2026, 12, 5, 9):
                        preview = billing.reversal(self.account(), payment)
                        reversal = self.reverse(payment, reason='returned_unpaid')
                        self.assertEqual(preview.after, self.figs())
                    self.assertEqual(parts_of(reversal), [(billing.PAYMENT, -800, False, None, payment.pk)], shape)
                with now_at(2026, 12, 30, 0, 1):
                    billing.sweep()
                ends[shape, paid] = (self.owes(2026, 12, 5, 10), self.owes(2026, 12, 30, 0, 2))
            self.assertEqual(ends[shape, True], ends[shape, False], shape)
            self.assertEqual(ends[shape, True][1][1:], (0, 0, 0, None), shape)

    def test_a_second_check_on_the_same_bill_returned_first_takes_the_refunds_money_it_freed(self):
        # round 3, INT-r3-2-0's shape Z: November holds two documents, paid by P ($8.00) and then P2 ($16.00: $8.00 to
        # November, $8.00 into the balance); one document refunded into the balance; C charged from it; P2 returned
        # (24 November) - its November part back on the bill, its balance part from the balance; then a bonus (or C
        # refunded). The refund's money was the money P2 freed (without P, P2 would have paid all of November and the
        # refund still gone into the balance), and P2's return took it: P's return goes back on November's bill beside
        # the bonus, as the control, P never recorded. With P2 standing, P's return takes it from the balance, as its
        # control
        start = [(when(11, 20, 9), 'charge', 'A', None), (when(11, 20, 10), 'charge', 'D', None),
                 (when(11, 21, 9), 'pay', 'P', 800), (when(11, 21, 10), 'pay', 'P2', 1600),
                 (when(11, 22), 'refund', 'A', None), (when(11, 23), 'charge', 'C', None)]
        end = [(when(12, 1, 0, 1), 'sweep', None, None), (when(12, 5), 'reverse', 'P', None)]
        shapes = {'P2 returned, a bonus': ([(when(11, 24), 'reverse', 'P2', None),
                                            (when(11, 25), 'bonus', 'G', 800)], True),
                  'P2 returned, C refunded': ([(when(11, 24), 'reverse', 'P2', None),
                                               (when(11, 25), 'refund', 'C', None)], True),
                  'P2 stands, a bonus': ([(when(11, 25), 'bonus', 'G', 800)], False)}
        for shape, (middle, on_bill) in shapes.items():
            back, ends = self.played(f'Synthetic second check, {shape}', start + middle + end)
            self.assertEqual(back['P'], [(billing.PAYMENT, -800, on_bill, NOVEMBER if on_bill else None)], shape)
            self.assertEqual(ends, self.played(f'Synthetic second check, {shape}, control', start + middle + end,
                                               drop={'P'})[1], shape)

    def test_money_that_repaid_the_covered_credit_is_never_spent_before_the_acts_money(self):
        # round 3: other money that comes in while the act's money covers credit repays that credit - so a document
        # charged from the balance afterwards spends the act's money, and the act's return goes back on its bill, as
        # the control. (a) INT-r3-2-0's shape (a bonus spent by B and taken back, B refunded), then C charged; (b)
        # INT-r3-1-0's credit shape (A's refund money covers the credit a prepaid document used), then October's
        # document - paid by its own check - refunded into the balance, the practice back on pay as you go and D
        # charged. Each as the control, the act never recorded (C and D there go on November's bill)
        shapes = {
            'a refunded charge gives back other money': ('P', [
                (when(11, 20), 'charge', 'A', None), (when(11, 21), 'pay', 'P', 800),
                (when(11, 22, 9), 'refund', 'A', None), (when(11, 22, 12), 'bonus', 'G', 800),
                (when(11, 23), 'charge', 'B', None), (when(11, 24), 'reverse', 'G', None),
                (when(11, 25), 'refund', 'B', None), (when(11, 26), 'charge', 'C', None)]),
            "another bill's refund money": ('P1', [
                (when(10, 10), 'charge', 'O', None), (when(11, 1, 0, 1), 'sweep', None, None),
                (when(11, 5), 'pay', 'Q', 800), (when(11, 20), 'charge', 'A', None), (when(11, 21), 'pay', 'P1', 800),
                (when(11, 22, 12), 'prepaid', None, None), (when(11, 23), 'charge', 'X', None),
                (when(11, 25), 'refund', 'A', None), (when(11, 26, 9), 'refund', 'O', None),
                (when(11, 26, 12), 'monthly', None, None), (when(11, 27), 'charge', 'D', None)]),
            # (c) round 4, INT-r4-2-1: what a refunded charge gives back of another bill's refund money - a lot the
            # walk follows, where (a)'s bonus is money it does not: October's O, paid by Q, refunded into the balance
            # and spent by C; C refunded while A's refund money covers X's credit; as (b), D then spends the act's money
            "a refunded charge gives back another bill's refund money": ('P1', [
                (when(10, 10), 'charge', 'O', None), (when(11, 1, 0, 1), 'sweep', None, None),
                (when(11, 5), 'pay', 'Q', 800), (when(11, 6), 'refund', 'O', None), (when(11, 7), 'charge', 'C', None),
                (when(11, 20), 'charge', 'A', None), (when(11, 21), 'pay', 'P1', 800),
                (when(11, 22, 12), 'prepaid', None, None), (when(11, 23), 'charge', 'X', None),
                (when(11, 25), 'refund', 'A', None), (when(11, 26, 9), 'refund', 'C', None),
                (when(11, 26, 12), 'monthly', None, None), (when(11, 27), 'charge', 'D', None)])}
        for shape, (act, steps) in shapes.items():
            steps = steps + [(when(12, 1, 0, 1), 'sweep', None, None), (when(12, 5), 'reverse', act, None)]
            back, ends = self.played(f'Synthetic covered credit repaid, {shape}', steps, at=((2026, 12, 30, 0, 1),))
            self.assertEqual(back[act], [(billing.PAYMENT, -800, True, NOVEMBER)], shape)
            self.assertEqual(ends, self.played(f'Synthetic covered credit repaid, {shape}, control', steps,
                                               drop={act}, at=((2026, 12, 30, 0, 1),))[1], shape)
            self.assertEqual(ends[0][0][1:], (0, 0, 800, billing.BILL_OVERDUE), shape)

    def test_two_reversals_end_alike_whichever_comes_first(self):
        # round 3 (the round's order scan): (a) October's two documents paid by P4 ($4.00) and P8 ($16.00: $12.00 to
        # October, $4.00 into the balance), both refunded into the balance beside other money (two bonuses): P8 then
        # P4 returned, or P4 then P8 - P8's part in the balance comes back from the other money it sits beside, never
        # from the refund's money P4's return then takes; (b) P3 ($24.00: $12.00 to October, $12.00 into the balance),
        # one of October's documents refunded into the balance, a bonus, three documents charged from the balance - the
        # refund's money spent before P3's own part in the balance - then P3 returned and the bonus taken back, in
        # either order: the bonus's return takes P3's part, never the refund's money it spent. Each pair ends alike
        shapes = {
            'two checks on one bill': [
                (when(10, 4), 'charge', 'A', None), (when(10, 7), 'charge', 'B', None),
                (when(10, 11), 'bonus', 'G', 800), (when(10, 12), 'pay', 'P4', 400), (when(10, 16), 'pay', 'P8', 1600),
                (when(10, 20), 'refund', 'A', None), (when(10, 22), 'refund', 'B', None),
                (when(10, 22, 10), 'bonus', 'G2', 800),
                (when(11, 1, 0, 1), 'sweep', None, None), (when(12, 1, 0, 1), 'sweep', None, None)],
            'a check whose part in the balance was spent': [
                (when(10, 5), 'charge', 'C0', None), (when(10, 6), 'pay', 'P1', 400),
                (when(10, 9), 'charge', 'C2', None),
                (when(10, 12, 9), 'pay', 'P3', 2400), (when(10, 12, 10), 'refund', 'C2', None),
                (when(10, 12, 11), 'bonus', 'G5', 800), (when(10, 15), 'charge', 'C7', None),
                (when(10, 17, 9), 'charge', 'C8', None), (when(10, 17, 10), 'charge', 'C9', None),
                (when(10, 19), 'charge', 'C10', None), (when(11, 1, 0, 1), 'sweep', None, None),
                (when(12, 1, 0, 1), 'sweep', None, None)]}
        pairs = {'two checks on one bill': ('P8', 'P4'), 'a check whose part in the balance was spent': ('P3', 'G5')}
        for shape, steps in shapes.items():
            first, second = pairs[shape]
            ends = [self.played(f'Synthetic two reversals, {shape}, {one} first', steps + [
                (when(12, 5), 'reverse', one, None), (when(12, 6), 'reverse', two, None)])[1]
                    for one, two in ((first, second), (second, first))]
            self.assertEqual(ends[0], ends[1], shape)

    # --- round 4 of the integration's refutation -----------------------------------------------------------------

    R4_SPEND = [(when(10, 10), 'charge', 'cA', None), (when(11, 1, 0, 1), 'sweep', None, None),
                (when(11, 2), 'pay', 'A', 800), (when(11, 3), 'charge', 'c1', None),
                (when(11, 4), 'charge', 'c2', None), (when(11, 5), 'refund', 'cA', None),
                (when(11, 6), 'pay', 'PE', 800), (when(11, 7), 'pay', 'PZ', 800),
                (when(11, 8), 'refund', 'c1', None), (when(11, 9), 'reverse', 'PE', None),
                (when(11, 10), 'refund', 'c2', None), (when(11, 11), 'charge', 'C', None),
                (when(12, 1, 0, 1), 'sweep', None, None), (when(12, 5), 'reverse', 'A', None)]

    def test_a_spend_after_an_earlier_reversal_reads_that_bills_other_lots_as_other_money(self):
        # round 4, INT-r4-0-0: October's cA paid by A and refunded into the balance (A's money); November's c1 and c2
        # paid by PE and PZ; c1 refunded, PE returned (its $8.00 from the balance), c2 refunded - after PE's return
        # (the finding) or before it (the verifier's V2) - and C charged from the balance. The November money left is
        # PZ's, other money to A's walk, so C spent it and A's return takes A's $8.00 from the balance: nothing owed,
        # never paused, as the control (A never recorded) - never October reopened beside that $8.00
        later = sorted([(when(11, 8, 10), 'refund', 'c2', None) if step[1:3] == ('refund', 'c2') else step
                        for step in self.R4_SPEND], key=lambda step: step[0])
        for shape, steps in (('refunded after the reversal', self.R4_SPEND), ('left by the reversal', later)):
            back, ends = self.played(f'Synthetic a spend after a reversal, {shape}', steps)
            self.assertEqual(back['A'], [(billing.PAYMENT, -800, False, None)], shape)
            self.assertEqual(ends, self.played(f'Synthetic a spend after a reversal, {shape}, control', steps,
                                               drop={'A'})[1], shape)
            self.assertEqual(ends[0][0][1:], (0, 0, 0, None), shape)
            self.assertTrue(ends[0][1], shape)

    def test_an_earlier_reversal_is_ranked_by_what_it_took_never_its_whole_month(self):
        # round 4, INT-r4-0-1: October paid by A, its document refunded into the balance; November's two documents paid
        # by PE and PZ, both refunded into the balance; C charged from it. PE returned took $8.00 of November's $16.00
        # back from the balance; the other $8.00 (PZ's) is other money to A's walk, spent before A's own - so A then PE
        # and PE then A both take from the balance and end as the practice with neither check: nothing owed, never
        # paused
        steps = [step for step in self.R4_SPEND if step[1] != 'reverse']
        control = self.played('Synthetic ranked by what it took, control', steps, drop={'A', 'PE'})[1]
        self.assertEqual(control, [(([(NOVEMBER, 0, 'paid', date(2026, 12, 30)),
                                      (OCTOBER, 0, 'paid', date(2026, 11, 30))], 0, 0, 0, None), True)])
        for first, second in (('PE', 'A'), ('A', 'PE')):
            back, ends = self.played(f'Synthetic ranked by what it took, {first} first', steps + [
                (when(12, 5), 'reverse', first, None), (when(12, 6), 'reverse', second, None)])
            self.assertEqual(back, {'PE': [(billing.PAYMENT, -800, False, None)],
                                    'A': [(billing.PAYMENT, -800, False, None)]}, first)
            self.assertEqual(ends, control, first)

    def test_an_earlier_reversal_takes_its_own_checks_refund_money_never_the_later_checks(self):
        # round 4, INT-r4-0-1's second half and INT-r4-0-3 (the lens's order-scan seeds 53 and 3, cut to their acts):
        # October's C2 part paid by a $4.00 check P3, C2 refunded ($4.00 off the bill, $4.00 into the balance: P3's
        # money); C6 on October's bill (the balance below its price) paid by an $8.00 check P11 and refunded ($8.00
        # into the balance: P11's money - P3's was already freed). P3's return takes its own $4.00, never P11's refund
        # money, so the two returns end alike in either order, as the practice with neither check - with a bonus and a
        # document charged from the balance between (the seed's shape), and without
        steps = [(when(10, 4, 9, 2), 'charge', 'C2', None), (when(10, 4, 9, 3), 'pay', 'P3', 400),
                 (when(10, 6), 'refund', 'C2', None), (when(10, 7), 'charge', 'C6', None),
                 (when(10, 11), 'bonus', 'G', 1600), (when(10, 13), 'pay', 'P11', 800),
                 (when(10, 15), 'charge', 'C13', None), (when(10, 17), 'refund', 'C6', None),
                 (when(11, 1, 0, 1), 'sweep', None, None), (when(12, 1, 0, 1), 'sweep', None, None)]
        plain = [step for step in steps if step[2] not in ('G', 'C13')]
        for shape, script in (('with a bonus and a document between', steps), ('two checks alone', plain)):
            control = self.played(f'Synthetic its own check, {shape}, control', script, drop={'P3', 'P11'})[1]
            for first, second in (('P3', 'P11'), ('P11', 'P3')):
                back, ends = self.played(f'Synthetic its own check, {shape}, {first} first', script + [
                    (when(12, 5), 'reverse', first, None), (when(12, 6), 'reverse', second, None)])
                self.assertEqual(back, {'P3': [(billing.PAYMENT, -400, False, None)],
                                        'P11': [(billing.PAYMENT, -800, False, None)]}, (shape, first))
                self.assertEqual(ends, control, (shape, first))
                if script is plain:
                    self.assertEqual(ends[0][0][1:], (0, 0, 0, None), first)

    def test_money_an_earlier_reversal_left_in_a_lot_it_took_part_of_is_other_money_after_it(self):
        # round 4, INT-r4-0-0's other half (the verifier's window): November paid by PE ($4.00) and PZ ($12.00), c1
        # refunded into the balance ($8.00: PE's $4.00 and PZ's), PE returned - its $4.00 taken from that lot - and a
        # $4.00 check Q into the balance, after PE's return or before it; then C charged from the balance. A spend
        # after PE's return reads what PE left of the lot (PZ's money) as other money, spent before A's: A's return
        # takes its $8.00 from the balance and the practice ends as the control - never October owing $4.00 beside the
        # $4.00 the balance still holds
        start = [step for step in self.R4_SPEND[:6]] + [
            (when(11, 6), 'pay', 'PE', 400), (when(11, 7), 'pay', 'PZ', 1200), (when(11, 8), 'refund', 'c1', None)]
        end = [(when(11, 11), 'charge', 'C', None), (when(12, 1, 0, 1), 'sweep', None, None),
               (when(12, 5), 'reverse', 'A', None)]
        for shape, middle in (('the check after the return', [(when(11, 9), 'reverse', 'PE', None),
                                                               (when(11, 10), 'pay', 'Q', 400)]),
                              ('the check before it', [(when(11, 8, 12), 'pay', 'Q', 400),
                                                       (when(11, 9), 'reverse', 'PE', None)])):
            steps = start + middle + end
            back, ends = self.played(f'Synthetic what a reversal left, {shape}', steps)
            self.assertEqual(back['A'], [(billing.PAYMENT, -800, False, None)], shape)
            self.assertEqual(ends, self.played(f'Synthetic what a reversal left, {shape}, control', steps,
                                               drop={'A'})[1], shape)
            self.assertEqual(ends[0][0][1:], (0, 0, 0, None), shape)

    def test_two_earlier_reversals_of_one_bill_each_took_their_own_refund_money(self):
        # round 4 (the repair's integration of INT-r4-0-1): October paid by A, its document refunded into the balance;
        # November's two documents paid by PE and PZ, both refunded into the balance; C charged from it; then PE and
        # PZ returned, in either order, each taking its $8.00 from the balance - PZ's walk read C as spending A's
        # money (other money first) and took its own. Each earlier reversal took its own refund money, the second
        # never the lot the first took, so A's walk reads C as PZ's did: A's part goes back on October's bill, the same
        # total as the practice without A (which owes November's $8.00) - never A's money read as covering credit, the
        # debt then in credit and the practice not paused
        start = [step for step in self.R4_SPEND[:8]] + [(when(11, 8), 'refund', 'c1', None),
                                                        (when(11, 10), 'refund', 'c2', None),
                                                        (when(11, 11), 'charge', 'C', None)]
        ends = {}
        for first, second in (('PE', 'PZ'), ('PZ', 'PE')):
            steps = start + [(when(11, 12), 'reverse', first, None), (when(11, 13), 'reverse', second, None),
                             (when(12, 1, 0, 1), 'sweep', None, None), (when(12, 5), 'reverse', 'A', None)]
            back, ends[first] = self.played(f'Synthetic two reversals of one bill, {first} first', steps)
            self.assertEqual(back, {'PE': [(billing.PAYMENT, -800, False, None)],
                                    'PZ': [(billing.PAYMENT, -800, False, None)],
                                    'A': [(billing.PAYMENT, -800, True, OCTOBER)]}, first)
            self.assertEqual(ends[first], [(([(NOVEMBER, 0, 'paid', date(2026, 12, 30)),
                                              (OCTOBER, 800, 'overdue', date(2026, 12, 20))], 0, 0, 800,
                                             billing.BILL_OVERDUE), False)], first)
        control = self.played('Synthetic two reversals of one bill, control', steps, drop={'A'})[1]
        self.assertEqual(control[0][0][1:], ends['PE'][0][0][1:])  # the same total owed, the same pause

    def test_a_refunded_charge_gives_back_the_acts_balance_part_and_a_bonus_beside_it_never_pays_the_bill(self):
        # round 4, INT-r4-2-0 (the walk's line: a refunded charge from the balance gives back the act's balance part it
        # spent - its mutant had survived every module): P pays November's A ($8.00) and puts the rest into the
        # balance; C1 spends $8.00 of that rest and is refunded; A is refunded into the balance (the money P freed) and
        # C2 spends it (the act's own lots before its balance part); then a bonus. P returned unpaid takes its November
        # part back on its bill, never from the bonus beside its balance part - as the control, P never recorded:
        # November owes $8.00, paused from 30 December, the bonus's $8.00 in the balance. P's rest is spent whole by C1
        # ($16.00) or in part ($24.00: what the refund gives back is added to what is left)
        for cents in (1600, 2400):
            steps = [(when(11, 20), 'charge', 'A', None), (when(11, 21), 'pay', 'P', cents),
                     (when(11, 22), 'charge', 'C1', None), (when(11, 23), 'refund', 'C1', None),
                     (when(11, 24), 'refund', 'A', None), (when(11, 25), 'charge', 'C2', None),
                     (when(11, 26), 'bonus', 'G', 800), (when(12, 1, 0, 1), 'sweep', None, None),
                     (when(12, 5), 'reverse', 'P', None)]
            back, ends = self.played(f'Synthetic refunded charge, its balance part back, {cents}', steps)
            self.assertEqual(back['P'], [(billing.PAYMENT, -800, True, NOVEMBER),
                                         (billing.PAYMENT, 800 - cents, False, None)], cents)
            self.assertEqual(ends, self.played(f'Synthetic refunded charge, its balance part back, {cents}, control',
                                               steps, drop={'P'})[1], cents)
            self.assertEqual(ends, [(([(NOVEMBER, 800, 'overdue', date(2026, 12, 30))], 800, 0, 800,
                                      billing.BILL_OVERDUE), False)], cents)

    def test_a_returned_check_whose_refund_money_a_document_spent_leaves_a_later_checks_money_where_it_was_recorded(
            self):
        # round 4, INT-r4-0-2 and INT-r4-1-0 (the spending order's recorded trade - CONTRACT P2 amendment 5; round 2's
        # L3, held with R4-23 by R4-26): a check P2 ($24.00: $8.00 to October, $16.00 into the balance), October's
        # document refunded into the balance, a document charged from the balance - it spends P2's refund money before
        # P2's own part - then a later check into the balance, nothing owed. P2 returned alone: October owes again
        # beside the later check's money and pauses from 20 December, where the practice without P2 has that check
        # paying October (a later payment is never taken in the refund money's place, round 2's S2). Both checks
        # returned, in either order: October owes $8.00, as the practice with neither (but for D509 9's pause day) -
        # never the debt in credit of a practice that pays as it goes, which a reading ending P2 alone as its control
        # leaves when P2 is returned first. The later check is $8.00 (lens 0's M) or $32.00 (lens 1's)
        for later, at_once in ((800, True), (3200, False)):
            steps = [(when(10, 3, 9, 0), 'charge', 'C0', None), (when(10, 3, 9, 2), 'pay', 'P2', 2400),
                     (when(10, 3, 9, 3), 'refund', 'C0', None), (when(10, 9), 'charge', 'C8', None),
                     (when(10, 13), 'pay', 'P10', later), (when(11, 1, 0, 1), 'sweep', None, None),
                     (when(12, 1, 0, 1), 'sweep', None, None)]
            if not at_once:  # lens 1's: the check a day after its document, the refund an hour after the check
                steps[1:3] = [(when(10, 13), 'pay', 'P2', 2400), (when(10, 13, 10), 'refund', 'C0', None)]
                steps[3:5] = [(when(10, 14), 'charge', 'C8', None), (when(10, 16), 'pay', 'P10', later)]
            back, ends = self.played(f'Synthetic a later check beside, {later}', steps + [
                (when(12, 5), 'reverse', 'P2', None)])
            self.assertEqual(back['P2'], [(billing.PAYMENT, -800, True, OCTOBER),
                                          (billing.PAYMENT, -1600, False, None)], later)
            self.assertEqual(ends, [(([(OCTOBER, 800, 'overdue', date(2026, 12, 20))], later, 0, 800,
                                      billing.BILL_OVERDUE), False)], later)
            neither = self.played(f'Synthetic a later check beside, {later}, neither', steps, drop={'P2', 'P10'})[1]
            self.assertEqual(neither, [(([(OCTOBER, 800, 'overdue', date(2026, 11, 30))], 0, 0, 800,
                                         billing.BILL_OVERDUE), False)], later)
            for (one, two), day in ((('P2', 'P10'), date(2026, 12, 20)), (('P10', 'P2'), date(2026, 12, 21))):
                self.assertEqual(self.played(f'Synthetic a later check beside, {later}, {one} first', steps + [
                    (when(12, 5), 'reverse', one, None), (when(12, 6), 'reverse', two, None)])[1],
                    [(([(OCTOBER, 800, 'overdue', day)], 0, 0, 800, billing.BILL_OVERDUE), False)], (later, one))

    def test_an_earlier_reversal_whose_first_refund_money_a_document_spent_took_its_later_lot(self):
        # round 4 (the repair's cycle search, INT-r4-0-3's verifier's seed 6): October's C0 paid by P1 ($8.00) and
        # refunded into the balance, then spent by C1; C2 on the bill, P2 pays $2.00 of it, C2 refunded - $6.00 off the
        # bill, $2.00 into the balance; C3 and C4 on the bill, P3 pays $4.00, C4 refunded. P1 and P2 returned, in either
        # order. P1's own walk read C1 as spending its first refund's money, so what P1's return took from the balance
        # was the later $2.00 - never that lot again, read as P2's money covering credit: both orders end as the
        # practice with neither check (October owes $12.00, nothing in the balance or in credit), the money compared
        steps = [(when(10, 3), 'charge', 'C0', None), (when(10, 4), 'pay', 'P1', 800),
                 (when(10, 5), 'refund', 'C0', None), (when(10, 6), 'charge', 'C1', None),
                 (when(10, 7), 'charge', 'C2', None),
                 (when(10, 8), 'pay', 'P2', 200), (when(10, 9), 'refund', 'C2', None),
                 (when(10, 10), 'charge', 'C3', None), (when(10, 11), 'charge', 'C4', None),
                 (when(10, 12), 'pay', 'P3', 400), (when(10, 13), 'refund', 'C4', None),
                 (when(11, 1, 0, 1), 'sweep', None, None), (when(12, 1, 0, 1), 'sweep', None, None)]

        def money(ends):  # each bill's owed amount, the balance, the credit in use and what is owed: no pause day
            figures = ends[0][0]
            return [(bill[0], bill[1]) for bill in figures[0]], figures[1:4]
        control = money(self.played('Synthetic its later lot, neither', steps, drop={'P1', 'P2'})[1])
        self.assertEqual(control, ([(OCTOBER, 1200)], (0, 0, 1200)))
        for first, second in (('P1', 'P2'), ('P2', 'P1')):
            ends = self.played(f'Synthetic its later lot, {first} first', steps + [
                (when(12, 5), 'reverse', first, None), (when(12, 6), 'reverse', second, None)])[1]
            self.assertEqual(money(ends), control, first)


# --- R4-20: a closed practice's money ---------------------------------------------------------------------------------

class ClosedPracticeMoneyTests(ReversalCase):
    def close(self):
        disposal.close(self.ws.pk, by='Synthetic Operator', reason='Synthetic: the practice asked to close.')

    def closed_with_two_bills_owed(self):
        """BC-r5-1-0's practice: pay as you go, November's $8 unpaid, closed on 3 December with a review running, whose
        round is written done and charged onto December's bill on 5 December."""
        with now_at(2026, 11, 1, 9):
            self.monthly()
        with now_at(2026, 11, 20, 9):
            self.end(self.upload(), Round.DONE)
        with now_at(2026, 12, 1, 0, 1):
            billing.sweep()
        with now_at(2026, 12, 2, 9):
            running = self.upload()
        with now_at(2026, 12, 3, 9):
            self.close()
        with now_at(2026, 12, 5, 9):
            self.end(running, Round.DONE)
        return running

    def test_a_closed_practices_payment_is_recorded_up_to_what_it_owes_and_refused_above(self):
        self.closed_with_two_bills_owed()
        with now_at(2026, 12, 12, 9):
            self.assertEqual(billing.owed_cents(self.account()), 1600)
            written = self.written()
            with self.assertRaises(billing.ActRefused) as refused:
                self.pay(2400)
            self.assertEqual((refused.exception.code, self.written()), ('closed', written))
            payment = self.pay(1600)
            self.assertEqual([(part.amount_cents, part.bill_period) for part in payment.parts],
                             [(800, NOVEMBER), (800, DECEMBER)])
            self.assertEqual(billing.owed_cents(self.account()), 0)
            with self.assertRaises(billing.ActRefused) as refused:
                self.pay(1)
            self.assertEqual(refused.exception.code, 'closed')
        with now_at(2027, 2, 1, 9):  # both bills paid: never overdue, never paused
            self.assertEqual([(bill.period, bill.state) for bill in billing.bills(self.account())],
                             [(DECEMBER, 'paid'), (NOVEMBER, 'paid')])
            self.assertIsNone(self.figs().paused)

    def test_a_closed_prepaid_practice_repays_the_credit_it_used_and_no_more(self):
        with now_at(2026, 11, 20, 9):
            self.end(self.upload(), Round.DONE)  # $8 of credit used
            self.close()
            with self.assertRaises(billing.ActRefused) as refused:
                self.pay(801)
            self.assertEqual(refused.exception.code, 'closed')
            self.assertEqual([(part.amount_cents, part.on_bill) for part in self.pay(800).parts], [(800, False)])
            self.assertEqual((self.figs().balance_cents, billing.owed_cents(self.account())), (0, 0))

    def test_a_closed_practices_payment_meets_amount_before_closed(self):
        with now_at(2026, 11, 20, 9):
            self.close()
            for amount in (0, -800, 800.0, True, billing.PAYMENT_MAX_CENTS + 1):
                with self.subTest(amount=amount), self.assertRaises(billing.ActRefused) as refused:
                    self.pay(amount)
                self.assertEqual(refused.exception.code, 'amount')

    def test_a_charge_written_after_the_close_is_refundable_and_one_written_before_it_is_not(self):
        running = self.closed_with_two_bills_owed()
        before, after = (Ledger.objects.get(kind=billing.DOCUMENT_CHARGE, bill_period=period)
                         for period in (NOVEMBER, DECEMBER))
        self.assertEqual(after.encounter_id, running.pk)
        with now_at(2026, 12, 12, 9):
            with self.assertRaises(billing.ActRefused) as refused:
                billing.refund_document(self.account(), entry=before, reason='review_failed', **self.acts())
            self.assertEqual(refused.exception.code, 'closed')
            refund = billing.refund_document(self.account(), entry=after, reason='review_failed', **self.acts())
            self.assertEqual([(part.amount_cents, part.bill_period) for part in refund.parts], [(800, DECEMBER)])
            self.assertEqual(billing.owed_cents(self.account()), 800)  # November's alone

    def test_a_closed_practices_payments_and_bonuses_are_reversible(self):
        self.closed_with_two_bills_owed()
        with now_at(2026, 12, 12, 9):
            payment = self.pay(1600)
            reversal = self.reverse(payment, reason='returned_unpaid')
            self.assertEqual([(row.amount_cents, row.bill_period) for row in reversal.parts],
                             [(-800, NOVEMBER), (-800, DECEMBER)])
            self.assertEqual(billing.owed_cents(self.account()), 1600)
            self.assertEqual([part.amount_cents for part in self.pay(1600, reference='Check 1002').parts], [800, 800])

    def test_a_bonus_given_before_the_close_is_reversible_after_it(self):
        with now_at(2026, 11, 20, 9):
            bonus = self.bonus(1600)
            self.end(self.upload(), Round.DONE)  # half of it spent
            self.close()
            reversal = self.reverse(bonus)
            self.assertEqual(parts_of(reversal), [(billing.BONUS, -1600, False, None, bonus.pk)])
            # taken back even if spent: the closed practice now owes the $8 it used, which a payment may repay
            self.assertEqual((self.figs().balance_cents, billing.owed_cents(self.account())), (-800, 800))
            self.assertEqual([part.amount_cents for part in self.pay(800).parts], [800])

    def test_every_other_act_of_a_closed_practice_stays_refused(self):
        with now_at(2026, 11, 20, 9):
            self.pay(4000)
            self.close()
            written = self.written()
            acts = {'a bonus': lambda: self.bonus(800),
                    'a credit limit': lambda: billing.set_credit_limit(self.account(), limit_cents=0,
                                                                       reason='closing', **self.acts()),
                    'a funds request': lambda: billing.request_funds(self.account(), amount_cents=800, by=self.owner,
                                                                     client_key=uuid.uuid4()),
                    'a method change': lambda: billing.change_method(self.account(), method=billing.MONTHLY,
                                                                     by=self.owner),
                    'a payment beyond what it owes': lambda: self.pay(800, reference='Check 1002')}
            for label, act in acts.items():
                with self.subTest(label), self.assertRaises(billing.ActRefused) as refused:
                    act()
                self.assertEqual(refused.exception.code, 'closed')
            self.assertEqual(self.written(), written)

    def test_an_act_on_a_practice_already_closed_takes_no_practice_or_encounter_lock(self):
        running = self.closed_with_two_bills_owed()
        charge = Ledger.objects.get(kind=billing.DOCUMENT_CHARGE, encounter=running)
        with now_at(2026, 12, 12, 9):
            for label, act in (('a payment', lambda: self.pay(800)),
                               ('a refund', lambda: billing.refund_document(self.account(), entry=charge,
                                                                            reason='review_failed', **self.acts())),
                               ('a reversal', lambda: self.reverse(Ledger.objects.filter(
                                   kind=billing.PAYMENT).order_by('created_at').first()))):
                with self.subTest(label), CaptureQueriesContext(connection) as queries:
                    act()
                locks = [query['sql'] for query in queries.captured_queries if 'FOR NO KEY UPDATE' in query['sql']]
                self.assertEqual(locks, [])
        # the control: a practice found open by the plain read still reads closed_at again under its row's lock
        other_ws = f.workspace('Synthetic open practice')
        with CaptureQueriesContext(connection) as queries:
            billing.record_payment(billing.account_for(other_ws, create=True), amount_cents=800, paid_by='check',
                                   reference='Check 9', received_on=timezone.now().date(), **self.acts())
        self.assertTrue([query['sql'] for query in queries.captured_queries
                         if 'FOR NO KEY UPDATE' in query['sql'] and '"studio_workspace"' in query['sql']])


@override_settings(BILLING='enforce')
class ClosedPracticePaymentRaceTests(TransactionTestCase):
    """R4-20 at the edge of a concurrent close: a payment whose plain read found the practice open, beside a close
    holding the practice's row, waits for the close, reads closed_at under the practice's row lock, and is then judged
    by the closed rule - recorded when it is within what the practice owes, refused 'closed' (writing nothing) above."""

    def setUp(self):
        self.ws = f.workspace('Synthetic closing practice')
        self.owner = f.member(self.ws, role=models.Membership.OWNER)
        self.reviewer = f.member(self.ws)
        self.operator = f.user('synthetic-closing-operator')
        self.account = billing.account_for(self.ws, create=True)
        membership = models.Membership.objects.get(user=self.reviewer, workspace=self.ws)
        with transaction.atomic():
            admission = billing.check_upload(membership)  # $8 of credit used: what the practice owes
            enc = f.encounter(self.ws, self.reviewer)
            f.paste(enc, self.reviewer)
            billing.record_billable(enc, admission)
            Round.objects.create(encounter=enc, revision=enc.current_revision, number=1, trigger=Round.UPLOAD,
                                 context={}, state=Round.DONE, finished_at=timezone.now())
        billing.settle_soon(enc.pk)

    def race(self, amount):
        out = {}
        held = Held(lambda flat: flat.startswith('UPDATE "studio_workspace" SET "closed_at"'), before=False)
        closer = started(out, 'close', lambda: disposal.close(self.ws.pk, by='Synthetic Operator',
                                                              reason='Synthetic: closing.').stage, held)
        self.assertTrue(held.reached.wait(30), 'the close never set closed_at')
        payer = started(out, 'act', lambda: billing.record_payment(
            self.account, amount_cents=amount, paid_by=billing.CHECK, reference='Check 4004',
            received_on=timezone.now().date(), requested_by='Dr Synthetic', by=self.operator, nonce=str(uuid.uuid4())))
        waits = lock_waits(payer)
        held.release.set()
        closer.join(60)
        payer.join(60)
        return out, waits

    def test_a_payment_within_what_it_owes_waits_for_the_close_and_is_recorded(self):
        out, waits = self.race(800)
        self.assertTrue(waits)
        self.assertEqual(out['close'], models.DisposalEvent.CLOSED)
        self.assertNotIsInstance(out['act'], Exception, out)
        closed_at = models.Workspace.objects.get(pk=self.ws.pk).closed_at
        self.assertGreater(Ledger.objects.get(kind=billing.PAYMENT).created_at, closed_at)
        self.assertEqual(billing.figures(billing.account_for(self.ws)).balance_cents, 0)

    def test_a_payment_beyond_what_it_owes_waits_for_the_close_and_is_refused_closed(self):
        out, waits = self.race(801)
        self.assertTrue(waits)
        self.assertEqual((type(out['act']), getattr(out['act'], 'code', None)), (billing.ActRefused, 'closed'))
        self.assertFalse(Ledger.objects.filter(kind=billing.PAYMENT).exists())


@override_settings(BILLING='enforce')
class ReversalRaceTests(TransactionTestCase):
    """Two operators reverse one payment at once with two forms (two nonces): the account's lock orders them, so one
    reverses it and the other is refused 'reversed' - never two reversals, never an IntegrityError."""

    def setUp(self):
        self.ws = f.workspace('Synthetic reversing practice')
        self.operator = f.user('synthetic-reversing-operator')
        self.account = billing.account_for(self.ws, create=True)
        self.payment = billing.record_payment(self.account, amount_cents=4000, paid_by=billing.CHECK,
                                              reference='Check 4004', received_on=timezone.now().date(),
                                              requested_by='Dr Synthetic', by=self.operator, nonce=str(uuid.uuid4()))

    def test_two_reversals_of_one_payment_at_once_reverse_it_once(self):
        out, gate = {}, threading.Barrier(2)

        def reverse():
            gate.wait(10)
            return billing.reverse_payment(self.account, entry=self.payment.pk, reason='entered_in_error',
                                           requested_by='Dr Synthetic', by=self.operator, nonce=str(uuid.uuid4()))
        threads = [started(out, name, reverse) for name in ('first', 'second')]
        for thread in threads:
            thread.join(60)
        answers = sorted(type(answer).__name__ for answer in out.values())
        self.assertEqual(answers, ['ActRefused', 'LedgerEntry'], out)
        refused = next(answer for answer in out.values() if isinstance(answer, billing.ActRefused))
        self.assertEqual(refused.code, 'reversed')
        self.assertEqual(Ledger.objects.filter(reverses__isnull=False).count(), 1)
        self.assertEqual(billing.figures(billing.account_for(self.ws)).paid_total_cents, 0)

    def test_the_database_holds_each_row_reversed_at_most_once(self):
        first = billing.reverse_payment(self.account, entry=self.payment, reason='entered_in_error',
                                        requested_by='Dr Synthetic', by=self.operator, nonce=str(uuid.uuid4()))
        with self.assertRaises(IntegrityError), transaction.atomic():
            Ledger.objects.create(account=self.account, kind=billing.PAYMENT, amount_cents=-4000, reverses=self.payment,
                                  actor_kind='system', idem_key=f'nonce:{uuid.uuid4()}')
        for label, fields in (('a positive payment naming a row', {'kind': billing.PAYMENT, 'amount_cents': 4000}),
                              ('a negative payment naming none', {'kind': billing.PAYMENT, 'amount_cents': -4000,
                                                                  'reverses': None}),
                              ('a charge naming a row', {'kind': billing.DOCUMENT_CHARGE, 'amount_cents': -800}),
                              ('a negative refund naming a row', {'kind': billing.REFUND, 'amount_cents': -800}),
                              # only a reversal's row on a bill reopens it (ledger_entry_reopens)
                              ('a payment reopening a bill', {'kind': billing.PAYMENT, 'amount_cents': 800,
                                                              'reverses': None, 'reopens': True, 'on_bill': True,
                                                              'bill_period': date(2026, 11, 1)}),
                              ('a reversal in the balance reopening', {'kind': billing.PAYMENT, 'amount_cents': -800,
                                                                       'reopens': True})):
            with self.subTest(label), self.assertRaises(IntegrityError), transaction.atomic():
                Ledger.objects.create(**{'account': self.account, 'actor_kind': 'system',
                                         'idem_key': f'nonce:{uuid.uuid4()}', 'reverses': first, **fields})


# --- the console's reverse form and act, and the practice's words (lane BS's surfaces, on lane BC's real tables) -----

@override_settings(BILLING='enforce', STORAGES=PLAIN_STATIC)  # the console's pages name their fonts by the static tag
class ConsoleReversalCase(r.CustomerCase, TestCase):
    """A practice (r.CustomerCase) with an owner, an operator signed in at the admin door with a recent key, and the
    console's billing pages and acts - studio.billing_console over studio.billing's own tables (lane BS's own suites
    play lane BC by a fake; these are the join's real-table tests of the two rulings)."""

    def setUp(self):
        super().setUp()
        self.owner = r.f.member(self.ws, role=models.Membership.OWNER)
        self.owner_client = self.client_for(self.owner)
        self.operator = r.f.user('platform-operator')
        self.console = ops.admin_client(self.operator)
        self.url = f'/ops/billing/{self.ws.pk}'
        self.account = billing.account_for(self.ws, create=True)

    def act(self, name, client=None, **fields):
        return (client or self.console).post(f'{self.url}/{name}', fields, secure=True,
                                             HTTP_REFERER=f'https://{settings.ADMIN_HOST}{self.url}')

    def page(self, **query):
        response = self.console.get(self.url, query)
        self.assertEqual(response.status_code, 200, response.content[:400])
        return html.unescape(response.content.decode())

    def assertBack(self, response, key, code):
        self.assertEqual(response.status_code, 303, response.content[:300])
        self.assertEqual(response['Location'], f'{self.url}?{key}={code}')

    def acts(self):
        return dict(by=self.operator, requested_by='Grace Mbeki, by phone', nonce=str(uuid.uuid4()))

    def pay(self, cents, **kwargs):
        given = {'paid_by': billing.CHECK, 'reference': 'CHK 1001', 'received_on': timezone.now().date(),
                 **self.acts(), **kwargs}
        return billing.record_payment(self.account, amount_cents=cents, **given)

    def charged(self, title='Synthetic colonoscopy note'):
        """A document of the practice uploaded and charged, as intake and the settle make one: its charge row."""
        with transaction.atomic():
            admission = billing.check_upload(models.Membership.objects.get(user=self.reviewer, workspace=self.ws))
            enc = r.f.encounter(self.ws, self.reviewer, title=title)
            r.f.paste(enc, self.reviewer)
            billing.record_billable(enc, admission)
            Round.objects.create(encounter=enc, revision=enc.current_revision, number=1, context={},
                                 trigger=Round.UPLOAD, state=Round.DONE, finished_at=timezone.now())
        billing.settle_soon(enc.pk)
        return Ledger.objects.get(kind=billing.DOCUMENT_CHARGE, encounter=enc)

    def monthly_payment_in_parts(self):
        """Pay as you go: this month's bill holds one $8.00 document, and a $40.00 check pays it and puts $32.00 in the
        balance (two rows)."""
        billing.change_method(self.account, method=billing.MONTHLY, by=self.owner)
        self.charged()
        payment = self.pay(4000)
        self.assertEqual([(part.amount_cents, part.on_bill) for part in payment.parts], [(800, True), (3200, False)])
        return payment

    def form_of(self, text):
        """The reverse form's fields as the page draws them (its hidden nonce and row, its action)."""
        drawn = re.search(r'<form class="stack" method="post" action="([^"]+)">(.*?)</form>',
                          text[text.index('id="reverse"'):], re.S)
        hidden = dict(re.findall(r'<input type="hidden" name="(?!csrfmiddlewaretoken)([a-z_]+)" value="([^"]*)">',
                                 drawn.group(2)))
        return drawn.group(1), hidden


class ConsoleReversalTests(ConsoleReversalCase):
    def test_the_reverse_form_shows_what_the_reversal_will_do_and_the_act_does_exactly_that(self):
        payment = self.monthly_payment_in_parts()
        month = billing.bill_period(timezone.now()).strftime('%B %Y')
        listed = self.page()
        self.assertEqual(listed.count('#reverse">Reverse</a>'), 2)  # each row of the payment offers it
        text = self.page(reverse=str(payment.parts[1].pk))
        self.assertIn('Reverse this payment', text)
        self.assertIn(f'The payment of $40.00 received on {timezone.now().date().isoformat()} (Check, CHK 1001)', text)
        for row in ('<tr><th>Taken back</th><td>$40.00</td></tr>', f'$8.00 from the {month} bill',
                    '$32.00 from the balance', f'<tr><th>Owed again</th><td>$8.00 on the {month} bill',
                    '<tr><th>Balance</th><td>$32.00 now · $0.00 after</td></tr>',
                    '<tr><th>Paid in total</th><td>$40.00 now · $0.00 after</td></tr>',
                    'Uploads stay open. A bill owed again pauses them from its pause day if it is not paid.'):
            self.assertIn(row, text)
        self.assertIn('<option value="returned_unpaid">Returned unpaid (the check or transfer did not clear)</option>',
                      text)
        action, hidden = self.form_of(text)
        self.assertEqual((action, hidden['reverses']), (f'{self.url}/payment', str(payment.pk)))
        before = billing.reversal(self.account, payment)
        self.assertBack(self.act('payment', reverses=hidden['reverses'], nonce=hidden['nonce'],
                                 reason='returned_unpaid', requested_by='Grace Mbeki, by phone'),
                        'done', 'payment_reversed')
        self.assertEqual(billing.figures(self.account), before.after)  # what the form showed is what was done
        reversal = Ledger.objects.filter(reverses__isnull=False).order_by('idem_key')
        self.assertEqual(sorted((row.amount_cents, row.on_bill, row.reverses_id) for row in reversal),
                         sorted([(-800, True, payment.parts[0].pk), (-3200, False, payment.parts[1].pk)]))
        event, = models.AuditEvent.objects.filter(event='billing.payment_reversed')
        self.assertEqual((event.actor_id, event.data['requested_by'], event.data['reason'], event.data['reverses']),
                         (self.operator.pk, 'Grace Mbeki, by phone', 'returned_unpaid', str(payment.pk)))
        self.assertEqual(console.describe(event)['what'], 'Operator reversed a payment')
        done = self.page(done='payment_reversed')
        self.assertIn(billing_console.DONE['payment_reversed'], done)
        # the console's ledger lists the reversal with who did it and who asked (operators only), and offers no
        # reversal of it or of the payment any more
        self.assertIn('Payment reversed: returned unpaid (the check or transfer did not clear)', done)
        self.assertIn(f'{self.operator.label()} ({self.operator.username})', done)
        self.assertIn('Requested by Grace Mbeki, by phone', done)
        self.assertEqual(done.count('#reverse">Reverse</a>'), 0)
        again = self.page(reverse=str(payment.pk))
        self.assertIn(billing_console.NOT_REVERSIBLE, again)
        self.assertNotIn('name="reverses"', again)

    def test_a_bonus_is_reversed_by_its_own_reverse_form_sent_as_drawn(self):
        # the bonus's half of the reverse form (R4-19 1, D509 7; round 1 of the integration's refutation, INT-r1-6-0:
        # no test drew it, so a form posting a bonus's reversal to the payment's route passed every suite): its words
        # and its route are the bonus's, and the form sent exactly as drawn - to its action, with its hidden row and
        # nonce - reverses the bonus (a payment's: above)
        bonus = billing.give_bonus(self.account, amount_cents=1600, reason='goodwill', note='', **self.acts())
        text = self.page(reverse=str(bonus.pk))
        self.assertIn('Reverse this bonus', text)
        action, hidden = self.form_of(text)
        self.assertEqual((action, hidden['reverses']), (f'{self.url}/bonus', str(bonus.pk)))
        sent = self.console.post(action, {**hidden, 'reason': 'entered_in_error', 'requested_by': 'Grace Mbeki'},
                                 secure=True, HTTP_REFERER=f'https://{settings.ADMIN_HOST}{self.url}')
        self.assertBack(sent, 'done', 'bonus_reversed')
        self.assertEqual([(row.kind, row.amount_cents) for row in Ledger.objects.filter(reverses=bonus)],
                         [(billing.BONUS, -1600)])

    def test_a_prepaid_practices_reverse_form_shows_its_funds_after_and_the_pause_at_once(self):
        # D509 7 and 9's parenthesis on a prepaid practice (round 1, INT-r1-6-1: the test above is a monthly one, whose
        # form draws neither the Available row nor the pause for funds): a $16.00 bonus spent on two documents leaves
        # $0.00 in the balance and $16.00 available on the credit of a practice that has paid nothing; reversing it
        # takes the $16.00 back into credit - nothing is left available and uploads pause at once. The form says so
        # before the act, and the act does exactly that
        bonus = billing.give_bonus(self.account, amount_cents=1600, reason='goodwill', note='', **self.acts())
        self.charged('Synthetic note one')
        self.charged('Synthetic note two')
        text = self.page(reverse=str(bonus.pk))
        self.assertIn('Reverse this bonus', text)
        for row in ('<tr><th>Balance</th><td>$0.00 now · -$16.00 after</td></tr>',
                    '<tr><th>Available</th><td>$16.00 now · $0.00 after <span class="muted">· enough for 0 documents · '
                    'using credit: $16.00 of $16.00</span></td></tr>',
                    '<tr><th>Credit limit</th><td>$16.00 now · $16.00 after</td></tr>',
                    '<tr><th>Uploads after</th><td>Uploads pause at once: what it has available, credit included, '
                    'falls below the price of one document.</td></tr>'):
            self.assertIn(row, text)
        action, hidden = self.form_of(text)
        self.assertEqual((action, hidden['reverses']), (f'{self.url}/bonus', str(bonus.pk)))
        before = billing.reversal(self.account, bonus)
        self.assertBack(self.act('bonus', reverses=hidden['reverses'], nonce=hidden['nonce'], reason='entered_in_error',
                                 requested_by='Grace Mbeki, by phone'), 'done', 'bonus_reversed')
        self.assertEqual(billing.figures(self.account), before.after)  # what the form showed is what was done
        self.assertEqual((before.after.available_cents, before.after.paused), (0, billing.NO_FUNDS))
        with self.assertRaises(billing.Refused) as refused:
            billing.check_upload(models.Membership.objects.get(user=self.reviewer, workspace=self.ws))
        self.assertEqual(refused.exception.code, billing.NO_FUNDS)

    def test_the_reverse_act_needs_the_key_requested_by_a_listed_reason_a_fresh_nonce_and_a_reversible_row(self):
        payment, bonus = self.pay(4000), billing.give_bonus(self.account, amount_cents=1600, reason='goodwill',
                                                            note='', **self.acts())
        charge = self.charged()
        other_ws = r.f.workspace('Synthetic other practice')
        other = billing.record_payment(billing.account_for(other_ws, create=True), amount_cents=800, paid_by='check',
                                       reference='CHK 9', received_on=timezone.now().date(), **self.acts())
        form = {'reverses': str(payment.pk), 'reason': 'entered_in_error', 'requested_by': 'Grace Mbeki, by phone',
                'nonce': str(uuid.uuid4())}
        stale = ops.admin_client(self.operator)
        session = stale.session
        session[request_meta.SESSION_SECOND_FACTOR_AT] = request_meta.epoch_seconds() - 3600
        session.save()
        written = Ledger.objects.count()
        response = self.act('payment', client=stale, **form)
        self.assertTrue(response['Location'].startswith('/login/second-factor?next='), response['Location'])
        refusals = (
            ('payment', {'requested_by': ''}, 'requested_by'), ('payment', {'requested_by': 'x' * 121}, 'requested_by'),
            ('payment', {'reason': 'because'}, 'reason'), ('payment', {'reason': ''}, 'reason'),
            ('bonus', {'reverses': str(bonus.pk), 'reason': 'returned_unpaid'}, 'reason'),
            ('payment', {'nonce': payment.idem_key.split(':')[1]}, 'reused'), ('payment', {'nonce': 'x'}, 'form'),
            ('payment', {'reverses': 'not-a-row'}, 'not_reversible'),
            ('payment', {'reverses': str(charge.pk)}, 'not_reversible'),
            ('payment', {'reverses': str(bonus.pk)}, 'not_reversible'),
            ('bonus', {'reverses': str(payment.pk)}, 'not_reversible'),
            ('payment', {'reverses': str(other.pk)}, 'not_reversible'))
        for route, changes, code in refusals:
            with self.subTest(route=route, changes=changes):
                self.assertBack(self.act(route, **{**form, 'nonce': str(uuid.uuid4()), **changes}), 'error', code)
        self.assertEqual(Ledger.objects.count(), written)  # every refusal wrote nothing
        self.assertBack(self.act('payment', **form), 'done', 'payment_reversed')
        self.assertBack(self.act('payment', **form), 'error', 'reused')  # the form sent twice
        self.assertBack(self.act('payment', **{**form, 'nonce': str(uuid.uuid4())}), 'error', 'reversed')
        self.assertBack(self.act('bonus', **{**form, 'reverses': str(bonus.pk), 'nonce': str(uuid.uuid4())}),
                        'done', 'bonus_reversed')
        self.assertEqual(Ledger.objects.count(), written + 2)
        self.assertEqual(models.AuditEvent.objects.filter(event__in=('billing.payment_reversed',
                                                                     'billing.bonus_reversed')).count(), 2)

    def test_a_nonce_lane_bc_finds_naming_another_act_is_answered_as_a_form_sent_again(self):
        # the console refuses a used nonce under the account's lock (_unused); one used at the same moment by another
        # practice's act reaches lane BC, whose writer raises ValueError('That key names another act.') under its key
        # lock (BC-r4-1-1) - answered 'reused', writing nothing, never a 500. _unused is stepped over here, as that race
        # passes it
        other = billing.give_bonus(billing.account_for(r.f.workspace('Synthetic other'), create=True),
                                   amount_cents=800, reason='goodwill', note='', **self.acts())
        payment = self.pay(800)
        written = Ledger.objects.count()
        with mock.patch.object(billing_console, '_unused'):
            response = self.act('payment', reverses=str(payment.pk), reason='entered_in_error', requested_by='Grace',
                                nonce=other.idem_key.split(':')[1])
        self.assertBack(response, 'error', 'reused')
        self.assertEqual(Ledger.objects.count(), written)

    def test_the_reverse_form_is_never_drawn_on_a_row_it_cannot_reverse(self):
        payment = self.pay(800)
        charge = self.charged()
        other = billing.record_payment(billing.account_for(r.f.workspace('Synthetic other'), create=True),
                                       amount_cents=800, paid_by='check', reference='CHK 9',
                                       received_on=timezone.now().date(), **self.acts())
        reversal = billing.reverse_payment(self.account, entry=payment, reason='entered_in_error', **self.acts())
        for label, raw in (('no row', str(uuid.uuid4())), ('not an id', 'nonsense'), ('a charge', str(charge.pk)),
                           ("another practice's", str(other.pk)), ('a reversal', str(reversal.pk)),
                           ('a payment reversed', str(payment.pk))):
            with self.subTest(label):
                text = self.page(reverse=raw)
                self.assertIn(billing_console.NOT_REVERSIBLE, text)
                self.assertNotIn('name="reverses"', text)

    def test_the_practice_reads_a_reversal_in_plain_words_never_who_did_it_or_who_asked(self):
        payment = self.monthly_payment_in_parts()
        bonus = billing.give_bonus(self.account, amount_cents=1600, reason='goodwill', note='', **self.acts())
        self.assertBack(self.act('payment', reverses=str(payment.pk), reason='returned_unpaid',
                                 requested_by='Grace Mbeki, by phone', nonce=str(uuid.uuid4())),
                        'done', 'payment_reversed')
        self.assertBack(self.act('bonus', reverses=str(bonus.pk), reason='entered_in_error',
                                 requested_by='Grace Mbeki, by phone', nonce=str(uuid.uuid4())),
                        'done', 'bonus_reversed')
        today, month = timezone.now().date(), billing.bill_period(timezone.now()).strftime('%B %Y')
        day = f'{today.day} {today.strftime("%B %Y")}'
        answer = self.owner_client.get('/api/billing')
        self.assertEqual(answer.status_code, 200, answer.content[:300])
        body = answer.json()
        rows = [(row['kind'], row['text'], row['detail'], row['amount_cents'], row['on_bill'])
                for row in body['ledger'] if row['amount_cents'] < 0 and row['kind'] in ('payment', 'bonus')]
        self.assertEqual(sorted(rows), sorted([
            ('bonus', 'Bonus reversed: entered in error', f'It reverses the bonus of $16.00 given on {day}.', -1600,
             False),
            ('payment', 'Payment reversed: returned unpaid (the check or transfer did not clear)',
             f'It reverses the payment of $40.00 received on {day} (Check, CHK 1001). $8.00 of $40.00, owed again on '
             f'the {month} bill.', -800, True),
            ('payment', 'Payment reversed: returned unpaid (the check or transfer did not clear)',
             f'It reverses the payment of $40.00 received on {day} (Check, CHK 1001). $32.00 of $40.00, taken back '
             'from the balance.', -3200, False)]))
        csv_text = self.owner_client.get('/api/billing/activity.csv').content.decode('utf-8')
        self.assertIn('Payment reversed: returned unpaid (the check or transfer did not clear): It reverses the '
                      'payment', csv_text)
        session = self.owner_client.get('/api/session').json()
        served = json.dumps(body) + csv_text + json.dumps(session)
        for never in ('Grace Mbeki', self.operator.username, self.operator.label(), 'platform-operator'):
            self.assertNotIn(never, served)
        # this month's bill owes its $8.00 again; nothing the practice reads trips the customer denylist
        self.assertEqual((body['billing']['bill']['amount_cents'], body['billing']['bill']['paid_cents']), (800, 0))
        sc = r.scan_customer()
        context = sc.scan_context()
        self.assertEqual([hit for hit in sc.scan_json(body, context) if hit['severity'] == 'hard'], [])
        words = [*billing_api.REVERSED_TEXT.values(), *billing_api.REVERSED_KIND.values(), billing_api.REVERSES_PAYMENT,
                 billing_api.REVERSES_BONUS, billing_api.REVERSAL_WHERE, billing_api.REVERSAL_BALANCE,
                 *billing.REVERSAL_REASONS.values()]
        self.assertEqual([(text, hit['id']) for text in words for hit in sc.scan_text(text, context, 'json')
                          if hit['severity'] == 'hard'], [])

    def test_the_practices_export_names_no_operator_and_carries_no_requested_by_or_limit_reason(self):
        # round 1, INT-r1-2-0 and INT-r1-5-0 (PLAN R4-15, R4-19 5 with D509 10, CONTRACT J2 and M): the end-of-contract
        # export's audit rows read an operator's billing act as CPT Studio's - an operator who also holds a membership
        # included - without its Requested by, and a credit limit's without its reason; the operators' own record keeps
        # all of it (D509 8), and a member's own act still names the member
        models.Membership.objects.create(user=self.operator, workspace=self.ws, role=models.Membership.VIEWER)
        billing.request_funds(self.account, amount_cents=4000, by=self.owner, client_key=uuid.uuid4())  # a member's
        payment = self.pay(4000)
        self.assertBack(self.act('payment', reverses=str(payment.pk), reason='returned_unpaid',
                                 requested_by='Ops Maria Lopez per bank NSF notice 77', nonce=str(uuid.uuid4())),
                        'done', 'payment_reversed')
        self.assertBack(self.act('credit-limit', use='own', limit='0.00', reason='late_payments',
                                 requested_by='Ticket 5521', nonce=str(uuid.uuid4())), 'done', 'credit_limit')
        kept = models.AuditEvent.objects.get(event='billing.payment_reversed').data['requested_by']
        self.assertEqual(kept, 'Ops Maria Lopez per bank NSF notice 77')
        with tempfile.TemporaryDirectory() as parent:
            out = Path(parent) / 'export'
            record_bundle.export_practice(self.ws, str(out))
            audit_csv = (out / 'audit.csv').read_text(encoding='utf-8')
            trail = json.loads((out / 'manifest.json').read_text(encoding='utf-8'))['audit_trail']
        rows = {row['event']: (row['by'], row['data']) for row in trail if row['event'].startswith('billing.')}
        self.assertEqual(rows['billing.funds_requested'][0], self.owner.label())  # a member's own act, named
        for event in ('billing.payment_recorded', 'billing.payment_reversed', 'billing.credit_limit_changed'):
            self.assertEqual(rows[event][0], 'CPT Studio', event)
            self.assertNotIn('requested_by', rows[event][1], event)
        self.assertEqual(rows['billing.payment_reversed'][1]['reason'], 'returned_unpaid')  # the practice reads it
        self.assertNotIn('reason', rows['billing.credit_limit_changed'][1])
        for never in ('Maria Lopez', 'Grace Mbeki', 'Ticket 5521', 'late_payments', self.operator.label()):
            self.assertNotIn(never, audit_csv)
            self.assertNotIn(never, json.dumps(trail))

    def test_a_reversed_payments_request_reads_unanswered_to_the_practice_and_the_console_again(self):
        request = billing.request_funds(self.account, amount_cents=4000, by=self.owner, client_key=uuid.uuid4())
        payment = self.pay(4000, funds_request=request)
        self.assertTrue(self.owner_client.get('/api/session').json()['billing']['funds_request']['answered'])
        self.assertIn(f'<tr><th>Funds last added</th><td>{timezone.now().date().isoformat()}</td></tr>', self.page())
        billing.reverse_payment(self.account, entry=payment, reason='returned_unpaid', **self.acts())
        self.assertFalse(self.owner_client.get('/api/session').json()['billing']['funds_request']['answered'])
        text = self.page()
        self.assertIn('Waiting for a payment', text)
        self.assertEqual(text.count(f'<option value="{request.pk}">'), 1)  # the payment form offers it again
        self.assertIn('<tr><th>Funds last added</th><td>Never</td></tr>', text)  # a reversed payment added nothing
        # recorded again - with the reversed payment's own reference, which blocks no other payment once reversed
        self.assertBack(self.act('payment', amount='40.00', paid_by=billing.CHECK, reference='CHK 1001',
                                 received_on=timezone.now().date().isoformat(), requested_by='Grace Mbeki',
                                 funds_request=str(request.pk), nonce=str(uuid.uuid4())), 'done', 'payment')
        self.assertTrue(self.owner_client.get('/api/session').json()['billing']['funds_request']['answered'])


class ConsoleClosedPracticeTests(ConsoleReversalCase):
    def test_a_closed_practice_takes_its_three_acts_and_no_other(self):
        billing.change_method(self.account, method=billing.MONTHLY, by=self.owner)
        before = self.charged('Synthetic note charged before the close')
        with transaction.atomic():  # a review running at the close
            admission = billing.check_upload(models.Membership.objects.get(user=self.reviewer, workspace=self.ws))
            running = r.f.encounter(self.ws, self.reviewer, title='Synthetic note charged after the close')
            r.f.paste(running, self.reviewer)
            billing.record_billable(running, admission)
            round_ = Round.objects.create(encounter=running, revision=running.current_revision, number=1, context={},
                                          trigger=Round.UPLOAD)
        bonus = billing.give_bonus(self.account, amount_cents=800, reason='goodwill', note='', **self.acts())
        disposal.close(self.ws.pk, by='Synthetic Operator', reason='Synthetic: the practice asked to close.')
        Round.objects.filter(pk=round_.pk).update(state=Round.DONE, finished_at=timezone.now())
        billing.settle_soon(running.pk)
        after = Ledger.objects.get(kind=billing.DOCUMENT_CHARGE, encounter=running)
        self.assertEqual(billing.owed_cents(self.account), 800)  # the bonus paid the first; the second is owed
        text = self.page()
        self.assertIn('It still owes $8.00: a payment of that or less is recorded, more is refused.', text)
        for act in ('payment', 'refund'):
            self.assertIn(f'action="{self.url}/{act}"', text)
        for act in ('bonus', 'credit-limit', 'method'):
            self.assertNotIn(f'action="{self.url}/{act}"', text)
        self.assertIn(f'<option value="{running.pk}">', text)  # the charge written after the close
        self.assertNotIn(f'<option value="{before.encounter_id}">', text)
        payment = {'paid_by': billing.CHECK, 'reference': 'CHK 2001', 'requested_by': 'Grace Mbeki',
                   'received_on': timezone.now().date().isoformat()}
        refund = {'reason': 'review_failed', 'requested_by': 'Grace Mbeki'}
        self.assertBack(self.act('payment', amount='8.01', nonce=str(uuid.uuid4()), **payment), 'error', 'closed')
        self.assertBack(self.act('refund', document=str(before.encounter_id), nonce=str(uuid.uuid4()), **refund),
                        'error', 'closed')
        self.assertBack(self.act('bonus', amount='800', reason='goodwill', note='', requested_by='Grace',
                                 nonce=str(uuid.uuid4())), 'error', 'closed')
        self.assertBack(self.act('payment', amount='8.00', nonce=str(uuid.uuid4()), **payment), 'done', 'payment')
        self.assertBack(self.act('refund', document=str(running.pk), nonce=str(uuid.uuid4()), **refund),
                        'done', 'refund')
        self.assertBack(self.act('bonus', reverses=str(bonus.pk), reason='entered_in_error', requested_by='Grace',
                                 nonce=str(uuid.uuid4())), 'done', 'bonus_reversed')
        self.assertEqual(Ledger.objects.filter(refund_of=after).count(), 1)
        self.assertFalse(Ledger.objects.filter(refund_of=before).exists())

    def test_a_closed_practices_page_never_says_its_uploads_open_or_pause_for_money(self):
        # round 1, INT-r1-1-5 (D509 7: the reverse form shows exactly what the reversal will do): a closed practice's
        # uploads are refused whatever its money (intake, D1), so its reverse form says so - never "Uploads stay open",
        # nor that a bill owed again pauses them - and its page says no money lets it upload again, nor when uploads
        # pause for a bill
        billing.change_method(self.account, method=billing.MONTHLY, by=self.owner)
        self.charged()
        payment = self.pay(800)
        disposal.close(self.ws.pk, by='Synthetic Operator', reason='Synthetic: the practice asked to close.')
        text = self.page(reverse=str(payment.pk))
        self.assertIn('<tr><th>Uploads after</th><td>Uploads stay refused: the practice is closed, whatever its '
                      'money.</td></tr>', text)
        self.assertIn('<tr><th>Owed again</th><td>$8.00 on the', text)
        for never in ('Uploads stay open', 'uploads pause from', 'lets it upload again', 'Nothing is refused while'):
            self.assertNotIn(never, text)
        with override_settings(BILLING='record'):  # the closed sentence under record too: its uploads are refused
            self.assertIn('Uploads stay refused: the practice is closed', self.page(reverse=str(payment.pk)))
        # a prepaid closed practice whose spent bonus is reversed: the form says nothing pauses for money, and once
        # its funds are below the price the page says nothing - no bonus, payment or limit lets a closed practice
        # upload again (R4-20.1: a bonus and a limit are refused for it)
        prepaid = r.f.workspace('Synthetic closed prepaid practice')
        reviewer = r.f.member(prepaid)
        account = billing.account_for(prepaid, create=True)
        bonus = billing.give_bonus(account, amount_cents=1600, reason='goodwill', note='', **self.acts())
        for _ in range(2):
            with transaction.atomic():
                admission = billing.check_upload(models.Membership.objects.get(user=reviewer, workspace=prepaid))
                enc = r.f.encounter(prepaid, reviewer, title='Synthetic note')
                r.f.paste(enc, reviewer)
                billing.record_billable(enc, admission)
                Round.objects.create(encounter=enc, revision=enc.current_revision, number=1, context={},
                                     trigger=Round.UPLOAD, state=Round.DONE, finished_at=timezone.now())
            billing.settle_soon(enc.pk)
        disposal.close(prepaid.pk, by='Synthetic Operator', reason='Synthetic: the practice asked to close.')
        url = f'/ops/billing/{prepaid.pk}'
        form = html.unescape(self.console.get(url, {'reverse': str(bonus.pk)}).content.decode())
        self.assertIn('Uploads stay refused: the practice is closed, whatever its money.', form)
        self.assertNotIn('Uploads pause at once', form)
        billing.reverse_bonus(account, entry=bonus, reason='entered_in_error', **self.acts())
        self.assertEqual(billing.figures(account).paused, billing.NO_FUNDS)  # what the figures read, money alone
        after = html.unescape(self.console.get(url).content.decode())
        self.assertNotIn('This practice cannot upload.', after)
        self.assertIn('This practice is closed', after)
        # the control: an open practice's reverse form reads as before
        self.assertBack(self.act('payment', reverses=str(payment.pk), reason='entered_in_error', requested_by='Grace',
                                 nonce=str(uuid.uuid4())), 'done', 'payment_reversed')
        other = r.f.workspace('Synthetic open practice')
        billing.change_method(billing.account_for(other, create=True), method=billing.MONTHLY, by=self.owner)
        self.assertIn('Uploads stay open.', billing_console.reverse_form(
            other, billing.account_for(other), str(billing.record_payment(
                billing.account_for(other), amount_cents=800, paid_by=billing.CHECK, reference='CHK 3', requested_by='G',
                received_on=timezone.now().date(), by=self.operator, nonce=str(uuid.uuid4())).pk))['uploads'])


# --- one key on two practices at once, at every keyed act's door (round 1 of the integration's refutation) ------------

ANOTHER_ACT = 'That key names another act.'
LEDGER_INSERT = 'INSERT INTO "studio_ledgerentry"'
KEY_LOCK = 'SELECT pg_advisory_xact_lock'


def raised_of(response):
    """The exception the server turned into ``response`` (a test client made with raise_request_exception=False keeps
    it), or None."""
    found = (getattr(response, 'exc_info', None) or (None, None, None))[1]
    return None if found is None else (type(found).__name__, str(found))


class ConsoleKeyOfAnotherPracticeTests(ConsoleReversalCase):
    """INT-r1-2-3 and INT-r1-3-1 (BC NEEDS 3.4, BUILD L4): a form nonce another practice's act keys at the same moment
    passes the console's own check (_unused: that act has not committed) and meets lane BC's key lock, whose writer
    then raises ValueError('That key names another act.'). The reversal answered it 'reused' (M34); the payment, the
    bonus and the credit limit let it out as a 500. M34's own pattern - _unused stepped over, as the race passes it -
    for the three; the race itself, nothing patched, below."""

    def test_a_nonce_lane_bc_finds_naming_another_act_is_answered_as_a_form_sent_again_on_every_keyed_form(self):
        other = billing.give_bonus(billing.account_for(r.f.workspace('Synthetic other'), create=True),
                                   amount_cents=800, reason='goodwill', note='', **self.acts())
        nonce = other.idem_key.split(':')[1]
        console = ops.admin_client(self.operator, raise_request_exception=False)
        today = timezone.now().date().isoformat()
        forms = {'payment': dict(amount='8.00', paid_by='check', reference='CHK 7001', received_on=today),
                 'bonus': dict(amount='800', reason='goodwill', note=''),
                 'credit-limit': dict(use='own', limit='40', reason='practice_asked')}
        written = Ledger.objects.count()
        for name, fields in forms.items():
            with self.subTest(form=name), mock.patch.object(billing_console, '_unused'):
                response = self.act(name, client=console, requested_by='Grace Mbeki', nonce=nonce, **fields)
                self.assertEqual((response.status_code, response.get('Location'), raised_of(response)),
                                 (303, f'{self.url}?error=reused', None))
        self.assertEqual(Ledger.objects.count(), written)


@override_settings(BILLING='enforce', STORAGES=PLAIN_STATIC)
class KeyOnTwoPracticesRaceTests(TransactionTestCase):
    """The same, raced on real connections with nothing patched (INT-r1-3-1): practice A's act is held just after its
    ledger INSERT - its transaction open, its account and key locks held - while practice B's form, or an owner's funds
    request now resolved to B, arrives with the same key through the whole stack (the test client's re-raise off, so
    the status read is the server's). B is seen waiting on lane BC's key lock (so it passed every check lane BS makes),
    then answered as a key used already - 303 ?error=reused in the console, 409 at the funds endpoint, as their
    committed controls are - writing nothing, while A's act stands."""

    def setUp(self):
        self.ws_a = f.workspace('Synthetic practice A')
        self.ws_b = f.workspace('Synthetic practice B')
        self.operator = f.user('synthetic-racing-operator')
        self.console = ops.admin_client(self.operator, raise_request_exception=False)
        self.a = billing.account_for(self.ws_a, create=True)
        self.b = billing.account_for(self.ws_b, create=True)

    def writer(self, name):
        acts = dict(requested_by='Synthetic contact, by phone', by=self.operator)
        return {
            'payment': lambda account, nonce: billing.record_payment(
                account, amount_cents=800, paid_by=billing.CHECK, reference='CHK 1001',
                received_on=timezone.now().date(), nonce=nonce, **acts),
            'bonus': lambda account, nonce: billing.give_bonus(account, amount_cents=800, reason='goodwill', note='',
                                                               nonce=nonce, **acts),
            'credit-limit': lambda account, nonce: billing.set_credit_limit(account, limit_cents=4000,
                                                                            reason='practice_asked', nonce=nonce,
                                                                            **acts),
        }[name]

    def form(self, name, nonce):
        return {'payment': {'amount': '8.00', 'paid_by': 'check', 'reference': 'CHK 2002',
                            'received_on': timezone.now().date().isoformat()},
                'bonus': {'amount': '800', 'reason': 'goodwill', 'note': ''},
                'credit-limit': {'use': 'own', 'limit': '40', 'reason': 'practice_asked'}}[name] | {
            'requested_by': 'Synthetic B contact', 'nonce': nonce}

    def written_b(self):
        return (Ledger.objects.filter(account_id=self.b.pk).count(),
                models.AuditEvent.objects.filter(workspace=self.ws_b, event__startswith='billing.').count(),
                models.BillingAccount.objects.get(pk=self.b.pk).credit_limit_cents)

    def held_while(self, first, send):
        """A's ``first`` (a callable) held after its ledger INSERT while ``send`` runs on another connection: (A's
        outcome, ``send``'s answer, the statements it was seen waiting on)."""
        out, answer = {}, {}
        held = Held(lambda flat: flat.startswith(LEDGER_INSERT), before=False)
        a = started(out, 'a', first, held)
        self.assertTrue(held.reached.wait(30), "A's act never reached its ledger INSERT")

        def run():
            try:
                answer['response'] = send()
            finally:
                connection.close()
        b = threading.Thread(target=run)
        b.start()
        waits = lock_waits(b, timeout=10)
        held.release.set()
        a.join(60)
        b.join(60)
        return out.get('a'), answer.get('response'), waits

    def test_the_consoles_keyed_forms_answer_reused_raced(self):
        for first, second in (('payment', 'payment'), ('bonus', 'bonus'), ('credit-limit', 'credit-limit'),
                              ('bonus', 'payment')):
            with self.subTest(first=first, second=second):
                nonce, before = str(uuid.uuid4()), self.written_b()
                done, response, waits = self.held_while(
                    lambda: self.writer(first)(self.a, nonce),
                    lambda: self.console.post(f'/ops/billing/{self.ws_b.pk}/{second}', self.form(second, nonce),
                                              secure=True,
                                              HTTP_REFERER=f'https://{settings.ADMIN_HOST}/ops/billing/{self.ws_b.pk}'))
                self.assertTrue(any(KEY_LOCK in statement for statement in waits), waits)  # a race, lane BC's lock
                self.assertIsInstance(done, models.LedgerEntry)  # A's act stands
                self.assertEqual((response.status_code, response.get('Location'), raised_of(response)),
                                 (303, f'/ops/billing/{self.ws_b.pk}?error=reused', None))
                self.assertEqual(self.written_b(), before)  # nothing written for B

    def test_the_funds_endpoint_answers_409_raced(self):
        owner = f.user('synthetic-racing-owner')
        in_a = models.Membership.objects.create(user=owner, workspace=self.ws_a, role=models.Membership.OWNER)
        models.Membership.objects.create(user=owner, workspace=self.ws_b, role=models.Membership.OWNER)
        key = str(uuid.uuid4())

        def post():
            client = Client(raise_request_exception=False)
            client.force_login(owner)
            ops.mark_signed_in(client, door='cpt')
            return client.post('/api/billing/funds-request', data=json.dumps({'amount_cents': 8000, 'client_key': key}),
                               content_type='application/json')
        before = self.written_b()

        def second():
            # another owner turned this owner's access to A off meanwhile: the server now resolves practice B
            models.Membership.objects.filter(pk=in_a.pk).update(active=False)
            return post()
        done, response, waits = self.held_while(post, second)
        self.assertTrue(any(KEY_LOCK in statement for statement in waits), waits)
        self.assertEqual(done.status_code, 201)
        self.assertEqual((response.status_code, raised_of(response)), (409, None))
        self.assertEqual(json.loads(response.content)['error'], billing_api.FUNDS_OTHER_PRACTICE)
        self.assertEqual(self.written_b()[:2], before[:2])


# --- the installer's grant run again after its bonus was reversed (round 1 of the integration's refutation) -----------

GRANT_REASON = 'Release 4 install: test money for the synthetic practices (round 1, INT-r1-1-4).'
GRANT_REF = 'R4-GRANT-PROBE-1'


class GrantAfterReversalTests(ReversalCase):
    """INT-r1-1-4: manage.py billing_grant run again after an operator reversed the bonus it granted (R4-19) grants
    nothing - a reversal is never undone, and its fixed nonce replays the reversed bonus - but it said "1 already
    granted", recorded already=1, and so read as the practice holding $40.00 it holds no more. It now says the bonus was
    reversed since and counts it; a replay of a bonus that stands reads as before, byte for byte."""

    def setUp(self):
        super().setUp()
        handle = tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False, encoding='utf-8')
        handle.write(GRANT_REASON)
        handle.close()
        self.addCleanup(os.unlink, handle.name)
        self.reason = handle.name

    def grant(self, *workspaces):
        out = io.StringIO()
        call_command('billing_grant', *[f'--workspace={workspace}' for workspace in workspaces], '--amount-cents=4000',
                     '--bonus-reason=welcome', f'--grant-ref={GRANT_REF}', '--by=Jordan Rivera',
                     f'--reason-file={self.reason}', stdout=out)
        return out.getvalue()

    def counts(self):
        return [(event.data['granted'], event.data['already'], event.data.get('reversed'))
                for event in models.SecurityEvent.objects.filter(event='billing.grant_recorded').order_by('created_at')]

    def replayed(self, *ids):
        return (f'Billing grant {GRANT_REF}: a bonus of $40.00 recorded for 0 practice(s); {len(ids)} already granted '
                f'by this reference: {", ".join(map(str, ids))}.')

    def test_run_again_after_its_bonus_was_reversed_it_grants_nothing_and_says_the_bonus_was_reversed(self):
        third = f.workspace('Synthetic third practice')
        self.grant(self.ws.pk, third.pk)
        self.reverse(Ledger.objects.get(kind=billing.BONUS, account=billing.account_for(self.ws)))
        again = self.grant(self.ws.pk, third.pk)
        ids = sorted((self.ws.pk, third.pk), key=str)
        self.assertEqual(again, self.replayed(*ids) + f' 1 of them reversed since (none of that bonus is held now, and '
                                                      f'this reference never gives it again): {self.ws.pk}.\n')
        self.assertEqual(self.counts(), [(2, 0, 0), (0, 2, 1)])
        self.assertEqual((billing.figures(self.account()).balance_cents,
                          billing.figures(billing.account_for(third)).balance_cents), (0, 4000))  # nothing given again
        # the control: a bonus that stands reads as before, byte for byte
        self.assertEqual(self.grant(third.pk), self.replayed(third.pk) + '\n')
        self.assertEqual(self.counts()[-1], (0, 1, 0))


# --- the console's ledger reads no document's title (round 1 of the integration's refutation) ------------------------

TITLE_COLUMN = '"studio_encounter"."title"'


class ConsoleReadsNoTitleTests(ConsoleReversalCase):
    """INT-r1-4-0 (BC NEEDS 3.7): the console's account page and its every-practice export read each listed document's
    title from the database (billing.ledger_page loaded PAGE_DOCUMENT_COLUMNS for every reader) and never showed it -
    against the console's own list rule (no title is read; release 1, C2). The console now asks ledger_page for rows
    without it (titles=False); the practice's own page and CSV, which show each title, still read it."""

    def captured(self, client, url):
        with CaptureQueriesContext(connection) as context:
            response = client.get(url)
        self.assertEqual(response.status_code, 200, response.content[:300])
        return response.content.decode('utf-8'), [query['sql'] for query in context.captured_queries
                                                  if TITLE_COLUMN in query['sql']]

    def test_the_consoles_ledger_reads_no_title_and_names_each_document_by_its_reference(self):
        self.pay(8000)
        charges = [self.charged(title=f'Synthetic console canary QZ7 {index}') for index in range(3)]
        for url in (self.url, '/ops/billing/export.csv'):
            with self.subTest(url=url):
                body, titles = self.captured(self.console, url)
                self.assertEqual(titles, [])
                self.assertNotIn('canary QZ7', body)
                for charge in charges:
                    self.assertIn(billing_console.short_reference(charge.encounter_id), body)
        # and the export's later pages too (read_account reads every page; here two rows a page, so it reads several)
        real = billing.ledger_page
        with mock.patch.object(billing, 'ledger_page', lambda *args, **kwargs: real(*args, **{**kwargs, 'limit': 2})):
            body, titles = self.captured(self.console, '/ops/billing/export.csv')
        self.assertEqual(titles, [])
        self.assertTrue(all(billing_console.short_reference(charge.encounter_id) in body for charge in charges))
        # the control: the practice's own page and CSV read every title, and show it
        for url in ('/api/billing', '/api/billing/activity.csv'):
            with self.subTest(url=url):
                body, titles = self.captured(self.owner_client, url)
                self.assertTrue(titles)
                self.assertEqual(sum(f'Synthetic console canary QZ7 {index}' in body for index in range(3)), 3)


# --- a whole practice's destruction keeps its billing records, and its certificate says so (round 1) -----------------

class DisposalKeepsBillingTests(ReversalCase):
    """INT-r1-5-4 (low): a whole-practice destruction keeps billing's tables (KEPT_MODELS: a closed practice may still
    owe or be owed money), whose ledger keeps three fields an operator types - a bonus's note, Requested by and a
    payment's reference - beside each destroyed document's id; KEPT_MODELS said billing's rows hold 'ids, cents, fixed
    keys and dates only', and the certificate, which names what a disposal keeps, named none of it. It now names the
    billing records - never their words - and the rows stay as they were."""

    def dispose(self, *args):
        out = io.StringIO()
        call_command('dispose', *args, stdout=out)
        return out.getvalue()

    def reason(self):
        handle = tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False, encoding='utf-8')
        handle.write('Synthetic: the practice ended its contract and chose destruction in writing.')
        handle.close()
        self.addCleanup(os.unlink, handle.name)
        return handle.name

    def test_a_whole_practice_destruction_keeps_its_billing_rows_and_its_certificate_names_them(self):
        note, who, reference = "Goodwill for Mrs Example's report", 'Dr A. Example', 'Check 1001 Example'
        self.bonus(800, note=note, requested_by=who)
        self.pay(1600, reference=reference, requested_by=who)
        enc = self.upload()
        self.end(enc, Round.DONE)
        rows = lambda: sorted((row.kind, row.amount_cents, row.encounter_id, row.note, row.requested_by, row.reference)
                              for row in Ledger.objects.filter(account=self.account()))  # noqa: E731
        before = rows()
        self.dispose('--close', '--workspace', str(self.ws.pk), '--by', 'Synthetic Operator', '--reason-file',
                     self.reason())
        self.dispose('--plan', '--workspace', str(self.ws.pk), '--by', 'Synthetic Operator', '--reason-file',
                     self.reason())
        plan = models.DisposalEvent.objects.filter(stage=models.DisposalEvent.PLANNED).latest('created_at')
        with mock.patch.dict(os.environ, {disposal.SWITCH_STATE_VARIABLE: disposal.SWITCH_IDLE}):
            certificate = self.dispose('--execute', '--plan', str(plan.pk), '--by', 'Synthetic Operator',
                                       '--approved-by', 'Synthetic Approver', '--authorization-ref',
                                       'docs/foundation/mutations/synthetic-disposal.md@0000000')
        self.assertTrue(models.Encounter._base_manager.get(pk=enc.pk).destroyed_at)  # the destruction happened
        self.assertEqual(rows(), before)  # every billing row kept as it was, the typed words included
        self.assertIn("The billing records it keeps (release 4; a closed practice may still owe or be owed money, "
                      "R4-20)", certificate)
        self.assertIn("keeps what an operator typed - a bonus's note, who at the practice asked and a payment's "
                      'reference', certificate)
        for typed in (note, who, reference):
            self.assertNotIn(typed, certificate)
        # and the bonus's note asks for no patient details, as Requested by and the reference already did
        page = (Path(__file__).resolve().parents[1] / 'studio' / 'templates' / 'studio' /
                'ops_billing_account.html').read_text(encoding='utf-8')
        self.assertIn('<textarea name="note" maxlength="200"></textarea><span class="hint">Shown in the practice\'s '
                      'account activity. Never patient details.</span>', page)
