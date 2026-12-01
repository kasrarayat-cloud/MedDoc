"""Release 4, lane BC: the billing core's rules (studio.billing), each on synthetic practices and documents.

The rules are CONTRACT P2's (the lead's R4-2 to R4-4 on BL section 3.1 with S1-S11): the charge once, at the first
round written done; a not-charged row for each failed or stopped round before it; later rounds free; never a document
without a billable row; the prepaid hold, the credit limit and its tiers; the monthly bill, its UTC month, its due and
pause days; the operators' acts and an owner's; the figures' budget; the ledger's pages. Rounds are written here in
the shape studio.jobs writes them (state, number, finished_at - the three fields billing reads), and the hooks are
called as their callers call them; the API classes at the end drive the real pipeline. Synthetic data only."""
from __future__ import annotations

import ast
import contextlib
import io
import os
import re
import sys
import tempfile
import uuid
from datetime import date, datetime, timedelta, timezone as dt_timezone
from decimal import Decimal
from pathlib import Path
from unittest import mock

from django.apps import apps
from django.core.exceptions import ImproperlyConfigured
from django.core.management import call_command
from django.db import OperationalError, connection, transaction
from django.db.models.expressions import Col
from django.db.models.lookups import Exact
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from studio import audit, billing, disposal, jobs, maintenance, models, state
from tests.support import coding as f
from tests.support import rounds as r

ROOT = Path(__file__).resolve().parents[1]
Round = models.CodingRound
Ledger = models.LedgerEntry
UTC = dt_timezone.utc


def at(*parts):
    return datetime(*parts, tzinfo=UTC)


def now_at(*parts):
    return mock.patch('django.utils.timezone.now', return_value=at(*parts))


@override_settings(BILLING='enforce')
class BillingCase(TestCase):
    def setUp(self):
        super().setUp()
        self.ws = f.workspace('Synthetic billing practice')
        self.owner = f.member(self.ws, role=models.Membership.OWNER)
        self.reviewer = f.member(self.ws)
        self.operator = f.user('synthetic-billing-operator')

    def membership(self, user=None):
        return models.Membership.objects.get(user=user or self.reviewer, workspace=self.ws)

    def upload(self, user=None, ws=None):
        """A document admitted as studio.intake._create admits one: the check, the document, its billable row, then its
        round 1 queued - in one transaction."""
        user = user or self.reviewer
        with transaction.atomic():
            membership = models.Membership.objects.get(user=user, workspace=ws or self.ws)
            admission = billing.check_upload(membership)
            enc = f.encounter(ws or self.ws, user)
            f.paste(enc, user)
            billing.record_billable(enc, admission)
            self.round(enc, 1, Round.QUEUED)
        return enc

    def unbilled(self):
        """A document with no billable row (an earlier review, an upload before billing, a switch-back's upload)."""
        enc = f.encounter(self.ws, self.reviewer)
        f.paste(enc, self.reviewer)
        self.round(enc, 1, Round.QUEUED)
        return enc

    def round(self, enc, number, state, *, finished=None):
        ended = state in (Round.DONE, Round.FAILED, Round.CANCELLED)
        values = {'state': state, 'finished_at': (finished or timezone.now()) if ended else None}
        if not Round.objects.filter(encounter=enc, number=number).update(**values):
            Round.objects.create(encounter=enc, revision=enc.current_revision, number=number, context={},
                                 trigger=Round.UPLOAD if number == 1 else Round.RETRY, **values)

    def end(self, enc, state, number=None, *, finished=None):
        """The latest round (or ``number``) ends ``state``, and the settle its refresh registers runs."""
        number = number or Round.objects.filter(encounter=enc).order_by('-number').values_list('number', flat=True)[0]
        self.round(enc, number, state, finished=finished)
        billing.settle_soon(enc.pk)

    def account(self, ws=None):
        return billing.account_for(ws or self.ws)

    def figs(self, **kwargs):
        return billing.figures(self.account(), **kwargs)

    def rows(self, enc=None):
        query = Ledger.objects.filter(encounter=enc) if enc is not None else Ledger.objects.all()
        return [(row.kind, row.amount_cents, row.reason, row.round_number, row.on_bill, row.bill_period)
                for row in query.order_by('created_at', 'id')]

    def acts(self):
        return dict(by=self.operator, requested_by='Dr Synthetic, by phone', nonce=str(uuid.uuid4()))

    def pay(self, cents, account=None, **kwargs):
        given = {'paid_by': billing.CHECK, 'reference': 'Check 1001', 'received_on': timezone.now().date(),
                 **self.acts(), **kwargs}
        return billing.record_payment(account or billing.account_for(self.ws, create=True), amount_cents=cents,
                                      **given)

    def bonus(self, cents=800, **kwargs):
        given = {'reason': 'goodwill', 'note': '', **self.acts(), **kwargs}
        return billing.give_bonus(billing.account_for(self.ws, create=True), amount_cents=cents, **given)

    def monthly(self):
        account = billing.account_for(self.ws, create=True)
        billing.change_method(account, method=billing.MONTHLY, by=self.owner)
        return account


# --- the charge (R4-2) --------------------------------------------------------------------------------------------------

class ChargeTests(BillingCase):
    def test_the_first_round_written_done_is_charged_once_its_stored_price(self):
        enc = self.upload()
        self.end(enc, Round.DONE)
        with self.assertNoLogs('studio.billing', 'ERROR'):
            self.end(enc, Round.DONE)  # a second settle of the same end writes nothing, and quietly
            billing.sweep()
        self.assertEqual(self.rows(enc), [('document_charge', -800, '', 1, False, None)])
        event = models.AuditEvent.objects.get(event='billing.document_charged')
        self.assertEqual((event.encounter_id, event.data), (enc.pk, {'amount_cents': -800, 'on_bill': False,
                                                                     'bill_period': None, 'round': 1}))

    def test_what_the_round_holds_never_matters_no_codes_or_questions_are_charged(self):
        for codes, questions in (([], []), ([{'line': 'L1', 'code': '45385', 'status': 'needs_answer'}],
                                            [{'id': 'q1', 'text': 'Which site?'}])):
            with self.subTest(codes=len(codes)):
                enc = self.upload()
                Round.objects.filter(encounter=enc).update(codes=codes, questions=questions)
                self.end(enc, Round.DONE)
                self.assertEqual([row[:2] for row in self.rows(enc)], [('document_charge', -800)])

    def test_a_failed_round_the_ceiling_included_writes_not_charged_and_no_charge(self):
        enc = self.upload()
        Round.objects.filter(encounter=enc).update(failure_kind='ceiling')
        self.end(enc, Round.FAILED)
        self.assertEqual(self.rows(enc), [('not_charged', 0, 'failed', 1, False, None)])
        self.assertEqual(self.figs().held_cents, 0)  # released

    def stop(self, enc, number=1):
        """A member's Stop as studio.jobs.stop_encounter writes it: the encounter's Stop, and the stop request on the
        code job of the round then queued or running ('code:<round>')."""
        now, round_ = timezone.now(), Round.objects.get(encounter=enc, number=number)
        models.Encounter.objects.filter(pk=enc.pk).update(stopped_at=now, stopped_by=self.reviewer)
        models.Job.objects.create(encounter=enc, revision=enc.current_revision, kind='code',
                                  idempotency_key=f'code:{round_.pk}', state=models.Job.CANCELLED, deadline_at=now,
                                  stop_requested_at=now, stop_requested_by=self.reviewer, finished_at=now)

    def test_a_stopped_round_reads_stopped_and_an_interrupted_one_interrupted(self):
        stopped, interrupted = self.upload(), self.upload()
        self.stop(stopped)
        self.end(stopped, Round.CANCELLED)
        self.end(interrupted, Round.CANCELLED)
        self.assertEqual(self.rows(stopped), [('not_charged', 0, 'stopped', 1, False, None)])
        self.assertEqual(self.rows(interrupted), [('not_charged', 0, 'interrupted', 1, False, None)])

    def test_a_stop_reads_stopped_though_a_later_restart_lifted_it_before_its_settle(self):
        # refutation BC-r1-2-4: the Stop's own settle failed (or billing was off), then a date correction's start_round
        # lifted the Stop before round 1 was settled - the round's own life decides, never the Stop as it is now
        enc = self.upload()
        self.stop(enc)
        self.round(enc, 1, Round.CANCELLED)  # no settle ran
        jobs.clear_stop(enc)
        self.round(enc, 2, Round.QUEUED)
        billing.settle_soon(enc.pk)  # the restart's own refresh
        self.assertEqual(self.rows(enc), [('not_charged', 0, 'stopped', 1, False, None)])
        self.end(enc, Round.CANCELLED, 2)  # round 2 expires in the queue: round 1's Stop is not its
        self.assertEqual(self.rows(enc), [('not_charged', 0, 'stopped', 1, False, None),
                                          ('not_charged', 0, 'interrupted', 2, False, None)])
        # and the other way: a round that ended with no Stop reads interrupted beside a later round's Stop
        other = self.upload()
        self.round(other, 1, Round.CANCELLED)  # its queue expired; no settle ran
        self.round(other, 2, Round.QUEUED)
        self.stop(other, 2)
        self.end(other, Round.CANCELLED, 2)
        self.assertEqual(self.rows(other), [('not_charged', 0, 'interrupted', 1, False, None),
                                            ('not_charged', 0, 'stopped', 2, False, None)])

    def running(self, enc, number=1):
        """Round ``number`` as the worker's claim leaves it: its code job ('code:<round>') running, the round running."""
        round_, now = Round.objects.get(encounter=enc, number=number), timezone.now()
        Round.objects.filter(pk=round_.pk).update(state=Round.RUNNING, started_at=now)
        return models.Job.objects.create(encounter=enc, revision=enc.current_revision, kind=jobs.CODE,
                                         idempotency_key=f'{jobs.CODE}:{round_.pk}', state=models.Job.RUNNING,
                                         deadline_at=now, started_at=now, attempts=1)

    def test_a_stop_that_lands_during_the_last_send_still_ends_done_and_is_charged(self):
        # refutation BC-r2-3-0: this test wrote only the encounter's Stop, which billing no longer reads (round 1) - so
        # a rule that never charged a document a member had stopped passed it. The Stop here is jobs.stop_encounter's
        enc = self.upload()
        job = self.running(enc)
        self.assertEqual(jobs.stop_encounter(enc, self.reviewer), 1)
        job.refresh_from_db()  # a running job stops before its NEXT send: the last one finishes
        self.assertEqual((job.state, job.stop_requested_at is not None), (models.Job.RUNNING, True))
        self.end(enc, Round.DONE)  # written done after the checker's send, which no Stop check follows
        self.assertEqual([row[:4] for row in self.rows(enc)], [('document_charge', -800, '', 1)])

    def test_a_stopped_round_resumed_is_charged_when_it_finishes(self):
        enc = self.upload()
        job = self.running(enc)
        jobs.stop_encounter(enc, self.reviewer)
        # the stage sees the Stop before its next send: the round cancelled, and its job with it
        models.Job.objects.filter(pk=job.pk).update(state=models.Job.CANCELLED, finished_at=timezone.now())
        self.end(enc, Round.CANCELLED)
        self.assertEqual([row[:4] for row in self.rows(enc)], [('not_charged', 0, 'stopped', 1)])
        with billing.restart_guard(enc):
            self.assertIsNotNone(jobs.resume(enc, self.reviewer))  # a fresh job; the old one keeps its stop request
        self.assertTrue(models.Job.objects.filter(pk=job.pk, stop_requested_at__isnull=False).exists())
        self.end(enc, Round.DONE, 1)
        self.assertEqual([row[:4] for row in self.rows(enc)], [('not_charged', 0, 'stopped', 1),
                                                                ('document_charge', -800, '', 1)])

    def test_a_retry_after_a_failed_round_is_charged_at_the_round_that_finishes(self):
        enc = self.upload()
        self.end(enc, Round.FAILED)
        self.round(enc, 2, Round.QUEUED)
        self.end(enc, Round.DONE, 2)
        self.assertEqual(self.rows(enc), [('not_charged', 0, 'failed', 1, False, None),
                                          ('document_charge', -800, '', 2, False, None)])

    def test_a_resumed_round_is_charged_when_it_finishes_after_its_interruption(self):
        enc = self.upload()
        self.end(enc, Round.CANCELLED)  # no Stop: the worker stopped (interrupted)
        self.round(enc, 1, Round.QUEUED)  # jobs.resume queues the same round again
        self.end(enc, Round.DONE, 1)
        self.assertEqual([row[:4] for row in self.rows(enc)], [('not_charged', 0, 'interrupted', 1),
                                                                ('document_charge', -800, '', 1)])

    def test_a_resumed_round_that_then_fails_gets_its_failed_row_after_its_interruption(self):
        # refutation BC-r1-2-5: one row key a round number, so a round that ended a second time kept its first end's
        # sentence - "was interrupted" for a review that could not finish - and the failure was never written
        enc = self.upload()
        self.end(enc, Round.CANCELLED)  # the worker stopped: interrupted
        self.round(enc, 1, Round.QUEUED)  # jobs.resume queues the same round again
        self.end(enc, Round.FAILED, 1)
        self.assertEqual([row[:4] for row in self.rows(enc)], [('not_charged', 0, 'interrupted', 1),
                                                                ('not_charged', 0, 'failed', 1)])
        with self.assertNoLogs('studio.billing', 'ERROR'):
            billing.settle_soon(enc.pk)
            self.assertEqual(billing.sweep()['documents'], 0)
        self.assertEqual(len(self.rows(enc)), 2)
        self.assertEqual(self.figs().held_cents, 0)
        # and a missed settle of that failure is the sweep's to write
        other = self.upload()
        self.end(other, Round.CANCELLED)
        self.round(other, 1, Round.QUEUED)
        self.round(other, 1, Round.FAILED)  # its settle was missed
        self.assertEqual(billing.sweep()['not_charged'], 1)
        self.assertEqual([row[2] for row in self.rows(other)], ['interrupted', 'failed'])

    def test_later_rounds_are_free_and_write_nothing(self):
        enc = self.upload()
        self.end(enc, Round.DONE)
        for number, state in ((2, Round.DONE), (3, Round.FAILED), (4, Round.CANCELLED)):
            self.round(enc, number, Round.QUEUED)
            self.end(enc, state, number)
        self.assertEqual(self.rows(enc), [('document_charge', -800, '', 1, False, None)])

    def test_later_rounds_are_free_though_they_ended_before_the_charge_was_written(self):
        # round 4: a charged document's settle returns before its rounds are read (refutation BC-r4-1-0), so the test
        # above no longer reaches the later rounds' arms - round 1's proof M2 survived it. Here the charge is still
        # owed when they end (its settle failing until the sweep, or billing off), and the settle that writes it
        # writes nothing for them
        enc = self.upload()
        self.round(enc, 1, Round.DONE)  # written done; its settle has not run
        for number, state in ((2, Round.DONE), (3, Round.FAILED), (4, Round.CANCELLED)):
            self.round(enc, number, Round.QUEUED)
            self.round(enc, number, state)
        billing.settle_soon(enc.pk)
        self.assertEqual(self.rows(enc), [('document_charge', -800, '', 1, False, None)])

    def test_a_document_without_a_billable_row_is_never_charged_review_again_included(self):
        enc = self.unbilled()
        self.end(enc, Round.FAILED)
        self.round(enc, 2, Round.QUEUED)  # Review again / a retry
        self.end(enc, Round.DONE, 2)
        self.assertEqual(Ledger.objects.count(), 0)
        self.assertEqual(billing.sweep(), {'documents': 0, 'charged': 0, 'not_charged': 0, 'failed': 0,
                                           'bills_closed': 0, 'bills_overdue': 0})

    def test_the_price_charged_is_the_price_at_upload(self):
        enc = self.upload()
        self.bonus(4000)
        with override_settings(DOCUMENT_PRICE_CENTS=1200):
            self.end(enc, Round.DONE)
            later = self.upload()
            self.end(later, Round.DONE)
        self.assertEqual([self.rows(enc)[0][1], self.rows(later)[0][1]], [-800, -1200])

    def test_record_mode_charges_too_and_refuses_nothing(self):
        with override_settings(BILLING='record'):
            documents = [self.upload() for _ in range(4)]  # beyond the $16 of credit nothing paid gives
            for enc in documents:
                self.end(enc, Round.DONE)
            self.assertEqual(self.figs().balance_cents, -3200)
            self.assertEqual(models.BillableDocument.objects.filter(mode='record').count(), 4)

    def test_a_row_written_late_carries_its_writes_time_never_its_rounds(self):
        # refutation BC-r2-2-2, a deviation from CONTRACT P2 and BL R3 ("at that round's finished_at") recorded for the
        # lead (NEEDS 2.4): a ledger row's one time is its write's - LedgerEntry.created_at, which orders the ledger,
        # each row's balance after and the page cursor, so it is never backdated. Its own settle writes it milliseconds
        # after its round; a row written late (a billing-off window or a switch-back caught by the worker's startup
        # sweep, a failed settle caught by the next tick) carries the late write's time
        done, failed = self.upload(), self.upload()
        with override_settings(BILLING='off'), now_at(2026, 11, 30, 10):
            self.end(done, Round.DONE)
            self.end(failed, Round.FAILED)
        with now_at(2026, 11, 30, 18):
            billing.worker_start()  # billing back eight hours later
        rows = {row.kind: row for row in Ledger.objects.filter(encounter__in=(done, failed))}
        self.assertEqual((rows['document_charge'].created_at, rows['not_charged'].created_at),
                         (at(2026, 11, 30, 18), at(2026, 11, 30, 18)))
        self.assertEqual(Round.objects.get(encounter=done).finished_at, at(2026, 11, 30, 10))
        on_time = self.upload()
        self.end(on_time, Round.DONE)  # its own settle, right after its round
        written = Ledger.objects.get(encounter=on_time, kind='document_charge').created_at
        self.assertLess(abs(written - Round.objects.get(encounter=on_time).finished_at), timedelta(seconds=1))

    def test_settle_never_raises_into_its_caller_and_the_sweep_settles_later(self):
        enc = self.upload()
        self.round(enc, 1, Round.DONE)
        with mock.patch.object(billing, '_write', side_effect=RuntimeError('synthetic')), \
                self.assertLogs('studio.billing', 'ERROR') as logged:
            self.assertIsNone(billing.settle_soon(enc.pk))
        self.assertEqual(logged.output, ['ERROR:studio.billing:billing could not settle a document (RuntimeError); the '
                                         'sweep settles it'])
        self.assertEqual(Ledger.objects.count(), 0)
        self.assertEqual(billing.sweep()['charged'], 1)
        self.assertEqual(billing.sweep()['charged'], 0)
        self.assertEqual([row[:2] for row in self.rows(enc)], [('document_charge', -800)])


# --- the hold and the credit (R5, R4-3) ----------------------------------------------------------------------------------

