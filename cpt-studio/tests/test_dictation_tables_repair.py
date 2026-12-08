"""The repair of B1's mandatory refutation (lane B's table sections; /home/claude/dictation-tables-auto-20261208/
REPAIR-B1.md, the lead's direction after refute-b1/RESULT.json). Each class holds one finding's class, its tests written
to fail on B1's head 72c838b70 first. Made-up words only; no provider call (answers replayed).

- CELL-1 and B1-FALSE-1 (one class): whatever prints as one cell is held as ONE sentence by every guard (N2, N6, N15,
  N17) and prints its words in transcript order. Two cells the writer gave one column of a row are read as one cell,
  its sources all of theirs in the order given (dictation.note.schema), so N15 sees a splice ("no" taken from another
  row, a value split and stored out of the order spoken) exactly as it sees one in a single cell; a stored answer, or a
  composition, that gives one column of a row two cells is refused (checks._stored_answer, checks._compose).
"""
import copy
import json
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

from dictation import library
from dictation import models as dm
from dictation.note import checks, schema, stage
from dictation.note import request as note_request
from tests import dictation_note_support as ns
from tests import dictation_support as ds
from tests import dictation_table_support as tables
from tests import test_dictation_sign_path as sign_path
from tests.test_dictation_checks import answered
from tests.test_dictation_line_check_principles import rows_checked

src, cell = tables.source, tables.cell

# A made-up right-leg duplex (S1..S6): the study, the deep veins, two superficial rows, a perforator row, an impression.
TEXTS = (
    'Venous duplex of the right leg for reflux.',
    'The common femoral vein is compressible with no reflux.',
    'Great saphenous vein at the junction six millimeters no reflux.',
    'Mid thigh five millimeters reflux of two seconds.',
    'Perforator at the mid calf three millimeters with reflux.',
    'Reflux in the great saphenous vein at mid thigh.',
)
# B1-FALSE-1's segment: one diameter said as "five point five millimeters"
SPLIT = TEXTS[:3] + ('Mid thigh five point five millimeters, reflux 2.5 seconds.',) + TEXTS[4:]
# P5's two legs: the leg said on its own opens the first cell of the row after it (BP-7)
LEGS = ('Venous duplex of both legs for reflux.', 'The common femoral vein is compressible with no reflux.',
        'Right leg.', 'Great saphenous vein at the junction six millimeters no reflux.', 'Left leg.',
        'Great saphenous vein at the junction seven millimeters reflux of two seconds.',
        'Mid thigh five millimeters no reflux.', 'Perforator at the mid calf three millimeters with reflux.',
        'Reflux in the great saphenous vein at mid thigh.')


def sentence(segment, words):
    return {'text': words, 'sources': [src(segment, words)]}


def multi(column, *parts):
    """One cell of several sources (segment, words), in the order given."""
    return {'column': column, 'text': ' '.join(words for _, words in parts),
            'sources': [src(segment, words) for segment, words in parts]}


def answer(superficial, perforators=None, *, texts=TEXTS):
    """The writer's raw answer for ``texts`` in vein.duplex@3: the superficial rows given, a perforator row."""
    perforator = texts.index('Perforator at the mid calf three millimeters with reflux.') + 1
    impression = len(texts)
    return {
        'template_fit': {'fits': True, 'better_template': '', 'why': ''},
        'sections': [
            {'section': 'study', 'items': [{'sentences': [sentence('S1', texts[0])]}]},
            {'section': 'deep', 'items': [{'sentences': [sentence('S2', texts[1])]}]},
            {'section': 'impression', 'items': [{'sentences': [sentence(f'S{impression}', texts[-1])]}]},
        ],
        'facts': [tables.fact('legs', 'not_dictated'), tables.fact('extent', 'not_dictated'),
                  tables.fact('reflux_position', 'not_dictated'), tables.fact('reflux_times', 'not_dictated'),
                  tables.fact('diameters', 'not_dictated'), tables.fact('clot_notified', 'not_dictated')],
        'set_aside': [],
        'tables': {'superficial': {'rows': superficial}, 'perforators': {'rows': perforators if perforators is not None else [
            {'cells': [cell('perforator', f'S{perforator}', 'Perforator at the mid calf'),
                       cell('diameter', f'S{perforator}', 'three millimeters'),
                       cell('reflux', f'S{perforator}', 'with reflux.')]}]}},
    }


