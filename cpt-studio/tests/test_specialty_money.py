"""D572 (the build specification 8.5 and 6): the specialty check and money, with studio.billing unchanged. A stop is a
failed round - one $0 row (nocharge:<enc>:1:failed), the hold released, never charged while it waits; "Don't code it"
writes nothing more, through sweeps and a disposal; "Code it" is the guarded Retry - charged exactly once at the price
stored at upload, refused (and nothing recorded) while the bill is overdue or a prepaid document's funds are short; a
busy read then a Retry is charged once; billing off writes no row at all; a closed practice refuses Code it and allows
Don't code it. Each runs with billing off, record and enforce, prepaid and monthly, through the API and the shipped job
path, with the shared fake coder answering every read. Synthetic data only."""
import itertools
import uuid
from datetime import datetime, timezone as dt_timezone
from types import SimpleNamespace
from unittest import mock

from django.conf import settings
from django.db import transaction
from django.test import TestCase, override_settings
from django.utils import timezone

from studio import billing, decisions, disposal, jobs, models, specialty, state
from studio.fable import BUSY
from studio.fable import client as fable_client
from tests.support import coding as f
from tests.support import rounds as r

PLAIN_STATIC = {**settings.STORAGES, 'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}}
Round, Ledger = models.CodingRound, models.LedgerEntry
GI, ORTHO = f.GI, f.ORTHOPEDICS
KNEE = 'right total knee arthroplasty, cemented'
KNEE_NOTE = f'SYNTHETIC OPERATIVE NOTE\nProcedure: {KNEE}.\nPlan: physical therapy.'
GI_NOTE = 'SYNTHETIC PROCEDURE NOTE\nProcedure: colonoscopy to the cecum.\nFindings: none.'
COMBINATIONS = list(itertools.product(('off', 'record', 'enforce'), (billing.PREPAID, billing.MONTHLY)))
_names = itertools.count(1)


def ours():
    return f.succeeded(f.specialty_message('ours', practice=GI))


def other(text=KNEE_NOTE):
    return f.succeeded(f.specialty_message('other', other=ORTHO, quote=KNEE, cite=KNEE, text=text))


def b_other():
    return f.succeeded(f.specialty_message('other', other=ORTHO))


def busy():
    return fable_client.Outcome(state='failed', sent=True, failure_kind=BUSY, http_status=529,
                                error_type='overloaded_error', response_bytes=b'{}', error='overloaded_error (HTTP 529)')


@override_settings(SPECIALTY_CHECK='on', STORAGES=PLAIN_STATIC)
class MoneyCase(r.CustomerCase, TestCase):
    def setUp(self):
        super().setUp()
        self.operator = f.user('synthetic-money-operator')

    def practice(self, method=billing.PREPAID, funds=0):
        """A fresh gastroenterology practice: an owner and a reviewer, and - with billing on - its account under
        ``method``, with ``funds`` given as bonuses."""
        ws = f.workspace(f'Synthetic money practice {next(_names)}', slug=GI)
        made = SimpleNamespace(ws=ws, owner=f.member(ws, role=models.Membership.OWNER), reviewer=f.member(ws),
                               account=None)
        if billing.enabled():
            made.account = billing.account_for(ws, create=True)
            if method == billing.MONTHLY:
                billing.change_method(made.account, method=billing.MONTHLY, by=made.owner)
            while funds:
                amount = max(value for value in billing.BONUS_AMOUNTS if value <= funds)
                billing.give_bonus(made.account, amount_cents=amount, reason='goodwill', note='',
                                   requested_by='Synthetic practice contact', by=self.operator, nonce=str(uuid.uuid4()))
                funds -= amount
        return made

    def upload(self, made, text=KNEE_NOTE):
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client_for(made.reviewer).post('/api/encounters',
                                                           {'text': text, 'synthetic_attestation': 'yes'})
        self.assertEqual(response.status_code, 201, response.content)
        return models.Encounter.objects.get(pk=response.json()['id'])

    def direct_upload(self, made, text=KNEE_NOTE):
        """An upload as studio.intake._create makes one - the check, the document, its billable row, then round 1 -
        with no request (a test that moves the clock keeps sessions out of it)."""
        with self.captureOnCommitCallbacks(execute=True), transaction.atomic():
            membership = models.Membership.objects.get(user=made.reviewer, workspace=made.ws)
            admission = billing.check_upload(membership)
            enc = f.encounter(made.ws, made.reviewer)
            f.paste(enc, made.reviewer, text=text)
            billing.record_billable(enc, admission)
            jobs.start_round(enc, enc.current_revision, Round.UPLOAD, made.reviewer)
        return enc

    def work(self, a, b, c=None):
        self.use(f.FakeCoder(reader=f.succeeded(r.reader_message(r.READER)),
                             checker=f.succeeded(r.checker_message(r.CHECKER)), specialty_text=a, specialty_pages=b,
                             specialty_ref=c))
        with self.captureOnCommitCallbacks(execute=True):
            self.run_next()

    def act(self, enc, what, user):
        with self.captureOnCommitCallbacks(execute=True):
            return self.client_for(user).post(f'/api/encounters/{enc.pk}/{what}', content_type='application/json')

    def ledger(self, enc):
        return [(row.kind, row.amount_cents, row.reason, row.round_number, row.idem_key)
                for row in Ledger.objects.filter(encounter=enc).order_by('created_at', 'id')]

    def sweeps(self, times=3):
        for _ in range(times):
            billing.sweep()

    def held(self, made):
        return billing._held_cents(made.account.pk) if made.account is not None else 0

    def zero_row(self, enc, number=1):
        return ('not_charged', 0, 'failed', number, f'nocharge:{enc.pk}:{number}:failed')

    def charge(self, enc, number):
        return ('document_charge', -settings.DOCUMENT_PRICE_CENTS, '', number, f'charge:{enc.pk}')

    def stopped(self, made):
        enc = self.upload(made)
        self.work(other(), b_other())
        enc.refresh_from_db()
        self.assertEqual(enc.state, state.OTHER_SPECIALTY)
        return enc


class StopMoneyTests(MoneyCase):
    def test_a_stop_writes_one_zero_row_and_releases_the_hold(self):
        for mode, method in COMBINATIONS:
            with override_settings(BILLING=mode), self.subTest(billing=mode, method=method):
                made = self.practice(method)
                enc = self.upload(made)
                if mode != 'off' and method == billing.PREPAID:
                    self.assertEqual(self.held(made), settings.DOCUMENT_PRICE_CENTS)  # held while round 1 is queued
                self.work(other(), b_other())
                self.sweeps()
                self.assertEqual(self.ledger(enc), [] if mode == 'off' else [self.zero_row(enc)])
                self.assertEqual(self.held(made), 0)  # the hold ends at the stop

    def test_not_coded_is_never_charged(self):
        for mode, method in COMBINATIONS:
            with override_settings(BILLING=mode), self.subTest(billing=mode, method=method):
                made = self.practice(method)
                enc = self.stopped(made)
                before = self.ledger(enc)
                self.assertEqual(self.act(enc, 'not-coded', made.owner).status_code, 200)
                self.sweeps()
                self.assertEqual(self.ledger(enc), before)  # nothing more: billing reads no failure kind
                disposal.destroy(disposal.document_scope(enc.pk))
                self.sweeps()
                self.assertEqual(self.ledger(enc), before)
                self.assertEqual(self.held(made), 0)
                self.assertFalse(Ledger.objects.filter(encounter=enc, kind='document_charge').exists())

    def test_code_it_charges_exactly_once(self):
        for mode, method in COMBINATIONS:
            with override_settings(BILLING=mode), self.subTest(billing=mode, method=method):
                made = self.practice(method)
                enc = self.stopped(made)
                self.assertEqual(self.act(enc, 'retry', made.owner).status_code, 201)
                if mode != 'off' and method == billing.PREPAID:
                    self.assertEqual(self.held(made), settings.DOCUMENT_PRICE_CENTS)  # round 2 queued: held again
                self.work(None, None)  # Code it's round is never checked
                self.sweeps()
                expected = [] if mode == 'off' else [self.zero_row(enc), self.charge(enc, 2)]
                self.assertEqual(self.ledger(enc), expected)
                if mode != 'off':
                    self.assertEqual(sum(row[1] for row in self.ledger(enc)), -800)  # -$8.00 in all
                    stored = models.BillableDocument.objects.get(encounter=enc).price_cents
                    self.assertEqual(-self.ledger(enc)[1][1], stored)  # the price stored at upload
                # a later answers round writes nothing more
                question = self.client_for(made.reviewer).get(f'/api/encounters/{enc.pk}').json()['questions'][0]
                with self.captureOnCommitCallbacks(execute=True):
                    answered = self.client_for(made.reviewer).post(
                        f'/api/encounters/{enc.pk}/answers', content_type='application/json',
                        data={'answers': [{'question_id': question['id'], 'text': 'Yes, a separate site.'}]})
                self.assertEqual(answered.status_code, 201, answered.content)
                self.work(None, None)
                self.sweeps()
                self.assertEqual(self.ledger(enc), expected)
                self.assertEqual(self.held(made), 0)

    @override_settings(BILLING='enforce')
    def test_code_it_refused_under_enforce_records_nothing(self):
        # a monthly bill overdue: Code it refused while the bill is unpaid, for a document of either method
        made = self.practice(billing.MONTHLY)
        with mock.patch('django.utils.timezone.now', return_value=datetime(2026, 11, 20, 12, tzinfo=dt_timezone.utc)):
            done = self.direct_upload(made, GI_NOTE)
            self.work(ours(), ours())  # November's bill: $8.00, never paid
            enc = self.direct_upload(made)
            self.work(other(), b_other())
        enc.refresh_from_db()
        self.assertEqual(enc.state, state.OTHER_SPECIALTY)
        with mock.patch('django.utils.timezone.now', return_value=datetime(2026, 12, 30, tzinfo=dt_timezone.utc)):
            self.assertEqual(billing.figures(made.account).paused, billing.BILL_OVERDUE)
            with self.assertRaises(billing.Refused) as refused, billing.restart_guard(enc):
                decisions.retry(enc, made.owner)
        self.assertEqual(refused.exception.message, billing.RESTART_PAUSED)
        self.assertEqual(Round.objects.filter(encounter=enc).count(), 1)
        self.assertFalse(models.AuditEvent.objects.filter(encounter=enc, event='specialty.code_it').exists())
        enc.refresh_from_db()
        self.assertEqual(enc.state, state.OTHER_SPECIALTY)
        self.assertEqual(Ledger.objects.filter(encounter=done, kind='document_charge').count(), 1)
        # a prepaid document whose funds are short once the practice pays as it goes: its own rule's sentence
        short = self.practice(billing.PREPAID)
        stopped = self.stopped(short)  # its hold released at the stop
        second, third = self.upload(short, GI_NOTE), self.upload(short, GI_NOTE)  # the $16 of credit, held
        self.assertEqual(self.held(short), 2 * settings.DOCUMENT_PRICE_CENTS)
        billing.change_method(short.account, method=billing.MONTHLY, by=short.owner)
        response = self.act(stopped, 'retry', short.owner)
        self.assertEqual((response.status_code, response.json()['error']), (409, billing.RESTART_PREPAID_SHORT))
        self.assertEqual(Round.objects.filter(encounter=stopped).count(), 1)
        self.assertFalse(models.AuditEvent.objects.filter(encounter=stopped, event='specialty.code_it').exists())
        stopped.refresh_from_db()
        self.assertEqual(stopped.state, state.OTHER_SPECIALTY)
        self.assertEqual(len({second.pk, third.pk, stopped.pk}), 3)

    def test_billing_off_writes_no_row(self):
        made = self.practice()
        enc = self.stopped(made)
        self.assertEqual(self.act(enc, 'retry', made.owner).status_code, 201)
        self.work(None, None)
        self.sweeps()
        self.assertFalse(Ledger.objects.exists())
        self.assertFalse(models.BillableDocument.objects.exists())
        self.assertEqual(Round.objects.get(encounter=enc, number=2).state, Round.DONE)

    def test_a_busy_read_then_retry_is_charged_once(self):
        for mode, method in COMBINATIONS:
            with override_settings(BILLING=mode), self.subTest(billing=mode, method=method):
                made = self.practice(method)
                enc = self.upload(made, GI_NOTE)
                calls = []

                def pages(request):
                    calls.append(request)
                    return busy() if len(calls) == 1 else ours()
                self.work(ours(), pages)
                self.assertEqual(Round.objects.get(encounter=enc, number=1).failure_kind, BUSY)
                self.assertEqual(self.act(enc, 'retry', made.owner).status_code, 201)
                self.work(ours(), pages)
                self.sweeps()
                self.assertEqual(self.ledger(enc), [] if mode == 'off' else [self.zero_row(enc), self.charge(enc, 2)])
                self.assertEqual(self.held(made), 0)

    def test_five_uploads_two_stopped(self):
        for mode, method in COMBINATIONS:
            with override_settings(BILLING=mode), self.subTest(billing=mode, method=method):
                made = self.practice(method, funds=4000)
                kept, stops = [], []
                for index in range(5):
                    if index in (1, 3):
                        enc = self.upload(made)
                        self.work(other(), b_other())
                        stops.append(enc)
                    else:
                        enc = self.upload(made, GI_NOTE)
                        self.work(ours(), ours())
                        kept.append(enc)
                self.sweeps()
                rows = [row for enc in kept + stops for row in self.ledger(enc)]
                if mode == 'off':
                    self.assertEqual(rows, [])
                else:
                    self.assertEqual(sorted(row[0] for row in rows), ['document_charge'] * 3 + ['not_charged'] * 2)
                    self.assertEqual([self.ledger(enc) for enc in stops], [[self.zero_row(enc)] for enc in stops])
                    self.assertEqual(sum(row[1] for row in rows), -3 * settings.DOCUMENT_PRICE_CENTS)
                self.assertEqual(self.held(made), 0)

    def test_closed_practice(self):
        for mode in ('off', 'record', 'enforce'):
            with override_settings(BILLING=mode), self.subTest(billing=mode):
                made = self.practice()
                enc = self.stopped(made)
                models.Workspace.objects.filter(pk=made.ws.pk).update(closed_at=timezone.now())
                refused = self.act(enc, 'retry', made.owner)
                self.assertEqual((refused.status_code, refused.json()['error']), (409, jobs.CLOSED_MESSAGE))
                chosen = self.act(enc, 'not-coded', made.owner)
                self.assertEqual((chosen.status_code, chosen.json()), (200, {'state': 'not_coded'}))
                self.sweeps()
                self.assertEqual(self.ledger(enc), [] if mode == 'off' else [self.zero_row(enc)])
                self.assertEqual(Round.objects.filter(encounter=enc).count(), 1)
                self.assertEqual(specialty.quote_of(Round.objects.get(encounter=enc)), None)


@override_settings(BILLING='enforce')
class RecordThenOnMoneyTests(MoneyCase):
    """REPAIR-1, MONEY-A (the independent refutation, wf_5b8e71a5-845): a document whose check decided "another
    specialty" in record mode, but whose coding did not finish, was coded and charged $8 once the switch read 'on' - the
    worker parked by the install that turns the check on, a coder failure then any Retry (the review agent's included),
    a member's Stop then Resume. A record-mode decision counts as a pass only while the switch reads 'record': under
    'on' the reads already paid for are decided again and their verdict applied - a stop, nothing sent, never charged,
    and Code it is a person's, charged once. Prepaid, billing enforced; the shared fake coder answers every read."""

    def setUp(self):
        super().setUp()
        patcher = mock.patch.object(jobs, 'REQUEUE_SECONDS', 0)
        patcher.start()
        self.addCleanup(patcher.stop)

    def coder(self, a=None, b=None, *, reader=None):
        return self.use(f.FakeCoder(reader=reader or f.succeeded(r.reader_message(r.READER)),
                                    checker=f.succeeded(r.checker_message(r.CHECKER)), specialty_text=a,
                                    specialty_pages=b))

    def next_job(self, signal=None):
        with self.captureOnCommitCallbacks(execute=True):
            if signal is None:
                return self.run_next()
            with jobs.worker_stop_signal(signal):
                return self.run_next()

    def stopped_from_the_paid_reads(self, made, enc, fake, number):
        self.sweeps()
        enc.refresh_from_db()
        round_ = Round.objects.get(encounter=enc, number=number)
        self.assertEqual(fake.calls, [])  # nothing sent: the record-mode reads reused, no coder
        self.assertEqual((round_.state, round_.failure_kind, round_.specialty_check['mode'], enc.state),
                         (Round.FAILED, state.SPECIALTY_STOP, 'on', state.OTHER_SPECIALTY))
        self.assertFalse(Ledger.objects.filter(encounter=enc, kind='document_charge').exists())  # never charged
        self.assertEqual(sum(row[1] for row in self.ledger(enc)), 0)
        self.assertEqual(self.held(made), 0)  # the hold ends at the stop
        return round_

    def test_the_worker_parked_in_record_mode_never_charges_the_document_the_reads_stopped(self):
        made = self.practice(billing.PREPAID, funds=1600)
        stopping = [False]

        def pages_then_park(request):
            stopping[0] = True  # the install that turns the check on parks the worker while B is in flight
            return b_other()
        with override_settings(SPECIALTY_CHECK='record'):
            enc = self.upload(made)
            self.coder(other(), pages_then_park)
            self.next_job(lambda: stopping[0])
        first = Round.objects.get(encounter=enc, number=1)
        self.assertEqual((first.state, first.specialty_check['mode'], first.specialty_check['outcome']),
                         (Round.QUEUED, 'record', 'other'))
        self.assertEqual(self.held(made), settings.DOCUMENT_PRICE_CENTS)  # still queued: held
        stopping[0] = False
        fake = self.coder()  # the next worker, the switch 'on'
        self.next_job()
        self.stopped_from_the_paid_reads(made, enc, fake, 1)
        self.assertEqual(self.ledger(enc), [self.zero_row(enc)])

    def test_any_retry_of_a_coder_failure_after_a_record_mode_stop_charges_nothing_until_a_person_codes_it(self):
        made = self.practice(billing.PREPAID, funds=1600)
        agent = f.member(made.ws)
        models.User.objects.filter(pk=agent.pk).update(actor_kind=models.User.AGENT, display_name='Reviewbot')
        agent.refresh_from_db()
        with override_settings(SPECIALTY_CHECK='record'):
            enc = self.upload(made)
            self.coder(other(), b_other(), reader=busy())
            self.next_job()
        self.assertEqual(Round.objects.get(encounter=enc, number=1).failure_kind, BUSY)
        self.assertEqual(self.act(enc, 'retry', agent).status_code, 201)  # the review agent's Retry: no person
        fake = self.coder()
        self.next_job()
        self.stopped_from_the_paid_reads(made, enc, fake, 2)
        self.assertEqual(self.ledger(enc), [self.zero_row(enc, 1), self.zero_row(enc, 2)])
        refused = self.act(enc, 'retry', agent)
        self.assertEqual((refused.status_code, refused.json()['error']), (409, jobs.SPECIALTY_PRACTICE_ONLY))
        # a person's Code it: charged exactly once, at the stored price
        self.assertEqual(self.act(enc, 'retry', made.owner).status_code, 201)
        self.work(None, None)
        self.sweeps()
        self.assertEqual(self.ledger(enc), [self.zero_row(enc, 1), self.zero_row(enc, 2), self.charge(enc, 3)])
        self.assertEqual(self.held(made), 0)

    def test_a_member_stop_in_record_mode_then_resume_under_on_charges_nothing(self):
        made = self.practice(billing.PREPAID, funds=1600)
        holder = {}

        def pages_then_member_stop(request):
            jobs.stop_encounter(holder['enc'], made.reviewer)  # the member's Stop while B is read
            return b_other()
        with override_settings(SPECIALTY_CHECK='record'):
            enc = holder['enc'] = self.upload(made)
            self.coder(other(), pages_then_member_stop)
            self.next_job()
        first = Round.objects.get(encounter=enc, number=1)
        self.assertEqual((first.state, first.specialty_check['mode']), (Round.CANCELLED, 'record'))
        self.assertEqual(self.act(enc, 'resume', made.reviewer).status_code, 201)
        fake = self.coder()
        self.next_job()
        self.stopped_from_the_paid_reads(made, enc, fake, 1)
