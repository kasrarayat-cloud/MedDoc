"""Lane N's test support (not a test module: the suite tool runs tests/test_*.py only). Synthetic data only.

- Synthetic templates in lane T's format as SPEC 3.7 and revision 5 restrict it (the real ones are lane T's): every
  section exact, upper endoscopy's findings numbered, V1-D-26's fixed line as `sedation_elsewhere_line`.
- Session: one draft driven through the pure checks exactly as the note route drives it - every act validated on the
  state it would change, edits and decisions numbered as their two tables number them, a decision recording the last
  edit's id - so a test reads the same evaluation the sign view recomputes.
- review_dictation(): a dictation in review with its confirmed transcript, its note run and its draft, through
  lane F's factories.
- Fakes for what other lanes have not merged yet: lane T's library (load, enabled_templates), lane R's renderers and
  hand-off (the hand-off a real intake.create_encounter, so the transaction is the real one), lane F's note-file store
  (files in a tempfile.TemporaryDirectory under TMPDIR, removed with the test).
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import tempfile
import types
import uuid
from unittest import mock

from dictation import audio_store, handoff, library, printzone
from dictation import models as dm
from dictation.note import checks, schema
from dictation.render import note_document, note_docx, note_pdf, note_text
from studio import intake
from tests import dictation_support as ds

LINE = 'Moderate sedation: documented in the {} note of this session.'
CHOICE = 'My moderate sedation is documented in the {} note of this session'


def _template(template_id, title, print_title, other_procedure, findings_shape='numbered'):
    return {
        'schema': 'dictation-template@1', 'id': template_id, 'version': 1, 'specialty': 'gastroenterology',
        'kind': 'procedure', 'form': 'report', 'title': title, 'print_title': print_title, 'goes_to_coding': True,
        'sections': [
            {'key': 'procedure', 'title': 'Procedure', 'required': True, 'shape': 'paragraphs'},
            {'key': 'indication', 'title': 'Indication', 'required': False, 'shape': 'paragraphs'},
            {'key': 'sedation', 'title': 'Sedation and monitoring', 'required': False, 'shape': 'paragraphs'},
            {'key': 'findings', 'title': 'Findings', 'required': False, 'shape': findings_shape},
            {'key': 'impression', 'title': 'Impression', 'required': False, 'shape': 'numbered'},
            {'key': 'additional', 'title': 'Additional comments', 'required': False, 'shape': 'paragraphs'},
        ],
        'facts': [
            {'key': 'indication_type', 'kind': 'coding', 'scope': 'note', 'section': 'indication',
             'ask': 'Was this a screening, surveillance or diagnostic procedure?', 'label': 'Indication type'},
            {'key': 'sedation_time', 'kind': 'coding', 'scope': 'note', 'section': 'sedation',
             'applies': 'the endoscopist gave moderate sedation', 'ask': 'Start and stop time of sedation?',
             'label': 'Sedation time'},
            {'key': 'lesion_site', 'kind': 'coding', 'scope': 'finding', 'section': 'findings',
             'ask': 'Where was it?', 'label': 'Site'},
            {'key': 'lesion_action', 'kind': 'coding', 'scope': 'finding', 'section': 'findings',
             'ask': 'What was done, and with which tool?', 'label': 'What was done'},
        ],
        'sedation_elsewhere_choice': CHOICE.format(other_procedure),
        'sedation_elsewhere_line': LINE.format(other_procedure),
        'sha256': hashlib.sha256(template_id.encode()).hexdigest(),
    }


COLONOSCOPY = _template('gi.colonoscopy', 'Colonoscopy', 'Colonoscopy Report', 'upper endoscopy')
EGD = _template('gi.egd', 'Upper endoscopy', 'Upper Endoscopy (EGD) Report', 'colonoscopy')
# A template with no facts and no required section: the list's plants read the accounting alone, with no flag or gap
# in the way
PLAIN = {**copy.deepcopy(COLONOSCOPY), 'facts': []}
for _section in PLAIN['sections']:
    _section['required'] = False
TEMPLATES = {(COLONOSCOPY['id'], 1): COLONOSCOPY, (EGD['id'], 1): EGD}
OTHERS = {EGD['id']: EGD['print_title']}  # what compose passes for a colonoscopy draft
NAME = 'Dr Signer Synthetic'
USERNAME = 'dictator-test'
PRACTICE = 'Synthetic GI practice'


def segs(*texts):
    """segments@1 rows: S1..Sn, as the confirmed TranscriptVersion stores them."""
    return [{'label': f'S{number}', 'text': text} for number, text in enumerate(texts, start=1)]


def src(segment, words=''):
    return {'segment': segment, 'words': words}


def sentence(*sources, text='writer text'):
    return {'text': text, 'sources': list(sources)}


def aside(segment, words, why='filler', kept_as=()):
    return {'segment': segment, 'words': words, 'why': why, 'kept_as': list(kept_as)}


def fact(key, status, *sources, item=0, missing=''):
    return {'fact': key, 'item': item, 'status': status, 'sources': list(sources), 'missing': missing}


def answer(sections, *, facts=(), set_aside=(), fits=True, better=''):
    """The writer's raw answer: ``sections`` {section key: [item, ...]}, each item a list of sentences."""
    return {'template_fit': {'fits': fits, 'better_template': better, 'why': 'synthetic'},
            'sections': [{'section': key, 'items': [{'sentences': list(item)} for item in items]}
                         for key, items in sections.items()],
            'facts': list(facts), 'set_aside': list(set_aside)}


