"""Offline tests of release 3's icd10cm phase (ops/install.py ICD10CM_FILES, ICD10CM_READ_BACK, icd10cm_arguments,
icd10cm_command, phase_icd10cm and its PHASES entry; RELEASE-3 R3-4, 9.4 rows 6 and 8; D-F-30; D-X-46 to D-X-49,
D-X-51), and of what ops/INSTALL.md says of it. No Docker, sudo, nginx, database or network: test_install's host guard
refuses each of them, and the phase's one-shots and its files-volume helper are fakes that record what they were asked.

Run from cpt-studio/:  python3 -B -m unittest discover -s ops -p 'test_*.py' -v

Every refusal is proven to refuse BEFORE it acts: the acting calls - the copy into the files volume, the import - are
recorded and asserted not to have happened. The archives here are synthetic (random bytes the pins are made for); the
pins' agreement with QuillMD's committed records (D-F-30) is read from docs/coding-reference-guide.md at the repository
root, and with the real archives only where CPT_STUDIO_ICD10CM_ARCHIVES names a folder that holds them (the real-archive
run on the host sets it; no host path is written here); each skips, saying why, where its source is not given - the
guide outside a checkout, the archives while that variable is unset.
"""
import ast
import hashlib
import io
import json
import os
import re
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install  # noqa: E402
from test_install import TemporaryDirectoryTest, guard_host, release_host  # noqa: E402


def setUpModule():
    guard_host()  # no test here reaches Docker, sudo, nginx or a live port (test_install)


def tearDownModule():
    release_host()


APP_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = APP_ROOT.parent
GUIDE = REPO_ROOT / 'docs' / 'coding-reference-guide.md'
COMMAND = APP_ROOT / 'studio' / 'management' / 'commands' / 'import_icd10cm.py'
FACTS = APP_ROOT / 'studio' / 'reference' / 'icd10cm.py'
MIGRATION = APP_ROOT / 'studio' / 'migrations' / '0022_r3_icd10cm.py'
REVISION = 'a' * 40
OTHER = 'b' * 40
IMAGE = 'sha256:' + 'c' * 64
RETRIEVED = '2026-11-26T03:48:00+00:00'
VERSIONS = ('FY2026-October', 'FY2026-April', 'FY2027')
READ_BACK_LINES = ['2025-09-30 none', '2025-10-01 FY2026-October', '2026-04-01 FY2026-April', '2026-10-01 FY2027',
                   '2027-10-01 none']
# what each stop of the phase after it starts importing says, word for word (refutation round 1, R-r1-phase-0)
PARTIAL_STOP = ("Until a rerun's read-back passes the lists may be partial, and a round coded with ICD-10 on meanwhile "
                'keeps the facts they gave: keep ICD10 off until then (ops/INSTALL.md, The ICD-10-CM lists).')
# the guide's statement each release's codes member is held to (D-F-30): its own year's. A release with no row here has
# no statement, and is a mismatch - never held to another year's hash (refutation round 1, R-r1-phase-3)
GUIDE_CODES_YEARS = {'FY2026-October': 'FY2026', 'FY2026-April': 'FY2026', 'FY2027': 'FY2027'}
WHY_0022 = ['DiagnosisRelease: a new table no older revision reads', 'DiagnosisCode: a new table no older revision reads']


def literal_constants(path, names) -> dict:
    """The literal values of module-level names assigned in ``path``, read with ast (nothing of Django imported)."""
    found = {}
    for node in ast.parse(Path(path).read_text(encoding='utf-8')).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            try:
                found[node.targets[0].id] = ast.literal_eval(node.value)
            except (ValueError, TypeError, SyntaxError):
                pass
    return {name: found[name] for name in names}


def declared_options(path) -> set:
    """Every option string a command module declares with add_argument (its first positional argument)."""
    options = set()
    for node in ast.walk(ast.parse(Path(path).read_text(encoding='utf-8'))):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == 'add_argument'
                and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)):
            options.add(node.args[0].value)
    return options


def guide_mismatches(table, text) -> list:
    """What of ``table`` (ICD10CM_FILES) disagrees with QuillMD's guide ``text`` (whitespace collapsed), where the guide
    states a value (D-F-30, D-X-47): each archive's sha256 beside its URL, and the codes members' hashes - FY2027's
    complete codes text, and the one hash both FY2026 releases' codes files share. A release the guide does not record
    (its URL unnamed, its year with no statement: GUIDE_CODES_YEARS) is a mismatch, as D-F-3's parity asks."""
    pairs = dict(re.findall(r'\]\((https://[^)\s]+)\),\s*SHA-256\s*`([0-9a-f]{64})`', text))
    found = []
    for version, pinned in table.items():
        if pairs.get(pinned['url']) != pinned['sha256']:
            found.append(f'{version} archive')
    stated = {'FY2027': re.search(r'complete codes text is\s*`([0-9a-f]{64})`', text),
              'FY2026': re.search(r'Both historical complete code files have SHA-256\s*`([0-9a-f]{64})`', text)}
    for version, pinned in table.items():
        match = stated.get(GUIDE_CODES_YEARS.get(version))
        if match is None or match.group(1) != pinned['codes_sha256']:
            found.append(f'{version} codes member')
    return found


