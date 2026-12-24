"""The doctor's review of a note the agents wrote (dictation.views_note, dictation.compose): every act on it, the check
and the note asked for again, and Sign - through the real routes behind the gate, the real file store, both renderers and
the real hand-off into coding. Synthetic data only; the agents' answers are given (tests.dictation_agent_support)."""
from __future__ import annotations

import hashlib
import io
import json
import tempfile
import uuid
from datetime import timedelta
from unittest import mock

from django.test import TestCase, override_settings
from django.utils import timezone

from dictation import audio_store, handoff, library, printzone, views_note
from dictation import models as dm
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


@override_settings(DICTATION='on', SYNTHETIC_ONLY=True, FILES_ENCRYPTION='off', FILES_KEK_FILE='', BILLING='off')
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

    def sign(self, dictation, shown=None):
        return self.post(dictation, 'sign', {'shown_sha256': shown or self.review(dictation)['shown_sha256']})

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
                   {'op': 'title', 'text': ' '}, {'op': 'heading', 'section': 'T1', 'text': 'x' * 81},
                   {'op': 'add', 'section': 'T1', 'text': ''}, {'op': 'field', 'field': 'place_of_service', 'value': 'x' * 201},
                   {'op': 'field', 'field': 'surgeon', 'value': 'x'}, {'op': 'ask', 'text': ' '}):
            with self.subTest(op):
                self.assert_refused(self.one(dictation, op), 'text')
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
        self.assertEqual({name: field['heard'] for name, field in shown.items() if field['heard']},
                         {'patient': 'Jane Synthetic', 'date_of_service': '2027-01-15'})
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


