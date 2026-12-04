"""Release 4.1 (the lead's D569, on the owner's D568): the icd10cm-tables phase - the three pinned ICD-10-CM
Table-and-Index archives (ICD10CM_TABLES_FILES) held to their pins before anything is copied, then each copied into the
files volume as reference/<sha256>.zip, where studio.reference.icd10cm_official reads them (its TABLES: the same pins,
read here as source with ast - no Django). No Docker, sudo or network: test_install's host guard, the helper replaced by
a recorder. REPAIR-1 (the refutation's INST-1): each archive is found by its pinned size and sha256, whatever its file
name - the host keeps them as cms-historical-... (HostNamesTests; the host's own folder too, where
CPT_STUDIO_ICD10CM_TABLES_DIR names it). REPAIR-2 (round 2): a folder or a file this user cannot list, stat or read is
skipped and named, never an unexpected PermissionError (UnreadableFileTests, R2-INST-1); the phase requires the files
volume the db phase makes before any copy (FilesVolumeTests, R2-INST-2).

Run from cpt-studio/:  python3 -B -m unittest discover -s ops -p 'test_*.py' -v
"""
import ast
import hashlib
import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install  # noqa: E402
from test_install import TemporaryDirectoryTest, guard_host, release_host  # noqa: E402

APP_ROOT = Path(__file__).resolve().parents[1]
REVISION = 'a' * 40


def setUpModule():
    guard_host()


def tearDownModule():
    release_host()


class PinsTests(unittest.TestCase):
    def test_the_pins_are_the_product_module_s_tables(self):
        source = (APP_ROOT / 'studio' / 'reference' / 'icd10cm_official.py').read_text(encoding='utf-8')
        tables = next(ast.literal_eval(node.value) for node in ast.parse(source).body
                      if isinstance(node, ast.Assign) and getattr(node.targets[0], 'id', None) == 'TABLES')
        self.assertEqual({pinned['version']: {key: pinned[key] for key in ('name', 'size', 'sha256', 'url')}
                          for pinned in install.ICD10CM_TABLES_FILES},
                         {version: {key: pinned[key] for key in ('name', 'size', 'sha256', 'url')}
                          for version, pinned in tables.items()})
        self.assertEqual([pinned['version'] for pinned in install.ICD10CM_TABLES_FILES], list(install.ICD10CM_FILES))
        for pinned in install.ICD10CM_TABLES_FILES:
            self.assertEqual(pinned['url'], f"https://www.cms.gov/files/zip/{pinned['name']}")


