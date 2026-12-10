"""D700 (2026-12-06): the write_note stage writes an EMPTY answer again once, by itself (dictation.note.stage, step 10).

On a test copy with real voices and the live writer, two of seven live notes came back valid but empty - no item in any
section, nothing set aside, no fact answered - for perfectly heard short dictations, the writer's output almost all
thinking, and one Write it again gave a full note for the same request. Now the empty answer's run is recorded and
counted as every run is, nothing is stored, the dictation stays `writing`, and ONE write_note job is queued - what the
doctor's Write it again queues - which every guard of a send meets as it meets any write_note job; that job's own empty
answer is stored as today (the doctor sees empty_note), and nothing more is ever sent by itself.

Round 1 of D700's refutation set its edges: EMPTY is read at the sentence - an item holding no sentence prints nothing -
and its facts are not read (NOTE_SYSTEM accounts for each word by a sentence or set_aside alone); an empty MISFIT is
stored as today, its fit item putting the choice of note type to the doctor (V1-D-21); a write again the ceiling would
refuse is never queued (the empty answer is stored as today); a write again that ends without an answer ends the
dictation as any write_note does; and the guides that state the house rule name its one exception.

Round 2 read a set-aside entry as the review locates one - its segment named, its words found there as one run of word
keys (blank words: the whole segment): an entry the review locates nowhere (an unknown or blank segment label, words its
segment does not hold as one run) is dropped from the review, so an answer of such entries alone is EMPTY too. Its tests
also pin what round 1's controls left to chance: a sentence in any item of any section, facts that answer anything and
cite anything, words only after segments holding none - and the Owner directive, whose DS-D-12 records D700's one
exception in an entry appended below its own kept words.

Round 3 (the lead's D712) says exactly what the stage reads: an answer is EMPTY exactly when its review would hold no
sentence and no set-aside entry. A set-aside entry the review locates - a word or a mark of punctuation, such as "..." -
is one it shows on its list (under its reason: Filler for one set aside as filler), so that answer is stored with
empty_note, as every answer was before D700. Its tests pin an entry the review locates wherever it stands among entries
it locates nowhere (first, last, between), and entries whose every word the transcript holds but not as one run of the
segment their label names (a later segment's words, two words out of order), which the review locates nowhere; and the
Owner directive's guard reads its RULINGS.md row wherever scripts/rotate-ledger.sh may leave it (the head, or any
archive under docs/foundation/rulings/).

Each test names the bad shape it fails on: an empty answer stored as the draft, written again twice, or written again
with no record of its run's cost or of the write again; an answer whose items hold no sentence, of facts alone (whatever
they answer or cite), or of set-aside entries the review locates nowhere (naming no word of the transcript, or words
their segment does not hold as one run), stored where an empty one is written again; a write again of an answer holding
a sentence (in any item of any section) or a set-aside entry its review would hold (wherever it stands among entries it
locates nowhere), of a refusal, of an unreadable answer, of a max_tokens stop, of an empty misfit, or of an answer to a
transcript with no word (and none for a transcript of one word, or of words only after segments of none); a write again
in another template than the one written, for another person, past the ceiling or past any other guard of a send, queued
when the ceiling must refuse it (or not queued one unit inside it), or queued for a dictation that no longer waits for
its note; a write again that ends without an answer and leaves anything but the end any write_note's has; a doctor's
Discard or Write it again that does not meet the write again as it meets any write_note job; a stray job or draft; a
guide that still says no paid request is ever sent again or says EMPTY otherwise than the stage reads it, or an Owner
directive whose DS-D-12 is rewritten or not amended, or whose amendment is indexed by no row, or by more than one, in
RULINGS.md and its archives.
Lane B's B1, T10 (BUILD-PLAN 3.4, 5.1): a table template's answer (vein.duplex@3) needs no change of D700's - its
rows are stored as items whose cells are sentences, so an answer of rows alone (even one row) is stored after one
send, and an answer whose tables hold no row, and nothing else, is EMPTY and written again once.
Synthetic data only; nothing leaves the process (the writer is tests.test_dictation_stage's FakeWriter).
"""
from __future__ import annotations

import contextlib
import json
import tempfile
import threading
import time
from decimal import Decimal
from unittest import mock

from django.conf import settings
from django.db import connection, transaction
from django.test import SimpleTestCase, TransactionTestCase, override_settings

from dictation import jobs as dictation_jobs
from dictation import library, sweeps, views, worker
from dictation import models as dm
from dictation.note import checks, compose, replay_answers, stage
from dictation.note import labels as note_labels
from dictation.note import request as note_request
from dictation.note import schema as note_schema
from studio import audit
from studio.fable import client as fable_client
from studio.fable import pricing
from studio.models import AuditEvent
from tests import dictation_support as ds
from tests import dictation_table_support as tables
from tests.test_dictation_api import doctor_client, machine_transcript
from tests.test_dictation_note_request import n_stand_ins
from tests.test_dictation_stage import GO, NOW, UNITS, FakeWriter, StageCase, answered, message

EMPTY = {'template_fit': {'fits': True, 'better_template': '', 'why': ''}, 'sections': [], 'facts': [],
         'set_aside': []}
USAGE = {'input_tokens': 5815, 'output_tokens': 2805}  # C17B's empty answer (D700): its output almost all thinking
MARK = 'empty_retry_of'  # the write again's own params name the run whose answer was empty
EGD = 'gi.egd'  # the other note type a GI practice is offered beside the colonoscopy (version 2)
# round 3 (the lead's D712): EMPTY as the stage reads it, said in these words wherever it is said - ARCHITECTURE.md's
# Truth rule 2, the stage's docstring and the DS-D-12 amendment - and never again as "names a word"
EMPTY_SAID = 'whose review would hold no sentence and no set-aside entry'
LOCATED_SAID = ('set-aside entry the review locates - a word or a mark of punctuation, such as "..." - is one it '
                'shows on its list (under its reason: Filler for one set aside as filler), so that answer is stored '
                'with empty_note, as every answer was before D700')
NAMES_A_WORD = 'set-aside entry that names a word'


def written(answer, *, stop='end_turn'):
    """The writer's final message holding ``answer`` (as JSON), ended with ``stop``."""
    return fable_client.message_outcome(message(json.dumps(answer), stop=stop, usage=dict(USAGE)), sent=True)


def holding(**parts):
    """An answer holding nothing but ``parts`` (sections, set_aside, facts or its template_fit)."""
    return {**json.loads(json.dumps(EMPTY)), **parts}


def sentence(text, segment='S1'):
    return {'text': text, 'sources': [{'segment': segment, 'words': ''}]}


def aside_entry(segment, words, why='filler', kept_as=()):
    """A set-aside entry naming ``words`` of the segment labelled ``segment`` ('' words: the whole segment)."""
    return {'segment': segment, 'words': words, 'why': why, 'kept_as': [dict(source) for source in kept_as]}


