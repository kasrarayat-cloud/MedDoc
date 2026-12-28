"""What the installer's --phase db-update (ops/INSTALL.md, db-update) asks the database, asked of the app's own tables:
its SQL names tables, columns and states by hand, and the installer's own tests answer it with a stand-in."""
import importlib.util
import re
import unittest
import uuid
from datetime import timedelta
from pathlib import Path

from django.db import connection
from django.test import TestCase
from django.utils import timezone

from dictation import models as dm
from studio import jobs, models
from tests import dictation_support as ds
from tests.support import coding as f

INSTALLER = Path(__file__).resolve().parents[1] / 'ops' / 'install.py'


@unittest.skipUnless(INSTALLER.exists(), 'ops/ is not shipped here (the image ships without it)')
class DatabaseUpdateReadsTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        spec = importlib.util.spec_from_file_location(f'install_db_update_{uuid.uuid4().hex}', INSTALLER)
        cls.install = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.install)

    def ask(self, sql) -> list:
        with connection.cursor() as cursor:
            cursor.execute(sql)
            return cursor.fetchall()

    def under_way(self) -> list:
        return [self.ask(sql)[0][0] for sql in self.install.DB_UNDER_WAY.values()]

    def test_a_job_or_a_request_counts_while_it_has_not_ended_and_only_then(self):
        ws = ds.practice()
        user, doctor = ds.reviewer(ws)
        enc, row = f.encounter(ws, user), ds.dictation(doctor, state=dm.Dictation.REVIEW)
        f.paste(enc, user)
        self.assertEqual(self.under_way(), [0] * 5)
        waiting, out = ('QUEUED', 'RUNNING'), ('RESERVED', 'SENDING')
        makers = [
            (models.Job, waiting, lambda state: models.Job.objects.create(
                encounter=enc, revision=enc.current_revision, kind=jobs.CODE, state=state, deadline_at=timezone.now(),
                idempotency_key=uuid.uuid4().hex)),
            (models.ProviderRun, out, lambda state: models.ProviderRun.objects.create(
                encounter=enc, revision=enc.current_revision, provider='synthetic', adapter_version='v', state=state,
                request_sha256='0' * 64, request_body={}, contexts=[])),
            (dm.DictationJob, waiting, lambda state: dm.DictationJob.objects.create(
                dictation=row, kind=dm.DictationJob.TRANSCRIBE, state=state)),
            (dm.DictationRun, out, lambda state: ds.speech_run(row, state=state))]
        for index, (model, names, make) in enumerate(makers):
            open_states = {getattr(model, name) for name in names}
            for state in sorted(open_states | model.TERMINAL):
                with self.subTest(model=model.__name__, state=state):
                    made = make(state)
                    self.assertEqual(self.under_way(), [int(at == index and state in open_states) for at in range(5)])
                    model.objects.filter(pk=made.pk).delete()

    def test_a_recording_counts_until_ten_minutes_after_it_was_last_heard_from(self):
        (_, doctor), now = ds.reviewer(ds.practice()), timezone.now()
        old, recent = now - timedelta(minutes=11), now - timedelta(minutes=9)
        row = ds.dictation(doctor, now=old)
        self.assertEqual(self.under_way()[4], 0)
        piece = dm.AudioSegment.objects.create(dictation=row, index=1, client_key=uuid.uuid4(), size=2, sha256='0' * 64,
                                               stored_name='synthetic')
        for heard, counted in ((recent, 1), (old, 0)):
            dm.AudioSegment.objects.filter(pk=piece.pk).update(created_at=heard)
            self.assertEqual(self.under_way()[4], counted)
        dm.Dictation.objects.filter(pk=row.pk).update(created_at=recent)  # just begun: its first piece is still to come
        self.assertEqual(self.under_way()[4], 1)
        dm.Dictation.objects.filter(pk=row.pk).update(state=dm.Dictation.TRANSCRIBING)
        self.assertEqual(self.under_way()[4], 0)

    def test_the_worker_s_loops_that_beat_since_a_moment(self):
        now = timezone.now()
        jobs.beat(now=now - timedelta(minutes=3))
        jobs.beat(name='dictation', now=now)
        lately = self.install.DB_BEATS % "now() - interval '2 minutes'"
        self.assertEqual(self.ask(lately), [('dictation',)])
        jobs.beat(now=now)
        self.assertEqual(self.ask(lately), [('dictation',), ('worker',)])
        self.assertEqual(len(self.ask(self.install.DB_BEATS % 'pg_postmaster_start_time()')), 2)

    def test_every_table_is_counted_and_what_was_there_before_a_moment_apart(self):
        since = self.ask('SELECT pg_current_xact_id()')[0][0]
        ds.practice()
        script = self.install.DB_FACTS % {'since': since}
        (asks,) = re.findall(r"(?s)(SELECT format\(.*?) \\gexec", script)
        counted = {}
        for (sql,) in self.ask(asks):
            ((name, rows, old),) = self.ask(sql)
            counted[name.removeprefix('rows public.')] = rows, old
        self.assertEqual(set(counted), set(connection.introspection.table_names()))
        # the practice was made in this very transaction, and the migrations wrote their rows before it
        self.assertEqual(counted['studio_workspace'], (models.Workspace.objects.count(), 0))
        self.assertGreater(counted['django_migrations'][0], 50)
        self.assertEqual(counted['django_migrations'][0], counted['django_migrations'][1])
        touched, *others = re.findall(r"(?m)^(SELECT '.*);$", script)
        self.assertEqual({name.removeprefix('touched public.') for name, _ in self.ask(touched)}, set(counted))
        for sql in others:
            self.assertEqual(len(self.ask(sql)), 1, sql)


if __name__ == '__main__':
    unittest.main()
