"""What the installer's --phase db-update (ops/INSTALL.md, db-update) asks the database, asked of the app's own tables:
its SQL names tables, columns and states by hand, and the installer's own tests answer it with a stand-in."""
import importlib.util
import re
import time
import unittest
import uuid
from datetime import timedelta
from pathlib import Path

from django.db import connection
from django.test import TestCase
from django.utils import timezone

from dictation import models as dm
from dictation import worker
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
        # the transaction that is the oldest still open at the first look writes its row after it: a new one as well
        ((own,),) = self.ask('SELECT DISTINCT xmin::text FROM studio_workspace')
        asks = re.findall(r"(?s)(SELECT format\(.*?) \\gexec", self.install.DB_FACTS % {'since': own})[0]
        ((_, rows, old),) = self.ask(next(sql for (sql,) in self.ask(asks) if "'rows public.studio_workspace'" in sql))
        self.assertEqual((rows, old), counted['studio_workspace'])
        self.assertGreater(counted['django_migrations'][0], 50)
        self.assertEqual(counted['django_migrations'][0], counted['django_migrations'][1])
        for sql in re.findall(r"(?m)^(SELECT '.*);$", script):
            self.assertEqual(len(self.ask(sql)), 1, sql)
        self.assertEqual({name.removeprefix('public.') for name, *_ in self.ask(self.install.DB_TOUCHED)}, set(counted))

    def test_the_server_counts_what_was_changed_and_what_was_removed_and_no_row_that_was_added(self):
        def committed(*statements):  # by somebody else, who is gone again: only then the server has counted it
            somebody = connection.copy()
            try:
                with somebody.cursor() as cursor:
                    for statement in statements:
                        cursor.execute(statement)
                    return cursor.fetchall() if cursor.description else None
            finally:
                somebody.close()
        committed('DROP TABLE IF EXISTS db_update_counts', 'CREATE TABLE db_update_counts (id int)')
        self.addCleanup(committed, 'DROP TABLE db_update_counts')
        for act, made, counts in (('INSERT INTO db_update_counts VALUES (1), (2), (3)', (3, 0, 0), (0, 0)),
                                  ('UPDATE db_update_counts SET id = 4 WHERE id = 1', (3, 1, 0), (1, 0)),
                                  ('DELETE FROM db_update_counts WHERE id = 2', (3, 1, 1), (2, 1)),
                                  ('BEGIN; DELETE FROM db_update_counts; ROLLBACK', (3, 1, 3), (4, 3))):  # never too few
            with self.subTest(act):
                committed(act)
                for _ in range(100):
                    seen = committed("SELECT n_tup_ins, n_tup_upd, n_tup_del FROM pg_stat_user_tables WHERE relname = "
                                     "'db_update_counts'")
                    if seen == [made]:
                        break
                    time.sleep(0.1)
                self.assertEqual(seen, [made])
                self.assertEqual([tuple(rest) for name, *rest in committed(self.install.DB_TOUCHED)
                                  if name == 'public.db_update_counts'], [counts])

    def test_who_beats_is_who_the_installer_waits_for(self):
        self.assertEqual(set(self.install.DB_BEATING), {jobs.WORKER_NAME, worker.LOOP_BEAT})


if __name__ == '__main__':
    unittest.main()
