"""D734 (2026-12-07): D700's automatic write again of an EMPTY note answer is sent in the TEXT FORM.

Paid lab sends on synthetic dictations (the lead's D727-D734) found why the note writer's answer sometimes comes back
EMPTY (about 20-40% of sends, clustered in time): under the json_schema output format the writer sometimes ends its turn
right after thinking - its thinking had planned the full note - and the format then closes the answer as the minimal
valid JSON (fits true, better_template "", why "", every array empty: 49 visible tokens), whatever the effort (xhigh and
max too) and whatever the instructions (two paragraph fixes refuted). Without the format, the same answer schema written
into the system text, 16 of 16 sends wrote the full note, and 7 of 7 of the final form (the lab's V6) were read by the
strict reader directly, their counts identical to the format answers'.

So the FIRST write_note send stays exactly as it was (its request and its reading are b004bcad's, pinned here byte for
byte), and the one automatic write again of an EMPTY answer (a job whose params hold `empty_retry_of`) sends the text
form of the same request (dictation.note.request.text_form): output_config's format removed, its effort kept, and after
the system text a blank line, the lead TEXT_LEAD below, a line feed and the schema as compact JSON - lab.py v6's
request, pinned here by its sha256 for each fixed synthetic dictation. Its answer is its one text block with ONE
surrounding code fence stripped at most (```json or ```), then the same strict reader and checks; anything else - a
second fence, words before or after, a truncated object - is the unreadable answer it always was. The ceiling the
write again must fit at its queueing is its own text-form request's, counted there as step 7 counts any request (its
counting row first; never while a hold stands); with no count, nothing is queued and the empty answer is stored as
before. Its own EMPTY answer is stored, never sent again; its audit row names the form. And since no format holds its
answer to the template any more, the same reader reads it with the template too: a key the template lacks, or a type
the request does not offer, is the unreadable answer, as the format never let a first send's answer hold one.

Each test names the bad shape it fails on: the first send's request, count or reading moved off b004bcad's; the write
again sent in the format form, or a text form that is not lab v6's byte for byte (the lead, the schema's JSON, a key
moved, the effort dropped); a fence left on the write again's answer, or stripped from the first send's, or more than
one fence stripped, or words before or after a fence (or a bare object) read; a write again's answer the format could
not have given stored, or a first send's read otherwise than at b004bcad; the write again's empty answer sent again;
the queueing judged by the first form's worst case, or by no count, or counted while a hold stands, or for a dictation
that no longer waits; a replayed write again read under the first form's sha256; a row, a contract, a guide or the
DS-D-12 amendment that does not say the form. Lane B's B1, T10 (BUILD-PLAN 3.4, 5.1): a table template's write again
(vein.duplex@3) is its text form, the tables in its schema, and its answer is read with the template - `tables` the
template does not have, or a cell under another table's column, is unreadable; a write still waiting in vein.duplex@2
once version 3 is offered fails unavailable and sends nothing until Try again moves it on. Synthetic data only;
nothing leaves the process (the writer is tests.test_dictation_stage's FakeWriter, or the replay writer over a
temporary folder).
"""
from __future__ import annotations

import hashlib
import json
import tempfile
from decimal import Decimal
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.test import SimpleTestCase, override_settings

from dictation import jobs as dictation_jobs
from dictation import library
from dictation import models as dm
from dictation import worker
from dictation.note import compose, replay_answers, stage
from dictation.note import request as note_request
from dictation.note import schema as note_schema
from studio.fable import client as fable_client
from studio.fable import pricing
from studio.models import AuditEvent
from tests.test_dictation_api import CONTRACT
from tests import dictation_support as ds
from tests import dictation_table_support as tables
from tests.test_dictation_empty_retry import EMPTY, USAGE, EmptyRetryCase, TableAnswerCase, written
from tests.test_dictation_stage import NOW, UNITS, FakeWriter, answered, message

# The first send's request of each fixed synthetic dictation (dictation.note.replay_answers.request_for: what for_draft
# builds for a gastroenterology practice), measured at b004bcad46836ecf3d6a6048e7370e85a841dbe3, release 4.2's revision,
# before D734 - and its text form, measured as lab.py v6 makes it from that request with the lab's own code
# (with_params(request, apply_variant(request.params, 'V6')); lab.py sha256 c0f9e7f0b68a..., the build's measure/).
FIRST = {'colonoscopy': '7f0e434c48d55488ed29f67429e0e34caf2ae70c25421276af1eb26e3dcd798a',
         'upper_endoscopy': '3e4b82bec1f592331e077213ff9023dfa2d52deb2f328b21eb0423339eff65f3',
         'misfit': '43de2329ba7674bff8183f333e7b9b48f2dca227fae0c7521c192d4499166c65'}
TEXT = {'colonoscopy': 'ba8c81f1524715d58ae685d9e5b4fd16282bec7c6a589848c24a63461fa1229f',
        'upper_endoscopy': '9a3c191c6212b4ce908bf1c3ce7bf632920abc3daab56f4058a7068c9f6ddd9c',
        'misfit': '94be403aec56d5fd44af4d807c23aacc1c94e02b0d22bcd617636b892f255a74'}
# D734's lead, word for word (lab.py V6_SCHEMA_LEAD), held here as a literal
TEXT_LEAD = ('Write the answer as one JSON object and nothing else. It must follow this JSON Schema exactly: every '
             'required property, no other property, each value of the type and the values the schema allows.')
# The rulings archive holding DS-D-12's amendment, as it stood at b004bcad: its bytes, and their sha256
RULINGS_FILE = 'docs/foundation/rulings/2026-10-23-cpt-studio-gi.md'
RULINGS_AT_B004BCAD = (968_839, '310645ecfe5354b71e1099d34406e7f0250649d83950063a6f406ad801541f71')
DATED_LINE = "2026-12-07 (the lead's D734): "


def sha(data) -> str:
    return hashlib.sha256(data.encode('utf-8') if isinstance(data, str) else data).hexdigest()


def form(request) -> str:
    """The form of a note request: 'json_schema' (the format sent) or 'text' (no format)."""
    return 'json_schema' if 'format' in request.params['output_config'] else 'text'


def full_answer(name='colonoscopy') -> str:
    """The fixed dictation's full answer, as the writer's one text block carries it (bare JSON)."""
    return replay_answers.answer_json(name)


def said(text, *, stop='end_turn'):
    """The writer's final message whose one text block is ``text`` (raw: fenced, bare, or anything else)."""
    return fable_client.message_outcome(message(text, stop=stop, usage=dict(USAGE)), sent=True)


def fenced(text, info='json'):
    return f'```{info}\n{text}\n```'


