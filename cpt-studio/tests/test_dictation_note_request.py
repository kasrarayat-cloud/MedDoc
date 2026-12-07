"""What the note writer is sent, pinned (lane T, T2; DS-22 as revision 5 shrinks it; V1-D-8, V1-D-21, V1-D-23, V1-D-26).

As tests/test_request_identity.py pins the coder's requests, this module pins the note writer's, three ways:
1. The request of a fixed synthetic dictation: its sha256 (the stored request's identity and replay key), the system
   text's, the template text's and the transcript document's, under each template. The answer schema here is this
   module's own literal (SCHEMA_FOR, SPEC 3.6's schema less revision 5's cuts) standing in for lane N's, so the pin
   holds lane T's part of the request; INT's must-run block adds the product request's pin once lane N's schema is in.
2. The wire: the real anthropic==2.11.0 SDK over an in-memory httpx2.MockTransport (nothing leaves the process; the
   key is synthetic and the credentials loader replaced) - the NON-beta count_tokens and stream, no anthropic-beta
   header, output_config.format sent as built, one send even when the answer invites a retry (max_retries=0).
3. What must never be in it, by structure and by canaries: no forbidden key at any depth; no typed field, name to
   print, practice name, machine transcript, speaking cue, label, reason line or Dictate-screen line.

A failure in the pins is the alarm working: what the note writer is sent changes only through the clinical generation
path's refutation pass (AGENTS.md), never by re-pinning to make a test pass.
"""
from __future__ import annotations

import hashlib
import json
import logging
import re
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import anthropic
import httpx2
from django.conf import settings
from django.test import SimpleTestCase, TestCase, override_settings

from dictation import library
from dictation import models as dm
from dictation.note import prompt
from dictation.note import request as note_request
from studio.fable import client as fable_client
from tests import dictation_support as ds

# The fixed synthetic dictation the pins are taken over (made up; no patient, no number that could be one).
FIXED_SEGMENTS = (
    'Procedure was a colonoscopy with cold snare polypectomy.',
    'Um, the scope was advanced to the cecum.',
    'A six millimeter polyp in the sigmoid colon was removed with a cold snare.',
    'There were no complications.',
)
# Revision 5's own words, held here as literals (independent of dictation.note.prompt's constants).
REV5_FIT_SENTENCE = (
    '`fits` is false when the dictation reports a procedure this template does not cover: in place of this template\'s '
    'procedure, or beside it as a second full report (that procedure\'s own extent, findings and specimens). Any lesser '
    'words about the session\'s other procedure leave `fits` true: naming it, pointing to its note (its sedation '
    'included), or its findings, actions or plan said in passing, as in an impression or a recommendation. Name in '
    '`better_template` the other template only if it covers exactly what was dictated.')
REV5_SEDATION_POINTER = (
    'a sentence saying the sedation is documented in, or is as for, the other procedure\'s note of this session gives '
    '`sedation_time` no times: it is answered `not_dictated`, never `dictated` or `not_applicable`')
REV5_ORGAN = ('an organ said on its own opens the sentence of the finding after it, as one run, and is not set aside as a '
              'spoken heading')

# The pins (measured on lane T's first T2 commit; see the module's docstring; re-measured for D562, when a
# gastroenterology practice was offered the general set too: its requests name those templates as the others).
PINNED = {
    'gi.colonoscopy@1': {'request': '5c3a54c1ca6a4c0add30f66773b8daf89267dd6615770fcf2edd2c80dfc04b25',
                         'template_text': 'f18d8fa77669ee0299200bbb1b584d790d894254edce7c041b204a509bc032ea'},
    'gi.egd@1': {'request': '48ed498ce8dac158c3558a707713dd2fadc8bc63f11f8145fd0c3edc363f1929',
                 'template_text': '30398a660189f4df0f1112d2018b4cba24adecc54c4bdce1b05f7c472e5581f9'},
}
SYSTEM_SHA256 = '1e64128071f9dfe2959fcd699ac88f0eee5bcb152ebea81bca23c70a8208f1bd'
DOCUMENT_SHA256 = 'cbf2c1fbdc4d2427c56cc01b39b760841a1f303aa5c44ac32ffddb3d9ddc1ae6'
# the bodies the real SDK (anthropic 2.11.0, httpx2 2.16.2) sends for the colonoscopy request: count, then stream
WIRE = {'count': 'f270ef9c3b2c24d0961d1fa03b882e39fbf49b643fd1c9127155d9f6e152833f',
        'send': '3fa2019126ccf6a939b554e50353ffafae7b1753abeae447f0a7f8d11d5f921a'}


