"""D619 (the lead's decision after round 4 of Dictation's refutation; laneINT2/REVIEW-REPAIR-4.md): the line check's
must-act items, swept at lane N's own evaluation - dictation.note.checks, every act of the doctor's validated by
validate_op and stored as the note route stores it (tests.dictation_note_support.Session), each check's record built
by the check's own reader (dictation.note.linecheck.read_verdicts) as the dictation loop appends it. The routes, the
page and the loop are walked in test_dictation_line_check.py; here every act kind meets every place. Synthetic data
only; nothing is sent anywhere.

(1) A found contradiction belongs to the line - its id and exact text - never to its surroundings. Once any check finds
    a line contradicted it stays a must-act item until his Keep for that finding or Remove of the line: no edit anywhere
    (the line's own item included), no later check that agrees, no return to an earlier text clears it. Swept: every
    note act kind on the line's own item, another item and another section, each also undone where the page offers the
    undoing, each followed by a check that agrees - for a finding's line, a section's line and a gap's "Not documented."
    (LC4-1 = SIGN4-1, HIGH; LC4-3.)
(2) Every must-act item says only what is true of the note as it stands and names what it is about: a quote from the
    note that is no longer in it is said as such; two items on one line text are told apart by their finding. Swept over
    every state of (1)'s sweep, and over every released template (SIGN4-2, SIGN4-3, LC4-2)."""
from __future__ import annotations

import copy
import hashlib
import json
import types

from django.test import SimpleTestCase

from dictation import library
from dictation.note import checks
from dictation.note import linecheck
from dictation.note import schema
from tests import dictation_note_support as ns

S, src = ns.sentence, ns.src

# the test colonoscopy with two required sections nobody dictated: Impression (left out: its "Not documented." is the
# gap line under test) and Disposition (an open gap, for the gap's own acts)
TEMPLATE = copy.deepcopy(ns.COLONOSCOPY)
next(section for section in TEMPLATE['sections'] if section['key'] == 'impression')['required'] = True
TEMPLATE['sections'].insert(-1, {'key': 'disposition', 'title': 'Disposition', 'required': True, 'shape': 'paragraphs'})

TEXTS = (
    'Colonoscopy with cold snare polypectomy.',                          # S1 procedure
    'Um, screening, average risk.',                                      # S2 indication; its filler is set aside
    'In the sigmoid colon a 5 mm polyp was removed with a cold snare.',  # S3 finding 1
    'The base was clean.',                                               # S4 finding 1
    'In the rectum a small polyp was left in place.',                    # S5 finding 2
    'In the cecum the appendiceal orifice was seen.',                    # S6 finding 3
    'Moderate sedation was given by me.',                                # S7 sedation
    'Repeat colonoscopy in five years.',                                 # S8 additional comments
)
RAW = ns.answer(
    {'procedure': [[S(src('S1'))]],
     'indication': [[S(src('S2', 'screening, average risk.'))]],
     # finding 1 holds a sentence the writer could not locate (Keep as your own), and its "removed with a cold snare"
     # is printed again in Additional comments (used twice: Keep it in)
     'findings': [[S(src('S3')), S(src('S4')), S(src('S4', 'The base was flat and clean.'), text='The base was flat and clean.')],
                  [S(src('S5'))], [S(src('S6'))]],
     'sedation': [[S(src('S7')), S(src('S7', 'Sedation was given by the nurse.'), text='Sedation was given by the nurse.')]],
     'additional': [[S(src('S8')), S(src('S3', 'removed with a cold snare'))]]},
    facts=[ns.fact('indication_type', 'not_dictated'), ns.fact('sedation_time', 'not_dictated'),
           ns.fact('lesion_site', 'dictated', src('S3', 'In the sigmoid colon'), item=1),
           ns.fact('lesion_site', 'dictated', src('S5', 'In the rectum'), item=2),
           ns.fact('lesion_site', 'not_dictated', item=3),
           ns.fact('lesion_action', 'not_dictated', item=1), ns.fact('lesion_action', 'not_dictated', item=2),
           ns.fact('lesion_action', 'not_dictated', item=3)],
    set_aside=[ns.aside('S2', 'Um,')])

LINE_A_TEXT = 'What was done: not done.'  # finding 1's line, contradicted by "removed with a cold snare"
LINE_S_TEXT = 'Indication type: not applicable.'  # a section's line, contradicted by "screening, average risk"
QUOTES = {'a': 'removed with a cold snare', 's': 'screening, average risk',
          'g': 'Repeat colonoscopy in three years'}  # the gap line's: a sentence of the NOTE he typed


class Ids:
    """The ids the acts name, read from the evaluation."""

    def __init__(self, evaluation):
        sections = evaluation.sections
        (self.f1, self.f2, self.f3) = [item.id for item in sections['findings']]
        self.s3, self.s4, self.s4b = [s.id for s in sections['findings'][0].sentences]
        self.s5 = sections['findings'][1].sentences[0].id
        self.s6 = sections['findings'][2].sentences[0].id
        self.sed = sections['sedation'][0].id
        self.s7, self.s7b = [s.id for s in sections['sedation'][0].sentences]
        self.add = sections['additional'][0].id
        self.s8, self.s3dup = [s.id for s in sections['additional'][0].sentences]
        self.ind = sections['indication'][0].id
        self.s2 = sections['indication'][0].sentences[0].id
        self.s1 = sections['procedure'][0].sentences[0].id
        self.line_a, self.line_b = f'fact:lesion_action:{self.f1}', f'fact:lesion_action:{self.f2}'
        self.line_s, self.line_g = 'fact:indication_type:', 'gap:impression'


