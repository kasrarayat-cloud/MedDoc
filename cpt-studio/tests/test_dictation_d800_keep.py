"""D800 (1), the lead's, after lane B's combined refutation (refute-r3/RESULT.json: SELFCORR-1, -2 and -3 HIGH,
SELFCORR-4 LOW): "Keep this one" is REMOVED from the entries of the list, for every note, tables or not. It was the one
act that deleted printed words found by a text search - the kept copy its link located - and three rounds of location
rules (release 4.2's first claimed copy, D792 (3)'s copy after the correction) each changed a value other than the one
corrected: a filler inside the replacement linked a LATER copy (another row's diameter, the second polyp's size), and a
kept copy printed across two cells took the second cell's words. The act shared one op with a repetition's entry, so it
goes from those too: the op is no longer offered, taken, drawn or named in the contract.

What stays, by the decision: "Keep the printed one" (Leave it out) and "Keep both" (Put it back, into release 4.2's
places: the sentence printing the word just before the listed words, or the one printing the word just after, each
named on its button); the kept words are still shown, as words. The doctor who wants the first version types it, by
the Edit of the value - his own words, local and visible.

A Keep this one stored in a draft before the upgrade (release 4.2's page, or this branch's before D800) is READ AS NOT
MADE: the replay passes over it (dictation.note.checks.Evaluation._apply_decision), so its entry is open again - a
must-act item, its two choices offered - and the note prints as it did before that decision, every other act of his
standing. Its result is never replayed: its link may name another copy than the one it named when he chose it
(D792 (3) moved the rule between release 4.2 and this release), and the act is the defect. Nothing is signed until he
decides that entry again (Sign refuses while it is open). The decision row itself stays as it was stored.

Each test fails on 731cb2be9 (the branch before D800). Made-up words only, every shape the refuters named in words of
my own; no provider call (pure checks, and lane N's routes with replayed answers).

Since the lead's D811 (2) (lane B's B5) a correction said inside a table row's part is no entry answered one by one: its
words are the row item's - one item for the row's left-out words, answered Keep the row as printed, Edit a cell (typed),
Delete the row or Add a row - and it holds no cell. So in the table shapes the entry shows no choice and the acts that
answer it are the row item's; what D800 (1) holds stays held on them: no Keep this one, no act changes a value but the
one it names, a stored Keep this one read as not made (its row item open again). The note-without-a-table shapes and the
repetition are as they were.
"""
import copy
import json

from django.test import SimpleTestCase

from dictation import library
from dictation import models as dm
from dictation.note import checks
from tests import dictation_note_support as ns
from tests.test_dictation_checks import answered
from tests.test_dictation_line_check_principles import rows_checked
from tests.test_dictation_tables_repair2 import (ONE, cell, duplex_answer, multi, row_lines, session, sentence, src,
                                                 unanswerable)
from tests.dictation_table_support import AutomaticRowCheck  # D833 (B): (A) is tested with its gate on

CONTRACT_PATH = 'ops/verification/dictation-contract.json'


def aside(segment, words, why='filler', kept_as=()):
    return {'segment': segment, 'words': words, 'why': why, 'kept_as': [src(segment, each) for each in kept_as]}


SECTIONS = {'study': [[sentence('S1', ONE[0])]], 'deep': [[sentence('S2', ONE[1])]],
            'impression': [[sentence('S5', ONE[5])]]}
PERFORATOR = [[cell('perforator', 'S4', 'Perforator at the lower calf'), cell('diameter', 'S4', 'three millimeters'),
               cell('reflux', 'S4', 'with reflux.')]]

# SELFCORR-1's shape: row 2's diameter corrected with a filler inside its replacement ("nine, uh, millimeters") and
# the same words said whole in row 3 - on 731cb2be9 the link took ROW 3's copy, and Keep this one put "four," there
FILLER_S3 = ('Great saphenous vein at the junction five millimeters with reflux, above knee four, I mean, nine, uh, '
             'millimeters no reflux, below knee nine millimeters with reflux of three seconds.')
