"""The repair of B1's mandatory refutation (lane B's table sections; /home/claude/dictation-tables-auto-20261208/
REPAIR-B1.md, the lead's direction after refute-b1/RESULT.json). Each class holds one finding's class, its tests written
to fail on B1's head 72c838b70 first. Made-up words only; no provider call (answers replayed).

- CELL-1 and B1-FALSE-1 (one class): whatever prints as one cell is held as ONE sentence by every guard (N2, N6, N15,
  N17) and prints its words in transcript order. As the lead's D792 settles it after B1's second refutation, the cells
  the writer gave one column of a row are stored as given and claim their words as B1 claimed them, then the checks
  merge them into one cell (checks.Evaluation._one_cell_a_column), held one run (N15) when the words it prints stand
  together in the transcript - so a splice ("no" taken from another row) is joined, and a value given out of the
  order spoken prints in that order with nothing to ask; a composition that gives one column of a row two sentences
  is refused (checks._compose).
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
from tests.dictation_table_support import AutomaticRowCheck  # D833 (B): (A) is tested with its gate on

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


def stretched(evaluation):
    """The rows the lead's D805 breaks (the anchored row rule's items), by their ids."""
    return {row for item in evaluation.open if item['kind'] == checks.STRETCH for row in item['rows']}


class OneCellAColumnTests(AutomaticRowCheck, SimpleTestCase):
    """CELL-1 and B1-FALSE-1 (HIGH, one class): a column's words in a row print as one cell, so they are one cell to
    every guard. On B1 (72c838b70) each attack below printed a changed value with no must-act item, while the very same
    words given as ONE cell of the same sources opened N15's "Joined from two places in your dictation". A splice within
    a row is joined, and a value given out of the order spoken prints in that order (D792 (2): the order of a cell's
    sources is no test, for a cell prints in transcript order); a value said with ANOTHER row - CELL-1's "no" - is the
    lead's D805's since B4 (moved): the cell never claims it (it lies outside its row's window), and the row breaks."""
    maxDiff = None

    def setUp(self):
        self.addCleanup(library._loaded.clear)

    ROW_1 = {'cells': [cell('vein', 'S3', 'Great saphenous vein at the junction'), cell('diameter', 'S3', 'six millimeters'),
                       cell('reflux', 'S3', 'reflux.')]}  # its "no" given to row 2 (CELL-1's attack)

    def assertRowBreaks(self, evaluation, row_number, column, prints):
        """D805: row ``row_number``'s ``column`` is one cell printing ``prints`` - the words said inside its row's window
        only, never joined across another row's words - and its row breaks: one must-act item, so nothing signs until he
        answers it."""
        held = cells_of(evaluation, row_number, column)
        self.assertEqual(len(held), 1, 'one cell a column: the guards hold what prints')
        self.assertEqual(evaluation.sentence_text(held[0]), prints)
        self.assertFalse(joined(evaluation, held[0].id))
        self.assertIn(rows(evaluation)[row_number - 1].id, stretched(evaluation), [item['id'] for item in evaluation.open])
        return held[0]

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

    def test_cell_1_a_no_given_to_the_next_rows_reflux_as_a_cell_of_its_own_breaks_that_row(self):
        """CELL-1: "no" (row 1's, S3) given to row 2's Reflux as a second cell before "reflux of two seconds." (S4).
        Moved to the lead's D805 (B4): the "no" lies in row 1's part of the dictation, so row 2's Reflux never claims it -
        it prints "reflux of two seconds" and the "no" stays on the list where it was said - and row 2 breaks: a
        must-act item that stays one after every other part is answered and a check doubts no row."""
        two = {'cells': [cell('vein', 'S4', 'Mid thigh'), cell('diameter', 'S4', 'five millimeters'),
                         cell('reflux', 'S3', 'no'), cell('reflux', 'S4', 'reflux of two seconds.')]}
        work = session(answer([copy.deepcopy(self.ROW_1), two]))
        self.assertRowBreaks(work.evaluation(), 2, 'reflux', 'reflux of two seconds')
        evaluation = answered(work)
        evaluation = rows_checked(work)  # the check over each row doubts nothing
        self.assertEqual(evaluation.line_check['state'], 'done')
        self.assertIn(rows(evaluation)[1].id, stretched(evaluation))
        self.assertFalse(evaluation.can_sign())

    def test_cell_1s_control_the_same_words_as_one_cell_break_the_row_alike(self):
        one = {'cells': [cell('vein', 'S4', 'Mid thigh'), cell('diameter', 'S4', 'five millimeters'),
                         multi('reflux', ('S3', 'no'), ('S4', 'reflux of two seconds.'))]}
        self.assertRowBreaks(session(answer([copy.deepcopy(self.ROW_1), one])).evaluation(), 2, 'reflux',
                             'reflux of two seconds')

    def test_cell_1_p5_the_leg_said_for_the_next_rows_given_a_row_down_is_joined_and_nothing_signs(self):
        """CELL-1's P5 (the leg opener moved a row down): "Left leg." (S5) given as a second Vein cell of the right
        leg's mid-thigh row (S7): one Vein cell, joined across the left leg's junction row (S6). Under the lead's D805
        that cell is the row's anchor, said in two places around the junction row's: the chain holds one of the two
        rows, and its tie (the earliest last anchor) keeps the mid-thigh row - still joined (N15) - and breaks the
        junction row, which prints nothing until he answers. Both are must-act: nothing signs."""
        right = [{'cells': [multi('vein', ('S3', 'Right leg.'), ('S4', 'Great saphenous vein at the junction')),
                            cell('diameter', 'S4', 'six millimeters'), cell('reflux', 'S4', 'no reflux.')]},
                 {'cells': [cell('vein', 'S6', 'Great saphenous vein at the junction'),
                            cell('diameter', 'S6', 'seven millimeters'), cell('reflux', 'S6', 'reflux of two seconds.')]},
                 {'cells': [cell('vein', 'S5', 'Left leg.'), cell('vein', 'S7', 'Mid thigh'),
                            cell('diameter', 'S7', 'five millimeters'), cell('reflux', 'S7', 'no reflux.')]}]
        raw = answer(right, texts=LEGS)
        raw['sections'][0]['items'][0]['sentences'][0] = sentence('S1', LEGS[0])
        evaluation = session(raw, LEGS).evaluation()
        vein = cells_of(evaluation, 3, 'vein')
        self.assertEqual([evaluation.sentence_text(each) for each in vein], ['Left leg. Mid thigh'])
        self.assertTrue(joined(evaluation, vein[0].id))
        self.assertEqual(stretched(evaluation), {rows(evaluation)[1].id})
        self.assertEqual([evaluation.sentence_text(each) for each in rows(evaluation)[1].sentences], ['', '', ''])
        self.assertFalse(evaluation.can_sign())

    def assertOneCellAsSpoken(self, evaluation, row_number, column, prints):
        """Row ``row_number``'s ``column`` is one sentence printing ``prints`` - its words in transcript order, one run -
        and nothing is asked of it."""
        held = cells_of(evaluation, row_number, column)
        self.assertEqual([evaluation.sentence_text(each) for each in held], [prints])
        self.assertFalse(joined(evaluation, held[0].id))
        self.assertNotIn(held[0].id, {item.get('sentence') for item in evaluation.open})

    def test_b1_false_1_a_value_split_into_two_cells_out_of_the_order_spoken_prints_as_spoken(self):
        """B1-FALSE-1: "five point five millimeters," stored as Diameter cells "point five millimeters," then "five":
        one cell printing the words as spoken, one run, so nothing to ask (D792 (2)) - B1 printed "point five
        millimeters, five" with no must-act item; the first repair held it joined by the order of its sources."""
        two = {'cells': [cell('vein', 'S4', 'Mid thigh'), cell('diameter', 'S4', 'point five millimeters,'),
                         cell('diameter', 'S4', 'five'), cell('reflux', 'S4', 'reflux 2.5 seconds.')]}
        evaluation = session(answer([copy.deepcopy(self.ROW_1), two], texts=SPLIT), SPLIT).evaluation()
        self.assertOneCellAsSpoken(evaluation, 2, 'diameter', 'five point five millimeters')
        self.assertNotIn('point five millimeters, five', '\n'.join(row_lines(evaluation)))

    def test_b1_false_1s_variant_no_reflux_stored_as_reflux_then_no_prints_as_spoken(self):
        reversed_no = {'cells': [cell('vein', 'S3', 'Great saphenous vein at the junction'),
                                 cell('diameter', 'S3', 'six millimeters'), cell('reflux', 'S3', 'reflux.'),
                                 cell('reflux', 'S3', 'no')]}
        row_2 = {'cells': [cell('vein', 'S4', 'Mid thigh'), cell('diameter', 'S4', 'five millimeters'),
                           cell('reflux', 'S4', 'reflux of two seconds.')]}
        evaluation = session(answer([reversed_no, row_2])).evaluation()
        self.assertOneCellAsSpoken(evaluation, 1, 'reflux', 'no reflux')
        self.assertNotIn('reflux. no', '\n'.join(row_lines(evaluation)))

    def test_b1_false_1s_control_a_value_split_in_the_order_spoken_is_one_cell_and_nothing_is_asked(self):
        in_order = {'cells': [cell('vein', 'S4', 'Mid thigh'), cell('diameter', 'S4', 'five'),
                              cell('diameter', 'S4', 'point five millimeters,'), cell('reflux', 'S4', 'reflux 2.5 seconds.')]}
        evaluation = session(answer([copy.deepcopy(self.ROW_1), in_order], texts=SPLIT), SPLIT).evaluation()
        held = cells_of(evaluation, 2, 'diameter')
        self.assertEqual([evaluation.sentence_text(each) for each in held], ['five point five millimeters'])
        self.assertFalse(joined(evaluation, held[0].id))
        self.assertNotIn(held[0].id, {item.get('sentence') for item in evaluation.open})


class TheReaderStoresTheWritersCellsAsGivenTests(AutomaticRowCheck, SimpleTestCase):
    """The class at its source, as the lead's D792 (2) settles it: the reader stores a row's cells exactly as the writer
    gave them (B1's note-answer@2), read alone (the stage's first send) or with the template alike, so each cell claims
    its words as B1 claimed them; then the checks hold a column's cells as ONE cell - the first's id, its positions all
    of theirs (printed in transcript order), its sources and the writer's text theirs in the order given."""

    def setUp(self):
        self.addCleanup(library._loaded.clear)

    def test_two_cells_of_one_column_are_stored_as_given_and_held_as_one_cell(self):
        given = [cell('reflux', 'S4', 'reflux of'), cell('vein', 'S4', 'Mid thigh'), cell('reflux', 'S3', 'no'),
                 cell('diameter', 'S4', 'five millimeters'), cell('reflux', 'S4', 'two seconds.')]
        raw = answer([{'cells': given}])
        for template in (None, duplex()):
            with self.subTest(with_template=template is not None):
                stored = tables.frozen(raw, template, tables.other_ids(template) if template else None)  # B6j
                superficial = next(s for s in stored['sections'] if s['section'] == 'superficial')
                first = superficial['items'][0]
                self.assertTrue(first['row'])
                self.assertEqual([(s['column'], s['text'], s['sources']) for s in first['sentences']],
                                 [(each['column'], each['text'], each['sources']) for each in given])
        evaluation = session(raw).evaluation()
        row = rows(evaluation)[0]
        self.assertEqual([each.column for each in row.sentences], ['reflux', 'vein', 'diameter'])
        reflux = row.sentences[0]
        self.assertEqual((reflux.writer_text, reflux.raw_sources),
                         ('reflux of no two seconds.', [src('S4', 'reflux of'), src('S3', 'no'), src('S4', 'two seconds.')]))
        # D805 (B4, moved): S3's "no" lies outside the row's window - never claimed by its Reflux; the row breaks
        self.assertEqual(evaluation.sentence_text(reflux), 'reflux of two seconds')
        self.assertIn(row.id, stretched(evaluation), 'S3\'s "no" said with another row: a must-act item')


class AStoredRowGivingOneColumnTwoCellsIsHeldAsOneTests(AutomaticRowCheck, SimpleTestCase):
    """checks._stored_answer reads what the reader stores: a note-answer@2 whose row gives one column two cells (as B1's
    reader, and this one again, store them) is read, and held as one cell - never read with a column's words apart."""

    def setUp(self):
        self.addCleanup(library._loaded.clear)

    def test_a_stored_row_giving_one_column_two_cells_is_read_and_held_as_one_cell(self):
        template = duplex()
        raw = answer([{'cells': [cell('vein', 'S4', 'Mid thigh'), cell('diameter', 'S4', 'five millimeters'),
                                 cell('reflux', 'S4', 'reflux of two seconds.')]}])
        stored = tables.frozen(raw, template, tables.other_ids(template))  # B6j: B6i's untagged answer, frozen
        good = checks.evaluate(template, stored, ns.segs(*TEXTS), typed=ns.ds.TYPED, name_to_print=ns.NAME,
                               username=ns.USERNAME, practice_name=ns.PRACTICE)
        self.assertTrue(good.readable, good.reason)  # the control: as the reader stores it
        superficial = next(s for s in stored['sections'] if s['section'] == 'superficial')
        made = copy.deepcopy(superficial['items'][0]['sentences'][2])
        made.update(id='s99', text='no', sources=[src('S3', 'no')])
        superficial['items'][0]['sentences'].append(made)  # a second Reflux cell of the row, stored by hand
        held = checks.evaluate(template, stored, ns.segs(*TEXTS), typed=ns.ds.TYPED, name_to_print=ns.NAME,
                               username=ns.USERNAME, practice_name=ns.PRACTICE)
        self.assertTrue(held.readable, held.reason)
        row = next(item for item in held.sections['superficial'] if item.row)
        self.assertEqual([each.column for each in row.sentences], ['vein', 'diameter', 'reflux'], 'one cell a column')
        # D805 (B4, moved): the second Reflux cell's "no" (S3) is said outside the row's window: never claimed, the row
        # breaks
        self.assertEqual(held.sentence_text(row.sentences[2]), 'reflux of two seconds')
        self.assertIn(row.id, stretched(held))


class ARowIsNeverComposedWithTwoCellsAColumnTests(SimpleTestCase):
    """Lane N composes a row one cell a column (checks._compose): should a row ever hold two sentences of one column -
    the checks merge a stored row's cells of one column into one (above), and no act makes a second (Put it back adds
    words to a sentence there is, and Type it fills the column's one sentence, or makes it when the column has none) -
    the draft is unreadable, never composed with a column's words held apart while they print as one cell.
    Unreachable by any input, so it is proved on the state itself."""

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
                   'content': [{'type': 'text', 'text': json.dumps(tables.tag(self.RAW, self.TEXTS), ensure_ascii=False,
                                                                   separators=(',', ':'))}],
                   'stop_reason': 'end_turn', 'stop_sequence': None, 'usage': {'input_tokens': 0, 'output_tokens': 0}}
        (Path(settings.NOTE_REPLAY_DIR) / f'{request.sha256}.json').write_text(json.dumps(message), encoding='utf-8')
        # lane B's B6b (D828 (1)): the stage labels a table draft before it is stored - its read answered as true
        from tests import dictation_label_support as label_support
        label_support.store(template, label_support.segment_truth(self.TEXTS, self.RAW), self.TEXTS)
        job = dm.DictationJob.objects.create(dictation=dictation, kind=dm.DictationJob.WRITE_NOTE,
                                             state=dm.DictationJob.RUNNING, params={}, requested_by=self.user)
        self.assertEqual(stage.write_note(job, now=sign_path.NOW).state, dm.DictationJob.SUCCEEDED)
        dictation.refresh_from_db()
        self.assertEqual(dictation.state, dm.Dictation.REVIEW)
        self.table_checked(dictation, template, transcript)  # lane B's B6k: the loop runs the table check first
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