def stored(raw, template=COLONOSCOPY):
    return schema.read_answer(json.dumps(raw), template=template,
                              other_template_ids=[t for (t, _) in TEMPLATES if t != template['id']])


class Session:
    """One draft through the pure checks, every act validated first (see the module)."""

    def __init__(self, raw, texts, *, template=PLAIN, typed=None, name=NAME, username=USERNAME, others=None,
                 practice=PRACTICE):
        self.template, self.texts = template, list(texts)
        self.answer = stored(raw, template)
        self.typed = dict(ds.TYPED if typed is None else typed)
        self.name, self.username, self.practice = name, username, practice
        self.others = dict(OTHERS if others is None else others)
        self.acts, self.edits, self.decisions = [], 0, 0

    def evaluation(self):
        return checks.evaluate(self.template, self.answer, segs(*self.texts), acts=self.acts, typed=self.typed,
                               name_to_print=self.name, username=self.username, other_templates=self.others,
                               practice_name=self.practice)

    def do(self, op):
        current = self.evaluation()
        kind, made = checks.validate_op(current, op)
        if kind == 'edit':
            self.edits += 1
            self.acts.append(('edit', self.edits, made))
        else:
            self.decisions += 1
            data = {'after_edit': current.last_edit}
            if 'sentence' in made:
                data['sentence'] = made['sentence']
            self.acts.append(('decision', self.decisions, made['start'], made['end'], made['choice'], data))
        return self.evaluation()

    def refused(self, op):
        before = list(self.acts)
        try:
            self.do(op)
        except checks.OpRefused as refused:
            assert self.acts == before
            return refused.code
        raise AssertionError(f'{op} was accepted')


def entry(evaluation, start, end):
    return evaluation.entry_by_key[(start, end)]


def texts_of(evaluation, section):
    """The printed lines of ``section`` in the shown text, laid out by lane R's note_text (DICT-R-2): every line after
    its heading up to the blank line that ends it - an item's sentences one line, each fixed line its own."""
    lines, inside = [], False
    for line in evaluation.shown_lines:
        if line.kind == 'heading':
            inside = line.key == section
        elif line.kind == 'blank':
            inside = False
        elif inside:
            lines.append(line.text)
    return lines


