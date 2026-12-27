"""Release 3.2 (D503; the owner's D499): the CMS files the second check's reference facts read, pinned in ops/install.py's
CMS_FACTS_FILES as REFERENCE_FILES pins its two - each file's name, size and sha256, its kind, release and window, and
its own link on CMS's public page - and cms_facts_command, which gives each the importer's command with every pin by
argument.

Held here: every 2026 quarter and 2027's first of each kind, the windows with no gap and no overlap; the 2026-Q4 MUE
table is REFERENCE_FILES' own file, the same pins; every link is an https file link on www.cms.gov, its name the file's;
every kind is one the importer knows (studio/reference/importers.py, read as source: no Django is imported here) and
every release one its release pattern accepts; no NCCI PTP edit file is pinned (CMS serves them only through the AMA's
click-through agreement, which is the owner's to accept: D503's record); and the command carries each pin. No file is
read and nothing reaches the network.

Release 4.1 (D-R41-5; the owner's D529): the facts switched on at install - CMS_FACTS 'checker', FEATURE_SETTINGS_ENV's
fifth key, written by runtime_env beside release 3's four (SwitchTests); and the cms-facts phase, which holds each of
the eleven files to its pins and its download receipt before anything is copied or run, then copies and imports each
with cms_facts_command, its answer held to the pin, run before app (PhaseTests, RunbookTests). No Docker, sudo or
network: test_install's host guard, and the helper and the one-shot replaced by recorders.

The anesthesia build's S4 (rulings R3 (c) and (d); the build plan's section 8): a ninth file, CMS's anesthesia base
units by CPT code, pinned by size and sha256 as fetched on 2026-12-18 under the build's receipt - one window, the one
CMS states for it and its importer holds a declared window to (2022-01-01 to 2027-12-31: BASE_UNITS_WINDOW, read from
studio/reference/importers.py as source), beside the two quarterly kinds' quarters.

2027's first quarter: a tenth and an eleventh file, CMS's 2027-Q1 practitioner MUE table and its January 2027
Alpha-Numeric HCPCS file, pinned by size and sha256 as fetched on 2026-12-27; every count of the files, here, in
ops/install.py and in the runbook, eleven; and the runbook says through which day they cover a date of service.

CMS's entries of the HCPCS Level II codes (docs/foundation/rulings/2026-12-27-cpt-studio-hcpcs-entries.md): the five
Alpha-Numeric HCPCS files a second time, under the kind cms-hcpcs-codes - the same pins, eleven files and sixteen
imports.

REPAIR-1 (the mandatory refutation, wf_cd610696-393): a stop names the files imported before it and the file it stopped
at, which may be imported too (StopTests, INST-5); a database with no migration applied - a fresh host - refuses before
anything, naming the order that works (FreshHostTests, INST-6); the runbook's source keys are the importer's
(RunbookTests, INST-7).

Run from cpt-studio/:  python3 -B -m unittest discover -s ops -p 'test_*.py' -v
"""
import ast
import hashlib
import json
import os
import re
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install  # noqa: E402
from test_install import TemporaryDirectoryTest, guard_host, release_host  # noqa: E402

REVISION = 'a' * 40
IMAGE = 'sha256:' + 'c' * 64

APP_ROOT = Path(__file__).resolve().parents[1]
IMPORTERS = APP_ROOT / 'studio' / 'reference' / 'importers.py'
FIELDS = {'kind', 'release', 'effective_start', 'effective_end', 'name', 'size', 'sha256', 'url'}
QUARTERS = (('2026-01-01', '2026-03-31'), ('2026-04-01', '2026-06-30'), ('2026-07-01', '2026-09-30'),
            ('2026-10-01', '2026-12-31'), ('2027-01-01', '2027-03-31'))
# the anesthesia build's S4: the kinds pinned for every quarter of QUARTERS, and the base units' kind, pinned once
QUARTERLY_KINDS = ('cms-mue-practitioner', 'cms-hcpcs-modifiers', 'cms-hcpcs-codes')
BASE_UNITS_KIND = 'cms-anesthesia-base-units'
# CMS's file as the build fetched it on 2026-12-18 (its receipt: build/s4/files-in/DOWNLOADS.txt)
BASE_UNITS_FILE = {'kind': BASE_UNITS_KIND, 'release': '2022', 'effective_start': '2022-01-01',
                   'effective_end': '2027-12-31', 'name': '2022-anesthesia-base-units-cpt-code.zip', 'size': 17156,
                   'sha256': '3fbb43abb6ef2f4ba7680995c94572d7cc69f503a1c123264565223b2e2502d1',
                   'url': 'https://www.cms.gov/files/zip/2022-anesthesia-base-units-cpt-code.zip'}
