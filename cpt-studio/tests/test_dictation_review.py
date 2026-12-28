"""The doctor's review of a note the agents wrote (dictation.views_note, dictation.compose): every act on it, the check
and the note asked for again, and Sign - through the real routes behind the gate, the file store, both renderers and
the real hand-off into coding. Synthetic data only; the agents' answers are given (tests.dictation_agent_support)."""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import tempfile
import uuid
from datetime import timedelta
from types import SimpleNamespace
from unittest import mock

from django.db import OperationalError, transaction
from django.test import TestCase, override_settings
from django.utils import timezone

from dictation import audio_store, handoff, library, printzone, views_note
from dictation import models as dm
from dictation.agents import instructions
from dictation.agents import note as notes
from dictation.render import note_docx, note_pdf, note_text
from studio import billing, intake
from studio import models as house
from studio.fable import document as fable_document
from tests import dictation_agent_support as a
from tests import dictation_support as ds

Dictation, Job = dm.Dictation, dm.DictationJob
NAME = 'Dr Signer Synthetic'
PATIENT = 'ZZPATIENTZZ Synthetic'
TYPED = "Until the request listed next, the doctor's typed line"  # what the agents are told of one (agents.steps._store)


@override_settings(DICTATION='on', SYNTHETIC_ONLY=True, BILLING='off')
class ReviewCase(TestCase):
    maxDiff = None

    def setUp(self):
        self.enterContext(override_settings(STATE_DIR=self.enterContext(tempfile.TemporaryDirectory())))
        self.practice = ds.practice('Synthetic review practice')
        self.user, self.membership = ds.reviewer(self.practice, name_to_print=NAME)
        self.client = ds.doctor_client(self.user)

    def in_review(self, answer=None, **more):
        return a.in_review(self.membership, answer, **more)

    def detail(self, dictation):
        answer = self.client.get(f'/api/dictations/{dictation.pk}')
        self.assertEqual(answer.status_code, 200, answer.content[:300])
        return answer.json()

    def review(self, dictation):
        return self.detail(dictation)['review']

    def post(self, dictation, route, body):
        return self.client.post(f'/api/dictations/{dictation.pk}/{route}', json.dumps(body),
                                content_type='application/json')

    def one(self, dictation, op, **drawn):
        """The answer to one act on the note as it stands (or as ``drawn`` says)."""
        shown = self.review(dictation)
        return self.post(dictation, 'note', {'draft': shown['draft'], 'revision': shown['revision'], 'op': op, **drawn})

    def act(self, dictation, *ops):
        """The review after ``ops``, each made on the note as it stood then."""
        for op in ops:
            answer = self.one(dictation, op)
            self.assertEqual(answer.status_code, 200, answer.content[:300])
        return self.review(dictation)

    def drawn(self, dictation) -> dict:
        """What the page returns of the note it drew: its draft and its revision, null and null where there is none."""
        shown = self.review(dictation) or {'draft': None, 'revision': None}
        return {'draft': shown['draft'], 'revision': shown['revision']}

    def sign(self, dictation, shown=None, **drawn):
        """Sign on the page as it is drawn now, or with the digest ``shown`` or another draft or revision."""
        drawn = drawn if set(drawn) == {'draft', 'revision'} else {**self.drawn(dictation), **drawn}
        return self.post(dictation, 'sign', {**drawn, 'shown_sha256': shown or self.review(dictation)['shown_sha256'],
                                             'passkey': None})

    def again(self, dictation, template, **drawn):
        return self.post(dictation, 'write-again', {'template': template, **self.drawn(dictation), **drawn})

    def assert_refused(self, answer, why, status=409):
        self.assertEqual((answer.status_code, answer.json().get('details', {}).get('refusal')), (status, why),
                         answer.content[:300])

    def assert_nothing_signed(self, dictation):
        self.assertEqual(Dictation.objects.get(pk=dictation.pk).state, Dictation.REVIEW)
        self.assertFalse(dm.NoteSignature.objects.exists() or dm.NoteFile.objects.exists()
                         or dm.DictationLink.objects.exists())
        self.assertFalse(house.Encounter.objects.filter(workspace=self.practice).exists())
        self.assertFalse(house.AuditEvent.objects.filter(event__in=('dictation.signed', 'dictation.handed_off')).exists())
        self.assertEqual(list(audio_store.stored_entries(self.practice.pk)), [])


def said(review) -> list:
    """The note's lines and rows as (id, words, whose)."""
    return [(item['id'], item.get('text', item.get('cells')), item['by'])
            for section in review['note']['sections'] for item in (*section['rows'], *section['lines'])]


class TheDoctorsEditsTests(ReviewCase):
    def test_every_edit_is_kept_behind_the_draft_and_drawn_as_the_doctors(self):
        dictation = self.in_review()
        draft = dm.NoteDraft.objects.get(dictation=dictation)
        stored = json.dumps(draft.answer)
        after = self.act(dictation, {'op': 'title', 'text': '  Screening   colonoscopy '},
                         {'op': 'heading', 'section': 'T2', 'text': 'Polyps removed'},
                         {'op': 'line', 'id': 'N1', 'text': 'Screening, average risk.'},
                         {'op': 'line', 'id': 'N3', 'cells': ['Sigmoid colon', '4 mm', 'Sessile', 'Cold forceps']},
                         {'op': 'add', 'section': 'T2', 'cells': ['Rectum', '2 mm', '', 'Cold forceps'], 'after': 'N2'},
                         {'op': 'add', 'section': 'T3', 'text': 'High fiber diet.'},
                         {'op': 'remove', 'id': 'N4'})
        self.assertEqual((after['note']['title'], after['note']['sections'][1]['title'], after['revision']),
                         ('Screening colonoscopy', 'Polyps removed', 8))  # the check's own row counts
        self.assertEqual(said(after), [
            ('N1', 'Screening, average risk.', 'doctor'),
            ('N2', ['Ascending colon', '6 mm', 'Sessile', 'Cold snare'], 'agent'),
            ('D6', ['Rectum', '2 mm', '', 'Cold forceps'], 'doctor'),
            ('N3', ['Sigmoid colon', '4 mm', 'Sessile', 'Cold forceps'], 'doctor'),
            ('D7', 'High fiber diet.', 'doctor')])
        draft.refresh_from_db()
        self.assertEqual(json.dumps(draft.answer), stored, 'the draft itself is never changed')
        for row in house.AuditEvent.objects.filter(event='dictation.note_edited'):
            self.assertEqual(set(row.data), {'dictation', 'draft', 'act', 'edits'})

    def test_a_section_left_empty_goes_and_a_note_left_empty_cannot_be_signed(self):
        dictation = self.in_review()
        after = self.act(dictation, {'op': 'remove', 'id': 'N1'}, {'op': 'line', 'id': 'N4', 'text': ' '},
                         {'op': 'remove', 'id': 'N2'})
        self.assertEqual([section['id'] for section in after['note']['sections']], ['T2'])
        after = self.act(dictation, {'op': 'line', 'id': 'N3', 'cells': ['', ' ', '', '']})
        self.assertEqual((after['note']['sections'], after['open'], after['can_sign'], after['shown_sha256']),
                         ([], {'empty': ['note']}, False, ''))

    def test_an_act_on_a_note_that_moved_on_is_refused_and_keeps_nothing(self):
        dictation = self.in_review()
        shown = self.review(dictation)
        self.act(dictation, {'op': 'remove', 'id': 'N4'})
        rows = dm.NoteEdit.objects.count()
        edit = {'op': 'line', 'id': 'N1', 'text': 'Typed in another tab.'}
        self.assert_refused(self.one(dictation, edit, revision=shown['revision']), 'changed')
        self.assert_refused(self.one(dictation, edit, draft=shown['draft'] + 1), 'draft')
        self.assert_refused(self.one(dictation, {'op': 'line', 'id': 'N4', 'text': 'Back.'}), 'gone')
        self.assert_refused(self.one(dictation, {'op': 'add', 'section': 'T9', 'text': 'Nowhere.'}), 'gone')
        now = self.review(dictation)
        Dictation.objects.filter(pk=dictation.pk).update(state=Dictation.WRITING)
        self.assert_refused(self.post(dictation, 'note', {'draft': now['draft'], 'revision': now['revision'], 'op': edit}),
                            'state')
        self.assertEqual(dm.NoteEdit.objects.count(), rows)

    def test_an_act_is_one_of_the_doctors_with_exactly_its_keys(self):
        """The page can never write a check of its own, name a source, or send what the database cannot hold."""
        dictation = self.in_review()
        rows = dm.NoteEdit.objects.count()
        for op in ({'op': 'check', 'state': 'done', 'findings': []}, {'op': 'carry'}, {'op': 'line', 'id': 'N1'},
                   {'op': 'add', 'section': 'T1', 'text': 'x', 'from': ['S1']}, {'op': 'title', 'text': 'x', 'by': 'agent'},
                   {'op': 'move', 'id': 'N1', 'section': 'T2'}, {'op': 'title', 'text': 'x', 'finding': 1},
                   {'op': 'remove', 'id': 'N1', 'finding': 'F1'}, {'op': 'add', 'section': 'T1', 'text': 'x', 'finding': 'F1'},
                   {'op': 'ask', 'text': 'x', 'finding': 'F1'}, {'op': 'field', 'field': 'insurance', 'value': 'medicare', 'finding': 'F1'},
                   {'op': 'line', 'id': 'N1', 'text': 'a\u0000b'}, {'op': 'line', 'id': 'N1', 'text': ['Rectum']},
                   {'op': 'line', 'id': 'N2', 'cells': ['Rectum', 6, '', '']}, {'op': ['line']}, {}):
            with self.subTest(op):
                answer = self.one(dictation, op)
                self.assertEqual((answer.status_code, answer.json()['error']), (400, views_note.SHAPE))
        for body in ({'draft': 1, 'op': {}}, {'draft': '1', 'revision': 0, 'op': {}},
                     {'draft': True, 'revision': 0, 'op': {}}, {'draft': 1, 'revision': 0, 'op': {}, 'more': 1}):
            self.assertEqual(self.post(dictation, 'note', body).status_code, 400, body)
        for op in ({'op': 'line', 'id': 'N2', 'cells': ['Rectum']}, {'op': 'line', 'id': 'N2', 'cells': 'Rectum'},
                   {'op': 'line', 'id': 'N1', 'text': 'x' * 2001}, {'op': 'line', 'id': 'N2', 'text': 'Rectum'},
                   {'op': 'title', 'text': ' '}, {'op': 'heading', 'section': 'T1', 'text': 'x' * 161},
                   {'op': 'add', 'section': 'T1', 'text': ''}, {'op': 'field', 'field': 'place_of_service', 'value': 'x' * 201},
                   {'op': 'field', 'field': 'surgeon', 'value': 'x'}, {'op': 'ask', 'text': ' '}):
            with self.subTest(op):
                self.assert_refused(self.one(dictation, op), 'text')
        for section, cells in (('T2', ['Site', 'Size', 'Shape']), ('T2', ['Site', 'Size', 'Shape', 'size']),
                               ('T2', ['Site', 'Size', 'Shape', ' ']), ('T2', ['Site', 'Size', 'Shape', 'x' * 81]),
                               ('T1', ['Site', 'Size']), ('T2', 'Site')):
            with self.subTest(cells):
                self.assert_refused(self.one(dictation, {'op': 'columns', 'section': section, 'cells': cells}), 'columns')
        self.assertEqual(dm.NoteEdit.objects.count(), rows)

    def test_what_is_typed_is_canonical_single_spaced_text(self):
        after = self.act(self.in_review(), {'op': 'line', 'id': 'N1', 'text': 'Seen at the cafe\u0301\r\n  clinic.'})
        self.assertEqual(said(after)[0][1], 'Seen at the caf\u00e9 clinic.')

    def test_the_header(self):
        """Each field as it prints, what is wrong with it, and the value the doctor was heard to say when it differs."""
        heard = {**a.NOTE['heard'], 'patient': 'Jane Synthetic', 'date_of_service': '2027-01-15',
                 'place_of_service': ds.TYPED['place_of_service']}
        dictation = self.in_review(a.note(heard=heard), typed={**ds.TYPED, 'date_of_birth': '', 'insurance': 'commercial'})
        shown = {field['name']: field for field in self.review(dictation)['fields']}
        self.assertEqual((shown['date_of_birth']['problem'], shown['date_of_birth']['required']), ('date', True))
        self.assertEqual({name: (field['heard'], field['heard_shown']) for name, field in shown.items() if field['heard']},
                         {'patient': ('Jane Synthetic', 'Jane Synthetic'), 'date_of_service': ('2027-01-15', '15 Jan 2027')})
        self.assertEqual({field['heard_shown'] for field in shown.values() if not field['heard']}, {''})
        self.assertEqual(self.review(dictation)['open'], {'fields': ['date_of_birth']})
        for value in ('01/01/1970', '1970-1-1', '1970-02-30'):
            after = self.act(dictation, {'op': 'field', 'field': 'date_of_birth', 'value': value})
            self.assertEqual(after['open'], {'fields': ['date_of_birth']}, value)
        after = self.act(dictation, {'op': 'field', 'field': 'date_of_birth', 'value': ' 1970-01-01 '},
                         {'op': 'field', 'field': 'patient', 'value': 'Jane   Synthetic'},
                         {'op': 'field', 'field': 'referring_clinician', 'value': ''})
        shown = {field['name']: field for field in after['fields']}
        self.assertEqual((shown['date_of_birth']['shown'], shown['patient']['value'], shown['patient']['heard'],
                          after['can_sign']), ('1 Jan 1970', 'Jane Synthetic', '', True))
        self.assertEqual(Dictation.objects.get(pk=dictation.pk).typed['date_of_birth'], '', 'as started, it stays')
        for name, value, problem in (('patient', '', 'empty'), ('insurance', 'gold', 'insurance'),
                                     ('place_of_service', 'Room \u0663', 'unprintable')):
            after = self.act(dictation, {'op': 'field', 'field': name, 'value': value})
            self.assertEqual({field['name']: field['problem'] for field in after['fields']}[name], problem)
            self.assertIn(name, after['open']['fields'])
        rows = dm.NoteEdit.objects.count()
        for name in ('date_of_birth', 'insurance', 'patient'):  # never kept, so never drawn back on every open
            self.assert_refused(self.one(dictation, {'op': 'field', 'field': name, 'value': '1' * 2_000_000}), 'text')
        self.assertEqual(dm.NoteEdit.objects.count(), rows)

    def test_a_heading_no_file_can_print_is_named_and_never_keeps_the_note_from_opening(self):
        dictation = self.in_review()
        for title, shown in (('Indicati\u1c82n', ['CYRILLIC SMALL LETTER NARROW O']), ('Plan \u0261', ['LATIN CAPITAL LETTER SCRIPT G']),
                             ('Fentanyl 50 \u00b5g', [])):
            with self.subTest(title):
                after = self.act(dictation, {'op': 'heading', 'section': 'T1', 'text': title})
                self.assertEqual([(one['part'], one['section'], one['line'], one['what'])
                                  for one in after['open'].get('problems', [])], [('heading', 'T1', '', what) for what in shown])
        self.assertEqual(after['note']['sections'][0]['heading'], 'FENTANYL 50 \u00b5G')
        self.assertEqual(self.sign(dictation).status_code, 200)
        self.assertIn('\nFENTANYL 50 \u00b5G\n', dm.NoteSignature.objects.get(dictation=dictation).text)

    def test_a_column_title_no_file_can_print_is_named_and_can_be_changed(self):
        table = {**a.NOTE['sections'][1], 'columns': ['Location', 'Size \u0663', 'Shape', 'Removal']}
        made = a.note(sections=[a.NOTE['sections'][0], table])
        dictation = self.in_review(made, checks=(a.NOTHING_WRONG,) * 2, fixes=(made,))
        shown = self.review(dictation)
        self.assertEqual([(one['part'], one['section'], one['line'], one['what']) for one in shown['open']['problems']],
                         [('columns', 'T2', '', 'ARABIC-INDIC DIGIT THREE')])
        after = self.act(dictation, {'op': 'columns', 'section': 'T2', 'cells': ['Location', ' Size  3 ', 'Shape', 'Removal']})
        self.assertEqual((after['note']['sections'][1]['columns'], after['open']),
                         (['Location', 'Size 3', 'Shape', 'Removal'], {}))
        self.assertEqual(self.sign(dictation).status_code, 200)
        self.assertIn('Location: Ascending colon; Size 3: 6 mm;', dm.NoteSignature.objects.get(dictation=dictation).text)

    def test_a_name_the_doctor_typed_is_never_taken_for_a_vendors(self):
        """Dr. Claude Martin in the header or in a typed line: a finding's sentence about them reads as written."""
        doubt = {**a.DOUBT, 'note': 'Claude Martin was named; was the referral theirs?'}
        dictation = self.in_review(checks=({'findings': [doubt]},))
        self.assertNotIn('Claude', self.review(dictation)['check']['findings'][0]['note'])  # no agent names itself
        after = self.act(dictation, {'op': 'field', 'field': 'referring_clinician', 'value': 'Dr Claude Martin'})
        self.assertEqual(after['check']['findings'][0]['note'], doubt['note'])
        after = self.act(dictation, {'op': 'field', 'field': 'referring_clinician', 'value': ''},
                         {'op': 'add', 'section': 'T3', 'text': 'Copy to Dr. Claude Martin.'})
        self.assertEqual(after['check']['findings'][0]['note'], doubt['note'])


