"""D700 (2026-12-06): the write_note stage writes an EMPTY answer again once, by itself (dictation.note.stage, step 10).

On a test copy with real voices and the live writer, two of seven live notes came back valid but empty - no item in any
section, nothing set aside, no fact answered - for perfectly heard short dictations, the writer's output almost all
thinking, and one Write it again gave a full note for the same request. Now the empty answer's run is recorded and
counted as every run is, nothing is stored, the dictation stays `writing`, and ONE write_note job is queued - what the
doctor's Write it again queues - which every guard of a send meets as it meets any write_note job; that job's own empty
answer is stored as today (the doctor sees empty_note), and nothing more is ever sent by itself.

Each test names the bad shape it fails on: an empty answer stored as the draft, written again twice, or written again
with no record of its run's cost or of the write again; a write again of an answer holding anything, of a refusal, of an
unreadable answer, of a max_tokens stop, or of an answer to a transcript with no word; a write again in another template
than the one written, for another person, past the ceiling or past any other guard of a send, or queued for a dictation
that no longer waits for its note; a doctor's Discard or Write it again that does not meet the write again as it meets
any write_note job; a stray job or draft. Synthetic data only; nothing leaves the process (the writer is
tests.test_dictation_stage's FakeWriter).
"""
from __future__ import annotations

import contextlib
import json
import tempfile
import threading
import time
from decimal import Decimal
from unittest import mock

from django.db import connection, transaction
from django.test import TransactionTestCase, override_settings

from dictation import jobs as dictation_jobs
from dictation import library, sweeps, views, worker
from dictation import models as dm
from dictation.note import compose, replay_answers, stage
from dictation.note import request as note_request
from dictation.note import schema as note_schema
from studio import audit
from studio.fable import client as fable_client
from studio.fable import pricing
from studio.models import AuditEvent
from tests import dictation_support as ds
from tests.test_dictation_api import doctor_client
from tests.test_dictation_note_request import n_stand_ins
from tests.test_dictation_stage import GO, NOW, UNITS, FakeWriter, StageCase, answered, message

EMPTY = {'template_fit': {'fits': True, 'better_template': '', 'why': ''}, 'sections': [], 'facts': [],
         'set_aside': []}
USAGE = {'input_tokens': 5815, 'output_tokens': 2805}  # C17B's empty answer (D700): its output almost all thinking
MARK = 'empty_retry_of'  # the write again's own params name the run whose answer was empty


def written(answer, *, stop='end_turn'):
    """The writer's final message holding ``answer`` (as JSON), ended with ``stop``."""
    return fable_client.message_outcome(message(json.dumps(answer), stop=stop, usage=dict(USAGE)), sent=True)


def holding(**parts):
    """An answer holding nothing but ``parts`` (sections, set_aside or facts)."""
    return {**json.loads(json.dumps(EMPTY)), **parts}


def sentence(text, segment='S1'):
    return {'text': text, 'sources': [{'segment': segment, 'words': ''}]}


class EmptyRetryCase(StageCase):
    def setUp(self):
        super().setUp()
        self.client = doctor_client(self.user)

    def queued(self, dictation=None):
        """The dictation's write_note jobs still queued."""
        return list(dm.DictationJob.objects.filter(dictation_id=(dictation or self.dictation).pk,
                                                   kind=dm.DictationJob.WRITE_NOTE, state=dm.DictationJob.QUEUED))

    def drafts(self, dictation=None):
        return list(dm.NoteDraft.objects.filter(dictation_id=(dictation or self.dictation).pk))

    def state(self, dictation=None):
        found = dm.Dictation.objects.get(pk=(dictation or self.dictation).pk)
        return found.state, found.failure_kind

    def loop(self, writer, job):
        """``job`` run by lane W's loop (claimed, run, settled), the note writer ``writer``: the job's end."""
        with mock.patch.object(note_request, 'writer', return_value=writer):
            if job.state != dm.DictationJob.RUNNING:
                claimed = worker.claim_next(NOW)
                self.assertEqual(claimed.pk if claimed is not None else None, job.pk)
                job = claimed
            return worker.run_job(job, now=NOW)

    def claimed(self, writer, dictation=None):
        """The next job lane W's loop claims (the write again, once its first job ended)."""
        with mock.patch.object(note_request, 'writer', return_value=writer):
            job = worker.claim_next(NOW)
        self.assertIsNotNone(job)
        self.assertEqual(job.dictation_id, (dictation or self.dictation).pk)
        return job

    def write_again(self, template, dictation=None):
        return self.client.post(f'/api/dictations/{(dictation or self.dictation).pk}/write-again',
                                json.dumps({'template': template}), content_type='application/json')

    def discard(self, dictation=None):
        return self.client.post(f'/api/dictations/{(dictation or self.dictation).pk}/discard')

    def fresh(self):
        """Another dictation of this doctor, waiting for its note: (dictation, its confirmed transcript, its job)."""
        dictation = self.writing_dictation(replay_answers.FIXED[self.fixed])
        return dictation, self.confirm(dictation, self.fixed), self.job_for(dictation)


