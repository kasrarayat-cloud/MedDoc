"""The note as data (dictation.agents.note) and as it stands (dictation.compose): what is read of an agent's answer, what
is not a note at all, what a finding's correction may do, and what may print. The doctor's acts through the routes are
tests.test_dictation_review's. Synthetic data only."""
from __future__ import annotations

import copy

from django.test import SimpleTestCase

from dictation import compose
from dictation.agents import instructions, note as notes
from dictation.agents.note import read_findings, read_note
from dictation.render import note_document
from tests import dictation_agent_support as a

LABELS = [f'S{number}' for number in range(1, 6)]


def table(**more):
    return {'title': 'Doses', 'as': 'table', 'columns': ['Week', 'Dose'], 'rows': [{'cells': ['1', '40 mg'], 'from': []}],
            **more}


def text(*lines, **more):
    return {'title': 'Plan', 'as': 'text', 'lines': [{'text': line, 'from': []} for line in lines], **more}


def written(*sections, **more):
    return {'title': 'Note', 'sections': list(sections), **more}


class ReadNoteTests(SimpleTestCase):
    def test_a_note_is_read_in_print_order_with_its_sources(self):
        made = read_note(written(
            {'title': ' Course \n of  care ', 'as': 'story', 'lines': [
                {'text': 'She\u2028is  well.', 'from': ['S2', 'S9', 'S2', 4]}, {'text': ' ', 'from': ['S3']},
                {'text': 'Home today.', 'from': ['DOCTOR'], 'para': True}]},
            {'title': 'Nothing said', 'as': 'text', 'lines': [{'text': '', 'from': ['S1']}]},
            table(rows=[{'cells': ['1', '40 mg'], 'from': ['S4']}, {'cells': ['2'], 'from': None}, {'cells': ['', ' ']}],
                  lines=[{'text': 'Then stop.', 'from': ['S5']}]),
            not_said=['Allergies', ' ', 'Pain score'], heard={'patient': 'Jane Synthetic'}), LABELS)
        self.assertEqual(made['note']['sections'], [
            {'id': 'T1', 'title': 'Course of care', 'as': 'text', 'columns': [], 'rows': [], 'lines': [
                {'id': 'N1', 'text': 'She is well.', 'from': ['S2'], 'by': 'agent', 'para': False},
                {'id': 'N2', 'text': 'Home today.', 'from': [], 'by': 'doctor', 'para': True}]},
            {'id': 'T2', 'title': 'Doses', 'as': 'table', 'columns': ['Week', 'Dose'], 'rows': [
                {'id': 'N3', 'cells': ['1', '40 mg'], 'from': ['S4'], 'by': 'agent'},
                {'id': 'N4', 'cells': ['2', ''], 'from': [], 'by': 'agent'}], 'lines': [
                {'id': 'N5', 'text': 'Then stop.', 'from': ['S5'], 'by': 'agent', 'para': False}]}])
        self.assertEqual(made['not_said'], ['Allergies', 'Pain score'])
        self.assertEqual(made['heard'], {**dict.fromkeys(notes.HEARD, ''), 'patient': 'Jane Synthetic'})

    def test_a_letters_section_has_no_heading(self):
        for given in ('', ' ', 'left out'):
            letter = text('Dear Dr. Example,', 'Thank you for the referral.', title=given)
            if given == 'left out':
                del letter['title']
            with self.subTest(given):
                [section] = read_note(written(letter), LABELS)['note']['sections']
                self.assertEqual((section['title'], len(section['lines'])), ('', 2))
                self.assertIn('[T1] no heading (text)', instructions.printed({'title': 'Letter', 'sections': [section]}))
                self.assertEqual(compose.problems({'title': 'Letter', 'sections': [section]}), [])

    def test_what_is_not_a_note_is_asked_for_again_never_repaired(self):
        for label, value in {
                'no object': [], 'no section': written(), 'only empty lines': written(text(' ')),
                'sections of another shape': {'title': 'Note', 'sections': {'1': text('x')}},
                'a section in words': written('Plan'), 'a heading that is no text': written(text('x', title=None)),
                'a heading too long': written(text('x', title='x' * 81)), 'a line of numbers': written(text(5)),
                'a line too long': written(text('x' * 2001)), 'half a character': written(text('\ud83d')),
                'a line in a list': written({'title': 'Plan', 'as': 'list', 'lines': ['x']}),
                'one column': written(table(columns=['Week'])), 'eight columns': written(table(columns=list('abcdefgh'))),
                'a column twice': written(table(columns=['Week', 'week'])),
                'more cells than columns': written(table(rows=[{'cells': ['1', '40 mg', 'daily']}])),
                'a cell of a number': written(table(rows=[{'cells': [1, '40 mg']}])),
                'too many lines': written(text(*['x'] * 501)), 'too many sections': written(*[text('x')] * 41),
                'a source that is no list': written({'title': 'Plan', 'as': 'text', 'lines': [{'text': 'x', 'from': 'S1'}]})
        }.items():
            with self.subTest(label), self.assertRaises(notes.Unreadable):
                read_note(value, LABELS)

    def test_what_was_heard_of_the_header_is_kept_only_in_its_form(self):
        self.assertEqual(notes.read_heard({
            'patient': ['Jane'], 'date_of_birth': 'January 1, 1970', 'date_of_service': '2027-01-14',
            'place_of_service': ' Synthetic  Clinic ', 'referring_clinician': 'x' * 201, 'insurance': 'medicare'}),
            {'patient': '', 'date_of_birth': '', 'date_of_service': '2027-01-14', 'place_of_service': 'Synthetic Clinic',
             'referring_clinician': ''})
        self.assertEqual(notes.read_heard('today'), dict.fromkeys(notes.HEARD, ''))


