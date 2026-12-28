"""Release 4.5 (the page check, studio.pagecheck): migration 0032 as the installer judges it, and the switch-back window.
It adds one nullable JSON column with no database default to studio_codinground (a round's page facts), so the
installer's gate reads it safe ("nullable"), it locks one table a running release reads or writes
(ops/test_install_fk_targets.py), and release 4.4 - which never names the column - inserts rounds that leave it NULL,
which every surface reads as "no check" (studio.pagecheck.page_check: None). Modelled on
tests/test_specialty_migrations.py. Synthetic data only."""
from __future__ import annotations

import ast
import importlib.util
import uuid
from pathlib import Path

from django.db import connection
from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from studio import jobs, models, pagecheck, state
from tests.support import coding as f

ROOT = Path(__file__).resolve().parents[1]
NAME = '0032_codinground_page_facts'
Round = models.CodingRound


def load_install():
    spec = importlib.util.spec_from_file_location('install_r45_migration', ROOT / 'ops' / 'install.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def source() -> str:
    return (ROOT / 'studio' / 'migrations' / f'{NAME}.py').read_text(encoding='utf-8')


class MigrationShapeTests(SimpleTestCase):
    def test_the_installers_gate_reads_it_safe_with_its_one_reason(self):
        install = load_install()
        self.assertEqual(install.migration_verdict(source()), {'safe': True, 'why': ['codinground.page_facts: nullable']})
        # the control: the same reader refuses the same column with a database default or not null
        for refused in (source().replace('models.JSONField(blank=True, null=True)', 'models.JSONField(default=dict)'),
                        source().replace('models.JSONField(blank=True, null=True)', 'models.JSONField()')):
            self.assertNotEqual(refused, source())
            self.assertFalse(install.migration_verdict(refused)['safe'])

    def test_it_adds_one_nullable_column_to_one_table_after_0031(self):
        tree = ast.parse(source())
        operations = next(node.value.elts for node in ast.walk(tree) if isinstance(node, ast.Assign)
                          and getattr(node.targets[0], 'id', None) == 'operations')
        self.assertEqual(len(operations), 1)
        [operation] = operations
        self.assertEqual(operation.func.attr, 'AddField')
        keywords = {keyword.arg: keyword.value for keyword in operation.keywords}
        self.assertEqual((keywords['model_name'].value, keywords['name'].value), ('codinground', 'page_facts'))
        field = keywords['field']
        self.assertEqual(field.func.attr, 'JSONField')  # no foreign key: one table locked, no index made
        self.assertEqual({keyword.arg: keyword.value.value for keyword in field.keywords}, {'blank': True, 'null': True})
        dependencies = next(node.value for node in ast.walk(tree) if isinstance(node, ast.Assign)
                            and getattr(node.targets[0], 'id', None) == 'dependencies')
        self.assertEqual([item.elts[1].value for item in dependencies.elts], ['0031_codinground_specialty_check'])
        leaves = sorted(path.stem for path in (ROOT / 'studio' / 'migrations').glob('0*.py'))
        self.assertEqual(leaves[leaves.index(NAME):], [NAME, '0033_legal_hold',  # tests/test_legal_hold.py's
                                                      '0034_workspace_time_zone'])  # tests/test_zones.py's


class SwitchBackTests(TestCase):
    """Release 4.4's own inserts and reads, by the columns it names (never page_facts), on this schema."""

    def test_release_44s_inserts_leave_the_column_null_and_read_as_no_check(self):
        category = models.Category.objects.create(slug=f.GI, name='Gastroenterology', profiles_version='gi@1')
        by = f.user()
        workspace = models.Workspace.objects.create(name='Synthetic older release', category=category)
        enc = f.encounter(workspace, by)
        revision = f.paste(enc, by)
        round_id, now = uuid.uuid4(), timezone.now()
        with connection.cursor() as cursor:
            cursor.execute('INSERT INTO studio_codinground (id, encounter_id, revision_id, number, trigger, context, '
                           'state, codes, questions, problems, citations, error, failure_kind, created_at) VALUES '
                           "(%s, %s, %s, 1, 'upload', '{}', 'failed', '[]', '[]', '[]', '{}', '', 'busy', %s)",
                           [round_id, enc.pk, revision.pk, now])
        round_ = Round.objects.get(pk=round_id)
        self.assertIsNone(round_.page_facts)
        self.assertIsNone(pagecheck.page_check(round_.page_facts))
        self.assertEqual(state.derive(round_), state.FAILED)
        # and the ORM insert a release that never names it makes (start_round) too
        queued = jobs.start_round(enc, revision, Round.RETRY, by)
        queued.refresh_from_db()
        self.assertIsNone(queued.page_facts)

    def test_a_stored_record_reads_back_as_written(self):
        category = models.Category.objects.create(slug=f.GI, name='Gastroenterology', profiles_version='gi@1')
        by = f.user()
        workspace = models.Workspace.objects.create(name='Synthetic', category=category)
        enc = f.encounter(workspace, by)
        revision = f.paste(enc, by)
        queued = jobs.start_round(enc, revision, Round.UPLOAD, by)
        made = pagecheck.record({'ok': True, 'pages': 2, 'fields': 0, 'xfa': False, 'late': False,
                                 'page': [{'n': 1, 'read': True, 'chars': 0, 'hidden': 0, 'cover': 1.0, 'dpi': 300.0,
                                           'paints': 0, 'turn': [0, 0, 0, 0], 'rotate': 0, 'wide': False,
                                           'widgets': 0},
                                          {'n': 2, 'read': True, 'chars': 900, 'hidden': 0, 'cover': 0.0, 'dpi': None,
                                           'paints': 0, 'turn': [900, 0, 0, 0], 'rotate': 0, 'wide': False,
                                           'widgets': 0}]}, 'e' * 64)
        Round.objects.filter(pk=queued.pk).update(page_facts=made)
        self.assertEqual(Round.objects.get(pk=queued.pk).page_facts, made)
        self.assertEqual(pagecheck.page_check(Round.objects.get(pk=queued.pk).page_facts)['warnings'][0]['pages'], [1])
