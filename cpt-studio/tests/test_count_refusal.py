"""Release 4.6 (R46-7; the plan's section 5; the owner's D1062 finding): a token count the ACCOUNT refuses is held and
named, never taken for a busy service.

The live coder's free token count keeps its contract - it never raises, and gives no number when the count fails - and
records what the API answered when it refused the count (LiveCoder.refused_count: the status, the error type and the
stable error code; the API's prose only as the operator's words, never read by code). studio.jobs.account_refusal decides
from that alone: the status and type the send path already holds on (401, 402, 403, 404, the account error types, a 429
that is not a rate limit), the documented spend-cap code, or - for a 400 invalid_request_error only, which a document's
own refusal shares - a free control count with no document in it, refused as well. A refusal held so writes a run of its
own purpose (count_refused: never sent, it costs nothing) and the InterpreterHold naming it, so every practice's coding
pauses until an operator releases it with a note (D39's precedent); the doctor reads that coding is paused - never that
the service is busy, nor that the PDF could not be read - and the operator's console names the hold. Anything else stays
today's busy (or the document's refusal, on a send). Dictation's count is not in this release. Synthetic only: an
in-memory transport and fake coders; nothing reaches the network."""
import contextlib
import json
import logging
import re
import tempfile
import uuid
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import anthropic
import httpx2
from django.conf import settings
from django.db import DatabaseError
from django.test import SimpleTestCase

from studio import bulk, jobs, models, operator
from studio.fable import client
from studio.fable import specialty as fs
from tests import test_request_identity as identity
from tests.support import bulk as b
from tests.support import coding as f
from tests.support import rounds as r
from tests.test_answer_step import SHOW, StepCase
from tests.test_answer_step import checker as answer_checker
from tests.test_answer_step import finder
from tests.test_bulk_flow import UNLABELLED, BulkCase
from tests.test_fable_client import request as fable_request
from tests.test_fable_client import status_error
from tests.test_fable_count import CountCase
from tests.test_operator_console import ConsoleCase
from tests.test_specialty_check import GI_NOTE, CheckCase

Run, Round, Hold = models.ProviderRun, models.CodingRound, models.InterpreterHold
SYNTHETIC = SimpleNamespace(api_key='synthetic-key-for-the-count-refusal-tests-never-sent', workspace_id='')
EFFORT = settings.CODING_EFFORT
NOTE = 'Synthetic: the account was checked and credit was added.'
HOLD_SENTENCE = ("Coding is paused for every practice on this installation until CPT Studio's team resumes it. Nothing is "
                 "wrong with this document, and your answers are kept. Try again later.")
LEGEND = ('auth: the key was refused · permission: the key may not do this · quota: a usage or spend limit · refused: '
          'the model is not available to this account · account: the AI service refused even a request with no '
          'document in it (often no credit left)')
# the clinical lens's R46-LENS-3 (the design stands, D1085): a standing hold pauses Dictation's note sends too - its note
# writer obeys the coder's holds (DS-D-11) - and releasing them resumes both; the card and the banner say so
BOTH = ("While any of these holds stands, Dictation's note sends are paused too. Releasing them resumes coding and "
        "Dictation's note sends alike, unless Dictation holds its own (released with manage dictation_hold "
        '--release).')


@contextlib.contextmanager
def quiet():
    """The transport's request lines and the coder's warnings about each refusal, silenced."""
    level = logging.root.manager.disable
    logging.disable(logging.CRITICAL)
    try:
        yield
    finally:
        logging.disable(level)


def refusal(status, error_type, code='', message='in memory: refused'):
    """What the live coder records of a count the API refused (client.CountRefusal)."""
    return client.CountRefusal(http_status=status, error_type=error_type, error_code=code,
                               detail=f'{error_type or "error"} (HTTP {status}): {message}')


# --- the live coder over an in-memory transport (tests/test_request_identity.py's way) -----------------------------------

def answered(status, error_type=None, code=None):
    """An HTTP answer refusing with ``status``, the error ``error_type`` and, given, its stable ``code``."""
    def answer(http_request):
        error = {'type': error_type, 'message': 'in memory: refused'} if error_type else None
        if error is not None and code is not None:
            error['details'] = {'error_code': code}
        return httpx2.Response(status, json={'type': 'error', **({'error': error} if error else {})})
    return answer


def counted(tokens):
    return lambda http_request: httpx2.Response(200, json={'input_tokens': tokens})


def timed_out(http_request):
    raise httpx2.ReadTimeout('in memory', request=http_request)


def live(*answers, credentials_file='(synthetic: the loader is replaced)'):
    """A LiveCoder whose SDK client talks to an in-memory transport answering each request in turn with ``answers``;
    (the coder, the HTTP requests it made)."""
    captured, queue = [], list(answers)

    def handle(http_request):
        captured.append(http_request)
        return queue.pop(0)(http_request)

    def sdk(**kwargs):
        kwargs['base_url'] = 'http://127.0.0.1:9'  # a closed local port: a second guard
        return anthropic.Anthropic(http_client=httpx2.Client(transport=httpx2.MockTransport(handle)), **kwargs)
    return client.LiveCoder(credentials_file=credentials_file, read_timeout=5, sdk=sdk), captured


