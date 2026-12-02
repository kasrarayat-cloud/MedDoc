"""Release 4, lane BC: billing's races on the real Postgres test database - each act in its own thread and connection,
released together by a barrier. The account's row lock (taken first by every writer and hook) and each row's unique key
are what keep one row. Synthetic data only."""
from __future__ import annotations

import contextlib
import os
import threading
import time
import uuid
from datetime import date, datetime, timezone as dt_timezone
from unittest import mock

from django.db import OperationalError, close_old_connections, connection, transaction
from django.test import TransactionTestCase, override_settings
from django.utils import timezone

from studio import audit, billing, decisions, disposal, exports, intake, models
from tests.support import coding as f
from tests.support import rounds as r

Round = models.CodingRound


def at(*parts):
    return datetime(*parts, tzinfo=dt_timezone.utc)


def together(*acts):
    """Run each act in a thread of its own at the same moment; [(answer, exception)] in the acts' order."""
    barrier, results = threading.Barrier(len(acts)), [None] * len(acts)

    def run(index, act):
        try:
            barrier.wait(timeout=30)
            results[index] = (act(), None)
        except Exception as exc:  # noqa: BLE001 - the race's outcome, compared by the test
            results[index] = (None, exc)
        finally:
            connection.close()
    threads = [threading.Thread(target=run, args=(index, act)) for index, act in enumerate(acts)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=60)
    close_old_connections()
    return results


def waiting_on_a_lock(count, timeout=20):
    """Whether ``count`` of this test database's connections wait on a lock, within ``timeout`` seconds."""
    deadline = time.monotonic() + timeout
    with connection.cursor() as cursor:
        while time.monotonic() < deadline:
            cursor.execute('SELECT pg_stat_clear_snapshot()')  # else pg_stat_activity answers its first read for ever
            cursor.execute("SELECT count(*) FROM pg_stat_activity WHERE datname = current_database() "
                           "AND wait_event_type = 'Lock'")
            if cursor.fetchone()[0] >= count:
                return True
            time.sleep(0.02)
    return False


def in_a_thread(act):
    """``act`` started in a thread of its own (its own connection, closed after it); the thread."""
    def run():
        try:
            act()
        finally:
            connection.close()
    thread = threading.Thread(target=run)
    thread.start()
    return thread


class Between:
    """An execute wrapper for the reader's connection: just before the reader's statement number ``at`` is sent,
    ``act`` runs in a thread of its own (its own connection) and is waited for - a write committed between two of
    the reader's statements, forced at the database boundary with nothing in studio.billing patched."""

    def __init__(self, at, act):
        self.at, self.act, self.sent, self.error = at, act, 0, None

    def __call__(self, execute, sql, params, many, context):
        self.sent += 1
        if self.sent == self.at:
            def run():
                try:
                    self.act()
                except Exception as exc:  # noqa: BLE001 - reported by the test
                    self.error = exc
                finally:
                    connection.close()
            thread = threading.Thread(target=run)
            thread.start()
            thread.join(30)
        return execute(sql, params, many, context)