class HoldAndCreditTests(BillingCase):
    def test_a_prepaid_document_is_held_while_queued_running_or_done_waiting_and_released_otherwise(self):
        enc = self.upload()
        for state, held in ((Round.QUEUED, 800), (Round.RUNNING, 800), (Round.DONE, 800), (Round.FAILED, 0),
                            (Round.CANCELLED, 0)):
            with self.subTest(state=state):
                self.round(enc, 1, state)
                self.assertEqual(self.figs().held_cents, held)
        self.round(enc, 1, Round.DONE)
        billing.settle_soon(enc.pk)
        self.assertEqual((self.figs().held_cents, self.figs().balance_cents), (0, -800))

    def owed_and_held_whatever_a_later_round_did(self, window):
        """Refutation BC-r1-0-0 / BC-r1-1-0 / BC-r1-2-3: a document one of whose rounds was written done owes its charge
        until the charge row is written, so it stays held though a later round fails - here while ``window`` keeps its
        charge row from being written (its settle failing at every refresh, or billing off as during a switch-back)."""
        account = billing.account_for(self.ws, create=True)
        billing.set_credit_limit(account, limit_cents=0, reason='late_payments', **self.acts())  # before any upload
        self.bonus(800)
        failed = self.upload()
        self.end(failed, Round.FAILED)  # released: the $8 is available again
        owing = self.upload()
        with window():
            self.end(owing, Round.DONE)  # its charge is owed from here
            with billing.restart_guard(owing):  # a member's answers start round 2: never refused, round 1 was done
                self.round(owing, 2, Round.QUEUED)
            self.end(owing, Round.FAILED, 2)
        self.assertEqual(list(Round.objects.filter(encounter=owing).values_list('number', 'state')),
                         [(1, Round.DONE), (2, Round.FAILED)])
        self.assertFalse(Ledger.objects.filter(encounter=owing, kind='document_charge').exists())
        current = self.figs()
        self.assertEqual((current.held_cents, current.available_cents, current.paused), (800, 0, 'funds'))
        self.assertEqual(billing.figures_for(self.ws)[1], current)
        with self.assertRaises(billing.Refused) as refused:
            self.upload()
        self.assertEqual(refused.exception.code, 'funds')
        with self.assertRaises(billing.Refused) as refused, billing.restart_guard(failed):
            self.round(failed, 2, Round.QUEUED)
        self.assertEqual((refused.exception.message, refused.exception.code), (billing.RESTART_PAUSED, 'funds'))
        billing.worker_start()  # the charge row at last
        self.assertEqual(self.rows(owing)[-1][:4], ('document_charge', -800, '', 1))
        current = self.figs()
        self.assertEqual((current.balance_cents, current.held_cents, current.available_cents), (0, 0, 0))
        self.assertGreaterEqual(current.balance_cents, -current.credit_limit_cents)  # never below the limit set first

    def test_a_document_written_done_stays_held_while_its_settle_keeps_failing_though_a_later_round_failed(self):
        def window():
            stack = contextlib.ExitStack()
            stack.enter_context(mock.patch.object(billing, '_write', side_effect=RuntimeError('synthetic')))
            stack.enter_context(self.assertLogs('studio.billing', 'ERROR'))
            return stack
        self.owed_and_held_whatever_a_later_round_did(window)

    def test_a_document_written_done_stays_held_through_a_billing_off_window_though_a_later_round_failed(self):
        self.owed_and_held_whatever_a_later_round_did(lambda: override_settings(BILLING='off'))

    def test_nothing_paid_gives_16_dollars_of_credit_two_uploads_then_the_third_is_refused(self):
        self.assertEqual(billing.figures(None)[:9], ('prepaid', 800, 0, 0, 1600, 0, 1600, 2, 'low'))
        first, second = self.upload(), self.upload()
        current = self.figs()
        self.assertEqual((current.available_cents, current.credit_used_cents, current.state, current.paused),
                         (0, 1600, 'paused', 'funds'))
        for user, sentence in ((self.reviewer, billing.UPLOAD_PAUSED_FUNDS_MEMBER),
                               (self.owner, billing.UPLOAD_PAUSED_FUNDS_OWNER)):
            with self.subTest(user=user.username), self.assertRaises(billing.Refused) as refused:
                billing.check_upload(self.membership(user))
            self.assertEqual((refused.exception.message, refused.exception.code), (sentence, 'funds'))
        self.end(first, Round.DONE)
        self.end(second, Round.FAILED)  # released: one document's credit is free again
        self.assertEqual((self.figs().balance_cents, self.figs().available_cents), (-800, 800))
        self.upload()

    def test_the_limit_follows_recorded_payments_only_bonuses_and_refunds_never_count(self):
        account = billing.account_for(self.ws, create=True)
        self.bonus(8000)
        self.assertEqual(self.figs().credit_limit_cents, 1600)
        for paid, limit in ((3900, 1600), (100, 4000), (16000, 20000), (20000, 40000)):
            self.pay(paid, account=account)
            self.assertEqual(self.figs().credit_limit_cents, limit)
        self.assertEqual(self.figs().paid_total_cents, 40000)

    def test_a_payment_repays_the_credit_first_by_arithmetic(self):
        enc = self.upload()
        self.end(enc, Round.DONE)
        self.pay(4000)
        current = self.figs()
        self.assertEqual((current.balance_cents, current.credit_used_cents, current.available_cents,
                          current.documents_left, current.state), (3200, 0, 7200, 9, 'ok'))

    def test_an_operator_limit_replaces_the_tier_and_may_fall_below_the_credit_in_use(self):
        enc = self.upload()
        self.end(enc, Round.DONE)
        entry = billing.set_credit_limit(self.account(), limit_cents=0, reason='late_payments', **self.acts())
        current = self.figs()
        # never capped: "Using credit: $8.00 of $0.00"; and documents left floored at 0, never -1 (CONTRACT J1:
        # floor(max(available, 0) / price); refutation BC-r2-2-4: `available // price` passed every test)
        self.assertEqual((current.credit_limit_cents, current.credit_used_cents, current.available_cents,
                          current.documents_left, current.state, current.paused), (0, 800, -800, 0, 'paused', 'funds'))
        self.assertEqual(billing.figures_for(self.ws)[1], current)
        self.assertEqual((entry.kind, entry.amount_cents, entry.limit_cents, entry.reason), (
            'credit_limit_changed', 0, 0, 'late_payments'))
        billing.set_credit_limit(self.account(), limit_cents=None, reason='payment_history', **self.acts())
        self.assertEqual(self.figs().credit_limit_cents, 1600)
        self.assertEqual([event.data['to_cents'] for event in models.AuditEvent.objects.filter(
            event='billing.credit_limit_changed').order_by('created_at')], [0, None])

    def test_an_operator_limit_above_the_tier_replaces_it_too(self):
        # refutation BC-r1-3-2: only limits at or below the tier were tested, so clamping the operator's to the tier
        # passed every test - and an operator's raise would silently do nothing
        billing.set_credit_limit(billing.account_for(self.ws, create=True), limit_cents=40000,
                                 reason='practice_asked', **self.acts())  # nothing paid: the tier gives $16
        current = self.figs()
        self.assertEqual((current.paid_total_cents, current.credit_limit_cents, current.available_cents,
                          current.documents_left, current.paused, current.state), (0, 40000, 40000, 50, None, 'ok'))
        for _ in range(3):  # the $16 tier admits two; the operator's $400 admits the third
            self.upload()
        current = self.figs()
        self.assertEqual((current.held_cents, current.credit_used_cents, current.available_cents), (2400, 2400, 37600))

    def test_the_low_and_paused_states_are_the_servers_from_documents_left(self):
        account = billing.account_for(self.ws, create=True)
        self.pay(4000, account=account)  # limit $40: available $80 = 10 documents
        self.assertEqual(self.figs().state, 'ok')
        for _ in range(7):
            self.upload()
        # low is BELOW three documents left (BL R8, CONTRACT P2): three left is still ok (refutation BC-r2-2-3: the
        # boundary was never held, so `documents_left <= 3` passed every test)
        self.assertEqual((self.figs().available_cents, self.figs().documents_left, self.figs().state), (2400, 3, 'ok'))
        self.upload()
        self.assertEqual((self.figs().documents_left, self.figs().state), (2, 'low'))
        self.upload()
        self.upload()
        self.assertEqual((self.figs().documents_left, self.figs().state, self.figs().paused), (0, 'paused', 'funds'))

    def test_a_live_documents_done_row_is_never_read_as_a_tombstones(self):
        # refutation BC-r3-3-6: the kept coding.round_done trace is read for a destroyed document only (NEEDS 1.14) - a
        # live document's own rounds are its record, and nothing pinned that scope. By hand, a live document whose only
        # round failed and was settled, beside a coding.round_done row (studio.jobs writes one only after a done
        # write): it is neither held nor listed by the sweep
        enc = self.upload()
        self.end(enc, Round.FAILED)
        audit.record(self.ws, 'coding.round_done', encounter=enc, round=str(Round.objects.get(encounter=enc).pk),
                     codes=0, questions=0)
        self.assertEqual((self.figs().held_cents, billing.sweep()['documents']), (0, 0))


# --- restarts (PLAN R4-14) ----------------------------------------------------------------------------------------------

class RestartTests(BillingCase):
    def paused_with_a_failed_document(self):
        failed = self.upload()
        self.end(failed, Round.FAILED)
        self.upload(), self.upload()  # the $16 of credit is held: paused
        return failed

    def test_a_retry_of_a_document_not_yet_charged_is_refused_while_paused_and_starts_nothing(self):
        failed = self.paused_with_a_failed_document()
        with self.assertRaises(billing.Refused) as refused, billing.restart_guard(failed):
            self.round(failed, 2, Round.QUEUED)
        self.assertEqual((refused.exception.message, refused.exception.code), (billing.RESTART_PAUSED, 'funds'))
        self.assertFalse(Round.objects.filter(encounter=failed, number=2).exists())
        with override_settings(BILLING='record'), billing.restart_guard(failed):
            self.round(failed, 2, Round.QUEUED)  # record refuses nothing
        self.assertTrue(Round.objects.filter(encounter=failed, number=2).exists())

    def test_a_document_with_a_round_written_done_and_one_never_billable_are_never_refused(self):
        self.upload()
        done = self.upload()
        self.round(done, 1, Round.DONE)  # done, its charge not yet written: still never refused
        unbilled = self.unbilled()
        self.end(unbilled, Round.FAILED)
        # no credit at all: even without its own hold the done document could not be admitted, and still it passes
        billing.set_credit_limit(self.account(), limit_cents=0, reason='late_payments', **self.acts())
        self.assertEqual(self.figs().paused, 'funds')
        for enc in (done, unbilled):
            with self.subTest(enc=enc.pk), billing.restart_guard(enc):
                self.round(enc, 2, Round.QUEUED)

    def test_a_restart_is_judged_without_the_documents_own_hold(self):
        self.upload()
        queued = self.upload()  # a resume of its queued round: its own hold is not counted twice
        with billing.restart_guard(queued):
            pass

    def test_a_refusal_of_the_calls_own_passes_through_the_guard_unchanged(self):
        enc = self.upload()
        with self.assertRaises(jobs.Refused) as refused, billing.restart_guard(enc):
            raise jobs.Refused(jobs.BUSY_MESSAGE)
        self.assertEqual(str(refused.exception), jobs.BUSY_MESSAGE)

    def test_the_guard_holds_the_accounts_lock_inside_one_transaction(self):
        enc = self.upload()
        outside = len(connection.atomic_blocks)  # the TestCase's own blocks: in_atomic_block is always True here
        with CaptureQueriesContext(connection) as queries, billing.restart_guard(enc):
            self.assertGreater(len(connection.atomic_blocks), outside)  # the guard's own block (BC-r1-3-0)
        self.assertTrue(any('FOR UPDATE' in query['sql'] and 'studio_billingaccount' in query['sql']
                            for query in queries.captured_queries))
        # the lock held until the restart's own commit is held in tests.test_billing_races (autocommit, as a view)

    def refused_by_its_own_rule(self, enc):
        """The restart of ``enc`` refused while the practice's own figures say uploads are open: the document's own
        prepaid rule, with its own sentence (refutation BC-r1-2-0: the practice-wide "are paused" was untrue)."""
        with self.assertRaises(billing.Refused) as refused, billing.restart_guard(enc):
            self.round(enc, 2, Round.QUEUED)
        self.assertEqual((refused.exception.message, refused.exception.code), (billing.RESTART_PREPAID_SHORT, 'funds'))
        self.assertFalse(Round.objects.filter(encounter=enc, number=2).exists())
        self.assertIsNone(self.figs().paused)
        billing.check_upload(self.membership())  # an upload is admitted meanwhile

    def test_a_prepaid_documents_retry_after_a_switch_to_monthly_says_its_own_rule_not_that_uploads_are_paused(self):
        failed = self.paused_with_a_failed_document()
        for enc in Round.objects.filter(state=Round.QUEUED).values_list('encounter_id', flat=True):
            self.end(models.Encounter.objects.get(pk=enc), Round.DONE)  # the $16 of credit used
        billing.change_method(self.account(), method=billing.MONTHLY, by=self.owner)
        self.refused_by_its_own_rule(failed)

    def test_a_retry_of_a_document_stored_at_a_higher_price_says_its_own_rule_not_that_uploads_are_paused(self):
        with override_settings(DOCUMENT_PRICE_CENTS=1200):
            failed = self.upload()
        self.end(failed, Round.FAILED)
        billing.set_credit_limit(self.account(), limit_cents=200, reason='practice_asked', **self.acts())
        self.bonus(800)
        self.assertEqual((self.figs().available_cents, self.figs().state), (1000, 'low'))
        self.refused_by_its_own_rule(failed)

    # --- the other direction (refutation BC-r4-2-1): a restart admitted while the figures say paused 'funds' ----------
    # the rule is the document's own method at its stored price (NEEDS 1.11, 2.5: the lead's reading to ratify); were
    # PLAN R4-14's "refused while paused" applied to every uncharged restart, both tests below turn red

    def restarted(self, enc, number):
        """A restart as every guarded path runs it - the guard around the start of the next round: ('admitted',), or
        ('refused', its code, its sentence)."""
        try:
            with billing.restart_guard(enc):
                self.round(enc, number, Round.QUEUED)
        except billing.Refused as exc:
            return ('refused', exc.code, exc.message)
        return ('admitted',)

    def upload_refused_code(self):
        with self.assertRaises(billing.Refused) as refused:
            billing.check_upload(self.membership())
        return refused.exception.code

    def test_a_pay_as_you_go_documents_retry_is_admitted_while_the_now_prepaid_practice_is_paused_for_funds(self):
        with now_at(2026, 12, 1, 9):
            self.monthly()
            old = self.upload()  # uploaded on pay as you go; its round fails: not charged
            self.end(old, Round.FAILED)
            billing.change_method(self.account(), method=billing.PREPAID, by=self.owner)
            control = self.upload()  # uploaded on the prepaid balance; its round fails too
            self.end(control, Round.FAILED)
            self.upload(), self.upload()  # the $16 of credit (nothing paid yet) held by two running reviews
            before = self.figs()
            self.assertEqual((before.method, before.available_cents, before.state, before.paused,
                              self.upload_refused_code()), ('prepaid', 0, 'paused', 'funds', 'funds'))
            self.assertEqual(self.restarted(control, 2), ('refused', 'funds', billing.RESTART_PAUSED))
            self.assertEqual(self.restarted(old, 2), ('admitted',))  # its method has no funds rule
        with now_at(2026, 12, 1, 10):
            self.end(old, Round.DONE, 2)
            after = self.figs()
        # its charge on this month's bill, as a pay-as-you-go document's is; the credit in use unchanged
        self.assertEqual(self.rows(old), [('not_charged', 0, 'failed', 1, False, None),
                                          ('document_charge', -800, '', 2, True, date(2026, 12, 1))])
        self.assertEqual((after.balance_cents, after.held_cents, after.credit_used_cents, after.available_cents,
                          after.paused, after.open_bill.amount_cents), (0, 1600, 1600, 0, 'funds', 800))

    def test_a_prepaid_document_its_stored_price_still_covers_is_admitted_while_uploads_are_paused_at_a_higher_price(
            self):
        account = billing.account_for(self.ws, create=True)
        self.pay(4100, account=account)  # $41 paid: the $40 tier
        old = self.upload()  # stored at $8.00; its round fails
        self.end(old, Round.FAILED)
        with override_settings(DOCUMENT_PRICE_CENTS=1200):
            control = self.upload()  # stored at $12.00; its round fails too
            self.end(control, Round.FAILED)
            for _ in range(6):
                self.upload()  # 6 x $12 held: available $41 - $72 + $40 = $9
            before = self.figs()
            self.assertEqual((before.price_cents, before.available_cents, before.state, before.paused,
                              self.upload_refused_code()), (1200, 900, 'paused', 'funds', 'funds'))
            self.assertEqual(self.restarted(control, 2), ('refused', 'funds', billing.RESTART_PAUSED))
            self.assertEqual(self.restarted(old, 2), ('admitted',))  # $9 available covers its stored $8
            after = self.figs()
            self.assertEqual((after.held_cents, after.available_cents, after.paused), (8000, 100, 'funds'))
            for enc_id in Round.objects.filter(state=Round.QUEUED).values_list('encounter_id', flat=True):
                self.end(models.Encounter.objects.get(pk=enc_id), Round.DONE)
            final = self.figs()
        # every held review finished: the balance stays within the credit limit
        self.assertEqual((final.balance_cents, final.held_cents, final.credit_used_cents), (4100 - 7200 - 800, 0, 3900))
        self.assertGreaterEqual(final.balance_cents, -final.credit_limit_cents)

    def test_a_restart_is_refused_while_a_bill_is_overdue_whatever_the_documents_method(self):
        # refutation BC-r1-3-3: only the funds arm was tested; the overdue arm could be deleted with every test green
        account = self.monthly()
        with now_at(2026, 11, 20, 12):
            self.end(self.upload(), Round.DONE)  # November's bill: $8.00, never paid
            monthly = self.upload()
            self.end(monthly, Round.FAILED)
            billing.change_method(account, method=billing.PREPAID, by=self.owner)
            self.bonus(8000)  # what is available covers a prepaid document: only the bill pauses its restart
            prepaid = self.upload()
            self.end(prepaid, Round.FAILED)
        with now_at(2026, 12, 30):
            self.assertEqual((self.figs().paused, self.figs().available_cents), ('bill_overdue', 9600))
            for enc in (monthly, prepaid):
                with self.subTest(method=enc.billable.method_at_upload):
                    with self.assertRaises(billing.Refused) as refused, billing.restart_guard(enc):
                        self.round(enc, 2, Round.QUEUED)
                    self.assertEqual((refused.exception.message, refused.exception.code),
                                     (billing.RESTART_PAUSED, 'bill_overdue'))
                    self.assertFalse(Round.objects.filter(encounter=enc, number=2).exists())

    def test_a_closed_practices_restart_answers_its_closed_sentence_before_any_money_rule(self):
        # refutation BC-r1-2-1: a closed and paused practice read the funds pause, whose every remedy is refused
        # 'closed'; the call's own refusal (jobs.CLOSED_MESSAGE) answers it, as intake answers a closed upload first
        failed = self.paused_with_a_failed_document()
        models.Workspace.objects.filter(pk=self.ws.pk).update(closed_at=timezone.now())
        with self.assertRaisesMessage(jobs.Refused, jobs.CLOSED_MESSAGE), billing.restart_guard(failed):
            jobs.retry(failed, self.operator)
        self.assertFalse(Round.objects.filter(encounter=failed, number=2).exists())


# --- the monthly bill (R4-4, BL S1) -------------------------------------------------------------------------------------

