"""ROUND 14'S REPAIR, Q1 - AN ITEM CLOSES ONLY BY AN ACT THAT NAMES IT (lane B's B6m: the lead's D896, refute-r14's
R14-WORDS-1, HIGH). A table check's dispute row item stays open until an act of his that NAMES it answers it - his Keep
the row of it, his Edit, Delete or Type it of THAT cell, or his Delete of THAT row - recorded by the act's own kind and
address, never inferred from a cell's positions changing. No side effect of another card's act closes it: a used entry's
Leave it out (which takes its words out of every place its label names, the disputed cell among them), a used-twice
item's 'Keep it in <another place>', a Keep as your own of the cell's not-found item. The mirror of the answer guard: an
act changes only what its card names, and an item is answered only by an act on its own card.

Pure (dictation.note.checks, dictation.note.labels over drafts stored as the review stores them) and signed end to end
(lane T's stage in replay, the check job on lane W's run_job, the page's own clicks on the real note route, the page's own
Sign, the signed text and the coded paste). Made-up words only; nothing is sent anywhere."""
from __future__ import annotations

from django.test import SimpleTestCase

from dictation import models as dm
from dictation.note import checks, labels
from tests import dictation_answer_walk as aw
from tests import dictation_table_support as tables
from tests import test_dictation_sign_path as sign_path
from tests.test_dictation_table_check_exact import case_of, cell, checker_text, raw_of, record
from tests.test_dictation_table_check_signed import FACTS, SignedCase

# R14-WORDS-1's dictation: each of the first two rows' reflux said with a stutter ('reflux reflux')
STUTTER = ('Venous duplex of the right leg for reflux.',
           'Great saphenous vein at the junction 6 millimeters, reflux reflux 2 seconds, proximal thigh 5 millimeters, '
           'reflux reflux 3 seconds, mid thigh 4 millimeters, no reflux.',
           'The common femoral and femoral veins are compressible with no reflux.',
           'Reflux in the great saphenous vein.')
NAMES = ('Great saphenous vein at the junction', 'proximal thigh', 'mid thigh')
DIAMETERS = ('6 millimeters,', '5 millimeters,', '4 millimeters,')
J_RUN, P_RUN, M_RUN = 'reflux reflux 2 seconds,', 'reflux reflux 3 seconds,', 'no reflux.'


def at(texts, segment, phrase, nth=1):
    """The positions of the ``nth`` run of ``phrase``'s exact tokens in ``segment`` (a test's own reading)."""
    words = [(f'S{number}', token) for number, text in enumerate(texts, 1) for token in text.split()]
    own = [k for k, (label, _) in enumerate(words) if label == segment]
    wanted = phrase.split()
    runs = [own[start:start + len(wanted)] for start in range(len(own) - len(wanted) + 1)
            if [words[own[start + j]][1] for j in range(len(wanted))] == wanted]
    assert len(runs) >= nth, (segment, phrase, nth)
    return runs[nth - 1]


def labelled(texts, segment, positions):
    words = [token for text in texts for token in text.split()]
    return {'segment': segment, 'tags': [tables.label(p) for p in positions],
            'words': ' '.join(words[p] for p in positions)}


def aside(texts, positions, why='repetition', kept_as=()):
    words = [token for text in texts for token in text.split()]
    return {'segment': 'S2', 'words': ' '.join(words[p] for p in positions), 'tags': [tables.label(p) for p in positions],
            'why': why, 'kept_as': list(kept_as)}