# --- the pins ---------------------------------------------------------------------------------------------------------

class IcdPinsTests(unittest.TestCase):
    def test_three_releases_in_the_order_they_are_imported_with_the_spec_s_pins(self):
        self.assertEqual(tuple(install.ICD10CM_FILES), VERSIONS)
        starts = [install.ICD10CM_FILES[version]['effective_start'] for version in VERSIONS]
        self.assertEqual(starts, sorted(starts))  # a release before the one after it (its delta reads the earlier)
        official = re.compile(r'https://([a-z0-9-]+[.])*(cdc|cms)[.]gov/\S+[.]zip')
        for version, pinned in install.ICD10CM_FILES.items():
            with self.subTest(version=version):
                self.assertTrue(official.fullmatch(pinned['url']), pinned['url'])
                self.assertEqual(int(version[2:6]), pinned['fiscal_year'])
                year = pinned['fiscal_year']
                self.assertTrue(f'{year - 1}-10-01' <= pinned['effective_start'] <= f'{year}-09-30')
                for name in ('sha256', 'codes_sha256', 'order_sha256'):
                    self.assertRegex(pinned[name], r'^[0-9a-f]{64}$')
                self.assertNotEqual(pinned['codes_member'], pinned['order_member'])
        # R3-4's table: the rows, valid codes and headers of each, and of the three together (F5)
        self.assertEqual({version: (pinned['valid'], pinned['headers']) for version, pinned in install.ICD10CM_FILES.items()},
                         {'FY2026-October': (74719, 23467), 'FY2026-April': (74719, 23467), 'FY2027': (74879, 23524)})
        self.assertEqual(sum(p['valid'] + p['headers'] for p in install.ICD10CM_FILES.values()), 294775)
        self.assertEqual(sum(p['valid'] for p in install.ICD10CM_FILES.values()), 224317)
        # D-X-48: each release's own addenda counts; the first has none, no release before it being installed
        self.assertEqual({version: pinned['delta'] for version, pinned in install.ICD10CM_FILES.items()},
                         {'FY2026-October': None, 'FY2026-April': {'added': 0, 'removed': 0, 'revised': 0},
                          'FY2027': {'added': 190, 'removed': 30, 'revised': 4}})
        # D-X-47: both April members pinned, each equal to CDC's FY2026 member it is a byte-identical copy of
        october, april = install.ICD10CM_FILES['FY2026-October'], install.ICD10CM_FILES['FY2026-April']
        self.assertEqual((april['codes_sha256'], april['order_sha256']), (october['codes_sha256'], october['order_sha256']))
        self.assertEqual((april['codes_member'], april['order_member']),
                         ('Code Descriptions/icd10cm_codes_2026.txt', 'Code Descriptions/icd10cm_order_2026.txt'))

    def test_the_pins_equal_quillmds_committed_records_where_its_guide_states_them(self):
        """D-F-30 (as D-X-47 narrows it): the three archive hashes and the codes members' hashes. The order members'
        hashes and the FY2026 archive sizes have no QuillMD record; they rest on the design session's measurements."""
        if not GUIDE.is_file():
            self.skipTest('the repository root is not here (the image ships cpt-studio/ alone), so QuillMD\'s guide '
                          'cannot be read; D-F-30 is checked in a checkout')
        text = ' '.join(GUIDE.read_text(encoding='utf-8').split())
        self.assertEqual(guide_mismatches(install.ICD10CM_FILES, text), [])
        for row in ('| FY2026 October | 2025-10-01 through 2026-03-31 | 74,719 |',
                    '| FY2026 April | 2026-04-01 through 2026-09-30 | 74,719 |',
                    '| FY2027 October | 2026-10-01 through 2027-09-30 | 74,879 |'):
            with self.subTest(row=row):
                self.assertIn(row, text)  # the guide's windows and valid counts, which ICD10CM_READ_BACK follows
        # the check finds what it exists for: a mistyped archive hash, and a mistyped codes-member hash (scratch copies)
        for version, name in (('FY2026-April', 'sha256'), ('FY2027', 'codes_sha256')):
            typo = {key: dict(value) for key, value in install.ICD10CM_FILES.items()}
            typo[version][name] = typo[version][name][:-1] + ('0' if typo[version][name][-1] != '0' else '1')
            with self.subTest(planted=(version, name)):
                self.assertEqual(len(guide_mismatches(typo, text)), 1)
        # refutation round 1, R-r1-phase-3: a release the guide does not record is two mismatches - its archive, and
        # its codes member, which is never held to FY2026's statement (an FY2028 codes pin copied from FY2026's passed)
        later = {key: dict(value) for key, value in install.ICD10CM_FILES.items()}
        later['FY2028'] = {**later['FY2027'], 'fiscal_year': 2028, 'effective_start': '2027-10-01', 'sha256': 'f' * 64,
                           'url': 'https://ftp.cdc.gov/pub/Health_Statistics/NCHS/Publications/ICD10CM/2028/'
                                  'icd10cm-code-descriptions-2028.zip',
                           'codes_sha256': later['FY2026-October']['codes_sha256']}
        self.assertEqual(guide_mismatches(later, text), ['FY2028 archive', 'FY2028 codes member'])

    def test_the_pins_equal_the_real_archives_when_a_folder_of_them_is_named(self):
        """LISTS risk 12: a mistyped pin would otherwise fail only on the host, at the install. The folder is the one
        CPT_STUDIO_ICD10CM_ARCHIVES names, and only that: a committed test names no host's path. Unset, the test skips
        and says why; named, the folder must hold each archive once, directly or one folder down, or the test fails."""
        folder = os.environ.get('CPT_STUDIO_ICD10CM_ARCHIVES')
        if not folder:
            self.skipTest('CPT_STUDIO_ICD10CM_ARCHIVES is not set: no folder of the three real archives is named, so '
                          'their sizes and hashes are not read here (the real-archive run on the host sets it)')
        self.assertTrue(Path(folder).is_dir(), f'CPT_STUDIO_ICD10CM_ARCHIVES names no folder: {folder}')
        for version, pinned in install.ICD10CM_FILES.items():
            name = unquote(pinned['url'].rsplit('/', 1)[-1])
            found = sorted(Path(folder).glob(name)) + sorted(Path(folder).glob(f'*/{name}'))
            with self.subTest(version=version):
                self.assertEqual(len(found), 1, f'{name} under {folder}')
                data = found[0].read_bytes()
                self.assertEqual((len(data), hashlib.sha256(data).hexdigest()), (pinned['size'], pinned['sha256']))

    def test_the_read_back_is_quillmds_boundary_table(self):
        self.assertEqual(install.ICD10CM_READ_BACK, {'2025-09-30': None, '2025-10-01': 'FY2026-October',
                                                     '2026-04-01': 'FY2026-April', '2026-10-01': 'FY2027',
                                                     '2027-10-01': None})