class TheWalkHoldsOneCellAColumnTests(AutomaticRowCheck, ReplayedTableWalk):
    """CELL-1 through every real lane (lane T's stage over the replayed answer, lane A's detail, the shipped page under
    node, lane N's checks and sign, lane R's files and the hand-off): the "no" given to row 2's Reflux as a cell of its
    own is never claimed there (the lead's D805, B4: it lies outside row 2's window) - row 2's Reflux is ONE cell with
    one Edit and one Delete, printing only its own words, and row 2 breaks: nothing signs while that item stands - a Sign
    made by hand is refused; once he types both rows' reflux as dictated, the note signs as he typed them. On B1 the
    walk signed "Reflux: reflux." and "Reflux: no reflux of two seconds." with nothing to act on."""
    RAW = answer([copy.deepcopy(OneCellAColumnTests.ROW_1),
                  {'cells': [cell('vein', 'S4', 'Mid thigh'), cell('diameter', 'S4', 'five millimeters'),
                             cell('reflux', 'S3', 'no'), cell('reflux', 'S4', 'reflux of two seconds.')]}])

    def reflux_cell(self, review, row_number):
        rows = [line for line in review['lines'] if line['kind'] == 'row' and line['section'] == 'superficial']
        return next(each for each in rows[row_number - 1]['cells'] if each['column'] == 'reflux')

    def test_cell_1_through_every_lane_is_one_cell_its_row_broken_and_signs_only_as_he_resolves_it(self):
        dictation, template = self.replayed('cell-1')
        detail = self.detail(dictation)
        page = self.drawn(detail)  # the page draws the payload, held to the contract
        reflux = self.reflux_cell(detail['review'], 2)
        items = {item['id']: item for item in detail['review']['items']}
        # lane B's B6b (D828 (2)): the draft's labels group it - row 1's "no", given to row 2, prints nowhere and is
        # traced to row 1's segment (a G edge): both rows and both segments are ONE flagged question asking the "no"
        stretch = [item for item in items.values() if item['kind'] == checks.QUESTION]
        self.assertEqual(len(stretch), 1, f'row 2 broken, one must-act item: {sorted(items)}')
        self.assertEqual((reflux['text'], len(reflux['sentences'])), ('reflux of two seconds', 1))
        sentence_id = reflux['sentences'][0]['id']
        self.assertEqual(stretch[0]['label'], checks.QUESTION_LABELS['conflict'])
        self.assertIn(checks.FLAG_WORDS['given_other_segment'], stretch[0]['detail'])
        self.assertIn(sentence_id, stretch[0]['sentences'])
        acts = [button['dataset'] for button in page['buttons'] if button['dataset'].get('sentence') == sentence_id]
        self.assertEqual(sorted(each['action'] for each in acts), ['delete-sentence', 'edit-sentence'],
                         'one cell: one Edit, one Delete (no Move: D792)')
        self.assertFalse(page['count']['signable'])
        by_hand = {'url': f'/api/dictations/{dictation.pk}/sign', 'method': 'POST',
                   'headers': {'Accept': 'application/json', sign_path.client_contract.HEADER:
                               sign_path.client_contract.VERSION, 'Content-Type': 'application/json'},
                   'body': self.page(detail, {'kind': 'digest'})['body']}
        self.assertRefused(self.send(by_hand), 409, 'open')
        self.assertNothingSigned(dictation)
        # he types row 2's reflux as he dictated it (its row's item then answered: a typed cell is never matched), and
        # types row 1's Reflux as he dictated it - its "no", left out in row 1's part, is row 1's item's since the lead's
        # D811 (2): no one-by-one Put it back; the walk then keeps that item as the row prints
        target = self.reflux_cell(self.detail(dictation)['review'], 2)['sentences'][0]['id']
        response = self.send(self.click(self.detail(dictation), {'action': 'edit-sentence', 'sentence': target},
                                        'reflux of two seconds.'))
        self.assertEqual(response.status_code, 200, response.content[:300])
        row_1 = self.reflux_cell(self.detail(dictation)['review'], 1)['sentences'][0]['id']
        response = self.send(self.click(self.detail(dictation), {'action': 'edit-sentence', 'sentence': row_1},
                                        'no reflux.'))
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


