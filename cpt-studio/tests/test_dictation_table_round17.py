"""A SOURCE WHOSE LABELS FAIL IS ASKED, NEVER DROPPED; THE CARD TRUE OF THE CELL NOW; THE TABLE CHECK'S WAIT KEPT TO THE
TABLE CHECK (lane B's B6p: the lead's D912; refute-r17/ROUND17-RESULT.json, round 17's five LOWs). Made-up words only;
nothing is sent anywhere - the writer is tests.test_dictation_stage's FakeWriter (in process) or replay, every answer a
fixture.

- P1 (R17-WORDS-1; B6o's Left (a)): a writer's SET-ASIDE entry of a labelled table answer whose labels fail is NOT PINNED
  (it claims nothing - B6o's O1 stays) and ASKED: one must-act item naming the writer's reason and both readings, nothing
  pre-selected, its one answer keeping the note as it prints; a VALID entry whose kept copy's labels fail names that
  copy's two readings on its card. Notes without a table and untagged (note-answer@2) drafts: untouched.
- P2 (R17-WORDS-2; B6o's Left (e)): the labels card's tail is true of what the cell or sentence prints NOW - its own
  other sources' words, and words he put back himself said as his, with what his answer does to them; and when a source's
  two readings are the same words the card says WHERE they disagree, one true sentence per kind.
- P3 (R17-IDEN-1): the table check's own 409 `checking` carries an additive key (`table_check`, the sentence the page
  draws at the top while it waits); the LINE check's 409 `checking` - release 4.2's own - never does."""
from __future__ import annotations

import json

from django.test import SimpleTestCase

from dictation import models as dm
from dictation.note import checks, compose
from tests import dictation_answer_walk as aw
from tests import dictation_table_support as tables
from tests.test_dictation_table_check_exact import at, cell_texts
from tests.test_dictation_table_check_signed import SignedCase
from tests.test_dictation_table_round16 import (GROUPED, REPEAT, ROW1, ROW2, answer, both, card, cell, draft, junction,
                                                n2, proximal, signed_answer, src)

# R17-WORDS-1's two dictations (the verifier's own): an identifier said in S5, and a self-correction said in S4
ID_TEXTS = ('Venous duplex of the right leg for reflux.',
            'The common femoral and femoral veins are compressible with no reflux.',
            'Diameters, great saphenous vein at the junction 6 millimeters, proximal thigh 5 millimeters.',
            'Reflux, junction .5 seconds, proximal thigh 5 seconds.',
            'The record number is nine nine one.',
            'Reflux in the great saphenous vein.')
SC_TEXTS = ('Venous duplex of the right leg for reflux.',
            'The common femoral and femoral veins are compressible with no reflux.',
            'Diameters, great saphenous vein at the junction 6 millimeters, proximal thigh 5 millimeters.',
            'Reflux, junction 5 seconds, no, .5 seconds, proximal thigh 5 seconds.',
            'Reflux in the great saphenous vein.')
RECORD = 'The record number is nine nine one.'
# this test's own wording of the aside card (the lead's D912 P1)
ASIDE_TAIL = 'Nothing is set aside for it.'
ASIDE_DETAIL = ('Its words print wherever another part of the note prints them, and any that do not are listed under Not '
                'in the note. Change a line yourself if they should not print.')
KEEP_ASIDE = 'Keep the note as it prints'
YOURS = "Only the words you put back print here, '{yours}', and an answer here takes them out too."
REST_YOURS = ("Only its other words and the words you put back, '{yours}', print here, and an answer here takes them out "
              "too.")
REST = 'Only its other words print here until you answer.'
WHERE = {
    'other_line': 'its labels point at them in another line of your dictation than the one it names',
    'apart': 'its labels point at words you did not say together',
    'order': 'its labels name them out of the order you said them',
    'twice': 'its labels point at one word of your dictation more than once',
    'not_labels': 'some of its labels are not labels of your dictation',
    'no_line': 'it names a line your dictation does not have',
    'quote_order': 'its words are not in the order you said them',
}


def same(quoted, where):
    """This test's own wording of a same-words reading (the lead's D912 P2 (ii))."""
    return f"the writer's labels and its words name the same words, '{quoted}', but {WHERE[where]}"


