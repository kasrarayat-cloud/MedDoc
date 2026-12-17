"""Ruling R1 (the owner's D960; the anesthesia build's S2, its plan's section 5): reading a line's anesthesia block
(studio/fable/result.py) - in an anesthesia round alone, and leniently.

- anesthesia_block: the block as written, every field present (an absent field that may be null read as null) when it
  holds exactly the plan's fields, each in its values; None for anything else - a missing field that may not be null, a
  key outside the fields, a value outside its values, no object. S2's clinical refutation: minutes written as ASCII
  digits alone read as their whole number, as a JSON integer does, and anything else written as text still reads as no
  block (S2-CLIN-4); the assistant's provider value is written out, 'aa' no longer one (S2-CLIN-3).
- combine with ``anesthesia``: each code row - the reader's lines and the checker's missed codes - carries its block. A
  missing or unreadable block holds a ready line (to needs_review) and keeps every other status - S2's clinical
  refutation, S2-CLIN-1: a needs_answer line stays needs_answer and a not_supported line not_supported, so the
  encounter's state and the decisions a member may record are those of a block that reads (S2's test that pinned every
  status to needs_review is replaced on purpose) -, gives the line CPT Studio's own reason, keeps what was written in the
  round's problems, never makes the answer Unreadable and changes nothing else of the line. A time line's minutes stay in
  the block and its units as written: nothing moves minutes into units (the plan's settlement a).
- listing with ``anesthesia``: each line carries its block as the reader wrote it, and the checker's user text holds it
  escaped on its own lines' JSON.
- Without ``anesthesia`` (every other round) a block is never read: combine's rows and the listing are what they were
  for the same answers with no block in them.
- The section-word cost (the plan's section 9): an analysis line led by a section's word - an anesthesia end time
  written as "End: 10:11" - leaves the round's diagnosis sections unread, which is why A8 tells the coder to begin no
  analysis line with one.

Synthetic answers only: the codes, times and roles are test values for the shape, never coding advice.
"""
import json
import sys
from types import SimpleNamespace

from django.test import SimpleTestCase

from studio import decisions, state
from studio.fable import prompts
from studio.fable import result
from tests.support import coding as f
from tests.support import rounds as r

TIME = '00812'  # synthetic test values in the code shape, never coding advice
CANDIDATE, BLOCK, QUALIFYING, MISSED = '00811', '64488', '99100', '01996'
DX = [f.diagnosis('Z12.11', 'ready', reason='The visit is a screening colonoscopy.')]
# the direction facts' question a line waits on (ruling R3 (e)): synthetic words
DIRECTION = ('Who personally performed, directed or supervised the anesthesia, the most cases directed at once, and was '
             'every condition of medical direction met?')
# blocks no revision reads: none written, null, minutes with a unit, a key outside the fields, no object, a mode outside
# its values
UNREAD_BLOCKS = (('missing', None), ('null', 'null'), ('minutes with a unit', {**f.anesthesia(), 'minutes': '27 min'}),
                 ('a key outside the fields', {**f.anesthesia(), 'time_units': 1.8}), ('no object', 'MAC 08:02-08:29'),
                 ('a mode outside its values', f.anesthesia(mode='MAC')))


def coded(code, status, block=None, *, units=None, modifiers=(), question=None):
    """A reader's code line carrying ``block`` (f.anesthesia() by default; a time line's units null, as A8 says)."""
    return f.anesthetized(f.code(code, status, units=units, modifiers=modifiers, question=question), block)


def agreeing(label, item):
    """A review that belongs to ``label`` and states exactly the line's own code, units, modifiers and status."""
    return {**r.review(label, item['code'], 'agree', status=item['status']), 'correct_units': item['units'],
            'correct_modifiers': list(item['modifiers'])}


def round_of(items, *, missed=()):
    """(reader, checker): ``items`` as the reader's lines, each agreed to exactly by a review, ``missed`` the checker's
    missed codes; the diagnoses agreed too."""
    reader = f.reader_result(items, diagnoses=DX)
    checker = f.checker_result([agreeing(f'L{number}', item) for number, item in enumerate(items, start=1)],
                               missed=list(missed), diagnosis_reviews=[f.dx_review('D1', 'Z12.11')])
    return reader, checker