FILLER_TEXTS = ONE[:2] + (FILLER_S3, ONE[4], ONE[5])  # "four," 29, "I mean," 30-31, "uh," 33, row 3's copy 39-40


def filler_table():
    return duplex_answer(FILLER_TEXTS, SECTIONS, [
        [cell('vein', 'S3', 'Great saphenous vein at the junction'), cell('diameter', 'S3', 'five millimeters'),
         cell('reflux', 'S3', 'with reflux,')],
        [cell('vein', 'S3', 'above knee'), multi('diameter', ('S3', 'nine,'), ('S3', 'millimeters')),
         cell('reflux', 'S3', 'no reflux,')],
        [cell('vein', 'S3', 'below knee'), cell('diameter', 'S3', 'nine millimeters'),
         cell('reflux', 'S3', 'with reflux of three seconds.')]], PERFORATOR,
        set_aside=[aside('S3', 'four,', 'self_correction', ['nine millimeters']), aside('S3', 'I mean,'),
                   aside('S3', 'uh,')])


# SELFCORR-2's shape, a note WITHOUT a table (lane N's PLAIN template; release 4.2 too): the first polyp's size
# corrected with a filler inside its replacement, the second polyp's same size said whole after it - on 731cb2be9 (and
# release 4.2) Keep this one deleted the second polyp's size and printed "three," beside the first
POLYPS = 'Two polyps were seen, one of three, I mean, five, uh, millimeters and one of five millimeters.'
# "three," 6, "I mean," 7-8, "five," 9, "uh," 10, the second polyp's "five millimeters." 15-16


def polyps_raw():
    findings = [[ns.sentence(ns.src('S1', 'Two polyps were seen, one of'), ns.src('S1', 'five,'),
                             ns.src('S1', 'millimeters and one of five millimeters.'))]]
    return ns.answer({'findings': findings}, set_aside=[
        ns.aside('S1', 'three,', why='self_correction', kept_as=[ns.src('S1', 'five millimeters')]),
        ns.aside('S1', 'I mean,'), ns.aside('S1', 'uh,')])


def polyps():
    return ns.Session(polyps_raw(), [POLYPS])


TWO_COLUMN_SECTIONS = {'study': [[sentence('S1', ONE[0])]], 'deep': [[sentence('S2', ONE[1])]],
                       'impression': [[sentence('S6', ONE[5])]]}
TWO_COLUMN_PERFORATOR = [[cell('perforator', 'S5', 'Perforator at the lower calf'),
                          cell('diameter', 'S5', 'three millimeters'), cell('reflux', 'S5', 'with reflux.')]]
ROW_TWO = [cell('vein', 'S4', 'Below knee'), cell('diameter', 'S4', 'four point two millimeters'),
           cell('reflux', 'S4', 'no reflux.')]
# SELFCORR-3's shape: the kept words print across two cells (Diameter, then the start of Reflux) - on 731cb2be9 Keep
# this one took "with reflux" out of Reflux and printed the corrected words, reflux and all, under Diameter
ACROSS_S3 = ('Great saphenous vein at the junction three millimeters with reflux, I mean, eight millimeters with reflux '
             'of one second.')
ACROSS_TEXTS = ONE[:2] + (ACROSS_S3, ONE[3], ONE[4], ONE[5])  # corrected 23-26, "I mean," 27-28, kept 29-32


def across_table():
    return duplex_answer(ACROSS_TEXTS, TWO_COLUMN_SECTIONS, [
        [cell('vein', 'S3', 'Great saphenous vein at the junction'), cell('diameter', 'S3', 'eight millimeters'),
         cell('reflux', 'S3', 'with reflux of one second.')], ROW_TWO], TWO_COLUMN_PERFORATOR,
        set_aside=[aside('S3', 'three millimeters with reflux,', 'self_correction', ['eight millimeters with reflux']),
                   aside('S3', 'I mean,')])


# SELFCORR-4's shape: one word kept inside a cell - on 731cb2be9 Keep this one printed "three, millimeters" and held
# the cell joined with no way out but retyping it
INSIDE_S3 = 'Great saphenous vein at the junction three, I mean, eight millimeters with reflux of one second.'
INSIDE_TEXTS = ONE[:2] + (INSIDE_S3, ONE[3], ONE[4], ONE[5])  # "three," 23, "I mean," 24-25, "eight" 26


