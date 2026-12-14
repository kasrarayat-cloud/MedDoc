"""NEVER GUESS A COPY WHEN THE LABELS FAIL, and round 16's findings (lane B's B6o: the lead's D906 and D908; the owner's Fable
answer D905, verified against the code in fable-check-d884/d905-verify; refute-r16/ROUND16-RESULT.json). Made-up words
only; nothing is sent anywhere - the writer is tests.test_dictation_stage's FakeWriter (in process) or replay, every
answer a fixture.

- O1 (D906 (1)): in a LABELLED table answer read by eye (note-answer@3), a source whose tags fail (checks.Evaluation.
  _tagged_run: None) never claims words by surface or by rank - a cell, a section's sentence, a set-aside entry, a kept
  copy, a fact: NOT PINNED, asked. Notes without a table and note-answer@2 drafts keep release 4.2's rules; a VALID tag
  is untouched.
- O2 (D906 (2)): its card names BOTH readings in plain words - the dictated words its labels point at and the words the
  writer quoted - nothing pre-selected; a merged cell names every reading of it (never N2's 'Not found in your
  dictation' for words that were said); 'Keep as your own' says it keeps the writer's text.
- R16-WORDS-1 (the writer restating the finding, the referee's A) is closed by O1: the cell prints nothing and its card
  asks, whatever the referee says."""
from __future__ import annotations

from django.test import SimpleTestCase

from dictation import models as dm
from dictation.note import checks
from tests import dictation_answer_walk as aw
from tests import dictation_table_support as tables
from tests.test_dictation_table_check_exact import at, case_of, cell_texts
from tests.test_dictation_table_check_signed import SignedCase

# the grouped dictation of round 7's R7-WORDS-1 - both rows' reflux values said in ONE segment (S4)
GROUPED = ('Venous duplex of the right leg for reflux.',
           'The common femoral and femoral veins are compressible with no reflux.',
           'Diameters, great saphenous vein at the junction 6 millimeters, proximal thigh 5 millimeters.',
           'Reflux, junction .5 seconds, proximal thigh 5 seconds.',
           'Reflux in the great saphenous vein.')
# R15-WORDS-1's own dictation: the proximal thigh's reflux said again in S5, which its cell cites
REPEAT = ('Venous duplex of the right leg for reflux.',
          'The common femoral and femoral veins are compressible with no reflux.',
          'Diameters, great saphenous vein at the junction 6 millimeters, proximal thigh 5 millimeters.',
          'Reflux, junction .5 seconds, proximal thigh 5 seconds.',
          'Proximal thigh reflux again 5 seconds, confirmed.',
          'Reflux in the great saphenous vein.')
# a row's own value said with a leading 'no' in a segment of its own (the quote dropping it)
NO_REFLUX = ('Venous duplex of the right leg for reflux.',
             'The common femoral and femoral veins are compressible with no reflux.',
             'Diameters, great saphenous vein at the junction 6 millimeters, proximal thigh 5 millimeters.',
             'Junction 2 seconds.',
             'Proximal thigh no reflux.',
             'Reflux in the great saphenous vein.')
# a repetition the writer set aside, its kept copy the second saying
REPEATED = ('Venous duplex of the right leg for reflux.',
            'The common femoral and femoral veins are compressible with no reflux.',
            'Diameters, great saphenous vein at the junction 6 millimeters, proximal thigh 5 millimeters.',
            'Reflux, junction .5 seconds, junction .5 seconds, proximal thigh 5 seconds.',
            'Reflux in the great saphenous vein.')

ROW1 = 'Superficial veins, row 1, Reflux'
ROW2 = 'Superficial veins, row 2, Reflux'
NOTHING = 'Nothing prints here until you answer.'
REST = 'Only its other words print here until you answer.'
KEEP_OWN = "Keep the writer's text as your own"


def both(pointed, quoted):
    """This test's own wording of the two readings (the brief's example, D906 (2))."""
    return f"the writer's labels point at '{pointed}' in your dictation, but its words say '{quoted}'"


def no_labels(quoted):
    return f"the writer's words say '{quoted}', but its labels point at no word of your dictation"


def no_words(pointed):
    return f"the writer's labels point at '{pointed}' in your dictation, but it quoted no words"


def card(place, *readings, tail=NOTHING):
    return f"{place}: {'; '.join(readings)}. {tail}"


def src(texts, segment, phrase, nth=1, tags=None, words=None):
    """A labelled source: ``phrase``'s ``nth`` exact copy in ``segment`` - its labels that copy's (or ``tags``), its
    words ``phrase`` (or ``words``: the writer's slip)."""
    labelled = [tables.label(p) for p in at(texts, segment, phrase, nth)] if tags is None else list(tags)
    return {'segment': segment, 'tags': labelled, 'words': phrase if words is None else words}


def whole(segment):
    return {'segment': segment, 'tags': [], 'words': ''}


def cell(column, *sources):
    return {'column': column, 'text': ' '.join(each['words'] for each in sources) or 'writer text',
            'sources': list(sources)}


def slip(texts, phrase='.5 seconds,', quoted='5 seconds', nth=1):
    """R15-WORDS-1's slip: the labels right on ``phrase``, the quote ``quoted`` (a leading mark dropped)."""
    return src(texts, 'S4', phrase, nth, words=quoted)


def answer(texts, rows, sentences=(), set_aside=(), facts=None):
    """A labelled writer's answer (note-answer@3) for ``texts`` under vein.duplex@3: the study, deep and impression
    sections whole segments (S1, S2, the last) and ``sentences`` [(section, source)] after them; ``rows`` the
    superficial table's rows; ``set_aside`` its entries; ``facts`` its facts (default: every fact not dictated)."""
    last = f'S{len(texts)}'
    items = {'study': [{'sentences': [{'text': 'writer text', 'sources': [whole('S1')]}]}],
             'deep': [{'sentences': [{'text': 'writer text', 'sources': [whole('S2')]}]}],
             'impression': [{'sentences': [{'text': 'writer text', 'sources': [whole(last)]}]}]}
    for section, made in sentences:
        items.setdefault(section, []).append({'sentences': [{'text': made['words'] or 'writer text', 'sources': [made]}]})
    keys = ('legs', 'extent', 'reflux_position', 'reflux_times', 'diameters', 'clot_notified')
    return {
        'template_fit': {'fits': True, 'better_template': '', 'why': ''},
        'sections': [{'section': key, 'items': value} for key, value in items.items()],
        'facts': list(facts) if facts is not None else [
            {'fact': key, 'item': 0, 'status': 'not_dictated', 'sources': [], 'missing': 'Not said in this dictation.'}
            for key in keys],
        'set_aside': list(set_aside),
        'tables': {'superficial': {'rows': [{'cells': list(row)} for row in rows]}, 'perforators': {'rows': []}},
    }


