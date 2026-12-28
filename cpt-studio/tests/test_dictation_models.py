"""Dictation Studio's models and migrations (lane F; DS-5 as revision 5 shrinks it; BUILD-PLAN 2.5-2.6, D-DB-8).

Each test names the bad shape it fails on: a migration the installer's gate would refuse; a migration naming two
existing tables; a model changed without its migration; an append-only row an ORM call could delete; a CASCADE that
would delete append-only rows behind ImmutableModel's back; an id that leaks a count where it reaches a URL; a choices
list on a set that grows; a queue row keyed to a row the disposal deletes.

Lane B's B2, step A1 (Auto mode: the lead's D777; BUILD-PLAN 4.1, 4.5, 4.6, 5.2): how a dictation's note type is chosen
(`Dictation.choose_mode`, 'doctor' or 'auto') - the doctor's by default, and the DATABASE's default too, so a row an older
release inserts (it names no mode) is a doctor's; the state `choosing` and the job kind and run purpose `pick_type` in
their columns; migration 0007 one AddField with a database default, which the installer reads as safe; and a pick run a
send of the note writer's own account (dictation.jobs.ACCOUNT_OF), stopped by its holds. Synthetic data only.
"""
import uuid

from django.apps import apps
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import connection, models as djmodels
from django.db.migrations.loader import MigrationLoader
from django.db.migrations.operations import AddField, CreateModel
from django.test import TestCase
from pathlib import Path

from dictation import jobs
from dictation import models as dm
from dictation.agents import steps
from studio.models import ImmutableModel
from tests import dictation_support as ds

CHAIN = ['0001_access', '0002_dictation', '0003_dictation_author', '0004_print_name', '0005_signature', '0006_link',
         '0007_choose_mode', '0008_recording_key', '0009_signature_passkey', '0010_dictation_adds_to',
         '0011_practice_details', '0012_visit', '0013_dictation_time_zone']
APPEND_ONLY = {'DictationAccess', 'DictationHold', 'DictationHoldRelease', 'TranscriptVersion', 'NoteEdit',
               'NoteDecision', 'PrintName', 'NoteSignature', 'NoteFile', 'DictationLink', 'VendorCopyDeletion',
               'VendorCopyDeletionDone', 'RecordingKey', 'PracticeDetails'}
MUTABLE = {'Dictation', 'AudioSegment', 'DictationJob', 'DictationRun', 'NoteDraft'}
UUID_KEYS = {'Dictation', 'DictationRun', 'NoteSignature', 'NoteFile'}
MIGRATIONS = Path(__file__).resolve().parent.parent / 'dictation' / 'migrations'


def dictation_models():
    return {model.__name__: model for model in apps.get_app_config('dictation').get_models()}


