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
CUSTOMER = APP_ROOT / 'studio' / 'customer.py'  # coded_round: what a round's page, reports and exports check again
MIGRATION = APP_ROOT / 'studio' / 'migrations' / '0022_r3_icd10cm.py'
REVISION = 'a' * 40
OTHER = 'b' * 40
IMAGE = 'sha256:' + 'c' * 64
RETRIEVED = '2026-11-26T03:48:00+00:00'
VERSIONS = ('FY2026-October', 'FY2026-April', 'FY2027')
READ_BACK_LINES = ['2025-09-30 none', '2025-10-01 FY2026-October', '2026-04-01 FY2026-April', '2026-10-01 FY2027',
                   '2027-10-01 none']
# what each stop of the phase after it starts importing says, word for word (refutation round 1, R-r1-phase-0): every
# stop from the first copy on - the phase's own, a helper's or a one-shot's, an unexpected error's - and, in its
# details, an interrupt (round 2, R-r2-repairs-1)
# (the lead's D-X-93 and D-X-104: the continuation at once, ICD10 never switched in an incident, the rounds coded
# meanwhile listed by id - true whatever ICD10's value; it said "keep ICD10 off until then", false since release 3
# installs ICD10 on)
PARTIAL_STOP = ("Until a rerun's read-back passes the lists may be partial, and a round coded with ICD-10 on meanwhile "
                'keeps the facts they gave: rerun the phase at once, ICD10 left as it is (never switched in an '
                'incident: that is a reviewed change and an app phase), and list by id every round coded with '
                'ICD-10 on until its read-back passes (ops/INSTALL.md, The ICD-10-CM lists).')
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


def spoken(states) -> str:
    """The states as INSTALL.md names them: "`a`", "`a` and `b`", "`a`, `b` and `c`"."""
    named = [f'`{state}`' for state in states]
    return ' and '.join(filter(None, [', '.join(named[:-1]), named[-1]]))


def declared_options(path) -> set:
    """Every option string a command module declares with add_argument (its first positional argument)."""
    options = set()
    for node in ast.walk(ast.parse(Path(path).read_text(encoding='utf-8'))):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == 'add_argument'
                and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)):
            options.add(node.args[0].value)
    return options


def stated_once(pairs) -> dict:
    """{key: value} of (key, value) statements, keeping a key only where every statement of it gives the same value: a
    key stated with two values is stated by neither, so a conflict in the guide is a mismatch, never the first or the
    last statement's word."""
    values = {}
    for key, value in pairs:
        values.setdefault(key, set()).add(value)
    return {key: next(iter(found)) for key, found in values.items() if len(found) == 1}


