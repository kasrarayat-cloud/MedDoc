"""ROUND 13'S REPAIR, BY PRINCIPLE (lane B's B6l: the lead's D893, refute-r13/ROUND13-RESULT.json). Pure: the checks
(dictation.note.checks) and the comparison (dictation.note.labels) over drafts stored as the review stores them
(tests/dictation_answer_walk.Draft); no database, no AI call, nothing sent. Made-up words only.

- P1 EXACTNESS: wherever the equality of words decides what PRINTS, PINS or is ASKED in a table note it is the house's
  exact-enough rule (checks.loose_surface, the lead's D843: a leading decimal mark, %, a sign, #, a foot or an inch mark
  kept - '.5' never equals '5'), never checks.word_key: the referee's 'same words' (R13-WORDS-1, R13-VIEW-1), the tags'
  validity (R13-WORDS-2), the said-once rule and the not-pinned count (R13-WORDS-5).
- P2 THE CHECK COMES FIRST: a stored act log in which an act of his precedes the check's record reads FAIL-CLOSED - every
  printed row of the writer's a must-act 'not double-checked' item, no pin applied, never a silent skip (R13-IDEN-1,
  R13-GATE-1, R13-VIEW-2); and the checker's copy of the same words the referee chose is never dropped silently.
- P3 ROW MATCHING BY EXACT NAME LABELS, NOT VOTES: a writer row is compared with the checker row whose NAME labels share
  the writer row's name copy; none, or two, and every cell of the row is disputed; each displaced value is a dispute of
  its own cell (R13-WORDS-3), the referee asked which copy holds THAT row's value.
- P5 R13-VIEW-3: a NOT PINNED item of a row that prints nothing names the row too - no two alike."""
from __future__ import annotations

import json

from django.test import SimpleTestCase

from dictation.note import checks, labels
from tests import dictation_answer_walk as aw
from tests import dictation_round_cases as rc
from tests import dictation_table_checker_support as cs
from tests import dictation_table_support as tables

ANSWER = {'A': 'writer', 'B': 'checker', 'unsure': 'unsure', 'none': 'none'}
# the punctuation set: each pair two surfaces word_key reads as one word and loose_surface tells apart
APART = (('.5', '5'), ('5%', '5'), ('-5', '5'), ("5'", '5'), ('#5', '5'), ('.35', '35'), ('5"', '5'), ('+5', '5'))
# surfaces loose_surface reads as the same words (a trailing sentence mark, a capital): only the marks may move
ALIKE = (('5', '5.'), ('Five', 'five'), ('5,', '5;'))


def case_of(name, texts):
    return {'name': name, 'origin': "lane B's B6l", 'template': rc.VEIN, 'specialty': rc.SPECIALTY[rc.VEIN],
            'texts': tuple(texts)}


def tokens(texts):
    """[(segment label, token)] of every word of ``texts`` in transcript order (checks.Transcript's positions)."""
    return [(f'S{number}', token) for number, text in enumerate(texts, 1) for token in text.split()]


def at(texts, segment, phrase, nth=1):
    """The positions of the ``nth`` run of ``phrase``'s exact tokens in ``segment`` (a test's own reading)."""
    words, wanted = tokens(texts), phrase.split()
    own = [k for k, (label, _) in enumerate(words) if label == segment]
    runs = [own[start:start + len(wanted)] for start in range(len(own) - len(wanted) + 1)
            if [words[own[start + j]][1] for j in range(len(wanted))] == wanted]
    assert len(runs) >= nth, (segment, phrase, nth)
    return runs[nth - 1]


def source(texts, segment, phrase, nth=1, tags=None):
    """A labelled source quoting ``phrase``, its tags the labels of its ``nth`` exact copy (or ``tags`` as given)."""
    return {'segment': segment, 'tags': [tables.label(p) for p in at(texts, segment, phrase, nth)] if tags is None
            else list(tags), 'words': phrase}


def cell(column, src):
    return {'column': column, 'text': src['words'], 'sources': [src]}


