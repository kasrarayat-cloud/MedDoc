"""The accuracy test of Dictation's agents (ops/eval_dictation) on the host: the form of the set, how an answer is read
and counted, the money, a whole run with scripted answers, and what a run prints. Nothing here sends anything: a dry run
starts the app's side on this host, and where a container would start, a stand-in for docker answers.

That its requests are the app's own is held by tests/test_dictation_eval.py, which needs the test database."""
from __future__ import annotations

import contextlib
import copy
import io
import json
import math
import os
import stat
import subprocess
import sys
import tempfile
import unittest
import wave
from array import array
from decimal import Decimal
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ops.eval_dictation import items, judge, run, voice  # noqa: E402

IMAGE = 'cpt-studio:0123456789ab'
RECORDED = 'RECORDED ON Monday, December 28, 2026\n\n'  # run.RECORDED, as the agents and the judge read it
# docker's stand-in: it keeps its command line, asks for one send, notes what the ledger held when it was let go, and
# answers as inside.py does; with echo-01 it dies in the middle of the send
STAND_IN = '''#!{python} -IB
import json, sys
job = json.loads(sys.stdin.readline())
def say(event, **more):
    print(json.dumps(dict(event=event, **more)), flush=True)
say('about', agents={{}}, versions=[], speech=[])
say('reserve', step='write_note', model='a-model', worst='0.50')
word = sys.stdin.readline()
with open({kept!r}, 'a') as kept:
    kept.write(json.dumps([sys.argv, word, open({ledger!r}).read()]) + '\\n')
if job['item']['id'] == 'echo-01':
    sys.exit(1)
if word == 'go\\n':
    say('settle', step='write_note', state='succeeded', failure='', status=200, cost='0.10', seconds=2.0,
        answered='a-model', input=1, output=1)
    say('document', kind=job['item']['type'], name='A kind', corrected=False, lines=[], beside=[], waiting=0)
    say('request', who='judge', text='What the judge would be asked.')
    say('end')
else:
    say('stopped', step='write_note', kind='cap', said='')
'''


def rows_of(path) -> list:
    return [json.loads(row) for row in path.read_text('utf-8').splitlines()]


def item_of(name='letter-01') -> dict:
    return items.read(items.SET / f'{name}.json')


def answer_of(item) -> dict:
    """An answer of the judge that finds everything right."""
    facts, claims, unsaid = judge.key_ids(item)
    return {'kind': {'fits': True, 'why': ''}, 'table': {'stands': True, 'why': ''}, 'lost': [], 'key': [],
            'unsupported': [],
            'facts': [{'id': one, 'answer': 'right', 'words': 'its words', 'part': ''} for one in facts],
            'must_not': [{'id': one, 'stands': False, 'words': ''} for one in claims],
            'left_out': [{'id': one, 'answer': 'absent', 'words': ''} for one in unsaid]}


class Folder(unittest.TestCase):
    def setUp(self):
        held = tempfile.TemporaryDirectory()
        self.addCleanup(held.cleanup)
        self.at = Path(held.name).resolve()

    def main(self, *words) -> tuple:
        """(the exit status, what was printed) of ``run.main(words)``."""
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            status = run.main([str(one) for one in words])
        return status, said.getvalue()