# --- the installer and the importer agree ------------------------------------------------------------------------------

class IcdCommandContractTests(unittest.TestCase):
    def test_the_installer_reads_the_lines_the_command_writes_and_reads_back_its_dates(self):
        constants = literal_constants(COMMAND, ('ANSWER', 'READ_BACK', 'READ_BACK_DATES'))
        self.assertEqual((constants['ANSWER'], constants['READ_BACK']),
                         (install.ICD10CM_ANSWER, install.ICD10CM_READ_BACK_ANSWER))
        self.assertEqual(list(constants['READ_BACK_DATES']), list(install.ICD10CM_READ_BACK))  # D-X-49's five dates

    def test_every_option_the_phase_passes_is_one_the_command_declares(self):
        declared = declared_options(COMMAND)
        for version in VERSIONS:
            command = install.icd10cm_command(version, '/var/lib/cpt-studio/reference/x.zip', RETRIEVED)
            with self.subTest(version=version):
                self.assertEqual(command[:2], ['manage', 'import_icd10cm'])
                passed = {word for word in command[2:] if word.startswith('--')}
                self.assertEqual(passed - declared, set())
        self.assertLessEqual({'--read-back', '--date'}, declared)
        self.assertNotIn('--version', declared)  # Django's own option on every command: the release is --release

    def test_the_command_carries_every_pin_and_the_expected_delta(self):
        for version, pinned in install.ICD10CM_FILES.items():
            command = install.icd10cm_command(version, '/var/lib/cpt-studio/reference/x.zip', RETRIEVED)
            given = dict(zip(command[2::2], command[3::2])) if '--no-earlier-release' not in command else None
            with self.subTest(version=version):
                values = {'--zip': '/var/lib/cpt-studio/reference/x.zip', '--release': version,
                          '--fiscal-year': str(pinned['fiscal_year']), '--effective-start': pinned['effective_start'],
                          '--url': pinned['url'], '--archive-size': str(pinned['size']),
                          '--archive-sha256': pinned['sha256'], '--codes-member': pinned['codes_member'],
                          '--codes-sha256': pinned['codes_sha256'], '--order-member': pinned['order_member'],
                          '--order-sha256': pinned['order_sha256'], '--valid-count': str(pinned['valid']),
                          '--header-count': str(pinned['headers']), '--retrieved-at': RETRIEVED}
                for option, value in values.items():
                    self.assertEqual(command[command.index(option) + 1], value, option)
                if pinned['delta'] is None:
                    self.assertEqual(command[-1], '--no-earlier-release')
                    self.assertNotIn('--expected-delta', command)
                else:
                    delta = pinned['delta']
                    self.assertEqual(given['--expected-delta'], f"{delta['added']},{delta['removed']},{delta['revised']}")
        self.assertEqual(install.icd10cm_command('FY2027', '/p', RETRIEVED)[-2:], ['--expected-delta', '190,30,4'])
        self.assertEqual(install.icd10cm_command('FY2026-April', '/p', RETRIEVED)[-2:], ['--expected-delta', '0,0,0'])


# --- migration 0022 ----------------------------------------------------------------------------------------------------

