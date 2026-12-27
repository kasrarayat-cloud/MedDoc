"""Release 3, lane INT's repair round 1: a switch-back to release 2 and the switch forward again, with both features on
(ICD10 on and the scope 'all', as release 3 installs them: the lead's D-X-90 and D-X-92; AUTO_ANSWER show, as a
reviewed change would turn it on - release 3 installs it off, D-X-140 - since D-X-103's found answers exist only with
the answer step on).

The lead's D-X-102 (refutation round 1, records-0): the switch-back's close (ops/install.py CLOSE_STAGES, run here as
`manage shell -c` runs it, with release 2's worker kinds) never hands release 2 a resumable round coded with an ICD-10
mode. Release 2's Resume reuses a round's paid reads, and release 2's reader of a stored answer knows no DX section, so
every diagnosis passage of a round coded with ICD-10 on would be filed under its last CPT line (pinned below with
release 2's own result.py, tests/support/release2.py). Such a round - stopped by a member, or cancelled by the close
itself - is failed instead, so release 2 offers Retry, a fresh round in its own shape; the close counts it
('icd10_failed'). A close told the next pair reads a round's ICD-10 mode (a pair of this design) keeps it resumable.

The lead's D-X-103 (refutation round 1, records-1): on release 2's web after a switch-back, a typed answer is a bare
CodingAnswer - no act on a found answer - so a found answer it contradicts stayed in force after the switch forward,
beside his answer, in the next coder request and on the page. Before a round's context is snapshotted on release 3
again (jobs.start_round and the automatic round), studio.decisions.replace_unjudged records the CHANGED acts D-X-95
would have recorded, so every reader of "in force" agrees.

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
from types import SimpleNamespace
from unittest import mock

import ast

from django.test import TestCase, override_settings
from django.utils import timezone

from studio import audit, customer, decisions, exports, jobs, models, state
from studio.fable import client as fable_client
from studio.fable import prompts
from studio.fable import result as fable_result
from tests.support import coding as f
from tests.support import found_answers as fa
from tests.support import release2
from tests.support import rounds as r

Round, Run, Job = models.CodingRound, models.ProviderRun, models.Job
# ICD-10 and the scope as release 3 installs them; the answer step on, as a reviewed change would turn it on (release 3
# installs AUTO_ANSWER off, D-X-140): D-X-103's found answers exist only with it on
BOTH_ON = override_settings(ICD10='on', AUTO_ANSWER='show', FEATURE_SPECIALTIES=('all',))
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
                         (jobs.READER, Run.SUCCEEDED, f.year_system(prompts.READER_SYSTEM_DX, '2026-10-05')))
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


@BOTH_ON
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


IMAGE = 'sha256:' + 'c' * 64


def closed_as_the_installer_closes(kinds, since):
    """close_undone_stages' own params for ``kinds`` (its notes, its icd10_rounds_read), then CLOSE_STAGES run with them
    here, on the test database: (params, answer)."""
    sent = []
    with mock.patch.object(INSTALL, 'app_script',
                           side_effect=lambda image_id, env, body, params, **kw: sent.append((body, params)) or {}):
        INSTALL.close_undone_stages(IMAGE, b'', since, 'a' * 40, 'revision aaaa was switched back (switch-back)', kinds)
    (body, params), = sent
    return params, run_in_image(body, params)


def kinds_when_the_image_cannot_be_asked():
    """stage_kinds_of when the next pair's image gives no answer: its fallback, COMMON_STAGE_KINDS."""
    with mock.patch.object(INSTALL, 'app_script', side_effect=RuntimeError('no answer from the image')):
        return INSTALL.stage_kinds_of(IMAGE, b'')