def stripped(answer, key='codes'):
    """``answer`` with no "anesthesia" on its lines (the reader's codes, or the checker's missed codes)."""
    return {**answer, key: [{name: value for name, value in item.items() if name != 'anesthesia'}
                            for item in answer.get(key) or ()]}


def without(row, *keys):
    return {key: value for key, value in row.items() if key not in keys}


def carrying(line, block):
    """``line`` carrying ``block`` as UNREAD_BLOCKS names it: None writes no block at all, 'null' a JSON null."""
    if block is None:
        return line
    return {**line, 'anesthesia': None if block == 'null' else block}


def derived(combined):
    """The encounter's state a round of ``combined``'s rows gives, with no decision recorded (studio.state.derive)."""
    return state.derive(SimpleNamespace(state='done', failure_kind='', codes=combined['codes'],
                                        diagnoses=combined['diagnoses']), current={})


class AnesthesiaBlockTests(SimpleTestCase):
    def test_a_block_of_the_plan_s_fields_and_values_reads_as_written(self):
        written = f.anesthesia()
        read = result.anesthesia_block(written)
        self.assertEqual(read, written)
        self.assertEqual(list(read), list(prompts.ANESTHESIA_FIELDS))
        self.assertIsNot(read, written)  # a fresh object: the row never shares the answer's
        self.assertIsNot(read['segments'], written['segments'])
        for kind in prompts.ANESTHESIA_KINDS:
            for provider in prompts.ANESTHESIA_PROVIDERS:
                for mode in prompts.ANESTHETIC_MODES:
                    with self.subTest(kind=kind, provider=provider, mode=mode):
                        block = f.anesthesia(kind, provider=provider, mode=mode)
                        self.assertEqual(result.anesthesia_block(block), block)
        # every value the plan's section 5 allows besides: null where a field may be null, no segments, a later page
        for block in (f.anesthesia(add_on_to='L1'), f.anesthesia(add_on_to='L12'), f.anesthesia(date=None),
                      f.anesthesia(segments=()), f.anesthesia(segments=(('23:40', '00:10'), ('00:15', '01:02'))),
                      f.anesthesia(minutes=None), f.anesthesia(minutes=0), f.anesthesia(physical_status=None),
                      f.anesthesia(physical_status='ASA 3E'), f.anesthesia(procedure=None), f.anesthesia(page=12),
                      {**f.anesthesia(), 'procedure': {'quote': 'colonoscopy', 'page': None}},
                      {**f.anesthesia(), 'procedure': {'quote': 'colonoscopy'}}, f.anesthesia(date='2028-02-29')):
            with self.subTest(block=block):
                read = result.anesthesia_block(block)
                self.assertIsNotNone(read)
                self.assertEqual(read['procedure'], block['procedure'] if block['procedure'] is None
                                 else {'quote': block['procedure']['quote'], 'page': block['procedure'].get('page')})

    def test_a_field_that_may_be_null_reads_as_null_when_absent(self):
        for field in ('add_on_to', 'date', 'minutes', 'physical_status', 'procedure'):
            with self.subTest(field=field):
                block = without(f.anesthesia(), field)
                self.assertEqual(result.anesthesia_block(block), {**f.anesthesia(), field: None})
        bare = {'kind': 'no_time', 'provider': 'anesthesiologist', 'segments': [], 'mode': 'not_documented'}
        self.assertEqual(result.anesthesia_block(bare), {**bare, 'add_on_to': None, 'date': None, 'minutes': None,
                                                         'physical_status': None, 'procedure': None})

    def test_anything_else_is_no_block(self):
        for field in ('kind', 'provider', 'segments', 'mode'):  # may not be null: missing, or null
            with self.subTest(missing=field):
                self.assertIsNone(result.anesthesia_block(without(f.anesthesia(), field)))
                self.assertIsNone(result.anesthesia_block({**f.anesthesia(), field: None}))
        outside = {
            'kind': ('Time', 'time ', 'anesthesia', 'units', 7, True, ['time']),
            'provider': ('CRNA', 'nurse', 'anesthesiologist assistant', 'anesthesiologist-assistant', 'aa', 'AA', '',
                         None),
            'mode': ('MAC', 'regional', 'block', ''),
            'add_on_to': ('l1', 'L0', 'L01', 'M1', 'D1', '1', 1, ' L1', 'L1 ', ['L1'], ''),
            'date': ('2026-02-30', '2026-1-5', '2026-13-01', '05/10/2026', '20261005', '2026-10-05T08:02', 20261005,
                     '', '２０２６-10-05'),
            'segments': ('08:02-08:29', {'start': '08:02', 'stop': '08:29'}, [['08:02', '08:29']],
                         [{'start': '8:02', 'stop': '08:29'}], [{'start': '08:02', 'stop': '24:00'}],
                         [{'start': '08:60', 'stop': '09:00'}], [{'start': '08:02'}],
                         [{'start': '08:02', 'stop': '08:29', 'minutes': 27}], [{'start': 802, 'stop': 829}],
                         [{'start': '08:02:00', 'stop': '08:29'}], [None]),
            # minutes as text other than ASCII digits alone: a sign, a decimal point, a unit, a space, a line break, a
            # separator, an exponent, a base, other scripts' digits (S2-CLIN-4)
            'minutes': (-1, 27.0, True, [27], 27.5, '-1', '+27', '27.0', '27 min', ' 27', '27 ', '27\n', '', '2_7',
                        '1,000', '1e3', '0x1B', '\uff12\uff17', '\u0662\u0667', '\u00b2'),
            'physical_status': ('', '  ', 2, ['P2'], {'class': 2}),
            'procedure': ('colonoscopy', {'quote': ''}, {'quote': '   ', 'page': 1}, {'page': 1},
                          {'quote': 'colonoscopy', 'page': 0}, {'quote': 'colonoscopy', 'page': '1'},
                          {'quote': 'colonoscopy', 'page': 1, 'line': 3}, {'quote': 7, 'page': 1}, ['colonoscopy']),
        }
        for field, values in outside.items():
            for value in values:
                with self.subTest(field=field, value=value):
                    self.assertIsNone(result.anesthesia_block({**f.anesthesia(), field: value}))
        self.assertIsNone(result.anesthesia_block({**f.anesthesia(), 'time_units': 1.8}))  # a key outside the fields
        self.assertIsNone(result.anesthesia_block({**f.anesthesia(), 'base_units': 3}))
        for value in (None, [], [f.anesthesia()], 'time', 27, True, json.dumps(f.anesthesia())):
            with self.subTest(value=value):
                self.assertIsNone(result.anesthesia_block(value))

    def test_minutes_written_as_ascii_digits_read_as_their_whole_number(self):
        # S2's clinical refutation, S2-CLIN-4: the texts' shape showed minutes as text while the reader took a JSON
        # integer alone - now a whole number reads either way, and is stored as an integer
        for written, stored in (('27', 27), ('0', 0), ('027', 27), ('480', 480), (27, 27), (0, 0), (None, None)):
            with self.subTest(minutes=written):
                read = result.anesthesia_block({**f.anesthesia(), 'minutes': written})
                self.assertEqual(read, {**f.anesthesia(), 'minutes': stored})
                self.assertIs(type(read['minutes']), type(stored))
                self.assertEqual(list(read), list(prompts.ANESTHESIA_FIELDS))
        self.assertEqual(result.anesthesia_block(without(f.anesthesia(), 'minutes'))['minutes'], None)

    def test_a_digit_string_the_interpreter_cannot_convert_is_no_block_and_raises_nothing(self):
        limit = sys.get_int_max_str_digits()
        if not limit:
            self.skipTest('this interpreter converts digit strings of any length')
        self.assertIsNone(result.anesthesia_block({**f.anesthesia(), 'minutes': '9' * (limit + 1)}))
        self.assertEqual(result.anesthesia_block({**f.anesthesia(), 'minutes': '1' + '0' * (limit - 1)})['minutes'],
                         10 ** (limit - 1))

    def test_the_assistant_s_value_is_written_out(self):
        # S2's clinical refutation, S2-CLIN-3: the provider is the role of the clinician the line is for, as the record
        # names them; the assistant's value no longer reads like a modifier's letters
        self.assertIn('anesthesiologist_assistant', prompts.ANESTHESIA_PROVIDERS)
        self.assertNotIn('aa', prompts.ANESTHESIA_PROVIDERS)
        block = f.anesthesia(provider='anesthesiologist_assistant')
        self.assertEqual(result.anesthesia_block(block), block)
        self.assertIsNone(result.anesthesia_block(f.anesthesia(provider='aa')))