def raw_of(texts, rows, perforators=(), sentences=None):
    """A labelled writer's answer (note-answer@3) for ``texts``: ``rows`` the superficial table's rows, each a list of
    cells; the study, deep and impression sentences whole segments; no fact dictated, nothing set aside."""
    whole = lambda label: {'text': 'writer text', 'sources': [{'segment': label, 'tags': [], 'words': ''}]}  # noqa
    sentences = sentences or {'study': 'S1', 'deep': 'S2', 'impression': f'S{len(texts)}'}
    return {
        'template_fit': {'fits': True, 'better_template': '', 'why': ''},
        'sections': [{'section': key, 'items': [{'sentences': [whole(label)]}]} for key, label in sentences.items()],
        'facts': [tables.fact(key, 'not_dictated') for key in ('legs', 'extent', 'reflux_position', 'reflux_times',
                                                                'diameters', 'clot_notified')],
        'set_aside': [],
        'tables': {'superficial': {'rows': [{'cells': list(row)} for row in rows]},
                   'perforators': {'rows': [{'cells': list(row)} for row in perforators]}},
    }


def checker_text(evaluation, cells):
    """The checker's answer text hearing ``cells`` [(row index, column, positions)] of the superficial table."""
    words = evaluation.transcript.words
    rows = {}
    for number, column, positions in cells:
        rows.setdefault(number, []).append({'column': column, 'tags': [tables.label(p) for p in positions],
                                            'words': ' '.join(words[p].text for p in positions)})
    return json.dumps({'tables': {'superficial': {'rows': [{'cells': rows[n]} for n in sorted(rows)]},
                                  'perforators': {'rows': []}}})


def record(found, copies=None, state=labels.CHECKED):
    answers = None if copies is None else [ANSWER[copy] for copy in copies]
    return json.loads(json.dumps(labels.check_record(state=state, job=7, found=found, answers=answers)))


def check_items(evaluation):
    return [item for item in evaluation.open if item.get('table_check') or item['kind'] == checks.TABLE_CHECKING]


def cell_texts(evaluation, column):
    """The text each superficial row's ``column`` cell prints, in the writer's row order."""
    out = []
    for item in evaluation.sections['superficial']:
        if item.row:
            found = [s for s in item.sentences if s.column == column]
            out.append(evaluation.sentence_text(found[0]) if found and found[0].kind == checks.DICTATED else None)
    return out


# --- the grouped dictation of round 7's R7-WORDS-1 (surface/1), each pair of APART and ALIKE in its reflux values ------
def grouped(junction, proximal):
    texts = ('Venous duplex of the right leg for reflux.',
             'The common femoral and femoral veins are compressible with no reflux.',
             'Diameters, great saphenous vein at the junction 6 millimeters, proximal thigh 5 millimeters.',
             f'Reflux, junction {junction} seconds, proximal thigh {proximal} seconds.',
             'Reflux in the great saphenous vein.')
    return texts


class Grouped:
    """One grouped note: the true rows, the writer's labelled answer (truth, or its two reflux cells swapped - each cell
    quoting and tagging the other's copy, 'consistent'; or quoting its own words with the other's tags, 'quoted'; or
    untagged, 'untagged'), the true checker (or one hearing the two reflux copies swapped, 'swap')."""

    def __init__(self, junction='.5', proximal='5', writer='truth', checker='truth'):
        self.texts = texts = grouped(junction, proximal)
        self.case = case_of(f'B6l-grouped {junction}/{proximal} {writer}/{checker}', texts)
        self.junction_reflux, self.proximal_reflux = f'{junction} seconds,', f'{proximal} seconds.'
        one = source(texts, 'S4', self.junction_reflux)
        two = source(texts, 'S4', self.proximal_reflux)
        if writer == 'consistent':
            one, two = two, one
        elif writer == 'quoted':
            one, two = dict(one, tags=two['tags']), dict(two, tags=one['tags'])
        elif writer == 'untagged':
            one, two = dict(one, tags=[]), dict(two, tags=[])
        rows = [[cell('vein', source(texts, 'S3', 'great saphenous vein at the junction')),
                 cell('diameter', source(texts, 'S3', '6 millimeters,')), cell('reflux', one)],
                [cell('vein', source(texts, 'S3', 'proximal thigh')), cell('diameter', source(texts, 'S3', '5 millimeters.')),
                 cell('reflux', two)]]
        self.draft = aw.Draft(self.case, raw=raw_of(texts, rows))
        self.written = self.draft.evaluate()
        junction_heard, proximal_heard = at(texts, 'S4', self.junction_reflux), at(texts, 'S4', self.proximal_reflux)
        if checker == 'swap':
            junction_heard, proximal_heard = proximal_heard, junction_heard
        self.heard = labels.read_check(checker_text(self.written, [
            (0, 'vein', at(texts, 'S3', 'great saphenous vein at the junction')), (0, 'diameter', at(texts, 'S3', '6 millimeters,')),
            (0, 'reflux', junction_heard), (1, 'vein', at(texts, 'S3', 'proximal thigh')),
            (1, 'diameter', at(texts, 'S3', '5 millimeters.')), (1, 'reflux', proximal_heard)]),
            self.written.transcript, self.draft.template)
        assert self.heard.valid, self.heard.problem
        self.found = labels.disputes(self.written, self.heard)

    def after(self, copies, acts=()):
        """The draft with the check's record (the referee's ``copies``, or no answer: None) first, then ``acts``."""
        made = record(self.found, copies) if self.found else record([])
        return self.draft.evaluate([('edit', 1, made)] + [('edit', 1 + k, op) for k, op in enumerate(acts, 1)])