class Stutter:
    """R14-WORDS-1's note: the writer's first two rows each cite the OTHER row's stutter run for its reflux (valid tags:
    the error the table check exists to catch); ``asides`` the writer's set-aside entries (by default the first 'reflux'
    of each stutter, a repetition: used and set aside, its word printed by the swapped cell); the checker hears the truth
    (``whole``: the stutter run whole, else without its repetition); the referee's ``copies`` for the two disputes (None:
    no referee answer recorded). The record lands first, as the route makes it."""

    def __init__(self, copies=('B', 'B'), asides=None, whole=False, other=None, extra=None):
        texts = STUTTER
        self.texts = texts
        self.j, self.p, self.m = at(texts, 'S2', J_RUN), at(texts, 'S2', P_RUN), at(texts, 'S2', M_RUN)
        reflux = [self.p, self.j, self.m]  # row 1 on the proximal thigh's run, row 2 on the junction's
        rows = [[cell('vein', labelled(texts, 'S2', at(texts, 'S2', NAMES[k]))),
                 cell('diameter', labelled(texts, 'S2', at(texts, 'S2', DIAMETERS[k]))),
                 cell('reflux', labelled(texts, 'S2', reflux[k]))] for k in range(3)]
        if extra is not None:  # a second source on a row's reflux cell
            row, src = extra
            rows[row][2]['sources'].append(src)
        raw = raw_of(texts, rows, sentences={'study': 'S1', 'deep': 'S3', 'impression': 'S4'})
        raw['set_aside'] = [aside(texts, [self.j[0]]), aside(texts, [self.p[0]])] if asides is None else asides
        if other is not None:  # the writer's Other findings sentence citing ``other`` (a run of S2)
            raw['sections'].append({'section': 'other', 'items': [{'sentences': [
                {'text': 'Reflux.', 'sources': [labelled(texts, 'S2', other)]}]}]})
        self.draft = aw.Draft(case_of('B6m-R14-WORDS-1', texts), raw=raw)
        self.written = self.draft.evaluate()
        heard = [(k, column, at(texts, 'S2', phrase)) for k in range(3)
                 for column, phrase in (('vein', NAMES[k]), ('diameter', DIAMETERS[k]))]
        truth = [self.j, self.p, self.m]
        heard += [(k, 'reflux', truth[k] if whole or k == 2 else truth[k][1:]) for k in range(3)]
        read = labels.read_check(checker_text(self.written, heard), self.written.transcript, self.draft.template)
        assert read.valid, read.problem
        self.found = labels.disputes(self.written, read)
        self.acts = [['edit', 1, record(self.found, None if copies is None else list(copies))]]

    def now(self):
        return self.draft.evaluate(self.acts)

    def press(self, op):
        """His act as the note route takes it (validate_op on the state it is made on), stored and replayed."""
        before = self.now()
        self.acts = self.draft.press(self.acts, op, before)
        after = self.now()
        last = self.acts[-1]
        stored = last[2] if last[0] == 'edit' else {'start': last[2], 'end': last[3], 'choice': last[4], **last[5]}
        self.guard = checks.answer_guard(before, after, last[0], stored)
        return after

    def row_ids(self, evaluation):
        return [item.id for item in evaluation.sections['superficial'] if item.row]

    def cell_of(self, evaluation, row, column='reflux'):
        item = evaluation.find_item(self.row_ids(evaluation)[row])[2]
        return next(sentence for sentence in item.sentences if sentence.column == column)


def row_items(evaluation):
    return sorted(item['id'] for item in evaluation.open if item['kind'] == 'row' and item.get('table_check'))


def leave_out(evaluation, start):
    """A used entry's Leave it out as the page offers it (its one Leave it out naming every place)."""
    entry = next(entry for entry in evaluation.review()['used_and_set_aside'] if entry['start'] == start)
    choice = next(choice for choice in entry['choices'] if choice['choice'] == checks.LEAVE_OUT)
    return {'op': 'decide', 'start': entry['start'], 'end': entry['end'], 'choice': choice['choice']}, choice['label']