def junction(texts, reflux):
    return [cell('vein', src(texts, 'S3', 'great saphenous vein at the junction')),
            cell('diameter', src(texts, 'S3', '6 millimeters,'))] + list(reflux)


def proximal(texts, reflux=()):
    return [cell('vein', src(texts, 'S3', 'proximal thigh')), cell('diameter', src(texts, 'S3', '5 millimeters.'))] \
        + list(reflux)


def draft(name, texts, raw):
    return aw.Draft(case_of(f'B6o {name}', texts), raw=raw)


def n2(evaluation):
    """[(label, detail, its choices' labels)] of every not-found (N2) item, in the review's order."""
    return [(item['label'], item['detail'], [choice['label'] for choice in item['choices']])
            for item in evaluation.review()['items'] if item['kind'] == 'not_found']


def flag(evaluation, key):
    """(reason, detail) of fact ``key``'s note-scope flag item, or None when it is not open."""
    slot = next(slot for slot in evaluation.slots if slot['fact']['key'] == key)
    if slot['state'] != 'open':
        return None
    item = next(item for item in evaluation.review()['items'] if item['id'] == f'fact:{key}:')
    return slot['reason'], item['detail']


# every shape of the class the verification of the owner's Fable answer lists (d905-verify, group 'fallback', A2-R15 and
# the challenge's correction (g)): (dictation, the writer's answer, the row-1 reflux card it must open, the reflux cells)
def shapes():
    g, r, n = GROUPED, REPEAT, NO_REFLUX
    return {
        # R15-WORDS-1's own shape: the other row cites a REPEAT of its value elsewhere
        'r15_words_1_the_other_row_cites_a_repeat': (r, answer(r, [junction(r, [cell('reflux', slip(r))]),
                                                                    proximal(r, [cell('reflux', src(r, 'S5', '5 seconds,'))])]),
                                                     card(ROW1, both('.5 seconds,', '5 seconds')), ['', '5 seconds,']),
        # (b) the other row has no cell for the column
        'b_the_other_row_has_no_reflux_cell': (g, answer(g, [junction(g, [cell('reflux', slip(g))]), proximal(g)]),
                                               card(ROW1, both('.5 seconds,', '5 seconds')), ['', None]),
        # (c) its value held by a set-aside entry
        'c_held_by_a_set_aside_entry': (g, answer(g, [junction(g, [cell('reflux', slip(g))]), proximal(g)], set_aside=[
            dict(src(g, 'S4', '5 seconds.'), why='filler', kept_as=[])]), card(ROW1, both('.5 seconds,', '5 seconds')),
            ['', None]),
        # (d) its value printed by a prose sentence
        'd_printed_by_a_prose_sentence': (g, answer(g, [junction(g, [cell('reflux', slip(g))]), proximal(g)],
                                                    sentences=[('impression', src(g, 'S4', '5 seconds.'))]),
                                          card(ROW1, both('.5 seconds,', '5 seconds')), ['', None]),
        # (e) the other row cites the copy with tags that are not labels of this dictation
        'e_the_other_row_cites_with_tags_that_are_not_labels': (
            g, answer(g, [junction(g, [cell('reflux', slip(g))]),
                          proximal(g, [cell('reflux', src(g, 'S4', '5 seconds.', tags=['zy', 'zz']))])]),
            card(ROW1, both('.5 seconds,', '5 seconds')), ['', '']),
        # (f) the other row is not in the answer at all
        'f_the_other_row_has_no_row': (g, answer(g, [junction(g, [cell('reflux', slip(g))])]),
                                       card(ROW1, both('.5 seconds,', '5 seconds')), ['']),
        # (g) words '' with NON-EMPTY tags: release 4.2's whole-segment run, every row's values in one cell
        'g_no_words_with_labels': (r, answer(r, [junction(r, [cell('reflux', src(r, 'S4', '.5 seconds,', words=''))]),
                                                 proximal(r, [cell('reflux', src(r, 'S5', '5 seconds,'))])]),
                                   card(ROW1, no_words('.5 seconds,')), ['', '5 seconds,']),
        # a quote dropping the leading 'no' of the row's OWN value (the labels on 'no reflux.', the quote 'reflux.')
        'a_quote_that_drops_a_leading_no': (n, answer(n, [junction(n, [cell('reflux', src(n, 'S4', '2 seconds.'))]),
                                                          proximal(n, [cell('reflux', src(n, 'S5', 'no reflux.',
                                                                                          words='reflux.'))])]),
                                            card(ROW2, both('no reflux.', 'reflux.')), ['2 seconds.', '']),
    }