@BOTH_ON
class FailsClosedWhateverTheNextImageAnswersTests(SwitchBackCase):
    """The lead's D-X-108 (1) and (5) (the checker of lane INT's repair round 1, its new findings 1 and 5). An undo
    whose next image cannot be asked gets stage_kinds_of's fallback (COMMON_STAGE_KINDS: no 'code'), and rollback-app
    with no parked pair the same list - and "could not be asked" never means "runs no coding jobs": release 2 runs
    them. So the close fails these rounds whatever kinds it is given. And its record agrees with itself: a round it
    would leave stopped is decided in its coding loop (failed, the ICD-10 note, counted once as icd10_failed, never as
    stopped), a round a member stopped keeps the time it finished, and a cancelled job retired for a worker with no
    coding stage takes the ICD-10 note too."""

    def test_the_fallback_kinds_fail_a_stopped_and_a_close_cancelled_icd10_round(self):
        for name, kinds in (('stage_kinds_of could not ask the image', kinds_when_the_image_cannot_be_asked()),
                            ('rollback-app with no parked pair', list(INSTALL.COMMON_STAGE_KINDS))):
            self.assertNotIn(jobs.CODE, kinds)
            for shape in (self.stopped, self.died):
                with self.subTest(kinds=name, shape=shape.__name__):
                    enc, round_ = shape()
                    params, answer = closed_as_the_installer_closes(kinds, timezone.now() - dt.timedelta(minutes=30))
                    self.assertIs(params['icd10_rounds_read'], False)
                    self.assert_release_2_offers_retry_never_resume(enc, round_)
                    self.assertEqual(answer.get('icd10_failed'), 1)

    def test_a_round_the_close_would_cancel_is_failed_in_its_coding_loop_with_the_icd10_note_counted_once(self):
        enc, round_ = self.died()  # 9.7/X4: the worker died between the DX reader's send and the checker's
        params, answer = closed_as_the_installer_closes(INSTALL.StageKinds(['code'], False),
                                                        timezone.now() - dt.timedelta(minutes=30))
        round_.refresh_from_db()
        job = Job.objects.get(encounter=enc)
        self.assertEqual((round_.state, job.state), (Round.FAILED, Job.FAILED))
        self.assertNotEqual(job.error, params['code_note'])  # never "a Resume continues it"
        self.assertEqual(job.error, params.get('icd10_note'))
        self.assertEqual((answer['stopped'], answer['code_failed'], answer['unknown'], answer.get('icd10_failed')),
                         (0, 0, 0, 1))
        self.assertEqual(answer['rounds'], {'cancelled': 0, 'failed': 1})

    def test_a_round_a_member_stopped_keeps_its_finish_time_and_its_job_never_says_resume(self):
        def stop_not_yet_read():  # his Stop committed while the worker still held the job (it reads it at its next check)
            enc, round_ = self.stopped()
            Job.objects.filter(encounter=enc).update(state=Job.RUNNING, finished_at=None)
            return enc, round_
        # one database for the three: the close with no coding stage first, since it retires every cancelled coding job
        # that is its revision's latest stage - a later case's own, not the earlier ones'
        for name, kinds, shape in (('no coding stage', list(INSTALL.COMMON_STAGE_KINDS), self.stopped),
                                   ('release 2', INSTALL.StageKinds(['code'], False), self.stopped),
                                   ('release 2, the Stop not yet read', INSTALL.StageKinds(['code'], False),
                                    stop_not_yet_read)):
            with self.subTest(kinds=name):
                enc, round_ = shape()
                stopped_at = round_.finished_at
                self.assertIsNotNone(stopped_at)
                params, answer = closed_as_the_installer_closes(kinds, timezone.now() - dt.timedelta(minutes=30))
                round_.refresh_from_db()
                job = Job.objects.get(encounter=enc)
                self.assertEqual((round_.state, round_.finished_at), (Round.FAILED, stopped_at))
                self.assertEqual((answer.get('icd10_failed'), answer['retired'], answer['stopped']), (1, 0, 0))
                self.assertEqual(answer['rounds'], {'cancelled': 0, 'failed': 0})  # the member had closed it
                if name == 'release 2':
                    self.assertEqual(job.state, Job.CANCELLED)  # release 2 runs coding jobs: his Stop, as it was
                else:
                    self.assertEqual((job.state, job.error), (Job.FAILED, params.get('icd10_note')))

    def test_a_job_retired_after_an_earlier_close_failed_its_round_keeps_its_own_words(self):
        # a switch-back to release 2 failed his stopped round and kept his Stop's job (release 2 runs coding jobs); a
        # later undo to a worker with no coding stage retires that job: its round reads failed, so no "Resume" note
        enc, round_ = self.stopped()
        stop_words = Job.objects.get(encounter=enc).error
        closed_as_the_installer_closes(INSTALL.StageKinds(['code'], False), timezone.now() - dt.timedelta(minutes=30))
        round_.refresh_from_db()
        self.assertEqual((round_.state, Job.objects.get(encounter=enc).state), (Round.FAILED, Job.CANCELLED))
        params, answer = closed_as_the_installer_closes(list(INSTALL.COMMON_STAGE_KINDS),
                                                        timezone.now() - dt.timedelta(minutes=30))
        job = Job.objects.get(encounter=enc)
        self.assertEqual(job.state, Job.FAILED)
        self.assertNotEqual(job.error, params['code_note'])
        self.assertEqual(job.error, stop_words)
        self.assertEqual((answer.get('icd10_failed'), answer['retired']), (0, 1))

    def test_install_md_a_and_b_state_the_d_x_102_exception(self):
        guide = ' '.join((Path(INSTALL.__file__).resolve().parent / 'INSTALL.md').read_text(encoding='utf-8').split())
        a = guide[guide.index('- **(a) Coding jobs are closed'):guide.index('- **(b) No row of the four new tables')]
        b = guide[guide.index('- **(b) No row of the four new tables'):guide.index('- **(c) The earlier pair')]
        for name, text in (('(a)', a), ('(b)', b)):
            with self.subTest(paragraph=name):
                self.assertIn('D-X-102', text)
                self.assertIn('`icd10_failed`', text)
        self.assertIn('could not be asked', a)
        self.assertIn('keeping the finish time a stopped round already had', b)