def SCHEMA_FOR(template, other_ids):
    """SPEC 3.6's answer schema less revision 5's cuts (no wording, group, group_sources or turned_off_section;
    better_template's enum the other enabled ids only), built per template: lane N's answer_schema's stand-in here."""
    source = {'type': 'object', 'additionalProperties': False, 'required': ['segment', 'words'],
              'properties': {'segment': {'type': 'string'}, 'words': {'type': 'string'}}}
    sources = {'type': 'array', 'items': {'$ref': '#/$defs/source'}}
    return {
        'type': 'object', 'additionalProperties': False, 'required': ['template_fit', 'sections', 'facts', 'set_aside'],
        '$defs': {'source': source},
        'properties': {
            'template_fit': {'type': 'object', 'additionalProperties': False,
                             'required': ['fits', 'better_template', 'why'],
                             'properties': {'fits': {'type': 'boolean'},
                                            'better_template': {'type': 'string', 'enum': [''] + list(other_ids)},
                                            'why': {'type': 'string'}}},
            'sections': {'type': 'array', 'items': {
                'type': 'object', 'additionalProperties': False, 'required': ['section', 'items'],
                'properties': {
                    'section': {'type': 'string', 'enum': [section.key for section in template.sections]},
                    'items': {'type': 'array', 'items': {
                        'type': 'object', 'additionalProperties': False, 'required': ['sentences'],
                        'properties': {'sentences': {'type': 'array', 'items': {
                            'type': 'object', 'additionalProperties': False, 'required': ['text', 'sources'],
                            'properties': {'text': {'type': 'string'},
                                           'sources': {**sources, 'minItems': 1}}}}}}}}}},
            'facts': {'type': 'array', 'items': {
                'type': 'object', 'additionalProperties': False,
                'required': ['fact', 'item', 'status', 'sources', 'missing'],
                'properties': {'fact': {'type': 'string', 'enum': [fact.key for fact in template.facts]},
                               'item': {'type': 'integer'},
                               'status': {'type': 'string',
                                          'enum': ['dictated', 'partly', 'not_dictated', 'not_applicable']},
                               'sources': sources, 'missing': {'type': 'string'}}}},
            'set_aside': {'type': 'array', 'items': {
                'type': 'object', 'additionalProperties': False, 'required': ['segment', 'words', 'why', 'kept_as'],
                'properties': {'segment': {'type': 'string'}, 'words': {'type': 'string'},
                               'why': {'type': 'string', 'enum': ['filler', 'spoken_command', 'self_correction',
                                                                  'repetition', 'not_for_the_note', 'identifier',
                                                                  'other']},
                               'kept_as': sources}}},
        },
    }


def READ_ANSWER(raw):
    """lane N's read_answer's stand-in: strict JSON, an object holding the schema's four keys."""
    answer = json.loads(raw)
    if not isinstance(answer, dict) or set(answer) != {'template_fit', 'sections', 'facts', 'set_aside'}:
        raise ValueError('not an answer')
    return answer


# The fixed dictations are a gastroenterology practice's: what it is offered is what its request names (D562).
CATEGORY = 'gastroenterology'


def other_ids(template):
    """The ids of the other templates a gastroenterology practice is offered: GI's other one, then the general set."""
    return [other.id for other in library.other_templates(template, CATEGORY)]


def fixed_request(template_ref='gi.colonoscopy@1', segments=FIXED_SEGMENTS):
    template = library.load(*_split(template_ref))
    others = library.other_templates(template, CATEGORY)
    return note_request.build(template, others, list(segments), SCHEMA_FOR(template, [o.id for o in others]))


def _split(ref):
    template_id, version = ref.split('@')
    return template_id, int(version)


def sha(text) -> str:
    return hashlib.sha256(text.encode('utf-8') if isinstance(text, str) else text).hexdigest()


@contextmanager
def n_stand_ins():
    """Lane N's answer_schema and read_answer, replaced by this module's stand-ins while lane N's are still lane F's
    stubs; once lane N's bodies are merged, the real ones run."""
    from dictation.note import schema as note_schema
    try:
        note_schema.answer_schema(library.load('gi.colonoscopy', 1), ('gi.egd',))
        stubbed = False
    except NotImplementedError:
        stubbed = True
    if not stubbed:
        yield False
        return
    with mock.patch.object(note_schema, 'answer_schema', SCHEMA_FOR), \
            mock.patch.object(note_schema, 'read_answer', READ_ANSWER):
        yield True