class O1TheLabelsFailNothingIsPrintedTests(SimpleTestCase):
    maxDiff = None

    def test_every_shape_prints_nothing_and_its_card_names_both_readings(self):
        """Each shape printed the only copy of its quote by surface - another row's value, the whole segment, or the
        row's own value without its 'no' (red at 1343b0cda: scratch/b6o/red); now its cell prints nothing and its
        must-act card names the dictated words its labels point at and the words it quoted, Sign held."""
        for name, (texts, raw, said, printed) in shapes().items():
            with self.subTest(shape=name):
                written = draft(name, texts, raw).evaluate()
                self.assertTrue(written.readable, (name, written.reason))
                self.assertEqual(cell_texts(written, 'reflux'), printed, f'{name}: nothing guessed')
                labels_ = [label for label, _, _ in n2(written)]
                self.assertIn(said, labels_, name)
                self.assertNotIn(checks.SENTENCE_MARKS['not_found'], labels_, f'{name}: its words were said')
                self.assertFalse(written.can_sign(), f'{name}: Sign waits for his answer')
                [(_, detail, choices)] = [found for found in n2(written) if found[0] == said]
                self.assertEqual(choices, [KEEP_OWN, 'Type it as it should read', 'Delete it'],
                                 f'{name}: nothing pre-selected; the keep says what it keeps')
                self.assertIn('The writer wrote: ', detail, f'{name}: the text it keeps is shown')

    def test_r15_words_1_the_junction_never_prints_the_proximal_thighs_value_and_the_entry_still_lists_it(self):
        texts, raw, said, _ = shapes()['r15_words_1_the_other_row_cites_a_repeat']
        written = draft('r15w1', texts, raw).evaluate()
        self.assertEqual(cell_texts(written, 'reflux'), ['', '5 seconds,'])
        printed = {position for sentence in written.dictated() for position in sentence.positions}
        self.assertFalse(set(at(texts, 'S4', '5 seconds.')) & printed, "the proximal thigh's S4 copy prints nowhere")
        self.assertFalse(set(at(texts, 'S4', '.5 seconds,')) & printed)
        listed = [entry for entry in written.entries if entry.kind == checks.UNPLACED]
        self.assertTrue(any(set(at(texts, 'S4', '.5 seconds,')) <= set(entry.positions) for entry in listed),
                        'the words its labels point at stay on the list where they were said')
        self.assertEqual([label for label, _, _ in n2(written)], [said])

    def test_r16_words_1_a_restating_sentence_and_the_referees_a_never_sign_the_slip(self):
        """R16-WORDS-1: an impression sentence prints the true '.5 seconds,' (so no leftover card names it) and the
        referee would answer A - the cell now prints nothing, so there is no dispute to answer: its card asks."""
        texts = REPEAT
        raw = answer(texts, [junction(texts, [cell('reflux', slip(texts))]),
                             proximal(texts, [cell('reflux', src(texts, 'S5', '5 seconds,'))])],
                     sentences=[('impression', src(texts, 'S4', 'Reflux, junction .5 seconds, proximal thigh'))])
        written = draft('r16w1', texts, raw).evaluate()
        self.assertEqual(cell_texts(written, 'reflux'), ['', '5 seconds,'])
        self.assertEqual([label for label, _, _ in n2(written)], [card(ROW1, both('.5 seconds,', '5 seconds'))])
        from dictation.note import labels
        heard = labels.read_check(_checker(written, [(number, column, at(texts, segment, phrase))
                                                     for number, row in enumerate(TRUTH[texts])
                                                     for column, segment, phrase in row]),
                                  written.transcript, draft('r16w1', texts, raw).template)
        self.assertTrue(heard.valid, heard.problem)
        self.assertEqual(labels.disputes(written, heard), [], 'an empty cell is no dispute: the referee is never asked')

    def test_a_mixed_merged_cell_names_every_reading_and_never_says_not_found(self):
        """R15-WORDS-2's class: the writer gave row 1's Reflux column several cells, merged into one (D792 (2)); every
        source of it whose labels fail is named with both its readings - a slip, a quote said more than once, a quote said
        nowhere - and the merged cell never reads 'Not found in your dictation'."""
        g = GROUPED
        twice = {'segment': 'S4', 'tags': [], 'words': 'seconds'}
        nowhere = slip(g, quoted='7 seconds')
        cases = {
            # red at 1343b0cda: the slip pinned on the proximal thigh's copy (no other row's cell cites it)
            'said_twice_then_slip_no_other_cell': (
                [junction(g, [cell('reflux', twice), cell('reflux', slip(g))]), proximal(g)],
                card(ROW1, no_labels('seconds'), both('.5 seconds,', '5 seconds')), ['', None]),
            # red at 1343b0cda: 'Not found in your dictation' - false of the slip, whose words were said
            'said_nowhere_then_crossed_slip': (
                [junction(g, [cell('reflux', nowhere), cell('reflux', slip(g))]),
                 proximal(g, [cell('reflux', src(g, 'S4', '5 seconds.'))])],
                card(ROW1, both('.5 seconds,', '7 seconds'), both('.5 seconds,', '5 seconds')), ['', '5 seconds.']),
            'valid_then_slip': (
                [junction(g, [cell('reflux', src(g, 'S4', 'Reflux,')), cell('reflux', slip(g))]),
                 proximal(g, [cell('reflux', src(g, 'S4', '5 seconds.'))])],
                card(ROW1, both('.5 seconds,', '5 seconds'), tail=REST), ['Reflux,', '5 seconds.']),
            'slip_said_twice_and_nowhere_in_three_cells': (
                [junction(g, [cell('reflux', slip(g)), cell('reflux', twice), cell('reflux', nowhere)]), proximal(g)],
                card(ROW1, both('.5 seconds,', '5 seconds'), no_labels('seconds'), both('.5 seconds,', '7 seconds')),
                ['', None]),
        }
        for name, (rows, said, printed) in cases.items():
            with self.subTest(variant=name):
                written = draft(name, g, answer(g, rows)).evaluate()
                self.assertTrue(written.readable, (name, written.reason))
                self.assertEqual(cell_texts(written, 'reflux'), printed, name)
                labels_ = [label for label, _, _ in n2(written)]
                self.assertEqual(labels_, [said], name)
                self.assertNotIn(checks.SENTENCE_MARKS['not_found'], labels_)

    def test_a_prose_sentence_whose_labels_fail_prints_nothing_and_says_both_readings(self):
        g = GROUPED
        raw = answer(g, [junction(g, [cell('reflux', src(g, 'S4', '.5 seconds,'))]),
                         proximal(g, [cell('reflux', src(g, 'S4', '5 seconds.'))])],
                     sentences=[('impression', src(g, 'S4', '.5 seconds,', words='5 seconds'))])
        written = draft('prose', g, raw).evaluate()
        self.assertEqual(cell_texts(written, 'reflux'), ['.5 seconds,', '5 seconds.'])
        printed = [sentence for sentence in written.dictated() if not sentence.column and not sentence.positions]
        self.assertEqual(len(printed), 1, 'the impression sentence prints nothing (B6n printed the proximal copy twice)')
        self.assertFalse([item for item in written.open if item['kind'] == 'used_twice'])
        self.assertEqual([label for label, _, _ in n2(written)],
                         [card('Impression', both('.5 seconds,', '5 seconds'))])  # an item printing nothing: no number

    def test_a_set_aside_entry_whose_labels_fail_claims_nothing_its_words_listed_where_said(self):
        """A set-aside entry whose labels fail claims no copy by surface (B6n's said-once rule took the copy a cell
        prints and made it 'used and set aside', its Leave it out then taking the cell's value out); its words stay
        printed or listed where they were said, as no entry's."""
        g = GROUPED
        raw = answer(g, [junction(g, [cell('reflux', src(g, 'S4', '.5 seconds,'))]),
                         proximal(g, [cell('reflux', src(g, 'S4', '5 seconds.'))])],
                     set_aside=[dict(src(g, 'S4', '.5 seconds,', words='5 seconds.'), why='repetition', kept_as=[])])
        written = draft('set-aside', g, raw).evaluate()
        self.assertEqual(cell_texts(written, 'reflux'), ['.5 seconds,', '5 seconds.'])
        writer_id = written.answer['set_aside'][0]['id']
        self.assertEqual([entry for entry in written.entries if entry.writer_id == writer_id], [],
                         'it claims nothing - never the copy a cell prints')

    def test_a_fact_whose_labels_fail_is_not_located_and_its_flag_says_both_readings(self):
        """A fact cited with labels that fail is never located by rank on 'today's location' (B6n: the first copy in its
        scope - here row 2's value, closing the question silently on the wrong copy); its flag opens in true words."""
        g = GROUPED
        rows = [junction(g, [cell('reflux', src(g, 'S4', '.5 seconds,'))]),
                proximal(g, [cell('reflux', src(g, 'S4', '5 seconds.'))])]
        raw = answer(g, rows)
        raw['facts'] = [dict(fact, status='dictated', missing='', sources=[slip(g)]) if fact['fact'] == 'reflux_times'
                        else fact for fact in raw['facts']]
        written = draft('fact', g, raw).evaluate()
        self.assertEqual(flag(written, 'reflux_times'), (
            'fact_labels', "The writer's labels and its words disagree: " + both('.5 seconds,', '5 seconds')))
        valid = answer(g, rows)
        valid['facts'] = [dict(fact, status='dictated', missing='', sources=[src(g, 'S4', '.5 seconds,')])
                          if fact['fact'] == 'reflux_times' else fact for fact in valid['facts']]
        self.assertIsNone(flag(draft('fact-valid', g, valid).evaluate(), 'reflux_times'), 'a valid tag: located, closed')

    def test_a_kept_copy_whose_labels_fail_is_never_linked_by_rank(self):
        """A repetition's kept copy cited with labels that fail is never located by rank (B6n: the first copy a sentence
        claims - row 2's '5 seconds.' - linked as the kept words, the entry offering Keep both / Keep the printed one
        over another row's value); its entry is asked with its own choices."""
        t = REPEATED
        rows = [junction(t, [cell('reflux', src(t, 'S4', '.5 seconds,', nth=2))]),
                proximal(t, [cell('reflux', src(t, 'S4', '5 seconds.'))])]
        entry = dict(src(t, 'S4', 'junction .5 seconds,'), why='repetition',
                     kept_as=[src(t, 'S4', '.5 seconds,', nth=2, words='5 seconds.')])
        written = draft('kept', t, answer(t, rows, set_aside=[entry])).evaluate()
        [made] = [each for each in written.entries if each.writer_id == written.answer['set_aside'][0]['id']]
        self.assertIsNone(made.kept_as, 'never linked to another row\'s value')
        self.assertFalse(written.valid_link(made))
        self.assertEqual(written.choice_labels(made), checks.CHOICE_LABELS)
        segments = [{'label': f'S{n}', 'text': text} for n, text in enumerate(t, 1)]
        counted = checks.label_counts(written.answer, segments)  # O3's counts: the kept copy one of its own kind, failed
        self.assertEqual({key: counted[key] for key in ('set_aside', 'set_aside_failed', 'kept_copies', 'kept_copies_failed')},
                         {'set_aside': 1, 'set_aside_failed': 0, 'kept_copies': 1, 'kept_copies_failed': 1})
        good = dict(entry, kept_as=[src(t, 'S4', '.5 seconds,', nth=2)])
        written = draft('kept-valid', t, answer(t, rows, set_aside=[good])).evaluate()
        [made] = [each for each in written.entries if each.writer_id == written.answer['set_aside'][0]['id']]
        self.assertEqual(made.kept_as, tuple(at(t, 'S4', '.5 seconds,', 2)), 'a valid tag: linked as before')

    def test_a_self_corrections_kept_copy_whose_labels_fail_is_never_located_by_its_place(self):
        """A self-correction's kept copy cited with labels that fail is never located by its place (B6n: the first copy
        of its quoted words after the corrected ones - here row 2's '5 seconds.' - linked as the words that replaced
        them); a valid tag links the copy it labels, as before."""
        t = REPEATED
        rows = [junction(t, [cell('reflux', src(t, 'S4', '.5 seconds,', nth=2))]),
                proximal(t, [cell('reflux', src(t, 'S4', '5 seconds.'))])]
        entry = dict(src(t, 'S4', 'junction .5 seconds,'), why='self_correction',
                     kept_as=[src(t, 'S4', '.5 seconds,', nth=2, words='5 seconds.')])
        written = draft('kept-self', t, answer(t, rows, set_aside=[entry])).evaluate()
        [made] = [each for each in written.entries if each.writer_id == written.answer['set_aside'][0]['id']]
        self.assertIsNone(made.kept_as, "never row 2's value as the words that replaced his")
        good = dict(entry, kept_as=[src(t, 'S4', '.5 seconds,', nth=2)])
        written = draft('kept-self-valid', t, answer(t, rows, set_aside=[good])).evaluate()
        [made] = [each for each in written.entries if each.writer_id == written.answer['set_aside'][0]['id']]
        self.assertEqual(made.kept_as, tuple(at(t, 'S4', '.5 seconds,', 2)), 'a valid tag: linked as before')


