"""The write_note stage and the hand-written replay answers (lane T, T2; DS-22; V1-D-9, V1-D-21, V1-D-22, V1-D-23,
V1-D-26; DS-D-11, DS-D-12; D-DB-26).

Each test names the bad shape it fails on: a run reserved after its send (or never), a second send of one job, an
`unknown` run sent again or not blocking the next send, a send over DICTATION_CEILING_USD, "Try again" looping past the
ceiling, a hold or the live gate ignored, a replay that calls the SDK, an answer stored that lane N's reader refuses,
and a fixed replay answer that does not account for every dictated word.

Lane W's four helpers (dictation.jobs) and lane N's answer_schema and read_answer are still lane F's stubs while this
module is written: ContractJobs below implements W's helpers as the skeleton's contract describes them, on real rows,
and tests.test_dictation_note_request's stand-ins replace N's. Each is used only while the real one raises
NotImplementedError, so once lanes W and N are merged the same tests run on their real bodies (AFTER.md).
"""
from __future__ import annotations

import contextlib
import json
import re
import tempfile
import unicodedata
from datetime import datetime, timezone as dt_timezone
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import anthropic
from django.conf import settings
from django.db import transaction
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone

from dictation import jobs as dictation_jobs
from dictation import library
from dictation import models as dm
from dictation.note import replay_answers
from dictation.note import request as note_request
from dictation.note import stage
from studio.fable import client as fable_client
from studio.fable import pricing
from studio.models import AuditEvent
from tests import dictation_support as ds
from tests.test_dictation_note_request import SYNTHETIC_CREDENTIALS, n_stand_ins

NOW = datetime(2027, 1, 15, 5, 30, tzinfo=dt_timezone.utc)  # an injected time, never the wall clock
UNITS = Decimal(100_000_000)
GO = 'DECISIONS D-SYNTHETIC-TEST (a test value, not the owner\'s go)'


class ContractJobs:
    """Lane W's dictation.jobs as the skeleton's contract says (BUILD-PLAN 2.2): the spend of the dictation's runs (a
    run of unknown cost, or one in flight, at its reserve); a run reserved before any send, refused over the ceiling;
    `sending` set under the dictation's lock; the outcome settled in one transaction, with the Anthropic hold an
    account refusal sets."""

    def __init__(self):
        self.calls = []

    def spent_usd(self, dictation):
        total = 0
        for run in dm.DictationRun.objects.filter(dictation_id=dictation.pk):
            if run.state in (dm.DictationRun.SUCCEEDED, dm.DictationRun.FAILED) and run.cost_units is not None:
                total += run.cost_units
            elif run.state in (dm.DictationRun.SUCCEEDED, dm.DictationRun.FAILED, dm.DictationRun.UNKNOWN,
                               dm.DictationRun.SENDING, dm.DictationRun.RESERVED):
                total += run.worst_case_units or 0  # a run of unknown cost counts at its reserve
        return Decimal(total) / UNITS

    def reserve_run(self, dictation, purpose, worst):
        self.calls.append(('reserve_run', purpose, worst))
        if self.spent_usd(dictation) + Decimal(worst) / UNITS > Decimal(settings.DICTATION_CEILING_USD):
            raise RuntimeError('over the ceiling')
        account = dm.DictationRun.ANTHROPIC if purpose == dm.DictationRun.WRITE_NOTE else dm.DictationRun.ELEVENLABS
        return dm.DictationRun.objects.create(dictation=dictation, purpose=purpose, account=account,
                                              state=dm.DictationRun.RESERVED, worst_case_units=worst)

    def mark_sending(self, run):
        self.calls.append(('mark_sending', str(run.pk)))
        with transaction.atomic():
            dm.Dictation.objects.select_for_update().get(pk=run.dictation_id)
            updated = dm.DictationRun.objects.filter(pk=run.pk, state=dm.DictationRun.RESERVED).update(
                state=dm.DictationRun.SENDING, started_at=timezone.now())
        if updated != 1:
            raise RuntimeError('the run is not reserved')

    def settle(self, run, outcome):
        self.calls.append(('settle', str(run.pk), outcome.state))
        state = {'succeeded': dm.DictationRun.SUCCEEDED, 'failed': dm.DictationRun.FAILED,
                 'unknown': dm.DictationRun.UNKNOWN, 'not_sent': dm.DictationRun.NOT_SENT}[outcome.state]
        cost = pricing.cost_usd(outcome.usage) if outcome.sent else Decimal(0)
        dm.DictationRun.objects.filter(pk=run.pk).update(
            state=state, sent=bool(outcome.sent), http_status=outcome.http_status,
            response_bytes=outcome.response_bytes or b'', usage=dict(outcome.usage or {}),
            cost_units=None if cost is None else note_request.usd_units(cost), outcome=outcome.failure_kind,
            hold_reason=outcome.hold, error=outcome.error, finished_at=timezone.now())
        if outcome.hold and outcome.sent:
            dm.DictationHold.objects.create(account=dm.DictationRun.ANTHROPIC, reason=outcome.hold,
                                            http_status=outcome.http_status, run_id=run.pk)


@contextlib.contextmanager
def w_stand_ins(dictation):
    """ContractJobs in place of lane W's helpers while they are lane F's stubs; lane W's own once merged."""
    try:
        dictation_jobs.spent_usd(dictation)
        stubbed = False
    except NotImplementedError:
        stubbed = True
    if not stubbed:
        yield None
        return
    fake = ContractJobs()
    with mock.patch.multiple(dictation_jobs, spent_usd=fake.spent_usd, reserve_run=fake.reserve_run,
                             mark_sending=fake.mark_sending, settle=fake.settle):
        yield fake


def message(text, *, stop='end_turn', usage=None):
    """A final message as the API returns it."""
    return {'id': 'msg_synthetic_stage', 'type': 'message', 'role': 'assistant', 'model': 'claude-fable-5-2',
            'content': [{'type': 'text', 'text': text}], 'stop_reason': stop, 'stop_sequence': None,
            'usage': usage or {'input_tokens': 5000, 'output_tokens': 3000}}


