"""AN ANSWER TOUCHES ONLY WHAT ITS CARD NAMES, IN A NOTE WITHOUT A TABLE TOO; EVERY CHOICE'S QUOTE KEEPS THE WORD THAT
TELLS IT APART; A CARD NAMES ONLY BUTTONS IT HAS (lane B's B6i: the lead's D879 (I2), and round 11's R11-VIEW-2 and
R11-VIEW-3).

(I2) A used entry's card - the writer's set-aside words that a sentence also prints - names the place its Leave it out
     takes them out of ('Leave it out of Findings, item 1': printed in one place, release 4.2's act); printed in two or
     more places, it is offered a Leave it out of each place ('leave_out_of:<sentence>', each its own id, each taking
     them out of the place it names alone) and never a plain Leave it out. That act is stored as a kind release 4.2's and
     4.3's replay refuses ('leave_out_of'), so after a switch-back their code reads such a draft unreadable and never
     signs it otherwise.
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


# the writer set aside the stutter and both a finding and the impression cite its words: both print its first copy
TWO_PLACES = (('Mild erythema mild erythema.',),
              {'findings': [[[('S1', 'Mild erythema')]]], 'impression': [[[('S1', 'mild erythema.')]]]},
              [aside('S1', 'Mild erythema mild erythema.', kept_as=[('S1', 'mild erythema.')])])
# the same words printed by the finding alone
ONE_PLACE = (('Mild erythema mild erythema.',), {'findings': [[[('S1', 'Mild erythema')]]]},
             [aside('S1', 'Mild erythema mild erythema.', kept_as=[('S1', 'mild erythema.')])])
# R11-VIEW-3's shape: the indication prints the words the writer set aside as the patient's identity
IDENTIFIER = (('Screening colonoscopy.', 'The record number is nine nine one.'),
              {'indication': [[[('S1', 'Screening colonoscopy.')], [('S2', 'The record number is nine nine one.')]]]},
              [aside('S2', 'The record number is nine nine one.', why='identifier')])


class AUsedEntryNamesEveryPlaceTests(Honest):
    def test_printed_in_two_places_it_is_offered_once_per_place_never_a_plain_leave_it_out(self):
        draft = plain(*TWO_PLACES)
        evaluation = draft.evaluate()
        cards = used_cards(evaluation)
        self.assertEqual(len(cards), 1)
        card = cards[0]
        self.assertEqual([choice['label'] for choice in card['choices']],
                         ['Keep it in the note', 'Leave it out of Findings, item 1', 'Leave it out of Impression, item 1'])
        self.assertEqual(sorted(card), sorted(['id', 'start', 'end', 'positions', 'words', 'kind', 'reason', 'reason_label',
                                               'decided', 'decision', 'choices', 'offers', 'kept_as', 'kept_as_words',
                                               'used_positions', 'within']), 'release 4.2\'s keys, none added')
        with self.assertRaises(checks.OpRefused):
            checks.validate_op(evaluation, {'op': 'decide', 'start': card['start'], 'end': card['end'],
                                            'choice': 'leave_out'})
        before = body(evaluation)
        for kept, choice in (('impression', card['choices'][1]), ('findings', card['choices'][2])):
            with self.subTest(choice['label']):
                acts = draft.then([], {'op': 'decide', 'start': card['start'], 'end': card['end'],
                                       'choice': choice['choice']})
                after = draft.evaluate(acts)
                self.assertTrue(after.readable, after.reason)
                printing = {after.find_sentence(sentence_id)[0].section for sentence_id in
                            after.printed.get(card['start'], [])}
                self.assertEqual(printing, {kept})  # the words left only the place the answer named
                self.assertNotEqual(body(after), before)
                stored = acts[-1]
                self.assertEqual(stored[4], 'leave_out_of')
                self.assertEqual(stored[5]['sentence'], choice['choice'].split(':', 1)[1])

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


    def test_a_stored_leave_out_of_is_read_only_where_its_words_print(self):
        # a stored Leave it out of naming a sentence its words do not print in, or no sentence, is no act this release
        # makes: the draft reads 'replay', never a silent no-op or a removal elsewhere
        draft = plain(*TWO_PLACES)
        card = used_cards(draft.evaluate())[0]
        acts = draft.then([], {'op': 'decide', 'start': card['start'], 'end': card['end'],
                               'choice': card['choices'][1]['choice']})
        self.assertTrue(draft.evaluate(acts).readable)
        identifier = plain(*IDENTIFIER)
        evaluation = identifier.evaluate()
        entry = used_cards(evaluation)[0]
        other = next(sentence.id for sentence in evaluation.dictated()
                     if not set(entry['positions']) & sentence.positions)
        for sentence_id in (other, 'no-such-sentence'):
            with self.subTest(sentence_id):
                forged = [('decision', 1, entry['start'], entry['end'], 'leave_out_of',
                           {'after_edit': 0, 'sentence': sentence_id})]
                replayed = identifier.evaluate(forged)
                self.assertFalse(replayed.readable)
                self.assertEqual(replayed.reason, 'replay')

    def test_a_leave_out_of_sent_with_a_sentence_too_is_refused(self):
        draft = plain(*TWO_PLACES)
        evaluation = draft.evaluate()
        card = used_cards(evaluation)[0]
        choice = card['choices'][1]['choice']
        self.assertTrue(choice.startswith('leave_out_of:'), card['choices'])  # the place is in the id
        with self.assertRaises(checks.OpRefused) as refused:
            checks.validate_op(evaluation, {'op': 'decide', 'start': card['start'], 'end': card['end'],
                                            'choice': choice, 'sentence': choice.split(':', 1)[1]})
        self.assertEqual(refused.exception.code, 'shape')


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