class O1TheControlsTests(SimpleTestCase):
    """What O1 leaves exactly as it was: a VALID tag (the comparison - loose_surface, the word count - unchanged), an
    untagged note-answer@2 table draft (the said-once rule), and every note without a table."""

    def test_valid_tags_pin_their_run_whatever_else_was_said(self):
        g = GROUPED
        for quoted, printed in (('.5 seconds,', '.5 seconds,'), ('.5 seconds', '.5 seconds,'),
                                ('.5 SECONDS;', '.5 seconds,')):
            with self.subTest(quoted=quoted):
                raw = answer(g, [junction(g, [cell('reflux', src(g, 'S4', '.5 seconds,', words=quoted))]),
                                 proximal(g, [cell('reflux', src(g, 'S4', '5 seconds.'))])])
                written = draft(quoted, g, raw).evaluate()
                self.assertEqual(cell_texts(written, 'reflux'), [printed, '5 seconds.'])
                self.assertEqual(n2(written), [])

    def test_an_untagged_table_draft_keeps_the_said_once_rule(self):
        g = GROUPED
        raw = answer(g, [junction(g, [cell('reflux', src(g, 'S4', '.5 seconds,'))]),
                         proximal(g, [cell('reflux', src(g, 'S4', '5 seconds.'))])])
        written = draft('untagged', g, tables.without_tags(raw)).evaluate()
        self.assertFalse(checks.labelled_answer(written.answer), 'stored as note-answer@2')
        self.assertEqual(cell_texts(written, 'reflux'), ['.5 seconds,', '5 seconds.'], 'each said once: pinned')
        slipped = answer(g, [junction(g, [cell('reflux', slip(g))]), proximal(g)])
        written = draft('untagged-slip', g, tables.without_tags(slipped)).evaluate()
        self.assertEqual(cell_texts(written, 'reflux'), ['5 seconds.', None], "release 4.2's said-once rule, kept for @2")
        self.assertEqual(n2(written), [])

    def test_a_note_without_a_table_keeps_its_words_and_its_keep(self):
        from tests import dictation_round_cases as rc
        case = next(case for case in rc.CASES.values() if tuple(case['template']) != rc.VEIN)
        texts = list(case['texts'])
        raw = aw.Draft(case).raw
        raw['sections'][0]['items'][0]['sentences'][0]['sources'][0]['words'] = 'zorbled quintessa'  # said nowhere
        written = aw.Draft(case, raw=raw).evaluate()
        self.assertTrue(written.readable, written.reason)
        self.assertFalse(written.by_eye)
        found = n2(written)
        self.assertTrue(found, texts)
        self.assertTrue(all(label == checks.SENTENCE_MARKS['not_found'] for label, _, _ in found), found)
        self.assertTrue(all(choices == ['Keep as your own', 'Type it as it should read', 'Delete it']
                            for _, _, choices in found))


