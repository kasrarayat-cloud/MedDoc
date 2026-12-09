"""The pairs' driver's refusals and measures (lane T, T3; DS-34; V1-D-13; REV5 5.4), on a fake writer and a synthetic
criteria file this module writes itself. Nothing is sent: the writer is a fake, and no key file exists.

Each test names the bad shape it fails on: the driver running without its criteria file or with another one; pair k+1
before pair k's read is recorded as passed, or after a failed read; a step past the cap; a note whose worst case is over
its reserve; a script text other than the criteria's; a send repeated; a measure that miscounts; a key in a record; and
a product module importing the harness. Lane B's B2, A8 (the checkout's half): an Auto script - its type read by the
product's own two reads (dictation.note.pick), its note written only in the type they agree on - and its money.
"""
from __future__ import annotations

import ast
import contextlib
import hashlib
import io
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from . import driver

APP_ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2027, 1, 15, 5, 30, tzinfo=timezone.utc)
SCRIPTS = {
    'colo-short-1': ('gi.colonoscopy@1', 'short',
                     'Procedure was a colonoscopy. Um, the cecum was reached. No polyps were seen.'),
    'colo-real-1': ('gi.colonoscopy@1', 'realistic',
                    'Procedure was a colonoscopy with cold snare polypectomy. The cecum was reached. '
                    'A six millimeter polyp was removed. There were no complications.'),
    'egd-short-1': ('gi.egd@1', 'short', 'Procedure was an upper endoscopy. Stomach normal.'),
    'egd-real-1': ('gi.egd@1', 'realistic', 'Procedure was an upper endoscopy. Esophagus. Uh, a ring was seen.'),
    'misfit-1': ('gi.colonoscopy@1', 'realistic', 'Procedure was a flexible sigmoidoscopy to forty centimeters.'),
}


def schema_stand_in(template, other_ids):
    """Lane N's answer_schema while it is lane F's stub (any JSON schema object serves the driver's tests)."""
    return {'type': 'object', 'properties': {'sections': {'enum': [s.key for s in template.sections]},
                                             'better_template': {'enum': [''] + list(other_ids)}}}


def criteria_data(**changes):
    scripts = {}
    for script_id, (template, length, text) in SCRIPTS.items():
        scripts[script_id] = {
            'template': template, 'length': length,
            'transcript_sha256': hashlib.sha256(text.encode('utf-8')).hexdigest(),
            'left_out_words': ['um', 'uh'],
            'plants': [{'id': f'{script_id}-plant', 'kind': 'filler', 'expected': 'set aside as filler'}],
            'fit': {'fits': script_id != 'misfit-1', 'better_template': ''}}
    data = {'schema': 'dictation-note-criteria@1', 'cap_usd': '15.00', 'pair_reserve_usd': '2.68',
            'note_reserve_usd': '1.34', 'must_act_pass_line': {'short': 4, 'realistic': 12}, 'scripts': scripts,
            'pairs': [['colo-short-1', 'colo-real-1'], ['egd-short-1', 'egd-real-1']], 'singles': ['misfit-1']}
    data.update(changes)
    return data


def answer_for(text, *, fits=True, set_aside=()):
    """A synthetic answer citing every segment of ``text`` whole, with ``set_aside`` entries (segment, words, why)."""
    segments = driver.segments_of(text)
    aside = {segment for segment, _, _ in set_aside}
    return {'template_fit': {'fits': fits, 'better_template': '', 'why': ''},
            'sections': [{'section': 'procedure', 'items': [{'sentences': [
                {'text': segment, 'sources': [{'segment': f'S{n}', 'words': ''}]}]}]}
                for n, segment in enumerate(segments, 1) if f'S{n}' not in aside],
            'facts': [{'fact': 'indication_type', 'item': 0, 'status': 'not_dictated', 'sources': [],
                       'missing': 'not said'}],
            'set_aside': [{'segment': segment, 'words': words, 'why': why, 'kept_as': []}
                          for segment, words, why in set_aside]}


class FakeWriter:
    """The product's writer's two calls, recorded; answers each send with ``answers`` in turn."""
    mode, endpoint = 'live', 'https://api.anthropic.com/v1/messages'

    def __init__(self, answers=(), counted=5_000):
        self.answers = list(answers)
        self.counted = counted
        self.counts, self.sends = [], []

    def count_input_tokens(self, request):
        self.counts.append(request.sha256)
        return self.counted

    def send(self, request):
        from studio.fable import client as fable_client
        self.sends.append(request)
        answer = self.answers.pop(0)
        message = {'id': 'msg_synthetic_driver', 'type': 'message', 'role': 'assistant',
                   'model': 'claude-fable-5-2', 'content': [{'type': 'text', 'text': json.dumps(answer)}],
                   'stop_reason': 'end_turn', 'stop_sequence': None,
                   'usage': {'input_tokens': 5000, 'output_tokens': 7000}}
        return fable_client.message_outcome(message, sent=True)