class AnotherCardsActNeverClosesADisputeTests(SimpleTestCase):
    """R14-WORDS-1: the record's two disputes (other words, referee B) are two must-act row items; an act on ANOTHER card
    that happens to change the disputed cell's words answers neither of them."""

    def test_r14_words_1_each_used_entrys_leave_it_out_leaves_both_row_items_open(self):
        note = Stutter()
        first = note.now()
        self.assertEqual(len(note.found), 2)
        self.assertEqual(row_items(first), [f'row:{i}' for i in note.row_ids(first)[:2]])
        for start in (note.j[0], note.p[0]):  # the page's order: each 'Used and set aside' entry, its Leave it out
            op, label = leave_out(note.now(), start)
            self.assertIn('Superficial veins, row', label)
            after = note.press(op)
            self.assertEqual(note.guard, '')  # the act itself changes only what its label names
            self.assertEqual(row_items(after), [f'row:{i}' for i in note.row_ids(after)[:2]],
                             f'{label}: no row item answered by it')
        final = note.now()
        self.assertFalse(final.can_sign())
        # the item says what the row prints NOW (its repetition left out) and what the second reading heard
        details = {item['id']: item['detail'] for item in final.review()['items'] if item['kind'] == 'row'}
        row1 = details[f'row:{note.row_ids(final)[0]}']
        self.assertIn("Reflux: this row prints 'reflux 3 seconds,'; the second reading heard 'reflux 2 seconds,'.", row1)
        # his Keep the row of each answers it - and only its own
        for row in note.row_ids(final)[:2]:
            item = next(each for each in note.now().review()['items'] if each['id'] == f'row:{row}')
            keep = next(choice for choice in item['choices'] if choice['choice'] == checks.KEEP_ROW)
            after = note.press(keep['op'])
            self.assertNotIn(f'row:{row}', row_items(after))
        self.assertEqual(row_items(note.now()), [])

    def test_r14_words_1_variants_the_whole_stutter_heard_unsure_no_answer_and_a_kept_copy(self):
        """The verifier's A2-A4: the checker hearing the stutter run whole; the referee unsure; no referee answer; the
        repetition's kept copy named (kept_as) - every one keeps both items open through both Leave it outs."""
        for name, kwargs in (('whole', {'whole': True}), ('unsure', {'copies': ('unsure', 'unsure')}),
                             ('none', {'copies': None}), ('kept_as', {'asides': 'kept'})):
            with self.subTest(name):
                if kwargs.get('asides') == 'kept':
                    base = Stutter()
                    kwargs = {'asides': [aside(STUTTER, [base.j[0]], kept_as=[labelled(STUTTER, 'S2', [base.j[1]])]),
                                         aside(STUTTER, [base.p[0]], kept_as=[labelled(STUTTER, 'S2', [base.p[1]])])]}
                note = Stutter(**kwargs)
                opened = row_items(note.now())
                self.assertEqual(len(opened), 2, note.found)
                for start in (note.j[0], note.p[0]):
                    note.press(leave_out(note.now(), start)[0])
                    self.assertEqual(row_items(note.now()), opened)

    def test_controls_keep_it_in_the_note_and_no_set_aside_leave_both_items(self):
        """The verifier's C1 and C2: answering each entry Keep it in the note (nothing printed moves), or a writer who set
        nothing aside - both items stay, as they always did."""
        note = Stutter()
        for start in (note.j[0], note.p[0]):
            entry = next(entry for entry in note.now().review()['used_and_set_aside'] if entry['start'] == start)
            keep = next(choice for choice in entry['choices'] if choice['choice'] != checks.LEAVE_OUT)
            note.press({'op': 'decide', 'start': entry['start'], 'end': entry['end'], 'choice': keep['choice']})
        self.assertEqual(len(row_items(note.now())), 2)
        self.assertEqual(len(row_items(Stutter(asides=[]).now())), 2)

    def test_r14_words_1_the_used_twice_variant_keep_it_in_other_findings_leaves_the_row_item_open(self):
        """The verifier's v2: the writer's Other findings sentence quotes the junction's first 'reflux', which row 2's
        swapped cell prints too (used twice); his 'Keep it in Other findings' takes it out of the cell - and row 2's item
        stays open: that answer names the used-twice item, never the table check's."""
        note = Stutter(asides=[], other=[Stutter().j[0]])
        first = note.now()
        self.assertEqual(len(row_items(first)), 2)
        twice = next(item for item in first.review()['items'] if item['kind'] == 'used_twice')
        place = next(choice for choice in twice['choices'] if choice['label'] == 'Keep it in Other findings')
        after = note.press(place['op'])
        self.assertEqual(note.guard, '')
        self.assertNotEqual(after.sentence_text(note.cell_of(after, 1)), first.sentence_text(note.cell_of(first, 1)))
        self.assertEqual(row_items(after), row_items(first))

    def test_a_keep_as_your_own_of_the_cells_not_found_item_answers_its_own_item_only(self):
        """A disputed cell with a second source said nowhere (its N2 item open): his Keep as your own answers the N2 item
        - the cell prints the writer's words as his own - and the table check's row item stays open, quoting them."""
        note = Stutter(asides=[], extra=(0, {'segment': 'S2', 'tags': [], 'words': 'zorbled'}))
        first = note.now()
        cell_ = note.cell_of(first, 0)
        self.assertIn(f'n2:{cell_.id}', [item['id'] for item in first.open])
        self.assertEqual(len(row_items(first)), 2)
        after = note.press({'op': 'keep_own', 'sentence': cell_.id})
        self.assertNotIn(f'n2:{cell_.id}', [item['id'] for item in after.open])
        self.assertEqual(row_items(after), row_items(first))