class MigrationChainTests(TestCase):
    def test_the_chain_is_the_planned_one_on_studio_0028(self):
        files = sorted(path.stem for path in MIGRATIONS.glob('0*.py'))
        self.assertEqual(files, CHAIN)
        loader = MigrationLoader(None, ignore_no_migrations=True)
        first = loader.disk_migrations[('dictation', '0001_access')]
        self.assertIn(('studio', '0028_r3_run_lookups'), first.dependencies)
        for earlier, later in zip(CHAIN, CHAIN[1:]):
            self.assertIn(('dictation', earlier), loader.disk_migrations[('dictation', later)].dependencies)

    def test_the_installer_reads_every_dictation_migration_as_additive(self):
        from ops import install
        for path in sorted(MIGRATIONS.glob('0*.py')):
            verdict = install.migration_verdict(path.read_text(encoding='utf-8'))
            self.assertTrue(verdict['safe'], (path.name, verdict['why']))

    def test_every_operation_only_adds(self):
        """Read from the loaded operations, not the file's text (a comment naming RunPython is not one): CreateModel,
        AddField, AddIndex and AddConstraint only; no RunPython, no RunSQL, nothing altered, removed or renamed."""
        loader = MigrationLoader(None, ignore_no_migrations=True)
        for name in CHAIN:
            kinds = {type(operation).__name__ for operation in loader.disk_migrations[('dictation', name)].operations}
            self.assertLessEqual(kinds, {'CreateModel', 'AddField', 'AddIndex', 'AddConstraint'}, (name, kinds))

    def test_each_migration_names_at_most_one_existing_table(self):
        """D5 8.1 and DS-5: a foreign key to a table outside Dictation counts, whatever the operation; Dictation's own
        tables are new at Dict-1's install."""
        loader = MigrationLoader(None, ignore_no_migrations=True)
        for name in CHAIN:
            migration = loader.disk_migrations[('dictation', name)]
            named = set()
            for operation in migration.operations:
                fields = []
                if isinstance(operation, CreateModel):
                    fields = [field for _, field in operation.fields]
                elif isinstance(operation, AddField):
                    fields = [operation.field]
                for field in fields:
                    target = getattr(field, 'remote_field', None)
                    if target is None:
                        continue
                    label = (target.model if isinstance(target.model, str) else target.model._meta.label).lower()
                    if not label.startswith('dictation.'):
                        named.add(label)
            self.assertLessEqual(len(named), 1, (name, sorted(named)))
            self.assertTrue(all(label.startswith('studio.') for label in named), (name, sorted(named)))

    def test_the_models_and_their_migrations_agree(self):
        call_command('makemigrations', 'dictation', check=True, dry_run=True, verbosity=0)  # a difference exits 1

    def test_a_model_changed_without_its_migration_fails_the_check(self):
        """DS-3's other half, the negative control of the test above: a field added to a Dictation model with no
        migration makes makemigrations dictation --check exit 1; the field is taken away again whatever happens."""
        field = djmodels.CharField(max_length=5, default='', blank=True)
        field.contribute_to_class(dm.AudioSegment, 'synthetic_unmigrated')
        try:
            with self.assertRaises(SystemExit) as stopped:
                call_command('makemigrations', 'dictation', check=True, dry_run=True, verbosity=0)
            self.assertEqual(stopped.exception.code, 1)
        finally:
            dm.AudioSegment._meta.local_fields.remove(field)
            dm.AudioSegment._meta._expire_cache()
            if hasattr(dm.AudioSegment, 'synthetic_unmigrated'):
                delattr(dm.AudioSegment, 'synthetic_unmigrated')
        call_command('makemigrations', 'dictation', check=True, dry_run=True, verbosity=0)  # and agree again


class ModelShapeTests(TestCase):
    def test_every_planned_model_exists_and_no_other(self):
        self.assertEqual(set(dictation_models()), APPEND_ONLY | MUTABLE)

    def test_append_only_models_refuse_the_orm(self):
        for name, model in dictation_models().items():
            self.assertEqual(issubclass(model, ImmutableModel), name in APPEND_ONLY, name)

    def test_uuid_keys_exactly_where_an_id_reaches_a_url_header_or_file_name(self):
        for name, model in dictation_models().items():
            self.assertEqual(isinstance(model._meta.pk, djmodels.UUIDField), name in UUID_KEYS, name)

    def test_every_foreign_key_protects(self):
        """An ORM cascade deletes append-only rows without asking ImmutableModel, so every key is PROTECT."""
        for name, model in dictation_models().items():
            for field in model._meta.concrete_fields:
                if field.is_relation:
                    self.assertIs(field.remote_field.on_delete, djmodels.PROTECT, f'{name}.{field.name}')

    def test_no_field_carries_choices(self):
        for name, model in dictation_models().items():
            for field in model._meta.concrete_fields:
                self.assertFalse(field.choices, f'{name}.{field.name}')

    def test_house_links_add_no_accessor_to_studio_models(self):
        for name, model in dictation_models().items():
            for field in model._meta.concrete_fields:
                if field.is_relation and field.remote_field.model._meta.app_label == 'studio':
                    self.assertEqual(field.remote_field.related_name, '+', f'{name}.{field.name}')

    def test_the_vendor_copy_queue_names_its_rows_by_plain_ids(self):
        """V1-D-22: a disposal deletes the dictation and its runs, and the queue keeps its rows."""
        for field in dm.VendorCopyDeletion._meta.concrete_fields:
            self.assertFalse(field.is_relation, field.name)
        for name in ('workspace_id', 'dictation_id', 'run_id'):
            self.assertIsInstance(dm.VendorCopyDeletion._meta.get_field(name), djmodels.UUIDField)