# CMS's two files of 2027's first quarter as fetched on 2026-12-27 (their receipts:
# /home/claude/cpt-year-2027-20261227/files/RECEIPTS.jsonl)
FIRST_QUARTER_OF_2027 = (
    {'kind': 'cms-mue-practitioner', 'release': '2027-Q1', 'effective_start': '2027-01-01',
     'effective_end': '2027-03-31', 'name': 'medicare-ncci-q1-2027-practitioner-services-mue-table.zip', 'size': 409866,
     'sha256': 'dae4b7a1c31c9932bfb49f60fffdd8f823f65735b8b92f4561aad5e68476fcc9',
     'url': 'https://www.cms.gov/files/zip/medicare-ncci-q1-2027-practitioner-services-mue-table.zip'},
    {'kind': 'cms-hcpcs-modifiers', 'release': 'January-2027', 'effective_start': '2027-01-01',
     'effective_end': '2027-03-31', 'name': 'january-2027-alpha-numeric-hcpcs-file.zip', 'size': 2579021,
     'sha256': '3431c598c98c8a0821c15e1eb558f4db5dc6adbb9a4382e7a5d1e389bf2106dd',
     'url': 'https://www.cms.gov/files/zip/january-2027-alpha-numeric-hcpcs-file.zip'})


def named(pinned) -> str:
    """A pinned import as every stop of the phase names it: its kind, then its file - which two kinds may share."""
    return f"{pinned['kind']} {pinned['name']}"


def importer_window() -> tuple:
    """studio/reference/importers.py's BASE_UNITS_WINDOW, (start, end) as ISO dates, read with ast: its value is
    written as two date(year, month, day) calls."""
    for node in ast.parse(IMPORTERS.read_text(encoding='utf-8')).body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == 'BASE_UNITS_WINDOW'):
            return tuple(date(*(ast.literal_eval(arg) for arg in call.args)).isoformat() for call in node.value.elts)
    raise AssertionError('studio/reference/importers.py assigns no BASE_UNITS_WINDOW')


def importer_literals(*names) -> dict:
    """The string literals ``names`` are assigned at module level in studio/reference/importers.py (read with ast)."""
    found = {}
    for node in ast.parse(IMPORTERS.read_text(encoding='utf-8')).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id in names and isinstance(node.value, ast.Constant):
                found[node.targets[0].id] = node.value.value
            elif node.targets[0].id == 'RELEASE' and 'RELEASE' in names:
                found['RELEASE'] = ast.literal_eval(node.value.args[0])
    return found