# --- LOSS-1 and CELL-2 (MEDIUM, one class): every table value can be put into its own cell - by his typing it there ---
# (the lead's D792, after B1's second refutation: the first repair's places and move_words are removed; an empty cell of
# a row offers Type it, his own words printed as an Edit's are; Put it back keeps release 4.2's meaning)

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
              'two seconds')
ROW_2_LINE = 'Vein and segment: Mid thigh; Diameter: five millimeters; Reflux: no reflux'


def offers_of(evaluation, start, end):
    """The Put it back offers the review gives the list's entry [start, end), as the page reads them."""
    entry = next(shown for shown in evaluation.review()['not_in_note'] if (shown['start'], shown['end']) == (start, end))
    return entry['offers']


def sentence_ids(offers):
    return [offer['sentence'] for offer in offers]


def type_it(row, column, text):
    """His Type it in the empty cell of ``row`` (an Item) under ``column`` (lane N's type_cell)."""
    return {'op': 'type_cell', 'item': row.id, 'column': column, 'text': text}


class EveryTableValueGoesIntoItsOwnCellTests(AutomaticRowCheck, SimpleTestCase):
    """LOSS-1 and CELL-2 (MEDIUM, one class), as the lead's D792 settles them after B1's second refutation: every must-act
    item about a table value can be answered by putting the right value in its right cell - by his typing it there
    (Type it, offered on an empty cell of a row: lane N's type_cell, his words printed as an Edit's are, the row then
    checked again) - and never only by misplacing or losing it. Put it back offers only release 4.2's places, the
    sentences printing the words just before and just after the listed ones (a cell among them named by its row and
    column on the page); no act moves dictated words into another cell or makes a row (the first repair's places and
    move_words, which bred most of the second refutation, are gone)."""
    maxDiff = None

    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)

    def test_loss_1_a_diameter_left_out_of_its_row_is_typed_into_the_rows_empty_diameter_cell(self):
        work = table_session([ROW_1_CELLS, [cell('vein', 'S4', 'Mid thigh'), cell('reflux', 'S4', 'no reflux.')]])
        evaluation = work.evaluation()
        row_2 = rows(evaluation)[1]
        # the lead's D811 (2): the diameter left out inside row 2's part is its row item's - no one-by-one places
        self.assertEqual(sentence_ids(offers_of(evaluation, 35, 37)), [])
        after = work.do(type_it(row_2, 'diameter', 'five millimeters'))
        self.assertEqual(row_lines(after)[1], ROW_2_LINE)
        typed = cells_of(after, 2, 'diameter')
        self.assertEqual([(each.kind, each.origin, each.text) for each in typed], [(checks.TYPED, 'typed', 'five millimeters')])
        item = next(item for item in after.open if item['kind'] == checks.LEFT_OUT)
        self.assertEqual(item['positions'], [35, 36], 'the dictated words are still his to decide - his row item asks')
        work.do({'op': checks.KEEP_PRINTED, 'part': item['part'], 'text': item['text']})
        answered(work)
        self.assertEqual(work.evaluation().line_check['state'], 'needed', 'the row as it now reads is checked before Sign')
        checked = rows_checked(work)
        self.assertEqual((checked.line_check['state'], checked.can_sign(), row_lines(checked)[1]), ('done', True, ROW_2_LINE))

    def test_cell_2_p6_a_reflux_left_out_is_typed_into_its_rows_empty_reflux_cell(self):
        work = table_session([ROW_1_CELLS, [cell('vein', 'S4', 'Mid thigh'), cell('diameter', 'S4', 'five millimeters')]])
        row_2 = rows(work.evaluation())[1]
        after = work.do(type_it(row_2, 'reflux', 'no reflux.'))
        self.assertEqual(row_lines(after)[1], ROW_2_LINE + '.')  # his typed 'no reflux.' prints as typed

    def test_cell_2_p2_a_diameter_written_under_reflux_goes_to_its_own_column_by_his_edit_and_type_it(self):
        work = table_session([[cell('vein', 'S3', 'Great saphenous vein at the junction'),
                               cell('reflux', 'S3', 'six millimeters with reflux of two seconds.')],
                              [cell('vein', 'S4', 'Mid thigh'), cell('diameter', 'S4', 'five millimeters'),
                               cell('reflux', 'S4', 'no reflux.')]])
        answered(work)
        row_1 = rows(work.evaluation())[0]
        doubted = rows_checked(work, {row_1.id: 'six millimeters with reflux of two seconds.'})
        self.assertIn(f'row:{row_1.id}', {item['id'] for item in doubted.open})
        reflux = cells_of(doubted, 1, 'reflux')[0]
        work.do({'op': 'edit', 'sentence': reflux.id, 'text': 'with reflux of two seconds.'})
        after = work.do(type_it(row_1, 'diameter', 'six millimeters'))
        self.assertEqual(row_lines(after)[0], ROW_1_LINE + '.')  # his Edit typed its Reflux, period and all
        self.assertNotIn(f'row:{row_1.id}', {item['id'] for item in after.open}, 'the finding was of the row as it read')
        self.assertEqual(after.line_check['state'], 'needed', 'the row as it now reads is checked before Sign')
        answered(work)  # the diameters question, whose dictated words his Edit took out of the note, asked again
        checked = rows_checked(work)
        self.assertEqual((checked.line_check['state'], checked.can_sign()), ('done', True))

    def test_loss_1_b_a_perforator_diameter_left_out_is_typed_into_its_empty_diameter_cell(self):
        work = table_session(perforators=[[cell('perforator', 'S6', 'Perforator at the mid calf'),
                                           cell('reflux', 'S6', 'with reflux.')]])
        perforator = rows(work.evaluation(), 'perforators')[0]
        after = work.do(type_it(perforator, 'diameter', 'three millimeters'))
        self.assertIn('Perforator and site: Perforator at the mid calf; Diameter: three millimeters; Reflux: with '
                      'reflux', row_lines(after))

    def test_a_row_left_out_whole_goes_back_by_4_2s_put_it_back_only(self):
        """LOSS-1's variants A and B and the first repair's A1: a row the writer left out whole has no row of its own
        to go into, and no act makes one now - its words go back into the sentence printing the word before them or
        the one printing the word after (each named on the page by its row and column, or its section), or are left
        out; each prints exactly where its button says. (A row the writer never made cannot be typed into: a residual
        named in REPAIR-B1.md.)"""
        no_sentence = [section for section in tables.table_answer()['sections'] if section['section'] != 'superficial']
        cases = {
            'variant A: row 2 left out': (lambda: table_session([ROW_1_CELLS]), (33, 39)),
            'variant B: before the next table': (lambda: table_session([ROW_1_CELLS], sections=no_sentence), (33, 39)),
            "A1: a table's only row between sections": (lambda: table_session(perforators=[]), (46, 55)),
        }
        for name in ('variant A: row 2 left out', 'variant B: before the next table'):
            with self.subTest(name, rule='D811 (2)'):
                # the lead's D811 (2): a row left out whole inside row 1's part is row 1's item's - no one-by-one places;
                # its answers make no row: Keep the row as printed, or his own typed row (Add a row)
                made, (start, end) = cases.pop(name)
                evaluation = made().evaluation()
                self.assertEqual(offers_of(evaluation, start, end), [])
                item = next(item for item in evaluation.open if item['kind'] == checks.LEFT_OUT)
                # variant B: with no section sentence after it, row 1's part runs on through S5's words too
                self.assertEqual(item['positions'][:end - start], list(range(start, end)))
                count = len(rows(evaluation)) + len(rows(evaluation, 'perforators'))
                kept = made().do({'op': checks.KEEP_PRINTED, 'part': item['part'], 'text': item['text']})
                self.assertEqual(len(rows(kept)) + len(rows(kept, 'perforators')), count, 'no row is made')
                self.assertEqual(row_lines(kept), row_lines(evaluation))
        for name, (made, (start, end)) in cases.items():
            with self.subTest(name):
                evaluation = made().evaluation()
                offers = offers_of(evaluation, start, end)
                self.assertTrue(offers and all(evaluation.find_sentence(each) is not None for each in sentence_ids(offers)),
                                'only sentences of the note are offered')
                low = max(p for p in evaluation.printed if p < start)
                high = min((p for p in evaluation.printed if p >= end), default=None)
                beside = evaluation.printed[low] + (evaluation.printed[high] if high is not None else [])
                self.assertEqual(sentence_ids(offers), list(dict.fromkeys(beside)), "4.2's places, exactly")
                count = sum(1 for each in rows(evaluation) + rows(evaluation, 'perforators'))
                for offer in sentence_ids(offers):
                    after = made().do({'op': 'decide', 'start': start, 'end': end, 'choice': 'put_back', 'sentence': offer})
                    self.assertEqual(sum(1 for each in rows(after) + rows(after, 'perforators')), count, 'no row is made')
                    holder = after.find_sentence(offer)[2]
                    self.assertTrue(set(range(start, end)) <= holder.positions, 'the words print where the button says')

    def test_type_it_takes_only_an_empty_cell_of_a_row_and_his_typed_words(self):
        work = table_session([ROW_1_CELLS, [cell('vein', 'S4', 'Mid thigh'), cell('reflux', 'S4', 'no reflux.')]])
        evaluation = work.evaluation()
        row_1, row_2 = rows(evaluation)
        impression = evaluation.sections['impression'][0]
        said = evaluation.sections['superficial'][-1]  # the table section's own sentence (BP-6): an item, no row
        self.assertFalse(said.row)
        typed = type_it(row_2, 'diameter', 'five millimeters')
        refusals = {
            'a cell that prints words (its Edit changes it)': (type_it(row_1, 'diameter', 'six'), 'choice'),
            'a column of no table of its row': (dict(typed, column='perforator'), 'choice'),
            'a column not text': (dict(typed, column=['diameter']), 'choice'),
            'an item that is no row': (dict(typed, item=impression.id), 'choice'),
            "an item of a table's section that is no row": (dict(typed, item=said.id), 'choice'),
            'no such row': (dict(typed, item='i999'), 'missing'),
            'an item not named by text': (dict(typed, item=['i4']), 'missing'),
            'nothing typed': (dict(typed, text='   '), 'text'),
            'too long': (dict(typed, text='x' * (checks.TYPED_CHARS + 1)), 'too_long'),
            'a character the note cannot print': (dict(typed, text='five​millimeters'), 'unprintable'),
            'a key more': (dict(typed, sentence='s1'), 'shape'),
            'a key less': ({key: value for key, value in typed.items() if key != 'column'}, 'shape'),
        }
        for why, (op, code) in refusals.items():
            with self.subTest(why):
                self.assertEqual(work.refused(op), code)
        self.assertEqual(work.refused({'op': 'move_words', 'sentence': cells_of(evaluation, 1, 'reflux')[0].id,
                                       'start': 28, 'end': 29, 'column': 'diameter'}), 'shape', 'no move')
        for place in (f'cell:{row_2.id}:diameter', f'after:{row_2.id}', f'before:{row_2.id}', 'first:superficial'):
            with self.subTest(place=place):
                self.assertEqual(work.refused({'op': 'decide', 'start': 35, 'end': 37, 'choice': 'put_back',
                                               'sentence': place}), 'choice', 'no table place')
        after = work.do(dict(typed, text='  five   millimeters '))
        self.assertEqual(after.sentence_text(cells_of(after, 2, 'diameter')[0]), 'five millimeters', 'stored as typed text')
        self.assertEqual(work.refused(typed), 'choice', 'the cell he typed prints words now: its Edit changes it')


