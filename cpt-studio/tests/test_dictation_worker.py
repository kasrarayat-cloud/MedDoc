"""DS-20 and V1-D-22, Dictation's loop (dictation.worker, dictation.jobs; lane W), with REV5 section 5.1's joint
DS-7/DS-20 cases on the worker's side, D-DB-19's scoped stop, and the send tested twice with FILES_ENCRYPTION pinned off
and on (V1-D-11). Synthetic only: the speech fake and a mock HTTP transport, no vendor call; an injected clock.

Lane F's store (dictation.audio_store) and its sweeps and Discard (dictation.sweeps) are still stubs on this branch: the
in-memory store keeps the store's contract (tests.dictation_speech_support.MemoryStore), a queue row the sweeps would
write is planted as their contract says, and Discard is exercised by its contract's stand-in (contract_discard, below).
The tests that need lane F's real code are written here too and skip, saying so, until it is merged (lane W's AFTER.md
lists them; they must run unskipped at the integration).

Mutations killed here: W-5's worker half, W-6, W-10 (one proof per settle site), W-11, W-12, W-13.
"""
import io
import json
import logging
import signal
import tempfile
import threading
import time
import uuid
from datetime import timedelta
from pathlib import Path
from unittest import mock

import httpx2
from django.core.management import call_command
from django.db import DatabaseError, connection, transaction
from django.test import TestCase, TransactionTestCase, override_settings
from django.utils import timezone

from dictation import audio_store, jobs, sweeps, worker
from dictation import models as dm
from dictation.speech import client, contract, elevenlabs, fake, transport
from studio import file_crypto
from studio import jobs as house_jobs
from studio import models as house
from tests import dictation_speech_support as speech
from tests import dictation_support as ds
from tests.support import coding

Run, Job, Copy = dm.DictationRun, dm.DictationJob, dm.VendorCopyDeletion
LIVE_REF = 'docs/foundation/rulings/synthetic-speech-go.md'
ON = override_settings(DICTATION='on', SYNTHETIC_ONLY=True, SPEECH_AUTHORIZATION_REF=LIVE_REF,
                       DICTATION_CEILING_USD='3', DICTATION_VENDOR_DELETE='hold')


def contract_discard(dictation):
    """lane F's Discard as its contract reads (dictation/sweeps.py's skeleton, V1-D-22): the dictation locked
    (select_for_update), refused - DiscardRefused, answered 409, nothing written - while a speech run of it is reserved
    or sending. This stand-in deletes nothing: it answers whether the real one would have been refused."""
    with transaction.atomic():
        locked = dm.Dictation.objects.select_for_update().get(pk=dictation.pk)
        if Run.objects.filter(dictation=locked, purpose=Run.TRANSCRIBE, state__in=(Run.RESERVED, Run.SENDING)).exists():
            # lane F2's DiscardRefused takes its reason key and gives its sentence, 'Transcribing. You can discard it
            # when this ends.' (the contract's stub took the sentence itself: the join of 2026-12-02)
            raise sweeps.DiscardRefused(sweeps.SENDING)
    return True


def f2_ready(test):
    """Skip ``test`` while lane F's Discard is still the contract's stub (asked of discard, which no test patches: the
    stub raises NotImplementedError at once, and F2's real code refuses a missing dictation some other way)."""
    try:
        with transaction.atomic():
            sweeps.discard(None, None)
            transaction.set_rollback(True)
    except NotImplementedError:
        test.skipTest('lane F (F2) has not merged dictation.sweeps yet: run at the integration (lane W AFTER.md)')
    except Exception:  # noqa: BLE001 - the real Discard refused the probe: F2 is here
        pass


class WorkerCase(TestCase):
    """A practice switched on, a reviewer with a name to print, sealing pinned off, the in-memory store, F2's sweeps
    stubbed to an empty count (a test about the sweeps replaces it)."""

    def setUp(self):
        self.enterContext(ON)
        self.enterContext(speech.sealing('off'))
        self.store = self.enterContext(speech.memory_store())
        self.swept = []
        self.enterContext(mock.patch('dictation.sweeps.run', side_effect=lambda now: self.swept.append(now) or {}))
        self.workspace = ds.practice()
        self.user, self.membership = ds.reviewer(self.workspace)
        self.now = timezone.now()

    def recorded(self, seconds=1, *, membership=None, queue=True):
        frames = int(seconds * 16_000)
        parts = [speech.pcm(min(16_000, frames - start), start=start) for start in range(0, frames, 16_000)]
        return speech.recorded(membership or self.membership, parts, store=self.store, queue=queue)

    def tick(self, transport_, *, now=None, **kwargs):
        with mock.patch.object(client, 'engine', return_value=transport_):
            return worker.tick(now or self.now, engine=transport_, **kwargs)

    def runs(self, dictation):
        return list(Run.objects.filter(dictation=dictation).order_by('created_at'))

    def queue(self, dictation):
        return Job.objects.create(dictation=dictation, kind=Job.TRANSCRIBE, requested_by=self.user)


class SendDisciplineTests(WorkerCase):
    def test_reserved_before_any_send_then_one_send_and_the_transcript_stored(self):
        order = []
        reserve, mark = jobs.reserve_run, jobs.mark_sending

        def reserving(*args, **kwargs):
            run = reserve(*args, **kwargs)
            order.append(('reserved', Run.objects.get(pk=run.pk).state))
            return run

        def marking(run, **kwargs):
            done = mark(run, **kwargs)
            order.append(('marked', Run.objects.get(pk=run.pk).state))
            return done

        def before_send(request):
            run = Run.objects.get(request_sha256=request.sha256)
            order.append(('sending', run.state, run.worst_case_units, len(run.request_body)))
        dictation, job = self.recorded(2)
        sender = fake.FakeTransport(before_send=before_send, script=fake.load_script('colonoscopy_short'))
        with mock.patch.object(jobs, 'reserve_run', side_effect=reserving), \
                mock.patch.object(jobs, 'mark_sending', side_effect=marking):
            self.tick(sender)
        self.assertEqual(order, [('reserved', Run.RESERVED), ('marked', Run.SENDING), ('sending', Run.SENDING, 0, 4)])
        self.assertEqual(len(sender.sent), 1)
        dictation.refresh_from_db()
        job.refresh_from_db()
        self.assertEqual((dictation.state, job.state), (dm.Dictation.TRANSCRIBED, Job.SUCCEEDED))
        run = self.runs(dictation)[0]
        self.assertEqual((run.state, run.transcription_id), (Run.SUCCEEDED, 'fake' + run.request_sha256[:16]))
        version = dm.TranscriptVersion.objects.get(dictation=dictation, kind=dm.TranscriptVersion.MACHINE)
        self.assertEqual(version.text, fake.load_script('colonoscopy_short').text)
        self.assertEqual(version.run_id, run.pk)
        # read(raw) == stored: the run's raw answer, parsed again, is the stored transcript
        again = elevenlabs.transcript(bytes(run.response_bytes), duration_ms=dictation.audio_ms)
        self.assertEqual((again.sha256(), again.stored()['words'], again.stored()['segments']),
                         (version.sha256, version.words, version.segments))
        self.assertEqual(Copy.objects.count(), 0)  # a named id: the sweeps' row comes when our audio goes

    def test_the_wav_is_built_in_index_order_stored_and_its_segments_removed(self):
        dictation, _ = self.recorded(3)
        sender = fake.FakeTransport()
        self.tick(sender)
        dictation.refresh_from_db()
        expected = speech.pcm(16_000) + speech.pcm(16_000, start=16_000) + speech.pcm(16_000, start=32_000)
        self.assertEqual(sender.sent[0]['data'][44:], expected)
        self.assertEqual(self.store.stored(dictation, dictation.wav_name)[44:], expected)
        self.assertEqual((dictation.audio_ms, dictation.wav_size), (3000, 44 + len(expected)))
        segments = dm.AudioSegment.objects.filter(dictation=dictation)
        self.assertTrue(all(segment.removed_at is not None for segment in segments))
        self.assertEqual(len(self.store.removed), 3)

    def test_exactly_one_send_and_a_second_pass_sends_nothing(self):
        dictation, _ = self.recorded()
        sender = fake.FakeTransport()
        self.tick(sender)
        self.queue(dictation)  # a repeated job of an already transcribed dictation
        self.tick(sender)
        self.assertEqual(len(sender.sent), 1)
        self.assertEqual(len(self.runs(dictation)), 1)

    def test_a_succeeded_run_of_the_same_request_is_reused_never_resent(self):
        dictation, _ = self.recorded()
        unreadable = fake.FakeTransport('drift_keeps_id')
        self.tick(unreadable)
        dictation.refresh_from_db()
        self.assertEqual((dictation.state, dictation.failure_kind), (dm.Dictation.FAILED, jobs.UNREADABLE))
        self.queue(dictation)
        self.tick(unreadable)
        self.assertEqual(len(unreadable.sent), 1)  # the paid answer is read again, never paid for again
        self.assertEqual(len(self.runs(dictation)), 1)

    def test_an_unknown_run_blocks_the_next_send_until_reconciled(self):
        dictation, _ = self.recorded()
        lost = fake.FakeTransport('timeout_after_send')
        self.tick(lost)
        first = self.runs(dictation)[0]
        self.assertEqual(first.state, Run.UNKNOWN)
        self.queue(dictation)  # the doctor's Try again
        ok = fake.FakeTransport()
        self.tick(ok)
        dictation.refresh_from_db()
        self.assertEqual(ok.sent, [])
        self.assertEqual((dictation.state, dictation.failure_kind), (dm.Dictation.FAILED, jobs.RECONCILE))
        with self.assertRaises(jobs.Refused):
            jobs.reconcile(first.pk, by='Synthetic Operator', note='too short')  # 9 characters: refused
        self.assertIsNotNone(jobs.reconcile(first.pk, by='Synthetic Operator', note='checked: nothing was billed'))
        self.assertIsNone(jobs.reconcile(first.pk, by='Synthetic Operator', note='a second look at the same run'))
        self.queue(dictation)
        self.tick(ok)
        self.assertEqual(len(ok.sent), 1)
        self.assertEqual([run.state for run in self.runs(dictation)], [Run.UNKNOWN, Run.SUCCEEDED])

    def test_a_speech_hold_stops_speech_only_until_released(self):
        dictation, _ = self.recorded()
        self.tick(fake.FakeTransport('hold_auth'))
        hold = dm.DictationHold.objects.get()
        self.assertEqual((hold.account, hold.reason, hold.http_status), (Run.ELEVENLABS, jobs.AUTH, 401))
        other, _ = self.recorded()
        sender = fake.FakeTransport()
        self.tick(sender)
        other.refresh_from_db()
        self.assertEqual((sender.sent, other.failure_kind), ([], jobs.HOLD))
        note = jobs.reserve_run(ds.dictation(self.membership), Run.WRITE_NOTE, 1000)  # a note send is not held
        self.assertEqual(note.account, Run.ANTHROPIC)
        jobs.release_holds(Run.ELEVENLABS, by='Synthetic Operator', note='the key was replaced and checked')
        self.queue(other)
        self.tick(sender)
        self.assertEqual(len(sender.sent), 1)

    def test_an_unidentified_429_holds_speech_never_busy(self):
        dictation, _ = self.recorded()
        self.tick(fake.FakeTransport('hold_unknown_429'))
        self.assertEqual(dm.DictationHold.objects.get().reason, jobs.QUOTA)
        dictation.refresh_from_db()
        self.assertEqual(dictation.failure_kind, jobs.HOLD)
        busy, _ = self.recorded()
        sender = fake.FakeTransport()
        self.tick(sender)
        self.assertEqual(sender.sent, [])

    def test_a_busy_429_or_503_holds_nothing_and_a_new_run_may_go(self):
        for behaviour in ('busy', 'unavailable_503'):
            with self.subTest(behaviour=behaviour):
                dictation, _ = self.recorded()
                self.tick(fake.FakeTransport(behaviour))
                dictation.refresh_from_db()
                self.assertEqual(dictation.failure_kind, jobs.BUSY)
                self.assertFalse(dm.DictationHold.objects.exists())
                self.queue(dictation)
                sender = fake.FakeTransport()
                self.tick(sender)
                self.assertEqual(len(sender.sent), 1)

    def test_the_length_cap_refuses_and_never_cuts(self):
        for seconds, kind in ((0.05, jobs.DOCUMENT), (3, jobs.TOO_LONG)):
            with self.subTest(seconds=seconds), override_settings(DICTATION_MAX_SECONDS=2):
                dictation, _ = self.recorded(seconds)
                sender = fake.FakeTransport()
                self.tick(sender)
                dictation.refresh_from_db()
                self.assertEqual((sender.sent, dictation.failure_kind), ([], kind))
                self.assertFalse(Run.objects.filter(dictation=dictation).exists())

    def test_stored_audio_that_does_not_match_its_uploads_fails_storage_and_sends_nothing(self):
        dictation, _ = self.recorded(2)
        segment = dm.AudioSegment.objects.filter(dictation=dictation).first()
        dm.AudioSegment.objects.filter(pk=segment.pk).update(size=segment.size + 2)  # the server's count disagrees
        sender = fake.FakeTransport()
        self.tick(sender)
        dictation.refresh_from_db()
        self.assertEqual((sender.sent, dictation.failure_kind), ([], jobs.STORAGE))
        changed, _ = self.recorded()
        key = (str(changed.pk), dm.AudioSegment.objects.get(dictation=changed).stored_name)
        self.store.blobs[key] = self.store.blobs[key][:-2] + b'\x01\x02'  # a stored byte changed
        self.tick(sender)
        changed.refresh_from_db()
        self.assertEqual((sender.sent, changed.failure_kind), ([], jobs.STORAGE))

    def test_a_dictation_gone_before_the_reservation_sends_nothing(self):
        dictation, job = self.recorded()
        sender = fake.FakeTransport()
        with mock.patch.object(jobs, '_locked', side_effect=jobs.DictationGone('gone')):
            self.tick(sender)
        job.refresh_from_db()
        self.assertEqual((sender.sent, job.state), ([], Job.CANCELLED))

    def test_a_closed_practice_starts_nothing(self):
        dictation, job = self.recorded()
        house.Workspace.objects.filter(pk=self.workspace.pk).update(closed_at=self.now)
        sender = fake.FakeTransport()
        self.tick(sender)
        job.refresh_from_db()
        self.assertEqual((sender.sent, job.state), ([], Job.CANCELLED))