class FakeWriter:
    """A live note writer that records what it was asked and when: the audit rows and the dictation's runs as they
    stood when it counted and when it sent. ``outcomes`` are returned in turn, one per send."""
    mode, endpoint = note_request.LIVE, note_request.ENDPOINT

    def __init__(self, dictation, outcomes=(), counted=5_000):
        self.dictation = dictation
        self.outcomes = list(outcomes)
        self.counted = counted
        self.counts, self.sends = [], []
        self.at_count, self.at_send = [], []

    def count_input_tokens(self, request):
        self.counts.append(request.sha256)
        self.at_count.append((list(AuditEvent.objects.filter(event='dictation.note_counting')
                                   .values_list('data', flat=True)),
                              list(dm.DictationRun.objects.filter(dictation_id=self.dictation.pk)
                                   .values_list('state', flat=True))))
        return self.counted

    def send(self, request):
        self.sends.append(request)
        self.at_send.append(list(dm.DictationRun.objects.filter(dictation_id=self.dictation.pk)
                                 .values_list('state', 'request_sha256', 'purpose', 'job_id')))
        return self.outcomes.pop(0)


def answered(name='colonoscopy', **kwargs):
    return fable_client.message_outcome(message(replay_answers.answer_json(name), **kwargs), sent=True)


@override_settings(DICTATION='on', NOTE_MODE='live', NOTE_AUTHORIZATION_REF=GO, DICTATION_CEILING_USD='3')
class StageCase(TestCase):
    fixed = 'colonoscopy'

    def setUp(self):
        self.practice = ds.practice()
        self.user, self.membership = ds.reviewer(self.practice)
        fixed = replay_answers.FIXED[self.fixed]
        self.template = library.load(*fixed.template)
        self.dictation = self.writing_dictation(fixed)
        self.transcript = self.confirm(self.dictation, self.fixed)
        self.job = self.job_for(self.dictation)
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(n_stand_ins())
        self.w = stack.enter_context(w_stand_ins(self.dictation))

    def writing_dictation(self, fixed):
        made = ds.dictation(self.membership, state=dm.Dictation.WRITING, template_id=fixed.template[0],
                            template_version=fixed.template[1], now=NOW)
        dm.Dictation.objects.filter(pk=made.pk).update(template_sha256=library.load(*fixed.template).sha256)
        made.refresh_from_db()
        return made

    def confirm(self, dictation, name):
        return dm.TranscriptVersion.objects.create(
            dictation=dictation, kind=dm.TranscriptVersion.DOCTOR, text=replay_answers.confirmed_text(name),
            segments=replay_answers.segment_rows(name), sha256=ds.sha(replay_answers.confirmed_text(name)),
            created_by=self.user)

    def job_for(self, dictation, *, params=None, requested_by=None):
        return dm.DictationJob.objects.create(dictation=dictation, kind=dm.DictationJob.WRITE_NOTE,
                                              state=dm.DictationJob.RUNNING, params=params or {},
                                              requested_by=requested_by or self.user)

    def run_stage(self, writer, job=None):
        with mock.patch.object(note_request, 'writer', return_value=writer):
            return stage.write_note(job or self.job, now=NOW)

    def note_runs(self, dictation=None):
        return list(dm.DictationRun.objects.filter(dictation_id=(dictation or self.dictation).pk,
                                                   purpose=dm.DictationRun.WRITE_NOTE))

    def assert_failed(self, outcome, kind, *, job_state=dm.DictationJob.FAILED):
        self.assertEqual((outcome.state, outcome.failure_kind), (job_state, kind))
        self.dictation.refresh_from_db()
        self.assertEqual((self.dictation.state, self.dictation.failure_kind), (dm.Dictation.FAILED, kind))
        self.assertFalse(dm.NoteDraft.objects.filter(dictation=self.dictation, replaced_at__isnull=True).exists())

    def back_to_writing(self, dictation=None):
        """Try again: the dictation queued again (lane N's route's act, here by hand)."""
        dm.Dictation.objects.filter(pk=(dictation or self.dictation).pk).update(state=dm.Dictation.WRITING,
                                                                              failure_kind='')


