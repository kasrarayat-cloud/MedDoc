"""Release 3 (FEATURES-SPEC R3-1; D-F-8, D-F-55; D-X-45, D-X-92): its four settings, and the scope of its two features.

studio.features.for_workspace: for each of the seven specialties with the switches off, on and mixed; the scope's own
list deciding (any specialty listed, never gastroenterology by name), as whole slugs (never a part, a prefix or a suffix
of one, nor one in another case); the scope ('all',) - what release 3 installs (the owner's D459, the lead's D-X-92) -
giving the switches' values in every workspace that has a category, the seven specialties, the test package's own
category and one added later, whose slug no list holds, with no statement; a workspace with no category, outside either
scope; the test package's own category, which is outside every scope of slugs; the category's slug and nothing else
read (the workspace's name, its closed and synthetic marks and the category's name change nothing); no statement of its
own when the category is loaded with the workspace, and the category's row alone when it is not; a value settings.py
never gives refused (a switch, a scope's shape and its content, 'all' beside a slug, in another case, spaced or beside
an empty member), and every scope it gives answered.

Ruling R1 (the owner's D960): studio.features.anesthesia_for, the one reader of whether a workspace is an anesthesia
workspace - its category's slug, whole and as written, and nothing else (no setting, name, mark or added specialty),
with no statement when the category is loaded with the workspace and its row alone when not; S2's third clinical
re-attack (R3-CLIN-2; the lead's D1057): for_workspace gives an anesthesia workspace auto_answer 'off' whatever
AUTO_ANSWER says - the answer step never searches an anesthesia record, the direction facts being only ever the
office's answers - its icd10 and every other workspace's pair as before, the slug read only when the step would
run (the tests that gave anesthesia the switches' pair amended on purpose); R2's mixes_anesthesia,
anesthesia beside any other slug and nothing else; and R1's source test, as S1's refutation (F2) left it: the slug is
written once, in studio/fable/anesthesia.py (Django-free), outside the two specialties' enumerations that cannot import
it (settings' literal, provisioning's SPECIALTIES); studio.features and the specialty check read that one copy; and no
other module of studio/, cptstudio/ or dictation/ holds the slug, in any case, or the name ANESTHESIA - none exempt, the
round's context key ('anesthesia_mode') no second constant equal to the slug, and the one word more the anesthesia
texts' output contract needs (its JSON field, prompts.ANESTHESIA_BLOCK) assigned once and compared nowhere - the reader
shown to catch each form on written examples and on the tree's own holders, and each former blind spot shown red, before
its answer about the tree is believed.

The source test: no module of studio/ or cptstudio/ but studio/features.py (and cptstudio/settings.py, which defines
them) reads ICD10, AUTO_ANSWER or FEATURE_SPECIALTIES, in any form a read takes - an attribute of that name on any
object, the name or its CPT_STUDIO_ variable as a string (getattr, os.getenv, a subscript), an import of it, a bare
name. The reader is shown to catch each form, on written examples and on studio/features.py itself, before its answer
about the tree is believed.

The settings, executed afresh under a given environment (tests.test_r1_foundation.load_settings' way; this process's
own django.conf.settings is untouched): each refuses at import a value outside its set - for the scope an unknown slug,
an empty list, a slug named twice, a space among them, and 'all' anything but alone and as written - the comma form
round-trips, and 'all' reads as ('all',). And the parity test: settings.SPECIALTY_SLUGS is provision.SPECIALTIES' slugs
and the installer's SPECIALTY_NAMES, 'all' is none of them, the installer's FEATURE_SPECIALTIES is 'all' alone or inside
the slugs, and the installer's four values are values the settings accept (ops/install.py read as source, never
imported; that half is skipped, saying why, where ops/ is not shipped - the image).

A note for the lanes that test a feature turned on (C, A, U): tests.support.coding.workspace() makes the category
'synthetic-coding', which is no specialty and so outside every scope of slugs - for_workspace answers 'off' and 'off'
there whatever the switches say (ForWorkspaceTests.test_the_test_packages_own_category_is_outside_the_scope), and the
settings' default is such a scope. A test of a feature turned on uses a workspace of a listed specialty
(specialty_workspace here) or the scope ('all',), or it tests release 2's path and passes for the wrong reason.

Synthetic data only; nothing is sent.
"""
from __future__ import annotations

import ast
import functools
import importlib.util
import itertools
import os
import uuid
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db import connection
from django.test import SimpleTestCase, TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from studio import features, models
from studio.management.commands import provision
from tests.support import coding as f

ROOT = Path(__file__).resolve().parents[1]
# The three settings only studio.features reads, and the variables the installer gives them as (ops/install.py
# FEATURE_SETTINGS_ENV); and release 3.2's fourth (D503), CMS_FACTS, read by studio.features.cms_facts_for alone (the
# installer gave it no value until release 4.1, which installs 'checker' (D-R41-5) - tests/test_cms_facts.py holds the
# setting)
FEATURE_SETTINGS = ('ICD10', 'AUTO_ANSWER', 'FEATURE_SPECIALTIES', 'CMS_FACTS')
FEATURE_VARIABLES = tuple(f'CPT_STUDIO_{name}' for name in FEATURE_SETTINGS)
# Release 3's four variables, cleared before cptstudio/settings.py is executed afresh, so that its defaults are read
RELEASE_3_VARIABLES = (*FEATURE_VARIABLES, 'CPT_STUDIO_ANSWER_EFFORT')
# The files that may read the three: the one that defines them and the one that answers for them
READERS_ALLOWED = {'cptstudio/settings.py', 'studio/features.py'}
# Folders under studio/ and cptstudio/ that are not the tree's own source
NOT_SOURCE = {'__pycache__'}
# the owner's D558 (2026-12-03) added the fourth and fifth, his D1120 (2026-12-18) the sixth and his D960 (2026-12-16)
# anesthesia, the last, each provisioned as the others (provision.SPECIALTIES)
SPECIALTIES = ('gastroenterology', 'neurosurgery', 'orthopedic-surgery', 'vascular-surgery-vein',
               'bariatrics-weight-loss', 'ophthalmology-eyes', 'anesthesia')
OFF = ('off', 'off')
# Ruling R1 (the owner's D960): the anesthesia category's slug, written out here so features.ANESTHESIA is checked
# against it rather than read by the source test
ANESTHESIA = 'anesthesia'
# R1's source test: the modules that may hold the anesthesia slug, and why - the one copy, the two specialties'
# enumerations that cannot import it, and the two modules that read that one copy. No module is exempt (S1's
# refutation, F2: studio/jobs.py was, while its context key was a second constant equal to the slug; the key is now
# 'anesthesia_mode', and jobs.py holds no slug at all)
ONE_COPY = 'studio/fable/anesthesia.py'
ANESTHESIA_HOLDERS = {
    ONE_COPY: 'ANESTHESIA, the one copy of the slug the product reads (Django-free, so the specialty check imports it)',
    'cptstudio/settings.py': 'SPECIALTY_SLUGS, the slugs as a literal (settings cannot read provisioning: D-X-45)',
    'studio/management/commands/provision.py': "SPECIALTIES' key and name",
    'studio/fable/specialty.py': ("SUBJECTS' anesthesia row keyed by the one copy, and the check's listing (ruling R3 "
                                  "(i)), from the practice's own slugs - the module is Django-free and is told the "
                                  'practice, never its workspace'),
    'studio/features.py': 'the one copy, which anesthesia_for and mixes_anesthesia (ruling R2) read',
    'studio/fable/prompts.py': ("ANESTHESIA_BLOCK, the coder's JSON field the anesthesia build's plan names with the same "
                                'word (its section 5) - a key of an answer and of a stored row, never a slug'),
}
# the modules that may write the slug as a literal: the one copy, and the two enumerations that cannot import it
LITERAL_HOLDERS = {ONE_COPY, 'cptstudio/settings.py', 'studio/management/commands/provision.py'}
# and a module that may write the category's name alone, exactly as written - never the slug, in any case: SUBJECTS'
# name of the row (provision.SPECIALTIES' name, held equal by tests/test_specialty_requests.py)
NAME_HOLDERS = {'studio/fable/specialty.py': 'Anesthesia'}
# and the module that may write the word once more, as the output contract's field name (the build plan's section 5:
# the JSON key of a line's anesthesia block): only as the value of this one constant, assigned once, which nothing in
# the trees compares with anything (field_compared) - so it can never stand in for the slug
FIELD_NAME = ('studio/fable/prompts.py', 'ANESTHESIA_BLOCK')
# the trees R1's source test reads: the product's (studio/, cptstudio/) and Dictation's, which starts coding encounters
# (dictation/handoff.py; S1's refutation, F2)
ANESTHESIA_TREES = ('studio', 'cptstudio', 'dictation')


