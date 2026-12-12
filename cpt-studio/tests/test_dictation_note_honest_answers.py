"""NO ANSWER IS EVER LABELLED TO KEEP WORDS IT DELETES - IN A NOTE WITHOUT A TABLE TOO (lane B's B6g: the lead's D859,
after round 9 of the refutation - R9-WORDS-1, R9-IDEN-1, R9-VIEW-2 and R9-GATE-1, one class live since release 4.2,
and R9-VIEW-1).

A NAMED change to release 4.2's behaviour for a note WITHOUT a table (D859 (N)):
(1) the writer's set-aside entries said more than once choose their copy BEFORE the note's sentences (the exact cited
    surface, then read loosely, then release 4.2's first free copy, else its first occurrence) - as a table note's do
    since B6f - so a set-aside never takes a copy a sentence prints while another copy is free;
(2) a repetition's kept copy is never the entry's own words: with no other copy printed there is no valid link and no
    'Kept:' line;
(3) an entry whose words a sentence prints is labelled by what its acts do - 'Keep it in the note' / 'Leave it out' -
    never 'Keep both' / 'Keep the printed one' (whose Leave it out would take those printed words out), and its card
    names no other copy as kept;
and (D859 (B), R9-VIEW-1) two choices of one used-twice item that would read alike are labelled apart by each
sentence's own words. A draft whose claim changes under (1) is read under the rule its acts were made under: one holding
an act recorded under release 4.2's claim - which records none - is replayed under that claim, exactly as it was
decided, and his later acts record none either; any other records the rule (NOTE_CLAIM) with every act of his but a
typed field's [Edit], stored - since lane B's B6h (the lead's D862 (R)) - under a kind release 4.2's and 4.3's replay
never applies (checks.CLAIMED: tests/test_dictation_note_switch_back.py).

Every input here is a round-9 input or its variant; made-up words only; nothing is sent anywhere. The module runs on
release 4.2's code too (its red), so it reads what the head added through getattr."""
from __future__ import annotations

import copy
import json
import random

from django.test import SimpleTestCase

from dictation import library
from dictation.note import checks, replay_answers, schema
from tests import dictation_note_support as ns
from tests import dictation_support as ds

KEEPS = ('Keep both', 'Keep the printed one', 'Keep it in the note', "This is not the patient's identity: keep it")
LEAVES = ('Leave it out', 'Leave out')


def stored_act(evaluation, made):
    """What the note route stores for a validated decision (release 4.2's data when the head's helper is absent)."""
    if hasattr(checks, 'decision_data'):
        return checks.decision_data(evaluation, made)
    data = {'after_edit': evaluation.last_edit}
    if 'sentence' in made:
        data['sentence'] = made['sentence']
    return data


class Draft:
    """One draft of a note without a table through the pure checks, each act validated on the state it changes and
    stored through a JSON round trip, as the note route stores and replays it."""

    def __init__(self, texts, raw, template=ns.PLAIN, others=None):
        self.template, self.texts = template, list(texts)
        self.others = dict(ns.OTHERS if others is None else others)
        self.answer = schema.read_answer(json.dumps(raw), template=template,
                                         other_template_ids=[key for key in self.others])
        self.acts = []

    def evaluate(self, acts=None):
        acts = [tuple(act) for act in json.loads(json.dumps(list(self.acts if acts is None else acts)))]
        return checks.evaluate(self.template, copy.deepcopy(self.answer), ns.segs(*self.texts), acts=acts,
                               typed=dict(ds.TYPED), name_to_print=ns.NAME, username=ns.USERNAME,
                               other_templates=self.others, practice_name=ns.PRACTICE)

    def then(self, acts, op):
        evaluation = self.evaluate(acts)
        kind, made = checks.validate_op(evaluation, op)
        if kind == 'edit':
            return list(acts) + [('edit', 1 + sum(act[0] == 'edit' for act in acts), made)]
        return list(acts) + [('decision', 1 + sum(act[0] == 'decision' for act in acts), made['start'], made['end'],
                              made['choice'], stored_act(evaluation, made))]


def plain(texts, sections, set_aside=()):
    """A PLAIN note (lane N's synthetic template: no facts, no required section): ``sections`` {key: [item, ...]}, each
    item a list of sentences, each sentence a list of (segment, words)."""
    raw = ns.answer({key: [[ns.sentence(*(ns.src(*source) for source in each)) for each in item] for item in items]
                     for key, items in sections.items()}, set_aside=list(set_aside))
    return Draft(texts, raw)


