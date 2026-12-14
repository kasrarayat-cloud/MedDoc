"""Auto mode's pick read, dictation.note.pick (lane B's B2, step A2; the lead's D777; BUILD-PLAN 4.2-4.6, 5.2).

An Auto dictation starts with no note type; once its words are confirmed, Fable reads which of the practice's offered
types covers exactly what was dictated. The plumbing is the line check's, step for step (its own job kind and run
purpose; the holds, an unknown run and a send in flight refusing; the live gate; the free count; the reserve inside the
dictation's $3 ceiling; marked sending, sent once, settled once; audit rows). The request is the TEXT FORM (D734's: no
output_config.format, the answer schema in the system text after D734's lead), its answer one text block with at most
one code fence stripped, read strictly: exactly {first, second, quote}, each a string; first and second an offered id or
""; a named second never without a first and never the first again; a named first needs its quote found character for
character, as whole words, in one segment of the confirmed words, else the read picks nothing. Two reads must agree
(BUILD-PLAN 4.3):

| read 1                              | read 2                             | the end                           |
|-------------------------------------|------------------------------------|-----------------------------------|
| one type, its quote found           | the same type, its quote found     | picked: stored, write_note queued |
| one type, its quote found           | another, two, none, unreadable, or | choosing, the named types first   |
|                                     | not sent                           |                                   |
| two types                           | not sent                           | choosing, both first              |
| none                                | not sent                           | choosing, the full list           |
| unreadable, unquoted, declined, too | not sent                           | choosing, the full list           |
| long, not sent                      |                                    |                                   |
| an unknown outcome                  | -                                  | waits for an operator             |

Read 2 is its own pick_type job, queued by read 1's job only after read 1 succeeded, was settled and gave a clean pick
(D777), and lists the types reversed, an odd list's middle type two places on (the lead's D800 (3), AUTO-ORDER-1: every
type at another place, and no two neighbours of read 1 neighbours in the same order). A named
type's quote is found only as whole words of one segment (B2's repair, HOLLOW-1). Records hold ids, kinds, states,
counts and booleans, never a dictated word.

Each test names the bad shape it fails on: a request carrying the format, a typed value, a name to print or another
practice's type; read 2's order the same as read 1's; a type picked on one read, on two that disagree, on a quote not
found, on an id not offered or named twice; read 2 queued after a read that was not clean, or a third read; a send
over the ceiling, under a hold, past the live gate, beside a send in flight, or twice; an unknown outcome moved on
without an operator; a word of the dictation in a record. Synthetic data only; nothing leaves the process (a fake
writer whose answers are replayed). Fails first on bd7754b92 (A1): dictation.note.pick does not exist.
"""
from __future__ import annotations

import hashlib
import importlib
import json
from unittest import mock

from django.test import TestCase, override_settings

from dictation import access, library, sweeps
from dictation import jobs as dictation_jobs
from dictation import models as dm
from dictation.note import linecheck
from dictation.note import request as note_request
from dictation.note import stage as note_stage
from studio.fable import client as fable_client
from studio.fable import pricing
from studio.models import AuditEvent
from tests import dictation_support as ds
from tests.test_dictation_stage import GO, NOW, message

try:
    pick = importlib.import_module('dictation.note.pick')
except ImportError:  # before A2: every test below fails on it, saying so
    pick = None

GI = 'gastroenterology'
VEIN = 'vascular-surgery-vein'
# Made-up words: a short colonoscopy said in four segments; QUOTE is in S1 as it stands
TEXTS = ['Colonoscopy for screening, average risk.',
         'The colonoscope was advanced to the cecum and the prep was good.',
         'In the sigmoid colon a five millimeter polyp was removed with a cold snare.',
         'No complications.']
QUOTE = 'Colonoscopy for screening'
COLON, EGD, PROCEDURE, CONSULT = 'gi.colonoscopy', 'gi.egd', 'general.procedure', 'general.consultation'
# D734's lead, word for word (dictation.note.request.TEXT_FORM_LEAD), held here as a literal
TEXT_LEAD = ('Write the answer as one JSON object and nothing else. It must follow this JSON Schema exactly: every '
             'required property, no other property, each value of the type and the values the schema allows.')
# the pick's system text, before its schema (pick.PICK_SYSTEM), as built: any changed word moves every pick request and
# is refuted before merge (AGENTS.md: the clinical generation path)
PICK_SYSTEM_SHA256 = '4492f65b788b454052a359232af5d68e18ca9676244edc6698ae8435cd8b457b'  # 1,209 characters
WORDS = ('Colonoscopy', 'screening', 'colonoscope', 'cecum', 'sigmoid', 'millimeter', 'polyp', 'snare', 'complications')
USAGE = {'input_tokens': 5000, 'output_tokens': 400}


def need_pick():
    if pick is None:
        raise AssertionError('dictation.note.pick does not exist: Auto mode has no pick read (BUILD-PLAN 4.2)')
    return pick


def answer(first='', second='', quote=QUOTE) -> str:
    return json.dumps({'first': first, 'second': second, 'quote': quote})


def said(text, *, stop='end_turn', usage=None):
    """The writer's final message whose one text block is ``text``, as the API returns it (sent)."""
    return fable_client.message_outcome(message(text, stop=stop, usage=dict(usage or USAGE)), sent=True)


def offered_ids(category=GI) -> tuple:
    return tuple(template_id for template_id, _version in library.offered(category))


def type_line(template) -> str:
    """BUILD-PLAN 4.2: id | kind | title | printed as | its sections in print order."""
    return ' | '.join((template.id, template.kind, template.title, template.print_title,
                       '; '.join(section.title for section in template.sections)))