class TheCheckersFindingsTests(ReviewCase):
    ADDED = {'kind': 'added', 'line': 'N4', 'said': [], 'note': 'No plan was said.', 'do': 'remove', 'section': '',
             'after': '', 'fix': ''}
    MISSING = {'kind': 'missing', 'line': '', 'said': ['S2'], 'note': 'The risk was said.', 'do': 'add', 'section': 'T1',
               'after': 'N1', 'fix': 'Average risk.'}
    NO_FIX = {'kind': 'changed', 'line': 'N1', 'said': ['S2'], 'note': 'Said otherwise.', 'do': '', 'section': '', 'after': '',
              'fix': ''}
    KNEES = {'title': 'Knee visit', 'sections': [
        {'title': 'Right knee', 'as': 'text', 'lines': [{'text': 'Full motion.', 'from': ['S1']},
                                                        {'text': 'A large effusion.', 'from': ['S2']}]},
        {'title': 'Left knee', 'as': 'text', 'lines': [{'text': 'Aspirate today.', 'from': ['S3']}]}],
        'not_said': [], 'heard': a.NOTE['heard']}

    def found(self, *findings, answer=None):
        """A note in review with ``findings`` still open: the second check's, which no step corrects."""
        return self.in_review(answer or a.wrong_note(), checks=({'findings': list(findings)},), once=True)

    def in_review(self, answer=None, *, checks=(a.NOTHING_WRONG,), once=False, **more):
        if not once:
            return super().in_review(answer, checks=checks, **more)
        made = super().in_review(answer)
        with a.answering({a.CHECK: list(checks)}):
            self.assertEqual(self.post(made, 'check-again', {'draft': self.review(made)['draft']}).status_code, 200)
            self.assertEqual(a.loop(), [(a.CHECK, Job.SUCCEEDED)])
        return made

    def test_the_doctor_uses_a_correction_or_keeps_the_line(self):
        dictation = self.found(a.WRONG_SIZE, self.ADDED, self.MISSING, self.NO_FIX)
        shown = self.review(dictation)
        self.assertEqual([(one['id'], one['do'], one['answered']) for one in shown['check']['findings']],
                         [('F1', 'replace', ''), ('F2', 'remove', ''), ('F3', 'add', ''), ('F4', '', '')])
        self.assertEqual((shown['open'], shown['can_sign']), ({'findings': ['F1', 'F2', 'F3', 'F4']}, False))
        self.assert_refused(self.one(dictation, {'op': 'finding', 'id': 'F4', 'as': 'used'}), 'gone')
        after = self.act(dictation, {'op': 'finding', 'id': 'F3', 'as': 'used'},   # what was left out, in: only while nothing changed
                         {'op': 'finding', 'id': 'F1', 'as': 'used'},              # the row corrected
                         {'op': 'finding', 'id': 'F2', 'as': 'used'},              # the line that was not said, out
                         {'op': 'finding', 'id': 'F4', 'as': 'kept'})
        self.assertEqual(said(after), [
            ('N1', 'Average risk screening.', 'agent'), ('D3', 'Average risk.', 'doctor'),
            ('N2', ['Ascending colon', '6 mm', 'Sessile', 'Cold snare'], 'doctor'),
            ('N3', ['Sigmoid colon', '4 mm', '', 'Cold forceps'], 'agent')])
        self.assertEqual(([one['answered'] for one in after['check']['findings']], after['open'], after['can_sign']),
                         (['used', 'used', 'used', 'kept'], {}, True))
        self.assertEqual([(one['do'], one['fix'], one['after']) for one in after['check']['findings']], [('', '', '')] * 4,
                         'an answered one offers nothing')
        self.assert_refused(self.one(dictation, {'op': 'finding', 'id': 'F4', 'as': 'kept'}), 'gone')  # answered once
        self.assert_refused(self.one(dictation, {'op': 'finding', 'id': 'F9', 'as': 'kept'}), 'gone')

    def test_a_line_under_the_wrong_side_moves_when_its_correction_is_used(self):
        """And one whose correction would change nothing offers none: it is never answered as used over a note that still
        says the wrong thing."""
        side = {'kind': 'misplaced', 'line': 'N2', 'said': ['S2'], 'note': 'The effusion was said of the left knee.',
                'do': 'move', 'section': 'T2', 'after': '', 'fix': ''}
        stays = {**side, 'section': 'T1'}
        same = {**side, 'kind': 'changed', 'do': 'replace', 'section': '', 'fix': 'A large effusion.'}
        dictation = self.found(side, stays, same, answer=self.KNEES)
        shown = self.review(dictation)
        self.assertEqual([one['do'] for one in shown['check']['findings']], ['move', '', ''])
        for one in ('F2', 'F3'):
            self.assert_refused(self.one(dictation, {'op': 'finding', 'id': one, 'as': 'used'}), 'gone')
        after = self.act(dictation, {'op': 'finding', 'id': 'F1', 'as': 'used'})
        self.assertEqual([(section['title'], [line['text'] for line in section['lines']])
                          for section in after['note']['sections']],
                         [('Right knee', ['Full motion.']), ('Left knee', ['Aspirate today.', 'A large effusion.'])])
        self.assertEqual(after['open'], {'findings': ['F2', 'F3']})  # the doctor still says what they think of these

    def test_a_correction_that_does_not_fit_its_row_never_takes_the_row_out(self):
        """A row whose suggested cells do not fit is a finding without a correction, whatever its kind."""
        for finding in ({**a.WRONG_SIZE, 'kind': 'added', 'fix': 'Ascending colon; 6 mm; ; Cold snare'},
                        {**a.WRONG_SIZE, 'fix': ['Ascending colon', '6 mm']}):
            with self.subTest(finding['kind']):
                dictation = self.found(finding)
                self.assertEqual(self.review(dictation)['check']['findings'][0]['do'], '')
                self.assert_refused(self.one(dictation, {'op': 'finding', 'id': 'F1', 'as': 'used'}), 'gone')
                self.assertEqual(len(said(self.review(dictation))), 4)

    def test_a_second_finding_about_a_corrected_line_is_still_asked(self):
        """Its own correction, made for the line as it was, would have put the first one's mistake back."""
        side = {**a.WRONG_SIZE, 'note': 'The site was said to be the cecum.', 'fix': ['Cecum', '16 mm', 'Sessile', 'Cold snare']}
        dictation = self.found(a.WRONG_SIZE, side)
        after = self.act(dictation, {'op': 'finding', 'id': 'F1', 'as': 'used'})
        self.assertEqual([(one['do'], one['answered']) for one in after['check']['findings']], [('', 'used'), ('', '')])
        self.assertEqual((said(after)[1][1][1], after['open']), ('6 mm', {'findings': ['F2']}))
        after = self.act(dictation, {'op': 'line', 'id': 'N2', 'cells': ['Cecum', '6 mm', 'Sessile', 'Cold snare'], 'finding': 'F2'})
        self.assertEqual(([one['answered'] for one in after['check']['findings']], after['can_sign']), (['used', 'edited'], True))

    def test_a_wrong_heading_title_or_column_is_found_and_corrected_too(self):
        heading = {**self.NO_FIX, 'line': 'T3', 'note': 'It is the follow-up.', 'do': 'replace', 'fix': 'Follow-up'}
        title = {**heading, 'line': 'title', 'note': 'An upper endoscopy was said.', 'fix': 'Upper Endoscopy Report'}
        column = {**heading, 'line': 'T2', 'note': 'A column names the wrong eye.', 'do': '', 'fix': ''}
        dictation = self.found(heading, title, column)
        after = self.act(dictation, {'op': 'finding', 'id': 'F1', 'as': 'used'}, {'op': 'finding', 'id': 'F2', 'as': 'used'},
                         {'op': 'heading', 'section': 'T2', 'text': 'Polyps removed'})
        self.assertEqual((after['note']['title'], after['note']['sections'][2]['title']),
                         ('Upper Endoscopy Report', 'Follow-up'))
        self.assertEqual(after['open'], {'findings': ['F3']})  # a new heading leaves the column's title as it is
        after = self.act(dictation, {'op': 'columns', 'section': 'T2', 'cells': ['Site', 'Size', 'Shape', 'Removal'],
                                     'finding': 'F3'})
        self.assertEqual(([one['answered'] for one in after['check']['findings']], after['can_sign']),
                         (['used', 'used', 'edited'], True))

    def test_a_doubt_about_a_heading_ends_with_the_heading_the_doctor_gives_it(self):
        doubt = {**self.NO_FIX, 'kind': 'unclear', 'line': 'T3', 'note': 'Is this the plan?', 'do': '', 'fix': ''}
        dictation = self.found(doubt, {**doubt, 'line': 'T2', 'note': 'Which eye was examined?'})
        # neither a new heading nor new column titles made for another reason say that it was answered
        after = self.act(dictation, {'op': 'heading', 'section': 'T2', 'text': 'Polyps removed'},
                         {'op': 'columns', 'section': 'T2', 'cells': ['Site', 'Size', 'Shape', 'Removal']},
                         {'op': 'heading', 'section': 'T3', 'text': 'Plans'})
        self.assertEqual(after['open'], {'findings': ['F1', 'F2']})
        after = self.act(dictation, {'op': 'heading', 'section': 'T3', 'text': 'Follow-up', 'finding': 'F1'})
        self.assertEqual(([one['answered'] for one in after['check']['findings']], after['open']),
                         (['edited', ''], {'findings': ['F2']}))
        self.assertTrue(self.act(dictation, {'op': 'finding', 'id': 'F2', 'as': 'kept'})['can_sign'])

    def test_new_column_titles_leave_a_heading_that_is_wrong_open(self):
        dictation = self.found({**self.NO_FIX, 'line': 'T2', 'note': 'They were lesions.', 'do': 'replace', 'fix': 'Lesions'})
        after = self.act(dictation, {'op': 'columns', 'section': 'T2', 'cells': ['Site', 'Size', 'Shape', 'Removal']})
        self.assertEqual(after['open'], {'findings': ['F1']})
        after = self.act(dictation, {'op': 'finding', 'id': 'F1', 'as': 'used'})
        self.assertEqual((after['note']['sections'][1]['title'], after['can_sign']), ('Lesions', True))

    def test_a_row_made_for_the_old_column_titles_is_never_put_under_new_ones(self):
        eyes = a.note(sections=[{'title': side, 'as': 'table', 'columns': ['Test', *order], 'rows': [
            {'cells': ['Acuity', '20/20', 'J1']}, {'cells': ['Corrected', '20/40', 'J5']}]}
            for side, order in (('Right eye', ('Far', 'Near')), ('Left eye', ('Near', 'Far')), ('Both', ('Far', 'Near')))])
        row = {**self.NO_FIX, 'line': 'N1', 'do': 'replace', 'fix': ['Acuity', '20/25', 'J1']}
        side = {**self.NO_FIX, 'kind': 'misplaced', 'line': 'N2', 'do': 'move', 'section': 'T2'}
        dictation = self.found(row, {**self.MISSING, 'fix': ['Pinhole', '20/30', 'J2']}, side, {**side, 'section': 'T3'},
                               {**self.ADDED, 'line': 'N3'}, answer=eyes)
        shown = self.review(dictation)['check']['findings']
        self.assertEqual([one['do'] for one in shown], ['replace', 'add', '', 'move', 'remove'])  # T2's are in another order
        after = self.act(dictation, {'op': 'columns', 'section': 'T1', 'cells': ['Test', 'Near', 'Far']})
        self.assertEqual([(one['do'], one['earlier']) for one in after['check']['findings']],
                         [('', True), ('', True), ('', False), ('', True), ('remove', False)])  # the third never had one
        self.assertEqual(after['open'], {'findings': ['F1', 'F2', 'F3', 'F4', 'F5']})
        self.assert_refused(self.one(dictation, {'op': 'finding', 'id': 'F2', 'as': 'used'}), 'gone')

    def test_a_line_saved_as_it_was_answers_no_finding_and_stays_the_agents(self):
        dictation = self.found(a.WRONG_SIZE)
        after = self.act(dictation, {'op': 'line', 'id': 'N2', 'cells': ['Ascending colon', '16 mm', 'Sessile ', 'Cold snare']})
        self.assertEqual((said(after)[1], after['open']), (('N2', ['Ascending colon', '16 mm', 'Sessile', 'Cold snare'], 'agent'),
                                                           {'findings': ['F1']}))

    def test_an_older_page_answers_no_finding_of_a_newer_check(self):
        """Two windows: the doctor opens the wrong size in one and has the document checked again in the other. What the
        first one then saves, or keeps, names its own finding and never the newer check's about the same row. A doubt that
        waits on is the same one in both, so the edit opened from it answers it."""
        dictation, row = self.found(a.WRONG_SIZE), ['Ascending colon', '6 mm', 'Sessile', 'Cold snare']
        shape = {**self.NO_FIX, 'kind': 'unclear', 'line': 'N2', 'note': 'Sessile or pedunculated?'}
        # a check that finds nothing gives no number back; a doubt keeps its own, said again or not
        for checks, ids in (([], []), ([shape], ['F2']), ([], ['F2']), ([a.WRONG_SIZE, shape], ['F3', 'F2'])):
            with self.subTest(ids=ids), a.answering({a.CHECK: [{'findings': checks}]}):
                self.assertEqual(self.post(dictation, 'check-again', {'draft': self.review(dictation)['draft']}).status_code, 200)
                self.assertEqual(a.loop(), [(a.CHECK, Job.SUCCEEDED)])
                self.assertEqual(self.review(dictation)['open'], {'findings': ids} if ids else {})
                self.assert_refused(self.one(dictation, {'op': 'finding', 'id': 'F1', 'as': 'kept'}), 'gone')
        after = self.act(dictation, {'op': 'line', 'id': 'N2', 'cells': row, 'finding': 'F1'})
        self.assertEqual((said(after)[1], after['open']), (('N2', row, 'doctor'), {'findings': ['F3', 'F2']}))
        after = self.act(dictation, {'op': 'line', 'id': 'N2', 'cells': [*row[:2], 'Pedunculated', row[3]], 'finding': 'F2'})
        self.assertEqual(([one['answered'] for one in after['check']['findings']], after['open']), (['', 'edited'], {'findings': ['F3']}))

    def test_a_second_finding_about_a_tables_heading_waits_for_the_heading(self):
        heading = {**self.NO_FIX, 'line': 'T2', 'note': 'They were lesions.', 'do': 'replace', 'fix': 'Lesions'}
        dictation = self.found(heading, {**heading, 'note': 'The left colon was said.', 'fix': 'Left colon'})
        after = self.act(dictation, {'op': 'finding', 'id': 'F1', 'as': 'used'},
                         {'op': 'columns', 'section': 'T2', 'cells': ['Site', 'Size', 'Shape', 'Removal']})
        self.assertEqual(([one['do'] for one in after['check']['findings']], after['open']), (['', ''], {'findings': ['F2']}))
        self.assertTrue(self.act(dictation, {'op': 'heading', 'section': 'T2', 'text': 'Lesions, left colon', 'finding': 'F2'})['can_sign'])

    def test_what_is_still_open_goes_to_the_agent_that_corrects(self):
        """"A stent was placed in it", said of the left ureter, names the wrong one behind the right one's line: once the first
        line is in, no code says where the second belongs. All that is open, a wrong size too, goes to the correcting agent as it
        was found, so none of it is lost; a doubt only the doctor can settle stays theirs."""
        left, stent = 'The left ureter was opened.', 'A stent was placed in it.'
        answer = a.note(sections=[a.sectioned('Procedure', 'The right ureter was identified.', 'The incision was 9 cm.')])
        right = a.note(sections=[a.sectioned('Procedure', 'The right ureter was identified.', left, stent, 'The incision was 6 cm.')])
        size = {**self.NO_FIX, 'line': 'N2', 'note': 'You said 6 cm.', 'do': 'replace', 'fix': 'The incision was 6 cm.'}
        dictation = self.found(*({**self.MISSING, 'fix': fix, 'note': f'Left out: {fix}'} for fix in (left, stent)), size,
                               {**self.NO_FIX, 'kind': 'unclear', 'note': 'Which stent was it?'}, answer=answer)
        shown = self.act(dictation, {'op': 'finding', 'id': 'F1', 'as': 'used'})
        self.assertEqual([(one['do'], one['earlier'], one['answered']) for one in shown['check']['findings']],
                         [('', False, 'used'), ('', True, ''), ('replace', False, ''), ('', False, '')])
        self.assertEqual(shown['open'], {'findings': ['F2', 'F3', 'F4']})
        with a.answering({a.FIX: [right], a.CHECK: [a.NOTHING_WRONG]}) as sender:
            self.act(dictation, {'op': 'ask', 'text': 'Correct what the check found.'})
            self.assertEqual(a.loop(), [(a.FIX, Job.SUCCEEDED), (a.CHECK, Job.SUCCEEDED)])
        read, = sender.read_by(a.FIX)
        for words in (f"not in the document | missing | said in S2 | Left out: {stent}\n",
                      'N2 | changed | said in S2 | You said 6 cm. | suggested: write: The incision was 6 cm.',
                      'THE DOCTOR ASKS\nCorrect what the check found.'):
            self.assertIn(words, read)
        self.assertNotIn('Which stent was it?', read)
        shown = self.review(dictation)
        self.assertEqual([one['note'] for one in shown['check']['findings']], ['Which stent was it?'])
        self.assertEqual((len(shown['changed']['lines']), shown['changed']['gone']), (2, ['The incision was 9 cm.']))

    def test_an_edit_opened_from_a_finding_answers_it_and_so_does_taking_its_line_out(self):
        dictation = self.found(a.WRONG_SIZE, self.ADDED)
        after = self.act(dictation, {'op': 'line', 'id': 'N2', 'cells': ['Ascending colon', '7 mm', 'Sessile', 'Snare'], 'finding': 'F1'},
                         {'op': 'remove', 'id': 'N4'})
        self.assertEqual(([one['answered'] for one in after['check']['findings']], after['can_sign']),
                         (['edited', 'edited'], True))

    def test_an_edit_made_for_another_reason_leaves_what_was_found_there_open(self):
        """A row says 16 mm where 6 mm was said. The doctor adds that the polyp was retrieved: 16 mm is still wrong, and
        the correction, made for the row as it was, would take their words out."""
        dictation = self.found(a.WRONG_SIZE, {**a.WRONG_SIZE, 'kind': 'unclear', 'note': 'Which snare?', 'do': '', 'fix': ''}, self.ADDED)
        row = ['Ascending colon', '16 mm', 'Sessile', 'Cold snare, retrieved']
        for op in ({'op': 'line', 'id': 'N2', 'cells': row}, {'op': 'line', 'id': 'N2', 'cells': [*row[:3], 'Snare'], 'finding': 'F3'}):
            after = self.act(dictation, op)  # the finding it names is about another line: it answers nothing here either
            self.assertEqual([(one['answered'], one['do'], one['earlier']) for one in after['check']['findings']],
                             [('', '', True), ('', '', True), ('', 'remove', False)])
            self.assertEqual((said(after)[1], after['open'], after['can_sign']),
                             (('N2', op['cells'], 'doctor'), {'findings': ['F1', 'F2', 'F3']}, False))
        after = self.act(dictation, {'op': 'line', 'id': 'N2', 'cells': [row[0], '6 mm', *row[2:]], 'finding': 'F1'})
        self.assertEqual(([one['answered'] for one in after['check']['findings']], after['open']),
                         (['edited', '', ''], {'findings': ['F2', 'F3']}))

    def test_what_the_doctor_decided_is_told_to_the_next_check(self):
        dictation = self.found(a.WRONG_SIZE)
        self.act(dictation, {'op': 'finding', 'id': 'F1', 'as': 'kept'}, {'op': 'remove', 'id': 'N3'},
                 {'op': 'title', 'text': 'Colonoscopy'}, {'op': 'heading', 'section': 'T3', 'text': 'Follow-up'},
                 {'op': 'columns', 'section': 'T2', 'cells': ['Site', 'Size', 'Shape', 'Removal']})
        with a.answering({a.CHECK: [a.NOTHING_WRONG]}) as sender:
            self.assertEqual(self.post(dictation, 'check-again', {'draft': self.review(dictation)['draft']}).status_code,
                             200)
            a.loop()
        self.assertIn('WHAT THE DOCTOR HAS DECIDED SINCE (it stands)\n'
                      f"- Left as it stands, though it was pointed out: {a.WRONG_SIZE['note']}\n"
                      '- Deleted under Polyps: Location: Sigmoid colon; Size: 4 mm; Removal: Cold forceps\n'
                      "- The document's title: Colonoscopy\n- The heading: Follow-up (it was: Plan)\n"
                      '- The columns: Site ; Size ; Shape ; Removal (they were: Location ; Size ; Shape ; Removal)',
                      sender.read_by(a.CHECK)[0])
        self.assertTrue(self.review(dictation)['can_sign'])
        with a.answering({a.CHECK: [a.NOTHING_WRONG]}) as sender:  # and to every one after it
            self.post(dictation, 'check-again', {'draft': self.review(dictation)['draft']})
            a.loop()
        self.assertIn('- Deleted under Polyps: Location: Sigmoid colon', sender.read_by(a.CHECK)[0])

    def test_a_finding_the_doctor_answered_by_typing_is_told_as_settled_once(self):
        """Else the next check would ask once more: what they typed may still not be what they dictated. A line changed for
        another reason answers nothing, and of one that was taken out it is told so, as by emptying its box."""
        dictation = self.found(a.WRONG_SIZE, self.ADDED, self.NO_FIX)
        row = ['Ascending colon', '16 mm', 'Sessile', 'Cold snare']
        self.act(dictation, {'op': 'line', 'id': 'N1', 'text': 'High risk screening.'},
                 {'op': 'line', 'id': 'N2', 'cells': [row[0], '26 mm', *row[2:]], 'finding': 'F1'},
                 {'op': 'line', 'id': 'N2', 'cells': [row[0], '9 mm', *row[2:]]},
                 {'op': 'line', 'id': 'N4', 'text': '', 'finding': 'F2'})
        with a.answering({a.CHECK: [a.NOTHING_WRONG]}) as sender:
            self.post(dictation, 'check-again', {'draft': self.review(dictation)['draft']})
            a.loop()
        told = sender.read_by(a.CHECK)[0].partition('WHAT THE DOCTOR HAS DECIDED SINCE (it stands)\n')[2].splitlines()
        self.assertEqual(told, [f"- Typed anew after it was pointed out: {a.WRONG_SIZE['note']}",
                                '- Deleted under Plan: Repeat colonoscopy in five years.',
                                f"- Taken out after it was pointed out: {self.ADDED['note']}"])

    def test_a_note_no_check_was_made_of_waits_for_the_doctors_own_comparison(self):
        dictation = self.in_review(checks=('No.', 'No.'))
        shown = self.review(dictation)
        self.assertEqual((shown['check'], shown['open']),
                         ({'state': 'failed', 'compared': False, 'typed': False, 'findings': []}, {'check': ['failed']}))
        self.assert_refused(self.sign(dictation, 'f' * 64), 'open')
        after = self.act(dictation, {'op': 'compared'})
        self.assertEqual((after['check']['compared'], after['can_sign']), (True, True))
        self.assertEqual(self.sign(dictation).status_code, 200)

    def test_check_again_reads_the_note_as_it_stands_and_corrects_nothing(self):
        dictation = self.in_review()
        self.act(dictation, {'op': 'line', 'id': 'N1', 'text': 'High risk screening.'})
        draft = self.review(dictation)['draft']
        wrong = {**self.NO_FIX, 'do': 'replace', 'fix': 'Average risk screening.'}
        with a.answering({a.CHECK: [{'findings': [wrong]}]}) as sender:
            asked = self.post(dictation, 'check-again', {'draft': draft})
            self.assertEqual((asked.status_code, asked.json()['state']), (200, 'writing'))
            self.assert_refused(self.post(dictation, 'check-again', {'draft': draft}), 'state')
            self.assertEqual(a.loop(), [(a.CHECK, Job.SUCCEEDED)])
        self.assertIn('N1 | High risk screening. | typed by the doctor', sender.read_by(a.CHECK)[0])
        after = self.review(dictation)
        self.assertEqual((after['draft'], said(after)[0][1], after['open']),
                         (draft, 'High risk screening.', {'findings': ['F1']}))
        self.assertEqual(house.AuditEvent.objects.filter(event='dictation.check_asked').count(), 1)
        self.assert_refused(self.post(dictation, 'check-again', {'draft': draft + 1}), 'draft')
        self.assertEqual(self.post(dictation, 'check-again', {}).status_code, 400)

    def test_a_change_by_hand_is_told_until_the_next_check_has_read_it(self):
        """The check read the note as it was: what the doctor typed, deleted or moved under a new heading since, it never saw."""
        dictation = self.found(a.WRONG_SIZE, self.NO_FIX)
        shown = self.review(dictation)
        self.assertEqual((shown['check']['state'], shown['check']['typed']), ('done', False))
        first = said(shown)[0]
        for op in ({'op': 'field', 'field': 'place_of_service', 'value': 'Synthetic Other Center'},  # the header is not read
                   {'op': 'line', 'id': first[0], 'text': first[1]},  # saved as it was
                   {'op': 'finding', 'id': 'F1', 'as': 'used'}, {'op': 'finding', 'id': 'F2', 'as': 'kept'}):  # the reader's own
            with self.subTest(op=op['op']):
                self.assertIs(self.act(dictation, op)['check']['typed'], False)
        for op in ({'op': 'title', 'text': 'Colonoscopy'}, {'op': 'heading', 'section': 'T3', 'text': 'Follow-up'},
                   {'op': 'columns', 'section': 'T2', 'cells': ['Site', 'Size', 'Shape', 'Removal']},
                   {'op': 'line', 'id': 'N1', 'text': 'High risk screening.'}, {'op': 'remove', 'id': 'N3'},
                   {'op': 'add', 'section': 'T3', 'after': '', 'text': 'Call for bleeding.'},
                   {'op': 'part', 'text': 'If it bleeds'}):  # over the line just added
            with self.subTest(op=op['op']):
                last = {'id': said(self.review(dictation))[-1][0]} if op['op'] == 'part' else {}
                self.assertIs(self.act(dictation, {**op, **last})['check']['typed'], True)
                self.assertIs(self.act(dictation, {'op': 'field', 'field': 'patient', 'value': 'Synthetic Someone'})
                              ['check']['typed'], True)  # nothing but a check takes it back
                with a.answering({a.CHECK: [a.NOTHING_WRONG]}):
                    self.post(dictation, 'check-again', {'draft': self.review(dictation)['draft']})
                    a.loop()
                after = self.review(dictation)
                self.assertEqual((after['check']['state'], after['check']['typed'], after['can_sign']), ('done', False, True))

    def test_one_more_check_that_is_not_made_takes_nothing_from_the_one_the_document_has_had(self):
        """Asked for beside Sign: a doctor who could sign before it can sign after it, and is told that it was not made. Nor
        is a correction offered again that was not offered any more."""
        dictation = self.found({**self.MISSING, 'fix': 'One.'}, {**self.MISSING, 'fix': 'Two.'}, answer=self.KNEES)
        for acts, typed, open_ in (
                ([{'op': 'finding', 'id': 'F1', 'as': 'used'}], False, {'findings': ['F2']}),
                ([{'op': 'finding', 'id': 'F2', 'as': 'kept'}, {'op': 'line', 'id': 'N1', 'text': 'Full, free motion.'}], True, {})):
            with self.subTest(open=open_):
                self.act(dictation, *acts)
                before = self.review(dictation)
                self.assertEqual((before['check']['state'], before['check']['typed'], before['open'], before['can_sign']),
                                 ('done', typed, open_, not open_))
                self.assertEqual([one['do'] for one in before['check']['findings']], ['', ''])
                with a.answering({a.CHECK: [a.outcome('', stop='refusal')]}):
                    self.assertEqual(self.post(dictation, 'check-again', {'draft': before['draft']}).status_code, 200)
                    a.loop()
                detail = self.detail(dictation)
                self.assertEqual((detail['state'], detail['failure_kind'], detail['processing']['job']['kind']),
                                 ('review', 'declined', a.CHECK))
                self.assertEqual(detail['review'], before)

    def test_a_first_check_that_is_not_made_leaves_the_findings_that_wait(self):
        """The corrected note was never checked: "I compared it myself" answers for the check, never for a finding."""
        dictation = self.in_review(a.wrong_note(), checks=({'findings': [a.WRONG_SIZE, a.DOUBT]}, 'No.', 'No.'),
                                   fixes=(a.wrong_note(),))
        shown = self.review(dictation)
        waiting = [one['id'] for one in shown['check']['findings']]
        self.assertEqual((shown['check']['state'], shown['open']), ('failed', {'findings': waiting, 'check': ['failed']}))
        self.assertEqual(self.act(dictation, {'op': 'compared'})['open'], {'findings': waiting})