class P1TheSameWordsAreTheExactEnoughWordsTests(SimpleTestCase):
    def test_r13_words_1_a_the_writers_swap_with_the_referee_unsure_is_a_must_act_item_for_each_row(self):
        note = Grouped(writer='consistent')
        self.assertEqual(cell_texts(note.written, 'reflux'), ['5 seconds', '.5 seconds'], "the writer's error, printed")
        self.assertEqual(len(note.found), 2)
        for copies in (['unsure', 'unsure'], ['none', 'none']):  # (a) unsure; (b) the referee's read failed: no answer
            with self.subTest(copies=copies):
                after = note.after(copies)
                items = check_items(after)
                self.assertEqual(sorted(item['table_check'] for item in items), [checks.DISPUTED] * 2, items)
                self.assertEqual(after.repinned, {})
                self.assertEqual(after.silent_checks, 0)

    def test_r13_words_1_c_a_wrong_checker_and_its_referee_never_change_a_printed_value(self):
        note = Grouped(checker='swap')
        self.assertEqual(cell_texts(note.written, 'reflux'), ['.5 seconds', '5 seconds'])
        after = note.after(['B', 'B'])
        self.assertEqual(after.repinned, {}, 'other words: never pinned silently')
        self.assertEqual(cell_texts(after, 'reflux'), ['.5 seconds', '5 seconds'], 'nothing printed changes')
        self.assertEqual(len(check_items(after)), 2, 'each a must-act item showing both readings')
        details = [item['detail'] for item in after.review()['items'] if item['kind'] == 'row']
        self.assertEqual(len(details), 2)
        self.assertTrue(all("'.5 seconds'" in detail and "'5 seconds'" in detail for detail in details), details)

    def test_every_pair_of_the_punctuation_set_is_other_words_and_every_alike_pair_the_same_words(self):
        for junction, proximal in APART + ALIKE:
            with self.subTest(pair=(junction, proximal)):
                note = Grouped(junction, proximal, writer='consistent')
                same = [note.written._same_words(dispute) for dispute in note.found]
                self.assertEqual(len(same), 2)
                self.assertEqual(set(same), {(junction, proximal) in ALIKE})

    def test_r13_words_2_tags_on_another_surface_are_not_valid_and_a_quote_another_rows_labels_cite_is_asked(self):
        """Lane B's B6m (the lead's D896 Q3, R14-WORDS-2): each cell's quote right, its labels the other row's copy - the
        code cannot tell this from labels right and quotes exchanged (R14-WORDS-2 (b): each quote's only copy the other
        row's value), so neither falls back to its quote's copy where another row cites: both NOT PINNED, each asked in
        true words; never a value the writer did not quote (R13-WORDS-2), never another row's (R14-WORDS-2)."""
        for junction, proximal in APART:
            with self.subTest(pair=(junction, proximal)):
                note = Grouped(junction, proximal, writer='quoted')
                self.assertEqual(cell_texts(note.written, 'reflux'), ['', ''])
                self.assertEqual(note.found, [], 'nothing printed, nothing to dispute')
                # lane B's B6o (D906 (2)): each asked in the labels card's words - both readings named
                self.assertEqual([item.get('labels') for item in note.written.open if item['kind'] == 'not_found'],
                                 [True, True], 'each asked')

    def test_r13_words_5_a_source_said_once_by_its_surface_pins_that_copy_and_nothing_false_is_asked(self):
        """MOVED BY LANE B'S B6o (the lead's D906 (1), (2); the brief's check_exact:210-211): 'untagged' here is a LABELLED
        answer whose tags are [] - its tags fail, so nothing is pinned by surface (B6l printed each quote's only copy):
        each cell prints nothing and is asked, its card naming its words and that its labels point at no word."""
        for junction, proximal in APART:
            with self.subTest(pair=(junction, proximal)):
                note = Grouped(junction, proximal, writer='untagged')
                self.assertEqual(cell_texts(note.written, 'reflux'), ['', ''])
                asked = [item['label'] for item in note.written.review()['items'] if item['kind'] == 'not_found']
                self.assertEqual(asked, [f"Superficial veins, row {row}, Reflux: the writer's words say '{words}', but its "
                                         f"labels point at no word of your dictation. Nothing prints here until you answer."
                                         for row, words in ((1, note.junction_reflux), (2, note.proximal_reflux))])
        # a control: the same words said twice - the same card, true of it (never 'Not found in your dictation')
        note = Grouped('5', '5', writer='untagged')
        self.assertEqual(cell_texts(note.written, 'reflux'), ['', ''])
        asked = [item for item in note.written.review()['items'] if item['kind'] == 'not_found']
        self.assertEqual(len(asked), 2)
        self.assertTrue(all("its labels point at no word of your dictation" in item['label'] for item in asked))

    def test_a_source_said_nowhere_by_its_surface_is_not_found_never_said_more_than_once(self):
        """R13-WORDS-5 by the other side: a source whose words are said nowhere BY THEIR SURFACE - a cited '5 seconds'
        where only '.5 seconds,' and '-5 seconds.' were said - is not found (N2's own words), never 'said more than once'
        (the word keys counted two)."""
        texts = ('Venous duplex of the right leg for reflux.', 'The deep veins are compressible.',
                 'Reflux, junction .5 seconds, proximal thigh -5 seconds.', 'Reflux in the great saphenous vein.')
        rows = [[cell('vein', source(texts, 'S3', 'junction')), cell('reflux', {'segment': 'S3', 'tags': [], 'words': '5 seconds'})]]
        evaluation = aw.Draft(case_of('B6l-said-nowhere', texts), raw=raw_of(texts, rows)).evaluate()
        asked = [item for item in evaluation.review()['items'] if item['kind'] == 'not_found']
        # MOVED BY LANE B'S B6o (D906 (2)): a labelled answer's source whose tags fail ([] here) - its card's words
        self.assertEqual([item['label'] for item in asked], [
            "Superficial veins, row 1, Reflux: the writer's words say '5 seconds', but its labels point at no word of your "
            "dictation. Nothing prints here until you answer."])
        self.assertNotIn('more than once', asked[0]['label'])

    def test_a_checkers_cell_whose_words_do_not_echo_its_labels_surface_is_no_read(self):
        """The checker's echo is read by the surface too (labels.read_check): words '.5 seconds' on the labels of
        '5 seconds.' are no read - never a read of the '5' copy (word_key read them alike)."""
        for junction, proximal in APART:
            with self.subTest(pair=(junction, proximal)):
                note = Grouped(junction, proximal)
                data = json.loads(checker_text(note.written, [(0, 'reflux', at(note.texts, 'S4', note.proximal_reflux))]))
                data['tables']['superficial']['rows'][0]['cells'][0]['words'] = note.junction_reflux
                read = labels.read_check(json.dumps(data), note.written.transcript, note.draft.template)
                self.assertEqual((read.valid, read.problem), (False, 'echo'))
        note = Grouped('5', '5.')  # the same words, a trailing mark aside: an echo
        data = json.loads(checker_text(note.written, [(0, 'reflux', at(note.texts, 'S4', note.proximal_reflux))]))
        data['tables']['superficial']['rows'][0]['cells'][0]['words'] = note.junction_reflux
        self.assertTrue(labels.read_check(json.dumps(data), note.written.transcript, note.draft.template).valid)

    def test_a_writers_fact_is_located_by_its_surface_so_a_cited_point_five_is_never_a_five(self):
        """A table note's facts (and kept copies) are located by their surface too, when their tags are not valid:
        whether a dictated fact's slot is asked decides on the exact-enough words - '.5 seconds' cited where only
        '5 seconds' was said is not found (asked), never the '5' copy."""
        texts = ('Venous duplex of the right leg for reflux.', 'The deep veins are compressible.',
                 'Junction reflux 5 seconds.', 'Reflux in the great saphenous vein.')
        rows = [[cell('vein', source(texts, 'S3', 'Junction')), cell('reflux', source(texts, 'S3', 'reflux 5 seconds.'))]]
        reasons = {}
        for cited in ('.5 seconds', '5 seconds'):
            raw = raw_of(texts, rows)
            raw['facts'] = [dict(fact, status='dictated', missing='', sources=[{'segment': 'S3', 'tags': [], 'words': cited}])
                            if fact['fact'] == 'reflux_times' else fact for fact in raw['facts']]
            evaluation = aw.Draft(case_of(f'B6l-fact {cited}', texts), raw=raw).evaluate()
            [slot] = [slot for slot in evaluation.slots if slot['fact']['key'] == 'reflux_times']
            reasons[cited] = slot['reason']
        # MOVED BY LANE B'S B6o (the lead's D906 (1)): tags [] fail - a fact is located by its valid tags alone, never by
        # surface or rank (B6l located '5 seconds' by surface): both asked, in true words
        self.assertEqual(reasons, {'.5 seconds': 'fact_labels', '5 seconds': 'fact_labels'})
        raw = raw_of(texts, rows)  # the control: a valid tag locates it, as before
        raw['facts'] = [dict(fact, status='dictated', missing='', sources=[source(texts, 'S3', '5 seconds.')])
                        if fact['fact'] == 'reflux_times' else fact for fact in raw['facts']]
        evaluation = aw.Draft(case_of('B6o-fact valid', texts), raw=raw).evaluate()
        [slot] = [slot for slot in evaluation.slots if slot['fact']['key'] == 'reflux_times']
        self.assertNotIn(slot['reason'], ('fact_not_found', 'fact_labels'))

    def test_the_alike_pairs_swapped_are_pinned_back_by_the_referee_only_the_marks_move(self):
        for junction, proximal in ALIKE:
            with self.subTest(pair=(junction, proximal)):
                note = Grouped(junction, proximal, writer='consistent')
                after = note.after(['B', 'B'])
                self.assertEqual(len(after.repinned), 2)
                self.assertEqual(check_items(after), [])
                self.assertEqual(cell_texts(after, 'reflux'), [note.junction_reflux.rstrip(checks.END_MARKS),
                                                               note.proximal_reflux.rstrip(checks.END_MARKS)])

    def test_the_cards_printed_copy_and_its_heard_copy_print_by_one_rule(self):
        """The lead's D957/D958 (one rule, many readers): a card prints what its row prints and what the second
        reading heard through the one trim. Its one path with two copies of the same words - the checker's copy the
        referee chose, which the pin cannot take (said in another segment than the cell's source names), asked
        rather than dropped: copies that differ only by their trailing mark read alike on the card, as both print
        alike in the note (before the trim: '5 seconds.' against '5 seconds,')."""
        texts = ('Venous duplex of the right leg for reflux.', 'Junction 6 millimeters 5 seconds,',
                 'Proximal thigh 4 millimeters 5 seconds.', 'Reflux in the great saphenous vein.')
        rows = [[cell('vein', source(texts, 'S2', 'Junction')), cell('diameter', source(texts, 'S2', '6 millimeters')),
                 cell('reflux', source(texts, 'S3', '5 seconds.'))],
                [cell('vein', source(texts, 'S3', 'Proximal thigh')), cell('diameter', source(texts, 'S3', '4 millimeters')),
                 cell('reflux', source(texts, 'S2', '5 seconds,'))]]
        draft = aw.Draft(case_of('r45-card-one-rule', texts), raw=raw_of(texts, rows,
                                                                          sentences={'study': 'S1', 'impression': 'S4'}))
        written = draft.evaluate()
        self.assertEqual(cell_texts(written, 'reflux'), ['5 seconds', '5 seconds'])
        heard = labels.read_check(checker_text(written, [
            (0, 'vein', at(texts, 'S2', 'Junction')), (0, 'diameter', at(texts, 'S2', '6 millimeters')),
            (0, 'reflux', at(texts, 'S2', '5 seconds,')), (1, 'vein', at(texts, 'S3', 'Proximal thigh')),
            (1, 'diameter', at(texts, 'S3', '4 millimeters')), (1, 'reflux', at(texts, 'S3', '5 seconds.'))]),
            written.transcript, draft.template)
        found = labels.disputes(written, heard)
        self.assertEqual(len(found), 2)
        after = draft.evaluate([('edit', 1, record(found, ['B', 'B']))])
        self.assertEqual(after.repinned, {}, 'the source names the other segment: no pin')
        details = [shown['detail'] for shown in after.review()['items'] if shown['kind'] == 'row']
        self.assertEqual(len(details), 2, 'each row a must-act item showing both readings')
        for detail in details:
            self.assertIn("Reflux: this row prints '5 seconds'; the second reading heard '5 seconds'.", detail)