def read_two_order(items) -> list:
    """Read 2's order as the lead's D800 (3) states it (AUTO-ORDER-1): read 1's REVERSED, the middle of an odd list -
    which reversal would leave in its place - moved two places on (a list of three: [C, A, B])."""
    order = list(items)[::-1]
    if len(order) % 2 and len(order) >= 3:
        middle = order.pop(len(order) // 2)
        order.insert(min(len(order) // 2 + 2, len(order)), middle)
    return order


def expected_schema(ids) -> dict:
    """{first, second, quote}: first and second an enum of "" then the ids in the order listed; every key required."""
    return {'type': 'object', 'additionalProperties': False, 'required': ['first', 'second', 'quote'],
            'properties': {'first': {'type': 'string', 'enum': ['', *ids]},
                           'second': {'type': 'string', 'enum': ['', *ids]},
                           'quote': {'type': 'string'}}}


class Writer:
    """A live note writer that records what it was asked, and what stood when it counted and when it sent: the pick's
    counting rows and the dictation's runs. ``outcomes`` are returned in turn, one per send."""
    mode, endpoint = note_request.LIVE, note_request.ENDPOINT

    def __init__(self, dictation, outcomes=(), counted=5_000):
        self.dictation, self.outcomes, self.counted = dictation, list(outcomes), counted
        self.counts, self.sends, self.at_count, self.at_send = [], [], [], []

    def runs(self):
        return list(dm.DictationRun.objects.filter(dictation_id=self.dictation.pk)
                    .values_list('state', 'purpose', 'request_sha256', 'job_id'))

    def count_input_tokens(self, request):
        self.counts.append(request)
        self.at_count.append((list(AuditEvent.objects.filter(event='dictation.type_counting')
                                   .values_list('data', flat=True)), self.runs()))
        return self.counted

    def send(self, request):
        self.sends.append(request)
        self.at_send.append(self.runs())
        return self.outcomes.pop(0)


@override_settings(DICTATION='on', NOTE_MODE='live', NOTE_AUTHORIZATION_REF=GO, DICTATION_CEILING_USD='3',
                   SYNTHETIC_ONLY=True)
class PickCase(TestCase):
    """A GI practice's Auto dictation waiting for its type (`writing`, no type yet), its words confirmed."""
    category = GI

    def setUp(self):
        need_pick()
        self.practice = ds.practice(slug=self.category)
        self.user, self.membership = ds.reviewer(self.practice)
        self.dictation = self.auto_dictation()
        self.transcript = self.confirm(self.dictation)

    def auto_dictation(self, membership=None):
        made = ds.dictation(membership or self.membership, state=dm.Dictation.WRITING, template_id='',
                            template_version=0, now=NOW)
        dm.Dictation.objects.filter(pk=made.pk).update(template_sha256='', choose_mode=dm.Dictation.AUTO)
        made.refresh_from_db()
        return made

    def confirm(self, dictation, texts=TEXTS):
        rows = [{'label': f'S{at}', 'text': text} for at, text in enumerate(texts, 1)]
        return dm.TranscriptVersion.objects.create(dictation=dictation, kind=dm.TranscriptVersion.DOCTOR,
                                                   text=' '.join(texts), segments=rows, sha256=ds.sha(' '.join(texts)),
                                                   created_by=self.user)

    def job(self, read=1, named='', *, dictation=None, requested_by=None):
        """A pick_type job as the loop's claim leaves it (running): read 1 as Confirm queues it, or read 2 as read 1's
        job queues it."""
        params = {} if read == 1 else {pick.READ: 2, pick.NAMED: named}
        return dm.DictationJob.objects.create(dictation=dictation or self.dictation, kind=dm.DictationJob.PICK_TYPE,
                                              state=dm.DictationJob.RUNNING, params=params,
                                              requested_by=requested_by or self.user)

    def read_with(self, writer, job):
        with mock.patch.object(note_request, 'writer', return_value=writer):
            return pick.pick_type(job, now=NOW)

    def queued_reads(self, dictation=None):
        return list(dm.DictationJob.objects.filter(dictation=dictation or self.dictation,
                                                   kind=dm.DictationJob.PICK_TYPE, state=dm.DictationJob.QUEUED))

    def writes(self, dictation=None):
        return list(dm.DictationJob.objects.filter(dictation=dictation or self.dictation,
                                                   kind=dm.DictationJob.WRITE_NOTE))

    def record(self, job):
        return dm.DictationJob.objects.get(pk=job.pk).result

    def state(self, dictation=None):
        found = dm.Dictation.objects.get(pk=(dictation or self.dictation).pk)
        return found.state, found.failure_kind, found.template_id, found.template_version, found.template_sha256

    def picked_read_one(self, first=COLON):
        """Read 1 gave a clean pick of ``first``: read 2's job, queued by it, claimed by the loop."""
        first_job = self.job()
        outcome = self.read_with(Writer(self.dictation, [said(answer(first))]), first_job)
        self.assertEqual(outcome.state, dm.DictationJob.SUCCEEDED, outcome)
        dm.DictationJob.objects.filter(pk=first_job.pk).update(state=dm.DictationJob.SUCCEEDED)  # as the loop ends it
        [second] = self.queued_reads()
        dm.DictationJob.objects.filter(pk=second.pk).update(state=dm.DictationJob.RUNNING)
        second.refresh_from_db()
        return second


class TheRequestTests(PickCase):
    def test_the_request_is_the_writers_keys_in_the_text_form_with_the_pick_schema_in_its_system_text(self):
        request, types = pick.for_pick(self.dictation, self.transcript, 1)
        ids = offered_ids()
        self.assertEqual(tuple(template.id for template in types), ids, "Q3: today's offered types, in picker order")
        self.assertEqual(types, library.enabled_templates(access.specialties(self.practice)))
        params = request.params
        self.assertEqual(set(params), set(note_request.REQUEST_KEYS))
        self.assertEqual(note_request.forbidden_keys_in(params), [])
        self.assertEqual((params['model'], params['max_tokens']), (note_request.NOTE_MODEL, 16_000))
        self.assertEqual(pick.PICK_MAX_TOKENS, linecheck.CHECK_MAX_TOKENS, "max_tokens as the check's")
        self.assertEqual(params['output_config'], {'effort': 'high'}, 'the text form: no output_config.format')
        self.assertEqual(note_request.NOTE_EFFORT, linecheck.CHECK_EFFORT, "effort as the writer's and the check's")
        self.assertEqual(note_request.TEXT_FORM_LEAD, TEXT_LEAD)
        system, schema_json = params['system'].split('\n\n' + TEXT_LEAD + '\n')
        self.assertEqual(system, pick.PICK_SYSTEM)
        self.assertEqual(json.loads(schema_json), expected_schema(ids))
        self.assertEqual(schema_json, json.dumps(expected_schema(ids), sort_keys=True, ensure_ascii=False,
                                                 separators=(',', ':')), 'the schema as D734 writes it')
        content = params['messages'][0]['content']
        self.assertEqual([part['type'] for part in content], ['text', 'document', 'text'])
        self.assertEqual(content[0]['text'],
                         '\n'.join([pick.TYPES_TITLE, *(type_line(template) for template in types)]))
        self.assertEqual(content[1]['title'], 'Dictation')
        document = '\n'.join(f'S{at} | {text}' for at, text in enumerate(TEXTS, 1))
        self.assertEqual(content[1]['source'], {'type': 'text', 'media_type': 'text/plain', 'data': document})
        self.assertEqual(content[2]['text'], pick.INSTRUCTION)
        body = note_request.canonical(params)
        self.assertEqual(request.sha256, hashlib.sha256(body).hexdigest())
        again = pick.build(types, self.transcript.segments)
        self.assertEqual((again.params, again.sha256), (params, request.sha256),
                         'pure: the same words, the same request')

    def test_read_two_lists_the_types_reversed_an_odd_lists_middle_two_places_on_and_its_enums_too(self):
        """The lead's D800 (3), after lane B's combined refutation (AUTO-ORDER-1; HOLLOW-2 and D795 before it): read 2
        lists read 1's candidates REVERSED, the middle candidate of an odd list - which reversal would leave in its
        place - two places on, and its enums too: every candidate stands at another place, and no two candidates on
        adjacent lines of read 1 stand on adjacent lines in the same order (rotated by half the list, the two halves
        kept their order: GI's colonoscopy and EGD adjacent in both reads)."""
        first, types = pick.for_pick(self.dictation, self.transcript, 1)
        second, reordered = pick.for_pick(self.dictation, self.transcript, 2)
        self.assertEqual(list(reordered), read_two_order(types))
        ids = tuple(template.id for template in reordered)
        system, schema_json = second.params['system'].split('\n\n' + TEXT_LEAD + '\n')
        self.assertEqual(system, pick.PICK_SYSTEM)
        self.assertEqual(json.loads(schema_json), expected_schema(ids), '"" still first, then read 2\'s order')
        listed = second.params['messages'][0]['content'][0]['text'].split('\n')
        self.assertEqual(listed[1:], [type_line(template) for template in reordered])
        lines_one = first.params['messages'][0]['content'][0]['text'].split('\n')[1:]
        self.assertEqual(listed[1:], read_two_order(lines_one))
        self.assertEqual(second.params['messages'][0]['content'][1:], first.params['messages'][0]['content'][1:])
        self.assertNotEqual(second.sha256, first.sha256)

    def test_nothing_typed_no_name_to_print_no_practice_name_and_no_type_it_is_not_offered_is_sent(self):
        request, _types = pick.for_pick(self.dictation, self.transcript, 1)
        sent = json.dumps(request.params, ensure_ascii=False)
        typed = dm.Dictation.objects.get(pk=self.dictation.pk).typed
        self.assertTrue(typed['patient'].startswith('ZZPATIENTZZ'))
        for never in (*typed.values(), 'Dr Reviewer Synthetic', self.practice.name, 'vein.duplex', 'ortho.',
                      'neuro.', 'bariatric.'):
            with self.subTest(never=never):
                self.assertNotIn(never, sent)

    def test_the_system_text_is_pinned_and_holds_d777s_one_sentence_on_the_practices_own_type(self):
        self.assertEqual(hashlib.sha256(pick.PICK_SYSTEM.encode('utf-8')).hexdigest(), PICK_SYSTEM_SHA256)
        said = ' '.join(pick.PICK_SYSTEM.split())
        sentences = [sentence for sentence in said.split('. ') if "the practice's own type" in sentence]
        self.assertEqual(len(sentences), 1, "Q2 (D777): one sentence of the system text, never code")
        for words in ('covers exactly what was dictated', 'not a type broader', 'leaves out a procedure',
                      '`second`', 'Never guess', 'the physician chooses', 'without its S label', '`general.`'):
            with self.subTest(words=words):
                self.assertIn(words, said)

    def test_the_types_are_the_practices_own_then_the_general_set_and_nothing_else(self):
        vein = ds.practice(slug=VEIN)
        _user, doctor = ds.reviewer(vein, name_to_print='Dr Vein Synthetic')
        dictation = self.auto_dictation(doctor)
        self.assertEqual([(template.id, template.version) for template in pick.candidates(dictation)],
                         list(library.OFFERED[VEIN] + library.GENERAL_SET))
        both = ds.practice(slug=GI)
        both.added_specialties = [VEIN]
        both.save(update_fields=['added_specialties'])
        _user, doctor = ds.reviewer(both, name_to_print='Dr Both Synthetic')
        self.assertEqual([(template.id, template.version) for template in pick.candidates(self.auto_dictation(doctor))],
                         list(library.OFFERED[GI] + library.OFFERED[VEIN] + library.GENERAL_SET))


class TheReadingTests(PickCase):
    def read(self, data, ids=None):
        return pick.read_answer(data if isinstance(data, str) else json.dumps(data), ids or offered_ids())

    def test_a_clean_answer_two_types_and_none_are_read_and_nothing_else_is(self):
        self.assertEqual(self.read({'first': COLON, 'second': '', 'quote': QUOTE}), (COLON, '', QUOTE))
        self.assertEqual(self.read({'first': COLON, 'second': PROCEDURE, 'quote': QUOTE}), (COLON, PROCEDURE, QUOTE))
        self.assertEqual(self.read({'first': '', 'second': '', 'quote': ''}), ('', '', ''))
        refused = {
            'not JSON': 'not a json answer',
            'a list': [COLON],
            'a key more': {'first': COLON, 'second': '', 'quote': QUOTE, 'why': ''},
            'a key less': {'first': COLON, 'quote': QUOTE},
            'a repeated key': '{"first": "gi.egd", "first": "gi.colonoscopy", "second": "", "quote": "x"}',
            'NaN': '{"first": NaN, "second": "", "quote": ""}',
            'first null': {'first': None, 'second': '', 'quote': QUOTE},
            'a quote of another type': {'first': COLON, 'second': '', 'quote': 7},
            'an id not offered to the practice': {'first': 'vein.duplex', 'second': '', 'quote': QUOTE},
            'an id of no template': {'first': 'gi.sigmoidoscopy', 'second': '', 'quote': QUOTE},
            'an id in capitals': {'first': 'GI.colonoscopy', 'second': '', 'quote': QUOTE},
            'a second not offered': {'first': COLON, 'second': 'vein.duplex', 'quote': QUOTE},
            'the second the first again': {'first': COLON, 'second': COLON, 'quote': QUOTE},
            'a second without a first': {'first': '', 'second': COLON, 'quote': QUOTE},
            # json.loads raises RecursionError, not ValueError, past Python's limit: read as unreadable all the same
            'nested past the recursion limit': '[' * 100_000 + ']' * 100_000,
        }
        for name, data in refused.items():
            with self.subTest(refused=name):
                with self.assertRaises(ValueError):
                    self.read(data)

    def test_a_named_types_quote_is_found_character_for_character_in_one_segment_or_not_at_all(self):
        segments = self.transcript.segments
        for quote in (QUOTE, ' Colonoscopy for screening ', 'No complications.', 'with a cold snare'):
            with self.subTest(found=quote):
                self.assertTrue(pick.quoted(quote, segments))
        for quote in ('', '   ', 'colonoscopy for screening', 'Colonoscopy for a screening', 'S1 | Colonoscopy',
                      'average risk. The colonoscope', 'Colonoscopy  for screening', 'Upper endoscopy'):
            with self.subTest(not_found=quote):
                self.assertFalse(pick.quoted(quote, segments))


class TheTwoReadsTests(PickCase):
    """BUILD-PLAN 4.3, row by row."""

    def test_two_clean_reads_naming_one_type_pick_it_store_it_and_queue_its_write(self):
        first_job = self.job()
        writer = Writer(self.dictation, [said(answer(COLON))])
        outcome = self.read_with(writer, first_job)
        self.assertEqual((outcome.state, outcome.failure_kind), (dm.DictationJob.SUCCEEDED, ''))
        [run_one] = dm.DictationRun.objects.filter(job=first_job)
        self.assertEqual(self.record(first_job), {
            pick.READ: 1, pick.RUN: str(run_one.pk), pick.FIRST: COLON, pick.SECOND: '', pick.QUOTE_FOUND: True,
            pick.OUTCOME: pick.READ_AGAIN, pick.KIND: '', pick.OFFERED: []})
        self.assertEqual(self.state(), (dm.Dictation.WRITING, '', '', 0, ''), 'no type yet: read 2 confirms it')
        [second_job] = self.queued_reads()
        self.assertEqual((second_job.requested_by_id, second_job.params),
                         (self.user.pk, {pick.READ: 2, pick.NAMED: COLON, pick.AFTER: first_job.pk}))
        self.assertEqual(self.writes(), [])
        dm.DictationJob.objects.filter(pk=first_job.pk).update(state=dm.DictationJob.SUCCEEDED)
        dm.DictationJob.objects.filter(pk=second_job.pk).update(state=dm.DictationJob.RUNNING)
        second_writer = Writer(self.dictation, [said(answer(COLON))])
        outcome = self.read_with(second_writer, dm.DictationJob.objects.get(pk=second_job.pk))
        self.assertEqual((outcome.state, outcome.failure_kind), (dm.DictationJob.SUCCEEDED, ''))
        [run_two] = dm.DictationRun.objects.filter(job=second_job)
        self.assertEqual(self.record(second_job), {
            pick.READ: 2, pick.RUN: str(run_two.pk), pick.FIRST: COLON, pick.SECOND: '', pick.QUOTE_FOUND: True,
            pick.OUTCOME: pick.PICKED, pick.KIND: '', pick.OFFERED: []})
        template = library.load(COLON, 2)
        self.assertEqual(self.state(), (dm.Dictation.WRITING, '', COLON, 2, template.sha256))
        self.assertEqual(dm.Dictation.objects.get(pk=self.dictation.pk).choose_mode, dm.Dictation.AUTO)
        [write] = self.writes()
        self.assertEqual((write.state, write.requested_by_id, write.params),
                         (dm.DictationJob.QUEUED, self.user.pk, {'template_id': COLON, 'template_version': 2}))
        self.assertEqual(self.queued_reads(), [], 'never a third read')
        # read 2's request: its own, the types in read 2's order (the lead's D800 (3): reversed, an odd list's middle
        # two places on)
        [read_one], [read_two] = writer.sends, second_writer.sends
        self.assertEqual(json.loads(read_two.params['system'].rsplit('\n', 1)[1])['properties']['first']['enum'],
                         ['', *read_two_order(offered_ids())])
        self.assertNotEqual(read_one.sha256, read_two.sha256)
        events = list(AuditEvent.objects.filter(event__startswith='dictation.type_').order_by('created_at')
                      .values_list('event', flat=True))
        self.assertEqual(events, ['dictation.type_counting', 'dictation.type_sending', 'dictation.type_finished',
                                  'dictation.type_read_again', 'dictation.type_counting', 'dictation.type_sending',
                                  'dictation.type_finished', 'dictation.type_picked'])
        chosen = AuditEvent.objects.get(event='dictation.type_picked').data
        self.assertEqual({key: chosen[key] for key in ('dictation', 'job', 'run', 'template', 'version', 'write_job')},
                         {'dictation': str(self.dictation.pk), 'job': second_job.pk, 'run': str(run_two.pk),
                          'template': COLON, 'version': 2, 'write_job': write.pk})

    def test_read_two_naming_another_type_two_types_or_none_or_unread_puts_the_choice_to_the_doctor(self):
        cases = {
            'another type': (said(answer(PROCEDURE)), dm.DictationJob.SUCCEEDED, pick.DISAGREE, [COLON, PROCEDURE]),
            'two others': (said(answer(PROCEDURE, EGD)), dm.DictationJob.SUCCEEDED, pick.TWO, [COLON, PROCEDURE, EGD]),
            'its own and another': (said(answer(COLON, PROCEDURE)), dm.DictationJob.SUCCEEDED, pick.TWO,
                                    [COLON, PROCEDURE]),
            'none': (said(answer('', '', '')), dm.DictationJob.SUCCEEDED, pick.NONE, [COLON]),
            'unreadable': (said('not a json answer'), dm.DictationJob.FAILED, 'unreadable', [COLON]),
            'its quote not found': (said(answer(COLON, quote='words nobody dictated')), dm.DictationJob.FAILED,
                                    pick.UNQUOTED, [COLON]),
            'declined': (said(answer(COLON), stop='refusal'), dm.DictationJob.FAILED, 'declined', [COLON]),
            'too long': (said('{"first": "gi.colo', stop='max_tokens'), dm.DictationJob.FAILED, 'too_long', [COLON]),
        }
        for name, (outcome, job_state, kind, offered) in cases.items():
            with self.subTest(read_two=name):
                self.dictation = self.auto_dictation()
                self.transcript = self.confirm(self.dictation)
                second_job = self.picked_read_one()
                ended = self.read_with(Writer(self.dictation, [outcome]), second_job)
                self.assertEqual(ended.state, job_state, ended)
                record = self.record(second_job)
                self.assertEqual((record[pick.READ], record[pick.OUTCOME], record[pick.KIND], record[pick.OFFERED]),
                                 (2, pick.CHOOSING, kind, offered))
                self.assertEqual(self.state(), (dm.Dictation.CHOOSING, '', '', 0, ''), 'no type is stored')
                self.assertEqual((self.writes(), self.queued_reads()), ([], []), 'nothing written, never a third read')
                asked = AuditEvent.objects.filter(event='dictation.type_asked', data__dictation=str(self.dictation.pk))
                self.assertEqual([(row.data['read'], row.data['reason'], row.data['offered']) for row in asked],
                                 [(2, kind, offered)])

    def test_read_two_not_sent_at_the_ceiling_or_under_a_hold_puts_read_ones_type_first(self):
        for name in ('ceiling', 'hold'):
            with self.subTest(read_two=name):
                self.dictation = self.auto_dictation()
                self.transcript = self.confirm(self.dictation)
                second_job = self.picked_read_one()
                writer = Writer(self.dictation, [said(answer(COLON))])
                if name == 'ceiling':  # $2.99 spent of $3: its worst case does not fit
                    dm.DictationRun.objects.filter(job__dictation=self.dictation).update(cost_units=299_000_000)
                    ended = self.read_with(writer, second_job)
                    self.assertEqual((len(writer.counts), writer.sends), (1, []), 'counted, never sent')
                else:
                    with mock.patch.object(note_stage, 'note_hold_stands', return_value=True):
                        ended = self.read_with(writer, second_job)
                    self.assertEqual((writer.counts, writer.sends), ([], []), 'nothing counted or sent')
                self.assertEqual((ended.state, ended.failure_kind), (dm.DictationJob.FAILED, name))
                self.assertEqual(ended.error, pick.ERRORS[name])
                self.assertFalse(dm.DictationRun.objects.filter(job=second_job).exists())
                record = self.record(second_job)
                self.assertEqual((record[pick.OUTCOME], record[pick.KIND], record[pick.OFFERED], record[pick.RUN]),
                                 (pick.CHOOSING, name, [COLON], ''))
                self.assertEqual(self.state(), (dm.Dictation.CHOOSING, '', '', 0, ''))

    def test_read_one_naming_two_types_or_none_puts_the_choice_to_the_doctor_with_no_second_read(self):
        for name, text, kind, offered in (('two', answer(COLON, PROCEDURE), pick.TWO, [COLON, PROCEDURE]),
                                          ('none', answer('', '', ''), pick.NONE, [])):
            with self.subTest(read_one=name):
                self.dictation = self.auto_dictation()
                self.transcript = self.confirm(self.dictation)
                job = self.job()
                ended = self.read_with(Writer(self.dictation, [said(text)]), job)
                self.assertEqual(ended.state, dm.DictationJob.SUCCEEDED)
                record = self.record(job)
                self.assertEqual((record[pick.OUTCOME], record[pick.KIND], record[pick.OFFERED]),
                                 (pick.CHOOSING, kind, offered))
                self.assertEqual(self.state(), (dm.Dictation.CHOOSING, '', '', 0, ''))
                self.assertEqual((self.queued_reads(), self.writes()), ([], []), 'read 2 is never sent')

    def test_a_read_one_that_cannot_be_read_or_made_puts_the_choice_to_the_doctor_with_the_full_list(self):
        """A pick never blocks his dictation; a hollow pick (a type named without its words) is never confirmed."""
        answered = {
            'not JSON': (said('not a json answer'), 'unreadable'),
            'an id not offered': (said(answer('vein.duplex')), 'unreadable'),
            'the second the first again': (said(answer(COLON, COLON)), 'unreadable'),
            'two fences': (said(f'```json\n```json\n{answer(COLON)}\n```\n```'), 'unreadable'),
            'words before the answer': (said(f'Here it is: {answer(COLON)}'), 'unreadable'),
            'its quote not found': (said(answer(COLON, quote='Colonoscopy for a screening')), pick.UNQUOTED),
            'its quote empty': (said(answer(COLON, quote='')), pick.UNQUOTED),
            'declined': (said(answer(COLON), stop='refusal'), 'declined'),
            'too long': (said('{"first": ', stop='max_tokens'), 'too_long'),
            'not sent': (note_request._not_sent('synthetic: nothing was sent'), 'unavailable'),
            'nested past the recursion limit': (said('[' * 100_000 + ']' * 100_000), 'unreadable'),
        }
        for name, (outcome, kind) in answered.items():
            with self.subTest(read_one=name):
                self.dictation = self.auto_dictation()
                self.transcript = self.confirm(self.dictation)
                job = self.job()
                ended = self.read_with(Writer(self.dictation, [outcome]), job)
                self.assertEqual((ended.state, ended.failure_kind), (dm.DictationJob.FAILED, kind), ended)
                self.assertEqual(ended.error, pick.ERRORS[kind])
                record = self.record(job)
                self.assertEqual((record[pick.OUTCOME], record[pick.KIND], record[pick.OFFERED]),
                                 (pick.CHOOSING, kind, []))
                self.assertEqual(self.state(), (dm.Dictation.CHOOSING, '', '', 0, ''))
                self.assertEqual((self.queued_reads(), self.writes()), ([], []), 'read 2 never follows it')

    def test_one_fence_is_stripped_from_the_answer_and_its_pick_goes_to_read_two(self):
        for fence in ('```json\n{}\n```', '```\n{}\n```', '\n {}\n'):
            with self.subTest(fence=fence):
                self.dictation = self.auto_dictation()
                self.transcript = self.confirm(self.dictation)
                job = self.job()
                ended = self.read_with(Writer(self.dictation, [said(fence.replace('{}', answer(COLON)))]), job)
                self.assertEqual(ended.state, dm.DictationJob.SUCCEEDED)
                self.assertEqual(self.record(job)[pick.OUTCOME], pick.READ_AGAIN)
                self.assertEqual(len(self.queued_reads()), 1)

    def test_a_read_not_made_puts_the_choice_to_the_doctor_with_nothing_sent(self):
        """Holds, the ceiling, the live gate, a count that failed, notes disabled: nothing is sent, his choice."""
        for name in ('hold', 'ceiling', 'the live gate', 'busy', 'notes disabled', 'switched off'):
            with self.subTest(read_one=name):
                self.dictation = self.auto_dictation()
                self.transcript = self.confirm(self.dictation)
                job = self.job()
                writer = Writer(self.dictation, [said(answer(COLON))], counted=None if name == 'busy' else 5_000)
                kind = {'the live gate': 'unavailable', 'notes disabled': 'unavailable',
                        'switched off': 'unavailable'}.get(name, name)
                with mock.patch.object(note_stage, 'note_hold_stands', return_value=name == 'hold'), \
                        override_settings(NOTE_AUTHORIZATION_REF='' if name == 'the live gate' else GO), \
                        override_settings(DICTATION='off' if name == 'switched off' else 'on'):
                    if name == 'ceiling':
                        ds.speech_run(self.dictation)
                        dm.DictationRun.objects.filter(dictation=self.dictation).update(cost_units=299_000_000)
                    if name == 'notes disabled':
                        with mock.patch.object(note_request, 'writer', return_value=None):
                            ended = pick.pick_type(job, now=NOW)
                    else:
                        ended = self.read_with(writer, job)
                self.assertEqual((ended.state, ended.failure_kind), (dm.DictationJob.FAILED, kind), ended)
                self.assertEqual(writer.sends, [], 'nothing sent')
                self.assertFalse(dm.DictationRun.objects.filter(purpose=dm.DictationRun.PICK_TYPE,
                                                                dictation=self.dictation).exists())
                record = self.record(job)
                self.assertEqual((record[pick.OUTCOME], record[pick.KIND], record[pick.OFFERED]),
                                 (pick.CHOOSING, kind, []))
                self.assertEqual(self.state(), (dm.Dictation.CHOOSING, '', '', 0, ''))
                self.assertEqual((self.queued_reads(), self.writes()), ([], []))

    def test_an_unknown_outcome_waits_for_an_operator_and_no_read_or_write_follows_it(self):
        for read in (1, 2):
            with self.subTest(read=read):
                self.dictation = self.auto_dictation()
                self.transcript = self.confirm(self.dictation)
                job = self.job() if read == 1 else self.picked_read_one()
                unknown = fable_client.unknown_outcome(TimeoutError(), sent=True)
                ended = self.read_with(Writer(self.dictation, [unknown]), job)
                self.assertEqual((ended.state, ended.failure_kind, ended.error),
                                 (dm.DictationJob.UNKNOWN, 'unknown', pick.ERRORS['unknown']))
                [run] = dm.DictationRun.objects.filter(job=job)
                self.assertEqual(run.state, dm.DictationRun.UNKNOWN)
                record = self.record(job)
                self.assertEqual((record[pick.OUTCOME], record[pick.KIND], record[pick.OFFERED]),
                                 (pick.WAITS, 'unknown', [] if read == 1 else [COLON]))
                self.assertEqual(self.state(), (dm.Dictation.FAILED, 'unknown', '', 0, ''), 'it waits for an operator')
                self.assertEqual((self.queued_reads(), self.writes()), ([], []))
                with self.assertRaises(dictation_jobs.ReconcileFirst):  # his later choice's write obeys it (DS-D-12)
                    dictation_jobs.reserve_run(self.dictation, dm.DictationRun.WRITE_NOTE, 0)

    def test_an_unknown_run_of_the_dictation_refuses_the_read_and_it_waits_for_an_operator(self):
        ds.speech_run(self.dictation, state=dm.DictationRun.UNKNOWN)
        job = self.job()
        writer = Writer(self.dictation, [said(answer(COLON))])
        ended = self.read_with(writer, job)
        self.assertEqual((ended.state, ended.failure_kind), (dm.DictationJob.FAILED, 'unknown'))
        self.assertEqual((writer.counts, writer.sends), ([], []))
        self.assertEqual(self.state(), (dm.Dictation.FAILED, 'unknown', '', 0, ''))
        self.assertEqual(self.record(job)[pick.OUTCOME], pick.WAITS)


class TheSendDisciplineTests(PickCase):
    def test_counted_first_reserved_at_its_worst_case_marked_sending_and_sent_once(self):
        job = self.job()
        writer = Writer(self.dictation, [said(answer(COLON))])
        self.read_with(writer, job)
        [request] = writer.sends
        [(rows, runs_at_count)] = writer.at_count
        self.assertEqual([row['request_sha256'] for row in rows], [request.sha256], 'its counting row first')
        self.assertEqual(runs_at_count, [], 'counted before any run')
        [run] = dm.DictationRun.objects.filter(dictation=self.dictation)
        self.assertEqual(writer.at_send, [[(dm.DictationRun.SENDING, dm.DictationRun.PICK_TYPE, request.sha256,
                                            job.pk)]])
        self.assertEqual((run.purpose, run.account, run.adapter_version, run.request_sha256, run.request_body),
                         (dm.DictationRun.PICK_TYPE, dm.DictationRun.ANTHROPIC, pick.REQUEST_VERSION, request.sha256,
                          request.params))
        self.assertEqual((run.requested_by_id, run.requested_model, run.authorization_ref),
                         (self.user.pk, note_request.NOTE_MODEL, GO))
        self.assertEqual(run.worst_case_units, note_request.usd_units(pricing.worst_case_usd(5_000, 16_000,
                                                                                             attempts=1)))
        self.assertEqual((run.state, run.sent, run.cost_units), (dm.DictationRun.SUCCEEDED, True,
                                                                 note_request.usd_units(pricing.cost_usd(USAGE))))
        sending = AuditEvent.objects.get(event='dictation.type_sending').data
        self.assertEqual((sending['run'], sending['read'], sending['types'], sending['request_sha256']),
                         (str(run.pk), 1, len(offered_ids()), request.sha256))

    def test_a_job_sends_once_and_one_send_of_a_dictation_is_in_flight_at_a_time(self):
        job = self.job()
        writer = Writer(self.dictation, [said(answer('', '', '')), said(answer(COLON))])
        self.read_with(writer, job)
        again = self.read_with(writer, job)
        self.assertEqual((again.state, again.error), (dm.DictationJob.CANCELLED, pick.NOT_WAITING))
        self.assertEqual(len(writer.sends), 1, 'a job sends once')
        other = self.auto_dictation()
        self.confirm(other)
        dm.DictationRun.objects.create(dictation=other, purpose=dm.DictationRun.WRITE_NOTE,
                                       account=dm.DictationRun.ANTHROPIC, state=dm.DictationRun.SENDING,
                                       request_sha256=ds.sha('a send in flight'))
        busy = Writer(other, [said(answer(COLON))])
        ended = self.read_with(busy, self.job(dictation=other))
        self.assertEqual((ended.state, ended.error), (dm.DictationJob.CANCELLED, pick.IN_FLIGHT))
        self.assertEqual((busy.counts, busy.sends), ([], []))
        self.assertEqual(self.state(other)[0], dm.Dictation.WRITING, 'not this read\'s dictation to change')
        # the same job claimed again after a send it made: never sent again
        third = self.auto_dictation()
        self.confirm(third)
        claimed = self.job(dictation=third)
        dm.DictationRun.objects.create(dictation=third, job=claimed, purpose=dm.DictationRun.PICK_TYPE,
                                       account=dm.DictationRun.ANTHROPIC, state=dm.DictationRun.FAILED,
                                       request_sha256=ds.sha('its earlier send'))
        once = Writer(third, [said(answer(COLON))])
        ended = self.read_with(once, claimed)
        self.assertEqual((ended.state, ended.error), (dm.DictationJob.FAILED, pick.ALREADY_RAN))
        self.assertEqual(once.sends, [])
        self.assertEqual(self.state(third)[0], dm.Dictation.CHOOSING)

    def test_a_dictation_that_does_not_wait_for_its_type_is_never_read(self):
        cases = {'in review': {'state': dm.Dictation.REVIEW},
                 'its doctor chose the type': {'choose_mode': dm.Dictation.DOCTOR},
                 'its type already picked': {'template_id': COLON, 'template_version': 2},
                 'choosing': {'state': dm.Dictation.CHOOSING}}
        for name, change in cases.items():
            with self.subTest(dictation=name):
                dictation = self.auto_dictation()
                self.confirm(dictation)
                dm.Dictation.objects.filter(pk=dictation.pk).update(**change)
                writer = Writer(dictation, [said(answer(COLON))])
                ended = self.read_with(writer, self.job(dictation=dictation))
                self.assertEqual((ended.state, ended.error), (dm.DictationJob.CANCELLED, pick.NOT_WAITING))
                self.assertEqual((writer.counts, writer.sends), ([], []))
        job = self.job()
        sweeps.delete_dictations([self.dictation.pk])  # Discarded after the claim: its rows gone, as Discard deletes
        writer = Writer(self.dictation, [said(answer(COLON))])
        ended = self.read_with(writer, job)
        self.assertEqual((ended.state, ended.error), (dm.DictationJob.CANCELLED, pick.NOT_WAITING))
        self.assertEqual((writer.counts, writer.sends), ([], []))

    def test_a_read_of_another_doctors_job_sends_nothing_and_the_choice_is_his(self):
        other, _membership = ds.reviewer(self.practice, name_to_print='Dr Other Synthetic')
        job = self.job(requested_by=other)
        writer = Writer(self.dictation, [said(answer(COLON))])
        ended = self.read_with(writer, job)
        self.assertEqual((ended.state, ended.failure_kind), (dm.DictationJob.FAILED, 'unavailable'))
        self.assertEqual((writer.counts, writer.sends), ([], []))
        self.assertEqual(self.state()[0], dm.Dictation.CHOOSING)

    def test_records_hold_ids_kinds_and_booleans_and_never_a_dictated_word(self):
        second_job = self.picked_read_one()
        self.read_with(Writer(self.dictation, [said(answer(PROCEDURE, quote='with a cold snare'))]), second_job)
        another = self.auto_dictation()
        self.confirm(another)
        self.read_with(Writer(another, [said(answer(COLON, quote='nobody said this polyp'))]),
                       self.job(dictation=another))
        records = json.dumps([list(AuditEvent.objects.values_list('event', 'data')),
                              list(dm.DictationJob.objects.values_list('params', 'result', 'error'))])
        for word in WORDS:
            with self.subTest(word=word):
                self.assertNotIn(word, records)
        for job in dm.DictationJob.objects.filter(kind=dm.DictationJob.PICK_TYPE):
            record = job.result
            self.assertEqual(set(record), {pick.READ, pick.RUN, pick.FIRST, pick.SECOND, pick.QUOTE_FOUND,
                                           pick.OUTCOME, pick.KIND, pick.OFFERED})
            self.assertIs(type(record[pick.QUOTE_FOUND]), bool)
            self.assertTrue(all(name in offered_ids() for name in record[pick.OFFERED]))


# --- B2's repairs (the lead's D795, after refute-b2/RESULT.json) -------------------------------------------------------

def places(request) -> dict:
    """{id: (its line's index among the type lines, its index in `first`'s enum, in `second`'s)} of a pick request, read
    back from the request itself: the lines after TYPES_TITLE and the schema in the system text."""
    lines = request.params['messages'][0]['content'][0]['text'].split('\n')[1:]
    schema = json.loads(request.params['system'].split('\n\n' + TEXT_LEAD + '\n')[1])
    first, second = schema['properties']['first']['enum'], schema['properties']['second']['enum']
    return {line.split(' | ')[0]: (at, first.index(line.split(' | ')[0]), second.index(line.split(' | ')[0]))
            for at, line in enumerate(lines)}


class EveryCandidateMovesInReadTwoTests(PickCase):
    """B2's repair, HOLLOW-2 (the lead's D795; refute-b2's HOLLOW-2, confirmed LOW), and the lead's D800 (3) (lane B's
    combined refutation, AUTO-ORDER-1): read 2 lists the candidates so that NO candidate stands where it stood in read
    1 - read 2 reversed kept the middle candidate of every odd list in its place, line and enum alike (GI 7:
    general.follow_up; neurosurgery 9; vein 11; GI with vein added, 13) - and no two candidates adjacent in read 1
    stand adjacent in the same order (rotated by half the list, the halves kept their order: GI's colonoscopy and EGD,
    thermal and non-thermal ablation, sleeve gastrectomy and endoscopic sleeve). A read biased toward a fixed place, or
    toward whichever of two neighbouring types is listed first, never meets the same type twice that way. Fails on a
    request whose candidate keeps its line or its enum index in both reads, or keeps a neighbour."""

    def test_no_candidate_keeps_its_line_or_its_enum_place_in_both_reads(self):
        practices = {'gastroenterology': ds.practice(slug=GI), 'vascular-surgery-vein': ds.practice(slug=VEIN),
                     'neurosurgery': ds.practice(slug='neurosurgery'),
                     'orthopedic-surgery': ds.practice(slug='orthopedic-surgery')}
        both = ds.practice(slug=GI)
        both.added_specialties = [VEIN]
        both.save(update_fields=['added_specialties'])
        practices['gastroenterology with vein'] = both
        sizes = {}
        for name, practice in practices.items():
            with self.subTest(practice=name):
                _user, doctor = ds.reviewer(practice, name_to_print='Dr Places Synthetic')
                dictation = self.auto_dictation(doctor)
                transcript = self.confirm(dictation)
                one, two = (places(pick.for_pick(dictation, transcript, read)[0]) for read in (1, 2))
                self.assertEqual(set(one), set(two), 'the same candidates in both reads')
                sizes[name] = len(one)
                kept = sorted(template_id for template_id in one if one[template_id] == two[template_id])
                self.assertEqual(kept, [], f'{name}: {len(one)} types; the same place in both reads')
                partly = sorted(template_id for template_id in one
                                if any(a == b for a, b in zip(one[template_id], two[template_id])))
                self.assertEqual(partly, [], 'no line index and no enum index kept either')
                # the lead's D800 (3) (AUTO-ORDER-1): no two candidates adjacent in read 1 - on its lines, or in its
                # enums - stand adjacent in the same order in read 2
                for place in range(3):
                    by_one = sorted(one, key=lambda template_id: one[template_id][place])
                    after = {template_id: two[template_id][place] for template_id in one}
                    adjacent = [(a, b) for a, b in zip(by_one, by_one[1:]) if after[b] == after[a] + 1]
                    self.assertEqual(adjacent, [], f'{name}: adjacent in read 1 and in the same order in read 2')
        self.assertTrue(any(size % 2 for size in sizes.values()), ('an odd list was measured', sizes))


class TheQuoteIsWholeWordsOfOneSegmentTests(PickCase):
    """B2's repair, HOLLOW-1 (the lead's D795; refute-b2's HOLLOW-1, graded LOW): a named type's quote is found only as
    WHOLE WORDS of one segment, character for character - its first and last words never cut (a word's leading or
    trailing punctuation aside, as dictation.note.checks.word_key reads a word) and at least one letter or digit in it.
    A quote of one character ('.', 'e', ','), or a piece of a word, no longer confirms a type: the read picks nothing
    (UNQUOTED) and the doctor chooses. Characters only - nothing here reads what a word means, so a whole common word
    ('the', 'was', 'a') still passes the guard: the defence against a wrong type is then read 2, the writer's fit
    judgment, the banner and the Sign box naming the type (the records' rule; refute-b2's HOLLOW-1 verdict)."""

    def test_a_quote_is_found_only_as_whole_words_of_one_segment(self):
        segments = self.transcript.segments
        for quote in (QUOTE, ' Colonoscopy for screening ', 'No complications.', 'with a cold snare',
                      'Colonoscopy for screening,', 'screening, average risk.', 'snare.', 'the', 'was', 'a'):
            with self.subTest(found=quote):
                self.assertTrue(pick.quoted(quote, segments))
        for quote in ('.', 'e', ',', ' . ', 'olonoscopy', 'Colon', 'screen', 'snar', 'he colonoscope',
                      'colonoscope was advanc', ', average risk', 'ee', 'cecu', '..'):
            with self.subTest(not_found=quote):
                self.assertFalse(pick.quoted(quote, segments))
        # a run of punctuation standing between spaces is no word: a letter or a digit is needed
        spaced = [{'label': 'S1', 'text': 'Colonoscopy - screening ; average risk 2 polyps'}]
        for quote, found in (('-', False), (';', False), ('- screening', True), ('2', True), ('Colonoscopy -', True)):
            with self.subTest(spaced=quote):
                self.assertEqual(pick.quoted(quote, spaced), found)

    def test_two_reads_naming_a_type_on_a_one_character_quote_never_pick_it(self):
        """HOLLOW-1's input in made-up words: a colonoscopy dictated, and read 1 names gi.egd quoting '.': it picks
        nothing (UNQUOTED), so no read 2, no type stored and no write - the doctor chooses from the full list."""
        for quote in ('.', 'e', 'Colon'):
            with self.subTest(quote=quote):
                self.dictation = self.auto_dictation()
                self.transcript = self.confirm(self.dictation)
                job = self.job()
                ended = self.read_with(Writer(self.dictation, [said(answer(EGD, quote=quote))]), job)
                self.assertEqual((ended.state, ended.failure_kind), (dm.DictationJob.FAILED, pick.UNQUOTED), ended)
                record = self.record(job)
                self.assertEqual((record[pick.OUTCOME], record[pick.FIRST], record[pick.QUOTE_FOUND], record[pick.OFFERED]),
                                 (pick.CHOOSING, EGD, False, []))
                self.assertEqual(self.state(), (dm.Dictation.CHOOSING, '', '', 0, ''))
                self.assertEqual((self.queued_reads(), self.writes()), ([], []))


class AReadSentAndRefusedSaysItWasSentTests(PickCase):
    """B2's repair, MONEY-2 (the lead's D795; refute-b2's MONEY-2, confirmed LOW): a read that WAS counted, reserved and
    sent, and that the vendor refused - busy (HTTP 429 or 529) or refused in a way that sets a hold (HTTP 401) - says
    so: the job's words never say "nothing was sent" for it. The kinds stay (busy, hold: the doctor chooses), and the
    two ways those kinds end with nothing sent keep their words: a count that failed, a hold that stood before."""

    def refused(self, status, kind, hold=''):
        return fable_client.Outcome(state='failed', sent=True, failure_kind=kind, http_status=status,
                                    error_type='rate_limit_error' if kind == 'busy' else 'authentication_error',
                                    hold=hold, error=f'synthetic refusal (HTTP {status})')

    def test_a_read_sent_and_refused_never_says_nothing_was_sent(self):
        for name, outcome in (('busy 429', self.refused(429, 'busy')), ('busy 529', self.refused(529, 'busy')),
                              ('hold 401', self.refused(401, 'hold', hold='auth'))):
            with self.subTest(refused=name):
                self.dictation = self.auto_dictation()
                self.transcript = self.confirm(self.dictation)
                job = self.job()
                writer = Writer(self.dictation, [outcome])
                ended = self.read_with(writer, job)
                self.assertEqual(len(writer.sends), 1, 'counted, reserved and sent')
                [run] = dm.DictationRun.objects.filter(job=job)
                self.assertTrue(run.sent)
                self.assertEqual((ended.state, ended.failure_kind), (dm.DictationJob.FAILED, outcome.failure_kind))
                self.assertNotIn('nothing was sent', ended.error)
                self.assertIn('was sent', ended.error)
                self.assertEqual(ended.error, pick.SENT_ERRORS[outcome.failure_kind])
                self.assertEqual(self.state(), (dm.Dictation.CHOOSING, '', '', 0, ''), 'the doctor chooses')

    def test_the_two_ways_those_kinds_end_with_nothing_sent_keep_their_words(self):
        for name in ('busy', 'hold'):
            with self.subTest(not_sent=name):
                self.dictation = self.auto_dictation()
                self.transcript = self.confirm(self.dictation)
                job = self.job()
                writer = Writer(self.dictation, [said(answer(COLON))], counted=None if name == 'busy' else 5_000)
                with mock.patch.object(note_stage, 'note_hold_stands', return_value=name == 'hold'):
                    ended = self.read_with(writer, job)
                self.assertEqual(writer.sends, [])
                self.assertEqual((ended.failure_kind, ended.error), (name, pick.ERRORS[name]))
                self.assertIn('nothing was sent', ended.error)

    def test_the_sweep_ends_a_dead_workers_busy_or_hold_read_in_the_same_words(self):
        """MONEY-1's sweep (pick.applied_end, which lane W's mark_stale ends a dead worker's pick job by) says what the
        read said: a read sent and refused says it was sent, and a count that failed or a hold that stood before says
        nothing was sent - read from the job's own record and its run. (Added when the mutant that gave every busy or
        hold end the sent words survived the first run: no test read the sweep's words.)"""
        for name, outcome, counted, hold in (('busy 429, sent', self.refused(429, 'busy'), 5_000, False),
                                             ('hold 401, sent', self.refused(401, 'hold', hold='auth'), 5_000, False),
                                             ('busy, the count failed', said(answer(COLON)), None, False),
                                             ('hold, it stood before', said(answer(COLON)), 5_000, True)):
            with self.subTest(end=name):
                self.dictation = self.auto_dictation()
                self.transcript = self.confirm(self.dictation)
                job = self.job()
                writer = Writer(self.dictation, [outcome], counted=counted)
                with mock.patch.object(note_stage, 'note_hold_stands', return_value=hold):
                    ended = self.read_with(writer, job)
                job.refresh_from_db()
                self.assertEqual(job.state, dm.DictationJob.RUNNING, 'the loop has not marked it: the worker died')
                kind = ended.failure_kind
                words = pick.SENT_ERRORS[kind] if writer.sends else pick.ERRORS[kind]
                self.assertEqual(pick.applied_end(job), (dm.DictationJob.FAILED, words))
                self.assertEqual(ended.error, words, 'the read itself said the same')