class ItsOwnActsAnswerItTests(SimpleTestCase):
    """The acts that DO answer a dispute: each names it by its own kind and address - and closes only its own."""

    def test_his_edit_of_that_cell_answers_its_dispute_and_no_other(self):
        note = Stutter(asides=[])
        first = note.now()
        rows = note.row_ids(first)
        after = note.press({'op': 'edit', 'sentence': note.cell_of(first, 0).id, 'text': 'reflux 2 seconds'})
        self.assertEqual(row_items(after), [f'row:{rows[1]}'])

    def test_his_delete_of_that_cell_answers_its_dispute(self):
        note = Stutter(asides=[])
        first = note.now()
        after = note.press({'op': 'delete', 'sentence': note.cell_of(first, 1).id})
        self.assertEqual(row_items(after), [f'row:{note.row_ids(first)[0]}'])

    def test_his_delete_of_that_row_answers_it(self):
        note = Stutter(asides=[])
        first = note.now()
        rows = note.row_ids(first)
        after = note.press({'op': 'delete_item', 'item': rows[0]})
        self.assertEqual(row_items(after), [f'row:{rows[1]}'])

    def test_a_cell_another_card_emptied_stays_asked_saying_so_and_his_type_it_there_answers_it(self):
        """A used entry holding the junction row's whole reflux copy: its Leave it out empties the disputed cell - the row
        still prints, so its item stays, saying the row prints nothing there now; his Type it in THAT cell answers it."""
        base = Stutter(asides=[])
        note = Stutter(asides=[aside(STUTTER, base.p, why='self_correction')])
        rows = note.row_ids(note.now())
        note.press(leave_out(note.now(), base.p[0])[0])
        emptied = note.now()
        self.assertEqual(emptied.sentence_text(note.cell_of(emptied, 0)), '')
        self.assertEqual(row_items(emptied), [f'row:{rows[0]}', f'row:{rows[1]}'])
        detail = next(item['detail'] for item in emptied.review()['items'] if item['id'] == f'row:{rows[0]}')
        self.assertIn("Reflux: this row prints nothing there now; the second reading heard 'reflux 2 seconds,'.", detail)
        after = note.press({'op': checks.TYPE_CELL, 'item': rows[0], 'column': 'reflux', 'text': 'reflux 2 seconds'})
        self.assertEqual(row_items(after), [f'row:{rows[1]}'])

    def test_a_row_another_card_emptied_has_no_item_while_it_prints_nothing_and_is_asked_again_when_it_prints(self):
        """The row's every word taken out by used entries' Leave it outs (their labels name each cell): the row is not in
        the note - nothing of it can be signed - so it has no item; nothing answered it, so the moment the row prints
        again (his Type it in another of its cells) the item is back."""
        base = Stutter(asides=[])
        own = sorted(at(STUTTER, 'S2', NAMES[0]) + at(STUTTER, 'S2', DIAMETERS[0]))
        note = Stutter(asides=[aside(STUTTER, own, why='self_correction'), aside(STUTTER, base.p, why='self_correction')])
        rows = note.row_ids(note.now())
        for start in (own[0], base.p[0]):
            note.press(leave_out(note.now(), start)[0])
        gone = note.now()
        self.assertNotIn(rows[0], [row['id'] for row in gone.table_rows])
        self.assertEqual(row_items(gone), [f'row:{rows[1]}'])
        back = note.press({'op': checks.TYPE_CELL, 'item': rows[0], 'column': 'diameter', 'text': '7 millimeters'})
        self.assertEqual(row_items(back), [f'row:{rows[0]}', f'row:{rows[1]}'])

    def test_a_not_double_checked_row_item_is_answered_only_by_keep_or_delete_the_row(self):
        """The check's not-double-checked items (a read that failed): a used entry's Leave it out and a used-twice Keep it
        in leave every one open."""
        note = Stutter(asides=[aside(STUTTER, [Stutter().j[0]])], other=[Stutter().p[0]])
        note.acts = [['edit', 1, record([], state=labels.NOT_CHECKED)]]
        first = note.now()
        self.assertEqual(len(row_items(first)), 3)
        note.press(leave_out(first, note.j[0])[0])
        twice = next(item for item in note.now().review()['items'] if item['kind'] == 'used_twice')
        note.press(next(choice for choice in twice['choices'] if choice['label'] == 'Keep it in Other findings')['op'])
        self.assertEqual(row_items(note.now()), row_items(first))