def aside(segment, words, why='repetition', kept_as=()):
    return ns.aside(segment, words, why=why, kept_as=[ns.src(*each) for each in kept_as])


def entry_answers(evaluation):
    """Every answer the page offers on the undecided entries: (label, op, entry) - one Put it back per offered
    sentence."""
    review = evaluation.review()
    out = []
    for entry in review['not_in_note'] + review['used_and_set_aside']:
        if entry['decided'] or not entry['choices']:
            continue
        for choice in entry['choices']:
            base = {'op': 'decide', 'start': entry['start'], 'end': entry['end'], 'choice': choice['choice']}
            if choice['choice'] == 'put_back' and entry['offers']:
                out += [(choice['label'], dict(base, sentence=offer['sentence']), entry) for offer in entry['offers']]
            else:
                out.append((choice['label'], base, entry))
    return out


def body(evaluation):
    return [line.text for line in evaluation.shown_lines if line.kind not in ('identity', 'title', 'header')]


class Honest(SimpleTestCase):
    maxDiff = None

    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)

    def walk_every_order(self, draft, limit=8):
        """Every order of every entry answer the page offers, to nothing offered. Returns (lies, ends): a lie is an
        answer labelled to keep words that took printed words out; an end is (the note's body, the labels pressed and
        the words each press took out of the note)."""
        lies, ends = [], []

        def walk(acts, path, depth):
            evaluation = draft.evaluate(acts)
            self.assertTrue(evaluation.readable, (evaluation.reason, path))
            answers = entry_answers(evaluation)
            if not answers or depth >= limit:
                ends.append((body(evaluation), path))
                return
            first = answers[0][2]['id']
            for label, op, entry in [each for each in answers if each[2]['id'] == first]:
                after_acts = draft.then(acts, op)
                after = draft.evaluate(after_acts)
                gone = sorted(position for position in evaluation.printed if position not in after.printed)
                taken = evaluation.words_of(gone)
                if gone and label.startswith(KEEPS):
                    lies.append((path + [(label, entry['words'])], taken))
                walk(after_acts, path + [(label, entry['words'], taken)], depth + 1)
        walk([], [], 0)
        return lies, ends

    def the_entry(self, evaluation, words, used):
        review = evaluation.review()
        found = [entry for entry in review['not_in_note'] + review['used_and_set_aside']
                 if entry['words'] == words and bool(entry['used_positions']) == used and not entry['decided']]
        self.assertEqual(len(found), 1, (words, used, review['not_in_note'], review['used_and_set_aside']))
        return found[0]

    def labels(self, entry):
        return [choice['label'] for choice in entry['choices']]

    def assert_honest_card(self, entry):
        """A used entry (words a sentence prints): labelled by what its acts do, no copy named as kept - since lane B's
        B6i (the lead's D879 (I2)) its Leave it out naming the place it takes the words out of."""
        labels = self.labels(entry)
        self.assertEqual(labels[0], 'Keep it in the note', entry)
        self.assertTrue(len(labels) == 2 and labels[1].startswith('Leave it out of '), entry)
        self.assertEqual((entry['kept_as'], entry['kept_as_words']), ([], ''), entry)


# R9-WORDS-1 (nt4): the negation stuttered - the writer cites the first 'There were no' and 'complications.', and sets
# aside the whole stutter as ONE repetition keeping 'there were no'
NEGATION = (['There were no, there were no complications.'],
            {'additional': [[[('S1', 'There were no'), ('S1', 'complications.')]]]},
            [aside('S1', 'There were no, there were no', kept_as=[('S1', 'there were no')])])
# R9-WORDS-1's other shapes (nt3, nt3b, nt1, nt2)
STUTTER = (['There was a 5 millimeters 5 millimeters polyp.'],
           {'findings': [[[('S1', 'There was a'), ('S1', '5 millimeters'), ('S1', 'polyp.')]]]},
           [aside('S1', '5 millimeters 5 millimeters', kept_as=[('S1', '5 millimeters')])])
RESTART = (['Reflux 2 seconds, reflux 2 seconds in the mid thigh.'],
           {'findings': [[[('S1', 'Reflux 2 seconds'), ('S1', 'in the mid thigh.')]]]},
           [aside('S1', 'Reflux 2 seconds, reflux 2 seconds', kept_as=[('S1', 'reflux 2 seconds')])])
