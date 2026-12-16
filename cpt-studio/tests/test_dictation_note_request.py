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

Table sections (the lead's D777; lane B's BUILD-PLAN 3.3), with the made-up @4 fixture of
tests/dictation_table_support.py: a table template's own text carries its columns block and the table rules, after its
sections, and its request keeps NOTE_SYSTEM; the rules' words are pinned by their sha256; every offered template
without a table is asked exactly as at release 4.2 (REQUEST_PINS, measured on 4.2's code).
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
from dictation.note import schema as note_schema
from studio.fable import client as fable_client
from tests import dictation_support as ds
from tests import dictation_table_support as tables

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


def offered_pairs():
    """(category, template) of every template a practice is offered, category by category (the general set in each)."""
    for category in library.OFFERED:
        for template_id, version in library.offered(category):
            yield category, library.load(template_id, version)


# The sha256 of the request of the fixed synthetic dictation (FIXED_SEGMENTS) under every offered template, in each
# category it is offered, with lane N's own answer schema (as for_draft builds it): measured on release 4.2's code
# (44653d9de's cpt-studio/dictation, the branch base a9ccfd92b), before any table code. The system text, the template
# text, the schema and the transcript document of every template without a table section are 4.2's, byte for byte
# (BUILD-PLAN 3.3: NOTE_SYSTEM unchanged, the table text in a table template's own text only). Lane B's T9 offers
# vein.duplex at 3, whose request is new (pinned on its own below), so vein.duplex@2's row left: no request is built in
# it again. Every other row stands as measured, the other vein templates' too: their text names vein.duplex by its id,
# title and printed title, which version 3 keeps word for word.
REQUEST_PINS = {
    ('bariatrics-weight-loss', 'bariatric.endoscopic_sleeve@2'):
        'b9874780998c68c458b4e673771373d4aa93e7991f7159c297cba7c061a86b07',
    ('bariatrics-weight-loss', 'bariatric.follow_up@2'):
        'bb4d68c1a2e99b3c281654d2828ed2cdb7dff9a01ccc366558b3a6f692800dea',
    ('bariatrics-weight-loss', 'bariatric.gastric_bypass@2'):
        'b427994ae93d330435514fa59ad1fa5d38a95fbeafbefb6f2b99f9b658a45947',
    ('bariatrics-weight-loss', 'bariatric.sleeve_gastrectomy@2'):
        '9887b3639547f5b4a0821614817fc9fc6d45ea9f069ac9af4014f2d9c4944a54',
    ('bariatrics-weight-loss', 'bariatric.weight_management@2'):
        '18f461a6019a358193e3a99578546e8900ae9e230f9ea75cfe78d01c140ddcc2',
    ('bariatrics-weight-loss', 'general.consultation@2'):
        '3aaa1c1a3f546d3c733f5bad6cfb4288602ff92a6b4354bf6e9ccbf4c7671371',
    ('bariatrics-weight-loss', 'general.follow_up@2'):
        '4da2e87ca64a80c95c7c9bb011b3912b353b633a267c9cf77b2a2bfc9b293978',
    ('bariatrics-weight-loss', 'general.letter@2'):
        '037b4bfe66a4b81116766e873b052a0d7b3b03500b3beb0f460272ef91d6a50c',
    ('bariatrics-weight-loss', 'general.postoperative@2'):
        'fa3257c48dfa1cb27b18d1c5d250203a80af65ce9623840512587baa7a9b340d',
    ('bariatrics-weight-loss', 'general.procedure@2'):
        'a14350ddc9e9d87d1c80e1c49825ba250162cfa9b6f12385983f6b2378557182',
    ('gastroenterology', 'general.consultation@2'):
        '2d87ed165f2b515fc3524093dedeb1333713d6538b23af7e5e456889e4c42565',
    ('gastroenterology', 'general.follow_up@2'):
        'b6379f3f666c6f082f94cf3d9e5211b3ddb7efbf3f211a65a54658eb2be4d61f',
    ('gastroenterology', 'general.letter@2'):
        '6a276231657d91c61dbc213c9e67a6e2ae1ea5718881e2129cbd976b734b3210',
    ('gastroenterology', 'general.postoperative@2'):
        '4042f88e434eb1cf8e0e63e893b99edf5ab4695ffa291e2e9edbe11cb156c620',
    ('gastroenterology', 'general.procedure@2'):
        'c21f069f5c1500801b05ac43adf97d3e7c68b562308ea747fd5723eac522988b',
    ('gastroenterology', 'gi.colonoscopy@2'):
        '67e49228446ca496d388c750cc8d9c01545c7d40936908cc73ec7241699811a9',
    ('gastroenterology', 'gi.egd@2'):
        '21821d69ad29ed27c6983a62bead3ce777140adff88c0c2ade8c6e0fdf0bb08e',
    ('neurosurgery', 'general.consultation@2'):
        'f8e7237d53d5076bdfecf24cf9a7c9927c7a4b0249dab80ae4ec381b7b1d0b99',
    ('neurosurgery', 'general.follow_up@2'):
        '2f6ee634ec794e26afc5077628e6d37813f87f4c48dfad9b29641b9c739a8749',
    ('neurosurgery', 'general.letter@2'):
        'cd906f909101104b2fb445ad0d8d09a558230a5c543615fad24a60cbd6130d5d',
    ('neurosurgery', 'general.postoperative@2'):
        '1be340b366395963f40307b922d40c0b25b7226f38b3ec1b2e74f6aa5714f712',
    ('neurosurgery', 'general.procedure@2'):
        '2ffa818cb9798b00ab08b492dd3f7eb2ae6cc5a26bd91bb53081fe8f7ff53d7e',
    ('neurosurgery', 'neuro.acdf@2'):
        '832359a0d4fbbed4e91ac3c5d0928375c06507a90ae0da4d4731946137b26e59',
    ('neurosurgery', 'neuro.cranial@2'):
        '6cb0df549db2349a662cd5aff02482e0137716841c9452a49dbc0d792ed2aa43',
    ('neurosurgery', 'neuro.lumbar_spine@2'):
        'eeb24aacf3af075f2d08439fd73cb830c9e8aadd10ccc0db05a78a6e597ed99a',
    ('neurosurgery', 'neuro.office_visit@2'):
        '9d0f32deb519bad9a57828b919bcf5bbfe6f7200db4f23e437f1fde5b2d4a8e9',
    ('orthopedic-surgery', 'general.consultation@2'):
        '4148b0fd51968b1ce108ad3c153bc71e565daa4d6545547c0db4f6994faf0afa',
    ('orthopedic-surgery', 'general.follow_up@2'):
        '23dd4ed3aeec8068705c7d4fd0191fad651b8108d258f6ba7d578815b8758e72',
    ('orthopedic-surgery', 'general.letter@2'):
        '7bb6454febdb942d6636fbdd2738602336fc20f9ca5ff714d586748e51713eea',
    ('orthopedic-surgery', 'general.postoperative@2'):
        'a2eb6abbb7de22f15c86f1b95bf31a415afeca7362bbb07066c9228a1a32da03',
    ('orthopedic-surgery', 'general.procedure@2'):
        '9e587db116ed9656455d5839f39d8840f86683c1ab4815f285604f001b70d030',
    ('orthopedic-surgery', 'ortho.arthroplasty@2'):
        'c1f7d4e9d69dc468f7b6c8538eb7a67d0cfda5f450d52ac0662138170180eaab',
    ('orthopedic-surgery', 'ortho.arthroscopy@2'):
        '996004b0534535190b1e209acc25397d74dad5d70ca28d62de0dbb782363ff6c',
    ('orthopedic-surgery', 'ortho.fracture_fixation@2'):
        '6db5e8e8a0bbab38dd7fe76b161fcb3238dce86660ab9741496156bc1984d426',
    ('orthopedic-surgery', 'ortho.joint_injection@2'):
        '6b00d2cbd730a9a2ef626923e673403ff7877dcba42c93b32f4c16882d5b2605',
    ('orthopedic-surgery', 'ortho.office_visit@2'):
        'bd8735fdaaf4288f7bd50a1793c13b450e4317bbf357d3f6ca3a2df481c0f96a',
    ('vascular-surgery-vein', 'general.consultation@2'):
        'f7956c4b3718d0d5a26cb1f397064a583ac49e845aaa7be9830cfeda5791a662',
    ('vascular-surgery-vein', 'general.follow_up@2'):
        '0241a331b9b5a1ee0baf3e16c8c111572fe9bbaa0b5e27598183b1853e890793',
    ('vascular-surgery-vein', 'general.letter@2'):
        '9209536241300dc02ba2bb731af10a35ac07c2cc2376ecde098b8956e2df9486',
    ('vascular-surgery-vein', 'general.postoperative@2'):
        'fb90dcf750daf29767547da0097d9e2a145639e22fd36d0476207844486ff620',
    ('vascular-surgery-vein', 'general.procedure@2'):
        '1d58dc41255dc4a2b0251b48ca180b5403ee27ecce35e71a4d139c5c4ae163c0',
    ('vascular-surgery-vein', 'vein.consultation@2'):
        '87b3495f447a2e2fdc1a1a9fb7ad74e8ba37556ff88de29414e7fe0cb62569c6',
    ('vascular-surgery-vein', 'vein.nonthermal_ablation@2'):
        'b7562c0102e8878d577a678c4b862de673a19bffaa3e3b5f669ebf47a11afe4d',
    ('vascular-surgery-vein', 'vein.phlebectomy@2'):
        '39165bb4ff1c403bba1b81a1fa885d852b6d8f0d1d52c758f2dec8b7a81592ab',
    ('vascular-surgery-vein', 'vein.sclerotherapy@2'):
        '078616a611823137b0ffd96604c72432bae0ead928fad7b5ddd80286cef5c3aa',
    ('vascular-surgery-vein', 'vein.thermal_ablation@2'):
        '98a1402e76e60fef63825fcd67794f3415852948f811749d9b3e204b20ad5093',
}


class EveryOfferedRequestIsFourTwosTests(SimpleTestCase):
    maxDiff = None

    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)

    def test_every_offered_template_without_a_table_is_asked_as_at_4_2(self):
        measured = {}
        for category, template in offered_pairs():
            if any(section.shape == 'table' for section in template.sections):
                continue  # a table template's request is new: tested on its own
            others = library.other_templates(template, category)
            answer_schema = note_schema.answer_schema(template, tuple(other.id for other in others))
            request = note_request.build(template, others, list(FIXED_SEGMENTS), answer_schema)
            self.assertEqual(request.params['system'], prompt.NOTE_SYSTEM)
            measured[(category, template.ref)] = request.sha256
        self.assertEqual(measured, REQUEST_PINS)