def inside_table():
    return duplex_answer(INSIDE_TEXTS, TWO_COLUMN_SECTIONS, [
        [cell('vein', 'S3', 'Great saphenous vein at the junction'), cell('diameter', 'S3', 'eight millimeters'),
         cell('reflux', 'S3', 'with reflux of one second.')], ROW_TWO], TWO_COLUMN_PERFORATOR,
        set_aside=[aside('S3', 'three,', 'self_correction', ['eight']), aside('S3', 'I mean,')])


# A repetition's entry shared the op: "advanced advanced", the second set aside, kept as the first
ADVANCED = 'The scope was advanced advanced to the cecum.'


def advanced():
    return ns.Session(ns.answer({'findings': [[ns.sentence(ns.src('S1', 'The scope was advanced'),
                                                           ns.src('S1', 'to the cecum.'))]]},
                                set_aside=[ns.aside('S1', 'advanced', why='repetition',
                                                    kept_as=[ns.src('S1', 'advanced')])]), [ADVANCED])


# name: (a fresh session, the corrected words' entry [start, end), its words, the kept words the entry shows)
CASES = {
    'a filler inside the replacement, its words said whole in a later row (SELFCORR-1)':
        (lambda: session(filler_table(), FILLER_TEXTS), (29, 30), 'four,', 'nine millimeters'),
    'a filler inside the replacement in a note without a table (SELFCORR-2)':
        (polyps, (6, 7), 'three,', 'five millimeters.'),
    'the kept words across two cells (SELFCORR-3)':
        (lambda: session(across_table(), ACROSS_TEXTS), (23, 27), 'three millimeters with reflux,',
         'eight millimeters with reflux'),
    'one word kept inside a cell (SELFCORR-4)':
        (lambda: session(inside_table(), INSIDE_TEXTS), (23, 24), 'three,', 'eight'),
    'a repetition': (advanced, (4, 5), 'advanced', 'advanced'),
}


def decide(work, start, end, choice, sentence_id=None):
    op = {'op': 'decide', 'start': start, 'end': end, 'choice': choice}
    if sentence_id:
        op['sentence'] = sentence_id
    return work.do(op)


def texts(evaluation) -> dict:
    """{sentence id: the words it prints} of every sentence of the note - a cell's as a cell prints them."""
    out = {}
    for key in evaluation.template.section_keys:
        for item in evaluation.sections[key]:
            for each in item.sentences:
                out[each.id] = evaluation.sentence_text(each)
    return out


def every_act(shown) -> list:
    """(choice, the sentence its button names or None) for every act the page offers on the entry ``shown`` - Put it
    back once for each place offered, each other choice once - as the review gives them."""
    acts = []
    for choice in shown['choices']:
        if choice['choice'] == 'put_back' and shown['offers']:
            acts += [('put_back', offer['sentence']) for offer in shown['offers']]
        else:
            acts.append((choice['choice'], None))
    assert acts and ('leave_out', None) in acts, shown
    return acts


def row_item_of(evaluation, start, end):
    """D811 (2): the open row item whose part holds the entry [start, end), or None (an entry of a note without a
    table)."""
    return next((item for item in evaluation.open if item['kind'] == checks.LEFT_OUT
                 and set(range(start, end)) & set(item['left_out'])), None)


def answers(evaluation, start, end) -> list:
    """(op, what it names: a sentence id, a row id, or None) for every act that answers the entry [start, end): its own
    choices (every_act: Put it back once a place offered, Leave it out) - or, for words a row item answers (D811 (2)),
    that item's: Keep the row as printed, each Edit of a cell (a typed value), Delete the row."""
    item = row_item_of(evaluation, start, end)
    if item is None:
        return [({'op': 'decide', 'start': start, 'end': end, 'choice': choice, **({'sentence': named} if named else {})},
                 named) for choice, named in every_act(entry_shown(evaluation, start, end))]
    shown = next(each for each in evaluation.review()['items'] if each['id'] == item['id'])
    out = []
    for choice in shown['choices']:
        op = dict(choice['op'], **({choice['text']: 'typed value'} if choice['text'] else {}))
        if op['op'] == 'add_row':
            continue  # the table's own Add a row: a row of his typed words, changing no word printed
        out.append((op, op.get('sentence') or op.get('item')))
    assert out and any(op['op'] == checks.KEEP_PRINTED for op, _ in out), shown
    return out