def words(texts, positions):
    tokens = [token for text in texts for token in text.split()]
    return ' '.join(tokens[p] for p in positions)


def shifted(texts, segment, phrase, shift):
    """The labels of ``phrase``'s copy in ``segment`` moved by ``shift`` words, and the words they then point at."""
    positions = [p + shift for p in at(texts, segment, phrase)]
    return [tables.label(p) for p in positions], words(texts, positions)


def asides(evaluation):
    """[(id, label, detail, [(choice, label, op)])] of every aside item of the review, in its order."""
    return [(item['id'], item['label'], item['detail'], [(c['choice'], c['label'], c['op']) for c in item['choices']])
            for item in evaluation.review()['items'] if item['kind'] == 'aside']


def identifier(tags=None, printed=True):
    """R17-WORDS-1 (1): S5 cited by a VALID 'additional' sentence and set aside by the writer as an identifier - its
    labels ``tags`` (None: valid)."""
    t = ID_TEXTS
    rows = [junction(t, [cell('reflux', src(t, 'S4', '.5 seconds,'))]),
            proximal(t, [cell('reflux', src(t, 'S4', '5 seconds.'))])]
    aside = dict(src(t, 'S5', RECORD, tags=tags), why='identifier', kept_as=[])
    return answer(t, rows, sentences=[('additional', src(t, 'S5', RECORD))] if printed else (), set_aside=[aside])


def self_correction(tags=None, kept=None):
    """R17-WORDS-1 (2): row 1's Reflux VALIDLY cites the corrected-away '5 seconds,'; the writer's self-correction sets
    '5 seconds, no,' aside (its labels ``tags``; None: valid), the words kept instead '.5 seconds,' (``kept``)."""
    t = SC_TEXTS
    rows = [junction(t, [cell('reflux', src(t, 'S4', '5 seconds,'))]),
            proximal(t, [cell('reflux', src(t, 'S4', '5 seconds.'))])]
    aside = dict(src(t, 'S4', '5 seconds, no,', tags=tags), why='self_correction',
                 kept_as=[kept if kept is not None else src(t, 'S4', '.5 seconds,')])
    return answer(t, rows, set_aside=[aside])


FAILING = {'shifted +1': 1, 'shifted -1': -1, 'not labels': None}


def failing_tags(texts, segment, phrase, how):
    if how is None:
        return ['zz'] * len(phrase.split()), ''
    return shifted(texts, segment, phrase, how)