class DiscardLockTests(WorkerCase):
    """V1-D-22: a Discard locks the dictation and is refused while a speech run is reserved or sending; step 9 writes
    `sending` under the same lock. The real Discard is lane F's (F2); its contract's stand-in is used here."""

    def test_a_discard_while_sending_is_refused_and_after_the_200_the_run_names_its_copy(self):
        refusals = []

        def before_send(request):
            try:
                contract_discard(dictation)
            except sweeps.DiscardRefused as exc:
                refusals.append(str(exc))
        dictation, _ = self.recorded()
        self.tick(fake.FakeTransport(before_send=before_send))
        self.assertEqual(refusals, ['Transcribing. You can discard it when this ends.'])
        self.assertTrue(contract_discard(dictation))  # after the send: allowed
        run = self.runs(dictation)[0]
        self.assertTrue(run.transcription_id)  # what the real Discard's queue row names (lane F)
        self.assertFalse(Copy.objects.filter(run_id=run.pk).exists())  # and no no_id row stands in its way

    def test_with_lane_fs_discard(self):
        f2_ready(self)
        refusals = []

        def before_send(request):
            with self.assertRaises(sweeps.DiscardRefused):
                sweeps.discard(dictation, self.user)
            refusals.append(True)
        dictation, _ = self.recorded()
        self.tick(fake.FakeTransport(before_send=before_send))
        run = self.runs(dictation)[0]
        sweeps.discard(dm.Dictation.objects.get(pk=dictation.pk), self.user)
        self.assertEqual(refusals, [True])
        self.assertEqual(list(Copy.objects.filter(dictation_id=dictation.pk).values_list('transcription_id', 'no_id')),
                         [(run.transcription_id, False)])

    def test_with_lane_fs_discard_a_queued_job_is_cancelled_and_nothing_is_sent(self):
        f2_ready(self)
        dictation, job = self.recorded()
        sweeps.discard(dictation, self.user)
        sender = fake.FakeTransport()
        self.tick(sender)
        self.assertEqual(sender.sent, [])
        self.assertFalse(dm.Dictation.objects.filter(pk=dictation.pk).exists())


class MarkUnderTheLockTests(TransactionTestCase):
    """W-11: `sending` is written only under the dictation's lock, so a Discard holding the lock always sees the run as
    it was (reserved) and is refused; the mark waits for it."""

    def test_the_mark_waits_for_a_held_lock(self):
        with override_settings(DICTATION='on'):
            workspace = ds.practice()
            _, membership = ds.reviewer(workspace)
            dictation = ds.dictation(membership, state=dm.Dictation.TRANSCRIBING)
            run = jobs.reserve_run(dictation, Run.TRANSCRIBE, 0)
            held, seen, released = threading.Event(), {}, threading.Event()

            def discarder():
                try:
                    with transaction.atomic():
                        dm.Dictation.objects.select_for_update().get(pk=dictation.pk)
                        held.set()
                        time.sleep(1.0)  # the worker tries to mark while the lock is held
                        seen['state'] = Run.objects.get(pk=run.pk).state
                finally:
                    released.set()
                    connection.close()
            other = threading.Thread(target=discarder)
            other.start()
            self.assertTrue(held.wait(10))
            started = time.monotonic()
            jobs.mark_sending(run, sent=False)
            waited = time.monotonic() - started
            other.join(10)
            self.assertEqual(seen['state'], Run.RESERVED)  # never sending while the lock was held
            self.assertGreater(waited, 0.5)
            self.assertEqual(Run.objects.get(pk=run.pk).state, Run.SENDING)

    def test_a_reservation_settled_meanwhile_is_never_marked(self):
        workspace = ds.practice()
        _, membership = ds.reviewer(workspace)
        dictation = ds.dictation(membership, state=dm.Dictation.TRANSCRIBING)
        run = jobs.reserve_run(dictation, Run.TRANSCRIBE, 0)
        Run.objects.filter(pk=run.pk).update(state=Run.NOT_SENT)
        with self.assertRaises(jobs.StageCancelled):
            jobs.mark_sending(run)
        self.assertEqual(Run.objects.get(pk=run.pk).state, Run.NOT_SENT)
        second = jobs.reserve_run(dictation, Run.TRANSCRIBE, 0)
        house.Workspace.objects.filter(pk=workspace.pk).update(closed_at=timezone.now())
        with self.assertRaises(jobs.StageCancelled):
            jobs.mark_sending(second)
        self.assertEqual(Run.objects.get(pk=second.pk).state, Run.NOT_SENT)
        self.assertFalse(house.AuditEvent.objects.filter(event='dictation.speech_sending').exists())


