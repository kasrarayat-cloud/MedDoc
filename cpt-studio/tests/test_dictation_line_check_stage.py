"""D609's check of the chosen fixed lines (dictation.note.linecheck), its route and lane N's reading of it
(laneINT2/REVIEW-REPAIR-3.md): the request (exactly the writer's keys; the lines, the dictation and the note's body;
nothing typed, named or of the template's questions), the note writer's discipline (count first, the worst case reserved
under the ceiling, sent once, settled once, priced), a check that cannot be made or read leaving each line for the
doctor to confirm (never blocking a signature), the route's states and refusals, Sign's two refusals, Keep and Remove.

The live path runs the real anthropic SDK over an in-memory transport (a closed local base URL, a synthetic key, the
credentials loader replaced: nothing leaves the process); the rest replays. Synthetic data only; no AI call."""
import json
import tempfile
from datetime import timedelta
from unittest import mock

import anthropic
import httpx2
from django.test import override_settings
from django.utils import timezone

from dictation import models as dm
from dictation import worker
from dictation.note import checks, linecheck
from dictation.note import request as note_request
from studio.fable import client as fable_client
from studio.models import AuditEvent
from tests import dictation_line_check as lc
from tests import dictation_note_support as ns
from tests import dictation_table_support as tables
from tests.test_dictation_note_request import SYNTHETIC_CREDENTIALS

NoteRouteCase = ns.make_route_case()
SEDATION_TEXTS = ns.CLEAN_TEXTS[:2] + ['Sedation is documented in the upper endoscopy note.'] + ns.CLEAN_TEXTS[3:]
SEDATION_LINE = 'Moderate sedation: documented in the upper endoscopy note of this session.'


def sedation_answer():
    """The clean colonoscopy answer with its sedation time not dictated: V1-D-26's line is the doctor's to choose."""
    clean = ns.clean_answer()
    facts = [ns.fact('sedation_time', 'not_dictated') if fact['fact'] == 'sedation_time' else fact
             for fact in clean['facts']]
    return ns.clean_answer(facts=facts)


class LineCheckCase(NoteRouteCase):
    def setUp(self):
        super().setUp()
        replay = tempfile.TemporaryDirectory()
        self.addCleanup(replay.cleanup)
        settings_override = override_settings(NOTE_MODE='replay', NOTE_REPLAY_DIR=replay.name)
        settings_override.enable()
        self.addCleanup(settings_override.disable)

    def chosen(self):
        """A dictation in review whose one fixed line, V1-D-26's, the doctor chose by its button."""
        dictation, _draft = ns.review_dictation(self.membership, sedation_answer(), SEDATION_TEXTS)
        self.act(dictation, {'op': 'fact', 'fact': 'sedation_time', 'item': '', 'answer': 'sedation_elsewhere'})
        return dictation

    def asked(self, dictation, status=200):
        payload = self.payload(dictation)
        response = self.post(dictation, 'check-lines', {'draft': payload['draft']})
        self.assertEqual(response.status_code, status, response.content)
        return response

    def line_items(self, dictation):
        return [item for item in self.payload(dictation)['items'] if item['kind'] == 'line']


class RequestTests(LineCheckCase):
    def test_the_request_holds_the_lines_the_dictation_and_the_note_body_and_nothing_typed_named_or_asked(self):
        dictation = self.chosen()
        request, lines, rows, context = lc.request_now(dictation)
        self.assertEqual(rows, [], 'a note without a table asks about no row')
        params = request.params
        self.assertEqual(set(params), set(note_request.REQUEST_KEYS))
        self.assertEqual(note_request.forbidden_keys_in(params), [])
        self.assertEqual((params['model'], params['max_tokens']), (note_request.NOTE_MODEL, linecheck.CHECK_MAX_TOKENS))
        self.assertEqual(params['output_config']['effort'], linecheck.CHECK_EFFORT)
        self.assertEqual(params['output_config']['format']['schema']['properties']['lines']['items']['properties']['id'],
                         {'type': 'string', 'enum': ['L1']})
        self.assertEqual([{key: value for key, value in line.items() if key != 'anchor'} for line in lines],
                         [{'id': 'fact:sedation_time:', 'text': SEDATION_LINE}])
        self.assertRegex(lines[0]['anchor'], r'^[0-9a-f]{32}$', 'where the line stands, never sent')
        self.assertNotIn(lines[0]['anchor'], json.dumps(params))
        self.assertEqual(context, self.payload_context(dictation))
        content = params['messages'][0]['content']
        self.assertEqual([part['type'] for part in content], ['text', 'document', 'document', 'text'])
        self.assertEqual(content[0]['text'], f'{linecheck.LINES_TITLE}\nL1 | {SEDATION_LINE}')
        self.assertEqual(content[1]['title'], 'Dictation')
        self.assertEqual(content[1]['source']['data'],
                         '\n'.join(f'S{at} | {text}' for at, text in enumerate(SEDATION_TEXTS, 1)))
        self.assertEqual(content[2]['title'], 'Note')
        note = content[2]['source']['data']
        self.assertIn(f'[L1] {SEDATION_LINE}', note.split('\n'))
        self.assertIn('Colonoscopy with cold snare polypectomy.', note)
        self.assertEqual(content[3]['text'], linecheck.INSTRUCTION)
        sent = json.dumps(params)
        for never in ('ZZPATIENTZZ', '1970', ns.NAME, self.workspace.name, 'Sedation time', 'When did sedation'):
            with self.subTest(never=never):
                self.assertNotIn(never, sent)

    def payload_context(self, dictation):
        from dictation.note import compose
        return compose.load(dictation).evaluation.line_context


