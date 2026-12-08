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


class ReplayedTableWalk(sign_path.TableSignPathTests):
    """TableSignPathTests' walk (every lane real) over this class's own replayed answer RAW for TEXTS in vein.duplex@3,
    written by lane T's stage; its inherited walks are not run again here."""
    test_a_replayed_table_note_is_signed_shown_coded_and_printed_byte_for_byte = None
    test_t8_a_value_drawn_under_another_column_is_never_signed = None
    RAW, TEXTS = None, TEXTS

    def replayed(self, name):
        template = library.load(*self.TEMPLATE)
        dictation = ds.dictation(self.membership, state=dm.Dictation.WRITING, template_id=template.id,
                                 template_version=template.version, now=sign_path.NOW)
        dm.Dictation.objects.filter(pk=dictation.pk).update(template_sha256=template.sha256)
        dictation.refresh_from_db()
        text = ' '.join(self.TEXTS)
        transcript = dm.TranscriptVersion.objects.create(
            dictation=dictation, kind=dm.TranscriptVersion.DOCTOR, text=text, sha256=ds.sha(text), created_by=self.user,
            segments=[{'label': f'S{index}', 'text': each} for index, each in enumerate(self.TEXTS, 1)])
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

    def row_lines_of(self, review, section='superficial'):
        return [line for line in review['lines'] if line['kind'] == 'row' and line['section'] == section]

    def sent(self, dictation, request):
        response = self.send(request)
        self.assertEqual(response.status_code, 200, response.content[:300])
        return self.detail(dictation)

    def signed_rows(self, dictation, detail, page, contradicted=None):
        """Every other open part resolved by the page's own clicks, the rows checked, the page's own Sign: the signed
        text's row lines and the Word file's first table read back from the download."""
        detail, page, _acts = self.resolve(dictation)
        detail, page = self.checked(dictation, detail, page, contradicted)
        self.assertTrue(page['count']['signable'])
        response = self.send(self.click(detail, {'action': 'sign-go'}))
        self.assertEqual(response.status_code, 200, response.content[:300])
        signed = dm.NoteSignature.objects.get(dictation=dictation).text
        word = [part for part in self.word_paragraphs(self.downloaded(dictation, 'docx')) if isinstance(part, list)]
        return [line for line in signed.split('\n') if line.startswith('Vein and segment')], word[0]


class TheWalkHoldsOneCellAColumnTests(ReplayedTableWalk):
    """CELL-1 through every real lane (lane T's stage over the replayed answer, lane A's detail, the shipped page under
    node, lane N's checks and sign, lane R's files and the hand-off): the "no" given to row 2's Reflux as a cell of its
    own is drawn as ONE cell with one Edit, one Delete and one Move, listed as joined, and nothing signs while it stands - a Sign
    made by hand is refused; once he types both rows' reflux as dictated, the note signs as he typed them. On B1 the
    walk signed "Reflux: reflux." and "Reflux: no reflux of two seconds." with nothing to act on."""
    RAW = answer([copy.deepcopy(OneCellAColumnTests.ROW_1),
                  {'cells': [cell('vein', 'S4', 'Mid thigh'), cell('diameter', 'S4', 'five millimeters'),
                             cell('reflux', 'S3', 'no'), cell('reflux', 'S4', 'reflux of two seconds.')]}])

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
        self.assertEqual(sorted(each['action'] for each in acts), ['delete-sentence', 'edit-sentence', 'move-words'],
                         'one cell: one Edit, one Delete, one Move')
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


# --- LOSS-1 and CELL-2 (MEDIUM, one class): every table value can be put into its own cell ---------------------------

def table_session(superficial=None, perforators=None, *, sections=None):
    """The made-up table draft (tests/dictation_table_support.py: TABLE_SEGMENTS, vein.duplex@3's tables) with the rows
    given (each a list of cells); the fixture's own rows where None."""
    fixture = tables.table_answer()
    raw = tables.table_answer(tables={
        'superficial': {'rows': [{'cells': cells} for cells in superficial]} if superficial is not None
        else fixture['tables']['superficial'],
        'perforators': {'rows': [{'cells': cells} for cells in perforators]} if perforators is not None
        else fixture['tables']['perforators']})
    if sections is not None:
        raw['sections'] = sections
    return tables.TableSession(raw)


ROW_1_CELLS = [cell('vein', 'S3', 'Great saphenous vein at the junction'), cell('diameter', 'S3', 'six millimeters'),
               cell('reflux', 'S3', 'with reflux of two seconds.')]
ROW_1_LINE = ('Vein and segment: Great saphenous vein at the junction; Diameter: six millimeters; Reflux: with reflux of '
              'two seconds.')
ROW_2_LINE = 'Vein and segment: Mid thigh; Diameter: five millimeters; Reflux: no reflux.'


def offers_of(evaluation, start, end):
    """The Put it back offers the review gives the list's entry [start, end), as the page reads them."""
    entry = next(shown for shown in evaluation.review()['not_in_note'] if (shown['start'], shown['end']) == (start, end))
    return entry['offers']


def place_of(offers, place):
    return next((offer for offer in offers if offer['sentence'] == place), None)