# The answer texts read whole after at most one surrounding fence: (name, the text, read as the full answer)
STRIPPED = (
    ('bare', lambda a: a),
    ('fenced ```json', lambda a: fenced(a)),
    ('fenced ```', lambda a: fenced(a, '')),
    ('fenced, white space and line feeds around it', lambda a: f'\n \n{fenced(a)}\n\t \n'),
    ('fenced, blank lines inside it', lambda a: f'```json\n\n{a}\n\n```'),
    ('bare, white space around it', lambda a: f'\n  {a}\n '),
)
# ... and every other shape: the strict reader refuses it whole (N1)
REFUSED = (
    ('a fence inside a fence', lambda a: fenced(fenced(a))),
    ('two fenced blocks', lambda a: f'{fenced(a)}\n{fenced(a)}'),
    ('a line before the fence', lambda a: f'Here is the note.\n{fenced(a)}'),
    ('a word before the bare object', lambda a: f'Note: {a}'),
    ('a line after the fence', lambda a: f'{fenced(a)}\nDone.'),
    ('a word after the bare object', lambda a: f'{a} Done.'),
    ('a truncated object, fenced', lambda a: fenced(a[:-1])),
    ('a truncated object, bare', lambda a: a[:len(a) // 2]),
    ('a fence never closed', lambda a: f'```json\n{a}'),
    ('a fence never opened', lambda a: f'{a}\n```'),
    ('another info string', lambda a: fenced(a, 'JSON')),
    ('a language info string', lambda a: fenced(a, 'javascript')),
    ('a tilde fence', lambda a: f'~~~json\n{a}\n~~~'),
    ('the object on the fence lines', lambda a: f'```json {a} ```'),
    ('two backticks', lambda a: f'``json\n{a}\n``'),
)


class FormCounted(FakeWriter):
    """A FakeWriter whose free count is the request's form's: ``first`` tokens for the json_schema form (the first
    send's), ``text`` for the text form (the write again's) - the two forms count differently (D734: V12C 5,403 with the
    format, 4,772 without it); None is a count that failed."""

    def __init__(self, dictation, outcomes=(), *, first=5_000, text=5_000):
        super().__init__(dictation, outcomes, counted=first)
        self.text = text

    def count_input_tokens(self, request):
        counted = super().count_input_tokens(request)
        return self.text if form(request) == 'text' else counted


class HoldWhileSending(FakeWriter):
    """A FakeWriter that, while its first send is in flight, sees an Anthropic hold set (an account refusal of another
    send): the hold stands when the empty answer is read."""

    def send(self, request):
        if not self.sends:
            dm.DictationHold.objects.create(account=dm.DictationRun.ANTHROPIC, reason='auth',
                                            run=dm.DictationRun.objects.filter(dictation_id=self.dictation.pk).first())
        return super().send(request)


class TheTwoFormsArePinnedTests(SimpleTestCase):
    def test_each_first_form_is_b004bcads_request_and_each_text_form_lab_v6s_byte_for_byte(self):
        for name in replay_answers.FIXED:
            with self.subTest(dictation=name):
                first = replay_answers.request_for(name)
                before = note_request.canonical(first.params)
                self.assertEqual((first.sha256, sha(before)), (FIRST[name], FIRST[name]))  # b004bcad's, untouched
                self.assertEqual(form(first), 'json_schema')
                text = note_request.text_form(first)
                self.assertEqual(note_request.canonical(first.params), before)  # text_form copies; it moves nothing
                self.assertEqual((text.sha256, sha(note_request.canonical(text.params))), (TEXT[name], TEXT[name]))
                # exactly what changes: the format leaves output_config (its effort kept), and the schema - the same,
                # as compact JSON in the stored request's key order - is written after the system text and the lead
                schema = first.params['output_config']['format']['schema']
                self.assertEqual(first.params['output_config']['format']['type'], 'json_schema')
                self.assertEqual(text.params['output_config'], {'effort': 'high'})
                self.assertEqual(text.params['system'], first.params['system'] + '\n\n' + TEXT_LEAD + '\n'
                                 + json.dumps(schema, ensure_ascii=False, separators=(',', ':')))
                self.assertEqual(sorted(text.params), sorted(note_request.REQUEST_KEYS))
                for key in ('model', 'max_tokens', 'messages'):  # every other key byte-identical
                    self.assertEqual(note_request.canonical(text.params[key]),
                                     note_request.canonical(first.params[key]))
                self.assertEqual(note_request.forbidden_keys_in(text.params), [])
                self.assertEqual((text.text_sha256, text.template_ref, text.template_sha256, text.other_template_ids,
                                  text.segment_count),
                                 (first.text_sha256, first.template_ref, first.template_sha256,
                                  first.other_template_ids, first.segment_count))
                self.assertEqual(note_request.count_params(text), {key: text.params[key] for key in
                                                                   ('model', 'system', 'messages', 'output_config')})

    def test_the_schema_is_written_as_lab_v6_writes_it_whatever_characters_it_holds(self):
        # the product's schemas hold keys and ids only - ASCII (dictation.library's KEY_SHAPE, the ids) - so how the
        # JSON is written shows only for a schema holding other characters: lab v6 writes it with ensure_ascii False and
        # separators ',' and ':' (each character as it is, no space), and so does the text form
        for name in replay_answers.FIXED:
            schema = replay_answers.request_for(name).params['output_config']['format']['schema']
            self.assertTrue(json.dumps(schema).isascii(), name)  # the shape: the product's own schemas are ASCII
        first = replay_answers.request_for('colonoscopy')
        template = library.load(*replay_answers.FIXED['colonoscopy'].template)
        schema = json.loads(json.dumps(first.params['output_config']['format']['schema']))
        why = schema['properties']['template_fit']['properties']['why']
        why['description'] = 'Synth\u00e9tique \u2013 \u201cok\u201d'  # a schema of the test's own, not the product's
        request = note_request.build(template, library.other_templates(template, 'gastroenterology'),
                                     replay_answers.segment_rows('colonoscopy'), schema)
        text = note_request.text_form(request)
        stored = request.params['output_config']['format']['schema']
        self.assertEqual(text.params['system'], request.params['system'] + '\n\n' + TEXT_LEAD + '\n'
                         + json.dumps(stored, ensure_ascii=False, separators=(',', ':')))
        self.assertIn('"description":"Synth\u00e9tique \u2013 \u201cok\u201d"', text.params['system'])
        self.assertNotIn('\\u00e9', text.params['system'])

    def test_a_text_form_is_made_only_from_a_request_holding_its_answer_schema(self):
        first = replay_answers.request_for('colonoscopy')
        text = note_request.text_form(first)
        with self.assertRaises(note_request.RequestRefused):
            note_request.text_form(text)  # never the schema written twice
        bare = dict(first.params, output_config={'effort': 'high'})
        for name, params in (('no format', bare),
                             ('a format that is not a json schema', dict(first.params, output_config={
                                 'effort': 'high', 'format': {'type': 'text'}})),
                             ('no output_config', {k: v for k, v in first.params.items() if k != 'output_config'})):
            with self.subTest(request=name):
                with self.assertRaises(note_request.RequestRefused):
                    note_request.text_form(note_request.NoteRequest(
                        params=params, sha256=sha(note_request.canonical(params)), text_sha256=first.text_sha256,
                        template_ref=first.template_ref, template_sha256=first.template_sha256,
                        other_template_ids=first.other_template_ids, segment_count=first.segment_count))


class TheTextFormsAnswerIsReadThroughOneFenceTests(SimpleTestCase):
    def test_one_surrounding_fence_is_stripped_and_the_strict_reader_reads_what_is_left(self):
        answer = full_answer()
        expected = note_schema.read_answer(answer)
        for name, shape in STRIPPED:
            with self.subTest(shape=name):
                self.assertEqual(note_schema.read_answer(note_request.text_form_answer(shape(answer))), expected)
        self.assertIs(note_request.text_form_answer(answer), answer)  # a bare answer is passed on as it came
        self.assertIsNone(note_request.text_form_answer(None))  # no single text block stays none
        self.assertEqual(note_request.text_form_answer(fenced(answer)), answer)  # exactly the fence's inside

    def test_anything_but_one_surrounding_fence_is_refused_by_the_strict_reader(self):
        answer = full_answer()
        for name, shape in REFUSED:
            with self.subTest(shape=name):
                with self.assertRaises(note_schema.AnswerUnreadable):
                    note_schema.read_answer(note_request.text_form_answer(shape(answer)))


class TheFirstSendIsUnchangedTests(EmptyRetryCase):
    def test_the_first_send_is_counted_sent_stored_and_read_as_b004bcad_did(self):
        first = replay_answers.request_for(self.fixed)
        writer = FakeWriter(self.dictation, [answered()])
        self.assertEqual(self.run_stage(writer).state, dm.DictationJob.SUCCEEDED)
        [sent] = writer.sends
        [run] = self.note_runs()
        self.assertEqual((writer.counts, sent.sha256, run.request_sha256), ([FIRST[self.fixed]], FIRST[self.fixed],
                                                                            FIRST[self.fixed]))
        self.assertEqual(note_request.canonical(sent.params), note_request.canonical(first.params))
        self.assertEqual(run.request_body, first.params)
        self.assertEqual([row.data['request_sha256'] for row in AuditEvent.objects.filter(
            event='dictation.note_counting')], [FIRST[self.fixed]])
        # the doctor's own Write it again (his job names a template, no mark): the first form too, in its template
        dictation, _transcript, _job = self.fresh()
        mine = self.job_for(dictation, params={'template_id': self.template.id,
                                               'template_version': self.template.version})
        writer = FakeWriter(dictation, [answered()])
        self.assertEqual(self.run_stage(writer, mine).state, dm.DictationJob.SUCCEEDED)
        self.assertEqual(([form(request) for request in writer.sends], writer.sends[0].sha256, writer.counts),
                         (['json_schema'], FIRST[self.fixed], [FIRST[self.fixed]]))

    def test_a_fenced_answer_to_a_first_send_is_unreadable_as_at_b004bcad(self):
        # the first send's reading strips nothing: a fence around its answer is what the strict reader always refused
        for name, job_params in (('his first job', None), ('his own Write it again',
                                                          {'template_id': 'gi.colonoscopy', 'template_version': 2})):
            with self.subTest(job=name):
                dictation, _transcript, job = self.fresh()
                if job_params:
                    job = self.job_for(dictation, params=job_params)
                writer = FakeWriter(dictation, [said(fenced(full_answer()))])
                outcome = self.run_stage(writer, job)
                self.assertEqual((outcome.state, outcome.failure_kind), (dm.DictationJob.FAILED, stage.UNREADABLE))
                self.assertEqual((self.state(dictation), self.drafts(dictation), self.queued(dictation),
                                  len(writer.sends)), ((dm.Dictation.FAILED, stage.UNREADABLE), [], [], 1))


class TheWriteAgainIsSentInTheTextFormTests(EmptyRetryCase):
    def emptied(self, writer_class=FakeWriter, outcomes=(), **counts):
        """A fresh dictation whose first answer was EMPTY, its write again queued: (dictation, writer, first job, the
        write again)."""
        dictation, _transcript, job = self.fresh()
        writer = writer_class(dictation, [written(EMPTY), *outcomes], **counts)
        self.assertEqual(self.loop(writer, job), dm.DictationJob.SUCCEEDED)
        [again] = self.queued(dictation)
        return dictation, writer, job, again

    def test_the_write_again_sends_the_text_form_of_the_same_request_counts_it_and_stores_its_answer(self):
        first = replay_answers.request_for(self.fixed)
        text = note_request.text_form(first)
        dictation, writer, job, again = self.emptied(outcomes=[said(full_answer())])
        self.assertEqual(self.loop(writer, again), dm.DictationJob.SUCCEEDED)
        self.assertEqual([request.sha256 for request in writer.sends], [FIRST[self.fixed], TEXT[self.fixed]])
        # counted three times: the first send's request; the write again's own at its queueing; and again by its job
        self.assertEqual(writer.counts, [FIRST[self.fixed], TEXT[self.fixed], TEXT[self.fixed]])
        counting = [(row.data['job'], row.data['request_sha256']) for row in AuditEvent.objects.filter(
            event='dictation.note_counting', data__dictation=str(dictation.pk)).order_by('created_at', 'id')]
        self.assertEqual(counting, [(str(job.pk), FIRST[self.fixed]), (str(job.pk), TEXT[self.fixed]),
                                    (str(again.pk), TEXT[self.fixed])])
        sent = writer.sends[1]
        self.assertEqual(form(sent), 'text')
        self.assertEqual(note_request.canonical(sent.params), note_request.canonical(text.params))
        run = dm.DictationRun.objects.get(job=again)
        self.assertEqual((run.request_sha256, run.request_body, run.state), (TEXT[self.fixed], text.params,
                                                                            dm.DictationRun.SUCCEEDED))
        self.assertEqual(run.worst_case_units, note_request.usd_units(note_request.worst_case_usd(5_000)))
        self.assertEqual(run.request_body['output_config'], {'effort': 'high'})
        # its answer, bare JSON, read by the same reader: the draft, as any answer is stored
        self.assertEqual(self.state(dictation), (dm.Dictation.REVIEW, ''))
        [draft] = self.drafts(dictation)
        self.assertEqual((draft.run_id, draft.answer), (run.pk, note_schema.read_answer(full_answer())))
        # its audit row names the form, and the contract lists the row's keys
        [row] = self.retry_rows(dictation)
        self.assertEqual(row.data['form'], 'text')
        self.assertEqual(sorted(row.data), sorted(CONTRACT['audit_events']['dictation.note_empty_retry']['data']))

    def test_a_fenced_or_bare_answer_to_the_write_again_is_stored_and_every_other_shape_is_unreadable(self):
        answer = full_answer()
        expected = note_schema.read_answer(answer)
        stripped = {name for name, _ in STRIPPED}
        for name, shape in STRIPPED + REFUSED:
            with self.subTest(shape=name):
                dictation, writer, _job, again = self.emptied(outcomes=[said(shape(answer))])
                end = self.loop(writer, again)
                self.assertEqual((len(writer.sends), form(writer.sends[1])), (2, 'text'))
                self.assertEqual(self.queued(dictation), [])
                if name in stripped:
                    self.assertEqual((end, self.state(dictation)), (dm.DictationJob.SUCCEEDED,
                                                                    (dm.Dictation.REVIEW, '')))
                    [draft] = self.drafts(dictation)
                    self.assertEqual(draft.answer, expected)
                else:  # the unreadable answer's path, as for any write_note: Try again or Discard
                    self.assertEqual((end, self.state(dictation), self.drafts(dictation)),
                                     (dm.DictationJob.FAILED, (dm.Dictation.FAILED, stage.UNREADABLE), []))

    def test_a_write_again_answer_the_format_could_not_have_given_is_unreadable_and_a_first_sends_is_read_as_before(
            self):
        # no format holds the text form's answer to the template, so the same reader reads it with the template too: a
        # section or fact key the template does not have, or a better_template naming a type the request does not offer
        # - none of which the json_schema format lets a first send's answer hold - is the unreadable answer (Try again
        # or Discard), never stored as a draft the review cannot read (dictation.note.checks refuses those keys). A
        # first send's answer is read as at b004bcad: a stand-in writer can break what its format would hold, and that
        # answer is stored as it always was (the control: the gate is the write again's alone)
        full = json.loads(full_answer())
        offered = replay_answers.request_for(self.fixed).other_template_ids
        refused = {
            'a section the template does not have': dict(full, sections=[*full['sections'], {
                'section': 'zz_not_a_section', 'items': [{'sentences': [{'text': 'Synthetic.', 'sources': [
                    {'segment': 'S1', 'words': ''}]}]}]}]),
            'a fact the template does not have': dict(full, facts=[*full['facts'], {
                'fact': 'zz_not_a_fact', 'item': 0, 'status': 'not_dictated', 'sources': [], 'missing': 'Synthetic.'}]),
            'a better template the request does not offer': dict(full, template_fit={
                'fits': False, 'better_template': 'zz.not_offered', 'why': 'Synthetic.'}),
        }
        stored = {
            'a better template the request offers': dict(full, template_fit={
                'fits': False, 'better_template': offered[0], 'why': 'Synthetic.'}),
            'its own template named': dict(full, template_fit={
                'fits': True, 'better_template': self.template.id, 'why': ''}),
        }
        for name, answer in {**refused, **stored}.items():
            with self.subTest(write_again=name):
                note_schema.read_answer(json.dumps(answer))  # the shape: the reader without the template reads it
                dictation, writer, _job, again = self.emptied(outcomes=[said(json.dumps(answer))])
                end = self.loop(writer, again)
                self.assertEqual((len(writer.sends), form(writer.sends[1]), self.queued(dictation)), (2, 'text', []))
                if name in refused:
                    self.assertEqual((end, self.state(dictation), self.drafts(dictation)),
                                     (dm.DictationJob.FAILED, (dm.Dictation.FAILED, stage.UNREADABLE), []))
                else:
                    self.assertEqual((end, self.state(dictation)),
                                     (dm.DictationJob.SUCCEEDED, (dm.Dictation.REVIEW, '')))
                    [draft] = self.drafts(dictation)
                    self.assertEqual(draft.answer, note_schema.read_answer(json.dumps(answer)))  # read as any answer
        for name, answer in refused.items():
            with self.subTest(first_send=name):
                dictation, _transcript, job = self.fresh()
                writer = FakeWriter(dictation, [said(json.dumps(answer))])
                outcome = self.run_stage(writer, job)
                self.assertEqual((outcome.state, self.state(dictation), len(writer.sends)),
                                 (dm.DictationJob.SUCCEEDED, (dm.Dictation.REVIEW, ''), 1))
                [draft] = self.drafts(dictation)
                self.assertEqual(draft.answer, note_schema.read_answer(json.dumps(answer)))

    def test_the_write_agains_own_empty_answer_in_the_text_form_is_stored_and_nothing_more_is_sent(self):
        for name, text in (('bare', json.dumps(EMPTY)), ('fenced', fenced(json.dumps(EMPTY)))):
            with self.subTest(answer=name):
                dictation, writer, _job, again = self.emptied(outcomes=[said(text), answered()])
                self.assertEqual(self.loop(writer, again), dm.DictationJob.SUCCEEDED)
                self.assertEqual((len(writer.sends), self.queued(dictation), self.state(dictation)),
                                 (2, [], (dm.Dictation.REVIEW, '')))
                with mock.patch.object(note_request, 'writer', return_value=writer):
                    self.assertIsNone(worker.claim_next(NOW))
                [draft] = self.drafts(dictation)
                self.assertEqual(draft.run_id, dm.DictationRun.objects.get(job=again).pk)
                self.assertIn('empty_note', [item['kind'] for item in compose.load(
                    dm.Dictation.objects.get(pk=dictation.pk)).evaluation.open])
                self.assertEqual(len(self.retry_rows(dictation)), 1)


class TheCeilingAtTheQueueingIsTheTextFormsTests(EmptyRetryCase):
    def spend_before(self, dictation, units):
        """The dictation's speech run counted at ``units`` (whole units of $0.00000001) before its note is written."""
        speech = ds.speech_run(dictation, now=NOW)
        dm.DictationRun.objects.filter(pk=speech.pk).update(cost_units=units)

    def test_queued_when_the_text_forms_worst_case_fits_though_the_first_forms_would_not(self):
        cost = note_request.usd_units(pricing.cost_usd(USAGE))
        text_worst = note_request.worst_case_usd(4_000)
        dictation, _transcript, job = self.fresh()
        self.spend_before(dictation, int(Decimal(3) * UNITS) - note_request.usd_units(text_worst) - cost)
        writer = FormCounted(dictation, [written(EMPTY), answered()], first=5_000, text=4_000)
        self.assertEqual(self.loop(writer, job), dm.DictationJob.SUCCEEDED)
        spent = dictation_jobs.spent_usd(dictation)
        self.assertEqual(spent + text_worst, Decimal(3))  # exactly room for the text form...
        self.assertGreater(spent + note_request.worst_case_usd(5_000), Decimal(3))  # ...and none for the first form
        [again] = self.queued(dictation)
        self.assertEqual(self.loop(writer, again), dm.DictationJob.SUCCEEDED)  # its own step 8 lets it go
        self.assertEqual([form(request) for request in writer.sends], ['json_schema', 'text'])
        self.assertEqual(self.state(dictation), (dm.Dictation.REVIEW, ''))
        self.assertEqual(dm.DictationRun.objects.get(job=again).worst_case_units, note_request.usd_units(text_worst))

    def test_not_queued_when_the_text_forms_worst_case_does_not_fit_though_the_first_forms_would(self):
        cost = note_request.usd_units(pricing.cost_usd(USAGE))
        first_worst = note_request.worst_case_usd(5_000)
        dictation, _transcript, job = self.fresh()
        self.spend_before(dictation, int(Decimal(3) * UNITS) - note_request.usd_units(first_worst) - cost)
        writer = FormCounted(dictation, [written(EMPTY), answered()], first=5_000, text=6_000)
        self.assertEqual(self.loop(writer, job), dm.DictationJob.SUCCEEDED)
        spent = dictation_jobs.spent_usd(dictation)
        self.assertEqual(spent + first_worst, Decimal(3))  # the first form's worst case would fit exactly...
        self.assertGreater(spent + note_request.worst_case_usd(6_000), Decimal(3))  # ...the text form's does not
        # nothing queued: the empty answer stored as before D700, empty_note; its text form counted, never sent
        self.assertEqual((self.queued(dictation), self.retry_rows(dictation), len(writer.sends)), ([], [], 1))
        self.assertEqual(writer.counts, [FIRST[self.fixed], TEXT[self.fixed]])
        self.assertEqual(self.state(dictation), (dm.Dictation.REVIEW, ''))
        [draft] = self.drafts(dictation)
        self.assertEqual(draft.run_id, dm.DictationRun.objects.get(job=job).pk)
        self.assertIn('empty_note', [item['kind'] for item in compose.load(
            dm.Dictation.objects.get(pk=dictation.pk)).evaluation.open])

    def test_no_count_or_a_standing_hold_at_the_queueing_stores_the_empty_answer_as_before(self):
        for name in ('the count failed', 'a hold stands'):
            with self.subTest(queueing=name):
                dictation, _transcript, job = self.fresh()
                if name == 'the count failed':
                    writer = FormCounted(dictation, [written(EMPTY), answered()], text=None)
                else:
                    writer = HoldWhileSending(dictation, [written(EMPTY), answered()])
                self.assertEqual(self.loop(writer, job), dm.DictationJob.SUCCEEDED)
                self.assertEqual((self.queued(dictation), self.retry_rows(dictation), len(writer.sends)), ([], [], 1))
                self.assertEqual(self.state(dictation), (dm.Dictation.REVIEW, ''))
                [draft] = self.drafts(dictation)
                self.assertEqual(draft.run_id, dm.DictationRun.objects.get(job=job).pk)
                events = [(row.event, row.data.get('request_sha256')) for row in AuditEvent.objects.filter(
                    event__startswith='dictation.note_', data__dictation=str(dictation.pk)).order_by('created_at',
                                                                                                     'id')]
                if name == 'the count failed':  # counted as step 7 counts: its row first, and the failure recorded
                    self.assertEqual(writer.counts, [FIRST[self.fixed], TEXT[self.fixed]])
                    self.assertEqual(events, [('dictation.note_counting', FIRST[self.fixed]),
                                              ('dictation.note_sending', FIRST[self.fixed]),
                                              ('dictation.note_finished', None),
                                              ('dictation.note_counting', TEXT[self.fixed]),
                                              ('dictation.note_count_failed', None),
                                              ('dictation.note_drafted', None)])
                else:  # a hold stops every count, as at step 4: the text form is never handed to the vendor
                    self.assertEqual(writer.counts, [FIRST[self.fixed]])
                    self.assertNotIn(('dictation.note_counting', TEXT[self.fixed]), events)

    def test_a_dictation_that_moved_on_before_the_queueing_is_not_counted_again(self):
        reader = note_schema.read_answer
        for name in ('failed meanwhile', 'discarded meanwhile'):
            with self.subTest(name=name):
                dictation, _transcript, job = self.fresh()

                def read_then_move(raw, dictation=dictation, name=name):
                    if name == 'failed meanwhile':
                        dm.Dictation.objects.filter(pk=dictation.pk).update(state=dm.Dictation.FAILED,
                                                                          failure_kind='failed')
                    else:
                        from dictation import sweeps
                        sweeps.discard(dm.Dictation.objects.get(pk=dictation.pk), self.user)
                    return reader(raw)
                writer = FakeWriter(dictation, [written(EMPTY)])
                with mock.patch.object(stage.note_schema, 'read_answer', side_effect=read_then_move):
                    outcome = self.run_stage(writer, job)
                self.assertEqual((outcome.state, outcome.error), (dm.DictationJob.CANCELLED, stage.NOT_WAITING))
                self.assertEqual(writer.counts, [FIRST[self.fixed]])  # its text form never handed to the vendor


@override_settings(NOTE_MODE='replay')
class TheReplayedWriteAgainIsReadByItsTextFormTests(EmptyRetryCase):
    def test_a_replayed_write_again_reads_the_answer_recorded_under_its_text_forms_sha256(self):
        empty = {**replay_answers.final_message(self.fixed), 'content': [{'type': 'text', 'text': json.dumps(EMPTY)}]}
        for recorded in ('its text form recorded', 'nothing recorded under its text form'):
            with self.subTest(recorded=recorded), tempfile.TemporaryDirectory() as folder:
                (Path(folder) / f'{FIRST[self.fixed]}.json').write_text(json.dumps(empty), encoding='utf-8')
                if recorded == 'its text form recorded':
                    (Path(folder) / f'{TEXT[self.fixed]}.json').write_text(
                        json.dumps(replay_answers.final_message(self.fixed)), encoding='utf-8')
                dictation, _transcript, job = self.fresh()
                writer = note_request.ReplayNoteWriter(folder)
                with mock.patch.object(fable_client.LiveCoder, 'client', side_effect=AssertionError('a client')):
                    self.assertEqual(self.loop(writer, job), dm.DictationJob.SUCCEEDED)  # read: EMPTY; nothing counted
                    [again] = self.queued(dictation)
                    end = self.loop(writer, again)
                run = dm.DictationRun.objects.get(job=again)
                self.assertEqual((run.request_sha256, run.sent, run.worst_case_units), (TEXT[self.fixed], False, 0))
                self.assertFalse(AuditEvent.objects.filter(event='dictation.note_counting',
                                                           data__dictation=str(dictation.pk)).exists())
                if recorded == 'its text form recorded':
                    self.assertEqual((end, self.state(dictation)), (dm.DictationJob.SUCCEEDED,
                                                                    (dm.Dictation.REVIEW, '')))
                    [draft] = self.drafts(dictation)
                    self.assertEqual(draft.answer, note_schema.read_answer(full_answer(self.fixed)))
                else:  # as any replayed write_note with no recording: nothing sent, unavailable
                    self.assertEqual((self.state(dictation), self.drafts(dictation)),
                                     ((dm.Dictation.FAILED, stage.UNAVAILABLE), []))


# --- lane B's B1, T10: a table template at the stage (BUILD-PLAN 3.4, 5.1; D734 needs no change) ---------------------

class TheTableTextFormIsReadWithItsTemplateTests(TableAnswerCase):
    """A table template's write again (vein.duplex@3) is its first request's text form, the answer schema - its `tables`
    with every column enum - written into the system text; with no format holding the answer to it, the reader reads
    the answer with the template, so a `tables` the template does not have, or a cell under another table's column, is
    the unreadable answer (Try again or Discard), and the answer as the format would give it is stored as note-answer@3 (labelled, lane B's B6j).
    A first send's answer is read as before: without the template (its format holds it to the template)."""

    def emptied(self, outcomes=()):
        """A fresh table dictation whose first answer was EMPTY, its write again queued: (dictation, writer, its first
        job, the write again)."""
        dictation, _transcript, job = self.table_dictation()
        writer = FakeWriter(dictation, [written(EMPTY), *outcomes])
        self.assertEqual(self.loop(writer, job), dm.DictationJob.SUCCEEDED)
        [again] = self.queued(dictation)
        return dictation, writer, job, again

    def test_the_write_again_sends_the_text_form_with_the_tables_and_stores_its_answer_as_note_answer_3(self):
        full = tables.tag(tables.table_answer())  # B6j: a labelled writer's
        dictation, writer, _job, again = self.emptied([said(fenced(json.dumps(full)))])
        self.assertEqual(self.loop(writer, again), dm.DictationJob.SUCCEEDED)
        first, second = writer.sends
        self.assertEqual((form(first), form(second), first.template_ref), ('json_schema', 'text', 'vein.duplex@3'))
        self.assertEqual(note_request.canonical(second.params), note_request.canonical(note_request.text_form(first).params))
        schema = first.params['output_config']['format']['schema']
        self.assertEqual(schema['properties']['tables']['required'], ['superficial', 'perforators'])
        lead, written_schema = second.params['system'].rsplit('\n', 1)  # the schema, as compact JSON, its last line
        self.assertTrue(lead.endswith(TEXT_LEAD))
        self.assertEqual(json.loads(written_schema), schema)
        self.assertEqual(self.state(dictation), (dm.Dictation.REVIEW, ''))
        [draft] = self.drafts(dictation)
        self.assertEqual(draft.answer, note_schema.read_answer(json.dumps(full)))
        self.assertEqual(draft.answer['schema'], 'note-answer@3')

    def test_a_table_write_again_answer_the_format_could_not_have_given_is_unreadable_and_a_first_sends_is_read_as_before(
            self):
        full = tables.tag(tables.table_answer())  # B6j: a labelled writer's
        moved = json.loads(json.dumps(full))
        moved['tables']['superficial']['rows'][0]['cells'][0]['column'] = 'perforator'  # Perforator veins' column
        refused = {
            # four keys hold no table, so nothing in them is labelled (lane B's B6j): read as note-answer@1 alone
            'no tables (four keys)': {key: value for key, value in tables.table_answer().items() if key != 'tables'},
            'a table the template lacks': dict(full, tables={**full['tables'], 'deep': {'rows': []}}),
            'a table of the template missing': dict(full, tables={'superficial': full['tables']['superficial']}),
            'a cell under another table\'s column': moved,
        }
        for name, answer in refused.items():
            with self.subTest(write_again=name):
                note_schema.read_answer(json.dumps(answer))  # the shape: without the template the reader reads it
                dictation, writer, _job, again = self.emptied([said(json.dumps(answer))])
                end = self.loop(writer, again)
                self.assertEqual((len(writer.sends), form(writer.sends[1]), self.queued(dictation)), (2, 'text', []))
                self.assertEqual((end, self.state(dictation), self.drafts(dictation)),
                                 (dm.DictationJob.FAILED, (dm.Dictation.FAILED, stage.UNREADABLE), []))
        for name, answer in refused.items():  # the control: the gate is the write again's alone (BP-9)
            with self.subTest(first_send=name):
                dictation, _transcript, job = self.table_dictation()
                writer = FakeWriter(dictation, [said(json.dumps(answer))])
                outcome = self.run_stage(writer, job)
                self.assertEqual((outcome.state, self.state(dictation), len(writer.sends)),
                                 (dm.DictationJob.SUCCEEDED, (dm.Dictation.REVIEW, ''), 1))
                [draft] = self.drafts(dictation)
                self.assertEqual(draft.answer, note_schema.read_answer(json.dumps(answer)))


def job_error(job) -> str:
    job.refresh_from_db()
    return job.error


class TheRetiredVersionWaitsForTryAgainTests(TableAnswerCase):
    """Lane B's T9 offers vein.duplex at 3: a write still waiting in version 2 - the dictation's own job, or D700's
    write again of an EMPTY answer queued before the switch - fails `retired` (IDEN-4 of B1's refutation: never
    `unavailable`, whose page sentence says "try again later") and sends nothing (the stage writes only in the current
    version), until Try again (Write it again in its own type, the page's button) moves the dictation to version 3,
    where it is written with its tables."""

    def try_again(self, dictation, writer):
        """The doctor's Try again, as the page sends it, and its job run by lane W's loop: the request it sent."""
        response = self.write_again('vein.duplex', dictation)
        self.assertEqual(response.status_code, 200, response.content[:300])
        dictation.refresh_from_db()
        self.assertEqual((dictation.template_version, dictation.template_sha256, dictation.state),
                         (3, self.template.sha256, dm.Dictation.WRITING))
        [queued] = self.queued(dictation)
        self.assertEqual(queued.params, {'template_id': 'vein.duplex', 'template_version': 3})
        sent = len(writer.sends)
        self.assertEqual(self.loop(writer, queued), dm.DictationJob.SUCCEEDED)
        self.assertEqual(len(writer.sends), sent + 1)
        [draft] = self.drafts(dictation)
        self.assertEqual((draft.template_version, draft.answer['schema'], self.state(dictation)),
                         (3, 'note-answer@3', (dm.Dictation.REVIEW, '')))
        return writer.sends[-1]

    def test_a_write_in_version_2_fails_unavailable_sends_nothing_and_try_again_writes_it_in_3(self):
        dictation, _transcript, job = self.table_dictation(template=library.load('vein.duplex', 2))
        writer = FakeWriter(dictation, [written(tables.tag(tables.table_answer()))])
        self.assertEqual(self.loop(writer, job), dm.DictationJob.FAILED)
        self.assertEqual(self.state(dictation), (dm.Dictation.FAILED, stage.RETIRED))
        self.assertEqual(job_error(job), stage.ERRORS[stage.RETIRED])
        # CHECK-1 (the lead's D792 (4)): Try again's own request - version 3's - counted (free) to judge the ceiling now;
        # nothing reserved or sent. MOVED by lane B's B6k (the owner's D889): version 3 is a table note, whose writer send
        # reserves its table checker's worst case with its own - so its checker's request is counted too (1 -> 2)
        self.assertEqual((len(writer.counts), writer.sends, self.note_runs(dictation), self.drafts(dictation)),
                         (2, [], [], []))
        request = self.try_again(dictation, writer)
        self.assertEqual((request.template_ref, request.sha256), ('vein.duplex@3', writer.counts[0]),
                         'the request counted is the one Try again sends')

    def test_a_write_again_queued_in_version_2_before_the_switch_fails_unavailable_until_try_again(self):
        two = library.load('vein.duplex', 2)
        before = {slug: tuple((template_id, 2 if template_id == 'vein.duplex' else version)
                              for template_id, version in pairs) for slug, pairs in library.OFFERED.items()}
        dictation, _transcript, job = self.table_dictation(template=two)
        writer = FakeWriter(dictation, [written(EMPTY), written(tables.tag(tables.table_answer()))])
        with mock.patch.dict(library.OFFERED, before):  # version 2 still offered: its EMPTY answer is written again
            self.assertEqual(self.loop(writer, job), dm.DictationJob.SUCCEEDED)
        [again] = self.queued(dictation)
        self.assertEqual((again.params['template_version'], len(writer.sends)), (2, 1))
        self.assertEqual(self.loop(writer, again), dm.DictationJob.FAILED)  # the switch made: nothing sent in 2
        self.assertEqual((self.state(dictation), len(writer.sends), self.drafts(dictation)),
                         ((dm.Dictation.FAILED, stage.RETIRED), 1, []))
        request = self.try_again(dictation, writer)
        self.assertEqual((request.template_ref, form(request)), ('vein.duplex@3', 'json_schema'))  # his: a first form

    def test_retired_is_said_only_where_its_words_are_true_else_the_write_fails_as_before(self):
        """The repair's own suite run on c1e964359 found `retired` said where its words are false (tests.test_dictation_
        stage, tests.test_dictation_template_doors: a job naming an old version of ANOTHER type). Its page sentence says
        the dictation's own note type was updated and Try again (which writes the dictation's own type at the library's
        current version) writes the note in the new version now. Where any part of that is not so, the write fails
        `unavailable`, as B1's stage did, and sends nothing."""
        two = library.load('vein.duplex', 2)
        back = {slug: tuple((template_id, 2 if template_id == 'vein.duplex' else version)
                            for template_id, version in pairs) for slug, pairs in library.OFFERED.items()}
        real_load = library.load

        def three_unreadable(template_id, version):
            if (template_id, version) == ('vein.duplex', 3):
                raise library.TemplateUnavailable('synthetic: the current version cannot be read')
            return real_load(template_id, version)

        def another_type(dictation, job):  # vein.consultation@1: an old version of a type the practice is offered
            dm.DictationJob.objects.filter(pk=job.pk).update(
                params={'template_id': 'vein.consultation', 'template_version': 1})
            job.refresh_from_db()

        def unknown_send(dictation, job):
            ds.speech_run(dictation, state=dm.DictationRun.UNKNOWN, now=NOW)

        def send_in_flight(dictation, job):
            dm.DictationRun.objects.create(dictation=dictation, purpose=dm.DictationRun.WRITE_NOTE,
                                           account=dm.DictationRun.ANTHROPIC, state=dm.DictationRun.SENDING)

        def hold(dictation, job):
            dm.DictationHold.objects.create(account=dm.DictationRun.ANTHROPIC, reason='auth',
                                            run=ds.speech_run(dictation, now=NOW))

        self.assertEqual(library.current('vein.consultation'), ('vein.consultation', 2))
        cases = (  # (what is so, the version the dictation and its job wait in, the library then, what stands)
            ('the job names another type than the dictation: Try again writes its own', two, None, another_type),
            ('the library went back from the version: no newer one', self.template,
             lambda: mock.patch.dict(library.OFFERED, back), None),
            ('the current version cannot be read: Try again is refused', two,
             lambda: mock.patch.object(library, 'load', side_effect=three_unreadable), None),
            ('an unknown send of the dictation stands: Try again is refused', two, None, unknown_send),
            ('another send of the dictation is in flight: Try again is refused', two, None, send_in_flight),
            ('a hold stands: the new version would not be written now', two, None, hold))  # global: the last case
        for name, template, library_then, stands in cases:
            with self.subTest(name):
                dictation, _transcript, job = self.table_dictation(template=template)
                if stands is not None:
                    stands(dictation, job)
                writer = FakeWriter(dictation, [written(tables.tag(tables.table_answer()))])
                with library_then() if library_then is not None else mock.patch.dict({}):
                    self.assertEqual(self.loop(writer, job), dm.DictationJob.FAILED)
                self.assertEqual(self.state(dictation), (dm.Dictation.FAILED, stage.UNAVAILABLE))
                self.assertEqual(job_error(job), stage.ERRORS[stage.UNAVAILABLE])
                self.assertEqual((writer.counts, writer.sends, self.drafts(dictation)), ([], [], []))


class RetiredIsSaidOnlyWhereTryAgainWritesNowTests(TheRetiredVersionWaitsForTryAgainTests):
    """CHECK-1 of B1's second refutation (the lead's D792 (4)): `retired` says Try again writes the note in the new
    version NOW, and on ad0b752ad it was said where Try again's own write then failed - at the ceiling (one more send's
    worst case past it), at the live gate, or because its request could not be built. Now it is said only where steps 6
    to 8 of Try again's job hold for the request it would send (counted free as step 7 counts one; nothing reserved or
    sent); else the plain words, `unavailable`, as B1 said. Made-up words; FakeWriter, no provider call."""
    test_a_write_in_version_2_fails_unavailable_sends_nothing_and_try_again_writes_it_in_3 = None
    test_a_write_again_queued_in_version_2_before_the_switch_fails_unavailable_until_try_again = None
    test_retired_is_said_only_where_its_words_are_true_else_the_write_fails_as_before = None

    def spent(self, dictation, usd):
        """The dictation's spend so far set to ``usd``: one speech run of its priced at that cost."""
        speech = ds.speech_run(dictation, now=NOW)
        dm.DictationRun.objects.filter(pk=speech.pk).update(cost_units=int(Decimal(usd) * UNITS))

    def test_retired_only_where_try_again_writes_now_the_ceiling_the_live_gate_and_its_request_included(self):
        ceiling = Decimal(settings.DICTATION_CEILING_USD)
        worst, least = note_request.worst_case_usd(5_000), note_request.worst_case_usd(1)
        self.assertTrue(least + Decimal('1.69') <= ceiling < worst + Decimal('1.69'),
                        'only the count tells: the least worst case fits, the counted one does not')

        real_for_draft = note_request.for_draft

        def refuse_three(dictation, transcript, template):
            if template.version == 3:
                raise note_request.RequestRefused('synthetic: version 3\'s request cannot be built')
            return real_for_draft(dictation, transcript, template)

        class NoCount(FakeWriter):
            def count_input_tokens(self, request):
                super().count_input_tokens(request)
                return None
        cases = (  # (what holds now, the spend, the settings then, the patch then, the writer, words, then Try again)
            # MOVED by lane B's B6k (the owner's D889): Try again's table note reserves its writer's AND its table
            # checker's worst cases together, so the spends that leave room for one and not the other move with them
            # (1.69 -> 1.00 and 1.60 -> 0.90: at counts of 5,000 the two worst cases are $1.336 and $0.696)
            ('one more send fits the ceiling only at the least worst case: its count says it does not', '1.00', {}, None,
             FakeWriter, stage.UNAVAILABLE, stage.CEILING),
            ('the live gate refuses (no owner\'s go named)', '0', {'NOTE_AUTHORIZATION_REF': ''}, None, FakeWriter,
             stage.UNAVAILABLE, stage.UNAVAILABLE),
            ('the request Try again would send cannot be built', '0', {},
             lambda: mock.patch.object(note_request, 'for_draft', side_effect=refuse_three), FakeWriter,
             stage.UNAVAILABLE, stage.UNAVAILABLE),
            ('its count does not come back', '0', {}, None, NoCount, stage.UNAVAILABLE, stage.BUSY),
            ('the control: room under the ceiling', '0.90', {}, None, FakeWriter, stage.RETIRED, ''),
        )
        for name, usd, overrides, patched, made, said, then in cases:
            with self.subTest(name):
                dictation, _transcript, job = self.table_dictation(template=library.load('vein.duplex', 2))
                self.spent(dictation, usd)
                writer = made(dictation, [written(tables.tag(tables.table_answer()))])
                with override_settings(**overrides), (patched() if patched is not None else mock.patch.dict({})):
                    self.assertEqual(self.loop(writer, job), dm.DictationJob.FAILED)
                    self.assertEqual(self.state(dictation), (dm.Dictation.FAILED, said))
                    self.assertEqual(job_error(job), stage.ERRORS[said])
                    self.assertEqual((writer.sends, self.note_runs(dictation), self.drafts(dictation)), ([], [], []))
                    response = self.write_again('vein.duplex', dictation)  # the page's Try again, pressed
                    self.assertEqual(response.status_code, 200, response.content[:300])
                    [queued] = self.queued(dictation)
                    end = self.loop(writer, queued)
                if said == stage.RETIRED:  # the words were true: Try again wrote the note at once
                    self.assertEqual((end, self.state(dictation)), (dm.DictationJob.SUCCEEDED, (dm.Dictation.REVIEW, '')))
                    self.assertEqual(len(writer.sends), 1)
                else:  # and where they would have been false, Try again meets what the words did not promise
                    self.assertEqual((end, self.state(dictation), writer.sends), (dm.DictationJob.FAILED,
                                                                                   (dm.Dictation.FAILED, then), []))


class TheGuidesSayTheFormTests(SimpleTestCase):
    def test_the_guides_say_the_write_again_goes_in_the_text_form_and_why(self):
        guides = {'ARCHITECTURE.md': ' '.join((settings.BASE_DIR / 'ARCHITECTURE.md').read_text(encoding='utf-8')
                                              .split()),
                  'dictation.note.stage': ' '.join(stage.__doc__.split()),
                  'dictation.note.request': ' '.join(note_request.__doc__.split())}
        for name, text in guides.items():
            with self.subTest(guide=name):
                self.assertIn('D734', text)
                self.assertIn('text form', text)
                self.assertIn('the minimal valid JSON', text)  # why: the format's empty collapse
        self.assertIn('The write again is sent in the text form (D734)', guides['ARCHITECTURE.md'])
        self.assertIn('the first send is unchanged', guides['ARCHITECTURE.md'].lower())

    def test_the_ds_d_12_amendment_gains_a_dated_line_appended_below_what_was_there(self):
        repository = settings.BASE_DIR.parent
        if not (repository / 'docs' / 'foundation').is_dir():
            self.skipTest("not the repository's tree (the image holds cpt-studio alone): no rulings to read")
        data = (repository / RULINGS_FILE).read_bytes()
        size, digest = RULINGS_AT_B004BCAD
        self.assertEqual(sha(data[:size]), digest, 'every byte that was there is kept: the line is appended below')
        added = data[size:].decode('utf-8')
        self.assertTrue(added.startswith('\n' + DATED_LINE), added[:80])
        self.assertEqual(added.count(DATED_LINE), 1)
        line = ' '.join(added.split())
        for words in ('text form', 'output_config.format', 'the minimal valid JSON', 'one surrounding code fence',
                      'the first send is unchanged'):
            self.assertIn(words, line)