def _checker(evaluation, cells):
    """A checker's answer text hearing ``cells`` [(row index, column, positions)] of the superficial table."""
    import json
    words = evaluation.transcript.words
    rows = {}
    for number, column, positions in cells:
        rows.setdefault(number, []).append({'column': column, 'tags': [tables.label(p) for p in positions],
                                            'words': ' '.join(words[p].text for p in positions)})
    return json.dumps({'tables': {'superficial': {'rows': [{'cells': rows[n]} for n in sorted(rows)]},
                                  'perforators': {'rows': []}}})


# --- signed end to end: lane T's stage in replay, the check on lane W's run_job, the page's own clicks, Sign ------------
def signed_answer(texts, raw):
    """``raw`` with the facts lane T's reader holds the template to (the legs said in S1) - every other fact not
    dictated."""
    made = dict(raw)
    made['facts'] = [dict(fact, status='dictated', missing='', sources=[src(texts, 'S1', 'right leg')])
                     if fact['fact'] == 'legs' else fact for fact in raw['facts']]
    return made


# the truthful checker of each dictation: every row's own spoken copies (the junction's reflux its '.5 seconds,')
TRUTH = {
    GROUPED: [[('vein', 'S3', 'great saphenous vein at the junction'), ('diameter', 'S3', '6 millimeters,'),
               ('reflux', 'S4', '.5 seconds,')],
              [('vein', 'S3', 'proximal thigh'), ('diameter', 'S3', '5 millimeters.'), ('reflux', 'S4', '5 seconds.')]],
    REPEAT: [[('vein', 'S3', 'great saphenous vein at the junction'), ('diameter', 'S3', '6 millimeters,'),
              ('reflux', 'S4', '.5 seconds,')],
             [('vein', 'S3', 'proximal thigh'), ('diameter', 'S3', '5 millimeters.'), ('reflux', 'S5', '5 seconds,')]],
    NO_REFLUX: [[('vein', 'S3', 'great saphenous vein at the junction'), ('diameter', 'S3', '6 millimeters,'),
                 ('reflux', 'S4', '2 seconds.')],
                [('vein', 'S3', 'proximal thigh'), ('diameter', 'S3', '5 millimeters.'), ('reflux', 'S5', 'no reflux.')]],
}


class SignedShape:
    """One shape signed (mixed into SignedCase): its card answered by the page's own 'Type it as it should read' with the
    value he dictated; every other open part answered as the sign path answers it; then the signed text, the coded
    paste, the Word file and the PDF read (assertShownSignedCodedPrinted). The checker hears the truth."""
    SHAPE = None
    TYPED = {ROW1: '.5 seconds', ROW2: '5 seconds'}
    REFEREE = None

    def shape(self):
        return shapes()[self.SHAPE]

    @property
    def SEGMENTS(self):  # noqa: N802 - SignedCase's own name
        return self.shape()[0]

    def writer_answer(self):
        texts, raw = self.shape()[:2]
        return signed_answer(texts, raw)

    def checker_cells(self, evaluation):
        texts = self.SEGMENTS
        return [(number, column, at(texts, segment, phrase)) for number, row in enumerate(TRUTH[texts])
                for column, segment, phrase in row]

    def next_click(self, review, buttons, chosen):
        answer_ = [button['dataset'] for button in buttons if button['dataset'].get('action') == 'answer']
        for item in review['items']:
            place = item['label'].split(':')[0]
            if item['kind'] == 'not_found' and place in self.TYPED:
                self.asked.append(item['label'])
                return next(d for d in answer_ if d.get('item') == item['id'] and d.get('choice') == 'edit'), \
                    self.TYPED[place]
        return super().next_click(review, buttons, chosen)

    def test_its_card_is_answered_before_sign_and_the_typed_value_is_signed(self):
        self.asked = []
        dictation = self.walked()
        said = self.shape()[2]
        self.assertIn(said, self.asked, 'signed only after his answer to the card naming both readings')
        rows = '\n'.join(self.signed_rows(dictation))
        if said.split(':')[0] == ROW1:
            self.assertIn('Vein and segment: great saphenous vein at the junction; Diameter: 6 millimeters,; '
                          'Reflux: .5 seconds', rows)
        self.assertNotIn('junction; Diameter: 6 millimeters,; Reflux: 5 seconds.', rows, 'never the tenfold value')
        self.assertEqual(dm.Dictation.objects.get(pk=dictation.pk).state, dm.Dictation.SIGNED)


class SignedR15Words1Tests(SignedShape, SignedCase):
    SHAPE = 'r15_words_1_the_other_row_cites_a_repeat'


class SignedNoOtherCellTests(SignedShape, SignedCase):
    SHAPE = 'b_the_other_row_has_no_reflux_cell'


class SignedSetAsideTests(SignedShape, SignedCase):
    SHAPE = 'c_held_by_a_set_aside_entry'


class SignedProseTests(SignedShape, SignedCase):
    SHAPE = 'd_printed_by_a_prose_sentence'


class SignedNotLabelsTests(SignedShape, SignedCase):
    SHAPE = 'e_the_other_row_cites_with_tags_that_are_not_labels'


class SignedNoRowTests(SignedShape, SignedCase):
    SHAPE = 'f_the_other_row_has_no_row'


class SignedNoWordsTests(SignedShape, SignedCase):
    SHAPE = 'g_no_words_with_labels'


