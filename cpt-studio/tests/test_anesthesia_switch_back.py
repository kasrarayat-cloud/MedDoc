"""Rulings R1 and R2 (the owner's D960; the anesthesia build's S2, its plan's section 5): an undo's close - the
switch-back's B4 and B7, rollback-app, the app phase's own undos (ops/install.py CLOSE_STAGES, run here as `manage shell
-c` runs it, with the installer's own parameters) - never hands an earlier pair a resumable anesthesia round, and closes
every anesthesia practice before that pair's web serves.

The precedent is the lead's D-X-102 (tests/test_r3_switch_back.py: "never hands release 2 a resumable round"): a pair
whose image codes no round of a mode gets every such round failed. Release 4.5's image reads a round's ICD-10 mode, so
D-X-102 keeps an ICD-10 round resumable for it - but it codes no anesthesia round: its Resume would pair the round's paid
anesthesia reader with its DX checker, the mixed pair D-X-54 forbids. So the next pair's image says which anesthesia
modes it codes with their own texts (UNRUNNABLE_STAGES' 'anesthesia_modes', its studio.jobs.ANESTHESIA_PAIRS); the
close fails every resumable round of any other mode - a member's Stop, the close's own cancel, a queue left - its job
with the anesthesia note, counted once ('anesthesia_failed'); and when that image codes none - or it could not be asked,
failing closed - every open anesthesia practice is closed (Workspace.closed_at, as dispose --close sets it), which
release 4.5 reads on every way into a practice: no upload (studio/intake.py), no coding, Resume or automatic round
(studio/jobs.py practice_closed, 24edd027 lines 268, 405, 466, 1325) and no specialty change (studio/specialty.py
CLOSED_PRACTICE, 24edd027 line 201: S1's refutation, SM-1 - its console would otherwise add a specialty to an anesthesia
practice). The close runs at B4, before B5 switches the vhost to the earlier web (switch_back_services), and again at
B7. Release 4.5 shows the rounds already coded as plain rows: its customer.code_json reads a key whitelist (line, code,
units, modifiers, status, reason, second check, question, quotes, page note, decision, actions - 24edd027 lines
1227-1247), never a row's 'anesthesia'; its round_icd10 reads no 'anesthesia_mode'. Its code is cited, not run here.

Synthetic data only; nothing is sent.
"""
import datetime as dt
import inspect
import tempfile
from pathlib import Path
from unittest import mock

from django.test import TestCase, override_settings
from django.utils import timezone

from studio import jobs, models, specialty
from studio.fable import client as fable_client
from studio.fable import prompts
from tests.support import coding as f
from tests.support import rounds as r
from tests.test_r3_switch_back import INSTALL, closed_as_the_installer_closes, kinds_when_the_image_cannot_be_asked
from tests.test_r3_switch_back import run_in_image

Round, Run, Job = models.CodingRound, models.ProviderRun, models.Job
ON = override_settings(ICD10='on', AUTO_ANSWER='off', FEATURE_SPECIALTIES=('all',))
MODE = 'anesthesia@1'
# the next pair release 4.5's image is: it runs coding jobs, reads a round's ICD-10 mode, codes no anesthesia round
RELEASE_4_5 = INSTALL.StageKinds(['code'], True)


def coding(*modes):
    """The kinds a next pair of this design or later gives: it runs coding jobs, reads a round's ICD-10 mode and codes
    ``modes`` with their own texts (built when a test runs, so the module imports on any revision of the installer)."""
    return INSTALL.StageKinds(['code'], True, list(modes))


def since():
    return timezone.now() - dt.timedelta(minutes=30)