class TheEmptyAnswerIsWrittenAgainOnceTests(EmptyRetryCase):
    def test_an_empty_answer_stores_nothing_keeps_writing_records_its_run_and_queues_one_write_again(self):
        writer = FakeWriter(self.dictation, [written(EMPTY)])
        outcome = self.run_stage(writer)
        [run] = self.note_runs()
        self.assertEqual((outcome.state, outcome.failure_kind, outcome.run_id, outcome.draft_id),
                         (dm.DictationJob.SUCCEEDED, '', str(run.pk), None))
        self.assertEqual(len(writer.sends), 1)
        self.assertEqual(self.drafts(), [])
        self.assertEqual(self.state(), (dm.Dictation.WRITING, ''))
        # the empty answer's run, recorded as every run is: priced from its usage and counted against the ceiling
        self.assertEqual((run.state, run.sent, run.usage), (dm.DictationRun.SUCCEEDED, True, USAGE))
        self.assertEqual(run.cost_units, note_request.usd_units(pricing.cost_usd(USAGE)))
        self.assertEqual(dictation_jobs.spent_units(self.dictation), run.cost_units)
        # ONE write_note job, what the doctor's Write it again queues: his, in the same template; named the write again
        [again] = self.queued()
        self.assertEqual((again.kind, again.requested_by_id, again.params),
                         (dm.DictationJob.WRITE_NOTE, self.user.pk,
                          {'template_id': self.template.id, 'template_version': self.template.version,
                           MARK: str(run.pk)}))
        events = list(AuditEvent.objects.filter(workspace=self.practice, event__startswith='dictation.note_')
                      .order_by('created_at', 'id').values_list('event', flat=True))
        self.assertEqual(events, ['dictation.note_counting', 'dictation.note_sending', 'dictation.note_finished',
                                  'dictation.note_empty_retry'])
        # its own row: ids, counts and hashes only (every value pinned here), never a word of the transcript or note
        row = AuditEvent.objects.get(event='dictation.note_empty_retry')
        words = sum(len(text.split()) for text in replay_answers.FIXED[self.fixed].segments)
        self.assertEqual(row.data, {
            'dictation': str(self.dictation.pk), 'job': str(self.job.pk), 'run': str(run.pk),
            'retry_job': str(again.pk), 'template': self.template.id, 'version': self.template.version,
            'words': words, 'sections': 0,
            'answer_sha256': note_schema.answer_sha256(note_schema.read_answer(json.dumps(EMPTY)))})

    def test_the_write_agains_own_empty_answer_is_stored_as_today_and_nothing_more_is_sent(self):
        writer = FakeWriter(self.dictation, [written(EMPTY), written(EMPTY), answered()])
        self.assertEqual(self.loop(writer, self.job), dm.DictationJob.SUCCEEDED)
        again = self.claimed(writer)
        self.assertEqual(again.params[MARK], str(self.note_runs()[0].pk))
        self.assertEqual(self.loop(writer, again), dm.DictationJob.SUCCEEDED)
        self.assertEqual(len(writer.sends), 2, 'never a third send')
        self.assertEqual(self.queued(), [])
        with mock.patch.object(note_request, 'writer', return_value=writer):
            self.assertIsNone(worker.claim_next(NOW))
        self.assertEqual(self.state(), (dm.Dictation.REVIEW, ''))
        [draft] = self.drafts()
        second = dm.DictationRun.objects.get(job=again)
        self.assertEqual((draft.run_id, draft.template_id), (second.pk, self.template.id))
        # the doctor sees empty_note, as today: Write it again, or discard it
        self.assertIn('empty_note', [item['kind'] for item in compose.load(self.dictation).evaluation.open])
        self.assertEqual(AuditEvent.objects.filter(event='dictation.note_empty_retry').count(), 1)
        self.assertEqual(AuditEvent.objects.filter(event='dictation.note_drafted').count(), 1)
        self.assertEqual(dictation_jobs.spent_units(self.dictation),
                         2 * note_request.usd_units(pricing.cost_usd(USAGE)))

    def test_the_loop_runs_the_write_again_as_any_write_note_job_in_the_same_pass(self):
        dm.DictationJob.objects.filter(pk=self.job.pk).update(state=dm.DictationJob.QUEUED)  # as the confirm queues it
        writer = FakeWriter(self.dictation, [written(EMPTY), answered()])
        # F2's sweeps stubbed, as the worker's own tests stub them: at this injected time their orphan sweep would
        # unlink every unnamed file of the default store (STATE_DIR/dictation), another run's included
        with mock.patch.object(note_request, 'writer', return_value=writer), \
                mock.patch('dictation.sweeps.run', return_value={}) as swept:
            counts = worker.tick(NOW)
        swept.assert_called_once_with(NOW)
        self.assertEqual(counts['jobs'], 2)
        self.assertEqual(len(writer.sends), 2)
        ends = dm.DictationJob.objects.filter(dictation=self.dictation).values_list('state', flat=True)
        self.assertEqual(sorted(ends), [dm.DictationJob.SUCCEEDED, dm.DictationJob.SUCCEEDED])
        self.assertEqual(self.state(), (dm.Dictation.REVIEW, ''))
        [draft] = self.drafts()
        self.assertEqual(draft.answer['sections'], note_schema.read_answer(
            replay_answers.answer_json(self.fixed))['sections'])

    def test_a_write_again_in_the_other_template_is_written_again_in_that_template(self):
        # the doctor's own Write it again as the other template (its job names it), answered empty
        dm.DictationJob.objects.filter(pk=self.job.pk).update(params={'template_id': 'gi.egd', 'template_version': 2})
        self.job.refresh_from_db()
        writer = FakeWriter(self.dictation, [written(EMPTY), answered('upper_endoscopy')])
        self.assertEqual(self.loop(writer, self.job), dm.DictationJob.SUCCEEDED)
        [again] = self.queued()
        [run] = self.note_runs()
        self.assertEqual(again.params, {'template_id': 'gi.egd', 'template_version': 2, MARK: str(run.pk)})
        self.assertEqual(self.loop(writer, again), dm.DictationJob.SUCCEEDED)
        self.assertEqual([request.template_ref for request in writer.sends], ['gi.egd@2', 'gi.egd@2'])
        [draft] = self.drafts()
        self.assertEqual((draft.template_id, draft.template_version), ('gi.egd', 2))

    def test_an_empty_answer_with_its_sections_listed_but_no_item_is_written_again(self):
        listed = holding(sections=[{'section': key, 'items': []} for key in ('procedure', 'findings')])
        writer = FakeWriter(self.dictation, [written(listed)])
        self.assertEqual(self.run_stage(writer).state, dm.DictationJob.SUCCEEDED)
        self.assertEqual(self.drafts(), [])
        self.assertEqual(len(self.queued()), 1)
        self.assertEqual(AuditEvent.objects.get(event='dictation.note_empty_retry').data['sections'], 2)