class CmsFactsFilesTests(unittest.TestCase):
    def test_every_entry_has_its_pins_and_nothing_else(self):
        for pinned in install.CMS_FACTS_FILES:
            with self.subTest(name=pinned.get('name')):
                self.assertEqual(set(pinned), FIELDS)
                self.assertRegex(pinned['sha256'], '^[0-9a-f]{64}$')
                self.assertIsInstance(pinned['size'], int)
                self.assertGreater(pinned['size'], 0)
                self.assertEqual(pinned['url'], f'https://www.cms.gov/files/zip/{pinned["name"]}')
                self.assertTrue(pinned['name'].endswith('.zip'))
        for field in ('name', 'sha256'):  # each once in its kind: a HCPCS file stands in two
            with self.subTest(field=field):
                pairs = {(pinned['kind'], pinned[field]) for pinned in install.CMS_FACTS_FILES}
                self.assertEqual(len(pairs), len(install.CMS_FACTS_FILES))
                self.assertEqual(len({value for _, value in pairs}), 11)

    def test_each_kind_has_every_quarter_to_2027_s_first_and_no_window_overlaps_another_of_its_kind(self):
        kinds = {}
        for pinned in install.CMS_FACTS_FILES:
            kinds.setdefault(pinned['kind'], []).append((pinned['effective_start'], pinned['effective_end']))
        # the anesthesia build's S4: the quarterly kinds and the base units' kind; sixteen imports in all, since the
        # five HCPCS files are read for their codes too
        self.assertEqual(set(kinds), {*QUARTERLY_KINDS, BASE_UNITS_KIND})
        self.assertEqual(len(install.CMS_FACTS_FILES), 16)
        for kind in QUARTERLY_KINDS:
            windows = kinds[kind]
            with self.subTest(kind=kind):
                self.assertEqual(sorted(windows), list(QUARTERS))
                for (_, end), (start, _) in zip(sorted(windows), sorted(windows)[1:]):
                    self.assertEqual(date.fromisoformat(end) + timedelta(days=1), date.fromisoformat(start))
        # the base units: one file, its one window the one CMS states for it - the importer's own, which no import
        # can widen - so no window of its kind overlaps another
        self.assertEqual(kinds[BASE_UNITS_KIND], [importer_window()])
        self.assertEqual(importer_window(), ('2022-01-01', '2027-12-31'))

    def test_the_ninth_is_cms_s_anesthesia_base_units_as_the_build_fetched_them(self):
        # pinned by size and sha256 as fetched on 2026-12-18 (the receipt), ninth: the eight before it keep their order
        self.assertEqual(install.CMS_FACTS_FILES[8], BASE_UNITS_FILE)
        self.assertEqual([pinned['kind'] for pinned in install.CMS_FACTS_FILES[:8]],
                         [QUARTERLY_KINDS[0]] * 4 + [QUARTERLY_KINDS[1]] * 4)

    def test_the_tenth_and_the_eleventh_are_2027_s_first_quarter_as_fetched(self):
        # after the nine, which keep their order: a site that holds those is answered "already loaded" for each, and
        # then given these two
        self.assertEqual(install.CMS_FACTS_FILES[9:11], FIRST_QUARTER_OF_2027)

    def test_the_last_five_are_the_hcpcs_files_again_under_the_codes_kind(self):
        modifiers = [pinned for pinned in install.CMS_FACTS_FILES if pinned['kind'] == 'cms-hcpcs-modifiers']
        self.assertEqual(install.CMS_FACTS_FILES[11:],
                         tuple({**pinned, 'kind': 'cms-hcpcs-codes'} for pinned in modifiers))
        self.assertEqual([pinned['release'] for pinned in install.CMS_FACTS_FILES[11:]],
                         ['January-2026', 'April-2026', 'July-2026', 'October-2026', 'January-2027'])

    def test_the_q4_mue_table_is_reference_files_own(self):
        q4 = [pinned for pinned in install.CMS_FACTS_FILES
              if pinned['kind'] == 'cms-mue-practitioner' and pinned['release'] == '2026-Q4']
        self.assertEqual(len(q4), 1)
        reference = install.REFERENCE_FILES['cms-mue-practitioner']
        for field in ('name', 'size', 'sha256', 'release', 'effective_start', 'effective_end', 'url'):
            with self.subTest(field=field):
                self.assertEqual(q4[0][field], reference[field])

    def test_the_kinds_and_releases_are_ones_the_importer_takes_and_no_ptp_file_is_pinned(self):
        literals = importer_literals('PTP', 'HCPCS_MODIFIERS', 'HCPCS_CODES', 'ANESTHESIA_BASE_UNITS', 'RELEASE')
        self.assertEqual(literals['PTP'], 'cms-ptp-practitioner')
        self.assertEqual(literals['HCPCS_MODIFIERS'], 'cms-hcpcs-modifiers')
        self.assertEqual(literals['ANESTHESIA_BASE_UNITS'], BASE_UNITS_KIND)  # the anesthesia build's S4
        release = re.compile(literals['RELEASE'])
        for pinned in install.CMS_FACTS_FILES:
            with self.subTest(name=pinned['name']):
                self.assertIn(pinned['kind'], ('cms-mue-practitioner', literals['HCPCS_MODIFIERS'],
                                               literals['HCPCS_CODES'], literals['ANESTHESIA_BASE_UNITS']))
                self.assertTrue(release.fullmatch(pinned['release']), pinned['release'])
                self.assertNotIn('ptp', pinned['name'])

    def test_the_command_carries_every_pin(self):
        for pinned in install.CMS_FACTS_FILES:
            with self.subTest(name=pinned['name']):
                command = install.cms_facts_command(pinned, '/var/lib/cpt-studio/reference/x.zip',
                                                    '2026-12-01T06:02:42Z')
                self.assertEqual(command[:2], ['manage', 'import_reference'])
                values = dict(zip(command[2::2], command[3::2]))
                self.assertEqual(values, {
                    '--kind': pinned['kind'], '--zip': '/var/lib/cpt-studio/reference/x.zip',
                    '--expected-sha256': pinned['sha256'], '--release': pinned['release'], '--url': pinned['url'],
                    '--effective-start': pinned['effective_start'], '--effective-end': pinned['effective_end'],
                    '--retrieved-at': '2026-12-01T06:02:42Z'})


def setUpModule():
    guard_host()


def tearDownModule():
    release_host()


class SwitchTests(unittest.TestCase):
    """D-R41-5: the facts on at install, written wherever release 3's four settings are."""

    def test_the_installer_turns_the_facts_on_as_the_fifth_feature_setting(self):
        self.assertEqual(install.CMS_FACTS, 'checker')
        self.assertEqual(install.FEATURE_SETTINGS_ENV['cms_facts'], 'CPT_STUDIO_CMS_FACTS')
        self.assertEqual(install.feature_settings_env()['CPT_STUDIO_CMS_FACTS'], 'checker')
        # the fifth of six since the merge of 2026-12-04 (D572's SPECIALTY_CHECK is the sixth), of seven since release
        # 4.7's QUOTE_CHECK
        self.assertEqual(list(install.FEATURE_SETTINGS_ENV).index('cms_facts'), 4)
        self.assertEqual(len(install.FEATURE_SETTINGS_ENV), 7)

    def test_every_container_runtime_env_writes_is_given_it_once(self):
        for kwargs in ({}, {'coding': 'live'}, {'billing': 'enforce'}):
            with self.subTest(kwargs=kwargs):
                flags = install.runtime_env('disabled', 'none', **kwargs)
                given = [flags[index + 1] for index, flag in enumerate(flags) if flag == '-e']
                self.assertEqual([item for item in given if item.startswith('CPT_STUDIO_CMS_FACTS=')],
                                 ['CPT_STUDIO_CMS_FACTS=checker'])

    def test_the_settings_accept_the_value_and_read_the_name(self):
        # cptstudio/settings.py, read as source (no Django here): its CMS_FACTS_MODES holds the value, and it reads the
        # variable by the name the installer writes
        source = (APP_ROOT / 'cptstudio' / 'settings.py').read_text(encoding='utf-8')
        self.assertIn("CMS_FACTS_MODES = frozenset({'off', 'checker'})", source)
        self.assertIn("CMS_FACTS = _env('CMS_FACTS', 'off')", source)  # _env prefixes CPT_STUDIO_


