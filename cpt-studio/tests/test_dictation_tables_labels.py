"""THE LABELLING READ (lane B's B6b, stage 1: the lead's D828 (1); dictation.note.labels) - one Fable read per table
note's dictation, note-blind, labelling every word as segment-<k>, opener, neither or unsure, as ranges echoing their
end words; read strictly (an echo failure, a range out of the transcript, a bad label, a cover gap or every word unsure
is no read: R5-READS-1's class); made when the draft of a table template is written - in lane T's write_note job,
before the draft is stored - and stored with the dictation (its run), reused by every draft of that dictation, made once
more at once when it was not a full read and once more at Sign (D818 (D)'s pattern), every send by the check's
discipline, the gates read again before each (R5-READS-3), its cost inside DICTATION_CEILING_USD. Replay and fake
writers only: nothing is sent anywhere; made-up words only.
"""
from __future__ import annotations

import hashlib
import json
from decimal import Decimal
from unittest import mock

from django.test import SimpleTestCase, override_settings

from dictation import library
from dictation import jobs as dictation_jobs
from dictation import models as dm
from dictation.note import checks, compose, linecheck
from dictation.note import labels as note_labels
from dictation.note import request as note_request
from studio.fable import client as fable_client
from tests import dictation_label_support as ls
from tests import dictation_line_check as lc
from tests import dictation_table_support as tables
from tests.test_dictation_empty_retry import TableAnswerCase, written
from tests.test_dictation_line_check_stage import LineCheckCase
from tests.test_dictation_stage import NOW, message
from tests.dictation_table_support import AutomaticRowCheck  # D833 (B): (A) is tested with its gate on

LABELS_VERSION = 'dictation-segment-labels@1'