@ON
class AnesthesiaCloseCase(TestCase):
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

    def setUp(self):
        self.ws = f.workspace('Synthetic anesthesia group', slug=f.ANESTHESIA)
        self.gi = f.workspace('Synthetic digestive care', slug=f.GI)

    def document(self, ws=None):
        ws = ws or self.ws
        user = f.member(ws)
        enc = f.encounter(ws, user, service_date='2026-10-05', insurance='medicare')
        return enc, f.upload(enc, user), user

    def stopped(self, ws=None):
        """A round made with ICD-10 on whose member pressed Stop while its reader was sending: cancelled, its one run
        the reader's, succeeded (what a Resume would reuse) - an anesthesia practice's sent the anesthesia reader."""
        ws = ws or self.ws
        anesthesia = ws.pk == self.ws.pk
        enc, revision, user = self.document(ws)
        round_ = jobs.start_round(enc, revision, Round.UPLOAD, user)

        def reader(request):
            jobs.stop_encounter(models.Encounter.objects.get(pk=enc.pk), user)
            return f.succeeded(r.dx_reader_message(r.READER_ANES if anesthesia else r.READER_DX))
        with mock.patch.object(fable_client, 'coder', return_value=f.FakeCoder(reader=reader)):
            jobs.run_job(jobs.claim_next())
        round_.refresh_from_db()
        (run,) = Run.objects.filter(encounter=enc)
        reader = prompts.READER_SYSTEM_ANES if anesthesia else prompts.READER_SYSTEM_DX
        self.assertEqual((round_.state, jobs.round_anesthesia(round_), run.request_body['system']),
                         (Round.CANCELLED, MODE if anesthesia else None, f.year_system(reader, '2026-10-05')))
        return enc, round_

    def died(self):
        """The worker died between the anesthesia reader's send and the checker's: the round and its job left running."""
        enc, revision, user = self.document()
        round_ = jobs.start_round(enc, revision, Round.UPLOAD, user)
        calls = []

        def spent(rev):
            calls.append(rev)
            if len(calls) == 2:
                raise _Died()
            return jobs.Decimal(0)
        fake = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(r.READER_ANES)))
        with mock.patch.object(fable_client, 'coder', return_value=fake), \
                mock.patch.object(jobs, 'spent_usd', side_effect=spent), self.assertRaises(_Died):
            jobs.run_job(jobs.claim_next())
        round_.refresh_from_db()
        self.assertEqual((round_.state, jobs.round_anesthesia(round_), fake.roles()), (Round.RUNNING, MODE, ['reader']))
        return enc, round_

    def done(self):
        """An anesthesia round coded to the end: done, its rows carrying their blocks."""
        enc, revision, user = self.document()
        round_ = jobs.start_round(enc, revision, Round.UPLOAD, user)
        fake = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(r.READER_ANES)),
                           checker=f.succeeded(r.dx_checker_message(r.CHECKER_ANES)))
        with mock.patch.object(fable_client, 'coder', return_value=fake):
            jobs.run_job(jobs.claim_next())
        round_.refresh_from_db()
        self.assertEqual((round_.state, jobs.round_anesthesia(round_)), (Round.DONE, MODE))
        return enc, round_

    def closed_at(self, ws):
        return models.Workspace.objects.get(pk=ws.pk).closed_at


class _Died(BaseException):
    """The worker dies: nothing catches it."""