class LiveCountTests(SimpleTestCase):
    def count(self, coder):
        with quiet(), mock.patch.object(client.fable_credentials, 'load', return_value=SYNTHETIC):
            return coder.count_input_tokens(fable_request())

    def test_a_refused_count_keeps_its_contract_and_records_the_apis_status_type_and_code(self):
        cases = [(400, 'invalid_request_error', None), (401, 'authentication_error', None),
                 (402, 'billing_error', None), (403, 'permission_error', None), (404, 'not_found_error', None),
                 (429, 'rate_limit_error', None), (429, 'rate_limit_error', client.SPEND_CAP_CODE),
                 (529, 'overloaded_error', None), (500, 'api_error', None), (413, 'request_too_large', None)]
        for status, error_type, code in cases:
            with self.subTest(status=status, error_type=error_type, code=code):
                coder, captured = live(answered(status, error_type, code))
                self.assertIsNone(self.count(coder))  # never raises; no number, so nothing is sent
                self.assertEqual(coder.refused_count, refusal(status, error_type, code or ''))
                self.assertEqual([(sent.method, sent.url.raw_path.decode()) for sent in captured],
                                 [('POST', '/v1/messages/count_tokens')])  # one count, nothing sent again
        bare, _ = live(answered(429))  # a 429 with no error body: no type, no code
        self.assertIsNone(self.count(bare))
        self.assertEqual(bare.refused_count, client.CountRefusal(http_status=429, error_type='', error_code='',
                                                                 detail='error (HTTP 429)'))
        # R46-LENS-5: an edge's page in the API's place, the clinical lens's case - recorded so, and no hold
        edge, _ = live(lambda r: httpx2.Response(429, text='<html><body>Error 1015: You are being rate limited'
                                                          '</body></html>', headers={'content-type': 'text/html'}))
        self.assertIsNone(self.count(edge))
        self.assertEqual((edge.refused_count.http_status, edge.refused_count.error_type,
                          edge.refused_count.error_code), (429, '', ''))
        self.assertEqual(client.count_hold_reason(429, '', ''), '')

    def test_a_count_that_ended_otherwise_records_no_refusal_and_the_next_count_forgets_the_last(self):
        coder, captured = live(answered(401, 'authentication_error'), timed_out, counted(4321))
        self.assertIsNone(self.count(coder))
        self.assertEqual(coder.refused_count.http_status, 401)
        self.assertIsNone(self.count(coder))  # a timeout: no answer of the API's, so no refusal
        self.assertIsNone(coder.refused_count)
        self.assertEqual(self.count(coder), 4321)
        self.assertIsNone(coder.refused_count)
        self.assertEqual(len(captured), 3)
        with tempfile.TemporaryDirectory() as folder:  # the credentials file refused: nothing reaches the transport
            refused, none = live(counted(1), credentials_file=str(Path(folder) / 'missing.env'))
            with quiet():
                self.assertIsNone(refused.count_input_tokens(fable_request()))
            self.assertEqual((refused.refused_count, none), (None, []))
        self.assertIsNone(client.LiveCoder().refused_count)  # a coder that counted nothing records nothing
        self.assertFalse(hasattr(f.FakeCoder(), 'refused_count'))  # the fakes behave as today

    def control(self, *answers, effort='high'):
        coder, captured = live(*answers)
        with quiet(), mock.patch.object(client.fable_credentials, 'load', return_value=SYNTHETIC):
            return coder.count_control(effort), captured

    def test_the_control_count_is_one_free_count_of_a_fixed_request_with_no_document(self):
        answer, captured = self.control(counted(9))
        self.assertIsNone(answer)  # counted: the account counts a request with no document in it
        (sent,) = captured
        body = json.loads(sent.content)
        self.assertEqual((sent.method, sent.url.raw_path.decode()), ('POST', '/v1/messages/count_tokens'))
        self.assertEqual(body, {'model': client.MODEL, 'system': 'CPT Studio account check.',
                                'messages': [{'role': 'user', 'content': [{'type': 'text',
                                                                             'text': 'Count this request.'}]}],
                                'output_config': {'effort': 'high'}})
        self.assertEqual(sent.headers.get('anthropic-beta'), identity.COUNT_ON_THE_WIRE[1])  # the coder's betas
        self.assertNotIn('document', sent.content.decode())  # no document, no patient text, no file name
        params = client.control_params('high')
        self.assertEqual(params, {**body, 'betas': list(client.BETAS)})
        self.assertEqual(client.control_sha256('high'), client.hashlib.sha256(client.canonical(params)).hexdigest())
        self.assertNotEqual(client.control_sha256('high'), client.control_sha256('max'))
        self.assertEqual(json.loads(self.control(counted(9), effort='max')[1][0].content)['output_config'],
                         {'effort': 'max'})

    def test_the_control_count_gives_a_refusal_none_or_unknown(self):
        refused, _ = self.control(answered(400, 'invalid_request_error'))
        self.assertEqual(refused, refusal(400, 'invalid_request_error'))
        self.assertEqual(self.control(answered(429, 'rate_limit_error', client.SPEND_CAP_CODE))[0],
                         refusal(429, 'rate_limit_error', client.SPEND_CAP_CODE))
        self.assertIsNone(self.control(counted(12))[0])
        for answer in (timed_out, counted(0)):
            with self.subTest(answer=answer):
                self.assertEqual(self.control(answer)[0], client.CONTROL_UNKNOWN)
        with tempfile.TemporaryDirectory() as folder:  # the credentials refused: it cannot tell
            coder, captured = live(counted(1), credentials_file=str(Path(folder) / 'missing.env'))
            with quiet():
                self.assertEqual(coder.count_control('high'), client.CONTROL_UNKNOWN)
            self.assertEqual(captured, [])


