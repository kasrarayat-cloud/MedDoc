"""What the agents answer, for Dictation's tests: each step runs through the dictation loop's own claim and run (dictation.
worker), its answer given here instead of by a model. Synthetic data only. Not a test module."""
from __future__ import annotations

import contextlib
import copy
import json
from unittest import mock

from django.test import override_settings

from dictation import library, worker
from dictation import models as dm
from dictation.agents import steps
from studio.fable import client as fable_client
from tests import dictation_support as ds

HEAR, WRITE, CHECK, FIX = steps.STEPS  # DictationJob's kinds, in the order they run
COLONOSCOPY, LETTER, TAPER = 'gastroenterology.colonoscopy', 'general.letter', 'schedules.tapering_schedule'
SAID = ('This is a colonoscopy report.',
        'The indication is average risk screening.',
        'In the ascending colon there was a 6 mm sessile polyp, removed with a cold snare.',
        'In the sigmoid colon there was a 4 mm polyp, removed with cold forceps.',
        'Repeat colonoscopy in five years.')
NOTE = {
    'title': 'Colonoscopy Report',
    'sections': [
        {'title': 'Indication', 'as': 'text', 'lines': [{'text': 'Average risk screening.', 'from': ['S2']}]},
        {'title': 'Polyps', 'as': 'table', 'columns': ['Location', 'Size', 'Shape', 'Removal'], 'rows': [
            {'cells': ['Ascending colon', '6 mm', 'Sessile', 'Cold snare'], 'from': ['S3']},
            {'cells': ['Sigmoid colon', '4 mm', '', 'Cold forceps'], 'from': ['S4']}], 'lines': []},
        {'title': 'Plan', 'as': 'list', 'lines': [{'text': 'Repeat colonoscopy in five years.', 'from': ['S5']}]}],
    'not_said': ['Quality of the bowel preparation'],
    'heard': {'patient': '', 'date_of_birth': '', 'date_of_service': '', 'place_of_service': '',
              'referring_clinician': ''}}
NOTHING_WRONG = {'findings': []}
WRONG_SIZE = {'kind': 'changed', 'line': 'N2', 'said': ['S3'],
              'note': 'The polyp was said to be 6 mm; the row says 16 mm.', 'do': 'replace', 'section': '', 'after': '',
              'fix': ['Ascending colon', '6 mm', 'Sessile', 'Cold snare']}
DOUBT = {'kind': 'unclear', 'line': 'N3', 'said': ['S4'], 'note': 'The shape of the sigmoid polyp was not said.',
         'do': '', 'section': '', 'after': '', 'fix': ''}
# the note of the visit ds.TALK, as WRITE answers it: who it takes each voice for stands first
VISIT_NOTE = {
    'voices': {'V1': 'doctor', 'V2': 'patient', 'V3': "patient's daughter"},
    'title': 'Gastroenterology Follow-up Visit',
    'sections': [
        {'title': 'Interval history', 'as': 'text', 'lines': [
            {'text': 'Heartburn much better on omeprazole: twice this month, once after a late meal.',
             'from': ['S2', 'S3', 'S4']},
            {'text': 'No trouble swallowing, no black stools, weight unchanged.', 'from': ['S5', 'S6', 'S11', 'S12']},
            {'text': 'Forgets the evening tablet about three times a week.', 'from': ['S8']}]},
        {'title': 'Medications', 'as': 'table', 'columns': ['Medication', 'Dose', 'How often', 'Note'], 'rows': [
            {'cells': ['Omeprazole', '20 mg', 'Before breakfast', 'Evening dose stopped today'],
             'from': ['S2', 'S10', 'S17']}], 'lines': []},
        {'title': 'Examination', 'as': 'text', 'lines': [
            {'text': 'Abdomen soft, no tenderness, no mass.', 'from': ['S13', 'S14']}]},
        {'title': 'Results', 'as': 'list', 'lines': [
            {'text': 'Blood count last week normal, hemoglobin 13.2.', 'from': ['S15']},
            {'text': 'Endoscopy in March normal.', 'from': ['S18', 'S19']}]},
        {'title': 'Assessment and plan', 'as': 'list', 'lines': [
            {'text': 'Reflux disease, well controlled: stop the evening omeprazole, continue 20 mg before breakfast.',
             'from': ['S16', 'S17']},
            {'text': 'No endoscopy now.', 'from': ['S18', 'S19']}]},
        {'title': 'Follow-up', 'as': 'text', 'lines': [
            {'text': 'In six months; sooner if swallowing gets hard or the heartburn comes back.',
             'from': ['S20', 'S21']}]}],
    'not_said': ['Vital signs', 'Allergies'],
    'heard': {'patient': '', 'date_of_birth': '', 'date_of_service': '', 'place_of_service': '',
              'referring_clinician': ''}}
LIVE = {'DICTATION': 'on', 'NOTE_MODE': 'live', 'NOTE_AUTHORIZATION_REF': 'D-SYNTHETIC (a test value)',
        'SYNTHETIC_ONLY': True}


def heard(type_id=COLONOSCOPY, **more):
    found = library.find(type_id)
    return {'type': type_id, 'name': found.name if found else '', 'kind': found.kind if found else '', 'sure': True,
            'why': 'The doctor says so.', **more}


def note(**changes):
    return {**copy.deepcopy(NOTE), **changes}


def sectioned(title, *texts):
    """A section of ``texts``, each a line of its own."""
    return {'title': title, 'as': 'text', 'lines': [{'text': text, 'from': ['S3']} for text in texts]}