# --- 1. the pinned request ----------------------------------------------------------------------------------------

class TheRequestIsPinnedTests(SimpleTestCase):
    def test_the_request_of_a_fixed_synthetic_dictation_is_pinned(self):
        self.assertEqual(sha(prompt.NOTE_SYSTEM), SYSTEM_SHA256)
        for ref, pins in PINNED.items():
            with self.subTest(template=ref):
                request = fixed_request(ref)
                self.assertEqual(sha(note_request.canonical(request.params)), request.sha256)  # stored == sent
                self.assertEqual(sha(request.params['messages'][0]['content'][0]['text']), pins['template_text'])
                self.assertEqual(sha(request.params['messages'][0]['content'][1]['source']['data']), DOCUMENT_SHA256)
                self.assertEqual(request.text_sha256, DOCUMENT_SHA256)
                self.assertEqual(request.sha256, pins['request'])

    def test_exactly_the_five_keys_as_spec_3_6_gives_them(self):
        request = fixed_request()
        params = request.params
        self.assertEqual(sorted(params), sorted(note_request.REQUEST_KEYS))
        self.assertEqual(note_request.forbidden_keys_in(params), [])
        self.assertEqual((params['model'], params['max_tokens']), (fable_client.MODEL, 32_000))
        self.assertEqual(params['model'], 'claude-fable-5-2')
        self.assertEqual(params['output_config']['effort'], 'high')
        self.assertEqual(params['output_config']['format']['type'], 'json_schema')
        template = library.load('gi.colonoscopy', 1)
        self.assertEqual(params['output_config']['format']['schema'], SCHEMA_FOR(template, other_ids(template)))
        self.assertEqual(sorted(params['output_config']), ['effort', 'format'])
        [message] = params['messages']
        self.assertEqual(message['role'], 'user')
        kinds = [block['type'] for block in message['content']]
        self.assertEqual(kinds, ['text', 'document', 'text'])
        document = message['content'][1]
        self.assertEqual(document, {'type': 'document', 'title': 'Dictation', 'source': {
            'type': 'text', 'media_type': 'text/plain', 'data': document['source']['data']}})  # no citations key
        self.assertEqual(message['content'][2], {'type': 'text', 'text': 'Write the draft note for this dictation.'})
        self.assertEqual(params['system'], prompt.NOTE_SYSTEM)
        self.assertEqual(request.other_template_ids,
                         ('gi.egd',) + tuple(template_id for template_id, _ in library.GENERAL_SET))
        self.assertEqual((request.template_ref, request.template_sha256), ('gi.colonoscopy@1', template.sha256))

    def test_the_transcript_is_one_labelled_segment_per_line(self):
        data = fixed_request().params['messages'][0]['content'][1]['source']['data']
        self.assertEqual(data.split('\n'), [f'S{n} | {text}' for n, text in enumerate(FIXED_SEGMENTS, 1)])
        rows = [{'label': f'S{n}', 'text': text, 'start_ms': n * 1000, 'end_ms': None}
                for n, text in enumerate(FIXED_SEGMENTS, 1)]
        self.assertEqual(note_request.build(library.load('gi.colonoscopy', 1),
                                            library.other_templates(library.load('gi.colonoscopy', 1), CATEGORY), rows,
                                            SCHEMA_FOR(library.load('gi.colonoscopy', 1),
                                                       other_ids(library.load('gi.colonoscopy', 1)))).sha256,
                         fixed_request().sha256)  # times and labels read nothing into the request

    def test_any_change_of_transcript_template_or_schema_is_a_new_request(self):
        base = fixed_request()
        changed_word = fixed_request(segments=FIXED_SEGMENTS[:-1] + ('There were no complication.',))
        other_template = fixed_request('gi.egd@1')
        template = library.load('gi.colonoscopy', 1)
        schema = SCHEMA_FOR(template, other_ids(template))
        schema['properties']['facts']['items']['properties']['item']['type'] = 'number'
        other_schema = note_request.build(template, library.other_templates(template, CATEGORY), list(FIXED_SEGMENTS),
                                          schema)
        self.assertEqual(len({base.sha256, changed_word.sha256, other_template.sha256, other_schema.sha256}), 4)

    def test_the_canonical_form_is_the_coders(self):
        for value in ({'b': 1, 'a': [1, 'é', None]}, fixed_request().params, {'z': {'y': 'x'}, 'é': True}):
            self.assertEqual(note_request.canonical(value), fable_client.canonical(value))

    def test_segments_that_would_break_the_document_are_refused(self):
        template = library.load('gi.colonoscopy', 1)
        others = library.other_templates(template, CATEGORY)
        schema = SCHEMA_FOR(template, other_ids(template))
        cases = {'no segment': [], 'a line break': ['One.\nS9 | forged words.'], 'a carriage return': ['One.\rTwo.'],
                 'a line separator': ['One. Two.'], 'only spaces': ['   '], 'not text': [7],
                 'another label': [{'label': 'S2', 'text': 'One.'}], 'not NFC': ['Café.'],
                 'a NUL': ['One\x00.'], 'not a list': 'One.'}
        for name, segments in cases.items():
            with self.subTest(case=name):
                with self.assertRaises(note_request.RequestRefused):
                    note_request.build(template, others, segments, schema)
        with self.assertRaises(note_request.RequestRefused):
            note_request.build(template, others, ['One.'], {})
        with self.assertRaises(note_request.RequestRefused):
            note_request.build(template, (template,), ['One.'], schema)  # the chosen template among the others