def duplex():
    library._loaded.clear()
    return library.load('vein.duplex', 3)


def session(raw, texts=TEXTS):
    return tables.TableSession(raw, texts, template=duplex())


def rows(evaluation, section='superficial'):
    """Each row item of ``section`` as stored, in order."""
    return [item for item in evaluation.sections[section] if item.row]


def cells_of(evaluation, row_number, column, section='superficial'):
    """Every sentence of the ``row_number``-th row (from 1) of ``section`` under ``column``."""
    return [s for s in rows(evaluation, section)[row_number - 1].sentences if s.column == column]


def row_lines(evaluation):
    return [line['text'] for line in evaluation.review()['lines'] if line['kind'] == 'row']


def joined(evaluation, sentence_id):
    return {'id': f'n15:{sentence_id}', 'kind': 'joined', 'sentence': sentence_id} in evaluation.open


class OneCellAColumnTests(SimpleTestCase):
    """CELL-1 and B1-FALSE-1 (HIGH, one class): a column's words in a row print as one cell, so they are one cell to
    every guard. On B1 (72c838b70) each attack below printed a changed value with no must-act item, while the very same
    words given as ONE cell of the same sources opened N15's "Joined from two places in your dictation"."""
    maxDiff = None

    def setUp(self):
        self.addCleanup(library._loaded.clear)

    ROW_1 = {'cells': [cell('vein', 'S3', 'Great saphenous vein at the junction'), cell('diameter', 'S3', 'six millimeters'),
                       cell('reflux', 'S3', 'reflux.')]}  # its "no" given to row 2 (CELL-1's attack)

    def assertOneJoinedCell(self, evaluation, row_number, column, prints):
        """Row ``row_number``'s ``column`` is one sentence, printing ``prints`` (its words in transcript order), and N15
        holds it as joined: a must-act item, so nothing signs until he acts on it."""
        held = cells_of(evaluation, row_number, column)
        self.assertTrue(any(joined(evaluation, each.id) for each in held),
                        f'no must-act item holds the cell that prints {prints!r}: {[i["id"] for i in evaluation.open]}')
        self.assertEqual(len(held), 1, 'one cell a column: the guards hold what prints')
        self.assertEqual(evaluation.sentence_text(held[0]), prints)
        self.assertTrue(joined(evaluation, held[0].id), [item['id'] for item in evaluation.open])
        line = [each for each in evaluation.review()['lines'] if each['kind'] == 'row'][row_number - 1]
        drawn = next(each for each in line['cells'] if each['column'] == column)
        self.assertEqual((drawn['text'], [s['id'] for s in drawn['sentences']]), (prints, [held[0].id]))
        return held[0]

    def test_cell_1_a_no_given_to_the_next_rows_reflux_as_a_cell_of_its_own_is_held_joined(self):
        """CELL-1: "no" (row 1's, S3) given to row 2's Reflux as a second cell before "reflux of two seconds." (S4): the
        one Reflux cell it prints in is joined across row 1's and row 2's own words, so the swap of both rows' reflux
        is a must-act item - it stays one after every other part is answered and a check doubts no row."""
        two = {'cells': [cell('vein', 'S4', 'Mid thigh'), cell('diameter', 'S4', 'five millimeters'),
                         cell('reflux', 'S3', 'no'), cell('reflux', 'S4', 'reflux of two seconds.')]}
        work = session(answer([copy.deepcopy(self.ROW_1), two]))
        reflux = self.assertOneJoinedCell(work.evaluation(), 2, 'reflux', 'no reflux of two seconds.')
        evaluation = answered(work)
        evaluation = rows_checked(work)  # the check over each row doubts nothing
        self.assertEqual(evaluation.line_check['state'], 'done')
        self.assertTrue(joined(evaluation, reflux.id))
        self.assertFalse(evaluation.can_sign())

    def test_cell_1s_control_the_same_words_as_one_cell_are_held_joined_alike(self):
        one = {'cells': [cell('vein', 'S4', 'Mid thigh'), cell('diameter', 'S4', 'five millimeters'),
                         multi('reflux', ('S3', 'no'), ('S4', 'reflux of two seconds.'))]}
        self.assertOneJoinedCell(session(answer([copy.deepcopy(self.ROW_1), one])).evaluation(), 2, 'reflux',
                                 'no reflux of two seconds.')

    def test_cell_1_p5_the_leg_said_for_the_next_rows_given_a_row_down_as_a_cell_of_its_own_is_held_joined(self):
        """CELL-1's P5 (the leg opener moved a row down): "Left leg." (S5) given as a second Vein cell of the right
        leg's mid-thigh row (S7): one Vein cell, joined across the left leg's junction row (S6)."""
        right = [{'cells': [multi('vein', ('S3', 'Right leg.'), ('S4', 'Great saphenous vein at the junction')),
                            cell('diameter', 'S4', 'six millimeters'), cell('reflux', 'S4', 'no reflux.')]},
                 {'cells': [cell('vein', 'S6', 'Great saphenous vein at the junction'),
                            cell('diameter', 'S6', 'seven millimeters'), cell('reflux', 'S6', 'reflux of two seconds.')]},
                 {'cells': [cell('vein', 'S5', 'Left leg.'), cell('vein', 'S7', 'Mid thigh'),
                            cell('diameter', 'S7', 'five millimeters'), cell('reflux', 'S7', 'no reflux.')]}]
        raw = answer(right, texts=LEGS)
        raw['sections'][0]['items'][0]['sentences'][0] = sentence('S1', LEGS[0])
        self.assertOneJoinedCell(session(raw, LEGS).evaluation(), 3, 'vein', 'Left leg. Mid thigh')

    def test_b1_false_1_a_value_split_into_two_cells_out_of_the_order_spoken_prints_as_spoken_and_is_held_joined(self):
        """B1-FALSE-1: "five point five millimeters," stored as Diameter cells "point five millimeters," then "five":
        one cell printing the words as spoken, and joined (its sources out of the order spoken) - B1 printed "point five
        millimeters, five" with no must-act item."""
        two = {'cells': [cell('vein', 'S4', 'Mid thigh'), cell('diameter', 'S4', 'point five millimeters,'),
                         cell('diameter', 'S4', 'five'), cell('reflux', 'S4', 'reflux 2.5 seconds.')]}
        evaluation = session(answer([copy.deepcopy(self.ROW_1), two], texts=SPLIT), SPLIT).evaluation()
        self.assertOneJoinedCell(evaluation, 2, 'diameter', 'five point five millimeters,')
        self.assertNotIn('point five millimeters, five', '\n'.join(row_lines(evaluation)))

    def test_b1_false_1s_variant_no_reflux_stored_as_reflux_then_no_prints_as_spoken_and_is_held_joined(self):
        reversed_no = {'cells': [cell('vein', 'S3', 'Great saphenous vein at the junction'),
                                 cell('diameter', 'S3', 'six millimeters'), cell('reflux', 'S3', 'reflux.'),
                                 cell('reflux', 'S3', 'no')]}
        row_2 = {'cells': [cell('vein', 'S4', 'Mid thigh'), cell('diameter', 'S4', 'five millimeters'),
                           cell('reflux', 'S4', 'reflux of two seconds.')]}
        evaluation = session(answer([reversed_no, row_2])).evaluation()
        self.assertOneJoinedCell(evaluation, 1, 'reflux', 'no reflux.')
        self.assertNotIn('reflux. no', '\n'.join(row_lines(evaluation)))

    def test_b1_false_1s_control_a_value_split_in_the_order_spoken_is_one_cell_and_nothing_is_asked(self):
        in_order = {'cells': [cell('vein', 'S4', 'Mid thigh'), cell('diameter', 'S4', 'five'),
                              cell('diameter', 'S4', 'point five millimeters,'), cell('reflux', 'S4', 'reflux 2.5 seconds.')]}
        evaluation = session(answer([copy.deepcopy(self.ROW_1), in_order], texts=SPLIT), SPLIT).evaluation()
        held = cells_of(evaluation, 2, 'diameter')
        self.assertEqual([evaluation.sentence_text(each) for each in held], ['five point five millimeters,'])
        self.assertFalse(joined(evaluation, held[0].id))
        self.assertNotIn(held[0].id, {item.get('sentence') for item in evaluation.open})