class P2TheCheckComesFirstTests(SimpleTestCase):
    FIELD = {'op': 'field', 'field': 'patient', 'value': 'Walker Typed', 'claim': checks.TABLE_CLAIM}

    def rows_of(self, evaluation):
        return [row['id'] for row in evaluation.table_rows if row['id'] in
                {item for ids in evaluation.original_items.values() for item in ids}]

    def test_an_act_of_his_before_the_record_reads_fail_closed_every_printed_row_a_must_act_item(self):
        for junction, proximal, writer, copies in (('.5', '5', 'consistent', ['B', 'B']), ('5', '5.', 'consistent', ['B', 'B']),
                                                   ('.5', '5', 'truth', None), ('.5', '5', 'consistent', ['A', 'A'])):
            with self.subTest(pair=(junction, proximal), writer=writer, copies=copies):
                note = Grouped(junction, proximal, writer=writer)
                made = record(note.found, copies) if note.found else record([])
                after = note.draft.evaluate([('edit', 1, self.FIELD), ('edit', 2, made)])
                self.assertFalse(after.table_check_first)
                self.assertEqual(after.repinned, {})
                items = check_items(after)
                self.assertEqual({item['table_check'] for item in items}, {checks.TABLE_NOT_CHECKED})
                self.assertEqual(sorted(item['row'] for item in items), sorted(self.rows_of(after)))
                self.assertEqual(after.silent_checks, 0, 'a record that opens items is never silent')

    def test_the_same_log_with_the_record_first_applies_the_referees_answer(self):
        note = Grouped('5', '5.', writer='consistent')
        after = note.draft.evaluate([('edit', 1, record(note.found, ['B', 'B'])), ('edit', 2, self.FIELD)])
        self.assertTrue(after.table_check_first)
        self.assertEqual(len(after.repinned), 2)
        self.assertEqual(check_items(after), [])

    def test_the_checkers_copy_the_referee_chose_is_never_dropped_when_it_cannot_be_pinned(self):
        """The same words, chosen by the referee, but a copy the pin cannot take (said in another segment than the one the
        cell's source names): never a silent pass - a must-act item showing both."""
        texts = ('Venous duplex of the right leg for reflux.', 'Junction 6 millimeters 5 seconds.',
                 'Proximal thigh 4 millimeters 5 seconds.', 'Reflux in the great saphenous vein.')
        case = case_of('B6l-cannot-pin', texts)
        rows = [[cell('vein', source(texts, 'S2', 'Junction')), cell('diameter', source(texts, 'S2', '6 millimeters')),
                 cell('reflux', source(texts, 'S3', '5 seconds.'))],
                [cell('vein', source(texts, 'S3', 'Proximal thigh')), cell('diameter', source(texts, 'S3', '4 millimeters')),
                 cell('reflux', source(texts, 'S2', '5 seconds.'))]]
        draft = aw.Draft(case, raw=raw_of(texts, rows, sentences={'study': 'S1', 'impression': 'S4'}))
        written = draft.evaluate()
        heard = labels.read_check(checker_text(written, [
            (0, 'vein', at(texts, 'S2', 'Junction')), (0, 'diameter', at(texts, 'S2', '6 millimeters')),
            (0, 'reflux', at(texts, 'S2', '5 seconds.')), (1, 'vein', at(texts, 'S3', 'Proximal thigh')),
            (1, 'diameter', at(texts, 'S3', '4 millimeters')), (1, 'reflux', at(texts, 'S3', '5 seconds.'))]),
            written.transcript, draft.template)
        found = labels.disputes(written, heard)
        self.assertEqual(len(found), 2)
        after = draft.evaluate([('edit', 1, record(found, ['B', 'B']))])
        self.assertEqual(after.repinned, {}, 'the source names the other segment: no pin')
        self.assertEqual(len(check_items(after)), 2)