def composed_lines(composition, section):
    """The printed lines of ``section`` in a composition's `lines` (compose.compose's answer)."""
    heading = next(shown['heading'] for shown in composition['sections'] if shown['key'] == section)
    start = composition['lines'].index(heading) + 1
    return composition['lines'][start:composition['lines'].index('', start)]


def open_kinds(evaluation):
    return sorted({item['kind'] for item in evaluation.open})


# --- database fixtures ------------------------------------------------------------------------------------------------

def review_dictation(membership, raw, texts, *, template=COLONOSCOPY, typed=None, now=None):
    """(dictation, draft): a dictation in review whose live draft is ``raw`` read strictly, written from ``texts``."""
    made = ds.dictation(membership, state=dm.Dictation.REVIEW, template_id=template['id'], typed=typed, now=now)
    confirmed = dm.TranscriptVersion.objects.create(
        dictation=made, kind=dm.TranscriptVersion.DOCTOR, text=' '.join(texts), segments=segs(*texts),
        sha256=ds.sha(' '.join(texts)), created_by=membership.user)
    run = dm.DictationRun.objects.create(
        dictation=made, purpose=dm.DictationRun.WRITE_NOTE, account=dm.DictationRun.ANTHROPIC,
        state=dm.DictationRun.SUCCEEDED, sent=True, request_sha256=ds.sha(uuid.uuid4().hex),
        requested_by=membership.user, worst_case_units=134_000_000)
    answer_row = stored(raw, template)
    draft = dm.NoteDraft.objects.create(dictation=made, run=run, transcript=confirmed, template_id=template['id'],
                                        template_version=template['version'], template_sha256=template['sha256'],
                                        answer=answer_row, answer_sha256=schema.answer_sha256(answer_row))
    return made, draft


# --- fakes for lanes T, R and F ---------------------------------------------------------------------------------------
# Each keeps lane R's real contract (note_document.build reads the NoteSignature being signed and makes a document with
# its reference and its signature line; note_text.render is the composition's lines, a line end and that line; the
# hand-off returns the revision and writes the one DictationLink), so lane N's sign is tested against what lane R does;
# tests/test_dictation_sign_path.py runs the real lanes together.

def signature_line(document):
    return document.signature_line


def fake_build(composition, signature):
    stamp = printzone.stamp(signature.signed_at)  # "14 Jan 2027, 9:30 PM PST", as lane R's build reads the zone
    day, time = stamp.split(', ', 1)
    return types.SimpleNamespace(
        composition=copy.deepcopy(composition), signature=signature, reference=note_document.reference(signature.pk),
        note_version=note_document.NOTE_VERSION,
        signature_line=f'Electronically signed by {signature.print_name.name} on {day} at {time}')


def fake_text(document):
    return '\n'.join(document.composition['lines'] + [signature_line(document)])


def fake_pdf(document):
    return b'%PDF-synthetic ' + hashlib.sha256(fake_text(document).encode()).hexdigest().encode()


def fake_docx(document):
    return b'PK-synthetic ' + hashlib.sha256(fake_text(document).encode()).hexdigest().encode()


def fake_hand_off(*, dictation, signature, text, membership, user, service_date, insurance):
    encounter = intake.create_encounter(membership=membership, user=user, title='Dictated note',
                                        service_date=service_date, insurance=insurance, text=text,
                                        client_key=signature.pk)
    encounter.refresh_from_db()
    revision = encounter.current_revision
    dm.DictationLink.objects.create(dictation=dictation, signature=signature, revision=revision,
                                    text_sha256=hashlib.sha256(text.encode('utf-8')).hexdigest())
    return revision