class TheCheckersFindingsTests(ReviewCase):
    ADDED = {'line': 'N4', 'section': 'T3', 'kind': 'added', 'said': [], 'note': 'No plan was said.', 'fix': ''}
    MISSING = {'line': '', 'section': 'T1', 'kind': 'missing', 'said': ['S2'], 'note': 'The risk was said.',
               'fix': 'Average risk.'}
    NO_FIX = {'line': 'N1', 'section': 'T1', 'kind': 'changed', 'said': ['S2'], 'note': 'Said otherwise.', 'fix': ''}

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
        self.assertEqual([(one['id'], one['usable'], one['answered']) for one in shown['check']['findings']],
                         [('F1', True, ''), ('F2', True, ''), ('F3', True, ''), ('F4', False, '')])
        self.assertEqual((shown['open'], shown['can_sign']), ({'findings': ['F1', 'F2', 'F3', 'F4']}, False))
        self.assert_refused(self.one(dictation, {'op': 'finding', 'id': 'F4', 'as': 'used'}), 'gone')
        after = self.act(dictation, {'op': 'finding', 'id': 'F1', 'as': 'used'},   # the row corrected
                         {'op': 'finding', 'id': 'F2', 'as': 'used'},              # the line that was not said, out
                         {'op': 'finding', 'id': 'F3', 'as': 'used'},              # what was left out, in
                         {'op': 'finding', 'id': 'F4', 'as': 'kept'})
        self.assertEqual(said(after), [
            ('N1', 'Average risk screening.', 'agent'), ('D5', 'Average risk.', 'doctor'),
            ('N2', ['Ascending colon', '6 mm', 'Sessile', 'Cold snare'], 'doctor'),
            ('N3', ['Sigmoid colon', '4 mm', '', 'Cold forceps'], 'agent')])
        self.assertEqual(([one['answered'] for one in after['check']['findings']], after['open'], after['can_sign']),
                         (['used', 'used', 'used', 'kept'], {}, True))
        self.assert_refused(self.one(dictation, {'op': 'finding', 'id': 'F4', 'as': 'kept'}), 'gone')  # answered once
        self.assert_refused(self.one(dictation, {'op': 'finding', 'id': 'F9', 'as': 'kept'}), 'gone')

    def test_changing_the_line_a_finding_names_answers_it(self):
        dictation = self.found(a.WRONG_SIZE, self.ADDED)
        after = self.act(dictation, {'op': 'line', 'id': 'N2', 'cells': ['Ascending colon', '7 mm', 'Sessile', 'Snare']},
                         {'op': 'remove', 'id': 'N4'})
        self.assertEqual(([one['answered'] for one in after['check']['findings']], after['can_sign']),
                         (['edited', 'edited'], True))

    def test_what_the_doctor_kept_is_told_to_the_next_check(self):
        dictation = self.found(a.WRONG_SIZE)
        self.act(dictation, {'op': 'finding', 'id': 'F1', 'as': 'kept'})
        with a.answering({a.CHECK: [a.NOTHING_WRONG]}) as sender:
            self.assertEqual(self.post(dictation, 'check-again', {'draft': self.review(dictation)['draft']}).status_code,
                             200)
            a.loop()
        self.assertIn(f"THE DOCTOR HAS DECIDED TO LEAVE AS IT IS (do not report it again)\n- {a.WRONG_SIZE['note']}",
                      sender.read_by(a.CHECK)[0])
        self.assertTrue(self.review(dictation)['can_sign'])

    def test_a_note_no_check_was_made_of_waits_for_the_doctors_own_comparison(self):
        dictation = self.in_review(checks=('No.', 'No.'))
        shown = self.review(dictation)
        self.assertEqual((shown['check'], shown['open']),
                         ({'state': 'failed', 'compared': False, 'findings': []}, {'check': ['failed']}))
        self.assert_refused(self.sign(dictation, 'f' * 64), 'open')
        after = self.act(dictation, {'op': 'compared'})
        self.assertEqual((after['check']['compared'], after['can_sign']), (True, True))
        self.assertEqual(self.sign(dictation).status_code, 200)

    def test_check_again_reads_the_note_as_it_stands_and_corrects_nothing(self):
        dictation = self.in_review()
        self.act(dictation, {'op': 'line', 'id': 'N1', 'text': 'High risk screening.'})
        draft = self.review(dictation)['draft']
        wrong = {**self.NO_FIX, 'fix': 'Average risk screening.'}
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
        self.assertIn('N1 | Screening, average risk. | typed by the doctor', read)
        self.assertNotIn(a.DOUBT['note'], read)  # only the doctor can settle it
        after = self.review(dictation)
        self.assertEqual(after['changed'], {'asked': ask, 'lines': ['N2'], 'gone': ['Screening, average risk.']})
        self.assertEqual(said(after)[1], ('N2', 'Warfarin stopped.', 'doctor'))
        self.assertEqual({field['name']: field['value'] for field in after['fields']}['place_of_service'],
                         'Synthetic Other Center')
        self.assertEqual([one['note'] for one in after['check']['findings']], [a.DOUBT['note']], 'still asked')
        self.assertEqual(after['asked'], '')

    def test_a_change_that_could_not_be_made_leaves_the_note_and_says_so(self):
        dictation = self.in_review()
        before = self.review(dictation)
        with a.answering({a.FIX: ['No.', 'No.']}):
            self.assertEqual(self.one(dictation, {'op': 'ask', 'text': 'Make it shorter.'}).status_code, 200)
            a.loop()
        after = self.review(dictation)
        self.assertEqual((after['draft'], after['note'], after['asked'], after['can_sign']),
                         (before['draft'], before['note'], 'Make it shorter.', True))
        self.assertEqual(self.act(dictation, {'op': 'title', 'text': 'Colonoscopy'})['asked'], '')  # the doctor went on

    def test_nothing_is_asked_for_while_a_send_waits_for_an_operator(self):
        dictation = self.in_review()
        dm.DictationRun.objects.create(dictation=dictation, purpose=a.CHECK, account='anthropic', state='unknown',
                                       sent=True)
        draft = self.review(dictation)['draft']
        self.assert_refused(self.one(dictation, {'op': 'ask', 'text': 'Make it shorter.'}), 'unknown_run')
        self.assert_refused(self.post(dictation, 'check-again', {'draft': draft}), 'unknown_run')
        self.assert_refused(self.post(dictation, 'write-again', {'template': a.LETTER}), 'unknown_run')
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
            answer = self.post(dictation, 'write-again', {'template': a.LETTER})
            self.assertEqual((answer.status_code, answer.json()['state']), (200, 'writing'))
            self.assert_refused(self.post(dictation, 'write-again', {'template': a.LETTER}), 'state')
            a.loop()
        self.assertIn(f'Document: {library.find(a.LETTER).name}\nKind: letter', sender.read_by(a.WRITE)[0])
        after = self.review(dictation)
        self.assertEqual((after['type']['id'], after['type']['coded'], after['fields'][0]['value'], len(said(after))),
                         (a.LETTER, False, 'ZZPATIENTZZ Edited', 1))
        self.assertEqual(dm.NoteDraft.objects.filter(dictation=dictation, replaced_at__isnull=True).count(), 1)
        self.assertEqual(dm.NoteDraft.objects.filter(dictation=dictation).count(), 2)
        event = house.AuditEvent.objects.get(event='dictation.write_again').data
        self.assertEqual((event['template'], event['same_template'], event['drafts_replaced']), (a.LETTER, False, 1))

    def test_a_failed_note_is_tried_again_as_it_was(self):
        dictation = a.confirmed(self.membership)
        with a.answering({a.WRITE: [a.outcome('', stop='refusal')]}):
            a.loop()
        detail = self.detail(dictation)
        self.assertEqual((detail['state'], detail['failure_kind'], detail['review']), ('failed', 'declined', None))
        with a.answering({a.WRITE: [a.note()], a.CHECK: [a.NOTHING_WRONG]}):
            self.assertEqual(self.post(dictation, 'write-again', {'template': a.COLONOSCOPY}).status_code, 200)
            a.loop()
        self.assertTrue(self.review(dictation)['can_sign'])

    def test_a_document_no_type_fits_is_written_again_under_the_name_it_was_heard_as(self):
        dictation = a.confirmed(self.membership, kind=None)
        with a.answering({a.HEAR: [a.heard('other', name='Fitness for duty statement', kind='letter')],
                          a.WRITE: [a.outcome('', stop='refusal'), a.note()], a.CHECK: [a.NOTHING_WRONG]}) as sender:
            a.loop()
            self.assertEqual(self.post(dictation, 'write-again', {'template': 'other'}).status_code, 200)
            a.loop()
        self.assertIn('Document: Fitness for duty statement\nKind: letter', sender.read_by(a.WRITE)[1])
        self.assertEqual(self.review(dictation)['type'], {'id': 'other', 'name': 'Fitness for duty statement',
                                                          'kind': 'letter', 'coded': False, 'auto': True, 'sure': True})

    def test_refused(self):
        dictation = self.in_review()
        self.assert_refused(self.post(dictation, 'write-again', {'template': 'gi.colonoscopy'}), 'template')
        self.assert_refused(self.post(dictation, 'write-again', {'template': 'other'}), 'template')  # heard, never chosen
        self.assertEqual(self.post(dictation, 'write-again', {'template': 1}).status_code, 400)
        unconfirmed = ds.dictation(self.membership, state=Dictation.FAILED)
        self.assert_refused(self.post(unconfirmed, 'write-again', {'template': a.LETTER}), 'transcript')
        self.assert_refused(self.post(ds.dictation(self.membership, state=Dictation.TRANSCRIBED), 'write-again',
                                      {'template': a.LETTER}), 'state')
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
        for body in ({}, {'shown_sha256': older.upper()}, {'shown_sha256': older, 'text': 'x'}, {'shown_sha256': 1}):
            self.assertEqual(self.post(dictation, 'sign', body).status_code, 400, body)
        self.assert_nothing_signed(dictation)
        drawn = self.review(dictation)['shown_sha256']
        first, second = self.sign(dictation, drawn), self.sign(dictation, drawn)
        self.assertEqual((first.status_code, second.status_code, second.json()), (200, 200, first.json()))
        self.assert_refused(self.sign(dictation, older), 'changed')
        self.assertEqual((dm.NoteSignature.objects.count(), dm.NoteFile.objects.count(),
                          house.Encounter.objects.filter(workspace=self.practice).count()), (1, 2, 1))

    def test_who_and_what_it_is_signed_with(self):
        dictation = self.in_review()
        shown = self.review(dictation)['shown_sha256']
        for name in (self.user.username, '...', ''):
            ds.print_name(self.membership, name)
            self.assertIn('name', self.review(dictation)['open'])
            self.assert_refused(self.sign(dictation, shown), 'name_to_print')
        ds.print_name(self.membership, NAME)
        with override_settings(DICTATION_PRINT_TIME_ZONE='Nowhere/Synthetic_Zone'):
            answer = self.sign(dictation, shown)
        self.assert_refused(answer, 'zone')
        self.assertEqual(answer.json()['error'], printzone.ZONE_UNAVAILABLE)
        Dictation.objects.filter(pk=dictation.pk).update(attested_by=ds.reviewer(self.practice)[0])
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

    def test_nobody_else_reads_or_acts_on_it(self):
        dictation = self.in_review()
        colleague, _membership = ds.reviewer(self.practice)
        other = ds.doctor_client(colleague)
        for route, body in (('note', {'draft': 1, 'revision': 0, 'op': {'op': 'compared'}}), ('check-again', {'draft': 1}),
                            ('write-again', {'template': a.LETTER}), ('sign', {'shown_sha256': '0' * 64})):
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