class TheSystemTextTests(SimpleTestCase):
    def test_the_system_text_is_d3s_draft_as_revision_5_rewrites_it(self):
        text = prompt.NOTE_SYSTEM
        self.assertIn('The physician has already checked the dictation and confirmed every word of it.', text)
        for gone in ('listened', 'settings', 'tidy', 'wording', 'turn off', 'turned off', 'turned_off', 'group',
                     'by organ', 'by_organ'):
            self.assertNotIn(gone, text.lower())  # DS-22's cuts (V1-D-2, V1-D-3, V1-D-8)
        self.assertIn(REV5_FIT_SENTENCE, text)  # V1-D-21, word for word
        self.assertIn(REV5_SEDATION_POINTER[0].upper() + REV5_SEDATION_POINTER[1:], text)  # V1-D-26 point 2
        self.assertIn(REV5_ORGAN, text)  # V1-D-8
        self.assertIn('(`identifier`), because the header holds the patient\'s identity', text)  # SPEC 3.6 (a)
        self.assertIn('Answer a finding fact once for each numbered item of its section.', text)  # SPEC 3.6 (c)
        self.assertIn('Each sentence is one run of the dictation', text)  # N15
        self.assertIn('For each fact the template lists', text)
        self.assertIn('Do not mention artificial intelligence, models, software or vendors.', text)
        # each set-aside reason the schema's enum allows, and only those, is named
        for reason in ('filler', 'spoken_command', 'self_correction', 'repetition', 'not_for_the_note', 'identifier',
                       'other'):
            self.assertIn(f'`{reason}`', text)
        self.assertEqual(prompt.NOTE_SYSTEM_VERSION, 'note-system@1')

    def test_no_vendor_model_or_software_name_in_what_is_sent(self):
        request = fixed_request()
        sent_words = (prompt.NOTE_SYSTEM + '\n' + request.params['messages'][0]['content'][0]['text']).lower()
        for name in ('anthropic', 'claude', 'fable', 'elevenlabs', 'eleven labs', 'scribe', 'quillmd', 'openai', 'gpt',
                     'artificial intelligence system'):
            self.assertIsNone(re.search(rf'\b{re.escape(name)}\b', sent_words), name)
        self.assertIsNotNone(re.search(r'\bvendors\b', sent_words))  # the control: the search finds a word there

    def test_the_template_text_carries_sections_facts_and_the_other_template_and_nothing_else(self):
        for ref in ('gi.colonoscopy@1', 'gi.egd@1'):
            template = library.load(*_split(ref))
            others = library.other_templates(template, CATEGORY)
            text = prompt.template_text(template, others)
            with self.subTest(template=ref):
                for section in template.sections:
                    self.assertIn(f'{section.key} | {section.title} | exact | '
                                  f'{"required" if section.required else "optional"} | {section.shape} | '
                                  f'{section.instruct}', text)
                for fact in template.facts:
                    self.assertIn(f'{fact.key} | {fact.scope} | {fact.section} | {fact.ask} | {fact.applies or "-"}',
                                  text)
                # GI's other one, then the general set (D562): one line each under "The other templates:"
                self.assertEqual([other.id for other in others][1:], [i for i, _ in library.GENERAL_SET])
                self.assertIn('\nThe other templates:\n', text)
                for other in others:
                    self.assertIn(f'\n{other.id} | {other.title} | printed as "{other.print_title}"', text)
                # what the writer does not need is not sent: cues, reasons, the Dictate lines, the sedation answer
                for unsent in ([section.speak for section in template.sections] + [fact.why for fact in template.facts]
                               + list(template.dictate_lines)
                               + [template.sedation_elsewhere.choice, template.sedation_elsewhere.line]):
                    self.assertNotIn(unsent, text)
                for field in library.TYPED_FIELDS:
                    if '_' in field:  # the identifiers; "patient" and "insurance" are words a question may use
                        self.assertNotIn(field, text)
                self.assertEqual(len(text.split('\n')),
                                 3 + len(template.sections) + 2 + len(template.facts) + 2 + len(others))


