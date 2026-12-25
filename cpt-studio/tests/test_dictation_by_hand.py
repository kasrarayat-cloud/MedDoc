"""The doctor writes the document themself (dictation.views_note.by_hand, dictation.agents.note.own_words) and puts headings
in above its lines (the act `part`): through the real routes, to the signed files and the hand-off into coding. Nothing is
sent for any of it. Synthetic data only."""
from __future__ import annotations

import hashlib
import itertools
import json
import re
from collections import Counter
from pathlib import Path

from django.test import SimpleTestCase
from django.utils import timezone

from dictation import audio_store, compose, jobs, library
from dictation import models as dm
from dictation.agents import note as notes
from studio import models as house
from studio.fable import client as fable_client
from tests import dictation_agent_support as a
from tests import dictation_support as ds
from tests.test_dictation_review import PATIENT, ReviewCase, said

Dictation, Job, Run = dm.Dictation, dm.DictationJob, dm.DictationRun
WORDS = ('Screening colonoscopy, average risk.  Two polyps were seen.\n'
         '6 mm sessile polyp in the ascending colon, cold snare.\n\nRepeat in five years.')


def segments(*texts):
    return [{'label': f'S{number}', 'text': text, 'start_ms': None, 'end_ms': None} for number, text in enumerate(texts, 1)]


def spoken(dictation):
    """``dictation`` with the machine transcript a confirmed one always has, and the transcription that made it."""
    run = ds.speech_run(dictation, now=timezone.now())
    dm.TranscriptVersion.objects.create(dictation=dictation, kind=dm.TranscriptVersion.MACHINE, run=run, text='Heard.',
                                        sha256=ds.sha('Heard.'))
    return run