class MonthlyTests(BillingCase):
    def test_a_monthly_document_goes_on_the_bill_of_its_rounds_utc_month(self):
        self.monthly()
        late, early, across = self.upload(), self.upload(), self.upload()
        with now_at(2026, 11, 30, 23, 59, 59):  # settled at its done write's commit, as the hook settles it
            self.end(late, Round.DONE, finished=at(2026, 11, 30, 23, 59, 59))
        with now_at(2026, 12, 1, 0, 0, 5):
            self.end(early, Round.DONE, finished=at(2026, 12, 1, 0, 0, 0))
            # its round's month had ended when its charge was written: that bill closed (R4-4), so the next month's
            self.end(across, Round.DONE, finished=at(2026, 11, 30, 23, 59, 59))
        self.assertEqual([row[4:] for row in self.rows(late) + self.rows(early) + self.rows(across)],
                         [(True, date(2026, 11, 1)), (True, date(2026, 12, 1)), (True, date(2026, 12, 1))])
        self.assertEqual((self.figs().balance_cents, self.figs().held_cents, self.figs().available_cents), (0, 0, None))

    def test_the_balance_beyond_the_holds_is_used_first(self):
        self.bonus(800)
        self.monthly()
        first, second = self.upload(), self.upload()
        self.end(first, Round.DONE)
        self.end(second, Round.DONE)
        self.assertEqual([row[4] for row in self.rows(first) + self.rows(second)], [False, True])
        self.assertEqual(self.figs().balance_cents, 0)

    def test_a_monthly_charge_never_takes_what_a_prepaid_document_holds(self):
        self.bonus(800)
        held = self.upload()  # prepaid: the $8 of the balance is its own
        self.monthly()
        billed = self.upload()
        self.end(billed, Round.DONE)
        self.assertEqual(self.rows(billed)[0][4], True)  # on the bill: the balance beyond the hold is $0
        self.end(held, Round.DONE)
        self.assertEqual((self.figs().balance_cents, self.figs().credit_used_cents), (0, 0))

    def test_the_method_at_upload_decides(self):
        prepaid = self.upload()
        self.monthly()
        monthly = self.upload()
        billing.change_method(self.account(), method=billing.PREPAID, by=self.owner)
        self.end(prepaid, Round.DONE)
        self.end(monthly, Round.DONE)
        self.assertEqual([row[4] for row in self.rows(prepaid) + self.rows(monthly)], [False, True])

    def test_a_bill_closes_once_its_month_ends_is_due_then_pauses_uploads_until_its_payment(self):
        self.monthly()
        documents = [self.upload() for _ in range(2)]
        with mock.patch('django.utils.timezone.now', return_value=at(2026, 11, 20, 12)):
            for enc in documents:
                self.end(enc, Round.DONE)
            self.assertEqual(billing.sweep()['bills_closed'], 0)
        with mock.patch('django.utils.timezone.now', return_value=at(2026, 12, 1, 0, 1)):
            self.assertEqual(billing.sweep()['bills_closed'], 1)
            self.assertEqual(billing.sweep()['bills_closed'], 0)
            bill = billing.bills(self.account())[0]
            self.assertEqual(bill, billing.Bill(date(2026, 11, 1), 2, 1600, 0, 'due', date(2026, 12, 15),
                                                date(2026, 12, 30)))
        closed = models.MonthlyBill.objects.get()
        self.assertEqual((closed.documents, closed.amount_cents), (2, 1600))
        for moment, paused in ((at(2026, 12, 29, 23, 59, 59), None), (at(2026, 12, 30), 'bill_overdue')):
            with self.subTest(moment=moment), mock.patch('django.utils.timezone.now', return_value=moment):
                self.assertEqual(self.figs().paused, paused)
        with mock.patch('django.utils.timezone.now', return_value=at(2026, 12, 30, 1)):
            with self.assertRaises(billing.Refused) as refused:
                billing.check_upload(self.membership())
            self.assertEqual((refused.exception.code, refused.exception.message), ('bill_overdue',
                                                                                   billing.UPLOAD_PAUSED_BILL))
            self.assertEqual(billing.sweep()['bills_overdue'], 1)
            self.assertEqual(billing.sweep()['bills_overdue'], 0)
            nonce = str(uuid.uuid4())
            payment = self.pay(2000, nonce=nonce)
            self.assertEqual([(part.amount_cents, part.bill_period) for part in payment.parts],
                             [(1600, date(2026, 11, 1)), (400, None)])
            again = self.pay(2000, nonce=nonce)  # posted twice: the same rows, nothing more
            self.assertEqual((again.replayed, [part.pk for part in again.parts]),
                             (True, [part.pk for part in payment.parts]))
            self.assertIsNone(self.figs().paused)
            self.assertEqual(billing.bills(self.account())[0].state, 'paid')
            self.assertEqual(self.figs().balance_cents, 400)

    def test_two_closed_unpaid_bills_pause_uploads_from_the_oldest_and_paying_it_alone_reopens_them(self):
        # refutation BC-r3-3-0: every test closed one bill at most, so the unpaid bill read as the NEWEST closed one
        # survived - a practice two months behind admitted uploads while its oldest bill was past its pause day
        self.monthly()
        with now_at(2026, 10, 20, 12):
            self.end(self.upload(), Round.DONE)  # October's bill: due 15 November, pauses from 30 November
        with now_at(2026, 11, 20, 12):
            self.end(self.upload(), Round.DONE)  # November's bill: due 15 December, pauses from 30 December
        with now_at(2026, 12, 1, 0, 1):
            self.assertEqual(billing.sweep()['bills_closed'], 2)
        with now_at(2026, 12, 5, 9):  # October's pause day has passed, November's has not
            current = self.figs()
            self.assertEqual((current.unpaid_bill.period, current.paused, current.state),
                             (date(2026, 10, 1), 'bill_overdue', 'paused'))
            with self.assertRaises(billing.Refused) as refused:
                billing.check_upload(self.membership())
            self.assertEqual(refused.exception.code, 'bill_overdue')
            payment = self.pay(800)
            self.assertEqual([(part.amount_cents, part.bill_period) for part in payment.parts],
                             [(800, date(2026, 10, 1))])
            current = self.figs()
            self.assertEqual((current.unpaid_bill.period, current.paused), (date(2026, 11, 1), None))
            billing.check_upload(self.membership())  # admitted: November's bill pauses from 30 December

    def overdue_records(self):
        return [event.data for event in models.AuditEvent.objects.filter(event='billing.bill_overdue')]

    def test_a_bill_paid_before_its_pause_day_gets_no_overdue_record(self):
        # refutation BC-r3-3-4: with its owed check gone, the sweep recorded October's bill, paid on 10 November, as
        # "Monthly bill overdue: uploads paused" (amount 0); November's, left unpaid, is the control that it looked
        with now_at(2026, 10, 20, 12):
            self.monthly()
            self.end(self.upload(), Round.DONE)
        with now_at(2026, 11, 1, 0, 1):
            billing.sweep()  # October closes
        with now_at(2026, 11, 10, 9):
            self.pay(800)
        with now_at(2026, 11, 20, 12):
            self.end(self.upload(), Round.DONE)
        swept = []
        for moment in ((2026, 11, 30, 0, 1), (2026, 12, 1, 0, 1), (2026, 12, 30, 0, 1)):  # the two pause days
            with now_at(*moment):
                swept.append(billing.sweep()['bills_overdue'])
        self.assertEqual((swept, self.overdue_records()), ([0, 0, 1], [{'period': '2026-11-01', 'amount_cents': 800}]))

    def test_a_pause_day_no_sweep_saw_is_recorded_once_when_the_sweep_returns(self):
        # refutation BC-r3-3-4: no sweep from 1 November to 1 December (billing off, or the worker down), so October's
        # pause day (30 November) is first seen two months after its period; a look-back of one month never records it
        with now_at(2026, 10, 20, 12):
            self.monthly()
            self.end(self.upload(), Round.DONE)
        with now_at(2026, 12, 1, 0, 1):
            self.assertEqual(([billing.sweep()['bills_overdue'] for _ in range(2)], self.figs().paused),
                             ([1, 0], 'bill_overdue'))
        self.assertEqual(self.overdue_records(), [{'period': '2026-10-01', 'amount_cents': 800}])

    def test_a_january_bill_is_recorded_on_its_pause_day_two_months_on(self):
        # refutation BC-r3-3-4: a January bill pauses on 2 March (2027), two months after its period, with no sweep
        # missed - a look-back of one month would never record any January bill
        with now_at(2027, 1, 15, 12):
            self.monthly()
            self.end(self.upload(), Round.DONE)
        swept = []
        for moment in ((2027, 2, 1, 0, 1), (2027, 3, 1, 23, 59), (2027, 3, 2, 0, 1)):
            with now_at(*moment):
                swept.append(billing.sweep()['bills_overdue'])
        self.assertEqual((swept, self.overdue_records()), ([0, 0, 1], [{'period': '2027-01-01', 'amount_cents': 800}]))

    def test_bills_are_newest_first(self):
        # refutation BC-r3-3-5: every other reader of bills() held one bill, or two of equal figures, so oldest first
        # survived the suite (CONTRACT P2: newest first)
        with now_at(2026, 10, 1, 9):
            self.monthly()
        for month in (10, 11):
            with now_at(2026, month, 20, 12):
                self.end(self.upload(), Round.DONE)
        self.assertEqual([bill.period for bill in billing.bills(self.account(), now=at(2026, 12, 2))],
                         [date(2026, 11, 1), date(2026, 10, 1)])

    def test_a_monthly_account_with_nothing_billed_reads_this_months_open_bill(self):
        # refutation BC-r3-3-5: J1's bill for a monthly practice whose month holds no charge yet was untested
        with now_at(2026, 11, 1, 9):
            self.monthly()
        with now_at(2026, 11, 5, 12):
            expected = billing.Bill(date(2026, 11, 1), 0, 0, 0, 'open', date(2026, 12, 15), date(2026, 12, 30))
            self.assertEqual(self.figs().open_bill, expected)
            self.assertEqual(billing.figures_for(self.ws)[1].open_bill, expected)

    def test_a_charge_settled_after_its_months_bill_closed_goes_on_the_next_bill(self):
        self.monthly()
        first, late = self.upload(), self.upload()
        with now_at(2026, 11, 29):
            self.end(first, Round.DONE, finished=at(2026, 11, 29))
        with now_at(2026, 12, 1, 0, 2):
            billing.sweep()  # November closes with one document
            self.round(late, 1, Round.DONE, finished=at(2026, 11, 30, 23))  # its settle was missed
            billing.sweep()
        self.assertEqual(models.MonthlyBill.objects.get().amount_cents, 800)
        self.assertEqual(self.rows(late)[0][4:], (True, date(2026, 12, 1)))

    def late_charge(self, finished, back):
        """A monthly document whose round was written done at ``finished`` while billing was off (a switch-back, a
        stopped worker), so its charge is written by the worker's startup sweep at ``back``."""
        with now_at(*finished):
            enc = self.upload()
            with override_settings(BILLING='off'):
                self.end(enc, Round.DONE, finished=at(*finished))
        with now_at(*back):
            billing.worker_start()
        return self.rows(enc)[0][4:]

    def test_a_charge_written_weeks_after_its_months_end_never_makes_a_bill_already_past_its_pause_day(self):
        # refutation BC-r1-0-2: October had nothing else on its bill, so no bill row; a charge settled on 5 December
        # went on October's bill - due 15 November, pausing from 30 November - and uploads paused at once
        self.monthly()
        self.assertEqual(self.late_charge((2026, 10, 20, 13), (2026, 12, 5, 9)), (True, date(2026, 12, 1)))
        self.assertFalse(models.MonthlyBill.objects.exists())  # October has nothing on it; December still runs
        with now_at(2026, 12, 5, 9):
            current = self.figs()
            self.assertEqual((current.paused, current.unpaid_bill), (None, None))
            billing.check_upload(self.membership())  # admitted
            billing.sweep()
        self.assertFalse(models.AuditEvent.objects.filter(event='billing.bill_overdue').exists())

    def test_a_late_charge_goes_on_the_next_bill_though_its_month_had_nothing_on_its_bill(self):
        # refutation BC-r1-2-7: "a closed bill never grows" held only for a month with something on its bill
        self.monthly()
        self.assertEqual(self.late_charge((2026, 11, 30, 23), (2026, 12, 20, 9)), (True, date(2026, 12, 1)))
        self.assertFalse(models.MonthlyBill.objects.exists())
        with now_at(2026, 12, 31):
            self.assertEqual((self.figs().paused, self.figs().unpaid_bill), (None, None))

    def test_a_late_charge_keeps_its_rounds_month_while_that_month_runs_and_takes_the_next_once_it_ended(self):
        self.monthly()
        self.assertEqual(self.late_charge((2026, 10, 25), (2026, 11, 3)), (True, date(2026, 11, 1)))
        self.assertEqual(self.late_charge((2026, 11, 3), (2026, 11, 30, 23, 59)), (True, date(2026, 11, 1)))
        with now_at(2026, 12, 1, 0, 1):
            self.assertEqual(billing.sweep()['bills_closed'], 1)
        closed = models.MonthlyBill.objects.get()
        self.assertEqual((closed.period, closed.documents, closed.amount_cents), (date(2026, 11, 1), 2, 1600))

    def test_a_late_charge_never_lands_on_a_bill_whose_row_is_written_whatever_its_moment_says(self):
        # refutation BC-r1-1-3: a sweep that started before midnight settled a charge after another sweep had closed
        # November - with its own start as the charge's moment, onto the closed bill
        self.monthly()
        first, late = self.upload(), self.upload()
        with now_at(2026, 11, 30, 12):
            self.end(first, Round.DONE)
        self.round(late, 1, Round.DONE, finished=at(2026, 11, 30, 23, 59, 58))  # its settle was missed
        with now_at(2026, 12, 1, 0, 0, 1), mock.patch.object(billing, '_unsettled', return_value=[]):
            self.assertEqual(billing.sweep()['bills_closed'], 1)  # another sweep closes November without it
        with now_at(2026, 12, 1, 0, 0, 2):
            billing._settle(late.pk, now=at(2026, 11, 30, 23, 59, 59))  # the first sweep's start as its moment
        self.assertEqual(self.rows(late)[0][4:], (True, date(2026, 12, 1)))
        closed = models.MonthlyBill.objects.get()
        november = billing.bills(self.account(), now=at(2026, 12, 2))[-1]
        self.assertEqual((closed.documents, closed.amount_cents), (november.documents, november.amount_cents))

    def test_a_sweep_writes_a_late_charge_at_its_own_moment_not_at_the_sweeps_start(self):
        # refutation BC-r1-1-3: the charge's moment is the write's own, read once its locks are held
        self.monthly()
        late = self.upload()
        self.round(late, 1, Round.DONE, finished=at(2026, 11, 30, 23, 59, 58))  # its settle was missed
        with now_at(2026, 12, 1, 0, 0, 2):  # a sweep busy since before midnight writes it after
            billing.sweep(now=at(2026, 11, 30, 23, 59, 59))
        self.assertEqual(self.rows(late)[0][4:], (True, date(2026, 12, 1)))

    # --- refutation BC-r5-1-1: money a bonus or a refund puts in the balance never pays a bill already owed ---------
    # a bill is paid only by payments recorded against it (CONTRACT P2), a bonus always goes into the balance (BL R12),
    # and so does the part of a refund beyond what its own bill still owes (NEEDS 2.2) - so a practice may be paused
    # bill_overdue while its balance holds what that bill owes, until the payment is recorded (R4-4); the balance then
    # pays its next documents first, and no cent is made or lost. The lead's to keep or change (NEEDS 2.9): these pin
    # the rule as built, each beside its control, so a change to it is a deliberate one

    def october_on_its_bill(self):
        """A pay-as-you-go practice whose one document went on October's bill ($8.00), unpaid: its account."""
        with now_at(2026, 10, 1, 9):
            account = self.monthly()
        with now_at(2026, 10, 10, 12):
            first = self.upload()
            self.end(first, Round.DONE)
        self.assertEqual(self.rows(first), [('document_charge', -800, '', 1, True, date(2026, 10, 1))])
        return account

    def test_a_bonus_into_the_balance_never_pays_a_bill_owed_so_uploads_pause_on_its_pause_day(self):
        account = self.october_on_its_bill()
        with now_at(2026, 11, 20, 12):
            billing.sweep()  # October's bill row is written
            bonus = self.bonus(800, reason='review_failed')
        with now_at(2026, 11, 29, 23, 59, 59):  # the moment before October's pause day
            before = self.figs()
        with now_at(2026, 11, 30, 0, 0, 1):
            during = self.figs()
            with self.assertRaises(billing.Refused) as refused:
                self.upload()
            with self.assertRaises(billing.ActRefused) as nothing:  # no act moves the balance onto the bill
                self.pay(0, account=account)
        self.assertEqual((bonus.amount_cents, bonus.on_bill, bonus.bill_period), (800, False, None))
        self.assertEqual((before.balance_cents, before.paused, before.unpaid_bill.state), (800, None, 'due'))
        unpaid = during.unpaid_bill
        self.assertEqual((during.balance_cents, during.paused, unpaid.period, unpaid.amount_cents, unpaid.paid_cents,
                          unpaid.state), (800, 'bill_overdue', date(2026, 10, 1), 800, 0, 'overdue'))
        self.assertEqual((refused.exception.code, nothing.exception.code), ('bill_overdue', 'amount'))
        with now_at(2026, 11, 30, 12):  # the way out: the payment, which pays October; the bonus stays in the balance
            paid = self.pay(800, account=account)
            after = self.figs()
        with now_at(2026, 12, 1, 12):  # and the balance pays the next document first
            second = self.upload()
            self.end(second, Round.DONE)
        self.assertEqual([(part.amount_cents, part.bill_period) for part in paid.parts], [(800, date(2026, 10, 1))])
        self.assertEqual((after.balance_cents, after.paused, after.unpaid_bill), (800, None, None))
        self.assertEqual(self.rows(second), [('document_charge', -800, '', 1, False, None)])
        self.assertEqual(sum(Ledger.objects.values_list('amount_cents', flat=True)), 0)  # no cent made or lost

    def test_the_control_the_same_eight_dollars_recorded_as_a_payment_pays_october_and_nothing_pauses(self):
        account = self.october_on_its_bill()
        with now_at(2026, 11, 20, 12):
            billing.sweep()
            paid = self.pay(800, account=account)
        with now_at(2026, 11, 30, 0, 0, 1):
            during = self.figs()
            billing.check_upload(self.membership())  # admitted
        self.assertEqual([(part.amount_cents, part.bill_period) for part in paid.parts], [(800, date(2026, 10, 1))])
        self.assertEqual((during.balance_cents, during.paused, during.unpaid_bill), (0, None, None))

    def test_a_refund_beyond_its_paid_bill_never_pays_the_next_bill_owed_so_uploads_pause_on_its_pause_day(self):
        account = self.october_on_its_bill()
        charge = Ledger.objects.get(kind=billing.DOCUMENT_CHARGE)
        with now_at(2026, 11, 5, 12):
            billing.sweep()  # October closes
            paid = self.pay(800, account=account)  # oldest first: October
            second = self.upload()
            self.end(second, Round.DONE)  # nothing in the balance: on November's bill
        with now_at(2026, 11, 25, 12):
            refund = billing.refund_document(account, entry=charge, reason='review_failed', **self.acts())
        with now_at(2026, 12, 29, 23, 59, 59):  # the moment before November's pause day
            billing.sweep()  # November closes
            before = self.figs()
        with now_at(2026, 12, 30, 0, 0, 1):
            during = self.figs()
            with self.assertRaises(billing.Refused) as refused:
                self.upload()
        self.assertEqual([(part.amount_cents, part.bill_period) for part in paid.parts], [(800, date(2026, 10, 1))])
        self.assertEqual(self.rows(second), [('document_charge', -800, '', 1, True, date(2026, 11, 1))])
        # October owes nothing, so all of the refund goes into the balance
        self.assertEqual([(part.amount_cents, part.on_bill, part.bill_period) for part in refund.parts],
                         [(800, False, None)])
        self.assertEqual((before.balance_cents, before.paused, before.unpaid_bill.period, before.unpaid_bill.state),
                         (800, None, date(2026, 11, 1), 'due'))
        unpaid = during.unpaid_bill
        self.assertEqual((during.balance_cents, during.paused, unpaid.period, unpaid.amount_cents - unpaid.paid_cents,
                          unpaid.state), (800, 'bill_overdue', date(2026, 11, 1), 800, 'overdue'))
        self.assertEqual(refused.exception.code, 'bill_overdue')

    def test_the_control_a_refund_while_its_own_bill_owes_comes_off_that_bill_and_nothing_pauses(self):
        account = self.october_on_its_bill()
        charge = Ledger.objects.get(kind=billing.DOCUMENT_CHARGE)
        with now_at(2026, 11, 20, 12):
            billing.sweep()
            refund = billing.refund_document(account, entry=charge, reason='review_failed', **self.acts())
        with now_at(2026, 11, 30, 0, 0, 1):
            during = self.figs()
        self.assertEqual([(part.amount_cents, part.on_bill, part.bill_period) for part in refund.parts],
                         [(800, True, date(2026, 10, 1))])
        self.assertEqual((during.balance_cents, during.paused, during.unpaid_bill), (0, None, None))

    def test_the_control_a_refund_before_the_next_charge_is_used_first_and_nothing_pauses(self):
        account = self.october_on_its_bill()
        charge = Ledger.objects.get(kind=billing.DOCUMENT_CHARGE)
        with now_at(2026, 11, 5, 12):
            billing.sweep()
            self.pay(800, account=account)  # October paid
            refund = billing.refund_document(account, entry=charge, reason='review_failed', **self.acts())
            second = self.upload()
            self.end(second, Round.DONE)  # the balance - the refund - is used first: nothing on November's bill
        with now_at(2026, 12, 30, 0, 0, 1):
            billing.sweep()
            during = self.figs()
        self.assertEqual([(part.amount_cents, part.on_bill, part.bill_period) for part in refund.parts],
                         [(800, False, None)])
        self.assertEqual(self.rows(second), [('document_charge', -800, '', 1, False, None)])
        self.assertEqual((during.balance_cents, during.paused, during.unpaid_bill), (0, None, None))


# --- where a payment goes: the credit in use first (R4-3), then the bills still owed, then the balance ----------------