# --- 2. the wire ---------------------------------------------------------------------------------------------------

SYNTHETIC_CREDENTIALS = SimpleNamespace(api_key='synthetic-key-for-the-note-wire-pin-not-a-credential',
                                        workspace_id='')


def on_the_wire(request, answer=None):
    """What the real SDK puts on the wire for ``request`` through LiveNoteWriter - the coder's client construction, the
    non-beta token count, then the non-beta stream - over an in-memory transport that answers 400 (or as ``answer``
    does). Nothing leaves the process: the base URL is a closed local port as a second guard, the key is synthetic and
    the credentials loader is replaced. ([(method and path, headers, body) of each HTTP request], count, outcome)."""
    captured = []

    def handler(http_request):
        captured.append(http_request)
        if answer is not None:
            return answer(http_request)
        return httpx2.Response(400, json={'type': 'error', 'error': {'type': 'invalid_request_error',
                                                                    'message': 'in memory: nothing was sent'}})

    def sdk(**kwargs):
        kwargs['base_url'] = 'http://127.0.0.1:9'
        return anthropic.Anthropic(http_client=httpx2.Client(transport=httpx2.MockTransport(handler)), **kwargs)

    writer = note_request.LiveNoteWriter(credentials_file='(synthetic: the loader is replaced)', read_timeout=5,
                                         sdk=sdk)
    quiet = logging.root.manager.disable
    logging.disable(logging.CRITICAL)
    try:
        with mock.patch.object(fable_client.fable_credentials, 'load', return_value=SYNTHETIC_CREDENTIALS):
            counted = writer.count_input_tokens(request)
            outcome = writer.send(request)
    finally:
        logging.disable(quiet)
    wire = [(f'{sent.method} {sent.url.raw_path.decode()}', sent.headers, json.loads(sent.content)) for sent in captured]
    return wire, counted, outcome