class P1TheSetAsideEntryWhoseLabelsFailIsAskedTests(SimpleTestCase):
    """R17-WORDS-1: at 83f319b3c a set-aside entry whose labels fail is dropped whole - its reason lost, and the words it
    flagged print unasked when a valid source cites them. Now it claims nothing (B6o's O1 stays: what prints is
    unchanged) and is ASKED: one must-act item naming the writer's reason and both readings, nothing pre-selected."""
    maxDiff = None

    def test_r17_words_1_the_identifier_whose_labels_fail_three_ways_is_asked_and_prints_what_it_printed(self):
        t = ID_TEXTS
        for name, how in FAILING.items():
            with self.subTest(failing=name):
                tags, pointed = failing_tags(t, 'S5', RECORD, how)
                written = draft(f'id {name}', t, identifier(tags)).evaluate()
                self.assertTrue(written.readable, written.reason)
                self.assertIn(RECORD, written.text, 'it claims nothing: the valid sentence still prints it')
                writer = written.answer['set_aside'][0]['id']
                readings = both(pointed, RECORD) if pointed else \
                    f"the writer's words say '{RECORD}', but its labels point at no word of your dictation"
                self.assertEqual(asides(written), [(
                    f'aside:{writer}', f'Identifier, set aside by the writer: {readings}. {ASIDE_TAIL}', ASIDE_DETAIL,
                    [('keep_aside', KEEP_ASIDE, {'op': 'keep_aside', 'entry': writer})])])
                self.assertFalse(written.can_sign(), 'Sign waits for his answer')
                self.assertEqual(written.review()['used_and_set_aside'], [], 'no copy located for it')
                # his one answer keeps the note as it prints: nothing printed or listed changes, only the item closes
                pressed = draft(f'id {name}', t, identifier(tags))
                acts = pressed.press([], {'op': 'keep_aside', 'entry': writer})
                after = pressed.evaluate(acts)
                self.assertEqual(after.sha256, written.sha256)
                self.assertEqual(asides(after), [])
                self.assertEqual([item['id'] for item in after.open],
                                 [item['id'] for item in written.open if item['kind'] != 'aside'])
                self.assertEqual(checks.answer_guard(written, after, 'edit', acts[-1][2]), '')

    def test_the_valid_identifier_is_used_and_set_aside_as_before(self):
        written = draft('id valid', ID_TEXTS, identifier()).evaluate()
        self.assertEqual(asides(written), [])
        self.assertEqual([(entry['words'], entry['reason_label'], [c['label'] for c in entry['choices']])
                          for entry in written.review()['used_and_set_aside']],
                         [(RECORD, 'Identifier', ["This is not the patient's identity: keep it",
                                                  'Leave out of Additional comments'])])

    def test_an_identifier_whose_labels_fail_and_no_sentence_prints_is_asked_its_words_still_listed(self):
        tags, pointed = shifted(ID_TEXTS, 'S5', RECORD, 1)
        written = draft('id not printed', ID_TEXTS, identifier(tags, printed=False)).evaluate()
        self.assertNotIn(RECORD, written.text)
        listed = [(entry['words'], entry['reason_label']) for entry in written.review()['not_in_note']]
        self.assertIn((RECORD, 'Not placed in the note'), listed, 'its words stay on the list where they were said')
        self.assertEqual([label for _, label, _, _ in asides(written)],
                         [f'Identifier, set aside by the writer: {both(pointed, RECORD)}. {ASIDE_TAIL}'],
                         'the reason is no longer lost')

    def test_r17_words_1_the_self_correction_whose_labels_fail_is_asked_naming_the_words_it_kept(self):
        t = SC_TEXTS
        for name, how in (('shifted +1', 1), ('shifted -1', -1)):
            with self.subTest(failing=name):
                tags, pointed = shifted(t, 'S4', '5 seconds, no,', how)
                written = draft(f'sc {name}', t, self_correction(tags)).evaluate()
                self.assertEqual(cell_texts(written, 'reflux'), ['5 seconds', '5 seconds'], 'what prints is unchanged')
                writer = written.answer['set_aside'][0]['id']
                self.assertEqual(asides(written), [(
                    f'aside:{writer}',
                    f"Self-correction, set aside by the writer: {both(pointed, '5 seconds, no,')}. {ASIDE_TAIL}",
                    ASIDE_DETAIL + " The words it kept instead: '.5 seconds,'.",
                    [('keep_aside', KEEP_ASIDE, {'op': 'keep_aside', 'entry': writer})])])
                self.assertFalse(written.can_sign())
        # its kept copy's labels failing too: that copy's two readings
        tags, pointed = shifted(t, 'S4', '5 seconds, no,', 1)
        kept = src(t, 'S4', '.5 seconds,', words='5 seconds,')
        written = draft('sc kept fails', t, self_correction(tags, kept)).evaluate()
        self.assertEqual([detail for _, _, detail, _ in asides(written)],
                         [ASIDE_DETAIL + ' The words it kept instead: ' + both('.5 seconds,', '5 seconds,') + '.'])

    def test_the_valid_self_correction_is_used_and_set_aside_as_before(self):
        written = draft('sc valid', SC_TEXTS, self_correction()).evaluate()
        self.assertEqual(asides(written), [])
        self.assertEqual([(entry['words'], entry['reason_label'], [c['label'] for c in entry['choices']])
                          for entry in written.review()['used_and_set_aside']],
                         [('5 seconds,', 'Self-correction', ['Keep it in the note',
                                                             'Leave it out of Superficial veins, row 1, Reflux'])])

    def test_left_a_a_valid_entrys_kept_copy_whose_labels_fail_names_both_readings_on_its_card(self):
        """B6o's Left (a): a valid self-correction whose kept copy's labels fail has no link (its entry asked with its
        own choices) - its card names that copy's two readings; a valid kept copy, nothing (the link shows its words)."""
        t = SC_TEXTS
        rows = [junction(t, [cell('reflux', src(t, 'S4', '.5 seconds,'))]),
                proximal(t, [cell('reflux', src(t, 'S4', '5 seconds.'))])]
        entry = dict(src(t, 'S4', '5 seconds, no,'), why='self_correction',
                     kept_as=[src(t, 'S4', '.5 seconds,', words='5 seconds,')])
        written = draft('kept fails', t, answer(t, rows, set_aside=[entry])).evaluate()
        writer = written.answer['set_aside'][0]['id']
        mine = {f'entry:{each.id}' for each in written.entries if each.writer_id == writer}
        self.assertEqual([item.get('kept_readings') for item in written.open if item['id'] in mine],
                         ['The words it kept instead: ' + both('.5 seconds,', '5 seconds,') + '.'])
        self.assertEqual([item['id'] for item in written.open if item.get('kept_readings') and item['id'] not in mine],
                         [], 'no other entry names it')
        self.assertEqual(asides(written), [], 'the entry itself is valid: asked by its own card')
        good = dict(entry, kept_as=[src(t, 'S4', '.5 seconds,')])
        written = draft('kept valid', t, answer(t, rows, set_aside=[good])).evaluate()
        self.assertEqual([item['id'] for item in written.open if item.get('kept_readings')], [])

    def test_controls_an_untagged_draft_and_a_note_without_a_table_open_no_aside_item(self):
        tags, _ = shifted(ID_TEXTS, 'S5', RECORD, 1)
        untagged = draft('id untagged', ID_TEXTS, tables.without_tags(identifier(tags))).evaluate()
        self.assertFalse(checks.labelled_answer(untagged.answer))
        self.assertEqual(asides(untagged), [])
        from tests import dictation_round_cases as rc
        for case in [case for case in rc.CASES.values() if tuple(case['template']) != rc.VEIN][:6]:
            with self.subTest(case=case['name']):
                made = aw.Draft(case)
                written = made.evaluate()
                self.assertFalse(written.by_eye)
                self.assertEqual(asides(written), [])
                refused = None
                try:
                    checks.validate_op(written, {'op': 'keep_aside', 'entry': 'a1'})
                except checks.OpRefused as error:
                    refused = error.code
                self.assertEqual(refused, 'shape', "an act of a table, on a note without one: release 4.2's answer")

    def test_the_answer_is_refused_unless_its_item_is_open_and_its_shape_exact(self):
        tags, _ = shifted(ID_TEXTS, 'S5', RECORD, 1)
        made = draft('id refusals', ID_TEXTS, identifier(tags))
        written = made.evaluate()
        writer = written.answer['set_aside'][0]['id']
        for op, code in (({'op': 'keep_aside', 'entry': 'nobody'}, 'missing'),
                         ({'op': 'keep_aside', 'entry': writer, 'extra': 1}, 'shape'),
                         ({'op': 'keep_aside'}, 'shape')):
            with self.subTest(op=op):
                with self.assertRaises(checks.OpRefused) as refused:
                    checks.validate_op(written, op)
                self.assertEqual(refused.exception.code, code)
        self.assertEqual([item['id'] for item in written.open if item['kind'] == 'aside'], [f'aside:{writer}'])
        acts = made.press([], {'op': 'keep_aside', 'entry': writer})
        with self.assertRaises(checks.OpRefused) as refused:
            checks.validate_op(made.evaluate(acts), {'op': 'keep_aside', 'entry': writer})
        self.assertEqual(refused.exception.code, 'missing', 'answered once: its item is no longer open')

    def test_a_stored_answer_naming_an_entry_that_is_not_asked_reads_unreadable(self):
        """Fail-closed: a keep_aside in the act log naming an entry whose labels are valid - an act validate_op never
        takes - makes the draft unreadable ('replay'), never a silent no-op."""
        made = draft('id valid replay', ID_TEXTS, identifier())
        writer = made.evaluate().answer['set_aside'][0]['id']
        after = made.evaluate([['edit', 1, {'op': 'keep_aside', 'entry': writer, 'claim': checks.TABLE_CLAIM}]])
        self.assertEqual((after.readable, after.reason), (False, 'replay'))

    def test_the_strict_walk_judges_every_answer_of_these_drafts(self):
        """B6j's strict walk with B6m's W5 over the drafts above: every answer changes only what it names, no item closes
        unless an act names it, no dead state - the aside item's answer among them."""
        drafts = []
        for name, how in FAILING.items():
            tags, _ = failing_tags(ID_TEXTS, 'S5', RECORD, how)
            drafts.append(draft(f'walk id {name}', ID_TEXTS, identifier(tags)))
            drafts.append(draft(f'walk id {name} unprinted', ID_TEXTS, identifier(tags, printed=False)))
        for how in (1, -1):
            tags, _ = shifted(SC_TEXTS, 'S4', '5 seconds, no,', how)
            drafts.append(draft(f'walk sc {how}', SC_TEXTS, self_correction(tags)))
        for made in drafts:
            with self.subTest(draft=made.case['name']):
                result = aw.walk(made, cap=400)
                bad = {code: count for code, count in result['tally'].items()
                       if code.startswith(('W1', 'W2', 'W3', 'W4', 'W5', 'GUARD', 'DEAD', 'LABEL_AMBIGUOUS', 'UNREAD',
                                           'DRAFT_UNREADABLE', 'TRUNCATED'))}
                self.assertEqual(bad, {}, result['examples'])
                self.assertGreater(result['tally']['presses'], 0)