class FakeLanes:
    """Patches lane T's library, lane R's renderers and hand-off and lane F's note-file store for one test case;
    ``files`` lists every file the fake store holds, by name."""

    def __init__(self, case, *, templates=None, enabled=None):
        self.directory = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        case.addCleanup(self.directory.cleanup)
        self.templates = dict(TEMPLATES if templates is None else templates)
        self.enabled = list(enabled) if enabled is not None else [COLONOSCOPY, EGD]
        self.removed = []
        for target, name, value in (
                (library, 'load', self.load), (library, 'enabled_templates', lambda category: list(self.enabled)),
                (note_document, 'build', fake_build), (note_pdf, 'render', fake_pdf),
                (note_docx, 'render', fake_docx), (note_text, 'render', fake_text),
                (handoff, 'hand_off', fake_hand_off), (audio_store, 'store_note_file', self.store),
                (audio_store, 'remove_file', self.remove)):
            patcher = mock.patch.object(target, name, value)
            patcher.start()
            case.addCleanup(patcher.stop)

    def load(self, template_id, version):
        return self.templates[(template_id, version)]

    def store(self, dictation, fmt, data):
        name = uuid.uuid4().hex + uuid.uuid4().hex[:16] + ('.pdf' if fmt == 'pdf' else '.docx')
        with open(os.path.join(self.directory.name, name), 'xb') as handle:
            handle.write(data)
        return audio_store.StoredFile(name=name, sha256=hashlib.sha256(data).hexdigest(), size=len(data))

    def remove(self, dictation, name):
        self.removed.append(name)
        os.unlink(os.path.join(self.directory.name, name))
        return True

    @property
    def files(self):
        return sorted(os.listdir(self.directory.name))


# --- the routes, through the gate -------------------------------------------------------------------------------------

CLEAN_TEXTS = ['Colonoscopy with cold snare polypectomy.', 'Screening, average risk.',
               'Moderate sedation from 9:02 to 9:20.',
               'In the sigmoid colon a 5 mm polyp was removed with a cold snare.']


def clean_answer(**changes):
    """A colonoscopy draft every check passes: each segment one sentence of its section, each fact dictated in place."""
    sections = {'procedure': [[sentence(src('S1'))]], 'indication': [[sentence(src('S2'))]],
                'sedation': [[sentence(src('S3'))]], 'findings': [[sentence(src('S4'))]]}
    facts = [fact('indication_type', 'dictated', src('S2', 'Screening,')),
             fact('sedation_time', 'dictated', src('S3', 'from 9:02 to 9:20.')),
             fact('lesion_site', 'dictated', src('S4', 'In the sigmoid colon'), item=1),
             fact('lesion_action', 'dictated', src('S4', 'removed with a cold snare.'), item=1)]
    made = answer(changes.pop('sections', sections), facts=changes.pop('facts', facts),
                  set_aside=changes.pop('set_aside', ()), fits=changes.pop('fits', True),
                  better=changes.pop('better', ''))
    assert not changes, changes
    return made


def make_route_case():
    """The base of lane N's route tests (made by a function so this module defines no TestCase of its own)."""
    from django.test import TestCase, override_settings

    from dictation.note import compose

    @override_settings(DICTATION='on', ROOT_URLCONF='tests.dictation_note_urls')
    class NoteRouteCase(TestCase):
        def setUp(self):
            self.lanes = FakeLanes(self)
            self.workspace = ds.practice()
            self.user, self.membership = ds.reviewer(self.workspace, name_to_print=NAME)
            self.client.force_login(self.user)

        def post(self, dictation, route, body):
            return self.client.post(f'/api/dictations/{dictation.pk}/{route}', data=json.dumps(body),
                                    content_type='application/json')

        def payload(self, dictation):
            return compose.review_payload(dm.Dictation.objects.get(pk=dictation.pk))

        def revision(self, dictation):
            """The review's revision, as the page reads it and sends it back with each act (the lead's D800 (2))."""
            return self.payload(dictation)['revision']

        def act(self, dictation, op, *, status=200):
            payload = self.payload(dictation)
            response = self.post(dictation, 'note', {'draft': payload['draft'], 'revision': payload['revision'], 'op': op})
            self.assertEqual(response.status_code, status, response.content)
            return response.json()

        def refusal(self, response):
            return response.json().get('details', {}).get('refusal')

    return NoteRouteCase
