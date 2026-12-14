"""THE ANSWER GUARD (lane B's B6j: the lead's D885 (4), after the owner's Fable answer D884 - "applying every answer on
every card changes only what that card names"; admission only). The note route (dictation.views_note.note_edit) reads the
state an act makes and refuses it - 409 'unnamed', its fixed sentence, appending nothing (the act and last_change_at roll
back with its transaction), a fixed log line naming the code and no word of the note - when:
  G1 a place changed that the pressed answer does not name (checks.answer_names: read from the state the answer was drawn
     on, structurally - a used entry's Leave it out names the places its label names, Evaluation._used_places);
  G2 a used entry's Leave it out left its words printed in a place it named;
  G3 the note is unreadable after it.
The guard never runs at replay, and nothing filters the offers: tests/test_dictation_answers_change_only_what_they_name.py
walks every offered press of every fixed case through it (GUARD: none).
- RED on the commit before: no guard - B6h's card (one plain Leave it out naming no place, its press taking the words out
  of both rows: t_one_aside_two_rows, the answer-guard checker's 147 presses at 1dbaea59a) is not flagged, and the route
  takes an act that changes a place it does not name.
- NEGATIVE CONTROL: deleting one of a used-twice item's two places (the item then resolves) is not refused.
Made-up words only; nothing is sent anywhere."""
from __future__ import annotations

import json
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.test import SimpleTestCase

from dictation import models as dm
from dictation.note import checks
from tests import dictation_answer_walk as aw
from tests import dictation_note_support as ns
from tests import dictation_round_cases as rc
from tests.test_dictation_note_answer_names_its_place import TWO_PLACES, aside, plain, used_cards

NoteRouteCase = ns.make_route_case()
CONTRACT = Path(settings.BASE_DIR) / 'ops' / 'verification' / 'dictation-contract.json'

# a used entry printing in the findings and the impression, and a second finding its words are not in
GUARDED = (('Mild erythema mild erythema.', 'Polyp in the sigmoid, removed.'),
           {'findings': [[[('S1', 'Mild erythema')]], [[('S2', 'Polyp in the sigmoid, removed.')]]],
            'impression': [[[('S1', 'mild erythema.')]]]},
           [aside('S1', 'Mild erythema mild erythema.', kept_as=[('S1', 'mild erythema.')])])


def b6h_card():
    """B6h's used card (1dbaea59a): ONE plain 'Leave it out' naming no place - its press release 4.2's act, the words out
    of every place printing them (the shape that emptied two rows: t_one_aside_two_rows). Its label's places: none."""
    return mock.patch.object(checks.Evaluation, '_used_places', lambda self, entry: [])


def strip_every_sentence():
    """A Leave it out that takes every dictated sentence's words out, not only its entry's (the brief's fault): the note
    is then unreadable (G3)."""
    applied = checks.Evaluation._apply_decision

    def stripping(self, decision_id, key, choice, data):
        applied(self, decision_id, key, choice, data)
        if checks.LEAVE_OUT in (choice, (data or {}).get('act')):
            for sentence in self.dictated():
                sentence.positions.clear()
                sentence.kept.clear()
    return mock.patch.object(checks.Evaluation, '_apply_decision', stripping)


def guard(*args) -> str:
    """checks.answer_guard - 'ABSENT' on a code without it (the commit before the lead's D885 (4): its red is then an
    assertion's)."""
    function = getattr(checks, 'answer_guard', None)
    return function(*args) if function is not None else 'ABSENT'


def names_of(*args):
    function = getattr(checks, 'answer_names', None)
    return function(*args) if function is not None else 'ABSENT'


def guarded_codes(result):
    return {code: count for code, count in result['tally'].items() if code.startswith('GUARD:')}