class TheWireTests(SimpleTestCase):
    def test_the_real_sdk_sends_the_non_beta_count_and_stream_with_the_format_as_built(self):
        request = fixed_request()
        wire, counted, outcome = on_the_wire(request)
        self.assertEqual((counted, outcome.state, outcome.http_status), (None, 'failed', 400))
        self.assertEqual([where for where, _, _ in wire], ['POST /v1/messages/count_tokens', 'POST /v1/messages'])
        for _, headers, _ in wire:
            self.assertNotIn('anthropic-beta', headers)  # no beta, so no beta header (the coder sends two)
            self.assertEqual(headers['anthropic-version'], '2026-10-21')  # the coder's, as its wire pin holds it
            self.assertIn(SYNTHETIC_CREDENTIALS.api_key, headers['authorization'])  # the key the loader handed over
        (_, _, count_body), (_, _, send_body) = wire
        self.assertEqual(count_body, {key: request.params[key] for key in ('model', 'system', 'messages',
                                                                           'output_config')})
        self.assertEqual(send_body, {**request.params, 'stream': True})  # exactly the request, streamed
        self.assertEqual(send_body['output_config']['format'], request.params['output_config']['format'])
        self.assertEqual(count_body['output_config']['format'], request.params['output_config']['format'])
        self.assertEqual(sha(note_request.canonical(count_body)), WIRE['count'])
        self.assertEqual(sha(note_request.canonical(send_body)), WIRE['send'])

    def test_a_retryable_answer_and_a_timeout_leave_one_count_and_one_send(self):
        request = fixed_request()

        def overloaded(http_request):
            return httpx2.Response(529, json={'type': 'error', 'error': {'type': 'overloaded_error',
                                                                         'message': 'in memory'}})

        def timed_out(http_request):
            raise httpx2.ReadTimeout('in memory', request=http_request)

        for answer, state in ((overloaded, 'failed'), (timed_out, 'unknown')):
            with self.subTest(answer=answer.__name__):
                wire, counted, outcome = on_the_wire(request, answer)
                self.assertEqual([where for where, _, _ in wire], ['POST /v1/messages/count_tokens',
                                                                   'POST /v1/messages'])
                self.assertIsNone(counted)
                self.assertEqual(outcome.state, state)

    def test_a_streamed_answer_is_read_as_the_final_message(self):
        request = fixed_request()
        answer_text = json.dumps({'template_fit': {'fits': True, 'better_template': '', 'why': ''}, 'sections': [],
                                  'facts': [], 'set_aside': []})
        events = [
            ('message_start', {'type': 'message_start', 'message': {
                'id': 'msg_synthetic', 'type': 'message', 'role': 'assistant', 'model': 'claude-fable-5-2',
                'content': [], 'stop_reason': None, 'stop_sequence': None,
                'usage': {'input_tokens': 1200, 'output_tokens': 1}}}),
            ('content_block_start', {'type': 'content_block_start', 'index': 0,
                                     'content_block': {'type': 'text', 'text': ''}}),
            ('content_block_delta', {'type': 'content_block_delta', 'index': 0,
                                     'delta': {'type': 'text_delta', 'text': answer_text}}),
            ('content_block_stop', {'type': 'content_block_stop', 'index': 0}),
            ('message_delta', {'type': 'message_delta', 'delta': {'stop_reason': 'end_turn', 'stop_sequence': None},
                               'usage': {'output_tokens': 40}}),
            ('message_stop', {'type': 'message_stop'}),
        ]
        stream = ''.join(f'event: {name}\ndata: {json.dumps(data)}\n\n' for name, data in events).encode('utf-8')

        def answer(http_request):
            if http_request.url.path.endswith('/count_tokens'):
                return httpx2.Response(200, json={'input_tokens': 1234})
            return httpx2.Response(200, headers={'content-type': 'text/event-stream'}, content=stream)

        wire, counted, outcome = on_the_wire(request, answer)
        self.assertEqual(counted, 1234)
        self.assertEqual((outcome.state, outcome.sent, outcome.stop_reason), ('succeeded', True, 'end_turn'))
        self.assertEqual(note_request.answer_text(outcome.message), answer_text)


class TheFakeSdkRecordsTheNonBetaCallTests(SimpleTestCase):
    def test_the_count_and_the_send_go_to_messages_never_to_beta(self):
        calls = []

        class Stream:
            request_id = 'req_synthetic'

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def get_final_message(self):
                return SimpleNamespace(model_dump=lambda mode: {
                    'id': 'msg_synthetic', 'model': 'claude-fable-5-2', 'stop_reason': 'end_turn',
                    'content': [{'type': 'text', 'text': '{}'}], 'usage': {'input_tokens': 10, 'output_tokens': 2}})

        class Messages:
            def stream(self, **params):
                calls.append(('messages.stream', params))
                return Stream()

            def count_tokens(self, **params):
                calls.append(('messages.count_tokens', params))
                return SimpleNamespace(input_tokens=777)

        class FakeSdk:
            def __init__(self, **kwargs):
                calls.append(('client', kwargs))
                self.messages = Messages()

            @property
            def beta(self):
                calls.append(('beta', None))
                raise AssertionError('the note writer never uses the beta namespace')

        request = fixed_request()
        writer = note_request.LiveNoteWriter(sdk=FakeSdk)
        with mock.patch.object(fable_client.fable_credentials, 'load', return_value=SYNTHETIC_CREDENTIALS):
            self.assertEqual(writer.count_input_tokens(request), 777)
            outcome = writer.send(request)
        self.assertEqual(outcome.state, 'succeeded')
        names = [name for name, _ in calls]
        self.assertEqual(names, ['client', 'messages.count_tokens', 'client', 'messages.stream'])
        self.assertNotIn('beta', names)
        for name, kwargs in calls:
            if name == 'client':
                self.assertEqual(kwargs['max_retries'], 0)  # the SDK client sends nothing again by itself
        count_params = calls[1][1]
        self.assertEqual(sorted(key for key in count_params if key != 'timeout'),
                         ['messages', 'model', 'output_config', 'system'])
        self.assertEqual(calls[3][1], request.params)


# --- 3. what must never be in it: canaries -----------------------------------------------------------------------