# --- the coding stage ------------------------------------------------------------------------------------------------------

class RefusedCoder(f.FakeCoder):
    """A fake live coder whose every token count the API refused - ``refusal``, recorded as the live coder records it,
    and no number - and whose free control count answers ``control`` (a CountRefusal, None for a count, or
    client.CONTROL_UNKNOWN), each effort it was asked at in ``controls``."""

    def __init__(self, refusal_, control=None, **answers):
        super().__init__(**answers)
        self.refusal, self.control, self.controls = refusal_, control, []

    def count_input_tokens(self, request):
        self.counts.append(request)
        self.refused_count = self.refusal
        return None

    def count_control(self, effort):
        self.controls.append(effort)
        return self.control


class RefusedWithoutControl(f.FakeCoder):
    """A coder whose count was refused and which has no control count (an older fake, an evaluation coder)."""

    def __init__(self, refusal_, **answers):
        super().__init__(**answers)
        self.refusal = refusal_

    def count_input_tokens(self, request):
        self.counts.append(request)
        self.refused_count = self.refusal
        return None


class ControlCoder(f.FakeCoder):
    """A coder that counts as the fake does and answers its control count with ``control``."""

    def __init__(self, control=None, **answers):
        super().__init__(**answers)
        self.control, self.controls = control, []

    def count_control(self, effort):
        self.controls.append(effort)
        return self.control


def account_cases() -> list:
    """(name, the count's refusal, the control's answer or None, the hold, the refusal that decided) of every account
    refusal."""
    return [
        ('the key refused', refusal(401, 'authentication_error'), None, 'auth', 'count'),
        ('billing', refusal(402, 'billing_error'), None, 'quota', 'count'),
        ('no permission', refusal(403, 'permission_error'), None, 'permission', 'count'),
        ('the model not available to the account', refusal(404, 'not_found_error'), None, 'refused', 'count'),
        ('a 429 of an account type', refusal(429, 'billing_error'), None, 'quota', 'count'),
        ('the spend cap', refusal(429, 'rate_limit_error', client.SPEND_CAP_CODE), None, 'quota', 'count'),
        # R46-LENS-4: every spend-limit code the pinned SDK documents, the contract's among them
        ('the contract spend limit', refusal(429, 'rate_limit_error', 'contract_spend_limit_reached'), None, 'quota',
         'count'),
        ('a linked organization spend limit', refusal(402, 'billing_error', 'linked_organization_spend_limit_reached'),
         None, 'quota', 'count'),
        ('a 429 whose code names a spend limit and no type', refusal(429, '', 'enforced_spend_limit_reached'), None,
         'quota', 'count'),
        ('a 400 the control shares (no credit left)', refusal(400, 'invalid_request_error'),
         refusal(400, 'invalid_request_error', message='Your credit balance is too low (synthetic)'), 'account', 'control'),
        ('a 400 whose control is refused the key', refusal(400, 'invalid_request_error'),
         refusal(401, 'authentication_error'), 'auth', 'control'),
        ('a 400 whose control meets the spend cap', refusal(400, 'invalid_request_error'),
         refusal(429, 'rate_limit_error', client.SPEND_CAP_CODE), 'quota', 'control'),
        ('a 400 whose control meets the contract spend limit', refusal(400, 'invalid_request_error'),
         refusal(429, 'rate_limit_error', 'contract_spend_limit_reached'), 'quota', 'control'),
    ]