class NoIdRowTests(WorkerCase):
    """V1-D-22's no_id rows: one per speech run that settles unknown, failed on a 5xx but 503, or succeeded with no
    readable transcription id, written by the worker at its settle site (one test per site); none for an answered
    refusal, hold or busy; none for a note run."""

    def settle_with(self, behaviour):
        dictation, _ = self.recorded()
        self.tick(fake.FakeTransport(behaviour))
        dictation.refresh_from_db()
        return dictation, self.runs(dictation)

    def assert_one_no_id(self, dictation, run):
        rows = list(Copy.objects.filter(dictation_id=dictation.pk))
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual((row.no_id, row.transcription_id, row.run_id, row.workspace_id, row.origin, row.account),
                         (True, '', run.pk, self.workspace.pk, Copy.WORKER, Run.ELEVENLABS))
        self.assertEqual(run.transcription_id, '')

    def test_site_1_the_outcome_write_for_each_kind(self):
        rows = (('timeout_after_send', Run.UNKNOWN, jobs.UNKNOWN_KIND), ('lost_after_send', Run.UNKNOWN,
                                                                          jobs.UNKNOWN_KIND),
                ('raised_after_send', Run.UNKNOWN, jobs.UNKNOWN_KIND), ('accepted_202', Run.UNKNOWN, jobs.UNKNOWN_KIND),
                ('gateway_502', Run.UNKNOWN, jobs.UNKNOWN_KIND), ('gateway_504', Run.UNKNOWN, jobs.UNKNOWN_KIND),
                ('redirect_302', Run.UNKNOWN, jobs.UNKNOWN_KIND), ('server_500', Run.FAILED, jobs.FAILED_KIND),
                ('server_501', Run.FAILED, jobs.FAILED_KIND), ('bad_json', Run.SUCCEEDED, jobs.UNREADABLE),
                ('shape_drift', Run.SUCCEEDED, jobs.UNREADABLE), ('too_large', Run.SUCCEEDED, jobs.UNREADABLE))
        for behaviour, state, kind in rows:
            with self.subTest(behaviour=behaviour):
                dictation, runs = self.settle_with(behaviour)  # each case its own dictation and its own rows
                self.assertEqual(len(runs), 1)
                self.assertEqual((runs[0].state, dictation.failure_kind), (state, kind))
                self.assert_one_no_id(dictation, runs[0])

    def test_a_drift_that_keeps_the_id_writes_none_and_stores_the_id(self):
        dictation, runs = self.settle_with('drift_keeps_id')
        self.assertEqual((runs[0].state, dictation.failure_kind), (Run.SUCCEEDED, jobs.UNREADABLE))
        self.assertTrue(jobs.readable_id(runs[0].transcription_id))
        self.assertFalse(Copy.objects.filter(dictation_id=dictation.pk).exists())

    def test_an_answered_refusal_hold_or_busy_writes_none(self):
        for behaviour in ('busy', 'unavailable_503', 'hold_auth', 'hold_payment', 'hold_permission', 'hold_refused',
                          'hold_quota_429', 'hold_unknown_429', 'refused_audio', 'refused_422', 'not_sent'):
            with self.subTest(behaviour=behaviour):
                for hold in jobs.standing_holds(Run.ELEVENLABS):  # the previous case's hold, so this one sends
                    dm.DictationHoldRelease.objects.create(hold=hold, released_by='Synthetic Operator',
                                                           note='released between the cases of this test')
                dictation, runs = self.settle_with(behaviour)
                self.assertEqual(len(runs), 1)
                self.assertFalse(Copy.objects.filter(dictation_id=dictation.pk).exists())

    def test_site_2_an_answer_that_arrived_but_could_not_be_recorded(self):
        for behaviour in ('ok', 'server_500', 'busy'):
            with self.subTest(behaviour=behaviour):
                dictation, _ = self.recorded()
                with mock.patch.object(jobs, '_record_hold', side_effect=DatabaseError('synthetic: the write failed')), \
                        self.assertLogs('dictation.jobs', 'ERROR') as logs:
                    self.tick(fake.FakeTransport(behaviour))
                self.assertTrue(any('could not be recorded' in line for line in logs.output))
                dictation.refresh_from_db()
                run = self.runs(dictation)[0]
                self.assertEqual((run.state, run.error), (Run.UNKNOWN, jobs.UNRECORDED_ERROR))
                self.assertEqual(dictation.failure_kind, jobs.UNKNOWN_KIND)
                self.assert_one_no_id(dictation, run)  # whatever it answered, a copy no row can name may exist

    def test_both_writes_failing_leave_the_run_sending_and_the_doctor_told_unknown(self):
        """The outcome's write and its fallback both fail: the run stays sending for the stale sweep (site 4 then writes
        its no_id row), and the stage ends unknown - the send may have reached the vendor - never "did not finish"."""
        dictation, _ = self.recorded()
        with mock.patch.object(jobs, '_record_hold', side_effect=DatabaseError('synthetic: the write failed')), \
                mock.patch.object(jobs, 'write_no_id', side_effect=DatabaseError('synthetic: the fallback failed')), \
                self.assertLogs('dictation.jobs', 'ERROR') as logs:
            self.tick(fake.FakeTransport('server_500'))
        self.assertTrue(any('could not be settled after its outcome failed to record' in line for line in logs.output))
        run = self.runs(dictation)[0]
        dictation.refresh_from_db()
        self.assertEqual(run.state, Run.SENDING)
        self.assertEqual((dictation.state, dictation.failure_kind), (dm.Dictation.FAILED, jobs.UNKNOWN_KIND))
        Run.objects.filter(pk=run.pk).update(created_at=self.now - timedelta(hours=1))
        self.assertEqual(worker.mark_stale(now=self.now)['orphans'], 1)
        self.assert_one_no_id(dictation, Run.objects.get(pk=run.pk))

    def test_site_2_a_write_that_fails_for_nothing_sent_writes_none(self):
        dictation, _ = self.recorded()
        with mock.patch.object(jobs, '_record_hold', side_effect=DatabaseError('synthetic: the write failed')), \
                self.assertLogs('dictation.jobs', 'ERROR'):
            self.tick(fake.FakeTransport('not_sent'))
        run = self.runs(dictation)[0]
        self.assertEqual(run.state, Run.NOT_SENT)
        self.assertFalse(Copy.objects.filter(dictation_id=dictation.pk).exists())

    def sending_run(self, *, purpose=Run.TRANSCRIBE, job=None, age=timedelta(hours=1)):
        dictation, _ = self.recorded(queue=False)
        run = jobs.reserve_run(dictation, purpose, 0, job=job)
        jobs.mark_sending(run, sent=True)
        Run.objects.filter(pk=run.pk).update(created_at=self.now - age)
        return dictation, Run.objects.get(pk=run.pk)

    def test_site_3_a_dead_jobs_sending_run_settled_by_the_stale_sweep(self):
        dictation, _ = self.recorded(queue=False)
        job = Job.objects.create(dictation=dictation, kind=Job.TRANSCRIBE, state=Job.RUNNING,
                                 started_at=self.now - timedelta(seconds=worker.STALE_JOB_SECONDS + 5))
        run = jobs.reserve_run(dictation, Run.TRANSCRIBE, 0, job=job)
        jobs.mark_sending(run, sent=True)
        reserved_job = Job.objects.create(dictation=ds.dictation(self.membership, state=dm.Dictation.TRANSCRIBING),
                                          kind=Job.TRANSCRIBE, state=Job.RUNNING,
                                          started_at=self.now - timedelta(seconds=worker.STALE_JOB_SECONDS + 5))
        reserved = jobs.reserve_run(reserved_job.dictation, Run.TRANSCRIBE, 0, job=reserved_job)
        counts = worker.mark_stale(now=self.now)
        self.assertEqual(counts['jobs'], 2)
        settled = Run.objects.get(pk=run.pk)
        self.assertEqual((settled.state, settled.error), (Run.UNKNOWN, worker.IN_FLIGHT_SENDING))
        self.assert_one_no_id(dictation, settled)
        self.assertEqual(Run.objects.get(pk=reserved.pk).state, Run.NOT_SENT)
        self.assertFalse(Copy.objects.filter(run_id=reserved.pk).exists())
        job.refresh_from_db()
        dictation.refresh_from_db()
        self.assertEqual((job.state, dictation.state, dictation.failure_kind),
                         (Job.UNKNOWN, dm.Dictation.FAILED, jobs.UNKNOWN_KIND))

    def test_site_3_never_sweeps_a_job_this_process_runs_nor_a_young_one(self):
        dictation, _ = self.recorded(queue=False)
        job = Job.objects.create(dictation=dictation, kind=Job.TRANSCRIBE, state=Job.RUNNING,
                                 started_at=self.now - timedelta(seconds=worker.STALE_JOB_SECONDS + 5))
        young = Job.objects.create(dictation=ds.dictation(self.membership), kind=Job.TRANSCRIBE, state=Job.RUNNING,
                                   started_at=self.now - timedelta(seconds=10))
        with worker._live(job.pk):
            self.assertEqual(worker.mark_stale(now=self.now)['jobs'], 0)
        self.assertEqual(Job.objects.get(pk=young.pk).state, Job.RUNNING)
        self.assertEqual(worker.mark_stale(now=self.now, startup=True)['jobs'], 2)  # the start settles every one

    def test_site_4_an_orphan_sending_run_settled_by_the_stale_sweep(self):
        dictation, run = self.sending_run()
        orphan_reserved_dictation, _ = self.recorded(queue=False)
        reserved = jobs.reserve_run(orphan_reserved_dictation, Run.TRANSCRIBE, 0)
        Run.objects.filter(pk=reserved.pk).update(created_at=self.now - timedelta(hours=1))
        counts = worker.mark_stale(now=self.now)
        self.assertEqual(counts['orphans'], 2)
        settled = Run.objects.get(pk=run.pk)
        self.assertEqual((settled.state, settled.error), (Run.UNKNOWN, worker.ORPHANED_SENDING))
        self.assert_one_no_id(dictation, settled)
        self.assertEqual(Run.objects.get(pk=reserved.pk).state, Run.NOT_SENT)
        self.assertFalse(Copy.objects.filter(run_id=reserved.pk).exists())

    def test_site_4_spares_a_run_whose_job_still_runs_and_a_young_one(self):
        dictation, run = self.sending_run()
        Job.objects.create(dictation=dictation, kind=Job.TRANSCRIBE, state=Job.RUNNING,
                           started_at=run.created_at - timedelta(seconds=1))
        young_dictation, young = self.sending_run(age=timedelta(seconds=5))
        job = Job.objects.get(dictation=dictation)
        with worker._live(job.pk):  # its stage still runs in this process
            self.assertEqual(worker.mark_stale(now=self.now)['orphans'], 0)
        self.assertEqual({Run.objects.get(pk=run.pk).state, Run.objects.get(pk=young.pk).state}, {Run.SENDING})

    def test_a_note_run_never_gets_a_no_id_row(self):
        dictation, run = self.sending_run(purpose=Run.WRITE_NOTE)
        worker.mark_stale(now=self.now)
        self.assertEqual(Run.objects.get(pk=run.pk).state, Run.UNKNOWN)
        self.assertFalse(Copy.objects.exists())
        note = jobs.reserve_run(ds.dictation(self.membership), Run.WRITE_NOTE, 0)
        jobs.mark_sending(note)
        jobs.settle(note, jobs.Outcome(state=jobs.UNKNOWN, sent=True, failure_kind=jobs.UNKNOWN_KIND))
        self.assertFalse(Copy.objects.exists())

    def test_a_reconcile_writes_no_done_row_and_leaves_the_count(self):
        dictation, runs = self.settle_with('timeout_after_send')
        before = list(Copy.objects.values_list('pk', 'no_id'))
        jobs.reconcile(runs[0].pk, by='Synthetic Operator', note='looked at the vendor history: nothing kept')
        self.assertEqual(list(Copy.objects.values_list('pk', 'no_id')), before)
        self.assertFalse(dm.VendorCopyDeletionDone.objects.exists())