class PaymentOrderTests(BillingCase):
    """Refutation BC-r1-0-1 and BC-r1-2-2: a payment repaid a bill before the credit in use, so credit used before a
    switch to pay as you go was never asked for again, and a prepaid owner's funds went onto a bill not yet due."""

    def test_a_payment_repays_the_credit_first_and_a_monthly_account_owing_it_pauses_by_its_bill(self):
        with now_at(2026, 11, 20, 12):
            for _ in range(2):
                self.end(self.upload(), Round.DONE)  # nothing paid: the $16 of credit used
            self.assertEqual(self.figs().balance_cents, -1600)
            self.monthly()
            self.end(self.upload(), Round.DONE)  # November's bill: $8
        with now_at(2026, 12, 1, 0, 1):
            billing.sweep()
        with now_at(2026, 12, 2, 10):
            payment = self.pay(800)
            self.assertEqual([(part.amount_cents, part.bill_period) for part in payment.parts], [(800, None)])
            current = self.figs()
            self.assertEqual((current.balance_cents, current.unpaid_bill.amount_cents, current.unpaid_bill.paid_cents,
                              current.paused), (-800, 800, 0, None))
        with now_at(2026, 12, 30):  # what is owed is asked for by the bill's terms
            self.assertEqual(self.figs().paused, 'bill_overdue')
            with self.assertRaises(billing.Refused):
                billing.check_upload(self.membership())
            self.pay(800)
            self.assertEqual((self.figs().balance_cents, self.figs().paused), (0, 'bill_overdue'))
            payment = self.pay(800)
            self.assertEqual([(part.amount_cents, part.bill_period) for part in payment.parts],
                             [(800, date(2026, 11, 1))])
            current = self.figs()
            self.assertEqual((current.balance_cents, current.credit_used_cents, current.paused, current.unpaid_bill),
                             (0, 0, None, None))  # $24 paid: the $16 of credit and the $8 bill

    def leftover_bill_and_the_credit_used(self):
        """Prepaid again after a monthly spell: $8 on this month's open bill, and the $16 of credit in use."""
        self.monthly()
        self.end(self.upload(), Round.DONE)
        billing.change_method(self.account(), method=billing.PREPAID, by=self.owner)
        for _ in range(2):
            self.end(self.upload(), Round.DONE)
        current = self.figs()
        self.assertEqual((current.balance_cents, current.available_cents, current.paused), (-1600, 0, 'funds'))
        return billing.request_funds(self.account(), amount_cents=800, by=self.owner, client_key=uuid.uuid4())

    def test_a_prepaid_payment_answering_a_funds_request_repays_the_credit_before_a_bill_not_yet_due(self):
        with now_at(2026, 11, 10, 9):
            request = self.leftover_bill_and_the_credit_used()
            payment = self.pay(800, funds_request=request)
            self.assertEqual([(part.amount_cents, part.bill_period) for part in payment.parts], [(800, None)])
            current = self.figs()
            self.assertEqual((current.balance_cents, current.credit_used_cents, current.available_cents,
                              current.paused), (-800, 800, 800, None))
            self.assertTrue(billing.funds_requests(self.account())[0].answered)
            self.upload()  # admitted
            self.assertEqual(billing.bills(self.account())[0][:5], (date(2026, 11, 1), 1, 800, 0, 'open'))

    def test_a_payment_of_the_whole_credit_frees_it_all_and_leaves_the_open_bill_to_its_terms(self):
        with now_at(2026, 11, 10, 9):
            self.leftover_bill_and_the_credit_used()
            payment = self.pay(1600)
            self.assertEqual([(part.amount_cents, part.bill_period) for part in payment.parts], [(1600, None)])
            current = self.figs()
            self.assertEqual((current.balance_cents, current.held_cents, current.available_cents,
                              current.documents_left, current.state, current.paused), (0, 0, 1600, 2, 'low', None))
            self.assertEqual(billing.bills(self.account())[0][:5], (date(2026, 11, 1), 1, 800, 0, 'open'))

    def test_a_monthly_balance_below_zero_from_a_prepaid_documents_retry_is_repaid_first_too(self):
        with now_at(2026, 11, 20, 12):
            self.bonus(800)
            held = self.upload()  # prepaid: it holds the $8
            self.monthly()
            self.end(held, Round.FAILED)
            self.end(self.upload(), Round.DONE)  # a monthly document paid from the balance: $0 left
            with billing.restart_guard(held):  # judged by its own (prepaid) rules: the $16 of credit admits it
                self.round(held, 2, Round.QUEUED)
            self.end(held, Round.DONE, 2)  # charged from the balance it was uploaded under
            self.assertEqual((self.figs().method, self.figs().balance_cents), ('monthly', -800))
        with now_at(2026, 12, 3, 9):
            self.end(self.upload(), Round.DONE)  # December's bill: $8
        with now_at(2027, 1, 1, 0, 1):
            billing.sweep()
        with now_at(2027, 1, 2, 10):
            payment = self.pay(800)
            self.assertEqual([(part.amount_cents, part.bill_period) for part in payment.parts], [(800, None)])
        with now_at(2027, 1, 30):
            self.assertEqual((self.figs().balance_cents, self.figs().paused), (0, 'bill_overdue'))
            self.pay(800)
            self.assertEqual((self.figs().balance_cents, self.figs().paused), (0, None))

    def two_bills_owed(self):
        """October's and November's bills, $8 each, closed and unpaid: on 5 December October is past its pause day
        (30 November) and November only due (it pauses from 30 December)."""
        with now_at(2026, 10, 20, 12):
            self.monthly()
            self.end(self.upload(), Round.DONE)
        with now_at(2026, 11, 1, 0, 1):
            billing.sweep()
        with now_at(2026, 11, 20, 12):
            self.end(self.upload(), Round.DONE)
        with now_at(2026, 12, 1, 0, 1):
            billing.sweep()

    def test_a_payment_goes_against_the_oldest_bill_still_owed_first_and_lifts_its_pause(self):
        # refutation BC-r3-3-1: every payment test met at most one bill still owed, so a payment against the newest
        # bill first - November's, not yet due, paid; October's left overdue and uploads paused - passed the suite
        self.two_bills_owed()
        with now_at(2026, 12, 5, 9):
            self.assertEqual((self.figs().paused, self.figs().unpaid_bill.period), ('bill_overdue', date(2026, 10, 1)))
            payment = self.pay(800)
            self.assertEqual([(part.amount_cents, part.bill_period) for part in payment.parts],
                             [(800, date(2026, 10, 1))])
            current = self.figs()
            self.assertEqual((current.paused, current.unpaid_bill.period), (None, date(2026, 11, 1)))
            billing.check_upload(self.membership())  # admitted: the overdue bill is paid

    def test_a_payment_beyond_the_oldest_bill_goes_against_the_next_and_the_rest_into_the_balance(self):
        self.two_bills_owed()
        with now_at(2026, 12, 5, 9):
            payment = self.pay(2000)
            self.assertEqual([(part.amount_cents, part.bill_period) for part in payment.parts],
                             [(800, date(2026, 10, 1)), (800, date(2026, 11, 1)), (400, None)])
            current = self.figs()
            self.assertEqual((current.balance_cents, current.paused, current.unpaid_bill), (400, None, None))


# --- the operators' acts and an owner's (R4-5, R4-15) -------------------------------------------------------------------

class ActTests(BillingCase):
    def test_a_bonus_is_one_row_into_the_balance_idempotent_by_its_nonce(self):
        self.monthly()
        acts = self.acts()
        first = billing.give_bonus(self.account(), amount_cents=1600, reason='service_down', note='Sorry.', **acts)
        again = billing.give_bonus(self.account(), amount_cents=1600, reason='service_down', note='Sorry.', **acts)
        self.assertEqual((first.pk, first.replayed, again.replayed), (again.pk, False, True))
        self.assertEqual(self.rows(), [('method_changed', 0, 'monthly', None, False, None),
                                       ('bonus', 1600, 'service_down', None, False, None)])
        self.assertEqual(models.AuditEvent.objects.get(event='billing.bonus_given').data,
                         {'amount_cents': 1600, 'reason': 'service_down', 'note': True,
                          'requested_by': 'Dr Synthetic, by phone'})

    def test_each_act_refuses_outside_its_rule(self):
        account = billing.account_for(self.ws, create=True)
        cases = [(lambda: billing.give_bonus(account, amount_cents=900, reason='goodwill', note='', **self.acts()),
                  'amount'),
                 (lambda: billing.give_bonus(account, amount_cents=800.0, reason='goodwill', note='', **self.acts()),
                  'amount'),
                 (lambda: billing.give_bonus(account, amount_cents=800, reason='trial', note='', **self.acts()),
                  'reason'),
                 (lambda: billing.set_credit_limit(account, limit_cents=-1, reason='closing', **self.acts()), 'amount'),
                 (lambda: billing.set_credit_limit(account, limit_cents=0, reason='because', **self.acts()), 'reason'),
                 (lambda: billing.change_method(account, method='prepaid', by=self.owner), 'same_method'),
                 (lambda: self.pay(0), 'amount'),
                 (lambda: billing.request_funds(account, amount_cents=1000, by=self.owner, client_key=uuid.uuid4()),
                  'amount'),
                 (lambda: billing.request_funds(account, amount_cents=200800, by=self.owner, client_key=uuid.uuid4()),
                  'amount')]
        # integer cents at every money writer, not the bonus's alone (refutation BC-r4-2-0): a float, a Decimal or a
        # boolean amount is refused though the writer's bounds would admit it (800.0 alone reaches the funds request's
        # integer check: 800.5 and True fail its price multiple and its least first)
        for amount in (800.5, 800.0, Decimal('800'), True):
            cases += [(lambda amount=amount: self.pay(amount), 'amount'),
                      (lambda amount=amount: billing.set_credit_limit(account, limit_cents=amount, reason='closing',
                                                                      **self.acts()), 'amount'),
                      (lambda amount=amount: billing.request_funds(account, amount_cents=amount, by=self.owner,
                                                                   client_key=uuid.uuid4()), 'amount')]
        for index, (act, code) in enumerate(cases):
            with self.subTest(case=index, code=code):  # each case judged in its own subtest: every bad one is reported
                with self.assertRaises(billing.ActRefused) as refused:
                    act()
                self.assertEqual(refused.exception.code, code)
        self.assertEqual(Ledger.objects.count(), 0)
        self.assertFalse(models.FundsRequest.objects.exists())
        self.assertFalse(models.AuditEvent.objects.filter(event__startswith='billing.').exists())
        self.assertIsNone(billing.account_for(self.ws).credit_limit_cents)
        for shape in (lambda: billing.give_bonus(account, amount_cents=800, reason='goodwill', note='', by=self.operator,
                                                 requested_by=' ', nonce=uuid.uuid4()),
                      lambda: billing.give_bonus(account, amount_cents=800, reason='goodwill', note='x' * 201,
                                                 **self.acts()),
                      lambda: self.pay(800, reference='no digits'), lambda: self.pay(800, paid_by='card'),
                      lambda: self.pay(800, received_on=timezone.now().date() + timedelta(days=1)),
                      lambda: billing.give_bonus(account, amount_cents=800, reason='goodwill', note='',
                                                 by=self.operator, requested_by='Dr S', nonce='not-a-uuid')):
            with self.assertRaises(ValueError):
                shape()

    def test_an_amount_not_whole_cents_is_refused_under_a_key_used_before_too(self):
        # refutation BC-r5-0-2: the test above takes a fresh key for every case, and each keyed writer read its key's
        # earlier act before it judged the amount - so 800.0 or Decimal('800') under the nonce of an 800 bonus was that
        # bonus replayed, never refused 'amount' (the payment and the limit alike; the funds request never read the
        # amount of a key used before). The shape is now judged first, beside the writers' other shape checks
        account = billing.account_for(self.ws, create=True)
        terms, day = dict(by=self.operator, requested_by='Dr Synthetic, by phone'), timezone.now().date()
        bonus_nonce, limit_nonce, one_cent_limit, pay_nonce, one_cent_pay, funds_key = (str(uuid.uuid4())
                                                                                        for _ in range(6))

        def bonus(amount):
            return billing.give_bonus(account, amount_cents=amount, reason='goodwill', note='', nonce=bonus_nonce,
                                      **terms)

        def limit(amount, nonce=limit_nonce):
            return billing.set_credit_limit(account, limit_cents=amount, reason='closing', nonce=nonce, **terms)

        def pay(amount, nonce=pay_nonce):
            return billing.record_payment(account, amount_cents=amount, paid_by=billing.CHECK, reference='Check 1001',
                                          received_on=day, nonce=nonce, **terms)

        def funds(amount):
            return billing.request_funds(account, amount_cents=amount, by=self.owner, client_key=funds_key)

        firsts = [bonus(800), limit(4000), limit(1, one_cent_limit), pay(4000), pay(1, one_cent_pay), funds(800)]
        self.assertEqual([row.replayed for row in firsts], [False] * 6)
        # the controls: the same act again in whole cents is still the earlier act replayed (a funds request's key
        # answers its request whatever whole amount comes with it: J4)
        self.assertEqual([bonus(800).replayed, limit(4000).replayed, pay(4000).replayed, funds(800).replayed,
                          funds(1600).replayed], [True] * 5)
        written = (Ledger.objects.count(), models.FundsRequest.objects.count(),
                   models.AuditEvent.objects.filter(event__startswith='billing.').count())
        cases = [('bonus 800.0', lambda: bonus(800.0)), ("bonus Decimal('800')", lambda: bonus(Decimal('800'))),
                 ('limit 4000.0', lambda: limit(4000.0)), ("limit Decimal('4000')", lambda: limit(Decimal('4000'))),
                 ('limit True after 1', lambda: limit(True, one_cent_limit)),
                 ('payment 4000.0', lambda: pay(4000.0)), ("payment Decimal('4000')", lambda: pay(Decimal('4000'))),
                 ('payment True after 1', lambda: pay(True, one_cent_pay)),
                 ('funds 800.0', lambda: funds(800.0)), ("funds Decimal('800')", lambda: funds(Decimal('800'))),
                 ('funds True', lambda: funds(True)), ('funds 800.5', lambda: funds(800.5))]
        for name, act in cases:
            with self.subTest(case=name):  # each case its own subtest: every bad one is reported
                with self.assertRaises(billing.ActRefused) as refused:
                    act()
                self.assertEqual(refused.exception.code, 'amount')
        self.assertEqual((Ledger.objects.count(), models.FundsRequest.objects.count(),
                          models.AuditEvent.objects.filter(event__startswith='billing.').count()), written)

    def test_a_nonce_already_used_for_one_act_is_refused_for_another_and_writes_nothing(self):
        # refutation BC-r1-0-5: a second payment, bonus or limit under an earlier act's nonce, with other money or
        # terms, was answered as the earlier act replayed - and the money received never entered the ledger
        account = billing.account_for(self.ws, create=True)
        self.monthly()
        with now_at(2026, 11, 20, 12):
            for _ in range(2):
                self.end(self.upload(), Round.DONE)  # $16 on November's bill: a payment of $20 splits
        payment_nonce, bonus_nonce, limit_nonce = (str(uuid.uuid4()) for _ in range(3))
        with now_at(2026, 11, 21, 9):
            first = self.pay(2000, nonce=payment_nonce)
            self.assertEqual(len(first.parts), 2)
            self.assertTrue(self.pay(2000, nonce=payment_nonce).replayed)  # the same act again: its rows
            self.assertTrue(self.pay(2000, nonce=payment_nonce, reference='  Check 1001 ').replayed)  # padded alike
            billing.give_bonus(account, amount_cents=800, reason='goodwill', note='', by=self.operator,
                               requested_by='Dr Synthetic, by phone', nonce=bonus_nonce)
            billing.set_credit_limit(account, limit_cents=0, reason='late_payments', by=self.operator,
                                     requested_by='Dr Synthetic, by phone', nonce=limit_nonce)
            rows, events = Ledger.objects.count(), models.AuditEvent.objects.count()
            others = [
                lambda: self.pay(40000, nonce=payment_nonce),
                lambda: self.pay(2000, nonce=payment_nonce, paid_by=billing.BANK_TRANSFER),
                lambda: self.pay(2000, nonce=payment_nonce, reference='Check 2002'),
                lambda: self.pay(2000, nonce=payment_nonce, received_on=date(2026, 11, 20)),
                lambda: self.pay(2000, nonce=payment_nonce, requested_by='Someone else'),
                lambda: billing.give_bonus(account, amount_cents=8000, reason='goodwill', note='', by=self.operator,
                                           requested_by='Dr Synthetic, by phone', nonce=bonus_nonce),
                lambda: billing.give_bonus(account, amount_cents=800, reason='service_down', note='', by=self.operator,
                                           requested_by='Dr Synthetic, by phone', nonce=bonus_nonce),
                lambda: billing.give_bonus(account, amount_cents=900, reason='trial', note='', by=self.operator,
                                           requested_by='Dr Synthetic, by phone', nonce=bonus_nonce),
                lambda: billing.set_credit_limit(account, limit_cents=40000, reason='late_payments', by=self.operator,
                                                 requested_by='Dr Synthetic, by phone', nonce=limit_nonce),
                lambda: billing.set_credit_limit(account, limit_cents=None, reason='late_payments', by=self.operator,
                                                 requested_by='Dr Synthetic, by phone', nonce=limit_nonce),
            ]
            for index, act in enumerate(others):
                with self.subTest(other=index), self.assertRaisesMessage(ValueError, 'That key names another act.'):
                    act()
            self.assertEqual((Ledger.objects.count(), models.AuditEvent.objects.count()), (rows, events))
            self.assertEqual(self.figs().credit_limit_cents, 0)

    def test_a_closed_practice_changes_by_no_act_and_reads_on(self):
        account = billing.account_for(self.ws, create=True)
        self.bonus(800)
        models.Workspace.objects.filter(pk=self.ws.pk).update(closed_at=timezone.now())
        for act in (lambda: self.bonus(800), lambda: self.pay(800),
                    lambda: billing.change_method(account, method='monthly', by=self.owner),
                    lambda: billing.request_funds(account, amount_cents=800, by=self.owner, client_key=uuid.uuid4()),
                    lambda: billing.set_credit_limit(account, limit_cents=0, reason='closing', **self.acts())):
            with self.assertRaises(billing.ActRefused) as refused:
                act()
            self.assertEqual(refused.exception.code, 'closed')
        self.assertEqual(self.figs().balance_cents, 800)

    def test_a_refund_goes_back_once_into_the_balance_or_off_the_bill_that_still_owes(self):
        prepaid = self.upload()
        self.end(prepaid, Round.DONE)
        charge = Ledger.objects.get(kind='document_charge', encounter=prepaid)
        acts = self.acts()
        refund = billing.refund_document(self.account(), entry=charge, reason='review_failed', **acts)
        again = billing.refund_document(self.account(), entry=charge, reason='review_failed', **acts)
        self.assertEqual((refund.amount_cents, refund.on_bill, refund.refund_of_id, again.pk, again.replayed),
                         (800, False, charge.pk, refund.pk, True))
        with self.assertRaises(billing.ActRefused) as refused:
            billing.refund_document(self.account(), entry=charge, reason='uploaded_by_mistake', **self.acts())
        self.assertEqual(refused.exception.code, 'refunded')
        with self.assertRaises(billing.ActRefused) as refused:
            billing.refund_document(self.account(), entry=refund, reason='review_failed', **self.acts())
        self.assertEqual(refused.exception.code, 'not_charged')
        self.assertEqual(self.figs().balance_cents, 0)
        self.monthly()
        billed = [self.upload() for _ in range(2)]
        for enc in billed:
            self.end(enc, Round.DONE)
        period = billing.bill_period(timezone.now())
        self.pay(1000)  # the bill of 1600 now owes 600
        charge = Ledger.objects.get(kind='document_charge', encounter=billed[0])
        acts = self.acts()
        refund = billing.refund_document(self.account(), entry=charge, reason='uploaded_by_mistake', **acts)
        self.assertEqual([(part.amount_cents, part.bill_period) for part in refund.parts], [(600, period), (200, None)])
        again = billing.refund_document(self.account(), entry=charge.pk, reason='uploaded_by_mistake', **acts)
        self.assertEqual([part.pk for part in again.parts], [part.pk for part in refund.parts])
        bill = billing.bills(self.account())[0]
        # one document left on the bill, at its price (never paid beyond what it asks); the $2 of the payment beyond
        # it went into the balance with the refund's second part
        self.assertEqual((bill.documents, bill.amount_cents, bill.paid_cents), (1, 800, 800))
        self.assertEqual(self.figs().balance_cents, 200)

    def test_an_owners_funds_request_and_method_change_are_ledger_rows_of_amount_zero(self):
        account = billing.account_for(self.ws, create=True)
        key = uuid.uuid4()
        request = billing.request_funds(account, amount_cents=8000, by=self.owner, client_key=key)
        again = billing.request_funds(account, amount_cents=8000, by=self.owner, client_key=str(key))
        self.assertEqual((request.pk, request.replayed, again.replayed), (again.pk, False, True))
        self.assertEqual([(row.kind, row.amount_cents, row.funds_request_id) for row in Ledger.objects.all()],
                         [('funds_requested', 0, request.pk)])
        self.assertFalse(billing.funds_requests(account)[0].answered)
        self.pay(8000, funds_request=request)
        self.assertTrue(billing.funds_requests(account)[0].answered)
        billing.change_method(account, method=billing.MONTHLY, by=self.owner)
        self.assertEqual(account.method, 'monthly')
        with self.assertRaises(billing.ActRefused) as refused:
            billing.request_funds(account, amount_cents=8000, by=self.owner, client_key=uuid.uuid4())
        self.assertEqual(refused.exception.code, 'not_prepaid')
        event = models.AuditEvent.objects.get(event='billing.method_changed')
        self.assertEqual((event.actor_id, event.data), (self.owner.pk, {'from': 'prepaid', 'to': 'monthly'}))

    def test_funds_requests_are_newest_first(self):
        # refutation BC-r3-3-5: every reader of funds_requests() held one request, so oldest first survived the suite
        account = billing.account_for(self.ws, create=True)
        made = []
        for day in (2, 3):
            with now_at(2026, 11, day, 9):
                made.append(billing.request_funds(account, amount_cents=800, by=self.owner, client_key=uuid.uuid4()))
        self.assertEqual([row.pk for row in billing.funds_requests(account)], [made[1].pk, made[0].pk])


# --- a bill's figures after a refund split off a part-paid bill (refutation BC-r1-0-4, BC-r1-2-6) ---------------------