class PhaseTests(TemporaryDirectoryTest):
    def setUp(self):
        super().setUp()
        self.folder = self.tmp / 'tables'
        self.folder.mkdir()
        self.pins = []
        for number in range(3):
            data = f'synthetic archive {number}'.encode()
            (self.folder / f'part-{number}').mkdir()
            (self.folder / f'part-{number}' / f'synthetic-{number}.zip').write_bytes(data)
            self.pins.append({'version': f'FY{2026 + number}', 'name': f'synthetic-{number}.zip', 'size': len(data),
                              'sha256': hashlib.sha256(data).hexdigest(), 'url': 'https://www.cms.gov/x.zip'})

    def run_phase(self, folder=None):
        calls = []
        args = SimpleNamespace(phase='icd10cm-tables', revision=REVISION, receipts=str(self.tmp),
                               icd10cm_tables_dir=str(folder or self.folder))
        with mock.patch.object(install, 'ICD10CM_TABLES_FILES', tuple(self.pins)), \
                mock.patch.object(install, 'require_receipt'), \
                mock.patch.object(install, 'require_files_volume'), \
                mock.patch.object(install, 'files_volume_helper',
                                  side_effect=lambda params, mounts=(): calls.append((params, list(mounts))) or
                                  {'copied': True}):
            try:
                return install.phase_icd10cm_tables(install.Context(args, self.tmp)), None, calls
            except install.InstallError as error:
                return None, error, calls

    def test_each_archive_is_copied_by_its_sha256_in_the_pinned_order(self):
        details, error, calls = self.run_phase()
        self.assertIsNone(error)
        self.assertEqual([params['sha256'] for params, _ in calls], [pinned['sha256'] for pinned in self.pins])
        self.assertEqual([item['volume_path'] for item in details['files']],
                         [f"{install.STATE_DIR}/reference/{pinned['sha256']}.zip" for pinned in self.pins])

    def test_an_archive_that_is_not_the_pinned_one_or_missing_copies_nothing(self):
        # (REPAIR-1, INST-1: found by size and sha256 - a file of the pinned name with other bytes holds no pin)
        (self.folder / 'part-1' / 'synthetic-1.zip').write_bytes(b'another file')
        details, error, calls = self.run_phase()
        self.assertIn('synthetic-1.zip: no regular file in --icd10cm-tables-dir or its folders holds the pinned archive',
                      str(error))
        self.assertEqual(calls, [])
        (self.folder / 'part-1' / 'synthetic-1.zip').unlink()
        details, error, calls = self.run_phase()
        self.assertIn('no regular file in --icd10cm-tables-dir or its folders holds the pinned archive', str(error))
        self.assertEqual(calls, [])

    def test_the_phase_needs_its_folder_alone(self):
        self.assertEqual(install.PHASE_ARGUMENTS['icd10cm_tables_dir'], {'icd10cm-tables'})
        args = install.parse_args(['--phase', 'icd10cm-tables', '--revision', REVISION, '--receipts', '/x',
                                   '--icd10cm-tables-dir', '/abs/tables'])
        self.assertEqual(args.icd10cm_tables_dir, '/abs/tables')
        with mock.patch('sys.stderr'), self.assertRaises(SystemExit):
            install.parse_args(['--phase', 'icd10cm-tables', '--revision', REVISION, '--receipts', '/x'])

    def test_the_phases_table_has_one_row_before_app(self):
        text = (APP_ROOT / 'ops' / 'INSTALL.md').read_text(encoding='utf-8')
        start = text.index('## Phases, in order')
        rows = [line for line in text[start:text.index('\n## ', start + 1)].splitlines() if line.startswith('| ')]
        phases = [row.split('|')[2].strip() for row in rows]
        self.assertEqual(phases.count('`icd10cm-tables`'), 1)
        self.assertLess(phases.index('`icd10cm-tables`'), phases.index('`app`'))


# the names the host keeps the three archives under (/opt/meddoc-pro/rebuild/.runtime/coding-release-20261014/
# terminology-review), each the copy of one pin, in ICD10CM_TABLES_FILES' order
HOST_NAMES = ('cms-historical-2026-code-tables-tabular-and-index.zip',
              'cms-historical-april-1-2026-code-tables-tabular-index.zip', 'cms-2027-code-tables-tabular-index.zip')


class HostNamesCase(TemporaryDirectoryTest):
    """A folder holding the three synthetic archives under the host's own names, among other files, and the phase run on
    it with its host calls replaced by recorders."""

    def setUp(self):
        super().setUp()
        self.folder = self.tmp / 'terminology-review'
        self.folder.mkdir()
        self.pins, self.datas = [], []
        for number, (pinned, name) in enumerate(zip(install.ICD10CM_TABLES_FILES, HOST_NAMES)):
            data = f'synthetic archive {number} '.encode() * (5 + number)  # one size each
            (self.folder / name).write_bytes(data)
            self.datas.append(data)
            self.pins.append({**pinned, 'size': len(data), 'sha256': hashlib.sha256(data).hexdigest()})
        # the folder's other files: pages, receipts, another archive, and one of a pinned size with other bytes
        (self.folder / 'cms-release-page.html').write_text('<html>synthetic</html>')
        (self.folder / 'cms-official-downloads-v1.json').write_text('{}')
        (self.folder / 'icd10cm-table-and-index-2027.zip').write_bytes(b'another archive')
        (self.folder / 'same-size-other-bytes.zip').write_bytes(b'X' * len(self.datas[1]))

    def run_phase(self):
        calls = []
        args = SimpleNamespace(phase='icd10cm-tables', revision=REVISION, receipts=str(self.tmp),
                               icd10cm_tables_dir=str(self.folder))
        with mock.patch.object(install, 'ICD10CM_TABLES_FILES', tuple(self.pins)), \
                mock.patch.object(install, 'require_receipt'), \
                mock.patch.object(install, 'require_files_volume'), \
                mock.patch.object(install, 'files_volume_helper',
                                  side_effect=lambda params, mounts=(): calls.append((params, list(mounts))) or
                                  {'copied': True}):
            try:
                return install.phase_icd10cm_tables(install.Context(args, self.tmp)), None, calls
            except install.InstallError as error:
                return None, error, calls