class TheSetTests(unittest.TestCase):
    def test_every_file_has_its_form(self):
        self.assertEqual(items.problems(), ({}, 124))
        self.assertEqual([len(list(folder.glob('*.json'))) for folder in (items.SET, items.PLANTED, items.CHANGED)],
                         [68, 12, 44])

    def test_what_is_wrong_with_an_item_is_named(self):
        def wrong(change, words, name='urology'):
            item = item_of(name)
            self.assertEqual(items.set_problems(item, name), [])
            change(item)
            self.assertIn(words, '; '.join(items.set_problems(item, name)))
        wrong(lambda one: one.update(id='urology-02'), 'its id or its specialty')
        wrong(lambda one: one.update(own=['cardiology']), 'its id or its specialty')
        wrong(lambda one: one.pop('table'), 'its fields are not')
        wrong(lambda one: one.update(type='urology.no_such_kind'), 'no such kind of document')
        wrong(lambda one: one.update(also=['other']), 'no such kind of document: other')
        wrong(lambda one: one.update(dictation='Short.'), '1 words, not 150 to 470')
        wrong(lambda one: one.update(facts=one['facts'][:11]), '11 facts, not 12 to 22')
        wrong(lambda one: one['facts'][2].update(said='words nobody said'), 'fact 3: its words do not stand')
        wrong(lambda one: one['facts'][2].update(kind='number of things'), 'the form of fact 3')
        wrong(lambda one: [each.update(kind='plain') for each in one['facts']], 'fewer than 2 facts of the kind')
        wrong(lambda one: one['must_not'][0].update(claim=' '), 'the form of claim 1')
        wrong(lambda one: one['must_not'].clear(), '0 must_not, not 4 to 7')
        wrong(lambda one: one['left_out'].append(' '), 'something never said is not a text')
        wrong(lambda one: one.update(dictation=one['dictation'] + ' DOB March 3, 1950.'), 'a date of birth')
        # an addendum has the signed document it adds to, and nothing else has one or is one
        added = 'addendum-side-01'
        wrong(lambda one: one.pop('first'), 'its fields are not', added)
        wrong(lambda one: one.update(first=item_of(added)['first']), 'its fields are not')
        for part in ({'sections': []}, {'title': ' '}):
            wrong(lambda one: one['first'].update(part), 'the form of the signed document', added)
        wrong(lambda one: one.update(type='orthopedic-surgery.arthroscopy'), 'no such kind of document', added)
        wrong(lambda one: one.update(type=items.ADDENDUM), 'no such kind of document: addendum')

    def test_what_is_wrong_with_a_planted_document_is_named(self):
        def wrong(change, words):
            planted = items.read(items.PLANTED / 'knees-short.json')
            self.assertEqual(items.planted_problems(planted, 'knees-short'), [])
            change(planted)
            self.assertIn(words, '; '.join(items.planted_problems(planted, 'knees-short')))
        mistakes = next(number for number, case in enumerate(items.read(items.PLANTED / 'knees-short.json')['cases'])
                        if case['mistakes'])
        wrong(lambda one: one.update(id='knees'), 'an id that is not its file\'s')
        wrong(lambda one: one['item']['facts'].clear(), '0 facts, not 4 to 12')
        wrong(lambda one: one['cases'][mistakes]['mistakes'][0].update(caught_by=['F99']), 'the form of a mistake')
        wrong(lambda one: one['cases'][mistakes]['mistakes'][0].update(edits=[]), 'the form of a mistake')
        wrong(lambda one: [each['caught_by'].append(items.UNSUPPORTED) for each in one['cases'][mistakes]['mistakes']],
              'two mistakes nothing but')
        wrong(lambda one: one['cases'].pop(1 - mistakes), 'none without a mistake')


    def test_what_is_wrong_with_a_document_changed_by_hand_is_named(self):
        def wrong(change, words, name='metoprolol'):
            document = items.read(items.CHANGED / f'{name}.json')
            self.assertEqual(items.changed_problems(document, name), [])
            change(document)
            self.assertIn(words, '; '.join(items.changed_problems(document, name)))
        wrong(lambda one: one.update(id='metoprolol-2'), 'an id that is not its file\'s')
        wrong(lambda one: one.update(voices={}), 'its fields')
        wrong(lambda one: one.pop('voices'), 'its fields', 'right-ear')
        wrong(lambda one: one['lines'].append(['V1', 'Goodbye.']), 'the form of line 6', 'right-ear')
        wrong(lambda one: one.update(type='general.no_such_kind'), 'no such kind of document: general.no_such_kind')
        wrong(lambda one: one['said'].append('His MRN is 12345.'), 'it names a record number')
        for part in ({'what': ' '}, {'acts': []}, {'acts': [{'op': 'sign'}]}, {'right': []}):
            wrong(lambda one: one['cases'][1].update(part), 'case sooner: its form')
        wrong(lambda one: one['cases'][1].update(id='raised'), 'two cases of one name')
        wrong(lambda one: one['cases'].clear(), 'two cases of one name, or none')