class TheDoctorsOwnWordsTests(ReviewCase):
    def words(self, dictation) -> list:
        return [line['text'] for section in self.review(dictation)['note']['sections'] for line in section['lines']]

    def by_hand(self, dictation, template=a.COLONOSCOPY, **drawn):
        return self.post(dictation, 'by-hand', {'template': template, **self.drawn(dictation), **drawn})

    def failed(self, given=None, *, kind=a.COLONOSCOPY):
        """A dictation whose note could not be written, ``given`` being what came of the send."""
        dictation = a.confirmed(self.membership, kind=kind)
        spoken(dictation)
        with a.answering({a.WRITE: [given or a.outcome('', stop='refusal')]}):
            a.loop()
        dictation.refresh_from_db()
        self.assertEqual(dictation.state, Dictation.FAILED)
        return dictation

    def in_review(self, answer=None, **more):
        dictation = super().in_review(answer, **more)
        spoken(dictation)
        return dictation

    def test_every_word_the_doctor_confirmed_in_their_order_and_nothing_else(self):
        dictation = self.failed()
        answer = self.by_hand(dictation)
        self.assertEqual((answer.status_code, answer.json()['state']), (200, 'review'), answer.content[:300])
        detail = self.detail(dictation)
        review = detail['review']
        self.assertEqual((detail['state'], detail['failure_kind'], review['by_hand'], review['draft']),
                         ('review', '', True, answer.json()['draft']))
        self.assertEqual((review['note']['title'], [section['title'] for section in review['note']['sections']]),
                         (library.find(a.COLONOSCOPY).name, ['']))
        lines = review['note']['sections'][0]['lines']
        self.assertEqual([(line['text'], line['from'], line['by']) for line in lines],
                         [(text, [f'S{number}'], 'agent') for number, text in enumerate(a.SAID, 1)])
        self.assertEqual((review['not_said'], review['changed'], review['check']['state'], review['open']),
                         ([], None, '', {'check': ['none']}))
        self.assertFalse(Job.objects.filter(dictation=dictation, state=Job.QUEUED).exists())
        event = house.AuditEvent.objects.get(event='dictation.by_hand').data
        self.assertEqual((event['template'], event['same_template'], event['replaced'], event['draft']),
                         (a.COLONOSCOPY, True, None, review['draft']))

    def test_a_document_of_an_earlier_release_is_none_here_and_the_doctors_words_take_its_place(self):
        dictation = self.in_review()
        dm.NoteDraft.objects.filter(dictation=dictation).update(answer={'schema': 'note-json@2', 'sections': []})
        detail = self.detail(dictation)
        self.assertEqual((detail['state'], detail['review']), ('review', None))
        self.assertEqual(self.by_hand(dictation, draft=None, revision=None).status_code, 200)
        self.assertEqual(self.words(dictation), list(a.SAID))
        self.assertEqual(dm.NoteDraft.objects.filter(dictation=dictation, replaced_at__isnull=True).count(), 1)

    def test_a_new_line_of_the_doctors_begins_a_paragraph(self):
        made = notes.own_words('Report', WORDS, segments(
            'Screening colonoscopy, average risk.', 'Two polyps were seen.',
            '6 mm sessile polyp in the ascending colon, cold snare.', 'Repeat in five years.'))
        self.assertEqual([(line['text'], line['para']) for line in made['note']['sections'][0]['lines']], [
            ('Screening colonoscopy, average risk.', False), ('Two polyps were seen.', False),
            ('6 mm sessile polyp in the ascending colon, cold snare.', True), ('Repeat in five years.', True)])

    def test_the_same_words_twice_and_a_sentence_inside_another_keep_their_places(self):
        made = notes.own_words('Report', 'Normal. The liver is normal.\nNormal.\nNormal.', segments(
            'Normal.', 'The liver is normal.', 'Normal.', 'Normal.'))
        self.assertEqual([(line['text'], line['from'], line['para']) for line in made['note']['sections'][0]['lines']], [
            ('Normal.', ['S1'], False), ('The liver is normal.', ['S2'], False), ('Normal.', ['S3'], True),
            ('Normal.', ['S4'], True)])

    def test_the_longest_dictation_fits_and_loses_no_word(self):
        """65,536 characters at most (dictation.views.TRANSCRIPT_CHARS): of very many short sentences, of one sentence with no
        end, and of one word with no end; the doctor can still add lines and headings."""
        many = [f'Item {number}.' for number in range(1, 5001)]
        endless = ' '.join(f'well-known{number}' for number in range(4000))
        for name, given in (('many', many), ('one sentence', [endless]), ('one word', ['x' * 65_536])):
            with self.subTest(name):
                made = notes.own_words('Report', ' '.join(given), segments(*given))['note']
                lines = made['sections'][0]['lines']
                joined = ''.join if name == 'one word' else ' '.join
                self.assertEqual(joined(line['text'] for line in lines), ' '.join(given))
                self.assertLessEqual(max(len(line['text']) for line in lines), notes.LINE_CHARS)
                self.assertLessEqual(len(lines), notes.MAX_LINES - 60)
                self.assertEqual(list(dict.fromkeys(label for line in lines for label in line['from'])),
                                 [f'S{number}' for number in range(1, len(given) + 1)])

    def test_no_space_of_any_kind_cuts_a_word_or_makes_a_line_too_many(self):
        """A sentence longer than a line, its words apart by spaces that do not break or by tabs: lines of whole words."""
        findings = ', '.join(f'finding {number} of the right colon was benign' for number in range(1, 60)) + '.'
        self.assertGreater(len(findings), notes.LINE_CHARS)
        for space in (' ', '\u00a0', '\u202f', '\u3000', '\t', '\t\t\t'):
            with self.subTest(space=space):
                text = findings.replace(' ', space)
                lines = notes.own_words('Report', text, segments(text))['note']['sections'][0]['lines']
                self.assertEqual(' '.join(line['text'] for line in lines), findings)
        short = ['a.'] * 399
        tabs = 'x\t' * 32_000 + 'x'
        lines = notes.own_words('Report', '\n'.join([*short, tabs]), segments(*short, tabs))['note']['sections'][0]['lines']
        self.assertEqual(' '.join(line['text'] for line in lines), ' '.join([*short, *['x'] * 32_001]))

    def test_what_waits_for_an_operator_is_told_and_after_it_the_writer_can_be_asked_again(self):
        self.assertFalse(self.detail(self.failed())['processing']['waits'], 'one that was answered waits for nobody')
        lost = self.failed(RuntimeError('the socket closed'))
        self.assertTrue(self.detail(lost)['processing']['waits'])
        self.assertEqual(self.by_hand(lost).status_code, 200)
        self.assertTrue(self.detail(lost)['processing']['waits'], 'written by hand, the document still cannot be sent')
        self.assert_refused(self.post(lost, 'check-again', {'draft': self.review(lost)['draft']}), 'unknown_run')
        jobs.reconcile(Run.objects.get(dictation=lost, state=Run.UNKNOWN).pk, by='Synthetic Operator', note='nothing was billed')
        self.assertFalse(self.detail(lost)['processing']['waits'])
        self.assertEqual(self.again(lost, a.COLONOSCOPY).status_code, 200)

    def test_nothing_that_stops_the_writer_stops_the_doctor(self):
        """A send whose outcome nobody knows, which waits for an operator, and a dictation that reached its limit."""
        lost = self.failed(RuntimeError('the socket closed'))
        self.assertEqual(self.detail(lost)['failure_kind'], 'unknown')
        self.assert_refused(self.again(lost, a.COLONOSCOPY), 'unknown_run')
        self.assertEqual(self.by_hand(lost).status_code, 200)
        self.assertEqual(self.words(lost), list(a.SAID))
        self.assertTrue(Run.objects.filter(dictation=lost, state=Run.UNKNOWN, reconciled_at__isnull=True).exists())
        spent = self.failed()
        Run.objects.filter(dictation=spent, purpose=Run.WRITE_NOTE).update(cost_units=300_000_000)
        self.assertEqual(self.by_hand(spent).status_code, 200)
        self.assertEqual(self.words(spent), list(a.SAID))
        for dictation in (lost, spent):  # signed with no send at all
            self.act(dictation, {'op': 'compared'})
            self.assertEqual(self.sign(dictation).status_code, 200)

    def test_of_a_kind_not_known_yet_the_doctor_names_it(self):
        dictation = a.confirmed(self.membership, kind=None)
        spoken(dictation)
        with a.answering({a.HEAR: [a.outcome('', stop='refusal')]}):
            a.loop()
        self.assertEqual(self.detail(dictation)['state'], 'choosing')
        for unknown in ('', 'other', 'gi.colonoscopy'):
            self.assert_refused(self.by_hand(dictation, unknown), 'template')
        self.assertEqual(self.by_hand(dictation, a.LETTER).status_code, 200)
        review = self.review(dictation)
        self.assertEqual((review['type']['id'], review['type']['auto'], review['type']['sure'], review['note']['title']),
                         (a.LETTER, False, True, library.find(a.LETTER).name))

    def test_of_a_kind_that_was_heard_the_title_says_no_more_than_what_sort_of_document_it_is(self):
        """The doctor who writes it types what else is true: nobody holds "New patient visit" against what they said."""
        for heard, title in ((a.heard('neurology.new_patient_visit'), 'Visit note'), (a.heard(), 'Procedure note'),
                             (a.heard('other', name='Second opinion letter', kind='letter'), 'Letter')):
            dictation = a.confirmed(self.membership, kind=None)
            spoken(dictation)
            with a.answering({a.HEAR: [heard], a.WRITE: [a.outcome('', stop='refusal')]}):
                a.loop()
            self.assertEqual(self.by_hand(dictation, heard['type']).status_code, 200)
            self.assertEqual(self.review(dictation)['note']['title'], title)
            self.assertEqual(self.by_hand(dictation, a.LETTER).status_code, 200)  # theirs to choose, and then its name
            self.assertEqual(self.review(dictation)['note']['title'], library.find(a.LETTER).name)

    def test_over_a_note_there_is(self):
        """The older note is kept, replaced; the header's edits go along, and a doubt only the doctor can settle still waits."""
        dictation = self.in_review(checks=({'findings': [a.DOUBT]},))
        self.act(dictation, {'op': 'field', 'field': 'patient', 'value': 'ZZPATIENTZZ Edited'})
        older = self.drawn(dictation)
        self.act(dictation, {'op': 'line', 'id': 'N1', 'text': 'Typed in another tab.'})
        self.assert_refused(self.by_hand(dictation, **older), 'changed')
        self.assert_refused(self.by_hand(dictation, draft=None, revision=None), 'draft')
        self.assertEqual(self.by_hand(dictation).status_code, 200)
        review = self.review(dictation)
        self.assertEqual((self.words(dictation), review['fields'][0]['value']), (list(a.SAID), 'ZZPATIENTZZ Edited'))
        self.assertEqual([one['note'] for one in review['check']['findings']], [a.DOUBT['note']])
        self.assertEqual(review['open'], {'findings': ['F1'], 'check': ['none']})
        drafts = dm.NoteDraft.objects.filter(dictation=dictation)
        self.assertEqual((drafts.count(), drafts.get(replaced_at__isnull=True).pk), (2, review['draft']))

    def test_what_an_agent_makes_of_it_afterwards_is_no_longer_only_the_doctors_words(self):
        dictation = self.failed()
        self.by_hand(dictation)
        self.act(dictation, {'op': 'line', 'id': 'N5', 'text': 'Repeat colonoscopy in 5 years.'})
        with a.answering({a.CHECK: [a.NOTHING_WRONG]}) as sender:
            self.assertEqual(self.post(dictation, 'check-again', {'draft': self.review(dictation)['draft']}).status_code, 200)
            a.loop()
        self.assertIn('Repeat colonoscopy in 5 years.', sender.read_by(a.CHECK)[0])
        review = self.review(dictation)
        self.assertEqual((review['by_hand'], review['check']['state'], review['can_sign']), (True, 'done', True))
        with a.answering({a.FIX: [a.note()], a.CHECK: [a.NOTHING_WRONG]}):
            self.act(dictation, {'op': 'ask', 'text': 'Make the polyps a table'})
            a.loop()
        review = self.review(dictation)
        self.assertEqual((review['by_hand'], review['note']['sections'][1]['as']), (False, 'table'))

    def test_refused(self):
        dictation = self.failed()
        for body in ({}, {'template': a.LETTER}, {'template': a.LETTER, 'draft': 1, 'revision': None},
                     {'template': 1, 'draft': None, 'revision': None},
                     {'template': a.LETTER, 'draft': None, 'revision': None, 'text': 'x'}):
            self.assertEqual(self.post(dictation, 'by-hand', body).status_code, 400, body)
        for state, why in ((Dictation.FAILED, 'transcript'), (Dictation.TRANSCRIBED, 'state'), (Dictation.WRITING, 'state'),
                           (Dictation.SIGNED, 'state')):
            other = ds.dictation(self.membership, state=state)
            self.assert_refused(self.post(other, 'by-hand', {'template': a.LETTER, 'draft': None, 'revision': None}), why)
        job = Job.objects.create(dictation=dictation, kind=a.WRITE, state=Job.QUEUED, requested_by=self.user)
        self.assert_refused(self.by_hand(dictation), 'writing')
        Job.objects.filter(pk=job.pk).delete()
        stranger = ds.doctor_client(ds.reviewer(self.practice)[0])
        self.assertEqual(stranger.post(f'/api/dictations/{dictation.pk}/by-hand', json.dumps(
            {'template': a.LETTER, 'draft': None, 'revision': None}), content_type='application/json').status_code, 404)
        self.assertFalse(dm.NoteDraft.objects.filter(dictation=dictation).exists())
        dictation.refresh_from_db()
        self.assertEqual((dictation.state, dictation.template_id), (Dictation.FAILED, a.COLONOSCOPY))

    def test_a_draft_is_stored_in_the_one_form_whoever_made_it(self):
        dictation = self.failed()
        self.by_hand(dictation)
        written = self.in_review()
        for draft in dm.NoteDraft.objects.filter(dictation__in=(dictation, written)):
            self.assertEqual(draft.answer_sha256, hashlib.sha256(fable_client.canonical(draft.answer)).hexdigest())
            self.assertEqual(draft.answer['type'], {
                'id': a.COLONOSCOPY, 'name': library.find(a.COLONOSCOPY).name, 'kind': 'procedure', 'coded': True,
                'specialty': library.find(a.COLONOSCOPY).specialty})
        self.assertEqual(dm.NoteDraft.objects.get(dictation=dictation).run.purpose, Run.TRANSCRIBE)

    def test_written_signed_printed_and_coded(self):
        dictation = self.failed()
        self.by_hand(dictation)
        self.act(dictation, {'op': 'part', 'id': 'N2', 'text': 'Indication'}, {'op': 'part', 'id': 'N3', 'text': 'Polyps'},
                 {'op': 'part', 'id': 'N5', 'text': 'Plan'}, {'op': 'remove', 'id': 'N1'}, {'op': 'compared'})
        review = self.review(dictation)
        self.assertEqual([(section['title'], [line['text'] for line in section['lines']])
                          for section in review['note']['sections']],
                         [('Indication', [a.SAID[1]]), ('Polyps', [a.SAID[2], a.SAID[3]]), ('Plan', [a.SAID[4]])])
        self.assertTrue(review['can_sign'], review['open'])
        self.assertEqual(self.sign(dictation).status_code, 200)
        text = dm.NoteSignature.objects.get(dictation=dictation).text
        self.assertLess(text.index('INDICATION'), text.index(a.SAID[1]))
        self.assertLess(text.index(a.SAID[1]), text.index('POLYPS'))
        self.assertNotIn(PATIENT.split()[0], text)  # the text that is coded never names the patient
        self.assertEqual(len(list(audio_store.stored_entries(self.practice.pk))), 2)
        self.assertEqual(dm.DictationLink.objects.filter(dictation=dictation).count(), 1)