class CloseForAnEarlierPairTests(AnesthesiaCloseCase):
    def test_a_stopped_anesthesia_round_is_failed_and_the_practice_closed_for_release_4_5(self):
        enc, round_ = self.stopped()
        gi_enc, gi_round = self.stopped(self.gi)  # the control: an ICD-10 round release 4.5 resumes in its own shape
        params, answer = closed_as_the_installer_closes(RELEASE_4_5, since())
        round_.refresh_from_db()
        gi_round.refresh_from_db()
        self.assertEqual((round_.state, round_.failure_kind), (Round.FAILED, jobs.FAILED))
        self.assertEqual(gi_round.state, Round.CANCELLED)
        self.assertEqual((answer.get('anesthesia_failed'), answer.get('anesthesia_failed_ids'), answer['icd10_failed']),
                         (1, [str(round_.pk)], 0))
        self.assertEqual(answer.get('anesthesia_closed_ids'), [str(self.ws.pk)])
        self.assertEqual((params['icd10_rounds_read'], params.get('anesthesia_modes')), (True, []))
        self.assertIsNotNone(self.closed_at(self.ws))
        self.assertIsNone(self.closed_at(self.gi))
        self.assertEqual(Job.objects.get(encounter=enc).state, Job.CANCELLED)  # the member's Stop, as it was
        # what every revision since release 1 then reads of them (release 4.5's own code is cited in the docstring):
        # a failed round is no round a Resume continues (only a cancelled or queued one is), and the closed practice
        # takes no Resume, no new coding and no specialty change
        self.assertNotIn(round_.state, (Round.CANCELLED, Round.QUEUED))
        with self.assertRaises(jobs.Refused) as refused:
            jobs.resume(models.Encounter.objects.get(pk=enc.pk), f.member(self.ws))
        self.assertEqual(str(refused.exception), jobs.CLOSED_MESSAGE)
        new_enc, revision, user = self.document()
        with self.assertRaises(jobs.Refused) as refused:
            jobs.start_round(new_enc, revision, Round.UPLOAD, user)
        self.assertEqual(str(refused.exception), jobs.CLOSED_MESSAGE)
        with self.assertRaises(specialty.ChangeRefused) as caught:
            specialty.change(models.Workspace.objects.select_related('category').get(pk=self.ws.pk), specialty.ADD, f.GI)
        self.assertEqual(caught.exception.message, specialty.CLOSED_PRACTICE)

    def test_a_round_the_close_itself_cancels_is_failed_in_its_coding_loop_with_the_anesthesia_note(self):
        enc, round_ = self.died()
        params, answer = closed_as_the_installer_closes(RELEASE_4_5, since())
        round_.refresh_from_db()
        job = Job.objects.get(encounter=enc)
        self.assertEqual((round_.state, job.state, job.error), (Round.FAILED, Job.FAILED, params.get('anesthesia_note')))
        self.assertEqual((answer['stopped'], answer.get('anesthesia_failed'), answer['icd10_failed'], answer['rounds']),
                         (0, 1, 0, {'cancelled': 0, 'failed': 1}))
        self.assertIn('no Resume continues it on either revision', job.error)

    def test_a_next_pair_that_could_not_be_asked_fails_them_by_d_x_102_and_closes_the_practice(self):
        enc, round_ = self.stopped()
        params, answer = closed_as_the_installer_closes(kinds_when_the_image_cannot_be_asked(), since())
        self.assertEqual((params['icd10_rounds_read'], params.get('anesthesia_modes')), (False, []))
        round_.refresh_from_db()
        self.assertEqual(round_.state, Round.FAILED)
        # D-X-102 decides it first (an ICD-10 round), so it is counted once, there
        self.assertEqual((answer['icd10_failed'], answer.get('anesthesia_failed')), (1, 0))
        self.assertEqual(answer.get('anesthesia_closed_ids'), [str(self.ws.pk)])

    def test_a_done_round_and_a_round_not_its_document_s_latest_are_left_as_they_are(self):
        done_enc, done = self.done()
        rows = list(done.codes)
        enc, first = self.stopped()
        later = r.write_round(enc, codes=[r.row('00812', 'ready')])  # done, coded later: the latest
        params, answer = closed_as_the_installer_closes(RELEASE_4_5, since())
        for round_, state_ in ((done, Round.DONE), (first, Round.CANCELLED), (later, Round.DONE)):
            round_.refresh_from_db()
            self.assertEqual(round_.state, state_)
        done.refresh_from_db()
        self.assertEqual(done.codes, rows)  # its rows, their blocks among them, untouched
        self.assertEqual(answer.get('anesthesia_failed'), 0)
        self.assertEqual(answer.get('anesthesia_closed_ids'), [str(self.ws.pk)])  # the practice is closed all the same

    def test_the_second_close_closes_nothing_more(self):
        enc, round_ = self.stopped()
        first = since()
        params, answer = closed_as_the_installer_closes(RELEASE_4_5, first)
        closed_at = self.closed_at(self.ws)
        params, again = closed_as_the_installer_closes(RELEASE_4_5, first)  # B7, once this revision's web is drained
        self.assertEqual((again.get('anesthesia_failed'), again.get('anesthesia_closed_ids')), (0, []))
        self.assertEqual(self.closed_at(self.ws), closed_at)  # closed once (set once)

    def test_the_close_runs_before_the_earlier_web_serves(self):
        # switch_back_services: B4's close before B5's switch of the vhost to the earlier web, and B7's after it
        source = inspect.getsource(INSTALL.switch_back_services)
        close, switch = source.index("closes['first'] = close_undone_stages("), source.index('switch_upstream(')
        self.assertLess(close, switch)
        self.assertLess(switch, source.index("closes['second'] = close_undone_stages("))