class EveryTableValueGoesIntoItsOwnCellTests(SimpleTestCase):
    """LOSS-1 and CELL-2 (MEDIUM, one class): every must-act item about a table value can be answered by putting the
    dictated words into their own cell. Put it back names an empty cell of the row beside the words ("Superficial
    veins, row 2, Diameter", BUILD-PLAN 2.1), and a new row where the words stand between rows; a move takes a cell's
    words to another column of its row. Only dictated words are placed or moved - none invented - and the row check
    reads the row as it then prints. On B1 the only places were neighbouring sentences: another column, another row or
    table, or the value lost."""
    maxDiff = None

    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)

    def assertDictatedOnly(self, evaluation):
        """Every cell prints only transcript words, at the positions it holds (nothing invented), and every word prints
        or is on the list exactly once."""
        self.assertTrue(evaluation.readable, evaluation.reason)
        for item in rows(evaluation) + rows(evaluation, 'perforators'):
            for each in item.sentences:
                if each.kind == checks.DICTATED:
                    self.assertEqual(evaluation.sentence_text(each),
                                     ' '.join(evaluation.transcript.words[p].text for p in sorted(each.positions)))
        listed = [p for each in evaluation.list_entries for p in each['positions']]
        self.assertEqual(sorted(set(evaluation.printed) | set(listed)), list(range(len(evaluation.transcript.words))))
        self.assertFalse(set(evaluation.printed) & set(listed))

    def test_loss_1_a_diameter_left_out_of_its_row_is_put_back_into_the_rows_empty_diameter_cell(self):
        work = table_session([ROW_1_CELLS, [cell('vein', 'S4', 'Mid thigh'), cell('reflux', 'S4', 'no reflux.')]])
        evaluation = work.evaluation()
        row_2 = rows(evaluation)[1]
        offers = offers_of(evaluation, 35, 37)  # "five millimeters"
        place = f'cell:{row_2.id}:diameter'
        self.assertEqual(place_of(offers, place), {'sentence': place, 'section': 'superficial',
                                                   'section_title': 'Superficial veins', 'item': row_2.id,
                                                   'item_number': None, 'text': ''})
        after = work.do({'op': 'decide', 'start': 35, 'end': 37, 'choice': 'put_back', 'sentence': place})
        self.assertEqual(row_lines(after)[1], ROW_2_LINE)
        self.assertEqual([each.kind for each in cells_of(after, 2, 'diameter')], [checks.DICTATED])
        self.assertDictatedOnly(after)
        self.assertEqual(after.line_check['state'], 'needed', 'the row check reads the row as it now prints')

    def test_loss_1_variant_a_a_row_left_out_whole_is_put_back_as_a_new_row_and_its_words_moved_to_their_columns(self):
        work = table_session([ROW_1_CELLS])  # the writer made no row 2: S4 "Mid thigh five millimeters no reflux."
        evaluation = work.evaluation()
        row_1 = rows(evaluation)[0]
        offers = offers_of(evaluation, 33, 39)
        self.assertIn(f'after:{row_1.id}', [offer['sentence'] for offer in offers])
        work.do({'op': 'decide', 'start': 33, 'end': 39, 'choice': 'put_back', 'sentence': f'after:{row_1.id}'})
        made = cells_of(work.evaluation(), 2, 'vein')[0]
        self.assertEqual(row_lines(work.evaluation())[:2],
                         [ROW_1_LINE, 'Vein and segment: Mid thigh five millimeters no reflux.'])
        work.do({'op': 'move_words', 'sentence': made.id, 'start': 35, 'end': 37, 'column': 'diameter'})
        after = work.do({'op': 'move_words', 'sentence': made.id, 'start': 37, 'end': 39, 'column': 'reflux'})
        self.assertEqual(row_lines(after)[:2], [ROW_1_LINE, ROW_2_LINE])
        self.assertDictatedOnly(after)
        self.assertNotIn(made.id, {item.get('sentence') for item in after.open})

    def test_loss_1_variant_b_a_row_left_out_before_the_next_table_is_put_back_into_its_own_table(self):
        sections = [section for section in tables.table_answer()['sections'] if section['section'] != 'superficial']
        work = table_session([ROW_1_CELLS], sections=sections)  # S5, the section's own sentence, is not in the note
        evaluation = work.evaluation()
        row_1, perforator = rows(evaluation)[0], rows(evaluation, 'perforators')[0]
        placed = [offer['sentence'] for offer in offers_of(evaluation, 33, 39)]  # S4, between the two tables now
        self.assertIn(f'after:{row_1.id}', placed)
        self.assertIn(f'before:{perforator.id}', placed)
        after = work.do({'op': 'decide', 'start': 33, 'end': 39, 'choice': 'put_back', 'sentence': f'after:{row_1.id}'})
        self.assertEqual(len(rows(after)), 2, 'a superficial vein goes into its own table, never the perforators\'')
        self.assertEqual(row_lines(after)[1], 'Vein and segment: Mid thigh five millimeters no reflux.')
        self.assertDictatedOnly(after)

    def test_loss_1_a_tables_only_row_left_out_between_sections_goes_back_as_its_first_row(self):
        """The repair's own attack (REPAIR-B1.md, A1): the perforator table's one row left out whole stands, in the
        transcript, between the superficial section's own sentence and the impression - no row is beside it, yet its
        table stands between those sections in the template's order: a first row of it is offered there."""
        work = table_session(perforators=[])
        evaluation = work.evaluation()
        self.assertIn('first:perforators', [offer['sentence'] for offer in offers_of(evaluation, 46, 55)])
        work.do({'op': 'decide', 'start': 46, 'end': 55, 'choice': 'put_back', 'sentence': 'first:perforators'})
        made = cells_of(work.evaluation(), 1, 'perforator', section='perforators')[0]
        work.do({'op': 'move_words', 'sentence': made.id, 'start': 51, 'end': 53, 'column': 'diameter'})
        after = work.do({'op': 'move_words', 'sentence': made.id, 'start': 53, 'end': 55, 'column': 'reflux'})
        self.assertIn('Perforator and site: Perforator at the mid calf; Diameter: three millimeters; Reflux: with '
                      'reflux.', row_lines(after))
        self.assertDictatedOnly(after)

    def test_loss_1_b_a_perforator_diameter_left_out_is_put_back_into_its_empty_diameter_cell(self):
        work = table_session(perforators=[[cell('perforator', 'S6', 'Perforator at the mid calf'),
                                           cell('reflux', 'S6', 'with reflux.')]])
        evaluation = work.evaluation()
        perforator = rows(evaluation, 'perforators')[0]
        place = f'cell:{perforator.id}:diameter'
        self.assertIsNotNone(place_of(offers_of(evaluation, 51, 53), place))
        after = work.do({'op': 'decide', 'start': 51, 'end': 53, 'choice': 'put_back', 'sentence': place})
        self.assertIn('Perforator and site: Perforator at the mid calf; Diameter: three millimeters; Reflux: with '
                      'reflux.', row_lines(after))
        self.assertDictatedOnly(after)

    def test_cell_2_p6_a_reflux_left_out_is_put_back_into_its_rows_empty_reflux_cell(self):
        work = table_session([ROW_1_CELLS, [cell('vein', 'S4', 'Mid thigh'), cell('diameter', 'S4', 'five millimeters')]])
        evaluation = work.evaluation()
        place = f'cell:{rows(evaluation)[1].id}:reflux'
        self.assertIsNotNone(place_of(offers_of(evaluation, 37, 39), place))
        after = work.do({'op': 'decide', 'start': 37, 'end': 39, 'choice': 'put_back', 'sentence': place})
        self.assertEqual(row_lines(after)[1], ROW_2_LINE)
        self.assertDictatedOnly(after)

    def test_cell_2_p2_a_diameter_written_under_reflux_is_moved_to_its_own_column_and_the_row_checked_again(self):
        work = table_session([[cell('vein', 'S3', 'Great saphenous vein at the junction'),
                               cell('reflux', 'S3', 'six millimeters with reflux of two seconds.')],
                              [cell('vein', 'S4', 'Mid thigh'), cell('diameter', 'S4', 'five millimeters'),
                               cell('reflux', 'S4', 'no reflux.')]])
        answered(work)
        row_1 = rows(work.evaluation())[0]
        doubted = rows_checked(work, {row_1.id: 'six millimeters with reflux of two seconds.'})
        self.assertIn(f'row:{row_1.id}', {item['id'] for item in doubted.open})
        reflux = cells_of(doubted, 1, 'reflux')[0]
        after = work.do({'op': 'move_words', 'sentence': reflux.id, 'start': 26, 'end': 28, 'column': 'diameter'})
        self.assertEqual(row_lines(after)[0], ROW_1_LINE)
        self.assertNotIn(f'row:{row_1.id}', {item['id'] for item in after.open}, 'the finding was of the row as it read')
        self.assertEqual(after.line_check['state'], 'needed', 'the row as it now reads is checked before Sign')
        self.assertDictatedOnly(after)
        checked = rows_checked(work)
        self.assertEqual((checked.line_check['state'], checked.can_sign()), ('done', True))

    def test_a_move_into_a_cell_holding_words_prints_them_as_dictated_and_the_guards_hold_the_result(self):
        work = table_session()
        reflux = cells_of(work.evaluation(), 1, 'reflux')[0]  # "with reflux of two seconds."
        after = work.do({'op': 'move_words', 'sentence': reflux.id, 'start': 28, 'end': 29, 'column': 'diameter'})
        diameter = cells_of(after, 1, 'diameter')[0]
        self.assertEqual(after.sentence_text(diameter), 'six millimeters with')  # one run, in transcript order
        self.assertFalse(joined(after, diameter.id))
        apart = work.do({'op': 'move_words', 'sentence': reflux.id, 'start': 31, 'end': 33, 'column': 'vein'})
        vein = cells_of(apart, 1, 'vein')[0]
        self.assertEqual(apart.sentence_text(vein), 'Great saphenous vein at the junction two seconds.')
        self.assertTrue(joined(apart, vein.id), 'words moved from apart are joined: a must-act item')
        self.assertDictatedOnly(apart)

    def test_a_place_or_a_move_carries_his_dictated_words_only_and_is_refused_otherwise(self):
        work = table_session([ROW_1_CELLS, [cell('vein', 'S4', 'Mid thigh'), cell('reflux', 'S4', 'no reflux.')]])
        evaluation = work.evaluation()
        row_1, row_2 = rows(evaluation)
        vein, reflux = cells_of(evaluation, 1, 'vein')[0], cells_of(evaluation, 1, 'reflux')[0]
        for place in (f'cell:{row_1.id}:diameter', f'cell:{row_2.id}:nope', f'cell:{row_2.id}:vein',
                      f'after:{row_2.id}', 'first:superficial', 'cell:i999:diameter'):
            with self.subTest(place=place):  # a filled cell, no column, a place not beside the words, none at all
                self.assertEqual(work.refused({'op': 'decide', 'start': 35, 'end': 37, 'choice': 'put_back',
                                               'sentence': place}), 'choice')
        move = {'op': 'move_words', 'sentence': reflux.id, 'start': 28, 'end': 29, 'column': 'diameter'}
        refusals = {
            'to its own column': (dict(move, column='reflux'), 'choice'),
            'to a column of no table of its row': (dict(move, column='perforator'), 'choice'),
            'a column not text': (dict(move, column=['diameter']), 'choice'),
            'a span not from its words': (dict(move, start=27), 'choice'),
            'a span not to its words': (dict(move, end=34), 'choice'),
            'a sentence that is no cell': (dict(move, sentence=evaluation.sections['impression'][0].sentences[0].id),
                                           'choice'),
            'a cell held by the words beside it': (dict(move, sentence=cells_of(evaluation, 2, 'vein')[0].id,
                                                        start=33, end=34, column='diameter'), 'held'),
            'a key more': (dict(move, text='six'), 'shape'),
        }
        for why, (op, code) in refusals.items():
            with self.subTest(why):
                self.assertEqual(work.refused(op), code)
        typed = work.do({'op': 'edit', 'sentence': vein.id, 'text': 'Typed vein.'})
        self.assertEqual(work.refused(dict(move, sentence=cells_of(typed, 1, 'vein')[0].id, start=20, end=21)),
                         'choice', 'a typed cell holds no dictated word to move')
        self.assertEqual(work.refused(dict(move, column='vein')), 'choice', 'nor takes one')