# The request of the same fixed synthetic dictation under each offered table template, in each category it is offered,
# as for_draft builds it - lane B's T9: vein.duplex@3, the first, measured at this build (it has no 4.2 value). Its
# template text holds the columns block and TABLE_RULES (pinned on their own above) and its answer schema the tables, so
# any change to what the writer is sent for it - a changed word is a new request, refuted again (prompt.py) - shows here.
# MOVED by lane B's B6j (the lead's D885 (1)), deliberately: from 'ddeaca59ecd6ead1cd80e07b05e9fffcf2b99532a8c0c38411f3
# f09583318fd4' to the value below - the table template's request now carries its transcript LABELLED word by word
# (request.labelled_document), LABEL_RULES after TABLE_RULES in its own text, and `tags` with the citation-first
# `required` orders in its answer schema; nothing else (NOTE_SYSTEM, TABLE_RULES and every other template's request
# unmoved: REQUEST_PINS, TABLE_RULES_SHA256). MOVED again by release 4.5 (the lead's D958), deliberately: from
# '22f6c4e3314fbe765ffc582441298ccba876d0a1d76183200533234554b00909' to the value below - the table template's own text
# carries MARK_RULES after LABEL_RULES, and its answer schema a required `value` {first, last} on every cell and `opener`
# on every row; nothing else (NOTE_SYSTEM, TABLE_RULES, LABEL_RULES and every other template's request unmoved:
# REQUEST_PINS, TABLE_RULES_SHA256, LABEL_RULES_SHA256). MOVED again, deliberately: from
# '69a28df24be033de1b56738db0efe9be033b29dd7f020c88a859b74e87e4b52b' to the value below - MARK_RULES gains ONE sentence
# (CROSS_CELL_SENTENCE, the Dictation refutation's refute:clinical-text, MEDIUM); nothing else moves
TABLE_REQUEST_PINS = {
    ('vascular-surgery-vein', 'vein.duplex@3'):
        '1a3951d42d2e28ab57cb7cae862e9de44b598f20bf830a074f5fe9ad84e60915',
}