class DriverCase(unittest.TestCase):
    def setUp(self):
        library, _, note_schema, _ = driver._product()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.scripts = self.root / 'scripts'
        self.scripts.mkdir()
        for script_id, (_, _, text) in SCRIPTS.items():
            (self.scripts / f'{script_id}.txt').write_text(text, encoding='utf-8')
        self.run_dir = self.root / 'run'
        self.criteria_path, self.criteria_sha = self.write_criteria(criteria_data())
        self.criteria = driver.load_criteria(self.criteria_path, self.criteria_sha)
        try:
            note_schema.answer_schema(library.load('gi.colonoscopy', 1), ('gi.egd',))
        except NotImplementedError:
            patcher = mock.patch.object(note_schema, 'answer_schema', schema_stand_in)
            patcher.start()
            self.addCleanup(patcher.stop)

    def write_criteria(self, data, name='criteria.json'):
        raw = (json.dumps(data, indent=2) + '\n').encode('utf-8')
        path = self.root / name
        path.write_bytes(raw)
        return path, hashlib.sha256(raw).hexdigest()

    def step(self, writer, **kwargs):
        return driver.run_next(self.criteria, scripts_dir=self.scripts, run=self.run_dir, writer=writer,
                               authorization_ref=kwargs.pop('authorization_ref', 'DECISIONS D-SYNTHETIC (a test)'),
                               now=NOW, **kwargs)

    def answers(self, *script_ids):
        return [answer_for(SCRIPTS[script_id][2], fits=script_id != 'misfit-1') for script_id in script_ids]


class TheCriteriaFileTests(DriverCase):
    def test_no_criteria_file_or_another_one_runs_nothing(self):
        with self.assertRaises(driver.Refused):
            driver.load_criteria(self.root / 'missing.json', self.criteria_sha)
        with self.assertRaises(driver.Refused):
            driver.load_criteria(self.criteria_path, '')
        with self.assertRaises(driver.Refused):
            driver.load_criteria(self.criteria_path, None)
        other_path, other_sha = self.write_criteria(criteria_data(cap_usd='20.00'), 'other.json')
        with self.assertRaises(driver.Refused) as caught:
            driver.load_criteria(other_path, self.criteria_sha)  # a changed file under the committed one's sha256
        self.assertIn('sha256 differs', str(caught.exception))
        self.assertEqual(driver.load_criteria(other_path, other_sha).cap, Decimal('20.00'))  # the control
        with contextlib.redirect_stderr(io.StringIO()) as said:
            code = driver.main(['next', '--criteria', str(self.root / 'missing.json'), '--criteria-sha256',
                                self.criteria_sha, '--scripts', str(self.scripts), '--run', str(self.run_dir),
                                '--credentials-file', '/nonexistent/key', '--authorization-ref', 'x'])
        self.assertEqual(code, 2)
        self.assertIn('refused: the criteria file cannot be read', said.getvalue())
        self.assertFalse(self.run_dir.exists())

    def test_a_criteria_file_of_the_wrong_shape_is_refused(self):
        def without(key):
            data = criteria_data()
            del data[key]
            return data
        bad = {
            'no pass line': without('must_act_pass_line'),
            'a pass line in words': criteria_data(must_act_pass_line={'short': 'four', 'realistic': 12}),
            'a cap as a number': criteria_data(cap_usd=15),
            'a pair reserve not two notes': criteria_data(pair_reserve_usd='2.00'),
            'a pair of two short scripts': criteria_data(pairs=[['colo-short-1', 'egd-short-1'],
                                                                ['colo-real-1', 'egd-real-1']]),
            'a script in no step': criteria_data(singles=[]),
            'a script used twice': criteria_data(singles=['misfit-1', 'misfit-1']),
            'no pairs': criteria_data(pairs=[]),
            'another schema': criteria_data(schema='dictation-note-criteria@3'),
            # lane B's A8: format @2 is @1 and the reserve of one read of an Auto script's type - never without it
            '@2 without its read reserve': criteria_data(schema='dictation-note-criteria@2'),
            '@1 with a read reserve': criteria_data(pick_reserve_usd='0.70'),
        }
        broken_script = criteria_data()
        broken_script['scripts']['colo-short-1']['fit'] = {'fits': 'yes', 'better_template': ''}
        bad['a fit in words'] = broken_script
        no_plant_outcome = criteria_data()
        no_plant_outcome['scripts']['egd-real-1']['plants'] = [{'id': 'p', 'kind': 'organ', 'expected': ''}]
        bad['a plant with no expected outcome'] = no_plant_outcome
        for name, data in bad.items():
            with self.subTest(case=name):
                path, sha = self.write_criteria(data, f'{name}.json')
                with self.assertRaises(driver.Refused):
                    driver.load_criteria(path, sha)