SELF_LINKED = (['There was reflux 2 seconds.'], {'findings': [[[('S1', 'There was reflux 2 seconds.')]]]},
               [aside('S1', 'reflux 2 seconds.', kept_as=[('S1', 'reflux 2 seconds')])])
ONE_WORD_TOO_LONG = (['Reflux 2 seconds, reflux 2 seconds.'],
                     {'findings': [[[('S1', 'Reflux 2 seconds, reflux 2 seconds.')]]]},
                     [aside('S1', 'Reflux 2 seconds, reflux', kept_as=[('S1', 'reflux 2 seconds')])])
# R9-VIEW-2 in release 4.2's colonoscopy shape: the size said twice ('I repeat'), the finding citing the first, the
# impression the size alone, the second copy set aside as a repetition
I_REPEAT = (['Colonoscopy to the cecum.', 'Sessile polyp 6 millimeters, I repeat, 6 millimeters, removed with a cold snare.'],
            {'procedure': [[[('S1', '')]]],
             'findings': [[[('S2', 'Sessile polyp 6 millimeters,')], [('S2', 'removed with a cold snare.')]]],
             'impression': [[[('S2', '6 millimeters')]]]},
            [aside('S2', 'I repeat,', why='filler'), aside('S2', '6 millimeters,', kept_as=[('S2', '6 millimeters,')])])
# R9-GATE-1 (a): the impression restating a finding - the writer cites the impression's own run AND sets that run aside
# as a repetition of the finding's words
IMPRESSION = (['Colonoscopy to the cecum.', 'Six millimeter sessile polyp in the sigmoid colon was removed.',
               'Impression, six millimeter sessile polyp in the sigmoid colon removed, otherwise normal colon.'],
              {'procedure': [[[('S1', '')]]], 'findings': [[[('S2', '')]]],
               'impression': [[[('S3', 'six millimeter sessile polyp in the sigmoid colon removed,')]],
                              [[('S3', 'otherwise normal colon.')]]]},
              [aside('S3', 'Impression,', why='spoken_command'),
               aside('S3', 'six millimeter sessile polyp in the sigmoid colon removed,',
                     kept_as=[('S2', 'six millimeter sessile polyp in the sigmoid colon')])])