class TheSendDisciplineTests(StageCase):
    def test_the_run_is_reserved_and_marked_sending_before_the_one_send_and_the_draft_is_stored(self):
        writer = FakeWriter(self.dictation, [answered()])
        outcome = self.run_stage(writer)
        self.assertEqual(outcome.state, dm.DictationJob.SUCCEEDED, outcome)
        self.assertEqual(len(writer.counts), 1)
        self.assertEqual(len(writer.sends), 1)
        [request] = writer.sends
        # when it counted: the counting row already written, no run yet; when it sent: one run, `sending`, its own
        rows_at_count, runs_at_count = writer.at_count[0]
        self.assertEqual([row['request_sha256'] for row in rows_at_count], [request.sha256])
        self.assertEqual(runs_at_count, [])
        self.assertEqual(writer.at_send[0], [(dm.DictationRun.SENDING, request.sha256, dm.DictationRun.WRITE_NOTE,
                                              self.job.pk)])
        [run] = self.note_runs()
        self.assertEqual((run.state, run.sent, run.account), (dm.DictationRun.SUCCEEDED, True,
                                                              dm.DictationRun.ANTHROPIC))
        self.assertEqual((run.request_sha256, run.request_body), (request.sha256, request.params))
        self.assertEqual(run.worst_case_units, note_request.usd_units(note_request.worst_case_usd(5_000)))
        self.assertEqual((run.authorization_ref, run.requested_by_id, run.requested_model),
                         (GO, self.user.pk, 'claude-fable-5-2'))
        self.dictation.refresh_from_db()
        self.assertEqual((self.dictation.state, self.dictation.failure_kind), (dm.Dictation.REVIEW, ''))
        [draft] = dm.NoteDraft.objects.filter(dictation=self.dictation)
        self.assertEqual((draft.run_id, draft.transcript_id, draft.template_id, draft.template_version,
                          draft.template_sha256), (run.pk, self.transcript.pk, 'gi.colonoscopy', self.template.version,
                                                   self.template.sha256))
        self.assertEqual(outcome.draft_id, draft.pk)
        self.assertEqual(outcome.run_id, str(run.pk))
        events = list(AuditEvent.objects.filter(workspace=self.practice, event__startswith='dictation.note_')
                      .order_by('created_at').values_list('event', flat=True))
        self.assertEqual(events, ['dictation.note_counting', 'dictation.note_sending', 'dictation.note_finished',
                                  'dictation.note_drafted'])
        if self.w is not None:
            self.assertEqual([call[0] for call in self.w.calls], ['reserve_run', 'mark_sending', 'settle'])

    def test_an_unknown_outcome_is_never_sent_again_and_blocks_the_next_send(self):
        writer = FakeWriter(self.dictation, [fable_client.unknown_outcome(TimeoutError(), sent=True)])
        outcome = self.run_stage(writer)
        self.assert_failed(outcome, stage.UNKNOWN, job_state=dm.DictationJob.UNKNOWN)
        [run] = self.note_runs()
        self.assertEqual(run.state, dm.DictationRun.UNKNOWN)
        # the same job, claimed again: never sent again
        self.back_to_writing()
        again = self.run_stage(writer)
        self.assertEqual((again.state, again.failure_kind, again.error), (dm.DictationJob.FAILED, stage.UNKNOWN,
                                                                          stage.ALREADY_RAN))
        self.dictation.refresh_from_db()
        self.assertEqual((self.dictation.state, self.dictation.failure_kind), (dm.Dictation.FAILED, stage.UNKNOWN))
        # a new job (Try again) while the run is unknown: refused before anything is counted or reserved
        self.back_to_writing()
        retry = self.run_stage(writer, self.job_for(self.dictation))
        self.assert_failed(retry, stage.UNKNOWN)
        self.assertEqual((len(writer.counts), len(writer.sends)), (1, 1))
        self.assertEqual(len(self.note_runs()), 1)
        # an unknown speech run blocks a note send too, until an operator reconciles it
        dm.DictationRun.objects.filter(pk=run.pk).update(reconciled_at=NOW, reconciled_by='Synthetic Operator')
        ds.speech_run(self.dictation, state=dm.DictationRun.UNKNOWN, now=NOW)
        self.back_to_writing()
        self.assert_failed(self.run_stage(writer, self.job_for(self.dictation)), stage.UNKNOWN)
        self.assertEqual(len(writer.sends), 1)

    def test_the_ceiling_refuses_before_anything_is_reserved_or_sent(self):
        speech = ds.speech_run(self.dictation, now=NOW)  # spent so far: $1.70 of speech
        dm.DictationRun.objects.filter(pk=speech.pk).update(cost_units=170_000_000)
        worst = note_request.worst_case_usd(5_000)  # $1.336: 1.70 + 1.336 > 3
        writer = FakeWriter(self.dictation, [answered()])
        outcome = self.run_stage(writer)
        self.assert_failed(outcome, stage.CEILING)
        self.assertEqual((self.note_runs(), writer.sends), ([], []))
        # exactly at the ceiling is inside it (only more than the ceiling refuses)
        dm.DictationRun.objects.filter(pk=speech.pk).update(cost_units=int((Decimal(3) - worst) * UNITS))
        self.back_to_writing()
        inside = self.run_stage(writer, self.job_for(self.dictation))
        self.assertEqual(inside.state, dm.DictationJob.SUCCEEDED)
        self.assertEqual(len(writer.sends), 1)

    def test_try_again_in_a_loop_stops_at_the_ceiling(self):
        refused = message('{}', stop='refusal', usage={'input_tokens': 5000, 'output_tokens': 20000})  # $0.84 each
        writer = FakeWriter(self.dictation, [fable_client.message_outcome(refused, sent=True) for _ in range(5)])
        kinds = []
        for _ in range(5):
            self.back_to_writing()
            kinds.append(self.run_stage(writer, self.job_for(self.dictation)).failure_kind)
        # two refused sends ($1.68 spent), then 1.68 + 1.336 passes $3: refused at the ceiling, and never sent again
        self.assertEqual(kinds, [stage.DECLINED, stage.DECLINED, stage.CEILING, stage.CEILING, stage.CEILING])
        self.assertEqual(len(writer.sends), 2)

    def test_write_it_again_after_a_misfit_loops_only_to_the_ceiling(self):
        misfit = message(json.dumps({**replay_answers.FIXED['misfit'].answer}),
                         usage={'input_tokens': 5000, 'output_tokens': 20000})
        writer = FakeWriter(self.dictation, [fable_client.message_outcome(misfit, sent=True) for _ in range(5)])
        states = []
        for _ in range(5):
            self.back_to_writing()
            states.append(self.run_stage(writer, self.job_for(self.dictation)).state)
        self.assertEqual(states.count(dm.DictationJob.SUCCEEDED), 2)
        self.assertEqual(len(writer.sends), 2)
        self.assertEqual(dm.NoteDraft.objects.filter(dictation=self.dictation, replaced_at__isnull=True).count(), 1)

    def test_a_refusal_a_max_tokens_stop_and_an_unreadable_answer_end_failed_and_store_nothing(self):
        cases = [
            (fable_client.message_outcome(message('{}', stop='refusal'), sent=True), stage.DECLINED),
            (fable_client.message_outcome(message('{"template_fit"', stop='max_tokens'), sent=True), stage.TOO_LONG),
            (answered_text('not json at all'), stage.UNREADABLE),
            (answered_text('{"sections": []}'), stage.UNREADABLE),  # strict JSON, not the answer's shape
            (fable_client.message_outcome({**message('x'), 'content': []}, sent=True), stage.UNREADABLE),
            (fable_client.Outcome(state='failed', sent=True, failure_kind=stage.BUSY, http_status=529,
                                  usage={'input_tokens': 0, 'output_tokens': 0}), stage.BUSY),
            (fable_client.Outcome(state='failed', sent=True, failure_kind='document', http_status=400,
                                  usage={'input_tokens': 0, 'output_tokens': 0}), stage.FAILED),
        ]
        writer = FakeWriter(self.dictation, [outcome for outcome, _ in cases])
        for _, kind in cases:
            with self.subTest(kind=kind):
                self.back_to_writing()
                self.assert_failed(self.run_stage(writer, self.job_for(self.dictation)), kind)
        self.assertEqual(len(writer.sends), len(cases))  # each its own job: one send each, none repeated

    def test_an_account_refusal_sets_a_hold_that_stops_the_next_note_send(self):
        refused = fable_client.Outcome(state='failed', sent=True, failure_kind=stage.HOLD, http_status=401,
                                       hold='auth', usage={'input_tokens': 0, 'output_tokens': 0})
        writer = FakeWriter(self.dictation, [refused, answered()])
        self.assert_failed(self.run_stage(writer), stage.HOLD)
        # lane W's settle records the hold (its stand-in did, before the join of 2026-12-02)
        self.assertTrue(dm.DictationHold.objects.filter(account=dm.DictationRun.ANTHROPIC).exists())
        self.back_to_writing()
        self.assert_failed(self.run_stage(writer, self.job_for(self.dictation)), stage.HOLD)
        self.assertEqual(len(writer.sends), 1)

    def test_a_standing_hold_of_either_kind_stops_the_send_before_the_count(self):
        run = ds.speech_run(self.dictation, now=NOW)
        hold = dm.DictationHold.objects.create(account=dm.DictationRun.ANTHROPIC, reason='auth', run=run)
        writer = FakeWriter(self.dictation, [answered(), answered()])
        self.assert_failed(self.run_stage(writer), stage.HOLD)
        dm.DictationHoldRelease.objects.create(hold=hold, released_by='Synthetic Operator', note='released')
        dm.DictationHold.objects.create(account=dm.DictationRun.ELEVENLABS, reason='auth', run=run)  # speech only
        with mock.patch.object(stage.house_jobs, 'standing_holds',
                               return_value=SimpleNamespace(exists=lambda: True)):  # the coder's own hold
            self.back_to_writing()
            self.assert_failed(self.run_stage(writer, self.job_for(self.dictation)), stage.HOLD)
        self.assertEqual((writer.counts, writer.sends), ([], []))
        self.back_to_writing()
        self.assertEqual(self.run_stage(writer, self.job_for(self.dictation)).state, dm.DictationJob.SUCCEEDED)

    def test_a_count_that_fails_sends_nothing(self):
        writer = FakeWriter(self.dictation, [answered()], counted=None)
        self.assert_failed(self.run_stage(writer), stage.BUSY)
        self.assertEqual((self.note_runs(), writer.sends), ([], []))
        events = list(AuditEvent.objects.filter(event__startswith='dictation.note_').order_by('created_at')
                      .values_list('event', flat=True))
        self.assertEqual(events, ['dictation.note_counting', 'dictation.note_count_failed'])

    def test_another_send_in_flight_leaves_the_dictation_alone(self):
        dm.DictationRun.objects.create(dictation=self.dictation, purpose=dm.DictationRun.WRITE_NOTE,
                                       account=dm.DictationRun.ANTHROPIC, state=dm.DictationRun.SENDING)
        writer = FakeWriter(self.dictation, [answered()])
        outcome = self.run_stage(writer)
        self.assertEqual((outcome.state, outcome.error), (dm.DictationJob.CANCELLED, stage.IN_FLIGHT))
        self.dictation.refresh_from_db()
        self.assertEqual(self.dictation.state, dm.Dictation.WRITING)  # not this call's to change
        self.assertEqual((writer.counts, writer.sends), ([], []))  # noticed before the count discloses anything

    def test_lane_ws_settle_records_the_outcome_with_its_priced_cost_and_ids(self):
        # the join of 2026-12-02: lane W's settle takes only its own record (dictation.jobs.Outcome), so the stage
        # gives it one made from the writer's outcome - the usage priced, the ids and the stored bytes kept
        sent = answered()
        writer = FakeWriter(self.dictation, [sent])
        self.assertEqual(self.run_stage(writer).state, dm.DictationJob.SUCCEEDED)
        [run] = self.note_runs()
        self.assertEqual(run.cost_units, note_request.usd_units(pricing.cost_usd(sent.usage)))
        self.assertEqual((run.response_id, run.returned_model, run.http_status, bytes(run.response_bytes)),
                         (sent.response_id, sent.returned_model, 200, sent.response_bytes))
        self.assertEqual(run.usage, sent.usage)

    def test_an_outcome_lane_ws_settle_could_not_record_ends_unknown_and_stores_no_draft(self):
        # lane W's settle writes what it cannot record as its own site 2 does and returns the run, never raising: the
        # stage reads that as unrecorded (step 9), so no draft is stored from an answer whose run says unknown
        writer = FakeWriter(self.dictation, [answered()])
        with mock.patch.object(dictation_jobs, '_record_hold', side_effect=RuntimeError('the database went away')):
            outcome = self.run_stage(writer)
        self.assert_failed(outcome, stage.UNKNOWN, job_state=dm.DictationJob.UNKNOWN)
        [run] = self.note_runs()
        self.assertEqual(run.state, dm.DictationRun.UNKNOWN)
        self.assertFalse(dm.NoteDraft.objects.filter(dictation=self.dictation).exists())

    def test_an_outcome_that_cannot_be_recorded_leaves_the_run_unknown(self):
        writer = FakeWriter(self.dictation, [answered()])
        with mock.patch.object(dictation_jobs, 'settle', side_effect=RuntimeError('the database went away')):
            outcome = self.run_stage(writer)
        self.assert_failed(outcome, stage.UNKNOWN, job_state=dm.DictationJob.UNKNOWN)
        [run] = self.note_runs()
        self.assertEqual((run.state, run.error), (dm.DictationRun.UNKNOWN, stage.UNRECORDED))

    def test_a_run_that_cannot_be_marked_sending_is_not_sent_and_settles_not_sent(self):
        writer = FakeWriter(self.dictation, [answered()])
        with mock.patch.object(dictation_jobs, 'mark_sending', side_effect=RuntimeError('refused')):
            outcome = self.run_stage(writer)
        self.assertEqual((outcome.failure_kind, outcome.error), (stage.FAILED, stage.NOT_STARTED))
        [run] = self.note_runs()
        self.assertEqual((run.state, run.sent), (dm.DictationRun.NOT_SENT, False))
        self.assertEqual(writer.sends, [])

    def test_a_reservation_that_fails_sends_nothing_and_leaves_no_run(self):
        writer = FakeWriter(self.dictation, [answered()])
        with mock.patch.object(dictation_jobs, 'reserve_run', side_effect=RuntimeError('refused')):
            outcome = self.run_stage(writer)
        self.assertEqual((outcome.failure_kind, outcome.error), (stage.FAILED, stage.NOT_RESERVED))
        self.assertEqual((self.note_runs(), writer.sends), ([], []))

    def test_a_writer_that_raises_while_sending_is_an_unknown_outcome(self):
        writer = FakeWriter(self.dictation, [])
        with mock.patch.object(FakeWriter, 'send', side_effect=ConnectionResetError('mid-stream')):
            outcome = self.run_stage(writer)
        self.assert_failed(outcome, stage.UNKNOWN, job_state=dm.DictationJob.UNKNOWN)
        self.assertEqual(self.note_runs()[0].state, dm.DictationRun.UNKNOWN)

    def test_a_dictation_that_moves_on_before_the_lock_is_left_alone_and_nothing_is_sent(self):
        writer = FakeWriter(self.dictation, [answered()])
        moved = FakeWriter.count_input_tokens

        def count_then_move(this, request):  # another actor changes the dictation while the request is counted
            dm.Dictation.objects.filter(pk=self.dictation.pk).update(state=dm.Dictation.REVIEW)
            return moved(this, request)
        with mock.patch.object(FakeWriter, 'count_input_tokens', count_then_move):
            outcome = self.run_stage(writer)
        self.assertEqual((outcome.state, outcome.error), (dm.DictationJob.CANCELLED, stage.NOT_WAITING))
        self.dictation.refresh_from_db()
        self.assertEqual(self.dictation.state, dm.Dictation.REVIEW)
        self.assertEqual((self.note_runs(), writer.sends), ([], []))

    def test_a_dictation_deleted_before_the_lock_cancels_the_write_and_nothing_is_sent(self):
        from django.db import connection
        writer = FakeWriter(self.dictation, [answered()])
        counted = FakeWriter.count_input_tokens

        def count_then_delete(this, request):  # deleted meanwhile (its keys are checked only at commit, never here)
            with connection.cursor() as cursor:
                cursor.execute('DELETE FROM dictation_dictation WHERE id = %s', [self.dictation.pk])
            return counted(this, request)
        with mock.patch.object(FakeWriter, 'count_input_tokens', count_then_delete):
            outcome = self.run_stage(writer)
        self.assertFalse(dm.Dictation.objects.filter(pk=self.dictation.pk).exists())
        self.dictation.save(force_insert=True)  # back, so the test's own end-of-test key check passes
        self.assertEqual((outcome.state, outcome.error), (dm.DictationJob.CANCELLED, stage.NOT_WAITING))
        self.assertEqual(writer.sends, [])
        self.assertFalse(dm.DictationRun.objects.filter(purpose=dm.DictationRun.WRITE_NOTE).exists())

    def test_a_draft_that_cannot_be_stored_ends_failed_not_writing(self):
        writer = FakeWriter(self.dictation, [answered()])
        with mock.patch.object(stage, '_store_draft', side_effect=RuntimeError('the database went away')):
            outcome = self.run_stage(writer)
        self.assert_failed(outcome, stage.FAILED)
        [run] = self.note_runs()
        self.assertEqual(run.state, dm.DictationRun.SUCCEEDED)  # the answer stays in its run
        self.assertEqual(len(writer.sends), 1)

    def test_a_job_claimed_again_while_its_send_is_in_flight_is_left_to_that_send(self):
        dm.DictationRun.objects.create(dictation=self.dictation, job=self.job, purpose=dm.DictationRun.WRITE_NOTE,
                                       account=dm.DictationRun.ANTHROPIC, state=dm.DictationRun.SENDING)
        writer = FakeWriter(self.dictation, [answered()])
        outcome = self.run_stage(writer)
        self.assertEqual((outcome.state, outcome.error), (dm.DictationJob.CANCELLED, stage.ALREADY_RAN))
        self.dictation.refresh_from_db()
        self.assertEqual(self.dictation.state, dm.Dictation.WRITING)
        self.assertEqual((writer.counts, writer.sends), ([], []))

    def test_a_new_draft_replaces_the_older_one(self):
        writer = FakeWriter(self.dictation, [answered(), answered()])
        first = self.run_stage(writer)
        self.back_to_writing()
        second = self.run_stage(writer, self.job_for(self.dictation))
        drafts = list(dm.NoteDraft.objects.filter(dictation=self.dictation).order_by('id'))
        self.assertEqual([d.pk for d in drafts], [first.draft_id, second.draft_id])
        self.assertEqual([d.replaced_at for d in drafts], [NOW, None])