class SplitRefundBillTests(BillingCase):
    """A refund off a part-paid bill comes off it up to what it still owes, the rest into the balance; the bill's own
    figures counted the refund as a whole document removed but took off only its on-bill part - "one $8 document
    billed $12.00", or "0 documents asking $4.00" - and the close stored it so."""

    def billed(self, count, *, prices=()):
        self.monthly()
        documents = []
        for index in range(count):
            with override_settings(DOCUMENT_PRICE_CENTS=prices[index] if prices else 800):
                documents.append(self.upload())
        for enc in documents:
            self.end(enc, Round.DONE)
        return documents

    def refund(self, enc):
        charge = Ledger.objects.get(kind='document_charge', encounter=enc)
        return billing.refund_document(self.account(), entry=charge, reason='uploaded_by_mistake', **self.acts())

    def figures_and_close(self):
        bill = billing.bills(self.account())[0]
        self.assertEqual(self.figs().open_bill, bill)
        with now_at(2026, 12, 1, 0, 1):
            billing.sweep()
        closed = models.MonthlyBill.objects.get()
        event = models.AuditEvent.objects.get(event='billing.bill_closed')
        return ((bill.documents, bill.amount_cents, bill.paid_cents), (closed.documents, closed.amount_cents),
                (event.data['documents'], event.data['amount_cents']))

    def test_a_refund_split_off_a_part_paid_bill_leaves_one_document_at_its_price(self):
        with now_at(2026, 11, 20, 12):
            first, _second = self.billed(2)
            self.pay(1200)  # the $16 bill owes $4
            refund = self.refund(first)
            self.assertEqual([(part.amount_cents, part.bill_period) for part in refund.parts],
                             [(400, date(2026, 11, 1)), (400, None)])
            self.assertEqual(self.figs().balance_cents, 400)
            self.assertEqual(self.figures_and_close(), ((1, 800, 800), (1, 800), (1, 800)))

    def test_a_refund_of_a_bills_only_document_after_part_of_it_was_paid_leaves_nothing_on_it(self):
        with now_at(2026, 11, 20, 12):
            enc, = self.billed(1)
            self.pay(400)
            self.refund(enc)
            self.assertEqual(self.figs().balance_cents, 400)
            self.assertEqual(self.figures_and_close(), ((0, 0, 0), (0, 0), (0, 0)))

    def test_the_bill_reads_the_same_in_either_order_and_at_each_documents_stored_price(self):
        with now_at(2026, 11, 20, 12):
            first, _second = self.billed(2, prices=(800, 1000))
            self.refund(first)  # the refund first: $8 off the unpaid bill, whole
            self.pay(1200)
            bill = billing.bills(self.account())[0]
            self.assertEqual((bill.documents, bill.amount_cents, bill.paid_cents), (1, 1000, 1000))
            self.assertEqual(self.figs().balance_cents, 200)


# --- two practices: each reads, spends, is billed and pays from its own rows (refutation BC-r1-3-4) ---------------------

class TwoPracticesTests(BillingCase):
    """Every other money test builds one practice with billing rows, so dropping the account filter from the ledger's
    sums or from the holds survived the whole suite: one practice could spend, be billed for, or be refused on
    another's money."""

    def second(self):
        other = f.workspace('Synthetic second billing practice')
        return other, f.member(other, role=models.Membership.OWNER), f.member(other)

    def test_each_practice_reads_and_spends_only_its_own_balance_and_holds(self):
        other, _owner, colleague = self.second()
        self.upload(colleague, other), self.upload(colleague, other)  # the second practice holds its $16 of credit
        self.upload()  # the first practice's own $16 of credit admits it, whatever the second holds
        self.bonus(8000)
        for ws, expected in ((self.ws, (8000, 800, 1600, 8800, None)), (other, (0, 1600, 1600, 0, 'funds'))):
            for current in (billing.figures(self.account(ws)), billing.figures_for(ws)[1]):
                with self.subTest(practice=ws.name):
                    self.assertEqual((current.balance_cents, current.held_cents, current.credit_limit_cents,
                                      current.available_cents, current.paused), expected)
        with self.assertRaises(billing.Refused):  # never on the first practice's money
            self.upload(colleague, other)

    def test_each_monthly_practice_is_billed_and_paid_on_its_own_bill(self):
        other, owner, colleague = self.second()
        self.monthly()
        billing.change_method(billing.account_for(other, create=True), method=billing.MONTHLY, by=owner)
        documents = [self.upload(), self.upload(colleague, other), self.upload(colleague, other)]
        with now_at(2026, 11, 20, 12):
            for enc in documents:
                self.end(enc, Round.DONE)
        with now_at(2026, 12, 1, 0, 1):
            self.assertEqual(billing.sweep()['bills_closed'], 2)
            self.assertEqual([billing.bills(self.account(ws))[0][1:3] for ws in (self.ws, other)],
                             [(1, 800), (2, 1600)])
            self.assertEqual(sorted(models.MonthlyBill.objects.values_list('documents', 'amount_cents')),
                             [(1, 800), (2, 1600)])
            payment = self.pay(2000)
        self.assertEqual([(part.amount_cents, part.bill_period) for part in payment.parts],
                         [(800, date(2026, 11, 1)), (1200, None)])

    def test_one_owners_funds_request_key_on_another_practice_is_refused_and_writes_nothing(self):
        # refutation BC-r3-3-5: without the other-practice arm the second practice's request answered the first's as
        # its replay - its id and amount in the other practice's answer - and was never written
        other = f.workspace('Synthetic second billing practice')
        models.Membership.objects.create(user=self.owner, workspace=other, role=models.Membership.OWNER)
        first_account = billing.account_for(self.ws, create=True)
        second_account = billing.account_for(other, create=True)
        key = uuid.uuid4()
        billing.request_funds(first_account, amount_cents=800, by=self.owner, client_key=key)
        counts = (models.FundsRequest.objects.count(), Ledger.objects.count(), models.AuditEvent.objects.count())
        with self.assertRaisesMessage(ValueError, 'That key names another act.'):
            billing.request_funds(second_account, amount_cents=1600, by=self.owner, client_key=key)
        self.assertEqual((models.FundsRequest.objects.count(), Ledger.objects.count(),
                          models.AuditEvent.objects.count()), counts)


# --- the figures' budget and the ledger's pages -------------------------------------------------------------------------

class FiguresAndLedgerTests(BillingCase):
    def test_the_figures_cost_at_most_two_statements_and_none_for_no_account(self):
        enc = self.upload()
        self.end(enc, Round.DONE)
        self.upload()
        account = self.account()
        for read in (lambda: billing.figures(account), lambda: billing.figures_for(self.ws)[1]):
            with CaptureQueriesContext(connection) as queries:
                current = read()
            self.assertLessEqual(len(queries.captured_queries), 2)
            self.assertEqual((current.balance_cents, current.held_cents), (-800, 800))
        other = f.workspace('Synthetic practice with no account')
        with CaptureQueriesContext(connection) as queries:
            self.assertIsNone(billing.figures_for(other)[0])
            billing.figures(None)
        self.assertEqual(len(queries.captured_queries), 1)

    def test_pages_are_newest_first_with_each_rows_balance_after_and_never_repeat_a_row(self):
        account = billing.account_for(self.ws, create=True)
        moment = at(2026, 11, 2, 9)
        with mock.patch('django.utils.timezone.now', return_value=moment):  # equal times: the id orders them
            for _ in range(5):
                self.bonus(800)
        rows, cursor = billing.ledger_page(account, limit=2)
        seen = [row.pk for row in rows]
        self.assertEqual([row.balance_after_cents for row in rows], [4000, 3200])
        while cursor:
            rows, cursor = billing.ledger_page(account, before=cursor, limit=2)
            seen += [row.pk for row in rows]
            self.assertEqual(rows[-1].balance_after_cents, 4000 - 800 * (len(seen) - 1))
        self.assertEqual(sorted(seen), sorted(Ledger.objects.values_list('pk', flat=True)))
        self.assertEqual(len(seen), len(set(seen)))
        self.assertEqual(billing.ledger_page(account, before='not a cursor'), ([], None))

    def test_a_row_on_a_monthly_bill_moves_no_balance_and_every_page_says_so(self):
        # refutation BC-r3-3-3: the test above pages five bonuses, none on a bill, so counting the bill's rows into a
        # page's first balance, or taking an on-bill row off the running balance, left the suite green. Each read of
        # the clock moves 1 ms, so every row has a time of its own (ids are UUIDs: equal times order at random), and
        # the bill still owes $6 at the newest row (a bill paid in full sums to 0, which one page cannot tell from none)
        ticks = (at(2026, 11, 20, 12) + timedelta(milliseconds=n) for n in range(10 ** 6))
        with mock.patch('django.utils.timezone.now', side_effect=ticks):
            self.bonus(1600)
            account = self.monthly()
            a, b, c, d = (self.upload() for _ in range(4))
            for enc in (a, b, c, d):  # A and B from the balance, C and D on November's bill
                self.end(enc, Round.DONE)
            self.pay(1200, account=account)  # the $16 bill owes $4
            charge = Ledger.objects.get(kind=billing.DOCUMENT_CHARGE, encounter=c)
            billing.refund_document(account, entry=charge, reason='uploaded_by_mistake', **self.acts())  # $4 + $4
            self.end(self.upload(), Round.DONE)  # $4 of balance: on the bill
            self.pay(1000, account=account)  # $8 to the bill, $2 into the balance
            self.end(self.upload(), Round.DONE)  # $6 of balance: on the bill, unpaid
            expected = [600, 600, 400, 400, 400, 0, 0, 0, 0, 0, 800, 1600, 1600]
            rows, _ = billing.ledger_page(account)
            self.assertEqual([(row.on_bill, row.balance_after_cents) for row in rows],
                             list(zip([True, False, True, True, False, True, True, True, True, False, False, False,
                                       False], expected)))
            self.assertEqual(rows[0].balance_after_cents, billing.figures(account).balance_cents)
            for limit in (1, 2, 3):
                with self.subTest(limit=limit):
                    paged, cursor = [], None
                    while True:
                        rows, cursor = billing.ledger_page(account, before=cursor, limit=limit)
                        paged += [row.balance_after_cents for row in rows]
                        if cursor is None:
                            break
                    self.assertEqual(paged, expected)


# --- billing off: release 3's behaviour (G1) and D358 -------------------------------------------------------------------

class OffTests(BillingCase):
    def test_off_nothing_is_written_read_or_refused_whatever_happens(self):
        with override_settings(BILLING='off'):
            documents = [self.upload() for _ in range(4)]
            self.end(documents[0], Round.DONE)
            self.end(documents[1], Round.FAILED)
            with billing.restart_guard(documents[1]):
                self.round(documents[1], 2, Round.QUEUED)
            self.assertIsNone(billing.sweep())
            self.assertIsNone(billing.worker_start())
            self.assertIsNone(maintenance.billing_sweep())
        for model in (models.BillingAccount, models.BillableDocument, models.LedgerEntry, models.MonthlyBill,
                      models.FundsRequest):
            self.assertEqual(model.objects.count(), 0, model.__name__)

    def test_the_ledger_kinds_are_the_models_and_the_contracts(self):
        self.assertEqual(billing.LEDGER_KINDS, models.LEDGER_KINDS)


class SourceRuleTests(TestCase):
    """D358 and D461: billing reads three fields of a round and nothing from the coding path's content."""
    FORBIDDEN = {'codes', 'diagnoses', 'questions', 'problems', 'citations', 'reader_result', 'checker_result',
                 'answer_result', 'diagnosis_reference', 'context', 'failure_kind', 'reader_run', 'checker_run',
                 'title', 'user_values', 'pasted_text', 'result', 'quotes', 'answers', 'automatic_from'}
    IMPORTS = {'__future__', 'calendar', 'contextlib', 'logging', 're', 'uuid', 'datetime', 'typing', 'django.conf',
               'django.core.exceptions', 'django.db', 'django.db.models', 'django.utils', '.', '.audit', '.models',
               '.paging'}

    @classmethod
    def names(cls, source):
        tree = ast.parse(source)
        imported, used = set(), set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported |= {alias.name for alias in node.names}
            elif isinstance(node, ast.ImportFrom):
                imported.add('.' * node.level + (node.module or ''))
                imported |= {'.' * node.level + alias.name for alias in node.names if node.level and not node.module}
            elif isinstance(node, ast.Attribute) and not (isinstance(node.value, ast.Name) and node.value.id == 'log'):
                used.add(node.attr)
            elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                # a lookup written as a string is read segment by segment too: **{...} keys, Q((...)) tuples,
                # values(), F() and prefetch paths (refutation BC-r2-3-1: a string was read whole)
                used.update(node.value.split('__'))
            elif isinstance(node, ast.keyword) and node.arg:
                used.update(node.arg.split('__'))  # every segment: a lookup through a relation names content too
        return imported, used

    def test_billing_imports_nothing_of_the_coding_path_and_names_no_rounds_content(self):
        source = (ROOT / 'studio' / 'billing.py').read_text(encoding='utf-8')
        imported, used = self.names(source)
        self.assertEqual(imported - self.IMPORTS, set())
        # a document's title is named once: the column a ledger page loads for J2's document, which lane BS reads
        # (refutation BC-r3-3-8) - the source without that one assignment names nothing forbidden
        page = next(node for node in ast.parse(source).body if isinstance(node, ast.Assign)
                    and [getattr(target, 'id', None) for target in node.targets] == ['PAGE_DOCUMENT_COLUMNS'])
        self.assertEqual(used & self.FORBIDDEN, {'title'})
        rest = source.replace(ast.get_source_segment(source, page), '', 1)
        self.assertEqual(self.names(rest)[1] & self.FORBIDDEN, set())
        # the reader on its own cases: a round's codes read three ways, and an import of the coding path
        imported, used = self.names("from .fable import client\nimport studio.jobs\nx = r.codes\n"
                                    "y = Round.objects.values('questions')\nz = Round.objects.filter(diagnoses__len=1)\n"
                                    "w = Round.objects.filter(encounter__rounds__citations__isnull=False)\n"
                                    "v = Round.objects.exclude(**{'problems__isnull': True})\n"
                                    "u = Encounter.objects.values('rounds__answer_result')\n"
                                    "t = Round.objects.filter(Q(('reader_result__isnull', False)))\n")
        self.assertEqual((imported - self.IMPORTS, used & self.FORBIDDEN),
                         ({'.fable', 'studio.jobs'}, {'codes', 'questions', 'diagnoses', 'citations', 'problems',
                                                      'answer_result', 'reader_result'}))

    # the models billing may name (refutation BC-r4-3-0: the banned field names above let a read of the note's text
    # and of a member's code decisions through, by models no rule listed - 'text', 'action' and 'code' are on no list):
    # its own five, the practice, its members, the document, its rounds and code jobs, and the audit rows. Any other
    # model of studio fails, however its source names it - models.<X>, an import, a name or a string
    MODELS = {'BillingAccount', 'BillableDocument', 'LedgerEntry', 'MonthlyBill', 'FundsRequest', 'Workspace',
              'Membership', 'Encounter', 'CodingRound', 'Job', 'AuditEvent'}

    @classmethod
    def models_named(cls, source):
        """(the models billing names as models.<X>, and the names of studio's other models anywhere in its source)."""
        tree = ast.parse(source)
        attributes = {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)
                      and isinstance(node.value, ast.Name) and node.value.id == 'models'}
        others = {model.__name__ for model in apps.get_app_config('studio').get_models()} - cls.MODELS
        words = (cls.names(source)[1] | {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
                 | {alias.name for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) for alias in node.names})
        return attributes, words & others

    def test_billing_names_its_eleven_models_and_no_other(self):
        attributes, others = self.models_named((ROOT / 'studio' / 'billing.py').read_text(encoding='utf-8'))
        self.assertLessEqual(attributes, self.MODELS, sorted(attributes - self.MODELS))
        self.assertEqual(others, set())
        # the reader on its own cases: a model named as an attribute, imported, or reached through a string
        self.assertEqual(self.models_named("x = models.SourceRevision.objects.values('pk')\nz = models.Job\n"
                                           "from .models import CodeDecision\ny = getattr(models, 'ExportArtifact')\n"),
                         ({'SourceRevision', 'Job'}, {'SourceRevision', 'CodeDecision', 'ExportArtifact'}))

    BY_HAND = ('execute', 'executemany', 'callproc', 'raw', 'extra')

    @classmethod
    def by_hand(cls, source):
        """Every way billing could send SQL written by hand, which neither the names above nor RoundColumnsTests'
        column recorder can read: each call of execute, executemany, callproc, raw or extra (its first argument as
        written), and each RawSQL named."""
        tree = ast.parse(source)
        calls = [(node.func.attr, ast.unparse(node.args[0]) if node.args else '') for node in ast.walk(tree)
                 if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                 and node.func.attr in cls.BY_HAND]
        named = sorted({node.id for node in ast.walk(tree) if isinstance(node, ast.Name) and node.id == 'RawSQL'}
                       | {alias.name for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)
                          for alias in node.names if alias.name == 'RawSQL'})
        return calls, named

    def test_billings_only_statement_written_by_hand_is_its_key_lock(self):
        # refutation BC-r4-1-1 brought billing's first statement written by hand (the key lock, _key_locked); a raw
        # read of a round's content passes the names above and the column recorder (BC-r4-3-1's verifier, its aside)
        source = (ROOT / 'studio' / 'billing.py').read_text(encoding='utf-8')
        self.assertEqual(self.by_hand(source), ([('execute', 'KEY_LOCK_SQL')], []))
        self.assertEqual(billing.KEY_LOCK_SQL, 'SELECT pg_advisory_xact_lock(%s, hashtext(%s))')
        # the reader on its own cases
        self.assertEqual(self.by_hand("c.execute('SELECT codes FROM studio_codinground')\nRound.objects.raw('x')\n"
                                      "q.extra(select={'a': 'b'})\nfrom django.db.models.expressions import RawSQL\n"),
                         ([('execute', "'SELECT codes FROM studio_codinground'"), ('raw', "'x'"), ('extra', '')],
                          ['RawSQL']))