class ImmutableRowTests(TestCase):
    """DS-5: an append-only row refuses an ORM update and delete; one raw SQL statement deletes it, as the disposal does
    (studio/disposal.py), which is the only way the sweeps and the disposal remove these rows."""

    def setUp(self):
        self.ws = ds.practice()
        self.user, self.membership = ds.reviewer(self.ws)
        self.dictation = ds.dictation(self.membership, state=dm.Dictation.SIGNED)

    def rows(self):
        signature = dm.NoteSignature.objects.get(dictation=self.dictation)
        run = dm.DictationRun.objects.filter(dictation=self.dictation).first()
        hold = dm.DictationHold.objects.create(account='elevenlabs', reason='auth', http_status=401, run=run)
        queue = dm.VendorCopyDeletion.objects.create(account='elevenlabs', transcription_id='synth' + 'a' * 15,
                                                     workspace_id=self.ws.pk, dictation_id=self.dictation.pk,
                                                     run_id=run.pk, origin=dm.VendorCopyDeletion.SWEEP)
        return {
            'DictationAccess': dm.DictationAccess.objects.filter(workspace=self.ws).first(),
            'DictationHold': hold,
            'DictationHoldRelease': dm.DictationHoldRelease.objects.create(hold=hold, released_by=ds.OPERATOR,
                                                                           note='synthetic release note'),
            'TranscriptVersion': dm.TranscriptVersion.objects.filter(dictation=self.dictation).first(),
            'NoteEdit': dm.NoteEdit.objects.create(draft=signature.draft, op={'kind': 'synthetic'},
                                                   created_by=self.user),
            'NoteDecision': dm.NoteDecision.objects.create(draft=signature.draft, start=0, end=1, choice='leave_out',
                                                           decided_by=self.user),
            'PrintName': signature.print_name,
            'NoteSignature': signature,
            'NoteFile': dm.NoteFile.objects.create(signature=signature, fmt='pdf', stored_name='a' * 48 + '.pdf',
                                                   download_name='QuillMD-note.pdf', sha256='0' * 64, size=1,
                                                   renderer_version='synthetic@1'),
            'DictationLink': None,
            'VendorCopyDeletion': queue,
            'VendorCopyDeletionDone': dm.VendorCopyDeletionDone.objects.create(queue=queue, http_status=200),
            'RecordingKey': dm.RecordingKey.objects.create(dictation=self.dictation, wrapped_key=b'synthetic'),
            'PracticeDetails': ds.practice_details(signature.print_name.membership, phone='555 0100'),
        }

    def test_an_orm_update_or_delete_raises_and_one_raw_statement_deletes(self):
        rows = self.rows()
        self.assertEqual(set(rows), APPEND_ONLY)
        for name, row in rows.items():
            if row is None:
                continue
            with self.assertRaises(ValidationError, msg=name):
                row.delete()
            with self.assertRaises(ValidationError, msg=name):
                type(row).objects.filter(pk=row.pk).delete()
            with self.assertRaises(ValidationError, msg=name):
                type(row).objects.filter(pk=row.pk).update(created_at=row.created_at)
        # raw deletes, children first (every key is PROTECT)
        order = ['VendorCopyDeletionDone', 'VendorCopyDeletion', 'NoteFile', 'NoteDecision', 'NoteEdit',
                 'DictationHoldRelease', 'DictationHold', 'RecordingKey']
        with connection.cursor() as cursor:
            for name in order:
                row = rows[name]
                cursor.execute(f'DELETE FROM {row._meta.db_table} WHERE id = %s', [row.pk])
                self.assertEqual(cursor.rowcount, 1, name)
        for name in order:
            self.assertFalse(type(rows[name]).objects.filter(pk=rows[name].pk).exists(), name)

    def test_an_orm_delete_of_a_dictation_with_rows_is_refused_not_cascaded(self):
        from django.db.models import ProtectedError
        with self.assertRaises(ProtectedError):
            dm.Dictation.objects.filter(pk=self.dictation.pk).delete()
        self.assertTrue(dm.NoteSignature.objects.filter(dictation=self.dictation).exists())


