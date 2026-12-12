"""AN ANSWER CHANGES ONLY WHAT ITS LABEL NAMES, IN A NOTE WITHOUT A TABLE TOO; EVERY CHOICE'S QUOTE KEEPS THE WORD THAT
TELLS IT APART; A CARD NAMES ONLY BUTTONS IT HAS (lane B's B6i: round 11's R11-VIEW-2 and R11-VIEW-3; lane B's B6j: the
lead's D885 (3), after round 12's R12-VIEW-1 - this module held B6i's (I2) one Leave it out per place until then).

(D885 (3)) A used entry's card - the writer's set-aside words that a sentence also prints - is offered ONE Leave it out
     however many places print them, labelled with EVERY place it takes them out of ('Leave it out of Findings, item 1';
     'Leave it out of Findings, item 1 and Impression, item 1'; 'Leave it out of all 3 places: A; B; C'; places named
     alike told apart by their sentences' words in quotes) - its press release 4.2's act, its row release 4.2's.
     B6i's Leave it out of one place ('leave_out_of:<sentence>') is no choice: refused 'choice'; one stored reads
     'replay' (offered by no released code: only lane B's test databases hold one).
R11-VIEW-2: a used-twice item's choices that share 'Keep it in <where>' quote their sentences from the FIRST word at which
     one parts from any other alike choice, so no word that tells two of them apart is ever hidden behind '…'.
R11-VIEW-3: the used card names no button it lacks - an identifier's is 'Leave out of <place>' (the page's line names no
     button: tests/frontend/dictation.test.cjs).
Made-up words only; nothing is sent anywhere."""
from __future__ import annotations

from dictation.note import checks
from tests.test_dictation_note_honest_answers import Honest, aside, body, plain


def used_cards(evaluation):
    return [entry for entry in evaluation.review()['used_and_set_aside'] if not entry['decided']]


def release_42_row(evaluation, choice):
    """(choice, data) of the NoteDecision release 4.2 stores for ``choice`` on ``evaluation``'s note - under CLAIMED when
    the note is read under NOTE_CLAIM (the lead's D862 (R)), its own choice in `act`."""
    if evaluation.note_rule:
        return [checks.CLAIMED, {'after_edit': 0, 'claim': checks.NOTE_CLAIM, 'act': choice}]
    return [choice, {'after_edit': 0}]


# the body a stored release-4.2 Leave it out of TWO_PLACES' used entry replays to - measured by release 4.2's code
# (44653d9de) and release 4.3's (acd18b7a8eba) on the same answer and acts, each [''] (scratch/b6j probe
# s3_replay_archives.py, logs s3-replay-r42.log and s3-replay-r43.log): the words out of both places, the body empty
RELEASE_42_TWO_PLACES_BODY = ['']


# the writer set aside the stutter and both a finding and the impression cite its words: both print its first copy
TWO_PLACES = (('Mild erythema mild erythema.',),
              {'findings': [[[('S1', 'Mild erythema')]]], 'impression': [[[('S1', 'mild erythema.')]]]},
              [aside('S1', 'Mild erythema mild erythema.', kept_as=[('S1', 'mild erythema.')])])
# the same words printed by the finding alone
ONE_PLACE = (('Mild erythema mild erythema.',), {'findings': [[[('S1', 'Mild erythema')]]]},
             [aside('S1', 'Mild erythema mild erythema.', kept_as=[('S1', 'mild erythema.')])])
# the same words printed by the finding, the impression and the additional comments
THREE_PLACES = (('Mild erythema mild erythema.',),
                {'findings': [[[('S1', 'Mild erythema')]]], 'impression': [[[('S1', 'mild erythema.')]]],
                 'additional': [[[('S1', 'Mild erythema')]]]},
                [aside('S1', 'Mild erythema mild erythema.', kept_as=[('S1', 'mild erythema.')])])
# two sentences of ONE finding print them: two places named alike ('Findings, item 1'), told apart by their words
TWO_IN_ONE_ITEM = (('Mild erythema mild erythema in the sigmoid.',),
                   {'findings': [[[('S1', 'Mild erythema')], [('S1', 'mild erythema in the sigmoid.')]]]},
                   [aside('S1', 'Mild erythema mild erythema', kept_as=[('S1', 'mild erythema')])])