class AskedForInWordsTests(ReviewCase):
    def test_the_correcting_agent_makes_the_change_and_the_page_shows_what_changed(self):
        dictation = self.in_review(checks=({'findings': [a.DOUBT]},))
        self.act(dictation, {'op': 'field', 'field': 'place_of_service', 'value': 'Synthetic Other Center'},
                 {'op': 'line', 'id': 'N1', 'text': 'Screening, average risk.'})
        ask = 'Put the plan first and add that she stopped her warfarin.'
        changed = a.note(sections=[{'title': 'Plan', 'as': 'list', 'lines': [
            {'text': 'Repeat colonoscopy in five years.', 'from': ['S5']},
            {'text': 'Warfarin stopped.', 'from': ['DOCTOR']}]}, a.note()['sections'][1]])
        with a.answering({a.FIX: [changed], a.CHECK: [a.NOTHING_WRONG]}) as sender:
            answer = self.one(dictation, {'op': 'ask', 'text': f'  {ask}'})
            self.assertEqual((answer.status_code, answer.json()['state']), (200, 'writing'))
            detail = self.detail(dictation)
            self.assertEqual((detail['state'], detail['processing']['job']['kind']), ('writing', a.FIX))
            self.assertEqual(a.loop(), [(a.FIX, Job.SUCCEEDED), (a.CHECK, Job.SUCCEEDED)])
        read = sender.read_by(a.FIX)[0]
        self.assertIn(f'THE DOCTOR ASKS\n{ask}', read)
        [check] = sender.read_by(a.CHECK)
        self.assertIn(f'- Asked in writing: {ask}', check)
        self.assertIn("N2 | Warfarin stopped. | from the doctor's request", check)
        self.assertIn('N1 | Screening, average risk. | typed by the doctor', read)
        self.assertNotIn(a.DOUBT['note'], read)  # only the doctor can settle it
        after = self.review(dictation)
        self.assertEqual(after['changed'], {'asked': ask, 'title': False, 'lines': ['N1', 'N2'],
                                            'gone': ['Screening, average risk.'], 'moved': False})
        self.assertEqual(said(after)[1], ('N2', 'Warfarin stopped.', 'agent'))  # an agent wrote it: the page shows it
        self.assertEqual({field['name']: field['value'] for field in after['fields']}['place_of_service'],
                         'Synthetic Other Center')
        self.assertEqual([one['note'] for one in after['check']['findings']], [a.DOUBT['note']], 'still asked')
        self.assertEqual(after['asked'], '')

    BREASTS = [{'title': f'{side} breast', 'as': 'text', 'lines': [{'text': 'No masses.', 'from': ['S1']},
                                                                    {'text': words, 'from': ['S2']}]}
               for side, words in (('Right', 'Skin normal.'), ('Left', 'Skin dimpling.'))]

    def asked(self, dictation, words, fixed):
        """(the review after the change ``words``, whose corrected note is ``fixed``; what the checker then read)"""
        with a.answering({a.FIX: [fixed], a.CHECK: [a.NOTHING_WRONG]}) as sender:
            self.assertEqual(self.one(dictation, {'op': 'ask', 'text': words}).status_code, 200)
            a.loop()
        return self.review(dictation), sender.read_by(a.CHECK)[0]

    def test_a_doubt_never_moves_to_the_same_words_on_the_other_side(self):
        doubts = [{**a.DOUBT, 'line': line, 'note': 'Which breast was this said of?'} for line in ('N3', 'T2', 'N1')]
        dictation = self.in_review(a.note(sections=self.BREASTS), checks=({'findings': doubts},))
        after, _read = self.asked(dictation, 'Call it Breast visit.', a.note(title='Breast visit', sections=self.BREASTS))
        self.assertEqual([(one['line'], one['section']) for one in after['check']['findings']],
                         [('N3', 'T2'), ('T2', 'T2'), ('N1', 'T1')])  # each its own, though all say the same words
        renamed = a.note(sections=[self.BREASTS[0], {**self.BREASTS[1], 'title': 'Other breast'}])
        after, _read = self.asked(dictation, 'Call it the other breast.', renamed)
        self.assertEqual([(one['line'], one['section']) for one in after['check']['findings']],
                         [('', ''), ('', ''), ('N1', 'T1')])

    def test_words_the_doctor_typed_under_one_side_are_theirs_there_alone(self):
        dictation = self.in_review(a.note(sections=self.BREASTS))
        self.act(dictation, {'op': 'add', 'section': 'T1', 'text': 'No discharge.', 'after': 'N2'})
        both = a.note(sections=[{**one, 'lines': [*one['lines'], {'text': 'No discharge.', 'from': []}]} for one in self.BREASTS])
        after, read = self.asked(dictation, 'Shorten it.', both)
        self.assertEqual([one[2] for one in said(after) if one[1] == 'No discharge.'], ['doctor', 'agent'])
        self.assertIn('N3 | No discharge. | typed by the doctor', read)
        self.assertIn('N6 | No discharge. | from nothing named', read)

    def test_what_the_doctor_had_typed_is_told_where_their_request_made_it_an_agents(self):
        """They settle by an edit whether the weight is in pounds. The table they ask for then is an agent's, and a check that
        read of it only what was said would ask the same once more. What is theirs still, the document itself says is."""
        ask, plan = 'Put the vital signs in a table.', a.note()['sections'][2]
        doubt = {**a.DOUBT, 'line': 'N2', 'note': 'Is the weight in pounds or in kilograms?'}
        dictation = self.in_review(a.note(sections=[a.sectioned('Vital Signs', 'Heart rate 84.', 'Weight 150.'), plan]),
                                   checks=({'findings': [doubt]},))
        self.act(dictation, {'op': 'line', 'id': 'N2', 'text': 'Weight 150 lb.', 'finding': 'F1'},
                 {'op': 'line', 'id': 'N3', 'text': 'Repeat colonoscopy in three years.'})
        table = {'title': 'Vital Signs', 'as': 'table', 'columns': ['Vital sign', 'Value'], 'lines': [], 'rows': [
            {'cells': ['Heart rate', '84'], 'from': ['S3']}, {'cells': ['Weight', '150 lb'], 'from': ['S3']}]}
        after, read = self.asked(dictation, ask, a.note(sections=[
            table, {**plan, 'lines': [{'text': 'Repeat colonoscopy in three years.', 'from': []}]}]))
        self.assertEqual([one[2] for one in said(after)], ['agent', 'agent', 'doctor'])
        self.assertIn('N2 | Vital sign: Weight ; Value: 150 lb | from S3\n', read)
        self.assertIn('N3 | Repeat colonoscopy in three years. | typed by the doctor\n', read)
        self.assertEqual(read.partition('\n\nWHAT THE DOCTOR HAS DECIDED SINCE (it stands)\n')[2],
                         f"- Typed anew after it was pointed out: {doubt['note']}\n"
                         f'- {TYPED} under Vital Signs: Weight 150 lb.\n- Asked in writing: {ask}')

    def test_what_was_typed_is_told_of_a_row_of_a_line_without_a_heading_and_to_every_check_after(self):
        """A heading of another name makes a line under it an agent's as well, though the same words stand typed elsewhere, and
        so does a request that takes it out."""
        first, second = 'Call them Polyps removed and Specimens sent, and leave the greeting out.', 'Call it Letter.'
        polyps, row = a.note()['sections'][1], ['Sigmoid colon', '5 mm', '', 'Cold forceps']
        dictation = self.in_review(a.note(sections=[
            a.sectioned('', 'Dear colleague.', 'She did well.'), polyps, a.sectioned('Complications', 'None known.'),
            a.sectioned('Specimens', 'No.')]))
        self.act(dictation, {'op': 'line', 'id': 'N1', 'text': 'Dear Dr. Synthetic.'}, {'op': 'line', 'id': 'N4', 'cells': row},
                 *({'op': 'line', 'id': one, 'text': 'None.'} for one in ('N5', 'N6')))
        renamed = {**polyps, 'title': 'Polyps removed', 'rows': [polyps['rows'][0], {'cells': row, 'from': ['S4']}]}
        changed = [a.sectioned('', 'She did well.'), renamed, a.sectioned('Complications', 'None.'),
                   a.sectioned('Specimens sent', 'None.')]
        _after, read = self.asked(dictation, first, a.note(sections=changed))
        self.assertEqual((read.count('typed by the doctor'), read.count('N4 | None. | typed by the doctor\n')), (1, 1))
        decided = (f'- {TYPED}: Dear Dr. Synthetic.\n'
                   f'- {TYPED} under Polyps: Location: Sigmoid colon; Size: 5 mm; Removal: Cold forceps\n'
                   f'- {TYPED} under Specimens: None.\n'
                   f'- Asked in writing: {first}')
        self.assertEqual(read.partition('(it stands)\n')[2], decided)
        _after, read = self.asked(dictation, second, a.note(title='Letter', sections=changed))
        self.assertEqual(read.partition('(it stands)\n')[2], f'{decided}\n- Asked in writing: {second}')

    def test_a_line_deleted_and_typed_again_is_not_told_as_deleted(self):
        dictation = self.in_review()
        self.act(dictation, {'op': 'remove', 'id': 'N4'}, {'op': 'add', 'section': 'T1', 'text': 'Repeat colonoscopy in five years.'},
                 {'op': 'remove', 'id': 'N1'}, {'op': 'add', 'section': 'T1', 'text': 'Average risk screening.'})
        with a.answering({a.CHECK: [a.NOTHING_WRONG]}) as sender:
            self.post(dictation, 'check-again', {'draft': self.review(dictation)['draft']})
            a.loop()
        read = sender.read_by(a.CHECK)[0]
        self.assertIn('- Deleted under Plan: Repeat colonoscopy in five years.', read)
        self.assertNotIn('Deleted under Indication', read)

    def test_a_change_of_order_or_layout_alone_is_named_and_told_to_the_checker(self):
        indication, polyps, plan = a.note()['sections']
        both = {**plan, 'lines': [*plan['lines'], {'text': 'High fiber diet.', 'from': ['S5']}]}
        for ask, before, after, lines, moved in (
                ('Put the plan first.', (indication, polyps, plan), (plan, indication, polyps), ['N1'], False),
                ('Do not number the plan.', (indication, both), (indication, {**both, 'as': 'text'}), [], True)):
            with self.subTest(ask):
                dictation = self.in_review(a.note(sections=list(before)))
                with a.answering({a.FIX: [a.note(sections=list(after))], a.CHECK: [a.NOTHING_WRONG]}) as sender:
                    self.assertEqual(self.one(dictation, {'op': 'ask', 'text': ask}).status_code, 200)
                    a.loop()
                self.assertEqual(self.review(dictation)['changed'],
                                 {'asked': ask, 'title': False, 'lines': lines, 'gone': [], 'moved': moved})
                self.assertIn(f'- Asked in writing: {ask}', sender.read_by(a.CHECK)[0])

    def test_an_answer_in_writing_reaches_the_check_also_where_the_note_stays_as_it_is(self):
        """The title says more than was dictated, and the doctor answers that it is right: without their answer the check
        after it would say the same again."""
        dictation, ask = self.in_review(), 'She is a new patient. Leave the title as it is.'
        after, read = self.asked(dictation, ask, a.note())
        self.assertEqual(after['changed'], {'asked': ask, 'title': False, 'lines': [], 'gone': [], 'moved': False})
        self.assertIn(f'- Asked in writing: {ask}', read)

    def test_a_change_that_could_not_be_made_leaves_the_note_and_says_so(self):
        dictation = self.in_review()
        before = self.review(dictation)
        with a.answering({a.FIX: ['No.', 'No.']}):
            self.assertEqual(self.one(dictation, {'op': 'ask', 'text': 'Make it shorter.'}).status_code, 200)
            a.loop()
        after = self.review(dictation)
        self.assertEqual((after['draft'], after['note'], after['asked'], after['can_sign'], self.detail(dictation)['failure_kind']),
                         (before['draft'], before['note'], 'Make it shorter.', True, 'unreadable'))
        self.assertEqual(self.act(dictation, {'op': 'title', 'text': 'Colonoscopy'})['asked'], '')  # the doctor went on
        self.assertEqual(self.detail(dictation)['failure_kind'], '')

    def test_nothing_is_asked_for_while_a_send_waits_for_an_operator(self):
        dictation = self.in_review()
        dm.DictationRun.objects.create(dictation=dictation, purpose=a.CHECK, account='anthropic', state='unknown',
                                       sent=True)
        draft = self.review(dictation)['draft']
        self.assert_refused(self.one(dictation, {'op': 'ask', 'text': 'Make it shorter.'}), 'unknown_run')
        self.assert_refused(self.post(dictation, 'check-again', {'draft': draft}), 'unknown_run')
        self.assert_refused(self.again(dictation, a.LETTER), 'unknown_run')
        self.assertFalse(Job.objects.filter(dictation=dictation, state=Job.QUEUED).exists())
        self.assertEqual(self.act(dictation, {'op': 'title', 'text': 'Colonoscopy'})['can_sign'], True)