def wrong_note():
    """The note with the first polyp's size wrong."""
    made = note()
    made['sections'][1]['rows'][0]['cells'][1] = '16 mm'
    return made


def outcome(text, *, stop='end_turn', model=steps.OPUS):
    return fable_client.message_outcome(
        {'id': 'msg_synthetic', 'type': 'message', 'role': 'assistant', 'model': model,
         'content': [{'type': 'thinking', 'thinking': ''}, {'type': 'text', 'text': text}], 'stop_reason': stop,
         'usage': {'input_tokens': 4000, 'output_tokens': 1500}}, sent=True)


def refused(status, error_type, *, state='failed', kind='failed', hold=''):
    return fable_client.Outcome(state=state, sent=True, failure_kind=kind, http_status=status, error_type=error_type,
                                hold=hold, usage={'input_tokens': 0, 'output_tokens': 0})


class Sender:
    """Each step's ``answers`` in turn: an object (the JSON that ends the text), a text, an Outcome, or an exception to
    raise. ``sent`` keeps (step, what the agent was given to read), ``requests`` each whole request beside its step."""
    mode, endpoint = 'live', fable_client.ENDPOINT

    def __init__(self, answers, counted=4000):
        self.answers, self.counted, self.sent = {step: list(given) for step, given in answers.items()}, counted, []
        self.requests = []
        self.step_of = {agent.system + more: step for step, agent in steps.AGENTS.items()
                        for more in ('', agent.addendum)}
        # a visit's instruction stands in the place of a dictation's
        self.step_of.update({agent.visit: step for step, agent in steps.AGENTS.items() if getattr(agent, 'visit', '')})

    def count_input_tokens(self, request):
        return self.counted.pop(0) if isinstance(self.counted, list) else self.counted

    def send(self, request):
        step = self.step_of[request.params['system']]
        self.requests.append((step, request))
        self.sent.append((step, request.params['messages'][0]['content'][0]['text']))
        given = self.answers[step].pop(0)
        if isinstance(given, Exception):
            raise given
        if isinstance(given, fable_client.Outcome):
            return given
        return outcome(given if isinstance(given, str) else 'I read both.\n' + json.dumps(given),
                       model=request.params['model'])

    def read_by(self, step):
        return [text for name, text in self.sent if name == step]


@contextlib.contextmanager
def answering(answers, **more):
    """The agents answer ``answers`` ({step: [answer, ...]}) in a live configuration; nothing is ever sent."""
    fake = Sender(answers, **more)
    with override_settings(**LIVE), mock.patch.object(steps, 'sender', return_value=fake), \
            mock.patch.object(steps, 'BUSY_SECONDS', 0):
        yield fake


def loop(limit=20):
    """The dictation loop until nothing is queued: the kinds of the jobs it ran and how each ended."""
    ran = []
    while (job := worker.claim_next()) is not None:
        worker.run_job(job)
        job.refresh_from_db()
        ran.append((job.kind, job.state))
        assert len(ran) <= limit, 'the loop goes on'
    return ran


def says(made, said, step=WRITE):
    """The words ``said``, confirmed by the doctor of ``made``, a dictation, and its next ``step`` queued ('': none)."""
    text = ' '.join(said)
    dm.TranscriptVersion.objects.create(
        dictation=made, kind=dm.TranscriptVersion.DOCTOR, text=text, sha256=ds.sha(text), created_by=made.author,
        segments=[{'label': f'S{number}', 'text': line, 'start_ms': None, 'end_ms': None}
                  for number, line in enumerate(said, 1)])
    dm.Dictation.objects.filter(pk=made.pk).update(state=dm.Dictation.WRITING)
    if step:
        dm.DictationJob.objects.create(dictation=made, kind=step, requested_by=made.author)
    made.refresh_from_db()


def talked(membership, said=ds.TALK, *, breaks=(), kind=ds.VISIT_KIND.id, typed=None, queue=True):
    """A visit whose talk ``said`` has just been written down, ``breaks`` in it: in Auto without a ``kind``; its first step
    queued."""
    made = ds.visit(membership, state=dm.Dictation.WRITING, kind=library.find(kind) if kind else None, typed=typed,
                    said=said, breaks=breaks)
    if queue:
        dm.DictationJob.objects.create(dictation=made, kind=WRITE if kind else HEAR, requested_by=made.author)
    return made


def confirmed(membership, said=SAID, *, kind=COLONOSCOPY, typed=None, queue=True):
    """A dictation whose doctor has just confirmed the words ``said``: in Auto without a ``kind``; its first step queued."""
    found = library.find(kind) if kind else None
    made = ds.dictation(membership, state=dm.Dictation.WRITING, typed=typed)
    dm.Dictation.objects.filter(pk=made.pk).update(
        choose_mode=dm.Dictation.DOCTOR if found else dm.Dictation.AUTO, template_id=found.id if found else '',
        template_version=found.version if found else 0, template_sha256=found.sha256 if found else '')
    says(made, said, '' if not queue else WRITE if found else HEAR)
    return made


def in_review(membership, answer=None, *, kind=COLONOSCOPY, said=SAID, checks=(NOTHING_WRONG,), fixes=(), typed=None):
    """A dictation whose note ``answer`` waits for its doctor, written and checked by the loop."""
    made = confirmed(membership, said, kind=kind, typed=typed)
    with answering({WRITE: [answer or note()], CHECK: list(checks), FIX: list(fixes)}):
        loop()
    made.refresh_from_db()
    assert made.state == dm.Dictation.REVIEW, made.state
    return made