def specialty_workspace(slug, name=None):
    """A workspace of the specialty ``slug``, its category made as provisioning makes it (provision.SPECIALTIES)."""
    label, profiles_version = provision.SPECIALTIES[slug]
    category, _ = models.Category.objects.get_or_create(
        slug=slug, defaults={'name': label, 'profiles_version': profiles_version})
    return models.Workspace.objects.create(name=name or f'Synthetic {label.lower()} practice', category=category)


def loaded(workspace):
    """``workspace`` read again with its category, as a caller of for_workspace loads it."""
    return models.Workspace.objects.select_related('category').get(pk=workspace.pk)


def fresh_settings(**environment):
    """cptstudio/settings.py executed afresh: release 3's four variables cleared, then ``environment`` added to this
    process's (tests.test_r1_foundation.load_settings' way; django.conf.settings itself is untouched)."""
    path = ROOT / 'cptstudio' / 'settings.py'
    spec = importlib.util.spec_from_file_location(f'r3f_settings_{uuid.uuid4().hex}', path)
    module = importlib.util.module_from_spec(spec)
    with mock.patch.dict(os.environ):
        for name in RELEASE_3_VARIABLES:
            os.environ.pop(name, None)
        os.environ.update(environment)
        spec.loader.exec_module(module)
    return module


def feature_reads(source: str) -> list:
    """Every place in ``source`` that reads ICD10, AUTO_ANSWER or FEATURE_SPECIALTIES, as 'line N: what': an attribute
    of that name on any object (settings.ICD10, an alias's .ICD10), the name or its CPT_STUDIO_ variable as a string
    (getattr(settings, 'ICD10'), os.getenv('CPT_STUDIO_ICD10'), vars(settings)['ICD10']), an import of it or of the
    settings module's names (from cptstudio.settings import ICD10, or *), and the bare name (what a star import binds).
    A docstring or comment that names one in prose is not a read; nor is a longer name that starts with one."""
    found = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Attribute) and node.attr in FEATURE_SETTINGS:
            found.append(f'line {node.lineno}: .{node.attr}')
        elif isinstance(node, ast.Name) and node.id in FEATURE_SETTINGS:
            found.append(f'line {node.lineno}: {node.id}')
        elif (isinstance(node, ast.Constant) and isinstance(node.value, str)
              and node.value in FEATURE_SETTINGS + FEATURE_VARIABLES):
            found.append(f'line {node.lineno}: {node.value!r}')
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                if alias.name in FEATURE_SETTINGS or (node.module == 'cptstudio.settings' and alias.name == '*'):
                    found.append(f'line {node.lineno}: import {alias.name} from {node.module}')
    return found


def anesthesia_reads(source: str) -> list:
    """Every place in ``source`` that holds the anesthesia slug, as 'line N: what': the slug as a string in any case
    (compared, a query's keyword, a key, a member of a literal, a name such as 'Anesthesia'), or the name ANESTHESIA -
    studio.features' one copy of it or a module's own - defined, read or imported. A docstring or comment naming
    anesthesia in prose is not one; nor is a longer string holding the word ('anesthesia@1', 'anesthesiologist'). A
    reader of the source, and said so: a slug built from pieces at run time escapes it."""
    found = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.casefold() == ANESTHESIA:
            found.append(f'line {node.lineno}: {node.value!r}')
        elif isinstance(node, ast.Attribute) and node.attr == 'ANESTHESIA':
            found.append(f'line {node.lineno}: .ANESTHESIA')
        elif isinstance(node, ast.Name) and node.id == 'ANESTHESIA':
            found.append(f'line {node.lineno}: ANESTHESIA')
        elif isinstance(node, ast.ImportFrom) and any(alias.name == 'ANESTHESIA' for alias in node.names):
            found.append(f'line {node.lineno}: import ANESTHESIA from {node.module}')
    return found



def slug_literals(source: str, name=None) -> list:
    """The lines of ``source`` that write the anesthesia slug as a string, in any case (anesthesia_reads' first form),
    in order - but ``name``, a category name written exactly so, when it is given (NAME_HOLDERS)."""
    return sorted(node.lineno for node in ast.walk(ast.parse(source))
                  if isinstance(node, ast.Constant) and isinstance(node.value, str)
                  and node.value.casefold() == ANESTHESIA and node.value != name)


def field_assignments(source: str) -> list:
    """The lines of ``source`` that assign FIELD_NAME's constant the slug's word at the module's level, alone."""
    return [node.lineno for node in ast.parse(source).body
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id == FIELD_NAME[1] and isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, str) and node.value.value.casefold() == ANESTHESIA]


def field_compared(source: str) -> list:
    """The lines of ``source`` where a comparison reads FIELD_NAME's constant (by its name, or as an attribute) other
    than as a key - a subscript's key, or the key a .get, .pop or .setdefault is given - so ``row[ANESTHESIA_BLOCK] is
    None`` compares a row's block, and ``slug == prompts.ANESTHESIA_BLOCK`` or ``str(ANESTHESIA_BLOCK) in slugs``
    compares the name itself."""
    lines = set()
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.Compare):
            continue
        keys = set()
        for part in ast.walk(node):
            if isinstance(part, ast.Subscript):
                keys.update(id(sub) for sub in ast.walk(part.slice))
            elif (isinstance(part, ast.Call) and isinstance(part.func, ast.Attribute)
                  and part.func.attr in ('get', 'pop', 'setdefault') and part.args):
                keys.update(id(sub) for sub in ast.walk(part.args[0]))
        if any(id(part) not in keys and ((isinstance(part, ast.Name) and part.id == FIELD_NAME[1])
                                         or (isinstance(part, ast.Attribute) and part.attr == FIELD_NAME[1]))
               for part in ast.walk(node)):
            lines.add(node.lineno)
    return sorted(lines)


@functools.lru_cache(maxsize=None)
def _file_violations(path: str, text: str) -> tuple:
    """slug_violations' findings in one module, read once per text (the trees are read whole many times over)."""
    out = []
    found = anesthesia_reads(text)
    if found and path not in ANESTHESIA_HOLDERS:
        out.append(f'{path}: holds the slug ({", ".join(found)}) - ask studio.features.anesthesia_for instead')
    literals = slug_literals(text, NAME_HOLDERS.get(path))
    if path == FIELD_NAME[0]:
        assigned = field_assignments(text)
        if len(assigned) != 1:
            out.append(f'{path}: assigns {FIELD_NAME[1]} the word {len(assigned)} times, not once')
        literals = [line for line in literals if line not in assigned]
    if literals and path not in LITERAL_HOLDERS:
        out.append(f'{path}: writes the slug as a literal (lines {literals}) - a second copy of it')
    out += [f'{path}: compares {FIELD_NAME[1]} (line {line}) - a field name, never a slug'
            for line in field_compared(text)]
    if path in ANESTHESIA_HOLDERS and not found:
        out.append(f'{path}: listed as a holder and holds none')
    return tuple(out)


def slug_violations(files: dict) -> list:
    """What R1's source test refuses in ``files`` ({path: source}), each as 'path: why': a module outside
    ANESTHESIA_HOLDERS that holds the slug in any form anesthesia_reads finds; a module outside LITERAL_HOLDERS that
    writes it as a literal - a second copy, whatever it is named (a context key equal to it among them: S1's refutation,
    F2); the one copy written other than once; and a module ANESTHESIA_HOLDERS lists that holds nothing, or is not in
    ``files``, so the list never outlives what it lists."""
    out = [item for path, text in sorted(files.items()) for item in _file_violations(path, text)]
    one = slug_literals(files.get(ONE_COPY, ''))
    if len(one) != 1:
        out.append(f'{ONE_COPY}: writes the slug {len(one)} times, not once')
    out += [f'{path}: listed as a holder and not in the tree' for path in ANESTHESIA_HOLDERS if path not in files]
    return out


INSTALLER = ROOT / 'ops' / 'install.py'
NO_INSTALLER = 'ops/ is not shipped here (the image ships without it, deploy/.dockerignore); a checkout runs this half'