def entry_shown(evaluation, start, end):
    return next(shown for shown in evaluation.review()['not_in_note'] + evaluation.review()['used_and_set_aside']
                if (shown['start'], shown['end']) == (start, end))


class KeepThisOneIsNoChoiceTests(AutomaticRowCheck, SimpleTestCase):
    """The entries of a self-correction and of a repetition offer exactly Keep both and Keep the printed one, show the
    kept words as words, and refuse Keep this one as a choice not offered (409 choice, nothing appended) - on each shape
    the refuters found, and on a repetition, which shared the op."""
    maxDiff = None

    def setUp(self):
        self.addCleanup(library._loaded.clear)

    def test_each_entry_offers_keep_both_and_keep_the_printed_one_only(self):
        for name, (made, (start, end), words, kept) in CASES.items():
            with self.subTest(name):
                evaluation = made().evaluation()
                shown = entry_shown(evaluation, start, end)
                self.assertEqual(shown['words'], words)
                self.assertEqual(shown['kept_as_words'], kept, 'the kept words are still shown, as words')
                item = row_item_of(evaluation, start, end)
                if item is not None:  # D811 (2): inside a table row's part, its row item's - no choice of its own
                    self.assertEqual((shown['choices'], shown['within']), ([], item['id']))
                    self.assertEqual(evaluation.choices(ns.entry(evaluation, start, end)), [])
                    self.assertIn(item['id'], [opened['id'] for opened in evaluation.open], 'must act, as its row item')
                    continue
                self.assertEqual(shown['choices'], [{'choice': 'put_back', 'label': 'Keep both'},
                                                    {'choice': 'leave_out', 'label': 'Keep the printed one'}])
                self.assertEqual(evaluation.choices(ns.entry(evaluation, start, end)), ['put_back', 'leave_out'])
                self.assertIn(f'entry:{start}:{end}', [item['id'] for item in evaluation.open], 'must act, as before')

    def test_keep_this_one_is_refused_as_a_choice_not_offered_and_nothing_is_appended(self):
        for name, (made, (start, end), _words, _kept) in CASES.items():
            with self.subTest(name):
                work = made()
                self.assertEqual(work.refused({'op': 'decide', 'start': start, 'end': end, 'choice': 'keep_this_one'}),
                                 'choice')
                self.assertEqual(work.acts, [])


