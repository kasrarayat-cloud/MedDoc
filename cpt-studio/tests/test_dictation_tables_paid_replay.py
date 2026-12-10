"""THE PAID WRITER TEST'S 20 REAL ANSWERS, REPLAYED FREE (lane B's B6c: the lead's D833 (B-1) and (B-6), on D832's
answers). tests/dictation_paid_lab_answers.json holds, for each of the paid lab's 20 made-up vein duplex dictations
(paid-lab/pairs: generated from known tables, made-up words only), the writer's answer text exactly as its final
message held it (no thinking, no signature, no id) - the text-form answer where the first came back EMPTY and the stage
wrote it again (D700, D734), with that empty first answer - and the sha256 of each request the lab sent, the lab's own
request file's canonical sha256, equal to its ledger's request_sha256 of the real send (built from 0ead2e3df).

B-1: the writer's request is the one the paid test measured - each dictation's note written by lane T's own
write_note, the real answers returned in turn: its first send's request sha256 is the paid one, its text form's where
the paid one was sent, and nothing else is sent (no labelling read); the draft stored is the answer the lab read.

B-6: the claim the code keeps, pinned on real writer output - each answer read as the stage reads it and checked as
compose.load checks it (no act, the vein practice's other templates): every dictated word printed, set aside by the
writer with its reason, or asked exactly once (N17); nothing printed that was not dictated (every printed word a located
word of its sentence's or cell's own sources); each table cell printing exactly the words its sources cite (the
writer's table, as the paid test scored it); no row marked, asked about or said checked or not checked; and the
questions asked, counted. Nothing is sent anywhere.
"""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

from django.test import SimpleTestCase

from dictation import library
from dictation import models as dm
from dictation import views
from dictation.note import checks
from dictation.note import labels as note_labels
from dictation.note import request as note_request
from dictation.note import schema
from studio.fable import client as fable_client
from studio.fable.document import canonical_text
from tests.test_dictation_empty_retry import FakeWriter, TableAnswerCase
from tests.test_dictation_stage import message

FIXTURE = json.loads(Path(__file__).with_name('dictation_paid_lab_answers.json').read_text(encoding='utf-8'))
DOCUMENTS = FIXTURE['documents']
TEMPLATE = ('vein.duplex', 3)
SPECIALTY = 'vascular-surgery-vein'
ROW_MARK_KINDS = {checks.STRETCH, checks.LEFT_OUT, checks.QUESTION, checks.RUN, 'row'}
# per document: (words dictated, printed, set aside by the writer, left out unplaced, questions asked about words) -
# measured on this branch's head with the gate off; the questions are the list's must-act entries, each one run asked
# once (every one a set-aside entry of the writer's: the writer left no other word out of these 20 notes)
COUNTS = {
    'p01-short': (103, 103, 0, 0, 0), 'p01-realistic': (307, 307, 0, 0, 0),
    'p02-short': (59, 59, 0, 0, 0), 'p02-realistic': (160, 160, 0, 0, 0),
    'p03-short': (75, 75, 0, 0, 0), 'p03-realistic': (213, 213, 0, 0, 0),
    'p04-short': (63, 63, 0, 0, 0), 'p04-realistic': (168, 168, 0, 0, 0),
    'p05-short': (62, 57, 5, 0, 2), 'p05-realistic': (177, 155, 22, 0, 5),
    'p06-short': (79, 79, 0, 0, 0), 'p06-realistic': (208, 208, 0, 0, 0),
    'p07-short': (67, 67, 0, 0, 0), 'p07-realistic': (165, 165, 0, 0, 0),
    'p08-short': (70, 68, 2, 0, 2), 'p08-realistic': (210, 202, 8, 0, 6),
    'p09-short': (43, 40, 3, 0, 1), 'p09-realistic': (153, 151, 2, 0, 1),
    'p10-short': (57, 57, 0, 0, 0), 'p10-realistic': (175, 169, 6, 0, 4),
}
# the sentence marks release 4.2 holds for every sentence, a cell included (N2 not found, N6 used twice, N15 joined),
# raised on these answers: one - p10-short's vein cell prints 'Small saphenous' and 'on the right', the diameter's
# 'four millimeters' between them (the writer's layout of a side-by-side statement, D832 pair 10): a cell joined from
# two places, his to Edit or Delete; no row mark
SENTENCE_MARKS = {'p10-short': ['joined']}