def checked(session, contradicted=None):
    """The check the dictation loop would append now: lines, context and the reader's verdicts, as linecheck's own
    functions make them; ``contradicted`` {line id: the quote the answer gives}."""
    contradicted = contradicted or {}
    evaluation = session.evaluation()
    lines = [{'id': line['id'], 'text': line['text'], 'anchor': line['anchor']} for line in evaluation.fixed_lines]
    answer = {'lines': [{'id': f'L{at}', 'contradicted': line['id'] in contradicted,
                         'quote': contradicted.get(line['id'], '')} for at, line in enumerate(lines, 1)]}
    verdicts = linecheck.read_verdicts(json.dumps(answer), lines, ns.segs(*session.texts), evaluation)
    session.edits += 1
    session.acts.append(('edit', session.edits, {'op': checks.LINE_CHECK, 'state': 'checked', 'kind': '',
                                                 'context': evaluation.line_context, 'run': '', 'job': session.edits,
                                                 'lines': verdicts}))
    return session.evaluation()


def base():
    """The draft after his four one-click lines and his typed sentence, and one check that found three lines
    contradicted (finding 1's, the section's, the gap's) and could not judge finding 2's: (session, ids)."""
    session = ns.Session(RAW, TEXTS, template=TEMPLATE)
    ids = Ids(session.evaluation())
    session.do({'op': 'fact', 'fact': 'lesion_action', 'item': ids.f1, 'answer': 'not_done'})
    session.do({'op': 'fact', 'fact': 'lesion_action', 'item': ids.f2, 'answer': 'not_done'})
    session.do({'op': 'fact', 'fact': 'indication_type', 'item': '', 'answer': 'not_applicable'})
    session.do({'op': 'gap', 'section': 'impression', 'answer': 'leave_out'})
    session.do({'op': 'edit', 'sentence': ids.s8, 'text': 'Repeat colonoscopy in three years.'})
    evaluation = checked(session, {ids.line_a: QUOTES['a'], ids.line_s: QUOTES['s'], ids.line_g: QUOTES['g'],
                                   ids.line_b: 'words in no text'})
    found = {item['line']: (item['source'], item['quote']) for item in evaluation.open if item['kind'] == 'line'}
    assert found == {ids.line_a: ('dictation', QUOTES['a']), ids.line_s: ('dictation', QUOTES['s']),
                     ids.line_g: ('note', QUOTES['g']), ids.line_b: ('', '')}, found
    return session, ids


def written(evaluation) -> list:
    return [part['text'] for section in evaluation.composition['sections'] for block in section['blocks']
            for part in block['parts'] if part['kind'] in (checks.DICTATED, checks.TYPED)]


def item_label(opened, evaluation) -> str:
    """D619 (2): the one true label of an open line entry for the note as it stands."""
    if opened['verdict'] == checks.CONTRADICTED and opened['source'] == 'note':
        words = checks.LINE_IN_NOTE if any(opened['quote'] in text for text in written(evaluation)) \
            else checks.LINE_WAS_IN_NOTE
        return words.format(quote=opened['quote'], line=opened['text'])
    if opened['verdict'] == checks.CONTRADICTED:
        return checks.LINE_CONTRADICTED.format(quote=opened['quote'], line=opened['text'])
    return checks.LINE_NOT_CHECKED.format(line=opened['text'])


class SweepMixin:
    found_quotes = None  # {line id: the latest finding's quote}

    def assertFoundOpen(self, evaluation, ids, where):
        """Every line found contradicted and in the note now is a must-act item quoting its latest finding, its label
        true of the note as it stands and naming its finding; Sign refused."""
        self.assertTrue(evaluation.readable, where)
        present = {(line['id'], line['text']) for line in evaluation.fixed_lines}
        texts = {ids.line_a: LINE_A_TEXT, ids.line_s: LINE_S_TEXT, ids.line_g: checks.NOT_DOCUMENTED}
        opened = {item['line']: item for item in evaluation.open if item['kind'] == 'line'}
        shown = {item['id']: item for item in evaluation.review()['items'] if item['kind'] == 'line'}
        for line, quote in self.found_quotes.items():
            if (line, texts[line]) not in present:
                self.assertNotIn(line, opened, f'{where}: an item for a line not in the note')
                continue
            self.assertIn(line, opened, f'{where}: the contradiction found on {line} was dropped')
            self.assertEqual((opened[line]['verdict'], opened[line]['quote']), (checks.CONTRADICTED, quote), where)
            self.assertEqual(shown[f'line:{line}']['label'], item_label(opened[line], evaluation), where)
        for line, item in opened.items():  # (2): the finding named, every label true
            self.assertEqual(shown[f'line:{line}']['label'], item_label(item, evaluation), where)
            if line.startswith('fact:lesion_action:'):
                number = next(block['number'] for section in evaluation.composition['sections']
                              for block in section['blocks'] if block['item'] == item['item'])
                self.assertEqual(shown[f'line:{line}']['detail'], f'Findings, item {number}', where)
        self.assertFalse(evaluation.can_sign(), f'{where}: signable with a contradiction found and unanswered')

    def run_case(self, name, act, undo):
        session, ids = base()
        self.found_quotes = {ids.line_a: QUOTES['a'], ids.line_s: QUOTES['s'], ids.line_g: QUOTES['g']}
        evaluation = session.evaluation()
        for op in act(ids, evaluation):
            evaluation = session.do(op)
        self.assertFoundOpen(evaluation, ids, f'{name}: after the act')
        if evaluation.line_check['state'] == 'needed':
            evaluation = checked(session)  # a later check of the note as it now stands agrees with every line
            self.assertEqual(evaluation.line_check['state'], 'done', name)
            self.assertFoundOpen(evaluation, ids, f'{name}: after a check that agrees')
        if undo is not None:
            for op in undo(ids, evaluation):
                evaluation = session.do(op)
            self.assertFoundOpen(evaluation, ids, f'{name}: undone')
            if evaluation.line_check['state'] == 'needed':
                evaluation = checked(session)
                self.assertFoundOpen(evaluation, ids, f'{name}: undone, then a check that agrees')
        return session, ids, evaluation


def _choice_op(evaluation, item_id, choice):
    item = next(item for item in evaluation.review()['items'] if item['id'] == item_id)
    return dict(next(c['op'] for c in item['choices'] if c['choice'] == choice))