class DrainTests(WorkerCase):
    """V1-D-22's drain: deletes only under `delete`, never for a no_id row."""

    def two_rows(self):
        """One dictation with an unknown run (its no_id row), its reconcile, then a run that succeeds with id t2, whose
        named row the sweeps write when our audio goes (planted here as their contract says: lane F's)."""
        dictation, _ = self.recorded()
        self.tick(fake.FakeTransport('timeout_after_send'))
        jobs.reconcile(self.runs(dictation)[0].pk, by='Synthetic Operator', note='checked: nothing was billed')
        self.queue(dictation)
        self.tick(fake.FakeTransport(transcription_id='synthT2000000000000a'))
        second = self.runs(dictation)[1]
        self.assertEqual(second.transcription_id, 'synthT2000000000000a')
        Copy.objects.create(account=Run.ELEVENLABS, transcription_id=second.transcription_id, no_id=False,
                            workspace_id=self.workspace.pk, dictation_id=dictation.pk, run_id=second.pk,
                            origin=Copy.SWEEP)
        return dictation

    def two_row_case(self, value, deletes):
        with override_settings(DICTATION_VENDOR_DELETE=value):
            dictation = self.two_rows()
            rows = list(Copy.objects.filter(dictation_id=dictation.pk).order_by('id')
                        .values_list('no_id', 'transcription_id'))
            self.assertEqual(rows, [(True, ''), (False, 'synthT2000000000000a')])
            sender = fake.FakeTransport()
            self.tick(sender)
            self.assertEqual([item['transcription_id'] for item in sender.deletes], deletes)
            done = dm.VendorCopyDeletionDone.objects.filter(queue__dictation_id=dictation.pk)
            self.assertEqual(list(done.values_list('queue__transcription_id', flat=True)), deletes)
            self.tick(sender)  # a done row is never sent again, and a no_id row never at all
            self.assertEqual(len(sender.deletes), len(deletes))

    def test_the_two_row_case_under_hold(self):
        self.two_row_case('hold', [])

    def test_the_two_row_case_under_delete(self):
        self.two_row_case('delete', ['synthT2000000000000a'])

    @override_settings(DICTATION_VENDOR_DELETE='delete')
    def test_no_delete_is_ever_sent_for_a_no_id_row(self):
        dictation, _ = self.recorded()
        self.tick(fake.FakeTransport('server_500'))
        self.assertEqual(Copy.objects.filter(no_id=True).count(), 1)
        # and a no_id row that (wrongly) carries an id is still never sent: the mark decides, not the id's absence
        Copy.objects.create(account=Run.ELEVENLABS, transcription_id='synthNOID00000000001', no_id=True,
                            workspace_id=self.workspace.pk, dictation_id=dictation.pk, run_id=uuid.uuid4(),
                            origin=Copy.WORKER)
        sender = fake.FakeTransport()
        self.tick(sender)
        self.assertEqual(sender.deletes, [])
        self.assertFalse(dm.VendorCopyDeletionDone.objects.exists())

    @override_settings(DICTATION_VENDOR_DELETE='delete')
    def test_an_answer_that_confirms_nothing_leaves_the_row_and_a_key_that_cannot_delete_ends_the_tick(self):
        dictation, _ = self.recorded(queue=False)
        for index in range(3):
            Copy.objects.create(account=Run.ELEVENLABS, transcription_id=f'synthQUEUE00000000{index:02d}',
                                no_id=False, workspace_id=self.workspace.pk, dictation_id=dictation.pk,
                                run_id=uuid.uuid4(), origin=Copy.SWEEP)
        for status, sent in ((500, 3), (403, 1), (429, 3)):
            with self.subTest(status=status):
                sender = fake.FakeTransport(delete_status=status)
                self.tick(sender)
                self.assertEqual(len(sender.deletes), sent)
                self.assertFalse(dm.VendorCopyDeletionDone.objects.exists())
        sender = fake.FakeTransport(delete_status=404)
        self.tick(sender)
        self.assertEqual(dm.VendorCopyDeletionDone.objects.count(), 3)
        self.assertEqual(house.SecurityEvent.objects.filter(event='dictation.vendor_copy_deleted').count(), 3)

    @override_settings(DICTATION_VENDOR_DELETE='delete')
    def test_the_drain_sends_through_the_live_transport_to_the_one_delete_path(self):
        dictation, _ = self.recorded(queue=False)
        Copy.objects.create(account=Run.ELEVENLABS, transcription_id='synthLIVE00000000001', no_id=False,
                            workspace_id=self.workspace.pk, dictation_id=dictation.pk, run_id=uuid.uuid4(),
                            origin=Copy.SWEEP)
        seen = []

        def handler(request):
            seen.append((request.method, str(request.url)))
            return httpx2.Response(200)
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            path = f'{folder}/speech.env'
            with open(path, 'w') as out:
                out.write('ELEVENLABS_API_KEY=sk_canary_drain_test_key\n')
            sender = transport.LiveTransport(credentials_file=path, http_transport=httpx2.MockTransport(handler))
            counts = worker.drain_vendor_copies(sender)
        self.assertEqual(seen, [('DELETE', 'https://api.elevenlabs.io/v1/speech-to-text/transcripts/'
                                           'synthLIVE00000000001')])
        self.assertEqual(counts, {'mode': 'delete', 'sent': 1, 'done': 1})

    def test_under_hold_nothing_is_sent_even_with_rows_waiting(self):
        dictation, _ = self.recorded(queue=False)
        Copy.objects.create(account=Run.ELEVENLABS, transcription_id='synthHOLD00000000001', no_id=False,
                            workspace_id=self.workspace.pk, dictation_id=dictation.pk, run_id=uuid.uuid4(),
                            origin=Copy.SWEEP)
        sender = fake.FakeTransport()
        self.assertEqual(worker.drain_vendor_copies(sender), {'mode': 'hold', 'sent': 0, 'done': 0})
        self.assertEqual(sender.deletes, [])

    def test_with_lane_fs_sweep_the_named_row_comes_when_our_audio_goes(self):
        f2_ready(self)
        self.skipTest('written at the integration with lane F\'s sweeps (lane W AFTER.md): the signed chain and the '
                      '30-day clock are F2\'s fixtures')


class SwitchAndClaimTests(WorkerCase):
    def test_with_the_switch_off_the_loop_sweeps_and_claims_nothing(self):
        dictation, job = self.recorded()
        sender = fake.FakeTransport()
        with override_settings(DICTATION='off'):
            self.tick(sender)
        self.assertEqual(len(self.swept), 1)  # the sweeps ran whatever the switch says
        job.refresh_from_db()
        self.assertEqual((job.state, sender.sent), (Job.QUEUED, []))
        self.tick(sender)  # switched on again: the queued job runs
        self.assertEqual(len(sender.sent), 1)

    def test_only_a_job_whose_author_passes_on_for_is_claimed(self):
        cases = {}
        off_practice = ds.practice(on=False)
        _, off_member = ds.reviewer(off_practice)
        cases['practice off'] = self.recorded(membership=off_member)[1]
        _, inactive = ds.reviewer(self.workspace)
        cases['membership inactive'] = self.recorded(membership=inactive)[1]
        house.Membership.objects.filter(pk=inactive.pk).update(active=False)
        _, agent = ds.agent(self.workspace)
        cases['an automated agent'] = self.recorded(membership=agent)[1]
        sender = fake.FakeTransport()
        self.tick(sender)
        for label, job in cases.items():
            with self.subTest(label):
                job.refresh_from_db()
                self.assertEqual(job.state, Job.QUEUED)
        self.assertEqual(sender.sent, [])
        with override_settings(SYNTHETIC_ONLY=False):  # V1-D-23: dark while owed work remains
            _, job = self.recorded()
            self.tick(sender)
            job.refresh_from_db()
            self.assertEqual((job.state, sender.sent), (Job.QUEUED, []))

    def test_a_coding_thread_never_claims_a_dictation_job_nor_a_dictation_thread_a_coding_job(self):
        dictation, dictation_job = self.recorded(queue=True)
        encounter = coding.encounter(self.workspace, self.user, title='Synthetic coding note')
        round_ = house_jobs.start_round(encounter, coding.paste(encounter, self.user), house.CodingRound.UPLOAD,
                                        self.user)
        coding_job = house.Job.objects.get(encounter=encounter)
        claimed = worker.claim_next(self.now)
        self.assertIsInstance(claimed, dm.DictationJob)
        self.assertEqual(claimed.pk, dictation_job.pk)
        self.assertIsNone(worker.claim_next(self.now))
        coder_claim = house_jobs.claim_next()
        self.assertIsInstance(coder_claim, house.Job)
        self.assertEqual(coder_claim.pk, coding_job.pk)
        self.assertIsNone(house_jobs.claim_next())
        self.assertIsNotNone(round_)

    def test_one_job_of_a_dictation_runs_at_a_time(self):
        dictation, first = self.recorded()
        second = self.queue(dictation)
        claimed = worker.claim_next(self.now)
        self.assertEqual(claimed.pk, first.pk)
        self.assertIsNone(worker.claim_next(self.now))
        second.refresh_from_db()
        self.assertEqual(second.state, Job.QUEUED)


class TickTests(WorkerCase):
    def test_a_tick_that_raises_is_logged_and_the_next_runs(self):
        calls = []

        def failing_then_fine(now):
            calls.append(now)
            if len(calls) == 1:
                raise DatabaseError('synthetic: the sweep failed')
            return {}
        dictation, job = self.recorded()
        sender = fake.FakeTransport()
        with mock.patch('dictation.sweeps.run', side_effect=failing_then_fine), \
                self.assertLogs('dictation.worker', 'ERROR') as logs:
            self.tick(sender)
            self.tick(sender, now=self.now + timedelta(seconds=30))
        self.assertEqual(len(calls), 2)
        self.assertTrue(any('the dictation sweeps step failed; the next tick runs it again' in line
                            for line in logs.output))
        self.assertEqual(len(sender.sent), 1)  # the failed step stopped nothing else of the tick
        self.assertNotIn(speech.CANARY, '\n'.join(logs.output))

    def test_the_drain_runs_with_its_engine_and_the_stale_sweep_every_tick(self):
        with mock.patch.object(worker, 'mark_stale', return_value={'jobs': 0, 'orphans': 0}) as stale, \
                mock.patch.object(worker, 'drain_vendor_copies', return_value={'mode': 'hold'}) as drain:
            counts = self.tick(fake.FakeTransport(), claims=False)
        # the waiting hand-offs (FAIL-1 of the review repair: none here) run between the stale sweep and the drain; then
        # (D622) the end of every check no thread took up within its bound (none here); then (lane B's B6l, the owner's
        # D894 (ii)) a table check lost with its job queued once more (none here)
        self.assertEqual(counts, {'sweeps': {}, 'stale': {'jobs': 0, 'orphans': 0},
                                  'handoffs': {'handed_off': 0, 'waiting': 0, 'closed': 0, 'refused': 0},
                                  'checks': 0, 'lost_checks': 0, 'drain': {'mode': 'hold'}})
        stale.assert_called_once()
        drain.assert_called_once()