class EverythingElseIsUnchangedTests(EmptyRetryCase):
    def test_an_answer_holding_an_item_a_set_aside_entry_or_a_fact_is_stored_as_today(self):
        cases = {
            'an item': holding(sections=[{'section': 'procedure', 'items': [
                {'sentences': [sentence('Colonoscopy.')]}]}]),
            'a set-aside entry': holding(set_aside=[{'segment': 'S1', 'words': '', 'why': 'other', 'kept_as': []}]),
            'a fact answered': holding(facts=[{'fact': 'prep_quality', 'item': 0, 'status': 'not_dictated',
                                               'sources': [], 'missing': 'The preparation quality.'}]),
        }
        writer = FakeWriter(self.dictation, [written(answer) for answer in cases.values()])
        for name in cases:
            with self.subTest(holding=name):
                self.back_to_writing()
                outcome = self.run_stage(writer, self.job_for(self.dictation))
                self.assertEqual(outcome.state, dm.DictationJob.SUCCEEDED, outcome)
                self.assertIsNotNone(outcome.draft_id)
                self.assertEqual(self.state(), (dm.Dictation.REVIEW, ''))
                self.assertEqual(self.queued(), [])
        self.assertEqual(len(writer.sends), len(cases))
        self.assertFalse(AuditEvent.objects.filter(event='dictation.note_empty_retry').exists())

    def test_a_full_answer_a_refusal_a_max_tokens_stop_and_an_unreadable_answer_are_unchanged(self):
        cases = [
            (written(EMPTY, stop='refusal'), stage.DECLINED),
            (written(EMPTY, stop='max_tokens'), stage.TOO_LONG),
            (fable_client.message_outcome(message('{"sections": []}'), sent=True), stage.UNREADABLE),
            (fable_client.message_outcome(message('not json'), sent=True), stage.UNREADABLE),
            (fable_client.Outcome(state='failed', sent=True, failure_kind=stage.BUSY, http_status=529,
                                  usage={'input_tokens': 0, 'output_tokens': 0}), stage.BUSY),
        ]
        writer = FakeWriter(self.dictation, [outcome for outcome, _ in cases] + [answered()])
        for _, kind in cases:
            with self.subTest(kind=kind):
                self.back_to_writing()
                self.assert_failed(self.run_stage(writer, self.job_for(self.dictation)), kind)
                self.assertEqual(self.queued(), [])
        self.back_to_writing()
        full = self.run_stage(writer, self.job_for(self.dictation))
        self.assertEqual((full.state, self.state()), (dm.DictationJob.SUCCEEDED, (dm.Dictation.REVIEW, '')))
        self.assertEqual(self.queued(), [])
        self.assertEqual(len(writer.sends), len(cases) + 1)  # one send each, none repeated
        self.assertFalse(AuditEvent.objects.filter(event='dictation.note_empty_retry').exists())

    def test_a_transcript_with_no_word_is_never_written_again(self):
        dictation = self.writing_dictation(replay_answers.FIXED[self.fixed])
        text = '... -- !'  # punctuation only: no word's key (dictation.note.checks.word_key)
        dm.TranscriptVersion.objects.create(dictation=dictation, kind=dm.TranscriptVersion.DOCTOR, text=text,
                                            segments=[{'label': 'S1', 'text': text}], sha256=ds.sha(text),
                                            created_by=self.user)
        writer = FakeWriter(dictation, [written(EMPTY), written(EMPTY)])
        outcome = self.run_stage(writer, self.job_for(dictation))
        self.assertEqual(outcome.state, dm.DictationJob.SUCCEEDED)
        self.assertIsNotNone(outcome.draft_id, 'stored as today')
        self.assertEqual(self.state(dictation), (dm.Dictation.REVIEW, ''))
        self.assertEqual((self.queued(dictation), len(writer.sends)), ([], 1))
        self.assertFalse(AuditEvent.objects.filter(event='dictation.note_empty_retry').exists())