def _typed_in(evaluation, item_id=None, section=None):
    """The newest sentence he typed as an answer, in the item ``item_id`` or the section ``section``."""
    items = evaluation.sections[section] if section else [evaluation.find_item(item_id)[2]]
    found = [s.id for item in items for s in item.sentences if s.origin in ('answer', 'gap')]
    return found[-1]


def _entry(evaluation, words):
    return next(entry for entry in evaluation.review()['not_in_note'] if entry['words'] == words)


def _place_op(evaluation, sentence_id):
    item = next(item for item in evaluation.review()['items'] if item['kind'] == 'used_twice')
    return dict(next(c['op'] for c in item['choices'] if c['op']['sentence'] == sentence_id))


# Every note act kind, on finding 1's own item (the finding line's), another item and another section (each place is
# also the section line's own section or the gap line's for some cases), with its undoing where the page offers one.
# (name, act kind, place, act, undo)
CASES = [
    ('edit own item', 'edit', 'own', lambda i, e: [{'op': 'edit', 'sentence': i.s4, 'text': 'The base was clean and flat.'}],
     lambda i, e: [{'op': 'edit', 'sentence': i.s4, 'text': 'The base was clean.'}]),
    ('edit another item', 'edit', 'item', lambda i, e: [{'op': 'edit', 'sentence': i.s5, 'text': 'In the rectum a polyp.'}],
     lambda i, e: [{'op': 'edit', 'sentence': i.s5, 'text': 'In the rectum a small polyp was left in place.'}]),
    ('edit another section', 'edit', 'section',
     lambda i, e: [{'op': 'edit', 'sentence': i.s7, 'text': 'Moderate sedation was given.'}],
     lambda i, e: [{'op': 'edit', 'sentence': i.s7, 'text': 'Moderate sedation was given by me.'}]),
    ('edit the section line\'s own section', 'edit', 'section',
     lambda i, e: [{'op': 'decide', 'start': _entry(e, 'Um,')['start'], 'end': _entry(e, 'Um,')['end'],
                    'choice': 'leave_out'}, {'op': 'edit', 'sentence': i.s2, 'text': 'Screening.'}],
     lambda i, e: [{'op': 'edit', 'sentence': i.s2, 'text': 'screening, average risk.'}]),
    ('edit the gap line\'s quoted sentence (the note no longer says it)', 'edit', 'section',
     lambda i, e: [{'op': 'edit', 'sentence': i.s8, 'text': 'Repeat colonoscopy in five years.'}],
     lambda i, e: [{'op': 'edit', 'sentence': i.s8, 'text': 'Repeat colonoscopy in three years.'}]),
    ('delete in its own item', 'delete', 'own', lambda i, e: [{'op': 'delete', 'sentence': i.s4}], None),
    ('delete another item', 'delete', 'item', lambda i, e: [{'op': 'delete', 'sentence': i.s6}], None),
    ('delete another section', 'delete', 'section', lambda i, e: [{'op': 'delete', 'sentence': i.s7}], None),
    ('keep as your own in its own item', 'keep_own', 'own', lambda i, e: [_choice_op(e, f'n2:{i.s4b}', 'keep_own')], None),
    ('keep as your own in another section', 'keep_own', 'section', lambda i, e: [_choice_op(e, f'n2:{i.s7b}', 'keep_own')],
     None),
    ('delete another item whole', 'delete_item', 'item', lambda i, e: [{'op': 'delete_item', 'item': i.f3}], None),
    ('delete its own item whole (the line goes with it)', 'delete_item', 'own',
     lambda i, e: [{'op': 'delete_item', 'item': i.f1}], None),
    ('delete another section\'s item whole', 'delete_item', 'section', lambda i, e: [{'op': 'delete_item', 'item': i.sed}],
     None),
    ('keep it in another section (its own item loses the words)', 'place', 'own',
     lambda i, e: [_place_op(e, i.s3dup)], None),
    ('keep it in its own item (another section loses the words)', 'place', 'section', lambda i, e: [_place_op(e, i.s3)],
     None),
    ('type it on another question of its own item', 'fact_typed', 'own',
     lambda i, e: [{'op': 'fact', 'fact': 'lesion_site', 'item': i.f1, 'answer': 'typed', 'text': 'Sigmoid, 25 cm.'}],
     lambda i, e: [{'op': 'delete', 'sentence': _typed_in(e, i.f1)}]),
    ('type it in another item', 'fact_typed', 'item',
     lambda i, e: [{'op': 'fact', 'fact': 'lesion_site', 'item': i.f3, 'answer': 'typed', 'text': 'Cecum.'}],
     lambda i, e: [{'op': 'delete', 'sentence': _typed_in(e, i.f3)}]),
    ('type it in another section', 'fact_typed', 'section',
     lambda i, e: [{'op': 'fact', 'fact': 'sedation_time', 'item': '', 'answer': 'typed', 'text': '10:02 to 10:20.'}],
     lambda i, e: [{'op': 'delete', 'sentence': _typed_in(e, section='sedation')}]),
    ('a one-click answer in its own item', 'fact_one_click', 'own',
     lambda i, e: [{'op': 'fact', 'fact': 'lesion_site', 'item': i.f1, 'answer': 'not_applicable'}], None),
    ('a one-click answer in another item', 'fact_one_click', 'item',
     lambda i, e: [{'op': 'fact', 'fact': 'lesion_action', 'item': i.f3, 'answer': 'not_done'}], None),
    ('a one-click answer in another section', 'fact_one_click', 'section',
     lambda i, e: [{'op': 'fact', 'fact': 'sedation_time', 'item': '', 'answer': 'not_done'}], None),
    ('a gap typed', 'gap', 'section', lambda i, e: [{'op': 'gap', 'section': 'disposition', 'answer': 'typed',
                                                    'text': 'Home with an escort.'}],
     lambda i, e: [{'op': 'delete', 'sentence': _typed_in(e, section='disposition')}]),
    ('a gap left out', 'gap', 'section', lambda i, e: [{'op': 'gap', 'section': 'disposition', 'answer': 'leave_out'}],
     None),
    ('a typed field edited', 'field', 'header',
     lambda i, e: [{'op': 'field', 'field': 'place_of_service', 'value': 'Another Synthetic Center'}],
     lambda i, e: [{'op': 'field', 'field': 'place_of_service', 'value': ns.ds.TYPED['place_of_service']}]),
    ('put it back (the section line\'s own section)', 'decide', 'section',
     lambda i, e: [{'op': 'decide', 'start': _entry(e, 'Um,')['start'], 'end': _entry(e, 'Um,')['end'],
                    'choice': 'put_back', 'sentence': i.s2}], None),
    ('leave it out', 'decide', 'section',
     lambda i, e: [{'op': 'decide', 'start': _entry(e, 'Um,')['start'], 'end': _entry(e, 'Um,')['end'],
                    'choice': 'leave_out'}], None),
    ('keep another line', 'line_keep', 'item', lambda i, e: [_choice_op(e, f'line:{i.line_b}', 'line_keep')], None),
    ('remove another line', 'line_remove', 'item', lambda i, e: [_choice_op(e, f'line:{i.line_b}', 'line_remove')],
     None),
]
# where each act kind can be made, as the review offers it: a gap is a section's; Keep it in, Keep as your own and a
# typed field have the places the fixture gives them; a line's own Keep or Remove is the line's answer, swept below
PLACES = {'edit': {'own', 'item', 'section'}, 'delete': {'own', 'item', 'section'}, 'keep_own': {'own', 'section'},
          'delete_item': {'own', 'item', 'section'}, 'place': {'own', 'section'},
          'fact_typed': {'own', 'item', 'section'}, 'fact_one_click': {'own', 'item', 'section'}, 'gap': {'section'},
          'field': {'header'}, 'decide': {'section'}, 'line_keep': {'item'}, 'line_remove': {'item'}}