def installer_constants(*names) -> dict:
    """{name: value} of the module-level literals ``names`` of ops/install.py, read as source with ast (never
    imported, as tests/test_provision.py reads OPERATOR_ACCOUNTS_SPEC); each must be assigned exactly once."""
    tree = ast.parse(INSTALLER.read_text(encoding='utf-8'))
    found = {name: [] for name in names}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in found:
                    found[target.id].append(ast.literal_eval(node.value))
    for name, values in found.items():
        if len(values) != 1:
            raise AssertionError(f'ops/install.py assigns {name} {len(values)} times, not once')
    return {name: values[0] for name, values in found.items()}


def source_files(tops=('studio', 'cptstudio')) -> dict:
    """{path relative to cpt-studio/: text} of every .py under ``tops`` (studio/ and cptstudio/ by default)."""
    files = {}
    for top in tops:
        for folder, dirs, names in os.walk(ROOT / top):
            dirs[:] = sorted(name for name in dirs if name not in NOT_SOURCE)
            for name in names:
                if name.endswith('.py'):
                    path = Path(folder) / name
                    files[path.relative_to(ROOT).as_posix()] = path.read_text(encoding='utf-8')
    return files


class ForWorkspaceTests(TestCase):
    def setUp(self):
        self.workspaces = {slug: specialty_workspace(slug) for slug in SPECIALTIES}

    def in_force(self) -> dict:
        return {slug: tuple(features.for_workspace(loaded(ws))) for slug, ws in self.workspaces.items()}

    def test_with_the_switches_off_no_specialty_has_either_feature(self):
        # the defaults (cptstudio/settings.py; held by the R2-3 settings test too): off and off everywhere
        self.assertEqual((settings.ICD10, settings.AUTO_ANSWER), OFF)
        self.assertEqual(self.in_force(), {slug: OFF for slug in SPECIALTIES})

    @override_settings(ICD10='on', AUTO_ANSWER='show')
    def test_with_the_switches_on_a_specialty_outside_the_scope_has_neither(self):
        # D-F-55: the default scope is gastroenterology alone; neurosurgery and orthopedic surgery are coded and shown
        # as release 2 codes and shows them, whatever the switches say
        self.assertEqual(settings.FEATURE_SPECIALTIES, ('gastroenterology',))
        self.assertEqual(self.in_force(), {'gastroenterology': ('on', 'show'), 'neurosurgery': OFF,
                                           'orthopedic-surgery': OFF, 'vascular-surgery-vein': OFF,
                                           'bariatrics-weight-loss': OFF, 'ophthalmology-eyes': OFF, 'anesthesia': OFF})

    def test_each_pair_of_values_is_given_in_the_scope_as_set_and_off_outside_it(self):
        for icd10 in ('off', 'on', 'checker'):
            for auto_answer in ('off', 'show', 'auto'):
                with self.subTest(icd10=icd10, auto_answer=auto_answer), \
                        override_settings(ICD10=icd10, AUTO_ANSWER=auto_answer):
                    self.assertEqual(self.in_force(), {'gastroenterology': (icd10, auto_answer), 'neurosurgery': OFF,
                                                       'orthopedic-surgery': OFF, 'vascular-surgery-vein': OFF,
                                                       'bariatrics-weight-loss': OFF, 'ophthalmology-eyes': OFF,
                                                       'anesthesia': OFF})

    def test_the_scope_is_the_list_and_never_gastroenterology_by_name(self):
        on = ('checker', 'auto')
        for listed in (('orthopedic-surgery',), ('neurosurgery',), ('gastroenterology', 'neurosurgery'),
                       ('neurosurgery', 'orthopedic-surgery'), ('vascular-surgery-vein',), ('bariatrics-weight-loss',),
                       ('orthopedic-surgery', 'bariatrics-weight-loss'), ('ophthalmology-eyes',),
                       ('ophthalmology-eyes', 'gastroenterology'), ('anesthesia',), ('anesthesia', 'gastroenterology'),
                       ('ophthalmology-eyes', 'anesthesia'), SPECIALTIES):
            with self.subTest(listed=listed), \
                    override_settings(ICD10=on[0], AUTO_ANSWER=on[1], FEATURE_SPECIALTIES=listed):
                # an anesthesia workspace listed: its answer step off (R3-CLIN-2; amended on purpose)
                self.assertEqual(self.in_force(), {slug: (on if slug != ANESTHESIA else (on[0], 'off')) if slug in listed
                                                   else OFF for slug in SPECIALTIES})

    @override_settings(ICD10='on', AUTO_ANSWER='show', FEATURE_SPECIALTIES=('gastroenterology', 'orthopedic-surgery'))
    def test_the_scope_is_whole_slugs_never_a_part_or_a_prefix_of_one(self):
        # the scope is a list of slugs, never text (studio/features.py; refutation round 1 of release 3,
        # F-r1-config-1): a category whose slug is a part of a listed one, starts with one or ends with one (round 2,
        # F-r2-repairs-1), or differs from one in case only, is outside it - the seven specialties' slugs neither
        # contain, start nor end with one another, and are all lower case, so the tests above cannot tell
        for slug in ('surgery', 'gastro', 'gastroenterology-peds', 'orthopedic-surgery-hand',
                     'pediatric-gastroenterology', 'spine-orthopedic-surgery', 'Gastroenterology'):
            with self.subTest(slug=slug):
                category = models.Category.objects.create(slug=slug, name=f'Synthetic {slug}',
                                                          profiles_version='synthetic@1')
                workspace = models.Workspace.objects.create(name=f'Synthetic {slug} practice', category=category)
                self.assertEqual(features.for_workspace(loaded(workspace)), OFF)
        # and the listed slugs themselves are inside it (the positive control on the same override)
        self.assertEqual(self.in_force(), {'gastroenterology': ('on', 'show'), 'neurosurgery': OFF,
                                           'orthopedic-surgery': ('on', 'show'), 'vascular-surgery-vein': OFF,
                                           'bariatrics-weight-loss': OFF, 'ophthalmology-eyes': OFF, 'anesthesia': OFF})

    @override_settings(ICD10='on', AUTO_ANSWER='auto')
    def test_a_workspace_with_no_category_has_neither(self):
        unsaved = models.Workspace(name='Synthetic practice with no category')
        self.assertIsNone(unsaved.category_id)
        with self.assertNumQueries(0):
            self.assertEqual(features.for_workspace(unsaved), OFF)

    def test_the_scope_all_is_every_category_present_and_future(self):
        # the owner's D459, the lead's D-X-92: ('all',) - what release 3 installs - gives the switches' values, as
        # set, in every workspace that has a category: the seven specialties, the test package's own category and a
        # category added later, whose slug no list holds (SPECIALTY_SLUGS, provision.SPECIALTIES); 'off' and 'off'
        # still to a workspace with no category, with no statement
        added = models.Category.objects.create(slug='cardiology', name='Synthetic cardiology',
                                               profiles_version='synthetic@1')
        self.assertNotIn(added.slug, settings.SPECIALTY_SLUGS)
        self.assertNotIn(added.slug, provision.SPECIALTIES)
        later = models.Workspace.objects.create(name='Synthetic cardiology practice', category=added)
        plain = f.workspace()
        unsaved = models.Workspace(name='Synthetic practice with no category')
        for icd10 in ('off', 'on', 'checker'):
            for auto_answer in ('off', 'show', 'auto'):
                pair = (icd10, auto_answer)
                with self.subTest(icd10=icd10, auto_answer=auto_answer), \
                        override_settings(ICD10=icd10, AUTO_ANSWER=auto_answer, FEATURE_SPECIALTIES=('all',)):
                    # but an anesthesia workspace's answer step, off whatever AUTO_ANSWER says (R3-CLIN-2; amended on
                    # purpose)
                    self.assertEqual(self.in_force(), {slug: (icd10, 'off') if slug == ANESTHESIA else pair
                                                       for slug in SPECIALTIES})
                    self.assertEqual(features.for_workspace(loaded(later)), pair)
                    self.assertEqual(features.for_workspace(loaded(plain)), pair)
                    with self.assertNumQueries(0):
                        self.assertEqual(features.for_workspace(unsaved), OFF)

    @override_settings(ICD10='on', AUTO_ANSWER='show', FEATURE_SPECIALTIES=('all',))
    def test_the_scope_all_reads_no_slug_but_the_anesthesia_exception_s_with_the_answer_step_on(self):
        # under ('all',) the scope never reads the category's slug: with the answer step off a workspace whose category
        # was not loaded costs nothing; with it on, the anesthesia exception reads the slug - that one row, the
        # category's, and nothing else (S2's third clinical re-attack, R3-CLIN-2: this test, which held it to no
        # statement with the step on, is amended on purpose) - and a category's slug or name changes nothing else (the
        # scope reads that the workspace has a category, no more)
        for auto_answer in ('off', 'show', 'auto'):
            with self.subTest(auto_answer=auto_answer), override_settings(AUTO_ANSWER=auto_answer):
                bare = models.Workspace.objects.get(pk=self.workspaces['neurosurgery'].pk)
                with CaptureQueriesContext(connection) as ran:
                    self.assertEqual(features.for_workspace(bare), ('on', auto_answer))
                self.assertEqual(len(ran.captured_queries), 0 if auto_answer == 'off' else 1)
                for query in ran.captured_queries:
                    self.assertIn('"studio_category"', query['sql'])
                    self.assertNotIn('"studio_workspace"', query['sql'])
        renamed = loaded(self.workspaces['orthopedic-surgery'])
        renamed.category.slug, renamed.category.name = 'Gastroenterology ', 'Synthetic renamed'
        self.assertEqual(features.for_workspace(renamed), ('on', 'show'))

    @override_settings(ICD10='on', AUTO_ANSWER='auto')
    def test_the_test_packages_own_category_is_outside_the_scope(self):
        # tests.support.coding.workspace() makes the category 'synthetic-coding', no specialty: a test of a feature
        # turned on that uses it tests release 2's path (the module's note for lanes C, A and U)
        plain = f.workspace()
        self.assertEqual(loaded(plain).category.slug, 'synthetic-coding')
        self.assertEqual(features.for_workspace(loaded(plain)), OFF)

    @override_settings(ICD10='on', AUTO_ANSWER='show')
    def test_the_scope_reads_the_categorys_slug_and_nothing_else(self):
        # a workspace named after a listed specialty, in another one, has neither; one named after another specialty,
        # in a listed one, has both
        misnamed_out = loaded(specialty_workspace('neurosurgery', name='Gastroenterology'))
        misnamed_in = loaded(specialty_workspace('gastroenterology', name='Neurosurgery'))
        self.assertEqual(features.for_workspace(misnamed_out), OFF)
        self.assertEqual(features.for_workspace(misnamed_in), ('on', 'show'))
        # a closed practice, a workspace marked other than synthetic, and a category whose name differs from its slug
        # are answered by the slug alone
        closed = loaded(self.workspaces['gastroenterology'])
        closed.closed_at = timezone.now()
        closed.synthetic_only = False
        closed.category.name = 'Neurosurgery'
        self.assertEqual(features.for_workspace(closed), ('on', 'show'))
        outside = loaded(self.workspaces['orthopedic-surgery'])
        outside.category.name = 'Gastroenterology'
        self.assertEqual(features.for_workspace(outside), OFF)

    def test_no_statement_of_its_own_when_the_category_is_loaded_with_the_workspace(self):
        user = f.member(self.workspaces['gastroenterology'])
        enc = f.encounter(self.workspaces['gastroenterology'], user)
        through_encounter = models.Encounter.objects.select_related('workspace__category').get(pk=enc.pk)
        for switches in ({}, {'ICD10': 'checker', 'AUTO_ANSWER': 'auto'}):
            with self.subTest(switches=switches), override_settings(**switches):
                for slug in SPECIALTIES:
                    workspace = loaded(self.workspaces[slug])
                    with self.assertNumQueries(0):
                        features.for_workspace(workspace)
                with self.assertNumQueries(0):
                    features.for_workspace(through_encounter.workspace)

    @override_settings(ICD10='on', AUTO_ANSWER='show')
    def test_a_category_not_loaded_costs_its_own_row_and_nothing_else(self):
        bare = models.Workspace.objects.get(pk=self.workspaces['gastroenterology'].pk)
        with CaptureQueriesContext(connection) as ran:
            self.assertEqual(features.for_workspace(bare), ('on', 'show'))
        self.assertEqual(len(ran.captured_queries), 1)
        sql = ran.captured_queries[0]['sql']
        self.assertIn('"studio_category"', sql)
        for other in ('"studio_workspace"', '"studio_encounter"', '"studio_membership"', '"studio_codinground"'):
            self.assertNotIn(other, sql)

    def test_a_value_the_settings_never_give_is_refused_before_anything_is_read(self):
        # only an override in a test can give these (cptstudio/settings.py refuses each at import): a mistyped switch,
        # or a scope that is not a tuple of slugs (a string would be searched as text) - refused in the scope and
        # outside it, so a test never runs on a value production cannot have. And a scope's content as settings.py
        # refuses it (refutation round 1 of release 3, F-r1-config-0): a mistyped slug, which would leave
        # gastroenterology out and run release 2's path in a flags-on test, a slug that is no specialty (the test
        # package's own category), an empty list and a slug named twice - each refused by one clause alone
        inside = loaded(self.workspaces['gastroenterology'])
        outside = loaded(self.workspaces['neurosurgery'])
        for overrides in ({'ICD10': 'ON'}, {'ICD10': 'yes'}, {'ICD10': ''}, {'AUTO_ANSWER': 'on'},
                          {'AUTO_ANSWER': 'Show'}, {'FEATURE_SPECIALTIES': 'gastroenterology'},
                          {'FEATURE_SPECIALTIES': ['gastroenterology']},
                          {'FEATURE_SPECIALTIES': ('gastroenterology', None)},
                          {'FEATURE_SPECIALTIES': ('gastroenterolgy',)}, {'FEATURE_SPECIALTIES': ('synthetic-coding',)},
                          {'FEATURE_SPECIALTIES': ('gastroenterology', 'cardiology')},
                          {'FEATURE_SPECIALTIES': ('Gastroenterology',)}, {'FEATURE_SPECIALTIES': ()},
                          {'FEATURE_SPECIALTIES': ('gastroenterology', 'gastroenterology')}):
            with self.subTest(overrides=overrides), override_settings(**overrides):
                for workspace in (inside, outside):
                    with self.assertNumQueries(0), self.assertRaises(ImproperlyConfigured):
                        features.for_workspace(workspace)

    def test_all_beside_a_slug_in_another_case_spaced_or_beside_an_empty_member_is_refused(self):
        # D-X-92: 'all' is a scope alone and as written, or nothing - refused, as settings.py refuses it, in the scope
        # and outside it, before anything is read: beside a slug (either order), twice, in another case, with a space,
        # beside an empty member; and a string or a list of it, not a tuple
        inside = loaded(self.workspaces['gastroenterology'])
        outside = loaded(self.workspaces['neurosurgery'])
        for scope in (('all', 'gastroenterology'), ('gastroenterology', 'all'),
                      ('neurosurgery', 'all', 'orthopedic-surgery'), ('all', 'all'), ('ALL',), ('All',), (' all',),
                      ('all ',), ('all', ''), ('', 'all'), 'all', ['all'], ('every',), ('*',)):
            with self.subTest(scope=scope), \
                    override_settings(ICD10='on', AUTO_ANSWER='show', FEATURE_SPECIALTIES=scope):
                for workspace in (inside, outside):
                    with self.assertNumQueries(0), self.assertRaises(ImproperlyConfigured):
                        features.for_workspace(workspace)

    def test_every_scope_the_settings_give_is_answered(self):
        # the refusal's other side: each scope cptstudio/settings.py can give - one or more of the seven specialties,
        # each once, in any order - is answered, never refused (a refusal here FAILS, it is not an error), and the
        # switches' values come through in it as set
        for size in range(1, len(SPECIALTIES) + 1):
            for listed in itertools.permutations(SPECIALTIES, size):
                with self.subTest(listed=listed), \
                        override_settings(ICD10='checker', AUTO_ANSWER='auto', FEATURE_SPECIALTIES=listed):
                    given = fresh_settings(CPT_STUDIO_FEATURE_SPECIALTIES=','.join(listed)).FEATURE_SPECIALTIES
                    self.assertEqual(given, listed)  # a scope settings.py itself gives
                    try:
                        answered = self.in_force()
                    except ImproperlyConfigured as refused:
                        self.fail(f'a scope cptstudio/settings.py gives was refused: {refused}')
                    # an anesthesia workspace listed: its answer step off (R3-CLIN-2; amended on purpose)
                    self.assertEqual(answered, {slug: (('checker', 'off') if slug == ANESTHESIA else ('checker', 'auto'))
                                                if slug in listed else OFF for slug in SPECIALTIES})
        # and 'all', which settings.py reads as ('all',): every specialty answered with the switches as set
        try:
            given = fresh_settings(CPT_STUDIO_FEATURE_SPECIALTIES='all').FEATURE_SPECIALTIES
        except RuntimeError as refused:
            self.fail(f'cptstudio/settings.py refused the scope all: {refused}')
        self.assertEqual(given, ('all',))
        with override_settings(ICD10='checker', AUTO_ANSWER='auto', FEATURE_SPECIALTIES=given):
            try:
                answered = self.in_force()
            except ImproperlyConfigured as refused:
                self.fail(f'the scope all, as cptstudio/settings.py gives it, was refused: {refused}')
        self.assertEqual(answered, {slug: ('checker', 'off') if slug == ANESTHESIA else ('checker', 'auto')
                                    for slug in SPECIALTIES})

    @override_settings(ICD10='checker', AUTO_ANSWER='show')
    def test_the_answer_is_the_pair_named_and_in_order(self):
        answer = features.for_workspace(loaded(self.workspaces['gastroenterology']))
        self.assertEqual(answer, ('checker', 'show'))
        self.assertEqual((answer.icd10, answer.auto_answer), ('checker', 'show'))
        icd10, auto_answer = answer
        self.assertEqual((icd10, auto_answer), ('checker', 'show'))

    def test_an_anesthesia_workspace_s_answer_step_is_off_whatever_auto_answer_says(self):
        # S2's third clinical re-attack (R3-CLIN-2; the lead's D1057): the answer step never searches an anesthesia
        # record - the direction facts are only ever the office's answers (ruling R3 (e)) - so for_workspace, the one
        # reader, gives an anesthesia workspace auto_answer 'off' under every AUTO_ANSWER and every scope that holds it,
        # its icd10 as set; every other workspace's pair is the switches' (or 'off' and 'off' outside the scope)
        near = models.Category.objects.create(slug='anesthesiology', name='Anesthesia',
                                              profiles_version='synthetic@1')
        named_like = models.Workspace.objects.create(name='Synthetic anesthesia group', category=near)
        for scope in (('all',), ('anesthesia',), ('anesthesia', 'gastroenterology'), ('gastroenterology',)):
            for icd10 in ('off', 'on', 'checker'):
                for auto_answer in ('off', 'show', 'auto'):
                    with self.subTest(scope=scope, icd10=icd10, auto_answer=auto_answer), \
                            override_settings(ICD10=icd10, AUTO_ANSWER=auto_answer, FEATURE_SPECIALTIES=scope):
                        inside = scope == ('all',) or ANESTHESIA in scope
                        self.assertEqual(features.for_workspace(loaded(self.workspaces[ANESTHESIA])),
                                         (icd10, 'off') if inside else OFF)
                        for slug in SPECIALTIES:  # every other workspace as before
                            if slug != ANESTHESIA:
                                self.assertEqual(features.for_workspace(loaded(self.workspaces[slug])),
                                                 (icd10, auto_answer) if scope == ('all',) or slug in scope else OFF)
                        # the slug read whole: a category named Anesthesia whose slug is not anesthesia's keeps it
                        self.assertEqual(features.for_workspace(loaded(named_like)),
                                         (icd10, auto_answer) if scope == ('all',) else OFF)
        # the slug is read only when the step would run: under ('all',) with AUTO_ANSWER 'off', an anesthesia workspace
        # whose category was not loaded costs nothing; with it on, its category's row alone
        for auto_answer, statements in (('off', 0), ('show', 1), ('auto', 1)):
            with self.subTest(statements=auto_answer), \
                    override_settings(ICD10='checker', AUTO_ANSWER=auto_answer, FEATURE_SPECIALTIES=('all',)):
                bare = models.Workspace.objects.get(pk=self.workspaces[ANESTHESIA].pk)
                with CaptureQueriesContext(connection) as ran:
                    self.assertEqual(features.for_workspace(bare), ('checker', 'off'))
                self.assertEqual(len(ran.captured_queries), statements)


