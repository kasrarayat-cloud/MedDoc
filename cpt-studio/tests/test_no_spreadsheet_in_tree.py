"""No spreadsheet is ever part of the tree (owner direction D437; EXCEL-SPEC X-12, D-X-25): the approved report's Excel
file is a filled export, PHI by posture whether synthetic or not (AGENTS.md, close-out hygiene), so no file of a
spreadsheet type - xlsx, xlsm, xltx, ods or fods, in any case - is in cpt-studio/, and scripts/hooks/pre-commit refuses to
add one. The walk skips what the tree's other walk skips (tests/test_cux_client_contract.py, imported, never retyped),
the sealed acceptance folder among them, and reads names only, never a file's contents."""
import os
import tempfile
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

from tests.test_cux_client_contract import NOT_THE_TREES_OWN_FILES, SEALED_FOLDERS

ROOT = Path(settings.BASE_DIR)
SPREADSHEET_TYPES = ('.xlsx', '.xlsm', '.xltx', '.ods', '.fods')


def names_in(root) -> list:
    """Every file's name under ``root``, relative, as the tree's other walk lists them: names only."""
    found = []
    for folder, dirs, files in os.walk(root):
        dirs[:] = sorted(name for name in dirs if name not in NOT_THE_TREES_OWN_FILES | SEALED_FOLDERS)
        found += [(Path(folder) / name).relative_to(root).as_posix() for name in files]
    return sorted(found)


def spreadsheets_in(root) -> list:
    """Every file under ``root`` whose name ends with a spreadsheet type, in any case."""
    return [name for name in names_in(root) if name.lower().endswith(SPREADSHEET_TYPES)]


class NoSpreadsheetInTheTreeTests(SimpleTestCase):
    def test_the_walk_finds_a_spreadsheet_whatever_its_case(self):
        # the control, outside the tree: the same walk over a scratch folder of empty files must find each one
        with tempfile.TemporaryDirectory() as scratch:
            for name in ('walk-good.Xlsx', 'macro.XLSM', 'template.xltx', 'readback.ODS', 'flat.fods', 'notes.txt',
                         'data.csv', 'report.pdf'):
                (Path(scratch) / name).touch()
            (Path(scratch) / 'nested').mkdir()
            (Path(scratch) / 'nested' / 'copy.xlsx').touch()
            self.assertEqual(spreadsheets_in(scratch), ['flat.fods', 'macro.XLSM', 'nested/copy.xlsx', 'readback.ODS',
                                                        'template.xltx', 'walk-good.Xlsx'])

    def test_no_spreadsheet_is_in_the_tree(self):
        seen = set(names_in(ROOT))
        self.assertLessEqual({'studio/physician_xlsx.py', 'studio/exports.py', 'tests/test_physician_xlsx.py'}, seen)
        self.assertFalse([name for name in seen if name.startswith('docs/gemini-migration/acceptance-a1/')])
        self.assertEqual(spreadsheets_in(ROOT), [])