class Icd10cmMigrationTests(unittest.TestCase):
    def test_0022_is_read_safe_by_the_installers_own_gate(self):
        source = MIGRATION.read_text(encoding='utf-8')
        self.assertEqual(install.migration_verdict(source), {'safe': True, 'why': WHY_0022})
        self.assertEqual(install.migration_safety(MIGRATION.parent)['0022_r3_icd10cm'], {'safe': True, 'why': WHY_0022})

    def test_0022_creates_its_two_tables_alone_after_0021_and_names_no_existing_table(self):
        source = MIGRATION.read_text(encoding='utf-8')
        tree = ast.parse(source)
        migration = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'Migration')
        assigned = {item.targets[0].id: item.value for item in migration.body if isinstance(item, ast.Assign)}
        self.assertEqual(ast.literal_eval(assigned['dependencies']), [('studio', '0021_r2_round_sweep')])
        self.assertEqual([install._call(element)[0] for element in assigned['operations'].elts],
                         ['CreateModel', 'CreateModel'])
        targets = [keyword.value.value for node in ast.walk(tree) if isinstance(node, ast.Call)
                   for keyword in node.keywords if keyword.arg == 'to']
        self.assertEqual(targets, ['studio.diagnosisrelease'])  # its one foreign key names a table it creates
        code = '\n'.join(line for line in source.splitlines() if not line.lstrip().startswith('#'))
        for word in ('RunSQL', 'RunPython', 'AddField', 'AlterField', 'AddIndex', 'AddConstraint', 'Concurrently'):
            with self.subTest(word=word):
                self.assertNotIn(word, code)


# --- the arguments -------------------------------------------------------------------------------------------------------

class IcdArgumentTests(unittest.TestCase):
    BASE = ['--revision', REVISION, '--receipts', '/tmp/receipts']

    def given(self, *, skip=(), **replaced):
        argv = []
        for version in VERSIONS:
            for option, value in ((f'--icd10cm-{version.lower()}-zip', f'/x/{version.lower()}.zip'),
                                  (f'--icd10cm-{version.lower()}-retrieved-at', RETRIEVED)):
                if option not in skip:
                    argv += [option, replaced.get(option, value)]
        return argv

    def parse(self, *extra):
        with mock.patch('sys.stderr', io.StringIO()):
            return install.parse_args([*self.BASE, *extra])

    def refused(self, *extra):
        with self.assertRaises(SystemExit) as caught, mock.patch('sys.stderr', io.StringIO()):
            install.parse_args([*self.BASE, *extra])
        self.assertEqual(caught.exception.code, 2)

    def test_the_phase_takes_each_archive_and_when_it_was_downloaded(self):
        args = self.parse('--phase', 'icd10cm', *self.given())
        self.assertEqual(args.phase, 'icd10cm')
        for version in VERSIONS:
            archive, retrieved = install.icd10cm_arguments(version)
            with self.subTest(version=version):
                self.assertEqual((getattr(args, archive), getattr(args, retrieved)),
                                 (f'/x/{version.lower()}.zip', RETRIEVED))

    def test_a_missing_archive_or_download_time_or_an_unusable_time_is_refused(self):
        for version in VERSIONS:
            for option in (f'--icd10cm-{version.lower()}-zip', f'--icd10cm-{version.lower()}-retrieved-at'):
                with self.subTest(missing=option):
                    self.refused('--phase', 'icd10cm', *self.given(skip=(option,)))
        option = '--icd10cm-fy2027-retrieved-at'
        for moment in ('2026-11-26T03:48:00', 'yesterday', '2999-01-01T00:00:00Z'):
            with self.subTest(moment=moment):
                self.refused('--phase', 'icd10cm', *self.given(**{option: moment}))

    def test_the_arguments_belong_to_the_icd10cm_phase_alone(self):
        for version in VERSIONS:
            for name in install.icd10cm_arguments(version):
                with self.subTest(name=name):
                    self.assertEqual(install.PHASE_ARGUMENTS[name], {'icd10cm'})
        self.refused('--phase', 'reference', '--pfs-zip', '/x/a.zip', '--mue-zip', '/x/b.zip', '--pfs-retrieved-at',
                     RETRIEVED, '--mue-retrieved-at', RETRIEVED, '--icd10cm-fy2027-zip', '/x/c.zip')
        self.refused('--phase', 'verify', '--icd10cm-fy2026-april-retrieved-at', RETRIEVED)
        self.assertIs(install.PHASES['icd10cm'], install.phase_icd10cm)


# --- the phase ------------------------------------------------------------------------------------------------------------

class SyntheticArchives:
    """Three files of random bytes in a test's folder, and an ICD10CM_FILES whose sizes and hashes are theirs (every
    other pin as the real table has it)."""

    def __init__(self, folder):
        self.paths, self.table = {}, {}
        for number, (version, pinned) in enumerate(install.ICD10CM_FILES.items(), start=1):
            data = os.urandom(1000 * number + 7)
            path = Path(folder) / f'{version.lower()}.zip'
            path.write_bytes(data)
            self.paths[version] = path
            self.table[version] = {**pinned, 'size': len(data), 'sha256': hashlib.sha256(data).hexdigest()}


