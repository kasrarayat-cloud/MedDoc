"""A Discard while a step of its dictation is under way (dictation.sweeps.discard and keep_runs, dictation.jobs.settle,
dictation.worker, dictation.agents.steps): the dictation, its sound and its words go at once. The send that is out goes on
without it: its answer is not kept, and nothing more is sent. What the send cost and the id of the copy it leaves at the
vendor are recorded under the id of the dictation that was discarded, and then nothing of it is left. Synthetic data only:
the speech service and the agents are fakes, and nothing is sent to anybody."""
from __future__ import annotations

import contextlib
import threading
import time
from datetime import timedelta
from unittest import mock

from django.apps import apps
from django.db import connection, transaction
from django.test import TransactionTestCase
from django.utils import timezone

from dictation import jobs, sweeps, worker
from dictation import models as dm
from dictation.agents import steps
from dictation.speech import fake, pricing
from studio import disposal
from studio import models as house
from tests import dictation_agent_support as a
from tests import dictation_speech_support as speech
from tests import dictation_support as ds
from tests.test_dictation_visit_note import WRONG_DOSE, answered, wrong_dose
from tests.test_dictation_visit_speech import ONE, VisitSpeechCase
from tests.test_dictation_worker import ON

Run, Job, Dictation, Copy = dm.DictationRun, dm.DictationJob, dm.Dictation, dm.VendorCopyDeletion
HEAR, WRITE, CHECK, FIX = steps.STEPS
WORD = speech.CANARY  # typed as the patient of every dictation here, said in it and written in every answer about it
TYPED = {**ds.TYPED, 'patient': WORD}
SWEEPS = sweeps.run  # the sweeps themselves: WorkerCase puts a stand-in in their place
# what holds no row of a dictation's own: the practice's, the trails, and the queue of the copies at the speech service
OTHERS = {'DictationAccess', 'PrintName', 'VendorCopyDeletion', 'AuditEvent', 'SecurityEvent'}


def rows() -> list:
    """(its table, itself as text) of every row of Dictation's tables and of both trails, its bytes as they read."""
    return [(model.__name__, str({name: bytes(value) if isinstance(value, memoryview) else value
                                  for name, value in row.items()}))
            for model in (*apps.get_app_config('dictation').get_models(), house.AuditEvent, house.SecurityEvent)
            for row in model.objects.values()]


def holding() -> set:
    """The tables a word of a dictation stands in."""
    return {table for table, row in rows() if WORD in row}


def left() -> set:
    """The tables that hold a row of a dictation's own."""
    return {table for table, _row in rows()} - OTHERS


@contextlib.contextmanager
def before_statement(number, act):
    """``act`` done before the ``number``-th statement that begins outside a transaction, where another connection's may come
    between. Given: the statements there were, ``act``'s own among them (fewer than ``number``: it was never done)."""
    depth, met = len(connection.savepoint_ids), []

    def seen(execute, sql, params, many, context):
        if len(connection.savepoint_ids) == depth and not sql.startswith(('RELEASE SAVEPOINT', 'ROLLBACK TO')):
            met.append(sql)
            if len(met) == number:
                act()
        return execute(sql, params, many, context)
    with connection.execute_wrapper(seen):
        yield met


