"""Dictation Studio's installer pieces, F2 (lane F; DS-8's dispose refusal, DS-9, revision 5's V1-D-11 and V1-D-22).

- INSTALL_COUNTS' Dictation section (DS-9; SPEC 3.10): dictations by state, segments, runs by purpose and state, the
  unknown runs named, the sends in flight, notes signed and links, standing holds, the vendor copies - read on a fixture
  database as `manage shell -c` runs it (test_install_harness2.DatabaseTest), judged by counts_problem, reported by
  counts_report; an answer without the section (an older image's) is read as before.
- The three reads (DS-9): the switch-back record's practices holding dictation rows and the recordings that pass their
  date while switched back (a planted unknown run listed, never a refusal); the 10-minute segment read, which makes the
  install wait (a planted fresh segment), and the expiries due in the install's window (a dictation due tomorrow). What
  stands in for a discarded dictation passes no date in either.
- V1-D-11's grants (mutation F-15): DELETE on exactly the tables Discard and the sweeps delete from, granted to a role
  that is not a superuser, nothing to grant to one that is; the list equal to dictation.sweeps' own.
- DS-8's dispose refusal: a step that changes rows waits while a pair before Dict-1 serves and a dictation table holds a
  row of the practice; this revision's pair, or no dictation row, lets it run; the practice is read from the step.

No Docker, sudo or network (test_install's host guard); the database tests run on the disposable PostgreSQL CI names.
Run from cpt-studio/:  python3 -B -m unittest ops.test_install_dictation_records
"""
import json
import sys
import unittest
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install  # noqa: E402
import test_install  # noqa: E402
from test_install import TemporaryDirectoryTest, guard_host, release_host  # noqa: E402
from test_install_harness2 import DatabaseTest, run_in_image  # noqa: E402
from test_install_r1 import ManageWorld  # noqa: E402

APP_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = APP_ROOT.parent
IMAGE = 'sha256:' + 'c' * 64
OLD = 'b' * 40
BASE_REVISION = '2dc1ee4390b685405ec20811a4fb653394fb0fd8'  # release 3's integration head: no Dictation in its tree
WORKSPACE = '7a1c2e9b-4d3f-4b8a-9c6d-0e1f2a3b4c5d'
PLAN = '1b2c3d4e-5f60-4718-8293-a4b5c6d7e8f9'


def setUpModule():
    guard_host()


def tearDownModule():
    try:
        harness2 = sys.modules.get('test_install_harness2')
        if harness2 is not None and 'connection' in harness2._DATABASE:
            connection = harness2._DATABASE.pop('connection')
            connection.creation.destroy_test_db(harness2._DATABASE.pop('old_name'), verbosity=0)
    finally:
        release_host()


class DictationRows(DatabaseTest):
    """Synthetic practices, doctors and dictations on the fixture database (tests.dictation_support's factories)."""

    def setUp(self):
        super().setUp()
        if str(APP_ROOT) not in sys.path:
            sys.path.insert(0, str(APP_ROOT))
        from tests import dictation_support
        from dictation import models as dm
        self.ds, self.dm = dictation_support, dm
        self.now = datetime.now(timezone.utc)
        self.ws = dictation_support.practice()
        self.doctor, self.membership = dictation_support.owner(self.ws)