@override_settings(BILLING='enforce')
class RaceTests(TransactionTestCase):
    def setUp(self):
        self.ws = f.workspace('Synthetic racing practice')
        self.owner = f.member(self.ws, role=models.Membership.OWNER)
        self.reviewer = f.member(self.ws)
        self.operator = f.user('synthetic-race-operator')

    def upload(self, user):
        return intake.create_encounter(membership=models.Membership.objects.get(user=user, workspace=self.ws),
                                       user=user, title='Synthetic racing note', text=f.NOTE,
                                       client_key=str(uuid.uuid4()))

    def test_two_uploads_with_exactly_one_price_available_admit_one_and_refuse_the_other(self):
        account = billing.account_for(self.ws, create=True)
        billing.set_credit_limit(account, limit_cents=800, reason='practice_asked', by=self.operator,
                                 requested_by='Dr Synthetic, by phone', nonce=str(uuid.uuid4()))
        results = together(lambda: self.upload(self.reviewer), lambda: self.upload(self.owner))
        refused = [exc for _, exc in results if exc is not None]
        self.assertEqual(len(refused), 1, results)
        self.assertIsInstance(refused[0], billing.Refused)
        self.assertEqual(refused[0].code, billing.NO_FUNDS)
        self.assertEqual((models.Encounter.objects.count(), models.BillableDocument.objects.count()), (1, 1))
        self.assertEqual(billing.figures(account).available_cents, 0)

    def test_two_first_uploads_of_a_practice_make_one_account(self):
        results = together(lambda: self.upload(self.reviewer), lambda: self.upload(self.owner))
        self.assertEqual([exc for _, exc in results], [None, None])
        self.assertEqual((models.BillingAccount.objects.count(), models.BillableDocument.objects.count()), (1, 2))

    def test_a_done_write_settled_by_its_hook_and_the_sweep_in_the_same_second_gives_one_row(self):
        enc = self.upload(self.reviewer)
        Round.objects.filter(encounter=enc).update(state=Round.DONE, finished_at=timezone.now())
        results = together(lambda: billing.settle_soon(enc.pk), billing.sweep, lambda: billing.settle_soon(enc.pk),
                           billing.sweep)
        self.assertEqual([exc for _, exc in results], [None] * 4)
        self.assertEqual(list(models.LedgerEntry.objects.filter(encounter=enc).values_list('kind', 'amount_cents')),
                         [('document_charge', -800)])

    def test_two_settles_of_one_document_waiting_on_the_lock_write_its_charge_once_and_quietly(self):
        # round 4: a second settle of a charged document returns before any lock (refutation BC-r4-1-0), so the core
        # test of a second settle no longer reaches the charge key's read - round 1's proof M27 survived it. Here both
        # settles found no charge before the account's lock and waited on it: the second reads the first's charge key
        # under the lock and writes nothing, and logs nothing (the unique index alone would refuse its INSERT, an error
        # logged at every such settle)
        enc = self.upload(self.reviewer)
        Round.objects.filter(encounter=enc).update(state=Round.DONE, finished_at=timezone.now())
        account = billing.account_for(self.ws)
        with self.assertNoLogs('studio.billing', 'ERROR'):
            self.held_while_both_start(account, lambda: billing.settle_soon(enc.pk),
                                       lambda: billing.settle_soon(enc.pk))
        self.assertEqual(list(models.LedgerEntry.objects.filter(encounter=enc).values_list('kind', 'amount_cents')),
                         [('document_charge', -800)])

    def test_a_bonus_form_posted_twice_at_once_gives_one_row(self):
        account = billing.account_for(self.ws, create=True)
        nonce = str(uuid.uuid4())

        def post():
            return billing.give_bonus(account, amount_cents=1600, reason='service_down', note='', by=self.operator,
                                      requested_by='Dr Synthetic, by phone', nonce=nonce).pk
        results = together(post, post)
        self.assertEqual([exc for _, exc in results], [None, None])
        self.assertEqual(results[0][0], results[1][0])
        self.assertEqual(models.LedgerEntry.objects.filter(kind='bonus').count(), 1)
        self.assertEqual(billing.figures(account).balance_cents, 1600)

    def test_a_refund_posted_twice_at_once_gives_one_refund(self):
        enc = self.upload(self.reviewer)
        Round.objects.filter(encounter=enc).update(state=Round.DONE, finished_at=timezone.now())
        billing.settle_soon(enc.pk)
        account = billing.account_for(self.ws)
        charge = models.LedgerEntry.objects.get(kind='document_charge')

        def post():
            return billing.refund_document(account, entry=charge.pk, reason='review_failed', by=self.operator,
                                           requested_by='Dr Synthetic, by phone', nonce=str(uuid.uuid4())).pk
        together(post, post)
        self.assertEqual(models.LedgerEntry.objects.filter(kind='refund').count(), 1)
        self.assertEqual(billing.figures(account).balance_cents, 0)

    def test_a_read_of_the_figures_is_one_state_though_a_charge_commits_between_its_two_statements(self):
        # refutation BC-r1-1-2: the hold and the ledger were two snapshots, so a charge committed between them was
        # counted held and charged at once (the session block read "paused"), or neither
        account = billing.account_for(self.ws, create=True)
        fields = ('balance_cents', 'held_cents', 'credit_used_cents', 'available_cents', 'state', 'paused')
        shown = lambda figures: tuple(getattr(figures, name) for name in fields)  # noqa: E731
        for name, read in (('figures_for', lambda: billing.figures_for(self.ws)[1]),
                           ('figures', lambda: billing.figures(account))):
            enc = self.upload(self.reviewer)
            Round.objects.filter(encounter=enc).update(state=Round.DONE, finished_at=timezone.now())
            before = shown(billing.figures(account))
            between = Between(2, lambda: billing.settle_soon(enc.pk))
            with connection.execute_wrapper(between):
                seen = shown(read())
            after = shown(billing.figures(account))
            with self.subTest(read=name):
                self.assertIsNone(between.error)
                self.assertNotEqual(before, after)  # the charge did land between the two statements
                self.assertIn(seen, (before, after))

    def lock_seen_from_another_connection(self, account_id):
        """Whether the account's row is locked, as a second connection in a thread of its own finds it (FOR UPDATE
        NOWAIT). Never together() inside a guard: its close_old_connections() would close this connection mid-
        transaction."""
        answer = []

        def probe():
            try:
                with transaction.atomic(), connection.cursor() as cursor:
                    cursor.execute(f'SELECT id FROM {models.BillingAccount._meta.db_table} WHERE id = %s '
                                   'FOR UPDATE NOWAIT', [account_id])
                    answer.append('free' if cursor.fetchone() else 'missing')
            except OperationalError as exc:
                answer.append('locked' if getattr(exc.__cause__, 'sqlstate', None) == '55P03' else repr(exc))
            finally:
                connection.close()
        thread = threading.Thread(target=probe)
        thread.start()
        thread.join(30)
        return answer[0] if answer else 'timeout'

    def test_a_restart_holds_the_accounts_lock_until_its_own_commit(self):
        # refutation BC-r1-1-1 / BC-r1-3-0: C9's only test asserted in_atomic_block inside a TestCase, always True; a
        # guard that opened no transaction, released its lock before the restart, or split the two passed every test.
        # Here, as a view runs it (autocommit; studio.api.retry's own call inside the guard):
        enc = self.upload(self.reviewer)
        now = timezone.now()
        Round.objects.filter(encounter=enc).update(state=Round.FAILED, finished_at=now)
        models.Job.objects.filter(encounter=enc).update(state=models.Job.FAILED, finished_at=now)
        account_id = billing.account_for(self.ws).pk
        before, outside = self.lock_seen_from_another_connection(account_id), connection.in_atomic_block
        with billing.restart_guard(enc):
            inside = connection.in_atomic_block
            decisions.retry(enc, self.reviewer)
            during = self.lock_seen_from_another_connection(account_id)  # the restart written, not yet committed
        after = self.lock_seen_from_another_connection(account_id)
        self.assertEqual((before, outside, inside, during, after), ('free', False, True, 'locked', 'free'))
        self.assertTrue(Round.objects.filter(encounter=enc, number=2).exists())

    def held_while_both_start(self, account, *acts):
        """Each act started while this test holds the account's row lock, in order, each once it waits on a lock;
        then the lock released. Proves each act's own lock: one that read before taking it reads a state that changes
        under it (refutation BC-r1-3-1)."""
        threads = []
        with transaction.atomic():
            models.BillingAccount.objects.select_for_update().get(pk=account.pk)
            for count, act in enumerate(acts, start=1):
                threads.append(in_a_thread(act))
                self.assertTrue(waiting_on_a_lock(count), f'act {count} never waited on a lock')
        for thread in threads:
            thread.join(timeout=60)
        close_old_connections()

    def test_two_monthly_charges_settled_at_once_take_the_balance_once(self):
        # the settle's own account lock: the balance holds one price, so one charge comes from it and the other goes on
        # the bill (CONTRACT P2); a settle that read the balance before its lock took it twice
        account = billing.account_for(self.ws, create=True)
        billing.change_method(account, method=billing.MONTHLY, by=self.owner)
        billing.give_bonus(account, amount_cents=800, reason='goodwill', note='', by=self.operator,
                           requested_by='Dr Synthetic, by phone', nonce=str(uuid.uuid4()))
        first, second = self.upload(self.reviewer), self.upload(self.owner)
        Round.objects.filter(encounter__in=(first, second)).update(state=Round.DONE, finished_at=timezone.now())
        self.held_while_both_start(account, lambda: billing.settle_soon(first.pk), lambda: billing.settle_soon(second.pk))
        self.assertEqual(sorted(models.LedgerEntry.objects.filter(kind='document_charge')
                                .values_list('on_bill', flat=True)), [False, True])
        current = billing.figures(account)
        self.assertEqual((current.balance_cents, current.open_bill.amount_cents), (0, 800))

    def test_a_refund_and_a_payment_on_one_bill_at_once_never_pay_it_beyond_what_it_asks(self):
        # record_payment's own account lock: a payment that read what the bill owed before a refund came off it paid
        # the bill beyond what it asks, and the balance lost what the refund gave back
        account = billing.account_for(self.ws, create=True)
        billing.change_method(account, method=billing.MONTHLY, by=self.owner)
        documents = [self.upload(self.reviewer), self.upload(self.owner)]
        Round.objects.filter(encounter__in=documents).update(state=Round.DONE, finished_at=timezone.now())
        for enc in documents:
            billing.settle_soon(enc.pk)  # $16 on this month's bill
        charge = models.LedgerEntry.objects.filter(kind='document_charge').first()
        acts = dict(by=self.operator, requested_by='Dr Synthetic, by phone')
        self.held_while_both_start(
            account,
            lambda: billing.refund_document(account, entry=charge.pk, reason='review_failed', nonce=str(uuid.uuid4()),
                                            **acts),
            lambda: billing.record_payment(account, amount_cents=1600, paid_by=billing.CHECK, reference='Check 3003',
                                           received_on=timezone.now().date(), nonce=str(uuid.uuid4()), **acts))
        rows = list(models.LedgerEntry.objects.filter(on_bill=True))
        asked = -sum(row.amount_cents for row in rows if row.kind in ('document_charge', 'refund'))
        paid = sum(row.amount_cents for row in rows if row.kind == 'payment')
        # whichever runs first: the bill never paid beyond what it asks, and the refund's $8 kept
        self.assertLessEqual(paid, asked)
        self.assertEqual(billing.figures(account).balance_cents, 800)

    def test_a_settle_waiting_on_the_accounts_lock_while_its_document_is_destroyed_still_charges_it(self):
        # refutations BC-r2-1-0 (a) and BC-r2-0-0: the worker's settle of a round just written done waits on the
        # account's lock (an upload, a restart guard, an act or the sweep holds it) while an operator's ruled
        # destruction of the document - which takes no account lock - deletes its rounds and commits; the settle then
        # found no round, wrote nothing and logged nothing, and the sweep could never find the document again
        enc = self.upload(self.reviewer)
        round_, now = Round.objects.get(encounter=enc), timezone.now()
        Round.objects.filter(pk=round_.pk).update(state=Round.DONE, finished_at=now)  # the worker's done write
        audit.record(self.ws, 'coding.round_done', encounter=enc, round=str(round_.pk), codes=0, questions=0)
        models.Job.objects.filter(encounter=enc).update(state=models.Job.SUCCEEDED, finished_at=now)
        account = billing.account_for(self.ws)
        executed = []
        with mock.patch.dict(os.environ, {disposal.SWITCH_STATE_VARIABLE: disposal.SWITCH_IDLE}):
            planned = disposal.plan(disposal.document_scope(enc.pk), by='Synthetic Operator',
                                    reason='Synthetic: uploaded to the wrong practice.')
            with transaction.atomic():
                models.BillingAccount.objects.select_for_update().get(pk=account.pk)
                settler = in_a_thread(lambda: billing.settle_soon(enc.pk))
                self.assertTrue(waiting_on_a_lock(1), 'the settle never waited on the account')
                destroyer = in_a_thread(lambda: executed.append(disposal.execute(
                    planned.pk, by='Synthetic Operator', approved_by='Synthetic Approver',
                    authorization_ref='docs/foundation/mutations/synthetic-disposal.md@0000000')[0].stage))
                destroyer.join(timeout=120)
                self.assertEqual(executed, [models.DisposalEvent.COMPLETED])  # committed while the settle waited
            settler.join(timeout=60)
        close_old_connections()
        self.assertEqual(Round.objects.filter(encounter=enc).count(), 0)
        self.assertEqual(list(models.LedgerEntry.objects.filter(encounter=enc).values_list('kind', 'amount_cents')),
                         [('document_charge', -800)])
        self.assertEqual(billing.figures(account).held_cents, 0)

    def test_a_settle_paused_before_its_encounter_lock_never_deadlocks_a_members_decision(self):
        # refutation BC-r2-1-1: the settle takes the practice's row only at its commit (KEY SHARE, for the audit row's
        # deferred workspace key) - after the encounter, as decisions._locked needs: the encounter, then the practice
        # FOR UPDATE. The finding's proposed fix (the practice right after the account, before the encounter) made a
        # member's decision on the document being settled deadlock; here it is recorded and nothing raises. The document
        # is written done and NOT yet charged (refutation BC-r4-1-0: a charged document's settle returns before any
        # lock, so it is the settle that writes the charge which still takes the account, then the encounter)
        enc = self.upload(self.reviewer)
        now = timezone.now()
        Round.objects.filter(encounter=enc).update(state=Round.DONE, finished_at=now,
                                                   codes=[r.row('45385', 'ready', line='L1')])
        models.Job.objects.filter(encounter=enc).update(state=models.Job.SUCCEEDED, finished_at=now)
        membership = models.Membership.objects.get(user=self.reviewer, workspace=self.ws)
        ready, go, out = threading.Event(), threading.Event(), {}

        def before_the_encounter(execute, sql, params, many, context):
            flat = ' '.join(sql.split()).upper()
            if (not ready.is_set() and flat.startswith('SELECT') and 'FROM "STUDIO_ENCOUNTER"' in flat
                    and flat.endswith(' FOR UPDATE')):
                ready.set()
                go.wait(25)
            return execute(sql, params, many, context)

        def settle():
            try:
                with connection.execute_wrapper(before_the_encounter):
                    out['settle'] = billing._settle(enc.pk)
            except Exception as exc:  # noqa: BLE001 - the race's outcome, compared below
                out['settle'] = exc
            finally:
                connection.close()

        def decide():
            try:
                out['decide'] = decisions.record(enc, self.reviewer, membership, round_number=1, line='L1',
                                                 code='45385', action=decisions.REJECT, note='Synthetic reject').action
            except Exception as exc:  # noqa: BLE001
                out['decide'] = exc
            finally:
                connection.close()
        settler = threading.Thread(target=settle)
        settler.start()
        self.assertTrue(ready.wait(25), 'the settle never reached its encounter lock')
        decider = threading.Thread(target=decide)
        decider.start()
        decider.join(timeout=5)  # the account's lock alone is held: the decision never waits on the settle
        go.set()
        settler.join(timeout=60)
        decider.join(timeout=60)
        close_old_connections()
        self.assertEqual((out.get('decide'), out.get('settle')), (decisions.REJECT, {'charged': 1, 'not_charged': 0}))
        self.assertEqual(list(models.CodeDecision.objects.filter(encounter=enc).values_list('action', flat=True)),
                         [decisions.REJECT])
        self.assertEqual(models.LedgerEntry.objects.filter(encounter=enc, kind=billing.DOCUMENT_CHARGE).count(), 1)

    # --- the sweep's bill close and overdue record under the account's lock (refutation BC-r3-1-1) ------------------

    def paused_at_its_first_insert(self, table, carrying=None):
        """An execute wrapper for the first actor's connection, and its two events: just before its first INSERT into
        ``table`` (one whose parameters carry ``carrying``, when given) it sets ``ready`` and waits for ``go`` - its
        transaction open and its locks held."""
        ready, go = threading.Event(), threading.Event()
        head = f'INSERT INTO "{table}"'.upper()

        def wrapper(execute, sql, params, many, context):
            if (not ready.is_set() and ' '.join(sql.split()).upper().startswith(head)
                    and (carrying is None or carrying in [str(value) for value in params or ()])):
                ready.set()
                go.wait(25)
            return execute(sql, params, many, context)
        return wrapper, ready, go

    def test_a_bill_closing_beside_a_settle_holding_the_accounts_lock_closes_with_its_charge(self):
        # refutation BC-r3-1-1 (a): a monthly charge's settle holds the account's lock and has read that October's bill
        # has no row; a sweep's close of October beside it that read the ledger before taking the lock closed it at one
        # document, and the settle's charge then grew the closed bill (C10: a closed bill never grows)
        october = date(2026, 10, 1)
        account = billing.account_for(self.ws, create=True)
        billing.change_method(account, method=billing.MONTHLY, by=self.owner)
        first, second = self.upload(self.reviewer), self.upload(self.owner)
        Round.objects.filter(encounter=first).update(state=Round.DONE, finished_at=at(2026, 10, 20, 12))
        billing._settle(first.pk, now=at(2026, 10, 20, 12))  # October's bill: one $8 charge
        Round.objects.filter(encounter=second).update(state=Round.DONE, finished_at=at(2026, 10, 31, 23, 59, 59))
        wrapper, ready, go = self.paused_at_its_first_insert(models.LedgerEntry._meta.db_table)
        out = {}

        def settle():
            with connection.execute_wrapper(wrapper):
                out['settle'] = billing._settle(second.pk, now=at(2026, 10, 31, 23, 59, 59, 900000))

        def close():
            out['close'] = billing._close_bills(at(2026, 11, 1, 0, 0, 0, 100000))
        settler = in_a_thread(settle)
        self.assertTrue(ready.wait(25), 'the settle never reached its charge')
        closer = in_a_thread(close)
        waiting_on_a_lock(1, timeout=5)  # the close waits on the account's lock
        go.set()
        settler.join(timeout=60)
        closer.join(timeout=60)
        close_old_connections()
        closed = models.MonthlyBill.objects.get(account=account, period=october)
        on_october = next(bill for bill in billing.bills(account, now=at(2026, 11, 2)) if bill.period == october)
        self.assertEqual((out.get('settle'), out.get('close')), ({'charged': 1, 'not_charged': 0}, 1))
        self.assertEqual((on_october.documents, on_october.amount_cents), (2, 1600))  # the charge went on October
        self.assertEqual((closed.documents, closed.amount_cents), (2, 1600))
        self.assertEqual(models.AuditEvent.objects.get(event='billing.bill_closed').data,
                         {'period': '2026-10-01', 'documents': 2, 'amount_cents': 1600})

    def test_two_sweeps_at_once_record_one_overdue_bill(self):
        # refutation BC-r3-1-1 (b): an old worker's tick paused after it read that September's bill has no overdue
        # event; a new worker's startup sweep beside it that read before taking the account's lock recorded it too
        # (C11: the overdue record is written once)
        account = billing.account_for(self.ws, create=True)
        billing.change_method(account, method=billing.MONTHLY, by=self.owner)
        enc = self.upload(self.reviewer)
        Round.objects.filter(encounter=enc).update(state=Round.DONE, finished_at=at(2026, 9, 20, 12))
        billing._settle(enc.pk, now=at(2026, 9, 20, 12))
        self.assertEqual(billing._close_bills(at(2026, 10, 1, 0, 1)), 1)  # September closed: $8, unpaid
        wrapper, ready, go = self.paused_at_its_first_insert(models.AuditEvent._meta.db_table,
                                                             carrying='billing.bill_overdue')
        out = {}

        def tick():
            with connection.execute_wrapper(wrapper):
                out['tick'] = billing.sweep(at(2026, 10, 30, 0, 0, 30))  # September's pause day

        def start():
            out['start'] = billing.sweep(at(2026, 10, 30, 0, 0, 31))
        ticker = in_a_thread(tick)
        self.assertTrue(ready.wait(25), 'the tick never reached its overdue record')
        starter = in_a_thread(start)
        waiting_on_a_lock(1, timeout=5)  # the startup sweep waits on the account's lock
        go.set()
        ticker.join(timeout=60)
        starter.join(timeout=60)
        close_old_connections()
        self.assertEqual(sorted((out['tick']['bills_overdue'], out['start']['bills_overdue'])), [0, 1])
        self.assertEqual(list(models.AuditEvent.objects.filter(event='billing.bill_overdue')
                              .values_list('data', flat=True)), [{'period': '2026-09-01', 'amount_cents': 800}])

    # --- each writer's own lock (refutation BC-r3-1-2: only the settle's, the payment's and the bonus's were held) ----

    def test_a_method_change_posted_twice_at_once_is_one_change_and_one_same_method(self):
        account, out = billing.account_for(self.ws, create=True), []

        def post():
            try:
                out.append(billing.change_method(billing.account_for(self.ws), method=billing.MONTHLY,
                                                 by=self.owner).pk)
            except billing.ActRefused as exc:
                out.append(exc.code)
        self.held_while_both_start(account, post, post)
        self.assertEqual((models.LedgerEntry.objects.filter(kind=billing.METHOD_CHANGED).count(), len(out),
                          out.count('same_method')), (1, 2, 1), out)

    def test_a_funds_request_posted_twice_at_once_with_one_client_key_answers_one_request(self):
        account, key, out = billing.account_for(self.ws, create=True), str(uuid.uuid4()), []

        def post():
            out.append(billing.request_funds(billing.account_for(self.ws), amount_cents=4000, by=self.owner,
                                             client_key=key).pk)
        self.held_while_both_start(account, post, post)
        self.assertEqual((len(out), len(set(out)), models.FundsRequest.objects.count()), (2, 1, 1), out)

    def test_a_credit_limit_posted_twice_at_once_with_one_nonce_is_one_row(self):
        account, nonce, out = billing.account_for(self.ws, create=True), str(uuid.uuid4()), []

        def post():
            out.append(billing.set_credit_limit(billing.account_for(self.ws), limit_cents=4000,
                                                reason='practice_asked', requested_by='Dr Synthetic, by phone',
                                                by=self.operator, nonce=nonce).pk)
        self.held_while_both_start(account, post, post)
        self.assertEqual((len(out), len(set(out)),
                          models.LedgerEntry.objects.filter(kind=billing.CREDIT_LIMIT_CHANGED).count()), (2, 1, 1),
                         out)

    # --- the two writers' own account locks, which a key's lock no longer stands in for (round 4) ---------------------
    # Since refutation BC-r4-1-1 a funds request and a credit limit lock their key after the account, so one key posted
    # twice is serialized by that lock alone - the two tests above no longer fail when a writer reads its account
    # without its lock (round 4's repair: round 3's proofs P3b and P3c survived). What the account's lock still orders,
    # with two keys: a funds request behind a switch to pay as you go, and a limit change behind another

    def test_a_funds_request_behind_a_switch_to_monthly_is_refused_not_prepaid(self):
        # a request that read the method before taking the account's lock wrote a request onto an account just
        # switched to pay as you go (CONTRACT P2: prepaid only)
        account, out = billing.account_for(self.ws, create=True), []

        def switch():
            out.append(billing.change_method(billing.account_for(self.ws), method=billing.MONTHLY, by=self.owner).kind)

        def request():
            try:
                out.append(billing.request_funds(billing.account_for(self.ws), amount_cents=4000, by=self.owner,
                                                 client_key=str(uuid.uuid4())).pk)
            except billing.ActRefused as exc:
                out.append(exc.code)
        self.held_while_both_start(account, switch, request)
        self.assertEqual(out, [billing.METHOD_CHANGED, 'not_prepaid'])
        self.assertFalse(models.FundsRequest.objects.exists())

    def test_two_credit_limits_at_once_each_record_the_limit_it_replaced(self):
        # a limit change that read the limit before taking the account's lock recorded, in its audit event, a limit
        # that another change had already replaced (CONTRACT A: billing.credit_limit_changed's from_cents)
        account = billing.account_for(self.ws, create=True)

        def limit(cents):
            return lambda: billing.set_credit_limit(billing.account_for(self.ws), limit_cents=cents,
                                                    reason='practice_asked', requested_by='Dr Synthetic, by phone',
                                                    by=self.operator, nonce=str(uuid.uuid4()))
        self.held_while_both_start(account, limit(4000), limit(0))
        events = models.AuditEvent.objects.filter(event='billing.credit_limit_changed').order_by('created_at', 'id')
        self.assertEqual([(event.data['from_cents'], event.data['to_cents']) for event in events],
                         [(None, 4000), (4000, 0)])
        self.assertEqual(billing.account_for(self.ws).credit_limit_cents, 0)

    def test_a_refund_posted_twice_while_both_wait_on_the_lock_answers_one_refund_to_both(self):
        # the test above (together) holds one refund row - which the unique key alone gives; here both posts wait on
        # the account's lock, and the second answers the first's refund (the same operator, reason and Requested by)
        enc = self.upload(self.reviewer)
        Round.objects.filter(encounter=enc).update(state=Round.DONE, finished_at=timezone.now())
        billing.settle_soon(enc.pk)
        account, out = billing.account_for(self.ws), []
        charge = models.LedgerEntry.objects.get(kind=billing.DOCUMENT_CHARGE)

        def post():
            out.append(billing.refund_document(billing.account_for(self.ws), entry=charge.pk, reason='review_failed',
                                               requested_by='Dr Synthetic, by phone', by=self.operator,
                                               nonce=str(uuid.uuid4())).pk)
        self.held_while_both_start(account, post, post)
        self.assertEqual((len(out), len(set(out)), models.LedgerEntry.objects.filter(kind=billing.REFUND).count()),
                         (2, 1, 1), out)

    def test_a_payment_and_then_a_refund_on_one_bill_at_once_never_pay_it_beyond_what_it_asks(self):
        # the race above with the payment first: a refund that read what its bill owes before its own lock reads $16
        # owed while the payment pays all $16 - the bill then paid $16 for $8 asked, and the balance $8 short
        account = billing.account_for(self.ws, create=True)
        billing.change_method(account, method=billing.MONTHLY, by=self.owner)
        documents = [self.upload(self.reviewer), self.upload(self.owner)]
        Round.objects.filter(encounter__in=documents).update(state=Round.DONE, finished_at=timezone.now())
        for enc in documents:
            billing.settle_soon(enc.pk)  # $16 on this month's bill
        charge = models.LedgerEntry.objects.filter(kind='document_charge').first()
        acts = dict(by=self.operator, requested_by='Dr Synthetic, by phone')
        self.held_while_both_start(
            account,
            lambda: billing.record_payment(account, amount_cents=1600, paid_by=billing.CHECK, reference='Check 3003',
                                           received_on=timezone.now().date(), nonce=str(uuid.uuid4()), **acts),
            lambda: billing.refund_document(account, entry=charge.pk, reason='review_failed', nonce=str(uuid.uuid4()),
                                            **acts))
        rows = list(models.LedgerEntry.objects.filter(on_bill=True))
        asked = -sum(row.amount_cents for row in rows if row.kind in ('document_charge', 'refund'))
        paid = sum(row.amount_cents for row in rows if row.kind == 'payment')
        self.assertLessEqual(paid, asked)
        self.assertEqual(billing.figures(account).balance_cents, 800)