class ReplayedCheckTests(LineCheckCase):
    def test_the_route_queues_one_check_and_the_loop_appends_its_verdicts_once_written_by_nobody(self):
        dictation = self.chosen()
        self.assertEqual(self.payload(dictation)['line_check'], {'state': 'needed', 'lines': 1, 'checked': 0})
        self.assertEqual(self.refusal(self.post(dictation, 'sign', {'shown_sha256': self.payload(dictation)['shown_sha256']})),
                         'check_lines')
        answer = self.asked(dictation).json()
        job = dm.DictationJob.objects.get(kind=dm.DictationJob.CHECK_LINES)
        self.assertEqual((answer['state'], answer['job'], job.params), ('checking', job.pk,
                                                                          {'draft': self.payload(dictation)['draft']}))
        self.assertEqual(self.asked(dictation).json()['state'], 'checking', 'asked again: the same check, no other')
        self.assertEqual(dm.DictationJob.objects.filter(kind=dm.DictationJob.CHECK_LINES).count(), 1)
        self.assertEqual(self.payload(dictation)['line_check']['state'], 'checking')
        self.assertEqual(self.refusal(self.post(dictation, 'sign', {'shown_sha256': self.payload(dictation)['shown_sha256']})),
                         'checking')
        self.assertEqual(self.refusal(self.post(dictation, 'write-again', {'template': 'gi.colonoscopy'})), 'checking')
        request, _ = lc.store_answer(dictation, {SEDATION_LINE: 'Sedation is documented in the upper endoscopy note'})
        self.assertEqual(lc.run_queued(dictation, store=False), dm.DictationJob.SUCCEEDED)
        edit = dm.NoteEdit.objects.get(op__op=checks.LINE_CHECK)
        self.assertIsNone(edit.created_by_id)
        self.assertEqual([{key: value for key, value in line.items() if key != 'anchor'} for line in edit.op['lines']],
                         [{'id': 'fact:sedation_time:', 'text': SEDATION_LINE, 'verdict': 'contradicted',
                           'source': 'dictation', 'quote': 'Sedation is documented in the upper endoscopy note'}])
        run = dm.DictationRun.objects.get(purpose=dm.DictationRun.CHECK_LINES)
        self.assertEqual((run.account, run.adapter_version, run.request_sha256, run.request_body, run.sent),
                         (dm.DictationRun.ANTHROPIC, linecheck.REQUEST_VERSION, request.sha256, request.params, False))
        self.assertEqual(edit.op['run'], str(run.pk))
        self.assertEqual(sorted(AuditEvent.objects.filter(event__startswith='dictation.lines')
                                .values_list('event', flat=True)),
                         sorted(['dictation.lines_check_requested', 'dictation.lines_sending', 'dictation.lines_finished',
                                 'dictation.lines_checked']))
        checked = AuditEvent.objects.get(event='dictation.lines_checked').data
        self.assertEqual((checked['lines'], checked['contradicted'], checked['unchecked']), (1, 1, 0))
        self.assertNotIn('upper endoscopy', json.dumps(list(AuditEvent.objects.values_list('data', flat=True))))
        payload = self.payload(dictation)
        self.assertEqual((payload['line_check']['state'], payload['open_count']), ('done', 1))
        [item] = self.line_items(dictation)
        self.assertEqual(item['label'], "You dictated: 'Sedation is documented in the upper endoscopy note'. This line "
                                        f"says: '{SEDATION_LINE}'.")
        self.assertEqual(self.asked(dictation).json(), {'dictation': str(dictation.pk), 'draft': payload['draft'],
                                                        'state': 'done', 'job': None})
        self.assertEqual(dm.Dictation.objects.get(pk=dictation.pk).state, dm.Dictation.REVIEW)

    def test_keep_resolves_only_its_own_finding_and_remove_takes_the_answer_back(self):
        dictation = self.chosen()
        self.asked(dictation)
        lc.run_queued(dictation, {SEDATION_LINE: 'Sedation is documented'})
        [item] = self.line_items(dictation)
        keep = next(choice['op'] for choice in item['choices'] if choice['choice'] == 'line_keep')
        self.assertEqual(self.refusal(self.post(dictation, 'note', {'draft': self.payload(dictation)['draft'],
                                                                     'op': dict(keep, text='Another line.')})), 'choice')
        self.assertEqual(self.refusal(self.post(dictation, 'note', {'draft': self.payload(dictation)['draft'],
                                                                     'op': {'op': 'line_check', 'state': 'checked',
                                                                            'context': '', 'lines': []}})), 'shape')
        self.act(dictation, {'op': 'line_remove', 'line': 'fact:sedation_time:'})
        payload = self.payload(dictation)
        self.assertNotIn(SEDATION_LINE, payload['shown_text'])
        self.assertEqual(payload['line_check']['state'], 'none')
        self.assertTrue(any(item['kind'] == 'flag' and item['id'] == 'fact:sedation_time:' for item in payload['items']))
        self.assertEqual(self.refusal(self.post(dictation, 'note', {'draft': payload['draft'], 'op': keep})), 'missing')
        # chosen again: the same line, already checked against this note - its finding is asked again, no new check
        self.act(dictation, {'op': 'fact', 'fact': 'sedation_time', 'item': '', 'answer': 'sedation_elsewhere'})
        self.assertEqual(self.payload(dictation)['line_check']['state'], 'done')
        [again] = self.line_items(dictation)
        self.act(dictation, next(choice['op'] for choice in again['choices'] if choice['choice'] == 'line_keep'))
        payload = self.payload(dictation)
        self.assertEqual((payload['open_count'], payload['line_check']['state']), (0, 'done'))
        self.assertEqual(self.post(dictation, 'sign', {'shown_sha256': payload['shown_sha256']}).status_code, 200)
        self.assertIn(f'\n{SEDATION_LINE}\n', dm.NoteSignature.objects.get(dictation=dictation).text)

    def test_an_edit_of_the_note_asks_for_the_check_again_and_a_typed_field_does_not(self):
        dictation = self.chosen()
        self.asked(dictation)
        lc.run_queued(dictation)
        self.assertEqual((self.payload(dictation)['line_check']['state'], self.payload(dictation)['open_count']),
                         ('done', 0))
        self.act(dictation, {'op': 'field', 'field': 'place_of_service', 'value': 'Synthetic Other Center'})
        self.assertEqual(self.payload(dictation)['line_check']['state'], 'done')
        sentence = next(line for line in self.payload(dictation)['lines'] if line['kind'] == 'sentence')
        self.act(dictation, {'op': 'edit', 'sentence': sentence['sentences'][0]['id'], 'text': 'A colonoscopy was done.'})
        self.assertEqual(self.payload(dictation)['line_check']['state'], 'needed')

    def test_no_fixed_line_nothing_to_check_and_sign_is_not_held_for_one(self):
        dictation, _draft = ns.review_dictation(self.membership, ns.clean_answer(), ns.CLEAN_TEXTS)
        payload = self.payload(dictation)
        self.assertEqual(payload['line_check'], {'state': 'none', 'lines': 0, 'checked': 0})
        self.assertEqual(self.refusal(self.asked(dictation, 409)), 'nothing_to_check')
        self.assertFalse(dm.DictationJob.objects.filter(kind=dm.DictationJob.CHECK_LINES).exists())
        self.assertEqual(self.post(dictation, 'sign', {'shown_sha256': payload['shown_sha256']}).status_code, 200)

    def test_the_route_refuses_another_draft_and_a_note_not_in_review(self):
        dictation = self.chosen()
        self.assertEqual(self.refusal(self.post(dictation, 'check-lines', {'draft': 0})), 'draft')
        self.assertEqual(self.post(dictation, 'check-lines', {'draft': '1'}).status_code, 400)
        dm.Dictation.objects.filter(pk=dictation.pk).update(state=dm.Dictation.WRITING)
        self.assertEqual(self.refusal(self.post(dictation, 'check-lines', {'draft': 1})), 'state')
        self.assertFalse(dm.DictationJob.objects.filter(kind=dm.DictationJob.CHECK_LINES).exists())