def fake_pins(folder, count=3):
    """``count`` synthetic files in ``folder`` (each in a folder of its own, as the downloads keep them), their pins in
    CMS_FACTS_FILES' shape, and the receipts file: (pins, receipts lines)."""
    pins, lines = [], []
    for number in range(count):
        kind = 'cms-mue-practitioner' if number % 2 == 0 else 'cms-hcpcs-modifiers'
        name = f'synthetic-{number}.zip'
        data = f'synthetic CMS file {number}'.encode()
        (folder / f'part-{number}').mkdir()
        (folder / f'part-{number}' / name).write_bytes(data)
        pinned = {'kind': kind, 'release': f'2026-Q{number + 1}', 'effective_start': f'2026-0{number + 1}-01',
                  'effective_end': f'2026-0{number + 1}-28', 'name': name, 'size': len(data),
                  'sha256': hashlib.sha256(data).hexdigest(), 'url': f'https://www.cms.gov/files/zip/{name}'}
        pins.append(pinned)
        lines.append({'name': name, 'url': pinned['url'], 'final_url': pinned['url'], 'size': pinned['size'],
                      'sha256': pinned['sha256'], 'retrieved_at': f'2026-12-01T06:02:4{number}Z'})
    (folder / install.CMS_FACTS_RECEIPTS).write_text(''.join(json.dumps(line) + '\n' for line in lines))
    return pins, lines


def answered(pinned, already=False):
    if already:
        text = f"{pinned['kind']}-x is already loaded from this file (sha256 {pinned['sha256']}); nothing changed.\n"
    else:
        text = (f"Loaded {pinned['kind']}-x: 9 rows from CMS, effective {pinned['effective_start']} to "
                f"{pinned['effective_end']}, sha256 {pinned['sha256']}.\n")
    return SimpleNamespace(returncode=0, stdout=text.encode(), stderr=b'')


class PhaseCase(TemporaryDirectoryTest):
    """The cms-facts phase run with its host calls replaced by recorders: setUp's synthetic files and receipts."""

    def setUp(self):
        super().setUp()
        self.folder = self.tmp / 'downloads'
        self.folder.mkdir()
        self.pins, self.lines = fake_pins(self.folder)

    def ctx(self, folder=None):
        args = SimpleNamespace(phase='cms-facts', revision=REVISION, receipts=str(self.tmp),
                               cms_facts_dir=str(folder or self.folder))
        return install.Context(args, self.tmp)

    SHOWN = SimpleNamespace(returncode=0, stdout=b'studio\n [X] 0001_initial\n [X] 0002_integration_fields\n',
                            stderr=b'')

    def run_phase(self, answers=None, folder=None, shown=None, helper_effect=None):
        calls = {'helper': [], 'oneshot': [], 'shown': []}

        def helper(params, mounts=()):
            calls['helper'].append((params, list(mounts)))
            if helper_effect is not None:
                return helper_effect(len(calls['helper']))
            return {'copied': True}

        def oneshot(image_id, command, env, mounts=(), timeout=600):
            if command == ['manage', 'showmigrations', 'studio']:  # the database's check (INST-6), apart
                calls['shown'].append(command)
                return shown or self.SHOWN
            calls['oneshot'].append(command)
            asked = [command[command.index(name) + 1] for name in ('--kind', '--expected-sha256')]
            pinned = next(item for item in self.pins if [item['kind'], item['sha256']] == asked)
            answer = (answers or {}).get(named(pinned))
            if isinstance(answer, BaseException):
                raise answer
            return answer or answered(pinned)
        with mock.patch.object(install, 'CMS_FACTS_FILES', tuple(self.pins)), \
                mock.patch.object(install, 'installed_image', return_value=IMAGE), \
                mock.patch.object(install, 'require_db'), \
                mock.patch.object(install, 'read_protected_env', return_value=b''), \
                mock.patch.object(install, 'files_volume_helper', side_effect=helper), \
                mock.patch.object(install, 'oneshot', side_effect=oneshot):
            try:
                return install.phase_cms_facts(self.ctx(folder)), None, calls
            except install.InstallError as error:
                return None, error, calls

    def refused_before_anything(self, folder=None, shown=None):
        details, error, calls = self.run_phase(folder=folder, shown=shown)
        self.assertIsNotNone(error)
        self.assertEqual((calls['helper'], calls['oneshot']), ([], []))  # nothing copied or imported
        return str(error)