class CloseForAPairOfThisDesignTests(AnesthesiaCloseCase):
    def test_a_next_pair_that_codes_the_mode_keeps_both_resumable_and_the_practice_open(self):
        stopped_enc, stopped = self.stopped()
        died_enc, died = self.died()
        params, answer = closed_as_the_installer_closes(coding(MODE), since())
        self.assertEqual(params.get('anesthesia_modes'), [MODE])
        self.assertEqual((answer.get('anesthesia_failed'), answer.get('anesthesia_closed_ids'), answer['icd10_failed']),
                         (0, [], 0))
        for round_ in (stopped, died):
            round_.refresh_from_db()
            self.assertEqual(round_.state, Round.CANCELLED)
        self.assertIsNone(self.closed_at(self.ws))

    def test_a_next_pair_that_codes_another_mode_alone_fails_the_round_and_keeps_the_practice_open(self):
        # a later pair that codes anesthesia@2 alone resumes no anesthesia@1 round, and keeps ruling R2
        enc, round_ = self.stopped()
        params, answer = closed_as_the_installer_closes(coding('anesthesia@2'), since())
        round_.refresh_from_db()
        self.assertEqual((round_.state, answer.get('anesthesia_failed'), answer.get('anesthesia_closed_ids')),
                         (Round.FAILED, 1, []))
        self.assertIsNone(self.closed_at(self.ws))


class TheNextImageSaysWhichModesItCodesTests(AnesthesiaCloseCase):
    def test_this_design_s_image_says_it_codes_anesthesia_at_1_and_an_earlier_one_none(self):
        self.assertEqual(run_in_image(INSTALL.UNRUNNABLE_STAGES, {}).get('anesthesia_modes'), [MODE])
        with mock.patch.dict(jobs.ANESTHESIA_PAIRS, clear=True):  # as an image with no anesthesia texts answers
            self.assertEqual(run_in_image(INSTALL.UNRUNNABLE_STAGES, {}).get('anesthesia_modes'), [])

    def test_stage_kinds_of_hands_the_close_the_modes_and_fails_closed(self):
        image = 'sha256:' + 'c' * 64
        for given, read in (([MODE], (MODE,)), (['anesthesia@2', MODE], (MODE, 'anesthesia@2')), ([], ()),
                            (MODE, ()), ([1], ()), ({MODE: True}, ()), (None, ())):
            answer = {'known': ['code'], 'stuck': 0, 'kinds': [], 'icd10_rounds': True, 'anesthesia_modes': given}
            with self.subTest(given=given), mock.patch.object(INSTALL, 'app_script', return_value=answer):
                kinds = INSTALL.stage_kinds_of(image, b'')
                self.assertEqual(kinds.anesthesia_modes, read)
                sent = []
                with mock.patch.object(INSTALL, 'app_script',
                                       side_effect=lambda image_id, env, body, params, **kw: sent.append(params) or {}):
                    INSTALL.close_undone_stages(image, b'', timezone.now(), 'a' * 40, 'a synthetic undo', kinds)
                self.assertEqual(sent[0].get('anesthesia_modes'), list(read))
        without = {'known': ['code'], 'stuck': 0, 'kinds': [], 'icd10_rounds': True}  # an image before it
        with mock.patch.object(INSTALL, 'app_script', return_value=without):
            self.assertEqual(INSTALL.stage_kinds_of(image, b'').anesthesia_modes, ())
        with mock.patch.object(INSTALL, 'app_script', side_effect=RuntimeError('no answer')):
            self.assertEqual(INSTALL.stage_kinds_of(image, b'').anesthesia_modes, ())
        self.assertEqual(INSTALL.StageKinds(['code']).anesthesia_modes, ())  # a plain list's: none

    def test_an_undo_that_hands_the_rows_back_names_what_the_close_did(self):
        closes = [{'anesthesia_failed_ids': ['r1'], 'anesthesia_closed_ids': ['w1']}, {'anesthesia_failed_ids': []}]
        said = INSTALL.anesthesia_said(closes)
        self.assertIn('failed 1 anesthesia round (r1; anesthesia_failed_ids)', said)
        self.assertIn('closed 1 anesthesia practice (w1; anesthesia_closed_ids)', said)
        self.assertIn('closed for good', said)
        self.assertNotIn('Retry', said)  # a closed practice codes nothing new: no Retry is promised
        self.assertEqual(INSTALL.anesthesia_said([{}, None, {'anesthesia_failed_ids': 'r1'}]), '')