class DiscardCase(VisitSpeechCase):
    def setUp(self):
        super().setUp()
        self.answers = []

    def discard(self, made):
        """The doctor's Discard as the page sends it; ``before``: where a word of it stood until then. Pressed inside a send,
        whose stage swallows whatever is raised there: what it was answered is looked at afterwards (taken)."""
        self.before = holding()
        answer = ds.doctor_client(self.user).post(f'/api/dictations/{made.pk}/discard')
        self.answers.append((answer.status_code, answer.json()))

    def taken(self, made):
        self.assertEqual(self.answers, [(200, {'id': str(made.pk), 'discarded': True})])
        self.answers.clear()
        self.assertFalse(Dictation.objects.filter(pk=made.pk).exists())

    def stands_in(self, made, *, held=()):
        """What stands in for ``made``, whose Discard was taken while a send was out: a row of nobody's, its bare runs and the
        job that sends; no word of it anywhere."""
        self.taken(made)
        kept = Dictation.objects.get()  # its state in the word release 6.6 knows it by, whose sweeps take it too
        self.assertEqual((kept.state, kept.client_key, kept.author_id, kept.attested_by_id, kept.typed, kept.template_id,
                          kept.recorded_as), ('held', made.pk, None, None, {}, '', made.recorded_as))
        self.assertEqual((left(), holding()), ({'Dictation', 'DictationJob', 'DictationRun', *held}, set()))
        job = Job.objects.get()
        self.assertEqual((job.dictation_id, job.params, job.requested_by_id), (kept.pk, {}, None))
        for run in Run.objects.all():
            self.assertEqual((run.dictation_id, run.request_body, bytes(run.response_bytes), run.error, run.usage,
                              run.usage_basis, run.job_id, run.requested_by_id, run.reconciled_by, run.reconciliation_note),
                             (kept.pk, {}, b'', '', {}, '', None, None, '', ''))
        return kept

    def gone_after(self, made) -> dict:
        """What the next pass of the sweeps records of ``made``, of which nothing is left after it."""
        self.assertEqual(SWEEPS(timezone.now())['expired'], 1)
        self.assertEqual((left(), holding()), (set(), set()))
        told = house.AuditEvent.objects.get(event='dictation.expired', data__dictation=str(made.pk)).data
        self.assertIs(told['only_its_sends'], True)  # it did not expire: it was discarded before
        return told

    def trail(self, made) -> list:
        return list(house.AuditEvent.objects.filter(data__dictation=str(made.pk)).order_by('created_at', 'pk')
                    .values_list('event', flat=True))