class PhaseTests(PhaseCase):
    """The cms-facts phase: every file checked before anything runs; then copied and imported in the pinned order."""

    def test_each_file_is_copied_then_imported_with_every_pin_in_the_pinned_order(self):
        details, error, calls = self.run_phase()
        self.assertIsNone(error)
        self.assertEqual([params['sha256'] for params, _ in calls['helper']], [p['sha256'] for p in self.pins])
        for (params, mounts), pinned in zip(calls['helper'], self.pins):
            self.assertIn(f"src={self.folder / ('part-' + str(self.pins.index(pinned))) / pinned['name']},"
                          f"dst=/in/source.zip,readonly", mounts[0])
        for command, pinned, line in zip(calls['oneshot'], self.pins, self.lines):
            self.assertEqual(command, install.cms_facts_command(
                pinned, f"{install.STATE_DIR}/reference/{pinned['sha256']}.zip", line['retrieved_at']))
        self.assertEqual([item['name'] for item in details['files']], [p['name'] for p in self.pins])
        self.assertEqual({item['answer'] for item in details['files']}, {'loaded'})
        self.assertEqual(details['cms_facts'], 'checker')

    def test_a_file_pinned_under_two_kinds_is_imported_for_each_from_its_one_copy_and_receipt(self):
        self.pins.append({**self.pins[1], 'kind': 'cms-hcpcs-codes'})
        details, error, calls = self.run_phase()
        self.assertIsNone(error)
        self.assertEqual([(item['kind'], item['name']) for item in details['files']],
                         [(pinned['kind'], pinned['name']) for pinned in self.pins])
        second, last = calls['oneshot'][1], calls['oneshot'][3]
        self.assertEqual([(one, other) for one, other in zip(second, last) if one != other],
                         [('cms-hcpcs-modifiers', 'cms-hcpcs-codes')])

    def test_a_file_already_loaded_is_answered_so_and_the_phase_goes_on(self):
        details, error, _ = self.run_phase({named(self.pins[1]): answered(self.pins[1], already=True)})
        self.assertIsNone(error)
        self.assertEqual([item['answer'] for item in details['files']], ['loaded', 'already loaded', 'loaded'])

    def test_a_file_that_is_not_the_pinned_one_refuses_before_anything(self):
        (self.folder / 'part-2' / self.pins[2]['name']).write_bytes(b'another file')
        self.assertIn('not the pinned one', self.refused_before_anything())

    def test_a_missing_file_or_one_found_twice_refuses_before_anything(self):
        (self.folder / 'part-0' / self.pins[0]['name']).rename(self.folder / 'elsewhere.zip')
        self.assertIn('found 0 times', self.refused_before_anything())
        (self.folder / 'elsewhere.zip').rename(self.folder / 'part-0' / self.pins[0]['name'])
        (self.folder / self.pins[0]['name']).write_bytes((self.folder / 'part-0' / self.pins[0]['name']).read_bytes())
        self.assertIn('found 2 times', self.refused_before_anything())

    def test_a_link_refuses_before_anything(self):
        target = self.folder / 'part-1' / self.pins[1]['name']
        moved = self.tmp / 'moved.zip'
        target.rename(moved)
        os.symlink(moved, target)
        self.assertIn('not a regular file', self.refused_before_anything())

    def test_a_receipt_that_differs_or_is_missing_refuses_before_anything(self):
        receipts = self.folder / install.CMS_FACTS_RECEIPTS
        for change, words in ((lambda line: {**line, 'sha256': '0' * 64}, 'not the pinned file'),
                              (lambda line: {**line, 'final_url': 'https://example.org/x.zip'}, 'not the pinned file'),
                              (lambda line: {**line, 'retrieved_at': '2999-01-01T00:00:00Z'}, 'in the future'),
                              (lambda line: {**line, 'retrieved_at': '2026-12-01T06:02:40'}, 'no UTC offset'),
                              (lambda line: None, 'names it 0 times')):
            lines = [change(line) if index == 1 else line for index, line in enumerate(self.lines)]
            receipts.write_text(''.join(json.dumps(line) + '\n' for line in lines if line is not None))
            with self.subTest(words=words):
                self.assertIn(words, self.refused_before_anything())

    def test_a_folder_that_is_not_an_absolute_directory_refuses_before_anything(self):
        self.assertIn('absolute path to a directory', self.refused_before_anything(folder='relative/downloads'))
        self.assertIn('absolute path to a directory', self.refused_before_anything(folder=str(self.tmp / 'missing')))

    def test_an_import_that_fails_stops_and_names_what_was_imported_before_it(self):
        failed = SimpleNamespace(returncode=1, stdout=b'', stderr=b'CommandError: synthetic')
        details, error, calls = self.run_phase({named(self.pins[1]): failed})
        self.assertIsNone(details)
        self.assertIn(f'import_reference {named(self.pins[1])} failed (exit 1)', str(error))
        self.assertIn(f'Imported before it: {named(self.pins[0])};', str(error))
        self.assertEqual(len(calls['oneshot']), 2)  # the third never run

    def test_an_answer_for_another_file_or_window_stops_the_phase(self):
        wrong_sha = answered({**self.pins[0], 'sha256': 'f' * 64})
        wrong_window = answered({**self.pins[0], 'effective_end': '2026-12-31'})
        for answer, words in ((wrong_sha, 'another sha256'), (wrong_window, 'window is not the pinned one'),
                              (SimpleNamespace(returncode=0, stdout=b'nothing', stderr=b''), 'no answer')):
            with self.subTest(words=words):
                details, error, _ = self.run_phase({named(self.pins[0]): answer})
                self.assertIsNone(details)
                self.assertIn(words, str(error))