class SealedOrNotTests(TestCase):
    """V1-D-11: the transcription's send runs twice, FILES_ENCRYPTION pinned off and on with a test key: the WAV is
    stored sealed while on and the vendor (the fake) always receives the plaintext WAV, starting `RIFF`."""

    def test_the_send_with_sealing_off_and_on(self):
        for switch in ('off', 'on'):
            with self.subTest(switch=switch), ON, speech.sealing(switch), speech.memory_store() as store, \
                    mock.patch('dictation.sweeps.run', return_value={}):
                workspace = ds.practice()
                _, membership = ds.reviewer(workspace)
                dictation, _ = speech.recorded(membership, [speech.pcm(16_000)], store=store)
                segment = dm.AudioSegment.objects.get(dictation=dictation)
                self.assertEqual(file_crypto.is_sealed(store.stored(dictation, segment.stored_name)), switch == 'on')
                sender = fake.FakeTransport()
                with mock.patch.object(client, 'engine', return_value=sender):
                    worker.tick(timezone.now(), engine=sender)
                dictation.refresh_from_db()
                self.assertTrue(sender.sent[0]['data'].startswith(b'RIFF'))
                stored = store.stored(dictation, dictation.wav_name)
                self.assertEqual((file_crypto.is_sealed(stored), stored.startswith(b'RIFF')),
                                 (switch == 'on', switch == 'off'))
                self.assertEqual(dictation.state, dm.Dictation.TRANSCRIBED)

    def test_with_lane_fs_real_store(self):
        try:
            audio_store.store_segment(None, b'')
        except NotImplementedError:
            self.skipTest('lane F has not merged dictation.audio_store yet: run at the integration (lane W AFTER.md)')
        except Exception:  # noqa: BLE001 - the real store refused the probe: it exists
            pass
        for switch in ('off', 'on'):
            with self.subTest(switch=switch), ON, speech.sealing(switch), \
                    mock.patch('dictation.sweeps.run', return_value={}):
                workspace = ds.practice()
                _, membership = ds.reviewer(workspace)
                dictation = ds.dictation(membership, state=dm.Dictation.TRANSCRIBING)
                pcm = speech.pcm(16_000)
                stored = audio_store.store_segment(dictation, pcm)
                dm.AudioSegment.objects.create(dictation=dictation, index=1, client_key=uuid.uuid4(), size=stored.size,
                                               sha256=stored.sha256, stored_name=stored.name)
                Job.objects.create(dictation=dictation, kind=Job.TRANSCRIBE, requested_by=membership.user)
                sender = fake.FakeTransport()
                with mock.patch.object(client, 'engine', return_value=sender):
                    worker.tick(timezone.now(), engine=sender)
                dictation.refresh_from_db()
                self.assertTrue(sender.sent[0]['data'].startswith(b'RIFF'))
                self.assertEqual(sender.sent[0]['data'][44:], pcm)
                self.assertEqual(audio_store.read_wav(dictation, dictation.wav_name, dictation.wav_sha256)[44:], pcm)


class LiveGateThroughTheWorkerTests(WorkerCase):
    """W-14's worker half: with a live engine, the gate refuses and nothing reaches the wire."""

    def test_the_gate_refuses_while_synthetic_only_is_false(self):
        seen = []

        def handler(request):
            seen.append(request)
            return httpx2.Response(200, content=b'{}')
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            path = f'{folder}/speech.env'
            with open(path, 'w') as out:
                out.write('ELEVENLABS_API_KEY=sk_canary_gate_test_key\n')
            sender = transport.LiveTransport(credentials_file=path, http_transport=httpx2.MockTransport(handler))
            for settings_change, label in ((dict(SYNTHETIC_ONLY=False), 'not synthetic-only'),
                                           (dict(SPEECH_AUTHORIZATION_REF=''), 'no speech authority')):
                with self.subTest(label), override_settings(**settings_change), \
                        mock.patch('dictation.access.on_for', return_value=True):
                    dictation, job = self.recorded()
                    self.tick(sender)
                    dictation.refresh_from_db()
                    self.assertEqual((dictation.failure_kind, seen), (jobs.UNAVAILABLE, []))
                    self.assertFalse(Run.objects.filter(dictation=dictation).exists())


class ScopedLivenessTests(TransactionTestCase):
    """D-DB-19: a dictation thread or the loop that dies stops ONLY the dictation loop: its own stop set, a kept log
    line and a SecurityEvent, Dictation's beat left to go stale, the worker's stop untouched and the coding loop going
    on. W-13 is killed here."""

    class Die(BaseException):
        """An exception the dictation loop's own catch cannot catch (it catches Exception)."""

    def coder_running(self, stopping):
        claims = []

        def counted():
            claims.append(1)
            return None
        patches = [mock.patch('studio.jobs.claim_next', side_effect=counted),
                   mock.patch('studio.jobs.remove_stale_work_dirs', return_value=0),
                   mock.patch('studio.jobs._maintain')]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)
        coder = threading.Thread(target=house_jobs.work, args=(stopping.is_set,),
                                 kwargs={'poll_seconds': 0.02, 'threads': 1}, name='cpt-studio-coder-test')
        coder.start()
        self.addCleanup(coder.join, 15)  # cleanups run last-in first-out: the stop below comes first
        self.addCleanup(stopping.set)
        return coder, claims

    def started(self, stopping, **kwargs):
        """worker.start, its threads always stopped and joined at the test's end, whatever an assertion does (a failing
        test never leaves a thread running into the next)."""
        started = worker.start(stopping, **kwargs)

        def stop_all():
            started.stop.set()
            stopping.set()
            for thread in started:
                thread.join(15)
        self.addCleanup(stop_all)
        return started

    def stop_and_check(self, stopping, coder, claims, started):
        self.assertTrue(started.stop.wait(15), 'the dictation loop never stopped')
        for thread in started:
            thread.join(15)
            self.assertFalse(thread.is_alive())
        beat = house.WorkerBeat.objects.filter(name=worker.LOOP_BEAT).first()
        beat_at = beat.beat_at if beat else None
        before = len(claims)
        time.sleep(0.6)  # many dictation ticks and coder polls
        self.assertGreater(len(claims), before, 'the coding loop stopped with the dictation loop')
        self.assertFalse(stopping.is_set())
        after = house.WorkerBeat.objects.filter(name=worker.LOOP_BEAT).first()
        self.assertEqual(after.beat_at if after else None, beat_at, 'Dictation\'s beat moved after the loop died')
        if beat_at is not None:
            self.assertFalse(house_jobs.worker_responding(name=worker.LOOP_BEAT,
                                                          now=beat_at + timedelta(seconds=121)))
        stopping.set()
        coder.join(15)
        self.assertFalse(coder.is_alive())
        events = list(house.SecurityEvent.objects.filter(event='dictation.loop_stopped').values_list('data', flat=True))
        self.assertEqual(len(events), 1)
        return events[0]

    def test_a_dead_dictation_thread_stops_only_the_dictation_loop(self):
        stopping = threading.Event()
        coder, claims = self.coder_running(stopping)
        with mock.patch.object(worker, 'claim_next', side_effect=self.Die()), \
                mock.patch('dictation.sweeps.run', return_value={}), \
                self.assertLogs('dictation.worker', 'CRITICAL') as logs:
            started = self.started(stopping, threads=1, tick_seconds=0.05, poll_seconds=0.02, start_delay=0)
            data = self.stop_and_check(stopping, coder, claims, started)
        self.assertEqual(data['where'], 'thread')
        self.assertTrue(any('the dictation loop stopped: its thread died; restart the worker by hand' in line
                            for line in logs.output))

    def test_a_dead_loop_stops_only_the_dictation_loop(self):
        stopping = threading.Event()
        coder, claims = self.coder_running(stopping)
        with mock.patch.object(worker, 'tick', side_effect=self.Die()), \
                self.assertLogs('dictation.worker', 'CRITICAL') as logs:
            started = self.started(stopping, threads=1, tick_seconds=0.05, poll_seconds=0.02, start_delay=0)
            data = self.stop_and_check(stopping, coder, claims, started)
        self.assertEqual(data['where'], 'loop')
        self.assertTrue(any('its loop died' in line for line in logs.output))

    def test_a_tick_that_raises_an_exception_keeps_the_loop_and_its_beat_alive(self):
        stopping, ticks = threading.Event(), []

        def failing(now, **kwargs):
            ticks.append(now)
            raise RuntimeError('synthetic: every tick fails')
        with mock.patch.object(worker, 'tick', side_effect=failing), \
                self.assertLogs('dictation.worker', 'ERROR'):
            started = self.started(stopping, threads=1, tick_seconds=0.05, poll_seconds=0.02, start_delay=0)
            deadline = time.monotonic() + 15
            while len(ticks) < 3 and time.monotonic() < deadline:
                time.sleep(0.05)
            first = house.WorkerBeat.objects.get(name=worker.LOOP_BEAT).beat_at
            time.sleep(0.3)
            later = house.WorkerBeat.objects.get(name=worker.LOOP_BEAT).beat_at
            stopping.set()
            for thread in started:
                thread.join(15)
        self.assertGreaterEqual(len(ticks), 3)
        self.assertGreater(later, first)
        self.assertFalse(started.stop.is_set())
        self.assertFalse(house.SecurityEvent.objects.filter(event='dictation.loop_stopped').exists())