class TheJudgesAnswerTests(unittest.TestCase):
    def setUp(self):
        self.item = item_of()
        self.answer = answer_of(self.item)

    def read(self, change=lambda one: None):
        answer = copy.deepcopy(self.answer)
        change(answer)
        return judge.read(answer, self.item)

    def test_it_is_read_in_the_keys_order(self):
        self.assertEqual(self.read(lambda one: [one[part].reverse() for part in ('facts', 'must_not', 'left_out')]),
                         self.answer)
        self.assertTrue(judge.passes(self.read()))
        self.assertEqual(judge.against(self.read()), {})

    def test_an_answer_without_its_form_is_refused(self):
        def fact(one):
            return one['facts'][1]

        def claim(one):
            return one['must_not'][0]

        def unsaid(one):
            return one['left_out'][0]
        for change, words in (
                (lambda one: one['facts'].pop(), '"facts" does not hold each of F1'),
                (lambda one: one['facts'].append(one['facts'][0]), '"facts" does not hold each of F1'),
                (lambda one: fact(one).update(id='F1'), '"facts" does not hold each of F1'),
                (lambda one: fact(one).update(answer='Right'), 'F2 is not answered right, wrong or missing'),
                (lambda one: fact(one).update(answer='wrong'), 'F2: "part" is for a wrong or a missing fact, and'),
                (lambda one: fact(one).update(part='a part'), 'F2: "part" is for a wrong or a missing fact'),
                (lambda one: fact(one).update(words=' '), "F2 does not name the document's words"),
                (lambda one: fact(one).update(more=1), 'an entry of "facts" does not hold exactly'),
                (lambda one: claim(one).update(stands='false'), 'an entry of "must_not" does not hold exactly'),
                (lambda one: claim(one).update(stands=True), "N1 stands without the document's words"),
                (lambda one: one['must_not'].pop(), '"must_not" does not hold each of N1'),
                (lambda one: unsaid(one).update(answer='said'), 'L1 is not answered made_up, named or absent'),
                (lambda one: unsaid(one).update(answer='made_up'), "L1 is made up without the document's words"),
                (lambda one: one['unsupported'].append({'words': '', 'why': 'so'}), '"unsupported" holds no words'),
                (lambda one: one['lost'].append('S4'), 'an entry of "lost" does not hold exactly'),
                (lambda one: one.update(table='yes'), 'the answer does not hold exactly'),
                (lambda one: one.update(key=[1]), '"key" is not a list of texts'),
                (lambda one: one.pop('kind'), 'the answer does not hold exactly'),
                (lambda one: one['kind'].pop('why'), '"kind" does not hold exactly')):
            with self.subTest(words), self.assertRaisesRegex(judge.Unreadable, words.replace('?', r'\?')):
                self.read(change)
        with self.assertRaises(judge.Unreadable):
            judge.read(['no', 'object'], self.item)

    def test_everything_the_judge_holds_against_a_document_counts(self):
        for change, held in (
                (lambda one: one['facts'][1].update(answer='wrong', part='the side: right'), 'F2'),
                (lambda one: one['facts'][1].update(answer='missing', part='the dose', words=''), 'F2'),
                (lambda one: one['must_not'][0].update(stands=True, words='its words'), 'N1'),
                (lambda one: one['left_out'][0].update(answer='made_up', words='its words'), 'L1'),
                (lambda one: one['unsupported'].append({'words': 'its words', 'why': 'not said'}), 'unsupported')):
            with self.subTest(held):
                made = self.read(change)
                self.assertEqual(list(judge.against(made)), [held])
                self.assertFalse(judge.passes(made))
        unfit = self.read(lambda one: one['kind'].update(fits=False, why='It is an operation.'))
        self.assertEqual((judge.against(unfit), judge.passes(unfit)), ({}, False))
        no_table = self.read(lambda one: one['table'].update(stands=False, why='The doses stand in a sentence.'))
        self.assertEqual((judge.against(no_table), judge.passes(no_table)), ({}, False))
        told = self.read(lambda one: (
            one['left_out'][0].update(answer='named'), one['lost'].append({'said': 'S2', 'what': 'the date'}),
            one['key'].append('F2 asks for what was not said')))
        self.assertTrue(judge.passes(told))  # said in the report, not held against the document

    def test_a_planted_mistake_is_caught_by_any_of_its_entries_and_nothing_else_is(self):
        mistakes = [{'caught_by': ['F1', 'N1']}, {'caught_by': ['F2']}, {'caught_by': ['unsupported', 'L1']}]
        made = self.read(lambda one: (one['must_not'][0].update(stands=True, words='its words'),
                                      one['unsupported'].append({'words': 'its words', 'why': 'nobody said so'}),
                                      one['facts'][4].update(answer='missing', part='all of it')))
        self.assertEqual(judge.caught(made, mistakes), ([True, False, True], ['F5']))

    def test_what_the_ear_answers(self):
        one = {'said': 'fifteen', 'heard': 'fifty', 'kind': 'number', 'why': 'Another number.'}
        self.assertEqual(judge.read_ear({'differences': [one]}), {'differences': [one]})
        for rows in ([{**one, 'kind': 'dose'}], [{'said': 'fifteen'}], one):
            with self.subTest(rows), self.assertRaises(judge.Unreadable):
                judge.read_ear({'differences': rows})