# --- P3: the off-by-one pairing and the two-row swap of R13-WORDS-3 ---------------------------------------------------------
VTEXTS = ('Venous duplex of the right leg for reflux.',
          'Great saphenous vein at the junction 6 millimeters, reflux 2 seconds, proximal thigh 5 millimeters, reflux 3 '
          'seconds, mid thigh 4 millimeters, no reflux.',
          'The common femoral and femoral veins are compressible with no reflux.',
          'Reflux in the great saphenous vein.')
VROWS = [('Great saphenous vein at the junction', '6 millimeters,', 'reflux 2 seconds,'),
         ('proximal thigh', '5 millimeters,', 'reflux 3 seconds,'),
         ('mid thigh', '4 millimeters,', 'no reflux.')]


def values_draft(order, names=(0, 1, 2)):
    """Each writer row ``at`` named by VROWS[names[at]], its values VROWS[order[at]]'s - every source said once, its tags
    valid."""
    rows = [[cell('vein', source(VTEXTS, 'S2', VROWS[names[k]][0])), cell('diameter', source(VTEXTS, 'S2', VROWS[order[k]][1])),
             cell('reflux', source(VTEXTS, 'S2', VROWS[order[k]][2]))] for k in range(3)]
    draft = aw.Draft(case_of(f'B6l-values {order} {names}', VTEXTS),
                     raw=raw_of(VTEXTS, rows, sentences={'study': 'S1', 'deep': 'S3', 'impression': 'S4'}))
    written = draft.evaluate()
    truth = [(k, column, at(VTEXTS, 'S2', VROWS[k][c])) for k in range(3) for c, column in enumerate(('vein', 'diameter', 'reflux'))]
    heard = labels.read_check(checker_text(written, truth), written.transcript, draft.template)
    assert heard.valid, heard.problem
    return draft, written, heard