class UnreadTests(LineCheckCase):
    """A check that cannot be made or read never blocks signing: each line is a must-act item the doctor confirms."""

    def assertLeftToTheDoctor(self, dictation, kind):
        edit = dm.NoteEdit.objects.filter(draft__dictation=dictation, op__op=checks.LINE_CHECK).get()
        self.assertEqual(edit.op['kind'], kind)
        [item] = self.line_items(dictation)
        self.assertEqual(item['label'], f"This line could not be checked against your dictation. This line says: "
                                        f"'{SEDATION_LINE}'.")
        self.act(dictation, next(choice['op'] for choice in item['choices'] if choice['choice'] == 'line_keep'))
        payload = self.payload(dictation)
        self.assertEqual(self.post(dictation, 'sign', {'shown_sha256': payload['shown_sha256']}).status_code, 200)

    def test_an_answer_not_of_the_shape_or_a_quote_not_found_leaves_the_line_for_the_doctor(self):
        answers = {'not json': 'not a json answer',
                   'another id': {'lines': [{'id': 'L2', 'contradicted': False, 'quote': ''}]},
                   'a line twice': {'lines': [{'id': 'L1', 'contradicted': False, 'quote': ''}] * 2},
                   'no line': {'lines': []},
                   'another key': {'lines': [{'id': 'L1', 'contradicted': False, 'quote': '', 'why': ''}]}}
        for name, answer in answers.items():
            with self.subTest(answer=name):
                dictation = self.chosen()
                self.asked(dictation)
                self.assertEqual(lc.run_queued(dictation, answer=answer), dm.DictationJob.FAILED)
                self.assertLeftToTheDoctor(dictation, 'unreadable')
        dictation = self.chosen()
        self.asked(dictation)
        self.assertEqual(lc.run_queued(dictation, {SEDATION_LINE: 'words nobody dictated'}), dm.DictationJob.SUCCEEDED)
        edit = dm.NoteEdit.objects.filter(draft__dictation=dictation, op__op=checks.LINE_CHECK).get()
        self.assertEqual([line['verdict'] for line in edit.op['lines']], ['unchecked'])
        self.assertEqual(edit.op['state'], 'checked')

    def test_notes_disabled_or_a_hold_or_an_unknown_send_leave_each_line_for_the_doctor(self):
        with override_settings(NOTE_MODE='disabled'):
            dictation = self.chosen()
            self.asked(dictation)
            self.assertEqual(lc.run_queued(dictation, store=False), dm.DictationJob.FAILED)
        self.assertLeftToTheDoctor(dictation, 'unavailable')
        dictation = self.chosen()
        self.asked(dictation)
        with mock.patch('dictation.note.stage.note_hold_stands', return_value=True):
            self.assertEqual(lc.run_queued(dictation), dm.DictationJob.FAILED)
        self.assertLeftToTheDoctor(dictation, 'hold')
        self.assertFalse(dm.DictationRun.objects.filter(dictation=dictation, purpose=dm.DictationRun.CHECK_LINES).exists())

    def test_a_check_left_running_by_a_dead_worker_is_swept_and_the_note_stays_in_review(self):
        dictation = self.chosen()
        self.asked(dictation)
        job = dm.DictationJob.objects.get(kind=dm.DictationJob.CHECK_LINES)
        dm.DictationJob.objects.filter(pk=job.pk).update(state=dm.DictationJob.RUNNING,
                                                         started_at=timezone.now() - timezone.timedelta(hours=1))
        self.assertEqual(worker.mark_stale(startup=True)['jobs'], 1)
        self.assertEqual(dm.DictationJob.objects.get(pk=job.pk).state, dm.DictationJob.FAILED)
        self.assertEqual(dm.Dictation.objects.get(pk=dictation.pk).state, dm.Dictation.REVIEW)
        self.assertEqual(self.payload(dictation)['line_check']['state'], 'needed', 'Sign asks for a check again')


def _sse(events):
    return ''.join(f'event: {name}\ndata: {json.dumps(data)}\n\n' for name, data in events).encode('utf-8')


@override_settings(NOTE_MODE='live', NOTE_AUTHORIZATION_REF='ruling/synthetic-go', SYNTHETIC_ONLY=True,
                   DICTATION_CEILING_USD='3')
class LiveDisciplineTests(LineCheckCase):
    """The note writer's discipline, on the real SDK over an in-memory transport."""

    def setUp(self):
        super().setUp()
        self.calls = []

    def writer(self, answer_text):
        def handler(http_request):
            if http_request.url.path.endswith('/count_tokens'):
                self.calls.append('count')
                return httpx2.Response(200, json={'input_tokens': 3000})
            self.calls.append(('stream', json.loads(http_request.content)))
            start = {'type': 'message_start', 'message': {
                'id': 'msg_synthetic', 'type': 'message', 'role': 'assistant', 'model': note_request.NOTE_MODEL,
                'content': [], 'stop_reason': None, 'stop_sequence': None,
                'usage': {'input_tokens': 3000, 'output_tokens': 1}}}
            return httpx2.Response(200, headers={'content-type': 'text/event-stream'}, content=_sse([
                ('message_start', start),
                ('content_block_start', {'type': 'content_block_start', 'index': 0,
                                         'content_block': {'type': 'text', 'text': ''}}),
                ('content_block_delta', {'type': 'content_block_delta', 'index': 0,
                                         'delta': {'type': 'text_delta', 'text': answer_text}}),
                ('content_block_stop', {'type': 'content_block_stop', 'index': 0}),
                ('message_delta', {'type': 'message_delta', 'delta': {'stop_reason': 'end_turn', 'stop_sequence': None},
                                   'usage': {'output_tokens': 400}}),
                ('message_stop', {'type': 'message_stop'})]))

        def sdk(**kwargs):
            kwargs['base_url'] = 'http://127.0.0.1:9'
            return anthropic.Anthropic(http_client=httpx2.Client(transport=httpx2.MockTransport(handler)), **kwargs)
        return note_request.LiveNoteWriter(credentials_file='(synthetic: the loader is replaced)', read_timeout=5,
                                           sdk=sdk)

    def run_live(self, dictation, answer_text):
        writer = self.writer(answer_text)
        with mock.patch.object(note_request, 'writer', return_value=writer), \
                mock.patch.object(fable_client.fable_credentials, 'load', return_value=SYNTHETIC_CREDENTIALS):
            return lc.run_queued(dictation, store=False)

    def attested(self):
        dictation = self.chosen()
        dm.Dictation.objects.filter(pk=dictation.pk).update(attested_by=self.user)
        return dm.Dictation.objects.get(pk=dictation.pk)

    def test_counted_first_reserved_at_its_worst_case_sent_once_and_priced(self):
        dictation = self.attested()
        self.asked(dictation)
        state = self.run_live(dictation, json.dumps({'lines': [{'id': 'L1', 'contradicted': False, 'quote': ''}]}))
        self.assertEqual(state, dm.DictationJob.SUCCEEDED)
        self.assertEqual([call if call == 'count' else call[0] for call in self.calls], ['count', 'stream'])
        run = dm.DictationRun.objects.get(purpose=dm.DictationRun.CHECK_LINES)
        request, _lines, _rows, _ = lc.request_now(dictation)
        self.assertEqual({key: value for key, value in self.calls[1][1].items() if key != 'stream'}, request.params,
                         'what was sent is the stored request (the SDK adds its stream flag)')
        self.assertEqual(run.worst_case_units, note_request.usd_units(
            linecheck.pricing.worst_case_usd(3000, linecheck.CHECK_MAX_TOKENS, attempts=1)))
        self.assertEqual((run.state, run.sent, run.usage['output_tokens']), (dm.DictationRun.SUCCEEDED, True, 400))
        self.assertEqual(run.cost_units, note_request.usd_units(linecheck.pricing.cost_usd(run.usage)))
        self.assertLess(run.cost_units, run.worst_case_units)
        self.assertEqual(sorted(AuditEvent.objects.filter(event__startswith='dictation.lines')
                                .values_list('event', flat=True)),
                         sorted(['dictation.lines_check_requested', 'dictation.lines_counting', 'dictation.lines_sending',
                                 'dictation.lines_finished', 'dictation.lines_checked']))
        self.assertEqual(self.payload(dictation)['open_count'], 0)

    def test_at_the_ceiling_nothing_is_sent_and_the_line_is_left_for_the_doctor(self):
        dictation = self.attested()
        dm.DictationRun.objects.filter(dictation=dictation).update(worst_case_units=290_000_000)  # $2.90 of $3 spent
        self.asked(dictation)
        self.assertEqual(self.run_live(dictation, '{}'), dm.DictationJob.FAILED)
        self.assertEqual(self.calls, ['count'], 'counted, never sent')
        self.assertFalse(dm.DictationRun.objects.filter(purpose=dm.DictationRun.CHECK_LINES).exists())
        edit = dm.NoteEdit.objects.get(op__op=checks.LINE_CHECK)
        self.assertEqual((edit.op['state'], edit.op['kind']), ('not_checked', 'ceiling'))
        self.assertEqual(len(self.line_items(dictation)), 1)