class TheLiveNonTableClassTests(Honest):
    """R9-WORDS-1, R9-IDEN-1, R9-VIEW-2, R9-GATE-1: in a note without a table no answer labelled to keep words takes
    printed words out, in any order of his answers; a used entry is labelled Keep it in the note / Leave it out and
    names no copy as kept; and the set-aside said more than once takes its own free copy before the sentences."""

    def test_r9_words_1_the_negation_stutter_keeps_its_negation_through_every_keep(self):
        draft = plain(*NEGATION)
        evaluation = draft.evaluate()
        self.assertFalse(getattr(evaluation, 'by_eye', False))
        self.assert_honest_card(self.the_entry(evaluation, 'There were no,', used=True))
        listed = self.the_entry(evaluation, 'there were no', used=False)
        self.assertEqual(self.labels(listed)[-1], 'Keep the printed one')
        self.assertEqual(listed['kept_as_words'], 'There were no,')
        lies, ends = self.walk_every_order(draft)
        self.assertEqual(lies, [])
        for note, path in ends:
            if not any(step[0].startswith(LEAVES) and step[2] for step in path):  # nothing taken out by a Leave it out
                self.assertTrue(any('There were no' in line or 'there were no' in line for line in note), (note, path))

    def test_r9_words_1_the_other_shapes_never_keep_by_deleting(self):
        for name, case in (('stutter', STUTTER), ('restart', RESTART), ('said once, linked to itself', SELF_LINKED),
                           ('one word too long', ONE_WORD_TOO_LONG)):
            with self.subTest(name):
                draft = plain(*case)
                evaluation = draft.evaluate()
                review = evaluation.review()
                for entry in review['used_and_set_aside']:
                    self.assert_honest_card(entry)
                lies, ends = self.walk_every_order(draft)
                self.assertEqual(lies, [])

    def test_r9_words_1_a_repetitions_kept_copy_is_never_its_own_words(self):
        """D859 (N2), read inside the evaluation (the card hides a used entry's kept copy anyway, (N3)): no repetition's
        kept copy shares a word with the entry - with no other copy it links nothing."""
        for name, case in (('negation', NEGATION), ('stutter', STUTTER), ('restart', RESTART),
                           ('said once, linked to itself', SELF_LINKED), ('one word too long', ONE_WORD_TOO_LONG),
                           ('impression', IMPRESSION)):
            with self.subTest(name):
                evaluation = plain(*case).evaluate()
                for entry in evaluation.entries:
                    if entry.reason == 'repetition' and entry.kept_as is not None:
                        self.assertFalse(set(entry.kept_as) & set(entry.positions), (entry.key, entry.kept_as))
                linked = {entry.key: entry.kept_as for entry in evaluation.entries if entry.reason == 'repetition'}
                if name in ('said once, linked to itself', 'one word too long'):
                    self.assertEqual(list(linked.values()), [None])

    def test_r9_words_1_signed_on_the_real_colonoscopy_template(self):
        """Lane T's gi.colonoscopy@2 and the house's replayed colonoscopy answer, changed in one place: S10 'There were
        no, there were no complications.' with the whole stutter set aside. The used entry says Leave it out - what its
        press does - and its card names no copy as kept; a press labelled Keep never takes a word out."""
        template = library.load('gi.colonoscopy', 2)
        others = library.other_templates(template, 'gastroenterology')
        fixed = replay_answers.COLONOSCOPY
        texts = list(fixed.segments)
        answer = copy.deepcopy(fixed.answer)
        texts[9] = 'There were no, there were no complications.'
        sections = {section['section']: section for section in answer['sections']}
        sections['complications']['items'] = [{'sentences': [
            {'text': 'There were no complications.', 'sources': [{'segment': 'S10', 'words': 'There were no'},
                                                                 {'segment': 'S10', 'words': 'complications.'}]}]}]
        answer['set_aside'].append({'segment': 'S10', 'words': 'There were no, there were no', 'why': 'repetition',
                                    'kept_as': [{'segment': 'S10', 'words': 'there were no'}]})
        draft = Draft(texts, answer, template=template, others={other.id: other.print_title for other in others})
        evaluation = draft.evaluate()
        self.assertTrue(evaluation.readable, evaluation.reason)
        self.assert_honest_card(self.the_entry(evaluation, 'There were no,', used=True))
        acts = []
        while True:  # the house's walk: every keep-labelled answer first, where an entry offers one
            answers = entry_answers(draft.evaluate(acts))
            keeps = [each for each in answers if each[0] in ('Keep both', 'Keep it in the note', 'Keep the printed one')
                     and 'sentence' not in each[1]]
            pick = keeps[0] if keeps else (answers[0] if answers else None)
            if pick is None:
                break
            before = draft.evaluate(acts)
            acts = draft.then(acts, pick[1])
            after = draft.evaluate(acts)
            gone = [position for position in before.printed if position not in after.printed]
            self.assertFalse(gone and pick[0].startswith(KEEPS), (pick[0], before.words_of(gone)))
        self.assertIn('There were no, complications.', draft.evaluate(acts).text)

    def test_r9_iden_1_the_set_aside_said_twice_chooses_before_the_sentences(self):
        """gi.egd@2 and a CONSISTENT writer (every dictated word cited once): the repetition set aside takes the first
        saying - its exact surface - before the findings choose, so item 1 prints the second saying, item 2 its own
        'erythema,', nothing is left unplaced, and the repetition's Keep the printed one keeps both findings whole."""
        template = library.load('gi.egd', 2)
        others = library.other_templates(template, 'gastroenterology')
        texts = ['Upper endoscopy.', 'Indication dyspepsia.', 'Moderate sedation by the endoscopist.',
                 'The scope was advanced to the second portion of the duodenum.',
                 'Mild erythema in the antrum, mild erythema in the antrum, erythema, uh, in the body.',
                 'No complications.', 'Recommend a proton pump inhibitor.']
        raw = ns.answer({'procedure': [[ns.sentence(ns.src('S1'))]], 'indication': [[ns.sentence(ns.src('S2'))]],
                         'sedation': [[ns.sentence(ns.src('S3'))]], 'technique': [[ns.sentence(ns.src('S4'))]],
                         'findings': [[ns.sentence(ns.src('S5', 'mild erythema in the antrum,'))],
                                      [ns.sentence(ns.src('S5', 'erythema,'), ns.src('S5', 'in the body.'))]],
                         'complications': [[ns.sentence(ns.src('S6'))]],
                         'recommendations': [[ns.sentence(ns.src('S7'))]]},
                        set_aside=[ns.aside('S5', 'Mild erythema in the antrum,', why='repetition',
                                            kept_as=[ns.src('S5', 'mild erythema in the antrum,')]),
                                   ns.aside('S5', 'uh,', why='filler')])
        draft = Draft(texts, raw, template=template, others={other.id: other.print_title for other in others})
        evaluation = draft.evaluate()
        self.assertEqual(ns.texts_of(evaluation, 'findings'), ['1. Mild erythema in the antrum,.',
                                                               '2. Erythema, in the body.'])
        review = evaluation.review()
        self.assertEqual([entry['reason'] for entry in review['not_in_note']], ['repetition', 'filler'])
        self.assertEqual(review['used_and_set_aside'], [])
        repetition = self.the_entry(evaluation, 'Mild erythema in the antrum,', used=False)
        self.assertEqual(self.labels(repetition), ['Keep both', 'Keep the printed one'])
        acts = draft.then([], {'op': 'decide', 'start': repetition['start'], 'end': repetition['end'],
                               'choice': 'leave_out'})
        self.assertEqual(ns.texts_of(draft.evaluate(acts), 'findings'), ['1. Mild erythema in the antrum,.',
                                                                         '2. Erythema, in the body.'])
        lies, ends = self.walk_every_order(draft)
        self.assertEqual(lies, [])

    def test_r9_view_2_the_repetition_takes_its_free_copy_and_keep_the_printed_one_keeps_it(self):
        draft = plain(*I_REPEAT)
        evaluation = draft.evaluate()
        self.assertEqual(ns.texts_of(evaluation, 'findings'), ['1. Sessile polyp 6 millimeters,. Removed with a cold snare.'])
        review = evaluation.review()
        self.assertEqual(review['used_and_set_aside'], [])
        repetition = self.the_entry(evaluation, '6 millimeters,', used=False)
        self.assertEqual(self.labels(repetition), ['Keep both', 'Keep the printed one'])
        acts = draft.then([], {'op': 'decide', 'start': repetition['start'], 'end': repetition['end'],
                               'choice': 'leave_out'})
        self.assertEqual(ns.texts_of(draft.evaluate(acts), 'findings'),
                         ['1. Sessile polyp 6 millimeters,. Removed with a cold snare.'])
        lies, ends = self.walk_every_order(draft)
        self.assertEqual(lies, [])

    def test_r9_gate_1_the_impression_line_is_never_deleted_by_a_keep(self):
        draft = plain(*IMPRESSION)
        evaluation = draft.evaluate()
        used = self.the_entry(evaluation, 'six millimeter sessile polyp in the sigmoid colon removed,', used=True)
        self.assert_honest_card(used)
        lies, ends = self.walk_every_order(draft)
        self.assertEqual(lies, [])
        for note, path in ends:
            if not any(step[0].startswith(LEAVES) and step[2] for step in path):
                self.assertTrue(any('polyp in the sigmoid colon removed' in line for line in note), (note, path))

    def test_random_notes_no_answer_keeps_words_it_deletes(self):
        """gen_nt's notes (round 9's words lens): a stutter or a restart of a value inside a finding, cited as said
        (one run, or around it), set aside the three ways a writer does (the whole, the first copy, the second): in
        every order of his answers no answer labelled to keep takes printed words out, and a value leaves the note only
        by a press labelled Leave it out."""
        rng = random.Random('b6g-honest-answers')
        lies, silent = [], []
        for number in range(60):
            texts, sections, set_aside, value = _random_note(rng)
            draft = plain(texts, sections, set_aside)
            found, ends = self.walk_every_order(draft)
            lies += [(number, texts, each) for each in found]
            for note, path in ends:
                if checks.word_key(value.split()[-1]) not in [checks.word_key(word) for word in ' '.join(note).split()] \
                        and not any(step[0].startswith(LEAVES) and step[2] for step in path):
                    silent.append((number, texts, path))
        self.assertEqual(lies, [])
        self.assertEqual(silent, [])