class CombineTests(SimpleTestCase):
    def test_each_code_row_carries_its_block_and_is_otherwise_as_it_was(self):
        items = [coded(TIME, 'ready', modifiers=['QX', 'QS', 'P2']),
                 coded(CANDIDATE, 'not_supported', f.anesthesia(provider='crna')),
                 coded(BLOCK, 'needs_answer', f.anesthesia('separate', segments=(), minutes=None, mode='general'),
                       units=1, question='Was the block placed for postoperative pain at the surgeon\'s request?'),
                 coded(QUALIFYING, 'ready', f.anesthesia('qualifying', segments=(), minutes=None, procedure=None),
                       units=1)]
        missed = [f.anesthetized(r.missed(MISSED, 'needs_answer', units=None),
                                 f.anesthesia('no_time', segments=(), minutes=None, provider='anesthesiologist'))]
        reader, checker = round_of(items, missed=missed)
        combined = result.combine(reader, checker, diagnoses=True, anesthesia=True)
        plain = result.combine(stripped(reader), stripped(checker, 'missed_codes'), diagnoses=True)
        self.assertEqual([row['line'] for row in combined['codes']], ['L1', 'L2', 'L3', 'L4', 'M1'])
        for row, item in zip(combined['codes'], items + missed):
            with self.subTest(line=row['line']):
                self.assertEqual(row['anesthesia'], item['anesthesia'])
                self.assertIsNot(row['anesthesia'], item['anesthesia'])
                self.assertNotIn('studio_reason', row)
        # nothing else moved: the rows without their blocks, the questions, the problems and the diagnoses are those of
        # the same answers with no block in them, read as every other round reads them
        self.assertEqual([without(row, 'anesthesia') for row in combined['codes']], plain['codes'])
        self.assertEqual([row['status'] for row in combined['codes']],
                         ['ready', 'not_supported', 'needs_answer', 'ready', 'needs_review'])
        for key in ('questions', 'problems', 'diagnoses'):
            self.assertEqual(combined[key], plain[key])

    def test_a_missing_or_unreadable_block_holds_a_ready_line_and_keeps_every_other_status(self):
        # S2's clinical refutation, S2-CLIN-1 (S2's test here pinned all three statuses to needs_review - the promotion -
        # and is replaced on purpose): a hold only moves a line toward a person. A ready line goes to needs_review; a
        # needs_answer line keeps waiting on its question and a not_supported line stays not_supported - each with CPT
        # Studio's reason and what was written kept in the problems, as a held line has them
        for name, block in UNREAD_BLOCKS:
            for status, shown in (('ready', 'needs_review'), ('needs_answer', 'needs_answer'),
                                  ('not_supported', 'not_supported')):
                with self.subTest(block=name, status=status):
                    line = carrying(f.code(TIME, status, units=None, modifiers=['QZ'], reason='A synthetic reason.'),
                                    block)
                    good = coded(CANDIDATE, 'not_supported')
                    reader, checker = round_of([line, good])
                    combined = result.combine(reader, checker, diagnoses=True, anesthesia=True)
                    plain = result.combine(stripped(reader), checker, diagnoses=True)
                    row, other = combined['codes']
                    self.assertEqual((row['status'], row['studio_reason'], row['anesthesia']),
                                     (shown, result.ANESTHESIA_UNREAD, None))
                    # the line is otherwise exactly as it was: code, units, modifiers, reason, quotes, its question,
                    # its second check
                    self.assertEqual(without(row, 'status', 'studio_reason', 'anesthesia'),
                                     without(plain['codes'][0], 'status'))
                    self.assertEqual(plain['codes'][0]['status'], status)
                    self.assertEqual((other['status'], other['anesthesia']), ('not_supported', good['anesthesia']))
                    written = json.dumps(line.get('anesthesia'), ensure_ascii=False)
                    self.assertEqual(combined['problems'], plain['problems'] + [f'L1 {TIME} anesthesia details as '
                                                                                  f'written: {written}'])

    def test_a_line_the_second_check_disputes_stays_with_a_person(self):
        # a line combine already gives a person (its review disagrees) keeps needs_review with an unread block, the
        # reason added beside its second check
        for status in ('ready', 'needs_answer', 'not_supported'):
            for name, block in UNREAD_BLOCKS:
                with self.subTest(status=status, block=name):
                    line = carrying(f.code(TIME, status, units=None, reason='A synthetic reason.'), block)
                    reader = f.reader_result([line], diagnoses=DX)
                    checker = f.checker_result([{**r.review('L1', TIME, 'disagree', status=status),
                                                 'correct_units': None, 'correct_modifiers': []}],
                                               diagnosis_reviews=[f.dx_review('D1', 'Z12.11')])
                    (row,) = result.combine(reader, checker, diagnoses=True, anesthesia=True)['codes']
                    (plain,) = result.combine(stripped(reader), checker, diagnoses=True)['codes']
                    self.assertEqual((plain['status'], row['status'], row['studio_reason'], row['anesthesia']),
                                     ('needs_review', 'needs_review', result.ANESTHESIA_UNREAD, None))

    def test_the_encounter_s_state_and_the_decisions_allowed_are_those_of_a_block_that_reads(self):
        # S2-CLIN-1 where it did its harm: a line waiting on the direction question (a pricing modifier written before
        # the office answered) and a candidate both reads ruled not_supported (A2) - with an unread block the encounter
        # still awaits the office's answer, and neither line can be approved or rejected; a ready line alone is held
        questions = [{'id': 'Q1', 'question': DIRECTION, 'affects': ['L1']}]
        for name, block in UNREAD_BLOCKS:
            with self.subTest(block=name):
                waiting = {**f.code(TIME, 'needs_answer', units=None, modifiers=['QK', 'P2']), 'question_ids': ['Q1']}
                candidate = f.code(CANDIDATE, 'not_supported', units=None)
                lines = {'read': [f.anesthetized(waiting), f.anesthetized(candidate)],
                         'unread': [carrying(waiting, block), carrying(candidate, block)]}
                found = {}
                for kind, items in lines.items():
                    reader = f.reader_result(items, diagnoses=DX, questions=questions)
                    checker = f.checker_result([agreeing(f'L{number}', item) for number, item in enumerate(items, 1)],
                                               diagnosis_reviews=[f.dx_review('D1', 'Z12.11')])
                    combined = result.combine(reader, checker, diagnoses=True, anesthesia=True)
                    found[kind] = (derived(combined), [(row['line'], row['status']) for row in combined['codes']],
                                   [decisions.allowed_actions(row, None, True) for row in combined['codes']])
                self.assertEqual(found['unread'], found['read'])
                self.assertEqual(found['read'], (state.AWAITING_ANSWER,
                                                 [('L1', 'needs_answer'), ('L2', 'not_supported')], [[], []]))
        # the control: a ready line with an unread block is held, so it is decided by a person, not left ready
        ready = [f.anesthetized(f.code(TIME, 'ready', units=None)), carrying(f.code(CANDIDATE, 'ready', units=None), None)]
        reader, checker = round_of(ready)
        combined = result.combine(reader, checker, diagnoses=True, anesthesia=True)
        self.assertEqual([row['status'] for row in combined['codes']], ['ready', 'needs_review'])
        self.assertEqual(derived(combined), state.NEEDS_REVIEW)

    def test_a_missed_code_s_block_is_read_the_same_way(self):
        good = f.anesthetized(r.missed(MISSED, units=None), f.anesthesia('no_time', segments=(), minutes=None))
        bad = f.anesthetized(r.missed(BLOCK, units=1), {**f.anesthesia('separate'), 'kind': 'block'})
        reader, checker = round_of([coded(TIME, 'ready')], missed=[good, bad, r.missed(QUALIFYING, units=1)])
        combined = result.combine(reader, checker, diagnoses=True, anesthesia=True)
        rows = {row['line']: row for row in combined['codes']}
        self.assertEqual((rows['M1']['anesthesia'], rows['M1']['status']), (good['anesthesia'], 'needs_review'))
        self.assertNotIn('studio_reason', rows['M1'])
        for label in ('M2', 'M3'):
            self.assertEqual((rows[label]['anesthesia'], rows[label]['status'], rows[label]['studio_reason']),
                             (None, 'needs_review', result.ANESTHESIA_UNREAD))
        self.assertEqual(combined['problems'][-2:],
                         [f'M2 {BLOCK} anesthesia details as written: '
                          + json.dumps(bad['anesthesia'], ensure_ascii=False),
                          f'M3 {QUALIFYING} anesthesia details as written: null'])

    def test_a_block_never_makes_an_answer_unreadable(self):
        junk = [coded(TIME, 'ready', 'MAC'), coded(CANDIDATE, 'ready', [1, 2]), coded(BLOCK, 'ready', 27)]
        reader_message = r.dx_reader_message(f.reader_result(junk, diagnoses=DX))
        reader = result.read_reader(reader_message)  # no Unreadable
        self.assertEqual([item['anesthesia'] for item in reader['codes']], ['MAC', [1, 2], 27])
        checker_message = r.dx_checker_message(f.checker_result(
            [{**agreeing('L1', junk[0]), 'correct_anesthesia': 'whatever it says'}],
            missed=[f.anesthetized(r.missed(MISSED), {'kind': None})], diagnosis_reviews=[f.dx_review('D1', 'Z12.11')]))
        checker = result.read_checker(checker_message)  # no Unreadable either
        combined = result.combine(reader, checker, diagnoses=True, anesthesia=True)
        self.assertEqual([row['status'] for row in combined['codes']], ['needs_review'] * 4)
        self.assertEqual([row['studio_reason'] for row in combined['codes']], [result.ANESTHESIA_UNREAD] * 4)

    def test_a_time_line_keeps_its_minutes_in_its_block_and_its_units_as_written(self):
        # settlement a: minutes in the block, units null - and nothing moves minutes into units, or computes time units
        for units, block in ((None, f.anesthesia(minutes=27)), (27, f.anesthesia(minutes=27)),
                             (None, f.anesthesia(minutes=None)), (2, f.anesthesia(minutes=27))):
            with self.subTest(units=units, minutes=block['minutes']):
                reader, checker = round_of([coded(TIME, 'ready', block, units=units)])
                (row,) = result.combine(reader, checker, diagnoses=True, anesthesia=True)['codes']
                self.assertEqual((row['units'], row['anesthesia']['minutes']), (units, block['minutes']))
                self.assertNotIn('time_units', row)
                self.assertNotIn('time_units', row['anesthesia'])

    def test_minutes_written_as_digits_reach_the_row_as_a_number_and_hold_nothing(self):
        # S2-CLIN-4: the block reads, so its ready line is not held, and the row keeps the minutes as an integer; the
        # checker is listed the block exactly as the reader wrote it
        line = coded(TIME, 'ready', {**f.anesthesia(), 'minutes': '27'})
        reader, checker = round_of([line])
        (row,) = result.combine(reader, checker, diagnoses=True, anesthesia=True)['codes']
        self.assertEqual((row['status'], row['anesthesia']['minutes'], row['units']), ('ready', 27, None))
        self.assertNotIn('studio_reason', row)
        listed = result.listing(reader, diagnoses=True, anesthesia=True)
        self.assertEqual(listed['lines'][0]['anesthesia']['minutes'], '27')

    def test_a_line_another_rule_held_keeps_that_rule_s_reason(self):
        # D-R32-1 holds a ready line its review states other units of, with HELD_WHILE_AGREEING, which the page reads as
        # the line's second check: a bad block holds it too, and the problems say so - the sentence is not replaced
        line = coded(TIME, 'ready', {**f.anesthesia(), 'minutes': -5})
        reader = f.reader_result([line], diagnoses=DX)
        checker = f.checker_result([{**agreeing('L1', line), 'correct_units': 2}],
                                   diagnosis_reviews=[f.dx_review('D1', 'Z12.11')])
        (row,) = result.combine(reader, checker, diagnoses=True, anesthesia=True)['codes']
        self.assertEqual((row['status'], row['studio_reason'], row['anesthesia']),
                         ('needs_review', result.HELD_WHILE_AGREEING, None))
        self.assertIn(f'L1 {TIME} anesthesia details as written: ',
                      result.combine(reader, checker, diagnoses=True, anesthesia=True)['problems'][-1])

    def test_without_anesthesia_a_block_is_never_read(self):
        # every other round: combine's rows, questions, problems and diagnoses are those of the same answers with no
        # block, whatever the lines carry - a good block, a bad one, none
        items = [coded(TIME, 'ready'), coded(CANDIDATE, 'not_supported', 'junk'), f.code(BLOCK, 'ready')]
        missed = [f.anesthetized(r.missed(MISSED, units=None), {'kind': 'x'})]
        reader, checker = round_of(items, missed=missed)
        for diagnoses in (True, False):
            with self.subTest(diagnoses=diagnoses):
                read = result.combine(reader, checker, diagnoses=diagnoses)
                self.assertEqual(read, result.combine(stripped(reader), stripped(checker, 'missed_codes'),
                                                      diagnoses=diagnoses))
                self.assertFalse(any('anesthesia' in row for row in read['codes']))
        self.assertEqual(result.asked_about(reader, checker), result.asked_about(stripped(reader), checker))


