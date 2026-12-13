"""ROUND 15'S LOWS (lane B's B6n: the lead's D899, refute-r15/ROUND15-RESULT.json). Made-up words only; nothing is sent
anywhere - the writer is tests.test_dictation_stage's FakeWriter (in process) or replay, every answer a fixture.

- N3 (R15-WORDS-2, R15-IDEN-3): a source the claim leaves NOT PINNED because its only copy is another row's
  (Evaluation.crossed) keeps that reading when the writer gave its row's column a second cell - D792 (2) merges the
  cells after the claim, and the N2 item of the merged cell says its words were said where another row's words were
  said (never 'Not found in your dictation', which is a source said nowhere's)."""
from __future__ import annotations

from django.test import SimpleTestCase

from dictation.note import checks
from tests import dictation_answer_walk as aw
from tests.test_dictation_table_check_exact import case_of, cell_texts, grouped, raw_of, record, source

OTHER_ROW = "its words were said where another row's words were said - which words belong here is yours to say"
EITHER = checks.SENTENCE_MARKS['not_pinned_or_other_row'].split(': ', 1)[1]
NOT_FOUND = 'Not found in your dictation'


def cells(column, *sources):
    """One writer cell of ``column`` holding ``sources`` in order (the writer's text their words)."""
    return {'column': column, 'text': ' '.join(each['words'] for each in sources), 'sources': list(sources)}


def merged_draft(name, reflux, diameter=None):
    """The grouped '.5'/'5' dictation (R7-WORDS-1): row 1 (the junction) with the writer's ``reflux`` cells (and
    ``diameter`` cells, else its own diameter), row 2 (the proximal thigh) every cell valid on its own copy."""
    texts = grouped('.5', '5')
    row1 = [cells('vein', source(texts, 'S3', 'great saphenous vein at the junction'))]
    row1 += diameter(texts) if diameter else [cells('diameter', source(texts, 'S3', '6 millimeters,'))]
    row1 += reflux(texts)
    row2 = [cells('vein', source(texts, 'S3', 'proximal thigh')), cells('diameter', source(texts, 'S3', '5 millimeters.')),
            cells('reflux', source(texts, 'S4', '5 seconds.'))]
    return aw.Draft(case_of(f'B6n-R15-WORDS-2 {name}', texts), raw=raw_of(texts, [row1, row2]))


def slip(texts):
    """R14-WORDS-2's slip: labels right on the junction's '.5 seconds,', the quote '5 seconds' (the leading mark
    dropped) - its only copy by surface is '5 seconds.', which row 2's reflux cell cites."""
    return dict(source(texts, 'S4', '.5 seconds,'), words='5 seconds')


def diameter_slip(texts):
    """The same slip in the Diameter column: labels on the junction's '6 millimeters,', the quote row 2's value."""
    return dict(source(texts, 'S3', '6 millimeters,'), words='5 millimeters')


def twice(texts):
    """No valid tags, its words said twice in S4 by surface: NOT PINNED (said more than once)."""
    return {'segment': 'S4', 'tags': [], 'words': 'seconds'}


# every variant: (its reflux cells, its diameter cells or None, the N2 words its row 1 cell must say)
VARIANTS = {
    # the findings' inputs: a crossed source in the SECOND (or later) cell of a column, merged into the first
    'reflux_then_slip': (lambda t: [cells('reflux', source(t, 'S4', 'Reflux, junction')), cells('reflux', slip(t))],
                         None, OTHER_ROW),
    'reflux_comma_then_slip': (lambda t: [cells('reflux', source(t, 'S4', 'Reflux,')), cells('reflux', slip(t))],
                               None, OTHER_ROW),
    'two_crossed_in_one_merged_column': (lambda t: [cells('reflux', slip(t)), cells('reflux', diameter_slip(t))],
                                         None, OTHER_ROW),
    'not_pinned_then_slip': (lambda t: [cells('reflux', twice(t)), cells('reflux', slip(t))], None, EITHER),
    'three_cells_the_slip_third': (lambda t: [cells('reflux', source(t, 'S4', 'Reflux,')),
                                              cells('reflux', source(t, 'S4', 'junction')), cells('reflux', slip(t))],
                                   None, OTHER_ROW),
    'diameter_then_slip': (lambda t: [cells('reflux', source(t, 'S4', '.5 seconds,'))],
                           lambda t: [cells('diameter', source(t, 'S3', 'Diameters,')), cells('diameter', diameter_slip(t))],
                           OTHER_ROW),
    # controls - the words were right before B6n and stay so
    'one_cell_slip': (lambda t: [cells('reflux', slip(t))], None, OTHER_ROW),
    'slip_then_reflux': (lambda t: [cells('reflux', slip(t)), cells('reflux', source(t, 'S4', 'Reflux,'))], None,
                         OTHER_ROW),
    'one_cell_not_pinned_then_slip': (lambda t: [cells('reflux', twice(t), slip(t))], None, EITHER),
    'slip_then_not_pinned': (lambda t: [cells('reflux', slip(t)), cells('reflux', twice(t))], None, EITHER),
    'diameter_one_cell_slip': (lambda t: [cells('reflux', source(t, 'S4', '.5 seconds,'))],
                               lambda t: [cells('diameter', diameter_slip(t))], OTHER_ROW),
    'said_nowhere': (lambda t: [cells('reflux', dict(source(t, 'S4', '.5 seconds,'), words='7 seconds'))], None,
                     NOT_FOUND),
}
FINDINGS = ('reflux_then_slip', 'reflux_comma_then_slip', 'two_crossed_in_one_merged_column', 'not_pinned_then_slip',
            'three_cells_the_slip_third', 'diameter_then_slip')