class FoundContradictionStaysTests(SweepMixin, SimpleTestCase):
    """D619 (1), swept."""

    def test_the_sweep_names_every_act_kind_at_every_place_it_can_be_made(self):
        made = {}
        for _name, kind, place, _act, _undo in CASES:
            made.setdefault(kind, set()).add(place)
        self.assertEqual(made, PLACES)
        # every act the note route takes is in the sweep (validate_op's kinds; Keep and Remove of the line itself below)
        self.assertEqual({'edit', 'delete', 'keep_own', 'delete_item', 'place', 'fact', 'gap', 'field', 'decide',
                          checks.KEEP_LINE, checks.REMOVE_LINE},
                         {kind.split('_one')[0].split('_typed')[0] for kind in PLACES})

    def test_d622_the_note_takes_no_move(self):
        session, ids = base()
        for op in ({'op': 'move', 'sentence': ids.s3, 'item': ids.f2}, {'op': 'move', 'sentence': ids.s8, 'section': 'impression'}):
            self.assertEqual(session.refused(op), 'shape')

    def test_every_act_anywhere_then_a_check_that_agrees_then_its_undoing_leaves_every_found_contradiction_open(self):
        for name, _kind, _place, act, undo in CASES:
            with self.subTest(case=name):
                self.run_case(name, act, undo)

    def test_lc41_shape1_type_it_in_its_own_item_then_delete_back_to_the_text_an_earlier_check_agreed_with(self):
        session = ns.Session(RAW, TEXTS, template=TEMPLATE)
        ids = Ids(session.evaluation())
        session.do({'op': 'fact', 'fact': 'lesion_action', 'item': ids.f1, 'answer': 'not_done'})
        first = checked(session)  # C1: the reader missed it
        self.assertFalse([item for item in first.open if item['kind'] == 'line'])
        session.do({'op': 'fact', 'fact': 'lesion_site', 'item': ids.f1, 'answer': 'typed', 'text': 'Sigmoid, 25 cm.'})
        second = checked(session, {ids.line_a: QUOTES['a']})  # C2: found it
        self.assertEqual([item['line'] for item in second.open if item['kind'] == 'line'], [ids.line_a])
        back = session.do({'op': 'delete', 'sentence': _typed_in(second, ids.f1)})
        self.assertEqual(back.line_context, first.line_context, 'the text is C1\'s again, the line where C1 judged it')
        self.assertEqual(back.line_check['state'], 'done', 'C1 is current for Sign again (id, text and place)')
        self.found_quotes = {ids.line_a: QUOTES['a']}
        self.assertFoundOpen(back, ids, 'back to the text C1 agreed with')

    def test_sign41_shape1_an_edit_of_its_own_item_undone_to_the_text_an_earlier_check_agreed_with(self):
        session = ns.Session(RAW, TEXTS, template=TEMPLATE)
        ids = Ids(session.evaluation())
        session.do({'op': 'fact', 'fact': 'lesion_action', 'item': ids.f1, 'answer': 'not_done'})
        session.do({'op': 'edit', 'sentence': ids.s4, 'text': 'The base was clean, to a stable rim.'})
        first = checked(session)
        session.do({'op': 'edit', 'sentence': ids.s4, 'text': 'The base was flat, to a stable rim.'})
        checked(session, {ids.line_a: QUOTES['a']})
        back = session.do({'op': 'edit', 'sentence': ids.s4, 'text': 'The base was clean, to a stable rim.'})
        self.assertEqual((back.line_context, back.line_check['state']), (first.line_context, 'done'))
        self.found_quotes = {ids.line_a: QUOTES['a']}
        self.assertFoundOpen(back, ids, 'his edit undone')

    def test_lc41_shape2_any_change_in_its_own_item_right_after_the_finding_leaves_it_open(self):
        session = ns.Session(RAW, TEXTS, template=TEMPLATE)
        ids = Ids(session.evaluation())
        session.do({'op': 'fact', 'fact': 'lesion_action', 'item': ids.f1, 'answer': 'not_done'})
        checked(session, {ids.line_a: QUOTES['a']})
        after = session.do({'op': 'edit', 'sentence': ids.s3,
                            'text': 'In the sigmoid colon a 5 mm flat polyp was removed with a cold snare.'})
        self.assertEqual(after.line_check['state'], 'needed')
        self.found_quotes = {ids.line_a: QUOTES['a']}
        self.assertFoundOpen(after, ids, 'right after the edit')
        self.assertFoundOpen(checked(session), ids, 'and after a check of the new text that agrees')

    def test_his_keep_on_the_latest_finding_answers_it_and_only_it_and_a_newer_finding_asks_again(self):
        session, ids = base()
        evaluation = session.evaluation()
        evaluation = session.do(_choice_op(evaluation, f'line:{ids.line_a}', checks.KEEP_LINE))
        lines = {item['line'] for item in evaluation.open if item['kind'] == 'line'}
        self.assertEqual(lines, {ids.line_s, ids.line_g, ids.line_b})
        session.do({'op': 'edit', 'sentence': ids.s5, 'text': 'In the rectum a polyp.'})
        evaluation = checked(session, {ids.line_a: 'a 5 mm polyp was removed'})  # a newer finding, its own quote
        newer = next(item for item in evaluation.open if item['kind'] == 'line' and item['line'] == ids.line_a)
        self.assertEqual(newer['quote'], 'a 5 mm polyp was removed', 'a newer finding needs his Keep again')
        evaluation = session.do(_choice_op(evaluation, f'line:{ids.line_a}', checks.KEEP_LINE))
        self.assertNotIn(ids.line_a, {item['line'] for item in evaluation.open if item['kind'] == 'line'})

    def test_remove_takes_the_line_out_and_the_same_line_chosen_again_meets_its_finding_wherever_it_stands(self):
        session, ids = base()
        evaluation = session.do(_choice_op(session.evaluation(), f'line:{ids.line_a}', checks.REMOVE_LINE))
        self.assertNotIn(ids.line_a, {line['id'] for line in evaluation.fixed_lines})
        self.assertNotIn(LINE_A_TEXT, [part['text'] for section in evaluation.composition['sections']
                                       for block in section['blocks'] for part in block['parts']
                                       if block['item'] == ids.f1])
        session.do({'op': 'edit', 'sentence': ids.s4, 'text': 'The base was clean and flat.'})  # surroundings changed
        evaluation = session.do({'op': 'fact', 'fact': 'lesion_action', 'item': ids.f1, 'answer': 'not_done'})
        self.found_quotes = {ids.line_a: QUOTES['a']}
        self.assertFoundOpen(evaluation, ids, 'the same line chosen again, its item changed')