class EveryGuardHoldsForTheWriteAgainTests(EmptyRetryCase):
    def emptied(self):
        """A fresh dictation whose first answer was empty: (dictation, the writer, its write again, claimed)."""
        dictation, _transcript, job = self.fresh()
        writer = FakeWriter(dictation, [written(EMPTY), answered()])
        self.assertEqual(self.loop(writer, job), dm.DictationJob.SUCCEEDED)
        again = self.claimed(writer, dictation)
        return dictation, writer, again

    def test_the_ceiling_refuses_the_write_again_and_the_dictation_ends_as_at_the_ceiling(self):
        speech = ds.speech_run(self.dictation, now=NOW)
        worst = note_request.worst_case_usd(5_000)
        dm.DictationRun.objects.filter(pk=speech.pk).update(cost_units=int((Decimal(3) - worst) * UNITS))
        writer = FakeWriter(self.dictation, [written(EMPTY), answered()])
        self.assertEqual(self.loop(writer, self.job), dm.DictationJob.SUCCEEDED)  # the first send fits, just
        again = self.claimed(writer)
        self.assertEqual(self.loop(writer, again), dm.DictationJob.FAILED)
        again.refresh_from_db()
        self.assertEqual(again.error, stage.ERRORS[stage.CEILING])
        self.assertEqual(self.state(), (dm.Dictation.FAILED, stage.CEILING))
        self.assertEqual((len(writer.sends), len(self.note_runs()), self.drafts(), self.queued()), (1, 1, [], []))
        spent = dictation_jobs.spent_usd(self.dictation)
        self.assertGreater(spent + worst, Decimal(3))  # the empty answer's cost is what the write again could not fit

    def test_a_hold_an_unknown_run_dictation_switched_off_the_live_gate_and_a_failed_count_each_stop_it(self):
        def done(_):
            return contextlib.nullcontext()
        guards = (  # each (name, the kind it ends with, what stands while the write again runs)
            ('count', stage.BUSY, lambda dictation, writer: done(setattr(writer, 'counted', None))),
            ('live gate', stage.UNAVAILABLE, lambda dictation, writer: override_settings(NOTE_AUTHORIZATION_REF='')),
            ('switched off', stage.UNAVAILABLE,
             lambda dictation, writer: mock.patch('dictation.access.practice_on', return_value=False)),
            ('unknown run', stage.UNKNOWN,
             lambda dictation, writer: done(ds.speech_run(dictation, state=dm.DictationRun.UNKNOWN, now=NOW))),
            ('hold', stage.HOLD, lambda dictation, writer: done(dm.DictationHold.objects.create(
                account=dm.DictationRun.ANTHROPIC, reason='auth',
                run=dm.DictationRun.objects.filter(dictation=dictation).first()))),  # last: it stops every note send
        )
        for name, kind, guard in guards:
            with self.subTest(guard=name):
                dictation, writer, again = self.emptied()
                with mock.patch.object(note_request, 'writer', return_value=writer), guard(dictation, writer):
                    outcome = stage.write_note(again, now=NOW)
                self.assertEqual((outcome.state, outcome.failure_kind), (dm.DictationJob.FAILED, kind))
                self.assertEqual(self.state(dictation), (dm.Dictation.FAILED, kind))
                self.assertEqual((len(writer.sends), self.drafts(dictation)), (1, []))

    def test_a_dictation_that_no_longer_waits_for_its_note_gets_no_write_again(self):
        reader = note_schema.read_answer
        for name in ('failed meanwhile', 'discarded meanwhile'):
            with self.subTest(name=name):
                dictation, _transcript, job = self.fresh()

                def read_then_move(raw, dictation=dictation, name=name):
                    # between the answer's settle and its reading: the stale sweep's end of a job taken for dead, or
                    # the doctor's Discard (nothing is in flight then)
                    if name == 'failed meanwhile':
                        dm.Dictation.objects.filter(pk=dictation.pk).update(state=dm.Dictation.FAILED,
                                                                          failure_kind='failed')
                    else:
                        sweeps.discard(dm.Dictation.objects.get(pk=dictation.pk), self.user)
                    return reader(raw)
                writer = FakeWriter(dictation, [written(EMPTY)])
                with mock.patch.object(stage.note_schema, 'read_answer', side_effect=read_then_move):
                    outcome = self.run_stage(writer, job)
                self.assertEqual((outcome.state, outcome.error), (dm.DictationJob.CANCELLED, stage.NOT_WAITING))
                self.assertFalse(dm.DictationJob.objects.filter(dictation_id=dictation.pk,
                                                                state=dm.DictationJob.QUEUED).exists())
                self.assertFalse(dm.NoteDraft.objects.filter(dictation_id=dictation.pk).exists())
                if name == 'failed meanwhile':
                    self.assertEqual(self.state(dictation), (dm.Dictation.FAILED, 'failed'))
                else:
                    self.assertFalse(dm.Dictation.objects.filter(pk=dictation.pk).exists())
        self.assertFalse(AuditEvent.objects.filter(event='dictation.note_empty_retry').exists())