class R14Words1SignedTests(SignedCase):
    """R14-WORDS-1 signed end to end: the page's own order answers 'Used and set aside' first - each repetition's Leave it
    out, the guard passing - and both row items are still open after them (B6k-B6l dropped both and signed the reflux
    times exchanged); the doctor's Keep of each, pressed with the item's detail as it then reads, comes before Sign."""
    SEGMENTS = STUTTER
    REFEREE = ['B', 'B']
    OTHER = False

    def writer_answer(self):
        s = self.SEGMENTS
        j, p = at(s, 'S2', J_RUN), at(s, 'S2', P_RUN)
        raw = tables.tag({
            'template_fit': {'fits': True, 'better_template': '', 'why': ''},
            'sections': [{'section': 'study', 'items': [{'sentences': [tables.sentence('S1')]}]},
                         {'section': 'deep', 'items': [{'sentences': [tables.sentence('S3')]}]},
                         {'section': 'impression', 'items': [{'sentences': [tables.sentence('S4')]}]}],
            'facts': FACTS, 'set_aside': [],
            'tables': {'superficial': {'rows': [
                {'cells': [tables.cell('vein', 'S2', NAMES[0]), tables.cell('diameter', 'S2', DIAMETERS[0]),
                           tables.cell('reflux', 'S2', P_RUN)]},
                {'cells': [tables.cell('vein', 'S2', NAMES[1]), tables.cell('diameter', 'S2', DIAMETERS[1]),
                           tables.cell('reflux', 'S2', J_RUN)]},
                {'cells': [tables.cell('vein', 'S2', NAMES[2]), tables.cell('diameter', 'S2', DIAMETERS[2]),
                           tables.cell('reflux', 'S2', M_RUN)]}]}, 'perforators': {'rows': []}}}, s)
        rows = raw['tables']['superficial']['rows']
        rows[0]['cells'][2]['sources'] = [labelled(s, 'S2', p)]  # the junction's cell on the proximal thigh's run
        rows[1]['cells'][2]['sources'] = [labelled(s, 'S2', j)]  # and the other way round
        if self.OTHER:  # the writer's Other findings sentence quoting the junction's first 'reflux'
            raw['sections'].append({'section': 'other', 'items': [{'sentences': [
                {'text': 'Reflux.', 'sources': [labelled(s, 'S2', [j[0]])]}]}]})
        else:
            raw['set_aside'] = [aside(s, [j[0]]), aside(s, [p[0]])]
        return raw

    def checker_cells(self, evaluation):
        s = self.SEGMENTS
        return [(k, column, at(s, 'S2', phrase)) for k in range(3)
                for column, phrase in (('vein', NAMES[k]), ('diameter', DIAMETERS[k]))] \
            + [(0, 'reflux', at(s, 'S2', J_RUN)[1:]), (1, 'reflux', at(s, 'S2', P_RUN)[1:]),
               (2, 'reflux', at(s, 'S2', M_RUN))]

    def next_click(self, review, buttons, chosen):
        """The page's own order (SignPathTests.next_click): every 'Not in the note' and 'Used and set aside' entry first;
        then a used-twice item's 'Keep it in Other findings'; then each table check row item's Keep the row - each press
        logged with the row items open when it was made."""
        rows = [(item['id'], item['detail']) for item in review['items'] if item['kind'] == 'row']
        self.seen.append(([row for row, _ in rows], [row for row, _ in self.kept]))
        open_entries = [entry for entry in review['not_in_note'] + review['used_and_set_aside']
                        if not entry['decision'] and entry['choices']]
        answer = [button['dataset'] for button in buttons if button['dataset'].get('action') == 'answer']
        if open_entries:
            self.pressed.append('entry')
        else:
            for item in review['items']:
                if item['kind'] == 'used_twice':
                    self.pressed.append('used_twice')
                    keep = next(choice for choice in item['choices'] if choice['label'] == 'Keep it in Other findings')
                    return next(dataset for dataset in answer if dataset.get('item') == item['id']
                                and dataset.get('choice') == keep['choice']), None
            for item in review['items']:
                if item['kind'] == 'row':
                    keep = next(dataset for dataset in answer if dataset.get('item') == item['id']
                                and dataset.get('choice') == checks.KEEP_ROW)
                    self.kept.append((item['id'], item['detail']))
                    self.pressed.append('row')
                    return keep, None
        return sign_path.SignPathTests.next_click(self, review, buttons, chosen)

    def test_both_row_items_stay_open_through_the_other_cards_answers_and_are_answered_before_sign(self):
        self.seen, self.kept, self.pressed = [], [], []
        dictation = self.walked()
        self.assertEqual(len(self.found), 2)
        self.assertEqual(len(self.items), 2, 'two must-act row items after the record')
        everyone = sorted(item['id'] for item in self.items)
        for rows, kept in self.seen:  # before every press: every row item open but those he kept - none dropped otherwise
            self.assertEqual(sorted(rows), sorted(set(everyone) - set(kept)), self.seen)
        others = [at for at, kind in enumerate(self.pressed) if kind in ('entry', 'used_twice')]
        self.assertTrue(others and max(others) < self.pressed.index('row'), self.pressed)  # the other cards first
        self.assertEqual(sorted(item for item, _ in self.kept), sorted(item['id'] for item in self.items))
        for _, detail in self.kept:  # pressed with both readings before him, the row as it then printed
            self.assertIn('the second reading heard', detail)
        signature = dm.NoteSignature.objects.get(dictation=dictation)
        self.assertEqual(dm.DictationLink.objects.get(dictation=dictation).revision.pasted_text, signature.text)
        self.assertEqual(dm.Dictation.objects.get(pk=dictation.pk).state, dm.Dictation.SIGNED)