class OnlyFeaturesReadsTheSwitchesTests(SimpleTestCase):
    """R3-1's source test (risk: a reader of a switch that skips for_workspace turns a feature on outside its scope)."""

    def test_the_reader_finds_every_form_a_read_takes(self):
        reads = {
            'from django.conf import settings\nx = settings.ICD10\n': 1,
            'from django.conf import settings as s\nx = s.AUTO_ANSWER\n': 1,
            "x = getattr(settings, 'FEATURE_SPECIALTIES')\n": 1,
            "import os\nx = os.getenv('CPT_STUDIO_ICD10', 'off')\n": 1,
            "import os\nx = os.environ['CPT_STUDIO_AUTO_ANSWER']\n": 1,
            "x = vars(settings)['ICD10']\n": 1,
            'from cptstudio.settings import ICD10\n': 1,
            'from cptstudio.settings import *\nx = AUTO_ANSWER\n': 2,
            'def scope(ws, conf):\n    return ws.category.slug in conf.FEATURE_SPECIALTIES\n': 1,
        }
        for source, count in reads.items():
            with self.subTest(source=source):
                self.assertEqual(len(feature_reads(source)), count, feature_reads(source))
        not_reads = (
            "x = context.get('icd10')\n",
            'x = settings.ICD10_RELEASES\n',
            'x = settings.CODING_EFFORT\n',
            "'''Prose naming settings.ICD10 and CPT_STUDIO_AUTO_ANSWER, never reading them.'''\n",
            '# settings.FEATURE_SPECIALTIES, in a comment\nx = 1\n',
            "x = 'ICD-10-CM'\n",
        )
        for source in not_reads:
            with self.subTest(source=source):
                self.assertEqual(feature_reads(source), [])

    def test_the_reader_finds_the_reads_in_studio_features(self):
        # the positive control on real code: the one module allowed to read them does, and the reader sees it
        source = (ROOT / 'studio' / 'features.py').read_text(encoding='utf-8')
        found = ' '.join(feature_reads(source))
        for name in FEATURE_SETTINGS:
            with self.subTest(name=name):
                self.assertIn(f'.{name}', found)

    def test_no_other_module_reads_the_switches_or_their_scope(self):
        files = source_files()
        # the walk read the tree: the coder's, the page's and the web's modules among it, so an empty answer is theirs
        self.assertLessEqual({'studio/jobs.py', 'studio/api.py', 'studio/customer.py', 'studio/fable/prompts.py',
                              'studio/decisions.py', 'cptstudio/urls.py', *READERS_ALLOWED}, set(files))
        readers = {path: found for path, text in sorted(files.items())
                   if path not in READERS_ALLOWED and (found := feature_reads(text))}
        self.assertEqual(readers, {}, 'read through studio.features.for_workspace instead')