class TheTableTemplatesRequestTests(SimpleTestCase):
    maxDiff = None

    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)

    def test_every_offered_table_templates_request_is_the_one_this_build_measured(self):
        measured = {}
        for category, template in offered_pairs():
            if not any(section.shape == 'table' for section in template.sections):
                continue
            others = library.other_templates(template, category)
            answer_schema = note_schema.answer_schema(template, tuple(other.id for other in others))
            request = note_request.build(template, others, list(FIXED_SEGMENTS), answer_schema)
            self.assertEqual(request.params['system'], prompt.NOTE_SYSTEM)  # NOTE_SYSTEM unchanged (BP-8)
            text = request.params['messages'][0]['content'][0]['text']
            self.assertIn(f'\n{COLUMNS_LEAD}\n', text)
            self.assertIn(f'\n{prompt.TABLE_RULES}\n', text)
            self.assertIn(f'\n{prompt.LABEL_RULES}\n', text)  # lane B's B6j: the labels' paragraph, after the rules
            self.assertIn(f'\n{prompt.MARK_RULES}\n', text)  # D958: the marks' paragraph, after the labels'
            self.assertIn('tables', request.params['output_config']['format']['schema']['properties'])
            measured[(category, template.ref)] = request.sha256
        self.assertEqual(sorted(measured), [('vascular-surgery-vein', 'vein.duplex@3')])
        self.assertEqual(measured, TABLE_REQUEST_PINS)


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


