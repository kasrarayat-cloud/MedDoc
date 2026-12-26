"""The suite in parts (tests/support/parts.py; CPT_STUDIO_CI_PART in scripts/ci/verify-cpt-studio.sh; the matrix in
.github/workflows/cpt-studio.yml): every test that discovery finds runs in exactly one part, and nothing that goes wrong
with a part passes in silence. Planted suites in a folder of their own, the real suite found and not run, the script
with a stand-in for Python: no test here uses a database.

The job that runs everything but the suite runs WorkflowTests and RealSuiteTests again by their ids (release3_pins in
the script): so a part missing from the matrix is seen though these tests were in that very part."""
import argparse
import collections
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.test import SimpleTestCase

from tests.support import parts

ROOT = Path(settings.BASE_DIR)
WORKFLOW = ROOT.parent / '.github' / 'workflows' / 'cpt-studio.yml'
SCRIPT = ROOT.parent / 'scripts' / 'ci' / 'verify-cpt-studio.sh'
RUNNER = 'tests.support.parts.PartRunner'
LINE = re.compile(r'(?m)^CPT Studio Django suite, part (\d+) of (\d+): (\d+) of (\d+) tests, '
                  r'(\d+) of (\d+) modules: (.+)$')


def read_line(output) -> tuple[int, int, int, int, int, int, list]:
    """The one line of a part's run, as a script reads it: part, of how many, tests, of all, modules, of all, names."""
    [found] = LINE.findall(output)
    return *map(int, found[:6]), found[6].split()


def workflow_parts() -> list[str]:
    """The workflow's matrix: what each of its machines is given as CPT_STUDIO_CI_PART."""
    [listed] = re.findall(r'(?m)^        part: \[(.+)\]$', WORKFLOW.read_text(encoding='utf-8'))
    return [part.strip(" '") for part in listed.split(',')]


class RuleTests(SimpleTestCase):
    def test_every_module_is_in_exactly_one_part_whatever_their_number(self):
        modules = parts.test_files()
        self.assertIn('tests.test_suite_parts', modules)
        for count in (1, 2, 6, 7, len(modules), len(modules) + 50):
            with self.subTest(count=count):
                made = parts.parts_of(modules, count)
                self.assertEqual(sorted(made), modules)
                self.assertEqual(set(made.values()), set(range(1, min(count, len(modules)) + 1)))

    def test_a_new_module_has_its_part_and_a_stale_figure_leaves_none_without(self):
        modules = ['tests.test_new', 'tests.test_newer', *parts.test_files()]
        for figures in (parts.SECONDS, {}, {'tests.test_gone_since': 5000, 'tests.test_new': 0, modules[-1]: 100000}):
            with self.subTest(figures=figures), mock.patch.object(parts, 'SECONDS', figures):
                made = parts.parts_of(modules, 6)
                self.assertEqual((set(made), set(made.values())), (set(modules), {1, 2, 3, 4, 5, 6}))

    def test_what_is_no_part_of_a_whole_is_refused(self):
        self.assertEqual([parts.which_part(text) for text in ('1/1', '2/6', '10/12')], [(1, 1), (2, 6), (10, 12)])
        for text in ('0/6', '7/6', '1/0', '-1/6', '6', '/6', '1/', '1/6/2', ' 1/6', '1/6\n', '01/6', 'a/b', 'rest', ''):
            with self.subTest(text=text), self.assertRaises(argparse.ArgumentTypeError):
                parts.which_part(text)