def sha(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


# the sha256 of each new fixed text sent to Fable (measured on the text as written; any change of a word is a change of
# this file too - the clinical generation path's refutation runs on it before merge)
TEXT_PINS = {
    'LABELS_SYSTEM': '7caea467835e35622c8850849a516aed11e8200403031284a8babe1f1af26fa0',
    'DEFINITIONS_TITLE': 'ad5402b58347c51cdc293f4628cf2dc928d05881838e296f1f9ef1745f82c2dd',
    'LABELS_INSTRUCTION': '73c778252f61dadef30f6de166e3149e84ad86bd1a4018bf5c7f0180b25b29df',
    'ROW_FALLBACK': '342c27b737edc720e6f7f421f4ad2b7f931aceb788781d9319c0576214647a03',
}
SCHEMA_PIN = 'bc5d24f328cf84e617db7401d32e9c9d18d024296af812693e6ca2dbf2696bfb'


def fixture():
    library._loaded.clear()
    return tables.table_template()


class TheRequestIsNoteBlindTests(AutomaticRowCheck, SimpleTestCase):
    maxDiff = None

    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)

    def test_it_is_sent_every_word_of_the_dictation_numbered_the_tables_definitions_and_never_the_note(self):
        template = tables.table_template(tables.table_data(row_definitions=True))
        request = ls.request_for(template)
        params = request.params
        self.assertEqual(set(params), set(note_request.REQUEST_KEYS))
        self.assertEqual(note_request.forbidden_keys_in(params), [])
        self.assertEqual((params['model'], params['max_tokens'], params['system']),
                         (note_request.NOTE_MODEL, 8_000, note_labels.LABELS_SYSTEM))
        self.assertEqual(note_labels.LABELS_VERSION, LABELS_VERSION)
        self.assertEqual(params['output_config']['effort'], 'high')
        self.assertEqual(params['output_config']['format'], {'type': 'json_schema', 'schema': note_labels.LABELS_SCHEMA})
        content = params['messages'][0]['content']
        self.assertEqual([part['type'] for part in content], ['text', 'document', 'text'])
        # each table: its title, its first column's title and what one of its rows is (its `table_row`)
        self.assertEqual(content[0]['text'], note_labels.DEFINITIONS_TITLE + '\n' + '\n'.join([
            f"Superficial veins | Vein and segment | {tables.ROW_DEFINITIONS['superficial']}",
            f"Perforator veins | Perforator and site | {tables.ROW_DEFINITIONS['perforators']}"]))
        document = content[1]['source']['data']
        self.assertEqual(content[1]['title'], 'Dictation')
        lines = document.split('\n')
        self.assertEqual(len(lines), 7, 'the WHOLE transcript: the study and the impression too')
        self.assertEqual(lines[0], 'S1 | [0] Venous [1] duplex [2] of [3] the [4] right [5] leg [6] for [7] reflux.')
        self.assertEqual(lines[3], 'S4 | [33] Mid [34] thigh [35] five [36] millimeters [37] no [38] reflux.')
        self.assertEqual(lines[6], 'S7 | [55] Reflux [56] in [57] the [58] great [59] saphenous [60] vein.')
        self.assertEqual(content[2]['text'], note_labels.LABELS_INSTRUCTION)
        sent = json.dumps(params)
        for never in ('Note', 'Vein and segment: Mid thigh', 'ZZPATIENTZZ', 'Typed words'):
            with self.subTest(never=never):
                self.assertNotIn(never, sent.replace('"Dictation"', ''))
        self.assertEqual(request.sha256, hashlib.sha256(note_request.canonical(params)).hexdigest())
        self.assertEqual(request.text_sha256, sha(document), 'his words\' sha256: the numbered document')

    def test_one_request_serves_every_draft_of_the_dictation_whatever_the_writer_printed(self):
        """Q3-BRK-6 / T5 (break-q3), Q5-B4 / T2 (break-q5): the read's input is his words, never a draft's part - four
        writer answers of one dictation (the table as dictated, the first row printed as a deep sentence, the last row
        dropped, no rows at all) give one request and one document."""
        template = fixture()
        answers = [tables.tag(tables.table_answer())]
        dropped = tables.tag(tables.table_answer())
        dropped['tables']['superficial']['rows'] = dropped['tables']['superficial']['rows'][1:]
        answers.append(dropped)
        last = tables.tag(tables.table_answer())
        last['tables']['perforators']['rows'] = []
        answers.append(last)
        answers.append(tables.tag(tables.table_answer(tables={'superficial': {'rows': []}, 'perforators': {'rows': []}})))
        requests = set()
        for raw in answers:
            session = tables.TableSession(raw)
            requests.add(note_labels.build(session.template, ls.segments_of(session.texts)).sha256)
        self.assertEqual(len(requests), 1)

    def test_a_table_without_a_row_definition_is_described_by_its_first_columns_title(self):
        """vein.duplex@3 (released before B6b, never edited) carries no `table_row`: its first column's title says what
        a row is, until its next version carries the line."""
        three = library.load('vein.duplex', 3)
        self.assertEqual([section.table_row for section in note_labels.tables_of(three)], ['', ''])
        content = ls.request_for(three).params['messages'][0]['content']
        self.assertEqual(content[0]['text'], note_labels.DEFINITIONS_TITLE + '\n' + '\n'.join([
            'Superficial veins | Vein and segment | One row is one Vein and segment, then the values the doctor gives for '
            'it.',
            'Perforator veins | Perforator and site | One row is one Perforator and site, then the values the doctor '
            'gives for it.']))

    def test_the_format_takes_a_row_definition_on_a_table_section_only(self):
        from dictation import library as lib
        data = tables.table_data(row_definitions=True)
        self.assertEqual(tables.table_template(data).section('superficial').table_row,
                         tables.ROW_DEFINITIONS['superficial'])
        self.assertEqual(tables.table_template().section('superficial').table_row, '', 'none unless given')
        for name, change, says in (
                ('on a section that is no table', ('study', 'One row.'), 'only a table section says what one of its rows is'),
                ('empty', ('superficial', ''), 'is empty'),
                ('too long', ('superficial', 'x' * 601), 'is longer than')):
            with self.subTest(name=name):
                made = tables.table_data(row_definitions=True)
                next(section for section in made['sections'] if section['key'] == change[0])['table_row'] = change[1]
                with self.assertRaises(lib.TemplateRefused) as refused:
                    lib.validate(made)
                self.assertIn(says, str(refused.exception))

    def test_a_template_without_a_table_section_has_no_read(self):
        with self.assertRaises(note_request.RequestRefused):
            note_labels.build(library.load('gi.colonoscopy', 2), ls.segments_of(tables.TABLE_SEGMENTS))

    def test_the_texts_and_the_schema_are_pinned(self):
        measured = {name: sha(getattr(note_labels, name)) for name in TEXT_PINS}
        schema_sha = sha(json.dumps(note_labels.LABELS_SCHEMA, sort_keys=True))
        print('\nLABELS TEXT_PINS measured:', json.dumps(measured, indent=1), '\nSCHEMA_PIN measured:', schema_sha)
        self.assertEqual(measured, TEXT_PINS)
        self.assertEqual(schema_sha, SCHEMA_PIN)