class TheWalkPutsEachTableValueIntoItsOwnCellTests(ReplayedTableWalk):
    """LOSS-1 and CELL-2 through every real lane (lane T's stage over the replayed answer, lane A's detail, the shipped
    page under node building each request his clicks send, lane N's checks, the check over each row on lane W's loop,
    Sign, lane R's files): the page's Put it back names the row's empty Diameter cell and puts the words there; the
    page's Move takes a diameter the writer put under Reflux to Diameter, and the row is checked again before Sign. On
    B1 neither act existed: the value signed under another column, or was lost."""
    TEXTS = tables.TABLE_SEGMENTS

    def test_loss_1_the_pages_put_it_back_into_the_rows_empty_diameter_cell_signs_the_value_there(self):
        fixture = tables.table_answer()
        fixture['tables']['superficial']['rows'][1] = {'cells': [cell('vein', 'S4', 'Mid thigh'),
                                                                 cell('reflux', 'S4', 'no reflux.')]}
        self.RAW = fixture
        dictation, _template = self.replayed('loss-1')
        detail = self.detail(dictation)
        page = self.drawn(detail)
        row_2 = self.row_lines_of(detail['review'])[1]
        place = f"cell:{row_2['item']}:diameter"
        button = next(each for each in page['buttons'] if each['dataset'].get('sentence') == place)
        self.assertEqual(button['label'], 'Put it back into Superficial veins, row 2, Diameter')
        detail = self.sent(dictation, self.click(detail, button['dataset']))
        self.assertEqual(self.row_lines_of(detail['review'])[1]['text'], ROW_2_LINE)
        signed, word = self.signed_rows(dictation, detail, self.drawn(detail))
        self.assertEqual(signed[1], ROW_2_LINE)
        self.assertEqual(word[2], ['Mid thigh', 'five millimeters', 'no reflux.'])

    def test_cell_2_the_pages_move_takes_a_diameter_from_under_reflux_to_its_column_checked_again_then_signed(self):
        fixture = tables.table_answer()
        fixture['tables']['superficial']['rows'][0] = {'cells': [
            cell('vein', 'S3', 'Great saphenous vein at the junction'),
            cell('reflux', 'S3', 'six millimeters with reflux of two seconds.')]}
        self.RAW = fixture
        dictation, _template = self.replayed('cell-2')
        detail, page, _acts = self.resolve(dictation)
        row_1 = self.row_lines_of(detail['review'])[0]
        detail, page = self.checked(dictation, detail, page, {row_1['item']: 'six millimeters with reflux of two seconds.'})
        self.assertIn(f"row:{row_1['item']}", {item['id'] for item in detail['review']['items']})
        self.assertFalse(page['count']['signable'])
        reflux = next(each for each in row_1['cells'] if each['column'] == 'reflux')['sentences'][0]['id']
        made = self.page(detail, {'kind': 'clicks', 'datasets': [
            {'action': 'move-words', 'sentence': reflux}, {'action': 'move-first', 'position': '26'},
            {'action': 'move-last', 'position': '27'}, {'action': 'move-to', 'column': 'diameter'}]})
        self.assertEqual(len(made['requests']), 1)
        self.assertEqual(json.loads(made['requests'][0]['body'])['op'],
                         {'op': 'move_words', 'sentence': reflux, 'start': 26, 'end': 28, 'column': 'diameter'})
        detail = self.sent(dictation, made['requests'][0])
        self.assertEqual(self.row_lines_of(detail['review'])[0]['text'], ROW_1_LINE)
        self.assertEqual(detail['review']['line_check']['state'], 'needed', 'the row as it now reads is checked again')
        self.assertNotIn(f"row:{row_1['item']}", {item['id'] for item in detail['review']['items']})
        signed, word = self.signed_rows(dictation, detail, self.drawn(detail))
        self.assertEqual(signed[0], ROW_1_LINE)
        self.assertEqual(word[1], ['Great saphenous vein at the junction', 'six millimeters', 'with reflux of two seconds.'])


