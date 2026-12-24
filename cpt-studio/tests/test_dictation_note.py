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


def note_of(*sections, **more):
    return read_note(written(*sections, **more), LABELS)['note']


def words_of(note):
    return [notes.said(section, item) for section, item in notes.lines(note)]


class ReadNoteTests(SimpleTestCase):
    def test_a_note_is_read_in_print_order_with_its_sources(self):
        made = read_note(written(
            {'title': ' Course \n of  care ', 'as': 'story', 'lines': [
                {'text': 'She\u2028is  well.', 'from': ['S2', 'S9', 'S2', 4]}, {'text': ' ', 'from': ['S3']},
                {'text': 'Home today.', 'para': True}]},
            {'title': 'Nothing said', 'as': 'text', 'lines': [{'text': '', 'from': ['S1']}]},
            table(rows=[{'cells': ['1', '40 mg'], 'from': ['S4']}, {'cells': ['2', ''], 'from': None}, {'cells': ['', ' ']}],
                  lines=[{'text': 'Then stop.', 'from': ['S5']}]),
            not_said=['Allergies', ' ', 'Pain score'], heard={'patient': 'Jane Synthetic'}), LABELS)
        self.assertEqual(made['note']['sections'], [
            {'id': 'T1', 'title': 'Course of care', 'as': 'text', 'columns': [], 'rows': [], 'lines': [
                {'id': 'N1', 'text': 'She is well.', 'from': ['S2'], 'by': 'agent', 'para': False},
                {'id': 'N2', 'text': 'Home today.', 'from': [], 'by': 'agent', 'para': True}]},
            {'id': 'T2', 'title': 'Doses', 'as': 'table', 'columns': ['Week', 'Dose'], 'rows': [
                {'id': 'N3', 'cells': ['1', '40 mg'], 'from': ['S4'], 'by': 'agent'},
                {'id': 'N4', 'cells': ['2', ''], 'from': [], 'by': 'agent'}], 'lines': [
                {'id': 'N5', 'text': 'Then stop.', 'from': ['S5'], 'by': 'agent', 'para': False}]}])
        self.assertEqual(made['not_said'], ['Allergies', 'Pain score'])
        self.assertEqual(made['heard'], {**dict.fromkeys(notes.HEARD, ''), 'patient': 'Jane Synthetic'})

    def test_rows_are_a_table_whatever_the_section_calls_itself(self):
        """Not one row is ever dropped for a word beside it; a table without a row is text."""
        for named in ('list', 'text', 'Table', None):
            with self.subTest(named):
                [section] = note_of(table(**{'as': named}))['sections']
                self.assertEqual((section['as'], section['columns'], section['rows'][0]['cells']),
                                 ('table', ['Week', 'Dose'], ['1', '40 mg']))
        [section] = note_of(table(rows=[{'cells': ['', '']}], lines=[{'text': 'No dose was set.'}], columns=['Week']))['sections']
        self.assertEqual((section['as'], section['columns'], section['rows'], len(section['lines'])), ('text', [], [], 1))

    def test_a_letters_section_has_no_heading(self):
        for given in ('', ' ', 'left out'):
            letter = text('Dear Dr. Example,', 'Thank you for the referral.', title=given)
            if given == 'left out':
                del letter['title']
            with self.subTest(given):
                [section] = note_of(letter)['sections']
                self.assertEqual((section['title'], len(section['lines'])), ('', 2))
                self.assertIn('[T1] no heading (text)', instructions.printed({'title': 'Letter', 'sections': [section]}))
                self.assertEqual(compose.problems({'title': 'Letter', 'sections': [section]}), [])

    def test_what_is_not_a_note_is_asked_for_again_never_repaired(self):
        for label, value in {
                'no object': [], 'no section': written(), 'only empty lines': written(text(' ')),
                'sections of another shape': {'title': 'Note', 'sections': {'1': text('x')}},
                'a section in words': written('Plan'), 'a heading that is no text': written(text('x', title=None)),
                'a title too long': written(text('x'), title='x' * 121),
                'a heading too long': written(text('x', title='x' * 161)), 'a line of numbers': written(text(5)),
                'a line too long': written(text('x' * 2001)), 'half a character': written(text('\ud83d')),
                'a line in a list': written({'title': 'Plan', 'as': 'list', 'lines': ['x']}),
                'one column': written(table(columns=['Week'], rows=[{'cells': ['1']}])),
                'eight columns': written(table(columns=list('abcdefgh'), rows=[{'cells': list('12345678')}])),
                'a column twice': written(table(columns=['Week', 'week'])), 'an empty column': written(table(columns=['', 'Dose'])),
                'a column too long': written(table(columns=['Week', 'x' * 81])),
                'rows without columns': written(text('x', rows=[{'cells': ['1', '40 mg']}])),
                'more cells than columns': written(table(rows=[{'cells': ['1', '40 mg', 'daily']}])),
                'fewer cells than columns': written(table(rows=[{'cells': ['40 mg']}])),
                'a cell of a number': written(table(rows=[{'cells': [1, '40 mg']}])),
                'too many lines': written(text(*['x'] * 501)), 'too many sections': written(*[text('x')] * 41),
                'a source that is no list': written({'title': 'Plan', 'as': 'text', 'lines': [{'text': 'x', 'from': 'S1'}]})
        }.items():
            with self.subTest(label), self.assertRaises(notes.Unreadable):
                read_note(value, LABELS)

    def test_a_little_over_the_length_asked_for_still_reads(self):
        """The agents are told smaller limits than these; a heading or a remark a few words over them fails no note."""
        for named in ("title>\", at most 60", ):
            self.assertNotIn(named, instructions.WRITE)
        for told in ('at most 60 characters', 'at most 80 characters', 'at most 40 characters'):
            self.assertIn(told, instructions.WRITE)
        made = read_note(written(table(title='x' * 160, columns=['Location (segment and distance from the anal verge)', 'Dose']),
                                 title='x' * 120, not_said=['x' * 600]), LABELS)
        self.assertEqual((len(made['note']['title']), len(made['note']['sections'][0]['title']), len(made['not_said'][0])),
                         (120, 160, 600))

    def test_what_was_heard_of_the_header_is_kept_only_in_its_form(self):
        self.assertEqual(notes.read_heard({
            'patient': ['Jane'], 'date_of_birth': 'January 1, 1970', 'date_of_service': '2027-01-14',
            'place_of_service': ' Synthetic  Clinic ', 'referring_clinician': 'x' * 201, 'insurance': 'medicare'}),
            {'patient': '', 'date_of_birth': '', 'date_of_service': '2027-01-14', 'place_of_service': 'Synthetic Clinic',
             'referring_clinician': ''})
        self.assertEqual(notes.read_heard('today'), dict.fromkeys(notes.HEARD, ''))

    def test_only_what_the_doctor_typed_is_ever_the_doctors(self):
        """A corrected note comes back whole from an agent: a line stays the doctor's while it reads as they typed it, and
        one an agent wrote is the agent's whatever source it names - named as the doctor's request only when one was made."""
        before = notes.edited(note_of(text('Start aspirin 81 mg daily.', 'Return in a week.'), table()),
                              {'op': 'line', 'id': 'N1', 'text': 'Start aspirin 325 mg daily.'}, 1)
        before = notes.edited(before, {'op': 'line', 'id': 'N3', 'cells': ['1', '30 mg']}, 2)
        again = written(text('Start aspirin 325 mg daily.', 'Return in two weeks.'), table(rows=[
            {'cells': ['1', '30 mg'], 'from': ['DOCTOR']}, {'cells': ['30 mg', '1'], 'from': ['DOCTOR', 'S2']}]))
        for asked, source in ((False, ['S2']), (True, ['DOCTOR', 'S2'])):
            made = read_note(again, [*LABELS, *(['DOCTOR'] if asked else [])], before)['note']
            self.assertEqual([(item['by'], item['from']) for _section, item in notes.lines(made)],
                             [('doctor', []), ('agent', []), ('doctor', []), ('agent', source)])
        printed = instructions.printed(made)
        self.assertIn('Start aspirin 325 mg daily. | typed by the doctor', printed)
        self.assertIn("Week: 30 mg ; Dose: 1 | from S2 and the doctor's request", printed)
        self.assertEqual(note_of(text('She takes warfarin.'))['sections'][0]['lines'][0]['by'], 'agent')