class NoActChangesAValueButTheOneHeNamesTests(AutomaticRowCheck, SimpleTestCase):
    """SELFCORR-1 to -4's inputs, and the repetition's: every act left on the entry changes no value but the one it
    names on its button - Keep the printed one changes nothing printed; Keep both puts the words into the one sentence
    or cell named, and every other sentence prints as before - so a later copy (row 3's diameter, the second polyp's
    size) and the next cell (Reflux) are never touched. The first version is his to type: his Edit of the value changes
    that value alone. Every must-act item keeps an act (FID-1)."""
    maxDiff = None

    def setUp(self):
        self.addCleanup(library._loaded.clear)

    def test_each_act_on_the_entry_changes_only_what_its_button_names(self):
        for name, (made, (start, end), _words, _kept) in CASES.items():
            as_read = made().evaluation()
            before = texts(as_read)
            for op, named in answers(as_read, start, end):
                with self.subTest(name, op=op['op'], named=named):
                    after = made().do(op)
                    changed = {sid for sid, words in texts(after).items() if before.get(sid) != words}
                    row = as_read.find_item(named) if op['op'] == 'delete_item' else None
                    self.assertEqual(changed, {named} if named and row is None else set(), (before, texts(after)))
                    if op['op'] == 'decide' and named:  # Keep both: the corrected words print in the sentence named
                        self.assertTrue(set(range(start, end)) <= after.find_sentence(named)[2].positions)
                    self.assertEqual(unanswerable(after), [])

    def test_the_later_copy_and_the_next_cell_keep_their_dictated_words_whatever_he_chooses(self):
        cases = {
            'row 3 keeps its diameter': (lambda: session(filler_table(), FILLER_TEXTS), (29, 30),
                                         lambda e: row_lines(e)[2],
                                         'Vein and segment: below knee; Diameter: nine millimeters; Reflux: with reflux '
                                         'of three seconds.'),
            'the second polyp keeps its size': (polyps, (6, 7), lambda e: ns.texts_of(e, 'findings')[0][-30:],
                                                'and one of five millimeters.'),
            'Reflux keeps its words': (lambda: session(across_table(), ACROSS_TEXTS), (23, 27),
                                       lambda e: row_lines(e)[0].split('; Reflux: ')[1], 'with reflux of one second.'),
        }
        for name, (made, (start, end), read, expected) in cases.items():
            evaluation = made().evaluation()
            self.assertTrue(read(evaluation).endswith(expected), name)
            for op, named in answers(evaluation, start, end):
                if op['op'] == 'delete_item':
                    continue  # D811 (2): the row item's Delete the row takes the row it names, as its button says
                if op['op'] == 'edit' and name == 'Reflux keeps its words' \
                        and evaluation.find_sentence(named)[2].column == 'reflux':
                    continue  # the row item's Edit of Reflux changes Reflux, as its button says
                with self.subTest(name, op=op['op'], named=named):
                    after = made().do(op)
                    self.assertTrue(read(after).endswith(expected), (op, read(after)))

    def test_his_edit_of_the_value_is_how_the_first_version_is_kept_and_it_changes_that_value_alone(self):
        work = session(filler_table(), FILLER_TEXTS)
        item = row_item_of(work.evaluation(), 29, 30)  # D811 (2): the correction and the two fillers are row 2's item's
        decided = work.do({'op': checks.KEEP_PRINTED, 'part': item['part'], 'text': item['text']})
        diameter = next(each for each in decided.sections['superficial'][1].sentences if each.column == 'diameter')
        before = texts(decided)
        edited = work.do({'op': 'edit', 'sentence': diameter.id, 'text': 'four millimeters'})
        self.assertEqual({sid for sid, words in texts(edited).items() if before.get(sid) != words}, {diameter.id})
        self.assertEqual(row_lines(edited)[1], 'Vein and segment: above knee; Diameter: four millimeters; Reflux: no reflux,')
        self.assertEqual(row_lines(edited)[2], 'Vein and segment: below knee; Diameter: nine millimeters; Reflux: with '
                                               'reflux of three seconds.')
        polyp = polyps()
        for start, end in ((6, 7), (7, 9), (10, 11)):
            decide(polyp, start, end, 'leave_out')
        edited = polyp.do({'op': 'edit', 'sentence': 's1',
                           'text': 'Two polyps were seen, one of three millimeters and one of five millimeters.'})
        self.assertEqual(ns.texts_of(edited, 'findings'),
                         ['1. Two polyps were seen, one of three millimeters and one of five millimeters.'])

    def test_a_word_kept_inside_a_cell_leaves_no_false_join_and_the_note_signs(self):
        """SELFCORR-4: with Keep the printed one the cell prints its dictated words as one run, no joined item opens,
        and once the rest is answered and the rows are checked the note can be signed."""
        work = session(inside_table(), INSIDE_TEXTS)
        item = row_item_of(work.evaluation(), 23, 24)  # D811 (2): row 1's item: its left-out words kept out
        decided = work.do({'op': checks.KEEP_PRINTED, 'part': item['part'], 'text': item['text']})
        self.assertEqual(row_lines(decided)[0], 'Vein and segment: Great saphenous vein at the junction; Diameter: eight '
                                                'millimeters; Reflux: with reflux of one second.')
        self.assertNotIn('joined', [item['kind'] for item in decided.open])
        self.assertNotIn('joined', [item['kind'] for item in answered(work).open])  # the rest answered, one act each
        checked = rows_checked(work)
        self.assertTrue(checked.can_sign(), [item['id'] for item in checked.open])