class TheContractAndTheFindingsHoldThePlacesAndTheMoveTests(SimpleTestCase):
    """Lane A's contract names the move and the places Put it back takes, and a review offering them is the contract's
    review shape; and the move is an edit of the row like any other - a finding of a fixed line stays open through it
    (D619 (1)), while the row's own finding is answered by it and the row is checked again (BP-10)."""

    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)

    def test_the_note_route_names_the_move_and_the_places_and_a_review_offering_them_holds_to_the_contract(self):
        from tests.test_dictation_api import contract_route, shape_problems
        named = contract_route('note')['request']['keys']['op']
        self.assertIn('{op: move_words, sentence, start, end, column}', named)
        for place in ("'cell:<row>:<column>'", "'after:<row>'", "'before:<row>'", "'first:<section>'"):
            self.assertIn(place, named)
        work = table_session([ROW_1_CELLS])  # S4 left out whole: a new row, and the row's neighbours, offered
        payload = work.evaluation().review()
        payload.update({'schema': 'dictation-review@1', 'dictation': 'synthetic', 'draft': 1, 'signed': False})
        self.assertTrue(any(offer['sentence'].startswith('after:') for entry in payload['not_in_note']
                            for offer in entry['offers']))
        self.assertEqual(shape_problems(payload, {'ref': 'review'}), [])

    def test_a_found_contradiction_of_a_fixed_line_stays_open_through_a_move(self):
        work = table_session()
        work.do({'op': 'fact', 'fact': 'reflux_times', 'item': '', 'answer': 'not_applicable'})
        answered(work)
        line = next(each for each in work.evaluation().fixed_lines if each['text'] == 'Reflux times: not applicable.')
        found = rows_checked(work, contradicted={line['id']: 'with reflux of two seconds.'})
        self.assertIn(f"line:{line['id']}", {item['id'] for item in found.open})
        reflux = cells_of(found, 1, 'reflux')[0]
        moved = work.do({'op': 'move_words', 'sentence': reflux.id, 'start': 28, 'end': 29, 'column': 'diameter'})
        self.assertIn(f"line:{line['id']}", {item['id'] for item in moved.open}, 'no edit answers a line\'s finding')
        self.assertEqual(rows_checked(work).line_check['state'], 'done')
        self.assertIn(f"line:{line['id']}", {item['id'] for item in work.evaluation().open})


# --- the LOWs of the row check and the cell's items (CELL-3, CELL-4, CELL-5, B1-FALSE-2) ------------------------------

class ACellsItemNamesItsRowAndColumnTests(SimpleTestCase):
    """CELL-3: a cell's "Not found", "Joined" or "A character the note cannot print" item names the cell's row and
    column ("Superficial veins, row 1, Reflux"), so he knows where the words print before he keeps or types them; a
    sentence that is no cell is named as before (its detail unchanged)."""

    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)

    def items_of(self, evaluation, kind):
        return [item for item in evaluation.review()['items'] if item['kind'] == kind]

    def test_a_not_found_joined_or_unprintable_cell_is_named_by_its_row_and_column(self):
        texts = list(tables.TABLE_SEGMENTS)
        texts[3] = 'Mid​ thigh five millimeters no reflux.'  # a character no rendering prints exactly
        raw = tables.table_answer()
        rows_ = raw['tables']['superficial']['rows']
        rows_[0]['cells'][2] = {'column': 'reflux', 'text': 'with reflux of 2 seconds.',
                                'sources': [src('S3', 'with reflux of 2 seconds.')]}  # not found as dictated
        rows_[1]['cells'][0] = cell('vein', 'S4', 'Mid​ thigh')
        rows_[1]['cells'][2] = multi('reflux', ('S4', 'reflux.'), ('S4', 'no'))  # out of the order spoken: joined
        evaluation = tables.TableSession(raw, texts).evaluation()
        [missing] = self.items_of(evaluation, 'not_found')
        self.assertEqual(missing['detail'], 'Superficial veins, row 1, Reflux - The writer wrote: with reflux of 2 seconds.')
        [spliced] = self.items_of(evaluation, 'joined')
        self.assertEqual(spliced['detail'], 'Superficial veins, row 2, Reflux')
        [character] = self.items_of(evaluation, 'unprintable')
        self.assertEqual(character['detail'], 'Superficial veins, row 2, Vein and segment')

    def test_a_cell_of_a_row_that_prints_nothing_is_named_by_its_column(self):
        raw = tables.table_answer()
        raw['tables']['perforators']['rows'][0]['cells'] = [{'column': 'diameter', 'text': 'four millimeters',
                                                             'sources': [src('S6', 'four millimeters')]}]
        evaluation = tables.TableSession(raw).evaluation()
        [missing] = self.items_of(evaluation, 'not_found')
        self.assertEqual(missing['detail'], 'Perforator veins, Diameter - The writer wrote: four millimeters')

    def test_a_sentence_that_is_no_cell_keeps_its_detail(self):
        raw = tables.table_answer()
        raw['sections'][1]['items'][0]['sentences'][0] = {'text': 'the deep veins', 'sources': [src('S2', 'deep veins')]}
        evaluation = tables.TableSession(raw).evaluation()
        [missing] = self.items_of(evaluation, 'not_found')
        self.assertEqual(missing['detail'], 'The writer wrote: the deep veins')