class SignedDroppedNoTests(SignedShape, SignedCase):
    SHAPE = 'a_quote_that_drops_a_leading_no'
    TYPED = {ROW2: 'no reflux.'}

    def test_its_card_is_answered_before_sign_and_the_typed_value_is_signed(self):
        self.asked = []
        dictation = self.walked()
        self.assertIn(self.shape()[2], self.asked)
        rows = '\n'.join(self.signed_rows(dictation))
        self.assertIn('Vein and segment: proximal thigh; Diameter: 5 millimeters.; Reflux: no reflux.', rows)
        self.assertNotIn('Reflux: reflux.', rows, "never the value without its 'no'")


class SignedR16Words1RefereeATests(SignedShape, SignedCase):
    """R16-WORDS-1 end to end: the writer restates the finding in the impression (the true '.5 seconds,' prints there)
    and the referee would answer A - the junction's card asks, and the note signs only what he typed."""
    SHAPE = 'r15_words_1_the_other_row_cites_a_repeat'
    REFEREE = ['A']

    def writer_answer(self):
        texts = REPEAT
        raw = answer(texts, [junction(texts, [cell('reflux', slip(texts))]),
                             proximal(texts, [cell('reflux', src(texts, 'S5', '5 seconds,'))])],
                     sentences=[('impression', src(texts, 'S4', 'Reflux, junction .5 seconds, proximal thigh'))])
        return signed_answer(texts, raw)


# --- O3: the disagreements counted, an audit row of counts only (the owner's Fable answer: "log every disagreement") ------
import datetime  # noqa: E402
from decimal import Decimal  # noqa: E402
from unittest import mock  # noqa: E402

from django.db import OperationalError  # noqa: E402
from django.utils import timezone  # noqa: E402

from dictation import jobs as dictation_jobs  # noqa: E402
from dictation import worker  # noqa: E402
from dictation.note import labels as note_labels  # noqa: E402
from studio import console  # noqa: E402
from studio.fable import pricing  # noqa: E402
from studio.models import AuditEvent  # noqa: E402
from tests import dictation_table_checker_support as cs  # noqa: E402
from tests.test_dictation_stage import NOW, FakeWriter, StageCase  # noqa: E402
from tests.test_dictation_table_checker_stage import ANSWER, said  # noqa: E402
from tests.test_dictation_table_round14 import DECLINED, HookWriter, pricing_units  # noqa: E402
from tests.test_dictation_table_round15 import RecheckGateCase, rows_of, said_as  # noqa: E402

COUNTED = 'dictation.note_labels_counted'
COUNT_KEYS = ('cells', 'cells_failed', 'sentences', 'sentences_failed', 'set_aside', 'set_aside_failed', 'kept_copies',
              'kept_copies_failed', 'facts', 'facts_failed')


class O3TheDisagreementsAreCountedTests(RecheckGateCase):
    """When a labelled table draft is stored, ONE audit row with COUNTS ONLY: the sources of the answer by kind and those
    whose tags failed by kind (cell, sentence, set-aside entry, kept copy, fact) - no word, no position, no label; never a
    record in the draft's act log; no row for any other note."""

    def counted(self, dictation):
        made = rows_of(dictation, COUNTED)
        self.assertEqual(len(made), 1, f'one counts row: {made}')
        return made[0][1]

    def test_a_labelled_table_draft_stored_writes_its_counts_and_nothing_else(self):
        dictation, draft, check = self.written()
        data = self.counted(dictation)
        self.assertEqual(set(data), {'dictation', 'run', 'draft', *COUNT_KEYS}, 'ids and counts only')
        self.assertEqual({key: data[key] for key in COUNT_KEYS},
                         {'cells': 9, 'cells_failed': 0, 'sentences': 4, 'sentences_failed': 0, 'set_aside': 1,
                          'set_aside_failed': 0, 'kept_copies': 0, 'kept_copies_failed': 0, 'facts': 3, 'facts_failed': 0})
        self.assertEqual((data['draft'], data['dictation']), (draft.pk, str(dictation.pk)))
        self.assertTrue(all(type(data[key]) is int for key in COUNT_KEYS))
        self.assertFalse([op for op in dm.NoteEdit.objects.filter(draft=draft).values_list('op', flat=True)
                          if COUNTED in str(op) or 'cells_failed' in str(op)], 'never a record in the act log')
        self.assertEqual(said_as(dictation, COUNTED), [(
            "Dictated note: the writer's sources counted, and those whose labels failed",
            'cells 9 · cells_failed 0 · sentences 4 · sentences_failed 0 · set_aside 1 · set_aside_failed 0 · '
            'kept_copies 0 · kept_copies_failed 0 · facts 3 · facts_failed 0')])

    def test_each_kind_whose_tags_fail_is_counted_as_failed(self):
        import copy as copy_
        raw = copy_.deepcopy(ANSWER)
        rows = raw['tables']['superficial']['rows']
        rows[1]['cells'][2]['sources'][0]['words'] = 'reflux.'  # the labels on 'no reflux.', the quote dropping its 'no'
        raw['set_aside'][0]['tags'] = []  # a set-aside entry's words with no labels
        [legs] = [fact for fact in raw['facts'] if fact['fact'] == 'legs']
        legs['sources'][0]['tags'] = legs['sources'][0]['tags'][::-1]  # out of order
        raw['sections'][0]['items'][0]['sentences'][0]['sources'][0]['tags'] = ['zz']  # words '' with a tag: no whole segment
        dictation, draft, check = self.written(raw)
        data = self.counted(dictation)
        self.assertEqual({key: data[key] for key in COUNT_KEYS},
                         {'cells': 9, 'cells_failed': 1, 'sentences': 4, 'sentences_failed': 1, 'set_aside': 1,
                          'set_aside_failed': 1, 'kept_copies': 0, 'kept_copies_failed': 0, 'facts': 3, 'facts_failed': 1})

    def test_the_contract_and_the_console_name_it(self):
        from tests.test_dictation_sign_path import CONTRACT
        self.assertEqual(CONTRACT['audit_events'].get(COUNTED), {'writer': 'T', 'data': ['dictation', 'run', 'draft',
                                                                                          *COUNT_KEYS]})
        self.assertEqual(console.EVENT_DETAIL_KEYS.get(COUNTED), COUNT_KEYS)


class O3NoOtherNoteIsCountedTests(StageCase):
    def test_a_note_without_a_table_writes_no_counts_row(self):
        from tests.test_dictation_stage import answered
        writer = FakeWriter(self.dictation, [answered()])
        self.assertEqual(self.run_stage(writer, self.job).state, dm.DictationJob.SUCCEEDED)
        self.assertEqual(AuditEvent.objects.filter(event=COUNTED).count(), 0)
        self.assertEqual(AuditEvent.objects.filter(event='dictation.note_drafted').count(), 1)