class InstallCountsTests(DictationRows):
    def test_the_dictation_section_counts_what_the_owner_is_told(self):
        ds, dm = self.ds, self.dm
        recording = ds.dictation(self.membership, state=dm.Dictation.RECORDING)
        dm.AudioSegment.objects.create(dictation=recording, index=0, client_key=uuid.uuid4(), size=10, sha256='0' * 64,
                                       stored_name='a' * 48 + '.pcm')
        signed = ds.dictation(self.membership, state=dm.Dictation.SIGNED)
        revision = self.paste(signed)
        dm.DictationLink.objects.create(dictation=signed, signature=signed.signature, revision=revision,
                                        text_sha256=signed.signature.text_sha256)
        unknown = ds.speech_run(recording, state=dm.DictationRun.UNKNOWN, transcription_id='')
        ds.speech_run(recording, state=dm.DictationRun.SENDING)
        dm.DictationHold.objects.create(account='elevenlabs', reason='auth', http_status=401, run=unknown)
        dm.VendorCopyDeletion.objects.create(account='elevenlabs', no_id=True, workspace_id=self.ws.pk,
                                             dictation_id=recording.pk, run_id=unknown.pk, origin='worker')
        answer = run_in_image(install.INSTALL_COUNTS, {'limit': install.NAMED_LIMIT})
        section = answer['dictation']
        self.assertEqual(section['dictations'], {'recording': 1, 'signed': 1})
        self.assertEqual((section['segments'], section['signed'], section['links']), (1, 1, 1))
        self.assertEqual(section['runs'], {'transcribe': {'unknown': 1, 'sending': 1, 'succeeded': 1},
                                           'write_note': {'succeeded': 1}})
        self.assertEqual(section['unknown'], {'count': 1, 'dictation_count': 1, 'dictations': [str(recording.pk)]})
        self.assertEqual(section['in_flight'], {'reserved': 0, 'sending': 1})
        self.assertEqual(section['holds'], {'standing': 1})
        self.assertEqual(section['vendor_copies'], {'no_id': 1, 'named_open': 0, 'done': 0})
        self.assertEqual(install.counts_problem(answer), '')
        report = ' | '.join(install.counts_report(answer))
        for words in ('1 dictation send(s) whose outcome is still unknown', '0 dictation send(s) reserved and 1 sending',
                      "until dictation_reconcile settles it (a recorded visit's blocks nothing)",
                      '1 dictation hold(s) standing', '1 vendor cop(ies) of a dictation that we cannot name'):
            with self.subTest(words=words):
                self.assertIn(words, report)

    def paste(self, dictation):
        from studio import models
        encounter = models.Encounter.objects.create(workspace=self.ws, title='Synthetic dictated', created_by=self.doctor)
        return models.SourceRevision.objects.create(encounter=encounter, number=1, kind=models.SourceRevision.PASTE,
                                                    pasted_text=dictation.signature.text, created_by=self.doctor,
                                                    synthetic_attested_by=self.doctor,
                                                    synthetic_attested_at=self.now)

    def test_an_empty_section_is_in_its_shape_and_a_broken_one_is_not(self):
        answer = run_in_image(install.INSTALL_COUNTS, {'limit': install.NAMED_LIMIT})
        self.assertEqual(install.counts_problem(answer), '')
        self.assertEqual(install.dictation_counts_report(answer['dictation']), [])
        for broken in ({}, {**answer['dictation'], 'segments': -1}, {**answer['dictation'], 'in_flight': {}},
                       {**answer['dictation'], 'vendor_copies': {'no_id': 0}}, [], None):
            with self.subTest(section=broken):
                self.assertTrue(install.counts_problem({**answer, 'dictation': broken}))
        older = {key: value for key, value in answer.items() if key != 'dictation'}
        self.assertEqual(install.counts_problem(older), '')  # an answer without it is read as before