# --- an act and the practice's close, ordered (refutation BC-r3-1-0) ----------------------------------------------------

REQUESTED = 'Dr Synthetic, by phone'
# an act's first write, by statement: just before it, every writer holds the account's lock and has read the practice
WRITES = ('INSERT INTO "studio_ledgerentry"', 'INSERT INTO "studio_fundsrequest"', 'UPDATE "studio_billingaccount"')
WRITERS = ('request_funds', 'change_method', 'record_payment', 'give_bonus', 'refund_document', 'set_credit_limit')


class Held:
    """An execute wrapper for one actor's connection: at the first statement ``match`` accepts (the statement's text,
    whitespace folded) - just before it is sent (``before``), or once it returned - ``reached`` is set and the actor
    waits for ``release`` (at most 40 s), its transaction open and its locks held."""

    def __init__(self, match, *, before):
        self.match, self.before = match, before
        self.reached, self.release = threading.Event(), threading.Event()

    def __call__(self, execute, sql, params, many, context):
        hit = not self.reached.is_set() and self.match(' '.join(sql.split()))
        if hit and self.before:
            self.reached.set()
            self.release.wait(40)
        result = execute(sql, params, many, context)
        if hit and not self.before:
            self.reached.set()
            self.release.wait(40)
        return result


def started(out, name, act, wrapper=None):
    """``act`` begun in a thread of its own (its own connection, closed after it), under ``wrapper`` when given: its
    answer, or the exception it raised, in out[name]. The thread."""
    def run():
        try:
            if wrapper is None:
                out[name] = act()
            else:
                with connection.execute_wrapper(wrapper):
                    out[name] = act()
        except Exception as exc:  # noqa: BLE001 - the race's outcome, judged by the test
            out[name] = exc
        finally:
            connection.close()
    thread = threading.Thread(target=run)
    thread.start()
    return thread