class TheWalkTypesEachTableValueIntoItsOwnCellTests(AutomaticRowCheck, ReplayedTableWalk):
    """LOSS-1 and CELL-2 through every real lane (lane T's stage over the replayed answer, lane A's detail, the shipped
    page under node building each request his clicks send, lane N's checks, the check over each row on lane W's loop,
    Sign, lane R's files): the page draws Type it in the row's empty Diameter cell, and the value he types there is
    signed in that cell; Put it back names only the cells beside the words. On B1 the value signed under another column,
    or was lost; on the first repair it went in by a place the second refutation broke."""
    TEXTS = tables.TABLE_SEGMENTS

    def test_loss_1_the_pages_type_it_in_the_rows_empty_diameter_cell_signs_the_value_there(self):
        fixture = tables.table_answer()
        fixture['tables']['superficial']['rows'][1] = {'cells': [cell('vein', 'S4', 'Mid thigh'),
                                                                 cell('reflux', 'S4', 'no reflux.')]}
        self.RAW = fixture
        dictation, _template = self.replayed('loss-1')
        detail = self.detail(dictation)
        page = self.drawn(detail)
        row_2 = self.row_lines_of(detail['review'])[1]
        labels = sorted(button['label'] for button in page['buttons'] if button['dataset'].get('action') == 'decide'
                        and button['dataset'].get('entry') == '35:37')
        # the lead's D811 (2): the diameter left out inside row 2's part is its row item's - no one-by-one choice drawn;
        # the item's own answers are
        self.assertEqual(labels, [])
        # lane B's B6b (D828 (2)): the draft's labels group it - row 2's left-out diameter is its row's question
        answers = sorted(button['label'] for button in page['buttons'] if button['dataset'].get('action') == 'answer'
                         and button['dataset'].get('item', '').startswith('question:'))
        self.assertEqual(answers, ['Delete the row', 'Edit Diameter', 'Edit Reflux', 'Edit Vein and segment',
                                   'Keep the row as printed'])
        type_its = [button['dataset'] for button in page['buttons'] if button['dataset'].get('action') == 'type-cell']
        self.assertIn({'action': 'type-cell', 'item': row_2['item'], 'column': 'diameter'}, type_its)
        request = self.click(detail, {'action': 'type-cell', 'item': row_2['item'], 'column': 'diameter'},
                             'five millimeters')
        self.assertEqual(json.loads(request['body'])['op'], {'op': 'type_cell', 'item': row_2['item'],
                                                             'column': 'diameter', 'text': 'five millimeters'})
        detail = self.sent(dictation, request)
        self.assertEqual(self.row_lines_of(detail['review'])[1]['text'], ROW_2_LINE)
        signed, word = self.signed_rows(dictation, detail, self.drawn(detail))
        self.assertEqual(signed[1], ROW_2_LINE)
        self.assertEqual(word[2], ['Mid thigh', 'five millimeters', 'no reflux'])


