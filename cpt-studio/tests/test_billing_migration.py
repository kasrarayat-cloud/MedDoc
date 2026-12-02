"""Release 4, lane BC: migration 0029 (billing's five tables) as the installer judges it, the disposal graph, and release
3 serving beside the new tables (a switch-back window): what it leaves, the next forward settles. Synthetic data only."""
from __future__ import annotations

import ast
import importlib.util
import io
from pathlib import Path

from django.core.management import call_command
from django.db import connection
from django.test import TestCase, override_settings
from django.utils import timezone

from studio import billing, disposal, intake, models, state
from tests.support import coding as f

ROOT = Path(__file__).resolve().parents[1]
MIGRATION = ROOT / 'studio' / 'migrations' / '0029_r4_billing.py'
TABLES = {'BillingAccount', 'BillableDocument', 'FundsRequest', 'LedgerEntry', 'MonthlyBill'}
Round = models.CodingRound


def load_install():
    spec = importlib.util.spec_from_file_location('install_lane_bc_migration', ROOT / 'ops' / 'install.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class MigrationTests(TestCase):
    def test_the_installers_own_reader_finds_0029_safe(self):
        verdict = load_install().migration_verdict(MIGRATION.read_text(encoding='utf-8'))
        self.assertTrue(verdict['safe'], verdict['why'])
        self.assertEqual({line.split(':')[0] for line in verdict['why'] if 'new table' in line}, TABLES)
        # the control: the same reader refuses a data migration and a constraint on an existing table
        for refused in ("operations = [migrations.RunPython(code=forwards)]",
                        "operations = [migrations.AddConstraint(model_name='encounter', constraint=c)]"):
            source = f'from django.db import migrations\nclass Migration(migrations.Migration):\n    {refused}\n'
            self.assertFalse(load_install().migration_verdict(source)['safe'], refused)

    def test_0029_creates_the_five_tables_and_only_their_constraints_and_indexes(self):
        tree = ast.parse(MIGRATION.read_text(encoding='utf-8'))
        operations = next(node.value.elts for node in ast.walk(tree) if isinstance(node, ast.Assign)
                          and getattr(node.targets[0], 'id', None) == 'operations')
        kinds = [(call.func.attr, next(kw.value.value for kw in call.keywords if kw.arg in ('name', 'model_name')))
                 for call in operations]
        self.assertEqual({name for kind, name in kinds if kind == 'CreateModel'}, TABLES)
        self.assertEqual({kind for kind, _ in kinds}, {'CreateModel', 'AddConstraint', 'AddIndex'})
        self.assertEqual({name.lower() for kind, name in kinds if kind != 'CreateModel'} - {t.lower() for t in TABLES},
                         set())

    def test_the_models_and_the_migrations_agree(self):
        out = io.StringIO()
        call_command('makemigrations', 'studio', '--check', '--dry-run', stdout=out, stderr=out)
        self.assertIn('No changes detected', out.getvalue())

    def test_disposal_keeps_every_billing_table_and_destroys_none(self):
        destroyed = {model for model, _ in disposal.DISPOSAL_TABLES}
        for name in TABLES:
            with self.subTest(table=name):
                self.assertIn(getattr(models, name), disposal.KEPT_MODELS)
                self.assertNotIn(getattr(models, name), destroyed)

    def test_the_tables_exist_with_their_unique_keys(self):
        with connection.cursor() as cursor:
            tables = set(connection.introspection.table_names(cursor))
            constraints = connection.introspection.get_constraints(cursor, 'studio_ledgerentry')
        self.assertTrue({f'studio_{name.lower()}' for name in TABLES} <= tables)
        self.assertTrue(any(c['unique'] and c['columns'] == ['idem_key'] for c in constraints.values()))


class SwitchBackTests(TestCase):
    """Release 3 serving beside the tables (billing as off: release 3 has no hook), then release 4 again."""

    def setUp(self):
        self.ws = f.workspace('Synthetic switch-back practice')
        self.reviewer = f.member(self.ws)

    def document(self, billable):
        enc = f.encounter(self.ws, self.reviewer)
        f.paste(enc, self.reviewer)
        if billable:
            with override_settings(BILLING='enforce'):
                admission = billing.check_upload(models.Membership.objects.get(user=self.reviewer))
                billing.record_billable(enc, admission)
        Round.objects.create(encounter=enc, revision=enc.current_revision, number=1, trigger=Round.UPLOAD, context={})
        return enc

    def test_rounds_that_finish_during_it_are_settled_by_the_startup_sweep_and_its_uploads_never(self):
        billable = self.document(True)
        # release 3 serves (billing as off): an upload through intake, and its worker writes both rounds done and
        # refreshes each document's state, as every done write does - with the commit hooks run, so the window's
        # mode decides what is written (refutation BC-r1-3-7: an update() calls no hook in any mode, and an
        # unbillable fixture is unbillable by construction)
        with override_settings(BILLING='off'), self.captureOnCommitCallbacks(execute=True):
            during = intake.create_encounter(membership=models.Membership.objects.get(user=self.reviewer),
                                             user=self.reviewer, title='Synthetic note', text=f.NOTE)
            for enc in (billable, during):
                Round.objects.filter(encounter=enc).update(state=Round.DONE, finished_at=timezone.now())
                state.refresh(enc)
        self.assertEqual(models.LedgerEntry.objects.count(), 0)
        self.assertFalse(models.BillableDocument.objects.filter(encounter=during).exists())
        with override_settings(BILLING='enforce'):
            billing.worker_start()
            billing.worker_start()
        self.assertEqual([(row.kind, row.encounter_id) for row in models.LedgerEntry.objects.all()],
                         [('document_charge', billable.pk)])
