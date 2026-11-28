"""Release 3, lane INT's repair round 1: a switch-back to release 2 and the switch forward again, as release 3 installs
(ICD10 on, AUTO_ANSWER show, the scope 'all': the lead's D-X-90 and D-X-92).

The lead's D-X-102 (refutation round 1, records-0): the switch-back's close (ops/install.py CLOSE_STAGES, run here as
`manage shell -c` runs it, with release 2's worker kinds) never hands release 2 a resumable round coded with an ICD-10
mode. Release 2's Resume reuses a round's paid reads, and release 2's reader of a stored answer knows no DX section, so
every diagnosis passage of a round coded with ICD-10 on would be filed under its last CPT line (pinned below with
release 2's own result.py, tests/support/release2.py). Such a round - stopped by a member, or cancelled by the close
itself - is failed instead, so release 2 offers Retry, a fresh round in its own shape; the close counts it
('icd10_failed'). A close told the next pair reads a round's ICD-10 mode (a pair of this design) keeps it resumable.

Release 2's code is not run here: what it reads of these rows is cited (a680d837b studio/jobs.py:221-236, its resume:
only a round CANCELLED or QUEUED is resumed; studio/decisions.py:225-233, its retry_offered: a FAILED round not at the
ceiling, nothing running, no send awaiting a reconcile). Synthetic data only; nothing is sent.
"""
import base64
import datetime as dt
import importlib.util
import json
import tempfile
from pathlib import Path
from unittest import mock

from django.test import TestCase, override_settings
from django.utils import timezone

from studio import jobs, models
from studio.fable import client as fable_client
from studio.fable import prompts
from studio.fable import result as fable_result
from tests.support import coding as f
from tests.support import release2
from tests.support import rounds as r

Round, Run, Job = models.CodingRound, models.ProviderRun, models.Job
INSTALLED = override_settings(ICD10='on', AUTO_ANSWER='show', FEATURE_SPECIALTIES=('all',))
RELEASE_2_KINDS = ['code']  # release 2's studio.jobs.STAGES: the kinds a switch-back's next worker runs