def keyed(text):
    """How many words of ``text`` have a word's key (dictation.note.checks.word_key): the stage's words."""
    return sum(1 for token in text.split() if checks.word_key(token))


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

    def retry_rows(self, dictation=None):
        """The `dictation.note_empty_retry` audit rows of the dictation."""
        pk = str((dictation or self.dictation).pk)
        return [row for row in AuditEvent.objects.filter(event='dictation.note_empty_retry').order_by('id')
                if row.data.get('dictation') == pk]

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

    def with_segments(self, segments):
        """Another dictation of this doctor, waiting for its note, whose confirmed transcript holds ``segments`` as
        given (TranscriptVersion.segments): (dictation, its job)."""
        dictation = self.writing_dictation(replay_answers.FIXED[self.fixed])
        text = ' '.join(row['text'] if isinstance(row, dict) else row for row in segments)
        dm.TranscriptVersion.objects.create(dictation=dictation, kind=dm.TranscriptVersion.DOCTOR, text=text,
                                            segments=segments, sha256=ds.sha(text), created_by=self.user)
        return dictation, self.job_for(dictation)

    def assert_written_again(self, dictation, writer, outcome, answer):
        """``outcome`` the end of the dictation's first job, its EMPTY ``answer`` written again once: nothing stored,
        still `writing`, ONE write again queued naming the run, its audit row, one send."""
        [run] = self.note_runs(dictation)
        self.assertEqual((outcome.state, outcome.draft_id), (dm.DictationJob.SUCCEEDED, None))
        self.assertEqual((self.drafts(dictation), self.state(dictation)), ([], (dm.Dictation.WRITING, '')))
        [again] = self.queued(dictation)
        self.assertEqual(again.params, {'template_id': self.template.id, 'template_version': self.template.version,
                                        MARK: str(run.pk)})
        [row] = self.retry_rows(dictation)
        self.assertEqual((row.data['run'], row.data['sections']), (str(run.pk), len(answer['sections'])))
        self.assertEqual(len(writer.sends), 1)
        return again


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
        # D734: the write again's own request - this one's text form - counted at its queueing, its row first
        self.assertEqual(events, ['dictation.note_counting', 'dictation.note_sending', 'dictation.note_finished',
                                  'dictation.note_counting', 'dictation.note_empty_retry'])
        # its own row: ids, counts, hashes and the form the write again is sent in only (every value pinned here),
        # never a word of the transcript or note
        row = AuditEvent.objects.get(event='dictation.note_empty_retry')
        words = sum(len(text.split()) for text in replay_answers.FIXED[self.fixed].segments)
        self.assertEqual(row.data, {
            'dictation': str(self.dictation.pk), 'job': str(self.job.pk), 'run': str(run.pk),
            'retry_job': str(again.pk), 'template': self.template.id, 'version': self.template.version,
            'words': words, 'sections': 0,
            'answer_sha256': note_schema.answer_sha256(note_schema.read_answer(json.dumps(EMPTY))), 'form': 'text'})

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
        dm.DictationJob.objects.filter(pk=self.job.pk).update(params={'template_id': EGD, 'template_version': 2})
        self.job.refresh_from_db()
        writer = FakeWriter(self.dictation, [written(EMPTY), answered('upper_endoscopy')])
        self.assertEqual(self.loop(writer, self.job), dm.DictationJob.SUCCEEDED)
        [again] = self.queued()
        [run] = self.note_runs()
        self.assertEqual(again.params, {'template_id': EGD, 'template_version': 2, MARK: str(run.pk)})
        self.assertEqual(self.loop(writer, again), dm.DictationJob.SUCCEEDED)
        self.assertEqual([request.template_ref for request in writer.sends], ['gi.egd@2', 'gi.egd@2'])
        [draft] = self.drafts()
        self.assertEqual((draft.template_id, draft.template_version), (EGD, 2))

    def test_an_empty_answer_with_its_sections_listed_but_no_item_is_written_again(self):
        listed = holding(sections=[{'section': key, 'items': []} for key in ('procedure', 'findings')])
        writer = FakeWriter(self.dictation, [written(listed)])
        self.assertEqual(self.run_stage(writer).state, dm.DictationJob.SUCCEEDED)
        self.assertEqual(self.drafts(), [])
        self.assertEqual(len(self.queued()), 1)
        self.assertEqual(AuditEvent.objects.get(event='dictation.note_empty_retry').data['sections'], 2)

    def test_an_answer_whose_items_hold_no_sentence_is_written_again(self):
        # round 1 (the predicate lens): an item holding no sentence prints nothing - the checks print sentences only -
        # so an answer whose items hold none accounts for no word, as an empty one does; stored, it got exactly the
        # review a stored empty answer gets, with no write again. Every section of the template with one such item,
        # and one section with two.
        keys = [section.key for section in self.template.sections]
        shapes = {
            'every section': holding(sections=[{'section': key, 'items': [{'sentences': []}]} for key in keys]),
            'one section': holding(sections=[{'section': keys[0], 'items': [{'sentences': []}, {'sentences': []}]}]),
        }
        for name, answer in shapes.items():
            with self.subTest(shape=name):
                dictation, _transcript, job = self.fresh()
                writer = FakeWriter(dictation, [written(answer)])
                self.assert_written_again(dictation, writer, self.run_stage(writer, job), answer)

    def test_an_answer_of_facts_alone_is_written_again(self):
        # round 1 (the predicate lens): a fact answer accounts for no word - NOTE_SYSTEM accounts for each word by a
        # sentence or set_aside alone - and an answer of facts alone prints nothing; stored, it got the empty answer's
        # review with no write again. Every fact of the template answered not_dictated (a finding fact for an item 1
        # the answer does not hold), and one fact alone.
        facts = [{'fact': fact.key, 'item': 0 if fact.scope == 'note' else 1, 'status': 'not_dictated', 'sources': [],
                  'missing': 'Not said.'} for fact in self.template.facts]
        shapes = {'every fact': holding(facts=facts), 'one fact': holding(facts=facts[:1])}
        for name, answer in shapes.items():
            with self.subTest(shape=name):
                dictation, _transcript, job = self.fresh()
                writer = FakeWriter(dictation, [written(answer)])
                self.assert_written_again(dictation, writer, self.run_stage(writer, job), answer)

    def test_a_one_word_transcript_answered_empty_is_written_again_once(self):
        # round 1 (the predicate lens): a transcript of one word has words - the edge of "a transcript with words",
        # which the 96-word fixture alone left open (any rule that counted more than one word passed)
        dictation = self.writing_dictation(replay_answers.FIXED[self.fixed])
        text = 'Synthetic'  # one segment holding one word
        dm.TranscriptVersion.objects.create(dictation=dictation, kind=dm.TranscriptVersion.DOCTOR, text=text,
                                            segments=[{'label': 'S1', 'text': text}], sha256=ds.sha(text),
                                            created_by=self.user)
        writer = FakeWriter(dictation, [written(EMPTY)])
        self.assert_written_again(dictation, writer, self.run_stage(writer, self.job_for(dictation)), EMPTY)
        [row] = self.retry_rows(dictation)
        self.assertEqual(row.data['words'], 1)

    def test_an_answer_whose_set_aside_entries_name_no_word_of_the_transcript_is_written_again(self):
        # round 2 (the predicate lens): "nothing set aside" was read as an empty list, so an entry naming no word of the
        # transcript - an unknown or blank segment label, words its segment does not hold - made the answer not EMPTY:
        # stored with no write again, though the review drops such an entry (dictation.note.checks: it locates
        # nothing) and the doctor got exactly the stored empty answer's review. An entry is read as the review reads
        # it, at its segment and words; its kept_as is never located.
        rows = replay_answers.segment_rows(self.fixed)
        transcript = checks.Transcript.read(rows)
        shapes = {
            'an unknown segment label': [aside_entry('S404', '')],
            'a blank segment label': [aside_entry('', '', 'other')],
            'words its segment does not hold': [aside_entry(rows[0]['label'], 'qqqv zzqv')],
            'such words, its kept_as naming a whole segment': [aside_entry(
                rows[6]['label'], 'zzqv', 'self_correction', [{'segment': rows[0]['label'], 'words': ''}])],
            'two such entries': [aside_entry('S0', '', 'repetition'), aside_entry(rows[2]['label'], 'qqqv',
                                                                                   'spoken_command')],
        }
        for name, entries in shapes.items():
            with self.subTest(shape=name):
                # the shape: each entry locates nothing in the transcript, as the review locates one
                self.assertEqual([checks.occurrences(transcript, entry) for entry in entries], [[]] * len(entries))
                dictation, _transcript, job = self.fresh()
                answer = holding(set_aside=entries)
                writer = FakeWriter(dictation, [written(answer)])
                self.assert_written_again(dictation, writer, self.run_stage(writer, job), answer)

    def test_an_answer_holding_no_sentence_is_written_again_exactly_when_its_review_would_hold_no_set_aside_entry(self):
        # the stage's reading against the review's own (dictation.note.checks.evaluate, from the same stored answer
        # and transcript): an answer holding no sentence is written again exactly when its review would hold no
        # set-aside entry - so no answer stored as holding something gets an empty answer's review, and no set-aside
        # entry the review would show is thrown away by a write again. A segment of punctuation only is one of the
        # review's words: an entry setting it aside is shown, so that answer is stored.
        rows = replay_answers.segment_rows(self.fixed)
        first, second, last = rows[0]['label'], rows[1]['label'], rows[-1]['label']
        ellipsis = [{'label': 'S1', 'text': '...'}, {'label': 'S2', 'text': 'Synthetic words here.'}]
        corpus = (  # (name, the transcript's segments, the set-aside entries, its review holds a set-aside entry)
            ('nothing set aside', rows, [], False),
            ('an unknown segment label', rows, [aside_entry('S404', '')], False),
            ('a blank segment label', rows, [aside_entry('', '')], False),
            ('words its segment does not hold', rows, [aside_entry(first, 'qqqv')], False),
            ('the whole first segment', rows, [aside_entry(first, '')], True),
            ('the whole last segment', rows, [aside_entry(last, '')], True),
            ('the first word of the second segment', rows, [aside_entry(second, rows[1]['text'].split()[0])], True),
            ('one naming no word, then one naming a segment', rows, [aside_entry('S404', ''), aside_entry(first, '')],
             True),
            # held STORED on purpose (the lead's D712, round 3): the review locates this entry - a mark of punctuation,
            # no word's key - and shows it on its list (under its reason), so the answer is stored with empty_note, as
            # every answer was before D700; the predicate is EMPTY exactly when the review would hold no sentence and
            # no set-aside entry (round 2's re-check: 4,500 answers, no difference), and both live empty answers had
            # nothing set aside
            ('a segment of punctuation only', ellipsis, [aside_entry('S1', '')], True),
        )
        for name, segments, entries, held in corpus:
            with self.subTest(set_aside=name):
                answer = holding(set_aside=entries)
                review = checks.evaluate(self.template, note_schema.read_answer(json.dumps(answer)), segments)
                self.assertTrue(review.readable, review.reason)
                self.assertEqual(any(entry.kind == checks.SET_ASIDE for entry in review.entries), held)  # the corpus
                dictation, job = self.with_segments(segments)
                writer = FakeWriter(dictation, [written(answer)])
                self.assertEqual(self.run_stage(writer, job).state, dm.DictationJob.SUCCEEDED)
                self.assertEqual((len(writer.sends), len(self.drafts(dictation)), len(self.queued(dictation)),
                                  len(self.retry_rows(dictation))), (1, 1, 0, 0) if held else (1, 0, 1, 1))

    def test_an_entry_whose_words_its_segment_does_not_hold_as_one_run_is_located_nowhere_and_written_again_once(self):
        # round 3 (the lead's D712, from round 2's re-check): round 2's pins read only entries naming no word at all -
        # an unknown or blank label, words no segment holds - so a reading that looked for an entry's words in ANY
        # segment, or as a BAG of its segment's word keys (their order and adjacency dropped), passed the whole
        # dictation suite, and stored with no write again an answer whose review is an EMPTY answer's. The review
        # locates an entry's words as ONE run of word keys in the segment its label names. Two entries whose every word
        # the transcript holds: a later segment's words under the first segment's label, and two words of the first
        # segment in an order it does not hold. Each answer is written again once, and the write again's own answer -
        # the same - is stored as today: its review is that of an EMPTY answer stored after its write again (empty_note,
        # nothing set aside), and nothing more is sent.
        rows = replay_answers.segment_rows(self.fixed)
        transcript = checks.Transcript.read(rows)
        keys = {word.key for word in transcript.words}
        first = rows[0]['text'].split()
        shapes = {
            "a later segment's words under the first segment's label": aside_entry(rows[0]['label'], rows[1]['text']),
            'two words of the first segment, in an order it does not hold': aside_entry(rows[0]['label'],
                                                                                         f'{first[-1]} {first[0]}'),
        }

        def stored_after_its_write_again(answer):
            """A fresh dictation whose first answer and whose write again's answer are both ``answer``: the review of
            the draft stored (lane W's loop runs both jobs)."""
            dictation, _transcript, job = self.fresh()
            writer = FakeWriter(dictation, [written(answer), written(answer)])
            self.assertEqual(self.loop(writer, job), dm.DictationJob.SUCCEEDED)
            # written again once: nothing stored, still writing, ONE write again naming the run, its row, one send
            [run] = self.note_runs(dictation)
            self.assertEqual((self.drafts(dictation), self.state(dictation), len(writer.sends)),
                             ([], (dm.Dictation.WRITING, ''), 1))
            [again] = self.queued(dictation)
            self.assertEqual(again.params, {'template_id': self.template.id, 'template_version': self.template.version,
                                            MARK: str(run.pk)})
            self.assertEqual(len(self.retry_rows(dictation)), 1)
            # the write again's own answer, stored as today: review, its draft, never a third send
            self.assertEqual(self.loop(writer, self.claimed(writer, dictation)), dm.DictationJob.SUCCEEDED)
            self.assertEqual((len(writer.sends), self.queued(dictation), self.state(dictation)),
                             (2, [], (dm.Dictation.REVIEW, '')))
            [draft] = self.drafts(dictation)
            self.assertEqual(draft.run_id, dm.DictationRun.objects.get(job=again).pk)
            with mock.patch.object(note_request, 'writer', return_value=writer):
                self.assertIsNone(worker.claim_next(NOW))
            return compose.load(dm.Dictation.objects.get(pk=dictation.pk)).evaluation

        today = stored_after_its_write_again(EMPTY)  # an EMPTY answer's: empty_note, nothing set aside
        self.assertIn('empty_note', [item['kind'] for item in today.open])
        self.assertEqual([entry for entry in today.entries if entry.kind == checks.SET_ASIDE], [])
        empty_review = checks.evaluate(self.template, note_schema.read_answer(json.dumps(EMPTY)), rows).review()
        for name, entry in shapes.items():
            with self.subTest(shape=name):
                # the shape: every word of the entry is a word the transcript holds, and the review locates it nowhere,
                # so the review of its answer is an EMPTY answer's
                self.assertTrue(all(checks.word_key(token) in keys for token in entry['words'].split()))
                self.assertEqual(checks.occurrences(transcript, entry), [])
                answer = holding(set_aside=[entry])
                self.assertEqual(checks.evaluate(self.template, note_schema.read_answer(json.dumps(answer)),
                                                 rows).review(), empty_review)
                stored = stored_after_its_write_again(answer)
                self.assertEqual([item for item in stored.entries if item.kind == checks.SET_ASIDE], [])
                self.assertEqual(stored.review(), today.review())

    def test_an_answer_of_facts_alone_is_written_again_whatever_its_facts_answer_or_cite(self):
        # round 2 (the identity-claims lens): "facts are not read" was pinned with facts answered not_dictated and
        # citing nothing, so a reading that took a fact answered dictated, or one citing a source, as content passed
        # the suite - and stored the realistic facts-only answer with no write again. Every fact of the template
        # answered each status in turn, citing the first segment; dictated citing nothing; the statuses mixed; and
        # dictated facts beside items holding no sentence.
        label = replay_answers.segment_rows(self.fixed)[0]['label']

        def facts(status, *, cite=True, mixed=False):
            return [{'fact': fact.key, 'item': 0 if fact.scope == 'note' else 1,
                     'status': note_schema.STATUS[number % len(note_schema.STATUS)] if mixed else status,
                     'sources': [{'segment': label, 'words': ''}] if cite else [], 'missing': ''}
                    for number, fact in enumerate(self.template.facts)]
        keys = [section.key for section in self.template.sections]
        shapes = {f'{status}, citing a segment': holding(facts=facts(status)) for status in note_schema.STATUS}
        shapes['dictated, citing nothing'] = holding(facts=facts('dictated', cite=False))
        shapes['every status in turn, citing a segment'] = holding(facts=facts('', mixed=True))
        shapes['dictated, citing a segment, beside items holding no sentence'] = holding(
            sections=[{'section': key, 'items': [{'sentences': []}]} for key in keys], facts=facts('dictated'))
        for name, answer in shapes.items():
            with self.subTest(facts=name):
                dictation, _transcript, job = self.fresh()
                writer = FakeWriter(dictation, [written(answer)])
                self.assert_written_again(dictation, writer, self.run_stage(writer, job), answer)

    def test_an_empty_answer_to_words_only_after_segments_holding_none_is_written_again_once(self):
        # round 2 (the identity-claims lens): "a transcript with words" was pinned with one segment alone, so a reading
        # of the first segment alone passed the suite. Words only after a first segment of none (no word's key,
        # dictation.note.checks.word_key): two segments, and three with the word in the last; the audit counts them.
        for texts, words in ((('...', 'Synthetic words here.'), 3), (('...', '-- !', 'Synthetic.'), 1)):
            with self.subTest(segments=len(texts)):
                self.assertEqual([keyed(text) for text in texts], [0] * (len(texts) - 1) + [words])  # the shape
                dictation, job = self.with_segments([{'label': f'S{number}', 'text': text}
                                                     for number, text in enumerate(texts, 1)])
                writer = FakeWriter(dictation, [written(EMPTY)])
                self.assert_written_again(dictation, writer, self.run_stage(writer, job), EMPTY)
                [row] = self.retry_rows(dictation)
                self.assertEqual(row.data['words'], words)

    def test_through_his_own_confirm_words_after_an_ellipsis_are_words_and_an_empty_answer_is_written_again(self):
        # the shape is the doctor's own: his confirm cuts a segment after '...' (dictation.views.doctor_transcript), so
        # '... Synthetic words here.' is stored as a segment of no word and one of three; his confirm's job, run by
        # lane W's loop, answered EMPTY, is written again once, and the write again's answer is his draft
        fixed = replay_answers.FIXED[self.fixed]
        dictation = ds.dictation(self.membership, state=dm.Dictation.TRANSCRIBED, template_id=fixed.template[0],
                                 template_version=fixed.template[1], now=NOW)
        dm.Dictation.objects.filter(pk=dictation.pk).update(template_sha256=self.template.sha256)
        words = '... Synthetic words here.'
        machine = machine_transcript(dictation, words)
        response = self.client.post(f'/api/dictations/{dictation.pk}/transcript',
                                    json.dumps({'text': words, 'machine_sha256': machine.sha256}),
                                    content_type='application/json')
        self.assertEqual(response.status_code, 201, response.content[:300])
        confirmed = dm.TranscriptVersion.objects.get(dictation=dictation, kind=dm.TranscriptVersion.DOCTOR)
        self.assertEqual([keyed(row['text']) for row in confirmed.segments], [0, 3])
        [first] = self.queued(dictation)
        writer = FakeWriter(dictation, [written(EMPTY), answered()])
        self.assertEqual(self.loop(writer, first), dm.DictationJob.SUCCEEDED)
        [row] = self.retry_rows(dictation)
        self.assertEqual(row.data['words'], 3)
        [again] = self.queued(dictation)
        self.assertEqual(again.params[MARK], str(dm.DictationRun.objects.get(job=first).pk))
        self.assertEqual(self.loop(writer, again), dm.DictationJob.SUCCEEDED)
        self.assertEqual((len(writer.sends), self.state(dictation)), (2, (dm.Dictation.REVIEW, '')))
        [draft] = self.drafts(dictation)
        self.assertEqual(draft.run_id, dm.DictationRun.objects.get(job=again).pk)