class SwitchBackReadTests(DictationRows):
    def test_the_practices_the_recordings_past_their_date_and_the_unknown_runs(self):
        ds, dm = self.ds, self.dm
        due = ds.dictation(self.membership, state=dm.Dictation.SIGNED, signed_at=self.now - timedelta(days=29))
        ds.dictation(self.membership, state=dm.Dictation.SIGNED, signed_at=self.now - timedelta(days=1))
        unsigned = ds.dictation(self.membership, state=dm.Dictation.REVIEW, now=self.now - timedelta(days=28))
        unknown = ds.speech_run(unsigned, state=dm.DictationRun.UNKNOWN, transcription_id='')
        params = {'now': self.now.isoformat(), 'until': (self.now + timedelta(days=3)).isoformat()}
        answer = {'read': True, **run_in_image(install.DICTATION_SWITCH_BACK_READ, params)}
        self.assertEqual(answer['practices'], {str(self.ws.pk): {'dictations': 3, 'print_names': 1}})
        self.assertEqual(answer['pass_their_date'], {'audio': 1, 'unsigned': 1})
        self.assertEqual(answer['unknown_runs'], [str(unknown.pk)])
        record = install.dictation_switch_back_record(answer)
        self.assertEqual(record['said'], 'while switched back, no dictation sweep runs; 2 recording(s) pass their '
                                         'deletion date; the first sweep after the switch forward deletes them')
        self.assertEqual(record['unknown_runs'], [str(unknown.pk)])
        self.assertTrue(due.pk)
        unread = install.dictation_switch_back_record({'read': False, 'why': 'synthetic'})
        self.assertIn('not known', unread['said'])


class PreAppReadTests(DictationRows):
    def test_a_fresh_segment_makes_the_install_wait_and_an_old_one_does_not(self):
        ds, dm = self.ds, self.dm
        dictation = ds.dictation(self.membership, state=dm.Dictation.RECORDING)
        segment = dm.AudioSegment.objects.create(dictation=dictation, index=0, client_key=uuid.uuid4(), size=10,
                                                 sha256='0' * 64, stored_name='a' * 48 + '.pcm')
        params = {'now': self.now.isoformat(), 'seconds': install.DICTATION_RECENT_SECONDS}
        fresh = {'read': True, **run_in_image(install.DICTATION_RECENT_SEGMENTS, params)}
        self.assertEqual((fresh['dictations'], fresh['segments'], fresh['seconds']), (1, 1, 600))
        self.assertIn('1 dictation(s) took a segment in the last 600 seconds', install.dictation_recent_problem(fresh))
        dm.AudioSegment.objects.filter(pk=segment.pk).update(created_at=self.now - timedelta(minutes=11))
        old = {'read': True, **run_in_image(install.DICTATION_RECENT_SEGMENTS, params)}
        self.assertEqual(install.dictation_recent_problem(old), '')
        for unread in ({'read': False, 'why': 'synthetic'}, {'read': True, 'dictations': -1, 'segments': 0}, None):
            with self.subTest(answer=unread):
                self.assertIn('waits', install.dictation_recent_problem(unread))

    def test_the_expiries_due_in_the_window_are_listed(self):
        ds, dm = self.ds, self.dm
        tomorrow = ds.dictation(self.membership, state=dm.Dictation.SIGNED,
                                signed_at=self.now - timedelta(days=29, hours=-1))
        unsigned = ds.dictation(self.membership, state=dm.Dictation.REVIEW, now=self.now - timedelta(days=29))
        later = ds.dictation(self.membership, state=dm.Dictation.SIGNED, signed_at=self.now - timedelta(days=20))
        overdue = ds.dictation(self.membership, state=dm.Dictation.TRANSCRIBED, now=self.now - timedelta(days=31))
        params = {'start': self.now.isoformat(), 'end': (self.now + timedelta(days=2)).isoformat()}
        answer = run_in_image(install.DICTATION_EXPIRIES, params)
        self.assertEqual(answer['audio'], [str(tomorrow.pk)])
        self.assertEqual(answer['unsigned'], [str(unsigned.pk)])
        self.assertEqual(answer['overdue'], 1)
        self.assertNotIn(str(later.pk), answer['audio'] + answer['unsigned'])
        self.assertTrue(overdue.pk)