def guide_mismatches(table, text) -> list:
    """What of ``table`` (ICD10CM_FILES) disagrees with QuillMD's guide ``text`` (whitespace collapsed), where the guide
    states a value (D-F-30, D-X-47): each archive's sha256 beside its URL, and each release's codes member's hash in
    the guide's sentence for its own year (GUIDE_CODES_YEARS) - "The extracted FY<year> Index XML is ..., Tabular XML
    is ..., and complete codes text is ...", wherever that year's block stands - and the one hash both FY2026
    releases' codes files share ("Both historical complete code files have SHA-256 ..."). A release the guide does not
    record (its URL unnamed, its year with no statement) is a mismatch, as D-F-3's parity asks; so is a value the
    guide states twice, differently. A release the guide words otherwise needs this function re-derived from the guide
    as it then reads (ops/INSTALL.md, the annual update's step 3; refutation round 2, R-r2-repairs-2: each codes hash
    was the guide's FIRST "complete codes text", so recording FY2028 above FY2027 turned FY2027 red and no FY2028 could
    ever be green)."""
    pairs = stated_once(re.findall(r'\]\((https://[^)\s]+)\),\s*SHA-256\s*`([0-9a-f]{64})`', text))
    found = []
    for version, pinned in table.items():
        if pairs.get(pinned['url']) != pinned['sha256']:
            found.append(f'{version} archive')
    statements = re.findall(r'The extracted (FY[0-9]{4}) Index XML is\s*`[0-9a-f]{64}`,\s*Tabular XML is\s*'
                            r'`[0-9a-f]{64}`,\s*and complete codes text is\s*`([0-9a-f]{64})`', text)
    statements += [('FY2026', codes) for codes in
                   re.findall(r'Both historical complete code files have SHA-256\s*`([0-9a-f]{64})`', text)]
    stated = stated_once(statements)
    for version, pinned in table.items():
        if stated.get(GUIDE_CODES_YEARS.get(version)) != pinned['codes_sha256']:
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
        # refutation round 2, R-r2-repairs-2: and a release the guide DOES record is green, its codes pin held to its
        # own year's sentence wherever the block stands - after FY2027's, or first, as the guide lists its current
        # release - so QuillMD recording FY2028 never turns this red on a correct CPT Studio tree, before or after the
        # pins PR (FY2028 pinned, with its GUIDE_CODES_YEARS row)
        recorded = {key: dict(value) for key, value in install.ICD10CM_FILES.items()}
        recorded['FY2028'] = {**later['FY2028'], 'sha256': '1' * 64, 'codes_sha256': '2' * 64}
        block = (f"FY2028 authoritative downloads: - [NCHS codes archive]({recorded['FY2028']['url']}), SHA-256 "
                 f"`{'1' * 64}`. The extracted FY2028 Index XML is `{'3' * 64}`, Tabular XML is `{'4' * 64}`, and "
                 f"complete codes text is `{'2' * 64}`.")
        current, historical = 'FY2027 authoritative downloads:', 'Historical official archives:'
        guides = {'first': text.replace(current, f'{block} {current}'),
                  'after FY2027': text.replace(historical, f'{block} {historical}')}
        with mock.patch.dict(GUIDE_CODES_YEARS, {'FY2028': 'FY2028'}):
            for placed, guide in guides.items():
                with self.subTest(placed=placed):
                    self.assertEqual(guide.count(block), 1)
                    self.assertEqual(guide_mismatches(recorded, guide), [])
                    self.assertEqual(guide_mismatches(install.ICD10CM_FILES, guide), [])
        # a year stated twice, differently, is stated by neither: the conflict is a mismatch, whichever comes first
        conflicting = (f"The extracted FY2027 Index XML is `{'3' * 64}`, Tabular XML is `{'4' * 64}`, and complete "
                       f"codes text is `{'5' * 64}`.")
        for placed, guide in (('before', f'{conflicting} {text}'), ('after', f'{text} {conflicting}')):
            with self.subTest(conflict=placed):
                self.assertEqual(guide_mismatches(install.ICD10CM_FILES, guide), ['FY2027 codes member'])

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
    answered as the importer answers (or as a test sets) - and the copies into the files volume. ``raises`` makes an
    act raise instead of answering, as the real helper and one-shot code do (run_helper's own InstallError for a copy
    that failed or timed out, run's for a one-shot that timed out) or as an interrupt does: keyed ('copy', release),
    ('import', release) or ('read-back',). ``commits_then_raises`` (keyed ('import', release)) makes an import commit
    its release and then raise, before the phase has its answer: a one-shot that timed out after its commit, or whose
    leftover check a signal reached once it had answered, or an unexpected error before the phase read the answer
    (repair round 3). ``exits_after_commit`` (keyed by release) makes an import commit and answer, and its one-shot then
    exit with that code: docker's own failure (DOCKER_RUN_FAILED) once the act has answered, its --rm removal failed.
    ``answers`` changes what an import that committed answers."""

    def __init__(self, table):
        self.table, self.calls, self.loaded = table, [], set()
        self.migrate_code, self.fail, self.answers, self.raises = 0, {}, {}, {}
        self.commits_then_raises, self.exits_after_commit = {}, {}
        self.read_back, self.read_back_code = dict(install.ICD10CM_READ_BACK), 0

    def oneshot(self, image_id, command, env_bytes, **kwargs):
        command = list(command)
        self.calls.append(('oneshot', command, kwargs.get('mounts', ())))
        if command[:3] == ['manage', 'migrate', '--check']:
            return SimpleNamespace(returncode=self.migrate_code, stdout=b'', stderr=b'')
        if '--read-back' in command:
            if ('read-back',) in self.raises:
                raise self.raises[('read-back',)]
            body = ''.join(f'{day} {release or "none"}\n' for day, release in self.read_back.items())
            body += install.ICD10CM_READ_BACK_ANSWER + json.dumps(self.read_back) + '\n'
            return SimpleNamespace(returncode=self.read_back_code, stdout=body.encode(), stderr=b'')
        version = command[command.index('--release') + 1]
        if ('import', version) in self.raises:
            raise self.raises[('import', version)]
        if ('import', version) in self.commits_then_raises:  # committed; its one-shot then stopped without an answer
            self.loaded.add(version)
            raise self.commits_then_raises[('import', version)]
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
        return SimpleNamespace(returncode=self.exits_after_commit.get(version, 0), stdout=out.encode(), stderr=b'')

    def copy(self, params, extra_mounts=()):
        self.calls.append(('copy', dict(params), list(extra_mounts)))
        version = next(version for version, pinned in self.table.items() if pinned['sha256'] == params['sha256'])
        if ('copy', version) in self.raises:
            raise self.raises[('copy', version)]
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
        # lists may be partial and a round coded with ICD-10 on keeps their facts - the rerun at once, ICD10 left as it
        # is and the rounds coded meanwhile listed by id (the lead's D-X-93 and D-X-104)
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

    def stopped(self) -> install.InstallError:
        """The InstallError the phase stops with."""
        with self.assertRaises(install.InstallError) as caught:
            self.phase()
        return caught.exception

    def test_a_helper_s_or_a_one_shot_s_own_error_says_the_lists_may_be_partial_and_names_what_was_imported(self):
        """Refutation round 2, R-r2-repairs-1: the stops round 1 named and did not cover - a copy that fails or times
        out, an import's or the read-back's one-shot that times out - come from run_helper's and run's own
        InstallError, which said nothing of the partial lists, and their receipts named nothing imported. Each now
        names the step, keeps the error's words and output, says the lists may be partial, and its details name the
        releases whose imports answered before it (an import that committed and then stopped is not among them:
        test_an_import_that_commits_and_then_stops_is_named_by_its_step_and_its_outcome_is_left_unknown)."""
        cases = (
            (('copy', 'FY2026-April'), 'A root helper failed with exit 1.', b'helper stderr',
             "FY2026-April's copy into the files volume", ['FY2026-October']),
            (('copy', 'FY2027'), 'A root helper did not finish within 60 s; its container was removed.', b'',
             "FY2027's copy into the files volume", ['FY2026-October', 'FY2026-April']),
            (('import', 'FY2026-April'), 'docker run cpt-studio-oneshot-0123456789abcdef did not finish within 600 s.',
             b'', 'import_icd10cm FY2026-April', ['FY2026-October']),
            (('read-back',), 'docker run cpt-studio-oneshot-fedcba9876543210 did not finish within 120 s.', b'',
             'The read-back', list(VERSIONS)),
        )
        for at, said, output, step, imported in cases:
            self.world = PhaseWorld(self.archives.table)
            self.world.raises[at] = install.InstallError(said, output=output)
            with self.subTest(at=at):
                error = self.stopped()
                self.assertEqual(str(error), f'{step} stopped the phase: {said} The releases imported before it stay '
                                             f'imported (a rerun verifies them and writes nothing). {PARTIAL_STOP}')
                details = error.details or {}
                self.assertEqual((list(details.get('imported', ())), details.get('stopped_at'), error.output),
                                 (imported, step, output))
                for version in imported:  # what each committed, as the importer answered it
                    pinned = self.archives.table[version]
                    self.assertEqual(details['imported'][version]['written'], pinned['valid'] + pinned['headers'])
                if at != ('read-back',):  # nothing ran after the stop
                    self.assertEqual([call for call in self.world.calls if '--read-back' in call[1]], [])

    def test_an_unexpected_error_after_the_first_copy_says_it_too_and_keeps_its_traceback(self):
        self.world.raises[('import', 'FY2027')] = RuntimeError('synthetic: a fault in the phase')
        with self.assertRaises(Exception) as caught:
            self.phase()
        error = caught.exception
        self.assertIsInstance(error, install.InstallError)  # not the RuntimeError, which says nothing of the lists
        self.assertEqual(str(error), 'import_icd10cm FY2027 stopped the phase: unexpected RuntimeError; see the '
                                     'failure log. The releases imported before it stay imported (a rerun verifies '
                                     f'them and writes nothing). {PARTIAL_STOP}')
        self.assertEqual(list((error.details or {}).get('imported', ())), ['FY2026-October', 'FY2026-April'])
        self.assertIn(b'RuntimeError: synthetic: a fault in the phase', error.output)  # main logs it as the failure

    def test_an_interrupt_after_the_first_copy_carries_the_warning_and_what_was_imported_in_its_details(self):
        """A SIGTERM or SIGHUP (Interrupted) and a Ctrl-C (KeyboardInterrupt) are raised on, so every cleanup runs and
        main says what stopped the phase; main writes their details beside the interrupt in the receipt."""
        for raised in (install.Interrupted('SIGTERM'), install.Interrupted('SIGHUP'), KeyboardInterrupt()):
            self.world = PhaseWorld(self.archives.table)
            self.world.raises[('import', 'FY2026-April')] = raised
            with self.subTest(raised=repr(raised)), self.assertRaises(type(raised)) as caught:
                self.phase()
            self.assertIs(caught.exception, raised)
            details = getattr(caught.exception, 'details', None) or {}
            self.assertEqual({key: (list(value) if key == 'imported' else value) for key, value in details.items()},
                             {'imported': ['FY2026-October'], 'stopped_at': 'import_icd10cm FY2026-April',
                              'partial': PARTIAL_STOP})

    def test_a_stop_that_wrote_nothing_still_says_the_lists_may_be_partial(self):
        """The phase does not read what was installed before it runs: a rerun after a stop that left FY2026-October
        alone writes nothing when FY2026-April's copy fails again, and the lists are still partial - so the warning
        is not decided by what this run wrote (R-r2-repairs-1's verification, case S8)."""
        self.world.raises[('copy', 'FY2026-April')] = install.InstallError('A root helper failed with exit 1.')
        first = self.stopped()
        again = self.stopped()
        self.assertTrue(str(again).endswith(PARTIAL_STOP), str(again))
        october = (again.details or {}).get('imported', {}).get('FY2026-October', {})
        self.assertEqual((first.details['imported']['FY2026-October']['written'] > 0, october.get('written'),
                          october.get('already_loaded')), (True, 0, True))

    def test_an_import_that_commits_and_then_stops_is_named_by_its_step_and_its_outcome_is_left_unknown(self):
        """Refutation round 2's check, its LOW: an import that commits and then stops gives the phase no answer it holds
        to the pins, so its receipt's details.imported names each release whose import ANSWERED as pinned before the
        stop - not every release the run committed. The stop names that import instead (details.stopped_at reads
        'import_icd10cm <release>', or details.failed names it), and the release may be installed: the rerun verifies
        it and writes nothing for it if its import committed, and imports it if not. Every way ops/INSTALL.md names is
        run here, through main as the act runs it (repair round 3: the round-2 check's case S3b, and the ways the
        runbook's sentence names beside it): the one-shot commits and then times out (run's own InstallError), exits
        with an error (docker's 125 once the act has answered: its --rm removal failed) or gives an answer the pins
        refuse; or the phase is interrupted (a SIGTERM in the one-shot's leftover check once it has answered) or meets
        an unexpected error before it has read that answer. Beside them, a one-shot that times out or exits with an
        error before its import commits leaves the same receipt, so the receipt cannot tell the two apart (the outcome
        is unknown) and only the rerun differs. INSTALL.md says so (IcdRunbookTests' partial-lists test), and so do the
        phase's docstring and Icd10cmStop's, which said the details name the releases imported before the stop."""
        april = 'FY2026-April'
        rows = {version: pinned['valid'] + pinned['headers'] for version, pinned in self.archives.table.items()}

        def timeout():  # run's own InstallError for a one-shot that timed out, one per stop
            return install.InstallError('docker run cpt-studio-oneshot-0123456789abcdef did not finish within 600 s.')
        causes = (  # (the cause, the world's knob, its value, main's exit code, the detail that names April's import,
            #          whether April's import committed)
            ('its one-shot times out after the commit', 'commits_then_raises', timeout(), 1, 'stopped_at', True),
            ("a SIGTERM in its one-shot's leftover check once it has answered", 'commits_then_raises',
             install.Interrupted('SIGTERM'), 128 + 15, 'stopped_at', True),
            ('an unexpected error before the phase has read its answer', 'commits_then_raises',
             OSError('synthetic: the import log could not be written'), 1, 'stopped_at', True),
            ("docker's own exit 125 once the act has answered", 'exits_after_commit', install.DOCKER_RUN_FAILED, 1,
             'failed', True),
            ('an answer the pins refuse', 'answers', {'valid': 1}, 1, 'failed', True),
            ('its one-shot times out before the commit', 'raises', timeout(), 1, 'stopped_at', False),
            ('its one-shot exits with an error before the commit', 'fail', 1, 1, 'failed', False),
        )
        for cause, knob, value, code_wanted, named_by, committed in causes:
            self.world = PhaseWorld(self.archives.table)
            getattr(self.world, knob)[('import', april) if knob in ('commits_then_raises', 'raises') else april] = value
            with self.subTest(cause=cause):
                code, record = self.main_receipt()
                details = record.get('details') or {}
                self.assertEqual((code, record['ok'], list(details.get('imported', ())), details.get(named_by)),
                                 (code_wanted, False, ['FY2026-October'],
                                  {'stopped_at': f'import_icd10cm {april}', 'failed': april}[named_by]))
                self.assertEqual(sorted(self.world.loaded), [april, 'FY2026-October'] if committed else
                                 ['FY2026-October'])  # whether April committed: the receipt does not say
                getattr(self.world, knob).clear()
                again = self.phase()['releases']  # the rerun: April verified and nothing written for it, or imported
                self.assertEqual({version: (entry['written'], entry['already_loaded']) for version, entry in again.items()},
                                 {'FY2026-October': (0, True), april: (0, True) if committed else (rows[april], False),
                                  'FY2027': (rows['FY2027'], False)})
        for name, doc in (('phase_icd10cm', install.phase_icd10cm.__doc__), ('Icd10cmStop', install.Icd10cmStop.__doc__)):
            said = ' '.join((doc or '').split())
            with self.subTest(docstring=name):
                self.assertNotIn('the releases imported before it', said)  # the claim the check refuted
                self.assertIn('answered as pinned before it', said)
                self.assertIn('may be committed', said)
                self.assertIn('unknown until a rerun verifies it', said)

    def main_receipt(self, *, raises=None):
        """main's exit code and the receipt it wrote for a run of the phase (``raises``: what main raises instead of
        returning a code - a Ctrl-C, which it records and then raises on). Each run has a receipts folder of its own:
        main keeps its receipts lock until the process ends."""
        receipts = self.tmp / f'receipts-{len(list(self.tmp.glob("receipts-*")))}'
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
                if raises is None:
                    code = install.main(argv)
                else:
                    with self.assertRaises(raises):
                        install.main(argv)
                    code = None
        finally:
            os.umask(umask)
        return code, json.loads(Path(json.loads(stdout.getvalue())['receipt']).read_text())

    def test_the_receipt_of_a_stop_or_an_interrupt_after_the_first_copy_says_so_and_names_what_was_imported(self):
        """Through main, as the act runs it: the receipt of a failed copy, and of a SIGTERM or a Ctrl-C during an
        import, says the lists may be partial and names FY2026-October, which this run committed (its receipts said
        neither)."""
        rows = self.archives.table['FY2026-October']['valid'] + self.archives.table['FY2026-October']['headers']
        self.world.raises[('copy', 'FY2026-April')] = install.InstallError('A root helper failed with exit 1.')
        code, record = self.main_receipt()
        self.assertEqual((code, record['ok']), (1, False))
        self.assertTrue(record['error'].startswith("FY2026-April's copy into the files volume stopped the phase: A "
                                                   'root helper failed with exit 1.'), record['error'])
        self.assertTrue(record['error'].endswith(PARTIAL_STOP), record['error'])
        imported = (record.get('details') or {}).get('imported', {})
        self.assertEqual(list(imported), ['FY2026-October'])
        self.assertEqual(imported['FY2026-October']['written'], rows)
        for raised, code_wanted in ((install.Interrupted('SIGTERM'), 128 + 15), (KeyboardInterrupt(), None)):
            self.world = PhaseWorld(self.archives.table)
            self.world.raises[('import', 'FY2026-April')] = raised
            with self.subTest(raised=repr(raised)):
                code, record = self.main_receipt(raises=None if code_wanted else KeyboardInterrupt)
                self.assertEqual((code, record['ok']), (code_wanted, False))
                details = record.get('details') or {}
                self.assertEqual((details.get('partial'), details.get('stopped_at'), list(details.get('imported', ()))),
                                 (PARTIAL_STOP, 'import_icd10cm FY2026-April', ['FY2026-October']))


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
        states reading checks again, exactly as the readers check them - studio/customer.py's RECHECK_STATES for a
        diagnosis and CPT_RECHECK_STATES for a CPT line, which coded_round reads (refutation round 2, R-r2-repairs-4:
        it was held to studio/reference/icd10cm.py's RECHECKED, which no reader uses, so either reader's states could
        change with this test green, and a CPT line was said to re-check no_release_for_date; RECHECKED is held equal
        to RECHECK_STATES). It keeps coding with ICD-10 off while the lists can be partial - from the start of a run
        with two or more releases to commit until a read-back passes -, says an annual update's run, one release,
        opens no such window, and that every stop from the first copy on says the lists may be partial and names each
        release whose import answered before it (R-r2-repairs-1: it kept ICD-10 off from every run's start, an annual
        update's too), while the release whose import it stopped at may be installed too, its outcome unknown until a
        rerun (refutation round 2's check, its LOW: the section said the receipt names every release imported before
        the stop). It said a round coded before the phase shows the real state once the lists are installed, which
        holds only while no release at all is installed. The lead's D-X-93 and D-X-104 (lane INT's refutation round
        1, coding-1, records-2, falsegreen-1): release 3 installs ICD10 on, so its own first install is such a run -
        app's pair codes with ICD-10 on before this phase -, the stop is answered by its continuation at once, ICD10
        is never switched in an incident, and the rounds coded with ICD-10 on meanwhile are listed by id; the
        section's install value is held to install.ICD10, so it cannot state the opposite of the constant (it said
        release 3 installs ICD10 off and to turn it off until the rerun)."""
        said = ' '.join(install_section('The ICD-10-CM lists').split())
        readers = literal_constants(CUSTOMER, ('RECHECK_STATES', 'CPT_RECHECK_STATES'))
        self.assertEqual(literal_constants(FACTS, ('RECHECKED',))['RECHECKED'], readers['RECHECK_STATES'])
        self.assertIn('**Until the read-back passes, the lists may be partial.** Each release is committed by its own '
                      'one-shot', said)
        self.assertIn("A round coded while the lists are partial keeps what they said: only a diagnosis's "
                      f"{spoken(readers['RECHECK_STATES'])} and a CPT line's {spoken(readers['CPT_RECHECK_STATES'])} "
                      'are checked again when its page, a report or an export is read.', said)
        self.assertIn("The lists can be partial only when a run starts with two or more of `ICD10CM_FILES`' releases "
                      'not installed', said)
        # D-X-93: the section's install value is the constant's, whatever it is, and no other value is said
        self.assertIn(f'Release 3 installs with `ICD10` `{install.ICD10}`', said)
        for value in ('off', 'on', 'checker'):
            if value != install.ICD10:
                self.assertNotIn(f'Release 3 installs with `ICD10` `{value}`', said)
        self.assertIn("so release 3's own first install is such a run: a round coded with ICD-10 on between `app`'s "
                      "S1 and this phase's read-back is read against no list (checked again when it is read) or "
                      'against a partial set (what it said is kept).', said)
        self.assertIn("every round coded with ICD-10 on between `app`'s S1 and the end of the read-back is listed by "
                      'id (none is expected): a listed round is a stop and judge, and it is coded again after the '
                      'read-back.', said)
        self.assertNotIn('So no round is coded with ICD-10 on from the start of such a run', said)
        self.assertNotIn('is turned on only once', said)
        self.assertIn('An annual update adds one release, so its run commits that one alone', said)
        self.assertIn('Every stop of the phase from its first copy on says the lists may be partial, since the phase '
                      'does not read what was installed before it ran.', said)
        # refutation round 2's check, its LOW: details.imported names the releases whose imports ANSWERED before the
        # stop, so a one-shot that committed and then timed out, exited with an error or gave an answer the pins
        # refuse, or a phase interrupted or stopped by an unexpected error before it read the answer, is not among
        # them - the section said it named every release imported before the stop (each way is run by
        # IcdPhaseTests.test_an_import_that_commits_and_then_stops_is_named_by_its_step_and_its_outcome_is_left_unknown)
        self.assertIn("Its receipt's `details.imported` names each release whose import answered as pinned before the "
                      'stop. A release whose import the stop names - its `details.stopped_at` reads `import_icd10cm '
                      '<release>`, or its `details.failed` names the release - may be installed too: its one-shot can '
                      'commit and then time out, exit with an error or give an answer the pins refuse, or the phase '
                      'can be interrupted or meet an unexpected error before it has read that answer, so that '
                      "release's outcome is unknown until a rerun.", said)
        # and the rerun: that release is verified only if its import committed - else the rerun imports it (the phase
        # test's two stops before any commit); it said "that one included, is verified and nothing is written for it"
        self.assertIn('Rerun it at once, as its continuation: each release imported already - that one too, if its '
                      'import committed - is verified and nothing is written for it, and a release not installed yet '
                      'is imported. `ICD10` is never switched, on or off, in an incident: that would be a new reviewed '
                      "change and an `app` phase (the lead's D-X-93).", said)
        self.assertNotIn('turn it off until the rerun', said)
        self.assertNotIn('before `ICD10` is turned on', said)
        self.assertNotIn('keep ICD10 off', install.ICD10CM_PARTIAL_STOP)
        self.assertEqual(install.ICD10CM_PARTIAL_STOP, PARTIAL_STOP)
        self.assertNotIn('that one included', said)
        self.assertNotIn('names the releases it imported before it stopped', said)
        self.assertIn('name in the declaration, by id, every round coded with ICD-10 on', said)
        self.assertNotIn('Until it has run, a round coded with ICD-10 on says the lists are not installed yet; the page',
                         said)
        self.assertNotIn("from the phase's start until its read-back passes", said)  # round 1's window, for every run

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
        # refutation round 2, R-r2-repairs-2: how guide_mismatches reads the guide, and when it must be re-derived
        self.assertIn("It adds the release's `GUIDE_CODES_YEARS` row: `guide_mismatches` reads each release's codes "
                      "hash from the guide's sentence for its year", step)
        self.assertIn('needs `guide_mismatches` re-derived from the guide as it then reads.', step)
        self.assertEqual(set(GUIDE_CODES_YEARS), set(install.ICD10CM_FILES))  # a row for every pinned release, no other
        self.assertEqual(VERSIONS, tuple(install.ICD10CM_FILES))
        self.assertEqual(list(literal_constants(COMMAND, ('READ_BACK_DATES',))['READ_BACK_DATES']),
                         [line.split()[0] for line in READ_BACK_LINES])


if __name__ == '__main__':
    unittest.main()