# --- O4: the narrow reads' rows in true words (the lead's D903 (3)) --------------------------------------------------------
class O4TheChecksReadRowsSayWhichReadTests(SimpleTestCase):
    """'dictation.lines_counting', '..._count_failed', '..._sending' and '..._finished' are written for the line check AND
    for the table checker's and the referee's reads (labels._send_one, read table_check / table_referee): their words
    are true of every read that writes them, and the row's own `read` says which (moving B6m's R14-IDEN-1 pin: that a
    read's row showed no detail is what made it say 'lines' of a table read)."""

    def test_each_row_says_a_checks_read_and_which(self):
        from types import SimpleNamespace

        def row(event, **data):
            return console.describe(SimpleNamespace(event=event, data={'dictation': 'd', **data}, encounter_id=None))
        words = {'dictation.lines_counting': 'Dictated note check: token count requested',
                 'dictation.lines_count_failed': 'Dictated note check: token count failed',
                 'dictation.lines_sending': 'Dictated note check: read sent',
                 'dictation.lines_finished': 'Dictated note check: read ended'}
        for event, what in words.items():
            for read in ('table_check', 'table_referee'):
                with self.subTest(event=event, read=read):
                    said_ = row(event, read=read, job='1', run='2', request_sha256='0' * 64)
                    self.assertEqual((said_['what'], said_['details']), (what, f'read {read}'))
            with self.subTest(event=event, read='the line check'):
                said_ = row(event, job='1', run='2', request_sha256='0' * 64)
                self.assertEqual((said_['what'], said_['details']), (what, ''))
                self.assertNotIn('lines', said_['what'], 'never "lines" of a table read')
        self.assertEqual(row('dictation.note_drafted', run='1', draft=2)['details'], '', 'no other event shows a read')


# --- O6 (ii) THE READS (the lead's D908): a read is an attempt that was SENT -----------------------------------------------
class FailsOnce:
    """dictation.jobs.mark_sending raising a database error on its ``nth`` call only (the code's own handled path: the run
    settled not_sent, 'nothing was sent'), else the real one."""

    def __init__(self, nth=1, then=None):
        self.nth, self.calls, self.then, self.real = nth, 0, then, dictation_jobs.mark_sending

    def __call__(self, run, **kwargs):
        self.calls += 1
        if self.calls == self.nth:
            if self.then is not None:
                self.then()
            raise OperationalError('synthetic: the row lock could not be taken')
        return self.real(run, **kwargs)


class R16Gate2AnAttemptThatSentNothingIsNoReadTests(RecheckGateCase):
    """R16-GATE-2, R16-IDEN-2: an attempt that sent nothing (labels._send_one: the reservation or the mark raised, the run
    settled not_sent) is neither a failed read nor the one re-send - its own end is never recorded as a read sent once
    more, and the first read actually SENT that fails still gets its one re-send (the owner's D894 (i))."""

    def run_with(self, dictation, check, outcomes, failing):
        writer = FakeWriter(dictation, outcomes)
        with mock.patch.object(dictation_jobs, 'mark_sending', side_effect=failing):
            end = self.loop(writer, check)
        return writer, end

    def test_a_then_a_valid_read_is_checked_with_no_re_send_said(self):
        dictation, draft, check = self.written()
        writer, end = self.run_with(dictation, check, [self.agreeing(dictation)], FailsOnce())
        self.assertEqual((end, len(writer.sends)), (dm.DictationJob.SUCCEEDED, 1))
        made = self.the_record(draft)
        self.assertEqual((made['state'], made.get('resent'), made.get('resend_refused')), (note_labels.CHECKED, None, None))
        self.assertEqual(rows_of(dictation, 'dictation.table_check_resent', 'dictation.table_check_resend_refused'), [])

    def test_b_then_a_hold_no_read_was_made_and_none_is_said_refused(self):
        dictation, draft, check = self.written()
        writer, end = self.run_with(dictation, check, [self.agreeing(dictation)], FailsOnce(then=lambda: self.hold(dictation)))
        self.assertEqual(len(writer.sends), 0)
        made = self.the_record(draft)
        self.assertEqual((made['state'], made['kind'], made.get('resent'), made.get('resend_refused')),
                         (note_labels.NOT_CHECKED, note_labels.HOLD, None, None))
        self.assertEqual(rows_of(dictation, 'dictation.table_check_resent', 'dictation.table_check_resend_refused'), [])

    def test_c4b_the_first_read_sent_and_declined_gets_its_one_re_send(self):
        dictation, draft, check = self.written()
        writer, end = self.run_with(dictation, check, [DECLINED, self.agreeing(dictation)], FailsOnce())
        self.assertEqual((end, len(writer.sends)), (dm.DictationJob.SUCCEEDED, 2), 'the declined read sent once more')
        made = self.the_record(draft)
        self.assertEqual(made['state'], note_labels.CHECKED)
        sent_first = [run for run in self.runs(dictation) if run.state != dm.DictationRun.NOT_SENT][0]
        self.assertEqual(made.get('resent'), {note_labels.TABLE_CHECK: {'kind': 'declined', 'run': str(sent_first.pk)}},
                         'the read sent once more is the one that was sent and failed')
        self.assertEqual(said_as(dictation, 'dictation.table_check_resent'),
                         [('Dictated note table rows: a read sent once more', 'kind declined · read table_check')])

    def test_the_referee_arm_the_same(self):
        dictation, draft, check = self.written()
        heard, found = self.disputed(dictation)
        writer, end = self.run_with(dictation, check, [said(heard), DECLINED, said(cs.referee_answer(found, ['A']))],
                                    FailsOnce(nth=2))
        self.assertEqual((end, len(writer.sends)), (dm.DictationJob.SUCCEEDED, 3), 'checker, referee, its re-send')
        made = self.the_record(draft)
        self.assertEqual((made['referee']['state'], set(made.get('resent') or {})),
                         (note_labels.CHECKED, {note_labels.REFEREE_READ}))

    def test_an_attempt_that_sent_nothing_is_tried_once_more_never_twice(self):
        dictation, draft, check = self.written()
        failing = FailsOnce()
        failing.nth = None  # every mark fails

        def always(run, **kwargs):
            failing.calls += 1
            raise OperationalError('synthetic: the row lock could not be taken')
        writer, end = self.run_with(dictation, check, [self.agreeing(dictation)], always)
        self.assertEqual((len(writer.sends), failing.calls), (0, 2), 'tried once more, then ended')
        made = self.the_record(draft)
        self.assertEqual((made['state'], made['kind'], made.get('resent'), made.get('resend_refused')),
                         (note_labels.NOT_CHECKED, note_labels.FAILED, None, None))