def answered_text(text):
    return fable_client.message_outcome(message(text), sent=True)


class WhoAndWhenTests(StageCase):
    def test_only_the_doctors_own_job_while_dictation_is_on_for_him(self):
        writer = FakeWriter(self.dictation, [answered()])
        other, _ = ds.reviewer(self.practice, name_to_print='Dr Other Synthetic')
        self.assert_failed(self.run_stage(writer, self.job_for(self.dictation, requested_by=other)), stage.UNAVAILABLE)
        for change in (override_settings(DICTATION='off'), mock.patch('dictation.access.practice_on', return_value=False),
                       override_settings(SYNTHETIC_ONLY=False)):
            with self.subTest(change=change), change:
                self.back_to_writing()
                self.assert_failed(self.run_stage(writer, self.job_for(self.dictation)), stage.UNAVAILABLE)
        self.assertEqual((writer.counts, writer.sends), ([], []))
        self.assertFalse(dm.DictationRun.objects.exists())

    def test_a_dictation_not_waiting_for_its_note_is_left_alone(self):
        writer = FakeWriter(self.dictation, [answered()])
        for state in (dm.Dictation.REVIEW, dm.Dictation.SIGNED, dm.Dictation.TRANSCRIBED, dm.Dictation.FAILED):
            with self.subTest(state=state):
                dm.Dictation.objects.filter(pk=self.dictation.pk).update(state=state)
                outcome = self.run_stage(writer, self.job_for(self.dictation))
                self.assertEqual((outcome.state, outcome.error), (dm.DictationJob.CANCELLED, stage.NOT_WAITING))
                self.dictation.refresh_from_db()
                self.assertEqual(self.dictation.state, state)
        self.assertEqual(writer.counts, [])

    def test_the_live_gate_refuses_without_the_authority_or_while_not_synthetic_only(self):
        from dictation import owed
        writer = FakeWriter(self.dictation, [answered()])
        with override_settings(NOTE_AUTHORIZATION_REF=''):
            self.assert_failed(self.run_stage(writer), stage.UNAVAILABLE)
        # SYNTHETIC_ONLY false with nothing owed passes on_for: the live gate's own arm refuses (V1-D-23)
        with mock.patch.object(owed, 'OWED', ()), override_settings(SYNTHETIC_ONLY=False):
            self.back_to_writing()
            self.assert_failed(self.run_stage(writer, self.job_for(self.dictation)), stage.UNAVAILABLE)
        self.assertEqual((writer.counts, writer.sends), ([], []))
        self.assertFalse(AuditEvent.objects.filter(event='dictation.note_counting').exists())
        self.back_to_writing()
        self.assertEqual(self.run_stage(writer, self.job_for(self.dictation)).state, dm.DictationJob.SUCCEEDED)

    def test_notes_disabled_or_no_confirmed_transcript_or_a_template_not_enabled_writes_nothing(self):
        with override_settings(NOTE_MODE='disabled'):
            self.assert_failed(stage.write_note(self.job, now=NOW), stage.UNAVAILABLE)
        writer = FakeWriter(self.dictation, [answered()])
        # a template never released, and a released version no longer offered (gi.egd@1, after version 2)
        for params in ({'template_id': 'gi.flexsig', 'template_version': 1},
                       {'template_id': 'gi.egd', 'template_version': 1}):
            with self.subTest(params=params):
                self.back_to_writing()
                self.assert_failed(self.run_stage(writer, self.job_for(self.dictation, params=params)),
                                   stage.UNAVAILABLE)
        dm.Dictation.objects.filter(pk=self.dictation.pk).update(template_sha256='0' * 64)  # not the one it started
        self.back_to_writing()
        self.assert_failed(self.run_stage(writer, self.job_for(self.dictation)), stage.UNAVAILABLE)
        bare = self.writing_dictation(replay_answers.FIXED['colonoscopy'])  # no confirmed transcript
        with w_stand_ins(bare):
            outcome = self.run_stage(writer, self.job_for(bare))
        self.assertEqual(outcome.failure_kind, stage.UNAVAILABLE)
        self.assertEqual(writer.counts, [])

    def test_write_it_again_as_the_other_template(self):
        writer = FakeWriter(self.dictation, [answered('upper_endoscopy')])
        job = self.job_for(self.dictation, params={'template_id': 'gi.egd', 'template_version': 2})
        outcome = self.run_stage(writer, job)
        self.assertEqual(outcome.state, dm.DictationJob.SUCCEEDED)
        [request] = writer.sends
        # the other templates its gastroenterology practice is offered: GI's other one, then the general set (D562)
        self.assertEqual((request.template_ref, request.other_template_ids),
                         ('gi.egd@2', ('gi.colonoscopy',) + tuple(i for i, _ in library.GENERAL_SET)))
        draft = dm.NoteDraft.objects.get(pk=outcome.draft_id)
        self.assertEqual((draft.template_id, draft.template_sha256), ('gi.egd', library.load('gi.egd', 2).sha256))


