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
                    run.stdin.write(json.dumps(self.answer(question)) + '\n')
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

    def answer(self, question) -> dict:
        """What only the test can do, asked by the driver: move a dictation on; (repair 4) run the queued check of its lines
        on lane W's run_job (replay: every line agrees), age that check past the bound with no thread taking it up, read
        what the server holds."""
        from tests import dictation_line_check as lc
        from datetime import timedelta
        rows = dm.Dictation.objects.filter(pk=question.get('id'))
        if question['ask'] == 'writing':
            rows.update(state=dm.Dictation.WRITING)
        elif question['ask'] == 'run_check':
            return {'job': lc.run_queued(rows.get())}
        elif question['ask'] == 'age_check':  # past the bound, whatever it is (D622 raised it to 1,320 s)
            from dictation.note import linecheck
            dm.DictationJob.objects.filter(dictation_id=question['id'], kind=dm.DictationJob.CHECK_LINES,
                                           state=dm.DictationJob.QUEUED).update(
                created_at=timezone.now() - timedelta(seconds=linecheck.CHECK_WAIT_SECONDS + 60))
        elif question['ask'] == 'server':
            found = rows.first()
            return {'exists': found is not None, 'state': found.state if found else '',
                    'lines': (compose.review_payload(found) or {}).get('line_check', {}).get('state', '')
                    if found is not None and found.state == dm.Dictation.REVIEW else '',
                    'signatures': dm.NoteSignature.objects.filter(dictation_id=question.get('id')).count(),
                    'jobs': sorted(dm.DictationJob.objects.filter(dictation_id=question.get('id'), kind=dm.DictationJob.CHECK_LINES)
                                   .values_list('state', flat=True))}
        return {}

    def doctor(self):
        practice = self.make_practice()
        user, membership = ds.reviewer(practice, name_to_print=walk.NAME)
        return user, membership

    def signable(self, user, membership, *, checked=True):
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
        if checked and compose.review_payload(dm.Dictation.objects.get(pk=dictation.pk)).get('line_check', {}).get('state') == 'needed':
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

    # --- round 4 (laneINT2/REVIEW-REPAIR-4.md; D619 (3), (4), (5)): R4B-PG-1 to R4B-PG-4 in Chromium, failing first on
    # e68e17f1d (laneINT2/repair4/ff); the check of his lines run by the test on lane W's run_job, on replay
    def unchecked(self):
        user, membership = self.doctor()
        dictation = self.signable(user, membership, checked=False)
        review = compose.review_payload(dictation)
        self.assertEqual((review['open_count'], review['line_check']['state']), (0, 'needed'), review['open'])
        return user, dictation

    def test_r4bpg1_discard_pressed_after_sign_the_checks_end_opens_no_sign_box_and_his_click_discards(self):
        user, dictation = self.unchecked()
        result = self.scenario('r4pg1', user, id=str(dictation.pk))
        self.assertTrue(result['discard_box_open_at_the_end'], result)
        self.assertFalse(result['sign_box_open_at_the_end'], 'no Sign box over his Discard box')
        self.assertEqual(result['posts'], ['check-lines 200', 'discard 200'], 'his click aimed at Discard discards')
        self.assertFalse(dm.Dictation.objects.filter(pk=dictation.pk).exists())
        self.assertFalse(dm.NoteSignature.objects.filter(dictation_id=dictation.pk).exists())

    def test_r4bpg2_a_discard_refused_after_sign_cancels_that_press(self):
        user, dictation = self.unchecked()
        result = self.scenario('r4pg2', user, id=str(dictation.pk))
        self.assertIn('noteError: The lines you chose are being checked. You can discard it when this ends.', result['said'])
        self.assertFalse(result['sign_box_open_at_the_end'], 'his refused Discard came after his press: no Sign box')
        self.assertTrue(result['sign_box_after_his_press'], 'his own fresh press opens it')
        self.assertEqual(dm.Dictation.objects.get(pk=dictation.pk).state, dm.Dictation.REVIEW)
        self.assertFalse(dm.NoteSignature.objects.filter(dictation_id=dictation.pk).exists())

    def test_r4bpg3_a_start_answering_while_his_discard_is_out_never_carries_out_his_refused_discard(self):
        user, _membership = self.doctor()
        result = self.scenario('r4pg3', user)
        self.assertTrue(result['server_after']['exists'], result)
        self.assertEqual(result['discards_reaching_the_server'], 0, 'nothing discards it later')
        self.assertTrue([box for box in result['said'] if 'could not do this just now' in box], result['said'])

    def test_r4bpg4_a_check_nothing_takes_up_says_it_waits_keeps_discard_play_and_leaving_open_and_ends_at_its_bound(self):
        from studio import jobs as house_jobs
        from dictation import worker
        house_jobs.beat(name=worker.LOOP_BEAT, now=timezone.now() - timezone.timedelta(minutes=10))  # the loop is down
        user, dictation = self.unchecked()
        result = self.scenario('r4pg4', user, id=str(dictation.pk))
        self.assertEqual(result['waiting'], 'Waiting for the dictation service. It continues when it is back; nothing is lost. '
                                            'If they are not checked within 22 minutes, you confirm each line yourself.')
        self.assertTrue({'discard', 'play-all', 'list'} <= set(result['enabled']), result['enabled'])
        self.assertNotIn('sign', result['enabled'])
        self.assertEqual(result['after_the_bound']['lines'], 'done', result)
        self.assertTrue(result['after_the_bound']['items'] and all(
            item.startswith('This line could not be checked against your dictation.') for item in result['after_the_bound']['items']),
            result['after_the_bound'])
        self.assertEqual(result['discard'], 'discard 200')
        self.assertFalse(dm.Dictation.objects.filter(pk=dictation.pk).exists(), 'Discard, open throughout, discarded it')