class UnclaimedCheckTests(LineCheckCase):
    """D619 (5), the lead's decision after round 4 (D4BFAIL-1, R4B-PG-4): a check never blocks without end. A check of
    his lines queued while the dictation loop is down (D-DB-19: its beat stale, nothing claims) or busy waits at most
    linecheck.CHECK_WAIT_SECONDS; then the server ends it as "could not be checked" - each line his to Keep or Remove -
    so Sign is never refused `checking` without end. And the loop's job rows say what a check did (D4BFAIL-2)."""

    def detail(self, dictation):
        from studio import client_contract
        response = self.client.get(f'/api/dictations/{dictation.pk}', HTTP_X_CPT_STUDIO_CLIENT=client_contract.VERSION)
        self.assertEqual(response.status_code, 200, response.content[:300])
        return response.json()

    def loop_down(self):
        from studio import jobs as house_jobs
        house_jobs.beat(name=worker.LOOP_BEAT, now=timezone.now() - timezone.timedelta(minutes=10))

    def loop_up(self):
        from studio import jobs as house_jobs
        house_jobs.beat(name=worker.LOOP_BEAT, now=timezone.now())

    def waited(self, seconds=None):
        seconds = 3600 if seconds is None else seconds  # an hour: past any bound
        dm.DictationJob.objects.filter(kind=dm.DictationJob.CHECK_LINES).update(
            created_at=timezone.now() - timezone.timedelta(seconds=seconds))

    def test_d4bfail1_a_check_nothing_takes_up_ends_at_the_bound_as_could_not_be_checked_and_sign_goes_on(self):
        dictation = self.chosen()
        self.loop_down()
        self.asked(dictation)
        detail = self.detail(dictation)
        self.assertEqual((detail['review']['line_check']['state'], detail['processing']['job'],
                          detail['processing']['responding']), ('checking', {'kind': 'check_lines', 'state': 'queued'},
                                                                 False))
        shown = detail['review']['shown_sha256']
        self.assertEqual(self.refusal(self.post(dictation, 'sign', {'shown_sha256': shown})), 'checking')
        self.waited(5)
        self.assertEqual(self.detail(dictation)['review']['line_check']['state'], 'checking', 'inside the bound it waits')
        self.waited()
        review = self.detail(dictation)['review']  # the page's poll of the detail, past the bound
        self.assertEqual(review['line_check'], {'state': 'done', 'lines': 1, 'checked': 1}, 'it waits without end')
        job = dm.DictationJob.objects.get(kind=dm.DictationJob.CHECK_LINES)
        self.assertEqual((job.state, job.error), (dm.DictationJob.FAILED, linecheck.WAITED))
        [item] = [item for item in review['items'] if item['kind'] == 'line']
        self.assertEqual(item['label'], checks.LINE_NOT_CHECKED.format(line=SEDATION_LINE))
        self.assertEqual([choice['choice'] for choice in item['choices']], [checks.KEEP_LINE, checks.REMOVE_LINE])
        edit = dm.NoteEdit.objects.get(op__op=checks.LINE_CHECK)
        self.assertEqual((edit.created_by_id, edit.op['state'], edit.op['kind'], edit.op['job']),
                         (None, 'not_checked', linecheck.WAITED_KIND, job.pk))
        waited = AuditEvent.objects.get(event='dictation.lines_check_waited').data
        self.assertEqual((waited['job'], waited['recorded']), (job.pk, True))
        self.assertIsNone(worker.claim_next(), 'ended: no thread takes it up later')
        self.assertFalse(dm.DictationRun.objects.filter(purpose=dm.DictationRun.CHECK_LINES).exists(), 'nothing sent')
        shown = review['shown_sha256']
        self.assertEqual(self.refusal(self.post(dictation, 'sign', {'shown_sha256': shown})), 'open')
        self.act(dictation, next(choice['op'] for choice in item['choices'] if choice['choice'] == checks.KEEP_LINE))
        self.assertEqual(self.post(dictation, 'sign', {'shown_sha256': shown}).status_code, 200)

    def test_sign_check_lines_and_write_again_each_end_a_check_past_the_bound_first(self):
        for route in ('sign', 'check-lines', 'write-again'):
            with self.subTest(route=route):
                dm.DictationJob.objects.all().delete()
                dictation = self.chosen()
                self.asked(dictation)
                self.waited()
                payload = self.payload(dictation)
                body = {'sign': {'shown_sha256': payload['shown_sha256']}, 'check-lines': {'draft': payload['draft']},
                        'write-again': {'template': 'gi.colonoscopy'}}[route]
                response = self.post(dictation, route, body)
                self.assertNotEqual(self.refusal(response), 'checking', response.content[:300])
                self.assertEqual(dm.DictationJob.objects.get(kind=dm.DictationJob.CHECK_LINES).state,
                                 dm.DictationJob.FAILED)
                if route == 'sign':
                    self.assertEqual(self.refusal(response), 'open', 'each line is his to confirm first')
                if route == 'check-lines':
                    self.assertEqual(response.json()['state'], 'done')

    def test_a_check_a_dictation_thread_took_up_is_never_ended_from_outside_however_long_it_runs(self):
        dictation = self.chosen()
        self.asked(dictation)
        self.waited(36000)
        dm.DictationJob.objects.filter(kind=dm.DictationJob.CHECK_LINES).update(state=dm.DictationJob.RUNNING,
                                                                               started_at=timezone.now())
        self.assertEqual(linecheck.end_unclaimed(dictation), 0)
        self.assertEqual(self.detail(dictation)['review']['line_check']['state'], 'checking')
        self.assertFalse(dm.NoteEdit.objects.filter(op__op=checks.LINE_CHECK).exists())

    def test_the_bound_is_minutes_inside_it_the_check_waits_and_past_it_it_ends(self):
        self.assertEqual(linecheck.CHECK_WAIT_SECONDS, 1320)  # D622: 22 minutes, above any running job (its own test)
        self.loop_up()  # D624: the bound while the dictation loop responds
        dictation = self.chosen()
        self.asked(dictation)
        self.waited(linecheck.CHECK_WAIT_SECONDS - 2)
        self.assertEqual(linecheck.end_unclaimed(dictation), 0)
        self.waited(linecheck.CHECK_WAIT_SECONDS + 2)
        self.assertEqual(linecheck.end_unclaimed(dictation), 1)
        self.assertEqual(linecheck.end_unclaimed(dictation), 0, 'once')

    def test_discard_is_accepted_while_the_check_waits_unclaimed(self):
        dictation = self.chosen()
        self.loop_down()
        self.asked(dictation)
        response = self.post(dictation, 'discard', {})
        self.assertEqual(response.status_code, 200, response.content[:300])
        self.assertFalse(dm.Dictation.objects.filter(pk=dictation.pk).exists())

    def test_d4bfail2_a_check_that_checked_nothing_is_recorded_cancelled_with_its_sentence_never_succeeded(self):
        dictation = self.chosen()
        self.asked(dictation)
        dm.Dictation.objects.filter(pk=dictation.pk).update(state=dm.Dictation.WRITING)  # left review meanwhile
        self.assertEqual(lc.run_queued(dictation, store=False), dm.DictationJob.CANCELLED)
        job = dm.DictationJob.objects.get(kind=dm.DictationJob.CHECK_LINES)
        self.assertEqual((job.state, job.error), (dm.DictationJob.CANCELLED, linecheck.NOT_IN_REVIEW))
        self.assertFalse(dm.NoteEdit.objects.filter(op__op=checks.LINE_CHECK).exists())

    def test_attack_c1_a_check_taken_up_then_lost_with_its_loop_ends_at_the_stale_bound_never_while_the_loop_beats(self):
        from studio import jobs as house_jobs
        dictation = self.chosen()
        self.asked(dictation)
        started = timezone.now() - timedelta(seconds=worker.STALE_JOB_SECONDS + 60)
        dm.DictationJob.objects.filter(kind=dm.DictationJob.CHECK_LINES).update(state=dm.DictationJob.RUNNING,
                                                                               started_at=started)
        house_jobs.beat(name=worker.LOOP_BEAT, now=timezone.now())  # the loop beats: its own stale sweep's to settle
        self.assertEqual(linecheck.end_unclaimed(dictation), 0)
        self.loop_down()
        dm.DictationJob.objects.filter(kind=dm.DictationJob.CHECK_LINES).update(started_at=timezone.now() - timedelta(minutes=5))
        self.assertEqual(linecheck.end_unclaimed(dictation), 0, 'the loop silent, but inside the stale bound')
        dm.DictationJob.objects.filter(kind=dm.DictationJob.CHECK_LINES).update(started_at=started)
        review = self.detail(dictation)['review']  # the page's poll, the loop silent and the stale bound past
        self.assertEqual(review['line_check']['state'], 'done', 'it blocks without end')
        job = dm.DictationJob.objects.get(kind=dm.DictationJob.CHECK_LINES)
        self.assertEqual((job.state, job.error), (dm.DictationJob.FAILED, linecheck.LOST))
        [item] = [item for item in review['items'] if item['kind'] == 'line']
        self.assertEqual(item['label'], checks.LINE_NOT_CHECKED.format(line=SEDATION_LINE))
        self.assertEqual(self.refusal(self.post(dictation, 'sign', {'shown_sha256': review['shown_sha256']})), 'open')

    def lost_with_its_send_out(self, dictation):
        """The check taken up, its send in flight, its loop then silent past the stale bound (D5FAIL-1's shape)."""
        import hashlib
        started = timezone.now() - timedelta(seconds=worker.STALE_JOB_SECONDS + 60)
        dm.DictationJob.objects.filter(kind=dm.DictationJob.CHECK_LINES).update(state=dm.DictationJob.RUNNING,
                                                                               started_at=started)
        dm.DictationRun.objects.create(  # a check's run names its own job, as linecheck makes it
            dictation=dictation, job=dm.DictationJob.objects.get(kind=dm.DictationJob.CHECK_LINES),
            purpose=dm.DictationRun.CHECK_LINES, account=dm.DictationRun.ANTHROPIC,
            state=dm.DictationRun.SENDING, sent=True, request_sha256=hashlib.sha256(b'a synthetic check').hexdigest(),
            requested_by=self.user, worst_case_units=1, started_at=started)

    def test_d5fail1_once_the_bound_ends_a_lost_check_its_send_still_out_is_refused_in_true_words(self):
        """D5FAIL-1 of round 5 (D627): the page's poll ends a check lost with its loop ("could not be checked"); while its
        send is still out, Discard and Write it again are refused for that send - never "being checked" under a screen
        that says the check ended, nor "being written". Fails first on 1f463b05 (laneINT2/repair5/ff)."""
        dictation = self.chosen()
        self.asked(dictation)
        self.lost_with_its_send_out(dictation)
        control = self.post(dictation, 'discard', {})  # lane A answers its sentence alone
        self.assertEqual((control.status_code, control.json()['error']),
                         (409, 'The lines you chose are being checked. You can discard it when this ends.'), 'the control: true')
        self.loop_down()
        self.assertEqual(self.detail(dictation)['review']['line_check']['state'], 'done', 'the poll ended the check')
        refused = self.post(dictation, 'discard', {})
        self.assertEqual((refused.status_code, refused.json()['error']),
                         (409, 'The check of your lines ended, but its send has not finished. You can discard it when that '
                               'send ends.'))
        again = self.post(dictation, 'write-again', {'template': 'gi.colonoscopy'})
        self.assertEqual((again.status_code, self.refusal(again), again.json()['error']),
                         (409, 'check_sending', 'The check of your lines ended, but its send has not finished. Try again '
                                                'when that send ends.'))
        self.assertTrue(dm.Dictation.objects.filter(pk=dictation.pk).exists())

    def test_r5rreg2_a_check_queued_after_a_lost_ones_send_is_not_what_refuses_the_discard(self):
        """R5R-REG-2 of the re-check (D635): the lost check ended by the page's poll, its send still out; a new check of his
        lines is queued meanwhile. Discard is refused for the old send - "its send has not finished" - never "being
        checked ... when this ends", whose end would not free it. Fails first on 0a53f361 (laneINT2/merge-main/ff)."""
        dictation = self.chosen()
        self.asked(dictation)
        self.lost_with_its_send_out(dictation)
        self.loop_down()
        self.assertEqual(self.detail(dictation)['review']['line_check']['state'], 'done', 'the poll ended the lost check')
        dm.DictationJob.objects.create(dictation=dictation, kind=dm.DictationJob.CHECK_LINES, state=dm.DictationJob.QUEUED,
                                       params={}, requested_by=self.user)  # a new check of his lines, nothing takes it up
        refused = self.post(dictation, 'discard', {})
        self.assertEqual((refused.status_code, refused.json()['error']),
                         (409, 'The check of your lines ended, but its send has not finished. You can discard it when that '
                               'send ends.'))
        self.assertTrue(dm.Dictation.objects.filter(pk=dictation.pk).exists())

    def late_verdict(self, dictation, *, sign=False):
        """D5FAIL-2's shape: the check claimed by lane W's own claim and run by its run_job; mid-send its loop falls
        silent past the stale bound, the page's poll ends the check, and (sign) he keeps the line and signs; then the
        thread's send answers: the line contradicted by his dictation."""
        self.loop_up()
        self.asked(dictation)
        lc.store_answer(dictation, {SEDATION_LINE: 'Sedation is documented in the upper endoscopy note'})
        job = worker.claim_next()
        self.assertEqual(job.kind, dm.DictationJob.CHECK_LINES)
        real, case = note_request.writer, self

        class MidSend:
            def __init__(self, inner):
                self.inner, self.mode, self.endpoint = inner, inner.mode, inner.endpoint

            def count_input_tokens(self, request):
                return self.inner.count_input_tokens(request)

            def send(self, request):
                case.loop_down()
                dm.DictationJob.objects.filter(pk=job.pk).update(
                    started_at=timezone.now() - timedelta(seconds=worker.STALE_JOB_SECONDS + 30))
                payload = case.detail(dictation)
                case.assertEqual(payload['review']['line_check']['state'], 'done', 'the poll ended the check mid-send')
                if sign:
                    [item] = [item for item in payload['review']['items'] if item['kind'] == 'line']
                    case.act(dictation, next(choice['op'] for choice in item['choices'] if choice['choice'] == checks.KEEP_LINE))
                    shown = case.payload(dictation)['shown_sha256']
                    case.assertEqual(case.post(dictation, 'sign', {'shown_sha256': shown}).status_code, 200)
                return self.inner.send(request)
        with mock.patch.object(note_request, 'writer', lambda mode=None: MidSend(real(mode))):
            with worker._live(job.pk):
                worker.run_job(job)
        return dm.DictationJob.objects.get(pk=job.pk)

    def test_d5fail2_a_check_the_bound_ended_mid_send_keeps_that_end_and_its_late_verdict_is_its_own_record(self):
        """D5FAIL-2 of round 5 (D627): the end the doctor was shown stands - the job row is never overwritten by the late
        answer (FAILED with LOST, as the audit says) - and the late verdict is its own record after the bound's, shown
        to him. Fails first on 1f463b05 (laneINT2/repair5/ff): the row was overwritten SUCCEEDED."""
        dictation = self.chosen()
        row = self.late_verdict(dictation)
        self.assertEqual((row.state, row.error), (dm.DictationJob.FAILED, linecheck.LOST))
        self.assertEqual([edit.op['state'] for edit in dm.NoteEdit.objects.filter(op__op=checks.LINE_CHECK).order_by('id')],
                         ['not_checked', 'checked'])
        [item] = self.line_items(dictation)
        self.assertTrue(item['label'].startswith("You dictated: 'Sedation is documented in the upper endoscopy note'."),
                        item['label'])  # the late finding is shown to him

    def test_d5fail2_signed_before_the_late_answer_the_job_keeps_the_bounds_end_never_nothing_was_sent(self):
        dictation = self.chosen()
        row = self.late_verdict(dictation, sign=True)
        self.assertEqual(dm.Dictation.objects.get(pk=dictation.pk).state, dm.Dictation.SIGNED)
        self.assertEqual((row.state, row.error), (dm.DictationJob.FAILED, linecheck.LOST),
                         'never CANCELLED "nothing was checked or sent" after a send')

    def test_the_pages_two_bounds_say_what_the_servers_are(self):
        """One rule, two readers: the page says the bounds end_unclaimed keeps (D619 (5); the attack's C-1; D624)."""
        from django.conf import settings as django_settings
        page = (django_settings.BASE_DIR / 'dictation' / 'static' / 'dictation' / 'dictation.js').read_text(encoding='utf-8')
        self.assertEqual(linecheck.CHECK_WAIT_SECONDS, 1320)
        self.assertIn("'If they are not checked within 22 minutes, you confirm each line yourself.'", page)
        self.assertIn("'If they are not checked within 2 minutes, you confirm each line yourself.'", page)
        self.assertEqual(linecheck.CHECK_WAIT_SILENT_SECONDS, 120)
        self.assertEqual(worker.STALE_JOB_SECONDS, 900)
        self.assertIn("'If the check has not ended within 15 minutes, you confirm each line yourself.'", page)

    def test_d622_the_bound_is_above_the_longest_running_job_and_still_ends_a_check_in_an_outage(self):
        """The bound's figure from the job kinds' own send timeouts (dictation.note.linecheck's comment): a note run or a
        check counts its tokens and streams, each phase at its own timeout; a transcription sends once. The figure is
        the longest a send holds its thread once it STOPS answering (D5FAIL-4 of round 5: a read timeout bounds each
        wait for a byte, so a send that keeps streaming can hold it longer - that case ends at the bound, safely)."""
        from django.conf import settings as django_settings
        from dictation.speech import transport
        from studio.fable import client as fable_client
        request_phases = fable_client.POOL_SECONDS + fable_client.CONNECT_SECONDS + fable_client.WRITE_SECONDS
        writer = request_phases + fable_client.COUNT_READ_SECONDS + request_phases + django_settings.CODING_READ_TIMEOUT_SECONDS
        speech = transport.POOL_SECONDS + transport.CONNECT_SECONDS + transport.WRITE_SECONDS \
            + django_settings.SPEECH_READ_TIMEOUT_SECONDS
        self.assertEqual((writer, speech), (1280, 460))
        self.assertGreater(linecheck.CHECK_WAIT_SECONDS, max(writer, speech))
        dictation = self.chosen()
        self.loop_up()  # the loop responds (D624: the outage's own bound is its own test below)
        self.asked(dictation)
        self.waited(600)  # ten minutes: a check claimed first may still wait behind a running note run
        self.assertEqual(self.detail(dictation)['review']['line_check']['state'], 'checking')
        self.waited(linecheck.CHECK_WAIT_SECONDS + 5)
        self.assertEqual(self.detail(dictation)['review']['line_check']['state'], 'done', 'past the bound it ends')
        self.assertEqual(dm.DictationJob.objects.get(kind=dm.DictationJob.CHECK_LINES).error, linecheck.WAITED)

    def test_d624_with_the_loop_silent_an_unclaimed_check_ends_once_it_has_waited_120_seconds_and_not_before(self):
        from studio import models as house_models
        for silence in ('its beat ten minutes old', 'no beat at all'):
            with self.subTest(silence=silence):
                dm.DictationJob.objects.all().delete()
                dictation = self.chosen()
                if silence == 'no beat at all':
                    house_models.WorkerBeat.objects.filter(name=worker.LOOP_BEAT).delete()
                else:
                    self.loop_down()
                self.asked(dictation)
                self.waited(115)
                self.assertEqual(self.detail(dictation)['review']['line_check']['state'], 'checking', 'not before 120 s')
                self.waited(125)
                review = self.detail(dictation)['review']
                self.assertEqual(review['line_check']['state'], 'done', 'nothing will claim it: the lines go to him')
                self.assertEqual(dm.DictationJob.objects.get(kind=dm.DictationJob.CHECK_LINES).error, linecheck.WAITED)
                self.assertEqual([item['label'] for item in review['items'] if item['kind'] == 'line'],
                                 [checks.LINE_NOT_CHECKED.format(line=SEDATION_LINE)])
        self.assertEqual(linecheck.CHECK_WAIT_SILENT_SECONDS, 120)

    def test_d624_with_the_loop_responding_the_check_still_waits_past_120_seconds_and_ends_past_1320(self):
        dictation = self.chosen()
        self.loop_up()
        self.asked(dictation)
        self.waited(125)
        self.assertEqual(self.detail(dictation)['review']['line_check']['state'], 'checking', 'claimed first, it waits')
        self.loop_up()
        self.waited(linecheck.CHECK_WAIT_SECONDS - 5)
        self.assertEqual(linecheck.end_unclaimed(dictation), 0)
        self.waited(linecheck.CHECK_WAIT_SECONDS + 5)
        self.assertEqual(self.detail(dictation)['review']['line_check']['state'], 'done')

    def test_d624_sign_check_lines_write_again_and_the_tick_each_end_a_silent_check_at_120_seconds(self):
        for where in ('sign', 'check-lines', 'write-again', 'tick'):
            with self.subTest(where=where):
                dm.DictationJob.objects.all().delete()
                dictation = self.chosen()
                self.loop_down()
                self.asked(dictation)
                self.waited(125)
                payload = self.payload(dictation)
                if where == 'tick':
                    worker.tick(timezone.now(), claims=False, engine=mock.Mock())
                else:
                    body = {'sign': {'shown_sha256': payload['shown_sha256']}, 'check-lines': {'draft': payload['draft']},
                            'write-again': {'template': 'gi.colonoscopy'}}[where]
                    self.assertNotEqual(self.refusal(self.post(dictation, where, body)), 'checking')
                self.assertEqual(dm.DictationJob.objects.get(kind=dm.DictationJob.CHECK_LINES).state,
                                 dm.DictationJob.FAILED)

    def test_d622_the_loops_tick_ends_a_check_nobody_can_take_up_past_its_bound(self):
        off = ns.ds.practice(name='Synthetic practice switched off', on=False)
        _user, doctor = ns.ds.reviewer(off, name_to_print='Dr Off Synthetic')
        job = dm.DictationJob.objects.create(dictation=ns.ds.dictation(doctor, state=dm.Dictation.REVIEW),
                                             kind=dm.DictationJob.CHECK_LINES, requested_by=doctor.user, params={'draft': 0})
        dm.DictationJob.objects.filter(pk=job.pk).update(
            created_at=timezone.now() - timedelta(seconds=linecheck.CHECK_WAIT_SECONDS + 5))
        worker.tick(timezone.now(), claims=False, engine=mock.Mock())
        job.refresh_from_db()
        self.assertEqual((job.state, job.error), (dm.DictationJob.FAILED, linecheck.WAITED))