class RoundColumnsTests(BillingCase):
    """D358 at run time (refutations BC-r1-3-5, BC-r2-3-1): every column a statement compiles while billing runs - at
    its top, in a subquery under any alias (U0, V0...), in a join or in a prefetch - is recorded by its table
    (Col.as_sql, where Django compiles a column a statement reads or filters on), whatever the table (refutation
    BC-r4-3-0: only four tables were recorded, so a read of the note's revision or of a member's code decisions
    passed), and each table must be named here: a coding round's columns are within number, state and finished_at
    (and the encounter_id it filters by), a code job's within kind, encounter_id, stop_requested_at and created_at
    (when the jobs carrying a stop request were made), and an audit row's within event, encounter_id and created_at
    (a destroyed document's done round, as its kept coding.round_done row records it: refutation BC-r2-3-2 - never the
    row's data, which holds the round's counts) - a document's own row within its id, practice, tombstone and a ledger
    page's title (refutation BC-r3-3-8) - the practice's within its id and closed_at; billing's own five tables any
    column; and two fixtures' own reads inside a window (OTHER). A write's SET and INSERT columns never pass through
    Col.as_sql (they come from field.column), so billing_writes records the table of every statement billing's own
    code sends that writes, raw SQL included, and each must be one of billing's tables or its audit rows - never a
    round, a job or a document (refutation BC-r4-3-1: billing rewriting a failed round's sentence passed every test).
    The recorders see only what runs inside their windows, so each path is driven inside one (refutation BC-r5-0-0:
    the settle of a charged document and the restart guard of a document charged or written done return before any
    lock - round 4's returns, refutation BC-r4-1-0 - and none ran in a window, so a read of the note's text or a
    round's write there passed every test; the settle's charged return is its commonest path, every member's decision
    queues it). Every public function of billing is driven, with those returns, on a ledger holding each kind of row
    and a destroyed document - the settle's monthly charge and the sweep's bill close and overdue record in the second
    test, where an audit row's workspace_id and data are allowed only in a statement pinned to billing's own
    billing.bill_overdue (refutations BC-r3-3-7: no test closed a bill here, so both monthly bodies of the sweep ran
    unrecorded; BC-r4-3-2: nor did a monthly charge's settle run under the recorder) - and in the last three every
    refusal, replay, ending, early return, malformed input and failure arm the lane suite reaches (refutation
    BC-r5-0-0, its aside: a line probe found them all outside every window). A regex over the statements'
    text saw only the bare table's columns - 10 of the 44 statements hold the rounds as an aliased subquery - and a
    query that loads whole rows names none of their content in billing's source, so SourceRuleTests' scan of names
    cannot see it either."""
    ALLOWED = {'studio_codinground': {'number', 'state', 'finished_at', 'encounter_id'},
               'studio_job': {'kind', 'encounter_id', 'stop_requested_at', 'created_at'},
               'studio_auditevent': {'event', 'encounter_id', 'created_at'},
               # a document's own row: its id, practice and tombstone, and the title a ledger page shows (refutation
               # BC-r3-3-8: a ledger page and a refund loaded its whole row - the member's typed values among it)
               'studio_encounter': {'id', 'workspace_id', 'destroyed_at', 'title'}}
    # every other table a recorded statement compiles (refutation BC-r4-3-0): billing's own five, any column; the
    # practice's row billing reads and locks; two fixtures' own reads inside a window (BillingCase.upload's membership,
    # f.paste's count of a document's revisions: its encounter_id). A table named nowhere fails
    OWN_TABLES = {'studio_billingaccount', 'studio_billabledocument', 'studio_ledgerentry', 'studio_monthlybill',
                  'studio_fundsrequest'}
    OTHER = {'studio_workspace': {'id', 'closed_at'},
             'studio_membership': {'id', 'user_id', 'workspace_id', 'role', 'active', 'created_at'},
             'studio_sourcerevision': {'encounter_id'}}
    # every table billing's own code writes (refutation BC-r4-3-1): its five and its audit rows - never a round, a job
    # or a document (D358, R4-19: it changes nothing a round holds)
    WRITES = OWN_TABLES | {'studio_auditevent'}
    WRITE = re.compile(r'\s*(?:INSERT\s+INTO|UPDATE|DELETE\s+FROM)\s+"?(\w+)"?', re.I)
    READ = re.compile(r'\s*(?:SELECT|SAVEPOINT|RELEASE\s+SAVEPOINT|ROLLBACK\s+TO\s+SAVEPOINT)\b', re.I)

    def within(self, named):
        """Every table recorded is named here, and its columns within what it allows."""
        allowed = {**self.ALLOWED, **self.OTHER}
        unnamed = set(named) - set(allowed) - self.OWN_TABLES
        self.assertEqual(unnamed, set(), {table: sorted(named[table]) for table in unnamed})
        for table, columns in allowed.items():
            seen = named.get(table, set())
            self.assertLessEqual(seen, columns, (table, sorted(seen - columns)))

    @classmethod
    @contextlib.contextmanager
    def billing_writes(cls, written):
        """The table of every INSERT, UPDATE and DELETE billing's own code sends - studio/billing.py on the stack, so an
        upload helper's document and round are the test's own - raw SQL included; any other statement it sends but a
        read or a savepoint is recorded whole, so it fails the check."""
        here = {billing.__file__, os.path.abspath(billing.__file__)}

        def wrapper(execute, sql, params, many, context):
            frame = sys._getframe(1)
            while frame is not None and frame.f_code.co_filename not in here:
                frame = frame.f_back
            if frame is not None:  # sent from billing's own code, never a test helper's
                found = cls.WRITE.match(sql)
                if found:
                    written.add(found.group(1))
                elif not cls.READ.match(sql):
                    written.add(sql)
            return execute(sql, params, many, context)
        with connection.execute_wrapper(wrapper):
            yield

    def test_billing_selects_three_fields_of_a_round_and_nothing_else(self):
        named, written = {table: set() for table in self.ALLOWED}, set()
        compile_column = Col.as_sql

        def recorded(col, compiler, conn):
            meta = getattr(getattr(col.target, 'model', None), '_meta', None)
            if meta is not None:  # every table (refutation BC-r4-3-0)
                named.setdefault(meta.db_table, set()).add(col.target.column)
            return compile_column(col, compiler, conn)

        def read(call):
            with mock.patch.object(Col, 'as_sql', recorded), self.billing_writes(written):
                return call()

        def restart(enc):
            with billing.restart_guard(enc):
                pass

        read(lambda: self.bonus(800))  # room for a third document
        failed, done, destroyed = read(self.upload), read(self.upload), read(self.upload)  # check_upload, record_
        self.round(failed, 1, Round.FAILED)  # billable
        self.round(done, 1, Round.DONE)
        self.round(destroyed, 1, Round.DONE)  # and its audit row as studio.jobs writes it, then its destruction
        audit.record(self.ws, 'coding.round_done', encounter=destroyed,
                     round=str(Round.objects.get(encounter=destroyed).pk), codes=1, questions=0)
        disposal.destroy(disposal.document_scope(destroyed.pk))
        read(lambda: billing.settle_soon(failed.pk))  # its not-charged row
        read(lambda: billing.settle_soon(destroyed.pk))  # its charge, from the kept audit row
        read(lambda: restart(failed))  # not yet charged, under enforce
        self.assertFalse(Ledger.objects.filter(encounter=done).exists())  # written done, its charge not yet written:
        read(lambda: restart(done))  # its guard takes no lock (refutation BC-r4-1-0)
        read(billing.sweep)  # the safety net settles the other: its charge
        # a charged document's settle and restart return before any lock (refutation BC-r4-1-0), recorded too
        # (refutation BC-r5-0-0: none of the three returns ran under the recorder, so a read of the note's text there
        # passed every test)
        self.assertEqual(Ledger.objects.filter(encounter__in=(done, destroyed), kind=billing.DOCUMENT_CHARGE)
                         .count(), 2)
        read(lambda: (billing.settle_soon(done.pk), billing.settle_soon(destroyed.pk)))
        read(lambda: restart(done))
        read(lambda: billing.check_upload(self.membership()))
        read(lambda: (billing.figures(self.account()), billing.figures_for(self.ws)))
        self.assertEqual(sorted(Ledger.objects.filter(encounter__in=(failed, done, destroyed))
                                .values_list('kind', flat=True)),
                         [billing.DOCUMENT_CHARGE, billing.DOCUMENT_CHARGE, billing.NOT_CHARGED])
        account, charge = self.account(), Ledger.objects.get(encounter=done, kind=billing.DOCUMENT_CHARGE)
        read(lambda: self.pay(4000, account=account))
        read(lambda: self.bonus(800))
        read(lambda: billing.refund_document(account, entry=charge, reason='review_failed', **self.acts()))
        read(lambda: billing.request_funds(account, amount_cents=1600, by=self.owner, client_key=str(uuid.uuid4())))
        read(lambda: billing.set_credit_limit(account, limit_cents=4000, reason='practice_asked', **self.acts()))
        read(lambda: (billing.ledger_page(account), billing.bills(account), billing.funds_requests(account)))
        read(lambda: billing.change_method(account, method=billing.MONTHLY, by=self.owner))
        read(billing.worker_start)
        self.assertEqual(sorted(set(Ledger.objects.values_list('kind', flat=True))),
                         sorted(set(billing.LEDGER_KINDS)))  # every kind of row was written and read
        # no bill closed here: the sweep's bill close and overdue record are the next test's (refutation BC-r3-3-7)
        self.assertEqual(models.MonthlyBill.objects.count(), 0)
        # the recording saw billing read rounds, jobs, audit rows and documents
        self.assertTrue(all(named[table] for table in self.ALLOWED), named)
        self.within(named)
        self.assertLessEqual(written, self.WRITES, sorted(written - self.WRITES))  # never a round, job or document
        self.assertIn('studio_ledgerentry', written)  # the recorder saw billing write

    OWN_EVENT, OWN_COLUMNS ='billing.bill_overdue', {'workspace_id', 'event', 'data'}

    @staticmethod
    def pinned_event(compiler):
        """The audit event a compiled (sub)query's own WHERE pins with event = '<text>' at its top AND level."""
        where = compiler.query.where
        if where.negated or where.connector != 'AND':
            return None
        for child in where.children:
            lhs = getattr(child, 'lhs', None)
            if (isinstance(child, Exact) and isinstance(lhs, Col) and lhs.target.model is models.AuditEvent
                    and lhs.target.column == 'event' and isinstance(child.rhs, str)):
                return child.rhs
        return None

    def test_the_sweeps_bill_close_and_overdue_record_read_billings_own_event_only(self):
        """Refutation BC-r3-3-7: the first test closes no bill, so the sweep's two monthly bodies ran there
        unrecorded - a read of a round's content added to either passed both guards. Here both run: October's bill
        closes unpaid, then its pause day's overdue record - whose statement reads billing's own
        billing.bill_overdue rows (the practice, the event, data's period), the one audit read beyond the trace's
        columns, allowed only where its WHERE pins that event. And before them the settle's monthly charge, under the
        recorder too (refutation BC-r4-3-2: it ran before the recorder, so a whole-round load in its monthly branch
        passed both guards)."""
        named, own, written = {table: set() for table in self.ALLOWED}, set(), set()
        compile_column = Col.as_sql

        def recorded(col, compiler, conn):
            meta = getattr(getattr(col.target, 'model', None), '_meta', None)
            if meta is not None:  # every table (refutation BC-r4-3-0)
                own_row = meta.db_table == 'studio_auditevent' and self.pinned_event(compiler) == self.OWN_EVENT
                (own if own_row else named.setdefault(meta.db_table, set())).add(col.target.column)
            return compile_column(col, compiler, conn)

        with now_at(2026, 10, 5, 12):
            self.monthly()
            enc = self.upload()
        self.assertFalse(Ledger.objects.filter(encounter=enc).exists())  # nothing written before the recorder
        with mock.patch.object(Col, 'as_sql', recorded), self.billing_writes(written):
            with now_at(2026, 10, 20, 12):
                self.end(enc, Round.DONE)  # the settle's monthly charge, recorded (refutation BC-r4-3-2)
            charged = Ledger.objects.filter(encounter=enc, kind=billing.DOCUMENT_CHARGE, on_bill=True,
                                            bill_period=date(2026, 10, 1)).count()  # its monthly branch ran here
            with now_at(2026, 11, 1, 0, 1):
                closed = billing.sweep()  # October's bill closes, unpaid
            with now_at(2026, 11, 30, 0, 1):
                overdue = billing.sweep()  # its pause day: the overdue record
        self.assertEqual((charged, closed['bills_closed'], overdue['bills_overdue']), (1, 1, 1))  # all three ran
        self.assertEqual(own, self.OWN_COLUMNS)  # its practice, its event, its period: billing's own row
        self.within(named)
        self.assertLessEqual(written, self.WRITES, sorted(written - self.WRITES))  # never a round, job or document
        self.assertIn('studio_monthlybill', written)  # the recorder saw the bill's close

    # --- refutation BC-r5-0-0, its aside: the branches the two tests above leave outside every window -----------------
    # a line probe of the lane suite (sys.monitoring, split by whether the recorder was on) found every refusal, replay,
    # ending and early return of billing run only outside the windows, so a read of the note's text, or a round's write,
    # placed in any of them passed every test. The three tests below drive each inside a window - with the malformed
    # inputs, the settings a release never gives and the failure arms, every line of billing.py the lane suite runs
    # (the probe, rerun at this round's head; the bill close's re-check under its lock by its race made by hand); the
    # state each needs is made outside the windows, and what each call answered is asserted, so a path that stops
    # running is a red test

    def windowed(self, named, written, own=None):
        """The two recorders of the tests above as one window: read(call) runs call() with both on and answers its
        answer. With ``own``, the columns of a statement pinned to billing's own billing.bill_overdue rows are recorded
        there instead, as the second test records them."""
        compile_column = Col.as_sql

        def recorded(col, compiler, conn):
            meta = getattr(getattr(col.target, 'model', None), '_meta', None)
            if meta is not None:
                own_row = (own is not None and meta.db_table == 'studio_auditevent'
                           and self.pinned_event(compiler) == self.OWN_EVENT)
                (own if own_row else named.setdefault(meta.db_table, set())).add(col.target.column)
            return compile_column(col, compiler, conn)

        def read(call):
            with mock.patch.object(Col, 'as_sql', recorded), self.billing_writes(written):
                return call()
        return read

    def code_job(self, enc, suffix='', *, stopped=False):
        """A code job of ``enc``'s round 1, made now as studio.jobs makes one - a member's stop request on it when
        ``stopped``; a second one (a ``suffix``) is a Resume's."""
        now, round_ = timezone.now(), Round.objects.get(encounter=enc, number=1)
        stop = {'stop_requested_at': now, 'stop_requested_by': self.reviewer} if stopped else {}
        models.Job.objects.create(encounter=enc, revision=enc.current_revision, kind=jobs.CODE,
                                  idempotency_key=f'{jobs.CODE}:{round_.pk}{suffix}', state=models.Job.CANCELLED,
                                  deadline_at=now, finished_at=now, **stop)

    def test_every_refusal_replay_ending_and_early_return_runs_under_the_recorders_too(self):
        named, written = {table: set() for table in self.ALLOWED}, set()
        read = self.windowed(named, written)

        def refused(call, kind=billing.ActRefused):
            with self.assertRaises(kind) as caught:
                read(call)
            return caught.exception

        def restart(enc):
            with billing.restart_guard(enc):
                pass

        with now_at(2026, 10, 5, 9):  # the $16 nothing paid gives, held by two running reviews: paused for funds
            failed = self.upload()
            self.round(failed, 1, Round.FAILED)
            self.upload(), self.upload()
            owner = models.Membership.objects.get(user=self.owner, workspace=self.ws)
            sentences = [refused(lambda membership=membership: billing.check_upload(membership), billing.Refused)
                         .message for membership in (owner, self.membership())]
            restarting = refused(lambda: restart(failed), billing.Refused)  # its own rule, its own hold aside
        self.assertEqual(sentences, [billing.UPLOAD_PAUSED_FUNDS_OWNER, billing.UPLOAD_PAUSED_FUNDS_MEMBER])
        self.assertEqual((restarting.code, restarting.message), (billing.NO_FUNDS, billing.RESTART_PAUSED))
        with now_at(2026, 10, 6, 9):  # funds again: a stopped, an interrupted and a resumed round, later rounds
            self.bonus(8000)
            stopped, interrupted, resumed, done = (self.upload() for _ in range(4))
            unbilled = self.unbilled()
            for enc, suffix, stop in ((stopped, '', True), (resumed, '', False), (resumed, ':resume', False)):
                self.code_job(enc, suffix, stopped=stop)
            for enc, number, state_ in ((stopped, 1, Round.CANCELLED), (interrupted, 1, Round.CANCELLED),
                                        (resumed, 1, Round.DONE), (done, 1, Round.DONE), (done, 2, Round.FAILED),
                                        (unbilled, 1, Round.FAILED)):
                self.round(enc, number, state_)
            for enc in (failed, failed, stopped, interrupted, resumed, done, unbilled):  # failed's row, then found
                read(lambda enc=enc: billing.settle_soon(enc.pk))
        charged = ('document_charge', -800, '', 1, False, None)  # rows of one moment: sorted, their ids are uuids
        self.assertEqual([sorted(self.rows(enc)) for enc in (failed, stopped, interrupted, resumed, done, unbilled)],
                         [[('not_charged', 0, 'failed', 1, False, None)],
                          [('not_charged', 0, 'stopped', 1, False, None)],
                          [('not_charged', 0, 'interrupted', 1, False, None)],
                          [charged, ('not_charged', 0, 'interrupted', 1, False, None)], [charged], []])
        nobody = f.workspace('Synthetic practice with no billing account')
        with now_at(2026, 10, 7, 9):  # each writer's act and its replay, then each of its refusals
            account, other_account = self.account(), billing.account_for(nobody, create=True)
            charge, other = (Ledger.objects.get(encounter=enc, kind=billing.DOCUMENT_CHARGE) for enc in (done, resumed))
            bonus_acts, pay_acts, limit_acts, refund_acts = (self.acts() for _ in range(4))
            key = str(uuid.uuid4())
            replayed = [[read(call).replayed for call in (
                lambda: self.bonus(800, **bonus_acts), lambda: self.pay(800, account=account, **pay_acts),
                lambda: billing.set_credit_limit(account, limit_cents=4000, reason='practice_asked', **limit_acts),
                lambda: billing.request_funds(account, amount_cents=800, by=self.owner, client_key=key),
                lambda: billing.refund_document(account, entry=charge, reason='review_failed', **refund_acts))]
                for _ in range(2)]
            bonus = Ledger.objects.filter(kind=billing.BONUS).first()
            another = [str(refused(call, ValueError)) for call in (
                lambda: self.bonus(1600, **bonus_acts), lambda: self.pay(1600, account=account, **pay_acts),
                lambda: billing.request_funds(other_account, amount_cents=800, by=self.owner, client_key=key))]
            codes = [refused(call).code for call in (
                lambda: billing.refund_document(account, entry=charge, reason='service_down', **self.acts()),
                lambda: billing.refund_document(account, entry=bonus, reason='review_failed', **self.acts()),
                lambda: billing.refund_document(account, entry=other, reason='because', **self.acts()),
                lambda: self.bonus(900), lambda: self.bonus(800, reason='trial'), lambda: self.pay(0, account=account),
                lambda: billing.set_credit_limit(account, limit_cents=billing.CREDIT_LIMIT_MAX_CENTS + 1,
                                                 reason='closing', **self.acts()),
                lambda: billing.set_credit_limit(account, limit_cents=0, reason='because', **self.acts()),
                lambda: billing.change_method(account, method=billing.PREPAID, by=self.owner),
                lambda: billing.request_funds(account, amount_cents=1000, by=self.owner, client_key=uuid.uuid4()))]
            read(lambda: billing.change_method(account, method=billing.MONTHLY, by=self.owner))
            codes.append(refused(lambda: billing.request_funds(account, amount_cents=800, by=self.owner,
                                                                client_key=uuid.uuid4())).code)
        self.assertEqual(replayed, [[False] * 5, [True] * 5])
        self.assertEqual(another, ['That key names another act.'] * 3)
        self.assertEqual(codes, ['refunded', 'not_charged', 'reason', 'amount', 'reason', 'amount', 'amount', 'reason',
                                 'same_method', 'amount', 'not_prepaid'])
        bystander = f.workspace('Synthetic practice with nothing billed')
        with now_at(2026, 10, 8, 9):  # no account; an unreadable page cursor; billing off; then the practice closed
            empty = read(lambda: (billing.figures(None).balance_cents, billing.figures_for(bystander)[0],
                                  billing.ledger_page(None), billing.ledger_page(account, before='not-a-cursor'),
                                  billing.bills(None), billing.funds_requests(None)))
            with override_settings(BILLING='off'):  # every hook reads nothing
                off = read(lambda: (billing.settle_soon(done.pk), billing.check_upload(self.membership()),
                                    billing.record_billable(done, None), restart(done), billing.sweep(),
                                    billing.worker_start()))
            models.Workspace.objects.filter(pk=self.ws.pk).update(closed_at=timezone.now())
            read(lambda: restart(failed))  # a closed practice's restart: the call's own refusal answers it
            closed = [refused(call).code for call in (
                lambda: billing.request_funds(account, amount_cents=800, by=self.owner, client_key=uuid.uuid4()),
                lambda: billing.change_method(account, method=billing.PREPAID, by=self.owner),
                lambda: self.pay(800, account=account), lambda: self.bonus(800),
                lambda: billing.refund_document(account, entry=other, reason='review_failed', **self.acts()),
                lambda: billing.set_credit_limit(account, limit_cents=0, reason='closing', **self.acts()))]
        self.assertEqual(empty, (0, None, ([], None), ([], None), [], []))
        self.assertEqual(off, (None, None, None, None, None, None))
        self.assertEqual(closed, ['closed'] * 6)
        self.within(named)
        self.assertLessEqual(written, self.WRITES, sorted(written - self.WRITES))  # never a round, job or document

    def test_a_monthly_practices_overdue_pause_restarts_and_late_charge_run_under_the_recorders_too(self):
        named, written, own = {table: set() for table in self.ALLOWED}, set(), set()
        read = self.windowed(named, written, own)

        def restarted(enc):
            try:
                with billing.restart_guard(enc):
                    pass
            except billing.Refused as exc:
                return exc.code
            return 'admitted'

        with now_at(2026, 10, 1, 9):
            account = self.monthly()
        with now_at(2026, 10, 10, 12):
            first, failed = self.upload(), self.upload()
            self.round(first, 1, Round.DONE)
            self.round(failed, 1, Round.FAILED)
            read(lambda: (billing.settle_soon(first.pk), billing.settle_soon(failed.pk)))  # October's bill: $8.00
        with now_at(2026, 10, 30, 12):
            late = self.upload()
        self.round(late, 1, Round.DONE, finished=at(2026, 10, 31, 23, 59, 58))  # its settle was missed
        with now_at(2026, 11, 1, 0, 0, 1):
            with mock.patch.object(billing, '_bills_of', side_effect=RuntimeError('synthetic')), \
                    self.assertLogs('studio.billing', 'ERROR') as failing:
                broken = read(billing.sweep)  # its settle and its bill close fail: each logged by its class
            locked = billing._locked

            def closed_meanwhile(account):  # another sweep closes October between this one's read and its lock
                models.MonthlyBill.objects.get_or_create(account_id=account, period=date(2026, 10, 1), defaults={
                    'documents': 1, 'amount_cents': 800, 'closed_at': timezone.now()})
                return locked(account)
            with mock.patch.object(billing, '_unsettled', return_value=[]), \
                    mock.patch.object(billing, '_locked', closed_meanwhile):
                closing = read(billing.sweep)  # it finds October closed under its lock: never closed twice
        with now_at(2026, 11, 1, 0, 0, 2):  # a moment in October: past the bill row already written, to November
            read(lambda: billing._settle(late.pk, now=at(2026, 10, 31, 23, 59, 59)))
        self.assertEqual(self.rows(late), [('document_charge', -800, '', 1, True, date(2026, 11, 1))])
        with now_at(2026, 11, 30, 0, 0, 1):  # October's pause day
            with mock.patch.object(billing, '_outstanding', side_effect=RuntimeError('synthetic')), \
                    self.assertLogs('studio.billing', 'ERROR') as unrecorded:
                read(billing.sweep)  # its overdue record fails: logged; the next tick records it
            with self.assertRaises(billing.Refused) as refused:
                read(lambda: billing.check_upload(self.membership()))
            overdue_restart = read(lambda: restarted(failed))  # either method, for an overdue bill
            overdue = [read(billing.sweep)['bills_overdue'] for _ in range(2)]  # recorded once, then found written
            paused = read(self.figs)
            paid = read(lambda: self.pay(800, account=account))  # October's bill; November's still owed after it
            reopened, listed = read(lambda: (self.figs(), billing.bills(account)))
            admitted = read(lambda: restarted(failed))  # a pay-as-you-go document: no funds rule
        self.assertEqual((closing['bills_closed'], models.MonthlyBill.objects.count()), (0, 1))
        self.assertEqual((broken['failed'], broken['bills_closed'],
                          [line.split(':', 2)[2] for line in failing.output + unrecorded.output]),
                         (1, 0, ['billing could not settle a document in its sweep (RuntimeError)',
                                 'billing could not close a monthly bill (RuntimeError)',
                                 'billing could not record an overdue bill (RuntimeError)']))
        self.assertEqual((refused.exception.code, refused.exception.message),
                         (billing.BILL_OVERDUE, billing.UPLOAD_PAUSED_BILL))
        self.assertEqual((overdue_restart, overdue, admitted), (billing.BILL_OVERDUE, [1, 0], 'admitted'))
        self.assertEqual((paused.paused, paused.state, paused.unpaid_bill.state), ('bill_overdue', 'paused', 'overdue'))
        self.assertEqual([(part.amount_cents, part.bill_period) for part in paid.parts], [(800, date(2026, 10, 1))])
        self.assertEqual((reopened.paused, [(bill.period, bill.state) for bill in listed]),
                         (None, [(date(2026, 11, 1), 'open'), (date(2026, 10, 1), 'paid')]))
        self.assertEqual(own, self.OWN_COLUMNS)  # the overdue record's own read, found written the second time
        self.within(named)
        self.assertLessEqual(written, self.WRITES, sorted(written - self.WRITES))  # never a round, job or document

    def test_every_malformed_input_unset_setting_and_failure_arm_runs_under_the_recorders_too(self):
        named, written = {table: set() for table in self.ALLOWED}, set()
        read = self.windowed(named, written)

        def raised(call, kind):
            with self.assertRaises(kind):
                read(call)
            return kind

        elsewhere_ws = f.workspace('Synthetic practice asking for funds')
        with now_at(2026, 10, 8, 9):
            enc = self.upload()
            self.round(enc, 1, Round.DONE)
            account = self.account()
            elsewhere = billing.request_funds(billing.account_for(elsewhere_ws, create=True), amount_cents=800,
                                              by=self.owner, client_key=uuid.uuid4())
            shapes = [(call, ValueError) for call in (
                lambda: billing.Refused('Synthetic.', code='other'), lambda: billing.ActRefused('other'),
                lambda: billing.credit_limit_for(-1), lambda: billing.bill_period(datetime(2026, 10, 8)),
                lambda: billing.bill_closes_at(date(2026, 10, 8)),
                lambda: billing.figures(account, now=datetime(2026, 10, 8)),
                lambda: billing.ledger_page(account, limit=0),
                lambda: billing.change_method(account, method='card', by=self.owner),
                lambda: billing.request_funds(account, amount_cents=800, by=self.owner, client_key=8),
                lambda: self.pay(800, account=account, paid_by='card'),
                lambda: self.pay(800, account=account, reference='no digits'),
                lambda: self.pay(800, account=account, received_on=date(2026, 10, 9)),
                lambda: self.pay(800, account=account, funds_request=elsewhere),
                lambda: self.bonus(800, note='x' * 201), lambda: self.bonus(800, requested_by=' '))]
            shapes.append((lambda: billing.record_billable(enc, ('not', 'an admission')), TypeError))
            # an amount that is not whole cents, refused 'amount' beside the shape checks (refutation BC-r5-0-2)
            shapes += [(call, billing.ActRefused) for call in (
                lambda: self.bonus(800.0), lambda: self.pay(800.0, account=account),
                lambda: billing.set_credit_limit(account, limit_cents=800.0, reason='closing', **self.acts()),
                lambda: billing.request_funds(account, amount_cents=800.0, by=self.owner, client_key=uuid.uuid4()))]
            kinds = [raised(call, kind) for call, kind in shapes]
            unset = []
            for name, value, reader in (('BILLING', 'bogus', billing.mode),
                                        ('DOCUMENT_PRICE_CENTS', 0, billing.price_cents),
                                        ('LOW_BALANCE_DOCUMENTS', 0, billing.low_balance_documents),
                                        ('BILLING_CREDIT_TIERS', ((100, 0),), billing.credit_tiers),
                                        ('BILL_DUE_DAYS', 0, billing.bill_due_days),
                                        ('BILL_PAUSE_DAYS', 0, billing.bill_pause_days),
                                        ('FUNDS_REQUEST_MIN_CENTS', 900, billing.funds_request_bounds)):
                with override_settings(**{name: value}):  # a value only a test could give: refused by its reader
                    unset.append(raised(reader, ImproperlyConfigured))
            with mock.patch.object(billing, '_write', side_effect=RuntimeError('synthetic')), \
                    self.assertLogs('studio.billing', 'ERROR') as failing:
                read(lambda: billing.settle_soon(enc.pk))  # its settle fails: logged, never raised
                swept = read(billing.sweep)  # and its sweep's
            with mock.patch.object(billing, 'sweep', side_effect=RuntimeError('synthetic')), \
                    self.assertLogs('studio.billing', 'ERROR') as starting:
                read(billing.worker_start)  # the worker's startup sweep fails: logged, the worker starts
        self.assertEqual(kinds, [kind for _, kind in shapes])
        self.assertEqual(unset, [ImproperlyConfigured] * 7)
        self.assertEqual((swept['failed'], Ledger.objects.filter(encounter=enc).count()), (1, 0))
        self.assertEqual([line.split(':', 2)[2] for line in failing.output + starting.output],
                         ['billing could not settle a document (RuntimeError); the sweep settles it',
                          'billing could not settle a document in its sweep (RuntimeError)',
                          "billing's startup sweep failed (RuntimeError)"])
        self.within(named)
        self.assertLessEqual(written, self.WRITES, sorted(written - self.WRITES))  # never a round, job or document


    def test_the_reversals_and_a_closed_practices_money_run_under_the_recorders_too(self):
        """Release 4's lane INT (the lead's R4-19 and R4-20): billing's new public functions - reversal (the reverse
        form's preview), reverse_payment, reverse_bonus and owed_cents - with their replay, refusals and malformed
        input, a closed practice's payment within and beyond what it owes and its refunds after and before its close,
        and the sweep's overdue record of a bill a reversal reopened, each inside the windows: no statement reads a
        round's content or writes a round, a job or a document, and the overdue record's own read of billing's
        billing.bill_overdue rows adds only their time (a record made before the reopening reversal is the earlier
        overdue's)."""
        named, written, own = {table: set() for table in self.ALLOWED}, set(), set()
        read = self.windowed(named, written, own)

        def refused(call, kind=billing.ActRefused):
            with self.assertRaises(kind) as caught:
                read(call)
            return caught.exception

        with now_at(2026, 10, 1, 9):
            account = self.monthly()
        with now_at(2026, 10, 10, 9):
            early = self.upload()
            self.round(early, 1, Round.DONE)
            read(lambda: billing.settle_soon(early.pk))  # October's bill: $8.00
        with now_at(2026, 11, 1, 0, 1):
            read(billing.sweep)  # October closes
        with now_at(2026, 11, 10, 9):
            payment = read(lambda: self.pay(4000, account=account))  # October's $8.00, then $32.00 into the balance
            bonus = read(lambda: self.bonus(1600))
            preview = read(lambda: billing.reversal(account, payment.parts[1]))
            owed = read(lambda: billing.owed_cents(account))
        with now_at(2026, 12, 20, 9):
            acts = self.acts()
            first = read(lambda: billing.reverse_payment(account, entry=payment, reason='returned_unpaid', **acts))
            replayed = read(lambda: billing.reverse_payment(account, entry=payment, reason='returned_unpaid',
                                                            **acts)).replayed
            read(lambda: billing.reverse_bonus(account, entry=bonus, reason='entered_in_error', **self.acts()))
            codes = [refused(call).code for call in (
                lambda: billing.reverse_payment(account, entry=payment, reason='entered_in_error', **self.acts()),
                lambda: billing.reverse_payment(account, entry=first, reason='entered_in_error', **self.acts()),
                lambda: billing.reverse_bonus(account, entry=payment, reason='entered_in_error', **self.acts()),
                lambda: billing.reverse_payment(account, entry=Ledger.objects.get(encounter=early).pk,
                                                reason='entered_in_error', **self.acts()))]
            nothing = read(lambda: (billing.reversal(account, payment), billing.reversal(account, 'not-an-id'),
                                    billing.reversal(None, payment), billing.owed_cents(None)))
            another = str(refused(lambda: billing.reverse_bonus(account, entry=bonus, reason='entered_in_error', **acts),
                                  ValueError))
            refused(lambda: billing.reverse_bonus(account, entry='not-an-id', reason='entered_in_error', **self.acts()),
                    ValueError)
        with now_at(2026, 12, 21, 9):
            running = self.upload()  # a review running at the close
        with now_at(2027, 1, 4, 0, 1):
            overdue = [read(billing.sweep)['bills_overdue'] for _ in range(2)]  # October, on its reopened pause day
            models.Workspace.objects.filter(pk=self.ws.pk).update(closed_at=timezone.now())
        with now_at(2027, 1, 4, 9):
            self.round(running, 1, Round.DONE)
            read(lambda: billing.settle_soon(running.pk))  # charged after the close, onto January's bill
            closed = [refused(call).code for call in (
                lambda: self.pay(2400, account=account), lambda: self.bonus(800),
                lambda: billing.refund_document(account, entry=Ledger.objects.get(encounter=early,
                                                                                  kind=billing.DOCUMENT_CHARGE),
                                                reason='review_failed', **self.acts()))]
            paid = read(lambda: self.pay(1600, account=account))
            refund = read(lambda: billing.refund_document(account, entry=Ledger.objects.get(
                encounter=running, kind=billing.DOCUMENT_CHARGE), reason='review_failed', **self.acts()))
        self.assertEqual((preview.amount_cents, owed, replayed, codes, nothing, another),
                         (4000, 0, True, ['reversed', 'not_reversible', 'not_reversible', 'not_reversible'],
                          (None, None, None, 0), 'That key names another act.'))
        self.assertEqual((overdue, closed), ([1, 0], ['closed', 'closed', 'closed']))
        self.assertEqual([(part.amount_cents, part.bill_period) for part in paid.parts],
                         [(800, date(2026, 10, 1)), (800, date(2027, 1, 1))])
        self.assertEqual(refund.amount_cents, 800)
        self.assertEqual(own, self.OWN_COLUMNS | {'created_at'})  # the reopened bill's record read its time
        self.within(named)
        self.assertLessEqual(written, self.WRITES, sorted(written - self.WRITES))  # never a round, job or document