class TheRowCheckReadsEachRowCellByCellTests(SimpleTestCase):
    """CELL-4: the check over each row reads each row cell by cell, as its table holds it - one line a column, the
    row's id, the column's title and the cell's words (nothing for an empty cell) - so words of his holding '; ' or
    ': ' never make a row whose values all sit in one cell read as a correctly parted row. On B1 the check was sent one
    line a row, and the misplaced row's request was byte for byte the request of the row parted right."""
    TEXT = 'Great saphenous vein at the junction; Diameter: six millimeters; Reflux: none.'

    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)

    def requested(self, cells):
        from tests.test_dictation_line_check_principles import asked_now
        texts = list(tables.TABLE_SEGMENTS)
        texts[2] = self.TEXT
        raw = tables.table_answer()
        raw['tables']['superficial']['rows'][0]['cells'] = cells
        request, _lines, rows, _context = asked_now(tables.TableSession(raw, texts))
        return request, rows

    def test_each_row_is_sent_cell_by_cell_and_a_row_held_in_one_cell_is_never_sent_as_a_parted_one(self):
        lumped, rows = self.requested([cell('vein', 'S3', self.TEXT)])
        listed = lumped.params['messages'][0]['content'][0]['text'].split('\n')
        self.assertEqual(listed[1:4], [f'R1 | Vein and segment | {self.TEXT}', 'R1 | Diameter |', 'R1 | Reflux |'])
        self.assertEqual(rows[0]['cells'], [('Vein and segment', self.TEXT), ('Diameter', ''), ('Reflux', '')])
        parted, _ = self.requested([cell('vein', 'S3', 'Great saphenous vein at the junction;'),
                                    cell('diameter', 'S3', 'Diameter: six millimeters;'),
                                    cell('reflux', 'S3', 'Reflux: none.')])
        self.assertEqual(parted.params['messages'][0]['content'][0]['text'].split('\n')[1:4],
                         ['R1 | Vein and segment | Great saphenous vein at the junction;',
                          'R1 | Diameter | Diameter: six millimeters;', 'R1 | Reflux | Reflux: none.'])
        self.assertNotEqual(lumped.sha256, parted.sha256)


class ARowsDoubtQuotesHisDictationTests(SimpleTestCase):
    """CELL-5: a row the check doubts quotes what he dictated - a transcript segment's words - never the row's own
    printed line, nor any other line of the note: such a quote shows him nothing he said, so the row is "could not be
    checked against your dictation", his to confirm, as for any quote found nowhere. A quote of his dictation is shown
    as dictated (the control)."""

    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)

    def test_a_rows_quote_of_its_own_line_or_another_line_of_the_note_is_no_dictated_quote(self):
        from tests.test_dictation_line_check_principles import row_items, row_session, rows_checked, shown_rows
        from tests.test_dictation_tables import ROW_1, ROW_2
        for quote in (ROW_2, 'Reflux: no reflux.', ROW_1):  # its own line, a part of it, another row's line
            with self.subTest(quote=quote):
                work = row_session()
                evaluation = rows_checked(work, {'i4': quote})
                item = row_items(evaluation)['i4']
                self.assertEqual((item['verdict'], item['quote'], item['source']), (checks.UNCHECKED, '', ''))
                self.assertEqual(shown_rows(evaluation)['row:i4']['label'],
                                 f"This row could not be checked against your dictation. This row says: '{ROW_2}'.")
        dictated = rows_checked(row_session(), {'i4': 'Mid thigh five millimeters no reflux.'})
        self.assertEqual(shown_rows(dictated)['row:i4']['label'],
                         f"You dictated: 'Mid thigh five millimeters no reflux.'. This row says: '{ROW_2}'.")

    def test_a_recorded_rows_doubt_quoted_from_the_note_is_not_read(self):
        from tests.test_dictation_line_check_principles import asked_now, record, row_items, row_session
        work = row_session()
        _request, _lines, rows, context = asked_now(work)
        made = [{'id': row['id'], 'text': row['text'], 'verdict': checks.AGREES, 'quote': '', 'source': ''} for row in rows]
        made[1].update(verdict=checks.DOUBTED, quote=rows[1]['text'], source='note')
        evaluation = record(work, [], made, context=context)
        self.assertEqual((evaluation.line_check['state'], row_items(evaluation)), ('needed', {}))


# B1-FALSE-2: the words the check over each row sends Fable, and the whole request of the made-up table draft's check
# (rows only; and with a fixed line), measured on this repair's words - a word changed in them, or the rows' form, is a
# new request on the clinical path and its own refutation: never a re-pin alone.
ROW_TEXT_PINS = {'ROWS_TITLE': '2e0254914c9395ca2c08ee47ef179ce13861225d3ff89d4288ac50e2c6c178a4',
                 'ROWS_INSTRUCTION': 'a74337e12076dafc57e6886c7aa6bcb00f5f0ee4bf2d6f0264a4700b9d5072ce',
                 'ROWS_PARAGRAPH': '31315289e41e78f380deec665efac37c1ca2f5896b98e78850f5cc876f9f0f00'}
TABLE_CHECK_REQUEST_PINS = {'rows': '6114f3f3af3d507eb2d66ce7975bce3896fec2623c215e759d59c50482ffcaf4',
                            'lines and rows': '6219bef01e4dcd88ada9717d2f89d6795963f8609640792c4f853ad479fc59dc'}