class TheAnswerIsReadStrictlyTests(AutomaticRowCheck, SimpleTestCase):
    """D828 (1) and (5): a range failing its echo, reversed, out of range or with a bad label labels nothing, and the
    read holding one is no read; a cover gap (an empty answer, a cut-off one: R5-READS-1's class) or every word unsure
    is no read; a word two ranges cover is TWICE."""
    maxDiff = None

    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)
        self.transcript = note_labels.transcript_of(ls.segments_of(tables.TABLE_SEGMENTS))
        self.true = ls.true_ranges()

    def read(self, made):
        return note_labels.read(made if isinstance(made, str) else json.dumps(ls.answer(made)), self.transcript)

    def test_the_true_labels_are_a_full_read(self):
        found = self.read(self.true)
        self.assertEqual((found.valid, found.problem), (True, ''))
        self.assertEqual(found.of[0], ('neither', None))
        self.assertEqual(found.of[20], ('segment', 1))
        self.assertEqual(found.of[37], ('segment', 2))
        self.assertEqual(found.of[46], ('segment', 3))
        self.assertEqual(len(found.of), 61)

    def test_each_bad_range_makes_the_read_no_read(self):
        words = ls.words_of(tables.TABLE_SEGMENTS)
        cases = {
            'echo': dict(self.true[1], first_word='Mid'),
            'echo last': dict(self.true[1], last_word='thigh'),
            'reversed': dict(self.true[1], first=32, last=20, first_word=words[32], last_word=words[20]),
            'out of range': dict(self.true[5], last=61, last_word='vein.'),
            'negative': dict(self.true[0], first=-1),
            'a bad label': dict(self.true[1], label='row-1'),
            'segment-0': dict(self.true[1], label='segment-0'),
            'a boolean number': dict(self.true[0], first=False),
            'a missing key': {key: value for key, value in self.true[1].items() if key != 'last_word'},
            'an extra key': dict(self.true[1], why='because'),
        }
        for name, bad in cases.items():
            with self.subTest(name=name):
                made = list(self.true)
                made[1 if name not in ('out of range',) else 5] = bad
                if name in ('negative', 'a boolean number'):
                    made = [bad] + list(self.true[1:])
                found = self.read(made)
                self.assertFalse(found.valid)
                self.assertIn(found.problem, ('echo', 'range', 'shape', 'gap'))

    def test_an_empty_or_partial_answer_is_never_a_full_read(self):
        for name, made in (('empty', []), ('cut off', self.true[:4]), ('a hole', self.true[:2] + self.true[3:]),
                           ('not the shape', '{"ranges": [], "more": 1}'), ('not json', 'the ranges'),
                           ('a list', '[]'), ('ranges not a list', '{"ranges": {}}')):
            with self.subTest(name=name):
                found = self.read(made)
                self.assertFalse(found.valid)
                self.assertIn(found.problem, ('gap', 'shape'))

    def test_every_word_unsure_is_no_read_and_some_unsure_words_are(self):
        words = ls.words_of(tables.TABLE_SEGMENTS)
        found = self.read(ls.ranges([(0, 60, 'unsure')], words))
        self.assertEqual((found.valid, found.problem), (False, 'unsure'))
        some = list(self.true)
        some[2] = dict(some[2], label='unsure')
        found = self.read(some)
        self.assertEqual((found.valid, found.of[33]), (True, ('unsure', None)))

    def test_a_word_two_ranges_cover_is_twice(self):
        words = ls.words_of(tables.TABLE_SEGMENTS)
        made = list(self.true) + ls.ranges([(37, 38, 'segment-3')], words)
        found = self.read(made)
        self.assertTrue(found.valid)
        self.assertEqual((found.of[37], found.of[38], found.of[36]), (('twice', None), ('twice', None), ('segment', 2)))


