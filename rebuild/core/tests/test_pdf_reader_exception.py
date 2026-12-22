"""Why this application may stay at pypdf 6.21.4 while an advisory against it is open (CPT Studio's rulings R52-2 and
R53-3).

CVE-2026-150312 (GHSA-vxwm-8m4v-3m2w, published 2026-12-22): a crafted PDF makes pypdf before 7.2.0 take much memory.
documents/engine.py was proved on 6.21.x (docs/rebuild/pypdf-6.21.4.md), and an uploaded PDF is opened in one place
alone, documents/worker.py, after isolate() has limited it, so such a file can take no more than that limit. The
exception in the dependency audit goes with that pin; a wider limit, another reader of an uploaded PDF or another
exception fails here. Read as code (ast): a comment, a docstring or a lower limit changes nothing. Kept among these
tests because they run on every pull request, and CPT Studio's own only on those that touch it.
"""

import ast
import os
import re
from pathlib import Path

from django.test import SimpleTestCase

REBUILD = Path(__file__).resolve().parents[2]
DOCUMENTS = REBUILD / 'documents'


def code(path):
    return ast.parse(path.read_text(encoding='utf-8'))


def body(tree, name):
    """The statements of the module's one function ``name``, without its docstring."""
    found = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == name]
    assert len(found) == 1, name
    said = ast.get_docstring(found[0]) is not None
    return found[0].body[said:]


def names(node):
    return {getattr(part, 'id', getattr(part, 'attr', None)) for part in ast.walk(node)
            if isinstance(part, (ast.Name, ast.Attribute))}


def imports(tree):
    """(module's last part, name, name it is given here) of every import, wherever it stands and however it is written;
    a module imported whole has the name None."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                parts = alias.name.split('.')
                yield parts[0] if parts[0] == 'pypdf' else parts[-1], None, alias.asname
        elif isinstance(node, ast.ImportFrom):
            module = (node.module or '').split('.')
            for alias in node.names:
                if module[0] == 'pypdf':
                    yield 'pypdf', alias.name, alias.asname
                elif alias.name == 'engine' and module[-1] in ('', 'documents'):
                    yield 'engine', None, alias.asname
                else:
                    yield module[-1], alias.name, alias.asname


def leads_to_pypdf(tree):
    """The engine's own functions that use pypdf, or one that does."""
    own = {alias.asname or alias.name for node in tree.body if isinstance(node, ast.ImportFrom)
           and (node.module or '').split('.')[0] == 'pypdf' for alias in node.names}
    functions = {node.name: names(node) for node in tree.body if isinstance(node, ast.FunctionDef)}
    found = set()
    while True:
        more = {name for name, used in functions.items() if name not in found and used & (own | found)}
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

    def test_the_worker_is_limited_before_it_reads_anything(self):
        limits = [ast.unparse(statement) for statement in body(code(DOCUMENTS / 'sandbox.py'), 'isolate')[:2]]
        memory = re.fullmatch(r'resource\.setrlimit\(resource\.RLIMIT_AS, \((\d+) \* 1024 \* 1024,\) \* 2\)', limits[0])
        seconds = re.fullmatch(r'resource\.setrlimit\(resource\.RLIMIT_CPU, \((\d+), (\d+)\)\)', limits[1])
        self.assertTrue(memory and seconds, limits)  # the first two things isolate() does, under no condition
        self.assertLessEqual(int(memory[1]), 512)
        self.assertLessEqual(max(map(int, seconds.groups())), 12)
        worker = code(DOCUMENTS / 'worker.py')
        self.assertEqual([row for row in imports(worker) if row[0] == 'sandbox'], [('sandbox', 'isolate', None)])
        named, held, *rest = body(worker, 'main')
        self.assertEqual(ast.unparse(named), 'workspace = Path(sys.argv[1]).resolve()')
        self.assertIsInstance(held, ast.Try)
        self.assertEqual([ast.unparse(statement) for statement in held.body], ['isolate(workspace)'])
        self.assertTrue(held.handlers and not held.orelse and not held.finalbody)
        for handler in held.handlers:  # no sandbox: the child ends
            self.assertIsInstance(handler.body[-1], ast.Return)
        self.assertEqual(ast.unparse(worker).count('isolate'), 2)  # the import and that call: nothing binds it again
        self.assertEqual(sum(ast.unparse(statement).count('process(') for statement in rest), 1)
        self.assertEqual(ast.unparse(worker).count('process('), 1)

    def test_nothing_else_opens_an_uploaded_pdf(self):
        engine = code(DOCUMENTS / 'engine.py')
        opens = leads_to_pypdf(engine)
        self.assertEqual(opens & {'process', 'pdf_inspect', 'pdf_check'}, {'process', 'pdf_inspect', 'pdf_check'})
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
                for module, taken, _given in imports(code(path)):
                    if module == 'pypdf':
                        readers.add(path.relative_to(REBUILD).as_posix())
                    elif module == 'engine' and (taken is None or taken == '*' or taken in opens):
                        users.add((path.relative_to(REBUILD).as_posix(), taken))
        self.assertGreater(read, 150)
        self.assertEqual(readers, {'documents/engine.py',  # the one reader of an uploaded PDF
                                   'documents/qualification.py'})  # an operator's tool: reads the PDFs it made itself
        self.assertEqual(users, {('documents/worker.py', 'process')})  # the bounded child