class TheRowCheckWordsArePinnedTests(SimpleTestCase):
    """B1-FALSE-2: ROWS_TITLE, ROWS_INSTRUCTION and ROWS_PARAGRAPH - the only text sent to Fable B1 left unpinned - and
    the table check's whole request are pinned by sha256, as the writer's TABLE_RULES are."""

    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)

    def test_the_row_checks_words_and_a_table_checks_request_are_pinned(self):
        import hashlib

        from dictation.note import linecheck
        from tests.test_dictation_line_check_principles import asked_now, row_session
        measured = {name: hashlib.sha256(getattr(linecheck, name).encode('utf-8')).hexdigest()
                    for name in ('ROWS_TITLE', 'ROWS_INSTRUCTION', 'ROWS_PARAGRAPH')}
        requests = {'rows': asked_now(row_session())[0],
                    'lines and rows': asked_now(row_session({'op': 'fact', 'fact': 'clot_notified', 'item': '',
                                                             'answer': 'not_done'}))[0]}
        sent = {name: request.sha256 for name, request in requests.items()}
        self.assertEqual(measured, ROW_TEXT_PINS)
        self.assertEqual(sent, TABLE_CHECK_REQUEST_PINS)
        for request in requests.values():  # what the pins hold is what is sent
            self.assertEqual(request.params['system'], linecheck.SYSTEM + '\n\n' + linecheck.ROWS_PARAGRAPH)
            self.assertEqual(request.params['messages'][0]['content'][-1]['text'], linecheck.ROWS_INSTRUCTION)
            listed = [part['text'] for part in request.params['messages'][0]['content']
                      if part['type'] == 'text' and part['text'].startswith(linecheck.ROWS_TITLE + '\n')]
            self.assertEqual(len(listed), 1)
            self.assertTrue(listed[0].startswith(linecheck.ROWS_TITLE + '\nR1 | Vein and segment | Great saphenous'))


# --- D784 (the lead's): the check's sentences name a table note's rows, on the page, the server and the contract -------

D784RouteCase = ns.make_route_case()


class TheChecksWordsNameATableNotesRowsTests(tables.RouteMixin, D784RouteCase):
    """D784: the check reads a table note's rows too (BP-10), so every sentence that spoke only of "the lines you chose"
    says so for a note whose template has a table - Sign's refusals, the check route's, Write it again's and Discard's,
    and the loop's job words - in the words the page and the contract use; a note without a table keeps its words
    (the house's own tests of them pass unchanged)."""
    CHECK_FIRST = ('The table rows and any lines you chose are checked against your dictation before you sign. Press Sign '
                   'to check them.')
    CHECKING = 'The table rows and any lines you chose are being checked against your dictation. Wait a moment, then sign.'
    CHECK_SENDS = ('The check of your table rows and lines ended, but its send has not finished. Try again when that send '
                   'ends.')

    def setUp(self):
        import tempfile

        from django.test import override_settings
        super().setUp()
        replay = tempfile.TemporaryDirectory()
        self.addCleanup(replay.cleanup)
        settings_override = override_settings(NOTE_MODE='replay', NOTE_REPLAY_DIR=replay.name)
        settings_override.enable()
        self.addCleanup(settings_override.disable)

    def said(self, response):
        return response.status_code, response.json().get('details', {}).get('refusal'), response.json()['error']

    def test_sign_the_check_route_write_again_and_discard_say_a_table_notes_rows_are_checked(self):
        import hashlib

        from dictation import views
        dictation = self.table()
        payload = self.payload(dictation)
        self.assertEqual(self.said(self.post(dictation, 'sign', {'shown_sha256': payload['shown_sha256']})),
                         (409, 'check_lines', self.CHECK_FIRST))
        self.assertEqual(self.post(dictation, 'check-lines', {'draft': payload['draft']}).json()['state'], 'checking')
        self.assertEqual(self.said(self.post(dictation, 'sign', {'shown_sha256': payload['shown_sha256']})),
                         (409, 'checking', self.CHECKING))
        self.assertEqual(self.said(self.post(dictation, 'write-again', {'template': 'gi.colonoscopy'})),
                         (409, 'checking', self.CHECKING))
        job = dm.DictationJob.objects.get(kind=dm.DictationJob.CHECK_LINES)
        dm.DictationJob.objects.filter(pk=job.pk).update(state=dm.DictationJob.RUNNING)
        dm.DictationRun.objects.create(  # the check taken up, its send in flight: Discard waits for it
            dictation=dictation, job=job, purpose=dm.DictationRun.CHECK_LINES, account=dm.DictationRun.ANTHROPIC,
            state=dm.DictationRun.SENDING, sent=True, request_sha256=hashlib.sha256(b'synthetic').hexdigest(),
            requested_by=self.user, worst_case_units=1)
        refused = self.post(dictation, 'discard', {})
        self.assertEqual((refused.status_code, refused.json()['error']),
                         (409, views.SENTENCES['discard_while_checking_rows']))
        dm.DictationJob.objects.filter(pk=job.pk).update(state=dm.DictationJob.FAILED)  # ended; its send still out
        self.assertEqual(self.said(self.post(dictation, 'write-again', {'template': 'gi.colonoscopy'})),
                         (409, 'check_sending', self.CHECK_SENDS))
        refused = self.post(dictation, 'discard', {})
        self.assertEqual((refused.status_code, refused.json()['error']),
                         (409, views.SENTENCES['discard_while_check_sends_rows']))
        self.assertTrue(dm.Dictation.objects.filter(pk=dictation.pk).exists())

    def test_the_check_route_says_a_table_note_holds_no_row_or_line_to_check(self):
        dictation = self.table()
        for line in [line for line in self.payload(dictation)['lines'] if line['kind'] == 'row']:
            self.act(dictation, {'op': 'delete_item', 'item': line['item']})
        payload = self.payload(dictation)
        self.assertEqual(self.said(self.post(dictation, 'check-lines', {'draft': payload['draft']})),
                         (409, 'nothing_to_check', 'This note holds no table row or line to check.'))

    def test_the_loops_words_for_a_table_notes_check_name_its_rows(self):
        from django.test import override_settings

        from tests import dictation_line_check as lc
        with override_settings(NOTE_MODE='disabled'):
            dictation = self.table()
            payload = self.payload(dictation)
            self.post(dictation, 'check-lines', {'draft': payload['draft']})
            self.assertEqual(lc.run_queued(dictation, store=False), dm.DictationJob.FAILED)
        self.assertEqual(dm.DictationJob.objects.get(kind=dm.DictationJob.CHECK_LINES).error,
                         'The lines and table rows were not checked: checking is unavailable for this dictation; nothing '
                         'was sent.')


