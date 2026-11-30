"""Release 4, lane BC: billing's races on the real Postgres test database - each act in its own thread and connection,
released together by a barrier. The account's row lock (taken first by every writer and hook) and each row's unique key
are what keep one row. Synthetic data only."""
from __future__ import annotations

import os
import threading
import time
import uuid
from unittest import mock

from django.db import OperationalError, close_old_connections, connection, transaction
from django.test import TransactionTestCase, override_settings
from django.utils import timezone

from studio import audit, billing, decisions, disposal, intake, models
from tests.support import coding as f
from tests.support import rounds as r

Round = models.CodingRound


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
        # member's decision on the document being settled deadlock; here it is recorded and nothing raises
        enc = self.upload(self.reviewer)
        now = timezone.now()
        Round.objects.filter(encounter=enc).update(state=Round.DONE, finished_at=now,
                                                   codes=[r.row('45385', 'ready', line='L1')])
        models.Job.objects.filter(encounter=enc).update(state=models.Job.SUCCEEDED, finished_at=now)
        billing.settle_soon(enc.pk)  # charged: from here a settle of it locks and reads, and writes nothing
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
        self.assertEqual((out.get('decide'), out.get('settle')), (decisions.REJECT, {'charged': 0, 'not_charged': 0}))
        self.assertEqual(list(models.CodeDecision.objects.filter(encounter=enc).values_list('action', flat=True)),
                         [decisions.REJECT])