class WrittenAgainTests(ReviewCase):
    def test_as_another_document_of_the_library(self):
        """Any type of any specialty: the older note is kept, replaced; the header's edits go with the new one."""
        dictation = self.in_review()
        self.act(dictation, {'op': 'field', 'field': 'patient', 'value': 'ZZPATIENTZZ Edited'},
                 {'op': 'line', 'id': 'N1', 'text': 'An edit of the older note.'})
        letter = a.note(title='Letter', sections=[{'title': 'Body', 'as': 'text', 'lines': [
            {'text': 'Thank you for referring this patient.', 'from': ['S1']}]}])
        with a.answering({a.WRITE: [letter], a.CHECK: [a.NOTHING_WRONG]}) as sender:
            answer = self.again(dictation, a.LETTER)
            self.assertEqual((answer.status_code, answer.json()['state']), (200, 'writing'))
            self.assert_refused(self.again(dictation, a.LETTER), 'state')
            a.loop()
        self.assertIn(f'Document: {library.find(a.LETTER).name}\nKind: letter', sender.read_by(a.WRITE)[0])
        after = self.review(dictation)
        self.assertEqual((after['type']['id'], after['type']['coded'], after['fields'][0]['value'], len(said(after))),
                         (a.LETTER, False, 'ZZPATIENTZZ Edited', 1))
        self.assertEqual(dm.NoteDraft.objects.filter(dictation=dictation, replaced_at__isnull=True).count(), 1)
        self.assertEqual(dm.NoteDraft.objects.filter(dictation=dictation).count(), 2)
        event = house.AuditEvent.objects.get(event='dictation.write_again').data
        older = dm.NoteDraft.objects.get(dictation=dictation, replaced_at__isnull=False)
        self.assertEqual((event['template'], event['same_template'], event['draft']), (a.LETTER, False, older.pk))

    def test_a_doubt_only_the_doctor_can_settle_is_still_asked_of_the_new_note(self):
        """And nothing else of the older note: what was wrong in it, and what the doctor decided of it, was about its text."""
        dictation = self.in_review(checks=({'findings': [a.DOUBT, {**a.DOUBT, 'note': 'Answered already.'}]},))
        self.act(dictation, {'op': 'finding', 'id': 'F2', 'as': 'kept'})
        with a.answering({a.WRITE: [a.note()], a.CHECK: [a.NOTHING_WRONG]}) as sender:
            self.assertEqual(self.again(dictation, a.COLONOSCOPY).status_code, 200)
            a.loop()
        read = sender.read_by(a.CHECK)[0]
        self.assertIn(f"ALREADY WAITING FOR THE DOCTOR'S ANSWER\n- {a.DOUBT['note']}", read)
        self.assertNotIn('Answered already.', read)
        after = self.review(dictation)
        self.assertEqual([(one['id'], one['note'], one['line']) for one in after['check']['findings']],
                         [('F1', a.DOUBT['note'], 'N3')])
        self.assertEqual((after['changed'], after['open']), (None, {'findings': ['F1']}))

    def test_the_note_it_had_stays_until_there_is_a_new_one(self):
        """A send that failed, was cut or was lost: the note, the doctor's own edits and the document it is all stand."""
        for given, kind in ((a.outcome('', stop='refusal'), 'declined'), (a.outcome('', stop='max_tokens'), 'too_long'),
                            (RuntimeError('the socket closed'), 'unknown')):
            with self.subTest(kind):
                dictation = self.in_review()
                self.act(dictation, {'op': 'line', 'id': 'N1', 'text': 'The doctor spent an hour on this line.'})
                before = self.review(dictation)
                with a.answering({a.WRITE: [given]}):
                    self.assertEqual(self.again(dictation, a.LETTER).status_code, 200)
                    self.assertEqual(self.review(dictation)['note'], before['note'], 'shown while the new one is written')
                    a.loop()
                detail = self.detail(dictation)
                self.assertEqual((detail['state'], detail['failure_kind'], detail['review']), ('review', kind, before))
                dictation.refresh_from_db()
                self.assertEqual((dictation.template_id, dictation.template_sha256),
                                 (a.COLONOSCOPY, library.find(a.COLONOSCOPY).sha256))
                self.act(dictation, {'op': 'title', 'text': 'Colonoscopy'})  # the doctor went on with it
                self.assertEqual(self.detail(dictation)['failure_kind'], '')

    def test_only_over_the_note_the_page_drew(self):
        """Pressed on an older tab, it never writes over a note that page has not seen."""
        dictation = self.in_review()
        older = self.drawn(dictation)
        self.act(dictation, {'op': 'line', 'id': 'N1', 'text': 'Typed in another tab.'})
        self.assert_refused(self.again(dictation, a.LETTER, **older), 'changed')
        self.assert_refused(self.again(dictation, a.LETTER, draft=older['draft'] + 1), 'draft')
        self.assert_refused(self.again(dictation, a.LETTER, draft=None, revision=None), 'draft')
        for body in ({'template': a.LETTER}, {'template': a.LETTER, 'draft': older['draft'], 'revision': None},
                     {'template': a.LETTER, 'draft': None, 'revision': 0}, {'template': a.LETTER, 'draft': True, 'revision': 0}):
            self.assertEqual(self.post(dictation, 'write-again', body).status_code, 400, body)
        self.assertFalse(Job.objects.filter(kind=a.WRITE, state=Job.QUEUED).exists())

    def test_a_note_of_an_earlier_release_counts_as_none_and_can_be_written_again(self):
        """This release reads none of the older notes' answers: the dictation opens, and its words write a new one."""
        dictation = self.in_review()
        dm.NoteDraft.objects.filter(dictation=dictation).update(answer={'sections': [], 'template': 'gi.colonoscopy'})
        detail = self.detail(dictation)
        self.assertEqual((detail['state'], detail['review']), ('review', None))
        self.assertEqual(self.client.get('/api/dictations').status_code, 200)
        self.assert_refused(self.post(dictation, 'check-again', {'draft': 1}), 'draft')
        with a.answering({a.WRITE: [a.note()], a.CHECK: [a.NOTHING_WRONG]}):
            self.assertEqual(self.again(dictation, a.COLONOSCOPY).status_code, 200)
            a.loop()
        self.assertTrue(self.review(dictation)['can_sign'])
        self.assertEqual(dm.NoteDraft.objects.filter(dictation=dictation, replaced_at__isnull=True).count(), 1)

    def test_a_failed_note_is_tried_again_as_it_was(self):
        dictation = a.confirmed(self.membership)
        with a.answering({a.WRITE: [a.outcome('', stop='refusal')]}):
            a.loop()
        detail = self.detail(dictation)
        self.assertEqual((detail['state'], detail['failure_kind'], detail['review']), ('failed', 'declined', None))
        with a.answering({a.WRITE: [a.note()], a.CHECK: [a.NOTHING_WRONG]}):
            self.assertEqual(self.again(dictation, a.COLONOSCOPY).status_code, 200)
            a.loop()
        self.assertTrue(self.review(dictation)['can_sign'])

    def test_the_name_of_a_kind_the_doctor_then_chooses_themself_is_theirs(self):
        dictation = a.confirmed(self.membership, kind=None)
        with a.answering({a.HEAR: [a.heard()], a.WRITE: [a.note()] * 3, a.CHECK: [a.NOTHING_WRONG] * 3}) as sender:
            a.loop()
            for kind in (a.COLONOSCOPY, a.LETTER):
                self.assertEqual(self.again(dictation, kind).status_code, 200)
                a.loop()
        for step, told in ((a.WRITE, instructions.HEARD), (a.CHECK, instructions.HEARD_CHECK)):
            self.assertEqual([told in read for read in sender.read_by(step)], [True, True, False], step)

    def test_a_document_no_type_fits_is_written_again_under_the_name_it_was_heard_as(self):
        dictation = a.confirmed(self.membership, kind=None)
        with a.answering({a.HEAR: [a.heard('other', name='Fitness for duty statement', kind='letter')],
                          a.WRITE: [a.outcome('', stop='refusal'), a.note()], a.CHECK: [a.NOTHING_WRONG]}) as sender:
            a.loop()
            self.assertEqual(self.again(dictation, 'other').status_code, 200)
            a.loop()
        self.assertIn(f'Document: Fitness for duty statement\n{instructions.HEARD}\nKind: letter', sender.read_by(a.WRITE)[1])
        self.assertEqual(self.review(dictation)['type'], {'id': 'other', 'name': 'Fitness for duty statement',
                                                          'kind': 'letter', 'coded': False, 'auto': True, 'sure': True})

    def test_refused(self):
        dictation = self.in_review()
        self.assert_refused(self.again(dictation, 'gi.colonoscopy'), 'template')
        self.assert_refused(self.again(dictation, 'other'), 'template')  # heard, never chosen
        self.assertEqual(self.again(dictation, 1).status_code, 400)
        unconfirmed = ds.dictation(self.membership, state=Dictation.FAILED)
        self.assert_refused(self.again(unconfirmed, a.LETTER), 'transcript')
        self.assert_refused(self.again(ds.dictation(self.membership, state=Dictation.TRANSCRIBED), a.LETTER), 'state')
        self.assertFalse(Job.objects.filter(kind=a.WRITE, state=Job.QUEUED).exists())