class OnePairAtATimeTests(DriverCase):
    def test_pair_k_plus_1_waits_for_pair_ks_read_and_a_failed_read_stops_the_pairs(self):
        writer = FakeWriter(self.answers('colo-short-1', 'colo-real-1', 'egd-short-1', 'egd-real-1'))
        rows = self.step(writer)
        self.assertEqual([(row['step'], row['role'], row['script']) for row in rows],
                         [('pair-1', 'short', 'colo-short-1'), ('pair-1', 'realistic', 'colo-real-1')])
        with self.assertRaises(driver.Refused) as caught:
            self.step(writer)  # no read recorded for pair 1
        self.assertIn('pair-1\'s read is not recorded', str(caught.exception))
        self.assertEqual(len(writer.sends), 2)
        with self.assertRaises(driver.Refused):
            driver.record_read(self.run_dir, 'pair-2', passed=True, by='Synthetic Reader')  # it has not run
        driver.record_read(self.run_dir, 'pair-1', passed=True, by='Synthetic Reader', note=b'read note', now=NOW)
        with self.assertRaises(driver.Refused):
            driver.record_read(self.run_dir, 'pair-1', passed=False, by='Synthetic Reader')  # never changed
        rows = self.step(writer)
        self.assertEqual([row['step'] for row in rows], ['pair-2', 'pair-2'])
        driver.record_read(self.run_dir, 'pair-2', passed=False, by='Synthetic Reader', now=NOW)
        with self.assertRaises(driver.Refused) as caught:
            self.step(FakeWriter(self.answers('misfit-1')))
        self.assertIn('did not pass: the pairs stop', str(caught.exception))
        self.assertEqual(len(writer.sends), 4)
        reads = json.loads((self.run_dir / driver.READS).read_text(encoding='utf-8'))
        self.assertEqual(reads['pair-1']['note_sha256'], hashlib.sha256(b'read note').hexdigest())

    def test_the_single_notes_follow_the_pairs_and_every_step_runs_once(self):
        writer = FakeWriter(self.answers('colo-short-1', 'colo-real-1', 'egd-short-1', 'egd-real-1', 'misfit-1'))
        for step in ('pair-1', 'pair-2'):
            self.step(writer)
            driver.record_read(self.run_dir, step, passed=True, by='Synthetic Reader')
        [row] = self.step(writer)
        self.assertEqual((row['step'], row['role'], row['script']), ('single-1', 'single', 'misfit-1'))
        self.assertEqual(row['fit'], {'fits': False, 'better_template': ''})
        self.assertTrue(row['fit_matches'])
        driver.record_read(self.run_dir, 'single-1', passed=True, by='Synthetic Reader')
        with self.assertRaises(driver.Refused) as caught:
            self.step(writer)
        self.assertIn('every step has run', str(caught.exception))
        self.assertEqual(len(writer.sends), 5)

    def test_the_cap_guards_each_step_by_its_reserve(self):
        tight = criteria_data(cap_usd='3.00')  # $2.68 fits once; spent $0.32 a note after
        path, sha = self.write_criteria(tight, 'tight.json')
        self.criteria = driver.load_criteria(path, sha)
        writer = FakeWriter(self.answers('colo-short-1', 'colo-real-1', 'egd-short-1', 'egd-real-1'))
        self.step(writer)  # pair 1: spent 0 + 2.68 <= 3
        driver.record_read(self.run_dir, 'pair-1', passed=True, by='Synthetic Reader')
        spent = driver.spent_usd(driver.ledger_rows(self.run_dir), self.criteria)
        self.assertEqual(spent, Decimal('0.640000'))  # two sends at 5,000 in and 7,000 out: $0.32 each
        with self.assertRaises(driver.Refused) as caught:
            self.step(writer)  # pair 2: 0.64 + 2.68 > 3
        self.assertIn('would pass the cap', str(caught.exception))
        self.assertEqual((len(writer.counts), len(writer.sends)), (2, 2))  # refused before counting

    def test_a_note_whose_worst_case_is_over_its_reserve_is_never_sent(self):
        writer = FakeWriter(self.answers('colo-short-1', 'colo-real-1'), counted=6_000)  # $1.344 > $1.34
        with self.assertRaises(driver.Refused) as caught:
            self.step(writer)
        self.assertIn('over the note reserve', str(caught.exception))
        self.assertEqual(writer.sends, [])
        self.assertEqual(driver.ledger_rows(self.run_dir), [])

    def test_a_script_text_other_than_the_criterias_is_refused_before_anything_is_sent(self):
        (self.scripts / 'colo-real-1.txt').write_text('Procedure was a colonoscopy. Changed.', encoding='utf-8')
        writer = FakeWriter(self.answers('colo-short-1', 'colo-real-1'))
        with self.assertRaises(driver.Refused) as caught:
            self.step(writer)
        self.assertIn('colo-real-1 is not the one the criteria name', str(caught.exception))
        self.assertEqual(writer.sends, [])  # the short note was not sent either: the step is checked whole first

    def test_no_authority_named_sends_nothing(self):
        writer = FakeWriter(self.answers('colo-short-1', 'colo-real-1'))
        for ref in ('', '   ', None):
            with self.subTest(ref=ref), self.assertRaises(driver.Refused):
                self.step(writer, authorization_ref=ref)
        self.assertEqual((writer.counts, writer.sends), ([], []))