# --- the real pipeline (studio.intake, studio.jobs, studio.api) ----------------------------------------------------------

@override_settings(BILLING='enforce')
class PipelineTests(r.CustomerCase, TestCase):
    def upload(self):
        return self.client_for(self.reviewer).post('/api/encounters', {'text': f.NOTE, 'synthetic_attestation': 'yes'})

    def test_uploads_are_held_charged_when_the_worker_finishes_and_refused_at_the_credit_limit(self):
        with self.captureOnCommitCallbacks(execute=True):
            first, second = self.upload(), self.upload()
        third = self.upload()
        self.assertEqual((first.status_code, second.status_code, third.status_code), (201, 201, 409))
        self.assertEqual(third.json(), {'error': billing.UPLOAD_PAUSED_FUNDS_MEMBER, 'details': {'billing': 'funds'}})
        self.assertEqual(models.Encounter.objects.filter(workspace=self.ws).count(), 2)
        first_doc = models.Encounter.objects.get(pk=first.json()['id'])
        with self.captureOnCommitCallbacks(execute=True):
            self.code_round(first_doc)
        self.assertEqual(Round.objects.get(encounter=first_doc).state, Round.DONE)
        self.assertEqual([(row.kind, row.amount_cents) for row in Ledger.objects.filter(encounter=first_doc)],
                         [('document_charge', -800)])

    def test_a_retry_of_a_failed_document_is_refused_while_paused_with_the_contracts_409(self):
        with self.captureOnCommitCallbacks(execute=True):
            failed = models.Encounter.objects.get(pk=self.upload().json()['id'])
            Round.objects.filter(encounter=failed).update(state=Round.FAILED, finished_at=timezone.now())
            models.Job.objects.filter(encounter=failed).update(state=models.Job.FAILED)
            state.refresh(failed)
            self.upload(), self.upload()
        response = self.client_for(self.reviewer).post(f'/api/encounters/{failed.pk}/retry')
        self.assertEqual((response.status_code, response.json()), (409, {'error': billing.RESTART_PAUSED,
                                                                         'details': {'billing': 'funds'}}))
        self.assertEqual(Round.objects.filter(encounter=failed).count(), 1)
        self.assertEqual([(row.kind, row.reason) for row in Ledger.objects.filter(encounter=failed)],
                         [('not_charged', 'failed')])
        # the $16 of credit used, then pay as you go: uploads are open, and the prepaid document's own rule says so
        # (refutation BC-r1-2-0)
        with self.captureOnCommitCallbacks(execute=True):
            for round_ in Round.objects.filter(encounter__workspace=self.ws, state=Round.QUEUED):
                Round.objects.filter(pk=round_.pk).update(state=Round.DONE, finished_at=timezone.now())
                models.Job.objects.filter(encounter_id=round_.encounter_id).update(state=models.Job.SUCCEEDED)
                state.refresh(round_.encounter)
        billing.change_method(billing.account_for(self.ws), method=billing.MONTHLY, by=self.reviewer)
        response = self.client_for(self.reviewer).post(f'/api/encounters/{failed.pk}/retry')
        self.assertEqual((response.status_code, response.json()), (409, {'error': billing.RESTART_PREPAID_SHORT,
                                                                         'details': {'billing': 'funds'}}))
        self.assertEqual(self.upload().status_code, 201)

    def uploaded(self):
        with self.captureOnCommitCallbacks(execute=True):
            response = self.upload()
        self.assertEqual(response.status_code, 201, response.content)
        return models.Encounter.objects.get(pk=response.json()['id'])

    def ledger(self, enc):
        return [(row.kind, row.amount_cents, row.reason, row.round_number)
                for row in Ledger.objects.filter(encounter=enc).order_by('created_at', 'id')]

    def pressing_stop(self, enc, outcome):
        """A send during which the member presses Stop (jobs.stop_encounter runs inside it), then its answer."""
        def answer(request):
            jobs.stop_encounter(models.Encounter.objects.get(pk=enc.pk), self.reviewer)
            return outcome
        return answer

    def test_a_stop_pressed_during_the_checkers_send_ends_done_and_is_charged(self):
        # refutation BC-r2-3-0 on the real path: the round's last send finishes, so the Stop stops nothing
        enc = self.uploaded()
        fake = self.use(f.FakeCoder(reader=f.succeeded(r.reader_message(r.READER)),
                                    checker=self.pressing_stop(enc, f.succeeded(r.checker_message(r.CHECKER)))))
        with self.captureOnCommitCallbacks(execute=True):
            job = self.run_next()
        job.refresh_from_db()
        self.assertEqual(fake.roles(), ['reader', 'checker'])  # the checker's is the round's last send
        self.assertEqual((Round.objects.get(encounter=enc).state, job.state), (Round.DONE, models.Job.SUCCEEDED))
        self.assertIsNotNone(job.stop_requested_at)
        self.assertEqual(self.ledger(enc), [('document_charge', -800, '', 1)])

    def test_a_stop_during_the_readers_send_then_a_resume_then_done_is_charged_once(self):
        enc = self.uploaded()
        self.use(f.FakeCoder(reader=self.pressing_stop(enc, f.succeeded(r.reader_message(r.READER))),
                             checker=f.succeeded(r.checker_message(r.CHECKER))))
        with self.captureOnCommitCallbacks(execute=True):
            job = self.run_next()
        job.refresh_from_db()
        self.assertEqual((Round.objects.get(encounter=enc).state, job.state), (Round.CANCELLED, models.Job.CANCELLED))
        self.assertEqual(self.ledger(enc), [('not_charged', 0, 'stopped', 1)])
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client_for(self.reviewer).post(f'/api/encounters/{enc.pk}/resume')
        self.assertEqual(response.status_code, 201, response.content)
        with self.captureOnCommitCallbacks(execute=True):
            self.code_round(enc)
        self.assertEqual(Round.objects.get(encounter=enc).state, Round.DONE)
        self.assertEqual(self.ledger(enc), [('not_charged', 0, 'stopped', 1), ('document_charge', -800, '', 1)])


class _WorkerKilled(BaseException):
    """The worker process dying between two of its statements (no handler in studio.jobs catches it)."""