def load_install():
    path = Path(__file__).resolve().parents[1] / 'ops' / 'install.py'
    spec = importlib.util.spec_from_file_location('install_lane_int_switch_back', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


INSTALL = load_install()


def run_in_image(body, params):
    """``body`` as `manage shell -c` runs it in the image (app_script's prelude first), here, on the test database."""
    payload = base64.b64encode(json.dumps(params).encode()).decode()
    lines = []
    namespace = {'print': lambda *args, **kwargs: lines.append(' '.join(str(a) for a in args))}
    exec(compile(INSTALL.APP_SCRIPT_PRELUDE.format(payload=payload, answer=INSTALL.APP_SCRIPT_ANSWER) + body,  # noqa: S102
                 '<app-script>', 'exec'), namespace)
    answers = [line for line in lines if line.startswith(INSTALL.APP_SCRIPT_ANSWER)]
    assert len(answers) == 1, lines
    return json.loads(answers[0][len(INSTALL.APP_SCRIPT_ANSWER):])


def close(since, **extra):
    """The switch-back's close (B4/B7) in this revision's image, before release 2's worker runs."""
    return run_in_image(INSTALL.CLOSE_STAGES, {
        'since': since.isoformat(), 'note': 'Closed by the installer: synthetic switch-back.',
        'code_note': 'Stopped by the installer: synthetic switch-back.',
        'failed_note': 'Stopped by the installer, its round closed as failed: synthetic switch-back.',
        'kinds': RELEASE_2_KINDS, **extra})


class _Died(BaseException):
    """The worker dies: nothing catches it."""


class SwitchBackCase(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._originals = tempfile.TemporaryDirectory()
        cls._override = override_settings(ORIGINALS_DIR=Path(cls._originals.name))
        cls._override.enable()

    @classmethod
    def tearDownClass(cls):
        cls._override.disable()
        cls._originals.cleanup()
        super().tearDownClass()

    def document(self, slug=f.GI):
        ws = f.workspace(f'Synthetic {slug} practice', slug=slug)
        user = f.member(ws)
        enc = f.encounter(ws, user, service_date='2026-10-05', insurance='medicare')
        return enc, f.upload(enc, user), user

    def stopped(self, slug=f.GI):
        """A round coded with ICD-10 on whose member pressed Stop while its DX reader was sending: cancelled, its one
        run the DX reader's, succeeded (what a Resume would reuse)."""
        enc, revision, user = self.document(slug)
        round_ = jobs.start_round(enc, revision, Round.UPLOAD, user)

        def reader(request):
            jobs.stop_encounter(models.Encounter.objects.get(pk=enc.pk), user)
            return f.succeeded(r.dx_reader_message(r.READER_DX))
        fake = f.FakeCoder(reader=reader)  # nothing else may be sent after the Stop
        with mock.patch.object(fable_client, 'coder', return_value=fake):
            jobs.run_job(jobs.claim_next())
        round_.refresh_from_db()
        self.assertEqual((round_.state, round_.context.get('icd10'), fake.roles()), (Round.CANCELLED, 'on', ['reader']))
        (run,) = Run.objects.filter(encounter=enc)
        self.assertEqual((run.purpose, run.state, run.request_body['system']),
                         (jobs.READER, Run.SUCCEEDED, prompts.READER_SYSTEM_DX))
        return enc, round_

    def died(self):
        """9.7/X4's own path: the worker died between the DX reader's send and the checker's (at the checker's spend
        check, before its run is reserved): the round and its job left running."""
        enc, revision, user = self.document(f.NEUROSURGERY)  # the scope 'all': any category
        round_ = jobs.start_round(enc, revision, Round.UPLOAD, user)
        calls = []

        def spent(rev):
            calls.append(rev)
            if len(calls) == 2:
                raise _Died()
            return jobs.Decimal(0)
        fake = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(r.READER_DX)))
        with mock.patch.object(fable_client, 'coder', return_value=fake), \
                mock.patch.object(jobs, 'spent_usd', side_effect=spent), self.assertRaises(_Died):
            jobs.run_job(jobs.claim_next())
        round_.refresh_from_db()
        self.assertEqual((round_.state, round_.context.get('icd10'), fake.roles()), (Round.RUNNING, 'on', ['reader']))
        return enc, round_

    def assert_release_2_offers_retry_never_resume(self, enc, round_):
        """What release 2 reads of the round (a680d837b): FAILED, so its resume returns None (only CANCELLED or QUEUED
        is resumed) and its retry_offered holds (FAILED, not at the ceiling, nothing running, no reconcile owed)."""
        round_.refresh_from_db()
        self.assertEqual(round_.state, Round.FAILED)
        self.assertNotIn(round_.state, (Round.CANCELLED, Round.QUEUED))
        self.assertNotEqual(round_.failure_kind, jobs.CEILING)
        self.assertFalse(Job.objects.filter(encounter=enc, state__in=(Job.QUEUED, Job.RUNNING)).exists())
        self.assertFalse(jobs.awaiting_reconcile(round_))
        self.assertEqual(jobs.latest_round(enc), round_)


@INSTALLED
class CloseFailsIcd10RoundsForReleaseTwoTests(SwitchBackCase):
    def test_a_stopped_round_coded_with_icd10_is_failed_so_release_2_offers_retry(self):
        enc, round_ = self.stopped()
        answer = close(timezone.now() - dt.timedelta(minutes=30))
        self.assert_release_2_offers_retry_never_resume(enc, round_)
        self.assertEqual(round_.failure_kind, jobs.FAILED)
        self.assertEqual(answer.get('icd10_failed'), 1)
        self.assertEqual(answer['rounds'], {'cancelled': 0, 'failed': 0})  # no coding job of it was open
        self.assertNotIn(str(enc.pk), answer['hazards'])
        self.assertEqual(Job.objects.get(encounter=enc).state, Job.CANCELLED)  # the member's Stop, as it was

    def test_a_round_the_close_itself_cancels_is_failed_too(self):
        enc, round_ = self.died()
        answer = close(timezone.now() - dt.timedelta(minutes=30))
        self.assert_release_2_offers_retry_never_resume(enc, round_)
        self.assertEqual((answer.get('icd10_failed'), answer['rounds']), (1, {'cancelled': 0, 'failed': 1}))
        self.assertEqual(Job.objects.get(encounter=enc).state, Job.FAILED)

    def test_a_close_for_a_pair_that_reads_the_icd10_mode_keeps_both_resumable(self):
        # an undo to a pair of this design (its image's studio.jobs has round_icd10): a Resume there codes the round
        # by the mode it stored (D-X-54), as this revision would
        stopped_enc, stopped = self.stopped()
        died_enc, died = self.died()
        answer = close(timezone.now() - dt.timedelta(minutes=30), icd10_rounds_read=True)
        self.assertEqual((answer.get('icd10_failed'), answer['rounds']), (0, {'cancelled': 1, 'failed': 0}))
        for round_ in (stopped, died):
            round_.refresh_from_db()
            self.assertEqual(round_.state, Round.CANCELLED)

    def test_only_the_latest_resumable_round_coded_with_icd10_is_failed(self):
        # the controls: a round coded with ICD-10 off (release 2's context) stays resumable; a done round, and a round
        # that is not its document's latest, are left as they are
        with override_settings(ICD10='off'):
            plain_enc, plain = self.stopped_without_icd10()
        enc, first = self.stopped()
        Round.objects.filter(pk=first.pk).update(state=Round.CANCELLED)
        later = r.write_round(enc, codes=[r.row('45385', 'ready')])  # done, coded later: the latest
        answer = close(timezone.now() - dt.timedelta(minutes=30))
        self.assertEqual(answer.get('icd10_failed'), 0)
        for round_, state_ in ((plain, Round.CANCELLED), (first, Round.CANCELLED), (later, Round.DONE)):
            round_.refresh_from_db()
            self.assertEqual(round_.state, state_)

    def stopped_without_icd10(self):
        enc, revision, user = self.document()
        round_ = jobs.start_round(enc, revision, Round.UPLOAD, user)
        self.assertNotIn('icd10', round_.context)
        jobs.stop_encounter(models.Encounter.objects.get(pk=enc.pk), user)
        round_.refresh_from_db()
        self.assertEqual(round_.state, Round.CANCELLED)
        return enc, round_


