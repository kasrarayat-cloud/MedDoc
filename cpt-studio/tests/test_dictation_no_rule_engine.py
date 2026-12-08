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

Lane B's B2, step A2 (Auto mode: the lead's D777, D568, D679; BUILD-PLAN 4.2, 5.2): Auto's pick read,
dictation/note/pick.py, holds no literal collection of words - no tuple, list or set holding a string with a letter in
it, and no dict keyed by one - the shapes a word list, or a table that maps words to a note type, takes. The type is
Fable's read; the module's code is plumbing and guards on ids, so the only strings a collection of it may hold are the
names its request and its answer schema are built of, read from a request and a schema the module itself builds, never
retyped here. Its positive controls: the module as it is passes, the scan having read its keyed dicts; and a planted
word tuple, a planted table keyed by words, a planted set of one word and a planted f-string list each fail it.
"""
from __future__ import annotations

import ast
import os
import shutil
import tempfile
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

from tests import test_no_rule_engine
from tests.test_no_rule_engine import code_number

DICTATION = Path(settings.BASE_DIR) / 'dictation'
# Modules every Dictation tree has from lane F's contract commit on: the scan must have read each of them.
KNOWN = ('access.py', 'apps.py', 'library.py', 'models.py', 'note/prompt.py', 'note/request.py', 'note/stage.py',
         'note/schema.py', 'printzone.py', 'views.py', 'worker.py')
PLANTED = {
    'planted_tools.py': 'COLD_FORCEPS_SNARE_ABLATION = (45380, 45385, 45388)\n',
    'note/planted_pair.py': 'import os\n\n\nPAIR = (12240, 15840)\n',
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
        self.assertEqual(sorted(found), sorted(['planted_tools.py:1', 'note/planted_pair.py:4', 'planted_table.py:1',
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


PICK = DICTATION / 'note' / 'pick.py'
PLANTED_WORDS = {
    'a word tuple': "WORDS = ('colonoscopy', 'polyp')\n",
    'a table keyed by words': "TABLE = {'polyp': 'gi.colonoscopy'}\n",
    'a set of one word': "SEEN = {'cecum'}\n",
    'an f-string list': "MARKS = [f'{SEEN} snare']\n",
}


def worded(node) -> bool:
    """A string literal - plain, or an f-string's own text - holding a letter: a word, or words."""
    if isinstance(node, ast.Constant):
        return isinstance(node.value, str) and any(character.isalpha() for character in node.value)
    if isinstance(node, ast.JoinedStr):
        return any(worded(part) for part in node.values)
    return False


def word_lists(source: str, structure: set) -> tuple:
    """([LINE of each tuple, list or set display holding a worded literal, and of each dict display keyed by a worded
    literal that is not one of ``structure``], how many dict displays keyed by ``structure``'s names alone it read)."""
    found, keyed = [], 0
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)) and any(worded(item) for item in node.elts):
            found.append(node.lineno)
        elif isinstance(node, ast.Dict):
            keys = [key for key in node.keys if key is not None and worded(key)]
            if any(not isinstance(key, ast.Constant) or key.value not in structure for key in keys):
                found.append(node.lineno)
            elif keys:
                keyed += 1
    return found, keyed


def keys_of(value) -> set:
    """Every object key anywhere in ``value``."""
    if isinstance(value, dict):
        return set(value).union(*(keys_of(item) for item in value.values()))
    if isinstance(value, list):
        return set().union(*(keys_of(item) for item in value))
    return set()


class ThePickHoldsNoWordListTests(SimpleTestCase):
    def structure(self) -> set:
        """The names the pick's own request and answer schema are built of: the request it sends (its text form), the
        json_schema form that text form is made from, and the schema it makes, for two made-up types over one made-up
        segment (never a list retyped here)."""
        from types import SimpleNamespace

        from dictation.note import pick
        section = SimpleNamespace(title='Findings')
        types = tuple(SimpleNamespace(id=f'synthetic.type_{at}', kind='visit', title='A synthetic type',
                                      print_title='Synthetic Type', sections=(section,)) for at in (1, 2))
        segments = [{'label': 'S1', 'text': 'Made-up words.'}]
        sent, formed = pick.build(types, segments), pick.schema_form(types, segments)
        schema = pick.answer_schema(tuple(item.id for item in types))
        return keys_of(sent.params) | keys_of(formed.params) | keys_of(schema)

    def test_the_pick_holds_no_tuple_list_set_or_dict_of_words(self):
        structure = self.structure()
        self.assertLessEqual({'model', 'messages', 'output_config', 'properties', 'enum'}, structure)
        found, keyed = word_lists(PICK.read_text(encoding='utf-8'), structure)
        self.assertEqual(found, [], 'a collection of words in dictation/note/pick.py (lines)')
        self.assertGreaterEqual(keyed, 3, 'the scan read the module\'s request and schema dicts')

    def test_each_planted_word_list_fails_the_scan(self):
        structure = self.structure()
        source = PICK.read_text(encoding='utf-8')
        lines = source.count('\n')
        for name, planted in PLANTED_WORDS.items():
            with self.subTest(planted=name):
                found, _keyed = word_lists(source + planted, structure)
                self.assertEqual(found, [lines + 1])