class TheContractNamesTypeItTests(SimpleTestCase):
    """Lane A's contract names Type it's act and no longer the first repair's places or move; a review of a table note
    holds to the contract's review shape; and Type it is an edit of the row like any other - a finding of a fixed line
    stays open through it (D619 (1)), while the row is checked again (BP-10)."""

    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)

    def test_the_note_route_names_type_it_and_neither_the_move_nor_the_places(self):
        from tests.test_dictation_api import contract_route, shape_problems
        named = contract_route('note')['request']['keys']['op']
        self.assertIn('{op: type_cell, item, column, text}', named)
        for gone in ('move_words', "'cell:<row>:<column>'", "'after:<row>'", "'before:<row>'", "'first:<section>'"):
            self.assertNotIn(gone, named)
        work = table_session([ROW_1_CELLS])
        payload = work.evaluation().review()
        payload.update({'schema': 'dictation-review@1', 'dictation': 'synthetic', 'draft': 1, 'revision': 0,
                        'signed': False})
        self.assertEqual(shape_problems(payload, {'ref': 'review'}), [])

    def test_a_found_contradiction_of_a_fixed_line_stays_open_through_a_type_it(self):
        work = table_session([ROW_1_CELLS, [cell('vein', 'S4', 'Mid thigh'), cell('reflux', 'S4', 'no reflux.')]])
        work.do({'op': 'fact', 'fact': 'reflux_times', 'item': '', 'answer': 'not_applicable'})
        answered(work)
        line = next(each for each in work.evaluation().fixed_lines if each['text'] == 'Reflux times: not applicable.')
        found = rows_checked(work, contradicted={line['id']: 'with reflux of two seconds.'})
        self.assertIn(f"line:{line['id']}", {item['id'] for item in found.open})
        typed = work.do(type_it(rows(found)[1], 'diameter', 'five millimeters'))
        self.assertIn(f"line:{line['id']}", {item['id'] for item in typed.open}, 'no edit answers a line\'s finding')
        self.assertEqual(typed.line_check['state'], 'needed')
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
        rows_[1]['cells'][1] = cell('diameter', 'S4', 'millimeters')
        rows_[1]['cells'][2] = multi('reflux', ('S4', 'five'), ('S4', 'no reflux.'))  # across the Diameter: joined
        evaluation = tables.TableSession(raw, texts).evaluation()
        [missing] = self.items_of(evaluation, 'not_found')
        self.assertEqual(missing['detail'], 'Superficial veins, row 1, Reflux - The writer wrote: with reflux of 2 seconds.')
        [spliced] = self.items_of(evaluation, 'joined')
        self.assertEqual(spliced['detail'], 'Superficial veins, row 2, Reflux')
        [character] = self.items_of(evaluation, 'unprintable')
        self.assertEqual(character['detail'], 'Superficial veins, row 2, Vein and segment')

    def test_a_cell_of_a_row_that_prints_nothing_is_named_by_its_column(self):
        """... and, since lane B's B6l (the lead's D893 P5, round 13's R13-VIEW-3), by its row's place among its
        table's rows that print nothing - 'Before you sign' lists labels alone, and two such rows read alike without
        it."""
        raw = tables.table_answer()
        raw['tables']['perforators']['rows'][0]['cells'] = [{'column': 'diameter', 'text': 'four millimeters',
                                                             'sources': [src('S6', 'four millimeters')]}]
        evaluation = tables.TableSession(raw).evaluation()
        [missing] = self.items_of(evaluation, 'not_found')
        self.assertEqual(missing['detail'],
                         'Perforator veins, unprinted row 1, Diameter - The writer wrote: four millimeters')

    def test_a_sentence_that_is_no_cell_keeps_its_detail(self):
        raw = tables.table_answer()
        raw['sections'][1]['items'][0]['sentences'][0] = {'text': 'the deep veins', 'sources': [src('S2', 'deep veins')]}
        evaluation = tables.TableSession(raw).evaluation()
        [missing] = self.items_of(evaluation, 'not_found')
        self.assertEqual(missing['detail'], 'The writer wrote: the deep veins')