class TheRealWriterThroughTheStageTests(StageCase):
    def test_the_live_stage_sends_through_the_non_beta_stream_of_a_fake_sdk(self):
        calls = []

        class Stream:
            request_id = 'req_synthetic'

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def get_final_message(self):
                return SimpleNamespace(model_dump=lambda mode: message(replay_answers.answer_json('colonoscopy')))

        class Messages:
            def stream(self, **params):
                calls.append(('stream', params))
                return Stream()

            def count_tokens(self, **params):
                calls.append(('count_tokens', sorted(params)))
                return SimpleNamespace(input_tokens=4_321)

        class FakeSdk:
            def __init__(self, **kwargs):
                calls.append(('client', kwargs['max_retries']))
                self.messages = Messages()

            @property
            def beta(self):
                raise AssertionError('never the beta namespace')

        writer = note_request.LiveNoteWriter(sdk=FakeSdk)
        with mock.patch.object(fable_client.fable_credentials, 'load', return_value=SYNTHETIC_CREDENTIALS):
            outcome = self.run_stage(writer)
        self.assertEqual(outcome.state, dm.DictationJob.SUCCEEDED)
        self.assertEqual([name for name, _ in calls], ['client', 'count_tokens', 'client', 'stream'])
        self.assertEqual([value for name, value in calls if name == 'client'], [0, 0])
        [run] = self.note_runs()
        self.assertEqual(calls[3][1], run.request_body)
        self.assertEqual(run.worst_case_units, note_request.usd_units(note_request.worst_case_usd(4_321)))