class AccountRefusalTests(CountCase):
    """The reader's count, refused: a hold and a run row of its own purpose, or today's busy."""

    def fresh(self, name):
        self.enc = f.encounter(self.ws, self.user, title=f'Synthetic {name}')
        self.rev = f.upload(self.enc, self.user)

    def provider_events(self):
        return [(event.event, event.data) for event in models.AuditEvent.objects.filter(
            encounter=self.enc, event__startswith='provider.').order_by('created_at', 'pk')]

    def test_each_account_refusal_holds_with_a_run_row_of_its_own_and_tells_the_member_coding_is_paused(self):
        for name, refused, control, reason, decided_by in account_cases():
            with self.subTest(case=name):
                self.fresh(name)
                coder = RefusedCoder(refused, control, **self.answers())
                round_ = self.run_round(coder)
                self.assertEqual((round_.state, round_.failure_kind, round_.error), (Round.FAILED, 'hold', HOLD_SENTENCE))
                self.assertEqual(coder.calls, [])  # nothing was sent
                (run,) = Run.objects.filter(encounter=self.enc)
                request = coder.counts[0]
                decided = control if decided_by == 'control' else refused
                self.assertEqual((run.purpose, run.state, run.sent, run.http_status, run.error),
                                 (jobs.COUNT_REFUSED, Run.NOT_SENT, False, decided.http_status, decided.detail))
                self.assertEqual((run.request_sha256, run.request_body, run.usage, run.endpoint, run.requested_model),
                                 (request.sha256, request.stored, {}, client.ENDPOINT, client.MODEL))
                self.assertEqual(run.scope, {'round': str(round_.pk), 'counted_for': jobs.READER, 'failure_kind': 'hold',
                                             'error_type': refused.error_type,
                                             'control': {'http_status': control.http_status,
                                                         'error_type': control.error_type} if control else None})
                self.assertEqual((jobs._held_cost(run), jobs.spent_usd(self.rev)), (0, 0))  # it costs nothing
                hold = Hold.objects.get(run=run)
                self.assertEqual((hold.reason, hold.http_status, hold.vendor_status, hold.violations),
                                 (reason, decided.http_status, decided.error_type, []))
                self.assertEqual(list(jobs.standing_holds()), [hold])
                counting = [('provider.counting', {'round': str(round_.pk), 'purpose': jobs.READER,
                                                   'request_sha256': request.sha256})]
                if control is not None:  # the control's own record, before it was asked (D4)
                    counting.append(('provider.counting', {'round': str(round_.pk), 'purpose': jobs.COUNT_CONTROL,
                                                           'request_sha256': client.control_sha256(EFFORT)}))
                self.assertEqual(self.provider_events(), counting + [(
                    'provider.count_failed', {'round': str(round_.pk), 'purpose': jobs.READER, 'hold': reason,
                                              'http_status': decided.http_status, 'error_type': decided.error_type})])
                self.assertEqual(coder.controls, [EFFORT] if control is not None else [])
                # while it stands, the next round fails fast with nothing counted; the operator's release, with a note,
                # ends it, and the member's Retry codes again (D39's trade, recorded by R46-7)
                again = RefusedCoder(refused, control, **self.answers())
                self.assertEqual(self.run_round(again).failure_kind, 'hold')
                self.assertEqual(again.counts, [])
                self.assertEqual(len(jobs.release_holds(user=self.user, note=NOTE)), 1)
        working = CountingCoderOk(**self.answers())
        self.fresh('after the release')
        self.assertEqual(self.run_round(working).state, Round.DONE)

    def test_anything_else_stays_todays_busy_with_no_hold_and_no_run_row(self):
        cases = [  # (name, the coder, whether the control is asked)
            ('a 400 whose control counts', RefusedCoder(refusal(400, 'invalid_request_error'), None), True),
            ('a 400 whose control cannot tell', RefusedCoder(refusal(400, 'invalid_request_error'),
                                                             client.CONTROL_UNKNOWN), True),
            ('a 400 whose control is overloaded', RefusedCoder(refusal(400, 'invalid_request_error'),
                                                               refusal(529, 'overloaded_error')), True),
            ('a 400 whose control is rate limited', RefusedCoder(refusal(400, 'invalid_request_error'),
                                                                 refusal(429, 'rate_limit_error')), True),
            ('a 400 whose control met a server error', RefusedCoder(refusal(400, 'invalid_request_error'),
                                                                    refusal(500, 'api_error')), True),
            ('a 400 whose coder has no control', RefusedWithoutControl(refusal(400, 'invalid_request_error')), False),
            ('a rate limit', RefusedCoder(refusal(429, 'rate_limit_error'), refusal(400, 'invalid_request_error')),
             False),
            # R46-LENS-5: a 429 with no error type - a body that is not the API's error, an edge's rate-limit page -
            # is no evidence of the account: busy, as every failed count was in release 4.5
            ('a 429 with no type', RefusedCoder(refusal(429, ''), refusal(400, 'invalid_request_error')), False),
            ('a 400 whose control met a 429 with no type', RefusedCoder(refusal(400, 'invalid_request_error'),
                                                                        refusal(429, '')), True),
            ('a ramp limit', RefusedCoder(refusal(429, 'rate_limit_error', 'ramp_limit_exceeded'),
                                          refusal(400, 'invalid_request_error')), False),
            ('an overload', RefusedCoder(refusal(529, 'overloaded_error'), refusal(400, 'invalid_request_error')),
             False),
            ('a server error', RefusedCoder(refusal(500, 'api_error'), refusal(400, 'invalid_request_error')), False),
            ("a count's 413", RefusedCoder(refusal(413, 'request_too_large'), refusal(400, 'invalid_request_error')),
             False),
            ('a 400 of another type', RefusedCoder(refusal(400, 'request_too_large'),
                                                   refusal(400, 'invalid_request_error')), False),
            ('no refusal recorded', RefusedCoder(None, refusal(400, 'invalid_request_error')), False),
        ]
        for name, coder, asked in cases:
            with self.subTest(case=name):
                self.fresh(name)
                for role, answer in self.answers().items():
                    coder.answers[role] = answer
                round_ = self.run_round(coder)
                self.assertEqual((round_.state, round_.failure_kind, round_.error),
                                 (Round.FAILED, 'busy', jobs.FAILURE_TEXT['busy']))
                self.assertEqual((coder.calls, Run.objects.filter(encounter=self.enc).exists(),
                                  jobs.standing_holds().exists()), ([], False, False))
                events = self.provider_events()
                self.assertEqual(events[-1], ('provider.count_failed', {'round': str(round_.pk),
                                                                         'purpose': jobs.READER}))  # today's row
                controls = [data for event, data in events if data.get('purpose') == jobs.COUNT_CONTROL]
                self.assertEqual((len(controls), getattr(coder, 'controls', [])),
                                 (1, [EFFORT]) if asked else (0, []))

    def test_a_hold_that_cannot_be_written_leaves_todays_busy(self):
        coder = RefusedCoder(refusal(401, 'authentication_error'), **self.answers())
        with quiet(), mock.patch.object(Hold.objects, 'create', side_effect=DatabaseError('synthetic: refused')):
            round_ = self.run_round(coder)
        self.assertEqual((round_.state, round_.failure_kind), (Round.FAILED, 'busy'))
        self.assertFalse(Run.objects.filter(encounter=self.enc).exists())  # the run row went with the hold
        self.assertFalse(jobs.standing_holds().exists())

    def test_the_control_counts_record_is_written_before_it_is_asked_and_without_it_nothing_is_asked(self):
        seen = []

        class Recording(RefusedCoder):
            def count_control(self, effort):
                seen.append(list(models.AuditEvent.objects.filter(event='provider.counting',
                                                                  data__purpose=jobs.COUNT_CONTROL)
                                 .values_list('data', flat=True)))
                return super().count_control(effort)
        coder = Recording(refusal(400, 'invalid_request_error'), refusal(400, 'invalid_request_error'),
                          **self.answers())
        round_ = self.run_round(coder)
        self.assertEqual(seen, [[{'round': str(round_.pk), 'purpose': jobs.COUNT_CONTROL,
                                  'request_sha256': client.control_sha256(EFFORT)}]])
        jobs.release_holds(user=self.user, note=NOTE)
        # the control's record cannot be written: the control is never asked, and today's busy stands (D4)
        self.fresh('no control record')
        coder = Recording(refusal(400, 'invalid_request_error'), refusal(400, 'invalid_request_error'),
                          **self.answers())
        real = jobs.audit.record

        def record(workspace, event, **data):
            if event == 'provider.counting' and data.get('purpose') == jobs.COUNT_CONTROL:
                raise DatabaseError('synthetic: the audit row could not be written')
            return real(workspace, event, **data)
        with quiet(), mock.patch.object(jobs.audit, 'record', side_effect=record):
            round_ = self.run_round(coder)
        self.assertEqual((round_.failure_kind, coder.controls, jobs.standing_holds().exists()), ('busy', [], False))

    def test_account_refusal_decides_from_status_type_and_code_alone(self):
        round_ = jobs.start_round(self.enc, self.rev, Round.UPLOAD, self.user)
        ask = dict(encounter=self.enc, round_=round_, purpose=jobs.READER, effort=EFFORT)
        for name, refused, control, reason, decided_by in account_cases():
            with self.subTest(case=name):
                coder = RefusedCoder(refused, control)
                decided = jobs.account_refusal(coder, refused, **ask)
                self.assertEqual(decided.reason, reason)
                self.assertEqual(decided.refusal, control if decided_by == 'control' else refused)
                self.assertEqual(decided.control, control)
        # the prose is never read: a 400 whose message says "credit" holds nothing without a refused control
        prose = refusal(400, 'invalid_request_error', message='Your credit balance is too low to access the API.')
        self.assertEqual(jobs.account_refusal(RefusedCoder(prose, None), prose, **ask).reason, '')
        self.assertEqual(jobs.account_refusal(RefusedWithoutControl(prose), prose, **ask).reason, '')
        quota = refusal(429, 'rate_limit_error', message='You have reached your specified API usage limits.')
        self.assertEqual(jobs.account_refusal(RefusedCoder(quota, None), quota, **ask).reason, '')

    def test_a_send_the_api_refused_with_a_400_is_the_accounts_only_when_its_control_is_refused_too(self):
        refused_send = client.status_outcome(status_error(anthropic.BadRequestError, 400, 'invalid_request_error',
                                                          'Your credit balance is too low (synthetic)'))
        self.assertEqual(refused_send.failure_kind, 'document')  # the send path's reading, before the account's check
        # the control refused too: the account's - a hold on the reader's own run, and the member told coding is paused
        coder = ControlCoder(refusal(400, 'invalid_request_error'), reader=refused_send)
        round_ = self.run_round(coder)
        self.assertEqual((round_.state, round_.failure_kind, round_.error), (Round.FAILED, 'hold', HOLD_SENTENCE))
        (run,) = Run.objects.filter(encounter=self.enc)
        self.assertEqual((run.purpose, run.state, run.sent, run.http_status, run.scope['failure_kind'],
                          run.scope['error_type']), (jobs.READER, Run.FAILED, True, 400, 'hold', 'invalid_request_error'))
        hold = Hold.objects.get()
        self.assertEqual((hold.run_id, hold.reason, hold.http_status, hold.vendor_status),
                         (run.pk, 'account', 400, 'invalid_request_error'))
        self.assertEqual(coder.controls, [EFFORT])
        names = [event for event, _ in self.provider_events()]
        self.assertEqual(names, ['provider.counting', 'provider.sending', 'provider.counting', 'provider.finished'])
        self.assertEqual(self.provider_events()[2][1], {'round': str(round_.pk), 'purpose': jobs.COUNT_CONTROL,
                                                        'request_sha256': client.control_sha256(EFFORT)})
        jobs.release_holds(user=self.user, note=NOTE)
        # a control that counts, or cannot tell, or a coder with none: the document's refusal, as today
        for name, coder in (('counts', ControlCoder(None, reader=refused_send)),
                            ('cannot tell', ControlCoder(client.CONTROL_UNKNOWN, reader=refused_send)),
                            ('no control', f.FakeCoder(reader=refused_send))):
            with self.subTest(control=name):
                self.fresh(name)
                round_ = self.run_round(coder)
                self.assertEqual((round_.failure_kind, round_.error),
                                 ('document', jobs.failure_text('document', SimpleNamespace(kind='pdf'))))
                self.assertFalse(jobs.standing_holds().exists())
        # a send's refusal of another kind is never put to the control
        for outcome in (client.status_outcome(status_error(anthropic.APIStatusError, 413, 'request_too_large')),
                        client.status_outcome(status_error(anthropic.RateLimitError, 429, 'rate_limit_error'))):
            with self.subTest(status=outcome.http_status):
                self.fresh(f'status {outcome.http_status}')
                coder = ControlCoder(refusal(400, 'invalid_request_error'), reader=outcome)
                self.assertNotEqual(self.run_round(coder).failure_kind, 'hold')
                self.assertEqual((coder.controls, jobs.standing_holds().exists()), ([], False))