class StartupOrderTests(TransactionTestCase):
    """The dictation threads claim nothing until the loop's first tick has run the startup sweep, which settles every
    running job no thread of this process runs: a job claimed and not yet marked live would otherwise be taken for a
    dead one and settled while its thread runs it."""

    def test_no_job_is_claimed_before_the_startup_sweep_has_run(self):
        events, lock, stopping = [], threading.Lock(), threading.Event()

        def stale(now=None, startup=False):
            with lock:
                events.append(('stale started', startup))
            time.sleep(0.4)  # a slow startup sweep: a claim that does not wait would land inside it
            with lock:
                events.append(('stale ended', startup))
            return {'jobs': 0, 'orphans': 0}

        def claim(now=None):
            with lock:
                events.append(('claim', None))
            return None
        with mock.patch.object(worker, 'mark_stale', side_effect=stale), \
                mock.patch.object(worker, 'claim_next', side_effect=claim), \
                mock.patch('dictation.sweeps.run', return_value={}):
            started = worker.start(stopping, threads=2, tick_seconds=5, poll_seconds=0.02, start_delay=0)
            try:
                deadline = time.monotonic() + 15
                while time.monotonic() < deadline:
                    with lock:
                        if any(kind == 'claim' for kind, _ in events):
                            break
                    time.sleep(0.02)
            finally:
                stopping.set()
                for thread in started:
                    thread.join(15)
        kinds = [kind for kind, _ in events]
        self.assertEqual(events[0], ('stale started', True))
        self.assertIn('claim', kinds)
        self.assertLess(kinds.index('stale ended'), kinds.index('claim'))


class RunWorkerTests(TransactionTestCase):
    """W-12: run_worker starts the dictation loop and joins it whatever the switch says, and its sweeps run while the
    switch is off; --once drains it too."""

    def setUp(self):
        handlers = signal.getsignal(signal.SIGINT), signal.getsignal(signal.SIGTERM)
        self.addCleanup(signal.signal, signal.SIGINT, handlers[0])
        self.addCleanup(signal.signal, signal.SIGTERM, handlers[1])

    @override_settings(DICTATION='off')
    def test_the_loop_starts_and_sweeps_with_the_switch_off_and_claims_nothing(self):
        swept, joined = threading.Event(), {}
        workspace = ds.practice()
        _, membership = ds.reviewer(workspace)
        dictation = ds.dictation(membership, state=dm.Dictation.TRANSCRIBING)
        job = Job.objects.create(dictation=dictation, kind=Job.TRANSCRIBE, requested_by=membership.user)

        def sweep(now):
            swept.set()
            return {}

        def coder_work(should_stop, **kwargs):
            swept.wait(15)  # the coder's loop "runs" until the dictation loop has swept once
        real_start = worker.start

        def recorded_start(stopping, **kwargs):
            started = real_start(stopping, tick_seconds=0.05, poll_seconds=0.02, start_delay=0, **kwargs)
            joined['threads'] = list(started)
            return started
        with mock.patch('dictation.sweeps.run', side_effect=sweep), \
                mock.patch('studio.jobs.work', side_effect=coder_work), \
                mock.patch('studio.jobs.start_heartbeat', return_value=mock.Mock()), \
                mock.patch.object(worker, 'start', side_effect=recorded_start):
            call_command('run_worker', stdout=io.StringIO())
        self.assertTrue(swept.is_set())
        self.assertTrue(joined['threads'])
        self.assertFalse(any(thread.is_alive() for thread in joined['threads']))  # joined by run_worker
        job.refresh_from_db()
        self.assertEqual(job.state, Job.QUEUED)

    @override_settings(DICTATION='on', SYNTHETIC_ONLY=True, DICTATION_VENDOR_DELETE='hold')
    def test_once_drains_dictation_jobs_too(self):
        workspace = ds.practice()
        _, membership = ds.reviewer(workspace)
        with speech.sealing('off'), speech.memory_store() as store:
            dictation, job = speech.recorded(membership, [speech.pcm(16_000)], store=store)
            sender = fake.FakeTransport()
            with mock.patch('dictation.sweeps.run', return_value={}), \
                    mock.patch.object(client, 'engine', return_value=sender), \
                    mock.patch('studio.jobs.start_heartbeat', return_value=mock.Mock()):
                call_command('run_worker', once=True, stdout=io.StringIO())
        job.refresh_from_db()
        self.assertEqual((job.state, len(sender.sent)), (Job.SUCCEEDED, 1))
        self.assertTrue(house.WorkerBeat.objects.filter(name=worker.LOOP_BEAT).exists())


class CommandTests(WorkerCase):
    """dictation_hold and dictation_reconcile (V1-D-10): ruled acts with a reason file and a named person."""

    def reason(self, text):
        import tempfile
        folder = self.enterContext(tempfile.TemporaryDirectory())
        path = f'{folder}/reason.txt'
        with open(path, 'w', encoding='utf-8') as out:
            out.write(text)
        return path

    def test_hold_lists_then_releases_with_a_note_and_a_person(self):
        dictation, _ = self.recorded()
        self.tick(fake.FakeTransport('hold_payment'))
        out = io.StringIO()
        call_command('dictation_hold', '--account', 'elevenlabs', stdout=out)
        self.assertIn('1 standing hold of elevenlabs.', out.getvalue())
        self.assertIn('quota, HTTP 402', out.getvalue())
        self.assertNotIn(speech.CANARY, out.getvalue())
        for argv in (['--release'], ['--release', '--by', 'Synthetic Operator'],
                     ['--release', '--reason-file', self.reason('topped up and checked'), '--by', 'owner'],
                     ['--release', '--reason-file', self.reason('too short'), '--by', 'Synthetic Operator'],
                     ['--reason-file', self.reason('topped up and checked')]):
            with self.subTest(argv=argv):
                from django.core.management.base import CommandError
                with self.assertRaises(CommandError):
                    call_command('dictation_hold', '--account', 'elevenlabs', *argv, stdout=io.StringIO())
                self.assertEqual(jobs.standing_holds('elevenlabs').count(), 1)
        out = io.StringIO()
        call_command('dictation_hold', '--account', 'elevenlabs', '--release', '--reason-file',
                     self.reason('credits topped up and checked'), '--by', 'Synthetic Operator', stdout=out)
        self.assertIn('Released 1 hold of elevenlabs.', out.getvalue())
        self.assertEqual(jobs.standing_holds('elevenlabs').count(), 0)
        release = dm.DictationHoldRelease.objects.get()
        self.assertEqual((release.released_by, release.note), ('Synthetic Operator', 'credits topped up and checked'))
        event = house.SecurityEvent.objects.get(event='dictation.holds_released')
        self.assertEqual((event.actor_label, event.data), ('Synthetic Operator', {'account': 'elevenlabs',
                                                                                  'released': 1}))

    def test_reconcile_settles_an_unknown_run_and_refuses_an_eleven_character_note(self):
        from django.core.management.base import CommandError
        dictation, _ = self.recorded()
        self.tick(fake.FakeTransport('gateway_504'))
        run = self.runs(dictation)[0]
        copies = list(Copy.objects.values_list('pk', flat=True))
        with self.assertRaises(CommandError):
            call_command('dictation_reconcile', '--run-id', str(run.pk), '--reason-file', self.reason('eleven char'),
                         '--by', 'Synthetic Operator', stdout=io.StringIO())
        self.assertIsNone(Run.objects.get(pk=run.pk).reconciled_at)
        for run_id in ('not-a-uuid', str(uuid.uuid4())):
            with self.subTest(run_id=run_id), self.assertRaises(CommandError):
                call_command('dictation_reconcile', '--run-id', run_id, '--reason-file',
                             self.reason('looked at the history: nothing'), '--by', 'Synthetic Operator',
                             stdout=io.StringIO())
        out = io.StringIO()
        call_command('dictation_reconcile', '--run-id', str(run.pk), '--reason-file',
                     self.reason('twelve chars'), '--by', 'Synthetic Operator', stdout=out)
        self.assertIn(f'Reconciled run {run.pk}', out.getvalue())
        settled = Run.objects.get(pk=run.pk)
        self.assertEqual((settled.reconciled_by, settled.reconciliation_note), ('Synthetic Operator', 'twelve chars'))
        self.assertEqual(list(Copy.objects.values_list('pk', flat=True)), copies)  # the no_id row stays
        self.assertFalse(dm.VendorCopyDeletionDone.objects.exists())
        audit = house.AuditEvent.objects.get(event='dictation.reconciled')
        self.assertEqual(audit.data, {'run': str(run.pk), 'dictation': str(dictation.pk), 'purpose': 'transcribe'})
        with self.assertRaises(CommandError):  # once only
            call_command('dictation_reconcile', '--run-id', str(run.pk), '--reason-file',
                         self.reason('a second reconcile of the run'), '--by', 'Synthetic Operator',
                         stdout=io.StringIO())