class TheReaderReadsOneCellAColumnTests(SimpleTestCase):
    """The class at its source (dictation.note.schema): the writer's cells of one column in a row are read and stored
    as ONE cell - where the first of them stands, its text theirs joined by one space, its sources all of theirs in the
    order given - read alone (the stage's first send) or with the template alike; cells of other columns untouched."""

    def setUp(self):
        self.addCleanup(library._loaded.clear)

    def test_two_cells_of_one_column_are_stored_as_one_cell_with_every_source_in_the_order_given(self):
        raw = answer([{'cells': [cell('reflux', 'S4', 'reflux of'), cell('vein', 'S4', 'Mid thigh'),
                                 cell('reflux', 'S3', 'no'), cell('diameter', 'S4', 'five millimeters'),
                                 cell('reflux', 'S4', 'two seconds.')]}])
        for template in (None, duplex()):
            with self.subTest(with_template=template is not None):
                stored = schema.read_answer(json.dumps(raw), template=template,
                                            other_template_ids=tables.other_ids(template) if template else None)
                superficial = next(s for s in stored['sections'] if s['section'] == 'superficial')
                first = superficial['items'][0]
                self.assertTrue(first['row'])
                self.assertEqual([(s['column'], s['text'], s['sources']) for s in first['sentences']], [
                    ('reflux', 'reflux of no two seconds.',
                     [src('S4', 'reflux of'), src('S3', 'no'), src('S4', 'two seconds.')]),
                    ('vein', 'Mid thigh', [src('S4', 'Mid thigh')]),
                    ('diameter', 'five millimeters', [src('S4', 'five millimeters')])])