class PlantedSuiteTests(SimpleTestCase):
    """The runner as the script starts it, over a small suite with every way a test can be found: in a folder of its
    own, by a class written in a helper that two modules import, in a class skipped, in a module that skips itself."""

    MODULES = {
        'test_a.py': 'from tests.support.made import MadeTests\n\nclass A(T):\n' + ''.join(
            f'    def test_{n}(self): pass\n' for n in range(5)),
        'test_b.py': 'from tests.support.made import MadeTests\n\nclass B(T):\n    def test_b(self): pass\n',
        'test_c.py': 'class C(T):\n    def test_c(self): pass\n\nclass D(T):\n    def test_d(self): pass\n',
        'test_d.py': '@unittest.skip("planted")\nclass E(T):\n    def test_e(self): pass\n',
        'test_e.py': 'raise unittest.SkipTest("planted")\n',
        'deeper/test_f.py': 'class F(T):\n    def test_f(self): pass\n',
        'support/made.py': 'class MadeTests(T):\n    def test_made(self): pass\n',
    }

    def setUp(self):
        super().setUp()
        self.folder = Path(tempfile.mkdtemp(prefix='suite-parts-'))
        self.addCleanup(shutil.rmtree, self.folder)
        for name in ('tests/support', 'tests/deeper'):
            (self.folder / name).mkdir(parents=True)
            (self.folder / name / '__init__.py').touch()
        (self.folder / 'tests' / '__init__.py').touch()
        shutil.copy(parts.__file__, self.folder / 'tests' / 'support' / 'parts.py')
        (self.folder / 'planted_settings.py').write_text("SECRET_KEY = 'synthetic'\n", encoding='utf-8')
        for name, text in self.MODULES.items():
            self.plant(name, text)

    def plant(self, name, text):
        (self.folder / 'tests' / name).write_text(f'import unittest\nfrom unittest import TestCase as T\n\n{text}',
                                                  encoding='utf-8')

    def run_suite(self, *options, **env):
        """(exit code, what it said, the ids of the tests it ran or skipped) of one run of the planted suite."""
        around = {name: value for name, value in os.environ.items() if name != 'PYTHONUNBUFFERED'}  # as on GitHub
        done = subprocess.run(
            [sys.executable, '-B', '-m', 'django', 'test', 'tests', '--noinput', '-v', '2', *options], cwd=self.folder,
            env={**around, 'DJANGO_SETTINGS_MODULE': 'planted_settings', 'PYTHONPATH': str(self.folder), **env},
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=120)
        return done.returncode, done.stdout, re.findall(r'(?m)^[\w.]+ \(([\w.]+)\) \.\.\. ', done.stdout)

    def part(self, text, **env):
        return self.run_suite('--testrunner', RUNNER, '--part', text, **env)

    def test_the_parts_add_up_to_the_whole_and_each_says_what_it_ran(self):
        code, said, whole = self.run_suite()
        self.assertEqual((code, len(whole), len(set(whole))), (0, 12, 12), said)
        ran, named, made = collections.Counter(), collections.Counter(), []
        for number in (1, 2, 3):
            code, said, ids = self.part(f'{number}/3')
            self.assertEqual(code, 0, said)
            part, count, tests, all_tests, modules, all_modules, names = read_line(said)
            self.assertEqual((part, count, tests, all_tests), (number, 3, len(ids), 12), said)
            self.assertEqual((modules, all_modules), (len(names), 7), said)
            self.assertIn('Found 12 test(s).', said)  # Django's own count of the whole, beside the part's
            self.assertLess(said.index('of 12 tests'), said.index(' ... '), 'the line comes before any test')
            ran.update(ids)
            named.update(names)
            made.append(names)
        self.assertEqual(ran, collections.Counter(whole))
        self.assertEqual(named, collections.Counter(['tests.deeper.test_f', 'tests.support.made', *(
            f'tests.test_{letter}' for letter in 'abcde')]))
        self.assertIn('tests.support.made', made[0])  # a class of no test file: part 1's

    def test_a_module_that_cannot_be_imported_fails_its_own_part(self):
        self.plant('test_a_broken.py', 'import a_module_nobody_wrote\n')
        ends = {number: self.part(f'{number}/3') for number in (1, 2, 3)}
        self.assertEqual([code for code, _, _ in ends.values()], [0, 0, 1])
        self.assertIn('tests.test_a_broken', read_line(ends[3][1])[-1])
        self.assertIn('Failed to import test module: tests.test_a_broken', ends[3][1])
        self.assertIn('FAILED (errors=1', ends[3][1])

    def test_a_module_whose_tests_one_machine_does_not_find_moves_no_other(self):
        self.plant('test_a_here.py', 'import os\n\nif not os.environ.get("NOT_HERE"):\n    class H(T):\n'
                                     '        def test_h(self): pass\n')
        _, _, whole = self.run_suite()
        ran = [*self.part('1/3', NOT_HERE='yes')[2], *self.part('2/3')[2], *self.part('3/3')[2]]
        self.assertEqual(sorted(ran), sorted(whole))

    def test_a_part_that_has_no_test_or_is_none_fails_and_runs_nothing(self):
        for options, words in ((['--part', '8/8'], 'Part 8 of 8 has none of the 12 tests found.'),
                               (['--part', '4/3'], "'4/3' is no part K/N with K from 1 to N"),
                               (['--part', ''], "'' is no part K/N with K from 1 to N"),
                               ([], 'the following arguments are required: --part')):
            with self.subTest(options=options):
                code, said, ids = self.run_suite('--testrunner', RUNNER, *options)
                self.assertNotEqual(code, 0, said)
                self.assertIn(words, said)
                self.assertEqual((ids, 'Ran ' in said), ([], False), said)