class HostNamesTests(HostNamesCase):
    """INST-1: the phase finds each archive by its pinned size and sha256 whatever its file name - in a folder holding
    the host's own names, among the folder's other files, as the host keeps them."""

    def test_the_archives_are_found_by_size_and_sha256_under_the_host_s_names(self):
        details, error, calls = self.run_phase()
        self.assertIsNone(error)
        self.assertEqual([params['sha256'] for params, _ in calls], [pinned['sha256'] for pinned in self.pins])
        for (params, mounts), name in zip(calls, HOST_NAMES):
            self.assertEqual(mounts, [f'type=bind,src={self.folder / name},dst=/in/source.zip,readonly'])
        self.assertEqual([item['found'] for item in details['files']], [str(self.folder / name) for name in HOST_NAMES])

    def test_a_link_is_not_followed_and_two_copies_are_one_file(self):
        (self.folder / 'copy').mkdir()
        (self.folder / 'copy' / 'again.zip').write_bytes(self.datas[0])  # two copies of one archive: one file
        details, error, calls = self.run_phase()
        self.assertIsNone(error)
        self.assertEqual(calls[0][1], [f'type=bind,src={self.folder / HOST_NAMES[0]},dst=/in/source.zip,readonly'])
        moved = self.tmp / 'elsewhere.zip'
        (self.folder / HOST_NAMES[2]).rename(moved)
        os.symlink(moved, self.folder / HOST_NAMES[2])  # the only copy now a link
        details, error, calls = self.run_phase()
        self.assertIn('a link is not followed', str(error))
        self.assertEqual(calls, [])

    @unittest.skipUnless(os.environ.get('CPT_STUDIO_ICD10CM_TABLES_DIR'),
                         'CPT_STUDIO_ICD10CM_TABLES_DIR names no folder of the real archives (as on CI)')
    def test_the_host_s_own_folder_holds_the_three_pinned_archives(self):
        # the real archives where this host keeps them, under its own names: each pin found, by size and sha256
        found = install.pinned_files_in(os.environ['CPT_STUDIO_ICD10CM_TABLES_DIR'], install.ICD10CM_TABLES_FILES,
                                        'icd10cm-tables-dir')
        self.assertEqual([pinned['version'] for pinned, _ in found], list(install.ICD10CM_FILES))
        for pinned, path in found:
            with self.subTest(version=pinned['version']):
                self.assertEqual(path.stat().st_size, pinned['size'])
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), pinned['sha256'])


