"""Release 4.1 (the lead's D569, on the owner's D568): the icd10cm-tables phase - the three pinned ICD-10-CM
Table-and-Index archives (ICD10CM_TABLES_FILES) held to their pins before anything is copied, then each copied into the
files volume as reference/<sha256>.zip, where studio.reference.icd10cm_official reads them (its TABLES: the same pins,
read here as source with ast - no Django). No Docker, sudo or network: test_install's host guard, the helper replaced by
a recorder.

Run from cpt-studio/:  python3 -B -m unittest discover -s ops -p 'test_*.py' -v
"""
import ast
import hashlib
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
        (self.folder / 'part-1' / 'synthetic-1.zip').write_bytes(b'another file')
        details, error, calls = self.run_phase()
        self.assertIn('not the pinned one', str(error))
        self.assertEqual(calls, [])
        (self.folder / 'part-1' / 'synthetic-1.zip').unlink()
        details, error, calls = self.run_phase()
        self.assertIn('found 0 times', str(error))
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


if __name__ == '__main__':
    unittest.main()