def stored_keep_this_one(work, start, end):
    """A Keep this one decision as release 4.2's page (or this branch's before D800) stored it - by the entry's positions,
    after the last edit - appended to ``work``'s acts without validation (the page no longer offers it)."""
    work.decisions += 1
    work.acts.append(('decision', work.decisions, start, end, 'keep_this_one', {'after_edit': work.edits}))


class AKeepThisOneStoredBeforeTheUpgradeIsReadAsNotMadeTests(AutomaticRowCheck, SimpleTestCase):
    """A draft that holds a Keep this one stored before D800 reads (never unreadable, never an exception), and that
    decision is read as not made: its entry is open again with its two choices, the note prints as before it, and every
    other act of his stands - so its result, which may name another copy than the one he saw, is never printed or
    signed; he decides the entry again before Sign."""
    maxDiff = None

    def setUp(self):
        self.addCleanup(library._loaded.clear)

    def test_the_draft_reads_as_before_that_decision_and_the_entry_asks_again(self):
        for name, (made, (start, end), _words, _kept) in CASES.items():
            with self.subTest(name):
                as_read = made().evaluation()
                work = made()
                stored_keep_this_one(work, start, end)
                evaluation = work.evaluation()
                self.assertTrue(evaluation.readable, evaluation.reason)
                self.assertIsNone(ns.entry(evaluation, start, end).decision)
                self.assertEqual(texts(evaluation), texts(as_read))
                self.assertEqual(evaluation.composition, as_read.composition)
                item = row_item_of(evaluation, start, end)  # D811 (2): in a table, asked again as its row item's
                self.assertIn(item['id'] if item is not None else f'entry:{start}:{end}',
                              [opened['id'] for opened in evaluation.open])
                if item is not None:
                    self.assertIn(start, item['positions'])
                self.assertEqual(entry_shown(evaluation, start, end)['choices'],
                                 entry_shown(as_read, start, end)['choices'])
                self.assertNotIn('not_kept', [shown['reason'] for shown in evaluation.review()['not_in_note']])

    def test_his_other_acts_stand_and_his_new_choice_decides_the_entry(self):
        work = polyps()
        stored_keep_this_one(work, 6, 7)
        work.do({'op': 'decide', 'start': 7, 'end': 9, 'choice': 'leave_out'})  # "I mean,", after the upgrade
        evaluation = work.do({'op': 'decide', 'start': 6, 'end': 7, 'choice': 'leave_out'})  # Keep the printed one
        self.assertTrue(evaluation.readable, evaluation.reason)
        self.assertEqual(ns.entry(evaluation, 6, 7).decision[1], 'leave_out')
        self.assertEqual(ns.entry(evaluation, 7, 9).decision[1], 'leave_out')
        self.assertEqual(ns.texts_of(evaluation, 'findings'),
                         ['1. Two polyps were seen, one of five, millimeters and one of five millimeters.'])
        table = session(filler_table(), FILLER_TEXTS)
        stored_keep_this_one(table, 29, 30)
        # D811 (2): in a table the entry is its row item's again - asked, never decided one by one, holding no cell
        item = row_item_of(table.evaluation(), 29, 30)
        self.assertIn(29, item['positions'])
        self.assertEqual(table.refused({'op': 'decide', 'start': 29, 'end': 30, 'choice': 'put_back',
                                        'sentence': item['sentences'][0]}), 'choice')
        after = table.do({'op': checks.KEEP_PRINTED, 'part': item['part'], 'text': item['text']})
        self.assertNotIn(item['id'], [opened['id'] for opened in after.open])
        self.assertEqual(row_lines(after)[1], 'Vein and segment: above knee; Diameter: nine, millimeters; Reflux: '
                                              'no reflux,')
        self.assertEqual(row_lines(after)[2], 'Vein and segment: below knee; Diameter: nine millimeters; Reflux: with '
                                              'reflux of three seconds.')


NoteRouteCase = ns.make_route_case()