class WhatIsRecordedTests(DriverCase):
    def test_each_answer_is_recorded_for_free_replay_and_each_note_measured(self):
        aside = [('S2', 'Um,', 'filler')]
        answers = [answer_for(SCRIPTS['colo-short-1'][2], set_aside=aside), answer_for(SCRIPTS['colo-real-1'][2])]
        answers[0]['set_aside'].append({'segment': 'S9', 'words': 'nowhere', 'why': 'other', 'kept_as': []})
        writer = FakeWriter(answers)
        rows = self.step(writer)
        short, realistic = rows
        for row, request in zip(rows, writer.sends):
            stored = json.loads((self.run_dir / row['answer_file']).read_text(encoding='utf-8'))
            self.assertEqual(row['answer_file'], f'answers/{request.sha256}.json')
            self.assertEqual(stored['content'][0]['type'], 'text')  # ReplayNoteWriter's shape, read free later
            self.assertEqual((row['input_tokens'], row['output_tokens'], row['cost_usd']), (5000, 7000, '0.320000'))
            self.assertEqual(row['counted_input_tokens'], 5000)
            self.assertEqual((row['state'], row['sent'], row['refused'], row['readable']), ('succeeded', True, False,
                                                                                             True))
            self.assertEqual(row['criteria_sha256'], self.criteria_sha)
        self.assertEqual(short['must_act'], {'total': 2, 'by_reason': {
            'filler': 1, 'spoken_command': 0, 'self_correction': 0, 'repetition': 0, 'not_for_the_note': 0,
            'identifier': 0, 'other': 1}})
        self.assertEqual((short['pass_line'], short['over_pass_line']), (4, False))
        self.assertEqual(realistic['pass_line'], 12)
        # S2 "Um, the cecum was reached.": "Um," set aside, the rest claimed by nothing: four words unclaimed
        self.assertEqual(short['accounting'], {'unlocated_sources': 1, 'unclaimed_words': 4, 'claimed_twice': 0})
        self.assertEqual(realistic['accounting'], {'unlocated_sources': 0, 'unclaimed_words': 0, 'claimed_twice': 0})
        self.assertEqual(short['flags'], {'partly': 0, 'not_dictated': 1})
        self.assertEqual(realistic['gaps'], 8)  # of the nine required sections, only Procedure has a sentence here
        ledger = (self.run_dir / driver.LEDGER).read_text(encoding='utf-8')
        for text in (SCRIPTS['colo-short-1'][2], 'cecum', 'polyp'):
            self.assertNotIn(text, ledger)  # counts and ids only: no transcript word in the ledger

    def test_the_key_file_is_read_by_the_coders_loader_only_at_send_time_and_never_recorded(self):
        _, note_request, _, _ = driver._product()
        from studio.fable import client as fable_client
        canary = 'sk-synthetic-canary-key-never-recorded'
        loads = []

        def loader(path):
            loads.append(path)
            return SimpleNamespace(api_key=canary, workspace_id='')

        class Sdk:
            def __init__(self, **kwargs):
                self.messages = SimpleNamespace(count_tokens=lambda **params: SimpleNamespace(input_tokens=5000),
                                                stream=self.stream)

            def stream(self, **params):
                answer = answer_for(SCRIPTS['colo-short-1'][2] if 'colonoscopy.' in json.dumps(params)
                                    else SCRIPTS['colo-real-1'][2])

                class Stream:
                    request_id = 'req_synthetic'

                    def __enter__(self):
                        return self

                    def __exit__(self, *exc):
                        return False

                    def get_final_message(self):
                        return SimpleNamespace(model_dump=lambda mode: {
                            'id': 'msg_synthetic', 'model': 'claude-fable-5-2', 'stop_reason': 'end_turn',
                            'content': [{'type': 'text', 'text': json.dumps(answer)}],
                            'usage': {'input_tokens': 5000, 'output_tokens': 7000}})
                return Stream()

        writer = note_request.LiveNoteWriter(credentials_file='/synthetic/key/path', sdk=Sdk)
        self.assertEqual(loads, [])  # nothing read when the writer is made
        with mock.patch.object(fable_client.fable_credentials, 'load', side_effect=loader):
            rows = self.step(writer)
        self.assertEqual(loads, ['/synthetic/key/path'] * 4)  # each count and each send reads it, then
        self.assertEqual(len(rows), 2)
        for path in self.run_dir.rglob('*'):
            if path.is_file():
                self.assertNotIn(canary, path.read_text(encoding='utf-8'))

    def test_the_segments_are_the_spec_3_5_text_rule(self):
        self.assertEqual(driver.segments_of('One. Two? Three! Four.\nFive.  Six'),
                         ['One.', 'Two?', 'Three!', 'Four.', 'Five.', 'Six'])
        self.assertEqual(driver.segments_of('A 6.5 mm polyp.'), ['A 6.5 mm polyp.'])