@override_settings(NOTE_MODE='replay')
class TheReplayStageTests(StageCase):
    def setUp(self):
        super().setUp()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name

    def replayed(self, dictation, job):
        with override_settings(NOTE_REPLAY_DIR=self.folder), \
                mock.patch.object(fable_client.LiveCoder, 'client', side_effect=AssertionError('a client was made')), \
                mock.patch.object(anthropic, 'Anthropic', side_effect=AssertionError('the SDK was called')):
            return stage.write_note(job, now=NOW)

    def test_a_replay_writes_the_draft_from_the_stored_answer_and_calls_nothing(self):
        stored = replay_answers.store('colonoscopy', self.folder)
        outcome = self.replayed(self.dictation, self.job)
        self.assertEqual(outcome.state, dm.DictationJob.SUCCEEDED, outcome)
        [run] = self.note_runs()
        self.assertEqual((run.request_sha256, run.state, run.sent, run.worst_case_units),
                         (stored, dm.DictationRun.SUCCEEDED, False, 0))
        draft = dm.NoteDraft.objects.get(pk=outcome.draft_id)
        self.assertEqual(draft.answer, replay_answers.checked('colonoscopy'))
        self.assertFalse(AuditEvent.objects.filter(event='dictation.note_counting').exists())  # nothing counted

    def test_each_fixed_dictation_replays_to_its_draft_the_misfit_included(self):
        replay_answers.store_all(self.folder)
        for name in ('upper_endoscopy', 'misfit'):
            with self.subTest(name=name):
                dictation = self.writing_dictation(replay_answers.FIXED[name])
                self.confirm(dictation, name)
                with w_stand_ins(dictation):
                    outcome = self.replayed(dictation, self.job_for(dictation))
                self.assertEqual(outcome.state, dm.DictationJob.SUCCEEDED, outcome)
                answer = dm.NoteDraft.objects.get(pk=outcome.draft_id).answer
                self.assertEqual(answer['template_fit']['fits'], name != 'misfit')

    def test_a_replay_with_no_stored_answer_sends_nothing_and_fails_unavailable(self):
        outcome = self.replayed(self.dictation, self.job)
        self.assert_failed(outcome, stage.UNAVAILABLE)
        [run] = self.note_runs()
        self.assertEqual((run.state, run.sent), (dm.DictationRun.NOT_SENT, False))


