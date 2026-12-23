"""Why this application may stay at pypdf 6.21.4 while an advisory against it is open (CPT Studio's rulings R52-2 and
R53-3).

CVE-2026-150312 (GHSA-vxwm-8m4v-3m2w, published 2026-12-22): a crafted PDF makes pypdf before 7.2.0 take much memory.
documents/engine.py was proved on 6.21.x (docs/rebuild/pypdf-6.21.4.md), and an uploaded PDF is opened in one place
alone, documents/worker.py, after isolate() has limited it, so such a file can take no more than that limit. The
exception in the dependency audit goes with that pin; a wider limit, another reader of an uploaded PDF or another
exception fails here. The limits are read from isolate() as it runs, the rest from the code (ast): a comment, a
docstring or a lower limit changes nothing. Kept among these tests because they run on every pull request, and CPT
Studio's own only on those that touch it.
"""

import ast
import os
import re
import resource
from pathlib import Path
from unittest import mock

from django.test import SimpleTestCase

from documents import sandbox

REBUILD = Path(__file__).resolve().parents[2]
DOCUMENTS = REBUILD / 'documents'


def code(path):
    return ast.parse(path.read_text(encoding='utf-8'))


def names(node):
    return {getattr(part, 'id', getattr(part, 'attr', None)) for part in ast.walk(node)
            if isinstance(part, (ast.Name, ast.Attribute))}


def mentions(tree, name):
    """How often the code names ``name``: a variable, an attribute, a definition, an argument, an import, or a string
    that is that name and nothing else (getattr's)."""
    return sum(name in [getattr(part, field, None) for field in ('id', 'attr', 'name', 'asname', 'arg', 'value')]
               for part in ast.walk(tree))


def imports(tree):
    """(module's last part, name) of every import, wherever it stands and however it is written; a module imported whole
    has the name None."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                parts = alias.name.split('.')
                yield parts[0] if parts[0] == 'pypdf' else parts[-1], None
        elif isinstance(node, ast.ImportFrom):
            module = (node.module or '').split('.')
            for alias in node.names:
                if module[0] == 'pypdf':
                    yield 'pypdf', alias.name
                elif module[-1] in ('', 'documents'):
                    yield alias.name, None
                else:
                    yield module[-1], alias.name


def leads_to_pypdf(tree):
    """What the engine defines - functions, classes, tables - that uses pypdf, or uses one that does."""
    own = {alias.asname or alias.name for node in tree.body if isinstance(node, ast.ImportFrom)
           and (node.module or '').split('.')[0] == 'pypdf' for alias in node.names}
    defined = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            defined[node.name] = names(node)
        elif isinstance(node, ast.Assign):
            defined.update({name: names(node.value) for target in node.targets for name in names(target)})
    found = set()
    while True:
        more = {name for name, used in defined.items() if name not in found and used & (own | found)}
        if not more:
            return found
        found |= more


class PdfReaderExceptionTests(SimpleTestCase):
    def test_the_audit_sets_aside_two_advisories_by_name_while_the_pin_is_the_one_they_are_about(self):
        pins = [line for line in (REBUILD / 'requirements.txt').read_text(encoding='utf-8').splitlines()
                if line.startswith(('pypdf==', 'pillow=='))]
        self.assertEqual(pins, ['pillow==13.0.0', 'pypdf==6.21.4'])
        steps = '\n'.join(line for line in (REBUILD.parent / '.github' / 'workflows' / 'test.yml').read_text(
            encoding='utf-8').splitlines() if not line.lstrip().startswith('#'))
        self.assertEqual(steps.count('pip_audit'), 1)
        self.assertEqual(re.findall(r'--ignore-vuln[\s\\=]+(\S+)', steps), ['CVE-2026-137940', 'CVE-2026-150312'])

    def test_isolate_sets_the_limits_before_anything_else(self):
        asked = []
        with (mock.patch.object(sandbox.resource, 'setrlimit', lambda *limit: asked.append(limit)),
              mock.patch.object(sandbox.ctypes, 'CDLL', side_effect=InterruptedError)):  # its next step
            with self.assertRaises(InterruptedError):
                sandbox.isolate('/nowhere')
        for kind, most in ((resource.RLIMIT_AS, 512 * 1024 * 1024), (resource.RLIMIT_CPU, 12)):
            limits = [limit for what, pair in asked if what == kind for limit in pair]
            self.assertTrue(limits and all(0 < limit <= most for limit in limits), asked)  # -1 is no limit

    def test_the_worker_is_limited_before_it_reads_a_document(self):
        worker = code(DOCUMENTS / 'worker.py')
        steps = [node for node in worker.body if isinstance(node, ast.FunctionDef) and node.name == 'main'][0].body
        held = [place for place, step in enumerate(steps) if isinstance(step, ast.Try)
                and [ast.unparse(line) for line in step.body] == ['isolate(workspace)']]
        self.assertEqual(len(held), 1)  # a step of main() itself, under no condition
        tried, after = steps[held[0]], steps[held[0] + 1:]
        self.assertTrue(tried.handlers and not tried.orelse and not tried.finalbody)
        for handler in tried.handlers:  # no sandbox: the child ends
            self.assertIsInstance(handler.body[-1], ast.Return)
        self.assertEqual(sum(mentions(step, 'process') for step in after), 1)
        # each is imported and used that once: nothing else runs or replaces it
        self.assertEqual((mentions(worker, 'process'), mentions(worker, 'isolate')), (2, 2))
        self.assertIn(('sandbox', 'isolate'), set(imports(worker)))
        self.assertIn(('engine', 'process'), set(imports(worker)))

    def test_nothing_else_opens_an_uploaded_pdf(self):
        opens = leads_to_pypdf(code(DOCUMENTS / 'engine.py'))
        self.assertLessEqual({'process', 'pdf_inspect', 'pdf_check'}, opens)
        # what the web calls: Word alone
        self.assertFalse(opens & {'docx_inspect', 'structure', 'answer_constraint_error'})
        readers, users, read = set(), set(), 0
        for where, folders, files in os.walk(REBUILD):  # but the tests: the folders tests/, tests.py and test_*.py
            folders[:] = [name for name in folders
                          if name not in {'.venv', 'node_modules', '__pycache__', '.runtime', 'tests'}]
            for name in files:
                if not name.endswith('.py') or name == 'tests.py' or name.startswith('test_'):
                    continue
                read += 1
                path = Path(where) / name
                tree, said = code(path), path.relative_to(REBUILD).as_posix()
                taken = set(imports(tree))
                if any(module == 'pypdf' for module, _name in taken):
                    readers.add(said)
                if said == 'documents/engine.py':
                    continue
                users |= {(said, name) for name in opens - {'process'} if mentions(tree, name)}
                users |= {(said, f'{module}.{name}') for module, name in taken
                          if (module, name) == ('engine', 'process') or name == '*' and module == 'engine'
                          or module in ('worker', 'qualification') and said.partition('/')[0] != 'ops'}
                users |= {(said, 'engine.process') for part in ast.walk(tree) if isinstance(part, ast.Attribute)
                          and part.attr == 'process' and re.search(r'\b(?:engine|worker)\b', ast.unparse(part.value))}
        self.assertGreater(read, 150)
        self.assertEqual(readers, {'documents/engine.py',  # the one reader of an uploaded PDF
                                   'documents/qualification.py'})  # an operator's tool: reads the PDFs it made itself
        self.assertEqual(users, {('documents/worker.py', 'engine.process')})  # the bounded child