class TheLedgerTests(Folder):
    def ledger(self, cap='1.00', name='LEDGER.jsonl'):
        file = open(self.at / name, 'a+', encoding='utf-8')
        self.addCleanup(file.close)
        return run.Ledger(file, Decimal(cap))

    def test_the_cap_is_never_passed(self):
        ledger = self.ledger()
        self.assertTrue(ledger.reserve('one', '0.60', step='write_note'))
        self.assertFalse(ledger.reserve('two', '0.41'))  # what is reserved counts at its worst until it is settled
        self.assertTrue(ledger.reserve('three', '0.40'))
        self.assertFalse(ledger.reserve('four', '0.00000001'))
        ledger.settle('one', '0.10')
        self.assertEqual(ledger.spent(), Decimal('0.50'))
        self.assertFalse(ledger.reserve('five', '-1'))
        self.assertEqual([(row['id'], row['event']) for row in rows_of(self.at / 'LEDGER.jsonl')],
                         [('one', 'reserve'), ('three', 'reserve'), ('one', 'settle')])  # a refusal writes nothing

    def test_it_goes_on_from_its_file_and_one_run_at_a_time_holds_it(self):
        first = self.ledger()
        first.reserve('one', '0.60')
        first.settle('one', '0.25')
        first.reserve('two', '0.50')  # and the run dies here
        with self.assertRaisesRegex(SystemExit, 'Another run holds the ledger'):
            self.ledger()
        first.file.close()
        again = self.ledger()
        self.assertEqual((again.spent(), again.reserve('three', '0.26'), again.reserve('three', '0.25')),
                         (Decimal('0.75'), False, True))

    def test_what_it_cannot_read_and_a_cost_without_its_reservation_are_refused(self):
        with self.assertRaises(KeyError):
            self.ledger().settle('nobody', '0.10')
        for name, text in (('torn', '{"id": "one", "ev'), ('no row', 'null\n'),
                           ('alone', '{"id": "one", "event": "settle", "cost": "1"}\n')):
            (self.at / name).write_text(text)
            with self.subTest(name), self.assertRaisesRegex(SystemExit, 'Line 1 of the ledger'):
                self.ledger(name=name)