def segments_of(text):
    """The confirm route's stored segments for ``text`` (dictation.views: canonical_text, then the doctor transcript's
    segments@1 cut), as the lab cut them."""
    return views.doctor_transcript(canonical_text(text), SimpleNamespace(words=[]))['segments']


def stored_answer(document, template, others):
    """The answer as lane T's stage stores it: a first answer read as it comes; a text-form answer with its one fence
    stripped and held to the template and the request's other templates (D734)."""
    if document['form'] == 'text':
        raw = note_request.text_form_answer(document['answer_text'])
        schema.read_answer(raw, template=template, other_template_ids=[other.id for other in others])
        return schema.read_answer(raw)
    return schema.read_answer(document['answer_text'])


class Fresh(SimpleTestCase):
    maxDiff = None

    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)
        self.template = library.load(*TEMPLATE)
        self.others = library.other_templates(self.template, [SPECIALTY])
        self.titles = {other.id: other.print_title or other.title for other in self.others}

    def evaluation(self, document):
        segments = segments_of(document['text'])
        return checks.evaluate(self.template, stored_answer(document, self.template, self.others), segments, acts=(),
                               typed={}, name_to_print='', username='', other_templates=self.titles, practice_name='')


class TheFixtureTests(Fresh):
    def test_it_holds_the_20_documents_the_paid_test_sent_each_once(self):
        self.assertEqual(len(DOCUMENTS), 20)
        self.assertEqual(sorted(document['doc'] for document in DOCUMENTS), sorted(COUNTS))
        self.assertEqual(sorted(document['doc'] for document in DOCUMENTS if document['form'] == 'text'),
                         ['p01-short', 'p02-short'], "the two whose first answer came back EMPTY (D832)")
        for document in DOCUMENTS:
            with self.subTest(doc=document['doc']):
                self.assertRegex(document['request_sha256'], r'^[0-9a-f]{64}$')
                self.assertEqual('text_form_request_sha256' in document, document['form'] == 'text')