class AnesthesiaForTests(TestCase):
    """Ruling R1 (the owner's D960): features.anesthesia_for, the one reader of whether a workspace is an anesthesia
    workspace - its category's slug, whole and as written, and nothing else; no statement when the category is loaded
    with the workspace."""

    def setUp(self):
        self.workspaces = {slug: specialty_workspace(slug) for slug in SPECIALTIES}

    def answered(self, **overrides) -> dict:
        with override_settings(**overrides):
            return {slug: features.anesthesia_for(loaded(ws)) for slug, ws in self.workspaces.items()}

    def test_an_anesthesia_workspace_alone_is_one(self):
        self.assertEqual(self.answered(), {slug: slug == ANESTHESIA for slug in SPECIALTIES})
        self.assertFalse(features.anesthesia_for(loaded(f.workspace())))  # the test package's own category

    def test_the_slug_is_read_whole_and_as_written(self):
        # a category named Anesthesia whose slug is not anesthesia's - a part, a prefix, a suffix, another case or
        # spelling - is no anesthesia workspace
        for slug in ('anesthesiology', 'anesthesia-pediatric', 'pediatric-anesthesia', 'anesthesi', 'Anesthesia',
                     'ANESTHESIA', 'anaesthesia', 'sedation'):
            with self.subTest(slug=slug):
                category = models.Category.objects.create(slug=slug, name='Anesthesia', profiles_version='synthetic@1')
                workspace = models.Workspace.objects.create(name='Anesthesia', category=category)
                self.assertFalse(features.anesthesia_for(loaded(workspace)))

    def test_it_reads_the_categorys_slug_and_nothing_else(self):
        # never a setting: every switch and every scope the settings give answer alike
        for overrides in ({}, {'ICD10': 'on', 'AUTO_ANSWER': 'auto'}, {'ICD10': 'checker', 'CMS_FACTS': 'checker'},
                          {'FEATURE_SPECIALTIES': ('gastroenterology',)}, {'FEATURE_SPECIALTIES': (ANESTHESIA,)},
                          {'FEATURE_SPECIALTIES': ('all',)}):
            with self.subTest(overrides=overrides):
                self.assertEqual(self.answered(**overrides), {slug: slug == ANESTHESIA for slug in SPECIALTIES})
        # nor the workspace's name, its closed and synthetic marks, the category's name or the practice's added
        # specialties
        named_in = loaded(specialty_workspace(ANESTHESIA, name='Gastroenterology'))
        named_out = loaded(specialty_workspace('gastroenterology', name='Anesthesia'))
        self.assertEqual((features.anesthesia_for(named_in), features.anesthesia_for(named_out)), (True, False))
        closed = loaded(self.workspaces[ANESTHESIA])
        closed.closed_at, closed.synthetic_only, closed.category.name = timezone.now(), False, 'Gastroenterology'
        closed.added_specialties = ['gastroenterology']
        self.assertTrue(features.anesthesia_for(closed))
        renamed = loaded(self.workspaces['gastroenterology'])
        renamed.category.name, renamed.added_specialties = 'Anesthesia', [ANESTHESIA]
        self.assertFalse(features.anesthesia_for(renamed))

    def test_no_statement_when_loaded_and_the_categorys_row_alone_when_not(self):
        unsaved = models.Workspace(name='Synthetic practice with no category')
        self.assertIsNone(unsaved.category_id)
        with self.assertNumQueries(0):
            self.assertFalse(features.anesthesia_for(unsaved))
        for slug in SPECIALTIES:
            workspace = loaded(self.workspaces[slug])
            with self.subTest(slug=slug), self.assertNumQueries(0):
                features.anesthesia_for(workspace)
        bare = models.Workspace.objects.get(pk=self.workspaces[ANESTHESIA].pk)
        with CaptureQueriesContext(connection) as ran:
            self.assertTrue(features.anesthesia_for(bare))
        self.assertEqual(len(ran.captured_queries), 1)
        sql = ran.captured_queries[0]['sql']
        self.assertIn('"studio_category"', sql)
        for other in ('"studio_workspace"', '"studio_encounter"', '"studio_membership"', '"studio_codinground"'):
            self.assertNotIn(other, sql)

    def test_its_slug_is_provisionings_and_the_settings(self):
        from studio.fable import anesthesia as one_copy
        from studio.fable import specialty as check
        self.assertEqual(features.ANESTHESIA, ANESTHESIA)
        # one copy (S1's refutation, F2): the reader and the specialty check read the same object, from one module
        self.assertIs(features.ANESTHESIA, one_copy.ANESTHESIA)
        self.assertIs(check.ANESTHESIA, one_copy.ANESTHESIA)
        self.assertIn(one_copy.ANESTHESIA, check.SUBJECTS)
        self.assertEqual(provision.SPECIALTIES[features.ANESTHESIA], ('Anesthesia', 'fable-coding@1'))
        self.assertIn(features.ANESTHESIA, settings.SPECIALTY_SLUGS)
        self.assertIn(features.ANESTHESIA, SPECIALTIES)