class MustActItemsTellTheTruthTests(SweepMixin, SimpleTestCase):
    """D619 (2), swept: every state of (1)'s sweep is held to it by assertFoundOpen; here its own shapes."""

    def test_sign42_a_quote_of_the_note_no_longer_in_it_is_said_as_such_and_still_asks_keep_or_remove(self):
        session, ids = base()
        evaluation = session.do({'op': 'edit', 'sentence': ids.s8, 'text': 'Repeat colonoscopy in five years.'})
        item = next(item for item in evaluation.review()['items'] if item['id'] == f'line:{ids.line_g}')
        self.assertEqual(item['label'], "Your note said: 'Repeat colonoscopy in three years'. It no longer does. "
                                        "This line says: 'Not documented.'.")
        self.assertEqual([choice['choice'] for choice in item['choices']], [checks.KEEP_LINE, checks.REMOVE_LINE])
        evaluation = session.do({'op': 'edit', 'sentence': ids.s8, 'text': 'Repeat colonoscopy in three years.'})
        item = next(item for item in evaluation.review()['items'] if item['id'] == f'line:{ids.line_g}')
        self.assertEqual(item['label'], "Your note says: 'Repeat colonoscopy in three years'. "
                                        "This line says: 'Not documented.'.")

    def test_sign43_two_items_on_one_line_text_are_told_apart_by_their_finding(self):
        session = ns.Session(RAW, TEXTS, template=TEMPLATE)
        ids = Ids(session.evaluation())
        session.do({'op': 'fact', 'fact': 'lesion_action', 'item': ids.f2, 'answer': 'not_done'})
        session.do({'op': 'fact', 'fact': 'lesion_action', 'item': ids.f1, 'answer': 'not_done'})
        evaluation = checked(session, {ids.line_a: 'words in no text', ids.line_b: 'nor these'})  # neither judged
        items = [item for item in evaluation.review()['items'] if item['kind'] == 'line']
        self.assertEqual([(item['label'], item['detail']) for item in items],
                         [(checks.LINE_NOT_CHECKED.format(line=LINE_A_TEXT), 'Findings, item 1'),
                          (checks.LINE_NOT_CHECKED.format(line=LINE_A_TEXT), 'Findings, item 2')])

    def test_every_released_template_names_every_findings_line_by_its_finding_and_no_section_holds_one_text_twice(self):
        released = library.read_ledger()
        self.assertGreater(len(released), 50)
        for key in sorted(released):
            template_id, _, version = key.rpartition('@')
            template = library.load(template_id, int(version))
            shapes = {section.key: section.shape for section in template.sections}
            with self.subTest(template=key):
                for fact in template.facts:
                    if fact.scope == 'finding':  # its lines stand under numbered items: "Findings, item 2"
                        self.assertEqual(shapes[fact.section], 'numbered', fact.key)
                labels = [(fact.section, fact.label) for fact in template.facts if fact.label and fact.scope == 'note']
                self.assertEqual(len(labels), len(set(labels)), 'two section lines of one text in one section')


class LinesTakenOutAskNoNewCheckTests(SimpleTestCase):
    """LC4-3 (round 4): Remove of a section's line changes the lines, never the text they are checked against."""

    def test_remove_of_a_sections_line_or_a_gaps_leaves_the_other_lines_checked(self):
        for line in ('fact:indication_type:', 'gap:impression'):
            with self.subTest(line=line):
                session, ids = base()
                evaluation = session.do(_choice_op(session.evaluation(), f'line:{line}', checks.REMOVE_LINE))
                self.assertEqual(evaluation.line_check['state'], 'done', 'no line added or changed, no sentence edited')