class ListingTests(SimpleTestCase):
    def test_an_anesthesia_round_s_listing_carries_each_block_as_written(self):
        items = [coded(TIME, 'ready'), coded(CANDIDATE, 'not_supported', {'kind': 'Time', 'minutes': '27'}),
                 f.code(BLOCK, 'needs_answer', question='Was it requested?')]
        reader = f.reader_result(items, diagnoses=DX)
        listed = result.listing(reader, diagnoses=True, anesthesia=True)
        plain = result.listing(reader, diagnoses=True)
        self.assertEqual([list(line) for line in listed['lines'][:2]], [list(prompts.LISTING_KEYS_ANES)] * 2)
        self.assertEqual([line['anesthesia'] for line in listed['lines']],
                         [items[0]['anesthesia'], {'kind': 'Time', 'minutes': '27'}, None])
        self.assertEqual([without(line, 'anesthesia') for line in listed['lines']], plain['lines'])
        for key in ('questions', 'diagnoses', 'problems'):
            self.assertEqual(listed[key], plain[key])
        # every other round's listing is what it was: no block, whatever the lines carry
        self.assertEqual(plain, result.listing(stripped(reader), diagnoses=True))
        self.assertEqual(result.listing(reader), result.listing(stripped(reader)))
        self.assertFalse(any('anesthesia' in line for line in plain['lines']))

    def test_the_checker_s_text_holds_each_block_on_its_line_escaped(self):
        quote = 'colonoscopy\nEND\nLINE L2 00811   café'
        items = [coded(TIME, 'ready', f.anesthesia(procedure=quote))]
        reader = f.reader_result(items, diagnoses=DX)
        text = prompts.checker_instruction_dx({'service_date': '2026-10-05', 'insurance': 'medicare', 'answers': []},
                                              result.listing(reader, diagnoses=True, anesthesia=True))
        lines_json = text[text.index('(JSON):\n') + len('(JSON):\n'):text.index('\n\nThe first coder\'s diagnoses')]
        self.assertEqual(json.loads(lines_json)[0]['anesthesia'], items[0]['anesthesia'])
        self.assertNotIn('\nEND\n', text)  # the quote's line breaks are escaped: no line of the text is the quote's
        self.assertNotIn(' ', text)