class AStoredAnswerOfTwoCellsAColumnIsRefusedTests(SimpleTestCase):
    """checks._stored_answer mirrors the reader: a note-answer@2 whose row gives one column two cells is no answer the
    reader stores, so the draft is unreadable (Try again or Discard) - never read with a column's words held apart."""

    def setUp(self):
        self.addCleanup(library._loaded.clear)

    def test_a_stored_row_giving_one_column_two_cells_is_unreadable(self):
        template = duplex()
        raw = answer([{'cells': [cell('vein', 'S4', 'Mid thigh'), cell('diameter', 'S4', 'five millimeters'),
                                 cell('reflux', 'S4', 'reflux of two seconds.')]}])
        stored = schema.read_answer(json.dumps(raw), template=template, other_template_ids=tables.other_ids(template))
        good = checks.evaluate(template, stored, ns.segs(*TEXTS), typed=ns.ds.TYPED, name_to_print=ns.NAME,
                               username=ns.USERNAME, practice_name=ns.PRACTICE)
        self.assertTrue(good.readable, good.reason)  # the control: as the reader stores it
        superficial = next(s for s in stored['sections'] if s['section'] == 'superficial')
        made = copy.deepcopy(superficial['items'][0]['sentences'][2])
        made.update(id='s99', text='no', sources=[src('S3', 'no')])
        superficial['items'][0]['sentences'].append(made)  # a second Reflux cell of the row, stored by hand
        bad = checks.evaluate(template, stored, ns.segs(*TEXTS), typed=ns.ds.TYPED, name_to_print=ns.NAME,
                              username=ns.USERNAME, practice_name=ns.PRACTICE)
        self.assertEqual((bad.readable, bad.reason), (False, 'answer'))