class P2TheCardIsTrueOfTheCellNowTests(SimpleTestCase):
    """R17-WORDS-2: the 'labels_rest' tail read whether the sentence printed ANY words, so after his Put it back into it
    the card still said "Only its other words print here" over the word he put back, and each of its answers took that
    word out unsaid. Now the tail reads what it prints from its OWN other sources, says his put-back words as his, and
    says that an answer here takes them out too."""
    maxDiff = None

    def other_findings(self, aside=False):
        g = GROUPED
        rows = [junction(g, [cell('reflux', src(g, 'S4', '.5 seconds,'))]),
                proximal(g, [cell('reflux', src(g, 'S4', '5 seconds.'))])]
        failing = src(g, 'S4', '.5', words='junction')  # its labels on '.5', its quote 'junction': they fail
        sentence = {'text': 'Reflux, junction', 'sources': [src(g, 'S4', 'Reflux,'), failing]}
        raw = answer(g, rows, set_aside=[dict(src(g, 'S4', 'Reflux,'), why='repetition', kept_as=[])] if aside else ())
        raw['sections'].append({'section': 'other', 'items': [{'sentences': [sentence]}]})
        return draft('put back' + (' aside' if aside else ''), g, raw)

    def card_of(self, evaluation):
        [label] = [label for label, _, _ in n2(evaluation) if label.startswith('Other findings')]
        return label

    def put_back(self, made, acts):
        """His Put it back of 'junction' into the card's own sentence, as the page offers it."""
        evaluation = made.evaluate(acts)
        entry = next(entry for entry in evaluation.review()['not_in_note'] if entry['words'] == 'junction')
        [offer] = entry['offers']
        return made.press(acts, {'op': 'decide', 'start': entry['start'], 'end': entry['end'], 'choice': 'put_back',
                                 'sentence': offer['sentence']}, evaluation)

    def test_r17_words_2_after_his_put_back_the_card_says_his_word_as_his_and_what_its_answers_do_to_it(self):
        made = self.other_findings()
        first = made.evaluate()
        readings = both('.5', 'junction')
        self.assertEqual(self.card_of(first), card('Other findings', readings, tail=REST), 'before: true as it was')
        acts = self.put_back(made, [])
        after = made.evaluate(acts)
        sentence = next(s for s in after.dictated() if after.sentence_text(s).startswith('Reflux'))
        self.assertEqual(after.sentence_text(sentence), 'Reflux, junction.')
        self.assertEqual(self.card_of(after), card('Other findings', readings, tail=REST_YOURS.format(yours='junction')))
        # every answer of the card takes his put-back word out - as the card now says before he answers
        item = next(item for item in after.review()['items'] if item['kind'] == 'not_found'
                    and item['label'].startswith('Other findings'))
        for choice in item['choices']:
            with self.subTest(answer=choice['label']):
                op = dict(choice['op'])
                if choice['text']:
                    op[choice['text']] = 'Reflux at the junction.'
                done = made.evaluate(made.press(acts, op, after))
                junction_at = at(GROUPED, 'S4', 'junction')[0]
                self.assertFalse(any(junction_at in s.positions for s in done.dictated()), 'it took his word out')

    def test_his_put_back_words_alone_print_after_a_used_entrys_leave_it_out(self):
        made = self.other_findings(aside=True)
        acts = self.put_back(made, [])
        evaluation = made.evaluate(acts)
        used = next(entry for entry in evaluation.review()['used_and_set_aside'] if entry['words'] == 'Reflux,')
        acts = made.press(acts, {'op': 'decide', 'start': used['start'], 'end': used['end'], 'choice': 'leave_out'},
                          evaluation)
        after = made.evaluate(acts)
        self.assertEqual(self.card_of(after), card('Other findings', both('.5', 'junction'),
                                                   tail=YOURS.format(yours='junction')))

    def test_control_leave_it_out_instead_keeps_the_tail_true_as_it_was(self):
        made = self.other_findings()
        evaluation = made.evaluate()
        entry = next(entry for entry in evaluation.review()['not_in_note'] if entry['words'] == 'junction')
        acts = made.press([], {'op': 'decide', 'start': entry['start'], 'end': entry['end'], 'choice': 'leave_out'},
                          evaluation)
        self.assertEqual(self.card_of(made.evaluate(acts)), card('Other findings', both('.5', 'junction'), tail=REST))

    def test_the_same_words_card_says_where_they_disagree_one_true_sentence_per_kind(self):
        """B6o's Left (e): when a source's two readings are the same words the card said 'X ... but its words say X' -
        true, and no difference he can see. Each kind of WHERE, probed (the neighbours too)."""
        g, r, i = GROUPED, REPEAT, ID_TEXTS
        first = at(g, 'S4', '.5 seconds,')
        cases = {
            'other line': (r, src(r, 'S4', '5 seconds.', tags=[tables.label(p) for p in at(r, 'S5', '5 seconds,')],
                                  words='5 seconds,'), ROW2, same('5 seconds,', 'other_line')),
            'apart': (g, src(g, 'S4', '.5', tags=[tables.label(first[0]), tables.label(first[0] + 2)],
                             words='.5 proximal'), ROW2, same('.5 proximal', 'apart')),
            'out of order': (g, src(g, 'S4', '.5 seconds,', tags=[tables.label(first[1]), tables.label(first[0])]),
                             ROW2, same('.5 seconds,', 'order')),
            'not labels': (g, src(g, 'S4', '.5 seconds,', tags=[tables.label(p) for p in first] + ['zz']), ROW2,
                           same('.5 seconds,', 'not_labels')),
            'no line': (g, dict(src(g, 'S4', '.5 seconds,'), segment='S9'), ROW2, same('.5 seconds,', 'no_line')),
            'quote order': (g, src(g, 'S4', '.5 seconds,', words='seconds, .5'), ROW2, same('seconds, .5', 'quote_order')),
            # the neighbours: other words keep the two readings as they are; case and a trailing mark are the same words
            'other words': (g, src(g, 'S4', '.5 seconds,', words='5 seconds,'), ROW2, both('.5 seconds,', '5 seconds,')),
            'case aside': (r, src(r, 'S4', '5 seconds.', tags=[tables.label(p) for p in at(r, 'S5', '5 seconds,')],
                                  words='5 SECONDS'), ROW2, same('5 SECONDS', 'other_line')),
        }
        twice = at(i, 'S5', 'nine')
        cases['twice'] = (i, src(i, 'S5', 'nine nine', tags=[tables.label(twice[0])] * 2), ROW2,
                          same('nine nine', 'twice'))
        for name, (texts, failing, place, readings) in cases.items():
            with self.subTest(kind=name):
                rows = [junction(texts, [cell('reflux', src(texts, 'S4', '.5 seconds,'))]),
                        proximal(texts, [cell('reflux', failing)])]
                written = draft(name, texts, answer(texts, rows)).evaluate()
                self.assertEqual([label for label, _, _ in n2(written) if label.startswith(place)],
                                 [card(place, readings)], name)

    def test_the_fact_flag_says_where_too(self):
        r = REPEAT
        rows = [junction(r, [cell('reflux', src(r, 'S4', '.5 seconds,'))]),
                proximal(r, [cell('reflux', src(r, 'S5', '5 seconds,'))])]
        raw = answer(r, rows)
        moved = src(r, 'S4', '5 seconds.', tags=[tables.label(p) for p in at(r, 'S5', '5 seconds,')], words='5 seconds,')
        raw['facts'] = [dict(fact, status='dictated', missing='', sources=[moved]) if fact['fact'] == 'reflux_times'
                        else fact for fact in raw['facts']]
        written = draft('fact where', r, raw).evaluate()
        item = next(item for item in written.review()['items'] if item['id'] == 'fact:reflux_times:')
        self.assertEqual(item['detail'], "The writer's labels and its words disagree: " + same('5 seconds,', 'other_line'))


