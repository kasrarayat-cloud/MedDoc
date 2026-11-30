"""Release 4, lane BC: billing's races on the real Postgres test database - each act in its own thread and connection,
released together by a barrier. The account's row lock (taken first by every writer and hook) and each row's unique key
are what keep one row. Synthetic data only."""
from __future__ import annotations

import threading
import uuid

from django.db import OperationalError, close_old_connections, connection, transaction
from django.test import TransactionTestCase, override_settings
from django.utils import timezone

from studio import billing, decisions, intake, models
from tests.support import coding as f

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