VALUES = ['5 millimeters', '6 millimeter', 'two centimeters', 'no bleeding', 'there were no complications', 'grade two',
          'reflux 2 seconds']


def _random_note(rng):
    """round 9's gen_nt.build (refute-r9/words/probe/gen_nt.py), the three policies drawn in turn."""
    value = rng.choice(VALUES)
    lead = rng.choice(['There was a', 'The polyp was', 'Findings showed', 'We saw'])
    tail = rng.choice(['in the sigmoid colon.', 'at the cecum.', 'overall.', 'today.'])
    shape = rng.choice(['stutter', 'restart'])
    policy = rng.choice(['whole', 'first', 'second'])
    cite = rng.choice(['one_run', 'around'])
    if shape == 'stutter':
        text = f'{lead} {value} {value} {tail}'
        sources = [('S1', text)] if cite == 'one_run' else [('S1', f'{lead} {value}'), ('S1', tail)]
        set_aside = [aside('S1', f'{value} {value}' if policy == 'whole' else value, kept_as=[('S1', value)])]
    else:
        text = f'{lead} {value}, {lead.lower()} {value} {tail}'
        first, second = f'{lead} {value},', f'{lead.lower()} {value}'
        sources = [('S1', text)] if cite == 'one_run' else [('S1', f'{second} {tail}')]
        set_aside = [aside('S1', first, kept_as=[('S1', second)]) if policy == 'first' else
                     aside('S1', second, kept_as=[('S1', first.rstrip(','))]) if policy == 'second' else
                     aside('S1', f'{first} {second}', kept_as=[('S1', second)])]
    return [text], {'findings': [[sources]]}, set_aside, value