class AStoredKeepThisOneThroughTheRoutesTests(NoteRouteCase):
    """The same through lane N's routes: a draft whose NoteDecision rows hold a Keep this one (stored as release 4.2's
    page stored it) reads, shows the entry open with its two choices, refuses Sign while it is open, takes his new
    choice, and leaves the stored row as it was."""

    def setUp(self):
        super().setUp()
        self.lanes.templates[(ns.PLAIN['id'], ns.PLAIN['version'])] = ns.PLAIN  # the draft is the PLAIN template's

    def test_the_review_reads_sign_waits_for_his_new_choice_and_the_old_row_stays(self):
        dictation, draft = ns.review_dictation(self.membership, polyps_raw(), [POLYPS], template=ns.PLAIN)
        old = dm.NoteDecision.objects.create(draft=draft, start=6, end=7, choice='keep_this_one',
                                             data={'after_edit': 0}, decided_by=self.user)
        payload = self.payload(dictation)
        self.assertTrue(payload['readable'], payload)
        entry = next(shown for shown in payload['not_in_note'] if shown['id'] == '6:7')
        self.assertEqual((entry['decided'], [choice['choice'] for choice in entry['choices']]),
                         (False, ['put_back', 'leave_out']))
        self.assertIn('entry:6:7', [item['id'] for item in payload['open']])
        self.assertIn('1. Two polyps were seen, one of five, millimeters and one of five millimeters.',
                      payload['shown_text'].split('\n'), 'the note as before that decision: the second polyp keeps its size')
        sign = self.post(dictation, 'sign', {'shown_sha256': payload['shown_sha256']})
        self.assertEqual((sign.status_code, self.refusal(sign)), (409, 'open'))
        for op in ({'op': 'decide', 'start': 7, 'end': 9, 'choice': 'leave_out'},
                   {'op': 'decide', 'start': 10, 'end': 11, 'choice': 'leave_out'},
                   {'op': 'decide', 'start': 6, 'end': 7, 'choice': 'leave_out'}):
            self.act(dictation, op)
        payload = self.payload(dictation)
        self.assertEqual((payload['open_count'], payload['can_sign']), (0, True), payload['open'])
        self.assertEqual(dm.NoteDecision.objects.filter(pk=old.pk).values_list('choice', flat=True).get(), 'keep_this_one')


class TheContractNamesNoKeepThisOneTests(SimpleTestCase):
    """The contract (ops/verification/dictation-contract.json) no longer names the op: an entry's choices are put_back
    and leave_out - a used entry's ONE leave_out naming every place it takes its words out of (lane B's B6j, the lead's
    D885 (3); B6i's 'leave_out_of:<sentence>' is no choice) - and the note route's decide takes those."""

    def test_the_contract_names_two_choices_and_no_keep_this_one(self):
        from django.conf import settings
        from pathlib import Path
        text = (Path(settings.BASE_DIR) / CONTRACT_PATH).read_text(encoding='utf-8')
        contract = json.loads(text)
        self.assertEqual(contract['types']['review_entry_choice']['keys']['choice'], 'string')
        self.assertNotIn('keep_this_one', text)
        note = next(route for route in contract['routes'] if route['name'] == 'note')
        # lane B's B6j (the lead's D885 (3)) - moved from '{op: decide, start, end, choice:
        # put_back|leave_out|leave_out_of:<sentence>[, sentence]}' (B6i's per-place id, no choice since D885 (3))
        self.assertIn('{op: decide, start, end, choice: put_back|leave_out[, sentence]}', note['request']['keys']['op'])
        self.assertNotIn('leave_out_of:<sentence>[', note['request']['keys']['op'])

    def test_the_checks_name_no_such_choice_and_the_route_refuses_it(self):
        self.assertNotIn('keep_this_one', checks.CHOICE_LABELS)
        self.assertNotIn('keep_this_one', checks.CORRECTION_LABELS)
        work = advanced()
        self.assertEqual(work.refused({'op': 'decide', 'start': 4, 'end': 5, 'choice': 'keep_this_one'}), 'choice')
        self.assertEqual(copy.deepcopy(work.acts), [])