# --- signed end to end: lane T's stage in replay, the check on lane W's run_job, the page's own clicks, Sign ------------
ID_TRUTH = [[('vein', 'S3', 'great saphenous vein at the junction'), ('diameter', 'S3', '6 millimeters,'),
             ('reflux', 'S4', '.5 seconds,')],
            [('vein', 'S3', 'proximal thigh'), ('diameter', 'S3', '5 millimeters.'), ('reflux', 'S4', '5 seconds.')]]
SC_TRUTH = [[('vein', 'S3', 'great saphenous vein at the junction'), ('diameter', 'S3', '6 millimeters,'),
             ('reflux', 'S4', '.5 seconds,')],
            [('vein', 'S3', 'proximal thigh'), ('diameter', 'S3', '5 millimeters.'), ('reflux', 'S4', '5 seconds.')]]


class SignedAside:
    """One aside signed (mixed into SignedCase): the page's own clicks - his Edit first where ``EDITS`` names a cell, then
    the aside card's answer, every other open part answered as the sign path answers it - then Sign; the signed text,
    the coded paste, the Word file and the PDF read (assertShownSignedCodedPrinted)."""
    TRUTH, EDITS = None, ()

    def checker_cells(self, evaluation):
        texts = self.SEGMENTS
        return [(number, column, at(texts, segment, phrase)) for number, row in enumerate(self.TRUTH)
                for column, segment, phrase in row]

    def next_click(self, review, buttons, chosen):
        for section, number, column, typed in self.EDITS:
            if (section, number, column) in self.edited:
                continue
            line = [line for line in review['lines'] if line['kind'] == 'row' and line['section'] == section][number - 1]
            [sentence] = next(c for c in line['cells'] if c['column'] == column)['sentences']
            self.edited.append((section, number, column))
            dataset = next(button['dataset'] for button in buttons if button['dataset'].get('action') == 'edit-sentence'
                           and button['dataset'].get('sentence') == sentence['id'])
            return dataset, typed
        answer_ = [button['dataset'] for button in buttons if button['dataset'].get('action') == 'answer']
        for item in review['items']:
            if item['kind'] == 'aside':
                self.asked.append(item['label'])
                return next(d for d in answer_ if d.get('item') == item['id'] and d.get('choice') == 'keep_aside'), None
        return super().next_click(review, buttons, chosen)

    def walk_it(self):
        self.asked, self.edited = [], []
        return self.walked()