# lane B's B1, T12: a table template's answer (vein.duplex@3, format @4) - its rows in `tables`, each cell one run of a
# segment with its sources, every word of a row in one of its cells (BP-5) - on a synthetic text of four segments
TABLE_TEXT = ('Venous duplex of the right leg. Great saphenous vein at the junction six millimeters with reflux. '
              'Um, mid thigh five millimeters no reflux. Perforator at the mid calf three millimeters.')


def cell(column, segment, words):
    return {'column': column, 'text': words, 'sources': [{'segment': segment, 'words': words}]}


def table_answer_for(**changes):
    """The synthetic table answer for TABLE_TEXT: S1 a sentence of Study, S2 and S3 two Superficial veins rows (S3's
    filler set aside), S4 a Perforator veins row of two cells; ``changes`` replacing its keys."""
    answer = {'template_fit': {'fits': True, 'better_template': '', 'why': ''},
              'sections': [{'section': 'study', 'items': [{'sentences': [
                  {'text': 'Venous duplex of the right leg.', 'sources': [{'segment': 'S1', 'words': ''}]}]}]}],
              'facts': [{'fact': 'legs', 'item': 0, 'status': 'dictated',
                         'sources': [{'segment': 'S1', 'words': 'right leg.'}], 'missing': ''},
                        {'fact': 'extent', 'item': 0, 'status': 'not_dictated', 'sources': [], 'missing': 'not said'}],
              'set_aside': [{'segment': 'S3', 'words': 'Um,', 'why': 'filler', 'kept_as': []}],
              'tables': {
                  'superficial': {'rows': [
                      {'cells': [cell('vein', 'S2', 'Great saphenous vein at the junction'),
                                 cell('diameter', 'S2', 'six millimeters'), cell('reflux', 'S2', 'with reflux.')]},
                      {'cells': [cell('vein', 'S3', 'mid thigh'), cell('diameter', 'S3', 'five millimeters'),
                                 cell('reflux', 'S3', 'no reflux.')]}]},
                  'perforators': {'rows': [
                      {'cells': [cell('perforator', 'S4', 'Perforator at the mid calf'),
                                 cell('diameter', 'S4', 'three millimeters.')]}]}}}
    answer.update(changes)
    return answer


class TheCellsAreCountedTests(unittest.TestCase):
    """Lane B's B1, T12 (BUILD-PLAN 5.1): a table template's answer is measured with its cells - each cell's sources
    claimed as a sentence's are (so a word in a cell is neither unclaimed nor, once, claimed twice), a table holding a
    row fills its section (no gap), and its rows and cells counted - counts only, never a word."""

    def setUp(self):
        library, _, _, _ = driver._product()
        self.template = library.load('vein.duplex', 3)
        self.segments = driver.segments_of(TABLE_TEXT)
        self.script = {'length': 'short', 'fit': {'fits': True, 'better_template': ''}}

    def measured(self, answer):
        return driver.measures(answer, self.segments, self.template, self.script, {'short': 4, 'realistic': 12})

    def test_a_table_answers_cells_are_claimed_counted_and_fill_their_sections(self):
        self.assertEqual(len(self.segments), 4)
        row = self.measured(table_answer_for())
        self.assertEqual(row['accounting'], {'unlocated_sources': 0, 'unclaimed_words': 0, 'claimed_twice': 0})
        self.assertEqual(row['tables'], {'rows': 3, 'cells': 8})
        # of the six required sections, Study (a sentence) and Superficial veins (two rows) are filled
        self.assertEqual(row['gaps'], 4)
        self.assertEqual(row['words'], 30)
        self.assertEqual(row['must_act']['total'], 1)  # the filler
        for text in ('saphenous', 'millimeters', 'junction'):
            self.assertNotIn(text, json.dumps(row))  # counts and ids only

    def test_each_rule_reads_the_cells(self):
        # a cell whose words its segment does not hold is unlocated; a word in no cell is unclaimed; a word in two
        # cells is claimed twice; a table with no row fills nothing
        unlocated = table_answer_for()
        unlocated['tables']['superficial']['rows'][0]['cells'][1] = cell('diameter', 'S2', 'seven millimeters')
        self.assertEqual(self.measured(unlocated)['accounting'], {'unlocated_sources': 1, 'unclaimed_words': 2,
                                                                   'claimed_twice': 0})
        dropped = table_answer_for()
        del dropped['tables']['perforators']['rows'][0]['cells'][1]  # "three millimeters." in no cell
        self.assertEqual(self.measured(dropped)['accounting']['unclaimed_words'], 2)
        self.assertEqual(self.measured(dropped)['tables'], {'rows': 3, 'cells': 7})
        twice = table_answer_for()  # "six millimeters" in a second cell too, of another row
        twice['tables']['perforators']['rows'][0]['cells'].append(cell('reflux', 'S2', 'six millimeters'))
        self.assertEqual(self.measured(twice)['accounting']['claimed_twice'], 2)
        empty = table_answer_for(tables={'superficial': {'rows': []}, 'perforators': {'rows': []}})
        measured = self.measured(empty)
        self.assertEqual((measured['gaps'], measured['tables']), (5, {'rows': 0, 'cells': 0}))

    def test_an_answer_without_tables_is_measured_as_before(self):
        # the control: a four-key answer's measures name no `tables` (every ledger row of a note without a table keeps
        # its keys), and its table sections' words are simply unclaimed
        plain = table_answer_for()
        del plain['tables']
        measured = self.measured(plain)
        self.assertNotIn('tables', measured)
        self.assertEqual(measured['accounting']['unclaimed_words'], 23)  # S2 and S4 whole, S3 but its filler
        self.assertEqual(measured['gaps'], 5)