class SpeechTests(DiscardCase):
    """While what was said is being written down."""

    class Killed(BaseException):
        pass

    def visit(self, seconds=6):
        return self.at_finish(speech.noise(seconds), speech.noise(seconds, seed=1), typed=TYPED)[0]

    def test_a_dictation(self):
        made, _job = speech.recorded(self.membership, [speech.pcm(16_000)], store=self.store, typed=TYPED)
        service = fake.FakeTransport(script=fake.script_of_lines([(0, f'The patient is {WORD}.')]), bills=True,
                                     before_send=lambda _request: self.discard(made))
        job = self.work(service)
        kept = self.stands_in(made)
        self.assertEqual((len(service.sent), self.before), (1, {'Dictation'}))
        self.assertEqual((job.dictation, job.state, job.requested_by), (kept, Job.CANCELLED, None))
        run, sent = Run.objects.get(), service.sent[0]['sha256']
        self.assertEqual((run.state, run.cost_units, run.transcription_id, run.request_sha256),
                         (Run.SUCCEEDED, pricing.cost_units(1, pricing.RATES[0]), f'fake{sent[:16]}', sent))
        self.assertEqual(self.trail(made), ['dictation.speech_sending', 'dictation.discarded', 'dictation.speech_finished'])
        told = self.gone_after(made)
        self.assertEqual((told['sends'], told['vendor_copies_queued']),
                         ([['speech', run.started_at.date().isoformat(), run.cost_units, True]], 1))
        copy = Copy.objects.get()
        self.assertEqual((copy.dictation_id, copy.run_id, copy.transcription_id, copy.workspace_id, copy.no_id),
                         (made.pk, run.pk, run.transcription_id, self.workspace.pk, False))

    def test_at_whatever_point_of_the_way(self):
        """Nothing is sent after the press but what was just going out, and nothing fails that would be reported."""
        number, met, sent = 0, [''], []
        while len(met) > number:
            number += 1
            made, _job = speech.recorded(self.membership, [speech.pcm(16_000)], store=self.store, typed=TYPED)
            job, service = worker.claim_next(), fake.FakeTransport(bills=True)

            def pressed():
                self.discard(made)
                sent.append((len(service.sent), Run.objects.filter(state=Run.SENDING).count()))
            with self.subTest(number), mock.patch.object(worker.client, 'engine', return_value=service), \
                    self.assertNoLogs('dictation', 'ERROR'), before_statement(number, pressed) as met:
                worker.run_job(job)
            if len(met) < number:
                break
            self.taken(made)
            before, out = sent.pop()
            self.assertEqual(len(service.sent), min(1, before + out), met[number - 1])
            SWEEPS(timezone.now())
            self.assertEqual((left(), holding()), (set(), set()), met[number - 1])
        self.assertGreater(number, 15, 'the control: that many points there are')
        self.assertEqual((len(service.sent), Dictation.objects.get().state), (1, Dictation.TRANSCRIBED), 'and without a press')

    def test_what_an_operator_wrote_about_an_earlier_send_goes_too(self):
        made = self.visit()
        self.work(speech.InTurn('timeout_after_send', bills=True))
        lost = jobs.reconcile(Run.objects.get().pk, by=ds.OPERATOR, note=f'{WORD}: the history shows no such request.')
        self.again(made, speech.InTurn(ONE, before_send=lambda _request: self.discard(made)))
        self.stands_in(made)
        self.assertEqual(Run.objects.get(pk=lost.pk).reconciled_at, lost.reconciled_at, 'that it was settled stays')
        self.gone_after(made)

    def test_what_an_operator_wrote_when_a_hold_was_released_goes_too(self):
        made = self.visit()
        self.work(speech.InTurn('hold_auth', bills=True))
        jobs.release_holds(Run.ELEVENLABS, by=ds.OPERATOR, note=f'{WORD}: the key was replaced.')
        self.again(made, speech.InTurn('hold_auth', before_send=lambda _request: self.discard(made)))
        self.stands_in(made, held={'DictationHold'})
        self.assertEqual(jobs.standing_holds(Run.ELEVENLABS).count(), 1, 'the first does not stand again')

    def test_what_an_operator_writes_after_the_press_goes_as_soon_as_the_hold_is_released(self):
        """However long an unsigned dictation is kept meanwhile: what stands in for this one waits for nothing else."""
        made = self.visit()
        self.work(speech.InTurn('timeout_after_send', bills=True))
        lost = Run.objects.get()
        self.again(made, speech.InTurn('hold_auth'))
        self.discard(made)
        self.taken(made)
        jobs.reconcile(lost.pk, by=ds.OPERATOR, note=f'{WORD}: the history shows no such request.')
        self.assertEqual(SWEEPS(timezone.now())['skipped_held'], 1)
        jobs.release_holds(Run.ELEVENLABS, by=ds.OPERATOR, note=f'{WORD}: the key was replaced.')
        self.assertEqual(holding(), {'DictationRun', 'DictationHoldRelease'}, 'the control')
        with self.settings(DICTATION_UNSIGNED_KEEP_DAYS=45):
            self.gone_after(made)

    def test_what_an_operator_wrote_about_the_hold_of_another_stays(self):
        other = self.visit()
        self.work(speech.InTurn('hold_auth', bills=True))
        jobs.release_holds(Run.ELEVENLABS, by=ds.OPERATOR, note='The key was replaced.')
        made = self.visit()
        self.work(speech.InTurn('hold_auth', before_send=lambda _request: self.discard(made)))
        self.taken(made)
        self.assertEqual(dm.DictationHoldRelease.objects.get().hold.run.dictation_id, other.pk)

    def test_a_visit_however_the_send_of_its_part_ends(self):
        """No other part is sent, nor that one again. The copy the send may have left is named by its id, and where nobody
        told that, by its run; a hold it set stands until it is released."""
        heard = fake.script_of_lines([(0, f'Good morning {WORD}.')])
        named, unnamed, none = [(False, True)], [(True, False)], []
        for turn, state, copies in (
                (heard, Run.SUCCEEDED, named), ('drift_keeps_id', Run.SUCCEEDED, named),
                ('bad_json', Run.SUCCEEDED, unnamed), ('server_500', Run.FAILED, unnamed),
                ('timeout_after_send', Run.UNKNOWN, unnamed), ('raised_after_send', Run.UNKNOWN, unnamed),
                ('busy', Run.FAILED, none), ('refused_audio', Run.FAILED, none), ('hold_auth', Run.FAILED, none)):
            with self.subTest(getattr(turn, 'name', turn)), mock.patch.object(worker.time, 'sleep') as waited, \
                    self.assertNoLogs('dictation', 'ERROR'):
                made = self.visit()
                service = speech.InTurn(turn, before_send=lambda _request: self.discard(made))
                job, hold = self.work(service), {'DictationHold'} if turn == 'hold_auth' else set()
                self.stands_in(made, held=hold)
                self.assertEqual((len(service.sent), waited.called, job.state, Run.objects.get().state),
                                 (1, False, Job.CANCELLED, state))
                if hold:
                    self.assertEqual(SWEEPS(timezone.now())['skipped_held'], 1)
                    self.assertEqual(jobs.standing_holds(Run.ELEVENLABS).count(), 1, 'the account stays held')
                    jobs.release_holds(Run.ELEVENLABS, by=ds.OPERATOR, note='the key was replaced')
                self.assertEqual(self.gone_after(made)['recorded_as'], 'visit')
                self.assertEqual([(copy.no_id, bool(copy.transcription_id)) for copy in
                                  Copy.objects.filter(dictation_id=made.pk)], copies)

    def test_between_the_reservation_and_the_send_nothing_is_sent(self):
        made, service, mark = self.visit(), speech.InTurn(ONE), jobs.mark_sending

        def discarded_first(run, **more):
            self.discard(made)
            return mark(run, **more)
        with mock.patch.object(jobs, 'mark_sending', side_effect=discarded_first), self.assertNoLogs('dictation', 'ERROR'):
            self.assertIsNone(self.work(service))
        self.taken(made)
        self.assertEqual((service.sent, left(), holding()), ([], set(), set()))

    def test_while_a_busy_service_is_waited_for_it_is_not_asked_again(self):
        made, service = self.visit(), speech.InTurn('busy', bills=True)
        with mock.patch.object(worker.time, 'sleep', side_effect=lambda _seconds: self.discard(made)):
            self.assertIsNone(self.work(service))
        self.taken(made)
        self.assertEqual((len(service.sent), left(), holding()), (1, set(), set()))
        told = house.AuditEvent.objects.get(event='dictation.discarded').data
        self.assertEqual([(what, units, known) for what, _day, units, known in told['sends']], [('speech', 0, True)])

    def test_a_pass_of_the_sweeps_between_the_end_of_the_send_and_of_its_job(self):
        made, settle, counts = self.visit(), jobs.settle, []

        def swept_at_once(run, outcome):
            settled = settle(run, outcome)
            counts.append(SWEEPS(timezone.now())['expired'])
            return settled
        with mock.patch.object(jobs, 'settle', side_effect=swept_at_once), self.assertNoLogs('dictation', 'ERROR'):
            self.assertIsNone(self.work(speech.InTurn(ONE, before_send=lambda _request: self.discard(made))))
        self.taken(made)
        self.assertEqual((counts, left()), ([1], set()))

    def test_however_long_the_send_lasts_it_is_not_taken_for_dead(self):
        made, seen = self.visit(), []

        def an_hour(_request):
            self.discard(made)
            later = timezone.now() + timedelta(hours=1)
            seen.append((worker.mark_stale(now=later), SWEEPS(later)['skipped_in_flight'], Run.objects.get().state))
        self.tick(speech.InTurn(ONE, before_send=an_hour))
        self.assertEqual(seen, [({'jobs': 0, 'orphans': 0}, 1, Run.SENDING)])
        self.stands_in(made)
        self.assertEqual(Run.objects.get().state, Run.SUCCEEDED)

    def test_a_send_whose_worker_died_is_settled_as_unknown_and_named(self):
        made = self.visit()

        def dies(_request):
            self.discard(made)
            raise self.Killed
        with self.assertRaises(self.Killed):
            self.work(speech.InTurn(ONE, before_send=dies, bills=True))
        self.stands_in(made)
        self.assertEqual(worker.mark_stale(startup=True), {'jobs': 1, 'orphans': 0})
        self.assertEqual((Job.objects.get().state, Run.objects.get().state), (Job.UNKNOWN, Run.UNKNOWN))
        worst = pricing.worst_case_units(6, pricing.RATES[0])
        self.assertEqual([record[2:] for record in self.gone_after(made)['sends']], [[worst, False]])
        self.assertEqual(list(Copy.objects.values_list('dictation_id', 'no_id')), [(made.pk, True)])

    def test_nobody_sees_what_stands_in_and_the_practice_is_not_deleted_under_the_send(self):
        made, seen = self.visit(), []

        def looked_for(_request):
            self.discard(made)
            client, kept = ds.doctor_client(self.user), Dictation.objects.get()
            seen.append(([client.get(f'/api/dictations/{pk}').status_code for pk in (made.pk, kept.pk)],
                         client.post(f'/api/dictations/{kept.pk}/discard').status_code,
                         client.get('/api/dictations').json()['dictations'],
                         disposal.open_work(disposal.workspace_scope(self.workspace.pk))))
        self.work(speech.InTurn(ONE, before_send=looked_for))
        self.assertEqual(seen, [([404, 404], 404, [], ['1 dictation job(s) are queued or running.',
                                                       '1 dictation send(s) are reserved or in flight.'])])