class ReleaseTwoReadsNoDxSectionTests(TestCase):
    def test_release_2s_reader_files_a_stored_dx_answers_diagnosis_passages_under_the_last_cpt_line(self):
        # why the close must not leave such a round resumable: release 2's citations of the answer a round coded with
        # ICD-10 on stored, against release 3's own reading of it
        message = r.dx_reader_message(r.READER_DX)
        ours = fable_result.citations(message, {'content': []}, diagnoses=True)
        theirs = release2.module('result').citations(message, {'content': []})
        diagnosis_passages = {item['text'] for line in ('D1', 'D2') for item in ours.get(line, [])}
        self.assertTrue(diagnosis_passages, ours)
        self.assertFalse(diagnosis_passages & {item['text'] for item in ours['L2']})
        self.assertTrue(diagnosis_passages <= {item['text'] for item in theirs['L2']}, theirs)
        self.assertFalse({'D1', 'D2'} & set(theirs))


class TheNextPairsReadingTests(TestCase):
    def test_this_designs_image_says_it_reads_a_rounds_icd10_mode(self):
        self.assertIs(run_in_image(INSTALL.UNRUNNABLE_STAGES, {}).get('icd10_rounds'), True)

    def test_stage_kinds_of_hands_the_close_the_flag_and_fails_closed(self):
        image = 'sha256:' + 'c' * 64
        for answer, read in (({'known': ['code'], 'stuck': 0, 'kinds': [], 'icd10_rounds': True}, True),
                             ({'known': ['code'], 'stuck': 0, 'kinds': [], 'icd10_rounds': False}, False),
                             ({'known': ['code'], 'stuck': 0, 'kinds': []}, False),  # an answer without it
                             ({'known': ['code'], 'stuck': 0, 'kinds': [], 'icd10_rounds': 'yes'}, False)):
            with self.subTest(answer=answer), mock.patch.object(INSTALL, 'app_script', return_value=answer):
                kinds = INSTALL.stage_kinds_of(image, b'')
                self.assertEqual((kinds, getattr(kinds, 'icd10_rounds_read', None)), (['code'], read))
                sent = []
                with mock.patch.object(INSTALL, 'app_script',
                                       side_effect=lambda image_id, env, body, params, **kw: sent.append(params) or {}):
                    INSTALL.close_undone_stages(image, b'', timezone.now(), 'a' * 40, 'a synthetic undo', kinds)
                self.assertIs(sent[0].get('icd10_rounds_read'), read)
                self.assertEqual(sent[0]['kinds'], ['code'])
        with mock.patch.object(INSTALL, 'app_script', side_effect=RuntimeError('no answer')):
            kinds = INSTALL.stage_kinds_of(image, b'')
        self.assertEqual((kinds, getattr(kinds, 'icd10_rounds_read', None)), (list(INSTALL.COMMON_STAGE_KINDS), False))
        sent = []
        with mock.patch.object(INSTALL, 'app_script',
                               side_effect=lambda image_id, env, body, params, **kw: sent.append(params) or {}):
            INSTALL.close_undone_stages(image, b'', timezone.now(), 'a' * 40, 'a synthetic undo', ['code'])
        self.assertIs(sent[0].get('icd10_rounds_read'), False)  # a plain list: never read as a pair of this design
