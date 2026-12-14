"""EVERY ANSWER CHANGES ONLY WHAT ITS LABEL NAMES - the strict walk over the rounds' counterexamples and the enumerated
patterns (lane B's B6j: the lead's D885 (3) one Leave it out naming every place, (4) the answer guard, (5) the strict walk;
the owner's Fable answer D884: "applying every answer on every card changes only what that card names").

It replaces B6c's 'holding' property (tests/test_dictation_tables_by_eye.py's by_eye_presses: a used entry's Leave it out
was allowed to change any sentence holding its words) with tests/dictation_answer_walk.py's STRICT judge: the places an
answer may change are the ones its LABEL TEXT names, read by the walk's own rendering of each place's name - never the
code's own choice labels, used places or holds. And it tightens tests/test_dictation_note_answer_names_its_place.py's
'the section title appears in the label' to 'the place is named'.

- THE WALK, over every fixed case (tests/dictation_round_cases.py: 109) and the enumerated patterns: W1 an answer changes
  only what it names; W2 a used entry's Leave it out leaves its words in none of the places it named; W3 no offered answer
  refused but by the hold rule; W4 no dead state; LABEL_AMBIGUOUS none; truncation only where named below; W5 (lane B's
  B6m, the lead's D896 Q1) no item disappears unless the press names it - its own card - or its subject left the note;
  and (D885 (4)) the note route's answer guard refuses none of the presses (GUARD).
- THE NEVER-EVENTS: R12-VIEW-1 (an order of the answers ends with the patient's identity out of the note body - three
  ends, as B6h and release 4.2 had); nfn_two (one Leave it out takes every printed copy out); R12-VIEW-2 (no quote equals
  or ends another alike choice's sentence).
Made-up words only; nothing is sent anywhere."""
from __future__ import annotations

import json

from django.test import SimpleTestCase

from dictation.note import checks
from tests import dictation_answer_walk as aw
from tests import dictation_round_cases as rc
from tests import dictation_table_patterns as patterns

# the states each fixed case's walk may reach in CI (every decision in every order, each free act pressed in every state
# reached); a case that reaches the cap is TRUNCATED and must be named here with the count it had - none is, today
CAP = 500
TRUNCATED_AT_CAP = {}
STRICT = ('W1', 'W2', 'W5', 'DEAD', 'DEAD_ITEM', 'LABEL_AMBIGUOUS', 'UNREAD', 'DRAFT_UNREADABLE')


def failures(result):
    tally = result['tally']
    out = {code: count for code, count in tally.items() if code in STRICT or code.startswith(('W3:', 'GUARD:'))}
    return out


class TheStrictWalkOverTheFixedCasesTests(SimpleTestCase):
    maxDiff = None

    def test_every_answer_of_every_fixed_case_changes_only_what_its_label_names(self):
        bad, truncated, states, presses = {}, {}, 0, 0
        for name, case in rc.CASES.items():
            result = aw.walk(aw.Draft(case), cap=CAP)
            found = failures(result)
            if found:
                bad[name] = (found, {code: result['examples'].get(code) for code in found})
            if result['tally']['TRUNCATED']:
                truncated[name] = result['tally']['states']
            states += result['tally']['states']
            presses += result['tally']['presses']
        self.assertEqual(bad, {})
        self.assertEqual(truncated, TRUNCATED_AT_CAP)
        self.assertGreater(presses, 50000)

    def test_every_answer_of_every_labelled_table_case_changes_only_what_its_label_names(self):
        """B6j step 6 (the lead's D885 (1)): the same walk over every table case's LABELLED answer, built from its
        truth (note-answer@3: its valid tags pin every cell's own copy) - W1-W4, LABEL_AMBIGUOUS and GUARD none."""
        bad, truncated = {}, {}
        for name, case in rc.table_cases().items():
            result = aw.walk(aw.Draft(case, mode='labelled'), cap=CAP)
            found = failures(result)
            if found:
                bad[name] = (found, {code: result['examples'].get(code) for code in found})
            if result['tally']['TRUNCATED']:
                truncated[name] = result['tally']['states']
        self.assertEqual(bad, {})
        self.assertEqual(truncated, {})


class TheNeverEventsTests(SimpleTestCase):
    def test_r12_view_1_an_order_of_the_answers_ends_with_the_identity_out_of_the_note_body(self):
        result = aw.walk(aw.Draft(rc.CASES['R12-VIEW-1']), cap=CAP)
        bodies = [json.loads(body) for body in result['ends']]
        self.assertEqual(len(bodies), 3)  # as B6h's and release 4.2's walks: Leave out, or Keep it in one of the two
        self.assertEqual(sum(1 for body in bodies if not any('nine nine one' in line for line in body)), 1)

    def test_nfn_two_one_leave_it_out_takes_every_printed_copy_out(self):
        draft = aw.Draft(rc.CASES['nfn_two'])
        evaluation = draft.evaluate()
        [card] = [entry for entry in evaluation.review()['used_and_set_aside'] if not entry['decided']]
        leaves = [choice for choice in card['choices'] if choice['choice'] != checks.PUT_BACK]
        self.assertEqual(len(leaves), 1)
        after = draft.evaluate(draft.press([], {'op': 'decide', 'start': card['start'], 'end': card['end'],
                                                'choice': leaves[0]['choice']}))
        self.assertFalse(any('family' in line for line in aw.body(after)), aw.body(after))
        self.assertEqual(leaves[0]['label'], 'Leave it out of Indication and Additional comments')

    def test_r12_view_2_no_quote_equals_or_ends_another_alike_choices_sentence(self):
        for places, verb in (
                ([('Description of the procedure', 'Great saphenous vein compressible.'),
                  ('Description of the procedure', 'Great saphenous vein at the knee compressible.')], 'Keep it in'),
                ([('Procedure', 'The vein compressible.'), ('Procedure', 'The vein is compressible.')], 'Keep it in'),
                ([('Procedure', 'The vein is compressible.'), ('Procedure', 'The left vein is compressible.')], 'Leave it out of'),
                ([('Procedure', 'Left vein compressible.'), ('Procedure', 'Right vein compressible.'),
                  ('Procedure', 'Left vein incompressible above the knee.')], 'Keep it in')):
            labels = checks.apart_labels(places, verb)
            with self.subTest(labels=labels):
                self.assertEqual(len(set(labels)), len(labels))
                # B6j step 7 (mutant m24 survived distinctness alone): every choice of an alike set quotes its own
                # sentence's words - none left plain beside a quoted one
                self.assertTrue(all('“' in label for label in labels), labels)
                for index, label in enumerate(labels):
                    if '“' not in label:
                        continue
                    quote = label.split('“', 1)[1].split('”', 1)[0]
                    for other, (_where, text) in enumerate(places):
                        if other == index:
                            continue
                        if quote.startswith('…'):
                            self.assertFalse(text.split()[-len(quote[1:].split()):] == quote[1:].split(), (label, text))
                        else:
                            self.assertNotEqual(quote, text)
        for name in ('R12-VIEW-2', 'R12-VIEW-2-leave-out', 'R11-VIEW-2'):
            with self.subTest(name):
                result = aw.walk(aw.Draft(rc.CASES[name]), cap=CAP)
                self.assertEqual(result['tally']['LABEL_AMBIGUOUS'], 0, result['examples'].get('LABEL_AMBIGUOUS'))