class AgentsTests(DiscardCase):
    """While an agent hears, writes, checks or corrects."""
    PATH = (HEAR, WRITE, CHECK, FIX, CHECK)

    def of_a_dictation(self):
        """(one in Auto, what each agent answers): its first note is wrong, so every step runs."""
        named = {**a.NOTE['heard'], 'patient': WORD}
        return (a.confirmed(self.membership, (*a.SAID, f'The patient is {WORD}.'), kind=None, typed=TYPED),
                {HEAR: [a.heard()], WRITE: [{**a.wrong_note(), 'heard': named}], FIX: [a.note(heard=named)],
                 CHECK: [{'findings': [a.WRONG_SIZE]}, a.NOTHING_WRONG]})

    def of_a_visit(self):
        named = {**a.VISIT_NOTE['heard'], 'patient': WORD}
        return (a.talked(self.membership, (*ds.TALK, (2, f'My name is {WORD}.')), kind=None, typed=TYPED),
                {HEAR: [a.heard(ds.VISIT_KIND.id)], WRITE: [{**wrong_dose(), 'heard': named}], FIX: [answered(heard=named)],
                 CHECK: [{'findings': [WRONG_DOSE]}, a.NOTHING_WRONG]})

    def test_whichever_step_it_is_nothing_more_is_sent_and_no_word_stays(self):
        for make in (self.of_a_dictation, self.of_a_visit):
            for number, step in enumerate(self.PATH, 1):
                with self.subTest(make.__name__, number=number, step=step), self.assertNoLogs('dictation', 'ERROR'):
                    made, answers = make()
                    with a.answering(answers) as sender:
                        send = sender.send

                        def discarded_at_its_turn(request):
                            answer = send(request)
                            if len(sender.sent) == number:
                                self.discard(made)
                            return answer
                        sender.send = discarded_at_its_turn
                        ran = a.loop()
                    kept = self.stands_in(made)
                    self.assertIn('DictationRun', self.before, 'the control: the request held its words')
                    self.assertEqual([one for one, _text in sender.sent], list(self.PATH[:number]))
                    self.assertEqual(ran, [*((one, Job.SUCCEEDED) for one in self.PATH[:number - 1]), (step, Job.CANCELLED)])
                    self.assertEqual((Job.objects.get().dictation, Run.objects.count()), (kept, number))
                    costs = list(Run.objects.order_by('created_at').values_list('cost_units', flat=True))
                    self.assertTrue(all(costs), costs)
                    self.assertEqual(self.trail(made)[-2:], ['dictation.discarded', 'dictation.note_finished'])
                    self.assertEqual([(what, units, known) for what, _day, units, known in self.gone_after(made)['sends']],
                                     [('agents', cost, True) for cost in costs])

    def test_while_the_page_reads_it(self):
        """Between any two statements of an answer: the page is told what there was, or that there is no such dictation."""
        made, answers = self.of_a_visit()
        with a.answering(answers):
            a.loop()
        client = ds.doctor_client(self.user)
        for path, least, told in ((f'/api/dictations/{made.pk}', 20, {200, 404}), ('/api/dictations', 5, {200}),
                                  (f'/api/dictations/{made.pk}/words', 5, {200, 404, 409})):  # 409: no talk is there yet
            number, met, came = 0, [''], []
            while len(met) > number:
                number, before = number + 1, transaction.savepoint()
                with self.subTest(path, number=number), \
                        before_statement(number, lambda: sweeps.discard(made, self.user)) as met:
                    came.append(client.get(path).status_code)
                transaction.savepoint_rollback(before)
            self.assertGreater(number, least, 'the control: that many points there are')
            self.assertEqual(came[-1], 200, 'and without a Discard')
            self.assertEqual(set(came), told)

    def test_what_comes_back_after_it_is_not_looked_at(self):
        """A service that was busy is not waited for, and an answer that no step can read is not read."""
        for came in (a.refused(529, 'overloaded_error', kind='busy'), 'no object ends this'):
            with self.subTest(came), mock.patch.object(steps.time, 'sleep') as waited, \
                    self.assertNoLogs('dictation', 'INFO'):
                made, answers = self.of_a_visit()
                with a.answering({**answers, HEAR: [came]}) as sender:
                    send = sender.send

                    def discarded(request):
                        self.discard(made)
                        return send(request)
                    sender.send = discarded
                    self.assertEqual(a.loop(), [(HEAR, Job.CANCELLED)])
                self.assertFalse(waited.called)
                self.stands_in(made)
                self.gone_after(made)

    def test_a_send_whose_outcome_nobody_knows(self):
        made, answers = self.of_a_visit()
        with a.answering({**answers, HEAR: [TimeoutError('synthetic')]}) as sender:
            send = sender.send

            def discarded(request):
                self.discard(made)
                return send(request)
            sender.send = discarded
            with self.assertLogs('dictation.agents.steps', 'ERROR'):  # the sender raised: its type alone is said
                self.assertEqual(a.loop(), [(HEAR, Job.CANCELLED)])
        self.stands_in(made)
        self.assertEqual(Run.objects.get().state, Run.UNKNOWN)
        self.assertIs(self.gone_after(made)['sends'][0][3], False, 'counted at its worst')
        self.assertFalse(Copy.objects.exists(), 'an agent keeps no copy with an id')