class AttackRepairsTests(SweepMixin, SimpleTestCase):
    """Repair 4's own attack on lane N (laneINT2/REVIEW-REPAIR-4.md section 4), each lens probe turned around."""

    def not_checked(self, session):
        """A check that could not be made or read, appended as the loop appends it: every line not checked."""
        evaluation = session.evaluation()
        lines = [{'id': line['id'], 'text': line['text'], 'anchor': line['anchor']} for line in evaluation.fixed_lines]
        session.edits += 1
        session.acts.append(('edit', session.edits, {'op': checks.LINE_CHECK, 'state': 'not_checked', 'kind': 'failed',
                                                     'context': evaluation.line_context, 'run': '', 'job': session.edits,
                                                     'lines': linecheck._not_checked(lines)}))
        return session.evaluation()

    def test_lca1_a_keep_of_an_older_finding_never_answers_a_later_check_that_could_not_judge_the_line(self):
        for shape in ('the latest check quoted inexactly', 'the latest check could not be made'):
            with self.subTest(shape=shape):
                session, ids = base()
                session.do(_choice_op(session.evaluation(), f'line:{ids.line_a}', checks.KEEP_LINE))  # his Keep on C1
                session.do({'op': 'edit', 'sentence': ids.s4, 'text': 'The base was clean and flat.'})  # its own item
                evaluation = checked(session, {ids.line_a: 'words in no text'}) if shape.endswith('inexactly') \
                    else self.not_checked(session)
                latest = max(edit for kind, edit, *_ in session.acts if kind == 'edit')
                item = next((item for item in evaluation.open if item['kind'] == 'line' and item['line'] == ids.line_a), None)
                self.assertIsNotNone(item, 'the latest check could not judge the line: it is his to confirm again')
                self.assertEqual((item['verdict'], item['check']), (checks.UNCHECKED, latest))
                session.do(_choice_op(evaluation, f'line:{ids.line_a}', checks.KEEP_LINE))
                self.assertNotIn(ids.line_a, {item['line'] for item in session.evaluation().open if item['kind'] == 'line'})

    def test_lca3_a_note_quote_across_two_sentences_printed_on_one_line_is_still_in_the_note(self):
        session, ids = base()
        session.do({'op': 'edit', 'sentence': ids.s8, 'text': 'Repeat colonoscopy in'})
        evaluation = session.do({'op': 'edit', 'sentence': ids.s3dup, 'text': 'three years.'})
        item = next(item for item in evaluation.review()['items'] if item['id'] == f'line:{ids.line_g}')
        self.assertEqual(item['label'], "Your note says: 'Repeat colonoscopy in three years'. This line says: 'Not documented.'.")

    def test_lca4_an_edit_that_changes_no_word_asks_for_no_second_check(self):
        session, ids = base()
        evaluation = session.evaluation()
        same = evaluation.sentence_text(evaluation.find_sentence(ids.s5)[2])
        after = session.do({'op': 'edit', 'sentence': ids.s5, 'text': same})
        self.assertEqual((after.line_context, after.line_check['state']), (evaluation.line_context, 'done'))


class OneReaderOfInTheNoteTests(SimpleTestCase):
    """R5-LC-2 of round 5 (D627): ONE reader of "in the note" - each item's line as the Note document prints it
    (checks.printed_lines) - for both the check's acceptance of a quote (linecheck.read_verdicts) and its item's label
    (quote_in_note): a quote copied exactly from one printed line is a contradiction from the note, never "could not be
    checked", and one printed text is judged the same however his edits made its sentences. Fails first on 1f463b05
    (laneINT2/repair5/ff)."""

    def chosen(self):
        session = ns.Session(RAW, TEXTS, template=TEMPLATE)
        ids = Ids(session.evaluation())
        session.do({'op': 'fact', 'fact': 'lesion_action', 'item': ids.f1, 'answer': 'not_done'})
        return session, ids

    def recorded(self, session, line):
        verdict = next(verdict for verdict in session.acts[-1][2]['lines'] if verdict['id'] == line)
        return verdict['verdict'], verdict['quote'], verdict['source']

    def test_r5lc2_a_quote_across_two_dictated_sentences_of_one_printed_line_is_a_contradiction_from_the_note(self):
        session, ids = self.chosen()
        quote = 'with a cold snare. The base was clean'  # S3's end and S4: two sentences, one printed line, no segment
        evaluation = checked(session, {ids.line_a: quote})
        self.assertEqual(self.recorded(session, ids.line_a), (checks.CONTRADICTED, quote, 'note'))
        item = next(item for item in evaluation.review()['items'] if item['id'] == f'line:{ids.line_a}')
        self.assertEqual(item['label'], f"Your note says: '{quote}'. This line says: '{LINE_A_TEXT}'.")

    def test_r5lc2_one_printed_text_is_judged_the_same_however_his_edits_made_its_sentences(self):
        quote = 'polyp was removed with a hot snare'  # his typed words: in the note only
        split, whole = self.chosen(), self.chosen()
        (session, ids) = split
        session.do({'op': 'edit', 'sentence': ids.s3, 'text': 'In the sigmoid colon a 5 mm polyp was removed with'})
        session.do({'op': 'edit', 'sentence': ids.s4, 'text': 'a hot snare.'})
        (session, ids) = whole
        session.do({'op': 'edit', 'sentence': ids.s3, 'text': 'In the sigmoid colon a 5 mm polyp was removed with a hot snare.'})
        session.do({'op': 'delete', 'sentence': ids.s4})
        sent = []
        for session, ids in (split, whole):
            evaluation = session.evaluation()
            lines = [{'id': line['id'], 'text': line['text'], 'anchor': line['anchor']} for line in evaluation.fixed_lines]
            sent.append(linecheck.note_text(evaluation, lines))
        self.assertEqual(sent[0], sent[1], 'the reader is sent one and the same note')
        for session, ids in (split, whole):
            checked(session, {ids.line_a: quote})
            self.assertEqual(self.recorded(session, ids.line_a), (checks.CONTRADICTED, quote, 'note'))


