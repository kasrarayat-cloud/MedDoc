"""Release 3.2 (D503; the owner's D499): the CMS files the second check's reference facts read, pinned in ops/install.py's
CMS_FACTS_FILES as REFERENCE_FILES pins its two - each file's name, size and sha256, its kind, release and window, and
its own link on CMS's public page - and cms_facts_command, which gives each the importer's command with every pin by
argument.

Held here: every 2026 quarter of each kind, the windows tiling the year with no gap and no overlap; the 2026-Q4 MUE
table is REFERENCE_FILES' own file, the same pins; every link is an https file link on www.cms.gov, its name the file's;
every kind is one the importer knows (studio/reference/importers.py, read as source: no Django is imported here) and
every release one its release pattern accepts; no NCCI PTP edit file is pinned (CMS serves them only through the AMA's
click-through agreement, which is the owner's to accept: D503's record); and the command carries each pin. No file is
read and nothing reaches the network.

Run from cpt-studio/:  python3 -B -m unittest discover -s ops -p 'test_*.py' -v
"""
import ast
import re
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install  # noqa: E402

APP_ROOT = Path(__file__).resolve().parents[1]
IMPORTERS = APP_ROOT / 'studio' / 'reference' / 'importers.py'
FIELDS = {'kind', 'release', 'effective_start', 'effective_end', 'name', 'size', 'sha256', 'url'}
QUARTERS = (('2026-01-01', '2026-03-31'), ('2026-04-01', '2026-06-30'), ('2026-07-01', '2026-09-30'),
            ('2026-10-01', '2026-12-31'))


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
        names = [pinned['name'] for pinned in install.CMS_FACTS_FILES]
        self.assertEqual(len(names), len(set(names)))
        shas = [pinned['sha256'] for pinned in install.CMS_FACTS_FILES]
        self.assertEqual(len(shas), len(set(shas)))

    def test_each_kind_has_every_2026_quarter_and_no_window_overlaps_another_of_its_kind(self):
        kinds = {}
        for pinned in install.CMS_FACTS_FILES:
            kinds.setdefault(pinned['kind'], []).append((pinned['effective_start'], pinned['effective_end']))
        self.assertEqual(set(kinds), {'cms-mue-practitioner', 'cms-hcpcs-modifiers'})
        for kind, windows in kinds.items():
            with self.subTest(kind=kind):
                self.assertEqual(sorted(windows), list(QUARTERS))
                for (_, end), (start, _) in zip(sorted(windows), sorted(windows)[1:]):
                    self.assertEqual(date.fromisoformat(end) + timedelta(days=1), date.fromisoformat(start))

    def test_the_q4_mue_table_is_reference_files_own(self):
        q4 = [pinned for pinned in install.CMS_FACTS_FILES
              if pinned['kind'] == 'cms-mue-practitioner' and pinned['release'] == '2026-Q4']
        self.assertEqual(len(q4), 1)
        reference = install.REFERENCE_FILES['cms-mue-practitioner']
        for field in ('name', 'size', 'sha256', 'release', 'effective_start', 'effective_end', 'url'):
            with self.subTest(field=field):
                self.assertEqual(q4[0][field], reference[field])

    def test_the_kinds_and_releases_are_ones_the_importer_takes_and_no_ptp_file_is_pinned(self):
        literals = importer_literals('PTP', 'HCPCS_MODIFIERS', 'RELEASE')
        self.assertEqual(literals['PTP'], 'cms-ptp-practitioner')
        self.assertEqual(literals['HCPCS_MODIFIERS'], 'cms-hcpcs-modifiers')
        release = re.compile(literals['RELEASE'])
        for pinned in install.CMS_FACTS_FILES:
            with self.subTest(name=pinned['name']):
                self.assertIn(pinned['kind'], ('cms-mue-practitioner', literals['HCPCS_MODIFIERS']))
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


if __name__ == '__main__':
    unittest.main()