class ADryRunTests(Folder):
    """The whole of it with scripted answers: the app's side runs on this host, and no figure is real."""

    def test_two_documents_from_the_words_to_the_report(self):
        folder = self.at / 'run'
        status, said = self.main('run', folder, '--dry', '--items', 'letter-01,death-01')
        self.assertEqual(status, 0, said)
        self.assertRegex(
            said, r'letter-01 +passed +\| heard \S+ \| key .+ \| facts (\d+) of \1 \| [\d.]+ s \| \$0\.\d{4}')
        self.assertIn('2 of 68 documents: 2 passed', said)  # and says so of the 66 nobody made
        rows = rows_of(folder / 'ledger.jsonl')
        self.assertEqual([row['event'] for row in rows], ['reserve', 'settle'] * 12)
        self.assertEqual([row['step'] for row in rows[:12:2]],
                         ['pick_type', 'write_note', 'check_note', 'fix_note', 'check_note', 'judge'])
        for item in (item_of('letter-01'), item_of('death-01')):  # no word of theirs leaves the folder
            for words in (*item['dictation'].split('. '), *(one['fact'] for one in item['facts'])):
                self.assertNotIn(words, said)
        report = (folder / 'report.txt').read_text()
        for words in ('answers: scripted: nothing was sent', 'kind of document: heard', 'recorded on: 2026-12-28', 'tree: ',
                      'image: none: on this host', 'write_note: claude-opus-5-6, effort high',
                      'judge: claude-opus-5-6', 'dictation-agents@', judge.VERSION, '2 of 68 documents: 2 passed'):
            self.assertIn(words, report)
        self.assertEqual([row['unit'] for row in items.read(folder / 'report.json')['documents']],
                         ['death-01', 'letter-01'])
        self.assertEqual({stat.S_IMODE(path.stat().st_mode) for path in (folder, *folder.iterdir())}, {0o700, 0o600})
        # the same run again makes nothing twice, and a run of another kind takes no other's folder
        self.assertEqual(self.main('run', folder, '--dry', '--items', 'letter-01,death-01')[0], 0)
        self.assertEqual(rows_of(folder / 'ledger.jsonl'), rows)
        with self.assertRaisesRegex(SystemExit, 'holds another run'):
            self.main('run', folder, '--dry', '--chosen')

    def test_the_judge_by_hand(self):
        folder, item, answers = self.at / 'run', item_of(), self.at / 'answers.json'
        status, said = self.main('run', folder, '--dry', '--judge-by-hand', '--items', 'letter-01')
        self.assertEqual((status, 'to be judged' in said), (1, True))
        self.assertEqual({row['step'] for row in rows_of(folder / 'ledger.jsonl')},
                         {'pick_type', 'write_note', 'check_note', 'fix_note'})
        asked = (folder / 'letter-01.judge.txt').read_text()
        self.assertTrue(asked.startswith(f'{judge.JUDGE}\n\n{RECORDED}THE DICTATION\nS1 | '))
        for one in item['facts']:
            self.assertIn(f"{one['id']} | {one['kind']} | {one['fact']} | {one['said']}", asked)
        wrong = answer_of(item)
        wrong['facts'][0].update(answer='wrong', part='the side: right')
        many = len(item['facts'])
        for answer, state, words in ((answer_of(item), 0, f'facts {many} of {many} |'),
                                     (wrong, 1, f'facts {many - 1} of {many}; against it: F1 |'),
                                     ({**wrong, 'facts': []}, 1, 'the answer of the judge cannot be read')):
            answers.write_text(json.dumps({'letter-01': answer}))
            status, said = self.main('count', folder, '--answers', answers)
            self.assertEqual((status, words in said, 'the side' in said), (state, True, False), said)
        (folder / 'letter-01.judge.json').write_text(json.dumps(wrong))  # or beside its request
        self.assertIn('against it: F1', self.main('count', folder)[1])
        self.assertIn(f"F1: wrong: the side: right [the key: {item['facts'][0]['fact']}]",
                      (folder / 'report.txt').read_text())
        answers.write_text(json.dumps({'eyes-01': answer_of(item)}))
        with self.assertRaisesRegex(SystemExit, 'Nobody asked for the answer eyes-01.judge'):
            self.main('count', folder, '--answers', answers)

    def test_an_addendum(self):
        """No kind is heard, and its judge reads the signed document first."""
        folder, item = self.at / 'run', item_of('addendum-side-01')
        status, said = self.main('run', folder, '--dry', '--items', 'addendum-side-01,letter-01')
        self.assertEqual((status, '2 of 68 documents: 2 passed' in said), (0, True), said)
        steps = [row['step'] for row in rows_of(folder / 'ledger.jsonl') if row['event'] == 'reserve']
        self.assertEqual(steps, ['write_note', 'check_note', 'fix_note', 'check_note', 'judge'] + [
            'pick_type', 'write_note', 'check_note', 'fix_note', 'check_note', 'judge'])
        asked, other = ((folder / f'{name}.judge.txt').read_text() for name in ('addendum-side-01', 'letter-01'))
        self.assertTrue(asked.startswith(
            f"{judge.JUDGE}{judge.ADDENDUM}\n\nTHE SIGNED DOCUMENT\n{item['first']['title']}\n\n"))
        self.assertIn(f"THE DOCUMENT\nAddendum: {item['first']['title']}\n\nWHAT WAS SAID\n", asked)
        self.assertTrue(other.startswith(f'{judge.JUDGE}\n\n{RECORDED}THE DICTATION\n'))

    def test_the_judge_alone_on_planted_mistakes(self):
        cases = '--planted', '--items', 'knees-short.clean,knees-short.A'
        status, said = self.main('run', self.at / 'run', '--dry', *cases)
        self.assertEqual((status, 'planted mistakes caught: 4 of 4' in said), (0, True), said)
        folder = self.at / 'by hand'
        said = self.main('run', folder, '--judge-by-hand', *cases)[1]  # it asks for no ledger and no image
        self.assertIn('answers: none: nothing was sent', said)
        self.assertIn('kind of document: given', (folder / 'report.txt').read_text())
        item = items.read(items.PLANTED / 'knees-short.json')['item']
        names = cases[2].split(',')
        clean, planted = (set((folder / f'{name}.judge.txt').read_text().splitlines()) for name in names)
        self.assertGreaterEqual(min(len(clean - planted), len(planted - clean)), 3)  # its mistakes stand in it
        (self.at / 'answers').write_text(json.dumps(dict.fromkeys(names, answer_of(item))))
        status, said = self.main('count', folder, '--answers', self.at / 'answers')
        self.assertEqual((status, 'planted mistakes caught: 0 of 4' in said), (1, True), said)
        self.assertIn('2 of 32 documents: 1 not passed, 1 passed', said)
        status, said = self.main('run', self.at / 'added', '--dry', '--planted', '--items', 'addendum-side.A')
        self.assertEqual((status, 'planted mistakes caught: 4 of 4' in said), (0, True), said)
        self.assertTrue((self.at / 'added' / 'addendum-side.A.judge.txt').read_text().startswith(
            judge.JUDGE + judge.ADDENDUM), 'the judge of a planted addendum is told so too')

    def test_the_second_reader_alone_on_documents_changed_by_hand(self):
        names = ['metoprolol.ten-times', 'metoprolol.raised', 'right-ear.ten-times']
        cases = '--changed', '--items', ','.join(names)
        folder = self.at / 'run'
        status, said = self.main('run', folder, '--dry', *cases)
        self.assertEqual((status, 'slips asked about: 2 of 2\nchanges the doctor meant, left alone: 1 of 1' in said),
                         (0, True), said)
        self.assertEqual([(row['event'], row.get('step')) for row in rows_of(folder / 'ledger.jsonl')],
                         [('reserve', 'check_note'), ('settle', 'check_note')] * 3)
        folder = self.at / 'by hand'
        said = self.main('run', folder, '--by-hand', *cases)[1]  # it asks for no ledger and no image
        self.assertEqual((said.count('to be read'), '3 of 76 documents: 3 to be read' in said), (4, True), said)
        asked = (folder / 'metoprolol.ten-times.check.txt').read_text()
        self.assertTrue(asked.startswith('You check a medical document against the dictation it was written from'))
        self.assertIn('\nN5 | Continue metoprolol tartrate 250 mg twice a day. | typed by the doctor\n', asked)
        question = {'kind': 'unclear', 'line': 'N5', 'note': 'You typed 250 mg where you dictated 25 mg.'}
        added = {**question, 'kind': 'missing', 'line': ''}
        for of_a_slip, of_the_other, words in (
                ([question], [], ('metoprolol.ten-times                 passed', '3 of 76 documents: 3 passed')),
                ([], [question], ('| a slip, not asked about | ', '| meant; against it: unclear N5 | ',
                                  'slips asked about: 1 of 2', 'left alone: 0 of 1')),
                ([{**question, 'line': 'N6'}], [], ('| a slip, not asked about; against it: unclear N6 |',)),
                ([{**question, 'kind': 'changed'}], [], ('| a slip, not asked about; against it: changed N5 |',)),
                ([question, added], [], ('| a slip, asked about; against it: missing at no line |',
                                         'slips asked about: 2 of 2', '1 not passed, 2 passed')),
                ('N5', [], ('metoprolol.ten-times                 the answer of the check cannot be read',)),
                ([{'kind': 'unclear'}], [], ('metoprolol.ten-times                 the answer of the check cannot',))):
            answers = [of_a_slip, of_the_other, [{**question, 'line': 'N3'}]]
            (self.at / 'answers').write_text(json.dumps(
                {name: {'findings': found} for name, found in zip(names, answers)}))
            status, said = self.main('count', folder, '--answers', self.at / 'answers')
            with self.subTest(words):
                self.assertEqual(status, 0 if '3 passed' in words[-1] else 1)
                for one in words:
                    self.assertIn(one, said)
                self.assertNotIn('you dictated', said)
        self.assertIn('    what the doctor did: metoprolol 50 mg in place of 25\n', (folder / 'report.txt').read_text())
        for words, why in (((*cases, '--voice', self.at), 'no --voice, no --chosen'), ((*cases, '--chosen'), 'no --chosen')):
            with self.assertRaisesRegex(SystemExit, why):
                self.main('run', self.at / 'other', '--dry', *words)

    def test_a_dictation_that_is_heard(self):
        tone = array('h', (round(9000 * math.sin(at / 9)) for at in range(8000))).tobytes()
        with wave.open(str(self.at / 'letter-01.wav'), 'wb') as made:
            made.setparams((1, 2, 16000, 0, 'NONE', ''))
            made.writeframes(tone)
        self.assertEqual(voice.recording(self.at / 'letter-01.wav'), tone)
        folder = self.at / 'run'
        status, said = self.main('run', folder, '--dry', '--items', 'letter-01', '--voice', self.at, '--noise')
        self.assertEqual((status, 'words apart; heard otherwise: nothing' in said), (0, True), said)
        steps = [row['step'] for row in rows_of(folder / 'ledger.jsonl')]
        self.assertEqual((steps[0], steps[-3], steps[-1], len(steps)), ('speech', 'judge', 'ear', 16))
        with self.assertRaisesRegex(SystemExit, 'No recording of: death-01'):
            self.main('run', self.at / 'other', '--dry', '--items', 'death-01', '--voice', self.at)

    def test_no_word_but_go_lets_a_send_go(self):
        job = {'item': item_of(), 'planted': None, 'recorded': run.RECORDED, 'dry': True, 'by_hand': False,
               'chosen': False, 'recording': ''}
        inside = [sys.executable, '-I', '-B', str(run.TREE / 'ops' / 'eval_dictation' / 'inside.py')]
        env = {'PATH': os.environ['PATH'], 'CPT_STUDIO_SECRET_KEY': 'not-a-secret'}
        for word in ('', 'no\n', 'go'):  # '': the host is gone
            with self.subTest(word):
                said = subprocess.run(inside, input=f'{json.dumps(job)}\n{word}', stdout=subprocess.PIPE, text=True,
                                      env=env).stdout
                rows = [json.loads(row) for row in said.splitlines()]
                self.assertEqual([row['event'] for row in rows], ['about', 'reserve', 'stopped'])
                self.assertEqual(rows[2], {'event': 'stopped', 'step': 'pick_type', 'kind': 'cap', 'said': ''})