class StopTests(PhaseCase):
    """INST-5: every stop from the first copy on names the files imported before it and the file it stopped at - which
    may be imported too, if the stop came after its import began - in its message and its details, each after its
    kind."""

    def test_a_helper_refusal_names_what_was_imported_before_it(self):
        refused = install.InstallError('Root helper refused: an existing reference copy differs from its name',
                                       details={'error': 'an existing reference copy differs from its name'})

        def effect(number):
            if number == 3:
                raise refused
            return {'copied': True}
        details, error, calls = self.run_phase(helper_effect=effect)
        self.assertIsNone(details)
        message = str(error)
        self.assertIn(f"{named(self.pins[2])}'s copy into the files volume stopped the phase", message)
        self.assertIn(f'Imported before it: {named(self.pins[0])}, {named(self.pins[1])};', message)
        self.assertEqual(error.details['imported'], [named(self.pins[0]), named(self.pins[1])])
        self.assertEqual(error.details['stopped_by'], {'error': 'an existing reference copy differs from its name'})
        self.assertEqual(len(calls['oneshot']), 2)

    def test_a_one_shot_that_timed_out_says_its_file_may_be_imported(self):
        timed_out = install.InstallError('docker run cpt-studio-oneshot-0 did not finish within 600 s.')
        details, error, _ = self.run_phase({named(self.pins[2]): timed_out})
        self.assertIsNone(details)
        message = str(error)
        self.assertIn(f'import_reference {named(self.pins[2])} stopped the phase', message)
        self.assertIn(f'Imported before it: {named(self.pins[0])}, {named(self.pins[1])};', message)
        self.assertIn('may be imported too', message)
        self.assertEqual(error.details['stopped_at'], f'import_reference {named(self.pins[2])}')

    def test_the_phase_s_own_stop_names_its_step_in_its_details_as_the_runbook_says(self):
        # round 2's R2-INST-3: every stop's details carry 'imported' and 'stopped_at'; the phase's own add 'failed'
        failed = SimpleNamespace(returncode=1, stdout=b'', stderr=b'CommandError: synthetic')
        for answer in (failed, answered({**self.pins[2], 'sha256': 'f' * 64})):
            with self.subTest(answer=answer.returncode):
                details, error, _ = self.run_phase({named(self.pins[2]): answer})
                self.assertEqual(error.details, {'imported': [named(self.pins[0]), named(self.pins[1])],
                                                 'stopped_at': f'import_reference {named(self.pins[2])}',
                                                 'failed': named(self.pins[2])})
        text = (APP_ROOT / 'ops' / 'INSTALL.md').read_text(encoding='utf-8')
        self.assertIn("receipt's details the files imported before it (`imported`) and the step it stopped at "
                      '(`stopped_at`', ' '.join(text.split()))
        self.assertIn('every one but an interrupt names them in its message too', ' '.join(text.split()))

    def test_an_interrupt_carries_what_was_imported_in_its_details(self):
        with self.assertRaises(install.Interrupted) as caught:
            self.run_phase({named(self.pins[1]): install.Interrupted('SIGTERM')})
        self.assertEqual(caught.exception.details, {'imported': [named(self.pins[0])],
                                                    'stopped_at': f'import_reference {named(self.pins[1])}'})

    def test_a_file_imported_for_one_of_its_two_kinds_is_never_named_as_the_one_that_failed(self):
        # one zip is imported as modifiers and as codes: named by its file alone, it stood both among those imported
        # and as the one the phase stopped at
        self.pins.append({**self.pins[1], 'kind': 'cms-hcpcs-codes'})
        failed = SimpleNamespace(returncode=1, stdout=b'', stderr=b'CommandError: synthetic')
        _, error, _ = self.run_phase({named(self.pins[3]): failed})
        imported = [named(pinned) for pinned in self.pins[:3]]
        self.assertEqual(error.details, {'imported': imported, 'failed': named(self.pins[3]),
                                         'stopped_at': f'import_reference {named(self.pins[3])}'})
        self.assertNotIn(error.details['failed'], error.details['imported'])
        self.assertIn(f'import_reference {named(self.pins[3])} failed (exit 1)', str(error))
        self.assertIn(f'Imported before it: {", ".join(imported)};', str(error))