def n2_of_row_one(evaluation):
    """(label, detail, its choices' labels) of every N2 item of a row 1 cell."""
    return [(item['label'], item.get('detail', ''), [choice.get('label') for choice in item.get('choices', ())])
            for item in evaluation.review()['items'] if item['kind'] == 'not_found' and 'row 1' in item['label']
            or item['kind'] == 'not_found' and item['label'] == NOT_FOUND]


class N3CrossedIsKeyedOnTheMergedCellTests(SimpleTestCase):
    def test_every_variant_says_its_n2_words_of_the_merged_cell(self):
        """R15-WORDS-2's C2-C4 and R15-IDEN-3's B, E, G (and a third cell): the merged cell's N2 item says what B6m's
        single cell says - 'other row', or 'said more than once or another row's' - never 'Not found in your dictation';
        the controls say what they said before."""
        for name, (reflux, diameter, words) in VARIANTS.items():
            with self.subTest(variant=name):
                written = merged_draft(name, reflux, diameter).evaluate()
                self.assertTrue(written.readable, name)
                found = n2_of_row_one(written)
                self.assertEqual(len(found), 1, found)
                label = found[0][0]
                if words == NOT_FOUND:
                    self.assertEqual(label, NOT_FOUND)
                else:
                    self.assertTrue(label.startswith('Superficial veins, row 1, ') and label.endswith(words), label)

    def test_every_crossed_key_names_a_source_of_a_cell_the_note_holds_and_prints_nothing(self):
        """Evaluation.crossed is keyed on the cell as the note holds it (after D792 (2)'s merge): each key's sentence
        exists, its source there is the crossed one (the slip's own words) and it printed nothing."""
        for name, (reflux, diameter, _) in VARIANTS.items():
            with self.subTest(variant=name):
                written = merged_draft(name, reflux, diameter).evaluate()
                for sentence_id, index in written.crossed:
                    held = written.find_sentence(sentence_id)
                    self.assertIsNotNone(held, f'{name}: crossed names {sentence_id}, a cell the note no longer holds')
                    _, _, sentence = held
                    self.assertIsNone(sentence.sources[index], (name, sentence_id, index))
                    self.assertIn(sentence.raw_sources[index]['words'], ('5 seconds', '5 millimeters'))
                expected = {'two_crossed_in_one_merged_column': 2, 'said_nowhere': 0,
                            'not_pinned_then_slip': 1}.get(name, 1)
                self.assertEqual(len(written.crossed), expected, (name, written.crossed))

    def test_nothing_but_the_words_changes_and_the_record_landing_keeps_them(self):
        """The findings' own counterfactual: the merged cell prints what it printed (its valid source's words), Sign waits
        on the N2 item, its choices are N2's own; and once a table check's record lands - checked, every referee answer,
        or not checked - the words stay true."""
        written = merged_draft('reflux_then_slip', *VARIANTS['reflux_then_slip'][:2]).evaluate()
        self.assertEqual(cell_texts(written, 'reflux'), ['Reflux, junction', '5 seconds.'])
        self.assertFalse(written.can_sign())
        [(label, detail, choices)] = n2_of_row_one(written)
        self.assertEqual(label, f'Superficial veins, row 1, Reflux: {OTHER_ROW}')
        self.assertIn('Reflux, junction 5 seconds', detail)
        self.assertEqual(choices, ['Keep as your own', 'Type it as it should read', 'Delete it'])
        draft = merged_draft('reflux_then_slip', *VARIANTS['reflux_then_slip'][:2])
        for made in (record([]), record([], state='not_checked')):
            with self.subTest(state=made['state']):
                after = draft.evaluate([('edit', 1, made)])
                self.assertEqual([found[0] for found in n2_of_row_one(after)],
                                 [f'Superficial veins, row 1, Reflux: {OTHER_ROW}'])