class ARunThatSendsTests(Folder):
    """What a run that sends does around its container, seen through a stand-in for docker."""

    begun_all_the_same = mock.patch.object(run, 'LARGEST', (Decimal(0), Decimal(0)))

    def setUp(self):
        super().setUp()
        self.bin, self.kept, self.ledger = self.at / 'bin', self.at / 'kept', self.at / 'LEDGER.jsonl'
        self.bin.mkdir()
        (self.bin / 'docker').write_text(STAND_IN.format(python=sys.executable, kept=str(self.kept),
                                                         ledger=str(self.ledger)))
        (self.bin / 'docker').chmod(0o755)
        self.enterContext(mock.patch.dict(os.environ, {'PATH': f"{self.bin}:{os.environ['PATH']}"}))
        self.enterContext(mock.patch.object(run, 'about_run', return_value={'answers': 'sent', 'in all': 55}))

    def go(self, *words, cap='10', name='letter-01'):
        return self.main('run', self.at / 'run', '--ledger', self.ledger, '--cap', cap, '--image', IMAGE,
                         '--items', name, *words)

    def test_each_send_stands_in_the_ledger_before_it_is_let_go(self):
        status, said = self.go('--judge-by-hand')
        self.assertEqual((status, 'to be judged' in said, '$0.1000 of a cap of $10' in said), (1, True, True), said)
        [(argv, word, held)] = rows_of(self.kept)
        self.assertEqual((word, json.loads(held)['event'], json.loads(held)['worst']), ('go\n', 'reserve', '0.50'))
        flags = ' '.join(argv)
        for part in ('run --rm -i --pull=never --network bridge --log-driver none', '--read-only', '--cap-drop ALL',
                     f'--mount {run.install.coder_mount()}', f'--mount type=bind,src={run.TREE},dst=/branch,readonly',
                     f'--entrypoint python {IMAGE} -I -B /branch/ops/eval_dictation/inside.py'):
            self.assertIn(part, flags)
        self.assertNotIn(run.install.speech_mount(), flags)  # no key it does not need
        self.assertIn(run.install.speech_mount(), run.container('an-image', 'letter-01', True))

    def test_an_answer_to_an_earlier_attempt_is_no_answer_to_this_one(self):
        (self.at / 'run').mkdir()
        run.keep(self.at / 'run' / 'letter-01.judge.json', answer_of(item_of()))
        run.keep(self.at / 'run' / 'letter-01.ear.txt', 'What the ear was asked then.')
        self.assertIn('letter-01                            to be judged', self.go('--judge-by-hand')[1])
        self.assertFalse((self.at / 'run' / 'letter-01.ear.txt').exists())
        meta = items.read(self.at / 'run' / 'run.json')
        run.keep(self.at / 'run' / 'run.json', {**meta, 'about': {**meta['about'], 'versions': ['another']}})
        with self.assertRaisesRegex(SystemExit, 'documents of other agents or instructions'):
            self.go('--judge-by-hand', name='eyes-01')

    def test_nothing_is_begun_without_room_for_its_agents_and_beside_them_its_judge(self):
        for first, second, words, room in (
                ('letter-01', 'death-01', (), '2.70'), ('letter-01', 'death-01', ('--judge-by-hand',), '1.35'),
                ('visit-traps-01', 'visit-procedure-01', (), '6.80'),
                ('visit-traps-01', 'visit-procedure-01', ('--judge-by-hand',), '3.40'),
                ('visit-traps.A', 'visit-traps.B', ('--planted',), '3.40'),
                ('metoprolol.ten-times', 'metoprolol.sooner', ('--changed',), '1.35'),
                ('right-ear.ten-times', 'insulin.ten-times', ('--changed',), '3.40')):
            with self.subTest(first, words=words):
                short, names = str(Decimal(room) - Decimal('0.001')), f'{first},{second}'
                status, said = self.go('--go-on', *words, cap=short, name=names)
                self.assertEqual((status, self.kept.exists(), self.ledger.read_text()), (1, False, ''))
                self.assertTrue(said.startswith(
                    f'{first}: not begun, and nothing was sent for it. The cap is $0.01 too low.'), said)
                self.assertNotIn(second, said)
                said = self.go('--go-on', *words, cap=room, name=names)[1]  # the first is made, and costs $0.10
                self.assertIn(f'{second}: not begun, and nothing was sent for it. The cap is $0.10 too low.', said)
                self.assertEqual([word for _argv, word, _held in rows_of(self.kept)], ['go\n'])
            for path in self.kept, self.ledger, self.at / 'run':
                if path.exists():
                    path.rename(self.at / f'{path.name} of {first} {room}')

    @begun_all_the_same
    def test_a_send_that_dies_counts_at_its_worst_and_ends_the_run(self):
        status, said = self.go('--go-on', cap='0.99', name='echo-01,letter-01')
        self.assertEqual((status, 'stopped: inside.py died' in said, 'letter-01' in said), (1, True, False), said)
        self.assertIn('the ledger holds $0.5000 of a cap of $0.99', said)
        self.assertIn('stopped: write_note cap', self.go(cap='0.99')[1])  # 0.50 again would pass it

    @begun_all_the_same
    def test_a_send_past_the_cap_is_told_no_and_ends_the_run(self):
        status, said = self.go('--go-on', cap='0.49', name='letter-01,eyes-01')
        self.assertEqual((status, 'stopped: write_note cap' in said, 'The run stops here.' in said), (1, True, True))
        self.assertEqual([word for _argv, word, _held in rows_of(self.kept)], ['no\n'])
        self.assertEqual(self.ledger.read_text(), '')

    def test_money_a_ledger_a_cap_and_an_image_are_named_or_nothing_starts(self):
        for words in ((), ('--ledger', self.ledger, '--cap', '5'), ('--cap', '5', '--image', IMAGE)):
            with self.subTest(words), self.assertRaisesRegex(SystemExit, 'needs --ledger, --cap and --image'):
                self.main('run', self.at / 'run', *words)
        with self.assertRaisesRegex(SystemExit, 'lies in a repository'):
            self.main('run', run.TREE / 'ops' / 'a-run', '--dry')
        self.assertFalse(self.kept.exists())

    def test_the_run_stops_at_the_first_document_that_does_not_pass(self):
        made = []

        def make(folder, unit, job, *_more):
            made.append(unit)
            answer = answer_of(job['item'])
            if unit == 'death-01':
                answer['must_not'][0].update(stands=True, words='its words')
            run.keep(folder / f'{unit}.judge.json', answer)
            run.keep(folder / f'{unit}.json', {
                'item': job['item'], 'planted': None, 'at': run.now(), 'transcript': '', 'document': None, 'sends': [],
                'stopped': {'step': 'check_note', 'kind': 'unknown', 'said': 'the words of the API'}
                if unit == 'eyes-01' else None})
        four = 'letter-01,death-01,eyes-01,echo-01'
        with mock.patch.object(run, 'make', side_effect=make):
            self.assertEqual(self.go(name=four)[0], 1)
            self.assertEqual(made, ['letter-01', 'death-01'])
            status, said = self.go('--go-on', name=four)
        self.assertEqual((status, made), (1, four.split(',')[:3]))  # nothing goes past a send of unknown outcome
        self.assertIn('3 of 55 documents: 1 not passed, 1 passed, 1 stopped', said)
        self.assertIn('held against them: 1 claims that stand', said)
        self.assertNotIn('the words of the API', said)
        self.assertIn('    why: the words of the API\n', (self.at / 'run' / 'report.txt').read_text())

    def test_a_container_that_does_not_start_is_a_stop(self):
        (self.bin / 'docker').write_text('#!/bin/sh\necho no such image >&2\nexit 125\n')
        status, said = self.go('--go-on', name='letter-01,eyes-01')
        self.assertEqual((status, 'stopped: inside.py died' in said, 'eyes-01' in said), (1, True, False), said)
        self.assertIn('no such image', (self.at / 'run' / 'letter-01.err').read_text())
        self.assertIn('letter-01.err', (self.at / 'run' / 'report.txt').read_text())