class FreshHostTests(PhaseCase):
    """INST-6: on a database that has not applied the migration making the reference tables - a fresh host before
    app - the phase refuses before anything is copied or imported, naming the order that works (app first)."""

    def test_an_empty_database_refuses_before_anything_naming_app_first(self):
        empty = SimpleNamespace(returncode=0, stdout=b'studio\n [ ] 0001_initial\n [ ] 0002_integration_fields\n',
                                stderr=b'')
        message = self.refused_before_anything(shown=empty)
        self.assertIn('has not applied 0001_initial', message)
        self.assertIn('run --phase app first', message)

    def test_a_database_check_that_fails_or_shows_nothing_refuses_before_anything(self):
        for shown, words in ((SimpleNamespace(returncode=1, stdout=b'', stderr=b'OperationalError'), 'exited 1'),
                             (SimpleNamespace(returncode=0, stdout=b'studio\n (no migrations)\n', stderr=b''),
                              'does not show 0001_initial')):
            with self.subTest(words=words):
                self.assertIn(words, self.refused_before_anything(shown=shown))

    def test_a_served_site_s_database_goes_on_whatever_later_migration_it_lacks(self):
        # a revision adding a migration after the served one: never refused for it before app (no migrate --check)
        behind = SimpleNamespace(returncode=0, stdout=b'studio\n [X] 0001_initial\n [ ] 0030_new\n', stderr=b'')
        details, error, calls = self.run_phase(shown=behind)
        self.assertIsNone(error)
        self.assertEqual(len(calls['oneshot']), len(self.pins))


class ArgumentTests(unittest.TestCase):
    def refused(self, argv):
        """parse_args refuses ``argv`` (argument_problem's message, by argparse's exit 2): the message."""
        with mock.patch('sys.stderr') as stderr, self.assertRaises(SystemExit) as caught:
            install.parse_args(argv)
        self.assertEqual(caught.exception.code, 2)
        return ''.join(str(call.args[0]) for call in stderr.write.call_args_list)

    def test_the_folder_belongs_to_the_cms_facts_phase_alone_which_needs_it(self):
        self.assertIn('cms-facts', install.PHASES)
        self.assertEqual(install.PHASE_ARGUMENTS['cms_facts_dir'], {'cms-facts'})
        base = ['--revision', REVISION, '--receipts', '/x']
        self.assertIn('--phase cms-facts needs --cms-facts-dir.', self.refused(['--phase', 'cms-facts', *base]))
        args = install.parse_args(['--phase', 'cms-facts', *base, '--cms-facts-dir', '/abs/downloads'])
        self.assertEqual((args.phase, args.cms_facts_dir), ('cms-facts', '/abs/downloads'))
        self.assertIn('--cms-facts-dir is not used by --phase reference.',
                      self.refused(['--phase', 'reference', *base, '--cms-facts-dir', '/abs/downloads']))