def someone_waits_for_me() -> bool:
    """Whether another connection waits for a lock that this one holds."""
    with connection.cursor() as cursor:
        cursor.execute('SELECT EXISTS (SELECT 1 FROM pg_locks WHERE NOT granted AND pg_backend_pid() = '
                       'ANY(pg_blocking_pids(pid)))')
        return cursor.fetchone()[0]


class BothAtOnceTests(TransactionTestCase):
    """A Discard beside whatever else writes of its dictation, each in a transaction of its own, whichever is first: the
    second waits, neither waits for what the other holds, and it comes out as if they had come one after the other."""

    def setUp(self):
        self.enterContext(ON)

    def on_its_way(self, state=Run.SENDING):
        """A dictation whose worker is sending, or has reserved its send."""
        _user, membership = ds.reviewer(ds.practice())
        self.made = ds.dictation(membership, state=Dictation.TRANSCRIBING)
        self.job = Job.objects.create(dictation=self.made, kind=Job.TRANSCRIBE, state=Job.RUNNING, attempts=1,
                                      started_at=timezone.now(), requested_by=self.made.author)
        self.sent = jobs.reserve_run(self.made, Run.TRANSCRIBE, 0, job=self.job, request_body={'words': WORD})
        if state == Run.SENDING:
            self.sent = jobs.mark_sending(self.sent)

    def discard(self):
        return sweeps.discard(self.made, self.made.author)

    def settle(self):
        return jobs.settle(self.sent, jobs.Outcome(state=Run.SUCCEEDED, sent=True, http_status=200, cost_units=7,
                                                   transcription_id='synthBOTH00000000001', response_bytes=WORD.encode()))

    def both(self, first, at, second) -> list:
        """What ``first`` and ``second`` came to (an exception as itself): ``first`` is held after its call of ``at``, a
        module and the name of its function, until ``second``, begun meanwhile, waits for it."""
        module, name = at
        real, came, begun = getattr(module, name), {}, threading.Event()

        def run(key, act):
            try:
                came[key] = act()
            except Exception as exc:  # noqa: BLE001 - what it came to
                came[key] = exc

        def beside():
            begun.wait(30)
            try:
                run('second', second)
            finally:
                connection.close()

        def held(*args, **more):
            answer = real(*args, **more)
            if threading.current_thread() is not other and not begun.is_set():
                begun.set()
                until = time.monotonic() + 30
                while not someone_waits_for_me():
                    self.assertLess(time.monotonic(), until, 'the second never waited for the first')
                    time.sleep(0.01)
            return answer
        other = threading.Thread(target=beside)
        other.start()
        with mock.patch.object(module, name, side_effect=held):
            run('first', first)
            begun.set()
            other.join(60)
        self.assertFalse(other.is_alive(), 'the second came to no end')
        return [came['first'], came['second']]

    def copies(self) -> list:
        return list(Copy.objects.filter(dictation_id=self.made.pk).values_list('transcription_id', 'no_id', 'origin'))

    def test_a_send_that_ends_first_is_recorded_as_ever_and_goes_with_it(self):
        self.on_its_way()
        settled, discarded = self.both(self.settle, (jobs, '_record_hold'), self.discard)
        self.assertEqual((settled.state, settled.dictation_id), (Run.SUCCEEDED, self.made.pk))
        self.assertEqual((discarded['runs_kept'], discarded['vendor_copies_queued'], len(discarded['sends'])), (0, 1, 1))
        self.assertEqual((left(), self.copies()), (set(), [('synthBOTH00000000001', False, Copy.DISCARD)]))

    def test_a_send_that_ends_after_it_leaves_no_word(self):
        self.on_its_way()
        discarded, settled = self.both(self.discard, (sweeps, 'sent_records'), self.settle)
        self.assertEqual((discarded['runs_kept'], discarded['sends']), (1, []))
        kept = Dictation.objects.get()
        self.assertEqual((settled.dictation_id, settled.state, settled.cost_units, bytes(settled.response_bytes)),
                         (kept.pk, Run.SUCCEEDED, 7, b''))
        self.assertEqual((left(), holding(), self.copies()), ({'Dictation', 'DictationJob', 'DictationRun'}, set(), []))
        self.assertEqual(sweeps.run(timezone.now())['expired'], 1)
        self.assertEqual((left(), self.copies()), (set(), [('synthBOTH00000000001', False, Copy.SWEEP)]))

    def test_beside_the_mark_that_begins_the_send(self):
        self.on_its_way(Run.RESERVED)
        discarded, marked = self.both(self.discard, (sweeps, 'sent_records'), lambda: jobs.mark_sending(self.sent))
        self.assertEqual((discarded['runs_kept'], type(marked), left()), (0, jobs.DictationGone, set()))
        self.on_its_way(Run.RESERVED)
        marked, discarded = self.both(lambda: jobs.mark_sending(self.sent, event='dictation.speech_sending'),
                                      (jobs.audit, 'record'), self.discard)
        self.assertEqual((marked.state, discarded['runs_kept']), (Run.SENDING, 1))
        self.assertEqual(Run.objects.get().dictation, Dictation.objects.get(state=Dictation.STAND_IN))

    def test_beside_the_sweep_for_what_a_dead_worker_left(self):
        self.on_its_way()
        discarded, swept = self.both(self.discard, (sweeps, 'sent_records'), lambda: worker.mark_stale(startup=True))
        self.assertEqual((discarded['runs_kept'], swept), (1, {'jobs': 0, 'orphans': 0}))
        self.assertEqual(worker.mark_stale(startup=True), {'jobs': 1, 'orphans': 0}, 'found at the next')
        self.assertEqual((Run.objects.get().state, self.copies()), (Run.UNKNOWN, [('', True, Copy.WORKER)]))
        self.assertEqual(sweeps.run(timezone.now())['expired'], 1)
        self.on_its_way()
        swept, discarded = self.both(lambda: worker.mark_stale(startup=True), (worker, '_settle_in_flight'), self.discard)
        self.assertEqual((swept, discarded['runs_kept'], left()), ({'jobs': 1, 'orphans': 0}, 0, set()))
        self.assertEqual(self.copies(), [('', True, Copy.WORKER)])