# --- lane B's B2, A8 (the checkout's half; BUILD-PLAN 5.2): an Auto script -------------------------------------------
# A script that names no type ('auto'): the product's own two reads of its type (dictation.note.pick) over the types its
# category is offered (D777's Q3), read 2 only after a clean read 1, and its note written - the product's own request -
# only in the type the two agree on. Made-up words; the fake writer answers each send in turn.
AUTO_SCRIPTS = {
    'auto-short-1': ('short', SCRIPTS['colo-short-1'][2], 'gi.colonoscopy', 'Procedure was a colonoscopy.'),
    'auto-real-1': ('realistic', SCRIPTS['egd-real-1'][2], 'gi.egd', 'Procedure was an upper endoscopy.'),
}
CATEGORY = 'gastroenterology'


def pick_answer(first, second='', quote=''):
    return {'first': first, 'second': second, 'quote': quote}


def auto_criteria(**changes):
    scripts = {}
    for script_id, (length, text, expected, _quote) in AUTO_SCRIPTS.items():
        scripts[script_id] = {
            'template': 'auto', 'category': CATEGORY, 'length': length,
            'transcript_sha256': hashlib.sha256(text.encode('utf-8')).hexdigest(), 'left_out_words': ['um', 'uh'],
            'plants': [], 'fit': {'fits': True, 'better_template': ''}, 'pick': {'first': expected}}
    data = criteria_data(schema='dictation-note-criteria@2', pick_reserve_usd='0.70', scripts=scripts,
                         pairs=[['auto-short-1', 'auto-real-1']], singles=[])
    data.update(changes)
    return data


class EventWriter(FakeWriter):
    """FakeWriter whose counts and sends are one record in order; ``counted`` a function of the request when given."""

    def __init__(self, answers=(), counted=5_000):
        super().__init__(answers, counted=counted if isinstance(counted, int) else 0)
        self.counter = None if isinstance(counted, int) else counted
        self.events = []

    def count_input_tokens(self, request):
        self.events.append(('count', request.sha256))
        self.counts.append(request.sha256)
        return self.counted if self.counter is None else self.counter(request)

    def send(self, request):
        self.events.append(('send', request.sha256))
        return super().send(request)