NOTHING_PUT_BACK = {'asked': False, 'problem': None, 'sentence': ''}  # reapply_reverted: this revision sets nothing back


@BOTH_ON
class TheCloseNamesTheRoundsItFailedTests(SwitchBackCase):
    """The lead's D-X-108 (4) (the checker of lane INT's repair round 1, its new finding 4): the D-X-102 close names the
    rounds it failed (icd10_failed_ids), and every undo that hands the rows back to this revision's pair - B4's close
    then a refusal before the switch, an undo that leaves this revision's web serving or offers to keep it
    (kept_serving), one that could not put back (not_put_back) - names them in its message: this revision cannot resume
    them either, so they keep Retry, not Resume (a recorded limit of an incident path)."""

    def test_the_close_names_each_round_it_failed_and_none_it_kept_resumable(self):
        stopped_enc, stopped = self.stopped()
        died_enc, died = self.died()
        _params, answer = closed_as_the_installer_closes(INSTALL.StageKinds(['code'], False),
                                                         timezone.now() - dt.timedelta(minutes=30))
        self.assertEqual(answer.get('icd10_failed'), 2)
        self.assertEqual(answer.get('icd10_failed_ids'), sorted([str(stopped.pk), str(died.pk)]))
        kept_enc, kept = self.stopped()
        _params, answer = closed_as_the_installer_closes(INSTALL.StageKinds(['code'], True),
                                                         timezone.now() - dt.timedelta(minutes=30))
        self.assertEqual((answer.get('icd10_failed'), answer.get('icd10_failed_ids')), (0, []))
        kept.refresh_from_db()
        self.assertEqual(kept.state, Round.CANCELLED)

    def test_every_undo_that_hands_the_rows_back_names_them(self):
        enc, round_ = self.stopped()
        _params, answer = closed_as_the_installer_closes(INSTALL.StageKinds(['code'], False),
                                                         timezone.now() - dt.timedelta(minutes=30))
        said = 'no Resume continues it and a Retry codes its document again'
        # B4's close, then a refusal (refuse_on_hazards) before the switch: this revision's pair resumes
        closes = {'first': answer, 'first_started_at': timezone.now().isoformat()}
        with mock.patch.object(INSTALL, 'remove_incoming_web', return_value='was removed'), \
                mock.patch.object(INSTALL, 'reapply_reverted', return_value=NOTHING_PUT_BACK), \
                mock.patch.object(INSTALL, 'restore_parked_worker', return_value='started again'):
            message = INSTALL.undo_switch_back(
                SimpleNamespace(revision='a' * 40), INSTALL.InstallError('a synthetic refusal after B4'), 'B4',
                image_id=IMAGE, env_bytes=b'', plan={'live': 9150, 'idle': 9151}, parked={'worker': {'id': 'w'}},
                progress={}, put_back=[], closes=closes, prev_revision='b' * 40)
        self.assertIn('nothing was switched', message)
        self.assertIn(str(round_.pk), message)
        self.assertIn(said, message)
        # the undos that leave this revision's web serving, or offer to keep it, and those that could not put back
        with mock.patch.object(INSTALL, 'reapply_reverted', return_value=NOTHING_PUT_BACK):
            kept = INSTALL.kept_serving(IMAGE, b'', [answer], {})
        interrupted = INSTALL.not_put_back([answer], 'the phase was interrupted before they could be')
        for name, text in (('kept_serving', kept), ('not_put_back', interrupted)):
            with self.subTest(sentence=name):
                self.assertIn(str(round_.pk), text)
                self.assertIn(said, text)
        # a close that failed none adds nothing
        with mock.patch.object(INSTALL, 'reapply_reverted', return_value=NOTHING_PUT_BACK):
            self.assertEqual(INSTALL.kept_serving(IMAGE, b'', [{**answer, 'icd10_failed_ids': []}], {}), '')
        self.assertEqual(INSTALL.not_put_back([{**answer, 'icd10_failed_ids': []}], 'an interrupt'), '')


