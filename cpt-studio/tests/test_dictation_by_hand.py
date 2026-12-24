"""The doctor writes the document themself (dictation.views_note.by_hand, dictation.agents.note.own_words) and puts headings
in above its lines (the act `part`): through the real routes, to the signed files and the hand-off into coding. Nothing is
sent for any of it. Synthetic data only."""
from __future__ import annotations

import hashlib
import json

from django.utils import timezone

from dictation import audio_store, library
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

    def test_a_finding_stays_open_and_its_correction_goes_where_its_line_went(self):
        """No line changed, so nothing found there is answered; a missing line still goes in after the line it was found after."""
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
                         [('', False, 'add', new), ('', False, 'replace', new)])
        self.act(dictation, {'op': 'finding', 'id': 'F1', 'as': 'used'}, {'op': 'finding', 'id': 'F2', 'as': 'used'})
        self.assertEqual([[line['text'] for line in section['lines']] for section in self.review(dictation)['note']['sections']],
                         [['One.'], ['Two.', 'Two and a half.', 'The third.']])

    def test_the_next_check_is_told_of_it(self):
        dictation = self.in_review()
        with a.answering({a.CHECK: [a.NOTHING_WRONG]}) as sender:
            self.act(dictation, {'op': 'add', 'section': 'T3', 'text': 'High fiber diet.'}, {'op': 'part', 'id': 'D2', 'text': 'Advice'})
            self.assertEqual(self.post(dictation, 'check-again', {'draft': self.review(dictation)['draft']}).status_code, 200)
            a.loop()
        self.assertIn('The heading: Advice (put in above: High fiber diet.)', sender.read_by(a.CHECK)[0])