class CountingCoderOk(f.FakeCoder):
    """The fake live coder, counting as ever (the recovery after a release)."""


# --- the other sends of a round: the specialty check and the answer step ---------------------------------------------------

class SpecialtyRefusalTests(CheckCase):
    def test_a_count_the_account_refused_in_the_specialty_check_holds_and_fails_the_round_as_held(self):
        held = self.document(GI_NOTE)
        fake = self.use(RefusedCoder(refusal(403, 'permission_error'), reader=f.succeeded(r.reader_message(r.READER)),
                                     checker=f.succeeded(r.checker_message(r.CHECKER))))
        self.run_next()
        round_ = self.round_of(held)
        self.assertEqual((round_.failure_kind, round_.error, fake.calls), ('hold', HOLD_SENTENCE, []))
        (run,) = Run.objects.filter(encounter=held)
        self.assertEqual((run.purpose, run.scope['counted_for']), (jobs.COUNT_REFUSED, fs.TEXT))
        self.assertEqual(Hold.objects.get(run=run).reason, 'permission')


@SHOW
class AnswerStepRefusalTests(StepCase):
    def test_a_count_the_account_refused_in_the_answer_step_ends_the_step_held_and_the_round_is_done(self):
        fake = self.fake(answer_finder=finder(), answer_checker=answer_checker())

        def count(request):
            if request.stored['system'] == fake_answers_finder_system():
                fake.refused_count = refusal(401, 'authentication_error')
                return None
            fake.refused_count = None
            return f.COUNTED
        fake.count_input_tokens = count
        round_, _ = self.code(fake)
        self.assertEqual((round_.state, round_.failure_kind, round_.error), (Round.DONE, '', ''))
        self.assertEqual(fake.roles(), ['reader', 'checker'])
        self.assertEqual(round_.answer_result['skipped'], 'hold')
        (run,) = Run.objects.filter(encounter=self.enc, purpose=jobs.COUNT_REFUSED)
        self.assertEqual((run.scope['counted_for'], run.scope['round']), (jobs.ANSWER_FINDER, str(round_.pk)))
        self.assertEqual(Hold.objects.get(run=run).reason, 'auth')