# R9-IDEN-1's draft (gi.egd@2), as the act-replay tests read it
EGD_TEXTS = ['Upper endoscopy.', 'Indication dyspepsia.', 'Moderate sedation by the endoscopist.',
             'The scope was advanced to the second portion of the duodenum.',
             'Mild erythema in the antrum, mild erythema in the antrum, erythema, uh, in the body.',
             'No complications.', 'Recommend a proton pump inhibitor.']


def egd_draft():
    template = library.load('gi.egd', 2)
    others = library.other_templates(template, 'gastroenterology')
    raw = ns.answer({'procedure': [[ns.sentence(ns.src('S1'))]], 'indication': [[ns.sentence(ns.src('S2'))]],
                     'sedation': [[ns.sentence(ns.src('S3'))]], 'technique': [[ns.sentence(ns.src('S4'))]],
                     'findings': [[ns.sentence(ns.src('S5', 'mild erythema in the antrum,'))],
                                  [ns.sentence(ns.src('S5', 'erythema,'), ns.src('S5', 'in the body.'))]],
                     'complications': [[ns.sentence(ns.src('S6'))]],
                     'recommendations': [[ns.sentence(ns.src('S7'))]]},
                    set_aside=[ns.aside('S5', 'Mild erythema in the antrum,', why='repetition',
                                        kept_as=[ns.src('S5', 'mild erythema in the antrum,')]),
                               ns.aside('S5', 'uh,', why='filler')])
    return Draft(EGD_TEXTS, raw, template=template, others={other.id: other.print_title for other in others})


