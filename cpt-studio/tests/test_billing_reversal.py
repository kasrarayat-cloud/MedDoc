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
import json
import re
import threading
import uuid
from datetime import date

from django.conf import settings
from django.db import IntegrityError, connection, transaction
from django.test import TestCase, TransactionTestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from studio import billing, billing_api, billing_console, console, disposal, models, request_meta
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
        payment, bonus = self.pay(4000), self.bonus(800)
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
            self.pay(800, reference='Check 2001')  # the oldest first: October; November still owes
            self.assertEqual((self.figs().paused, self.figs().unpaid_bill.period), (billing.BILL_OVERDUE, NOVEMBER))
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
                              ('a negative refund naming a row', {'kind': billing.REFUND, 'amount_cents': -800})):
            with self.subTest(label), self.assertRaises(IntegrityError), transaction.atomic():
                Ledger.objects.create(**{'account': self.account, 'actor_kind': 'system',
                                         'idem_key': f'nonce:{uuid.uuid4()}', 'reverses': first, **fields})