class SignedIdentifierWhoseLabelsFailTests(SignedAside, SignedCase):
    SEGMENTS, TRUTH = ID_TEXTS, ID_TRUTH

    def writer_answer(self):
        tags, _ = shifted(ID_TEXTS, 'S5', RECORD, 1)
        return signed_answer(ID_TEXTS, identifier(tags))

    def test_its_card_is_answered_before_sign_and_the_note_signs_as_it_printed(self):
        dictation = self.walk_it()
        self.assertEqual(len(self.asked), 1, 'the aside card was asked once, before Sign')
        self.assertTrue(self.asked[0].startswith('Identifier, set aside by the writer: '))
        signature = dm.NoteSignature.objects.get(dictation=dictation)
        self.assertIn(RECORD, signature.text, 'he kept the note as it printed: the record number is his to keep')
        self.assertEqual(dm.Dictation.objects.get(pk=dictation.pk).state, dm.Dictation.SIGNED)


class SignedSelfCorrectionWhoseLabelsFailTests(SignedAside, SignedCase):
    SEGMENTS, TRUTH = SC_TEXTS, SC_TRUTH

    def writer_answer(self):
        tags, _ = shifted(SC_TEXTS, 'S4', '5 seconds, no,', 1)
        return signed_answer(SC_TEXTS, self_correction(tags))

    EDITS = (('superficial', 1, 'reflux', '.5 seconds'),)  # his Edit of row 1's Reflux, before the aside card's answer

    def test_his_edit_then_the_cards_answer_then_sign(self):
        dictation = self.walk_it()
        self.assertEqual(len(self.asked), 1)
        self.assertTrue(self.asked[0].startswith('Self-correction, set aside by the writer: '))
        rows = '\n'.join(self.signed_rows(dictation))
        self.assertIn('Vein and segment: great saphenous vein at the junction; Diameter: 6 millimeters; '
                      'Reflux: .5 seconds', rows)
        self.assertNotIn('at the junction; Diameter: 6 millimeters; Reflux: 5 seconds', rows,
                         'never the corrected-away value')