class EverythingElseIsUnchangedTests(EmptyRetryCase):
    def test_an_answer_holding_a_sentence_or_a_set_aside_entry_is_stored_as_today(self):
        held = {'sentences': [sentence('Colonoscopy.')]}
        aside = [{'segment': 'S1', 'words': '', 'why': 'other', 'kept_as': []}]
        facts = [{'fact': 'prep_quality', 'item': 0, 'status': 'not_dictated', 'sources': [],
                  'missing': 'The preparation quality.'}]
        cited = [{'fact': fact.key, 'item': 0 if fact.scope == 'note' else 1, 'status': 'dictated',
                  'sources': [{'segment': 'S1', 'words': ''}], 'missing': ''} for fact in self.template.facts]
        cases = {
            'a sentence': holding(sections=[{'section': 'procedure', 'items': [held]}]),
            'a set-aside entry': holding(set_aside=aside),
            'a sentence beside items holding none': holding(sections=[
                {'section': 'procedure', 'items': [{'sentences': []}, held]}, {'section': 'findings', 'items': [
                    {'sentences': []}]}]),
            'items holding no sentence, and a set-aside entry': holding(
                sections=[{'section': 'procedure', 'items': [{'sentences': []}]}], set_aside=aside),
            'facts, and a set-aside entry': holding(facts=facts, set_aside=aside),
            # round 2: facts answered dictated, each citing a segment, beside a set-aside entry (stored: the entry)
            'facts answered dictated, citing a segment, and a set-aside entry': holding(facts=cited, set_aside=aside),
            # round 2: an entry naming no word read first, then one naming a whole segment (every entry is read)
            'an entry naming no word, then one naming a segment': holding(set_aside=[aside_entry('S404', ''), *aside]),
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

    def test_a_set_aside_entry_the_review_locates_is_read_wherever_it_stands_among_entries_it_locates_nowhere(self):
        # round 3 (the lead's D712, from round 2's re-check): every control held its entry naming words LAST, after one
        # naming none, so a reading of the last entry alone - what a loop does that assigns each entry's answer in turn
        # instead of joining them - passed the whole dictation suite, and threw away an answer whose review shows an
        # entry: the dictation stayed writing with no draft, and a second paid send followed. An entry naming words
        # first and one naming none after it, the reverse of each, and one between two naming none: each stored after
        # ONE send, the review of its draft holding that one entry, nothing queued.
        rows = replay_answers.segment_rows(self.fixed)
        transcript = checks.Transcript.read(rows)
        first, second, last = rows[0]['label'], rows[1]['label'], rows[-1]['label']
        whole_first, a_word_of_second = aside_entry(first, '', 'other'), aside_entry(second, rows[1]['text'].split()[0])
        unknown, not_held = aside_entry('S404', ''), aside_entry(first, 'qqqv zzqv')
        shapes = {
            'the whole first segment, then an unknown label': [whole_first, unknown],
            'the first word of the second segment, then words its segment does not hold': [a_word_of_second, not_held],
            'an unknown label, then the whole first segment': [unknown, whole_first],
            'words its segment does not hold, then the first word of the second segment': [not_held, a_word_of_second],
            'the whole last segment, between a blank label and an unknown one': [aside_entry('', '', 'other'),
                                                                                 aside_entry(last, ''), unknown],
        }
        for name, entries in shapes.items():
            with self.subTest(set_aside=name):
                located = [bool(checks.occurrences(transcript, entry)) for entry in entries]
                self.assertEqual(located.count(True), 1)  # the shape: one entry the review locates, the rest nowhere
                dictation, _transcript, job = self.fresh()
                writer = FakeWriter(dictation, [written(holding(set_aside=entries))])
                outcome = self.run_stage(writer, job)
                self.assertEqual((outcome.state, len(writer.sends), len(self.drafts(dictation)), self.state(dictation),
                                  self.queued(dictation), self.retry_rows(dictation)),
                                 (dm.DictationJob.SUCCEEDED, 1, 1, (dm.Dictation.REVIEW, ''), [], []))
                [draft] = self.drafts(dictation)
                self.assertEqual(outcome.draft_id, draft.pk)
                review = compose.load(dm.Dictation.objects.get(pk=dictation.pk)).evaluation
                self.assertEqual([entry.reason for entry in review.entries if entry.kind == checks.SET_ASIDE],
                                 [entries[located.index(True)]['why']])

    def test_an_empty_misfit_is_stored_as_today_and_its_fit_item_puts_the_note_type_to_the_doctor(self):
        # round 1 (the state lens): written again in the note type the writer had just rejected, an empty misfit lost
        # that judgment whenever the second answer said it fits - the review then showed no fit item and offered no
        # other type - and the named type was refused (409 `state`) while the write again waited. A misfit is read as
        # the review reads it (checks.misfit): stored as today, one send, review, its fit item (naming the other type
        # the practice is offered) beside empty_note, and Write it again in that type answered at once (V1-D-21).
        shapes = (  # (fits, better_template, the fit item's kind)
            (False, EGD, 'other'), (True, EGD, 'other'), (False, '', 'none'), (False, self.template.id, 'none'))
        for fits, better, kind in shapes:
            with self.subTest(fits=fits, better_template=better):
                dictation, _transcript, job = self.fresh()
                answer = holding(template_fit={'fits': fits, 'better_template': better, 'why': 'Synthetic.'})
                writer = FakeWriter(dictation, [written(answer)])
                self.assertEqual(self.loop(writer, job), dm.DictationJob.SUCCEEDED)  # run and settled by lane W
                drafts = self.drafts(dictation)
                self.assertEqual(len(drafts), 1, 'stored as today')
                self.assertEqual(drafts[0].run_id, dm.DictationRun.objects.get(job=job).pk)
                self.assertEqual(self.state(dictation), (dm.Dictation.REVIEW, ''))
                self.assertEqual((self.queued(dictation), self.retry_rows(dictation), len(writer.sends)), ([], [], 1))
                evaluation = compose.load(dm.Dictation.objects.get(pk=dictation.pk)).evaluation
                self.assertEqual((evaluation.fit['misfit'], evaluation.fit['kind'], evaluation.fit['better_template']),
                                 (True, kind, EGD if kind == 'other' else ''))
                self.assertTrue({'fit', 'empty_note'} <= {item['kind'] for item in evaluation.open}, evaluation.open)
                if kind == 'other':  # the doctor's choice, offered at once: Write it again as the type it names
                    response = self.write_again(EGD, dictation)
                    self.assertEqual(response.status_code, 200, response.content[:300])
                    mine = dm.DictationJob.objects.get(pk=response.json()['job'])
                    self.assertEqual(mine.params, {'template_id': EGD, 'template_version': 2})
        # the control: a template_fit naming the template itself that fits is a fit, as the review reads it
        dictation, _transcript, job = self.fresh()
        answer = holding(template_fit={'fits': True, 'better_template': self.template.id, 'why': ''})
        writer = FakeWriter(dictation, [written(answer)])
        self.assert_written_again(dictation, writer, self.run_stage(writer, job), answer)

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

    def test_one_sentence_in_any_item_of_any_section_is_stored_as_today(self):
        # round 2 (the identity-claims lens): every control above held its sentence in the first listed section, as its
        # first or last item, so a reading of the first section alone, or of each section's last item alone, passed the
        # whole dictation suite - while it threw such an answer away and sent again, its sentence never reaching the
        # draft. Every section of the template listed, each with an item holding no sentence, and one sentence as the
        # first, the middle or the last of three items of each section in turn; and the first section listed with no
        # item. Each is stored after ONE send: review, the first run's draft holding the sentence, nothing queued.
        keys = [section.key for section in self.template.sections]
        held = {'sentences': [sentence('Colonoscopy.')]}
        shapes = {}  # (section, item): (the answer, where its sentence is: [(section, sentences per item)])
        for key in keys:
            for place, index in (('first', 0), ('middle', 1), ('last', 2)):
                items = [{'sentences': []} for _ in range(3)]
                items[index] = held
                shapes[(key, place)] = (holding(sections=[
                    {'section': other, 'items': items if other == key else [{'sentences': []}]} for other in keys]),
                    [(key, [int(number == index) for number in range(3)])])
        shapes[(keys[1], 'the only, after a first section listed with no item')] = (holding(sections=[
            {'section': keys[0], 'items': []}, {'section': keys[1], 'items': [held]}]), [(keys[1], [1])])
        for (key, place), (answer, where) in shapes.items():
            with self.subTest(section=key, item=place):
                dictation, _transcript, job = self.fresh()
                writer = FakeWriter(dictation, [written(answer)])
                outcome = self.run_stage(writer, job)
                self.assertEqual((outcome.state, len(writer.sends)), (dm.DictationJob.SUCCEEDED, 1))
                self.assertEqual(self.state(dictation), (dm.Dictation.REVIEW, ''))
                [run] = self.note_runs(dictation)
                [draft] = self.drafts(dictation)
                self.assertEqual((outcome.draft_id, draft.run_id), (draft.pk, run.pk))
                self.assertEqual([(section['section'], [len(item['sentences']) for item in section['items']])
                                  for section in draft.answer['sections']
                                  if any(item['sentences'] for item in section['items'])], where)
                self.assertEqual((self.queued(dictation), self.retry_rows(dictation)), ([], []))

    def test_set_aside_entries_beside_a_transcript_the_checks_cannot_read_are_stored_as_today(self):
        # round 2: a set-aside entry is read against the transcript as the review reads it; segments the checks cannot
        # read (bare texts: the request takes them, dictation.note.checks.Transcript does not - the doctor's own
        # confirm never stores such) cannot say an entry names nothing, so the answer is stored as today: one send, no
        # write again (its review could not be read either)
        text = 'Synthetic words here.'
        self.assertEqual(note_request.segment_texts([text]), [text])  # the shape: the request reads it...
        with self.assertRaises(checks.Unreadable):  # ...and the checks do not
            checks.Transcript.read([text])
        dictation, job = self.with_segments([text])
        writer = FakeWriter(dictation, [written(holding(set_aside=[aside_entry('S404', '')]))])
        outcome = self.run_stage(writer, job)
        self.assertEqual(outcome.state, dm.DictationJob.SUCCEEDED)
        self.assertIsNotNone(outcome.draft_id, 'stored as today')
        self.assertEqual((self.state(dictation), self.queued(dictation), self.retry_rows(dictation), len(writer.sends)),
                         ((dm.Dictation.REVIEW, ''), [], [], 1))


class Dropping(FakeWriter):
    """A FakeWriter whose second send starts and then loses its connection: an unknown outcome."""

    def send(self, request):
        if len(self.sends) == 1:
            self.sends.append(request)
            raise ConnectionError('synthetic: the connection dropped after the request was sent')
        return super().send(request)


class EveryGuardHoldsForTheWriteAgainTests(EmptyRetryCase):
    def emptied(self):
        """A fresh dictation whose first answer was empty: (dictation, the writer, its write again, claimed)."""
        dictation, _transcript, job = self.fresh()
        writer = FakeWriter(dictation, [written(EMPTY), answered()])
        self.assertEqual(self.loop(writer, job), dm.DictationJob.SUCCEEDED)
        again = self.claimed(writer, dictation)
        return dictation, writer, again

    def spend_before(self, dictation, units):
        """The dictation's speech run counted at ``units`` (whole units of $0.00000001) before its note is written."""
        speech = ds.speech_run(dictation, now=NOW)
        dm.DictationRun.objects.filter(pk=speech.pk).update(cost_units=units)

    def test_a_write_again_the_ceiling_would_refuse_is_never_queued_and_the_empty_answer_is_stored_as_today(self):
        # round 1 (the state lens): queued when the ceiling must refuse it - the spend, the empty answer's cost
        # counted, plus the worst case of this same request - the write again failed the dictation at the ceiling
        # with no draft, and his Try again failed there again: Discard was all that was left. Now nothing is queued and
        # the empty answer is stored as any answer is (empty_note: finish it by hand, write it again, or discard it).
        worst = note_request.worst_case_usd(5_000)
        self.spend_before(self.dictation, int((Decimal(3) - worst) * UNITS))
        writer = FakeWriter(self.dictation, [written(EMPTY), answered()])
        self.assertEqual(self.loop(writer, self.job), dm.DictationJob.SUCCEEDED)  # the first send fits, just
        [run] = self.note_runs()
        self.assertEqual(self.state(), (dm.Dictation.REVIEW, ''))
        [draft] = self.drafts()
        self.assertEqual(draft.run_id, run.pk)
        self.assertIn('empty_note', [item['kind'] for item in compose.load(self.dictation).evaluation.open])
        self.assertEqual((len(writer.sends), self.queued(), self.retry_rows()), (1, [], []))
        with mock.patch.object(note_request, 'writer', return_value=writer):
            self.assertIsNone(worker.claim_next(NOW))
        spent = dictation_jobs.spent_usd(self.dictation)
        self.assertGreater(spent + worst, Decimal(3))  # the empty answer's cost is what the write again could not fit

    def test_the_write_again_is_queued_while_it_fits_the_ceiling_exactly_and_not_one_unit_past_it(self):
        # the edge in whole units of $0.00000001: a spend before the note of the ceiling less the request's worst case
        # and the empty answer's cost leaves the write again exactly room - queued, and sent (its own step 8 lets it
        # go); one unit more and it is not queued, the empty answer stored as today
        worst = note_request.worst_case_usd(5_000)
        self.assertEqual(Decimal(note_request.usd_units(worst)), worst * UNITS)  # the units hold it exactly
        edge = int(Decimal(3) * UNITS) - note_request.usd_units(worst) - note_request.usd_units(
            pricing.cost_usd(USAGE))
        for label, before in (('at the edge', edge), ('one unit past it', edge + 1)):
            with self.subTest(label):
                dictation, _transcript, job = self.fresh()
                self.spend_before(dictation, before)
                writer = FakeWriter(dictation, [written(EMPTY), answered()])
                self.assertEqual(self.loop(writer, job), dm.DictationJob.SUCCEEDED)
                room = Decimal(3) - dictation_jobs.spent_usd(dictation) - worst  # what the write again would leave
                if before == edge:
                    self.assertEqual(room, 0)
                    [again] = self.queued(dictation)
                    self.assertEqual(self.loop(writer, again), dm.DictationJob.SUCCEEDED)
                    self.assertEqual((len(writer.sends), len(self.retry_rows(dictation))), (2, 1))
                    [draft] = self.drafts(dictation)
                    self.assertEqual(draft.run_id, dm.DictationRun.objects.get(job=again).pk)
                else:
                    self.assertEqual(room, -1 / UNITS)
                    self.assertEqual((len(writer.sends), self.queued(dictation), self.retry_rows(dictation)),
                                     (1, [], []))
                    [draft] = self.drafts(dictation)
                    self.assertEqual(draft.run_id, self.note_runs(dictation)[0].pk)
                self.assertEqual(self.state(dictation), (dm.Dictation.REVIEW, ''))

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

    def test_a_write_again_that_ends_without_an_answer_ends_the_dictation_as_any_write_note_does(self):
        # round 1's recorded choice (the state lens): a write again that ends without an answer - its outcome unknown,
        # a refusal, or refused at its own ceiling (its count grown past the one its queueing met) - ends the dictation
        # as any write_note does (V1-D-9: Try again or Discard; an unknown outcome waits for an operator), not with the
        # empty answer it replaced: the doctor's own Write it again after empty_note would have met the same end, and
        # that answer held nothing to review. The empty answer's run stays recorded and counted.
        worst = note_request.worst_case_usd(5_000)
        cost = note_request.usd_units(pricing.cost_usd(USAGE))
        endings = (  # (name, the kind it ends with, the write again's job state, Write it again's answer)
            ('unknown', stage.UNKNOWN, dm.DictationJob.UNKNOWN, (409, 'unknown_run')),
            ('declined', stage.DECLINED, dm.DictationJob.FAILED, (200, None)),
            ('the ceiling', stage.CEILING, dm.DictationJob.FAILED, (200, None)),
        )
        for name, kind, job_state, pressed in endings:
            with self.subTest(ending=name):
                dictation, _transcript, job = self.fresh()
                if name == 'unknown':
                    writer = Dropping(dictation, [written(EMPTY)])
                elif name == 'declined':
                    writer = FakeWriter(dictation, [written(EMPTY), written(EMPTY, stop='refusal')])
                else:  # exactly room for the write again at the count its queueing met, none at a larger one
                    self.spend_before(dictation, int(Decimal(3) * UNITS) - note_request.usd_units(worst) - cost)
                    writer = FakeWriter(dictation, [written(EMPTY), answered()])
                self.assertEqual(self.loop(writer, job), dm.DictationJob.SUCCEEDED)
                [again] = self.queued(dictation)
                if name == 'the ceiling':
                    writer.counted = 6_000
                self.assertEqual(self.loop(writer, again), job_state)
                self.assertEqual(self.state(dictation), (dm.Dictation.FAILED, kind))
                self.assertEqual((self.drafts(dictation), self.queued(dictation)), ([], []))
                self.assertEqual(len(writer.sends), 1 if name == 'the ceiling' else 2)
                first = dm.DictationRun.objects.get(job=job)
                self.assertEqual((first.state, first.cost_units), (dm.DictationRun.SUCCEEDED, cost))
                response = self.write_again(self.template.id, dictation)
                self.assertEqual((response.status_code, (response.json().get('details') or {}).get('refusal')),
                                 pressed, response.content[:300])
                if response.status_code == 200:  # his Try again, queued: set aside, so the next loop claims its own job
                    dm.DictationJob.objects.filter(pk=response.json()['job']).update(state=dm.DictationJob.CANCELLED)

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
            for template in ('gi.colonoscopy', EGD):
                with self.subTest(when=when, template=template):
                    response = self.write_again(template)
                    self.assertEqual((response.status_code, response.json()['details']),
                                     (409, {'refusal': 'state'}))
                    self.assertEqual(dm.DictationJob.objects.filter(dictation=self.dictation).count(), 2)
        self.assertEqual(self.loop(writer, dm.DictationJob.objects.get(pk=again.pk)), dm.DictationJob.SUCCEEDED)
        self.assertEqual(self.state(), (dm.Dictation.REVIEW, ''))  # its empty answer stored: empty_note
        response = self.write_again(EGD)
        self.assertEqual(response.status_code, 200, response.content[:300])
        mine = dm.DictationJob.objects.get(pk=response.json()['job'])
        self.assertEqual(mine.params, {'template_id': EGD, 'template_version': 2})  # his own: no mark
        self.assertEqual(self.queued(), [mine])
        self.assertIsNone(compose.live_draft(dm.Dictation.objects.get(pk=self.dictation.pk)), 'its draft replaced')
        # the control: his own queued write_note meets his next press exactly so
        response = self.write_again('gi.colonoscopy')
        self.assertEqual((response.status_code, response.json()['details']), (409, {'refusal': 'state'}))
        self.assertEqual(self.queued(), [mine])


# --- lane B's B1, T10: a table template's answer at the stage (BUILD-PLAN 3.4, 5.1: D700 and D734 need no change) -----

class TableAnswerCase(EmptyRetryCase):
    """A vein practice's doctor and his dictations in vein.duplex@3 (lane B's T9: the table template the practice is
    offered), each waiting for its note on the made-up table transcript (tests/dictation_table_support.py's
    TABLE_SEGMENTS, whose answer table_answer() is written in vein.duplex@3's tables and facts)."""

    def setUp(self):
        super().setUp()
        self.practice = ds.practice(slug=tables.CATEGORY)
        self.user, self.membership = ds.reviewer(self.practice)
        self.client = doctor_client(self.user)
        self.template = library.load('vein.duplex', 3)

    def table_dictation(self, template=None, segments=tables.TABLE_SEGMENTS):
        """A dictation of this doctor in ``template`` (vein.duplex@3 by default) waiting for its note on ``segments``:
        (dictation, its confirmed transcript, its running write_note job)."""
        template = template or self.template
        dictation = ds.dictation(self.membership, state=dm.Dictation.WRITING, template_id=template.id,
                                 template_version=template.version, now=NOW)
        dm.Dictation.objects.filter(pk=dictation.pk).update(template_sha256=template.sha256)
        dictation.refresh_from_db()
        text = ' '.join(segments)
        transcript = dm.TranscriptVersion.objects.create(
            dictation=dictation, kind=dm.TranscriptVersion.DOCTOR, text=text, sha256=ds.sha(text), created_by=self.user,
            segments=[{'label': f'S{number}', 'text': each} for number, each in enumerate(segments, 1)])
        return dictation, transcript, self.job_for(dictation)


def labelled():
    """The labelling read's answer (lane B's B6b, D828 (1)) to the made-up table transcript: its true labels."""
    from tests import dictation_label_support as ls
    return fable_client.message_outcome(ls.message(ls.true_ranges()), sent=True)


class RowsAloneAreNotEmptyTests(TableAnswerCase):
    """BUILD-PLAN 3.4: empty_answer counts sentences in items (dictation.note.stage), and a table's rows are stored as
    items whose cells are sentences (note-answer@2), so an answer of rows alone is not EMPTY: it is stored after one
    send of the note (and, since lane B's B6b - the lead's D828 (1) - one labelling read of the dictation, made before a
    table template's draft is stored: the writer's second send here). A table with no row stores no item, so an answer
    whose tables hold no row, and nothing else, is EMPTY and is written again once, as any empty answer is (no draft,
    so no read)."""

    def test_an_answer_of_rows_alone_is_not_empty_and_is_stored_after_one_send(self):
        rows_only = tables.table_answer(sections=[], facts=[], set_aside=[])  # its two tables' three rows, nothing else
        dictation, transcript, job = self.table_dictation()
        writer = FakeWriter(dictation, [written(rows_only), labelled()])
        outcome = self.run_stage(writer, job)
        self.assertEqual((outcome.state, len(writer.sends)), (dm.DictationJob.SUCCEEDED, 2))
        self.assertEqual(writer.sends[1].params['system'], note_labels.LABELS_SYSTEM)  # B6b: the labelling read
        self.assertEqual(self.state(dictation), (dm.Dictation.REVIEW, ''))
        self.assertEqual((self.queued(dictation), self.retry_rows(dictation)), ([], []))
        [draft] = self.drafts(dictation)
        self.assertEqual((outcome.draft_id, draft.template_version, draft.answer['schema']),
                         (draft.pk, 3, 'note-answer@2'))
        self.assertEqual(draft.answer, note_schema.read_answer(json.dumps(rows_only)))  # as the stage stores any answer
        self.assertEqual([(section['section'], [item['row'] for item in section['items']])
                          for section in draft.answer['sections']],
                         [('superficial', [True, True]), ('perforators', [True])])
        self.assertFalse(stage.empty_answer(draft.answer, transcript.segments))  # the stage's own reading, said again

    def test_one_row_alone_in_either_table_is_not_empty(self):
        for key, other in (('superficial', 'perforators'), ('perforators', 'superficial')):
            with self.subTest(table=key):
                answer = tables.table_answer(sections=[], facts=[], set_aside=[])
                answer['tables'][key]['rows'] = answer['tables'][key]['rows'][:1]
                answer['tables'][other]['rows'] = []
                dictation, _transcript, job = self.table_dictation()
                writer = FakeWriter(dictation, [written(answer), labelled()])  # B6b: the note, then the labelling read
                self.assertEqual((self.run_stage(writer, job).state, len(writer.sends)),
                                 (dm.DictationJob.SUCCEEDED, 2))
                [draft] = self.drafts(dictation)
                self.assertEqual([(section['section'], len(section['items'])) for section in draft.answer['sections']],
                                 [(key, 1)])
                self.assertEqual((self.state(dictation), self.queued(dictation)), ((dm.Dictation.REVIEW, ''), []))

    def test_an_answer_whose_tables_hold_no_row_and_nothing_else_is_empty_and_written_again_once(self):
        nothing = tables.table_answer(sections=[], facts=[], set_aside=[],
                                      tables={'superficial': {'rows': []}, 'perforators': {'rows': []}})
        dictation, _transcript, job = self.table_dictation()
        writer = FakeWriter(dictation, [written(nothing)])
        again = self.assert_written_again(dictation, writer, self.run_stage(writer, job), nothing)
        self.assertEqual(again.params['template_version'], 3)


class TheHouseRuleNamesItsOneExceptionTests(SimpleTestCase):
    def test_every_guide_that_states_the_house_rule_names_d700s_one_exception(self):
        """Round 1 (the money lens): ARCHITECTURE.md's Truth rule 2 - the rule the stage cites - said "No automatic
        resend of a paid request, ever.", README.md listed "Resend a paid request automatically" under what CPT Studio
        does not do, and dictation.note.request's parenthesis said "nothing is ever sent again automatically", while
        the stage sends an EMPTY answer's request again once by itself. Each now names the one exception, and none
        says the old sentence. (studio/fable/client.py's "(max_retries=0: no paid request is ever sent again
        automatically)" is the coder's file, blob-pinned by tests.test_request_identity, and speaks of its SDK
        client's own retries: it is left as it is.)"""
        guides = {name: ' '.join((settings.BASE_DIR / name).read_text(encoding='utf-8').split())
                  for name in ('ARCHITECTURE.md', 'README.md')}
        guides['dictation.note.request'] = ' '.join(note_request.__doc__.split())
        guides['dictation.note.stage'] = ' '.join(stage.__doc__.split())
        for name, text in guides.items():
            with self.subTest(guide=name):
                self.assertNotIn('No automatic resend of a paid request, ever.', text)
                self.assertNotIn('Resend a paid request automatically:', text)
                self.assertNotIn('max_retries=0: nothing is ever sent again automatically)', text)
                self.assertIn('D700', text)
        self.assertIn("**No automatic resend of a paid request, with one exception: Dictation's (D700).**",
                      guides['ARCHITECTURE.md'])
        self.assertIn("The one exception: Dictation's note stage (`dictation/note/stage.py`, step 10) writes an EMPTY "
                      'note answer again once, by itself', guides['ARCHITECTURE.md'])
        self.assertIn("Resend a paid request automatically, with one exception: Dictation's note stage writes an EMPTY "
                      'note answer again once, by itself, never a second time', guides['README.md'])
        self.assertIn("the one automatic write again, of an EMPTY answer, is the stage's own job, D700",
                      guides['dictation.note.request'])
        self.assertIn('the house rule, ARCHITECTURE.md section 2, Truth rule 2', guides['dictation.note.stage'])
        # round 3 (the lead's D712): EMPTY said as the stage reads it - its review would hold no sentence and no
        # set-aside entry; an entry the review locates, a word or a mark of punctuation, is one it shows
        for name in ('ARCHITECTURE.md', 'dictation.note.stage'):
            with self.subTest(empty_said_in=name):
                self.assertIn(EMPTY_SAID, guides[name])
                self.assertIn(LOCATED_SAID, guides[name])
                self.assertNotIn(NAMES_A_WORD, guides[name])

    def test_the_owner_directive_amends_ds_d_12_in_an_entry_appended_below_its_kept_words(self):
        """Round 2 (the identity-claims lens): the Owner directive README.md links stated DS-D-12's premise - "no
        automatic resend of a paid request, ever", the one house rule kept in v1 - quoting ARCHITECTURE.md lines that no
        longer say it, and no ruling recorded D700: a session grepping the rulings met a canon the code contradicts.
        DS-D-12 sits among the spec's decisions copied there verbatim, whose correction is a dated entry appended
        below, never an edit; so DS-D-12 keeps its words, an entry after it amends it, naming D700 and D705, and
        RULINGS.md indexes that entry. Round 3 (the lead's D712, from round 2's re-check): the entry is pinned where it
        lives - .github/workflows/cpt-studio.yml now watches that one file, so a change to it alone runs this test - and
        says EMPTY as the stage reads it; its row is read wherever scripts/rotate-ledger.sh may leave it - the head
        RULINGS.md, or any archive under docs/foundation/rulings/, which the rotation's splitter writes verbatim - so a
        rotation never reds this test, and exactly one row, in all of them, is asked for. Read in the repository's tree
        only: the image holds cpt-studio alone."""
        repository = settings.BASE_DIR.parent
        if not (repository / 'docs' / 'foundation').is_dir():
            self.skipTest("not the repository's tree (the image holds cpt-studio alone): no rulings to read")
        directive = (repository / 'docs/foundation/rulings/2026-10-23-cpt-studio-gi.md').read_text(encoding='utf-8')
        kept = directive.index('**DS-D-12. ')
        self.assertEqual(' '.join(directive[kept:directive.index('**DS-D-13. ', kept)].split()), (
            '**DS-D-12. An unknown outcome waits for an operator.** *Why:* "no automatic resend of a paid request, '
            'ever" (`cpt-studio/ARCHITECTURE.md:36-38`) is a house rule; speech is cheap, but changing the rule for '
            'one sender makes two rules (D2 §11 item 5 asked; the house rule is kept in v1).'))  # its words, kept
        headings = [line for line in directive.splitlines() if line.startswith('## DS-D-12 amended')]
        self.assertEqual(len(headings), 1, 'one entry amends DS-D-12')
        heading = headings[0]
        start = directive.index(heading + '\n')
        self.assertGreater(start, kept, 'appended below DS-D-12')
        end = directive.find('\n#', start + len(heading))
        amendment = ' '.join(directive[start:end if end != -1 else len(directive)].split())
        for said in ("(the lead's D700; its edges D705)",
                     "now read \"No automatic resend of a paid request, with one exception: Dictation's (D700)\"",
                     "DS-D-12's own rule stands: an unknown outcome waits for an operator", EMPTY_SAID, LOCATED_SAID):
            self.assertIn(said, amendment)
        self.assertNotIn(NAMES_A_WORD, amendment)
        foundation = repository / 'docs' / 'foundation'
        ledgers = [foundation / 'RULINGS.md', *sorted((foundation / 'rulings').glob('*.md'))]
        rows = [line for ledger in ledgers for line in ledger.read_text(encoding='utf-8').splitlines()
                if line.startswith("| 2026-12-06 | CPT Studio: DS-D-12 amended (the lead's D700")]
        self.assertEqual(len(rows), 1, 'one row indexes the amendment, in RULINGS.md or an archive of it')
        self.assertIn('| RECORDED |', rows[0])
        self.assertIn('[rulings/2026-10-23-cpt-studio-gi.md](rulings/2026-10-23-cpt-studio-gi.md)', rows[0])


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