# --- the switch forward: what release 2's web recorded is judged before release 3 codes again (D-X-103) ---------------

Answer, Action = models.CodingAnswer, models.FoundAnswerAction
R2_INSURANCE = ('medicare', 'medicaid', 'commercial', 'unknown')  # release 2's jobs.INSURANCE
NO_BIOPSY = 'No biopsies were taken.'
CECUM_YES = 'Yes, it was reached.'
Q1_AGAIN = {'id': 'q1', 'text': fa.Q1, 'lines': ['L2'], 'codes': ['45380'], 'source': 'reader'}
Q2_ONLY = {'id': 'q1', 'text': fa.Q2, 'lines': ['L1'], 'codes': ['45385'], 'source': 'checker'}
Q_ANESTHESIA = {'id': 'q1', 'text': 'Was anesthesia given by a separate anesthesia provider?', 'lines': ['L3'],
                'codes': ['00811'], 'source': 'reader'}


def release2_context(enc) -> dict:
    """Release 2's jobs.context_snapshot (a680d837b, studio/jobs.py:156-165), as release 2's start_round stores it: no
    'found', no 'icd10'."""
    enc = models.Encounter.objects.get(pk=enc.pk)
    values = enc.user_values if isinstance(enc.user_values, dict) else {}
    service_date, insurance = values.get('service_date'), values.get('insurance')
    answers = Answer.objects.filter(encounter_id=enc.pk).order_by('answered_at', 'pk')
    return {'service_date': service_date if isinstance(service_date, str) and service_date.strip() else None,
            'insurance': insurance if insurance in R2_INSURANCE else 'unknown',
            'answers': [{'question': answer.question, 'answer': answer.answer} for answer in answers]}