class TheContractSaysTheTableNotesCheckWordsTests(SimpleTestCase):
    """D784: the two Discard sentences of a table note's check are the contract's, beside 4.2's."""

    def test_the_contracts_sentences_are_the_servers(self):
        from dictation import views
        from tests.test_dictation_api import CONTRACT, contract_route
        for name in ('discard_while_checking_rows', 'discard_while_check_sends_rows'):
            with self.subTest(name=name):
                self.assertEqual(CONTRACT['sentences'][name], views.SENTENCES[name])
                self.assertIn([409, name], contract_route('discard')['refusals'])
        self.assertEqual(views.SENTENCES['discard_while_checking'],
                         'The lines you chose are being checked. You can discard it when this ends.', '4.2\'s, kept')


# --- LOSS-2: a table note past the 30-page cap is told before Sign; the cap met at Sign is said as what it is ----------

def long_vein(k):
    """Forty made-up words of one row's vein cell (rows of them print two to a page: 59 rows 30 pages, 61 rows 31)."""
    return ' '.join(f'zorvel{k}x{w}' for w in range(40))


class TheCountingPassStopsPastTheCapTests(SimpleTestCase):
    """Lane R (note_pdf.over_cap): the counting pass alone, stopped at the page past the cap - a note far past it costs a
    cap's worth of layout; render refuses as before (TooManyPages) and prints a note within the cap byte for byte."""

    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)

    def document(self, count):
        import types
        import uuid
        import zoneinfo
        from datetime import datetime

        from dictation.render import note_document
        texts = [f'{long_vein(k)} six millimeters no reflux.' for k in range(count)]
        raw = tables.table_answer(sections=[], facts=[], set_aside=[], tables={'superficial': {'rows': [{'cells': [
            cell('vein', f'S{k + 1}', long_vein(k)), cell('diameter', f'S{k + 1}', 'six millimeters'),
            cell('reflux', f'S{k + 1}', 'no reflux.')]} for k in range(count)]}, 'perforators': {'rows': []}})
        evaluation = tables.TableSession(raw, texts, template=duplex()).evaluation()
        signature = types.SimpleNamespace(
            pk=uuid.UUID('6f1c2d3e-4b5a-4c6d-8e7f-0a1b2c3d4e5f'), print_name=types.SimpleNamespace(name=ns.NAME),
            signed_by=types.SimpleNamespace(username=ns.USERNAME),
            signed_at=datetime(2027, 1, 14, 21, 30, tzinfo=zoneinfo.ZoneInfo('America/Los_Angeles')),
            dictation=types.SimpleNamespace(workspace=types.SimpleNamespace(name=ns.PRACTICE, synthetic_only=True)))
        return note_document.build(evaluation.composition, signature)

    def test_over_cap_is_the_counting_pass_stopped_at_the_page_past_the_cap(self):
        from unittest import mock

        from dictation.render import note_pdf
        self.assertFalse(note_pdf.over_cap(self.document(59)))
        self.assertTrue(note_pdf.over_cap(self.document(61)))
        with self.assertRaises(note_pdf.TooManyPages):
            note_pdf.render(self.document(61))
        pages, original = [], note_pdf._Pages.__call__

        def counted(pages_, canv, doc):
            pages.append(canv.getPageNumber())
            return original(pages_, canv, doc)
        with mock.patch.object(note_pdf._Pages, '__call__', counted):
            self.assertTrue(note_pdf.over_cap(self.document(200)))  # about 100 pages
        self.assertEqual(max(pages), note_pdf.MAX_PAGES + 1, 'laid out no further than the page past the cap')


class ATableNotePastTheCapIsToldBeforeSignTests(ReplayedTableWalk):
    """LOSS-2 through every real lane: a table note that would print on more than 30 pages is a must-act item before
    Sign ("This note would print on more than 30 pages ..."), listed by the page, Sign refused while it stands; once he
    deletes rows to fit, the item is gone. On B1 the page offered Sign and the Sign answered a bare 503 "Try again"."""
    ROWS = 62
    TEXTS = tuple(f'{long_vein(k)} six millimeters no reflux.' for k in range(ROWS))
    RAW = tables.table_answer(sections=[], facts=[], set_aside=[], tables={'superficial': {'rows': [{'cells': [
        cell('vein', f'S{k + 1}', long_vein(k)), cell('diameter', f'S{k + 1}', 'six millimeters'),
        cell('reflux', f'S{k + 1}', 'no reflux.')]} for k in range(ROWS)]}, 'perforators': {'rows': []}})

    def test_the_cap_is_a_must_act_item_before_sign_and_goes_when_the_note_fits(self):
        dictation, _template = self.replayed('loss-2')
        detail = self.detail(dictation)
        page = self.drawn(detail)
        [item] = [item for item in detail['review']['items'] if item['kind'] == 'too_long']
        self.assertEqual(item['label'], checks.OTHER_MARKS['too_long'])
        self.assertIn('30 pages', item['label'])
        self.assertFalse(page['count']['signable'])
        by_hand = self.post_sign(dictation, detail)
        self.assertRefused(by_hand, 409, 'open')
        self.assertNothingSigned(dictation)
        for line in self.row_lines_of(detail['review'])[-6:]:  # 56 rows: 28 pages
            self.sent(dictation, self.click(self.detail(dictation), {'action': 'delete-row', 'item': line['item']}))
        detail = self.detail(dictation)
        self.assertNotIn('too_long', {item['kind'] for item in detail['review']['items']})

    def post_sign(self, dictation, detail):
        from studio import client_contract
        return self.client.post(f'/api/dictations/{dictation.pk}/sign',
                                data=json.dumps({'shown_sha256': detail['review']['shown_sha256']}),
                                content_type='application/json', HTTP_X_CPT_STUDIO_CLIENT=client_contract.VERSION)


SignRouteCase = ns.make_route_case()