# R11-VIEW-3's shape: the indication prints the words the writer set aside as the patient's identity
IDENTIFIER = (('Screening colonoscopy.', 'The record number is nine nine one.'),
              {'indication': [[[('S1', 'Screening colonoscopy.')], [('S2', 'The record number is nine nine one.')]]]},
              [aside('S2', 'The record number is nine nine one.', why='identifier')])


class AUsedEntryNamesEveryPlaceTests(Honest):
    def test_printed_in_two_places_it_is_offered_one_leave_it_out_naming_both(self):
        # the lead's D885 (3) - moved from B6i's 'offered once per place, never a plain Leave it out': two choices
        # 'leave_out_of:<s>' labelled 'Leave it out of Findings, item 1' / '... of Impression, item 1'
        draft = plain(*TWO_PLACES)
        evaluation = draft.evaluate()
        cards = used_cards(evaluation)
        self.assertEqual(len(cards), 1)
        card = cards[0]
        self.assertEqual(card['choices'], [{'choice': 'put_back', 'label': 'Keep it in the note'},
                                           {'choice': 'leave_out',
                                            'label': 'Leave it out of Findings, item 1 and Impression, item 1'}])
        self.assertEqual(sorted(card), sorted(['id', 'start', 'end', 'positions', 'words', 'kind', 'reason', 'reason_label',
                                               'decided', 'decision', 'choices', 'offers', 'kept_as', 'kept_as_words',
                                               'used_positions', 'within']), 'release 4.2\'s keys, none added')
        acts = draft.then([], {'op': 'decide', 'start': card['start'], 'end': card['end'], 'choice': 'leave_out'})
        after = draft.evaluate(acts)
        self.assertTrue(after.readable, after.reason)
        self.assertEqual([after.find_sentence(sentence_id)[0].section for position in card['used_positions']
                          for sentence_id in after.printed.get(position, [])], [])  # out of both places it named
        self.assertNotEqual(body(after), body(evaluation))
        self.assertEqual(list(acts[-1][4:]), release_42_row(evaluation, 'leave_out'))  # release 4.2's row

    def test_out_of_one_place_and_kept_in_the_other_stays_reachable(self):
        # the lead's D885 (3): no answer of the card takes the words out of one place alone - Keep it in the note, then
        # the used-twice item's 'Keep it in <place>' does (or the Edit or Delete of the other place's sentence)
        draft = plain(*TWO_PLACES)
        card = used_cards(draft.evaluate())[0]
        acts = draft.then([], {'op': 'decide', 'start': card['start'], 'end': card['end'], 'choice': 'put_back'})
        for other in used_cards(draft.evaluate(acts)) + [entry for entry in draft.evaluate(acts).review()['not_in_note']
                                                        if not entry['decided']]:
            acts = draft.then(acts, {'op': 'decide', 'start': other['start'], 'end': other['end'],
                                     'choice': 'leave_out'})  # the entry holding the place first (V1-D-20 point 4)
        [item] = [item for item in draft.evaluate(acts).review()['items'] if item['kind'] == 'used_twice']
        self.assertEqual([choice['label'] for choice in item['choices']],
                         ['Keep it in Findings, item 1', 'Keep it in Impression, item 1'])
        for choice, kept in zip(item['choices'], ('findings', 'impression')):
            with self.subTest(choice['label']):
                after = draft.evaluate(draft.then(acts, dict(choice['op'])))
                self.assertEqual({after.find_sentence(sentence_id)[0].section for position in card['used_positions']
                                  for sentence_id in after.printed.get(position, [])}, {kept})

    def test_printed_in_three_places_its_one_leave_it_out_names_all_three(self):
        draft = plain(*THREE_PLACES)
        card = used_cards(draft.evaluate())[0]
        self.assertEqual([choice['label'] for choice in card['choices']],
                         ['Keep it in the note',
                          'Leave it out of all 3 places: Findings, item 1; Impression, item 1; Additional comments'])
        after = draft.evaluate(draft.then([], {'op': 'decide', 'start': card['start'], 'end': card['end'],
                                               'choice': 'leave_out'}))
        self.assertFalse([position for position in card['used_positions'] if after.printed.get(position)])

    def test_two_places_named_alike_are_told_apart_by_their_words(self):
        draft = plain(*TWO_IN_ONE_ITEM)
        card = used_cards(draft.evaluate())[0]
        self.assertEqual([choice['label'] for choice in card['choices']],
                         ['Keep it in the note',
                          'Leave it out of “…erythema.” (Findings, item 1) and “…erythema in the sigmoid.” '
                          '(Findings, item 1)'])

    def test_printed_in_one_place_its_card_names_it_and_leave_it_out_is_that_places(self):
        draft = plain(*ONE_PLACE)
        card = used_cards(draft.evaluate())[0]
        self.assertEqual(card['choices'], [{'choice': 'put_back', 'label': 'Keep it in the note'},
                                           {'choice': 'leave_out', 'label': 'Leave it out of Findings, item 1'}])
        acts = draft.then([], {'op': 'decide', 'start': card['start'], 'end': card['end'], 'choice': 'leave_out'})
        self.assertEqual(acts[-1][4], 'leave_out')  # release 4.2's act, unchanged where the card names one place

    def test_r11_view_3_the_identifier_card_names_its_own_button(self):
        draft = plain(*IDENTIFIER)
        card = used_cards(draft.evaluate())[0]
        labels = [choice['label'] for choice in card['choices']]
        self.assertEqual(labels, ["This is not the patient's identity: keep it", 'Leave out of Indication'])

    def test_every_press_changes_only_what_its_card_names(self):
        for case in (TWO_PLACES, ONE_PLACE, IDENTIFIER):
            draft = plain(*case)
            with self.subTest(case[0]):
                evaluation = draft.evaluate()
                review = evaluation.review()
                presses = []
                for entry in review['not_in_note'] + review['used_and_set_aside']:
                    if entry['decided']:
                        continue
                    for choice in entry['choices']:
                        op = {'op': 'decide', 'start': entry['start'], 'end': entry['end'], 'choice': choice['choice']}
                        if choice['choice'] == 'put_back' and entry['offers']:
                            presses += [(f"{choice['label']} into {offer['section_title']}",
                                         dict(op, sentence=offer['sentence']), entry) for offer in entry['offers']]
                        else:
                            presses.append((choice['label'], op, entry))
                self.assertTrue(presses)
                for label, op, entry in presses:
                    after = draft.evaluate(draft.then([], op))
                    changed = [sentence for sentence in evaluation.dictated()
                               if sentence.positions != (after.find_sentence(sentence.id) or (0, 0, sentence))[2]
                               .positions]
                    for sentence in changed:
                        item = evaluation.find_sentence(sentence.id)[0]
                        title = evaluation.template.section[item.section]['title']
                        self.assertIn(title, label, (label, entry['words']))


    def test_a_stored_leave_out_of_reads_replay_wherever_it_names(self):
        # the lead's D885 (3) - moved from B6i's 'read only where its words print': B6i's per-place act, offered by no
        # released code, reads 'replay' naming a place its words print in, another place, or none
        draft = plain(*TWO_PLACES)
        evaluation = draft.evaluate()
        entry = used_cards(evaluation)[0]
        printing = [sentence.id for sentence in evaluation.dictated() if set(entry['used_positions']) & sentence.positions]
        other = next((sentence.id for sentence in evaluation.dictated() if sentence.id not in printing), 'no-other')
        self.assertEqual(len(printing), 2)
        for sentence_id in (printing[0], printing[1], other, 'no-such-sentence'):
            with self.subTest(sentence_id):
                forged = [('decision', 1, entry['start'], entry['end'], 'leave_out_of',
                           {'after_edit': 0, 'sentence': sentence_id})]
                replayed = draft.evaluate(forged)
                self.assertFalse(replayed.readable)
                self.assertEqual(replayed.reason, 'replay')

    def test_a_leave_out_of_choice_is_refused_choice_with_or_without_a_sentence(self):
        # the lead's D885 (3) - moved from B6i's 'sent with a sentence too: refused shape' (its id was then a choice)
        draft = plain(*TWO_PLACES)
        evaluation = draft.evaluate()
        card = used_cards(evaluation)[0]
        printing = [sentence.id for sentence in evaluation.dictated() if set(card['used_positions']) & sentence.positions]
        for extra in ({}, {'sentence': printing[0]}):
            with self.subTest(extra=extra):
                with self.assertRaises(checks.OpRefused) as refused:
                    checks.validate_op(evaluation, {'op': 'decide', 'start': card['start'], 'end': card['end'],
                                                    'choice': f'leave_out_of:{printing[0]}', **extra})
                self.assertEqual(refused.exception.code, 'choice')

    def test_a_stored_release_42_leave_out_of_two_places_replays_as_release_42_replays_it(self):
        # a decision release 4.2 stored on such an entry (its plain Leave it out, offered before B6i): replayed here as
        # release 4.2's and 4.3's code replays it - the words out of every sentence printing them (the body pinned from
        # the 4.2 and 4.3 archives' own replay, scratch/b6j logs/s3-replay-archives.log)
        draft = plain(*TWO_PLACES)
        evaluation = draft.evaluate()
        entry = used_cards(evaluation)[0]
        stored = [('decision', 1, entry['start'], entry['end'], 'leave_out', {'after_edit': 0})]
        replayed = draft.evaluate(stored)
        self.assertTrue(replayed.readable, replayed.reason)
        self.assertEqual(body(replayed), RELEASE_42_TWO_PLACES_BODY)


