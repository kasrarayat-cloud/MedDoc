"""An overload inside the note's stream counts at what the stream reported, never its worst case (FAIL3-R2-1 of
Dictation's refutation round 2; laneINT2/REVIEW-REPAIR-2.md).

The note writer streams (client.messages.stream). The API sends an overload inside a stream as an `event: error` after
its HTTP 200, and the SDK raises it as an APIStatusError whose status is the stream's, 200 (anthropic/_streaming.py;
studio.fable.client.status_outcome's own docstring). Repair 1 freed only an answered failure of status 400 or more, so
each such overload held its whole worst case ($1.336 at 32,000 tokens): two overloads and every later Try again ended
"ceiling" without a send. Now lane T's live writer records what the stream reported before its error event - the
message snapshot's usage, or zero tokens when no message_start arrived - and the run counts at that priced cost.

The real SDK over an in-memory transport (nothing leaves the process: a closed local base URL, a synthetic key, the
credentials loader replaced), the real LiveNoteWriter, lane T's stage, lane W's settle and held_units. Synthetic data
only; no network and no AI call."""
import json
import logging
from unittest import mock

import anthropic
import httpx2

from dictation import jobs as dictation_jobs
from dictation.note import request as note_request
from dictation.note import stage
from studio.fable import client as fable_client
from studio.fable import pricing
from tests import test_dictation_stage as stage_tests
from tests.test_dictation_note_request import SYNTHETIC_CREDENTIALS


def sse(events):
    return ''.join(f'event: {name}\ndata: {json.dumps(data)}\n\n' for name, data in events).encode('utf-8')


OVERLOAD = ('error', {'type': 'error', 'error': {'type': 'overloaded_error', 'message': 'Overloaded'}})
START = ('message_start', {'type': 'message_start', 'message': {
    'id': 'msg_synthetic', 'type': 'message', 'role': 'assistant', 'model': 'claude-fable-5-2', 'content': [],
    'stop_reason': None, 'stop_sequence': None, 'usage': {'input_tokens': 5000, 'output_tokens': 1}}})
BLOCK = ('content_block_start', {'type': 'content_block_start', 'index': 0,
                                 'content_block': {'type': 'text', 'text': ''}})
DELTA = ('content_block_delta', {'type': 'content_block_delta', 'index': 0,
                                 'delta': {'type': 'text_delta', 'text': '{"template_fit"'}})


def in_memory_sdk(calls, answer):
    def handler(http_request):
        if http_request.url.path.endswith('/count_tokens'):
            calls.append('count')
            return httpx2.Response(200, json={'input_tokens': 5000})
        calls.append('stream')
        return answer()

    def sdk(**kwargs):
        kwargs['base_url'] = 'http://127.0.0.1:9'
        return anthropic.Anthropic(http_client=httpx2.Client(transport=httpx2.MockTransport(handler)), **kwargs)
    return sdk


def streamed(events):
    return lambda: httpx2.Response(200, headers={'content-type': 'text/event-stream'}, content=sse(events))


class InStreamOverloadTests(stage_tests.StageCase):

    def attempts(self, answer, count=4):
        """``count`` sends of the dictation's note, the doctor's Try again before each after the first; their failure
        kinds and the calls that reached the transport."""
        calls = []
        writer = note_request.LiveNoteWriter(credentials_file='(synthetic: the loader is replaced)', read_timeout=5,
                                             sdk=in_memory_sdk(calls, answer))
        kinds = []
        quiet = logging.root.manager.disable
        logging.disable(logging.CRITICAL)
        try:
            with mock.patch.object(fable_client.fable_credentials, 'load', return_value=SYNTHETIC_CREDENTIALS):
                for attempt in range(count):
                    if attempt:
                        self.back_to_writing()
                    job = self.job if attempt == 0 else self.job_for(self.dictation)
                    kinds.append(self.run_stage(writer, job).failure_kind)
        finally:
            logging.disable(quiet)
        return kinds, calls

    def assertEveryRunHolds(self, units, usage, basis):
        runs = list(self.note_runs())
        self.assertEqual(len(runs), 4)
        for run in runs:
            with self.subTest(run=run.pk):
                self.assertEqual((run.state, run.outcome, run.http_status, run.sent), ('failed', 'busy', 200, True))
                self.assertEqual(run.usage, usage)
                self.assertEqual(run.usage_basis, basis)
                self.assertEqual(dictation_jobs.held_units(run), units)
        self.assertEqual(dictation_jobs.spent_units(self.dictation), 4 * units)

    def test_an_overload_after_message_start_counts_at_the_usage_the_stream_reported(self):
        kinds, calls = self.attempts(streamed([START, OVERLOAD]))
        self.assertEqual(kinds, [stage.BUSY] * 4, 'every Try again is sent: the overloads did not end the budget')
        self.assertEqual(calls.count('stream'), 4)
        reported = {'input_tokens': 5000, 'output_tokens': 1}
        units = note_request.usd_units(pricing.cost_usd(reported))
        self.assertGreater(units, 0)
        self.assertLess(units, note_request.usd_units(note_request.worst_case_usd(5000)) // 20)
        self.assertEveryRunHolds(units, reported, 'the usage the stream reported before its error event')

    def test_an_overload_after_streamed_text_holds_its_worst_case_its_output_being_unreported(self):
        # a text delta moves no usage count: what the writer wrote before the error is not known, so the run counts
        # at its worst case (SPEC 3.10's reading of an unknown cost) - the one shape still held whole (named residual)
        kinds, calls = self.attempts(streamed([START, BLOCK, DELTA, OVERLOAD]), count=1)
        self.assertEqual(kinds, [stage.BUSY])
        [run] = self.note_runs()
        self.assertEqual((run.usage, run.cost_units), ({}, None))
        self.assertEqual(dictation_jobs.held_units(run), run.worst_case_units)

    def test_an_error_event_before_anything_was_streamed_holds_nothing(self):
        kinds, calls = self.attempts(streamed([OVERLOAD]))
        self.assertEqual(kinds, [stage.BUSY] * 4)
        self.assertEqual(calls.count('stream'), 4)
        self.assertEveryRunHolds(0, dict(note_request.NOTHING_STREAMED),
                                 'the usage the stream reported before its error event')

    def test_control_an_http_529_holds_nothing_and_records_no_usage(self):
        kinds, calls = self.attempts(lambda: httpx2.Response(529, json=OVERLOAD[1]))
        self.assertEqual(kinds, [stage.BUSY] * 4)
        runs = list(self.note_runs())
        self.assertEqual([(run.http_status, run.usage, dictation_jobs.held_units(run)) for run in runs],
                         [(529, {}, 0)] * 4)