class TheRowCheckReadsEachRowCellByCellTests(AutomaticRowCheck, SimpleTestCase):
    """CELL-4: the check over each row reads each row cell by cell, as its table holds it - one line a column, the
    row's id, the column's title and the cell's words (nothing for an empty cell) - so words of his holding '; ' or
    ': ' never make a row whose values all sit in one cell read as a correctly parted row. On B1 the check was sent one
    line a row, and the misplaced row's request was byte for byte the request of the row parted right."""
    TEXT = 'Great saphenous vein at the junction; Diameter: six millimeters; Reflux: none.'
    PRINTED = 'Great saphenous vein at the junction; Diameter: six millimeters; Reflux: none'  # its cell: the trim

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
        self.assertEqual(listed[1:4], [f'R1 | Vein and segment | {self.PRINTED}', 'R1 | Diameter |', 'R1 | Reflux |'])
        self.assertEqual(rows[0]['cells'], [('Vein and segment', self.PRINTED), ('Diameter', ''), ('Reflux', '')])
        parted, _ = self.requested([cell('vein', 'S3', 'Great saphenous vein at the junction;'),
                                    cell('diameter', 'S3', 'Diameter: six millimeters;'),
                                    cell('reflux', 'S3', 'Reflux: none.')])
        self.assertEqual(parted.params['messages'][0]['content'][0]['text'].split('\n')[1:4],
                         ['R1 | Vein and segment | Great saphenous vein at the junction',
                          'R1 | Diameter | Diameter: six millimeters', 'R1 | Reflux | Reflux: none'])
        self.assertNotEqual(lumped.sha256, parted.sha256)