# --- a table template's text (BUILD-PLAN 3.3; the lead's D777: the partition rule) ----------------------------------

# The table rules' sha256, measured when they were worded (S1, T3): a word changed in them is a new request of every
# table template, and the clinical generation path's refutation pass runs on it (AGENTS.md) - never a re-pin alone.
TABLE_RULES_SHA256 = '8062fde7c8549b15351a6d115459c91c509c59cce957d00fe1dcf4dd4defe72e'
# The label rules' sha256 (lane B's B6j, the lead's D885 (1): the lead's suggested text, its field names in backticks and
# the person named as the writer's text names him), measured when they were worded: round 13's first target, and a word
# changed in them a new request of every table template - never a re-pin alone
LABEL_RULES_SHA256 = '2745e08c9b6cd447654f194f6705cb3567bc5dce29b7d4a728557971e8a30eb8'
# The mark rules' sha256 (release 4.5, the lead's D958: the owner's Fable answer's suggested wording, its own sentences word
# for word, adapted only to fit the schema), measured when they were worded: a word changed in them is a new request of
# every table template - never a re-pin alone, and the clinical generation path's refutation runs on it. MOVED,
# deliberately, from '0a357d3ef1d3bb09f629c03c3f4de84b38841b74036948c1d575e19896a3f27b': CROSS_CELL_SENTENCE added
MARK_RULES_SHA256 = 'cca2b9c9038d539e7ed265fa2d0c1dbc8a8a59102fd60afb0c5ea9aee8a91690'
# The ONE sentence of ours after Fable's (the Dictation refutation's refute:clinical-text, MEDIUM - "no dilation or reflux
# beyond 0.5 seconds": the "no" in the Diameter cell, the Reflux cell's part pointed to alone printed bold as abnormal
# reflux, both readings agreeing): a principle, never a word list (D568), its reason given, held here as a literal
CROSS_CELL_SENTENCE = (
    'If the "no" or any other word that changes or limits a cell\'s finding is in another cell, point to nothing in that '
    'cell too, because its part without that word would state a finding the physician did not make.')