class PhaseWorld:
    """The phase's surroundings, recorded: the one-shots it runs - migrate --check, each import, the read-back, each
    answered as the importer answers (or as a test sets) - and the copies into the files volume."""

    def __init__(self, table):
        self.table, self.calls, self.loaded = table, [], set()
        self.migrate_code, self.fail, self.answers = 0, {}, {}
        self.read_back, self.read_back_code = dict(install.ICD10CM_READ_BACK), 0

    def oneshot(self, image_id, command, env_bytes, **kwargs):
        command = list(command)
        self.calls.append(('oneshot', command, kwargs.get('mounts', ())))
        if command[:3] == ['manage', 'migrate', '--check']:
            return SimpleNamespace(returncode=self.migrate_code, stdout=b'', stderr=b'')
        if '--read-back' in command:
            body = ''.join(f'{day} {release or "none"}\n' for day, release in self.read_back.items())
            body += install.ICD10CM_READ_BACK_ANSWER + json.dumps(self.read_back) + '\n'
            return SimpleNamespace(returncode=self.read_back_code, stdout=body.encode(), stderr=b'')
        version = command[command.index('--release') + 1]
        if version in self.fail:
            return SimpleNamespace(returncode=self.fail[version], stdout=b'', stderr=b'CommandError: synthetic\n')
        pinned, again = self.table[version], version in self.loaded
        self.loaded.add(version)
        rows = pinned['valid'] + pinned['headers']
        delta = None if pinned['delta'] is None else {'against': 'the release before it', **pinned['delta'],
                                                      'removed_deleted': 0, 'removed_now_headers': 0,
                                                      'headers_now_valid': 0}
        answer = {'release': version, 'rows': rows, 'valid': pinned['valid'], 'headers': pinned['headers'],
                  'written': 0 if again else rows, 'already_loaded': again, 'checked': False,
                  'archive_sha256': pinned['sha256'], 'codes_sha256': pinned['codes_sha256'],
                  'order_sha256': pinned['order_sha256'], 'delta': delta, **self.answers.get(version, {})}
        out = f'{version}: the synthetic importer\'s sentence\n{install.ICD10CM_ANSWER}{json.dumps(answer)}\n'
        return SimpleNamespace(returncode=0, stdout=out.encode(), stderr=b'')

    def copy(self, params, extra_mounts=()):
        self.calls.append(('copy', dict(params), list(extra_mounts)))
        return {'copied': True}

    def acts(self) -> list:
        """The calls that act: each copy into the files volume and each import (never migrate --check, nor the
        read-back, which write nothing)."""
        return [call for call in self.calls if call[0] == 'copy'
                or (call[1][:2] == ['manage', 'import_icd10cm'] and '--read-back' not in call[1])]

    def patches(self):
        return mock.patch.multiple(install, ICD10CM_FILES=self.table, oneshot=self.oneshot,
                                   files_volume_helper=self.copy, installed_image=mock.Mock(return_value=IMAGE),
                                   require_db=mock.Mock(), read_protected_env=mock.Mock(return_value=b''))