class RealSuiteTests(SimpleTestCase):
    FIND = '''
import contextlib, io, json, sys
import django
django.setup()
from django.test.runner import DiscoverRunner
from django.test.utils import iter_test_cases, setup_test_environment
from tests.support.parts import PartRunner, module_of
setup_test_environment()
def found(runner):
    with contextlib.redirect_stdout(io.StringIO()) as said:
        suite = list(iter_test_cases(runner.build_suite(['tests'])))
    return [[module_of(test), test.id()] for test in suite], said.getvalue()
json.dump([found(DiscoverRunner())[0], {
    count: [found(PartRunner(part=(part, int(count)))) for part in range(1, int(count) + 1)] for count in sys.argv[1:]
}], sys.stdout)
'''

    def test_every_test_found_is_in_exactly_one_part(self):
        """The whole as Django's own runner finds it, against what the parts' runner keeps of it: for the parts of the
        workflow and for other numbers of them. Found in a process of its own, as each part's is."""
        counts = {1, 7, len(workflow_parts()) - 1 if WORKFLOW.is_file() else 6}
        done = subprocess.run([sys.executable, '-B', '-c', self.FIND, *map(str, sorted(counts))], cwd=ROOT,
                              env={**os.environ, 'DJANGO_SETTINGS_MODULE': 'cptstudio.settings'},
                              capture_output=True, text=True, timeout=600)
        self.assertEqual(done.returncode, 0, done.stderr[-4000:])
        whole, made = json.loads(done.stdout)
        modules = {module for module, _ in whole}
        self.assertGreater(len(whole), 5000)
        for count, runs in made.items():
            with self.subTest(count=count):
                held = [test for tests, _ in runs for test in tests]
                self.assertEqual(collections.Counter(map(tuple, held)), collections.Counter(map(tuple, whole)))
                in_parts = collections.Counter(module for tests, _ in runs for module in {name for name, _ in tests})
                self.assertEqual(in_parts, collections.Counter(modules))  # no module in two parts
                for number, (tests, said) in enumerate(runs, 1):
                    kept = {tuple(test) for test in tests}
                    self.assertEqual(tests, [test for test in whole if tuple(test) in kept])  # in Django's order
                    names = sorted({module for module, _ in tests})
                    self.assertEqual(read_line(said), (number, int(count), len(tests), len(whole), len(names),
                                                       len(modules), names))
        print(f'\nCPT Studio Django suite, the whole: {len(whole)} tests in {len(modules)} modules', flush=True)


class WorkflowTests(SimpleTestCase):
    def test_the_workflow_runs_each_part_once_and_the_rest_and_lets_none_be_skipped(self):
        if not WORKFLOW.is_file():
            self.skipTest('the tree holds no .github folder here, so there is no workflow to read')
        text = WORKFLOW.read_text(encoding='utf-8')
        given = workflow_parts()
        count = len(given) - 1
        self.assertGreaterEqual(count, 1)
        self.assertEqual(sorted(given), sorted(['rest', *(f'{part}/{count}' for part in range(1, count + 1))]))
        for line in ('      fail-fast: false', '      CPT_STUDIO_CI_PART: ${{ matrix.part }}',
                     '        run: bash scripts/ci/verify-cpt-studio.sh'):
            self.assertEqual(text.splitlines().count(line), 1, line)
        # nothing takes a part out of the matrix, skips one or lets one fail unseen
        self.assertEqual(re.findall(r'(?m)^[ -]+(?:if|include|exclude|continue-on-error) *:.*$', text), [])