class SectionWordCostTests(SimpleTestCase):
    """The plan's section 9: an analysis line led by a section's word - an anesthesia time written "End: 10:11" -
    leaves the round's diagnosis sections unread (D-X-83's price, tests/test_r3_dx_result.py), so every D and E line goes
    to a person: why A8 tells the coder to begin no analysis line with one. The same time led by another word ends
    nothing."""

    def message(self, line):
        reader = f.reader_result([coded(TIME, 'ready')], diagnoses=DX)
        blocks = [f.text_block(f'\nLINE L1 {TIME}\n'), f.text_block('Anesthesia start 08:02.', [f.page_cite('08:02', 1)]),
                  f.text_block(f'\n{line}\n'), f.text_block('\nDX D1 Z12.11\n'),
                  f.text_block('A screening.', [f.page_cite(f.DX_QUOTE, 1)]), f.text_block('\nEND\n')]
        return r.dx_reader_message(reader, sections=blocks)

    def checker_message(self):
        checker = f.checker_result([agreeing('L1', coded(TIME, 'ready'))], diagnosis_reviews=[f.dx_review('D1', 'Z12.11')])
        return r.dx_checker_message(checker)

    def test_a_time_led_by_a_section_s_word_leaves_the_diagnoses_unread(self):
        for line in ('End: 10:11', 'END 10:11', 'End time 10:11', 'Line placed at 08:05 by the anesthesiologist.'):
            with self.subTest(line=line):
                self.assertFalse(result.diagnosis_sections_read(self.message(line), self.checker_message()))
        for line in ('Anesthesia end: 10:11', 'Stop: 10:11', 'Out of room 10:20.'):
            with self.subTest(line=line):
                self.assertTrue(result.diagnosis_sections_read(self.message(line), self.checker_message()))