class LabelsWriter:
    """A live writer (lane T's FakeWriter's shape) answering the note's request with ``note`` and each labelling read's
    request in turn with ``reads`` (outcomes; a list of ranges makes the read's final message), recording every send."""
    mode, endpoint = note_request.LIVE, note_request.ENDPOINT

    def __init__(self, note, reads=(), counted=5_000):
        self.note, self.reads, self.counted = list(note), list(reads), counted
        self.sends, self.read_sends = [], []

    def count_input_tokens(self, request):
        return self.counted

    def send(self, request):
        self.sends.append(request)
        if request.params.get('system') == note_labels.LABELS_SYSTEM:
            self.read_sends.append(request)
            made = self.reads.pop(0)
            if isinstance(made, (list, str)):
                return fable_client.message_outcome(ls.message(made), sent=True)
            return made
        return self.note.pop(0)


class TheReadIsMadeWhenTheDraftIsWrittenTests(AutomaticRowCheck, TableAnswerCase):
    """D828 (1): in lane T's write_note job, after the writer's answer is read and before the draft is stored, one read
    of a table template's dictation - a run of that job (purpose write_note, adapter dictation-segment-labels@1) - and
    the draft stored with its labels record; a note without a table: nothing more (byte-identity)."""

    def runs(self, dictation):
        return list(dm.DictationRun.objects.filter(dictation=dictation, adapter_version=LABELS_VERSION)
                    .order_by('created_at'))

    def records(self, dictation):
        return [edit.op for edit in dm.NoteEdit.objects.filter(draft__dictation=dictation).order_by('id')
                if edit.op.get('op') == 'labels']

    def test_a_table_draft_is_labelled_by_one_read_made_before_it_is_stored(self):
        dictation, transcript, job = self.table_dictation()
        writer = LabelsWriter([written(tables.tag(tables.table_answer()))], [ls.true_ranges()])
        outcome = self.run_stage(writer, job)
        self.assertEqual(outcome.state, dm.DictationJob.SUCCEEDED)
        self.assertEqual((len(writer.sends), len(writer.read_sends)), (2, 1))
        [run] = self.runs(dictation)
        request = note_labels.build(self.template, transcript.segments)
        self.assertEqual((run.purpose, run.job_id, run.state, run.request_sha256, run.text_sha256, run.requested_model),
                         (dm.DictationRun.WRITE_NOTE, job.pk, dm.DictationRun.SUCCEEDED, request.sha256,
                          request.text_sha256, note_request.NOTE_MODEL))
        self.assertEqual(run.request_body, request.params)
        self.assertGreater(run.worst_case_units, 0)
        self.assertIn('max_tokens 8000', run.worst_case_basis)
        [draft] = self.drafts(dictation)
        self.assertEqual(self.records(dictation), [{'op': 'labels', 'state': 'read', 'kind': '', 'run': str(run.pk),
                                                    'request': request.sha256, 'document': request.text_sha256}])
        self.assertEqual(writer.read_sends[0].sha256, request.sha256)
        loaded = compose.load(dm.Dictation.objects.get(pk=dictation.pk))
        self.assertEqual((loaded.evaluation.label_mode, loaded.evaluation.cover[20]),
                         (checks.LABELLED, ('segment', 1)))
        self.assertEqual(outcome.draft_id, draft.pk)

    def test_a_read_that_is_not_a_full_read_is_made_once_more_at_once_then_recorded_not_read(self):
        dictation, _transcript, job = self.table_dictation()
        partial = ls.true_ranges()[:3]
        writer = LabelsWriter([written(tables.tag(tables.table_answer()))], [partial, partial])
        self.assertEqual(self.run_stage(writer, job).state, dm.DictationJob.SUCCEEDED)
        self.assertEqual(len(writer.read_sends), 2, 'made once more, never a third time')
        runs = self.runs(dictation)
        self.assertEqual([run.state for run in runs], [dm.DictationRun.SUCCEEDED] * 2)
        [record] = self.records(dictation)
        self.assertEqual((record['state'], record['kind'], record['run']), ('not_read', 'unreadable', str(runs[1].pk)))
        self.assertEqual(self.state(dictation), (dm.Dictation.REVIEW, ''), 'the note is written all the same')
        loaded = compose.load(dm.Dictation.objects.get(pk=dictation.pk))
        self.assertEqual(loaded.evaluation.label_mode, checks.UNLABELLED)

    def test_the_second_read_that_succeeds_labels_the_draft(self):
        dictation, _transcript, job = self.table_dictation()
        writer = LabelsWriter([written(tables.tag(tables.table_answer()))], ['not the ranges', ls.true_ranges()])
        self.run_stage(writer, job)
        [record] = self.records(dictation)
        self.assertEqual(record['state'], 'read')
        self.assertEqual(len(self.runs(dictation)), 2)

    def test_an_unknown_outcome_is_never_sent_again(self):
        dictation, _transcript, job = self.table_dictation()
        unknown = fable_client.unknown_outcome(RuntimeError('the line dropped'), sent=True)
        writer = LabelsWriter([written(tables.tag(tables.table_answer()))], [unknown])
        self.run_stage(writer, job)
        self.assertEqual(len(writer.read_sends), 1)
        [record] = self.records(dictation)
        self.assertEqual((record['state'], record['kind']), ('not_read', 'unknown'))

    @override_settings(DICTATION_CEILING_USD='1.5')
    def test_a_read_the_ceiling_cannot_fit_is_not_sent_and_the_note_is_stored(self):
        dictation, _transcript, job = self.table_dictation()
        costly = fable_client.message_outcome(message(json.dumps(tables.tag(tables.table_answer())),
                                                      usage={'input_tokens': 5_000, 'output_tokens': 30_000}), sent=True)
        writer = LabelsWriter([costly], [ls.true_ranges()])
        self.assertEqual(self.run_stage(writer, job).state, dm.DictationJob.SUCCEEDED)
        self.assertEqual(writer.read_sends, [])
        self.assertEqual(self.runs(dictation), [])
        [record] = self.records(dictation)
        self.assertEqual((record['state'], record['kind']), ('not_read', 'ceiling'))
        self.assertLessEqual(dictation_jobs.spent_usd(dictation), Decimal('1.5'))

    def test_the_gates_are_read_again_before_the_read_r5_reads_3(self):
        """R5-READS-3: a house hold standing once the note's send returned stops the read - nothing more is sent."""
        dictation, _transcript, job = self.table_dictation()
        writer = LabelsWriter([written(tables.tag(tables.table_answer()))], [ls.true_ranges()])
        from dictation.note import stage as note_stage
        real = note_stage.note_hold_stands
        calls = {'n': 0}

        def hold_after_the_note():
            calls['n'] += 1
            return calls['n'] > 1  # the note's own gate passes; every later reading finds the hold
        with mock.patch.object(note_stage, 'note_hold_stands', side_effect=hold_after_the_note):
            self.run_stage(writer, job)
        self.assertIs(note_stage.note_hold_stands, real)
        self.assertEqual(writer.read_sends, [])
        [record] = self.records(dictation)
        self.assertEqual((record['state'], record['kind']), ('not_read', 'hold'))

    def test_write_it_again_reuses_the_valid_read_and_sends_nothing_more(self):
        dictation, transcript, job = self.table_dictation()
        self.run_stage(LabelsWriter([written(tables.tag(tables.table_answer()))], [ls.true_ranges()]), job)
        [first_run] = self.runs(dictation)
        dm.NoteDraft.objects.filter(dictation=dictation).update(replaced_at=NOW)
        dm.Dictation.objects.filter(pk=dictation.pk).update(state=dm.Dictation.WRITING)
        again = self.job_for(dictation)
        writer = LabelsWriter([written(tables.tag(tables.table_answer()))], [])
        self.assertEqual(self.run_stage(writer, again).state, dm.DictationJob.SUCCEEDED)
        self.assertEqual((len(writer.sends), writer.read_sends), (1, []))
        self.assertEqual(self.runs(dictation), [first_run])
        live = compose.live_draft(dictation)
        [record] = [edit.op for edit in dm.NoteEdit.objects.filter(draft=live) if edit.op.get('op') == 'labels']
        self.assertEqual((record['state'], record['run'], record.get('reused')), ('read', str(first_run.pk), True))

    def test_a_failed_read_is_made_again_when_the_note_is_written_again(self):
        dictation, _transcript, job = self.table_dictation()
        self.run_stage(LabelsWriter([written(tables.tag(tables.table_answer()))], ['x', 'x']), job)
        dm.NoteDraft.objects.filter(dictation=dictation).update(replaced_at=NOW)
        dm.Dictation.objects.filter(pk=dictation.pk).update(state=dm.Dictation.WRITING)
        writer = LabelsWriter([written(tables.tag(tables.table_answer()))], [ls.true_ranges()])
        self.run_stage(writer, self.job_for(dictation))
        self.assertEqual(len(writer.read_sends), 1)
        live = compose.live_draft(dictation)
        [record] = [edit.op for edit in dm.NoteEdit.objects.filter(draft=live) if edit.op.get('op') == 'labels']
        self.assertEqual(record['state'], 'read')

    def test_a_note_without_a_table_makes_no_read_and_records_none(self):
        dictation, _transcript, job = self.fresh()
        from tests.test_dictation_stage import answered
        writer = LabelsWriter([answered(self.fixed)], [ls.true_ranges()])
        self.assertEqual(self.run_stage(writer, job).state, dm.DictationJob.SUCCEEDED)
        self.assertEqual((len(writer.sends), writer.read_sends), (1, []))
        self.assertEqual(self.records(dictation), [])
        self.assertFalse(dm.DictationRun.objects.filter(dictation=dictation, adapter_version=LABELS_VERSION).exists())