class ARowsDoubtQuotesHisDictationTests(AutomaticRowCheck, SimpleTestCase):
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
        for quote in (ROW_2, 'Reflux: no reflux', ROW_1):  # its own line, a part of it, another row's line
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
                 # re-keyed by the lead's D811 (3) (lane B's B5): D807's clause replaced by the content question
                 'ROWS_PARAGRAPH': '28ee2d668879e6aa199dc9e24f87af81363edeb55fa7cf7ee9aef3e0dc7a82c1'}
# re-keyed by the lead's D811 (3) (lane B's B5): ROWS_PARAGRAPH's D807 clause replaced (this fixture has no row item, so
# no content question is asked of it: the only change is that paragraph's), measured by the test below. MOVED with
# the lead's D957/D958 (release 4.5, the trim): both requests list each dictated cell, and their Note document
# prints each row, with no , ; : . at an item's end - re-measured by the test below; the r45 build's repin probe showed the
# old pins measure release 4.4's print functions exactly and every changed string is its old self less those marks.
# Its refutation is release 4.5's (the trim's), never a re-pin alone.
TABLE_CHECK_REQUEST_PINS = {'rows': 'd823ddafea15092d4b53ba2dfcae9ec60b30e50f601cfd8431167eb0ddeefb55',
                            'lines and rows': '1394b033545d372ff0e7d8027d2a621d5a2002c7cf6ef4651c72d3d08bf1538f'}