class EveryWordIsPrintedOrAskedOnceTests(Fresh):
    """B-6: the claim the code keeps, on real writer output."""

    def test_every_dictated_word_is_printed_set_aside_or_asked_exactly_once(self):
        totals = [0, 0, 0, 0, 0]
        for document in DOCUMENTS:
            with self.subTest(doc=document['doc']):
                evaluation = self.evaluation(document)
                self.assertTrue(evaluation.readable, evaluation.reason)
                listed = {}
                for entry in evaluation.list_entries:
                    for position in entry['positions']:
                        listed[position] = listed.get(position, 0) + 1
                words = len(evaluation.transcript.words)
                for position in range(words):
                    self.assertEqual((position in evaluation.printed) + listed.get(position, 0), 1, position)
                set_aside = [entry for entry in evaluation.entries if entry.kind == checks.SET_ASIDE and entry.listed]
                unplaced = [entry for entry in evaluation.entries if entry.kind == checks.UNPLACED and entry.listed]
                for entry in set_aside:
                    self.assertIn(entry.reason, checks.REASON_LABELS, 'set aside with its reason')
                asked = [item for item in evaluation.open if item['kind'] == 'entry']
                self.assertEqual(len(asked), len(set_aside) + len(unplaced), 'each one run, asked once')
                measured = (words, len(evaluation.printed), sum(len(e.listed) for e in set_aside),
                            sum(len(e.listed) for e in unplaced), len(asked))
                self.assertEqual(measured, COUNTS[document['doc']])
                totals = [a + b for a, b in zip(totals, measured)]
        self.assertEqual(totals, [2614, 2566, 48, 0, 21])

    def test_nothing_is_printed_that_was_not_dictated(self):
        for document in DOCUMENTS:
            evaluation = self.evaluation(document)
            for key in evaluation.template.section_keys:
                for item in evaluation.sections[key]:
                    for sentence in item.sentences:
                        with self.subTest(doc=document['doc'], sentence=sentence.id):
                            self.assertEqual(sentence.kind, checks.DICTATED, 'no act: nothing typed')
                            located = set()
                            for source in sentence.raw_sources:
                                for run in checks.occurrences(evaluation.transcript, source):
                                    located.update(run)
                            self.assertLessEqual(sentence.positions, located)

    def test_each_cell_prints_exactly_the_words_its_sources_cite(self):
        cells = 0
        for document in DOCUMENTS:
            evaluation = self.evaluation(document)
            for key in evaluation.template.section_keys:
                for item in evaluation.sections[key]:
                    for sentence in item.sentences if item.row else ():
                        cells += 1
                        with self.subTest(doc=document['doc'], cell=sentence.id):
                            runs = [next(run for run in checks.occurrences(evaluation.transcript, source)
                                         if set(run) <= sentence.positions) for source in sentence.raw_sources]
                            self.assertEqual(set().union(*runs), sentence.positions, 'every cited word, no other')
        self.assertEqual(cells, 448)

    def test_no_row_is_marked_asked_about_or_said_checked(self):
        for document in DOCUMENTS:
            with self.subTest(doc=document['doc']):
                evaluation = self.evaluation(document)
                review = evaluation.review()
                self.assertTrue(evaluation.by_eye)
                self.assertEqual([item['kind'] for item in evaluation.open if item['kind'] in ROW_MARK_KINDS], [])
                self.assertFalse(any(item.get('marks') for item in evaluation.open))
                self.assertEqual({section['starts_unread'] for section in review['sections']
                                  if section['shape'] == 'table'}, {''})
                self.assertEqual({entry['within'] for entry in review['not_in_note']} - {''}, set())
                marks = sorted(item['kind'] for item in evaluation.open
                               if item['kind'] in ('not_found', 'used_twice', 'joined'))
                self.assertEqual(marks, SENTENCE_MARKS.get(document['doc'], []))


class TheWritersRequestIsThePaidOneTests(TableAnswerCase):
    """B-1: the writer's request is the one the paid writer test measured, each built by lane T's own write_note."""

    def outcome(self, text):
        return fable_client.message_outcome(message(text), sent=True)

    def test_each_documents_request_is_the_paid_one_and_nothing_else_is_sent(self):
        others = library.other_templates(self.template, [SPECIALTY])
        for document in DOCUMENTS:
            with self.subTest(doc=document['doc']):
                segments = segments_of(document['text'])
                dictation, _transcript, job = self.table_dictation(segments=[each['text'] for each in segments])
                answers = [document['answer_text']]
                if document['form'] == 'text':
                    answers = [document['empty_first_answer_text'], document['answer_text']]
                writer = FakeWriter(dictation, [self.outcome(text) for text in answers])
                self.assertEqual(self.loop(writer, job), dm.DictationJob.SUCCEEDED)
                if document['form'] == 'text':  # the EMPTY first answer: the stage queued its write again (D700, D734)
                    again = self.claimed(writer, dictation)
                    self.assertEqual(self.loop(writer, again), dm.DictationJob.SUCCEEDED)
                self.assertEqual([request.sha256 for request in writer.sends],
                                 [document['request_sha256']]
                                 + ([document['text_form_request_sha256']] if document['form'] == 'text' else []))
                self.assertFalse(any(request.params['system'] == note_labels.LABELS_SYSTEM
                                     for request in writer.sends), 'no labelling read')
                [draft] = self.drafts(dictation)
                self.assertEqual(draft.answer_sha256,
                                 schema.answer_sha256(stored_answer(document, self.template, others)))