def lock_waits(thread, timeout=8):
    """The statements of this test database's connections that wait on a lock, as soon as one does - or [] when none
    did before ``thread`` ended (or ``timeout`` seconds passed)."""
    deadline = time.monotonic() + timeout
    with connection.cursor() as cursor:
        while time.monotonic() < deadline and thread.is_alive():
            cursor.execute('SELECT pg_stat_clear_snapshot()')
            cursor.execute("SELECT query FROM pg_stat_activity WHERE datname = current_database() "
                           "AND wait_event_type = 'Lock'")
            waiting = [' '.join(row[0].split())[:80] for row in cursor.fetchall()]
            if waiting:
                return waiting
            time.sleep(0.01)
    return []


@override_settings(BILLING='enforce')
class ClosedPracticeRaceTests(TransactionTestCase):
    """Refutation BC-r3-1-0: "a closed practice's account changes by no act" (CONTRACT P2; C13) at the edge of a
    concurrent close. studio.disposal.close locks the practice's row FOR UPDATE, sets closed_at and never takes the
    billing account's lock, and every writer read closed_at with a plain SELECT under the account's lock only - so an
    act whose read came before the close's commit wrote its rows and audit events into the closed practice, after its
    closed_at. An act and a close are ordered: the act is refused 'closed' and writes nothing, or it wrote before the
    practice closed - the close waited for its commit. Each of the six writers in both interleavings, one actor held at
    the database boundary, nothing in studio.billing or studio.disposal patched. A writer's rows are judged by its
    audit events too: a ledger row's time (auto_now_add) is stamped as its INSERT is built, before a hold on it."""

    def setUp(self):
        self.ws = f.workspace('Synthetic closing practice')
        self.owner = f.member(self.ws, role=models.Membership.OWNER)
        self.reviewer = f.member(self.ws)
        self.operator = f.user('synthetic-closing-operator')
        self.account = billing.account_for(self.ws, create=True)

    def charged(self, codes=()):
        """A document of the practice, its round 1 written done (``codes`` on it) and charged: (it, its charge row)."""
        membership = models.Membership.objects.get(user=self.reviewer, workspace=self.ws)
        enc = intake.create_encounter(membership=membership, user=self.reviewer, title='Synthetic closing note',
                                      text=f.NOTE, client_key=str(uuid.uuid4()))
        now = timezone.now()
        Round.objects.filter(encounter=enc).update(state=Round.DONE, finished_at=now, codes=list(codes))
        models.Job.objects.filter(encounter=enc).update(state=models.Job.SUCCEEDED, finished_at=now)
        billing.settle_soon(enc.pk)
        return enc, models.LedgerEntry.objects.get(kind=billing.DOCUMENT_CHARGE, encounter=enc)

    def act(self, name):
        """The writer ``name`` as lane BS calls it (a refund's charge made first, before the race)."""
        account, operator, owner = self.account, self.operator, self.owner
        if name == 'refund_document':
            charge = self.charged()[1]
            return lambda: billing.refund_document(account, entry=charge, reason='review_failed',
                                                   requested_by=REQUESTED, by=operator, nonce=str(uuid.uuid4()))
        return {
            'request_funds': lambda: billing.request_funds(account, amount_cents=4000, by=owner,
                                                           client_key=str(uuid.uuid4())),
            'change_method': lambda: billing.change_method(account, method=billing.MONTHLY, by=owner),
            'record_payment': lambda: billing.record_payment(
                account, amount_cents=4000, paid_by=billing.CHECK, reference='Check 4004',
                received_on=timezone.now().date(), requested_by=REQUESTED, by=operator, nonce=str(uuid.uuid4())),
            'give_bonus': lambda: billing.give_bonus(account, amount_cents=800, reason='goodwill', note='',
                                                     requested_by=REQUESTED, by=operator, nonce=str(uuid.uuid4())),
            'set_credit_limit': lambda: billing.set_credit_limit(account, limit_cents=0, reason='closing',
                                                                 requested_by=REQUESTED, by=operator,
                                                                 nonce=str(uuid.uuid4())),
        }[name]

    def close(self):
        return disposal.close(self.ws.pk, by='Synthetic Operator',
                              reason='Synthetic: the practice asked to close.').stage

    def written(self, since):
        """What the act wrote for the practice since ``since``, each (what, when): its ledger rows (never the setup's
        charge), its funds requests and its audit events."""
        rows = [(row.kind, row.created_at) for row in models.LedgerEntry.objects.filter(
            account_id=self.account.pk, created_at__gte=since).exclude(kind=billing.DOCUMENT_CHARGE)]
        rows += [('funds request', made) for made in models.FundsRequest.objects.filter(
            account_id=self.account.pk, created_at__gte=since).values_list('created_at', flat=True)]
        return rows + list(models.AuditEvent.objects.filter(workspace_id=self.ws.pk, created_at__gte=since,
                                                            event__startswith='billing.')
                           .exclude(event='billing.document_charged').values_list('event', 'created_at'))

    def judge(self, order, out, waits, since):
        close_old_connections()
        closed_at = models.Workspace.objects.get(pk=self.ws.pk).closed_at
        written = self.written(since)
        late = sorted(what for what, when in written if when >= closed_at)
        report = {'order': order, 'close': out.get('close'), 'act': repr(out.get('act'))[:80], 'waits': waits,
                  'written at or after the close': late}
        self.assertEqual(out.get('close'), models.DisposalEvent.CLOSED, report)
        if isinstance(out.get('act'), billing.ActRefused):
            self.assertEqual((out['act'].code, written), ('closed', []), report)
        else:
            self.assertNotIsInstance(out.get('act'), Exception, report)
            self.assertTrue(written, report)
            # an act that wrote committed before the close: never once the close held the practice first, and a close
            # begun while the act held its account waited for the act's commit
            self.assertEqual((order, bool(waits)), ('act_first', True), report)
        self.assertEqual(late, [], report)  # nothing of the act at or after the practice's close

    def close_first(self, name):
        """The close held right after its UPDATE of closed_at (the practice's row FOR UPDATE, not committed); the act
        begun beside it; then the close commits. The act must be refused 'closed', having written nothing."""
        act, out = self.act(name), {}
        since = timezone.now()
        held = Held(lambda flat: flat.startswith('UPDATE "studio_workspace" SET "closed_at"'), before=False)
        closer = started(out, 'close', self.close, held)
        self.assertTrue(held.reached.wait(30), 'the close never set closed_at')
        actor = started(out, 'act', act)
        waits = lock_waits(actor)  # the act waits on the practice's row (with the defect: only its commit did)
        held.release.set()
        closer.join(60)
        actor.join(60)
        self.judge('close_first', out, waits, since)

    def act_first(self, name):
        """The act held just before its first write (the account's lock held, the practice read open); the close begun
        beside it; then the act goes on. The close must wait for the act's commit."""
        act, out = self.act(name), {}
        since = timezone.now()
        held = Held(lambda flat: flat.startswith(WRITES), before=True)
        actor = started(out, 'act', act, held)
        self.assertTrue(held.reached.wait(30), 'the act never reached its first write')
        closer = started(out, 'close', self.close)
        waits = lock_waits(closer)  # the close waits for the act (with the defect: it never waited)
        held.release.set()
        actor.join(60)
        closer.join(60)
        self.judge('act_first', out, waits, since)

    def test_a_funds_request_beside_a_close_holding_the_practice_is_refused_closed(self):
        self.close_first('request_funds')

    def test_a_funds_request_holding_its_lock_makes_a_close_wait_for_its_commit(self):
        self.act_first('request_funds')

    def test_a_method_change_beside_a_close_holding_the_practice_is_refused_closed(self):
        self.close_first('change_method')

    def test_a_method_change_holding_its_lock_makes_a_close_wait_for_its_commit(self):
        self.act_first('change_method')

    def test_a_payment_beside_a_close_holding_the_practice_is_refused_closed(self):
        self.close_first('record_payment')

    def test_a_payment_holding_its_lock_makes_a_close_wait_for_its_commit(self):
        self.act_first('record_payment')

    def test_a_bonus_beside_a_close_holding_the_practice_is_refused_closed(self):
        self.close_first('give_bonus')

    def test_a_bonus_holding_its_lock_makes_a_close_wait_for_its_commit(self):
        self.act_first('give_bonus')

    def test_a_refund_beside_a_close_holding_the_practice_is_refused_closed(self):
        self.close_first('refund_document')

    def test_a_refund_holding_its_lock_makes_a_close_wait_for_its_commit(self):
        self.act_first('refund_document')

    def test_a_credit_limit_beside_a_close_holding_the_practice_is_refused_closed(self):
        self.close_first('set_credit_limit')

    def test_a_credit_limit_holding_its_lock_makes_a_close_wait_for_its_commit(self):
        self.act_first('set_credit_limit')

    def test_the_controls_each_act_after_the_close_is_refused_closed_and_alone_writes_its_rows(self):
        acts = {name: self.act(name) for name in WRITERS}
        for name, act in acts.items():  # alone, each writes (a second of each: the first's own key replays)
            with self.subTest(alone=name):
                self.assertNotIsInstance(act(), Exception)
        others = {name: self.act(name) for name in WRITERS if name != 'change_method'}
        others['change_method'] = lambda: billing.change_method(self.account, method=billing.PREPAID, by=self.owner)
        self.assertEqual(self.close(), models.DisposalEvent.CLOSED)
        since = timezone.now()
        for name, act in others.items():
            with self.subTest(after_the_close=name), self.assertRaises(billing.ActRefused) as refused:
                act()
            self.assertEqual(refused.exception.code, 'closed')
        self.assertEqual(self.written(since), [])

    def against_a_decision(self, act, enc):
        """``act`` held right after its practice lock (the FOR NO KEY UPDATE read of closed_at), and a member's decision
        on ``enc`` begun beside it (decisions._locked: the encounter and the practice FOR UPDATE, in that order): the
        decision waits, and once the act goes on both finish - neither is aborted for a deadlock."""
        held = Held(lambda flat: (flat.startswith('SELECT "studio_workspace"."id", "studio_workspace"."closed_at"')
                                  and flat.endswith('FOR NO KEY UPDATE')), before=False)
        out = {}
        writer = started(out, 'act', act, held)
        reached = held.reached.wait(20)
        if not reached:
            held.release.set()
            writer.join(60)
        self.assertTrue(reached, 'the writer took no lock on the practice')
        membership = models.Membership.objects.get(user=self.reviewer, workspace=self.ws)
        decider = started(out, 'decide', lambda: decisions.record(
            enc, self.reviewer, membership, round_number=1, line='L1', code='45385', action=decisions.REJECT,
            note='Synthetic reject').action)
        waits = lock_waits(decider)
        held.release.set()
        writer.join(60)
        decider.join(60)
        close_old_connections()
        report = {'act': repr(out.get('act'))[:100], 'decide': repr(out.get('decide'))[:100], 'waits': waits}
        self.assertTrue(waits, report)
        self.assertNotIsInstance(out.get('act'), Exception, report)
        self.assertEqual(out.get('decide'), decisions.REJECT, report)

    def test_a_refund_holding_the_practices_row_never_deadlocks_a_decision_on_the_refunded_document(self):
        # the refund's commit takes its document's KEY SHARE (the ledger row's and the audit row's encounter keys): it
        # locks that encounter before the practice, as decisions._locked takes them - the practice first deadlocked
        # every member's decision on the document being refunded (Postgres aborted one of the two)
        enc, charge = self.charged(codes=[r.row('45385', 'ready', line='L1')])
        self.against_a_decision(lambda: billing.refund_document(
            self.account, entry=charge, reason='review_failed', requested_by=REQUESTED, by=self.operator,
            nonce=str(uuid.uuid4())), enc)

    def test_a_bonus_holding_the_practices_row_never_deadlocks_a_decision_on_a_document_of_the_practice(self):
        enc, _charge = self.charged(codes=[r.row('45385', 'ready', line='L1')])
        self.against_a_decision(lambda: billing.give_bonus(
            self.account, amount_cents=800, reason='goodwill', note='', requested_by=REQUESTED, by=self.operator,
            nonce=str(uuid.uuid4())), enc)