# --- P3 (R17-IDEN-1): the table check's own refusal carries its additive key; the line check's never does -------------
from tests.test_dictation_line_check_stage import LineCheckCase  # noqa: E402
from tests.test_dictation_table_recheck import RecheckCase  # noqa: E402


class P3TheTableChecksOwnRefusalTests(RecheckCase):
    def test_every_409_checking_the_table_check_makes_carries_the_sentence_the_page_draws_while_it_waits(self):
        from dictation import views_note
        dictation, draft_, check = self.written()
        sentence = checks.OTHER_MARKS[checks.TABLE_CHECKING]
        response = self.act(dictation, {'op': 'field', 'field': 'place_of_service', 'value': 'Synthetic Vein Center'})
        self.assertEqual(response.status_code, 409, response.content[:300])
        self.assertEqual(response.json(), {'error': views_note.TABLE_CHECKING_ACT,
                                           'details': {'refusal': 'checking', 'table_check': sentence}})
        payload = compose.review_payload(dm.Dictation.objects.get(pk=dictation.pk))
        response = self.client.post(f'/api/dictations/{dictation.pk}/sign',
                                    json.dumps({'shown_sha256': payload['shown_sha256']}),
                                    content_type='application/json')
        self.assertEqual(response.status_code, 409, response.content[:300])
        self.assertEqual(response.json()['details'], {'refusal': 'checking', 'table_check': sentence})
        self.assertEqual(response.json()['error'], views_note.TABLE_CHECKING)
        self.assertEqual([item['label'] for item in payload['items'] if item['kind'] == checks.TABLE_CHECKING], [sentence],
                         'the sentence is the one the drawn item says at the top')


class P3TheLineChecksRefusalIsRelease42sTests(LineCheckCase):
    def test_r17_iden_1_a_note_without_a_table_its_sign_refused_by_the_line_check_carries_no_table_key(self):
        from tests import dictation_line_check as lc
        dictation = self.chosen()
        self.asked(dictation)
        lc.run_queued(dictation)
        drawn = self.payload(dictation)
        self.assertEqual(drawn['line_check']['state'], 'done')
        self.assertFalse(compose.table_note(dictation))
        sentence = next(line for line in drawn['lines'] if line['kind'] == 'sentence')
        self.act(dictation, {'op': 'edit', 'sentence': sentence['sentences'][0]['id'], 'text': 'A colonoscopy was done.'})
        self.asked(dictation)
        self.assertEqual(self.payload(dictation)['line_check']['state'], 'checking')
        response = self.post(dictation, 'sign', {'shown_sha256': drawn['shown_sha256']})
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json(), {'error': 'The lines you chose are being checked against your dictation. '
                                                    'Wait a moment, then sign.', 'details': {'refusal': 'checking'}})
