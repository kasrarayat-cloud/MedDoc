"""D572 (the build specification 2.3, 8.9 and 9.5): migrations 0030 and 0031 as the installer judges them, and the
switch-back window. Each adds one nullable JSON column with no database default to one table (0030 the workspace's
added specialties, 0031 a round's check record), so the installer's gate reads both safe ("nullable"), each locks one
table a running release reads or writes (ops/test_install_fk_targets.py), and release 4.1 - which names neither column
- inserts rows that leave both NULL and reads them back as it always did. Synthetic data only."""
from __future__ import annotations

import ast
import importlib.util
import uuid
from pathlib import Path

from django.db import connection
from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from studio import jobs, models, specialty, state
from tests.support import coding as f

ROOT = Path(__file__).resolve().parents[1]
MIGRATIONS = {'0030_workspace_added_specialties': ('workspace', 'added_specialties'),
              '0031_codinground_specialty_check': ('codinground', 'specialty_check')}
Round = models.CodingRound


def load_install():
    spec = importlib.util.spec_from_file_location('install_d572_migrations', ROOT / 'ops' / 'install.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def source_of(name) -> str:
    return (ROOT / 'studio' / 'migrations' / f'{name}.py').read_text(encoding='utf-8')


class MigrationShapeTests(SimpleTestCase):
    def test_the_installers_gate_reads_both_safe(self):
        install = load_install()
        for name in MIGRATIONS:
            with self.subTest(migration=name):
                verdict = install.migration_verdict(source_of(name))
                self.assertTrue(verdict['safe'], verdict['why'])
                self.assertTrue(any('nullable' in line for line in verdict['why']), verdict['why'])
        # the control: the same reader refuses the same column with a database default or not null
        refused = source_of('0030_workspace_added_specialties').replace(
            'models.JSONField(blank=True, null=True)', 'models.JSONField(default=list)')
        self.assertNotEqual(refused, source_of('0030_workspace_added_specialties'))
        self.assertFalse(install.migration_verdict(refused)['safe'])

    def test_each_adds_one_nullable_column_to_one_table_in_order(self):
        names = sorted(MIGRATIONS)
        for index, name in enumerate(names):
            with self.subTest(migration=name):
                tree = ast.parse(source_of(name))
                operations = next(node.value.elts for node in ast.walk(tree) if isinstance(node, ast.Assign)
                                  and getattr(node.targets[0], 'id', None) == 'operations')
                self.assertEqual(len(operations), 1)
                [operation] = operations
                self.assertEqual(operation.func.attr, 'AddField')
                keywords = {keyword.arg: keyword.value for keyword in operation.keywords}
                self.assertEqual((keywords['model_name'].value, keywords['name'].value), MIGRATIONS[name])
                field = keywords['field']
                self.assertEqual(field.func.attr, 'JSONField')  # no foreign key: one table locked, no index made
                self.assertEqual({keyword.arg: keyword.value.value for keyword in field.keywords},
                                 {'blank': True, 'null': True})
                dependencies = next(node.value for node in ast.walk(tree) if isinstance(node, ast.Assign)
                                    and getattr(node.targets[0], 'id', None) == 'dependencies')
                expected = '0029_r4_billing' if index == 0 else names[index - 1]
                self.assertEqual([item.elts[1].value for item in dependencies.elts], [expected])
        leaves = sorted(path.stem for path in (ROOT / 'studio' / 'migrations').glob('0*.py'))
        # the two in a row, followed only by release 4.5's page check (tests/test_pagecheck_migration.py) and the legal
        # hold (tests/test_legal_hold.py) and a practice's time zone (tests/test_zones.py): one leaf
        self.assertEqual(leaves[leaves.index(names[0]):], [*names, '0032_codinground_page_facts', '0033_legal_hold',
                                                           '0034_workspace_time_zone'])


class SwitchBackTests(TestCase):
    """Release 4.1's own inserts and reads, by the columns it names (never these two), on this schema."""

    def test_release_41s_inserts_leave_both_columns_null(self):
        category = models.Category.objects.create(slug=f.GI, name='Gastroenterology', profiles_version='gi@1')
        by = f.user()
        workspace_id, round_id = uuid.uuid4(), uuid.uuid4()
        now = timezone.now()
        with connection.cursor() as cursor:
            cursor.execute('INSERT INTO studio_workspace (id, name, category_id, synthetic_only, created_at, closed_at) '
                           'VALUES (%s, %s, %s, true, %s, NULL)', [workspace_id, 'Synthetic older release', category.pk,
                                                                   now])
        workspace = models.Workspace.objects.select_related('category').get(pk=workspace_id)
        self.assertIsNone(workspace.added_specialties)
        self.assertEqual((specialty.held(workspace), specialty.label(workspace)), ([f.GI], 'Gastroenterology'))
        enc = f.encounter(workspace, by)
        revision = f.paste(enc, by)
        with connection.cursor() as cursor:
            cursor.execute('INSERT INTO studio_codinground (id, encounter_id, revision_id, number, trigger, context, '
                           'state, codes, questions, problems, citations, error, failure_kind, created_at) VALUES '
                           "(%s, %s, %s, 1, 'upload', '{}', 'failed', '[]', '[]', '[]', '{}', '', 'busy', %s)",
                           [round_id, enc.pk, revision.pk, now])
        round_ = Round.objects.get(pk=round_id)
        self.assertIsNone(round_.specialty_check)
        self.assertEqual(state.derive(round_), state.FAILED)
        self.assertIsNone(specialty.quote_of(round_))
        # and the ORM inserts a release that never names them make (console.create_workspace, start_round) too
        made = models.Workspace.objects.create(name='Synthetic made', category=category)
        made.refresh_from_db()
        self.assertIsNone(made.added_specialties)
        queued = jobs.start_round(enc, revision, Round.RETRY, by)
        queued.refresh_from_db()
        self.assertIsNone(queued.specialty_check)