# --- a report being made, and its practice's other work (refutation BC-r4-1-0) ----------------------------------------

QUESTION = {'id': 'q1', 'text': 'Which site was biopsied?', 'codes': ['43239'], 'source': 'reader'}


@override_settings(BILLING='enforce')
class ReportRenderTests(TransactionTestCase):
    """Refutation BC-r4-1-0: release 1's UP-4, "a report being made blocks no other work in its practice" -
    studio.exports.create holds the document's row alone (FOR UPDATE OF self) across render_pdf. An act on that very
    document waited on its row while holding the practice's billing account - the restart guard of an answers send,
    or the settle a member's decision queues - so every upload, restart, act and settle of the practice waited for the
    render. A document whose report can be made has its latest round written done: it is charged (or its charge is
    owed), so its restart is never refused and its hold never moves, and a charged document's settle has nothing to
    write - neither takes the account's lock now, the restart of a document written done whose charge row is not yet
    written included (refutation BC-r5-0-1: only charged documents were rendered here). Real threads and connections;
    only exports.render_pdf is replaced, by a stand-in that holds the render open, and nothing in studio.billing,
    studio.decisions or studio.intake is patched."""

    def setUp(self):
        self.ws = f.workspace('Synthetic rendering practice')
        self.owner = f.member(self.ws, role=models.Membership.OWNER)
        self.reviewer = f.member(self.ws)
        self.operator = f.user('synthetic-render-operator')
        self.account = billing.account_for(self.ws, create=True)
        billing.give_bonus(self.account, amount_cents=8000, reason='goodwill', note='', requested_by=REQUESTED,
                           by=self.operator, nonce=str(uuid.uuid4()))

    def upload(self, user=None):
        user = user or self.owner
        return intake.create_encounter(membership=models.Membership.objects.get(user=user, workspace=self.ws),
                                       user=user, title='Synthetic rendering note', text=f.NOTE,
                                       client_key=str(uuid.uuid4()))

    def written_done(self, enc, *, question=False):
        """Round 1 of ``enc`` written done (its job succeeded), as the worker's plain path leaves it - not settled."""
        now = timezone.now()
        codes = [r.row('45385', 'ready', line='L1')]
        if question:
            codes.append(r.row('43239', 'needs_answer', line='L2', question=QUESTION['text']))
        Round.objects.filter(encounter=enc, number=1).update(state=Round.DONE, finished_at=now, codes=codes,
                                                             questions=[QUESTION] if question else [])
        models.Job.objects.filter(encounter=enc).update(state=models.Job.SUCCEEDED, finished_at=now)
        return Round.objects.get(encounter=enc, number=1)

    def charged(self, *, question=False):
        """A document of the practice, its round 1 written done and charged: (it, its round 1)."""
        enc = self.upload(self.reviewer)
        round_ = self.written_done(enc, question=question)
        billing.settle_soon(enc.pk)
        self.assertEqual(models.LedgerEntry.objects.filter(encounter=enc, kind=billing.DOCUMENT_CHARGE).count(), 1)
        return enc, round_

    @contextlib.contextmanager
    def rendering(self, enc, *, queued=None):
        """A draft report of ``enc`` being made - studio.exports.create in a thread of its own, its render held open
        until the block ends. ``queued(maker)``, when given, runs once the report is started and before its render
        begins (what it waits behind may commit there). Yields the report's outcome dict once the render has begun."""
        begun, finish, out = threading.Event(), threading.Event(), {}

        def held_render(snap, encounter, round_):
            begun.set()
            finish.wait(60)
            return b'%PDF-1.7\n% synthetic held render\n%%EOF\n'
        with mock.patch.object(exports, 'render_pdf', held_render):
            maker = started(out, 'report', lambda: exports.create(enc, self.reviewer, 'draft', 'pdf', round_number=1))
            try:
                if queued is not None:
                    queued(maker)
                self.assertTrue(begun.wait(30), 'the report never reached its render')
                yield out
            finally:
                finish.set()
                maker.join(60)

    def others(self, waiting_settle):
        """The practice's other work, each act in a thread of its own: an upload, the worker's settle of another
        document written done, and an operator's bonus - each takes the practice's account lock."""
        return {'upload': lambda: self.upload().pk, 'settle': lambda: billing.settle_soon(waiting_settle.pk),
                'bonus': lambda: billing.give_bonus(self.account, amount_cents=800, reason='goodwill', note='',
                                                    requested_by=REQUESTED, by=self.operator,
                                                    nonce=str(uuid.uuid4())).pk}

    def finished_while_rendering(self, acts, timeout=10):
        """Start each of ``acts`` and wait for all, at most ``timeout`` seconds, the render still held: (the names
        still running then, their outcomes, their threads)."""
        out = {}
        threads = {name: started(out, name, act) for name, act in acts.items()}
        deadline = time.monotonic() + timeout
        for thread in threads.values():
            thread.join(max(0.0, deadline - time.monotonic()))
        return [name for name, thread in threads.items() if thread.is_alive()], out, threads

    def judge(self, stuck, out, threads, report, waiting_settle, extra):
        for thread in threads.values():
            thread.join(60)
        close_old_connections()
        outcome = {'still running while the report rendered': stuck, **{name: repr(value)[:100] for name, value in
                                                                         {**out, **extra}.items()}}
        self.assertEqual(stuck, [], outcome)
        for name, value in {**out, **extra, 'report': report.get('report')}.items():
            self.assertNotIsInstance(value, Exception, (name, outcome))
        self.assertIsInstance(report.get('report'), models.ExportArtifact, outcome)
        self.assertEqual(models.LedgerEntry.objects.filter(encounter=waiting_settle,
                                                           kind=billing.DOCUMENT_CHARGE).count(), 1)

    def test_answers_on_a_charged_document_being_rendered_leave_the_practices_other_work_free(self):
        # the restart guard of a charged document takes no lock: the answers send waits on the document alone
        enc, round1 = self.charged(question=True)
        waiting_settle = self.upload()
        self.written_done(waiting_settle)  # its settle comes next (the worker's on_commit)
        qid, sent = decisions.question_id(round1, QUESTION), {}

        def answers():  # studio.api.answers' order: the guard around decisions.record_answers
            with billing.restart_guard(enc):
                return decisions.record_answers(enc, self.reviewer, [(qid, 'The sigmoid colon.')]).number
        with self.rendering(enc) as report:
            sender = started(sent, 'answers', answers)
            self.assertTrue(lock_waits(sender, timeout=10), 'the answers never waited on the document being rendered')
            stuck, out, threads = self.finished_while_rendering(self.others(waiting_settle))
        sender.join(60)
        self.judge(stuck, out, threads, report, waiting_settle, sent)
        self.assertEqual(sent.get('answers'), 2)  # the answers started round 2, once the report was made
        self.assertEqual(models.LedgerEntry.objects.filter(encounter=enc, kind=billing.DOCUMENT_CHARGE).count(), 1)

    def test_answers_on_a_written_done_uncharged_document_being_rendered_leave_the_practices_other_work_free(self):
        # refutation BC-r5-0-1: the other half of the guard's rule - round 1 written done, its charge row not yet
        # written (its settle failing until the sweep, or billing off at its done write): never refused and its hold
        # never moved, so its restart guard takes no lock either. Only charged documents were rendered here, so a guard
        # that locked every document without a charge row passed every test, and brought UP-4 back for this state
        enc = self.upload(self.reviewer)
        round1 = self.written_done(enc, question=True)
        self.assertFalse(models.LedgerEntry.objects.filter(encounter=enc, kind=billing.DOCUMENT_CHARGE).exists())
        waiting_settle = self.upload()
        self.written_done(waiting_settle)  # its settle comes next (the worker's on_commit)
        qid, sent = decisions.question_id(round1, QUESTION), {}

        def answers():  # studio.api.answers' order: the guard around decisions.record_answers
            with billing.restart_guard(enc):
                return decisions.record_answers(enc, self.reviewer, [(qid, 'The sigmoid colon.')]).number
        with self.rendering(enc) as report:
            sender = started(sent, 'answers', answers)
            self.assertTrue(lock_waits(sender, timeout=10), 'the answers never waited on the document being rendered')
            stuck, out, threads = self.finished_while_rendering(self.others(waiting_settle))
        sender.join(60)
        self.judge(stuck, out, threads, report, waiting_settle, sent)
        self.assertEqual(sent.get('answers'), 2)  # the answers started round 2, once the report was made
        # charged once, by the settle its answers queued after the render: round 1's charge, round 2 free
        self.assertEqual(list(models.LedgerEntry.objects.filter(encounter=enc, kind=billing.DOCUMENT_CHARGE)
                              .values_list('round_number', flat=True)), [1])

    def test_a_decision_on_a_charged_document_then_its_report_leave_the_practices_other_work_free(self):
        # the commonest trigger, no restart at all: a member's decision queues the settle of its (charged) document,
        # which runs after its commit - by then the report waiting behind the decision holds the row and renders
        enc, _round1 = self.charged(question=True)
        waiting_settle = self.upload()
        self.written_done(waiting_settle)
        membership = models.Membership.objects.get(user=self.reviewer, workspace=self.ws)
        holding, go, decided = threading.Event(), threading.Event(), {}

        def decide():  # its commit held until the report waits behind it; its settle then runs in this thread
            with transaction.atomic():
                decision = decisions.record(enc, self.reviewer, membership, round_number=1, line='L1', code='45385',
                                            action=decisions.REJECT, note='Synthetic reject')
                holding.set()
                go.wait(30)
            return decision.action
        decider = started(decided, 'decide', decide)
        self.assertTrue(holding.wait(30), 'the decision never held the document')

        def behind_the_decision(maker):
            self.assertTrue(lock_waits(maker, timeout=10), 'the report never waited behind the decision')
            go.set()
        with self.rendering(enc, queued=behind_the_decision) as report:
            lock_waits(decider, timeout=3)  # the decision's settle, beside the render (it ends, or waits on a lock)
            stuck, out, threads = self.finished_while_rendering(self.others(waiting_settle))
        decider.join(60)
        self.judge(stuck, out, threads, report, waiting_settle, decided)
        self.assertEqual(decided.get('decide'), decisions.REJECT)
        self.assertEqual(models.LedgerEntry.objects.filter(encounter=enc, kind=billing.DOCUMENT_CHARGE).count(), 1)