class ReadFindingsTests(SimpleTestCase):
    def setUp(self):
        self.note = read_note(a.note(), LABELS)['note']

    def read(self, **finding):
        [found] = read_findings({'findings': [{**a.WRONG_SIZE, **finding}]}, self.note, LABELS)
        return found

    def after(self, **finding):
        """What the note reads like after the finding's correction; None when it offers none."""
        made = notes.corrected(self.note, self.read(**finding), 7)
        return None if made is None else words_of(made)

    def test_a_correction_is_kept_whole_or_not_at_all(self):
        """One that names no place, or whose words do not fit it, is no correction: never another act (a removal), never
        half of one. The finding stays."""
        row = a.WRONG_SIZE['fix']
        for given, line, do, fix in (
                ({}, 'N2', 'replace', row), ({'line': 'N1', 'fix': 'High risk.'}, 'N1', 'replace', 'High risk.'),
                ({'line': 'title', 'fix': 'Upper endoscopy'}, 'title', 'replace', 'Upper endoscopy'),
                ({'line': 'T1', 'fix': 'History'}, 'T1', 'replace', 'History'),
                ({'line': 'T1', 'fix': 'x' * 161}, 'T1', '', ''), ({'line': 'title', 'fix': ['x']}, 'title', '', ''),
                ({'line': 'N1', 'fix': ''}, 'N1', '', ''), ({'fix': 'Ascending colon; 6 mm; ; Cold snare'}, 'N2', '', ''),
                ({'fix': row[:3]}, 'N2', '', ''), ({'fix': ['', '', '', '']}, 'N2', '', ''),
                ({'fix': [6, '', '', '']}, 'N2', '', ''), ({'fix': 'x' * 2001, 'line': 'N1'}, 'N1', '', ''),
                ({'do': 'remove'}, 'N2', 'remove', ''), ({'do': 'remove', 'line': 'T2'}, 'T2', '', ''),
                ({'do': 'delete it'}, 'N2', '', ''), ({'do': ''}, 'N2', '', ''), ({'do': ['remove']}, 'N2', '', ''),
                ({'kind': 'added', 'fix': 'Ascending colon; 6 mm'}, 'N2', '', ''), ({'kind': 'unclear'}, 'N2', '', ''),
                ({'line': 'N9'}, '', '', ''), ({'line': ['N2', 'N3']}, '', '', ''), ({'line': 'N2, N3'}, '', '', ''),
                ({'line': {}, 'section': [], 'after': 4}, '', '', '')):
            with self.subTest(given):
                found = self.read(**given)
                self.assertEqual((found['line'], found['do'], found['fix']), (line, do, fix))
                self.assertEqual(found['note'], a.WRONG_SIZE['note'])
        self.assertEqual(self.read(said=['S3', 'N3', 'S3'])['said'], ['S3'])

    def test_an_answer_that_is_no_list_of_findings_is_asked_for_again(self):
        for answer in ([], {}, {'findings': None}, {'findings': ['N2 is wrong']}, {'findings': [{**a.WRONG_SIZE, 'note': ' '}]},
                       {'findings': [{**a.WRONG_SIZE, 'kind': 'style'}]}, {'findings': [a.WRONG_SIZE] * 61}):
            with self.subTest(str(answer)[:60]), self.assertRaises(notes.Unreadable):
                read_findings(answer, self.note, LABELS)

    def test_what_was_left_out_is_added_beside_a_line_and_never_over_it(self):
        polyp, rectum = {'kind': 'missing', 'do': 'add'}, ['Rectum', '2 mm', '', 'Cold forceps']
        first, second = words_of(self.note)[1:3]
        added = 'Location: Rectum; Size: 2 mm; Removal: Cold forceps'
        for given, order in (
                ({'section': 'T2', 'after': 'N2'}, [first, added, second]), ({'section': 'T2'}, [first, second, added]),
                ({'line': 'N2'}, [first, added, second]), ({'line': '', 'after': 'N3'}, [first, second, added]),
                ({'section': 'T2', 'after': 'N4'}, [first, second, added]), ({'section': 'T9', 'after': 'N2'}, [first, added, second]),
                ({'section': 'T2', 'after': 'T2'}, [added, first, second]), ({'section': 'T2', 'after': 'T1'}, [first, second, added]),
                ({'section': 'T2', 'line': 'T2'}, [first, second, added])):
            with self.subTest(given):
                self.assertEqual(self.after(**{**polyp, 'line': '', 'fix': rectum, **given})[1:4], order)
        found = self.read(**{**polyp, 'line': 'N2', 'fix': rectum})
        self.assertEqual((found['line'], found['section'], found['after']), ('', 'T2', 'N2'))  # N2 itself is right
        for given in ({'line': '', 'fix': rectum}, {'section': 'T2', 'fix': rectum[:3]}, {'section': 'T1', 'fix': rectum},
                      {'section': 'T2', 'fix': ''}):
            with self.subTest(given):
                self.assertIsNone(self.after(**{**polyp, 'line': '', **given}))
        self.assertEqual(self.after(**polyp, section='T2', line='', fix='No other polyp.')[3], 'No other polyp.')

    def test_a_misplaced_line_goes_where_it_belongs(self):
        """Its own words, or the words it needs there; a place that is the one it has is no correction."""
        knees = read_note({'title': 'Knee visit', 'sections': [
            text('No effusion, full motion.', 'There is a large effusion.', title='Right knee'),
            text('Aspirate today.', title='Left knee'), table()]}, LABELS)['note']
        self.note = knees
        move = {'kind': 'misplaced', 'do': 'move', 'line': 'N2', 'fix': ''}
        for given, printed in (
                ({'section': 'T2'}, ['No effusion, full motion.', 'Aspirate today.', 'There is a large effusion.']),
                ({'section': '', 'after': 'N3', 'fix': 'A large effusion.'},
                 ['No effusion, full motion.', 'Aspirate today.', 'A large effusion.'])):
            with self.subTest(given):
                self.assertEqual(self.after(**{**move, **given})[:3], printed)
        made = notes.corrected(knees, self.read(**move, section='T2'), 7)
        self.assertEqual([item['id'] for _section, item in notes.lines(made)], ['N1', 'N3', 'N2', 'N4'])
        self.assertEqual([one['by'] for one in made['sections'][1]['lines']], ['agent', 'doctor'])
        for given in ({'section': 'T1'}, {'section': 'T1', 'after': 'N1'}, {'section': 'T1', 'after': 'N2'}, {'section': ''},
                      {'section': 'T9'}, {'line': 'N9', 'section': 'T2'}, {'line': 'N4', 'section': 'T2'},
                      {'section': 'T3', 'fix': ['1']}):
            with self.subTest(given):
                self.assertIsNone(self.after(**{**move, **given}))
        self.assertEqual(self.after(**{**move, 'section': 'T1', 'line': 'N1'})[:2],
                         ['There is a large effusion.', 'No effusion, full motion.'])  # the order alone is a change

    def test_a_correction_that_changes_nothing_or_has_no_place_any_more_is_none(self):
        self.assertIsNone(self.after())  # the row reads 6 mm already
        self.assertIsNone(self.after(line='title', fix='Colonoscopy Report'))
        size = self.read(fix=['Ascending colon', '8 mm', 'Sessile', 'Cold snare'])
        self.assertIsNotNone(notes.corrected(self.note, size))
        gone = notes.edited(self.note, {'op': 'remove', 'id': 'N2'}, 1)
        self.assertIsNone(notes.corrected(gone, size))

    def test_what_is_added_or_taken_out_leaves_a_letters_paragraphs(self):
        letter = {'title': 'Letter', 'sections': [{'title': '', 'as': 'text', 'lines': [
            {'text': 'Dear Dr. Example,'}, {'text': 'She feels well.', 'para': True}, {'text': 'She denies chest pain.'},
            {'text': 'Sincerely,', 'para': True}]}]}
        self.note = read_note(letter, LABELS)['note']
        [found] = read_findings({'findings': [{'kind': 'missing', 'line': '', 'said': ['S5'], 'note': 'The plan was said.',
                                               'do': 'add', 'section': 'T1', 'after': 'N3',
                                               'fix': 'Repeat colonoscopy in five years.'}]}, self.note, LABELS)
        paragraphs = [' '.join(line['text'] for line in group) for group in
                      notes.printed_lines(notes.corrected(self.note, found, 9)['sections'][0])[1]]
        self.assertEqual(paragraphs, ['Dear Dr. Example,', 'She feels well. She denies chest pain. '
                                      'Repeat colonoscopy in five years.', 'Sincerely,'])
        for act in ({'op': 'remove', 'id': 'N2'}, {'op': 'line', 'id': 'N2', 'text': ''}):
            lines = notes.edited(self.note, act, 1)['sections'][0]['lines']
            self.assertEqual([(line['text'], line['para']) for line in lines],
                             [('Dear Dr. Example,', False), ('She denies chest pain.', True), ('Sincerely,', True)])

    def test_a_doubt_only_the_doctor_ends_stays_until_answered(self):
        """Raised again in the same words it is asked once; another doubt about the same line never takes its place. Each keeps
        its number, and no number is given twice, whatever an agent says twice."""
        side = {**self.read(kind='unclear', said=['S1', 'S4']), 'note': 'Right hip first, left hip later: which side?'}
        heard = {**self.read(kind='unclear', said=['S1'], note='"Standing hide" was probably misheard.'), 'id': 'F2'}
        found = notes.with_doubts([self.read(), {**heard, 'id': 'F1'}], [side, heard], 3)
        self.assertEqual([(one['id'], one['note']) for one in found],
                         [('F3', a.WRONG_SIZE['note']), ('F2', heard['note']), ('F1', side['note'])])
        self.assertEqual([one['id'] for one in notes.with_doubts([heard, heard], [side, heard], 3)], ['F2', 'F3', 'F1'])
        other = {**heard, 'line': 'N3'}  # the same question about another line is another doubt
        self.assertEqual([one['line'] for one in notes.with_doubts([heard], [heard, other])], ['N2', 'N3'])

    def test_what_is_carried_to_a_newer_note_names_the_line_that_still_reads_the_same(self):
        after = notes.edited(self.note, {'op': 'remove', 'id': 'N1'}, 1)
        renumbered = read_note({'title': 'x', 'sections': [
            {key: section[key] for key in ('title', 'as', 'columns', 'rows', 'lines')} for section in after['sections']]},
            LABELS)['note']
        carried = notes.carried([self.read(), self.read(line='N1'), self.read(line='title', fix='x'), self.read(line='T2', fix='x')],
                                self.note, renumbered)
        self.assertEqual([(one['line'], one['section'], one['do'], one['fix'], one['after']) for one in carried],
                         [('N1', 'T1', '', '', ''), ('', '', '', '', ''), ('title', '', '', '', ''), ('T1', 'T1', '', '', '')])