class AHeadingPutInAboveALineTests(ReviewCase):
    def sections(self, dictation) -> list:
        return [(section['title'], section['as'], [item['id'] for item in (*section['rows'], *section['lines'])])
                for section in self.review(dictation)['note']['sections']]

    def test_the_line_and_those_after_it_in_its_section_stand_under_it(self):
        dictation = self.in_review(a.note(sections=[
            {'title': 'Findings', 'as': 'text', 'lines': [{'text': text, 'from': ['S3']} for text in ('One.', 'Two.', 'Three.')]},
            {'title': 'Plan', 'as': 'list', 'lines': [{'text': 'Four.', 'from': ['S5']}, {'text': 'Five.', 'from': ['S5']}]}]))
        after = self.act(dictation, {'op': 'part', 'id': 'N2', 'text': '  Polyps   removed '}, {'op': 'part', 'id': 'N5', 'text': 'Follow-up'})
        self.assertEqual(self.sections(dictation), [('Findings', 'text', ['N1']), ('Polyps removed', 'text', ['N2', 'N3']),
                                                    ('Plan', 'list', ['N4']), ('Follow-up', 'list', ['N5'])])
        self.assertEqual({by for _id, _text, by in said(after)}, {'agent'})  # no line of the note changed
        new = after['note']['sections'][1]['id']
        self.act(dictation, {'op': 'heading', 'section': new, 'text': 'Polyps'},
                 {'op': 'add', 'section': new, 'text': 'Between.', 'after': 'N2'})
        self.assertEqual(self.sections(dictation)[1], ('Polyps', 'text', ['N2', 'D5', 'N3']))

    def test_lines_under_a_table_get_a_heading_of_their_own(self):
        made = a.note()
        made['sections'][1]['lines'] = [{'text': 'Both were retrieved.', 'from': ['S3']}]
        dictation = self.in_review(made)
        self.act(dictation, {'op': 'part', 'id': 'N4', 'text': 'Retrieval'})
        self.assertEqual(self.sections(dictation), [('Indication', 'text', ['N1']), ('Polyps', 'table', ['N2', 'N3']),
                                                    ('Retrieval', 'text', ['N4']), ('Plan', 'list', ['N5'])])

    def test_refused_where_a_heading_already_stands_or_none_can(self):
        dictation = self.in_review()
        for op, why in (({'op': 'part', 'id': 'N1', 'text': 'Twice'}, 'text'), ({'op': 'part', 'id': 'N2', 'text': 'In a table'}, 'text'),
                        ({'op': 'part', 'id': 'N9', 'text': 'Nowhere'}, 'gone'), ({'op': 'part', 'id': 'T1', 'text': 'A section'}, 'gone')):
            self.assert_refused(self.one(dictation, op), why)
        letter = self.in_review(a.note(sections=[{'title': '', 'as': 'text', 'lines': [{'text': 'One.', 'from': ['S1']},
                                                                                     {'text': 'Two.', 'from': ['S2']}]}]))
        for text in ('', '   ', 'x' * (notes.HEADING_CHARS + 1)):
            self.assert_refused(self.one(letter, {'op': 'part', 'id': 'N2', 'text': text}), 'text')
        for op in ({'op': 'part', 'id': 'N2'}, {'op': 'part', 'text': 'x'}, {'op': 'part', 'id': 'N2', 'text': 'x', 'finding': 'F1'}):
            self.assertEqual(self.one(letter, op).status_code, 400, op)
        self.act(letter, {'op': 'part', 'id': 'N1', 'text': 'All of it'})  # a section without a heading of its own
        self.assertEqual(self.sections(letter), [('All of it', 'text', ['N1', 'N2'])])

    def test_no_more_than_the_document_can_hold(self):
        dictation = self.in_review(a.note(sections=[
            {'title': f'Part {number}', 'as': 'text', 'lines': [{'text': f'{number} a.', 'from': ['S1']}, {'text': f'{number} b.', 'from': ['S1']}]}
            for number in range(1, notes.MAX_SECTIONS)]))
        self.act(dictation, {'op': 'part', 'id': 'N2', 'text': 'The last there is room for'})
        self.assert_refused(self.one(dictation, {'op': 'part', 'id': 'N4', 'text': 'One too many'}), 'text')

    def test_a_finding_stays_open_under_the_heading_its_line_went_to(self):
        """No line changed, so nothing found there is answered; a line that was left out is not put in by its correction any more."""
        missing = {'kind': 'missing', 'line': 'T1', 'said': ['S4'], 'note': 'The third was not written.', 'do': 'add',
                   'section': 'T1', 'after': 'N2', 'fix': 'Two and a half.'}
        wrong = {'kind': 'changed', 'line': 'N3', 'said': ['S3'], 'note': 'It reads otherwise.', 'do': 'replace',
                 'section': '', 'after': '', 'fix': 'The third.'}
        dictation = self.in_review(a.note(sections=[{'title': 'Findings', 'as': 'text', 'lines': [
            {'text': text, 'from': ['S3']} for text in ('One.', 'Two.', 'Three.')]}]), checks=({'findings': []},))
        with a.answering({a.CHECK: [{'findings': [missing, wrong]}]}):
            self.assertEqual(self.post(dictation, 'check-again', {'draft': self.review(dictation)['draft']}).status_code, 200)
            a.loop()
        after = self.act(dictation, {'op': 'part', 'id': 'N2', 'text': 'Polyps'})
        new = after['note']['sections'][1]['id']
        self.assertEqual([(one['answered'], one['earlier'], one['do'], one['section']) for one in after['check']['findings']],
                         [('', True, '', new), ('', False, 'replace', new)])
        self.act(dictation, {'op': 'finding', 'id': 'F1', 'as': 'kept'}, {'op': 'finding', 'id': 'F2', 'as': 'used'})
        self.assertEqual([[line['text'] for line in section['lines']] for section in self.review(dictation)['note']['sections']],
                         [['One.'], ['Two.', 'The third.']])

    def found(self, sections, *findings):
        """A note of ``sections`` in review, in which the check found ``findings``."""
        dictation = self.in_review(a.note(sections=[{'title': title, 'as': 'text', 'lines': [
            {'text': text, 'from': ['S3']} for text in texts]} for title, *texts in sections]))
        with a.answering({a.CHECK: [{'findings': [{'said': ['S4'], 'line': '', 'section': '', 'after': '', 'fix': '', **one}
                                                  for one in findings]}]}):
            self.assertEqual(self.post(dictation, 'check-again', {'draft': self.review(dictation)['draft']}).status_code, 200)
            a.loop()
        return dictation

    def test_a_part_without_a_title_whose_first_line_gets_the_heading_is_that_part(self):
        missing = {'kind': 'missing', 'do': 'add', 'section': 'T1', 'note': 'This is missing.'}
        dictation = self.found([('', 'The cecum was normal.', 'There was a 6 mm polyp.')],
                               {**missing, 'fix': 'At the end.'}, {**missing, 'fix': 'At the beginning.', 'after': 'T1'},
                               {'kind': 'changed', 'line': 'T1', 'note': 'It has no heading.', 'do': 'replace', 'fix': 'Colon'})
        after = self.act(dictation, {'op': 'part', 'id': 'N1', 'text': 'Findings'})
        new, = after['note']['sections']
        self.assertEqual([(one['do'], one['section'], one['line'], one['after']) for one in after['check']['findings']],
                         [('', new['id'], '', ''), ('', new['id'], '', ''), ('replace', new['id'], new['id'], '')])
        after = self.act(dictation, {'op': 'finding', 'id': 'F3', 'as': 'used'})
        self.assertEqual([(section['title'], [line['text'] for line in section['lines']]) for section in after['note']['sections']],
                         [('Colon', ['The cecum was normal.', 'There was a 6 mm polyp.'])])

    def test_a_line_whose_place_the_doctor_took_out_stays_where_it_stands(self):
        """The refutation's own case: used, the correction put a statement of the right knee behind the left one's."""
        for heading in ('Examination', ''):
            with self.subTest(heading=heading):
                dictation = self.found([(heading, 'There is no effusion.', 'Right knee: full range of motion.',
                                         'Left knee: tender at the joint line.')], {
                    'kind': 'misplaced', 'line': 'N1', 'do': 'move', 'section': 'T1', 'after': 'N2', 'note': 'It was said of the right knee.'})
                self.assertEqual(self.review(dictation)['check']['findings'][0]['do'], 'move')
                finding, = self.act(dictation, {'op': 'remove', 'id': 'N2'})['check']['findings']
                self.assertEqual((finding['do'], finding['answered']), ('', ''), 'it stands there already: still asked, nothing to move')
                self.assertEqual(self.one(dictation, {'op': 'finding', 'id': 'F1', 'as': 'used'}).status_code, 409)
                self.act(dictation, {'op': 'finding', 'id': 'F1', 'as': 'kept'})
                self.assertEqual(self.sign(dictation).status_code, 200)
                text = dm.NoteSignature.objects.get(dictation=dictation).text
                self.assertLess(text.index('There is no effusion.'), text.index('Left knee'))

    def test_the_next_check_is_told_of_it(self):
        dictation = self.in_review()
        with a.answering({a.CHECK: [a.NOTHING_WRONG]}) as sender:
            self.act(dictation, {'op': 'add', 'section': 'T3', 'text': 'High fiber diet.'}, {'op': 'part', 'id': 'D2', 'text': 'Advice'})
            self.assertEqual(self.post(dictation, 'check-again', {'draft': self.review(dictation)['draft']}).status_code, 200)
            a.loop()
        self.assertIn('The heading: Advice (put in above: High fiber diet.)', sender.read_by(a.CHECK)[0])