# The lead's D803 (2) (B4): ONE sentence added to the check's row paragraph, word for word as the lead wrote it - pinned
# here and above (ROW_TEXT_PINS' ROWS_PARAGRAPH and TABLE_CHECK_REQUEST_PINS re-keyed on it, measured). The lead's D811
# (3) (B5) REPLACED the clause D807 added to it ("and at words said inside a row but left out of it that hold a finding
# (a measurement, a yes or no, another segment's name)") by the content question asked of each row item
# (tests/test_dictation_tables_reads.py); the rest of the sentence stays, word for word
D803_SENTENCE = ("Look especially at a word at the start or end of a row that belongs to the neighbouring row (a 'no', a side, "
                 "a unit), and at a row whose parts break the pattern the other rows follow.")


class TheRowCheckLooksAtARowsEdgesTests(SimpleTestCase):
    """D803 (2): the check over each row is told to look especially at a word at a row's start or end that belongs to
    its neighbour, and at a row whose parts break its table's pattern - one sentence, at the end of the paragraph a check
    that lists rows sends, and nowhere else (the left-out words' clause D807 added: replaced by D811 (3)'s question)."""

    def test_the_rows_paragraph_ends_with_the_leads_sentence_once_and_only_rows_are_told_it(self):
        from dictation.note import linecheck
        self.assertEqual(linecheck.ROWS_PARAGRAPH.count(D803_SENTENCE), 1)
        self.assertTrue(linecheck.ROWS_PARAGRAPH.endswith(' ' + D803_SENTENCE))
        self.assertTrue(linecheck.ROWS_PARAGRAPH.startswith('The note may also hold tables.'))
        for text in (linecheck.SYSTEM, linecheck.ROWS_TITLE, linecheck.ROWS_INSTRUCTION, linecheck.INSTRUCTION):
            self.assertNotIn('Look especially', text)


class TheRowCheckWordsArePinnedTests(AutomaticRowCheck, SimpleTestCase):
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
        print('\nrow check pins measured:', measured, sent)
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


class TheChecksWordsNameATableNotesRowsTests(AutomaticRowCheck, tables.RouteMixin, D784RouteCase):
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