class TheDoctorsActsMeetItAsAnyWriteNoteTests(EmptyRetryCase):
    def test_his_discard_wins_over_a_queued_or_a_running_write_again_and_leaves_no_job_or_draft(self):
        for when in ('queued', 'running'):
            with self.subTest(when=when):
                dictation, _transcript, job = self.fresh()
                writer = FakeWriter(dictation, [written(EMPTY), answered()])
                self.assertEqual(self.loop(writer, job), dm.DictationJob.SUCCEEDED)
                again = self.queued(dictation)[0] if when == 'queued' else self.claimed(writer, dictation)
                response = self.discard(dictation)
                self.assertEqual((response.status_code, response.json()), (200, {'id': str(dictation.pk),
                                                                                  'discarded': True}))
                self.assertFalse(dm.Dictation.objects.filter(pk=dictation.pk).exists())
                self.assertFalse(dm.DictationJob.objects.filter(dictation_id=dictation.pk).exists())
                self.assertFalse(dm.NoteDraft.objects.filter(dictation_id=dictation.pk).exists())
                if when == 'running':  # the claimed job, run on: nothing to write for, nothing sent
                    with mock.patch.object(note_request, 'writer', return_value=writer):
                        outcome = stage.write_note(again, now=NOW)
                    self.assertEqual((outcome.state, outcome.error), (dm.DictationJob.CANCELLED, stage.NOT_WAITING))
                with mock.patch.object(note_request, 'writer', return_value=writer):
                    self.assertIsNone(worker.claim_next(NOW))
                self.assertEqual(len(writer.sends), 1)

    def test_his_discard_while_the_write_again_sends_is_refused_as_for_any_write_note_and_wins_after(self):
        refused, send = [], FakeWriter.send

        def send_and_discard(this, request):
            if len(this.sends) == 1:  # the write again's send: the doctor presses Discard meanwhile
                refused.append(self.discard())
            return send(this, request)
        writer = FakeWriter(self.dictation, [written(EMPTY), answered()])
        self.assertEqual(self.loop(writer, self.job), dm.DictationJob.SUCCEEDED)
        again = self.claimed(writer)
        with mock.patch.object(FakeWriter, 'send', send_and_discard):
            self.assertEqual(self.loop(writer, again), dm.DictationJob.SUCCEEDED)
        [response] = refused
        self.assertEqual((response.status_code, response.json()),
                         (409, {'error': views.SENTENCES['discard_while_writing'], 'details': {}}))
        self.assertEqual(self.state(), (dm.Dictation.REVIEW, ''))
        self.assertEqual(len(self.drafts()), 1)
        self.assertEqual(self.discard().status_code, 200)
        self.assertFalse(dm.Dictation.objects.filter(pk=self.dictation.pk).exists())

    def test_write_it_again_in_either_template_is_refused_while_it_is_queued_or_running_and_wins_once_it_ends(self):
        writer = FakeWriter(self.dictation, [written(EMPTY), written(EMPTY)])
        self.assertEqual(self.loop(writer, self.job), dm.DictationJob.SUCCEEDED)
        [again] = self.queued()
        for when in ('queued', 'running'):
            if when == 'running':
                self.assertEqual(self.claimed(writer).pk, again.pk)
            for template in ('gi.colonoscopy', 'gi.egd'):
                with self.subTest(when=when, template=template):
                    response = self.write_again(template)
                    self.assertEqual((response.status_code, response.json()['details']),
                                     (409, {'refusal': 'state'}))
                    self.assertEqual(dm.DictationJob.objects.filter(dictation=self.dictation).count(), 2)
        self.assertEqual(self.loop(writer, dm.DictationJob.objects.get(pk=again.pk)), dm.DictationJob.SUCCEEDED)
        self.assertEqual(self.state(), (dm.Dictation.REVIEW, ''))  # its empty answer stored: empty_note
        response = self.write_again('gi.egd')
        self.assertEqual(response.status_code, 200, response.content[:300])
        mine = dm.DictationJob.objects.get(pk=response.json()['job'])
        self.assertEqual(mine.params, {'template_id': 'gi.egd', 'template_version': 2})  # his own: no mark
        self.assertEqual(self.queued(), [mine])
        self.assertIsNone(compose.live_draft(dm.Dictation.objects.get(pk=self.dictation.pk)), 'its draft replaced')
        # the control: his own queued write_note meets his next press exactly so
        response = self.write_again('gi.colonoscopy')
        self.assertEqual((response.status_code, response.json()['details']), (409, {'refusal': 'state'}))
        self.assertEqual(self.queued(), [mine])