class TheReadIsMadeAgainAtSignTests(AutomaticRowCheck, tables.RouteMixin, LineCheckCase):
    """D828 (1), D818 (D)'s pattern: a draft whose read was not made is labelled by Sign's check - the read made once
    more, a run of the check's job, before the check (so the check asks of the note as the labels group it); a read
    made is never sent again; the row-start read is not made for a labelled draft (D828 (6))."""

    def labels_records(self, dictation):
        return [edit.op for edit in dm.NoteEdit.objects.filter(draft__dictation=dictation).order_by('id')
                if edit.op.get('op') == 'labels']

    def check(self, dictation):
        self.asked(dictation)
        lc.store_answer(dictation)
        return lc.run_queued(dictation, store=False)

    def test_a_read_not_made_is_made_by_signs_check_before_the_check(self):
        dictation = self.table()
        ls.record(compose.live_draft(dictation), 'not_read', kind='unavailable')
        ls.store(self.template, ls.true_ranges())
        self.assertEqual(compose.load(dictation).evaluation.label_mode, checks.UNLABELLED)
        self.check(dictation)
        runs = list(dm.DictationRun.objects.filter(dictation=dictation).order_by('created_at')
                    .values_list('purpose', 'adapter_version', 'state'))
        self.assertIn((dm.DictationRun.CHECK_LINES, LABELS_VERSION, dm.DictationRun.SUCCEEDED), runs)
        self.assertEqual([op['state'] for op in self.labels_records(dictation)], ['not_read', 'read'])
        self.assertEqual(compose.load(dictation).evaluation.label_mode, checks.LABELLED)
        self.assertFalse(any(version == linecheck.STARTS_VERSION for _purpose, version, _state in runs),
                         'D828 (6): no row-start read for a labelled draft')

    def test_a_labelled_draft_whose_question_asks_words_makes_no_row_start_read(self):
        """D828 (6) (mutant mL10 survived without it): a labelled draft's question asking words is asked the content
        question by the check, and the row-start read is never made for it - the check's one run only."""
        from tests.test_dictation_tables_reads import left_out_answer
        dictation = self.table(left_out_answer())
        draft = compose.live_draft(dictation)
        run = ls.labelled_run(dictation, self.template, ls.true_ranges())
        ls.record(draft, 'read', run=run)
        evaluation = compose.load(dictation).evaluation
        self.assertEqual(evaluation.label_mode, checks.LABELLED)
        self.assertEqual([part['left_out'] for part in linecheck.asked_parts(evaluation)], [[37, 38]],
                         'the row question asks its words')
        self.check(dictation)
        versions = list(dm.DictationRun.objects.filter(dictation=dictation, purpose=dm.DictationRun.CHECK_LINES)
                        .values_list('adapter_version', flat=True))
        self.assertEqual(versions, [linecheck.REQUEST_VERSION], 'the check, and no row-start read')

    def test_a_read_made_is_never_sent_again_at_sign(self):
        dictation = self.table()
        draft = compose.live_draft(dictation)
        run = ls.labelled_run(dictation, self.template, ls.true_ranges())
        ls.record(draft, 'read', run=run)
        self.check(dictation)
        self.assertEqual(dm.DictationRun.objects.filter(dictation=dictation, adapter_version=LABELS_VERSION).count(), 1)
        self.assertEqual([op['state'] for op in self.labels_records(dictation)], ['read'])

    def test_signs_read_reads_the_gates_again_r5_reads_3(self):
        dictation = self.table()
        ls.record(compose.live_draft(dictation), 'not_read', kind='unavailable')
        ls.store(self.template, ls.true_ranges())
        from dictation.note import labels as module
        with mock.patch.object(module, 'gates_closed', return_value='hold'):
            self.check(dictation)
        self.assertFalse(dm.DictationRun.objects.filter(dictation=dictation, adapter_version=LABELS_VERSION).exists())
        self.assertEqual([(op['state'], op['kind']) for op in self.labels_records(dictation)],
                         [('not_read', 'unavailable'), ('not_read', 'hold')])