class ItemNumberIsNotWordsOfTheNoteTests(SimpleTestCase):
    """R5R-REG-1 of the re-check (D635): an item's number is not words of the note - the Note document prints it, and an
    ordinary act elsewhere renumbers it - so a quote that began with it is recorded without it, and its label stays true
    after the renumbering ("Your note says", never "It no longer does" of words the note still prints). Fails first on
    0a53f361 (laneINT2/merge-main/ff)."""
    TEXTS = ('Colonoscopy with cold snare polypectomy.', 'Screening, average risk.',
             'In the rectum a small polyp was left in place.',
             'In the sigmoid colon a 5 mm polyp was removed with a cold snare.', 'Moderate sedation was given by me.',
             'Repeat colonoscopy in five years.')
    RAW = ns.answer(
        {'procedure': [[S(src('S1'))]], 'indication': [[S(src('S2'))]], 'findings': [[S(src('S3'))], [S(src('S4'))]],
         'sedation': [[S(src('S5'))]], 'additional': [[S(src('S6'))]]},
        facts=[ns.fact('indication_type', 'not_dictated'), ns.fact('sedation_time', 'not_dictated'),
               ns.fact('lesion_site', 'dictated', src('S3', 'In the rectum'), item=1),
               ns.fact('lesion_site', 'dictated', src('S4', 'In the sigmoid colon'), item=2),
               ns.fact('lesion_action', 'not_dictated', item=1), ns.fact('lesion_action', 'not_dictated', item=2)])

    def test_r5rreg1_a_quote_with_its_items_number_is_recorded_without_it_and_stays_true_once_the_item_is_renumbered(self):
        session = ns.Session(self.RAW, self.TEXTS, template=ns.COLONOSCOPY)
        findings = session.evaluation().sections['findings']
        first, second = findings[0].sentences[0].id, findings[1].sentences[0].id
        session.do({'op': 'fact', 'fact': 'lesion_action', 'item': findings[1].id, 'answer': 'not_done'})
        typed = 'In the sigmoid colon a 5 mm polyp was removed with a hot snare.'
        session.do({'op': 'edit', 'sentence': second, 'text': typed})  # his words: in the note only
        line = f'fact:lesion_action:{findings[1].id}'
        checked(session, {line: f'2. {typed}'})  # the Note document's line copied whole, its number included
        verdict = next(verdict for verdict in session.acts[-1][2]['lines'] if verdict['id'] == line)
        self.assertEqual((verdict['verdict'], verdict['quote'], verdict['source']), (checks.CONTRADICTED, typed, 'note'))
        evaluation = session.do({'op': 'delete', 'sentence': first})  # finding 1 goes: finding 2 is item 1 now
        self.assertIn(f'1. {typed}', [checks.printed_block(block) for section in evaluation.composition['sections']
                                      for block in section['blocks']], 'renumbered, word for word')
        item = next(item for item in evaluation.review()['items'] if item['id'] == f'line:{line}')
        self.assertEqual(item['label'], f"Your note says: '{typed}'. This line says: '{LINE_A_TEXT}'.")