class StandInTests(DictationRows):
    def test_what_stands_in_for_a_discarded_dictation_is_no_recording_past_its_date(self):
        """Neither as the app makes it, due from the start, nor as release 6.7 did under a hold, dated at the press."""
        from dictation import sweeps
        ds, dm = self.ds, self.dm
        discarded = ds.dictation(self.membership, state=dm.Dictation.TRANSCRIBING)
        ds.speech_run(discarded, state=dm.DictationRun.SENDING)
        sweeps.discard(discarded, self.doctor)
        made = dm.Dictation.objects.get()
        window = {'now': self.now.isoformat(), 'start': self.now.isoformat(),
                  'end': (self.now + timedelta(days=2)).isoformat(), 'until': (self.now + timedelta(days=2)).isoformat()}
        for changed, a_doctors in ((made.last_change_at, ([], 1, 1)),
                                   (self.now - timedelta(days=29), ([str(made.pk)], 0, 1))):
            for state, counted in ((made.state, ([], 0, 0)), (dm.Dictation.REVIEW, a_doctors)):  # the second: the control
                with self.subTest(state, days=(self.now - changed).days):
                    dm.Dictation.objects.update(state=state, last_change_at=changed)
                    ahead = run_in_image(install.DICTATION_EXPIRIES, window)
                    back = run_in_image(install.DICTATION_SWITCH_BACK_READ, window)
                    self.assertEqual((ahead['unsigned'], ahead['overdue'], back['pass_their_date']['unsigned']), counted)
                    # its row is still one that an earlier pair's disposal does not know
                    self.assertEqual(back['practices'][str(self.ws.pk)]['dictations'], 1)


class GrantsTests(DictationRows):
    """V1-D-11: both arms, and the list."""

    def test_the_list_is_exactly_the_tables_the_sweeps_delete_from(self):
        from dictation import sweeps
        self.assertEqual(install.DICTATION_DELETE_TABLES, sweeps.DELETE_GRANT_TABLES)

    def test_a_superuser_role_is_given_nothing_and_another_role_exactly_the_list(self):
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute('SELECT current_user, rolsuper FROM pg_roles WHERE rolname = current_user')
            me, superuser = cursor.fetchone()
        self.assertTrue(superuser, 'the fixture database is reached as a role that can make a role')
        nothing = run_in_image(install.DICTATION_GRANTS, {'role': me, 'tables': list(install.DICTATION_DELETE_TABLES)})
        self.assertEqual(nothing, {'state': 'nothing to grant', 'role': me, 'superuser': True, 'granted': []})
        role = f'dictation_grant_{uuid.uuid4().hex[:10]}'
        with connection.cursor() as cursor:
            cursor.execute(f'CREATE ROLE {connection.ops.quote_name(role)} NOLOGIN NOSUPERUSER')
        granted = run_in_image(install.DICTATION_GRANTS, {'role': role, 'tables': list(install.DICTATION_DELETE_TABLES)})
        self.assertEqual(granted, {'state': 'granted', 'role': role, 'superuser': False,
                                   'granted': sorted(install.DICTATION_DELETE_TABLES)})
        missing = run_in_image(install.DICTATION_GRANTS, {'role': f'{role}_none', 'tables': ['dictation_dictation']})
        self.assertEqual(missing['state'], 'no such role')

    def test_the_block_records_and_never_refuses(self):
        for answer, state in (({'state': 'nothing to grant', 'role': 'cptstudio', 'superuser': True, 'granted': []},
                               'nothing to grant'), ({'encounters': 0}, None), (['x'], None)):
            with self.subTest(answer=answer), mock.patch.object(install, 'app_script', return_value=answer) as script:
                got = install.dictation_grants(IMAGE, b'')
                self.assertEqual(got.get('state'), state)
                self.assertEqual(script.call_args.args[2], install.DICTATION_GRANTS)
                self.assertEqual(script.call_args.args[3], {'role': install.DB_USER,
                                                            'tables': list(install.DICTATION_DELETE_TABLES)})
        with mock.patch.object(install, 'app_script', side_effect=install.InstallError('synthetic: no image')):
            self.assertEqual(install.dictation_grants(IMAGE, b''), {'read': False, 'why': 'synthetic: no image'})