def release2_answer(enc, user, round_, key, text):
    """Release 2's record_answers' writes for one answer (a680d837b, studio/decisions.py:274-278): a bare CodingAnswer
    and its audit row - release 2 knows no found answer, so it writes no act."""
    question = next(item for item in round_.questions if item['id'] == key)
    Answer.objects.create(encounter=enc, round=round_, question=question['text'], answer=text, answered_by=user)
    audit.record(enc.workspace, 'answers.recorded', encounter=enc, actor=user, round=str(round_.pk),
                 number=round_.number, count=1)


def release2_round(enc, *, questions=(), codes=()):
    """The next round release 2's start_round makes (trigger answers, release 2's context), coded by its worker: done,
    asking ``questions``."""
    round_ = r.write_round(enc, codes=codes, questions=questions, trigger=Round.ANSWERS)
    Round.objects.filter(pk=round_.pk).update(context=release2_context(enc))
    round_.refresh_from_db()
    return round_


def finish(enc, round_, *, questions=(), codes=()):
    """The worker coded ``round_``: done, asking ``questions``; its code job succeeded."""
    now = timezone.now()
    Round.objects.filter(pk=round_.pk).update(state=Round.DONE, finished_at=now, questions=list(questions),
                                              codes=list(codes))
    Job.objects.filter(encounter=enc, state__in=[Job.QUEUED, Job.RUNNING]).update(state=Job.SUCCEEDED, finished_at=now)
    state.refresh(models.Encounter.objects.get(pk=enc.pk))
    round_.refresh_from_db()
    return round_