# MARK_RULES as D958 worded it (its sha256 the pin before CROSS_CELL_SENTENCE): the rules less that sentence are this,
# byte for byte - Fable's sentences and their fitting keep every word
MARK_RULES_FABLE_FITTED = (
    'Keep every cell as now. For each value cell, also point to the part that states the finding: the number with its '
    'unit, or the "no" with what it denies, together with any word that changes or limits it. It must be one unbroken '
    'run inside the cell. Point to it in the cell\'s `value`: `first` and `last` are the labels of its first and last '
    'words, copied from that cell\'s own `tags`. If unsure, point to nothing: leave both empty, as in each cell of a '
    'table\'s first column, which names its row. A row\'s `opener` points the same way to the words that name what the '
    'next rows share, such as a leg, said on their own, that open its first cell, and is empty in a row that opens with '
    'none.')
MARK_RULES_FABLE_FITTED_SHA256 = '0a357d3ef1d3bb09f629c03c3f4de84b38841b74036948c1d575e19896a3f27b'
# Fable's suggested wording for the writer (FOLLOWUP-1's answer, option (d)), held here sentence by sentence as a literal:
# MARK_RULES keeps each word for word
FABLE_SENTENCES = (
    'Keep every cell as now.',
    'For each value cell, also point to the part that states the finding: the number with its unit, or the "no" with '
    'what it denies, together with any word that changes or limits it.',
    'It must be one unbroken run inside the cell.',
    'If unsure, point to nothing',
)
# The columns block's first line, as the plan writes it (BUILD-PLAN 3.3), held here as a literal
COLUMNS_LEAD = 'Its table columns. Each line: section key | column key | column title.'