class EditedTests(SimpleTestCase):
    def test_an_edit_never_changes_the_note_it_was_made_on(self):
        note = read_note(a.note(), LABELS)['note']
        before = copy.deepcopy(note)
        after = notes.edited(note, {'op': 'remove', 'id': 'N1'}, 1)
        self.assertEqual((note, len(after['sections'])), (before, 2))

    def test_what_changed_is_every_word_that_stands_otherwise(self):
        """A value in another column, a column or a heading of the other side, a copy fewer, another title: each is told."""
        eyes = {'title': 'Eyes', 'as': 'table', 'columns': ['Test', 'Right eye', 'Left eye'], 'rows': [
            {'cells': ['Cataract', 'Dense', '']}, {'cells': ['Cataract', 'Dense', '']}, {'cells': ['Pressure', '31', '14']}]}
        before = note_of(eyes, text('Return in a week.'))
        same = {'title': False, 'lines': [], 'gone': [], 'moved': False}
        dense, pressure = 'Test: Cataract; Right eye: Dense', 'Test: Pressure; Right eye: 31; Left eye: 14'
        rows = eyes['rows']
        for label, sections, title, changed in (
                ('nothing', (eyes, text('Return in a week.')), 'Note', same),
                ('the order', (text('Return in a week.'), eyes), 'Note', {**same, 'lines': ['N1']}),
                ('the order and the title', (text('Return in a week.'), eyes), 'Eye visit',
                 {**same, 'title': True, 'lines': ['N1']}),
                ('the title', (eyes, text('Return in a week.')), 'Eye visit', {**same, 'title': True}),
                ('a value in the other eye', ({**eyes, 'rows': [rows[0], {'cells': ['Cataract', '', 'Dense']}, rows[2]]},
                                              text('Return in a week.')), 'Note', {**same, 'lines': ['N2'], 'gone': [dense]}),
                ('one copy fewer', ({**eyes, 'rows': rows[1:]}, text('Return in a week.')), 'Note', {**same, 'gone': [dense]}),
                ('the columns swapped', ({**eyes, 'columns': ['Test', 'Left eye', 'Right eye']}, text('Return in a week.')),
                 'Note', {**same, 'lines': ['N1', 'N2', 'N3'], 'gone': [dense, dense, pressure]}),
                ('another heading', (eyes, text('Return in a week.', title='Left eye')), 'Note', {**same, 'lines': ['N4']})):
            with self.subTest(label):
                self.assertEqual(notes.difference(before, note_of(*sections, title=title)), changed)

    def test_how_the_same_lines_are_laid_out_is_told_only_where_it_prints_otherwise(self):
        def plan(form, *paras, title='Plan'):
            return note_of({'title': title, 'as': form, 'lines': [{'text': f'Step {at}.', 'para': para}
                                                                  for at, para in enumerate(paras)]})
        told = {'title': False, 'lines': [], 'gone': []}
        for label, before, after, moved in (
                ('numbered', plan('text', False, False), plan('list', False, False), True),
                ('parted', plan('text', False, False), plan('text', False, True), True),
                ('a list prints no paragraphs', plan('list', False, False), plan('list', False, True), False),
                ('the first line begins one anyway', plan('text', False, False), plan('text', True, False), False),
                ('one line is never numbered', plan('text', False), plan('list', False), False)):
            with self.subTest(label):
                self.assertEqual(notes.difference(before, after), {**told, 'moved': moved})
        titled = {**plan('list', False, False), 'title': 'Follow-up'}
        self.assertEqual(notes.difference(plan('text', False, False), titled), {**told, 'title': True, 'moved': True})

    def test_what_an_agent_reads_back_is_the_note_line_by_line(self):
        note = notes.edited(read_note(a.note(), LABELS)['note'], {'op': 'line', 'id': 'N4', 'text': 'In three years.'}, 1)
        self.assertEqual(instructions.printed(note).split('\n'), [
            'Title: Colonoscopy Report', '[T1] Indication (text)', 'N1 | Average risk screening. | from S2',
            '[T2] Polyps (table: Location ; Size ; Shape ; Removal)',
            'N2 | Location: Ascending colon ; Size: 6 mm ; Shape: Sessile ; Removal: Cold snare | from S3',
            'N3 | Location: Sigmoid colon ; Size: 4 mm ; Shape: (empty) ; Removal: Cold forceps | from S4',
            '[T3] Plan (list)', 'N4 | In three years. | typed by the doctor'])

    def test_the_corrector_reads_what_each_finding_asks(self):
        found = {'kind': 'changed', 'said': ['S3'], 'note': 'Said otherwise.', 'section': 'T2', 'after': 'N2', 'fix': ['Rectum', '']}
        for given, printed in (
                ({'line': 'N2', 'do': 'replace'}, 'N2 | changed | said in S3 | Said otherwise. | suggested: write: Rectum ; (empty)'),
                ({'line': 'N2', 'do': 'remove', 'fix': ''}, 'N2 | changed | said in S3 | Said otherwise. | suggested: take the line out'),
                ({'line': '', 'do': 'add'}, 'not in the document | changed | said in S3 | Said otherwise. | suggested: '
                                            'add to T2 after N2: Rectum ; (empty)'),
                ({'line': 'N4', 'do': 'move', 'after': '', 'fix': ''}, 'N4 | changed | said in S3 | Said otherwise. | suggested: '
                                                                       'move to T2, at its end'),
                ({'line': '', 'do': 'add', 'after': 'T2'}, 'not in the document | changed | said in S3 | Said otherwise. | '
                                                           'suggested: add to T2, at its beginning: Rectum ; (empty)'),
                ({'line': 'T2', 'do': 'replace', 'fix': ''}, 'T2 | changed | said in S3 | Said otherwise.'),
                ({'line': 'title', 'do': '', 'said': [], 'fix': ''}, 'title | changed | said in no line named | Said otherwise.')):
            with self.subTest(given):
                self.assertEqual(instructions.findings([{**found, **given}]), f'- {printed}')