class HasDictationTests(unittest.TestCase):
    """has_dictation is proved in two halves, as has_disposal is (test_install_r1_repair.DisposalReadTests): the reading
    on stubbed git answers, which needs no history; and the real tree, whose half about release 3's head is skipped
    where that commit is not in the clone - CI checks out one commit (actions/checkout, default depth), and asserting
    that the commit is present failed the cpt-studio workflow on PR #1559 for that reason alone."""

    def test_dictation_is_read_from_the_revisions_tree(self):
        real, revision = test_install.REAL_HAS_DICTATION, 'd' * 40
        files = [f'{revision}:{path}' for path in install.DICTATION_FILES]
        self.assertTrue(files)

        def git(commit_code, present):
            seen = []

            def fake_run(argv, **kwargs):
                seen.append(argv[-1])
                if argv[-1].endswith('^{commit}'):
                    return SimpleNamespace(returncode=commit_code, stdout=b'', stderr=b'')
                return SimpleNamespace(returncode=0 if argv[-1] in present else 128, stdout=b'', stderr=b'')
            return fake_run, seen
        fake, seen = git(0, set(files))
        with mock.patch.object(install, 'run', fake):
            self.assertIs(real(revision), True)
        self.assertEqual(seen, [f'{revision}^{{commit}}', *files])  # the commit first, then every file
        for missing in files:  # any one file absent is a revision without Dictation
            fake, _ = git(0, set(files) - {missing})
            with self.subTest(missing=missing), mock.patch.object(install, 'run', fake):
                self.assertIs(real(revision), False)
        fake, seen = git(128, set(files))
        with mock.patch.object(install, 'run', fake), self.assertRaisesRegex(install.InstallError, 'cannot read'):
            real(revision)
        self.assertEqual(seen, [f'{revision}^{{commit}}'])  # refused on the commit, no file read
        with self.assertRaisesRegex(install.InstallError, '40-character'):
            real('abc')

    def test_on_this_tree_the_head_has_it_and_release_3s_head_does_not(self):
        real = test_install.REAL_HAS_DICTATION
        head = install.run(['git', '-C', str(REPO_ROOT), 'rev-parse', 'HEAD']).stdout.decode().strip()
        self.assertIs(real(head), True)
        known = install.run(['git', '-C', str(REPO_ROOT), 'cat-file', '-e', f'{BASE_REVISION}^{{commit}}'],
                            check=False)
        if known.returncode:
            raise unittest.SkipTest(f'{BASE_REVISION[:12]} is not in this clone; the reading itself is proved on '
                                    'stubbed answers (test_dictation_is_read_from_the_revisions_tree)')
        self.assertIs(real(BASE_REVISION), False)  # release 3's head, before Dictation