class SignTests(ReviewCase):
    def text_of(self, dictation, fmt):
        answer = self.client.get(f'/api/dictations/{dictation.pk}/files/{fmt}')
        self.assertEqual(answer.status_code, 200)
        data = b''.join(answer.streaming_content) if answer.streaming else answer.content
        row = dm.NoteFile.objects.get(signature__dictation=dictation, fmt=fmt)
        self.assertEqual(hashlib.sha256(data).hexdigest(), row.sha256)
        if fmt == 'pdf':
            from pypdf import PdfReader
            return ' '.join(' '.join(page.extract_text() for page in PdfReader(io.BytesIO(data)).pages).split())
        import docx
        body = docx.Document(io.BytesIO(data))
        return ' '.join([part.text for part in body.paragraphs]
                        + [cell.text for table in body.tables for row in table.rows for cell in row.cells])

    def test_what_is_shown_is_what_is_signed_printed_and_coded(self):
        dictation = self.in_review()
        self.act(dictation, {'op': 'line', 'id': 'N3', 'cells': ['Sigmoid colon', '4 mm', 'Sessile', 'Cold forceps']})
        shown = self.review(dictation)
        with self.captureOnCommitCallbacks(execute=True):
            answer = self.sign(dictation)
        self.assertEqual(answer.status_code, 200, answer.content[:300])
        signature = dm.NoteSignature.objects.get(dictation=dictation)
        *lines, signed_line = signature.text.split('\n')
        self.assertEqual(lines, [
            'Colonoscopy Report', 'Date of service: 14 Jan 2027', 'Place of service: Synthetic Endoscopy Center',
            f'Clinician: {NAME}', 'Referring clinician: Dr Referring Example', '', 'INDICATION', 'Average risk screening.',
            '', 'POLYPS', 'Location: Ascending colon; Size: 6 mm; Shape: Sessile; Removal: Cold snare',
            'Location: Sigmoid colon; Size: 4 mm; Shape: Sessile; Removal: Cold forceps', '', 'PLAN',
            'Repeat colonoscopy in five years.', ''])
        self.assertRegex(signed_line, rf'^Electronically signed by {NAME} on .* (PST|PDT)$')
        on_page = '\n'.join([f'Patient: {PATIENT}', 'Date of birth: 1 Jan 1970', *lines])
        self.assertEqual((shown['shown_sha256'], signature.shown_sha256), (ds.sha(on_page),) * 2)
        # coded exactly as signed, without who the patient is
        link = dm.DictationLink.objects.get(dictation=dictation)
        self.assertEqual((link.revision.pasted_text, link.text_sha256), (signature.text, ds.sha(signature.text)))
        self.assertEqual(fable_document.prepare(link.revision).block['source']['data'], signature.text)
        self.assertNotIn(PATIENT, signature.text)
        encounter = link.revision.encounter
        self.assertEqual(encounter.user_values, {'service_date': '2027-01-14', 'insurance': 'commercial'})
        self.assertEqual(house.Job.objects.filter(encounter=encounter).count(), 1)
        for fmt in ('pdf', 'docx'):
            printed = self.text_of(dictation, fmt)
            for words in (PATIENT, '1 Jan 1970', NAME, 'Average risk screening.', 'Ascending colon', 'Cold snare',
                          'Repeat colonoscopy in five years.', signed_line):
                self.assertIn(words, printed, fmt)
        detail = self.detail(dictation)
        self.assertEqual((detail['state'], detail['coded_document'], detail['coding_waits']),
                         ('signed', str(encounter.pk), False))
        self.assertEqual(detail['review']['type'], {key: shown['type'][key] for key in ('id', 'name', 'kind', 'coded')})
        for row in house.AuditEvent.objects.filter(event__in=('dictation.signed', 'dictation.handed_off')):
            for words in ('ZZPATIENTZZ', NAME, 'polyp', 'colon'):
                self.assertNotIn(words, json.dumps(row.data))

    def test_how_each_form_of_section_is_signed(self):
        made = a.note(title='Follow-up visit', sections=[
            {'title': 'History', 'as': 'text', 'lines': [
                {'text': 'She is well.', 'from': ['S1']}, {'text': 'No pain.', 'from': ['S1']},
                {'text': 'Her sleep is poor.', 'from': ['S2'], 'para': True}]},
            {'title': 'Assessment', 'as': 'list', 'lines': [{'text': 'Reflux.', 'from': ['S3']},
                                                            {'text': 'Insomnia.', 'from': ['S3']}]},
            {'title': 'Taper', 'as': 'table', 'columns': ['Week', 'Dose'], 'rows': [
                {'cells': ['1', '40 mg'], 'from': ['S4']}, {'cells': ['2', ''], 'from': ['S4']}],
             'lines': [{'text': 'Then stop.', 'from': ['S5']}]}])
        dictation = self.in_review(made)
        self.assertEqual(self.sign(dictation).status_code, 200)
        body = dm.NoteSignature.objects.get(dictation=dictation).text.split('\n')[6:-2]
        self.assertEqual(body, ['HISTORY', 'She is well. No pain.', 'Her sleep is poor.', '', 'ASSESSMENT', '1. Reflux.',
                                '2. Insomnia.', '', 'TAPER', 'Week: 1; Dose: 40 mg', 'Week: 2', 'Then stop.'])

    def test_a_letter_and_a_schedule_are_signed_and_printed_and_never_coded(self):
        for kind in (a.LETTER, a.TAPER):
            with self.subTest(kind):
                dictation = self.in_review(kind=kind)
                self.assertEqual(self.sign(dictation).status_code, 200)
                self.assertIn('Ascending colon', self.text_of(dictation, 'pdf'))
                detail = self.detail(dictation)
                self.assertEqual((detail['coded_document'], detail['coding_waits'], detail['review']['type']['coded']),
                                 (None, False, False))
                self.assertEqual(handoff.hand_off_waiting(timezone.now())['handed_off'], 0)
        self.assertFalse(house.Encounter.objects.filter(workspace=self.practice).exists())

    def test_nothing_open_may_be_signed(self):
        shown = 'f' * 64
        dictation = self.in_review()
        for label, op, back, part in (
                ('a header field', {'op': 'field', 'field': 'patient', 'value': ''},
                 {'op': 'field', 'field': 'patient', 'value': PATIENT}, 'fields'),
                ('a character no file can print', {'op': 'line', 'id': 'N1', 'text': 'Well \U0001f600.'},
                 {'op': 'line', 'id': 'N1', 'text': 'Well.'}, 'problems'),
                ('a word too wide for its column',
                 {'op': 'line', 'id': 'N3', 'cells': ['Sigmoid', 'x' * 120, '', '']},
                 {'op': 'line', 'id': 'N3', 'cells': ['Sigmoid', '4 mm', '', '']}, 'problems')):
            with self.subTest(label):
                self.assertEqual(list(self.act(dictation, op)['open']), [part])
                answer = self.sign(dictation, shown)
                self.assert_refused(answer, 'open')
                self.assertEqual(answer.json()['details']['open'], [part])
                self.assertEqual(self.act(dictation, back)['open'], {})
        self.assert_nothing_signed(dictation)

    def test_only_the_note_the_page_drew_is_signed(self):
        """Another tab's older drawing, or a digest of anything else, signs nothing; the signed drawing's own Sign sent
        again (a double click, a lost answer) answers the signature it made."""
        dictation = self.in_review()
        older = self.review(dictation)['shown_sha256']
        self.act(dictation, {'op': 'field', 'field': 'patient', 'value': 'ZZPATIENTZZ Other'})
        self.assert_refused(self.sign(dictation, older), 'changed')
        self.assert_refused(self.sign(dictation, ds.sha('something else')), 'changed')
        drawn = {**self.drawn(dictation), 'shown_sha256': older, 'passkey': None}
        without = {key: drawn[key] for key in ('draft', 'revision', 'shown_sha256')}
        for body in ({}, {'shown_sha256': older}, without, {**drawn, 'passkey': 'x'}, {**drawn, 'text': 'x'},
                     {**drawn, 'shown_sha256': older.upper()}, {**drawn, 'shown_sha256': 1}, {**drawn, 'revision': None},
                     {**drawn, 'draft': str(drawn['draft'])}):
            self.assertEqual(self.post(dictation, 'sign', body).status_code, 400, body)
        self.assert_nothing_signed(dictation)
        drawn = {**self.drawn(dictation), 'shown_sha256': self.review(dictation)['shown_sha256'], 'passkey': None}
        first, second = self.post(dictation, 'sign', drawn), self.post(dictation, 'sign', drawn)
        self.assertEqual((first.status_code, second.status_code, second.json()), (200, 200, first.json()))
        self.assert_refused(self.post(dictation, 'sign', {**drawn, 'shown_sha256': older}), 'changed')
        self.assert_refused(self.post(dictation, 'sign', {**drawn, 'draft': drawn['draft'] + 1}), 'changed')
        self.assertEqual((dm.NoteSignature.objects.count(), dm.NoteFile.objects.count(),
                          house.Encounter.objects.filter(workspace=self.practice).count()), (1, 2, 1))

    def test_what_the_printed_words_do_not_show_is_signed_as_it_was_drawn_too(self):
        """The insurance, and whether the note is coded, print nowhere: another tab's change of either is refused."""
        dictation = self.in_review()
        older = self.drawn(dictation)
        after = self.act(dictation, {'op': 'field', 'field': 'insurance', 'value': 'medicare'})
        self.assertEqual(after['shown_sha256'], self.review(dictation)['shown_sha256'])
        self.assert_refused(self.sign(dictation, **older), 'changed')
        self.assert_refused(self.sign(dictation, draft=older['draft'] + 1), 'draft')
        self.assert_nothing_signed(dictation)
        self.assertEqual(self.sign(dictation).status_code, 200)
        encounter = dm.DictationLink.objects.get().revision.encounter
        self.assertEqual(encounter.user_values['insurance'], 'medicare')

    def test_a_signature_counts_against_the_upload_limit(self):
        """Dictation is no way around it: each signed note is a document to code."""
        first, second = self.in_review(), self.in_review()
        with override_settings(UPLOAD_LIMIT_PER_MEMBER=(1, 600)):
            self.assertEqual(self.sign(first).status_code, 200)
            answer = self.sign(second)
        self.assertEqual(answer.status_code, 429, answer.content[:300])
        self.assertEqual(Dictation.objects.get(pk=second.pk).state, Dictation.REVIEW)
        self.assertEqual(dm.NoteSignature.objects.count(), 1)

    def test_who_and_what_it_is_signed_with(self):
        dictation = self.in_review()
        shown = self.review(dictation)['shown_sha256']
        for name in (self.user.username, '...', ''):
            ds.print_name(self.membership, name)
            self.assertIn('name', self.review(dictation)['open'])
            self.assert_refused(self.sign(dictation, shown), 'name_to_print')
        ds.print_name(self.membership, NAME)
        drawn = self.drawn(dictation)
        with override_settings(DICTATION_PRINT_TIME_ZONE='Nowhere/Synthetic_Zone'):
            answer = self.sign(dictation, shown, **drawn)
        self.assert_refused(answer, 'zone')
        self.assertEqual(answer.json()['error'], printzone.ZONE_UNAVAILABLE)
        Dictation.objects.filter(pk=dictation.pk).update(time_zone='Nowhere/Synthetic_Zone')  # its own, not the site's
        self.assert_refused(self.sign(dictation, shown, **drawn), 'zone')
        Dictation.objects.filter(pk=dictation.pk).update(time_zone='', attested_by=ds.reviewer(self.practice)[0])
        self.assert_refused(self.sign(dictation, shown), 'attestation')
        Dictation.objects.filter(pk=dictation.pk).update(attested_by=self.user)
        self.assert_nothing_signed(dictation)
        self.assertEqual(self.sign(dictation, shown).status_code, 200)

    def test_a_line_that_names_the_patient_as_the_header_does_is_never_coded(self):
        dictation = self.in_review()
        self.act(dictation, {'op': 'line', 'id': 'N1', 'text': f'Patient: {PATIENT}'})
        answer = self.sign(dictation)
        self.assert_refused(answer, 'identity')
        self.assertEqual(answer.json()['error'], views_note.IDENTITY_LINE)
        self.assert_nothing_signed(dictation)

    def test_a_note_too_long_to_print_or_to_code_is_refused_in_its_own_words(self):
        dictation = self.in_review()
        with mock.patch.object(note_pdf, 'render', side_effect=note_pdf.TooManyPages('31')):
            self.assert_refused(self.sign(dictation), 'too_long')
        with override_settings(MAX_PASTE_CHARS=100):
            self.assert_refused(self.sign(dictation), 'too_long')
        self.assert_nothing_signed(dictation)

    def test_a_step_that_fails_signs_nothing_and_leaves_no_file(self):
        dictation = self.in_review()
        real = handoff.hand_off

        def then_fails(**given):
            real(**given)
            raise RuntimeError('synthetic')

        def other_words(**given):
            made = real(**given)
            made.pasted_text += ' '
            return made
        for label, patch in (('the hand-off', mock.patch.object(handoff, 'hand_off', then_fails)),
                             ('its document', mock.patch.object(handoff, 'hand_off', other_words)),
                             ('a file', mock.patch.object(note_docx, 'render', side_effect=ValueError('synthetic'))),
                             ('the text', mock.patch.object(note_text, 'render', return_value='Something else.'))):
            with self.subTest(label), patch, self.assertLogs('dictation.views_note', 'ERROR'):
                self.assert_refused(self.sign(dictation), 'not_signed', 503)
                self.assert_nothing_signed(dictation)
        self.assertEqual(self.sign(dictation).status_code, 200)

    def test_a_commit_whose_outcome_is_not_known_keeps_both_files(self):
        """The server may have made it, and then its rows name them; when it did not, the store's orphan sweep takes them."""
        dictation = self.in_review()

        @contextlib.contextmanager
        def lost(*given, **more):
            with transaction.atomic(*given, **more):
                yield
            raise OperationalError('synthetic: the connection closed at the commit')
        drawn = {**self.drawn(dictation), 'shown_sha256': self.review(dictation)['shown_sha256'], 'passkey': None}
        with mock.patch.object(views_note, 'transaction', SimpleNamespace(atomic=lost)), \
                self.assertLogs('dictation.views_note', 'ERROR') as logged:
            answer = self.post(dictation, 'sign', drawn)
        self.assertEqual(answer.status_code, 503, answer.content[:300])
        self.assertEqual(logged.records[0].getMessage(),
                         "a signature's commit failed (OperationalError); its files are kept for the orphan sweep")
        for made, magic in zip(dm.NoteFile.objects.order_by('fmt'), (b'PK', b'%PDF'), strict=True):
            self.assertTrue(audio_store.read_note_file(dictation, made.stored_name, made.sha256).startswith(magic))
        self.assertEqual(self.post(dictation, 'sign', drawn).status_code, 200)  # pressed again: the signature there is

    def test_nobody_else_reads_or_acts_on_it(self):
        dictation = self.in_review()
        colleague, _membership = ds.reviewer(self.practice)
        other = ds.doctor_client(colleague)
        for route, body in (('note', {'draft': 1, 'revision': 0, 'op': {'op': 'compared'}}), ('check-again', {'draft': 1}),
                            ('write-again', {'template': a.LETTER, 'draft': 1, 'revision': 0}),
                            ('sign-options', {'draft': 1, 'revision': 0, 'shown_sha256': '0' * 64}),
                            ('sign', {'draft': 1, 'revision': 0, 'shown_sha256': '0' * 64, 'passkey': None})):
            with self.subTest(route):
                answer = other.post(f'/api/dictations/{dictation.pk}/{route}', json.dumps(body),
                                    content_type='application/json')
                self.assertEqual((answer.status_code, answer.json()), (404, {'error': 'Not found.'}))
                [row] = house.AccessRecord.objects.filter(filters__route=route)
                self.assertEqual((row.outcome, row.actor_id, row.filters),
                                 ('refused', colleague.pk, {'dictation': str(dictation.pk), 'route': route}))
        self.assert_nothing_signed(dictation)


