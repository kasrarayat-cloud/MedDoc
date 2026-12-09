"""Round 3's page findings in a real browser (laneINT2/REVIEW-REPAIR-3.md): SIGN3-1 and R3PG-1 to R3PG-4, each in Chromium
against the live application with every lane it reaches real - the page as served, lane A's routes, the real Sign -
driven by tests/frontend/dictation_page_browser.cjs; the trouble each needs (a store answering 503, a slow Sign or
store, a refused start) is made only at Playwright's route layer. Each test fails on 838421128 on its behaviour
assertion (laneINT2/repair3/ff3). The node tests of tests/frontend/dictation.test.cjs hold the same behaviours over the
page's own harness. Lane B's B1, step T8 (BUILD-PLAN 3.7): a table note drawn in Chromium as one table a table section
and signed by the page's own Sign, the digest that of the text it read back from its grid (N12). Lane B's B2, step A7
(BUILD-PLAN 2.2, 4.4; the lead's D777): a dictation waiting at "Choose the note type" listed so, its screen and his
choice; an Auto note's "Written as", its Sign box naming the type, and its Change. Synthetic data only; no AI or speech
call (every read and note replayed)."""
import json
import os
import subprocess
import threading
from pathlib import Path

from django.conf import settings
from django.test import Client, override_settings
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
        self.answer_open_parts(dictation, user)
        if checked and compose.review_payload(dm.Dictation.objects.get(pk=dictation.pk)).get('line_check', {}).get('state') == 'needed':
            from tests import dictation_line_check as lc  # D609's support (absent before it: the run then fails first)
            self.assertEqual(lc.check_now(dictation, user), dm.DictationJob.SUCCEEDED)
        return dictation

    def answer_open_parts(self, dictation, user):
        """Every open part of ``dictation``'s review answered by its own act through lane N's route (an entry left out,
        an identifier put back, a question by its first fixed answer or typed, a gap left out)."""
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
                                            'If they are not checked within 2 minutes, you confirm each line yourself.')
        self.assertTrue({'discard', 'play-all', 'list'} <= set(result['enabled']), result['enabled'])
        self.assertNotIn('sign', result['enabled'])
        self.assertEqual(result['after_the_bound']['lines'], 'done', result)
        self.assertTrue(result['after_the_bound']['items'] and all(
            item.startswith('This line could not be checked against your dictation.') for item in result['after_the_bound']['items']),
            result['after_the_bound'])
        self.assertEqual(result['discard'], 'discard 200')
        self.assertFalse(dm.Dictation.objects.filter(pk=dictation.pk).exists(), 'Discard, open throughout, discarded it')

    # --- round 5 (laneINT2/REVIEW-REPAIR-5.md; D627): R5-SIGN-1 in Chromium - the page's own idle timer opens the warning
    # over the box his own press opened; the warning closes by his double click, by itself on his key's activity ping, or
    # by itself on another tab's deadline; his click lands where that box drew its own button. Each test shortens the
    # session's idle settings only (the warning after 65 s, so that a ping moves the deadline as it does at 13 minutes:
    # the page pings at most once a minute, and the server writes a session's activity at most once a minute);
    # failing first on 1f463b05 (laneINT2/repair5/ff)
    COVERED = 'noteError: The sign-out warning cancelled your {}, so nothing was {}. Press {} again.'

    def covered_checks(self, result, act):
        # the harm first (what 1f463b05 does), then the rule's two halves: the box closed under the warning, and said
        self.assertFalse([post for post in result['posts'] if post.startswith(('sign ', 'discard '))], result)
        self.assertTrue(result['server']['exists'], 'nothing discarded through the warning')
        self.assertEqual(result['server']['signatures'], 0, 'nothing signed through the warning')
        self.assertFalse(result['box_under_the_warning'], 'the warning closed the box under it as it opened')
        self.assertIn(self.COVERED.format(*(('Sign', 'signed', 'Sign') if act == 'sign' else ('Discard', 'discarded', 'Discard'))),
                      result['said'])

    @override_settings(SESSION_IDLE_MEMBER_SECONDS=200, SESSION_IDLE_WARNING_SECONDS=135)
    def test_r5sign1_a_double_click_aimed_at_the_warning_signs_nothing_and_his_fresh_press_signs(self):
        user, membership = self.doctor()
        dictation = self.signable(user, membership)
        result = self.scenario('r5sign_dbl', user, id=str(dictation.pk))
        self.covered_checks(result, 'sign')
        self.assertTrue(result['box_after_his_press'], result)  # his fresh press opens the Sign box
        self.assertEqual(result['at_the_end']['signatures'], 1, result)  # and its own Sign signs

    @override_settings(SESSION_IDLE_MEMBER_SECONDS=200, SESSION_IDLE_WARNING_SECONDS=135)
    def test_r5sign1_the_warning_closing_by_itself_on_his_key_leaves_his_click_signing_nothing(self):
        user, membership = self.doctor()
        dictation = self.signable(user, membership)
        result = self.scenario('r5sign_key', user, id=str(dictation.pk))
        self.assertTrue(result['closed_by_itself'], result)
        self.covered_checks(result, 'sign')

    @override_settings(SESSION_IDLE_MEMBER_SECONDS=200, SESSION_IDLE_WARNING_SECONDS=135)
    def test_r5sign1_the_warning_closing_by_itself_on_another_tabs_deadline_leaves_his_click_discarding_nothing(self):
        user, membership = self.doctor()
        dictation = self.signable(user, membership)
        result = self.scenario('r5sign_tab', user, id=str(dictation.pk))
        self.assertTrue(result['closed_by_itself'], result)
        self.covered_checks(result, 'discard')
        self.assertEqual(dm.Dictation.objects.get(pk=dictation.pk).state, dm.Dictation.REVIEW)

    def test_r5pg5_a_refused_discard_gives_back_what_he_typed_in_an_open_edit_box(self):
        """P5-PG-5 of round 5 (D627): the Discard empties every box before it is sent; refused (503), what he typed goes
        back into its box. Failing first on 1f463b05 (laneINT2/repair5/ff)."""
        user, membership = self.doctor()
        dictation = self.signable(user, membership)
        result = self.scenario('r5pg5', user, id=str(dictation.pk))
        self.assertIn('noteError: The server could not do this just now. Try again in a moment.', result['said'])
        self.assertEqual(result['box'], result['typed'], 'what he typed is back in the box')
        self.assertTrue(dm.Dictation.objects.filter(pk=dictation.pk).exists())

    # --- D644 (the D640 re-check): D640R-1 in Chromium - two notes on Orthopedic Surgery's arthroscopy type reach review
    # by lane T's real stage (a misfit naming Colonoscopy, and an empty note - since D700 after the stage's one write
    # again, answered empty too; the writer a stand-in answering each), the
    # operator removes the specialty, and a fresh page load offers Write it again in the note's own type on both - the
    # misfit's answered 200 - and never another type of the removed specialty. Failing first on 25a489eb
    # (laneINT2/d640/ff2): no own-type button was drawn.
    def test_d640r1_the_review_screen_offers_write_it_again_in_the_notes_own_type_after_its_specialty_is_removed(self):
        import json
        from unittest import mock
        from dictation import worker
        from dictation.note import request as note_request
        from studio import models as house_models
        from studio import specialty
        from studio.fable import client as fable_client
        from tests.test_dictation_api import doctor_client, machine_transcript, start_body
        own, ortho = 'ortho.arthroscopy', 'orthopedic-surgery'
        user, membership = self.doctor()

        def workspace():
            return house_models.Workspace.objects.select_related('category').get(pk=membership.workspace_id)
        self.assertEqual(specialty.change(workspace(), specialty.ADD, ortho), [ortho])
        client = doctor_client(user)

        class Answers:
            """The note writer, a stand-in (replay mode; nothing leaves the process): one fixed synthetic answer."""
            mode, endpoint = 'replay', ''

            def __init__(self, answer):
                self.answer, self.sends = answer, 0

            def send(self, request):
                self.sends += 1
                return fable_client.message_outcome({
                    'id': 'msg_synthetic_d644', 'type': 'message', 'role': 'assistant', 'model': 'claude-fable-5-2',
                    'content': [{'type': 'text', 'text': json.dumps(self.answer)}], 'stop_reason': 'end_turn',
                    'usage': {'input_tokens': 1, 'output_tokens': 1}}, sent=False)

        def in_review(misfit):
            made = client.post('/api/dictations', json.dumps(start_body(template_id=own, template_version=2)),
                               content_type='application/json')
            self.assertEqual(made.status_code, 201, made.content[:300])
            dictation = dm.Dictation.objects.get(pk=made.json()['id'])
            words = 'In the right knee the medial meniscus tear was trimmed.'
            machine = machine_transcript(dictation, words)
            confirmed = client.post(f'/api/dictations/{dictation.pk}/transcript',
                                    json.dumps({'text': words, 'machine_sha256': machine.sha256}), content_type='application/json')
            self.assertEqual(confirmed.status_code, 201, confirmed.content[:300])
            segment = dm.TranscriptVersion.objects.filter(dictation=dictation, kind=dm.TranscriptVersion.DOCTOR).latest('id').segments[0]
            answer = ({'template_fit': {'fits': False, 'better_template': 'gi.colonoscopy', 'why': 'synthetic'},
                       'sections': [{'section': 'procedure', 'items': [{'sentences': [
                           {'text': segment['text'], 'sources': [{'segment': segment['label'], 'words': segment['text']}]}]}]}],
                       'facts': [], 'set_aside': []} if misfit else
                      {'template_fit': {'fits': True, 'better_template': '', 'why': 'synthetic'}, 'sections': [], 'facts': [],
                       'set_aside': []})
            writer = Answers(answer)
            with mock.patch.object(note_request, 'writer', return_value=writer):
                job = worker.claim_next()
                self.assertEqual(job.dictation_id, dictation.pk)
                worker.run_job(job)
                if not misfit:  # D700: the empty answer's one write again, claimed and run as any write_note job
                    again = worker.claim_next()
                    self.assertEqual(again.dictation_id, dictation.pk)
                    worker.run_job(again)
            dictation.refresh_from_db()
            self.assertEqual((writer.sends, dictation.state), (1 if misfit else 2, dm.Dictation.REVIEW),
                             dictation.failure_kind)
            return dictation
        misfit, empty = in_review(True), in_review(False)
        self.assertEqual(specialty.change(workspace(), specialty.REMOVE, ortho), [])
        result = self.scenario('d640r1', user, ids=[str(misfit.pk), str(empty.pk)], own=own)
        for note in result['notes']:
            with self.subTest(note=note['id']):
                self.assertIn([own, 'Write it again as Knee or shoulder arthroscopy'], note['buttons'], note['buttons'])
                self.assertFalse([pair for pair in note['buttons'] if pair[0].startswith('ortho.') and pair[0] != own],
                                 'never another type of the removed specialty')
        self.assertEqual(result['clicked'], 'write-again 200', result)

    # --- lane B's B1, step T8 (BUILD-PLAN 3.7; BP-11; N12): a table note drawn and signed in Chromium -----------------
    def table_signable(self, raw=None):
        """(user, dictation): a vein practice's doctor's table note in vein.duplex@3 - the table template lane T offers
        the vein practice (lane B's T9: nothing of the library patched) - written by lane T's stage from the made-up
        replayed answer (``raw``, by default tests/dictation_table_support.py's table_answer, whose tables are
        vein.duplex@3's), every open part answered through lane N's route and its rows checked (replay: they agree): a
        table note the page can sign."""
        from dictation.note import request as note_request
        from tests import dictation_line_check as lc
        from tests import dictation_table_support as tables
        self.assertIn(('vein.duplex', 3), library.offered(tables.CATEGORY))
        template = library.load('vein.duplex', 3)
        user, membership = ds.reviewer(ds.practice(slug=tables.CATEGORY), name_to_print=walk.NAME)
        dictation = ds.dictation(membership, state=dm.Dictation.WRITING, template_id=template.id,
                                 template_version=template.version)
        dm.Dictation.objects.filter(pk=dictation.pk).update(template_sha256=template.sha256)
        dictation.refresh_from_db()
        text = ' '.join(tables.TABLE_SEGMENTS)
        transcript = dm.TranscriptVersion.objects.create(
            dictation=dictation, kind=dm.TranscriptVersion.DOCTOR, text=text, sha256=ds.sha(text), created_by=user,
            segments=[{'label': f'S{index}', 'text': each} for index, each in enumerate(tables.TABLE_SEGMENTS, 1)])
        request = note_request.for_draft(dictation, transcript, template)
        message = {'id': 'msg_synthetic_replay_table', 'type': 'message', 'role': 'assistant',
                   'model': note_request.NOTE_MODEL,
                   'content': [{'type': 'text', 'text': json.dumps(raw or tables.table_answer(), separators=(',', ':'))}],
                   'stop_reason': 'end_turn', 'stop_sequence': None, 'usage': {'input_tokens': 0, 'output_tokens': 0}}
        (Path(settings.NOTE_REPLAY_DIR) / f'{request.sha256}.json').write_text(json.dumps(message), encoding='utf-8')
        job = dm.DictationJob.objects.create(dictation=dictation, kind=dm.DictationJob.WRITE_NOTE,
                                             state=dm.DictationJob.RUNNING, params={}, requested_by=user)
        self.assertEqual(stage.write_note(job, now=timezone.now()).state, dm.DictationJob.SUCCEEDED)
        dm.DictationJob.objects.filter(pk=job.pk).update(state=dm.DictationJob.SUCCEEDED)
        self.answer_open_parts(dictation, user)
        self.assertEqual(lc.check_now(dictation, user), dm.DictationJob.SUCCEEDED)
        return user, dm.Dictation.objects.get(pk=dictation.pk)

    # --- lane B's B2, step A7 (BUILD-PLAN 2.2, 4.1, 4.4; the lead's D777): Auto in Chromium ---------------------------
    def auto_read(self, user, membership, answers):
        """An Auto dictation of the colonoscopy's confirmed words (no type stored; one pick_type job queued, as lane A's
        Confirm queues it), its reads answered by ``answers`` - (first, second) per read, quoting his first words -
        replayed, and run on lane W's loop as the reads run: what dictation.note.pick's ends leave."""
        from dictation import worker
        dictation = ds.dictation(membership, state=dm.Dictation.WRITING, template_id='', template_version=0)
        dm.Dictation.objects.filter(pk=dictation.pk).update(template_sha256='', choose_mode=dm.Dictation.AUTO)
        text = replay_answers.confirmed_text('colonoscopy')
        dm.TranscriptVersion.objects.create(dictation=dictation, kind=dm.TranscriptVersion.DOCTOR, text=text,
                                            segments=replay_answers.segment_rows('colonoscopy'), sha256=ds.sha(text),
                                            created_by=user)
        dm.DictationJob.objects.create(dictation=dictation, kind=dm.DictationJob.PICK_TYPE, requested_by=user)
        for read, (first, second) in enumerate(answers, 1):
            walk.pick_answer(Path(settings.NOTE_REPLAY_DIR), dictation, read, first, second,
                             quote='Procedure was a colonoscopy')
            job = worker.claim_next()
            self.assertEqual((job.dictation_id, job.kind), (dictation.pk, dm.DictationJob.PICK_TYPE))
            self.assertEqual(worker.run_job(job), dm.DictationJob.SUCCEEDED)
        return dm.Dictation.objects.get(pk=dictation.pk)

    def test_a7_chromium_lists_and_takes_his_choice_of_the_type_and_names_and_changes_an_auto_notes_type(self):
        """A dictation waiting at "Choose the note type" (read 1 named two types) is listed under that label; its screen
        draws one fixed sentence, the two named types by their picker titles, Another type (the rest of his list) and
        Discard; his choice is lane A's choose-type and the note is written in it. An Auto note (two reads agreed on the
        colonoscopy, written by lane T's stage, every part answered, its lines checked) says "Written as Colonoscopy
        (printed as Colonoscopy Report) - Change" - the picker title he knows, then the printed title (B2's repair WT-2,
        D795); its Sign box names the type so; Change lists his other types, each Write it again, and writes it again in
        the one he picks (lane N's write-again, its audit counting the Change of Auto's pick)."""
        from dictation import worker
        from studio import models as house_models
        from tests import dictation_line_check as lc
        user, membership = self.doctor()
        waiting = self.auto_read(user, membership, [('gi.colonoscopy', 'gi.egd')])
        self.assertEqual((waiting.state, waiting.template_id), (dm.Dictation.CHOOSING, ''))
        note = self.auto_read(user, membership, [('gi.colonoscopy', ''), ('gi.colonoscopy', '')])
        job = worker.claim_next()
        self.assertEqual((job.dictation_id, job.kind), (note.pk, dm.DictationJob.WRITE_NOTE))
        self.assertEqual(worker.run_job(job), dm.DictationJob.SUCCEEDED)
        self.answer_open_parts(note, user)
        self.assertEqual(lc.check_now(note, user), dm.DictationJob.SUCCEEDED)
        review = compose.review_payload(dm.Dictation.objects.get(pk=note.pk))
        self.assertEqual((review['open_count'], review['note_type']['chosen_by']), (0, 'auto'), review['open'])
        result = self.scenario('auto', user, waiting=str(waiting.pk), note=str(note.pk), chosen='gi.egd')
        # the list: the waiting dictation under its label, named as a dictation with no type yet
        self.assertIn(['Dictation', 'Choose the note type'], [row[1:2] + row[3:4] for row in result['rows']
                                                              if row[0] == str(waiting.pk)])
        # its screen, and his choice
        choose = result['choose']
        self.assertEqual((choose['title'], choose['sentence']), (
            'Choose the note type',
            'The note type could not be chosen for certain from what you said. Choose the type to write the note in.'))
        self.assertEqual(choose['buttons'], [
            ['choose-type', 'gi.colonoscopy', 'Colonoscopy'], ['choose-type', 'gi.egd', 'Upper endoscopy'],
            ['other-types', None, 'Another type'], ['list', None, 'Your dictations'], ['discard', None, 'Discard']])
        from dictation import access
        offered = [record.id for record in library.enabled_templates(access.specialties(membership.workspace))]
        named = ['gi.colonoscopy', 'gi.egd']
        self.assertEqual([button[1] for button in choose['all'] if button[0] == 'choose-type'],
                         named + [each for each in offered if each not in named])
        self.assertEqual((choose['answer'], choose['after']), ('choose-type 200', 'Writing the note'))
        waiting.refresh_from_db()
        egd = library.load('gi.egd', 2)
        self.assertEqual((waiting.state, waiting.template_id, waiting.template_version, waiting.template_sha256),
                         (dm.Dictation.WRITING, 'gi.egd', 2, egd.sha256))
        self.assertEqual(list(dm.DictationJob.objects.filter(dictation=waiting, kind=dm.DictationJob.WRITE_NOTE)
                              .values_list('state', 'params')),
                         [(dm.DictationJob.QUEUED, {'template_id': 'gi.egd', 'template_version': 2})])
        # the Auto note: its banner, its Sign box, its Change
        self.assertEqual(result['note']['banner'], 'Written as Colonoscopy (printed as Colonoscopy Report) - Change')
        self.assertTrue(result['note']['sign_box'].startswith(
            'Sign this note, written as Colonoscopy (printed as Colonoscopy Report), for ZZPATIENTZZ'),
            result['note']['sign_box'])
        self.assertEqual(result['note']['again'], 'Writing it again is a new note: your changes to this one are lost.')
        self.assertEqual(result['note']['change'][0], ['change-type', None, 'Change'])
        self.assertEqual(result['note']['change'][-1], ['cancel-change', None, 'Cancel'])
        self.assertEqual([button[1] for button in result['note']['change'][1:-1]],
                         [each for each in offered if each != 'gi.colonoscopy'], 'his other types')
        self.assertTrue(all(button[2].startswith('Write it again as ') for button in result['note']['change'][1:-1]))
        self.assertEqual(result['note']['changed'], 'write-again 200')
        note.refresh_from_db()
        self.assertEqual((note.state, note.template_id), (dm.Dictation.WRITING, 'gi.egd'))
        event = house_models.AuditEvent.objects.get(event='dictation.write_again', data__dictation=str(note.pk))
        self.assertEqual((event.data['auto'], event.data['same_template']), (True, False), 'a Change of Auto\'s pick')
        self.assertFalse(dm.NoteSignature.objects.filter(dictation__in=(waiting, note)).exists())

    def test_t8_chromium_draws_a_table_note_as_its_grid_and_signs_exactly_what_it_drew(self):
        user, dictation = self.table_signable()
        review = compose.review_payload(dictation)
        self.assertEqual((review['open_count'], review['line_check']['state']), (0, 'done'), review['open'])
        result = self.scenario('table', user, id=str(dictation.pk))
        # each table section's row lines drawn as one table: its column headers, then its rows' cells, in column order
        self.assertEqual(result['tables'], walk.sign_path.SignPathTests.tables_of(review))
        self.assertEqual(result['tables'], [
            {'titles': ['Vein and segment', 'Diameter', 'Reflux'],
             'rows': [['Great saphenous vein at the junction', 'six millimeters', 'with reflux of two seconds.'],
                      ['Mid thigh', 'five millimeters', 'no reflux.']]},
            {'titles': ['Perforator and site', 'Diameter', 'Reflux'],
             'rows': [['Perforator at the mid calf', 'three millimeters', 'with reflux.']]}])
        rows = [line['text'] for line in review['lines'] if line['kind'] == 'row']
        self.assertFalse(set(rows) & set(result['pieces']), 'no row line is drawn as one string')
        # N12: its Sign carries the digest of the text it read back from that drawing, which is the server's text
        self.assertEqual(json.loads(result['body']), {'shown_sha256': review['shown_sha256']})
        self.assertTrue(result['signed'].startswith('Signed'), result)
        signature = dm.NoteSignature.objects.get(dictation=dictation)
        self.assertEqual(signature.shown_sha256, review['shown_sha256'])
        for line in rows:
            self.assertIn(f'\n{line}\n', signature.text)

    def test_d792_chromium_types_a_value_into_an_empty_cell_by_keyboard_and_signs_exactly_it(self):
        """D792 (B1's second repair, in place of the first repair's Move box and places; ACTS-4 to ACTS-7 had no Chromium
        test): the writer left row 2's Diameter out (its dictated words left out of the note); the page's Type it in that
        empty cell, pressed by keyboard - its box drawn in the cell, taking the focus - the value typed and saved; the
        row then reads it, Sign checks the row as it now reads, and the signature is exactly the drawn note."""
        from tests import dictation_table_support as tables
        raw = tables.table_answer()
        second = raw['tables']['superficial']['rows'][1]
        second['cells'] = [each for each in second['cells'] if each['column'] != 'diameter']
        user, dictation = self.table_signable(raw)
        review = compose.review_payload(dictation)
        self.assertEqual((review['open_count'], review['line_check']['state']), (0, 'done'), review['open'])
        row_2 = [line for line in review['lines'] if line['kind'] == 'row'][1]
        self.assertEqual([each['text'] for each in row_2['cells']], ['Mid thigh', '', 'no reflux.'])
        result = self.scenario('typeit', user, id=str(dictation.pk), item=row_2['item'], column='diameter',
                               value='five millimeters')
        self.assertEqual((result['focus'], result['label'], result['in_cell'], result['status']),
                         ('lineEdit', 'Type this cell', True, 200), result)
        self.assertEqual(result['tables'][0]['rows'][1], ['Mid thigh', 'five millimeters', 'no reflux.'])
        signature = dm.NoteSignature.objects.get(dictation=dictation)
        self.assertEqual(json.loads(result['body']), {'shown_sha256': signature.shown_sha256})
        self.assertIn('\nVein and segment: Mid thigh; Diameter: five millimeters; Reflux: no reflux.\n', signature.text)
        self.assertTrue(result['signed'].startswith('Signed'), result)

    def test_d796_chromium_adds_a_row_by_keyboard_at_its_tables_end_and_signs_exactly_it(self):
        """D796 (1), the lead's "Add a row": the writer gave the perforator table no row (its dictated words left out of
        the note); the page's Add a row, pressed by keyboard - its box drawn in the button's place, taking the focus -
        his words typed column by column and saved; the row prints as its table's row, Sign checks the rows as they now
        read, and the signature is exactly the drawn note, his row in it."""
        from tests import dictation_table_support as tables
        raw = tables.table_answer()
        raw['tables']['perforators']['rows'] = []
        user, dictation = self.table_signable(raw)
        review = compose.review_payload(dictation)
        self.assertEqual((review['open_count'], review['line_check']['state']), (0, 'done'), review['open'])
        self.assertEqual([line for line in review['lines'] if line['kind'] == 'row' and line['section'] == 'perforators'],
                         [], 'no perforator row: the table prints none')
        result = self.scenario('addrow', user, id=str(dictation.pk), section='perforators',
                               values=['Perforator at the mid calf', 'three millimeters', 'with reflux.'])
        self.assertEqual((result['focus'], result['labels'], result['status']),
                         ('rowCell0', ['Perforator and site', 'Diameter', 'Reflux'], 200), result)
        self.assertEqual(result['tables'][-1], {'titles': ['Perforator and site', 'Diameter', 'Reflux'],
                                                'rows': [['Perforator at the mid calf', 'three millimeters', 'with reflux.']]})
        added = [op for op in dm.NoteEdit.objects.filter(draft__dictation=dictation).values_list('op', flat=True)
                 if op.get('op') == 'add_row']
        self.assertEqual(added, [{'op': 'add_row', 'section': 'perforators', 'cells': [
            {'column': 'perforator', 'text': 'Perforator at the mid calf'}, {'column': 'diameter', 'text': 'three millimeters'},
            {'column': 'reflux', 'text': 'with reflux.'}]}], "his one act: lane N's add_row")
        signature = dm.NoteSignature.objects.get(dictation=dictation)
        self.assertEqual(json.loads(result['body']), {'shown_sha256': signature.shown_sha256})
        self.assertIn('\nPerforator and site: Perforator at the mid calf; Diameter: three millimeters; Reflux: with reflux.\n',
                      signature.text)
        self.assertTrue(result['signed'].startswith('Signed'), result)