class ChooseModeTests(TestCase):
    """Lane B's B2, step A1 (the lead's D777; BUILD-PLAN 4.5, 4.6): Dictation.choose_mode, the state `choosing`, the job
    kind and run purpose `pick_type`, migration 0007 and the pick run's account. Each test names the bad shape it fails
    on: a mode with no database default (an older release's insert refused, or a NULL); a new value its column cannot
    hold; 0007 anything but one AddField with a database default, or read unsafe by the installer; a pick run of no
    account, or of the speech vendor's, so that a note hold would not stop it."""

    def setUp(self):
        self.ws = ds.practice()
        self.user, self.membership = ds.reviewer(self.ws)

    def test_a_dictation_is_the_doctors_choice_unless_auto_and_the_database_says_so_for_a_row_naming_none(self):
        made = ds.dictation(self.membership)
        made.refresh_from_db()
        self.assertEqual((dm.Dictation.DOCTOR, dm.Dictation.AUTO), ('doctor', 'auto'))
        self.assertEqual(made.choose_mode, dm.Dictation.DOCTOR, 'every dictation made as today: the doctor chose')
        auto = ds.dictation(self.membership)
        dm.Dictation.objects.filter(pk=auto.pk).update(choose_mode=dm.Dictation.AUTO)
        self.assertEqual(dm.Dictation.objects.get(pk=auto.pk).choose_mode, dm.Dictation.AUTO)
        # an older release's insert names no mode and no document it adds to (it knows no such column): the database's
        # own default answers, and the row adds to none
        quote = connection.ops.quote_name
        columns = [quote(field.column) for field in dm.Dictation._meta.concrete_fields
                   if field.name not in ('id', 'client_key', 'choose_mode', 'adds_to')]
        copy_id = uuid.uuid4()
        with connection.cursor() as cursor:
            cursor.execute(f'INSERT INTO {quote(dm.Dictation._meta.db_table)} (id, client_key, {", ".join(columns)}) '
                           f'SELECT %s, %s, {", ".join(columns)} FROM {quote(dm.Dictation._meta.db_table)} WHERE id = %s',
                           [copy_id, uuid.uuid4(), made.pk])
            self.assertEqual(cursor.rowcount, 1)
            cursor.execute('SELECT is_nullable, column_default FROM information_schema.columns '
                           'WHERE table_name = %s AND column_name = %s', [dm.Dictation._meta.db_table, 'choose_mode'])
            column = cursor.fetchone()
        copied = dm.Dictation.objects.get(pk=copy_id)
        self.assertEqual((copied.choose_mode, copied.adds_to_id), (dm.Dictation.DOCTOR, None))
        self.assertEqual(column, ('NO', "'doctor'::character varying"), 'NOT NULL, its default the database\'s')

    def test_the_new_state_kind_purpose_and_modes_fit_their_columns(self):
        self.assertEqual((dm.Dictation.CHOOSING, dm.DictationJob.PICK_TYPE, dm.DictationRun.PICK_TYPE),
                         ('choosing', 'pick_type', 'pick_type'))
        for model, name, values in ((dm.Dictation, 'state', (dm.Dictation.CHOOSING,)),
                                    (dm.Dictation, 'choose_mode', (dm.Dictation.DOCTOR, dm.Dictation.AUTO)),
                                    (dm.DictationJob, 'kind', steps.STEPS),
                                    (dm.DictationRun, 'purpose', steps.STEPS)):
            for value in values:
                with self.subTest(column=f'{model.__name__}.{name}', value=value):
                    self.assertLessEqual(len(value), model._meta.get_field(name).max_length)
        self.assertNotIn(dm.Dictation.CHOOSING, (dm.Dictation.RECORDING, dm.Dictation.TRANSCRIBING,
                                                 dm.Dictation.TRANSCRIBED, dm.Dictation.WRITING, dm.Dictation.REVIEW,
                                                 dm.Dictation.SIGNED, dm.Dictation.FAILED))
        self.assertEqual(tuple(steps.STEPS), (dm.DictationJob.PICK_TYPE, dm.DictationJob.WRITE_NOTE,
                                              dm.DictationJob.CHECK_NOTE, dm.DictationJob.FIX_NOTE))
        self.assertEqual(len({*steps.STEPS, dm.DictationJob.TRANSCRIBE}), 5)
        # and stored as they are (a value its varchar column cannot hold is refused by the database)
        dictation = ds.dictation(self.membership, state=dm.Dictation.WRITING, template_id='', template_version=0)
        dm.Dictation.objects.filter(pk=dictation.pk).update(state=dm.Dictation.CHOOSING, choose_mode=dm.Dictation.AUTO,
                                                            template_sha256='')
        job = dm.DictationJob.objects.create(dictation=dictation, kind=dm.DictationJob.PICK_TYPE, requested_by=self.user)
        run = dm.DictationRun.objects.create(dictation=dictation, job=job, purpose=dm.DictationRun.PICK_TYPE,
                                             account=dm.DictationRun.ANTHROPIC, request_sha256=ds.sha('a pick'))
        stored = dm.Dictation.objects.get(pk=dictation.pk)
        self.assertEqual((stored.state, stored.choose_mode, stored.template_id, stored.template_version),
                         (dm.Dictation.CHOOSING, dm.Dictation.AUTO, '', 0))
        self.assertEqual(dm.DictationJob.objects.get(pk=job.pk).kind, dm.DictationJob.PICK_TYPE)
        self.assertEqual(dm.DictationRun.objects.get(pk=run.pk).purpose, dm.DictationRun.PICK_TYPE)

    def test_0007_is_one_add_field_with_a_database_default_and_the_installer_reads_it_safe(self):
        from ops import install
        loader = MigrationLoader(None, ignore_no_migrations=True)
        migration = loader.disk_migrations[('dictation', '0007_choose_mode')]
        self.assertEqual(migration.dependencies, [('dictation', '0006_link')], 'it names no table of another app')
        [operation] = migration.operations
        self.assertIsInstance(operation, AddField)
        self.assertEqual((operation.model_name, operation.name), ('dictation', 'choose_mode'))
        self.assertFalse(operation.field.null)
        self.assertEqual(getattr(operation.field.db_default, 'value', operation.field.db_default), dm.Dictation.DOCTOR)
        self.assertEqual(operation.field.default, dm.Dictation.DOCTOR)
        verdict = install.migration_verdict((MIGRATIONS / '0007_choose_mode.py').read_text(encoding='utf-8'))
        self.assertEqual(verdict, {'safe': True, 'why': ['dictation.choose_mode: NOT NULL with a database default '
                                                          '(db_default)']})

    def test_a_pick_run_is_a_send_of_the_note_writers_account_and_its_holds_stop_it(self):
        dictation = ds.dictation(self.membership, state=dm.Dictation.WRITING)
        self.assertEqual(jobs.ACCOUNT_OF[dm.DictationRun.PICK_TYPE], dm.DictationRun.ANTHROPIC)
        run = jobs.reserve_run(dictation, dm.DictationRun.PICK_TYPE, 0)
        self.assertEqual((run.purpose, run.account, run.state),
                         (dm.DictationRun.PICK_TYPE, dm.DictationRun.ANTHROPIC, dm.DictationRun.RESERVED))
        dm.DictationRun.objects.filter(pk=run.pk).update(state=dm.DictationRun.NOT_SENT)
        speech = dm.DictationHold.objects.create(account=dm.DictationRun.ELEVENLABS, reason=dm.DictationHold.AUTH,
                                                 http_status=401, run=run)
        again = jobs.reserve_run(dictation, dm.DictationRun.PICK_TYPE, 0)  # a speech hold stops speech sends only
        dm.DictationRun.objects.filter(pk=again.pk).update(state=dm.DictationRun.NOT_SENT)
        dm.DictationHoldRelease.objects.create(hold=speech, released_by=ds.OPERATOR, note='synthetic release note')
        dm.DictationHold.objects.create(account=dm.DictationRun.ANTHROPIC, reason=dm.DictationHold.QUOTA,
                                        http_status=429, run=again)
        with self.assertRaises(jobs.HoldStands):  # a note hold stops it, as it stops every note send
            jobs.reserve_run(dictation, dm.DictationRun.PICK_TYPE, 0)