class MixesAnesthesiaTests(SimpleTestCase):
    """Ruling R2 (the owner's D960): features.mixes_anesthesia - whether a practice holding these slugs would mix
    anesthesia with another specialty, which studio.specialty refuses. Pure: a SimpleTestCase, so any statement it made
    would fail here."""

    def test_anesthesia_beside_any_other_slug_mixes_and_nothing_else_does(self):
        others = [slug for slug in SPECIALTIES if slug != ANESTHESIA]
        self.assertFalse(features.mixes_anesthesia([]))
        self.assertFalse(features.mixes_anesthesia([ANESTHESIA]))
        self.assertFalse(features.mixes_anesthesia((ANESTHESIA, ANESTHESIA)))
        self.assertFalse(features.mixes_anesthesia(others))  # every other practice, however many it holds
        for other in [*others, 'synthetic-coding', 'cardiology']:
            with self.subTest(other=other):
                self.assertFalse(features.mixes_anesthesia([other]))
                self.assertTrue(features.mixes_anesthesia([ANESTHESIA, other]))
                self.assertTrue(features.mixes_anesthesia([other, ANESTHESIA]))
        self.assertTrue(features.mixes_anesthesia(['vascular-surgery-vein', 'bariatrics-weight-loss', ANESTHESIA]))
        # whole slugs as written: one that is not anesthesia's mixes nothing; a value that is no slug is not counted
        for near in ('Anesthesia', 'anesthesiology', 'anaesthesia', 'anesthesia '):
            with self.subTest(near=near):
                self.assertFalse(features.mixes_anesthesia(['gastroenterology', near]))
        self.assertFalse(features.mixes_anesthesia([ANESTHESIA, None, 7]))