class CheckClaimedFirstTests(LineCheckCase):
    """D622 (the lead's decision before round 5): the dictation loop claims a queued check of a doctor's lines ahead of
    every other queued dictation job - he waits at Sign, and it is one short Fable read - keeping one job of a dictation
    at a time, the switch and the closed-practice rule; the unclaimed bound stays the outage fallback."""

    def older(self, membership, kind, ago):
        state = dm.Dictation.WRITING if kind == dm.DictationJob.WRITE_NOTE else dm.Dictation.TRANSCRIBING
        job = dm.DictationJob.objects.create(dictation=ns.ds.dictation(membership, state=state), kind=kind,
                                             requested_by=membership.user, params={})
        dm.DictationJob.objects.filter(pk=job.pk).update(created_at=timezone.now() - timedelta(seconds=ago))
        return job

    def check_of(self, dictation):
        return dm.DictationJob.objects.get(dictation=dictation, kind=dm.DictationJob.CHECK_LINES)

    def test_d622_a_check_queued_after_older_transcription_and_note_writing_is_claimed_first(self):
        _user, other = ns.ds.reviewer(self.workspace, name_to_print='Dr Other Synthetic')
        older = [self.older(other, dm.DictationJob.TRANSCRIBE, 900), self.older(other, dm.DictationJob.WRITE_NOTE, 600),
                 self.older(self.membership, dm.DictationJob.TRANSCRIBE, 300)]
        dictation = self.chosen()
        self.asked(dictation)
        claimed = worker.claim_next()
        self.assertEqual((claimed.pk, claimed.state), (self.check_of(dictation).pk, dm.DictationJob.RUNNING))
        self.assertEqual(list(dm.DictationJob.objects.filter(pk__in=[job.pk for job in older]).values_list('state', flat=True)),
                         [dm.DictationJob.QUEUED] * 3)
        self.assertEqual(worker.claim_next().pk, older[0].pk, 'then the rest, oldest first')

    def test_d622_one_job_of_a_dictation_at_a_time_holds_for_a_check_too(self):
        first = self.chosen()
        self.asked(first)
        dm.DictationJob.objects.create(dictation=first, kind=dm.DictationJob.WRITE_NOTE, state=dm.DictationJob.RUNNING,
                                       requested_by=self.user, params={}, started_at=timezone.now())
        _user, other = ns.ds.reviewer(self.workspace, name_to_print='Dr Other Synthetic')
        self.older(other, dm.DictationJob.TRANSCRIBE, 900)
        second = self.chosen()
        self.asked(second)
        self.assertEqual(worker.claim_next().pk, self.check_of(second).pk)
        self.assertEqual(self.check_of(first).state, dm.DictationJob.QUEUED, 'its dictation runs a job: its check waits')

    def test_d622_the_switch_and_a_closed_practice_hold_for_a_check_too(self):
        waiting = {}
        for name, workspace, ago in (('off', ns.ds.practice(name='Synthetic practice switched off', on=False), 1200),
                                     ('closed', ns.ds.practice(name='Synthetic practice closed', closed=True), 1100)):
            _user, doctor = ns.ds.reviewer(workspace, name_to_print=f'Dr {name.title()} Synthetic')
            job = dm.DictationJob.objects.create(dictation=ns.ds.dictation(doctor, state=dm.Dictation.REVIEW),
                                                 kind=dm.DictationJob.CHECK_LINES, requested_by=doctor.user,
                                                 params={'draft': 0})
            dm.DictationJob.objects.filter(pk=job.pk).update(created_at=timezone.now() - timedelta(seconds=ago))
            waiting[name] = job
        _user, other = ns.ds.reviewer(self.workspace, name_to_print='Dr Other Synthetic')
        self.older(other, dm.DictationJob.TRANSCRIBE, 900)
        mine = self.chosen()
        self.asked(mine)
        self.assertEqual(worker.claim_next().pk, self.check_of(mine).pk)
        self.assertEqual({name: dm.DictationJob.objects.get(pk=job.pk).state for name, job in waiting.items()},
                         {'off': dm.DictationJob.QUEUED, 'closed': dm.DictationJob.CANCELLED},
                         'the switch decides claims (it waits); a closed practice\'s job is cancelled')