class IcdPhaseTests(TemporaryDirectoryTest):
    def setUp(self):
        super().setUp()
        (self.tmp / 'archives').mkdir()
        self.archives = SyntheticArchives(self.tmp / 'archives')
        self.world = PhaseWorld(self.archives.table)

    def arguments(self, **replaced) -> dict:
        values = {}
        for version in VERSIONS:
            archive, retrieved = install.icd10cm_arguments(version)
            values[archive], values[retrieved] = str(self.archives.paths[version]), RETRIEVED
        values.update(replaced)
        return values

    def phase(self, **replaced):
        ctx = install.Context(SimpleNamespace(phase='icd10cm', revision=REVISION, **self.arguments(**replaced)), self.tmp)
        with self.world.patches():
            return install.phase_icd10cm(ctx)

    def refuses_before_acting(self, match, **replaced):
        with self.assertRaisesRegex(install.InstallError, match):
            self.phase(**replaced)
        self.assertEqual(self.world.acts(), [])

    def test_each_release_is_copied_then_imported_in_order_after_the_migrations_then_read_back(self):
        details = self.phase()
        steps = [call[0] if call[0] == 'copy' else call[1][1] + ('-read-back' if '--read-back' in call[1] else '')
                 for call in self.world.calls]
        self.assertEqual(steps, ['migrate', 'copy', 'import_icd10cm', 'copy', 'import_icd10cm', 'copy',
                                 'import_icd10cm', 'import_icd10cm-read-back'])
        copies = [call for call in self.world.calls if call[0] == 'copy']
        imports = [call for call in self.world.calls if call[0] == 'oneshot' and '--release' in call[1]]
        for version, copy, imported in zip(VERSIONS, copies, imports):
            pinned = self.archives.table[version]
            in_volume = f'{install.STATE_DIR}/reference/{pinned["sha256"]}.zip'
            with self.subTest(version=version):
                self.assertEqual(copy[1], {'sha256': pinned['sha256']})
                self.assertEqual(copy[2], [f'type=bind,src={self.archives.paths[version]},dst=/in/source.zip,readonly'])
                command = imported[1]
                self.assertEqual(command[command.index('--release') + 1], version)
                self.assertEqual(command[command.index('--zip') + 1], in_volume)
                self.assertEqual(command[command.index('--archive-sha256') + 1], pinned['sha256'])
                self.assertEqual(command[command.index('--retrieved-at') + 1], RETRIEVED)
                self.assertEqual(list(imported[2]), [f'type=volume,src={install.FILES_VOLUME},dst={install.STATE_DIR},'
                                                     'readonly'])  # the files volume, read-only
                entry = details['releases'][version]
                self.assertEqual((entry['written'], entry['already_loaded'], entry['rows']),
                                 (pinned['valid'] + pinned['headers'], False, pinned['valid'] + pinned['headers']))
                self.assertEqual((entry['sha256'], entry['retrieved_at'], entry['volume_path']),
                                 (pinned['sha256'], RETRIEVED, in_volume))
                self.assertTrue(Path(entry['log']).is_file())
        self.assertIn('--no-earlier-release', imports[0][1])  # FY2026-October: the first release has no delta
        self.assertEqual(imports[2][1][-2:], ['--expected-delta', '190,30,4'])
        read_back = self.world.calls[-1][1]
        self.assertEqual(read_back, ['manage', 'import_icd10cm', '--read-back', '--date', '2025-09-30', '--date',
                                     '2025-10-01', '--date', '2026-04-01', '--date', '2026-10-01', '--date',
                                     '2027-10-01'])
        self.assertEqual(details['read_back'], install.ICD10CM_READ_BACK)
        self.assertEqual(details['read_back_lines'], READ_BACK_LINES)
        self.assertIn('294775 rows written now', details['summary'])

    def test_the_read_back_lands_in_the_phase_s_receipt(self):
        """9.4 row 8, D-X-49: the receipt the post-check reads holds the read-back's lines (R-11's mutant, a phase that
        does not read back, fails here and above)."""
        receipts = self.tmp / 'receipts'
        argv = ['--phase', 'icd10cm', '--revision', REVISION, '--receipts', str(receipts)]
        for version in VERSIONS:
            argv += [f'--icd10cm-{version.lower()}-zip', str(self.archives.paths[version]),
                     f'--icd10cm-{version.lower()}-retrieved-at', RETRIEVED]
        stdout = io.StringIO()
        umask = os.umask(0o077)
        os.umask(umask)
        try:
            with self.world.patches(), mock.patch('sys.stdout', stdout), \
                    mock.patch.multiple(install, check_door=mock.Mock(return_value={'declaration_commit': OTHER}),
                                        check_tree=mock.Mock(return_value={'mode': 'exact'})):
                code = install.main(argv)
        finally:
            os.umask(umask)
        self.assertEqual(code, 0, stdout.getvalue())
        record = json.loads(Path(json.loads(stdout.getvalue())['receipt']).read_text())
        self.assertEqual((record['phase'], record['ok']), ('icd10cm', True))
        self.assertEqual(record['details']['read_back'], install.ICD10CM_READ_BACK)
        self.assertEqual(record['details']['read_back_lines'], READ_BACK_LINES)
        self.assertEqual(set(record['details']['releases']), set(VERSIONS))

    def test_a_second_run_imports_nothing_and_says_so(self):
        self.phase()
        again = self.phase()
        for version in VERSIONS:
            with self.subTest(version=version):
                self.assertEqual((again['releases'][version]['written'], again['releases'][version]['already_loaded']),
                                 (0, True))
        self.assertIn('(0 rows written now)', again['summary'])
        self.assertEqual(again['read_back'], install.ICD10CM_READ_BACK)

    def test_a_wrong_size_or_hash_a_link_or_a_relative_path_is_refused_before_anything_is_copied_or_run(self):
        version = 'FY2026-April'
        archive, _ = install.icd10cm_arguments(version)
        path = self.archives.paths[version]
        longer = self.tmp / 'longer.zip'
        longer.write_bytes(path.read_bytes() + b'x')
        same_size = self.tmp / 'same-size.zip'
        same_size.write_bytes(bytes(len(path.read_bytes())))
        link = self.tmp / 'link.zip'
        link.symlink_to(path)
        for given in (str(longer), str(same_size), str(link), os.path.relpath(path), str(self.tmp / 'absent.zip'),
                      str(self.tmp)):
            with self.subTest(given=given):
                self.refuses_before_acting(version, **{archive: given})
                self.assertEqual(self.world.calls, [])  # not even the migrations were read

    def test_a_missing_or_unusable_download_time_is_refused_before_anything_is_copied_or_run(self):
        _, retrieved = install.icd10cm_arguments('FY2027')
        for moment in (None, '', '2026-11-26T03:48:00', 'yesterday', '2999-01-01T00:00:00Z'):
            with self.subTest(moment=moment):
                self.refuses_before_acting('FY2027', **{retrieved: moment})
                self.assertEqual(self.world.calls, [])

    def test_an_unapplied_0022_is_refused_before_anything_is_copied_or_imported(self):
        self.world.migrate_code = 1
        self.refuses_before_acting('run --phase app first')
        self.assertEqual(self.world.calls, [('oneshot', ['manage', 'migrate', '--check'], ())])

    def test_a_failed_import_names_its_release_and_what_was_imported_before_it(self):
        self.world.fail['FY2026-April'] = 1
        with self.assertRaises(install.InstallError) as caught:
            self.phase()
        self.assertIn('import_icd10cm FY2026-April failed (exit 1)', str(caught.exception))
        self.assertEqual((list(caught.exception.details['imported']), caught.exception.details['failed']),
                         (['FY2026-October'], 'FY2026-April'))
        self.assertNotIn('--read-back', self.world.calls[-1][1])  # nothing after the failure
        # refutation round 1, R-r1-phase-0: FY2026-October is committed and the others are not, so the stop says the
        # lists may be partial and a round coded with ICD-10 on keeps their facts - keep ICD10 off until the rerun
        self.assertIn(PARTIAL_STOP, str(caught.exception))

    def test_an_answer_that_is_not_the_pinned_release_stops_the_phase(self):
        """9.8: an icd10cm import whose counts or hashes differ from the pins stops the install - the phase holds the
        importer's answer to the pins rather than taking its word."""
        for version, replaced, said in (('FY2027', {'valid': 74878}, 'valid'),
                                        ('FY2027', {'codes_sha256': '0' * 64}, 'codes_sha256'),
                                        ('FY2026-October', {'release': 'FY2026-April'}, 'release'),
                                        ('FY2027', {'written': 5}, 'neither every row'),
                                        ('FY2027', {'delta': {'added': 190, 'removed': 30, 'revised': 3}}, 'delta'),
                                        ('FY2026-October', {'delta': {'added': 0, 'removed': 0, 'revised': 0}},
                                         'no release before it'),
                                        ('FY2026-April', {'checked': True}, 'checked')):
            world = PhaseWorld(self.archives.table)
            world.answers[version] = replaced
            self.world = world
            with self.subTest(version=version, replaced=replaced), \
                    self.assertRaisesRegex(install.InstallError, said) as caught:
                self.phase()
            self.assertIn(PARTIAL_STOP, str(caught.exception))  # R-r1-phase-0: an import may have committed
        self.world = PhaseWorld(self.archives.table)
        self.world.fail['FY2027'] = 0  # an exit 0 with no answer line at all
        with self.assertRaisesRegex(install.InstallError, 'not the counts this phase reads'):
            self.phase()

    def test_a_read_back_that_selects_another_release_stops_the_phase_and_keeps_its_lines(self):
        for day, release in (('2026-10-01', 'FY2026-April'), ('2027-10-01', 'FY2027'), ('2025-09-30', 'FY2026-October')):
            self.world = PhaseWorld(self.archives.table)
            self.world.read_back[day] = release
            with self.subTest(day=day), self.assertRaisesRegex(install.InstallError, 'read-back') as caught:
                self.phase()
            self.assertIn(f'{day} {release}', caught.exception.details['read_back_lines'])
            self.assertIn(PARTIAL_STOP, str(caught.exception))  # R-r1-phase-0: the lists not read back as pinned
        self.world = PhaseWorld(self.archives.table)
        self.world.read_back_code = 1
        with self.assertRaisesRegex(install.InstallError, r'read-back \(exit 1\)'):
            self.phase()