@override_settings(DICTATION='on')
class CanaryTests(TestCase):
    def test_no_typed_field_name_to_print_practice_name_or_machine_words_reach_the_request(self):
        canaries = {'patient': 'ZZPATIENTZZ Canary', 'date_of_birth': '1931-02-03', 'date_of_service': '2027-03-04',
                    'place_of_service': 'Canary Place Of Service', 'insurance': 'canaryinsurance',
                    'referring_clinician': 'Dr Canary Referrer'}
        practice = ds.practice('Canary Practice Name')
        _, membership = ds.reviewer(practice, name_to_print='Dr Canary Signer',
                                    username='canary-username', display_name='Canary Display Name')
        dictation = ds.dictation(membership, state=dm.Dictation.WRITING, typed=canaries)
        dm.TranscriptVersion.objects.create(
            dictation=dictation, kind=dm.TranscriptVersion.MACHINE, text='machinecanary words',
            words=[{'text': 'machinecanary'}], segments=[{'text': 'machinecanary words.'}], sha256=ds.sha('m'))
        dictated = FIXED_SEGMENTS + ('The zzdictatedcanaryzz was said.',)
        confirmed = dm.TranscriptVersion.objects.create(
            dictation=dictation, kind=dm.TranscriptVersion.DOCTOR, text=' '.join(dictated),
            segments=[{'label': f'S{n}', 'text': text} for n, text in enumerate(dictated, 1)],
            sha256=ds.sha('d'), created_by=membership.user)
        template = library.load('gi.colonoscopy', 1)
        with n_stand_ins():
            request = note_request.for_draft(dictation, confirmed, template)
        body = note_request.canonical(request.params).decode('utf-8')
        for canary in list(canaries.values()) + ['Dr Canary Signer', 'Canary Practice Name', 'canary-username',
                                                 'Canary Display Name', 'machinecanary', str(dictation.pk),
                                                 str(practice.pk)]:
            self.assertNotIn(canary, body)
        self.assertIn(FIXED_SEGMENTS[2], body)  # the control: the confirmed words are there
        self.assertIn('zzdictatedcanaryzz', body)
        self.assertNotIn('zzdictatedcanaryzz', json.dumps(request.params['output_config']))  # none in the schema
        self.assertNotIn('zzdictatedcanaryzz', request.params['messages'][0]['content'][0]['text'])


# --- the live gate, the count, the worst case, replay ------------------------------------------------------------

@override_settings(DICTATION='on', NOTE_AUTHORIZATION_REF='DECISIONS D-SYNTHETIC-TEST (not a real go)')
class TheLiveGateTests(TestCase):
    def setUp(self):
        self.practice = ds.practice()
        self.user, self.membership = ds.reviewer(self.practice)
        self.dictation = ds.dictation(self.membership, state=dm.Dictation.WRITING)

    def test_a_live_send_needs_synthetic_only_the_authority_the_attestation_and_its_doctor(self):
        self.assertEqual(note_request.live_gate_problem(self.dictation, self.user), '')  # the control
        with override_settings(SYNTHETIC_ONLY=False):
            self.assertEqual(note_request.live_gate_problem(self.dictation, self.user),
                             note_request.NOT_SYNTHETIC_ONLY)
        with override_settings(NOTE_AUTHORIZATION_REF=''):
            self.assertEqual(note_request.live_gate_problem(self.dictation, self.user), note_request.NOT_AUTHORIZED)
        other_user, _ = ds.reviewer(self.practice, name_to_print='Dr Other Synthetic')
        self.assertEqual(note_request.live_gate_problem(self.dictation, other_user), note_request.NOT_THE_AUTHOR)
        self.assertEqual(note_request.live_gate_problem(self.dictation, None), note_request.NOT_THE_AUTHOR)
        unattested = ds.dictation(self.membership, state=dm.Dictation.WRITING)
        dm.Dictation.objects.filter(pk=unattested.pk).update(attested_by=other_user)
        unattested.refresh_from_db()
        self.assertEqual(note_request.live_gate_problem(unattested, self.user), note_request.NOT_ATTESTED)
        self.membership.role = self.membership.VIEWER
        self.membership.save(update_fields=['role'])
        self.assertEqual(note_request.live_gate_problem(self.dictation, self.user), note_request.NOT_ALLOWED)

    def test_the_gate_reads_synthetic_only_now_whatever_owed_says(self):
        from dictation import owed
        with mock.patch.object(owed, 'OWED', ()), override_settings(SYNTHETIC_ONLY=False):
            self.assertEqual(note_request.live_gate_problem(self.dictation, self.user),
                             note_request.NOT_SYNTHETIC_ONLY)