class ThePureGuardTests(SimpleTestCase):
    maxDiff = None

    def test_it_flags_b6hs_plain_leave_it_out_that_emptied_both_rows_and_nothing_at_this_head(self):
        with b6h_card():
            flagged = aw.walk(aw.Draft(rc.CASES['one_aside_two_rows']), cap=500)
        self.assertGreater(flagged['tally']['GUARD:G1'], 0, flagged['tally'])
        self.assertEqual(flagged['examples']['GUARD:G1'][1], 'Leave it out')  # the card that named nothing
        self.assertEqual(guarded_codes(aw.walk(aw.Draft(rc.CASES['one_aside_two_rows']), cap=500)), {})

    def test_the_three_codes(self):
        draft = plain(*GUARDED)
        before = draft.evaluate()
        [card] = used_cards(before)
        op = {'op': 'decide', 'start': card['start'], 'end': card['end'], 'choice': 'leave_out'}
        kind, stored = checks.validate_op(before, op)
        after = draft.evaluate(draft.then([], op))
        self.assertEqual(guard(before, after, kind, stored), '')
        self.assertEqual(names_of(before, kind, stored),
                         frozenset(('s', sid) for sid in before._used_places(before.entry_by_key[(card['start'],
                                                                                                    card['end'])])))
        with b6h_card():  # its label names no place, its press takes the words out of both: G1
            unnamed_before = draft.evaluate()
            self.assertEqual(names_of(unnamed_before, kind, stored), frozenset())
            self.assertEqual(guard(unnamed_before, after, kind, stored), 'G1')
        with strip_every_sentence():
            stripped = draft.evaluate(draft.then([], op))
        self.assertEqual(guard(before, stripped, kind, stored), 'G3')
        kept = draft.evaluate()  # the words still printing in a place the Leave it out named
        self.assertEqual(guard(before, kept, kind, stored), 'G2')
        self.assertEqual(guard(before, None, kind, stored), 'G3')

    def test_a_sections_not_documented_line_goes_with_what_an_act_adds_to_that_section(self):
        # found by the strict walk in depth mode (every sequence of three presses; scratch/b6j logs/s4-depth3-breakdown.log,
        # behaviour since D609): a note fact's answer printing in a section whose gap he answered 'Leave it out' replaces
        # that section's 'Not documented.' line - true, the section no longer prints nothing - and a Delete that empties
        # the section brings it back; the guard and the walk's judge read the same rule
        draft = aw.Draft(rc.CASES['one_aside_two_rows'])
        start = draft.evaluate()
        acts = draft.press([], {'op': 'gap', 'section': 'impression', 'answer': 'leave_out'}, start)
        before = draft.evaluate(acts)
        self.assertIn('gap:impression', [line['id'] for line in before.fixed_lines])
        op = {'op': 'fact', 'fact': 'clot_notified', 'item': '', 'answer': 'not_done'}
        kind, stored = checks.validate_op(before, op)
        after = draft.evaluate(draft.press(acts, op, before))
        self.assertNotIn('gap:impression', [line['id'] for line in after.fixed_lines])
        self.assertEqual(guard(before, after, kind, stored), '')
        self.assertEqual(guard(before, after, 'edit', {'op': 'field', 'field': 'patient', 'value': 'X'}),
                         'G1')  # an act naming nothing in the section may not take its line away

    def test_a_change_of_positions_alone_is_a_changed_place(self):
        """B6j step 7 (mutant m27 survived: no test changed a place's positions alone): the same words printed from
        another copy are a changed place (checks.changed_places reads a sentence's kind, text AND positions)."""
        from tests import dictation_answer_walk as aw
        from tests import dictation_round_cases as rc
        from tests import dictation_table_patterns as patterns
        case = rc.CASES['R12-WORDS-1']
        before = aw.Draft(case, mode='labelled').evaluate()
        spot = next(spot for kind, spot in patterns.seed_spots(case) if kind == 'other_copy')
        after = aw.Draft(case, mode='labelled', seeded=('other_copy', spot)).evaluate()
        cell = patterns.evaluation_cells(before)[('superficial', 2, 'reflux')]
        moved = patterns.evaluation_cells(after)[('superficial', 2, 'reflux')]
        self.assertEqual((before.sentence_text(cell), cell.id), (after.sentence_text(moved), moved.id))
        self.assertNotEqual(cell.positions, moved.positions)
        self.assertIn(('s', cell.id), checks.changed_places(before, after))

    def test_deleting_one_of_two_used_twice_places_is_not_refused(self):
        # NEGATIVE CONTROL: the used-twice item then resolves (its other place prints the words alone) - only the deleted
        # sentence changed, and the Delete named it
        draft = plain(*TWO_PLACES)
        card = used_cards(draft.evaluate())[0]
        acts = draft.then([], {'op': 'decide', 'start': card['start'], 'end': card['end'], 'choice': 'put_back'})
        for other in used_cards(draft.evaluate(acts)) + [entry for entry in draft.evaluate(acts).review()['not_in_note']
                                                        if not entry['decided']]:
            acts = draft.then(acts, {'op': 'decide', 'start': other['start'], 'end': other['end'],
                                     'choice': 'leave_out'})
        before = draft.evaluate(acts)
        [item] = [item for item in before.open if item['kind'] == 'used_twice']
        op = {'op': 'delete', 'sentence': item['sentences'][0]}
        kind, stored = checks.validate_op(before, op)
        after = draft.evaluate(draft.then(acts, op))
        self.assertFalse([each for each in after.open if each['kind'] == 'used_twice'])  # it resolved
        self.assertIn(guard(before, after, kind, stored), ('', 'ABSENT'))  # not refused - nor before the guard