@override_settings(DICTATION='on')
class SwitchedOffWorkNeverHeadsTheClaimTests(TestCase):
    """The verifier's V2 (round 5's D5FAIL-5 lens; laneINT2/MERGE-MAIN-2.md): the queued work of a practice whose switch
    is off is never a candidate of the claim - read through the switch's one reading, dictation.access.switch_rows - so
    twenty of it, older than anything else, never fill the claim's batch and stall every practice's younger work.
    on_for still decides each claim. Fails first on a9405df8 (laneINT2/merge-main/ff3): the claim answered None."""

    def queue(self, membership, kind, *, ago):
        state = dm.Dictation.REVIEW if kind == dm.DictationJob.CHECK_LINES else dm.Dictation.TRANSCRIBING
        dictation = ds.dictation(membership, state=state)
        job = dm.DictationJob.objects.create(dictation=dictation, kind=kind, state=dm.DictationJob.QUEUED, params={},
                                             requested_by=membership.user)
        dm.DictationJob.objects.filter(pk=job.pk).update(created_at=timezone.now() - timedelta(seconds=ago))
        return job

    def test_twenty_queued_jobs_of_a_switched_off_practice_never_stall_another_practices_younger_work(self):
        for kind in (dm.DictationJob.TRANSCRIBE, dm.DictationJob.CHECK_LINES):
            with self.subTest(kind=kind):
                dm.DictationJob.objects.all().delete()
                off_practice = ds.practice('Synthetic practice switched off')
                _user, off_member = ds.reviewer(off_practice)
                stalled = [self.queue(off_member, kind, ago=3600 - n) for n in range(worker.CLAIM_BATCH)]
                ds.set_access(off_practice, False)  # an operator's act after his doctors queued their work
                on_practice = ds.practice('Synthetic practice switched on')
                _other, on_member = ds.reviewer(on_practice)
                younger = self.queue(on_member, dm.DictationJob.TRANSCRIBE, ago=60)
                claimed = worker.claim_next()
                self.assertIsNotNone(claimed, 'the switched-off practice\'s work stalled the claim')
                self.assertEqual(claimed.pk, younger.pk)
                self.assertEqual(set(dm.DictationJob.objects.filter(pk__in=[job.pk for job in stalled])
                                     .values_list('state', flat=True)), {dm.DictationJob.QUEUED}, 'it stays queued')
                ds.set_access(off_practice, True)  # switched on again: its work is claimed again, oldest first
                again = worker.claim_next()
                self.assertIn(again.pk, [job.pk for job in stalled])

    def test_d640_a_closed_practices_queued_work_is_cancelled_whatever_its_switch_and_its_disposal_is_planned(self):
        """D640 (2), the lead's rule after the merge check (MERGE-LENS-2): a closed practice's queued dictation work is
        always cancelled - V2's switch filter never hides it from the closed-practice rule - so the practice's disposal is
        never blocked by it. A switched-off practice is closed with transcriptions and checks queued: the next claim
        cancels them all and the plan is made. Fails first on c8ded0c2 (laneINT2/d640/ff): they stayed queued and the
        plan was refused."""
        from studio import disposal
        reason = 'Synthetic: the practice ended its contract and chose destruction in writing.'
        practice = ds.practice('Synthetic practice switched off, then closed')
        _user, member = ds.reviewer(practice)
        queued = [self.queue(member, kind, ago=600 - n) for n, kind in enumerate(
            (dm.DictationJob.TRANSCRIBE, dm.DictationJob.TRANSCRIBE, dm.DictationJob.CHECK_LINES))]
        ds.set_access(practice, False)
        disposal.close(practice.pk, by='Synthetic Operator', reason=reason)
        self.assertIsNone(worker.claim_next(), 'nothing of it is claimed')
        self.assertEqual(sorted(dm.DictationJob.objects.filter(pk__in=[job.pk for job in queued])
                                .values_list('state', 'error')),
                         [(dm.DictationJob.CANCELLED, worker.CLOSED_JOB_ERROR)] * 3, 'cancelled at the next claim')
        event = disposal.plan(disposal.workspace_scope(practice.pk), by='Synthetic Operator', reason=reason)
        self.assertEqual(event.stage, 'planned', 'the disposal is planned: no queued work holds it back')


@override_settings(NOTE_MODE='replay')
class AutoPickInTheLoopTests(WorkerCase):
    """Lane B's B2, step A3 (Auto mode: the lead's D777; BUILD-PLAN 4.6, 5.2): Auto's pick read (dictation.note.pick) in
    the dictation loop. Each test names the bad shape it fails on: a pick_type job the loop cannot run ("names no
    dictation stage"), or whose record it drops; a pick job that dies leaving its dictation `writing` for ever (the
    dictation is `writing` throughout its reads: STAGE_STATE); a queued pick behind older transcriptions and note
    writing (the doctor waits at "Writing the note" for one short read) or ahead of a check of a doctor's lines (D622);
    a pick run the stale sweep leaves sending, or a dictation it leaves waiting. And the identity of every other job: a
    write_note or check_lines job's result is what it was. Replayed answers only (NOTE_MODE replay over a folder of this
    test's own); synthetic data only. Fails first on A2's head: the loop names no stage for a pick_type job."""
    TEXTS = ['Colonoscopy for screening, average risk.', 'The colonoscope was advanced to the cecum.']
    QUOTE = 'Colonoscopy for screening'

    def setUp(self):
        super().setUp()
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(override_settings(NOTE_REPLAY_DIR=folder))
        self.folder = Path(folder)

    def auto(self, membership=None):
        """An Auto dictation waiting for its type (`writing`, no type stored), its words confirmed."""
        membership = membership or self.membership
        made = ds.dictation(membership, state=dm.Dictation.WRITING, template_id='', template_version=0)
        dm.Dictation.objects.filter(pk=made.pk).update(template_sha256='', choose_mode=dm.Dictation.AUTO)
        rows = [{'label': f'S{at}', 'text': text} for at, text in enumerate(self.TEXTS, 1)]
        dm.TranscriptVersion.objects.create(dictation=made, kind=dm.TranscriptVersion.DOCTOR, text=' '.join(self.TEXTS),
                                            segments=rows, sha256=ds.sha(' '.join(self.TEXTS)),
                                            created_by=membership.user)
        made.refresh_from_db()
        return made

    def queued(self, dictation, kind, *, ago=0, params=None):
        job = Job.objects.create(dictation=dictation, kind=kind, requested_by=dictation.author, params=params or {})
        Job.objects.filter(pk=job.pk).update(created_at=self.now - timedelta(seconds=ago))
        return Job.objects.get(pk=job.pk)

    def answer(self, dictation, read, first):
        """The replayed answer of read ``read`` of ``dictation``'s type, stored by its request's sha256."""
        from dictation.note import pick, stage
        request, _types = pick.for_pick(dictation, stage.confirmed_transcript(dictation), read)
        text = json.dumps({'first': first, 'second': '', 'quote': self.QUOTE})
        message = {'id': 'msg_synthetic_pick', 'type': 'message', 'role': 'assistant', 'model': 'claude-fable-5-2',
                   'content': [{'type': 'text', 'text': text}], 'stop_reason': 'end_turn', 'stop_sequence': None,
                   'usage': {'input_tokens': 0, 'output_tokens': 0}}
        (self.folder / f'{request.sha256}.json').write_text(json.dumps(message), encoding='utf-8')

    def test_the_loop_runs_both_reads_keeps_each_record_and_then_claims_the_write_they_queued(self):
        from dictation.note import pick
        dictation = self.auto()
        self.answer(dictation, 1, 'gi.colonoscopy')
        self.answer(dictation, 2, 'gi.colonoscopy')
        first = self.queued(dictation, Job.PICK_TYPE)
        claimed = worker.claim_next(self.now)
        self.assertEqual(claimed.pk, first.pk)
        self.assertEqual(worker.run_job(claimed, now=self.now), Job.SUCCEEDED)
        first.refresh_from_db()
        self.assertEqual((first.state, first.error, first.result[pick.OUTCOME], first.result[pick.FIRST]),
                         (Job.SUCCEEDED, '', pick.READ_AGAIN, 'gi.colonoscopy'), 'its record kept as its result')
        second = worker.claim_next(self.now)
        self.assertEqual((second.kind, second.params[pick.READ]), (Job.PICK_TYPE, 2))
        self.assertEqual(worker.run_job(second, now=self.now), Job.SUCCEEDED)
        second.refresh_from_db()
        self.assertEqual(second.result[pick.OUTCOME], pick.PICKED)
        dictation.refresh_from_db()
        self.assertEqual((dictation.state, dictation.template_id, dictation.template_version),
                         (dm.Dictation.WRITING, 'gi.colonoscopy', 2))
        write = worker.claim_next(self.now)
        self.assertEqual((write.kind, write.params), (Job.WRITE_NOTE, {'template_id': 'gi.colonoscopy',
                                                                        'template_version': 2}))
        self.assertEqual(list(Run.objects.filter(dictation=dictation).values_list('purpose', 'state', 'sent')),
                         [(Run.PICK_TYPE, Run.SUCCEEDED, False)] * 2, 'replayed: nothing sent, nothing billed')

    def test_a_pick_job_that_ends_unexpectedly_fails_its_dictation_never_leaves_it_writing(self):
        self.assertEqual(worker.STAGE_STATE[Job.PICK_TYPE], dm.Dictation.WRITING)
        dictation = self.auto()
        job = self.queued(dictation, Job.PICK_TYPE)
        claimed = worker.claim_next(self.now)
        with mock.patch('dictation.note.pick.pick_type', side_effect=RuntimeError('synthetic: the read broke')), \
                self.assertLogs('dictation.worker', 'ERROR'):
            self.assertEqual(worker.run_job(claimed, now=self.now), Job.FAILED)
        job.refresh_from_db()
        dictation.refresh_from_db()
        self.assertEqual((job.state, job.error), (Job.FAILED, worker.UNEXPECTED_ERROR.format(kind=Job.PICK_TYPE)))
        self.assertEqual((dictation.state, dictation.failure_kind), (dm.Dictation.FAILED, jobs.FAILED_KIND))

    def test_a_queued_pick_is_claimed_after_a_check_of_lines_and_ahead_of_older_work(self):
        _user, other = ds.reviewer(self.workspace, name_to_print='Dr Other Synthetic')
        transcribe = self.queued(ds.dictation(other, state=dm.Dictation.TRANSCRIBING), Job.TRANSCRIBE, ago=900)
        write = self.queued(ds.dictation(other, state=dm.Dictation.WRITING), Job.WRITE_NOTE, ago=600)
        picked = self.queued(self.auto(), Job.PICK_TYPE, ago=60)  # older than the check: the check still comes first
        check = self.queued(ds.dictation(other, state=dm.Dictation.REVIEW), Job.CHECK_LINES, ago=30)
        self.assertEqual([worker.claim_next(self.now).pk for _ in range(4)],
                         [check.pk, picked.pk, transcribe.pk, write.pk])
        # the control: with no pick queued the claim is as it was - a check first, then oldest first
        Job.objects.all().delete()
        transcribe = self.queued(ds.dictation(other, state=dm.Dictation.TRANSCRIBING), Job.TRANSCRIBE, ago=900)
        write = self.queued(ds.dictation(other, state=dm.Dictation.WRITING), Job.WRITE_NOTE, ago=600)
        check = self.queued(ds.dictation(other, state=dm.Dictation.REVIEW), Job.CHECK_LINES, ago=30)
        self.assertEqual([worker.claim_next(self.now).pk for _ in range(3)], [check.pk, transcribe.pk, write.pk])

    def test_the_stale_sweep_settles_a_pick_run_as_a_note_run_and_fails_its_dictation(self):
        started = self.now - timedelta(seconds=worker.STALE_JOB_SECONDS + 5)
        settled = {}
        for name, state in (('sending', Run.SENDING), ('reserved', Run.RESERVED)):
            dictation = self.auto()
            job = Job.objects.create(dictation=dictation, kind=Job.PICK_TYPE, state=Job.RUNNING, started_at=started,
                                     requested_by=self.user)
            run = jobs.reserve_run(dictation, Run.PICK_TYPE, 0, job=job)
            if state == Run.SENDING:
                jobs.mark_sending(run, sent=True)
            settled[name] = (dictation, job, run)
        self.assertEqual(worker.mark_stale(now=self.now)['jobs'], 2)
        expected = {'sending': (Run.UNKNOWN, worker.IN_FLIGHT_SENDING, Job.UNKNOWN, jobs.UNKNOWN_KIND),
                    'reserved': (Run.NOT_SENT, worker.IN_FLIGHT_RESERVED, Job.FAILED, jobs.FAILED_KIND)}
        for name, (dictation, job, run) in settled.items():
            with self.subTest(run=name):
                run.refresh_from_db()
                job.refresh_from_db()
                dictation.refresh_from_db()
                self.assertEqual((run.state, run.error, job.state, dictation.state, dictation.failure_kind),
                                 (expected[name][0], expected[name][1], expected[name][2], dm.Dictation.FAILED,
                                  expected[name][3]))
        self.assertFalse(Copy.objects.exists(), 'a pick run, a note send, is never a speech copy')

    def test_a_write_note_or_check_jobs_result_is_as_it_was(self):
        """The identity of the loop's other jobs: their stages' outcomes are recorded as before - the job's state and
        error, and no result - whatever a pick's record does."""
        from dictation.note import linecheck, stage
        for kind, target in ((Job.WRITE_NOTE, 'dictation.note.stage.write_note'),
                             (Job.CHECK_LINES, 'dictation.note.linecheck.check_lines')):
            with self.subTest(kind=kind):
                dictation = ds.dictation(self.membership, state=dm.Dictation.WRITING)
                job = self.queued(dictation, kind)
                Job.objects.filter(pk=job.pk).update(state=Job.RUNNING, started_at=self.now)
                job.refresh_from_db()
                outcome = stage.NoteOutcome(state=Job.SUCCEEDED, run_id='synthetic-run', draft_id=7)
                with mock.patch(target, return_value=outcome):
                    self.assertEqual(worker.run_job(job, now=self.now), Job.SUCCEEDED)
                job.refresh_from_db()
                self.assertEqual((job.state, job.error, job.result), (Job.SUCCEEDED, '', {}))
                failed = stage.NoteOutcome(state=Job.FAILED, failure_kind='busy', error=linecheck.ERRORS['busy'])
                again = self.queued(ds.dictation(self.membership, state=dm.Dictation.WRITING), kind)
                Job.objects.filter(pk=again.pk).update(state=Job.RUNNING, started_at=self.now)
                again.refresh_from_db()
                with mock.patch(target, return_value=failed):
                    self.assertEqual(worker.run_job(again, now=self.now), Job.FAILED)
                again.refresh_from_db()
                self.assertEqual((again.state, again.error, again.result), (Job.FAILED, linecheck.ERRORS['busy'], {}))