class NothingIsPutInOnceTheDocumentChangedTests(SimpleTestCase):
    """Which line belongs beside which is a reading of the document, and no code does it: a correction that puts a line in is made
    in the very document the check read, or not at all. Over every small document of two parts, every correction that can be made
    in it and every act of the doctor's."""

    SHAPES = (('Findings', 0, 1), ('Findings', 0, 3), ('', 0, 2), ('Sizes', 2, 2), ('Sizes', 2, 0))  # title, rows, lines

    def document(self, shapes) -> dict:
        number = iter(range(1, 99))
        return notes.read_note({'title': 'Report', 'sections': [{
            'title': title, 'columns': ['Site', 'Size'] if rows else [],
            'rows': [{'cells': [f'Site {next(number)}', '6 mm'], 'from': ['S1']} for _ in range(rows)],
            'lines': [{'text': f'Line {next(number)}.', 'from': ['S1']} for _ in range(lines)],
        } for title, rows, lines in shapes]}, ['S1'])['note']

    def corrections(self, note) -> list:
        items = [item['id'] for _section, item in notes.lines(note)]
        parts = [section['id'] for section in note['sections']]
        places = [{'section': section['id'], 'after': after} for section in note['sections']
                  for after in ('', section['id'], *(item['id'] for item in (*section['rows'], *section['lines'])))]
        fixes = ('Put in.', ['Put in', '1 mm'])
        raw = [{'do': 'add', 'line': '', 'fix': fix, **place} for place in places for fix in fixes]
        raw += [{'do': 'move', 'line': line, 'fix': fix, **place} for line in items for place in places for fix in ('', *fixes)]
        raw += [{'do': 'replace', 'line': line, 'fix': fix} for line in (*items, *parts, notes.TITLE) for fix in fixes]
        raw += [{'do': 'remove', 'line': line} for line in items]
        found = [notes.read_findings({'findings': [{'kind': 'changed', 'said': ['S1'], 'note': 'So.', **one}]}, note, ['S1'])[0]
                 for one in raw]
        return [one for one in found if one['do'] and notes.corrected(note, one) is not None]

    def acts(self, note) -> list:
        """Every way the doctor can change ``note``, a line put in or taken out at every place of it among them."""
        return [{'op': 'title', 'text': 'Named anew'},
                *({'op': 'heading', 'section': section['id'], 'text': 'Named anew'} for section in note['sections'] if section['title']),
                *({'op': 'columns', 'section': section['id'], 'cells': ['Place', 'Size']} for section in note['sections'] if section['rows']),
                *({'op': op, 'id': item['id'], **({} if op == 'remove' else {'cells': ['Typed', '1 mm']} if 'cells' in item else {'text': 'Typed.'})}
                  for _section, item in notes.lines(note) for op in ('line', 'remove')),
                *({'op': 'part', 'id': item['id'], 'text': 'Put in above'} for _section, item in notes.lines(note) if 'text' in item),
                *({'op': 'add', 'section': section['id'], 'after': after, **typed} for section in note['sections']
                  for part, typed in (('rows', {'cells': ['Typed', '1 mm']}), ('lines', {'text': 'Typed.'}))
                  if part == 'lines' or section['rows'] for after in (section['id'], *(item['id'] for item in section[part])))]

    def after(self, note, findings, *acts):
        """``note``, in which the check found ``findings``, after ``acts``, a finding's number for the use of its correction; and
        whether each could be made: one that is not offered any more changes nothing."""
        current = compose.Current(draft=None, kind=None, note=note, not_said=[], heard={}, fields={})
        compose.apply(current, {'op': 'check', 'state': 'done', 'decided': [], 'findings': [
            dict(one, id=f'F{number}') for number, one in enumerate(findings, 1)]})
        could = []
        for act in acts:
            try:
                compose.apply(current, {'op': 'finding', 'id': f'F{act}', 'as': 'used'} if isinstance(act, int) else act)
                could.append(True)
            except notes.Refused:
                could.append(False)
        return current, could

    def test_after_any_change_of_the_doctors_none_is_offered(self):
        kinds = Counter()
        for shapes in itertools.product(self.SHAPES, repeat=2):
            note = self.document(shapes)
            for found, act in itertools.product((one for one in self.corrections(note) if one['do'] in ('add', 'move')), self.acts(note)):
                current, could = self.after(note, [found], act, 1)
                one = current.findings[0]
                if could == [False, True]:
                    continue  # the act itself could not be made, so nothing had changed
                self.assertEqual(could, [True, False], (note, found, act))
                gone = act['op'] == 'remove' and act['id'] == found['line']
                self.assertEqual((one['do'], one['fix'], one['after'], one['answered']) if gone else
                                 (one['do'], one['fix'], one['after'], one['answered'], one['earlier']),
                                 (found['do'], found['fix'], found['after'], 'edited') if gone else ('', '', '', '', True), (found, act))
                kinds[act['op']] += 1
        self.assertEqual(set(kinds), {'title', 'heading', 'columns', 'line', 'remove', 'part', 'add'})
        self.assertGreater(min(kinds.values()), 500, kinds)

    def test_what_changes_nothing_takes_nothing_away(self):
        for shapes in itertools.product(self.SHAPES, repeat=2):
            note = self.document(shapes)
            _section, item = notes.lines(note)[0]
            for found in self.corrections(note):
                current, could = self.after(note, [found, dict(found)], {'op': 'field', 'field': 'patient', 'value': 'Morgan Vale'},
                                            {'op': 'line', **{key: item[key] for key in ('id', 'text', 'cells') if key in item}},
                                            {'op': 'finding', 'id': 'F2', 'as': 'kept'}, 1)
                self.assertEqual(could, [True] * 4)
                self.assertEqual(notes.told(current.note), notes.told(notes.corrected(note, found)))

    def test_of_two_corrections_the_second_is_made_only_where_it_puts_nothing_in(self):
        """And two that change words or take lines out make one document in either order."""
        kinds = Counter()
        for shapes in itertools.combinations(self.SHAPES[1:4], 2):
            note = self.document(shapes)
            for first, second in itertools.permutations(self.corrections(note), 2):
                current, could = self.after(note, [first, second], 1, 2)
                if second['do'] in ('add', 'move'):
                    self.assertEqual(could, [True, False], (note, first, second))
                elif first['line'] != second['line']:
                    self.assertEqual(could, [True, True], (note, first, second))
                    if first['do'] not in ('add', 'move'):
                        self.assertEqual(notes.told(current.note), notes.told(self.after(note, [first, second], 2, 1)[0].note))
                kinds[second['do'], could[1]] += 1
        self.assertGreater(min(kinds[one] for one in (('add', False), ('move', False), ('replace', True), ('remove', True))), 1_000, kinds)