@override_settings(BILLING='enforce')
class StopWindowTests(r.CustomerCase, TestCase):
    """Refutations BC-r2-2-0 and BC-r2-2-1, on the real path (POST upload, stop and retry; claim_next, run_job and the
    real stage with the FakeCoder; mark_stale at a restart): a member's Stop can be recorded on a code job after that
    job's round has ended - studio.jobs stamps any job still queued or running, run_job saves the job only after the
    round's end write, and a dead worker leaves it running - and a second Stop rewrites the first one's time. So a
    round's Stop is a stop request on a code job MADE in that round's life, whenever the request itself came."""

    def uploaded(self):
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client_for(self.reviewer).post('/api/encounters', {'text': f.NOTE,
                                                                               'synthetic_attestation': 'yes'})
        self.assertEqual(response.status_code, 201, response.content)
        return models.Encounter.objects.get(pk=response.json()['id'])

    def stop(self, enc, user=None):
        with self.captureOnCommitCallbacks(execute=True):
            return self.client_for(user or self.reviewer).post(f'/api/encounters/{enc.pk}/stop').status_code

    def retry(self, enc):
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client_for(self.reviewer).post(f'/api/encounters/{enc.pk}/retry')
        self.assertEqual(response.status_code, 201, response.content)

    def unreadable(self):
        """A coder whose reader answer cannot be read: the stage writes the round failed (jobs._fail)."""
        return self.use(f.FakeCoder(reader=f.succeeded(f.message([f.text_block('No JSON at all.')]))))

    def run_failing(self, enc):
        self.unreadable()
        with self.captureOnCommitCallbacks(execute=True):
            jobs.run_job(jobs.claim_next())
        self.assertEqual(Round.objects.get(encounter=enc, number=1).state, Round.FAILED)

    def expire_next(self):
        """The next queued job claimed after its deadline: claim_next cancels it with its round; run_job refreshes."""
        later = timezone.now() + jobs.QUEUE_DEADLINE + timedelta(seconds=1)
        with mock.patch('django.utils.timezone.now', return_value=later), self.captureOnCommitCallbacks(execute=True):
            job = jobs.claim_next()
            jobs.run_job(job)
        self.assertEqual(job.state, models.Job.CANCELLED)

    def endings(self, enc):
        return [(row.round_number, row.reason) for row in
                Ledger.objects.filter(encounter=enc, kind='not_charged').order_by('created_at', 'id')]

    def test_a_stop_recorded_after_its_round_failed_is_never_the_next_rounds(self):
        enc = self.uploaded()
        self.unreadable()
        real_fail, seen = jobs._fail, {}

        def fail_then_stop(round_, kind, **kwargs):
            try:
                real_fail(round_, kind, **kwargs)
            except jobs.StageFailure:  # round 1 written failed; its job reads running until run_job saves it
                seen['job'] = models.Job.objects.get(encounter=enc, kind=jobs.CODE).state
                seen['stop'] = self.client_for(self.reviewer).post(f'/api/encounters/{enc.pk}/stop').status_code
                raise
        with mock.patch.object(jobs, '_fail', fail_then_stop), self.captureOnCommitCallbacks(execute=True):
            jobs.run_job(jobs.claim_next())
        self.assertEqual(seen, {'job': models.Job.RUNNING, 'stop': 200})
        self.retry(enc)
        self.expire_next()  # round 2 expires in the queue: nobody stopped it
        self.assertEqual(self.endings(enc), [(1, 'failed'), (2, 'interrupted')])

    def test_a_stop_while_a_dead_workers_failed_round_still_reads_running_is_never_the_next_rounds(self):
        enc = self.uploaded()
        self.unreadable()
        with self.captureOnCommitCallbacks(execute=True):
            job = jobs.claim_next()
            with self.assertRaises(jobs.StageFailure):
                jobs.STAGES[jobs.CODE](job)  # round 1 written failed; the worker dies before run_job's save
        self.assertEqual(self.stop(enc), 200)  # a page loaded earlier, or an API client: the job reads running
        with self.captureOnCommitCallbacks(execute=True):
            jobs.mark_stale(startup=True)  # the worker's restart
        self.retry(enc)
        self.expire_next()
        self.assertEqual(self.endings(enc), [(1, 'failed'), (2, 'interrupted')])

    def test_a_second_stop_after_the_rounds_cancel_write_keeps_it_stopped(self):
        enc = self.uploaded()
        job = jobs.claim_next()
        self.assertEqual(self.stop(enc), 200)  # the stage sees it before its first send: StageCancelled
        real_update, seen = jobs._update_round, []

        def update_then_stop(round_, **fields):
            real_update(round_, **fields)
            if fields.get('state') == Round.CANCELLED and not seen:
                seen.append(models.Job.objects.get(pk=job.pk).state)
                seen.append(self.client_for(self.reviewer).post(f'/api/encounters/{enc.pk}/stop').status_code)
        with mock.patch.object(jobs, '_update_round', update_then_stop), self.captureOnCommitCallbacks(execute=True):
            jobs.run_job(job)
        self.assertEqual(seen, [models.Job.RUNNING, 200])  # the second Stop rewrote the job's stop time
        self.assertEqual(self.endings(enc), [(1, 'stopped')])

    def test_a_stop_by_the_api_after_a_dead_workers_cancel_write_keeps_the_round_stopped(self):
        enc = self.uploaded()
        job = jobs.claim_next()
        self.assertEqual(self.stop(enc), 200)
        real_update = jobs._update_round

        def update_then_die(round_, **fields):
            real_update(round_, **fields)
            if fields.get('state') == Round.CANCELLED:
                raise _WorkerKilled()
        with mock.patch.object(jobs, '_update_round', update_then_die), self.assertRaises(_WorkerKilled):
            jobs.run_job(job)
        self.assertEqual(models.Job.objects.get(pk=job.pk).state, models.Job.RUNNING)
        self.assertEqual(self.stop(enc, self.agent), 200)  # an API client (the agent account), or a page loaded earlier
        with self.captureOnCommitCallbacks(execute=True):
            billing.worker_start()  # run_worker's hook, then jobs.work's first sweep
            jobs.mark_stale(startup=True)
        self.assertEqual(self.endings(enc), [(1, 'stopped')])

    def test_the_controls_a_stop_in_a_rounds_own_life_reads_stopped_and_none_interrupted(self):
        running = self.uploaded()  # a Stop while round 1 runs
        job = jobs.claim_next()
        self.assertEqual(self.stop(running), 200)
        with self.captureOnCommitCallbacks(execute=True):
            jobs.run_job(job)
        self.assertEqual(self.endings(running), [(1, 'stopped')])
        queued = self.uploaded()  # round 1 fails; a Stop in round 2's own queue life
        self.run_failing(queued)
        self.retry(queued)
        self.assertEqual(self.stop(queued), 200)
        self.assertEqual(self.endings(queued), [(1, 'failed'), (2, 'stopped')])
        expired = self.uploaded()  # round 1 fails; round 2 expires with no Stop
        self.run_failing(expired)
        self.retry(expired)
        self.expire_next()
        self.assertEqual(self.endings(expired), [(1, 'failed'), (2, 'interrupted')])


@override_settings(BILLING='enforce')
class ResumedBeforeItsSettleTests(r.CustomerCase, TestCase):
    """Refutation BC-r3-2-0, on the real paths (POST upload under enforce; the worker's claim, then a restart's
    mark_stale for a worker that stopped mid-stage - the round cancelled with no Stop, "interrupted"; POST resume and
    stop, inside billing.restart_guard as studio.api runs them; the real stage with the FakeCoder; billing's startup
    sweep and tick). jobs.resume queues a cancelled round again under its own number, its finished_at cleared, so a
    cancellation whose settle never ran before the Resume - billing off (a same-revision app, release 3 after a
    switch-back: PLAN 6.6), or its settle failing until the next tick - left no trace in the round's state, number or
    finished_at: its not-charged row was never written, or the round's second end's ending was written in its place.
    A second code job made in a round's life is a Resume's (start_round makes its first; a requeue reuses its job), so
    the round's first run ended cancelled whatever the round is now, with its first job's Stop - one round history,
    one ledger, whenever its settles ran (C3; NEEDS 2.6's residual: a round keeps its first ending)."""

    def setUp(self):
        super().setUp()
        billing.give_bonus(billing.account_for(self.ws, create=True), amount_cents=8000, reason='goodwill', note='',
                           requested_by='Dr Synthetic, by phone', by=f.user('synthetic-resume-operator'),
                           nonce=str(uuid.uuid4()))

    def uploaded(self):
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client_for(self.reviewer).post('/api/encounters', {'text': f.NOTE,
                                                                               'synthetic_attestation': 'yes'})
        self.assertEqual(response.status_code, 201, response.content)
        return models.Encounter.objects.get(pk=response.json()['id'])

    def worker_stops_mid_stage(self, enc):
        """The worker claims round 1's job and stops before any send; its restart's mark_stale cancels the round."""
        job = jobs.claim_next()
        self.assertEqual((job.encounter_id, job.state), (enc.pk, models.Job.RUNNING))
        with self.captureOnCommitCallbacks(execute=True):
            jobs.mark_stale(startup=True)
        self.assertEqual(Round.objects.get(encounter=enc, number=1).state, Round.CANCELLED)

    def post(self, enc, what, status):
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client_for(self.reviewer).post(f'/api/encounters/{enc.pk}/{what}')
        self.assertEqual(response.status_code, status, response.content)

    def resume(self, enc):
        self.post(enc, 'resume', 201)
        self.assertEqual((Round.objects.get(encounter=enc, number=1).state,
                          Round.objects.filter(encounter=enc).count()), (Round.QUEUED, 1))

    def stop(self, enc):
        self.post(enc, 'stop', 200)
        self.assertEqual(Round.objects.get(encounter=enc, number=1).state, Round.CANCELLED)

    def finish(self, enc):
        with self.captureOnCommitCallbacks(execute=True):
            self.code_round(enc)
        self.assertEqual(Round.objects.get(encounter=enc, number=1).state, Round.DONE)

    def run_failing(self, enc):
        self.use(f.FakeCoder(reader=f.succeeded(f.message([f.text_block('No JSON at all.')]))))
        with self.captureOnCommitCallbacks(execute=True):
            jobs.run_job(jobs.claim_next())
        self.assertEqual(Round.objects.get(encounter=enc, number=1).state, Round.FAILED)

    def billing_returns(self):
        """Billing on again: run_worker's startup sweep, then a tick of the worker's sweep."""
        with self.captureOnCommitCallbacks(execute=True):
            billing.worker_start()
            billing.sweep()

    def ledger(self, enc):
        return ([(row.kind, row.amount_cents, row.reason, row.round_number)
                 for row in Ledger.objects.filter(encounter=enc).order_by('created_at', 'id')],
                [event.data.get('ended') for event in models.AuditEvent.objects.filter(
                    encounter=enc, event='billing.not_charged').order_by('created_at', 'pk')])

    def test_a_round_cancelled_then_resumed_before_its_settle_then_done_gets_its_interruption_as_on_time(self):
        on_time = self.uploaded()  # every end settled as it happens
        self.worker_stops_mid_stage(on_time)
        self.resume(on_time)
        self.finish(on_time)
        self.billing_returns()
        self.assertEqual(self.ledger(on_time), ([('not_charged', 0, 'interrupted', 1),
                                                 ('document_charge', -800, '', 1)], ['interrupted']))
        off = self.uploaded()  # the cancel and the Resume in a billing-off window, done once billing is back
        with override_settings(BILLING='off'):
            self.worker_stops_mid_stage(off)
            self.resume(off)
        self.billing_returns()
        self.finish(off)
        self.billing_returns()
        window = self.uploaded()  # the cancel, the Resume and the done write all inside the window (PLAN 6.6)
        with override_settings(BILLING='off'):
            self.worker_stops_mid_stage(window)
            self.resume(window)
            self.finish(window)
        self.billing_returns()
        failed_settle = self.uploaded()  # the cancel's settle raises (logged; the sweep's), the Resume before a tick
        with mock.patch.object(billing, '_write', side_effect=RuntimeError('synthetic')), \
                self.assertLogs('studio.billing', 'ERROR'):
            self.worker_stops_mid_stage(failed_settle)
        self.resume(failed_settle)
        self.finish(failed_settle)
        self.billing_returns()
        for enc in (off, window, failed_settle):
            self.assertEqual(self.ledger(enc), self.ledger(on_time))
        self.assertEqual(billing._settle(failed_settle.pk), {'charged': 0, 'not_charged': 0})  # once, quietly

    def test_a_round_stopped_then_resumed_in_a_billing_off_window_then_done_reads_stopped_as_on_time(self):
        on_time = self.uploaded()  # a member's Stop of the queued round, settled as it happens
        self.stop(on_time)
        self.resume(on_time)
        self.finish(on_time)
        self.assertEqual(self.ledger(on_time), ([('not_charged', 0, 'stopped', 1), ('document_charge', -800, '', 1)],
                                                ['stopped']))
        off = self.uploaded()
        with override_settings(BILLING='off'):
            self.stop(off)
            self.resume(off)
        self.finish(off)
        self.billing_returns()
        self.assertEqual(self.ledger(off), self.ledger(on_time))

    def test_a_round_cancelled_then_resumed_before_its_settle_then_failed_gets_both_its_rows(self):
        on_time = self.uploaded()
        self.worker_stops_mid_stage(on_time)
        self.resume(on_time)
        self.run_failing(on_time)
        self.assertEqual(self.ledger(on_time), ([('not_charged', 0, 'interrupted', 1), ('not_charged', 0, 'failed', 1)],
                                                ['interrupted', 'failed']))
        off = self.uploaded()
        with override_settings(BILLING='off'):
            self.worker_stops_mid_stage(off)
            self.resume(off)
        self.run_failing(off)
        self.billing_returns()
        self.assertEqual(self.ledger(off), self.ledger(on_time))

    def test_a_round_interrupted_resumed_then_stopped_keeps_its_first_ending_whenever_it_was_settled(self):
        # its first run's end is its first job's (no Stop): a member's Stop of its second run never rewrites it
        on_time = self.uploaded()
        self.worker_stops_mid_stage(on_time)
        self.resume(on_time)
        self.stop(on_time)
        self.billing_returns()
        self.assertEqual(self.ledger(on_time), ([('not_charged', 0, 'interrupted', 1)], ['interrupted']))
        off = self.uploaded()  # the first end in the off window, the Stop with billing on
        with override_settings(BILLING='off'):
            self.worker_stops_mid_stage(off)
            self.resume(off)
        self.stop(off)
        self.billing_returns()
        self.assertEqual(self.ledger(off), self.ledger(on_time))


@override_settings(BILLING='enforce')
class DestroyedBeforeSettleTests(r.CustomerCase, TestCase):
    """Refutations BC-r2-0-0, BC-r2-1-0 and BC-r2-3-2, on the real paths (POST upload under enforce; the worker's stage
    with the FakeCoder and its commit hooks; the ruled act - dispose --plan --encounter, then --execute by two people,
    told by the installer's environment that nothing is installing): a billable document whose first review finished
    and which is destroyed before its charge row is written - billing off (a same-revision app, or release 3 serving
    after a switch-back), its settle failing until the next sweep, or a settle waiting on the account's lock - stays
    held and is charged once. The disposal deletes its rounds and jobs and keeps its audit rows (OWNER DECISION D25),
    so the coding.round_done row it kept is its done round's trace; billing reads its event, encounter and time."""

    def setUp(self):
        super().setUp()
        self.scratch = tempfile.TemporaryDirectory()
        self.addCleanup(self.scratch.cleanup)
        self.operator = f.user('synthetic-destroy-operator')

    def uploaded(self):
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client_for(self.reviewer).post('/api/encounters', {'text': f.NOTE,
                                                                               'synthetic_attestation': 'yes'})
        self.assertEqual(response.status_code, 201, response.content)
        enc = models.Encounter.objects.get(pk=response.json()['id'])
        self.assertTrue(models.BillableDocument.objects.filter(encounter=enc).exists())
        return enc

    def code(self, enc, *, readable=True):
        """The queued round run by the worker's real stage, its commit hooks run - under the caller's billing mode."""
        if readable:
            self.use(f.FakeCoder(reader=f.succeeded(r.reader_message(r.READER)),
                                 checker=f.succeeded(r.checker_message(r.CHECKER))))
        else:  # an unreadable answer: the stage writes the round failed
            self.use(f.FakeCoder(reader=f.succeeded(f.message([f.text_block('No JSON at all.')]))))
        with self.captureOnCommitCallbacks(execute=True):
            job = jobs.claim_next()
            self.assertEqual(job.encounter_id, enc.pk)
            jobs.run_job(job)
        return state.latest_round(enc)

    def command(self, *args):
        out = io.StringIO()
        call_command('dispose', *args, stdout=out)
        return out.getvalue()

    def destroy(self, enc):
        """The ruled act as the installer's --phase manage runs it: a plan, then its execution by two people."""
        reason = Path(self.scratch.name) / f'reason-{uuid.uuid4().hex}.txt'
        reason.write_text('Synthetic: uploaded to the wrong practice.', encoding='utf-8')
        self.command('--plan', '--encounter', str(enc.pk), '--by', 'Synthetic Operator', '--reason-file', str(reason))
        plan = models.DisposalEvent.objects.filter(stage=models.DisposalEvent.PLANNED).latest('created_at')
        with mock.patch.dict(os.environ, {disposal.SWITCH_STATE_VARIABLE: disposal.SWITCH_IDLE}):
            self.command('--execute', '--plan', str(plan.pk), '--by', 'Synthetic Operator', '--approved-by',
                         'Synthetic Approver', '--authorization-ref',
                         'docs/foundation/mutations/synthetic-disposal.md@0000000')
        self.assertEqual(models.DisposalEvent.objects.filter(stage=models.DisposalEvent.COMPLETED).latest(
            'created_at').encounter_ids, [str(enc.pk)])
        self.assertEqual((Round.objects.filter(encounter=enc).count(), models.Job.objects.filter(encounter=enc).count()),
                         (0, 0))  # its rounds and jobs deleted; its billable row, ledger and audit rows kept

    def money(self):
        figures = billing.figures(billing.account_for(self.ws))
        return figures.balance_cents, figures.held_cents, figures.available_cents

    def rows(self, enc):
        return [(row.kind, row.amount_cents, row.reason, row.round_number)
                for row in Ledger.objects.filter(encounter=enc).order_by('created_at', 'id')]

    def bonus(self, cents=800):
        billing.give_bonus(billing.account_for(self.ws, create=True), amount_cents=cents, reason='goodwill', note='',
                           by=self.operator, requested_by='Dr Synthetic, by phone', nonce=str(uuid.uuid4()))

    def test_a_document_reviewed_while_billing_is_off_then_destroyed_is_charged_when_billing_returns(self):
        destroyed, kept = self.uploaded(), self.uploaded()  # nothing paid: the $16 of credit, both held
        self.assertEqual(self.money(), (0, 1600, 0))
        with override_settings(BILLING='off'):  # release 3 serving after a switch-back, or app --billing off
            self.assertEqual([self.code(enc).state for enc in (destroyed, kept)], [Round.DONE, Round.DONE])
            self.destroy(destroyed)  # a misfiled document, destroyed in the window
        self.assertEqual(Ledger.objects.count(), 0)
        self.assertEqual(self.money(), (0, 1600, 0))  # its hold stays through the destruction: its charge is owed
        billing.worker_start()  # billing back: the worker's startup sweep
        billing.sweep()  # and a tick's
        self.assertEqual(self.rows(destroyed), [('document_charge', -800, '', None)])  # its round's number went with it
        self.assertEqual(self.rows(kept), [('document_charge', -800, '', 1)])
        self.assertEqual(self.money(), (-1600, 0, 0))
        with self.captureOnCommitCallbacks(execute=True):
            third = self.client_for(self.reviewer).post('/api/encounters', {'text': f.NOTE,
                                                                            'synthetic_attestation': 'yes'})
        self.assertEqual((third.status_code, third.json()['details']), (409, {'billing': 'funds'}))

    def test_a_document_whose_settle_failed_then_destroyed_is_charged_by_the_next_sweep(self):
        self.bonus(800)
        enc = self.uploaded()
        failing = mock.patch.object(billing, '_settle', side_effect=OperationalError('synthetic: settle failed'))
        with failing, self.assertLogs('studio.billing', 'ERROR'):
            self.assertEqual(self.code(enc).state, Round.DONE)  # its settle fails, logged
            self.assertEqual(billing.sweep()['failed'], 1)  # and a tick's sweep
        self.destroy(enc)  # before the next tick
        self.assertEqual(self.money(), (800, 800, 1600))  # still held: its charge is owed
        self.assertEqual(billing.sweep()['charged'], 1)
        self.assertEqual(self.rows(enc), [('document_charge', -800, '', None)])
        self.assertEqual(self.money(), (0, 0, 1600))
        with self.assertNoLogs('studio.billing', 'ERROR'):
            self.assertEqual(billing.sweep()['documents'], 0)  # once
            billing.settle_soon(enc.pk)
        self.assertEqual(len(self.rows(enc)), 1)

    def test_a_monthly_document_reviewed_in_the_window_then_destroyed_goes_on_its_bill(self):
        billing.change_method(billing.account_for(self.ws, create=True), method=billing.MONTHLY, by=self.reviewer)
        enc = self.uploaded()
        with override_settings(BILLING='off'):
            self.code(enc)
            self.destroy(enc)
        billing.worker_start()
        period = billing.bill_period(timezone.now())
        self.assertEqual([(row.kind, row.amount_cents, row.on_bill, row.bill_period)
                          for row in Ledger.objects.filter(encounter=enc)], [('document_charge', -800, True, period)])
        bill = billing.figures(billing.account_for(self.ws)).open_bill
        self.assertEqual((bill.documents, bill.amount_cents), (1, 800))

    def test_a_retry_that_finishes_in_the_window_then_destroyed_is_charged_at_that_round(self):
        enc = self.uploaded()
        self.assertEqual(self.code(enc, readable=False).state, Round.FAILED)  # under enforce: its failed row
        with override_settings(BILLING='off'):
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client_for(self.reviewer).post(f'/api/encounters/{enc.pk}/retry')
            self.assertEqual(response.status_code, 201, response.content)
            self.assertEqual(self.code(enc).state, Round.DONE)
            self.destroy(enc)
        billing.worker_start()
        self.assertEqual(self.rows(enc), [('not_charged', 0, 'failed', 1), ('document_charge', -800, '', None)])

    def test_the_controls_a_charged_document_stays_charged_once_and_one_never_billable_gets_nothing(self):
        charged = self.uploaded()
        self.code(charged)  # settled by its hook: charged before its destruction
        self.destroy(charged)
        billing.worker_start()
        billing.sweep()
        self.assertEqual(self.rows(charged), [('document_charge', -800, '', 1)])
        with override_settings(BILLING='off'):  # an upload while billing is off: never billable
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client_for(self.reviewer).post('/api/encounters', {'text': f.NOTE,
                                                                                   'synthetic_attestation': 'yes'})
            never = models.Encounter.objects.get(pk=response.json()['id'])
            self.code(never)
            self.destroy(never)
        billing.worker_start()
        self.assertEqual(self.rows(never), [])
        self.assertEqual(self.money(), (-800, 0, 800))

    def test_a_document_whose_only_round_failed_in_the_window_then_destroyed_owes_nothing_and_gets_no_row(self):
        # the declared limit (NEEDS): its not-charged row (amount 0) is not written - its ending cannot be told once
        # its rounds and jobs are gone - and no money moves: nothing was owed, and its hold ends with the destruction
        enc = self.uploaded()
        with override_settings(BILLING='off'):
            self.assertEqual(self.code(enc, readable=False).state, Round.FAILED)
            self.destroy(enc)
        billing.worker_start()
        self.assertEqual(self.rows(enc), [])
        self.assertEqual(self.money(), (0, 0, 1600))