# --- one key on two practices at once (refutation BC-r4-1-1) ----------------------------------------------------------

ANOTHER_ACT = 'That key names another act.'
LEDGER_INSERT, FUNDS_INSERT, AUDIT_INSERT = ('INSERT INTO "studio_ledgerentry"', 'INSERT INTO "studio_fundsrequest"',
                                             'INSERT INTO "studio_auditevent"')


@override_settings(BILLING='enforce')
class CrossPracticeKeyTests(TransactionTestCase):
    """Refutation BC-r4-1-1: a form's nonce (a payment, a bonus, a credit limit) and an owner's funds-request key are
    unique across every practice, but each writer read its key under its own account's lock only - so two acts on two
    practices with one key both read it free, and the second INSERT met the unique index: IntegrityError, a 500, never
    the ValueError("That key names another act.") the contract answers a key of another act with (NEEDS 1.6, C14).
    The key's read and its INSERT are one decision now: a transaction-scoped lock on the key, taken after the
    account's (_key_locked). Each of the six keyed writers (R4-19's two reversals since round 1 of the integration's
    refutation, INT-r1-6-2) in two interleavings, one actor held at the database
    boundary (nothing in studio.billing patched): (A) the first held between its key read and its INSERT while the
    other practice acts; (B) the other practice's row written, its transaction open, while the first acts. One act
    wins, the other is refused with the contract's ValueError, the key names one row, and the losing practice is
    unchanged. Run one after the other the pair already answered ValueError
    (TwoPracticesTests.test_one_owners_funds_request_key_on_another_practice_is_refused_and_writes_nothing)."""

    def setUp(self):
        self.p1 = f.workspace('Synthetic keyed practice one')
        self.p2 = f.workspace('Synthetic keyed practice two')
        self.owner = f.member(self.p1, role=models.Membership.OWNER)  # owns both: one owner's funds-request key
        models.Membership.objects.create(user=self.owner, workspace=self.p2, role=models.Membership.OWNER)
        self.operator = f.user('synthetic-keyed-operator')
        self.a1, self.a2 = billing.account_for(self.p1, create=True), billing.account_for(self.p2, create=True)

    def acts(self):
        """The six keyed writers: {name: (act(account, key), the INSERT its key is checked by)} - the reversals of each
        practice's own payment and bonus among them (round 1 of the integration's refutation, INT-r1-6-2: the reversal
        writer's key lock, CONTRACT P2's, was held by no test)."""
        acts = dict(requested_by=REQUESTED, by=self.operator)
        paid = {account.pk: billing.record_payment(account, amount_cents=4000, paid_by=billing.CHECK,
                                                   reference='SYN-2002', received_on=timezone.now().date(),
                                                   nonce=str(uuid.uuid4()), **acts) for account in (self.a1, self.a2)}
        given = {account.pk: billing.give_bonus(account, amount_cents=1600, reason='goodwill', note='',
                                                nonce=str(uuid.uuid4()), **acts) for account in (self.a1, self.a2)}
        return {
            'give_bonus': (lambda account, key: billing.give_bonus(
                account, amount_cents=1600, reason='goodwill', note='', nonce=key, **acts), LEDGER_INSERT),
            'record_payment': (lambda account, key: billing.record_payment(
                account, amount_cents=4000, paid_by=billing.BANK_TRANSFER, reference='SYN-1001',
                received_on=timezone.now().date(), nonce=key, **acts), LEDGER_INSERT),
            'set_credit_limit': (lambda account, key: billing.set_credit_limit(
                account, limit_cents=4000, reason='practice_asked', nonce=key, **acts), LEDGER_INSERT),
            'request_funds': (lambda account, key: billing.request_funds(
                account, amount_cents=800, by=self.owner, client_key=key), FUNDS_INSERT),
            'reverse_payment': (lambda account, key: billing.reverse_payment(
                account, entry=paid[account.pk], reason='entered_in_error', nonce=key, **acts), LEDGER_INSERT),
            'reverse_bonus': (lambda account, key: billing.reverse_bonus(
                account, entry=given[account.pk], reason='entered_in_error', nonce=key, **acts), LEDGER_INSERT),
        }

    def state(self, account, workspace):
        """What one practice holds: its ledger rows, funds requests, billing audit events, balance and own limit."""
        fresh = models.BillingAccount.objects.get(pk=account.pk)
        return (models.LedgerEntry.objects.filter(account_id=account.pk).count(),
                models.FundsRequest.objects.filter(account_id=account.pk).count(),
                models.AuditEvent.objects.filter(workspace=workspace, event__startswith='billing.').count(),
                billing.figures(fresh).balance_cents, fresh.credit_limit_cents)

    def states(self):
        return {'p1': self.state(self.a1, self.p1), 'p2': self.state(self.a2, self.p2)}

    def keyed(self, name, key):
        """The practices the key's row is on."""
        if name == 'request_funds':
            found = models.FundsRequest.objects.filter(requested_by_id=self.owner.pk, client_key=key)
        else:
            found = models.LedgerEntry.objects.filter(idem_key=f'nonce:{key}')
        return ['p1' if pk == self.a1.pk else 'p2' for pk in found.values_list('account_id', flat=True)]

    def judge(self, name, key, before, out, waits, case):
        close_old_connections()
        report = {'case': case, 'act': name, 'waits': waits, **{practice: repr(out.get(practice))[:120]
                                                                 for practice in ('p1', 'p2')}}
        winners = [practice for practice in ('p1', 'p2') if not isinstance(out.get(practice), Exception)]
        self.assertEqual(len(winners), 1, report)
        loser = 'p2' if winners == ['p1'] else 'p1'
        refused = out.get(loser)
        self.assertEqual((type(refused).__name__, str(refused)), ('ValueError', ANOTHER_ACT), report)
        self.assertEqual(self.keyed(name, key), winners, report)  # the key names one row, the winner's
        self.assertEqual(self.states()[loser], before[loser], report)  # nothing written for the refused act
        return loser

    def test_a_first_act_held_before_its_insert_while_the_other_practice_acts_with_its_key(self):
        for name, (act, insert) in self.acts().items():
            with self.subTest(act=name):
                key, before, out = str(uuid.uuid4()), self.states(), {}
                held = Held(lambda flat, insert=insert: flat.startswith(insert), before=True)
                one = started(out, 'p1', lambda: act(self.a1, key), held)
                reached = held.reached.wait(30)
                if reached:
                    two = started(out, 'p2', lambda: act(self.a2, key))
                    waits = lock_waits(two, timeout=5)  # the other waits for the first's key, or ran to its end
                held.release.set()
                one.join(60)
                self.assertTrue(reached, 'the first act never reached its INSERT')
                two.join(60)
                self.judge(name, key, before, out, waits, 'A')

    def test_the_other_practices_row_written_and_open_while_a_first_act_uses_its_key(self):
        for name, (act, _insert) in self.acts().items():
            with self.subTest(act=name):
                key, before, out = str(uuid.uuid4()), self.states(), {}
                held = Held(lambda flat: flat.startswith(AUDIT_INSERT), before=True)
                two = started(out, 'p2', lambda: act(self.a2, key), held)
                reached = held.reached.wait(30)
                if reached:
                    one = started(out, 'p1', lambda: act(self.a1, key))
                    waits = lock_waits(one, timeout=10)  # the first waits for the other's commit
                held.release.set()
                two.join(60)
                self.assertTrue(reached, "the other practice's act never reached its audit row")
                one.join(60)
                self.assertTrue(waits, 'the first act never waited on the open row')
                self.assertEqual(self.judge(name, key, before, out, waits, 'B'), 'p1')