def fake_answers_finder_system():
    from studio.fable import answers
    return answers.FINDER_SYSTEM


# --- the bulk upload's date reads (bulk._send, the coding path's twin) ------------------------------------------------------

class CountedRefusedDateCoder(b.DateCoder):
    """The date reads' fake whose count the API refused for the account (``refusal``) and whose control answers
    ``control``."""

    def __init__(self, refusal_, control=None, **kwargs):
        super().__init__(counted=None, **kwargs)
        self.refusal, self.control, self.controls = refusal_, control, []

    def count_input_tokens(self, request):
        self.counts.append(request)
        self.refused_count = self.refusal
        return None

    def count_control(self, effort):
        self.controls.append(effort)
        return self.control


class ControlledDateCoder(b.DateCoder):
    def __init__(self, outcome, control=None, **kwargs):
        super().__init__(outcome, **kwargs)
        self.control, self.controls = control, []

    def count_control(self, effort):
        self.controls.append(effort)
        return self.control


class BulkRefusalTests(BulkCase):
    def test_a_date_reads_count_the_account_refused_is_held_and_never_read_again_in_a_loop(self):
        enc = self.uploaded(UNLABELLED)
        coder = self.use(CountedRefusedDateCoder(refusal(400, 'invalid_request_error'),
                                                 refusal(400, 'invalid_request_error')))
        job = jobs.claim_next()
        self.assertEqual(jobs.run_job(job).result, {'date': 'needs_person', 'reason': 'hold'})
        self.assertEqual(coder.sent, [])
        # read A's own refusal stopped the stage as a hold (bulk.STOPPING): read B was never tried, and nothing offers
        # the person a read again of a busy service while the hold stands
        self.assertEqual((self.date_read(enc)['reason'], self.date_read(enc).get('not_made'), len(coder.counts)),
                         ('hold', ['hold'], 1))
        (run,) = Run.objects.filter(encounter=enc)
        self.assertEqual((run.purpose, run.state, run.sent), (jobs.COUNT_REFUSED, Run.NOT_SENT, False))
        self.assertEqual(run.scope, {'date_read': str(enc.pk), 'job': str(job.pk), 'counted_for': bulk.DATE_READER,
                                     'failure_kind': 'hold', 'error_type': 'invalid_request_error',
                                     'control': {'http_status': 400, 'error_type': 'invalid_request_error'}})
        self.assertEqual(Hold.objects.get(run=run).reason, 'account')
        counting = models.AuditEvent.objects.filter(event='provider.counting').count()
        self.assertEqual(bulk.read_held_again(), 0)  # the hold stands: no read again, no count, no loop
        self.assertEqual(models.AuditEvent.objects.filter(event='provider.counting').count(), counting)
        # a rate limit stays busy, as today: no hold, no row
        jobs.release_holds(user=self.reviewer, note=NOTE)
        other = self.uploaded(UNLABELLED, batch=uuid.uuid4())
        self.use(CountedRefusedDateCoder(refusal(429, 'rate_limit_error'), refusal(400, 'invalid_request_error')))
        self.assertEqual(self.run_date().result['reason'], 'busy')
        self.assertFalse(Run.objects.filter(encounter=other).exists())
        self.assertFalse(jobs.standing_holds().exists())

    def test_a_date_read_the_api_refused_with_a_400_is_held_when_its_control_is_refused_too(self):
        enc = self.uploaded(UNLABELLED)
        refused_send = client.status_outcome(status_error(anthropic.BadRequestError, 400, 'invalid_request_error'))
        coder = self.use(ControlledDateCoder(refused_send, refusal(400, 'invalid_request_error')))
        self.assertEqual(self.run_date().result, {'date': 'needs_person', 'reason': 'hold'})
        self.assertEqual(self.date_read(enc).get('not_made'), ['hold'])  # the stage stopped at read A's hold
        run = Run.objects.get(encounter=enc, purpose=bulk.DATE_READER)
        self.assertEqual((run.scope['failure_kind'], Hold.objects.get().run_id), ('hold', run.pk))
        self.assertEqual(coder.controls, [run.scope['effort']])