class AnActUnderReleaseFourTwosClaimTests(Honest):
    """A draft whose claim (1) changes, holding no act recorded under release 4.2's claim, records the rule with each
    act of his made now but a typed field's [Edit] (NOTE_CLAIM, stored under CLAIMED since B6h); an act recorded under
    release 4.2's claim - which records none - is replayed under release 4.2's claim, exactly as it was decided, and the
    draft's later acts record none: nothing he did is lost or re-read under a rule it was not made under. A draft whose
    claim does not change stores exactly what release 4.2 stores."""

    def test_an_act_recorded_under_release_4_2s_claim_replays_as_it_was_decided(self):
        """Release 4.2 drew R9-IDEN-1's repetition as used - printed by item 1 - with Keep the printed one, and stored
        his press as {start 20, end 25, leave_out} with no rule. Replayed now: under release 4.2's claim, item 1 gone,
        exactly as release 4.2 printed it after that press; and the draft stays readable."""
        draft = egd_draft()
        draft.acts = [('decision', 1, 20, 25, 'leave_out', {'after_edit': 0})]
        evaluation = draft.evaluate()
        self.assertTrue(evaluation.readable, evaluation.reason)
        self.assertEqual(ns.texts_of(evaluation, 'findings'), ['1. Erythema in the body.'])
        self.assertEqual(getattr(evaluation, 'note_rule', None), None)
        review = evaluation.review()
        self.assertEqual([entry['words'] for entry in review['not_in_note'] if not entry['decided']],
                         ['mild', 'in the antrum, erythema,', 'uh,'])

    def test_his_act_on_a_draft_whose_claim_changed_records_the_rule(self):
        draft = egd_draft()
        evaluation = draft.evaluate()
        rule = getattr(checks, 'NOTE_CLAIM', 'the head names its note claim')
        self.assertEqual(getattr(evaluation, 'note_rule', None), rule)
        repetition = self.the_entry(evaluation, 'Mild erythema in the antrum,', used=False)
        kind, made = checks.validate_op(evaluation, {'op': 'decide', 'start': repetition['start'],
                                                     'end': repetition['end'], 'choice': 'leave_out'})
        self.assertEqual(made.get('claim'), rule)
        self.assertEqual(stored_act(evaluation, made).get('claim'), rule)
        draft.acts = draft.then([], {'op': 'decide', 'start': repetition['start'], 'end': repetition['end'],
                                     'choice': 'leave_out'})
        after = draft.evaluate()
        self.assertTrue(after.readable)
        self.assertEqual(ns.texts_of(after, 'findings'), ['1. Mild erythema in the antrum,.', '2. Erythema, in the body.'])

    def test_acts_under_two_rules_read_unreadable(self):
        draft = egd_draft()
        rule = getattr(checks, 'NOTE_CLAIM', 'the head names its note claim')
        draft.acts = [('decision', 1, 31, 32, 'leave_out', {'after_edit': 0}),
                      ('decision', 2, 20, 25, getattr(checks, 'CLAIMED', 'leave_out'),
                       {'after_edit': 0, 'claim': rule, 'act': 'leave_out'})]
        evaluation = draft.evaluate()
        self.assertEqual((evaluation.readable, evaluation.reason), (False, 'replay'))

    def test_a_draft_whose_claim_did_not_change_stores_exactly_what_4_2_stores(self):
        draft = plain(['Colonoscopy to the cecum.', 'Polyp removed, uh, with a snare.'],
                      {'procedure': [[[('S1', '')]]], 'findings': [[[('S2', 'Polyp removed,'), ('S2', 'with a snare.')]]]},
                      [aside('S2', 'uh,', why='filler')])
        evaluation = draft.evaluate()
        self.assertEqual(getattr(evaluation, 'note_rule', None), None)
        entry = self.the_entry(evaluation, 'uh,', used=False)
        kind, made = checks.validate_op(evaluation, {'op': 'decide', 'start': entry['start'], 'end': entry['end'],
                                                     'choice': 'leave_out'})
        self.assertEqual(made, {'start': entry['start'], 'end': entry['end'], 'choice': 'leave_out'})
        self.assertEqual(stored_act(evaluation, made), {'after_edit': 0})