class R14Words1UsedTwiceSignedTests(R14Words1SignedTests):
    """The used-twice variant signed end to end: his 'Keep it in Other findings' leaves row 2's item open."""
    OTHER = True

def round14_drafts():
    """Round 14's drafts for the strict walk, each with its table check's record first (as the route makes it): the
    refuter's input and its variants (the stutter heard whole, unsure, no referee answer, a kept copy), the used-twice
    variant, a disputed cell another card's act can empty, and a not-double-checked record over the same note."""
    base = Stutter()
    kept = [aside(STUTTER, [base.j[0]], kept_as=[labelled(STUTTER, 'S2', [base.j[1]])]),
            aside(STUTTER, [base.p[0]], kept_as=[labelled(STUTTER, 'S2', [base.p[1]])])]
    variants = {'R14-WORDS-1': {}, 'whole': {'whole': True}, 'unsure': {'copies': ('unsure', 'unsure')},
                'none': {'copies': None}, 'kept_as': {'asides': kept}, 'used_twice': {'asides': [], 'other': [base.j[0]]},
                'emptied': {'asides': [aside(STUTTER, base.p, why='self_correction')]}}
    for name, kwargs in variants.items():
        note = Stutter(**kwargs)
        yield name, aw.Draft(note.draft.case, raw=note.draft.raw, records=[note.acts[0][2]])
    note = Stutter(asides=[aside(STUTTER, [base.j[0]])], other=[base.p[0]])
    yield 'not_checked', aw.Draft(note.draft.case, raw=note.draft.raw, records=[record([], state=labels.NOT_CHECKED)])


class TheStrictWalkJudgesEveryClosureTests(SimpleTestCase):
    """W5 (tests/dictation_answer_walk.py, lane B's B6m): the strict walk over round 14's drafts - every answer the page
    offers, in every order, every free act in every state reached - judges every item that disappears after a press: named
    by it (its own card, or a line act on its card's place) or its subject gone from the note. No W5 - and W1-W4,
    LABEL_AMBIGUOUS and the answer guard none (the walk's own codes)."""

    def test_no_item_of_round_14s_drafts_disappears_but_by_an_act_that_names_it(self):
        from tests.test_dictation_answers_change_only_what_they_name import CAP, failures
        for name, draft in round14_drafts():
            with self.subTest(name):
                result = aw.walk(draft, cap=CAP)
                self.assertEqual(failures(result), {}, {code: result['examples'].get(code) for code in failures(result)})
                self.assertGreater(result['tally']['presses'], 20)
                self.assertEqual(result['tally']['TRUNCATED'], 0)