# --- the runbook: ops/INSTALL.md ---------------------------------------------------------------------------------------

INSTALL_MD = Path(__file__).resolve().parent / 'INSTALL.md'
NEXT_SECTION = re.compile(r'^## ', re.M)


def install_section(title) -> str:
    """The text of INSTALL.md's '## ' section whose title starts with ``title``, up to the next '## ' heading (its '###'
    parts included)."""
    text = INSTALL_MD.read_text(encoding='utf-8')
    heading = re.search(rf'^## {re.escape(title)}.*$', text, re.M)
    if heading is None:
        raise AssertionError(f'INSTALL.md has no section whose title starts "{title}"')
    following = NEXT_SECTION.search(text, heading.end())
    return text[heading.start():following.start() if following else len(text)]


class IcdRunbookTests(unittest.TestCase):
    """ops/INSTALL.md states what install.py takes and pins: the icd10cm row of "Phases, in order" (the lead's answer
    to lane R's question 5) and the release-3 section, each held to ICD10CM_FILES and ICD10CM_READ_BACK - so adding a
    release (the annual update's step 3) cannot leave either stale, and a merge of INSTALL.md that drops the row fails
    here rather than nowhere."""

    def test_the_phases_table_has_one_icd10cm_row_after_app_naming_every_release_s_arguments(self):
        rows = [line for line in install_section('Phases, in order').splitlines() if line.startswith('| ')]
        phases = [row.split('|')[2].strip() for row in rows]
        self.assertEqual(phases.count('`icd10cm`'), 1, phases)
        self.assertLess(phases.index('`app`'), phases.index('`icd10cm`'))  # app applies 0022 (its migrate --check)
        row = rows[phases.index('`icd10cm`')]
        self.assertIn('`--icd10cm-<release>-zip <abs> --icd10cm-<release>-retrieved-at <ISO>`', row)
        # <release> is each version in lower case, as parse_args spells the options (IcdArgumentTests): every release
        # of ICD10CM_FILES is named, and no other
        self.assertEqual(set(re.findall(r'`(fy[0-9]{4}(?:-[a-z]+)?)`', row)),
                         {version.lower() for version in install.ICD10CM_FILES})
        # and the rows a first run writes are the pins' total (refutation round 1, R-r1-phase-3's aside: step 3 says
        # these tests hold this row, and its total was the one thing in it they did not)
        total = sum(pinned['valid'] + pinned['headers'] for pinned in install.ICD10CM_FILES.values())
        self.assertIn(f'; {total:,} rows on a first run, none on a rerun)', row)

    def test_the_release_3_section_states_the_pins_the_command_and_the_read_back(self):
        section = install_section('The ICD-10-CM lists')
        said = ' '.join(section.split())
        table = {line.split('|')[1].strip(): line.rstrip() for line in section.splitlines() if line.startswith('| ')}
        for version, pinned in install.ICD10CM_FILES.items():
            slug, rows = version.lower(), pinned['valid'] + pinned['headers']
            with self.subTest(version=version):
                line = table.get(version, '')
                self.assertTrue(line.startswith(f"| {version} | {pinned['effective_start']} to "), line)
                self.assertTrue(line.endswith(f"| {rows:,} ({pinned['valid']:,} + {pinned['headers']:,}) |"), line)
                self.assertIn(f'--icd10cm-{slug}-zip <abs> --icd10cm-{slug}-retrieved-at <ISO-8601 with offset>', said)
        total = sum(pinned['valid'] + pinned['headers'] for pinned in install.ICD10CM_FILES.values())
        self.assertIn(f'That is {total:,} rows', said)
        days = list(install.ICD10CM_READ_BACK)
        chosen = [release or 'none' for release in install.ICD10CM_READ_BACK.values()]
        self.assertIn(f"{', '.join(days[:-1])} and {days[-1]} each select - {', '.join(chosen)} -", said)

    def test_the_release_3_section_says_the_lists_may_be_partial_until_the_read_back_passes(self):
        """Refutation round 1, R-r1-phase-0: each release is committed by its own one-shot, so a round coded with ICD-10
        on between the phase's first import and its read-back keeps what the partial lists said. The section names the
        states reading checks again - studio/reference/icd10cm.py's RECHECKED, exactly - and keeps coding with ICD-10
        off until the read-back passes. It said a round coded before the phase shows the real state once the lists are
        installed, which holds only while no release at all is installed."""
        said = ' '.join(install_section('The ICD-10-CM lists').split())
        rechecked = literal_constants(FACTS, ('RECHECKED',))['RECHECKED']
        named = ', '.join(f'`{state}`' for state in rechecked[:-1]) + f' and `{rechecked[-1]}`'
        self.assertIn('**Until the read-back passes, the lists may be partial.** Each release is committed by its own '
                      'one-shot', said)
        self.assertIn(f'A round coded while the lists are partial keeps what they said: only {named} are checked again',
                      said)
        self.assertIn("So no round is coded with ICD-10 on from the phase's start until its read-back passes.", said)
        self.assertIn("`ICD10` is turned on only once this phase's read-back has passed.", said)
        self.assertIn('name in the declaration, by id, every round coded with ICD-10 on', said)
        self.assertNotIn('Until it has run, a round coded with ICD-10 on says the lists are not installed yet; the page',
                         said)

    def test_the_annual_update_s_pins_pr_names_what_it_moves_beyond_the_data(self):
        """Refutation round 1, R-r1-phase-3: step 3's PR is not data only. It also moves the release-3 values the tests
        pin, and D-F-30's parity test fails for a release QuillMD's guide does not record; the step names each by the
        name a reader greps for, and each name is the code's."""
        section = install_section('The ICD-10-CM lists')
        step = ' '.join(section[section.index('3. Add the release to'):section.index('4. Install it before')].split())
        self.assertNotIn('in a reviewed PR: data only', step)  # the old claim
        self.assertIn('It is not data only', step)
        for name in ('`VERSIONS`', '`READ_BACK_LINES`', '`READ_BACK_DATES`', '`guide_mismatches`',
                     '`GUIDE_CODES_YEARS`', '`docs/coding-reference-guide.md`', '(D-F-3)'):
            with self.subTest(name=name):
                self.assertIn(name, step)
        self.assertEqual(set(GUIDE_CODES_YEARS), set(install.ICD10CM_FILES))  # a row for every pinned release, no other
        self.assertEqual(VERSIONS, tuple(install.ICD10CM_FILES))
        self.assertEqual(list(literal_constants(COMMAND, ('READ_BACK_DATES',))['READ_BACK_DATES']),
                         [line.split()[0] for line in READ_BACK_LINES])


if __name__ == '__main__':
    unittest.main()