class AnesthesiaOneReaderTests(SimpleTestCase):
    """Ruling R1's source test, beside R3-1's (risk: a module that tells an anesthesia workspace by its own reading of a
    category's slug, rather than asking features.anesthesia_for, routes by category outside the named exception). As S1's
    refutation (F2) left it: one copy of the slug (studio/fable/anesthesia.py), no module exempt, the round's context
    key no second constant equal to the slug, and Dictation's tree read too - each former blind spot shown red."""

    def test_the_reader_finds_every_form_the_slug_takes(self):
        reads = {
            "x = workspace.category.slug == 'anesthesia'\n": 1,
            "x = slug in ('gastroenterology', 'anesthesia')\n": 1,
            "x = models.Workspace.objects.filter(category__slug='anesthesia')\n": 1,
            "x = {'anesthesia': 1}\n": 1,
            "x = workspace.category.name == 'Anesthesia'\n": 1,
            'from studio import features\nx = slug == features.ANESTHESIA\n': 1,
            'from studio.features import ANESTHESIA\nx = slug == ANESTHESIA\n': 2,
            "ANESTHESIA = 'anesthesia'\n": 2,
            "ANESTHESIA_KEY = 'anesthesia'\n": 1,  # S1's context key: a second constant equal to the slug (F2)
        }
        for source, count in reads.items():
            with self.subTest(source=source):
                self.assertEqual(len(anesthesia_reads(source)), count, anesthesia_reads(source))
        not_reads = (
            '"""Prose naming anesthesia and the anesthesia record, never holding the slug."""\n',
            "# 'anesthesia', in a comment\nx = 1\n",
            "x = 'anesthesia@1'\n",
            "x = 'anesthesiologist'\n",
            "x = 'anesthesia_mode'\n",
            'x = features.anesthesia_for(workspace)\n',
            'x = context.get(ANESTHESIA_KEY)\n',
        )
        for source in not_reads:
            with self.subTest(source=source):
                self.assertEqual(anesthesia_reads(source), [])

    def test_the_reader_finds_the_one_copy_and_its_readers(self):
        # the positive control on real code: the one copy is written once, and the one reader reads it
        files = source_files(ANESTHESIA_TREES)
        (line,) = slug_literals(files[ONE_COPY])
        self.assertEqual(set(anesthesia_reads(files[ONE_COPY])), {f'line {line}: ANESTHESIA', f"line {line}: 'anesthesia'"})
        for path in ('studio/features.py', 'studio/fable/specialty.py'):
            with self.subTest(path=path):
                found = anesthesia_reads(files[path])
                self.assertTrue(any(item.endswith('import ANESTHESIA from anesthesia')
                                    or item.endswith('import ANESTHESIA from fable.anesthesia') for item in found), found)
                self.assertGreaterEqual(sum(item.endswith(': ANESTHESIA') for item in found), 2)
                # it reads the one copy, and writes no slug: the check's one literal is its row's name, as written
                self.assertEqual(slug_literals(files[path], NAME_HOLDERS.get(path)), [])
                self.assertEqual(len(slug_literals(files[path])), 1 if path in NAME_HOLDERS else 0)

    def test_no_other_module_holds_the_slug(self):
        files = source_files(ANESTHESIA_TREES)
        # the walk read the trees: the coding path's, the page's, the console's and Dictation's modules among them
        self.assertLessEqual({'studio/jobs.py', 'studio/specialty.py', 'studio/customer.py', 'studio/fable/prompts.py',
                              'studio/fable/result.py', 'studio/console.py', 'dictation/handoff.py',
                              'dictation/jobs.py', *ANESTHESIA_HOLDERS}, set(files))
        self.assertEqual(slug_violations(files), [], 'ask studio.features.anesthesia_for instead')
        holders = {path for path, text in files.items() if anesthesia_reads(text)}
        self.assertEqual(holders, set(ANESTHESIA_HOLDERS))

    def test_the_rounds_context_key_is_not_the_slug_and_the_job_asks_the_one_reader(self):
        from studio import jobs
        source = (ROOT / 'studio' / 'jobs.py').read_text(encoding='utf-8')
        self.assertEqual(anesthesia_reads(source), [])  # no form of the slug in the job at all
        self.assertNotEqual(jobs.ANESTHESIA_KEY.casefold(), features.ANESTHESIA)
        self.assertEqual(jobs.ANESTHESIA_KEY, 'anesthesia_mode')
        # and the job asks the one reader, once: modes_for calls features.anesthesia_for
        tree = ast.parse(source)
        calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                 and node.func.attr == 'anesthesia_for' and isinstance(node.func.value, ast.Name)
                 and node.func.value.id == 'features']
        self.assertEqual(len(calls), 1)

    def test_each_former_blind_spot_now_goes_red(self):
        files = source_files(ANESTHESIA_TREES)
        self.assertEqual(slug_violations(files), [])  # the tree as it is: green, so each red below is the change's
        # (1) a second copy of the slug beside the one copy - the specialty check's own, as S1 left it
        check = 'studio/fable/specialty.py'
        second = {**files, check: files[check] + "\nANESTHESIA = 'anesthesia'\n"}
        self.assertTrue(any(item.startswith(f'{check}: writes the slug as a literal') for item in slug_violations(second)),
                        slug_violations(second))
        # (2) the round's context key a second constant equal to the slug, in studio/jobs.py, which S1's test exempted
        jobs_path = 'studio/jobs.py'
        self.assertEqual(files[jobs_path].count("ANESTHESIA_KEY = 'anesthesia_mode'\n"), 1)
        keyed = {**files, jobs_path: files[jobs_path].replace("ANESTHESIA_KEY = 'anesthesia_mode'\n",
                                                              "ANESTHESIA_KEY = 'anesthesia'\n", 1)}
        found = slug_violations(keyed)
        self.assertTrue(any(item.startswith(f'{jobs_path}: holds the slug') for item in found), found)
        self.assertTrue(any(item.startswith(f'{jobs_path}: writes the slug as a literal') for item in found), found)
        # (3) a Dictation module that holds the slug: red now, and unread by S1's trees (studio/, cptstudio/)
        handoff = 'dictation/handoff.py'
        dictated = {**files, handoff: files[handoff] + "\nPRACTICE = 'anesthesia'\n"}
        self.assertTrue(any(item.startswith(f'{handoff}: holds the slug') for item in slug_violations(dictated)),
                        slug_violations(dictated))
        s1_trees = {path: text for path, text in dictated.items() if not path.startswith('dictation/')}
        self.assertEqual(slug_violations(s1_trees), [])
        # (1b) the check's name written as the slug - the slug, under another name's cover
        named = {**files, check: files[check].replace("        'Anesthesia',\n", "        'anesthesia',\n", 1)}
        self.assertNotEqual(named[check], files[check])
        self.assertTrue(any(item.startswith(f'{check}: writes the slug as a literal') for item in slug_violations(named)),
                        slug_violations(named))
        # (5) the output contract's field name compared with a slug, or the word assigned in prompts.py a second time
        console = 'studio/console.py'
        compared = {**files, console: files[console]
                    + '\nRED = lambda workspace: workspace.category.slug == prompts.ANESTHESIA_BLOCK\n'}
        self.assertTrue(any(item.startswith(f'{console}: compares ANESTHESIA_BLOCK') for item in slug_violations(compared)),
                        slug_violations(compared))
        contract = FIELD_NAME[0]
        again = {**files, contract: files[contract] + "\nSLUG = 'anesthesia'\n"}
        self.assertTrue(any(item.startswith(f'{contract}: writes the slug as a literal') for item in slug_violations(again)),
                        slug_violations(again))
        twice = {**files, contract: files[contract] + "\nANESTHESIA_BLOCK = 'anesthesia'\n"}
        self.assertIn(f'{contract}: assigns ANESTHESIA_BLOCK the word 2 times, not once', slug_violations(twice))
        # the name used as a key in a comparison reads a row's block, not the name: green; the name itself, red
        self.assertEqual(field_compared('x = row[ANESTHESIA_BLOCK] is None\ny = item.get(ANESTHESIA_BLOCK) == {}\n'), [])
        self.assertEqual(field_compared('x = str(prompts.ANESTHESIA_BLOCK) in slugs\ny = ANESTHESIA_BLOCK != slug\n'),
                         [1, 2])
        # (4) the one copy written twice, or not at all
        self.assertIn(f'{ONE_COPY}: writes the slug 2 times, not once',
                      slug_violations({**files, ONE_COPY: files[ONE_COPY] + "\nAGAIN = 'anesthesia'\n"}))
        self.assertIn(f'{ONE_COPY}: writes the slug 0 times, not once',
                      slug_violations({**files, ONE_COPY: '"""Emptied."""\n'}))