@BOTH_ON
class SwitchForwardJudgesReleaseTwosAnswersTests(fa.FoundAnswersMixin, r.CustomerCase, TestCase):
    def use_f(self):
        """Release 3: round 1 asks q1, its found answer F is accepted, and he clicks Use: round 2 carries F."""
        enc, first, row = self.searched()
        self.accepted(enc, {'found': [{'found_answer': str(row.pk), 'use': True}]})
        second = state.latest_round(models.Encounter.objects.get(pk=enc.pk))
        self.assertEqual(jobs.found_named(second), {str(row.pk)})
        return enc, second, row

    def assert_judged(self, enc, row, latest):
        """F out of force for every reader: the round release 3 made has no found block, its coder text none, nothing
        lists F in force, the page shows no found answer in force, and F's acts are his use and the change his
        release-2 answer made."""
        self.assertNotIn(jobs.FOUND_KEY, latest.context)
        self.assertNotIn(prompts.FOUND_HEADING, prompts.reader_instruction(latest.context))
        self.assertEqual(jobs.found_answers_in_force(enc.pk), [])
        self.assertNotIn(jobs.FOUND_KEY, jobs.context_snapshot(models.Encounter.objects.get(pk=enc.pk)))
        page = self.client.get(f'/api/encounters/{enc.pk}').json()
        self.assertEqual([entry for entry in page['answers'] if entry['kind'] == customer.FOUND_KIND], [])
        self.assertEqual(fa.acts(row), [(Action.USED, self.reviewer.pk), (Action.CHANGED, self.reviewer.pk)])

    def test_a_his_answer_on_release_2_to_the_same_question_takes_the_found_answer_out_of_force(self):
        enc, second, row = self.use_f()
        finish(enc, second, questions=[Q2_ONLY], codes=fa.CODES)
        # the switch-back: release 2's web answers round 2's question, codes round 3 (q1 asked again), he answers it
        release2_answer(enc, self.reviewer, second, 'q1', CECUM_YES)
        third = release2_round(enc, questions=[Q1_AGAIN], codes=fa.CODES)
        release2_answer(enc, self.reviewer, third, 'q1', NO_BIOPSY)
        fourth = release2_round(enc, questions=[Q_ANESTHESIA], codes=fa.CODES)
        # the switch forward: before release 3 codes again F reads in force, as release 2's rows leave it ...
        self.assertEqual([item.pk for item in jobs.found_answers_in_force(enc.pk)], [row.pk])
        # ... and his next act on release 3 (an answer to round 4's question: other words, other lines) starts round 5
        self.accepted(enc, {'answers': [{'question_id': fa.qid(fourth, 'q1'), 'text': 'No, the endoscopist.'}]})
        fifth = state.latest_round(models.Encounter.objects.get(pk=enc.pk))
        self.assertEqual(fifth.number, 5)
        self.assert_judged(enc, row, fifth)

    def test_a_the_approved_report_of_a_round_release_2_coded_lists_no_found_answer_as_used(self):
        # the lead's D-X-108 (2) (the checker of repair round 1, its new finding 2): shape A's round 4, coded by
        # release 2 with its own context (no found block), lists no found answer as used - before the switch forward's
        # judge and after it; the control, round 2, coded by release 3 with F in its context, lists F
        enc, second, row = self.use_f()
        finish(enc, second, questions=[Q2_ONLY], codes=fa.CODES)
        release2_answer(enc, self.reviewer, second, 'q1', CECUM_YES)
        third = release2_round(enc, questions=[Q1_AGAIN], codes=fa.CODES)
        release2_answer(enc, self.reviewer, third, 'q1', NO_BIOPSY)
        fourth = release2_round(enc, codes=[r.row('45385', 'ready')])
        self.assertEqual(jobs.found_named(fourth), set())

        def used(round_):
            snap = exports.snapshot(models.Encounter.objects.get(pk=enc.pk), round_, {}, exports.APPROVED,
                                    self.reviewer, timezone.now())
            return [(entry['kind'], entry['question']) for entry in snap['release_3']['used']]
        before = used(fourth)
        self.assertEqual([kind for kind, _ in before], ['typed', 'typed'])
        self.assertNotIn((customer.FOUND_KIND, fa.Q1), before)
        replaced, _ = decisions.replace_unjudged(models.Encounter.objects.get(pk=enc.pk))
        self.assertEqual([item.pk for item in replaced], [row.pk])
        self.assertEqual(used(fourth), before)
        self.assertIn((customer.FOUND_KIND, fa.Q1), used(second))  # release 3's round carried F: its coder had it

    def test_b_the_x4_resume_then_any_round_release_3_starts(self):
        # 9.7/X4's path with ICD-10 off (D-X-102 fails a round coded with it instead): the close cancels round 2,
        # queued carrying F; release 2 resumes that same round, which asks q1 again; he answers it on release 2's
        # web and the next round asks nothing; on release 3 the next round started, whatever starts it, is judged
        with override_settings(ICD10='off'):
            enc, second, row = self.use_f()
            now = timezone.now()
            Round.objects.filter(pk=second.pk).update(state=Round.CANCELLED, finished_at=now)  # the close
            Job.objects.filter(encounter=enc, state=Job.QUEUED).update(state=Job.FAILED, finished_at=now)
            Round.objects.filter(pk=second.pk).update(state=Round.QUEUED, finished_at=None)  # release 2's Resume
            jobs.enqueue(jobs.CODE, encounter=enc, revision=second.revision, key=f'{jobs.CODE}:{second.pk}:resume',
                         requested_by=self.reviewer)
            second = finish(enc, second, questions=[Q1_AGAIN], codes=fa.CODES)
            release2_answer(enc, self.reviewer, second, 'q1', NO_BIOPSY)
            third = finish(enc, release2_round(enc), codes=[r.row('45385', 'ready')])
            self.assertEqual([item.pk for item in jobs.found_answers_in_force(enc.pk)], [row.pk])
            fourth = jobs.start_round(enc, third.revision, Round.UPLOAD, self.reviewer)  # e.g. a document uploaded again
            self.assert_judged(enc, row, fourth)

    def test_release_3s_own_answers_are_judged_once_and_never_again(self):
        # the controls: his release-3 answer to another question of a round made without the found block (A2 repair
        # round 2's recorded residual: other words, other lines) leaves F in force, now as before; one that replaced F
        # when sent is not recorded twice; and the judge is idempotent
        enc, second, row = self.use_f()
        Round.objects.filter(pk=second.pk).update(context={key: value for key, value in second.context.items()
                                                           if key != jobs.FOUND_KEY})
        finish(enc, second, questions=[Q2_ONLY], codes=fa.CODES)
        self.accepted(enc, {'answers': [{'question_id': fa.qid(second, 'q1'), 'text': CECUM_YES}]})
        third = state.latest_round(models.Encounter.objects.get(pk=enc.pk))
        self.assertEqual(jobs.found_named(third), {str(row.pk)})  # F stays in force
        self.assertEqual(decisions.replace_unjudged(models.Encounter.objects.get(pk=enc.pk)), ([], []))
        third = finish(enc, third, questions=[Q1_AGAIN], codes=fa.CODES)
        self.accepted(enc, {'answers': [{'question_id': fa.qid(third, 'q1'), 'text': NO_BIOPSY}]})  # replaces F
        self.assertEqual(fa.acts(row), [(Action.USED, self.reviewer.pk), (Action.CHANGED, self.reviewer.pk)])
        self.assertEqual(decisions.replace_unjudged(models.Encounter.objects.get(pk=enc.pk)), ([], []))
        self.assertEqual(len(fa.acts(row)), 2)

    def test_on_real_documents_an_agents_answer_on_release_2_replaces_nothing_and_is_listed(self):
        # D-X-94: on real documents a person replaces a found answer; an agent's release-2 answer is listed instead
        enc, second, row = self.use_f()
        finish(enc, second, questions=[Q1_AGAIN], codes=fa.CODES)
        release2_answer(enc, self.agent, second, 'q1', NO_BIOPSY)
        release2_round(enc, questions=[], codes=fa.CODES)
        with override_settings(SYNTHETIC_ONLY=False):
            replaced, listed = decisions.replace_unjudged(models.Encounter.objects.get(pk=enc.pk))
        self.assertEqual((replaced, [item.pk for item in listed]), ([], [row.pk]))
        self.assertEqual(fa.acts(row), [(Action.USED, self.reviewer.pk)])
        replaced, listed = decisions.replace_unjudged(models.Encounter.objects.get(pk=enc.pk))  # synthetic-only
        self.assertEqual(([item.pk for item in replaced], listed), ([row.pk], []))