class RunbookTests(unittest.TestCase):
    def test_the_phases_table_has_one_cms_facts_row_before_app(self):
        text = (APP_ROOT / 'ops' / 'INSTALL.md').read_text(encoding='utf-8')
        start = text.index('## Phases, in order')
        rows = [line for line in text[start:text.index('\n## ', start + 1)].splitlines() if line.startswith('| ')]
        phases = [row.split('|')[2].strip() for row in rows]
        self.assertEqual(phases.count('`cms-facts`'), 1, phases)
        self.assertLess(phases.index('`cms-facts`'), phases.index('`app`'))
        self.assertIn('`--cms-facts-dir <abs>`', rows[phases.index('`cms-facts`')])

    def test_the_feature_settings_procedure_counts_every_setting_the_installer_writes(self):
        # round 2's R2-INST-4: the installer writes FEATURE_SETTINGS_ENV's keys (five since D-R41-5, six since D572's
        # SPECIALTY_CHECK, seven since release 4.7's QUOTE_CHECK); the procedure a settings change is declared and
        # post-checked by counts them all, so none passes unnoticed
        words = {3: 'three', 4: 'four', 5: 'five', 6: 'six', 7: 'seven'}
        count = len(install.FEATURE_SETTINGS_ENV)
        self.assertEqual(count, 7)
        text = (APP_ROOT / 'ops' / 'INSTALL.md').read_text(encoding='utf-8')
        start = text.index("## Release 3's features: on, off, and a specialty added")
        section = ' '.join(text[start:text.index('\n## ', start + 1)].split())
        every, others = words[count], words[count - 1]
        for phrase in (f'records the {every} as `features`', f'same {every} names from the running web and worker',
                       f'the other {others} as they were', f'post-check reads the {every} from the running containers',
                       f'the {every} as it gives every container', f'records the {every} it gave the earlier pair'):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, section)
        for stale in ('records the four', 'same four names', 'the other three as they were', 'reads the four',
                      'the four as it gives', 'records the four it gave'):
            with self.subTest(stale=stale):
                self.assertNotIn(stale, section)

    def test_the_sources_keys_the_runbook_names_are_the_importer_s(self):
        # INST-7: the keys a declaration and a post-check are written from are the importer's own (source_key, read
        # from studio/reference/importers.py with ast and run on its own regular expression; no Django here)
        tree = ast.parse(IMPORTERS.read_text(encoding='utf-8'))
        function = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'source_key')
        namespace = {'re': re, 'RELEASE': re.compile(importer_literals('RELEASE')['RELEASE']),
                     'ReferenceImportError': ValueError}
        exec(compile(ast.Module(body=[function], type_ignores=[]), str(IMPORTERS), 'exec'), namespace)
        keys = [namespace['source_key'](pinned['kind'], pinned['release']) for pinned in install.CMS_FACTS_FILES]
        by_kind = {}
        for pinned, key in zip(install.CMS_FACTS_FILES, keys):
            by_kind.setdefault(pinned['kind'], []).append(key)
        text = (APP_ROOT / 'ops' / 'INSTALL.md').read_text(encoding='utf-8')
        # the anesthesia build's S4: the ninth's key named after the quarterly kinds' ranges
        named = re.search(r'\(keys\s+(`[^)]+?)\s+and\s+`([a-z0-9-]+)`', text)
        self.assertIsNotNone(named)
        ranges = re.findall(r'`([a-z0-9-]+)`\s+to\s+`-([a-z0-9]+)`', named[1])
        self.assertEqual([(first, f'{kind}-{last}') for (first, last), kind in zip(ranges, QUARTERLY_KINDS)],
                         [(by_kind[kind][0], by_kind[kind][-1]) for kind in QUARTERLY_KINDS])
        self.assertEqual([named[2]], by_kind[BASE_UNITS_KIND])
        self.assertEqual(named[2], 'cms-anesthesia-base-units-2022')

    def test_every_count_says_eleven_files_and_sixteen_imports(self):
        # wherever they are counted - the runbook's phase row and section, the installer's comments, its argument's help
        # and the phase's docstring - eleven files since 2027's first quarter and sixteen imports of them since the
        # HCPCS files are read for their codes too, and nowhere the eight of release 4.1 or the nine of the anesthesia
        # build's S4
        self.assertEqual((len({pinned['sha256'] for pinned in install.CMS_FACTS_FILES}), len(install.CMS_FACTS_FILES)),
                         (11, 16))
        text = ' '.join((APP_ROOT / 'ops' / 'INSTALL.md').read_text(encoding='utf-8').split())
        source = ' '.join((APP_ROOT / 'ops' / 'install.py').read_text(encoding='utf-8').split())
        for phrase in ('the folder of the eleven files the sixteen entries of `CMS_FACTS_FILES` pin',
                       'makes sixteen imports of eleven files', 'holding the eleven files under their pinned names',
                       'the sixteen sources installed'):
            with self.subTest(runbook=phrase):
                self.assertIn(phrase, text)
        for phrase in ('imports the eleven pinned files (CMS_FACTS_FILES: sixteen imports)',
                       'the folder of the eleven pinned CMS facts files', 'holding the eleven pinned CMS',
                       'holds the eleven files and the',
                       'the eleven pinned CMS facts files imported, each under every kind CMS_FACTS_FILES gives it '
                       '(sixteen imports)'):
            with self.subTest(installer=phrase):
                self.assertIn(phrase, source)
        for stale in [f'{count} {of}' for count in ('eight', 'nine') for of in ('pinned', 'files', 'sources', 'CMS')]:
            with self.subTest(stale=stale):
                self.assertNotIn(stale, text)
                self.assertNotIn(stale, source)

    def test_the_runbook_says_through_which_day_the_pinned_files_cover_a_date_of_service(self):
        text = (APP_ROOT / 'ops' / 'INSTALL.md').read_text(encoding='utf-8')
        start = text.index('**What covers dates of service from 2027-01-01.**')
        said = ' '.join(text[start:text.index('\n\n', start)].split())
        ends = {max(pinned['effective_end'] for pinned in install.CMS_FACTS_FILES if pinned['kind'] == kind)
                for kind in QUARTERLY_KINDS}
        self.assertEqual(len(ends), 1, 'the quarterly kinds end on different days')
        last = ends.pop()
        lapse = (date.fromisoformat(last) + timedelta(days=1)).isoformat()
        for phrase in (f'Through {last}, ', f'through {importer_window()[1]}, CMS\'s anesthesia base units',
                       f'On {lapse} the two',
                       # ruling HE-4: what a day after the newest file is told, in the words the round is sent
                       'for which no newer file is installed here, so later changes are missing',
                       # and what the import cannot do: a file CMS put in another's place within its quarter
                       'at times after the quarter has begun', 'needs a change of the importer'):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, said)


if __name__ == '__main__':
    unittest.main()