# --- what the member and the operator read ---------------------------------------------------------------------------------

class WordsTests(SimpleTestCase):
    def test_the_member_is_told_coding_is_paused_in_plain_words_the_customer_scanner_accepts(self):
        self.assertEqual(jobs.FAILURE_TEXT['hold'], HOLD_SENTENCE)
        scanner = r.scan_customer()
        hits = [name for name, _severity, surfaces, regex in scanner.PATTERNS
                if surfaces & {'dom', 'json'} and regex.search(HOLD_SENTENCE)]
        self.assertEqual(hits, [])  # no "credit", no "token", no vendor, no HTTP status
        self.assertNotIn('busy', HOLD_SENTENCE)

    def test_the_new_purposes_and_reason_fit_their_columns_with_no_migration(self):
        self.assertLessEqual(len(jobs.COUNT_REFUSED), Run._meta.get_field('purpose').max_length)
        self.assertLessEqual(len(client.ACCOUNT), Hold._meta.get_field('reason').max_length)
        self.assertNotIn(jobs.COUNT_REFUSED, jobs.PURPOSES)  # never spent, settled or listed as a coding send
        self.assertEqual(operator.RUN_LABELS[jobs.COUNT_REFUSED], 'Token count refused')


class ConsoleHoldTests(ConsoleCase):
    def hold(self, refused=None, control=None):
        refused = refused or refusal(400, 'invalid_request_error')
        decided = control or refused
        run = Run.objects.create(
            encounter=self.enc, revision=self.enc.current_revision, provider=jobs.PROVIDER,
            adapter_version=jobs.ADAPTER_VERSION, request_sha256='a' * 64, request_body={}, contexts=[],
            state=Run.NOT_SENT, sent=False, http_status=decided.http_status, purpose=jobs.COUNT_REFUSED,
            scope={'round': str(self.round.pk), 'counted_for': jobs.READER, 'failure_kind': 'hold',
                   'error_type': refused.error_type,
                   'control': {'http_status': control.http_status, 'error_type': control.error_type} if control else None},
            error=decided.detail)
        return Hold.objects.create(reason='account' if control else 'auth', http_status=decided.http_status,
                                   vendor_status=decided.error_type, violations=[], run=run)

    def text(self, url):
        page = self.ops.get(url)
        self.assertEqual(page.status_code, 200, url)
        return ' '.join(re.sub(r'<[^>]+>', ' ', page.content.decode()).split())

    def test_the_hold_card_names_the_refused_count_and_the_accounts_words_and_explains_each_reason(self):
        self.hold(control=refusal(400, 'invalid_request_error', message='Your credit balance is too low (synthetic)'))
        index = self.text('/ops/')
        self.assertIn('Token count refused', index)
        self.assertIn('account', index)
        self.assertIn('invalid_request_error (HTTP 400): Your credit balance is too low (synthetic)', index)
        self.assertIn(LEGEND, index)
        self.assertIn(BOTH, index)
        self.assertIn('Release every standing hold', index)

    def test_a_count_refused_by_its_own_status_shows_no_api_words_on_the_index(self):
        # the vendor's error text of a request that carried the document is content (release 1, C2): the index shows
        # only the control's words, of a request with no document in it
        self.hold(refused=refusal(401, 'authentication_error', message='synthetic words of a counted request'))
        index = self.text('/ops/')
        self.assertIn('Token count refused', index)
        self.assertNotIn('synthetic words of a counted request', index)

    def test_every_console_page_says_coding_is_paused_while_a_hold_stands_and_none_after_the_release(self):
        # the re-attack's note (D1099): the banner's "which resumes both" says what the card says of it - unless
        # Dictation holds its own, released apart
        banner = ("Coding is paused, and so are Dictation's note sends: 1 standing hold(s). Every coding request and "
                  "every Dictation note send is refused until they are released on the Encounters page, which resumes "
                  'both, unless Dictation holds its own (released with manage dictation_hold --release).')
        self.assertIn('unless Dictation holds its own (released with manage dictation_hold --release)', BOTH)
        self.assertFalse(jobs.standing_holds().exists())
        pages = ('/ops/', f'/ops/encounters/{self.enc.pk}', '/ops/people', '/ops/spending', '/ops/activity')
        for url in pages:
            self.assertNotIn('Coding is paused', self.text(url), url)
        self.hold()
        for url in pages:
            with self.subTest(url=url):
                self.assertIn(banner, self.text(url))
        # what the words say: Dictation's note sends read the same holds (dictation.agents.steps; tests.test_dictation_steps)
        self.assertTrue(jobs.standing_holds().exists())
        response = self.ops.post('/ops/holds/release', {'note': NOTE})
        self.assertEqual(response.status_code, 303)
        for url in pages:
            self.assertNotIn('Coding is paused', self.text(url), url)
        self.assertFalse(jobs.standing_holds().exists())  # and the release resumes both


class InstallDocTests(SimpleTestCase):
    def test_install_md_says_what_a_standing_hold_pauses_names_the_reason_and_the_purpose_apart(self):
        # the clinical lens's R46-LENS-3: ops/INSTALL.md's R46-7 paragraph says that a standing hold pauses Dictation's
        # note sends too and that releasing it resumes both; it names the hold's reason ('account') and the run's
        # purpose ('count_refused') apart, and closes every parenthesis it opens
        said = ' '.join((Path(settings.BASE_DIR) / 'ops' / 'INSTALL.md').read_text(encoding='utf-8').split())
        start = said.index('Release 4.6 (R46-7):')
        paragraph = said[start:said.index('### Which image runs each in-image script', start)]
        for phrase in ("Dictation's note sends are paused too", "resumes coding and Dictation's note sends alike",
                       "whose hold's reason is `account`", 'a run of the purpose `count_refused`',
                       '`contract_spend_limit_reached`', 'A 429 with no error type'):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, paragraph)
        depth = 0
        for character in paragraph:
            depth += {'(': 1, ')': -1}.get(character, 0)
            self.assertGreaterEqual(depth, 0)
        self.assertEqual(depth, 0)