@BOTH_ON
class AnAgentsUnjudgedAnswerIsRecordedTests(fa.FoundAnswersMixin, r.CustomerCase, TestCase):
    """The lead's D-X-108 (3) (the checker of repair round 1, its new finding 3): D-X-94's "listed" is made real. On
    real documents (SYNTHETIC_ONLY off) an agent's release-2 answer replaces no found answer (a person replaces one
    there), so the next round's coder still carries it beside the agent's answer; replace_unjudged records it where a
    person sees it - an answers.found_unjudged audit row on the encounter, ids and counts only, by CPT Studio, once -
    shown on the operator's encounter page."""

    def test_on_real_documents_the_round_start_records_the_agents_unjudged_answer_once(self):
        enc, first, row = self.searched()
        self.accepted(enc, {'found': [{'found_answer': str(row.pk), 'use': True}]})
        second = finish(enc, state.latest_round(models.Encounter.objects.get(pk=enc.pk)), questions=[Q1_AGAIN],
                        codes=fa.CODES)
        release2_answer(enc, self.agent, second, 'q1', NO_BIOPSY)  # on release 2's web, after a switch-back
        third = release2_round(enc, codes=fa.CODES)
        agents = Answer.objects.get(encounter=enc, answered_by=self.agent)
        with override_settings(SYNTHETIC_ONLY=False):
            fourth = jobs.start_round(models.Encounter.objects.get(pk=enc.pk), third.revision, Round.UPLOAD,
                                      self.reviewer)  # the switch forward's next round, e.g. a document uploaded again
            self.assertEqual(jobs.found_named(fourth), {str(row.pk)})  # D-X-94: it stays in force
            events = list(models.AuditEvent.objects.filter(encounter=enc, event='answers.found_unjudged'))
            self.assertEqual([(event.data, event.actor_id, event.actor_kind) for event in events],
                             [({'answer': str(agents.pk), 'found_answers': [str(row.pk)], 'count': 1}, None, 'system')])
            finish(enc, fourth, codes=fa.CODES)
            jobs.start_round(models.Encounter.objects.get(pk=enc.pk), fourth.revision, Round.UPLOAD, self.reviewer)
        self.assertEqual(models.AuditEvent.objects.filter(encounter=enc, event='answers.found_unjudged').count(), 1)
        self.assertEqual(fa.acts(row), [(Action.USED, self.reviewer.pk)])
        from studio import operator
        page = operator.encounter_view(models.Encounter.objects.get(pk=enc.pk))  # the operator's encounter page
        self.assertIn('answers.found_unjudged', [item['event'].event for item in page['events']])

    def test_the_control_on_a_synthetic_only_site_it_replaces_and_records_no_unjudged_row(self):
        enc, first, row = self.searched()
        self.accepted(enc, {'found': [{'found_answer': str(row.pk), 'use': True}]})
        second = finish(enc, state.latest_round(models.Encounter.objects.get(pk=enc.pk)), questions=[Q1_AGAIN],
                        codes=fa.CODES)
        release2_answer(enc, self.agent, second, 'q1', NO_BIOPSY)
        third = release2_round(enc, codes=fa.CODES)
        fourth = jobs.start_round(models.Encounter.objects.get(pk=enc.pk), third.revision, Round.UPLOAD, self.reviewer)
        self.assertEqual(jobs.found_named(fourth), set())
        self.assertFalse(models.AuditEvent.objects.filter(encounter=enc, event='answers.found_unjudged').exists())