class TheMoneyTests(SimpleTestCase):
    def test_the_worst_case_is_the_coders_formula_for_one_attempt(self):
        from studio.fable import pricing
        self.assertEqual(note_request.worst_case_usd(5_000), pricing.worst_case_usd(5_000, 32_000, attempts=1))
        self.assertEqual(note_request.worst_case_usd(5_000), Decimal('1.336'))  # SPEC 3.6's $1.34
        self.assertEqual(note_request.usd_units(Decimal('1.336')), 133_600_000)
        self.assertEqual(note_request.usd_units(Decimal('0.000000001')), 1)  # rounded up (DS-D-43)
        self.assertEqual(note_request.usd_units(Decimal(0)), 0)
        for bad in (None, 0, -1, 1.5):
            with self.assertRaises(ValueError):
                note_request.worst_case_usd(bad)


class TheReplayTests(SimpleTestCase):
    def test_replay_reads_the_recorded_message_by_the_requests_sha256_and_calls_nothing(self):
        request = fixed_request()
        message = {'id': 'msg_synthetic', 'model': 'claude-fable-5-2', 'stop_reason': 'end_turn',
                   'content': [{'type': 'text', 'text': '{"a": 1}'}], 'usage': {'input_tokens': 0, 'output_tokens': 0}}
        with tempfile.TemporaryDirectory() as folder, \
                mock.patch.object(fable_client.LiveCoder, 'client', side_effect=AssertionError('a client was made')), \
                mock.patch.object(anthropic, 'Anthropic', side_effect=AssertionError('the SDK was called')):
            writer = note_request.ReplayNoteWriter(folder)
            self.assertEqual((writer.mode, writer.endpoint), ('replay', ''))
            missing = writer.send(request)
            self.assertEqual((missing.state, missing.sent), ('not_sent', False))
            (Path(folder) / f'{request.sha256}.json').write_text(json.dumps(message), encoding='utf-8')
            found = writer.send(request)
            self.assertEqual((found.state, found.sent), ('succeeded', False))
            self.assertEqual(note_request.answer_text(found.message), '{"a": 1}')
            (Path(folder) / f'{request.sha256}.json').write_text('[1]', encoding='utf-8')
            self.assertEqual(writer.send(request).state, 'not_sent')
        self.assertEqual(note_request.ReplayNoteWriter('').send(request).state, 'not_sent')

    def test_the_writer_follows_note_mode_read_now(self):
        with override_settings(NOTE_MODE='disabled'):
            self.assertIsNone(note_request.writer())
        with override_settings(NOTE_MODE='replay', NOTE_REPLAY_DIR='/nonexistent/replay'):
            self.assertIsInstance(note_request.writer(), note_request.ReplayNoteWriter)
        with override_settings(NOTE_MODE='live'):
            self.assertIsInstance(note_request.writer(), note_request.LiveNoteWriter)

    def test_answer_text_takes_the_one_text_block(self):
        self.assertEqual(note_request.answer_text({'content': [{'type': 'thinking', 'thinking': ''},
                                                               {'type': 'text', 'text': 'x'}]}), 'x')
        for message in ({'content': []}, {'content': [{'type': 'text', 'text': 'a'}, {'type': 'text', 'text': 'b'}]},
                        {'content': 'x'}, None, {'content': [{'type': 'text', 'text': None}]}):
            self.assertIsNone(note_request.answer_text(message))


class TheWebLoadsNoSdkTests(SimpleTestCase):
    def test_importing_dictations_note_modules_loads_no_ai_library(self):
        probe = (
            'import os, sys\n'
            f'sys.path.insert(0, {str(settings.BASE_DIR)!r})\n'
            'os.environ.setdefault("DJANGO_SETTINGS_MODULE", "cptstudio.settings")\n'
            'import django\n'
            'django.setup()\n'
            'import dictation.library, dictation.note.prompt, dictation.note.request, dictation.note.stage\n'
            'import dictation.note.replay_answers\n'
            'print(sorted(name for name in sys.modules if name.split(".")[0] in ("anthropic", "httpx2", "httpx", '
            '"httpcore") or name == "studio.fable.client"))\n')
        done = subprocess.run([sys.executable, '-B', '-c', probe], capture_output=True, text=True, timeout=120,
                              cwd=settings.BASE_DIR)
        self.assertEqual((done.returncode, done.stdout.strip()), (0, '[]'), done.stderr[-2000:])