class TheLabelsApartTests(Honest):
    """R9-VIEW-1 (D859 (B)): two choices of one used-twice item that would read alike - two sentences of a section that
    numbers no item, or of one item - are labelled apart by each sentence's own words, so the doctor and a screen
    reader tell them apart; each still sends its own act. Choices already apart keep their labels."""

    def used_twice(self, evaluation):
        [item] = [each for each in evaluation.review()['items'] if each['kind'] == 'used_twice']
        return item

    def test_r9_view_1_two_sentences_of_a_section_that_numbers_no_item(self):
        draft = plain(['Colonoscopy to the cecum with good preparation.', 'Polyp removed.'],
                      {'procedure': [[[('S1', 'Colonoscopy to the cecum')]], [[('S1', 'to the cecum with good preparation.')]]],
                       'findings': [[[('S2', '')]]]})
        evaluation = draft.evaluate()
        item = self.used_twice(evaluation)
        labels = [choice['label'] for choice in item['choices']]
        self.assertEqual(len(set(labels)), 2, labels)
        # the lead's D862 (B) (lane B's B6h, R10-VIEW-1): the words that tell them apart first, the place after
        self.assertEqual(labels, ['Keep it in “Colonoscopy to the cecum.” (Procedure)',
                                  'Keep it in “To the cecum with good preparation.” (Procedure)'])
        for choice in item['choices']:
            after = draft.evaluate(draft.then([], choice['op']))
            kept = after.find_sentence(choice['op']['sentence'])[2]
            self.assertIn('cecum', after.sentence_text(kept))

    def test_r9_view_1_two_sentences_of_one_numbered_item(self):
        draft = plain(['Colonoscopy to the cecum.', 'Polyp 5 millimeters removed with a snare.'],
                      {'procedure': [[[('S1', '')]]],
                       'impression': [[[('S2', 'Polyp 5 millimeters')], [('S2', '5 millimeters removed with a snare.')]]]})
        labels = [choice['label'] for choice in self.used_twice(draft.evaluate())['choices']]
        self.assertEqual(labels, ['Keep it in “Polyp 5 millimeters.” (Impression, item 1)',
                                  'Keep it in “5 millimeters removed with a snare.” (Impression, item 1)'])

    def test_two_sentences_printing_the_same_words_are_labelled_apart_by_their_order(self):
        draft = plain(['Colonoscopy to the cecum.', 'Polyp removed.'],
                      {'procedure': [[[('S1', 'Colonoscopy to the cecum.')]], [[('S1', 'Colonoscopy to the cecum.')]]],
                       'findings': [[[('S2', '')]]]})
        labels = [choice['label'] for choice in self.used_twice(draft.evaluate())['choices']]
        self.assertEqual(labels, ['1 of 2: Keep it in Procedure: “Colonoscopy to the cecum.”',
                                  '2 of 2: Keep it in Procedure: “Colonoscopy to the cecum.”'])

    def test_r10_view_1_the_words_that_tell_two_apart_come_first(self):
        """R10-VIEW-1 (the lead's D862 (B), lane B's B6h): the words that tell two choices apart are the label's first
        words after 'Keep it in “' - a phone cuts a label's end and a screen reader reads it last. Two sentences that
        begin alike (a qualifier the writer gave both: which step was done under ultrasound depends on the press) are
        quoted from the first word at which they part, after an ellipsis; one sentence that is another plus more words
        likewise; the place comes last."""
        draft = plain(['Under ultrasound guidance the needle was placed and the catheter was advanced.'],
                      {'procedure': [[[('S1', 'Under ultrasound guidance the needle was placed')]],
                                     [[('S1', 'Under ultrasound guidance'), ('S1', 'the catheter was advanced.')]]]})
        labels = [choice['label'] for choice in self.used_twice(draft.evaluate())['choices']]
        self.assertEqual(labels, ['Keep it in “…needle was placed.” (Procedure)',
                                  'Keep it in “…catheter was advanced.” (Procedure)'])
        self.assertEqual(checks.apart_labels([
            ('Description of the procedure', 'Great saphenous vein accessed under ultrasound guidance with a micropuncture '
                                             'needle.'),
            ('Description of the procedure', 'Great saphenous vein accessed under ultrasound guidance with a micropuncture '
                                             'needle and a sheath placed.')]),
            ['Keep it in “…needle.” (Description of the procedure)',
             'Keep it in “…needle and a sheath placed.” (Description of the procedure)'])
        self.assertEqual(checks.apart_labels([('Findings, item 1', 'A.'), ('Findings, item 2', 'A.')]),
                         ['Keep it in Findings, item 1', 'Keep it in Findings, item 2'])
        # one sentence's last word the next one's first after the shared words: since lane B's B6j (the lead's D885 (3d),
        # R12-VIEW-2) no quote ends another alike choice's sentence - '…y' ended both, so the first is quoted whole and the
        # second from its last two words (moved from B6h's order labels: '1 of 2: Keep it in “…y” (Procedure)',
        # '2 of 2: Keep it in “…y” (Procedure)')
        self.assertEqual(checks.apart_labels([('Procedure', 'X y'), ('Procedure', 'X y y')]),
                         ['Keep it in “X y” (Procedure)', 'Keep it in “…y y” (Procedure)'])
        three = checks.apart_labels([('Procedure', 'Needle placed under ultrasound.'),
                                     ('Procedure', 'Needle passed under ultrasound.'),
                                     ('Procedure', 'Under ultrasound with no bleeding.')])
        self.assertEqual(three, ['Keep it in “…placed under ultrasound.” (Procedure)',
                                 'Keep it in “…passed under ultrasound.” (Procedure)',
                                 'Keep it in “Under ultrasound with no bleeding.” (Procedure)'])
        for each in (labels, three):
            self.assertEqual(len(set(each)), len(each))

    def test_choices_already_apart_keep_their_labels(self):
        draft = plain(['Colonoscopy to the cecum.', 'Polyp 5 millimeters removed with a snare.'],
                      {'procedure': [[[('S1', '')]]],
                       'findings': [[[('S2', 'Polyp 5 millimeters')]], [[('S2', '5 millimeters removed with a snare.')]]]})
        labels = [choice['label'] for choice in self.used_twice(draft.evaluate())['choices']]
        self.assertEqual(labels, ['Keep it in Findings, item 1', 'Keep it in Findings, item 2'])