class AutoScriptTests(DriverCase):
    def setUp(self):
        super().setUp()
        for script_id, (_length, text, _expected, _quote) in AUTO_SCRIPTS.items():
            (self.scripts / f'{script_id}.txt').write_text(text, encoding='utf-8')
        self.use(auto_criteria())

    def use(self, data, name='auto.json'):
        path, sha = self.write_criteria(data, name)
        self.criteria = driver.load_criteria(path, sha)
        self.criteria_sha = sha

    def agreeing(self, script_id):
        _length, text, expected, quote = AUTO_SCRIPTS[script_id]
        return [pick_answer(expected, quote=quote), pick_answer(expected, quote=quote), answer_for(text)]

    def test_two_reads_that_agree_write_the_note_in_that_type_each_send_the_products_own_request(self):
        library, note_request, note_schema, _ = driver._product()
        from dictation.note import pick
        writer = EventWriter(self.agreeing('auto-short-1') + self.agreeing('auto-real-1'))
        rows = self.step(writer)
        self.assertEqual([(row['role'], row.get('pick_read'), row['template']) for row in rows], [
            ('short', 1, 'auto'), ('short', 2, 'auto'), ('short', None, 'gi.colonoscopy@2'),
            ('realistic', 1, 'auto'), ('realistic', 2, 'auto'), ('realistic', None, 'gi.egd@2')])
        types = library.enabled_templates(CATEGORY)
        for at, script_id in ((0, 'auto-short-1'), (3, 'auto-real-1')):
            _length, text, expected, _quote = AUTO_SCRIPTS[script_id]
            segments = driver.segments_of(text)
            with self.subTest(script=script_id):
                # the reads: the product's own requests (read 2 lists the types rotated: pick.ordered), in the text form
                self.assertEqual([writer.sends[at].sha256, writer.sends[at + 1].sha256],
                                 [pick.build(pick.ordered(types, read), segments).sha256 for read in (1, 2)])
                self.assertNotIn('format', writer.sends[at].params['output_config'])
                # the note: the product's own request in the type the reads agreed on, told of its category's others
                template = library.load(expected, 2)
                others = library.other_templates(template, CATEGORY)
                schema = note_schema.answer_schema(template, tuple(other.id for other in others))
                self.assertEqual(writer.sends[at + 2].sha256,
                                 note_request.build(template, others, segments, schema).sha256)
                self.assertEqual(rows[at]['pick'],
                                 {'readable': True, 'first': expected, 'second': '', 'quote_found': True})
                self.assertEqual(rows[at + 1]['pick'], rows[at]['pick'])
                self.assertEqual(rows[at + 2]['auto'], {'outcome': 'picked', 'first': expected, 'expected': expected,
                                                        'matches': True})
                self.assertEqual(rows[at + 2]['fit_matches'], True)  # the note measured as every note is
                for row in rows[at:at + 2]:
                    stored = json.loads((self.run_dir / row['answer_file']).read_text(encoding='utf-8'))
                    self.assertEqual(stored['content'][0]['type'], 'text')  # each read kept for free replay
        # every read and every type's note of the step counted before the first send (a refusal sends nothing), and
        # every send in the money
        first_send = next(index for index, (kind, _sha) in enumerate(writer.events) if kind == 'send')
        self.assertEqual(first_send, 2 * (2 + len(types)))
        self.assertEqual(driver.spent_usd(driver.ledger_rows(self.run_dir), self.criteria), Decimal('1.920000'))
        ledger = (self.run_dir / driver.LEDGER).read_text(encoding='utf-8')
        for text in ('Procedure was a colonoscopy', 'Procedure was an upper endoscopy', 'cecum'):
            self.assertNotIn(text, ledger)  # ids and booleans: no quote, no transcript word

    def test_reads_that_name_two_types_disagree_quote_nothing_found_or_cannot_be_read_write_no_note(self):
        short_text = AUTO_SCRIPTS['auto-short-1'][1]
        quote = AUTO_SCRIPTS['auto-short-1'][3]
        cases = {
            'read 1 names two': ([pick_answer('gi.colonoscopy', 'gi.egd', quote)], 1),
            'read 2 names another': ([pick_answer('gi.colonoscopy', quote=quote),
                                      pick_answer('gi.egd', quote=quote)], 2),
            'read 2 names a second': ([pick_answer('gi.colonoscopy', quote=quote),
                                       pick_answer('gi.colonoscopy', 'gi.egd', quote)], 2),
            'read 1 quotes words not dictated': ([pick_answer('gi.colonoscopy', quote='a sigmoidoscopy')], 1),
            'read 1 unreadable': ([{'first': 'gi.colonoscopy', 'quote': quote}], 1),
            'read 1 names a type not offered': ([pick_answer('ortho.arthroscopy', quote=quote)], 1),
            'read 1 names none': ([pick_answer('')], 1),
        }
        for number, (name, (answers, sent)) in enumerate(cases.items()):
            with self.subTest(case=name):
                self.run_dir = self.root / f'run-{number}'
                # the short script's reads as the case gives them; the realistic one's agree (the pair runs whole)
                writer = EventWriter(answers + self.agreeing('auto-real-1'))
                rows = self.step(writer)
                self.assertEqual(len(writer.sends), sent + 3, 'the short script: no third read, and no note')
                short = [row for row in rows if row['script'] == 'auto-short-1']
                self.assertEqual([row.get('pick_read') for row in short], list(range(1, sent + 1)))
                self.assertEqual(short[-1]['auto'], {'outcome': 'choosing', 'first': '', 'expected': 'gi.colonoscopy',
                                                     'matches': False})
                self.assertEqual(rows[-1]['auto']['outcome'], 'picked', 'the control: the realistic script agreed')
                self.assertNotIn(short_text, (self.run_dir / driver.LEDGER).read_text(encoding='utf-8'))
        # the control: a script whose expected pick is none (the doctor chooses) matches a read naming none
        expected_none = auto_criteria()
        expected_none['scripts']['auto-short-1']['pick'] = {'first': ''}
        self.run_dir = self.root / 'run-none'
        self.use(expected_none, 'none.json')
        row = self.step(EventWriter([pick_answer('')] + self.agreeing('auto-real-1')))[0]
        self.assertEqual(row['auto'], {'outcome': 'choosing', 'first': '', 'expected': '', 'matches': True})
        self.assertEqual(row['pick'], {'readable': True, 'first': '', 'second': '', 'quote_found': False})

    def test_the_cap_holds_both_reads_of_each_auto_script_and_a_read_or_note_over_its_reserve_is_never_sent(self):
        # the step's reserve: the pair's two notes and two reads a script
        self.use(auto_criteria(cap_usd='5.47'), 'tight.json')  # 2.68 + 4 x 0.70 = 5.48
        writer = EventWriter(self.agreeing('auto-short-1') + self.agreeing('auto-real-1'))
        with self.assertRaises(driver.Refused) as caught:
            self.step(writer)
        self.assertIn('would pass the cap', str(caught.exception))
        self.assertEqual(writer.events, [], 'refused before anything is counted')
        self.use(auto_criteria(cap_usd='5.48'), 'enough.json')  # the control: it fits
        self.assertEqual(len(self.step(writer)), 6)
        # a read whose worst case is over the read reserve (6,000 tokens in: $0.704 > $0.70): nothing sent
        self.run_dir = self.root / 'run-read'
        self.use(auto_criteria(), 'read.json')
        writer = EventWriter(self.agreeing('auto-short-1'), counted=6_000)
        with self.assertRaises(driver.Refused) as caught:
            self.step(writer)
        self.assertIn('over the read reserve', str(caught.exception))
        self.assertEqual((writer.sends, driver.ledger_rows(self.run_dir)), ([], []))
        # one type's note over the note reserve: nothing sent, the reads neither
        from dictation.note import pick
        self.run_dir = self.root / 'run-note'
        def counted(request):  # the reads 5,000 tokens in (inside their reserve), every note 6,000 ($1.344 > $1.34)
            return 5_000 if request.params['max_tokens'] == pick.PICK_MAX_TOKENS else 6_000
        writer = EventWriter(self.agreeing('auto-short-1'), counted=counted)
        with self.assertRaises(driver.Refused) as caught:
            self.step(writer)
        self.assertIn('over the note reserve', str(caught.exception))
        self.assertEqual((writer.sends, driver.ledger_rows(self.run_dir)), ([], []))

    def test_an_auto_script_needs_format_2_its_category_and_its_expected_pick(self):
        def broken(change):
            data = auto_criteria()
            change(data['scripts']['auto-short-1'])
            return data
        bad = {
            'an auto script in an @1 file': {key: value for key, value in auto_criteria(
                schema='dictation-note-criteria@1').items() if key != 'pick_reserve_usd'},
            'no read reserve': {key: value for key, value in auto_criteria().items() if key != 'pick_reserve_usd'},
            'no category': broken(lambda script: script.pop('category')),
            'a category not a slug': broken(lambda script: script.update(category='Gastroenterology!')),
            'no expected pick': broken(lambda script: script.pop('pick')),
            'an expected pick in other keys': broken(lambda script: script.update(pick={'type': 'gi.egd'})),
            'an expected pick not text': broken(lambda script: script.update(pick={'first': 7})),
            'a category on a script by hand': criteria_data(schema='dictation-note-criteria@2', pick_reserve_usd='0.70',
                                                            scripts={**criteria_data()['scripts']}),
        }
        bad['a category on a script by hand']['scripts']['colo-short-1']['category'] = CATEGORY
        for name, data in bad.items():
            with self.subTest(case=name):
                path, sha = self.write_criteria(data, f'bad-{len(name)}.json')
                with self.assertRaises(driver.Refused):
                    driver.load_criteria(path, sha)
        # the controls: format @2 loads, with its Auto scripts and with scripts by hand alone
        self.assertEqual(self.criteria.pick_reserve, Decimal('0.70'))
        path, sha = self.write_criteria(criteria_data(schema='dictation-note-criteria@2', pick_reserve_usd='0.70'),
                                        'hand.json')
        self.assertEqual(len(driver.load_criteria(path, sha).steps), 3)
        # an expected type its category is not offered is refused when the step runs, before anything is sent
        self.run_dir = self.root / 'run-other'
        other = auto_criteria()
        other['scripts']['auto-short-1']['pick'] = {'first': 'ortho.arthroscopy'}
        self.use(other, 'other.json')
        writer = EventWriter(self.agreeing('auto-short-1'))
        with self.assertRaises(driver.Refused) as caught:
            self.step(writer)
        self.assertIn('not offered', str(caught.exception))
        self.assertEqual(writer.events, [])


class NothingImportsTheHarnessTests(unittest.TestCase):
    def test_no_module_under_dictation_or_studio_imports_it(self):
        found = []
        for top in ('dictation', 'studio'):
            for path in sorted((APP_ROOT / top).rglob('*.py')):
                for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
                    names = []
                    if isinstance(node, ast.Import):
                        names = [alias.name for alias in node.names]
                    elif isinstance(node, ast.ImportFrom):
                        names = [node.module or '']
                    if any('eval_dictation' in name for name in names):
                        found.append(str(path.relative_to(APP_ROOT)))
        self.assertEqual(found, [])
        self.assertTrue((APP_ROOT / 'ops' / 'eval_dictation' / '__init__.py').is_file())  # a package: CI finds it