def named_truth_referee(written, found):
    """The copy a referee reading the truth picks for each dispute, for the row AS ITS QUESTION NAMES IT (the writer row's
    printed name copy): A when the note's copy is that row's true copy of the column, B when the checker's is, else
    unsure (a row named by no true row's name: unsure)."""
    truth = {at(VTEXTS, 'S2', VROWS[k][0])[0]: {column: at(VTEXTS, 'S2', VROWS[k][c])
                                                  for c, column in enumerate(('vein', 'diameter', 'reflux'))}
             for k in range(3)}
    out = []
    for dispute in found:
        _, _, item = written.find_item(dispute['item'])
        name = next(s for s in item.sentences if s.column == 'vein')
        row = next((truth[p] for p in sorted(name.positions) if p in truth), None)
        true = row.get(dispute['column']) if row else None
        out.append('A' if true == dispute['printed'] else 'B' if true == dispute['heard'] else 'unsure')
    return out


class P3RowsAreMatchedByTheirNameCopyTests(SimpleTestCase):
    def test_r13_words_3_the_off_by_one_pairing_disputes_every_displaced_cell_and_asks_the_doctor(self):
        for order in ([1, 2, 0], [1, 0, 2]):  # the shift, and two rows swapping both values
            with self.subTest(order=order):
                draft, written, heard = values_draft(order)
                found = labels.disputes(written, heard)
                displaced = sum(order[k] != k for k in range(3)) * 2
                self.assertEqual(len(found), displaced, found)
                self.assertEqual({d['column'] for d in found}, {'diameter', 'reflux'}, 'never only the names')
                copies = named_truth_referee(written, found)
                self.assertEqual(copies, ['B'] * displaced, "the referee, asked of each cell, names the row's own copy")
                after = draft.evaluate([('edit', 1, record(found, copies))])
                rows = {item['row'] for item in check_items(after) if item['table_check'] == checks.DISPUTED}
                self.assertEqual(len(rows), sum(order[k] != k for k in range(3)), 'each displaced row asked')

    def test_the_referees_question_names_the_row_by_its_name_copy_and_asks_of_a_cell(self):
        draft, written, heard = values_draft([1, 2, 0])
        found = labels.disputes(written, heard)
        text = labels.disputes_text(written, found)
        first = text.split('\n')[1]
        self.assertIn('[ai]Great [aj]saphenous [ak]vein [al]at [am]the [an]junction', first.split(' | ')[2])
        self.assertEqual(first.split(' | ')[3], 'Diameter')

    def test_a_name_copy_no_checker_row_names_disputes_every_cell_of_its_row(self):
        draft, written, heard = values_draft([0, 1, 2])
        data = json.loads(checker_text(written, [(k, column, at(VTEXTS, 'S2', VROWS[k][c])) for k in range(3)
                                                 for c, column in enumerate(('vein', 'diameter', 'reflux'))
                                                 if (k, column) != (1, 'vein')]))
        read = labels.read_check(json.dumps(data), written.transcript, draft.template)
        self.assertTrue(read.valid, read.problem)
        found = labels.disputes(written, read)
        second = written.original_items['superficial'][1]
        self.assertEqual(sorted((d['column'], tuple(d['heard'])) for d in found if d['item'] == second),
                         [('diameter', ()), ('reflux', ()), ('vein', ())])
        self.assertEqual([d for d in found if d['item'] != second], [])

    def test_a_writers_name_matches_by_the_checkers_name_cells_alone(self):
        """A writer row's name copy that also holds words the checker gave to ANOTHER row's value (a boundary) matches
        the one checker row whose NAME cell shares its words - its own - never 'two rows' by a value cell: its values are
        compared with its own row's, and agree."""
        texts = VTEXTS
        wide = at(texts, 'S2', 'reflux 2 seconds, proximal thigh')
        rows = [[cell('vein', source(texts, 'S2', VROWS[0][0])), cell('diameter', source(texts, 'S2', VROWS[0][1]))],
                [cell('vein', {'segment': 'S2', 'tags': [tables.label(p) for p in wide],
                               'words': 'reflux 2 seconds, proximal thigh'}),
                 cell('diameter', source(texts, 'S2', VROWS[1][1])), cell('reflux', source(texts, 'S2', VROWS[1][2]))]]
        draft = aw.Draft(case_of('B6l-wide-name', texts),
                         raw=raw_of(texts, rows, sentences={'study': 'S1', 'deep': 'S3', 'impression': 'S4'}))
        written = draft.evaluate()
        truth = [(k, column, at(VTEXTS, 'S2', VROWS[k][c])) for k in range(3) for c, column in enumerate(('vein', 'diameter', 'reflux'))]
        found = labels.disputes(written, labels.read_check(checker_text(written, truth), written.transcript, draft.template))
        second = written.original_items['superficial'][1]
        self.assertEqual([(d['column'], d['heard']) for d in found if d['item'] == second],
                         [('vein', at(VTEXTS, 'S2', 'proximal thigh'))], 'its name alone: its values agree with its own row')

    def test_a_name_copy_two_checker_rows_share_disputes_every_cell_of_its_row(self):
        names = [at(VTEXTS, 'S2', 'proximal thigh'), at(VTEXTS, 'S2', 'mid thigh')]
        texts = VTEXTS
        rows = [[cell('vein', source(texts, 'S2', VROWS[0][0])), cell('diameter', source(texts, 'S2', VROWS[0][1]))],
                [cell('vein', {'segment': 'S2', 'tags': [tables.label(p) for p in range(names[0][0], names[1][-1] + 1)],
                               'words': ' '.join(tokens(texts)[p][1] for p in range(names[0][0], names[1][-1] + 1))})]]
        draft = aw.Draft(case_of('B6l-two-names', texts),
                         raw=raw_of(texts, rows, sentences={'study': 'S1', 'deep': 'S3', 'impression': 'S4'}))
        written = draft.evaluate()
        truth = [(k, column, at(VTEXTS, 'S2', VROWS[k][c])) for k in range(3) for c, column in enumerate(('vein', 'diameter', 'reflux'))]
        found = labels.disputes(written, labels.read_check(checker_text(written, truth), written.transcript, draft.template))
        second = written.original_items['superficial'][1]
        self.assertEqual([(d['column'], d['heard']) for d in found if d['item'] == second], [('vein', [])])


class P5ANotPinnedPlaceNamesItsRowTests(SimpleTestCase):
    def test_r13_view_3_rows_that_print_nothing_are_told_apart(self):
        texts = ('Venous duplex of the right leg for reflux.',
                 'Mid thigh 5 millimeters, mid thigh 5 millimeters, below knee 4 millimeters, below knee 4 millimeters.',
                 'Reflux in the great saphenous vein.')
        untagged = lambda phrase: {'segment': 'S2', 'tags': [], 'words': phrase}  # noqa: E731
        rows = [[cell('vein', untagged('mid thigh')), cell('diameter', untagged('5 millimeters,'))],
                [cell('vein', untagged('below knee')), cell('diameter', untagged('4 millimeters.'))]]
        draft = aw.Draft(case_of('B6l-r13-view-3', texts), raw=raw_of(texts, rows, sentences={'study': 'S1', 'impression': 'S3'}))
        evaluation = draft.evaluate()
        labels_ = [item['label'] for item in evaluation.review()['items'] if item['kind'] == 'not_found']
        self.assertEqual(len(labels_), 4)
        self.assertEqual(len(set(labels_)), 4, labels_)