class ARowIsNeverComposedWithTwoCellsAColumnTests(SimpleTestCase):
    """Lane N composes a row one cell a column (checks._compose): should a row ever hold two sentences of one column -
    no stored answer may (above), and no act makes one (each that places words into a cell puts them into the column's
    one sentence, or makes it when the column has none) - the draft is unreadable, never composed with a column's words
    held apart while they print as one cell. Unreachable by any input, so it is proved on the state itself."""

    def setUp(self):
        self.addCleanup(library._loaded.clear)

    def test_a_row_holding_two_sentences_of_one_column_is_not_composed(self):
        evaluation = tables.TableSession().evaluation()
        self.assertTrue(evaluation.readable, evaluation.reason)  # the control: one cell a column
        row = next(item for item in evaluation.sections['superficial'] if item.row)
        first = row.sentences[0]
        row.sentences.append(checks.Sentence(id='s99', kind=checks.TYPED, text='again', origin='typed',
                                             column=first.column))  # a second sentence under the row's first column
        with self.assertRaises(checks.Unreadable) as refused:
            evaluation._derive()
        self.assertEqual(refused.exception.reason, 'composition')


class TheWalkHoldsOneCellAColumnTests(sign_path.TableSignPathTests):
    """CELL-1 through every real lane (lane T's stage over the replayed answer, lane A's detail, the shipped page under
    node, lane N's checks and sign, lane R's files and the hand-off): the "no" given to row 2's Reflux as a cell of its
    own is drawn as ONE cell with one Edit and one Delete, listed as joined, and nothing signs while it stands - a Sign
    made by hand is refused; once he types both rows' reflux as dictated, the note signs as he typed them. On B1 the
    walk signed "Reflux: reflux." and "Reflux: no reflux of two seconds." with nothing to act on."""
    test_a_replayed_table_note_is_signed_shown_coded_and_printed_byte_for_byte = None
    test_t8_a_value_drawn_under_another_column_is_never_signed = None
    RAW = answer([copy.deepcopy(OneCellAColumnTests.ROW_1),
                  {'cells': [cell('vein', 'S4', 'Mid thigh'), cell('diameter', 'S4', 'five millimeters'),
                             cell('reflux', 'S3', 'no'), cell('reflux', 'S4', 'reflux of two seconds.')]}])

    def replayed(self, name):
        """The dictation in review: RAW replayed for TEXTS in vein.duplex@3, written by lane T's stage."""
        template = library.load(*self.TEMPLATE)
        dictation = ds.dictation(self.membership, state=dm.Dictation.WRITING, template_id=template.id,
                                 template_version=template.version, now=sign_path.NOW)
        dm.Dictation.objects.filter(pk=dictation.pk).update(template_sha256=template.sha256)
        dictation.refresh_from_db()
        text = ' '.join(TEXTS)
        transcript = dm.TranscriptVersion.objects.create(
            dictation=dictation, kind=dm.TranscriptVersion.DOCTOR, text=text, sha256=ds.sha(text), created_by=self.user,
            segments=[{'label': f'S{index}', 'text': each} for index, each in enumerate(TEXTS, 1)])
        request = note_request.for_draft(dictation, transcript, template)
        message = {'id': 'msg_synthetic_replay_table', 'type': 'message', 'role': 'assistant',
                   'model': note_request.NOTE_MODEL,
                   'content': [{'type': 'text', 'text': json.dumps(self.RAW, ensure_ascii=False, separators=(',', ':'))}],
                   'stop_reason': 'end_turn', 'stop_sequence': None, 'usage': {'input_tokens': 0, 'output_tokens': 0}}
        (Path(settings.NOTE_REPLAY_DIR) / f'{request.sha256}.json').write_text(json.dumps(message), encoding='utf-8')
        job = dm.DictationJob.objects.create(dictation=dictation, kind=dm.DictationJob.WRITE_NOTE,
                                             state=dm.DictationJob.RUNNING, params={}, requested_by=self.user)
        self.assertEqual(stage.write_note(job, now=sign_path.NOW).state, dm.DictationJob.SUCCEEDED)
        dictation.refresh_from_db()
        self.assertEqual(dictation.state, dm.Dictation.REVIEW)
        return dictation, template

    def reflux_cell(self, review, row_number):
        rows = [line for line in review['lines'] if line['kind'] == 'row' and line['section'] == 'superficial']
        return next(each for each in rows[row_number - 1]['cells'] if each['column'] == 'reflux')

    def test_cell_1_through_every_lane_is_one_cell_listed_as_joined_and_signs_only_as_he_resolves_it(self):
        dictation, template = self.replayed('cell-1')
        detail = self.detail(dictation)
        page = self.drawn(detail)  # the page draws the payload, held to the contract
        reflux = self.reflux_cell(detail['review'], 2)
        items = {item['id']: item for item in detail['review']['items']}
        self.assertTrue(any(f"n15:{each['id']}" in items for each in reflux['sentences']),
                        f'the splice is a must-act item: {sorted(items)}')
        self.assertEqual((reflux['text'], len(reflux['sentences'])), ('no reflux of two seconds.', 1))
        sentence_id = reflux['sentences'][0]['id']
        self.assertEqual(items[f'n15:{sentence_id}']['label'], 'Joined from two places in your dictation')
        acts = [button['dataset'] for button in page['buttons'] if button['dataset'].get('sentence') == sentence_id]
        self.assertEqual(sorted(each['action'] for each in acts), ['delete-sentence', 'edit-sentence'])
        self.assertFalse(page['count']['signable'])
        by_hand = {'url': f'/api/dictations/{dictation.pk}/sign', 'method': 'POST',
                   'headers': {'Accept': 'application/json', sign_path.client_contract.HEADER:
                               sign_path.client_contract.VERSION, 'Content-Type': 'application/json'},
                   'body': self.page(detail, {'kind': 'digest'})['body']}
        self.assertRefused(self.send(by_hand), 409, 'open')
        self.assertNothingSigned(dictation)
        # he types each row's reflux as he dictated it: row 2's first (the joined cell), then row 1's
        for row_number, typed in ((2, 'reflux of two seconds.'), (1, 'no reflux.')):
            target = self.reflux_cell(self.detail(dictation)['review'], row_number)['sentences'][0]['id']
            response = self.send(self.click(self.detail(dictation), {'action': 'edit-sentence', 'sentence': target},
                                            typed))
            self.assertEqual(response.status_code, 200, response.content[:300])
        detail, page, _acts = self.resolve(dictation)
        detail, page = self.checked(dictation, detail, page)
        self.assertTrue(page['count']['signable'])
        response = self.send(self.click(detail, {'action': 'sign-go'}))
        self.assertEqual(response.status_code, 200, response.content[:300])
        signed = dm.NoteSignature.objects.get(dictation=dictation).text
        self.assertIn('\nVein and segment: Great saphenous vein at the junction; Diameter: six millimeters; Reflux: no '
                      'reflux.\n', signed)
        self.assertIn('\nVein and segment: Mid thigh; Diameter: five millimeters; Reflux: reflux of two seconds.\n',
                      signed)