@override_settings(NOTE_MODE='replay')
class APickEndAppliedOutlivesADeadWorkerTests(WorkerCase):
    """B2's repair, MONEY-1 (the lead's D795; refute-b2's MONEY-1, confirmed MEDIUM). A read of an Auto dictation's note
    type applies its end - read 2 queued, or the type stored and its write queued, or the doctor asked - in ONE
    transaction that also writes the job's record (dictation.note.pick._apply); the loop marks the job just after. A
    worker that dies between the two leaves the job `running` with its record, and the restart's stale sweep then failed
    the dictation (worker._abandon): a read paid for and its clean pick thrown away, the doctor sent to Try again. Now a
    pick job whose record holds its end is ended as that end ended it, and its dictation is left as the end left it;
    a pick job that died before its end (no record) still fails its dictation, as a dead note job does. Each test names
    the bad shape it fails on: the dictation failed although its read ended (read 2 never runs, or the stored type's
    write is cancelled), or a dead read with no end left `writing` for ever. Replayed answers only; synthetic data."""
    TEXTS = AutoPickInTheLoopTests.TEXTS
    QUOTE = AutoPickInTheLoopTests.QUOTE
    auto = AutoPickInTheLoopTests.auto
    queued = AutoPickInTheLoopTests.queued
    answer = AutoPickInTheLoopTests.answer

    def setUp(self):
        super().setUp()
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(override_settings(NOTE_REPLAY_DIR=folder))
        self.folder = Path(folder)

    def dies_after_its_end(self, outcome):
        """The loop claims the next job - a pick - and runs its stage alone: the end is applied with its record, and the
        worker is gone before run_job marks the job, so the job is left `running` (nothing of this test's is live)."""
        from dictation.note import pick
        claimed = worker.claim_next(self.now)
        self.assertEqual(claimed.kind, Job.PICK_TYPE)
        pick.pick_type(claimed, now=self.now)
        claimed.refresh_from_db()
        self.assertEqual((claimed.state, claimed.result.get(pick.OUTCOME)), (Job.RUNNING, outcome))
        return claimed

    def restart(self):
        """The worker's restart: its startup sweep, the loop's own first pass (no job of this test's is live)."""
        self.assertEqual(worker._live_ids(), set())
        return worker.mark_stale(now=self.now, startup=True)

    def test_m1_read_ones_clean_pick_then_a_dead_worker_read_two_still_runs_and_picks(self):
        from dictation.note import pick
        dictation = self.auto()
        self.answer(dictation, 1, 'gi.colonoscopy')
        self.answer(dictation, 2, 'gi.colonoscopy')
        self.queued(dictation, Job.PICK_TYPE)
        first = self.dies_after_its_end(pick.READ_AGAIN)
        self.assertEqual(self.restart()['jobs'], 1)
        first.refresh_from_db()
        dictation.refresh_from_db()
        self.assertEqual((dictation.state, dictation.failure_kind, dictation.template_id), (dm.Dictation.WRITING, '', ''),
                         'read 1 ended cleanly: its dictation is never failed')
        self.assertEqual((first.state, first.error, first.result[pick.OUTCOME]), (Job.SUCCEEDED, '', pick.READ_AGAIN),
                         'the job ends as its end ended it, its record kept')
        second = worker.claim_next(self.now)
        self.assertEqual((second.kind, second.params[pick.READ], second.params[pick.NAMED]),
                         (Job.PICK_TYPE, 2, 'gi.colonoscopy'), 'read 2, which read 1 queued, runs')
        self.assertEqual(worker.run_job(second, now=self.now), Job.SUCCEEDED)
        dictation.refresh_from_db()
        self.assertEqual((dictation.state, dictation.template_id, dictation.template_version),
                         (dm.Dictation.WRITING, 'gi.colonoscopy', 2))
        write = worker.claim_next(self.now)
        self.assertEqual((write.kind, write.params), (Job.WRITE_NOTE, {'template_id': 'gi.colonoscopy',
                                                                        'template_version': 2}))
        self.assertEqual(Run.objects.filter(dictation=dictation, purpose=Run.PICK_TYPE).count(), 2,
                         'two reads, each sent once: nothing read again')

    def test_m2_two_reads_agreed_then_a_dead_worker_the_stored_types_write_still_runs(self):
        from dictation.note import pick
        dictation = self.auto()
        self.answer(dictation, 1, 'gi.colonoscopy')
        self.answer(dictation, 2, 'gi.colonoscopy')
        self.queued(dictation, Job.PICK_TYPE)
        self.assertEqual(worker.run_job(worker.claim_next(self.now), now=self.now), Job.SUCCEEDED)
        second = self.dies_after_its_end(pick.PICKED)
        self.assertEqual(self.restart()['jobs'], 1)
        second.refresh_from_db()
        dictation.refresh_from_db()
        self.assertEqual((dictation.state, dictation.failure_kind, dictation.template_id, dictation.template_version),
                         (dm.Dictation.WRITING, '', 'gi.colonoscopy', 2), 'the two reads agreed: nothing failed')
        self.assertEqual((second.state, second.error, second.result[pick.OUTCOME]), (Job.SUCCEEDED, '', pick.PICKED))
        write = worker.claim_next(self.now)
        self.assertEqual((write.kind, write.state, write.params),
                         (Job.WRITE_NOTE, Job.RUNNING, {'template_id': 'gi.colonoscopy', 'template_version': 2}),
                         'the write the pick queued is claimed, never cancelled')

    def test_a_read_that_put_the_choice_to_him_then_a_dead_worker_is_ended_and_he_chooses(self):
        """The doctor asked (read 1 named none), then the worker died: the job is ended as the read ended it, the
        dictation waits at "Choose the note type" and his choice is not refused by a job left running. (A pin: the
        sweep failed nothing here before either - the dictation is not `writing` - but a job left running would keep
        Choose the note type refused for ever.)"""
        from dictation.note import pick
        dictation = self.auto()
        self.answer(dictation, 1, '')
        self.queued(dictation, Job.PICK_TYPE)
        first = self.dies_after_its_end(pick.CHOOSING)
        self.assertEqual(self.restart()['jobs'], 1)
        first.refresh_from_db()
        dictation.refresh_from_db()
        self.assertNotEqual(first.state, Job.RUNNING)
        self.assertEqual((dictation.state, dictation.failure_kind), (dm.Dictation.CHOOSING, ''))
        self.assertFalse(Job.objects.filter(dictation=dictation, state__in=(Job.QUEUED, Job.RUNNING)).exists())

    def test_the_control_a_pick_job_that_died_before_its_end_still_fails_its_dictation(self):
        """A pick job claimed and never ended (no record: the worker died before the read's end was applied) fails its
        dictation at the restart, as a dead note job does - never left `writing` with nothing queued."""
        from dictation.note import pick
        dictation = self.auto()
        self.queued(dictation, Job.PICK_TYPE)
        claimed = worker.claim_next(self.now)
        self.assertEqual(claimed.result, {})
        self.assertEqual(self.restart()['jobs'], 1)
        claimed.refresh_from_db()
        dictation.refresh_from_db()
        self.assertEqual(claimed.state, Job.FAILED)
        self.assertNotIn(pick.OUTCOME, claimed.result)
        self.assertEqual((dictation.state, dictation.failure_kind), (dm.Dictation.FAILED, jobs.FAILED_KIND))