class TheRouteRefusesAnUnnamedChangeTests(NoteRouteCase):
    def setUp(self):
        super().setUp()
        self.lanes.templates[(ns.PLAIN['id'], ns.PLAIN['version'])] = ns.PLAIN
        texts, sections, set_aside = GUARDED
        raw = ns.answer({key: [[ns.sentence(*(ns.src(*source) for source in each)) for each in item] for item in items]
                         for key, items in sections.items()}, set_aside=list(set_aside))
        self.dictation, self.draft = ns.review_dictation(self.membership, raw, texts, template=ns.PLAIN)

    def counts(self):
        return (dm.NoteDecision.objects.filter(draft=self.draft).count(),
                dm.NoteEdit.objects.filter(draft=self.draft).count(),
                dm.Dictation.objects.get(pk=self.dictation.pk).last_change_at)

    def leave_out(self):
        payload = self.payload(self.dictation)
        used = [entry for entry in payload['used_and_set_aside'] if not entry['decided']]
        self.assertTrue(used, 'the used card is answered already')
        used = used[0]
        return self.post(self.dictation, 'note', {'draft': payload['draft'], 'revision': payload['revision'], 'op': {
            'op': 'decide', 'start': used['start'], 'end': used['end'], 'choice': 'leave_out'}})

    def test_a_leave_it_out_that_strips_every_sentence_or_names_no_place_is_refused_409_unnamed_appending_nothing(self):
        before = self.counts()
        for fault, code in ((strip_every_sentence, 'G3'), (b6h_card, 'G1')):
            with self.subTest(code=code), fault(), self.assertLogs('dictation.views_note', 'WARNING') as logged:
                response = self.leave_out()
                self.assertEqual(response.status_code, 409, response.content)
                self.assertEqual(self.refusal(response), 'unnamed')
                self.assertEqual(response.json()['error'], checks.REFUSALS['unnamed'])
                self.assertEqual(self.counts(), before)  # no NoteDecision, no NoteEdit, last_change_at as it was
                self.assertEqual(logged.output,
                                 [f'WARNING:dictation.views_note:a note act was refused by the answer guard ({code})'])
        # the control: the same press unpatched is made, and its row is release 4.2's
        response = self.leave_out()
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(self.counts()[0], before[0] + 1)

    def test_the_contract_names_the_refusal(self):
        contract = json.loads(CONTRACT.read_text(encoding='utf-8'))
        note = next(route for route in contract['routes'] if route['name'] == 'note')
        self.assertIn('or unnamed (', note['refused'])
        self.assertIn(checks.REFUSALS['unnamed'], note['refused'])