# --- the hand-written answers account for every word (SPEC 3.6's rules, read here on their own) ------------------

def word_key(word):
    """SPEC 3.6: a word's key is the word in NFC with leading and trailing punctuation (Unicode category P) removed,
    case-folded."""
    word = unicodedata.normalize('NFC', word)
    start, end = 0, len(word)
    while start < end and unicodedata.category(word[start]).startswith('P'):
        start += 1
    while end > start and unicodedata.category(word[end - 1]).startswith('P'):
        end -= 1
    return word[start:end].casefold()


class Accounting:
    """The fixed dictation's words in transcript order, and who claims each one."""

    def __init__(self, segments):
        self.order = []  # (label, index) in transcript order
        self.keys = {}
        for number, text in enumerate(segments, 1):
            label = f'S{number}'
            self.keys[label] = [word_key(word) for word in text.split()]
            self.order += [(label, index) for index in range(len(self.keys[label]))]
        self.place = {position: rank for rank, position in enumerate(self.order)}
        self.claims = {}

    def locate(self, source, *, claim=None):
        """The positions ``source`` names (its keys as one unbroken run; the first unclaimed run when claiming)."""
        keys = self.keys[source['segment']]
        if source['words'] == '':
            positions = [(source['segment'], index) for index in range(len(keys))]
        else:
            wanted = [word_key(word) for word in source['words'].split()]
            runs = [start for start in range(len(keys) - len(wanted) + 1)
                    if keys[start:start + len(wanted)] == wanted]
            assert runs, f'not located: {source}'
            if claim is not None:
                runs = [start for start in runs if all((source['segment'], start + i) not in self.claims
                                                       for i in range(len(wanted)))] or runs
            positions = [(source['segment'], runs[0] + i) for i in range(len(wanted))]
        if claim is not None:
            for position in positions:
                assert position not in self.claims, f'used twice: {position}'
                self.claims[position] = claim
        return positions


class TheFixedAnswersTests(SimpleTestCase):
    def check(self, name):
        fixed = replay_answers.FIXED[name]
        template = library.load(*fixed.template)
        answer = fixed.answer
        book = Accounting(fixed.segments)
        sentence_positions, item_positions, section_positions = [], {}, {}
        for section in answer['sections']:
            self.assertIn(section['section'], [s.key for s in template.sections])
            for number, item in enumerate(section['items'], 1):
                for sentence in item['sentences']:
                    self.assertTrue(sentence['sources'])
                    positions = []
                    for source in sentence['sources']:
                        positions += book.locate(source, claim='sentence')
                    sentence_positions.append(positions)
                    item_positions.setdefault((section['section'], number), set()).update(positions)
                    section_positions.setdefault(section['section'], set()).update(positions)
        aside = set()
        for entry in answer['set_aside']:
            self.assertIn(entry['why'], ('filler', 'spoken_command', 'self_correction', 'repetition',
                                         'not_for_the_note', 'identifier', 'other'))
            aside.update(book.locate(entry, claim='aside'))
            if entry['why'] in ('self_correction', 'repetition'):
                self.assertTrue(entry['kept_as'])
            for kept in entry['kept_as']:
                for position in book.locate(kept):
                    self.assertEqual(book.claims.get(position), 'sentence')  # N7: claimed by a sentence
        # N6: every word claimed exactly once (locate refused a second claim), and none left
        self.assertEqual(sorted(book.claims, key=book.place.get), book.order)
        # N15: each sentence one run in transcript order, skipping only set-aside words
        for positions in sentence_positions:
            ranks = [book.place[p] for p in positions]
            self.assertEqual(ranks, sorted(ranks))
            between = set(range(ranks[0], ranks[-1] + 1)) - set(ranks)
            self.assertTrue(all(book.order[rank] in aside for rank in between), (name, positions))
        # N8: every fact answered, a note fact once with item 0, a finding fact once per item of its section
        answers = {}
        for fact in answer['facts']:
            answers.setdefault(fact['fact'], []).append(fact)
        for fact in template.facts:
            given = answers.pop(fact.key, [])
            if fact.scope == 'note':
                self.assertEqual([a['item'] for a in given], [0], (name, fact.key))
            else:
                items = len(next((s['items'] for s in answer['sections'] if s['section'] == fact.section), []))
                self.assertEqual(sorted(a['item'] for a in given), list(range(1, items + 1)), (name, fact.key))
            for entry in given:
                if entry['status'] == 'not_applicable':
                    self.assertTrue(fact.allows_not_applicable, (name, fact.key))
                if entry['status'] in ('dictated', 'not_applicable'):
                    self.assertTrue(entry['sources'], (name, fact.key))
                if entry['status'] == 'not_dictated':
                    self.assertEqual(entry['sources'], [])
                    self.assertTrue(entry['missing'])
                cited = set()
                for source in entry['sources']:
                    cited.update(book.locate(source))
                home = (item_positions.get((fact.section, entry['item']), set()) if fact.scope == 'finding'
                        else section_positions.get(fact.section, set()))
                self.assertLessEqual(cited, home, (name, fact.key, entry['item']))  # claimed in its own place
        self.assertEqual(answers, {}, name)  # no answer for a fact the template does not have
        self.assertTrue(answer['set_aside'], name)  # it exercises the list
        return answer

    def test_the_colonoscopy_answer(self):
        answer = self.check('colonoscopy')
        self.assertEqual({entry['why'] for entry in answer['set_aside']},
                         {'filler', 'identifier', 'self_correction', 'spoken_command'})
        self.assertEqual(answer['template_fit'], {'fits': True, 'better_template': '', 'why': ''})

    def test_the_upper_endoscopy_answer_has_the_organ_plant_and_the_sedation_pointer(self):
        answer = self.check('upper_endoscopy')
        first = next(s for s in answer['sections'] if s['section'] == 'findings')['items'][0]['sentences'][0]
        self.assertEqual(first['sources'][0], {'segment': 'S5', 'words': 'Esophagus.'})  # V1-D-8: it opens the run
        sedation_time = next(f for f in answer['facts'] if f['fact'] == 'sedation_time')
        self.assertEqual(sedation_time['status'], 'not_dictated')  # V1-D-26 point 2
        sedation = next(s for s in answer['sections'] if s['section'] == 'sedation')
        self.assertEqual(sedation['items'][0]['sentences'][0]['sources'], [{'segment': 'S3', 'words': ''}])
        self.assertEqual(answer['template_fit'], {'fits': True, 'better_template': '', 'why': ''})  # V1-D-21

    def test_the_misfit_answer(self):
        answer = self.check('misfit')
        self.assertEqual((answer['template_fit']['fits'], answer['template_fit']['better_template']), (False, ''))

    def test_the_confirmed_text_cuts_back_into_the_segments(self):
        for name, fixed in replay_answers.FIXED.items():
            with self.subTest(name=name):
                text = replay_answers.confirmed_text(name)
                self.assertEqual(tuple(re.split(r'(?<=[.?!]) ', text)), fixed.segments)  # segments@1's text rule
                self.assertEqual([row['label'] for row in replay_answers.segment_rows(name)],
                                 [f'S{n}' for n in range(1, len(fixed.segments) + 1)])

    def test_no_code_shape_and_no_real_identifier_in_the_fixtures(self):
        blob = json.dumps({name: [fixed.segments, fixed.answer] for name, fixed in replay_answers.FIXED.items()})
        self.assertIsNone(re.search(r'(?<!\d)\d{5}(?!\d)', blob))
        self.assertNotIn('ZZPATIENTZZ', blob)  # lane F's canary stays a canary