@override_settings(DICTATION='on', NOTE_MODE='live', NOTE_AUTHORIZATION_REF=GO, DICTATION_CEILING_USD='3')
class QueuedUnderTheLockTests(TransactionTestCase):
    """The write again is queued only under the dictation's lock (the lock Discard takes): a Discard pressed between the
    empty answer's settle and the write again is waited for, and the dictation it removed gets no job."""

    def test_a_discard_holding_the_lock_is_waited_for_and_wins(self):
        with contextlib.ExitStack() as stack:
            stack.enter_context(n_stand_ins())
            # the Discard's files are unlinked once it commits: a store of this test's own
            stack.enter_context(override_settings(STATE_DIR=stack.enter_context(tempfile.TemporaryDirectory())))
            practice = ds.practice()
            user, membership = ds.reviewer(practice)
            fixed = replay_answers.FIXED['colonoscopy']
            dictation = ds.dictation(membership, state=dm.Dictation.WRITING, template_id=fixed.template[0],
                                     template_version=fixed.template[1], now=NOW)
            dm.Dictation.objects.filter(pk=dictation.pk).update(template_sha256=library.load(*fixed.template).sha256)
            text = replay_answers.confirmed_text('colonoscopy')
            dm.TranscriptVersion.objects.create(dictation=dictation, kind=dm.TranscriptVersion.DOCTOR, text=text,
                                                segments=replay_answers.segment_rows('colonoscopy'),
                                                sha256=ds.sha(text), created_by=user)
            job = dm.DictationJob.objects.create(dictation=dictation, kind=dm.DictationJob.WRITE_NOTE,
                                                 state=dm.DictationJob.RUNNING, requested_by=user)
            held, ended, waited, threads = threading.Event(), {}, {}, []
            record = audit.record

            def discarder():
                try:
                    with transaction.atomic():
                        locked = dm.Dictation.objects.select_for_update().get(pk=dictation.pk)
                        held.set()
                        time.sleep(1.0)  # the stage reaches its write again while the lock is held
                        ended['discard'] = sweeps.discard(locked, user)
                finally:
                    connection.close()

            def recorded(workspace, event, **data):
                row = record(workspace, event, **data)
                if event == 'dictation.note_finished':  # the empty answer is settled: the doctor presses Discard
                    threads.append(threading.Thread(target=discarder))
                    threads[0].start()
                    self.assertTrue(held.wait(10))
                    waited['from'] = time.monotonic()
                return row
            stack.enter_context(mock.patch.object(audit, 'record', side_effect=recorded))
            writer = FakeWriter(dictation, [written(EMPTY)])
            with mock.patch.object(note_request, 'writer', return_value=writer):
                outcome = stage.write_note(job, now=NOW)
            seconds = time.monotonic() - waited['from']
            threads[0].join(10)
        self.assertEqual((outcome.state, outcome.error), (dm.DictationJob.CANCELLED, stage.NOT_WAITING))
        self.assertGreater(seconds, 0.5, 'the write again waited for the Discard holding the lock')
        self.assertIn('rows', ended['discard'])
        self.assertFalse(dm.Dictation.objects.filter(pk=dictation.pk).exists())
        self.assertFalse(dm.DictationJob.objects.filter(dictation_id=dictation.pk).exists())
        self.assertFalse(AuditEvent.objects.filter(event='dictation.note_empty_retry').exists())
        self.assertEqual(len(writer.sends), 1)