# --- a check of a note without a table row is release 4.2's, byte for byte (lane B's B1; BUILD-PLAN 3.6, T6) ----------
# The line check's request (linecheck.for_check) for every replayed draft after its doctor's answers - answered() of
# tests/test_dictation_checks.py: each list entry Leave it out, each word used twice kept in its first sentence, each
# question its first one-click answer, each gap Not documented, 84 fixed lines over 27 drafts (the letter holds none):
# the sha256 of the request, and of the canonical JSON of [the lines it asks about, the note's line context] - measured
# on release 4.2's code (the branch base's dictation/ tree put in place, logs/s4/probe-pins-base.log; the head's equal,
# logs/s4/probe-pins-head.log) before any row reached the check. A failure here is the alarm working, never a reason to
# re-pin.
CHECK_REQUEST_PINS = {
    'bariatric.endoscopic_sleeve': ('6c4211e4c63f713b5d7451ec8bcdaf291ebdb3dbb7e7155b56d60f2e1f9a5d86',
                                    '447f195c2a7211e64551a352b9c2ee25bdc4620021d19b34becab7a69c156d74'),
    'bariatric.follow_up': ('6e9d2a2a9e1b43e0ee4de0cf7790ab7511102a7c7933bc19a64c328a1bbac156',
                            'b170ed87fbc1061a29c0d7bc53bdb4da02996c0dbcf20aeaf575743465986535'),
    'bariatric.gastric_bypass': ('6591aaf3db1c37f86c7fb46031b8bb0f7d7f000618b647c7893a8a751a97e213',
                                 '81202b2789f3dbe1b19e0e837977370f7a75e6e8f6df07423deaf9fd004c8ee1'),
    'bariatric.sleeve_gastrectomy': ('56f8831c7ad9d66da4e8c180fcc42340be269ce3b566fd9ae6704a82462266ad',
                                     '1268a3bcca0cd4f6172cde6e798ea153081973a8e1c5f9e8d6575caa77acc7d7'),
    'bariatric.weight_management': ('cd4471e75fb9cbbb8640d352ab68940e1c37e986f929c94eb488a1adb44bfbf9',
                                    '2c17b06f55f134462b200fcc498c1c3a1b3c65f499eb066a4a697f117d42a091'),
    'colonoscopy': ('7cce7ebd4438c7ca2e9d7f381ef6d35d58746e097fd70e84fb7c14528d3925f4',
                    'd662d20bc3c693f8eb1cdbdc400e4f188b0842b7b93caf24ba51b298e8193799'),
    'general.consultation': ('ae489d9d03b056a01e4e5f02ad14c5ceff6f9a56aad8eaf865da49fd0e677054',
                             '6ee2a976112513e5e041980d23e8bb72205e6b2902d2ccf1f4edd044d1f56f40'),
    'general.follow_up': ('937a157ac1fbefd71e825a813b7626b4c2023ae496c78de104280833486822fb',
                          'b2bee1c2664a7a5a0205f69a92e191512897df7e81d0887a4fcb622b9850d9da'),
    'general.letter': None,
    'general.postoperative': ('42fcf85f80a544154e9af22bb5f67adac2074b71bf9c875cd570e86bcd0318d4',
                              '055c2f92653c901749c844a9dc117e8c006e9ea87e2141e8d9aa9adf04c643cf'),
    'general.procedure': ('0599e55dd86f1b7f9dcedba09e09bd4b6d8d19f009d8ae1170ffda85aefd1d7d',
                          '64bb55065507ad1d24a7738f2337be55a35a96abb6e13be97917c5fded7c4e22'),
    'misfit': ('d1a1fe55441ecb8a384ec6fafd088f88850862c6af5419c6f9d98b309a7f74fd',
               'ca4c4d0e2dff8f5345a3ba2c5a175666feeff6f73a78d613df0816b2a136998d'),
    'neuro.acdf': ('648d318b7ecbf0df78b6b81b239565a95840f4b4b353544f1b071d958d9e8239',
                   '2a097c51d01c78d11daeaedb3d5fef86207854a3cd1fffdfb2ec04a4233aa7f0'),
    'neuro.cranial': ('974dbfa8683f7c891de5d447e7b74ee49754ed1f9cbb1e7b93ce24508c36d225',
                      '915a59da538cee87acb10bfb56ee6029e6807baa6e37dfff12588be861cbaedc'),
    'neuro.lumbar_spine': ('18aaebd0480102e6af6c1e28bb8e20caf288fded4990c7dcdd91809395c2ff69',
                           '2c4ac0c86c788edf184c02b11d5413f49fb6afb52adb494a6cde8a66c6193ebc'),
    'neuro.office_visit': ('21b6c2573c4d4afca062694efe33186f58a948be1343a167be5696ea17962cc2',
                           '93cff1378034a9ff60e582852d77780da628a15ce26bd5f0710e95de293b1e27'),
    'ortho.arthroplasty': ('9fc5aff98966644f9739adf012fb358f1a7a8490467c68e54149ec9c41d813b4',
                           '4c09cfc446b4b0b2e20e07d89b16534e7ed4cb96308d8b6220c4b92c3e08102c'),
    'ortho.arthroscopy': ('34ca955bd4e54a7f353d92ada9392b9cc05dd2e09a46fbdec016967f1b8610de',
                          '5c798d288979e47b63894230243ae0152fa13c5d1ebc458a101a024faad9ac67'),
    'ortho.fracture_fixation': ('c19b23e67c565079138cf778f92921c98631e0d0ff1aadbe603db875d99c9600',
                                'fb7d868d1314f245903be4857d75af51228cb40737df68c1b4a75da11a7448de'),
    'ortho.joint_injection': ('f06400fca78ab09b08528ba81722fc23e2b681090e2d609268ad7a1f53b4aa37',
                              '5b677f7e90177f38621c17a90e04e3b1f4f0ba19b9b9a409f633a5015788f693'),
    'ortho.office_visit': ('7c9e2a05a0d3ac8c74b046275783c0b8a984701f2cd78d0d368e97fa8185ba88',
                           '2da1e5c3e759066e0ae950751b6206de4b9fa8ccd82322363511147ae455275c'),
    'upper_endoscopy': ('0924438022368894738ad7f3e86bf6c6fbcb1943fec0c97307e9e7c96c124d9b',
                        '5bf461762655164da4b5b6d35ec9a17fe5ec0a0e1cb13d9c5a2caf61f8c665ff'),
    'vein.consultation': ('14e035974b1cc781892b051958fea7f83bf21b40520c3df5b857df30629f5f2b',
                          '2116354640462dc495413c57095e9dafdbaa68c85a553142dab32834749cf977'),
    'vein.duplex': ('4d934ad296b7b592e30ad642a006fe125ee471c4d94f1edc0ecb4654937c1ddb',
                    'e213b43afed4e4fda0d743002f70ce636840252e2f049e5168d920608453cd06'),
    'vein.nonthermal_ablation': ('a4a1df79055d2490dad996e88e79cff144df88bfe09c6e218e47a29bdedc0719',
                                 '1c4574e8ae895c7a9608d273fbfba2b3176f71ae9b04e2854b1054b4df19737e'),
    'vein.phlebectomy': ('0067f0540ce34490595a24a6ef196478267f5fab93b74a12c4e6b96d60668a36',
                         '1b31c1daa27cf58fa35613c7d79c946c9639e44cd846596ce0097f20fa96d974'),
    'vein.sclerotherapy': ('bbd0ddcb03668d5f569e84a21b7817fde47db3ab23de9d6e5b438494970320a1',
                           '26e985c922aee1112897fd39c50712516c885adee3f0cfab8084f7064285cbc1'),
    'vein.thermal_ablation': ('984be7fcd3a8d1822771a932287119cb2b898d60f2496af49878b37dc4ae73a5',
                              '325e252372c29fe50bdcd972d1fbd5057c8401a82dae6c08bf2d2ed00312e926'),
}


class NoRowCheckIsFourTwosTests(SimpleTestCase):
    maxDiff = None

    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)

    def test_every_replayed_drafts_check_without_a_table_row_is_4_2s_byte_for_byte(self):
        from tests.test_dictation_checks import FixedSession, answered, fixed_answers
        measured, lines = {}, 0
        for name, fixed in fixed_answers():
            session = FixedSession(fixed)
            evaluation = answered(session)
            self.assertTrue(evaluation.readable, (name, evaluation.reason))
            if not evaluation.fixed_lines:
                self.assertEqual(evaluation.line_check['state'], 'none', name)
                measured[name] = None
                continue
            loaded = types.SimpleNamespace(evaluation=evaluation, draft=types.SimpleNamespace(
                template_id=session.template.id, template_version=session.template.version,
                template_sha256=session.template.sha256))
            made = linecheck.for_check(loaded, types.SimpleNamespace(segments=ns.segs(*session.texts)))
            request, asked, context = made[0], made[1], made[-1]
            lines += len(asked)
            measured[name] = (request.sha256,
                              hashlib.sha256(schema.canonical_json([asked, context])).hexdigest())
        self.assertEqual(lines, 84)
        self.assertEqual(measured, CHECK_REQUEST_PINS)