class TheReplayToolTests(SimpleTestCase):
    def test_store_writes_each_answer_under_the_products_own_request_sha256(self):
        with n_stand_ins(), tempfile.TemporaryDirectory() as folder:
            written = replay_answers.store_all(folder)
            self.assertEqual(sorted(written), sorted(replay_answers.FIXED))
            for name, sha256 in written.items():
                self.assertEqual(sha256, replay_answers.request_for(name).sha256)
                stored = json.loads((Path(folder) / f'{sha256}.json').read_text(encoding='utf-8'))
                self.assertEqual(stored, replay_answers.final_message(name))
                self.assertEqual(note_request.answer_text(stored), replay_answers.answer_json(name))
            self.assertEqual(len(list(Path(folder).iterdir())), 3)
            self.assertEqual(replay_answers.store_all(folder), written)  # storing again changes nothing
            victim = Path(folder) / f'{written["misfit"]}.json'
            victim.write_text('{}', encoding='utf-8')
            with self.assertRaises(replay_answers.ReplayAnswerRefused):
                replay_answers.store('misfit', folder)  # another answer under its name is never overwritten
            self.assertEqual(victim.read_text(encoding='utf-8'), '{}')

    def test_an_answer_lane_ns_reader_refuses_is_never_stored(self):
        from dictation.note import schema as note_schema
        with n_stand_ins(), tempfile.TemporaryDirectory() as folder, \
                mock.patch.object(note_schema, 'read_answer', side_effect=ValueError('refused')):
            with self.assertRaises(replay_answers.ReplayAnswerRefused):
                replay_answers.store('colonoscopy', folder)
            self.assertEqual(list(Path(folder).iterdir()), [])

    def test_an_answer_its_templates_review_could_not_read_is_never_stored(self):
        # lane B's T9: the stage reads a first send's answer without its template (the json_schema format holds it to the
        # template), and the review reads the stored draft with it. For a table template (vein.duplex@3) an answer the
        # format could never give - today's four keys, a table the template lacks, a cell under another table's column -
        # is read without the template, and the review could not read it (note-answer@2 exactly, each table and column
        # its own: dictation.note.checks). So the tool reads each answer with its template too, and stores none such.
        from dictation.note import schema as note_schema
        from tests import dictation_template_fixtures as fixtures
        from tests.dictation_table_support import without_tags
        fixed = fixtures.FIXTURES['vein.duplex']
        self.assertEqual(fixed.template, ('vein.duplex', 3))
        moved = json.loads(json.dumps(fixed.answer))
        moved['tables']['superficial']['rows'][0]['cells'][0]['column'] = 'perforator'  # Perforator veins' column
        cases = {
            # four keys hold no table, so nothing in them is labelled (lane B's B6j): the fixture's tags taken off
            'four keys, no tables': {key: value for key, value in without_tags(fixed.answer).items()
                                     if key != 'tables'},
            'a table the template lacks': dict(fixed.answer, tables={**fixed.answer['tables'], 'deep': {'rows': []}}),
            'a cell under another table\'s column': moved,
        }
        for case, answer in cases.items():
            changed = replay_answers.FixedDictation(template=fixed.template, segments=fixed.segments, answer=answer,
                                                    category=fixed.category)
            with self.subTest(case=case), tempfile.TemporaryDirectory() as folder, \
                    mock.patch.dict(replay_answers.FIXED, {'table': changed}):
                note_schema.read_answer(replay_answers.answer_json('table'))  # without its template: read
                with self.assertRaises(replay_answers.ReplayAnswerRefused):
                    replay_answers.store('table', folder)
                self.assertEqual(list(Path(folder).iterdir()), [])
        # the controls: the fixture as written is stored, under the request lane T's stage builds for it; and a misfit
        # naming a template the practice is not offered is stored too - the review reads it and never offers that
        # template (N10; tests/test_dictation_template_doors.py replays exactly such answers)
        misfit = replay_answers.FixedDictation(template=fixed.template, segments=fixed.segments, category=fixed.category,
                                               answer=dict(fixed.answer, template_fit={
                                                   'fits': False, 'better_template': 'gi.egd', 'why': 'Synthetic.'}))
        for case, given in (('as written', fixed), ('a misfit naming a template not offered', misfit)):
            with self.subTest(control=case), tempfile.TemporaryDirectory() as folder, \
                    mock.patch.dict(replay_answers.FIXED, {'table': given}):
                self.assertEqual(replay_answers.store('table', folder), replay_answers.request_for('table').sha256)
                # MOVED by lane B's B6j from note-answer@2: the table fixture's writer answers labelled (note-answer@3)
                self.assertEqual(replay_answers.checked('table')['schema'], 'note-answer@3')