class RowCheckTests(LineCheckCase):
    """Lane B's B1, step T6 (BUILD-PLAN 3.6; the lead's D777, BP-10): the check over each row, through lane N's route and
    lane W's loop, on the made-up @4 fixture (tests/dictation_table_support.py) in lane T's library for the case - a note
    with table rows and no fixed line is checked before Sign; the loop appends each row's verdict beside the lines'; a
    row it doubts with a quote found is must-act; a check that cannot be read, made or taken up leaves each row his to
    confirm. Synthetic data only; replay only."""
    QUOTE = 'Mid thigh five millimeters no reflux.'  # S4, as dictated

    def setUp(self):
        self.template = tables.table_template()  # made from lane T's vein.duplex@2 before the case fakes the library
        super().setUp()
        self.lanes.templates[(self.template.id, self.template.version)] = self.template

    def table(self):
        """A table dictation in review, every open part answered by his typed words and the list's entries left out (no
        fixed line): only the check stands before Sign."""
        dictation, _draft = tables.review_dictation(self.membership, template=self.template,
                                                    others=[ns.COLONOSCOPY['id'], ns.EGD['id']])
        for _ in range(30):
            payload = self.payload(dictation)
            entry = next((entry for entry in payload['not_in_note'] + payload['used_and_set_aside']
                          if any(choice['choice'] == 'leave_out' for choice in entry['choices'])), None)
            if entry is not None:
                self.act(dictation, {'op': 'decide', 'start': entry['start'], 'end': entry['end'], 'choice': 'leave_out'})
                continue
            item = next((item for item in payload['items'] if item['kind'] in ('gap', 'flag')), None)
            if item is None:
                return dictation
            choice = next(choice for choice in item['choices'] if choice['text'])
            self.act(dictation, dict(choice['op'], **{choice['text']: 'Typed words.'}))
        raise AssertionError('the answers do not end')

    def row_items(self, dictation):
        return [item for item in self.payload(dictation)['items'] if item['kind'] == 'row']

    def test_a_table_note_with_no_fixed_line_is_checked_and_the_loop_records_each_rows_verdict(self):
        from tests.test_dictation_tables import PERFORATOR_ROW, ROW_1, ROW_2
        dictation = self.table()
        payload = self.payload(dictation)
        self.assertEqual((payload['open_count'], payload['line_check']), (0, {'state': 'needed', 'lines': 3, 'checked': 0}))
        self.assertEqual(self.refusal(self.post(dictation, 'sign', {'shown_sha256': payload['shown_sha256']})),
                         'check_lines', 'its rows are checked before Sign')
        self.assertEqual(self.asked(dictation).json()['state'], 'checking')
        self.assertEqual(self.payload(dictation)['line_check']['state'], 'checking')
        requested = AuditEvent.objects.get(event='dictation.lines_check_requested').data
        self.assertEqual(requested['lines'], 3)
        request, lines, rows, context = lc.request_now(dictation)
        self.assertEqual((lines, [row['text'] for row in rows]), ([], [ROW_1, ROW_2, PERFORATOR_ROW]))
        lc.store_answer(dictation, {ROW_2: self.QUOTE})
        self.assertEqual(lc.run_queued(dictation, store=False), dm.DictationJob.SUCCEEDED)
        edit = dm.NoteEdit.objects.get(op__op=checks.LINE_CHECK)
        self.assertIsNone(edit.created_by_id)
        self.assertEqual((edit.op['state'], edit.op['lines'], edit.op['context']), ('checked', [], context))
        self.assertEqual(edit.op['rows'], [
            {'id': rows[0]['id'], 'text': ROW_1, 'verdict': checks.AGREES, 'quote': '', 'source': ''},
            {'id': rows[1]['id'], 'text': ROW_2, 'verdict': checks.DOUBTED, 'quote': self.QUOTE, 'source': 'dictation'},
            {'id': rows[2]['id'], 'text': PERFORATOR_ROW, 'verdict': checks.AGREES, 'quote': '', 'source': ''}])
        run = dm.DictationRun.objects.get(purpose=dm.DictationRun.CHECK_LINES)
        self.assertEqual((run.request_sha256, run.request_body, edit.op['run']),
                         (request.sha256, request.params, str(run.pk)))
        checked = AuditEvent.objects.get(event='dictation.lines_checked').data
        self.assertEqual({key: checked[key] for key in ('lines', 'contradicted', 'unchecked', 'rows', 'doubted',
                                                         'rows_unchecked')},
                         {'lines': 0, 'contradicted': 0, 'unchecked': 0, 'rows': 3, 'doubted': 1, 'rows_unchecked': 0})
        self.assertNotIn('saphenous', json.dumps(list(AuditEvent.objects.values_list('data', flat=True))))
        payload = self.payload(dictation)
        self.assertEqual((payload['line_check'], payload['open_count']), ({'state': 'done', 'lines': 3, 'checked': 3}, 1))
        [item] = self.row_items(dictation)
        self.assertEqual((item['id'], item['label'], item['detail']),
                         (f'row:{rows[1]["id"]}', f"You dictated: '{self.QUOTE}'. This row says: '{ROW_2}'.",
                          'Superficial veins, row 2'))
        self.assertEqual(self.refusal(self.post(dictation, 'sign', {'shown_sha256': payload['shown_sha256']})), 'open')
        self.assertFalse(dm.NoteSignature.objects.filter(dictation=dictation).exists())
        self.assertEqual(self.asked(dictation).json()['state'], 'done', 'checked: nothing more is queued')

    def assertEachRowLeftToTheDoctor(self, dictation, kind):
        edit = dm.NoteEdit.objects.filter(draft__dictation=dictation, op__op=checks.LINE_CHECK).get()
        self.assertEqual((edit.op['state'], edit.op['kind'], edit.op['lines']), ('not_checked', kind, []))
        self.assertEqual([row['verdict'] for row in edit.op['rows']], [checks.UNCHECKED] * 3)
        labels = [item['label'] for item in self.row_items(dictation)]
        self.assertEqual(len(labels), 3)
        for label in labels:
            self.assertTrue(label.startswith('This row could not be checked against your dictation. This row says: '),
                            label)
        payload = self.payload(dictation)
        self.assertEqual(payload['line_check']['state'], 'done')
        self.assertEqual(self.refusal(self.post(dictation, 'sign', {'shown_sha256': payload['shown_sha256']})), 'open')

    def test_a_check_of_rows_that_cannot_be_read_or_made_leaves_each_row_for_the_doctor(self):
        answers = {'not json': 'not a json answer', 'the lines asked for rows': {'lines': []},
                   'a row twice': {'rows': [{'id': 'R1', 'wrong': False, 'quote': ''}] * 3},
                   'a row not answered': {'rows': [{'id': 'R1', 'wrong': False, 'quote': ''},
                                                   {'id': 'R2', 'wrong': False, 'quote': ''}]}}
        for name, answer in answers.items():
            with self.subTest(answer=name):
                dictation = self.table()
                self.asked(dictation)
                self.assertEqual(lc.run_queued(dictation, answer=answer), dm.DictationJob.FAILED)
                self.assertEachRowLeftToTheDoctor(dictation, 'unreadable')
        with override_settings(NOTE_MODE='disabled'):
            dictation = self.table()
            self.asked(dictation)
            self.assertEqual(lc.run_queued(dictation, store=False), dm.DictationJob.FAILED)
        self.assertEachRowLeftToTheDoctor(dictation, 'unavailable')

    def test_a_check_of_rows_nothing_takes_up_ends_at_its_bound_each_row_his_to_confirm(self):
        from studio import jobs as house_jobs
        dictation = self.table()
        house_jobs.beat(name=worker.LOOP_BEAT, now=timezone.now() - timedelta(minutes=10))  # the loop silent
        self.asked(dictation)
        dm.DictationJob.objects.filter(kind=dm.DictationJob.CHECK_LINES).update(
            created_at=timezone.now() - timedelta(hours=1))
        self.assertEqual(linecheck.end_unclaimed(dictation), 1)
        self.assertEachRowLeftToTheDoctor(dictation, linecheck.WAITED_KIND)
        self.assertEqual(AuditEvent.objects.get(event='dictation.lines_check_waited').data['recorded'], True)