class ScriptTests(SimpleTestCase):
    """verify-cpt-studio.sh with a stand-in for Python that writes down how it is called and says what a run of tests
    would: which commands each value of CPT_STUDIO_CI_PART gives."""

    CHECKS = ['manage.py check', 'manage.py makemigrations --check --dry-run']
    WHOLE = 'manage.py test tests --noinput'
    FIRST_PINS = 'manage.py test tests.test_request_identity --noinput -v 2'  # what the script runs after the suite

    def run_script(self, part, says='Ran 9 tests in 0.1s\n\nOK (skipped=1)', exits=0):
        """(exit code, what it said, the stand-in's calls)."""
        if not SCRIPT.is_file():
            self.skipTest('the tree holds no scripts folder here, so there is no script to run')
        folder = Path(tempfile.mkdtemp(prefix='suite-parts-'))
        self.addCleanup(shutil.rmtree, folder)
        (folder / 'says').write_text(says + '\n', encoding='utf-8')
        stand_in = folder / 'python'
        stand_in.write_text(f'#!/bin/sh\necho "${{CPT_STUDIO_CI_PART-}}$*" >> {folder}/calls\ncat {folder}/says\n'
                            f'exit {exits}\n', encoding='utf-8')
        stand_in.chmod(0o700)
        env = {name: value for name, value in os.environ.items() if not name.startswith('CPT_STUDIO_')}
        env |= {'CPT_STUDIO_CI_PYTHON': str(stand_in), 'CPT_STUDIO_SECRET_KEY': 'synthetic',
                'CPT_STUDIO_DB_PASSWORD': 'synthetic'}
        if part is not None:
            env['CPT_STUDIO_CI_PART'] = part
        done = subprocess.run(['bash', str(SCRIPT)], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              text=True, timeout=60)
        return done.returncode, done.stdout, (folder / 'calls').read_text(encoding='utf-8').splitlines()

    def test_the_rest_runs_by_name_the_two_tests_that_hold_the_parts_to_the_whole(self):
        if not SCRIPT.is_file():
            self.skipTest('the tree holds no scripts folder here, so there is no script to run')
        script = SCRIPT.read_text(encoding='utf-8')
        pins = script[script.index('\nrelease3_pins=(\n'):script.index('\nrequire_release3_pins() {')].splitlines()
        for name in ('WorkflowTests.test_the_workflow_runs_each_part_once_and_the_rest_and_lets_none_be_skipped',
                     'RealSuiteTests.test_every_test_found_is_in_exactly_one_part'):
            self.assertIn(f'  tests.test_suite_parts.{name}', pins)

    def test_a_part_is_that_part_of_the_suite_and_nothing_else(self):
        code, said, calls = self.run_script('2/6')
        self.assertEqual((code, calls), (0, [f'{self.WHOLE} --testrunner {RUNNER} --part 2/6']), said)

    def test_a_part_that_fails_or_shows_no_test_run_fails(self):
        for says, exits in (('Ran 9 tests in 0.1s\n\nFAILED (failures=1)', 1), ('', 0),
                            ('Ran 0 tests in 0.0s\n\nNO TESTS RAN', 0), ('Ran 9 tests in 0.1s\n\nOK (skipped=9)', 0)):
            with self.subTest(says=says):
                code, said, calls = self.run_script('2/6', says, exits)
                self.assertEqual((code, len(calls)), (1, 1), said)

    def test_the_rest_is_everything_but_the_suite_and_no_part_named_is_everything(self):
        """The stand-in names no pinned test, so the script ends at its first pins, in either case."""
        for part, suite in (('rest', []), (None, [self.WHOLE]), ('', [self.WHOLE])):
            with self.subTest(part=part):
                code, said, calls = self.run_script(part)
                self.assertEqual((code, calls), (1, [*self.CHECKS, *suite, self.FIRST_PINS]), said)
                self.assertIn('The request identity pin (R2-3)', said)
