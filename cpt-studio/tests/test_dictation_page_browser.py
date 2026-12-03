"""Round 3's page findings in a real browser (laneINT2/REVIEW-REPAIR-3.md): SIGN3-1 and R3PG-1 to R3PG-4, each in Chromium
against the live application with every lane it reaches real - the page as served, lane A's routes, the real Sign -
driven by tests/frontend/dictation_page_browser.cjs; the trouble each needs (a store answering 503, a slow Sign or
store, a refused start) is made only at Playwright's route layer. Each test fails on 838421128 on its behaviour
assertion (laneINT2/repair3/ff3). The node tests of tests/frontend/dictation.test.cjs hold the same behaviours over the
page's own harness. Synthetic data only; no AI or speech call."""
import json
import os
import subprocess
import threading
from pathlib import Path

from django.test import Client
from django.utils import timezone

from dictation import library
from dictation import models as dm
from dictation.note import compose, replay_answers, stage
from studio import client_contract
from tests import dictation_support as ds
from tests import test_dictation_walk as walk

DRIVER = walk.ROOT / 'tests' / 'frontend' / 'dictation_page_browser.cjs'
SCENARIO_SECONDS = 240


class PageBrowserTests(walk.DictationWalkTests):
    """The walk's live server (its settings, collected static files and Playwright), one scenario a test."""
    test_a_doctor_dictates_confirms_acts_on_every_part_signs_and_downloads_through_the_real_lanes = None

    def scenario(self, name, user, **given):
        wav = self.root / 'audio' / f'{name}.wav'
        walk.synthetic_wav(wav, seconds=20)
        data = {'scenario': name, 'username': user.get_username(), 'wav': str(wav), 'template': self.FIXTURE.template[0],
                'typed': walk.TYPED, **given}
        env = {**os.environ, 'DICTATION_PAGE_INPUT': json.dumps(data), 'DICTATION_PAGE_PASSWORD': walk.PASSWORD}
        run = subprocess.Popen(['node', str(DRIVER), self.live_server_url], cwd=walk.ROOT, env=env, text=True,
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        watchdog = threading.Timer(SCENARIO_SECONDS, run.kill)
        watchdog.start()
        result = None
        try:
            for line in run.stdout:
                kind, _, rest = line.rstrip('\n').partition(' ')
                if kind == 'ASK':
                    question = json.loads(rest)
                    if question['ask'] == 'writing':
                        dm.Dictation.objects.filter(pk=question['id']).update(state=dm.Dictation.WRITING)
                    run.stdin.write('{}\n')
                    run.stdin.flush()
                elif kind == 'RESULT':
                    result = json.loads(rest)
                elif kind == 'ERROR':
                    self.fail(f'the scenario {name} stopped: {rest}')
            run.wait(timeout=60)
        finally:
            watchdog.cancel()
            if run.poll() is None:
                run.kill()
                run.wait()
        self.assertIsNotNone(result, f'{name} answered nothing: {run.stderr.read()[-2000:] if run.stderr else ""}')
        self.assertEqual(result.pop('errors'), [], 'the page raised no error')
        return result

    def doctor(self):
        practice = self.make_practice()
        user, membership = ds.reviewer(practice, name_to_print=walk.NAME)
        return user, membership

    def signable(self, user, membership):
        """The walk's colonoscopy written by lane T's stage (replay), every open part answered by its own act through
        lane N's route (an entry left out, an identifier put back, a question by its first fixed answer or typed, a gap
        left out), and the lines he chose checked (replay: they agree): a note the page can sign."""
        fixed = replay_answers.FIXED['colonoscopy']
        template = library.load(*fixed.template)
        dictation = ds.dictation(membership, state=dm.Dictation.WRITING, template_id=fixed.template[0],
                                 template_version=fixed.template[1])
        dm.Dictation.objects.filter(pk=dictation.pk).update(template_sha256=template.sha256)
        text = replay_answers.confirmed_text('colonoscopy')
        dm.TranscriptVersion.objects.create(dictation=dictation, kind=dm.TranscriptVersion.DOCTOR, text=text,
                                            segments=replay_answers.segment_rows('colonoscopy'), sha256=ds.sha(text),
                                            created_by=user)
        job = dm.DictationJob.objects.create(dictation=dictation, kind=dm.DictationJob.WRITE_NOTE,
                                             state=dm.DictationJob.RUNNING, params={}, requested_by=user)
        self.assertEqual(stage.write_note(job, now=timezone.now()).state, dm.DictationJob.SUCCEEDED)
        dm.DictationJob.objects.filter(pk=job.pk).update(state=dm.DictationJob.SUCCEEDED)
        client = Client()
        client.force_login(user)
        for _ in range(40):
            review = compose.review_payload(dm.Dictation.objects.get(pk=dictation.pk))
            if not review['open_count']:
                break
            op = None
            for entry in review['not_in_note'] + review['used_and_set_aside']:
                if not entry['decision'] and entry['choices']:
                    put_back = entry['reason'] == 'identifier' and entry['offers']
                    op = {'op': 'decide', 'start': entry['start'], 'end': entry['end'],
                          'choice': 'put_back' if put_back else 'leave_out'}
                    if put_back:
                        op['sentence'] = entry['offers'][0]['sentence']
                    break
            if op is None:
                item = review['items'][0]
                choices = {choice['choice']: choice for choice in item['choices']}
                pick = next((choices[name] for name in ('not_done', 'not_applicable', 'leave_out', 'sedation_elsewhere')
                             if name in choices), None) or choices['typed']
                op = dict(pick['op'])
                if pick['text']:
                    op[pick['text']] = 'Synthetic answer typed by the doctor.'
            response = client.post(f'/api/dictations/{dictation.pk}/note', data=json.dumps({'draft': review['draft'], 'op': op}),
                                   content_type='application/json', HTTP_X_CPT_STUDIO_CLIENT=client_contract.VERSION)
            self.assertEqual(response.status_code, 200, response.content[:300])
        if compose.review_payload(dm.Dictation.objects.get(pk=dictation.pk)).get('line_check', {}).get('state') == 'needed':
            from tests import dictation_line_check as lc  # D609's support (absent before it: the run then fails first)
            self.assertEqual(lc.check_now(dictation, user), dm.DictationJob.SUCCEEDED)
        return dictation

    def test_sign3_1_a_note_opened_again_while_its_sign_answers_is_read_only_says_so_and_shows_the_signature(self):
        user, membership = self.doctor()
        dictation = self.signable(user, membership)
        review = compose.review_payload(dictation)
        self.assertEqual(review['open_count'], 0, review['open'])
        self.assertIn(review.get('line_check', {}).get('state', 'none'), ('none', 'done'))
        result = self.scenario('sign3', user, id=str(dictation.pk))
        reopened = result['reopened']
        self.assertTrue(reopened['buttons'] and all(disabled for action, disabled in reopened['buttons']
                                                    if action not in ('play-all',)), reopened['buttons'])
        self.assertEqual(reopened['deletes_sent'], 0)
        self.assertIn('noteError: This note is being signed. Wait for the signature to finish.', reopened['boxes'])
        self.assertTrue(result['signed'].startswith('Signed'), result)
        self.assertEqual(dm.Dictation.objects.get(pk=dictation.pk).state, dm.Dictation.SIGNED)

    def test_r3pg1_a_refused_discard_never_says_the_recording_reached_the_server_and_says_the_loss(self):
        user, membership = self.doctor()
        dictation = ds.dictation(membership)
        result = self.scenario('r3pg1', user, id=str(dictation.pk))
        self.assertEqual(result['segments_201'], 0, 'the take never reached the server')
        self.assertFalse([box for box in result['boxes'] if 'The recording reached the server. You can go on.' in box],
                         result['boxes'])
        self.assertTrue([box for box in result['boxes'] if 'since it last reached the server was not kept' in box],
                        result['boxes'])

    def test_r3pg2_a_loss_while_the_list_could_not_be_read_is_shown_on_the_screen(self):
        user, _membership = self.doctor()
        result = self.scenario('r3pg2', user)
        self.assertTrue([box for box in result['boxes'] if box.startswith('messageError:') and 'not kept' in box],
                        result)

    def test_r3pg3_a_loss_on_another_dictations_status_screen_is_still_said_after_it_moves_on(self):
        user, membership = self.doctor()
        other = ds.dictation(membership, state=dm.Dictation.TRANSCRIBING)
        result = self.scenario('r3pg3', user, other=str(other.pk))
        self.assertTrue([box for box in result['said'] if 'not kept' in box], result)
        self.assertEqual(result['words'], 'Writing the note')
        self.assertTrue([box for box in result['after'] if box.startswith('statusError:') and 'not kept' in box], result)

    def test_r3pg4_finish_waiting_for_a_pause_is_drawn_off_and_sends_one_finish(self):
        user, membership = self.doctor()
        dictation = ds.dictation(membership)
        result = self.scenario('r3pg4', user, id=str(dictation.pk))
        self.assertTrue(result['off_after_one'], 'Finish is drawn off while it waits for the pause')
        self.assertEqual(result['finishes'], 1, 'one Finish, not two')
        self.assertFalse(result['finish_after'], 'its failure gives Finish back')