class DisposeRefusalTests(TemporaryDirectoryTest):
    """DS-8 (SPEC 3.3, 6.4): through the REAL phase_manage (test_install_r1.ManageWorld)."""
    CLOSE = ('--command', 'dispose', '--dispose-step', 'close', '--workspace-id', WORKSPACE, '--reason-file', 'REASON',
             '--by', 'Ada Lovelace')
    EXECUTE = ('--command', 'dispose', '--dispose-step', 'execute', '--plan-id', PLAN, '--by', 'Ada Lovelace',
               '--approved-by', 'Grace Hopper')

    def run_step(self, step, *, serving, rows):
        folder = self.tmp / f'world-{uuid.uuid4().hex[:6]}'
        folder.mkdir()
        world = ManageWorld(folder, serving=serving)
        counted = []

        def count(scope_sql):
            counted.append(scope_sql)
            return rows
        with mock.patch.object(test_install, 'PRE_DICTATION_REVISIONS', {OLD}), \
                mock.patch.object(install, 'dictation_rows_of', count), \
                mock.patch.object(install, 'install_in_progress', return_value=[]):
            try:
                return world.run(*step), None, world, counted
            except install.InstallError as error:
                return None, error, world, counted

    def test_a_pair_before_dictation_serving_a_practice_with_dictation_rows_waits(self):
        for step, scope in ((self.CLOSE, f"SELECT '{WORKSPACE}'::uuid"),
                            (self.EXECUTE, f"SELECT workspace_id FROM studio_disposalevent WHERE id = '{PLAN}'::uuid")):
            with self.subTest(step=step[3]):
                details, error, world, counted = self.run_step(step, serving={'web': OLD, 'worker': OLD}, rows=2)
                self.assertIsInstance(error, install.InstallError)
                self.assertIn('predates Dictation Studio, and 2 dictation row(s) of the practice remain', str(error))
                self.assertIn('nothing was disposed of', str(error))
                self.assertEqual(world.acts(), [])
                self.assertEqual(counted, [scope])

    def test_this_revisions_pair_or_no_dictation_row_lets_the_step_run(self):
        details, error, world, counted = self.run_step(self.CLOSE, serving=None, rows=5)
        self.assertIsNone(error, error and str(error))
        self.assertEqual(counted, [])  # this revision's own pair: nothing is counted
        details, error, world, counted = self.run_step(self.CLOSE, serving={'web': OLD, 'worker': OLD}, rows=0)
        self.assertIsNone(error, error and str(error))
        self.assertEqual(len(world.acts()), 1)

    def test_a_dry_run_is_never_held(self):
        plan = ('--command', 'dispose', '--dispose-step', 'plan', '--workspace-id', WORKSPACE, '--reason-file',
                'REASON', '--by', 'Ada Lovelace')
        details, error, world, counted = self.run_step(plan, serving={'web': OLD, 'worker': OLD}, rows=2)
        self.assertIsNone(error, error and str(error))
        self.assertEqual(counted, [])

    def test_a_replay_reads_the_practices_its_ledger_names(self):
        ledger = self.tmp / 'ledger.json'
        other = '2c3d4e5f-6071-4829-93a4-b5c6d7e8f901'
        ledger.write_text('\n'.join(json.dumps({'entry': {'workspace_id': practice}, 'mac': 'x'})
                                    for practice in (WORKSPACE, other, WORKSPACE, 'not-an-id')) + '\n')
        args = SimpleNamespace(workspace_id=None, plan_id=None, ledger_file=str(ledger))
        scope = install.dictation_dispose_scope(None, args)
        self.assertEqual(scope, f"SELECT '{other}'::uuid UNION SELECT '{WORKSPACE}'::uuid")
        self.assertEqual(install.dictation_dispose_scope(None, SimpleNamespace(workspace_id=None, plan_id=None,
                                                                                ledger_file=None)),
                         'SELECT NULL::uuid WHERE false')
        with self.assertRaises(install.InstallError):
            install.dictation_dispose_scope(None, SimpleNamespace(workspace_id="x' OR '1'='1", plan_id=None,
                                                                  ledger_file=None))

    def test_the_count_reads_the_database_container_and_a_database_without_dictation_counts_zero(self):
        answers = []

        def docker(*args, **kwargs):
            answers.append(args)
            if "to_regclass" in args[-1]:
                return SimpleNamespace(returncode=0, stdout=self.exists, stderr=b'')
            return SimpleNamespace(returncode=0, stdout=b'3\n', stderr=b'')
        for exists, expected in ((b'f\n', 0), (b't\n', 3)):
            self.exists = exists
            with mock.patch.object(install, 'docker', docker):
                self.assertEqual(install.dictation_rows_of(f"SELECT '{WORKSPACE}'::uuid"), expected)
        self.assertEqual(answers[0][:3], ('exec', install.DB_CONTAINER, 'psql'))
        self.exists = b'garbage\n'
        with mock.patch.object(install, 'docker', docker), self.assertRaises(install.InstallError):
            install.dictation_rows_of(f"SELECT '{WORKSPACE}'::uuid")


if __name__ == '__main__':
    unittest.main()
