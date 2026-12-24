"""No code table under dictation/ (lane T, T1; DS-27; SPEC 2.4; D441, D358: the earlier engine is not built again).

tests/test_no_rule_engine.py scans only studio/ (its STUDIO root). This module scans every module under dictation/ with
that test's own `code_number` (imported, never retyped), so "a literal that reads as a CPT code" means one thing in
both places. It reads the shapes a code table takes: a tuple, list or set holding a code-shaped literal (the house
test's shapes), and a dict with one as a key or a value (a table keyed by code, or mapping words such as a tool to a
code: SPEC 3.7's "the tool picks the code" sentence is documentation, never data). Migrations are skipped, as the house
test skips studio's. A number that is not a code (a token limit, a sample rate) is named by a constant, never written
as a literal inside a collection.

Its positive controls: the scan must have read every module under dictation/ (so a scan that reads nothing cannot pass),
and a planted (45380, 45385, 45388) and a planted (12240, 15840), each in a module under a copy of dictation/, must
fail it, with a planted dict and a planted list of code strings beside them.
"""
from __future__ import annotations

import ast
import json
import os
import re
import shutil
import tempfile
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

from tests import test_no_rule_engine
from tests.test_no_rule_engine import code_number

DICTATION = Path(settings.BASE_DIR) / 'dictation'
# Modules every Dictation tree has from lane F's contract commit on: the scan must have read each of them.
KNOWN = ('access.py', 'agents/instructions.py', 'agents/note.py', 'agents/steps.py', 'apps.py', 'compose.py', 'library.py',
         'models.py', 'printzone.py', 'views.py', 'views_note.py', 'worker.py')
CODE = re.compile(r'\b(?:\d{5}|[A-Z]\d{4}|\d{4}[A-Z])\b')  # the shape of a CPT or an HCPCS code
PLANTED = {
    'planted_tools.py': 'COLD_FORCEPS_SNARE_ABLATION = (45380, 45385, 45388)\n',
    'agents/planted_pair.py': 'import os\n\n\nPAIR = (12240, 15840)\n',
    'planted_table.py': 'TOOL_CODES = {"cold forceps": 45380}\n',
    'planted_strings.py': 'def codes():\n    return ["45385", "45388"]\n',
}


def code_tables(root: Path):
    """([FILE:LINE of each collection holding a code-shaped literal], [every module read]) for ``root``."""
    found, scanned = [], []
    for path in sorted(root.rglob('*.py')):
        relative = path.relative_to(root)
        if 'migrations' in relative.parts:
            continue
        scanned.append(relative.as_posix())
        for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
            if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
                items = list(node.elts)
            elif isinstance(node, ast.Dict):
                items = [key for key in node.keys if key is not None] + list(node.values)
            else:
                continue
            if any(code_number(item) for item in items):
                found.append(f'{relative.as_posix()}:{node.lineno}')
    return found, scanned


def modules_under(root: Path):
    """Every .py file under ``root`` outside migrations, found without the scan's own walk."""
    names = []
    for folder, directories, files in os.walk(root):
        directories[:] = [name for name in directories if name != 'migrations']
        names += [Path(folder, name).relative_to(root).as_posix() for name in files if name.endswith('.py')]
    return sorted(names)


class NoCodeTableInDictationTests(SimpleTestCase):
    def test_no_module_under_dictation_holds_a_table_of_codes(self):
        found, scanned = code_tables(DICTATION)
        self.assertEqual(found, [])
        # the scan read every module (a scan blind to dictation/ reads none of these and finds nothing)
        self.assertEqual(scanned, modules_under(DICTATION))
        self.assertTrue(set(KNOWN) <= set(scanned), sorted(set(KNOWN) - set(scanned)))
        self.assertGreaterEqual(len(scanned), 30)

    def test_each_planted_table_in_a_module_under_dictation_fails_the_scan(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        copy = Path(folder.name) / 'dictation'
        shutil.copytree(DICTATION, copy, ignore=shutil.ignore_patterns('__pycache__'))
        self.assertEqual(code_tables(copy)[0], [])  # the control: the copy as it is passes
        for name, source in PLANTED.items():
            (copy / name).write_text(source, encoding='utf-8')
        found, scanned = code_tables(copy)
        self.assertTrue(set(PLANTED) <= set(scanned))
        self.assertEqual(sorted(found), sorted(['planted_tools.py:1', 'agents/planted_pair.py:4', 'planted_table.py:1',
                                               'planted_strings.py:2']))

    def test_the_scan_uses_the_house_tests_own_code_number(self):
        self.assertIs(code_number, test_no_rule_engine.code_number)
        defined = {node.name for node in ast.walk(ast.parse(Path(__file__).read_text(encoding='utf-8')))
                   if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
        self.assertNotIn(code_number.__name__, defined)  # imported, never retyped
        # what code_number reads as a code, and the numbers Dictation's own modules name by constants
        for literal, is_code in (('45385', True), ('4538', False), (45385, True), (10000, True), (9999, False),
                                 (100000, False), (True, False)):
            with self.subTest(literal=literal):
                self.assertEqual(code_number(ast.Constant(literal)), is_code)


class NoCodeInTheLibraryTests(SimpleTestCase):
    def test_no_document_of_the_library_holds_a_billing_code(self):
        """The writer reads a type's outline: a code in it would reach a note, and the AMA's codes are licensed. Only a
        file's ``basis``, which no agent reads, names its sources' numbers."""
        read = 0
        for path in sorted((DICTATION / 'notetypes').glob('*.json')):
            for kind in json.loads(path.read_text(encoding='utf-8'))['types']:
                self.assertTrue(kind.pop('basis'))
                self.assertIsNone(CODE.search(json.dumps(kind)), (path.name, kind['id']))
                read += 1
        self.assertGreaterEqual(read, 500)
        self.assertTrue(CODE.search('removed (45385)') and CODE.search('J1100') and CODE.search('0421T'))