class TheCapMetAtSignIsSaidAsWhatItIsTests(SignRouteCase):
    """LOSS-2's backstop: the cap met at Sign (a note without a table, or a table note grown past it since its review)
    answers 409 too_long in its own sentence, nothing signed - never 503 "Try again", which cannot help."""

    def test_too_many_pages_at_sign_is_refused_too_long_and_signs_nothing(self):
        from unittest import mock

        from dictation import views_note
        from dictation.render import note_pdf
        dictation, _draft = ns.review_dictation(self.membership, ns.clean_answer(), ns.CLEAN_TEXTS)
        shown = self.payload(dictation)['shown_sha256']
        with mock.patch.object(note_pdf, 'render', mock.Mock(side_effect=note_pdf.TooManyPages())):
            response = self.post(dictation, 'sign', {'shown_sha256': shown})
        self.assertEqual((response.status_code, self.refusal(response)), (409, 'too_long'))
        self.assertEqual(response.json()['error'], views_note.TOO_LONG)
        self.assertIn(f'{note_pdf.MAX_PAGES} pages', views_note.TOO_LONG)
        self.assertFalse(dm.NoteSignature.objects.filter(dictation=dictation).exists())
        self.assertEqual(dm.Dictation.objects.get(pk=dictation.pk).state, dm.Dictation.REVIEW)


# --- LOSS-3: no word is split in a narrow PDF column - never one holding a digit, never across a page ------------------

FIVE = (('vein', 'Vein'), ('size', 'Size'), ('flow', 'Flow'), ('wall', 'Wall'), ('note', 'Note'))


class NoWordIsSplitInAPdfColumnTests(SimpleTestCase):
    """LOSS-3: in a column narrower than a word (five columns leave 92 points of text), the PDF printed the word split
    across lines with no mark ('microthrombectom' / 'y'), a number too ('with 0.5/0.75/1.25/2' / '.0mm'), even across a
    page. A word too wide for its column now prints smaller - the largest half point down to MIN_CELL_SIZE at which it
    fits - and is never split; a cell whose words all fit prints byte for byte as before; a word that fits at no size
    is lane N's must-act item before Sign, never a split (lane R refuses it, unreachable past that item)."""

    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)

    def document(self, rows, columns=FIVE):
        import types
        import uuid
        import zoneinfo
        from datetime import datetime

        from dictation.render import note_document
        from tests import test_dictation_render as render
        table = render.table_section('superficial', 'Superficial veins', columns,
                                     [[render.cell(key, text) for (key, _), text in zip(columns, row) if text]
                                      for row in rows])
        signature = types.SimpleNamespace(
            pk=uuid.UUID('6f1c2d3e-4b5a-4c6d-8e7f-0a1b2c3d4e5f'), print_name=types.SimpleNamespace(name=render.NAME),
            signed_by=types.SimpleNamespace(username='synthetic-user'),
            signed_at=datetime(2027, 1, 14, 21, 30, tzinfo=zoneinfo.ZoneInfo('America/Los_Angeles')),
            dictation=types.SimpleNamespace(workspace=types.SimpleNamespace(name=render.PRACTICE, synthetic_only=True)))
        return note_document.build(render.composition(sections=[table]), signature)

    def pages(self, document):
        import io

        from pypdf import PdfReader

        from dictation.render import note_pdf
        return [page.extract_text() or '' for page in PdfReader(io.BytesIO(note_pdf.render(document))).pages]

    def test_a_word_wider_than_its_column_prints_whole_a_number_above_all(self):
        words = ('microthrombectomy', 'gastrocnemius-soleal', 'with 0.5/0.75/1.25/2.0mm', 'Giacomini-vein-extension')
        text = '\n'.join(self.pages(self.document([words + ('fits',)])))
        for word in ('microthrombectomy', 'gastrocnemius-soleal', '0.5/0.75/1.25/2.0mm', 'Giacomini-vein-extension'):
            with self.subTest(word=word):
                self.assertIn(word, text.replace('\n', '\x00'), 'printed whole, on one line')

    def test_a_long_word_in_a_row_taller_than_a_page_is_never_split_across_its_pages(self):
        long_word = 'zorvelbranchextensionsegment'  # 28 characters: wider than a four-column cell at 10 points
        for at in range(150, 400, 25):
            words = [f'w{k:04d}' for k in range(450)]
            words.insert(at, long_word)
            with self.subTest(at=at):
                pages = self.pages(self.document([(' '.join(words), 'six', 'no', 'none')], columns=FIVE[:4]))
                self.assertGreater(len(pages), 1, 'the row runs across pages')
                self.assertEqual(sum(page.replace('\n', '\x00').count(long_word) for page in pages), 1,
                                 'the word whole on one page, never split across two')

    def test_a_cell_whose_words_fit_prints_as_before_and_a_word_that_fits_at_no_size_is_refused(self):
        from dictation.render import note_document, note_pdf
        self.assertEqual(note_pdf.word_sizes('six millimeters', note_pdf.cell_width(5, 0)),
                         [('six', note_pdf.CELL_SIZE), ('millimeters', note_pdf.CELL_SIZE)])
        shrunk = note_pdf.word_sizes('microthrombectomy', note_pdf.cell_width(5, 0))
        self.assertLess(shrunk[0][1], note_pdf.CELL_SIZE)
        self.assertGreaterEqual(shrunk[0][1], note_pdf.MIN_CELL_SIZE)
        absurd = 'x' * 80
        self.assertEqual(note_pdf.too_wide(f'six {absurd}', 5, 1), absurd)
        with self.assertRaises(note_document.NotPrintable):
            note_pdf.render(self.document([('a', f'six {absurd}', '', '', '')]))

    def test_a_word_that_fits_its_column_at_no_size_is_a_must_act_item_named_by_its_cell(self):
        absurd = 'zorvel' * 12  # 72 characters: no size down to the least fits a three-column cell
        texts = list(tables.TABLE_SEGMENTS)
        texts[3] = f'Mid thigh {absurd} no reflux.'
        raw = tables.table_answer()
        raw['tables']['superficial']['rows'][1]['cells'][1] = cell('diameter', 'S4', absurd)
        work = tables.TableSession(raw, texts)
        evaluation = work.evaluation()
        diameter = cells_of(evaluation, 2, 'diameter')[0]
        self.assertIn({'id': f'wide:{diameter.id}', 'kind': 'too_wide', 'sentence': diameter.id, 'word': absurd},
                      evaluation.open)
        [item] = [item for item in evaluation.review()['items'] if item['kind'] == 'too_wide']
        self.assertEqual((item['label'], item['detail']),
                         (f'A word too wide to print in its column: {absurd}', 'Superficial veins, row 2, Diameter'))
        after = work.do({'op': 'edit', 'sentence': diameter.id, 'text': 'five millimeters'})
        self.assertNotIn('too_wide', {item['kind'] for item in after.open})