class ReadFindingsTests(SimpleTestCase):
    def setUp(self):
        self.note = read_note(a.note(), LABELS)['note']

    def read(self, **finding):
        [found] = read_findings({'findings': [{**a.WRONG_SIZE, **finding}]}, self.note, LABELS)
        return found

    def test_a_finding_keeps_only_a_place_and_a_correction_that_fit_the_note(self):
        row = a.WRONG_SIZE['fix']
        for given, line, section, fix in (
                ({}, 'N2', 'T2', row), ({'section': 'T9'}, 'N2', 'T2', row),
                ({'line': 'N1', 'fix': 'High risk.'}, 'N1', 'T1', 'High risk.'),
                ({'line': 'N1'}, 'N1', 'T1', ''), ({'fix': 'Ascending colon, 6 mm'}, 'N2', 'T2', ''),
                ({'fix': row[:3]}, 'N2', 'T2', ''), ({'fix': ['', '', '', '']}, 'N2', 'T2', ''),
                ({'fix': [6, '', '', '']}, 'N2', 'T2', ''), ({'fix': 'x' * 2001, 'line': 'N1'}, 'N1', 'T1', ''),
                ({'kind': 'unclear'}, 'N2', 'T2', ''), ({'line': 'N9', 'section': 'T9'}, '', '', ''),
                ({'line': ['N2', 'N3']}, '', 'T2', row), ({'line': {}, 'section': []}, '', '', ''),
                ({'line': 'N2, N3', 'kind': 'missing'}, '', 'T2', row)):
            with self.subTest(given):
                found = self.read(**given)
                self.assertEqual((found['line'], found['section'], found['fix']), (line, section, fix))
        self.assertEqual(self.read(said=['S3', 'N3', 'S3'])['said'], ['S3'])

    def test_an_answer_that_is_no_list_of_findings_is_asked_for_again(self):
        for answer in ([], {}, {'findings': None}, {'findings': ['N2 is wrong']}, {'findings': [{**a.WRONG_SIZE, 'note': ' '}]},
                       {'findings': [{**a.WRONG_SIZE, 'kind': 'style'}]}, {'findings': [a.WRONG_SIZE] * 61}):
            with self.subTest(str(answer)[:60]), self.assertRaises(notes.Unreadable):
                read_findings(answer, self.note, LABELS)

    def test_only_what_was_left_out_is_ever_added(self):
        """A correction of a line that could not be found must never be put beside the wrong line."""
        row = a.WRONG_SIZE['fix']
        for given, edit in (
                ({}, {'op': 'line', 'id': 'N2', 'cells': row}),
                ({'line': 'N1', 'fix': 'High risk.'}, {'op': 'line', 'id': 'N1', 'text': 'High risk.'}),
                ({'kind': 'added', 'fix': ''}, {'op': 'remove', 'id': 'N2'}),
                ({'kind': 'missing', 'line': ''}, {'op': 'add', 'section': 'T2', 'from': ['S3'], 'cells': row}),
                ({'kind': 'changed', 'line': ['N2', 'N3']}, None), ({'kind': 'added', 'line': 'N2, N3'}, None),
                ({'kind': 'misplaced', 'line': ''}, None), ({'kind': 'changed', 'fix': ''}, None),
                ({'kind': 'missing', 'line': '', 'section': ''}, None), ({'kind': 'unclear'}, None)):
            with self.subTest(given):
                self.assertEqual(compose.correction(self.read(**given)), edit)

    def test_a_doubt_only_the_doctor_ends_stays_until_answered(self):
        doubt = {**self.read(kind='unclear', said=['S4']), 'note': 'The size was not said.'}
        self.assertEqual([one['id'] for one in notes.with_doubts([self.read()], [doubt])], ['F1', 'F2'])
        again = self.read(kind='unclear', said=['S4', 'S5'])
        self.assertEqual(notes.with_doubts([again], [doubt]), [again])  # raised again: asked once