class SettingsTests(SimpleTestCase):
    """Each of the four refuses a value outside its set at import (cptstudio/settings.py), so neither the web nor the
    worker starts with it."""

    def test_the_defaults_are_both_off_high_and_gastroenterology(self):
        fresh = fresh_settings()
        self.assertEqual((fresh.ICD10, fresh.AUTO_ANSWER, fresh.ANSWER_EFFORT, fresh.FEATURE_SPECIALTIES),
                         ('off', 'off', 'high', ('gastroenterology',)))
        # the switches' sets, named once, which settings.py checks against and for_workspace refuses outside of
        self.assertEqual((fresh.ICD10_MODES, fresh.AUTO_ANSWER_MODES),
                         ({'off', 'on', 'checker'}, {'off', 'show', 'auto'}))
        self.assertEqual((settings.ICD10_MODES, settings.AUTO_ANSWER_MODES),
                         (fresh.ICD10_MODES, fresh.AUTO_ANSWER_MODES))

    def test_each_switch_takes_its_own_values_and_refuses_any_other(self):
        for variable, setting, values, refused, message in (
                ('CPT_STUDIO_ICD10', 'ICD10', ('off', 'on', 'checker'),
                 ('', 'ON', 'Off', 'yes', 'true', '1', 'show', ' on', 'on '),
                 'CPT_STUDIO_ICD10 must be off, on or checker'),
                ('CPT_STUDIO_AUTO_ANSWER', 'AUTO_ANSWER', ('off', 'show', 'auto'),
                 ('', 'on', 'SHOW', 'Auto', 'checker', 'automatic', ' auto'),
                 'CPT_STUDIO_AUTO_ANSWER must be off, show or auto')):
            for value in values:
                with self.subTest(variable=variable, value=value):
                    self.assertEqual(getattr(fresh_settings(**{variable: value}), setting), value)
            for value in refused:
                with self.subTest(variable=variable, refused=value):
                    with self.assertRaisesRegex(RuntimeError, message):
                        fresh_settings(**{variable: value})

    def test_the_answer_effort_takes_exactly_the_coders_efforts(self):
        fresh = fresh_settings()
        self.assertEqual(fresh.CODING_EFFORTS, {'low', 'medium', 'high', 'xhigh', 'max'})
        for value in sorted(fresh.CODING_EFFORTS):
            with self.subTest(value=value):
                self.assertEqual(fresh_settings(CPT_STUDIO_ANSWER_EFFORT=value).ANSWER_EFFORT, value)
                self.assertEqual(fresh_settings(CPT_STUDIO_CODING_EFFORT=value).CODING_EFFORT, value)
        for value in ('', 'HIGH', 'ultra', 'off', 'minimal', ' high'):
            with self.subTest(refused=value):
                with self.assertRaisesRegex(RuntimeError, 'CPT_STUDIO_ANSWER_EFFORT must be low, medium, high'):
                    fresh_settings(CPT_STUDIO_ANSWER_EFFORT=value)
                with self.assertRaisesRegex(RuntimeError, 'CPT_STUDIO_CODING_EFFORT must be low, medium, high'):
                    fresh_settings(CPT_STUDIO_CODING_EFFORT=value)

    def test_the_scope_takes_known_slugs_comma_separated_and_round_trips(self):
        for listed in (('gastroenterology',), ('neurosurgery',), ('orthopedic-surgery',),
                       ('neurosurgery', 'gastroenterology'), ('gastroenterology', 'neurosurgery', 'orthopedic-surgery'),
                       ('orthopedic-surgery', 'neurosurgery', 'gastroenterology'), ('vascular-surgery-vein',),
                       ('bariatrics-weight-loss',),
                       ('bariatrics-weight-loss', 'vascular-surgery-vein', 'gastroenterology'),
                       ('ophthalmology-eyes',), ('ophthalmology-eyes', 'bariatrics-weight-loss', 'gastroenterology'),
                       ('anesthesia',), ('gastroenterology', 'anesthesia'), ('anesthesia', 'ophthalmology-eyes'),
                       SPECIALTIES):
            with self.subTest(listed=listed):
                read = fresh_settings(CPT_STUDIO_FEATURE_SPECIALTIES=','.join(listed)).FEATURE_SPECIALTIES
                self.assertIsInstance(read, tuple)
                self.assertEqual(read, listed)  # the order given, each once
                self.assertEqual(','.join(read), ','.join(listed))

    def test_the_scope_refuses_an_unknown_slug_an_empty_list_a_repeat_and_a_space(self):
        for value in ('', ',', 'cardiology', 'synthetic-coding', 'Gastroenterology', 'GASTROENTEROLOGY',
                      'gastroenterology,', ',gastroenterology', 'gastroenterology,,neurosurgery',
                      'gastroenterology,gastroenterology', 'neurosurgery,gastroenterology,neurosurgery',
                      'gastroenterology, neurosurgery', ' gastroenterology', 'gastroenterology ',
                      'gastroenterology;neurosurgery', 'gastroenterology neurosurgery', 'orthopedic_surgery',
                      'gastroenterology,cardiology', 'vascular-surgery', 'vascular_surgery_vein', 'bariatrics',
                      'Bariatrics (weight loss)', 'vascular-surgery-vein,vascular-surgery-vein', 'ophthalmology',
                      'eyes', 'ophthalmology_eyes', 'Ophthalmology (eyes)', 'ophthalmology-eyes,ophthalmology-eyes',
                      'Anesthesia', 'anaesthesia', 'anesthesiology', 'anesthesia,anesthesia',
                      'ophthalmology-eyes,anesthesia,ophthalmology-eyes'):
            with self.subTest(refused=value):
                with self.assertRaisesRegex(RuntimeError, 'CPT_STUDIO_FEATURE_SPECIALTIES must name one or more of'):
                    fresh_settings(CPT_STUDIO_FEATURE_SPECIALTIES=value)


    def test_the_scope_takes_all_alone_as_every_category(self):
        # D-X-92: CPT_STUDIO_FEATURE_SPECIALTIES=all is read as ('all',) - a tuple of strings, the shape the installer's
        # ast reader and the package's readers already take - from the one copy FEATURE_SCOPE_ALL, which for_workspace
        # reads too (a refusal here FAILS, it is not an error)
        try:
            fresh = fresh_settings(CPT_STUDIO_FEATURE_SPECIALTIES='all')
        except RuntimeError as refused:
            self.fail(f'cptstudio/settings.py refused the scope all: {refused}')
        self.assertEqual(fresh.FEATURE_SCOPE_ALL, 'all')
        self.assertEqual(fresh.FEATURE_SPECIALTIES, ('all',))
        self.assertIsInstance(fresh.FEATURE_SPECIALTIES, tuple)
        self.assertEqual(','.join(fresh.FEATURE_SPECIALTIES), 'all')  # round-trips as the installer writes it
        self.assertEqual(settings.FEATURE_SCOPE_ALL, fresh.FEATURE_SCOPE_ALL)

    def test_the_scope_refuses_all_beside_a_slug_in_another_case_spaced_or_beside_an_empty_member(self):
        # fail closed: 'all' is a scope alone and as written, or the import stops
        for value in ('all,gastroenterology', 'gastroenterology,all', 'neurosurgery,all,orthopedic-surgery', 'all,all',
                      'ALL', 'All', 'aLL', ' all', 'all ', ' all ', 'all,', ',all', 'all,,gastroenterology',
                      'all;gastroenterology', 'all gastroenterology', 'all\t', 'every', '*'):
            with self.subTest(refused=value):
                with self.assertRaisesRegex(RuntimeError, 'CPT_STUDIO_FEATURE_SPECIALTIES must name one or more of '
                                                          '.* or be all, alone'):
                    fresh_settings(CPT_STUDIO_FEATURE_SPECIALTIES=value)


class SpecialtyParityTests(SimpleTestCase):
    """D-X-45: the slugs live in three places - settings' literal, provisioning's specialties and the installer's names
    - and settings cannot import provisioning, so a test holds them equal."""

    def test_the_settings_slugs_are_provisionings_specialties(self):
        self.assertEqual(settings.SPECIALTY_SLUGS, set(provision.SPECIALTIES))
        self.assertEqual(fresh_settings().SPECIALTY_SLUGS, set(provision.SPECIALTIES))  # the file's own literal
        self.assertEqual(set(SPECIALTIES), set(provision.SPECIALTIES))

    def test_the_installers_specialties_are_the_settings_and_its_scope_is_inside_them(self):
        if not INSTALLER.exists():
            self.skipTest(NO_INSTALLER)
        installer = installer_constants('SPECIALTY_NAMES', 'FEATURE_SPECIALTIES')
        self.assertEqual(set(installer['SPECIALTY_NAMES']), settings.SPECIALTY_SLUGS)
        # the scope: 'all' alone (what release 3 installs, D-X-92), or slugs the settings hold
        scope = tuple(installer['FEATURE_SPECIALTIES'])
        self.assertTrue(scope == (settings.FEATURE_SCOPE_ALL,) or set(scope) <= settings.SPECIALTY_SLUGS, scope)
        # and the names a workspace is provisioned with are provisioning's own (the installer's labels)
        self.assertEqual(installer['SPECIALTY_NAMES'],
                         {slug: name for slug, (name, _) in provision.SPECIALTIES.items()})

    def test_all_is_no_specialtys_slug(self):
        # D-X-92: a scope of slugs never means every category, so no specialty is provisioned as 'all' - the settings'
        # literal, provisioning's specialties, and the file's own copies
        fresh = fresh_settings()
        self.assertEqual((settings.FEATURE_SCOPE_ALL, fresh.FEATURE_SCOPE_ALL), ('all', 'all'))
        self.assertNotIn(settings.FEATURE_SCOPE_ALL, settings.SPECIALTY_SLUGS)
        self.assertNotIn(fresh.FEATURE_SCOPE_ALL, fresh.SPECIALTY_SLUGS)
        self.assertNotIn(settings.FEATURE_SCOPE_ALL, provision.SPECIALTIES)

    def test_the_installers_four_values_are_values_the_settings_accept(self):
        # each container is given the installer's constants (ops/install.py runtime_env, FEATURE_SETTINGS_ENV): a value
        # settings.py would refuse stops the container at import, so the two are held together here, before an install
        if not INSTALLER.exists():
            self.skipTest(NO_INSTALLER)
        # release 4.1 (D-R41-5): and the fifth, CMS_FACTS, which the installer now gives ('checker')
        installer = installer_constants('ICD10', 'AUTO_ANSWER', 'ANSWER_EFFORT', 'FEATURE_SPECIALTIES', 'CMS_FACTS')
        given = fresh_settings(CPT_STUDIO_ICD10=installer['ICD10'], CPT_STUDIO_AUTO_ANSWER=installer['AUTO_ANSWER'],
                               CPT_STUDIO_ANSWER_EFFORT=installer['ANSWER_EFFORT'],
                               CPT_STUDIO_FEATURE_SPECIALTIES=','.join(installer['FEATURE_SPECIALTIES']),
                               CPT_STUDIO_CMS_FACTS=installer['CMS_FACTS'])
        self.assertEqual((given.ICD10, given.AUTO_ANSWER, given.ANSWER_EFFORT, given.FEATURE_SPECIALTIES,
                          given.CMS_FACTS),
                         (installer['ICD10'], installer['AUTO_ANSWER'], installer['ANSWER_EFFORT'],
                          tuple(installer['FEATURE_SPECIALTIES']), installer['CMS_FACTS']))
        self.assertEqual(installer['CMS_FACTS'], 'checker')