class R16Gate3TheRecordSaysWhatTheSendReturnedTests(RecheckGateCase):
    """R16-GATE-3: the re-send's end is said from what its send returned, never from a later re-read of its run - a
    Discard landing after the re-send settled (deleting the dictation's runs) never turns a sent read into a refused one."""

    def test_a_discard_after_the_re_sends_settle_never_says_it_was_refused(self):
        dictation, draft, check = self.written()
        real = dictation_jobs.settle
        settles = []

        def settle(run, outcome, **kwargs):
            settled = real(run, outcome, **kwargs)
            settles.append(run.pk)
            if len(settles) == 2:
                self.assertEqual(self.client.post(f'/api/dictations/{dictation.pk}/discard').status_code, 200)
            return settled
        writer = FakeWriter(dictation, [DECLINED, DECLINED])
        with mock.patch.object(dictation_jobs, 'settle', side_effect=settle):
            self.loop(writer, check)
        self.assertEqual(len(writer.sends), 2)
        self.assertFalse(dm.Dictation.objects.filter(pk=dictation.pk).exists(), 'discarded')
        self.assertEqual([event for event, _ in rows_of(dictation, 'dictation.table_check_resent',
                                                        'dictation.table_check_resend_refused')],
                         ['dictation.table_check_resent'], 'a read sent once more - as its send returned')


class R16Gate1TheReQueueAsksRoomOnlyForWhatItWillSendTests(RecheckGateCase):
    """R16-GATE-1: the lost check's re-queue gate asks room only for what the queued job will send - a valid read it
    reuses (the checker's, the referee's) reserves nothing; inside the band where B6n's gate demanded a checker read's
    worst case for a job that sends nothing, it is queued, sends nothing and records the check."""
    LEAST = pricing.worst_case_usd(1, note_labels.CHECK_MAX_TOKENS, attempts=1)
    REAL = pricing.worst_case_usd(5_000, note_labels.CHECK_MAX_TOKENS, attempts=1)

    def spend_to(self, dictation, target):
        spent = dictation_jobs.spent_usd(dictation)
        dm.DictationRun.objects.create(dictation=dictation, purpose=dm.DictationRun.CHECK_TABLE,
                                       account=dm.DictationRun.ANTHROPIC, state=dm.DictationRun.SUCCEEDED, sent=True,
                                       request_sha256='5' * 64, cost_units=pricing_units(str(target - spent)))
        self.assertEqual(dictation_jobs.spent_usd(dictation), target)

    def lost_with_a_valid_read(self):
        """The server's bound ends the check while its valid checker read is out (R14-GATE-3's shape): lost, no record."""
        dictation, draft, check = self.written()
        writer = HookWriter(dictation, [self.agreeing(dictation)], hooks={1: self.bound(dictation, check)})
        self.loop(writer, check)
        self.assertEqual(self.records(draft), [])
        self.beat(0)
        return dictation, draft, check

    def test_r16_gate_1_a_reusable_read_inside_the_band_is_queued_sends_nothing_and_is_checked(self):
        dictation, draft, check = self.lost_with_a_valid_read()
        self.spend_to(dictation, Decimal(3) - (self.LEAST + self.REAL) / 2)
        self.assertEqual(note_labels.requeue_lost_checks(now=NOW), 1, 'room for what it sends: nothing')
        writer, end = self.checked(dictation, self.check_jobs(dictation)[1], [said('never asked')])
        self.assertEqual((end, len(writer.sends)), (dm.DictationJob.SUCCEEDED, 0))
        made = self.the_record(draft)
        self.assertEqual((made['state'], made.get('reused')), (note_labels.CHECKED, True))
        self.assertEqual(self.check_items(dictation), [])

    def test_the_referees_reusable_answer_reserves_nothing_either(self):
        dictation, draft, check = self.written()
        heard, found = self.disputed(dictation)
        writer = HookWriter(dictation, [said(heard), DECLINED, said(cs.referee_answer(found, ['A']))],
                            hooks={3: self.bound(dictation, check)})
        self.loop(writer, check)
        self.assertEqual(self.records(draft), [])
        self.beat(0)
        self.spend_to(dictation, Decimal(3) - (self.LEAST + self.REAL) / 2)
        self.assertEqual(note_labels.requeue_lost_checks(now=NOW), 1)
        writer, end = self.checked(dictation, self.check_jobs(dictation)[1], [said('never asked')])
        self.assertEqual((end, len(writer.sends)), (dm.DictationJob.SUCCEEDED, 0), 'the checker and the referee reused')
        made = self.the_record(draft)
        self.assertEqual((made['state'], made['referee'].get('reused')), (note_labels.CHECKED, True))
        self.assertEqual(self.check_items(dictation), [])

    def test_control_with_no_reusable_read_the_gate_still_asks_room_for_the_checkers_send(self):
        dictation, draft, check = self.lost(runs=[(dm.DictationRun.FAILED, 'declined')])
        self.spend_to(dictation, Decimal(3) - (self.LEAST + self.REAL) / 2)
        self.assertEqual(note_labels.requeue_lost_checks(now=NOW), 0, 'its send could not fit: it waits')


class R16Iden1TheWaitedRowTellsItsArmsApartTests(RecheckGateCase):
    """R16-IDEN-1: the table check's bound writes 'dictation.table_checked' for a check no thread took up and for one a
    thread took up and lost with its loop - the row says which, as the line check's own (state_was)."""

    def test_both_arms(self):
        for arm in ('queued', 'running'):
            with self.subTest(arm=arm):
                dictation, draft, check = self.written()
                self.beat(600)
                if arm == 'running':
                    claimed = worker.claim_next(timezone.now() - datetime.timedelta(seconds=worker.STALE_JOB_SECONDS + 60))
                    self.assertEqual(claimed.pk, check.pk)
                else:
                    dm.DictationJob.objects.filter(pk=check.pk).update(
                        created_at=timezone.now() - datetime.timedelta(hours=1))
                self.assertEqual(note_labels.end_unclaimed_checks(dictation.pk), 1)
                [(_, data)] = rows_of(dictation, 'dictation.table_checked')
                self.assertEqual(data.get('state_was'), arm)
                self.assertEqual(said_as(dictation, 'dictation.table_checked'), [(
                    'Dictated note table rows: double-check ended',
                    f'kind waited · state not_checked · recorded False · state_was {arm}')])