class TheStoredReadIsReadAgainAtEveryLoadTests(AutomaticRowCheck, tables.RouteMixin, LineCheckCase):
    """Q3-BRK T6 (break-q3): a stored read is used only while it is still a full read of his words, from the model asked;
    otherwise the draft is grouped as for a read not made - never with shifted positions."""

    def test_a_valid_read_labels_and_anything_else_does_not(self):
        dictation = self.table()
        draft = compose.live_draft(dictation)
        cases = (
            ('valid', dict(), checks.LABELLED),
            ('another model answered', dict(returned_model='claude-other-1'), checks.UNLABELLED),
            ('another document', dict(text_sha256='0' * 64), checks.UNLABELLED),
            ('an echo mismatch', dict(made=[dict(ls.true_ranges()[0], first_word='Arterial')] + ls.true_ranges()[1:]),
             checks.UNLABELLED),
        )
        for name, change, mode in cases:
            with self.subTest(name=name):
                made = change.pop('made', ls.true_ranges())
                run = ls.labelled_run(dictation, self.template, made, **change)
                ls.record(draft, 'read', run=run)
                self.assertEqual(compose.load(dictation).evaluation.label_mode, mode)
        ls.record(draft, 'read', run=None)  # a record naming no run
        self.assertEqual(compose.load(dictation).evaluation.label_mode, checks.UNLABELLED)

    def test_a_draft_with_no_labels_record_is_grouped_as_before(self):
        dictation = self.table()
        self.assertIsNone(compose.load(dictation).evaluation.label_mode)