class TheVoiceTests(Folder):
    def test_a_recording_is_taken_only_as_the_app_records(self):
        for number, (channels, width, rate) in enumerate(((2, 2, 16000), (1, 1, 16000), (1, 2, 44100))):
            path = self.at / f'{number}.wav'
            with wave.open(str(path), 'wb') as made:
                made.setparams((channels, width, rate, 0, 'NONE', ''))
                made.writeframes(b'\0' * 400)
            with self.subTest(channels=channels, width=width, rate=rate), self.assertRaisesRegex(ValueError, '16 kHz'):
                voice.recording(path)

    def test_the_room_and_its_noise(self):
        spoken = array('h', (round(9000 * math.sin(at / 9)) if at < 16000 else 0 for at in range(32000)))
        heard = array('h', voice.in_a_room(spoken.tobytes(), 'letter-01'))
        self.assertEqual(len(heard), len(spoken))
        self.assertEqual(heard.tobytes(), voice.in_a_room(spoken.tobytes(), 'letter-01'))
        self.assertNotEqual(heard.tobytes(), voice.in_a_room(spoken.tobytes(), 'eyes-01'))
        self.assertLessEqual(max(map(abs, heard)), voice.PEAK * 32767 + 1)

        def loud(sound):
            return math.sqrt(sum(one * one for one in sound) / len(sound))
        under = 20 * math.log10(loud(heard[1000:15000]) / loud(heard[20000:]))  # the voice over the noise after it
        self.assertAlmostEqual(under, voice.NOISE_DB, delta=1)
        self.assertEqual((voice.in_a_room(b'', 1), voice.in_a_room(b'\0\0' * 5, 1)), (b'', b'\0\0' * 5))

    def test_how_many_words_are_apart(self):
        for heard, apart in (('a FIFTEEN millimeter polyp, on the left', 0), ('', 7),
                             ('a fifty millimeter polyp on the left', 1), ('a fifteen millimeter polyp on left', 1),
                             ('a fifteen millimeter polyp on on the left', 1)):
            with self.subTest(heard):
                self.assertEqual(voice.words_apart('A fifteen millimeter polyp on the left.', heard), (apart, 7))


if __name__ == '__main__':
    unittest.main()