class WhatMayPrintTests(SimpleTestCase):
    def test_the_headers_fields(self):
        for name, value, problem in (
                ('patient', 'Jane Synthetic', ''), ('patient', '', 'empty'), ('place_of_service', '', ''),
                ('place_of_service', 'x' * 201, 'too_long'), ('date_of_birth', '1' * 2_000_000, 'too_long'),
                ('insurance', 'x' * 201, 'too_long'), ('place_of_service', 'Room \u0663 \u0661\u0665', 'unprintable'),
                ('place_of_service', 'Room \u0628', 'unprintable'), ('place_of_service', 'Room 3 15', ''),
                ('place_of_service', 'Synthetic  Center', 'unprintable'), ('patient', 'Jane \u202eSynthetic', 'unprintable'),
                ('date_of_birth', '1970-01-01', ''), ('date_of_birth', '1970-02-30', 'date'), ('date_of_birth', '1970-1-1', 'date'),
                ('date_of_service', '', 'date'), ('insurance', 'commercial', ''), ('insurance', 'gold', 'insurance')):
            with self.subTest(name=name, value=value[:30]):
                self.assertEqual(compose.field_problem(name, value), problem)
        self.assertEqual(compose.tidy(' Synthetic\u2003 Center\r\n'), 'Synthetic Center')
        self.assertIsNone(note_document.printable_problem('Synthetic\u00a0Center'))  # printed as itself

    def test_the_name_the_note_is_signed_with(self):
        for name, problem in (('Dr Jane Synthetic, MD', ''), ('', 'unset'), (None, 'unset'), ('Dr  Jane', 'not_normalised'),
                              ('Dr Jane ', 'not_normalised'), ('J' * 121, 'too_long'), ('Dr\u200b Jane', 'hidden'),
                              ('...', 'no_letter_or_digit'), ('Dr \u0628\u0628', 'unprintable'), ('DrJane', 'username')):
            with self.subTest(name=name):
                self.assertEqual(compose.name_problem(name, 'drjane'), problem)

    def test_a_headings_capitals_never_change_what_it_says(self):
        """The capital of the micro sign looks like an M: 50 µg would read 50 MG."""
        for title, printed in (('Fentanyl 50 \u00b5g patch', 'FENTANYL 50 \u00b5G PATCH'), ('\u03b2-blocker, caf\u00e9', '\u03b2-BLOCKER, CAF\u00c9'),
                               ('Gro\u00dfe Zehe', 'GRO\u00dfE ZEHE'), ('Plan', 'PLAN'), ('', '')):
            with self.subTest(title):
                self.assertEqual(note_document.capitals(title), printed)

    def test_what_the_files_cannot_print_is_named_with_its_place(self):
        note = read_note(written(text('Well \U0001f600.', title='Plan \u0628'),
                                 table(rows=[{'cells': ['x' * 200, '40 mg'], 'from': []}]), title='Note \u0628'), LABELS)['note']
        self.assertEqual([(one['code'], one['section'], one['line']) for one in compose.problems(note)],
                         [('character', '', ''), ('character', 'T1', ''), ('character', 'T1', 'N1'), ('too_wide', 'T2', 'N2')])
        self.assertEqual([one['what'] for one in compose.problems(note)],
                         ['ARABIC LETTER BEH', 'ARABIC LETTER BEH', 'GRINNING FACE', 'x' * 200])
        self.assertEqual([one['line'] for one in compose.print_findings(note)], ['title', 'T1', 'N1', 'N2'])
        self.assertEqual(compose.problems(read_note(a.note(), LABELS)['note']), [])

    def test_the_character_named_is_the_one_that_does_not_print(self):
        """An accent that prints on its letter is not named for a character after it that no file can print."""
        for words, what in (('Mean x\u0302 was 4 \u65e5.', 'CJK UNIFIED IDEOGRAPH-65E5'), ('\u0628 mean x\u0302', 'ARABIC LETTER BEH'),
                            ('Mean x\u0302 was 4\U0001f600', 'GRINNING FACE'), ('\u65e5', 'CJK UNIFIED IDEOGRAPH-65E5')):
            with self.subTest(words):
                self.assertEqual([one['what'] for one in compose.problems(note_of(text(words)))], [what])
        self.assertEqual(compose.problems(note_of(text('Mean x\u0302 was 4.'))), [])

    def test_a_heading_is_judged_as_it_prints(self):
        """What the files refuse the review names, so a heading can never keep the dictation from opening."""
        for title, what in (('Indicati\u1c82n', 'CYRILLIC SMALL LETTER NARROW O'), ('Plan \u0261', 'LATIN CAPITAL LETTER SCRIPT G'),
                            ('Fentanyl 50 \u00b5g', '')):
            note = note_of(text('Well.', title=title))
            with self.subTest(title):
                self.assertEqual([one['what'] for one in compose.problems(note)], [what] if what else [])
                heading = note_document.capitals(title)
                self.assertEqual(note_document.printable_problem(heading) is None, not what)