class EditedTests(SimpleTestCase):
    def test_an_edit_never_changes_the_note_it_was_made_on(self):
        note = read_note(a.note(), LABELS)['note']
        before = copy.deepcopy(note)
        after = notes.edited(note, {'op': 'remove', 'id': 'N1'}, 1)
        self.assertEqual((note, len(after['sections'])), (before, 2))
        self.assertEqual(notes.difference(before, after), {'lines': [], 'gone': ['Average risk screening.']})
        moved = {**after, 'sections': after['sections'][::-1]}
        self.assertEqual(notes.difference(after, moved), {'lines': [], 'gone': []})

    def test_what_an_agent_reads_back_is_the_note_line_by_line(self):
        note = notes.edited(read_note(a.note(), LABELS)['note'], {'op': 'line', 'id': 'N4', 'text': 'In three years.'}, 1)
        self.assertEqual(instructions.printed(note).split('\n'), [
            'Title: Colonoscopy Report', '[T1] Indication (text)', 'N1 | Average risk screening. | from S2',
            '[T2] Polyps (table: Location ; Size ; Shape ; Removal)',
            'N2 | Location: Ascending colon ; Size: 6 mm ; Shape: Sessile ; Removal: Cold snare | from S3',
            'N3 | Location: Sigmoid colon ; Size: 4 mm ; Shape: (empty) ; Removal: Cold forceps | from S4',
            '[T3] Plan (list)', 'N4 | In three years. | typed by the doctor'])


class WhatMayPrintTests(SimpleTestCase):
    def test_the_headers_fields(self):
        for name, value, problem in (
                ('patient', 'Jane Synthetic', ''), ('patient', '', 'empty'), ('place_of_service', '', ''),
                ('place_of_service', 'x' * 201, 'too_long'), ('place_of_service', 'Room \u0663 \u0661\u0665', 'unprintable'),
                ('place_of_service', 'Room \u0628', 'unprintable'), ('place_of_service', 'Room 3 15', ''),
                ('place_of_service', 'Synthetic  Center', 'unprintable'), ('patient', 'Jane \u202eSynthetic', 'unprintable'),
                ('date_of_birth', '1970-01-01', ''), ('date_of_birth', '1970-02-30', 'date'), ('date_of_birth', '1970-1-1', 'date'),
                ('date_of_service', '', 'date'), ('insurance', 'commercial', ''), ('insurance', 'gold', 'insurance')):
            with self.subTest(name=name, value=value):
                self.assertEqual(compose.field_problem(name, value), problem)
        self.assertEqual(compose.tidy(' Synthetic\u2003 Center\r\n'), 'Synthetic Center')
        self.assertIsNone(note_document.printable_problem('Synthetic\u00a0Center'))  # printed as itself

    def test_the_name_the_note_is_signed_with(self):
        for name, problem in (('Dr Jane Synthetic, MD', ''), ('', 'unset'), (None, 'unset'), ('Dr  Jane', 'not_normalised'),
                              ('Dr Jane ', 'not_normalised'), ('J' * 121, 'too_long'), ('Dr\u200b Jane', 'hidden'),
                              ('...', 'no_letter_or_digit'), ('Dr \u0628\u0628', 'unprintable'), ('DrJane', 'username')):
            with self.subTest(name=name):
                self.assertEqual(compose.name_problem(name, 'drjane'), problem)

    def test_what_the_files_cannot_print_is_named_with_its_place(self):
        note = read_note(written(text('Well \U0001f600.', title='Plan \u0628'),
                                 table(rows=[{'cells': ['x' * 200, '40 mg'], 'from': []}])), LABELS)['note']
        self.assertEqual([(one['code'], one['section'], one['line']) for one in compose.problems(note)],
                         [('character', 'T1', ''), ('character', 'T1', 'N1'), ('too_wide', 'T2', 'N2')])
        self.assertEqual([one['what'] for one in compose.problems(note)],
                         ['ARABIC LETTER BEH', 'GRINNING FACE', 'x' * 200])
        self.assertEqual(compose.problems(read_note(a.note(), LABELS)['note']), [])