class TheTableTemplateTextTests(SimpleTestCase):
    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)
        self.template = tables.table_template()
        self.others = library.other_templates(self.template, tables.CATEGORY)

    def test_a_table_templates_text_holds_its_columns_and_the_table_rules_after_its_sections(self):
        template = self.template
        lines = prompt.template_text(template, self.others).split('\n')
        start = lines.index(prompt.SECTIONS_HEADER) + 1
        self.assertEqual(lines[start:start + len(template.sections)], [
            ' | '.join((section.key, section.title, section.mode, 'required' if section.required else 'optional',
                        section.shape, section.instruct)) for section in template.sections])
        self.assertIn('superficial | Superficial veins | exact | required | table | ', lines[start + 4])
        columns = [f'{key} | {column} | {title}' for key, named in tables.TABLES.items() for column, title in named]
        after = lines[start + len(template.sections):]
        # MOVED by lane B's B6j (the lead's D885 (1)), deliberately: the label rules' paragraph follows the table rules;
        # and by release 4.5 (the lead's D958): the mark rules' paragraph follows the label rules
        self.assertEqual(after[:len(columns) + 10], ['', COLUMNS_LEAD] + columns + ['', prompt.TABLE_RULES, '',
                                                                                   prompt.LABEL_RULES, '',
                                                                                   prompt.MARK_RULES, '',
                                                                                   prompt.FACTS_HEADER])
        # the facts and the other templates follow as for any template: only the four blocks are added
        self.assertEqual(len(lines), 3 + len(template.sections) + (2 + len(columns)) + 2 + 2 + 2 + 2 + len(template.facts)
                         + 2 + len(self.others))

    def test_the_table_rules_say_the_six_rules_in_one_paragraph_and_are_pinned(self):
        rules = prompt.TABLE_RULES
        self.assertEqual(sha(rules), TABLE_RULES_SHA256)
        for said in (
                'A section whose shape is `table` is written in `tables`, under its key: one row for each thing the '
                'physician gave values for, in the order he said them.',  # 1
                'A cell is one run of the dictation, word for word, in the order spoken, with its sources, as a '
                'sentence is; its `column` is the key of the column whose title names what its words are.',  # 2
                'Every word of a row goes into one of its cells',  # 3, the partition rule (D777)
                'never from another row, a column title or what is usual',  # 4
                'Words said once for several rows belong to the first row they open',  # 4
                'said on their own, open the first cell of the row after them, as one run',  # 5 (BP-7)
                'is written as that section\'s sentences in `sections` and prints after its table',  # 6 (BP-6)
        ):
            self.assertIn(said, rules)
        self.assertNotIn('\n', rules)  # one paragraph: one line of the template text
        self.assertNotIn('|', rules)  # never a field of the line format
        self.assertFalse(any(character.isdigit() for character in rules))

    def test_the_label_rules_say_how_a_source_cites_its_words_and_are_pinned(self):
        """Lane B's B6j (the lead's D885 (1)): one paragraph after the table rules, each absolute scoped with its reason,
        letters only - no digit, no field separator - and pinned by its sha256 (round 13's first target)."""
        rules = getattr(prompt, 'LABEL_RULES', '')  # before B6j there are none: the pin's assertion fails, never an error
        self.assertEqual(sha(rules), LABEL_RULES_SHA256)
        for said in (
                'Each word of the dictation carries a label in square brackets just before it - letters only, numbering '
                'the whole dictation in order (for example [ai]Reflux [aj]of).',
                'never write a label in `words` or `text`, because the note prints the physician\'s words and nothing '
                'else.',
                'For every source - of a sentence, a cell, a fact or a kept copy - and every set-aside entry, `tags` '
                'lists the label of each word of `words`, in order, copied from the dictation as you copy the words.',
                '`tags` is empty only when `words` is empty for a whole segment.',
                'When the same words were said more than once, the tags are how you say which time you mean'):
            self.assertIn(said, rules)
        self.assertNotIn('\n', rules)
        self.assertNotIn('|', rules)
        self.assertFalse(any(character.isdigit() for character in rules))
        self.assertEqual(sha(prompt.TABLE_RULES), TABLE_RULES_SHA256)  # the table rules themselves unmoved

    def test_the_mark_rules_are_fables_words_fitted_to_the_schema_and_are_pinned(self):
        """Release 4.5 (the lead's D958): one paragraph after the label rules - the owner's Fable answer's suggested
        wording, each of its sentences word for word, adapted only to fit the schema: where the mark is written (`value`,
        `first` and `last`, labels copied from the cell's own `tags`), that nothing leaves both empty as in the first
        column, and a row's `opener` the same way - letters only (no digit, no field separator) and pinned by its sha256.
        The table and label rules do not move."""
        rules = getattr(prompt, 'MARK_RULES', '')  # before D958 there are none: the pin's assertion fails, never an error
        self.assertEqual(sha(rules), MARK_RULES_SHA256)
        for said in FABLE_SENTENCES + (
                "Point to it in the cell's `value`: `first` and `last` are the labels of its first and last words, "
                "copied from that cell's own `tags`.",
                "leave both empty, as in each cell of a table's first column, which names its row.",
                "A row's `opener` points the same way to the words that name what the next rows share, such as a leg, "
                'said on their own, that open its first cell, and is empty in a row that opens with none.'):
            self.assertIn(said, rules)
        self.assertNotIn('\n', rules)
        self.assertNotIn('|', rules)
        self.assertFalse(any(character.isdigit() for character in rules))
        self.assertNotIn('mark', rules.lower().replace('remark', ''))  # never the review's must-act marks' word
        self.assertEqual((sha(prompt.TABLE_RULES), sha(prompt.LABEL_RULES)), (TABLE_RULES_SHA256, LABEL_RULES_SHA256))
        # the Dictation refutation's refute:clinical-text (MEDIUM): ONE sentence of ours, after "If unsure, point to
        # nothing" (which says what nothing is) and before the opener's; Fable's sentences keep every word around it
        self.assertEqual(rules.count(CROSS_CELL_SENTENCE), 1)
        self.assertLess(rules.index("which names its row."), rules.index(CROSS_CELL_SENTENCE))
        self.assertLess(rules.index(CROSS_CELL_SENTENCE), rules.index("A row's `opener` points the same way"))
        self.assertEqual(rules.replace(' ' + CROSS_CELL_SENTENCE, ''), MARK_RULES_FABLE_FITTED)
        self.assertEqual(sha(MARK_RULES_FABLE_FITTED), MARK_RULES_FABLE_FITTED_SHA256)
        # the schema's own words: the fields it names are the answer schema's (dictation.note.schema)
        self.assertEqual((note_schema.VALUE, note_schema.OPENER, note_schema.MARK_KEYS), ('value', 'opener',
                                                                                         ('first', 'last')))

    def test_a_table_templates_request_keeps_the_system_text_and_carries_its_text_and_its_tables(self):
        template, others = self.template, self.others
        answer_schema = note_schema.answer_schema(template, tuple(other.id for other in others))
        request = note_request.build(template, others, list(FIXED_SEGMENTS), answer_schema)
        self.assertEqual(request.params['system'], prompt.NOTE_SYSTEM)  # NOTE_SYSTEM unchanged (BP-8)
        self.assertEqual(sha(prompt.NOTE_SYSTEM), SYSTEM_SHA256)
        text = request.params['messages'][0]['content'][0]['text']
        self.assertEqual(text, prompt.template_text(template, others))
        self.assertIn(f'\n{COLUMNS_LEAD}\n', text)
        self.assertIn(f'\n{prompt.TABLE_RULES}\n', text)
        self.assertEqual(request.params['output_config']['format']['schema'], answer_schema)
        self.assertIn('tables', answer_schema['properties'])
        self.assertEqual(note_request.forbidden_keys_in(request.params), [])
        # what the writer does not need is still not sent: the cues, the reasons, the Dictate lines
        for unsent in ([section.speak for section in template.sections] + [fact.why for fact in template.facts]
                       + list(template.dictate_lines)):
            self.assertNotIn(unsent, text)
        sent_words = (prompt.NOTE_SYSTEM + '\n' + text).lower()
        for name in ('anthropic', 'claude', 'fable', 'elevenlabs', 'eleven labs', 'scribe', 'quillmd', 'openai', 'gpt',
                     'artificial intelligence system'):
            self.assertIsNone(re.search(rf'\b{re.escape(name)}\b', sent_words), name)

    def test_a_template_without_a_table_is_given_neither_block(self):
        for ref in ('gi.colonoscopy@1', 'gi.egd@1', 'vein.duplex@2'):
            template = library.load(*_split(ref))
            text = prompt.template_text(template, library.other_templates(template, tables.CATEGORY))
            with self.subTest(template=ref):
                self.assertNotIn(COLUMNS_LEAD, text)
                self.assertNotIn(prompt.TABLE_RULES, text)
                self.assertNotIn(prompt.LABEL_RULES, text)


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