class EveryNewRoundIsJudgedFirstTests(TestCase):
    def test_every_round_made_with_a_new_context_judges_release_2s_answers_before_its_snapshot(self):
        # the class, not the example: each place studio makes a coding round with a context snapshotted now
        # (Round.objects.create(..., context=context_snapshot(x))) calls jobs._judge_unjudged(x) before it, in the
        # same function - jobs.start_round and the automatic round today, any later one too
        made = []
        for path in sorted((Path(__file__).resolve().parents[1] / 'studio').rglob('*.py')):
            tree = ast.parse(path.read_text(encoding='utf-8'))
            for function in ast.walk(tree):
                if not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                judged = {(node.lineno, ast.unparse(node.args[0])) for node in ast.walk(function)
                          if isinstance(node, ast.Call) and ast.unparse(node.func) == '_judge_unjudged' and node.args}
                for node in ast.walk(function):
                    if not (isinstance(node, ast.Call) and ast.unparse(node.func).endswith('objects.create')):
                        continue
                    for keyword in node.keywords:
                        value = keyword.value
                        if (keyword.arg == 'context' and isinstance(value, ast.Call)
                                and ast.unparse(value.func).endswith('context_snapshot') and value.args):
                            subject = ast.unparse(value.args[0])
                            made.append((path.name, function.name, subject,
                                         any(line < node.lineno and arg == subject for line, arg in judged)))
        self.assertEqual(sorted(made), [('jobs.py', '_queue_automatic_round', 'locked', True),
                                        ('jobs.py', 'start_round', 'locked', True)])