class BillingNeverBlocksASignatureTests(ReviewCase):
    """The owner's told default (D551): a signed note's coding is charged like an upload; while the practice is paused
    the note is signed all the same and its coding waits until funds return."""

    def pause(self):
        for number in range(2):  # two documents held against a new practice's starting credit
            intake.create_encounter(membership=self.membership, user=self.user, title=f'Synthetic pasted note {number}',
                                    text=f'Synthetic pasted note number {number}.', client_key=uuid.uuid4())
        self.assertEqual(billing.figures(billing.account_for(self.practice)).paused, billing.NO_FUNDS)

    def funds(self):
        billing.give_bonus(billing.account_for(self.practice), amount_cents=1600, reason='goodwill', note='Synthetic.',
                           requested_by='Synthetic Operator', by=None, nonce=uuid.uuid4())

    def price(self, dictation):
        link = dm.DictationLink.objects.get(dictation=dictation)
        return house.BillableDocument.objects.filter(encounter_id=link.revision.encounter_id).values_list(
            'price_cents', flat=True).first()

    def test_a_note_is_charged_like_an_upload(self):
        for mode, price in (('off', None), ('record', billing.price_cents()), ('enforce', billing.price_cents())):
            with self.subTest(mode), override_settings(BILLING=mode):
                dictation = self.in_review()
                self.assertEqual(self.sign(dictation).status_code, 200)
                self.assertEqual(self.price(dictation), price)

    @override_settings(BILLING='enforce')
    def test_while_paused_the_note_is_signed_and_its_coding_waits(self):
        dictation, letter = self.in_review(), self.in_review(kind=a.LETTER)
        self.pause()
        for one in (dictation, letter):
            self.assertEqual(self.sign(one).status_code, 200)
        self.assertEqual((self.detail(dictation)['coding_waits'], self.detail(letter)['coding_waits']), (True, False))
        self.assertEqual(house.AuditEvent.objects.get(event='dictation.coding_waits').data, {
            'dictation': str(dictation.pk), 'billing': billing.NO_FUNDS,
            'signature': str(dm.NoteSignature.objects.get(dictation=dictation).pk)})
        self.assertEqual(dm.NoteFile.objects.filter(signature__dictation=dictation).count(), 2)
        self.assertEqual(handoff.hand_off_waiting(timezone.now())['waiting'], 1)
        self.assertFalse(dm.DictationLink.objects.exists())
        self.funds()
        self.assertEqual(handoff.hand_off_waiting(timezone.now() + timedelta(seconds=1))['handed_off'], 1)
        encounter = dm.DictationLink.objects.get().revision.encounter
        self.assertEqual((self.price(dictation), encounter.user_values),
                         (billing.price_cents(), {'service_date': '2027-01-14', 'insurance': 'commercial'}))
        self.assertEqual(self.detail(dictation)['coded_document'], str(encounter.pk))
        self.assertIsNone(self.detail(letter)['coded_document'])
        self.assertEqual(set(handoff.hand_off_waiting(timezone.now()).values()), {0})


class TheReviewsShapeTests(ReviewCase):
    def test_every_review_is_the_contracts(self):
        from tests.test_dictation_api import shape_problems
        plain = self.in_review()
        doubted = self.in_review(checks=({'findings': [a.DOUBT]},))
        for dictation in (plain, doubted):
            self.assertEqual(shape_problems(self.review(dictation), {'ref': 'review'}), [])
        self.assertEqual(self.review(doubted)['open'], {'findings': ['F1']})
        self.assertEqual(notes.SCHEMA, dm.NoteDraft.objects.filter(dictation=plain).get().answer['schema'])
        self.sign(plain)
        self.assertEqual(shape_problems(self.review(plain), {'ref': 'review_signed'}), [])