class UnreadableFileTests(HostNamesCase):
    """R2-INST-1: a file of a pinned size the installer's user cannot read - a copy left by root, mode 000 - is skipped,
    and named in the refusal when a pin is then held by no readable file; never an unexpected PermissionError."""

    def unreadable(self, path, data=b''):
        if data:
            path.write_bytes(data)
        path.chmod(0)

        def readable_again():  # before the folder is removed; tearDown's removal handles it too, so a gone path is fine
            try:
                path.chmod(0o700 if path.is_dir() else 0o600)
            except FileNotFoundError:
                pass
        self.addCleanup(readable_again)

    def test_an_unreadable_file_of_a_pinned_size_beside_the_archives_is_skipped(self):
        (self.folder / 'old').mkdir()
        self.unreadable(self.folder / 'old' / 'copy-made-by-root.zip', self.datas[1])  # a true copy, unreadable
        self.unreadable(self.folder / 'other-bytes.zip', b'Y' * len(self.datas[0]))  # a pinned size, other bytes
        details, error, calls = self.run_phase()
        self.assertIsNone(error)
        self.assertEqual([item['found'] for item in details['files']], [str(self.folder / name) for name in HOST_NAMES])

    def test_an_archive_whose_only_copy_cannot_be_read_is_refused_by_name(self):
        self.unreadable(self.folder / HOST_NAMES[1])
        details, error, calls = self.run_phase()
        self.assertIsInstance(error, install.InstallError)
        self.assertIn('no regular file in --icd10cm-tables-dir or its folders holds the pinned archive', str(error))
        self.assertIn(f'not read, this user cannot read them: {self.folder / HOST_NAMES[1]} (PermissionError)',
                      str(error))
        self.assertEqual(calls, [])

    def test_an_unreadable_folder_inside_is_skipped(self):
        for mode in (0, 0o400):  # unlisted; listed but not searched (its entries cannot be stat'ed)
            with self.subTest(mode=oct(mode)):
                locked = self.folder / f'locked-{mode:o}'
                locked.mkdir()
                (locked / 'again.zip').write_bytes(self.datas[0])
                self.unreadable(locked)
                locked.chmod(mode)
                details, error, calls = self.run_phase()
                self.assertIsNone(error)
                self.assertEqual(len(calls), 3)
                self.assertEqual([item['found'] for item in details['files']],
                                 [str(self.folder / name) for name in HOST_NAMES])

    def test_a_folder_given_that_cannot_be_searched_is_refused_by_name(self):
        self.unreadable(self.folder)
        self.folder.chmod(0o400)  # listed, never searched: no entry in it can be stat'ed
        details, error, calls = self.run_phase()
        self.assertIsInstance(error, install.InstallError)
        self.assertIn('; not read, this user cannot read them: ', str(error))
        for name in HOST_NAMES:
            with self.subTest(name=name):
                self.assertIn(f'{self.folder / name} (PermissionError)', str(error))
        self.assertEqual(calls, [])


class FilesVolumeTests(TemporaryDirectoryTest):
    """R2-INST-2: the phase requires the files volume the db phase creates - present with CPT Studio's labels - before
    any copy; its helper's mount would otherwise make docker create an unlabelled volume the db phase then refuses."""

    def test_no_volume_or_an_unlabelled_one_refuses_before_any_copy(self):
        labelled = {'Labels': {install.LABEL: '1', install.ROLE_LABEL: 'files'}}
        for volume, refused in ((None, True), ({'Labels': None}, True), ({'Labels': {install.LABEL: '1'}}, True),
                                (labelled, False)):
            with self.subTest(volume=volume), mock.patch.object(install, 'inspect', return_value=volume) as inspected:
                if refused:
                    with self.assertRaises(install.InstallError) as caught:
                        install.require_files_volume()
                    self.assertIn('run --phase db first', str(caught.exception))
                else:
                    install.require_files_volume()
                inspected.assert_called_once_with('volume', install.FILES_VOLUME)

    def test_the_phase_asks_for_the_volume_before_it_copies_anything(self):
        calls = []
        args = SimpleNamespace(phase='icd10cm-tables', revision=REVISION, receipts=str(self.tmp),
                               icd10cm_tables_dir=str(self.tmp))
        with mock.patch.object(install, 'require_receipt'), \
                mock.patch.object(install, 'inspect', return_value=None), \
                mock.patch.object(install, 'files_volume_helper', side_effect=lambda *a, **k: calls.append(a)):
            with self.assertRaises(install.InstallError) as caught:
                install.phase_icd10cm_tables(install.Context(args, self.tmp))
        self.assertIn('run --phase db first', str(caught.exception))
        self.assertEqual(calls, [])


if __name__ == '__main__':
    unittest.main()