class NoLineGoesBehindAnotherThanTheCheckSaidTests(ReviewCase):
    """The refutations' own cases, each signed by following the cards under one of the four rules that worked out a place."""

    RIGHT, LEFT = 'Right knee: full range of motion.', 'Left knee: there is an effusion.'
    GAIT, TENDER = 'The gait is normal.', 'Left knee: tender at the joint line.'

    def test_none_of_them_is_offered(self):
        used = {'op': 'finding', 'id': 'F1', 'as': 'used'}
        moved = {'kind': 'misplaced', 'line': 'N3', 'do': 'move', 'after': 'N1'}
        warmth, aspirated = ({'do': 'add', 'after': after, 'fix': fix} for after, fix in (
            ('N1', 'There is no warmth.'), ('N2', 'It was aspirated today.')))
        away = {'kind': 'misplaced', 'line': 'N2', 'do': 'move', 'after': 'T1'}
        polyps = ('In the cecum there was a 6 mm polyp.', 'In the rectum there was a 4 mm polyp.', 'It was removed with a cold snare.')
        knees = [a.sectioned('Right knee', 'Full range of motion.'), a.sectioned('Left knee', 'It is tender.')]
        table = [{'title': 'Polyps', 'as': 'table', 'columns': ['Site', 'Size'], 'rows': [{'cells': ['Cecum', '6 mm'], 'from': ['S3']}]}]
        for name, sections, findings, acts in (
                ('one place, a move first', (self.RIGHT, self.GAIT, self.LEFT), (moved, warmth), (used,)),
                ('one place, a move second', (self.RIGHT, self.GAIT, self.LEFT), (warmth, moved), (used,)),
                ('its neighbour taken out', (self.RIGHT, self.TENDER, 'There is no effusion.', self.GAIT), (moved,), ({'op': 'remove', 'id': 'N2'},)),
                ('a line that left', (self.RIGHT, self.TENDER, 'There is no limp.'), (
                    {**moved, 'after': 'T1'}, {'do': 'add', 'fix': 'The right hip is tender.'},
                    {'do': 'add', 'after': 'N2', 'fix': 'There is an effusion.'}), (used,)),
                ('moved from what was put in behind it', (self.RIGHT, self.LEFT, self.GAIT), (aspirated, away), (used,)),
                ('put in behind what moved', (self.RIGHT, self.LEFT, self.GAIT), (away, aspirated), (used,)),
                ('a line typed in front of the one that moves', polyps, ({**moved, 'line': 'N2', 'after': ''},), (
                    {'op': 'add', 'section': 'T1', 'after': 'N1', 'text': 'In the sigmoid there were diverticula.'},)),
                ('its neighbour in other words', (self.RIGHT, self.GAIT), (warmth,), (
                    {'op': 'line', 'id': 'N1', 'text': f'{self.RIGHT} {self.TENDER}'},)),
                ('the headings the other way round', knees, ({'do': 'add', 'fix': 'There is an effusion.'},), (
                    {'op': 'heading', 'section': 'T1', 'text': 'Left knee'}, {'op': 'heading', 'section': 'T2', 'text': 'Right knee'})),
                ('a row typed over a line under the table', table, ({'do': 'add', 'fix': 'It was removed with a cold snare.'},), (
                    {'op': 'add', 'section': 'T1', 'cells': ['Rectum', '4 mm']},)),
                ('a heading put in', (self.RIGHT, self.GAIT, self.LEFT), (warmth,), ({'op': 'part', 'id': 'N2', 'text': 'Walking'},))):
            with self.subTest(name):
                sections = [a.sectioned('Examination', *sections)] if isinstance(sections, tuple) else sections
                dictation = self.in_review(a.note(sections=sections))
                with a.answering({a.CHECK: [{'findings': [{'kind': 'missing', 'said': ['S4'], 'line': '', 'section': 'T1', 'after': '',
                                                           'fix': '', 'note': 'So it was said.', **one} for one in findings]}]}):
                    self.assertEqual(self.post(dictation, 'check-again', {'draft': self.review(dictation)['draft']}).status_code, 200)
                    a.loop()
                self.assertEqual([one['do'] for one in self.review(dictation)['check']['findings']], [one['do'] for one in findings])
                shown = self.act(dictation, *acts)
                waiting = [one for one in shown['check']['findings'] if not one['answered']]
                self.assertEqual(len(waiting), len(findings) - (acts == (used,)))
                for one in waiting:
                    self.assertEqual((one['do'], one['earlier'], one['note']), ('', True, 'So it was said.'))
                    self.assert_refused(self.one(dictation, {'op': 'finding', 'id': one['id'], 'as': 'used'}), 'gone')
                self.assertFalse(shown['can_sign'], 'it is still asked')


class ThePagesLimitsTests(SimpleTestCase):
    def test_the_boxes_of_the_page_take_what_the_server_takes(self):
        page = (Path(notes.__file__).parents[1] / 'static' / 'dictation' / 'dictation.js').read_text(encoding='utf-8')
        most = dict(re.findall(r'(\w+): (\d+)', re.search(r'\nconst MOST = \{(.*?)\};\n', page).group(1)))
        self.assertEqual({key: int(value) for key, value in most.items()}, {
            'title': notes.TITLE_CHARS, 'heading': notes.HEADING_CHARS, 'part': notes.HEADING_CHARS,
            'columns': notes.COLUMN_CHARS, 'line': notes.LINE_CHARS, 'cell': notes.CELL_CHARS})
        self.assertIn(f'\nconst MOST_PARTS = {notes.MAX_SECTIONS};\n', page)