class EveryQuoteKeepsTheWordThatTellsItApartTests(Honest):
    """R11-VIEW-2: the refuter's three_way and four_cross, the verifier's four sentences, and two choices (R10-VIEW-1's
    shape: the words that tell them apart still come first)."""

    CASES = {
        'three_way': ['Left vein compressible.', 'Right vein compressible.', 'Left vein incompressible above the knee.'],
        'four_cross': ['Left vein compressible.', 'Right vein compressible.', 'Left vein incompressible above the knee.',
                       'Right vein incompressible above the knee.'],
        'four_sentences': ['Right common femoral vein compressible.', 'Left common femoral vein compressible.',
                           'Right common femoral vein with reflux.', 'Left popliteal vein compressible.'],
        'two_alike_starts': ['Common femoral vein compressible.', 'Common femoral vein with reflux.'],
        'b6h_three': ['Needle placed under ultrasound.', 'Needle passed under ultrasound.',
                      'Under ultrasound with no bleeding.'],
    }

    def quote(self, label):
        inside = label[label.index('“') + 1:label.index('”')]
        return inside[1:] if inside.startswith('…') else inside

    def test_no_quote_hides_a_word_that_tells_it_from_an_alike_choice(self):
        where = 'Description of the procedure'
        for name, texts in self.CASES.items():
            with self.subTest(name):
                labels = checks.apart_labels([(where, text) for text in texts])
                self.assertEqual(len(set(labels)), len(labels), labels)
                for index, text in enumerate(texts):
                    quoted = self.quote(labels[index]).split()
                    words = text.split()
                    start = len(words) - len(quoted)
                    self.assertEqual(words[start:], quoted, labels[index])
                    others = [other_text.split() for other, other_text in enumerate(texts) if other != index]
                    for theirs in others:  # every alike choice is told apart by a word the quote keeps
                        self.assertTrue(any(at >= len(theirs) or theirs[at] != words[at]
                                            for at in range(start, len(words))), (labels[index], theirs))
                    telling = [at for at in range(len(words))
                               if all(at >= len(theirs) or theirs[at] != words[at] for theirs in others)]
                    if telling:  # it starts at the first word that tells it from EVERY alike choice
                        self.assertEqual(start, telling[0], labels[index])
                    else:  # none does: from the first word at which it parts from ANY of them
                        self.assertEqual(start, min(next((at for at, (a, b) in enumerate(zip(words, theirs)) if a != b),
                                                        min(len(words), len(theirs))) for theirs in others),
                                         labels[index])

    def test_two_choices_still_quote_from_the_word_that_parts_them(self):
        labels = checks.apart_labels([('Deep veins', 'Common femoral vein compressible.'),
                                      ('Deep veins', 'Common femoral vein with reflux.')])
        self.assertEqual(labels, ['Keep it in “…compressible.” (Deep veins)', 'Keep it in “…with reflux.” (Deep veins)'])
