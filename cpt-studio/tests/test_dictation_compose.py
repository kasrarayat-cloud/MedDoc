"""The composition, the review payload and "Write it again" (lane N; DS-24; V1-D-3, V1-D-9, V1-D-19, V1-D-20, V1-D-21).

Each test names the bad shape it fails on: identity or header lines read from the typed form as started after an
[Edit], or from User.display_name; N12's text without the identity lines; a template version released since the draft
used in its place; a payload key lane P draws missing; "Write it again" keeping the old draft or any of its decisions,
queuing a second paid run, or running while a send is in flight or unknown.
"""
import hashlib
import json
import uuid

from django.test import override_settings

from dictation import models as dm
from dictation.note import compose, schema
from dictation.render import note_document, note_text
from studio import models as house_models
from tests import dictation_note_support as ns
from tests import dictation_support as ds

S, src = ns.sentence, ns.src
NoteRouteCase = ns.make_route_case()


class ComposeTests(NoteRouteCase):
    def setUp(self):
        super().setUp()
        self.dictation, self.draft = ns.review_dictation(self.membership, ns.clean_answer(), ns.CLEAN_TEXTS)

    def test_the_composition_lane_r_prints(self):
        """In lane R's contract (DICT-R-1): print_title; lines {key, label, text: the value}; sections of items of
        blocks; and `lines`/`text` laid out by lane R's own function (DICT-R-2, DICT-R-3)."""
        made = compose.compose(self.dictation)
        self.assertEqual(made['print_title'], 'Colonoscopy Report')
        self.assertEqual([(line['key'], line['label'], line['text']) for line in made['identity_lines']],
                         [('patient', 'Patient', 'ZZPATIENTZZ Synthetic'), ('date_of_birth', 'Date of birth', '1 Jan 1970')])
        self.assertEqual([(line['key'], line['text']) for line in made['header_lines']], [
            ('date_of_service', '14 Jan 2027'), ('place_of_service', 'Synthetic Endoscopy Center'),
            ('endoscopist', 'Dr Signer Synthetic'), ('referring_clinician', 'Dr Referring Example')])
        findings = next(section for section in made['sections'] if section['key'] == 'findings')
        self.assertEqual((findings['shape'], findings['items']), ('numbered', [{'item': 'i4', 'blocks': [
            {'kind': 'sentence', 'text': 'In the sigmoid colon a 5 mm polyp was removed with a cold snare.',
             'id': 's4'}]}]))
        self.assertEqual(made['lines'][:5], ['Colonoscopy Report', 'Date of service: 14 Jan 2027',
                                             'Place of service: Synthetic Endoscopy Center',
                                             'Endoscopist: Dr Signer Synthetic',
                                             'Referring clinician: Dr Referring Example'])
        self.assertEqual(made['lines'][5:], [
            '', 'PROCEDURE', 'Colonoscopy with cold snare polypectomy.', '', 'INDICATION', 'Screening, average risk.',
            '', 'SEDATION AND MONITORING', 'Moderate sedation from 9:02 to 9:20.', '', 'FINDINGS',
            '1. In the sigmoid colon a 5 mm polyp was removed with a cold snare.', ''])
        self.assertEqual(made['text'], '\n'.join(['Patient: ZZPATIENTZZ Synthetic', 'Date of birth: 1 Jan 1970']
                                                 + made['lines']))
        self.assertEqual(made['text'], note_text.shown_text(made))  # lane R's own function, its printable rule too
        note_document.parts(made)  # lane R reads the composition whole (it would raise NotPrintable)
        self.assertEqual(made['sha256'], hashlib.sha256(made['text'].encode()).hexdigest())
        self.assertEqual((made['service_date'], made['insurance'], made['open']), ('2027-01-14', 'commercial', 0))
        self.assertNotIn('ZZPATIENTZZ', '\n'.join(made['lines']))  # the identity lines are not the coding text's

    def test_every_edit_of_the_identity_and_header_lines_is_in_the_composition_and_its_sha(self):
        before = compose.compose(self.dictation)
        self.act(self.dictation, {'op': 'field', 'field': 'patient', 'value': 'ZZPATIENTZZ  Edited\r\n'})
        self.act(self.dictation, {'op': 'field', 'field': 'date_of_birth', 'value': '1971-02-03'})
        self.act(self.dictation, {'op': 'field', 'field': 'date_of_service', 'value': '2027-07-14'})
        self.act(self.dictation, {'op': 'field', 'field': 'insurance', 'value': 'medicare'})
        after = compose.compose(dm.Dictation.objects.get(pk=self.dictation.pk))
        self.assertEqual(after['text'].split('\n')[:2], ['Patient: ZZPATIENTZZ Edited', 'Date of birth: 3 Feb 1971'])
        self.assertEqual([line['text'] for line in after['identity_lines']], ['ZZPATIENTZZ Edited', '3 Feb 1971'])
        self.assertEqual(after['lines'][1], 'Date of service: 14 Jul 2027')
        self.assertEqual((after['service_date'], after['insurance']), ('2027-07-14', 'medicare'))
        self.assertNotEqual(after['sha256'], before['sha256'])
        self.assertEqual(dm.Dictation.objects.get(pk=self.dictation.pk).typed, ds.TYPED)  # the form as started stays
        for field, value in (('date_of_birth', '1971-2-3'), ('date_of_birth', '1971-02-30'), ('insurance', 'gold'),
                             ('patient', ''), ('patient', 'ZZ\u202ePATIENT'), ('place_of_service', 'x' * 201)):
            response = self.post(self.dictation, 'note', {'draft': self.draft.pk,
                                                          'op': {'op': 'field', 'field': field, 'value': value}})
            self.assertEqual((response.status_code, self.refusal(response)), (409, 'field'), (field, value))

    def test_the_name_to_print_is_the_print_name_row_never_the_display_name(self):
        self.user.display_name = 'Display Name Synthetic'
        self.user.save(update_fields=['display_name'])
        made = compose.compose(self.dictation)
        self.assertIn('Endoscopist: Dr Signer Synthetic', made['lines'])
        self.assertNotIn('Display Name Synthetic', made['text'])
        ds.print_name(self.membership, 'Dr Changed Synthetic')
        self.assertIn('Endoscopist: Dr Changed Synthetic', compose.compose(self.dictation)['lines'])
        user, membership = ds.reviewer(self.workspace, name_to_print='')
        theirs, _ = ns.review_dictation(membership, ns.clean_answer(), ns.CLEAN_TEXTS)
        evaluation = compose.load(theirs).evaluation
        # lane R requires the endoscopist line: shown empty, a must-act until a name to print is set
        self.assertIn('Endoscopist: ', evaluation.composition['lines'])
        self.assertIn('name_to_print', [item['kind'] for item in evaluation.open])

    def test_a_template_version_released_since_leaves_the_drafts_version_in_force(self):
        released = {**ns.COLONOSCOPY, 'version': 2, 'print_title': 'Colonoscopy Report Version Two'}
        self.lanes.templates[('gi.colonoscopy', 2)] = released
        self.lanes.enabled = [released, ns.EGD]
        made = compose.compose(self.dictation)
        self.assertEqual((made['template']['version'], made['lines'][0]), (1, 'Colonoscopy Report'))

    def test_the_review_payload_lane_p_draws(self):
        payload = self.payload(self.dictation)
        self.assertEqual(set(payload), {
            'schema', 'dictation', 'draft', 'signed', 'readable', 'reason', 'template', 'identity_lines',
            'header_lines', 'lines', 'items', 'sections', 'transcript', 'not_in_note', 'not_in_note_count',
            'used_and_set_aside', 'facts', 'fit', 'open', 'open_count', 'line_check', 'can_sign', 'shown_text',
            'shown_sha256',
            'sign_box'})
        # DICT-R-4: the shown text line by line, every line every key; the page hashes the texts joined by LF. A table's
        # row line carries its `cells` (lane B's B1, BUILD-PLAN 3.7): every line carries the key, [] where it has none
        self.assertEqual('\n'.join(line['text'] for line in payload['lines']), payload['shown_text'])
        self.assertEqual({tuple(sorted(line)) for line in payload['lines']},
                         {('cells', 'field', 'fixed', 'item', 'kind', 'section', 'sentences', 'text', 'value')})
        self.assertEqual(payload['lines'][0], {'kind': 'identity', 'text': 'Patient: ZZPATIENTZZ Synthetic',
                                               'field': 'patient', 'value': 'ZZPATIENTZZ Synthetic', 'section': '',
                                               'item': '', 'sentences': [], 'fixed': '', 'cells': []})
        self.assertEqual({str(line['cells']) for line in payload['lines']}, {'[]'})  # no table in this note
        self.assertEqual(payload['lines'][-2]['sentences'], [
            {'id': 's4', 'text': 'In the sigmoid colon a 5 mm polyp was removed with a cold snare.', 'held_by': []}])
        self.assertEqual(payload['items'], [])  # nothing open in a clean draft
        self.assertEqual(payload['draft'], self.draft.pk)
        self.assertEqual(payload['sign_box'], {'patient': 'ZZPATIENTZZ Synthetic', 'date_of_birth': '1 Jan 1970',
                                               'name_to_print': ns.NAME})
        self.assertEqual(payload['shown_sha256'], compose.compose(self.dictation)['sha256'])
        self.assertTrue(payload['can_sign'])
        self.assertEqual(payload['header_lines'][0], 'Colonoscopy Report')
        self.assertEqual(payload['transcript'][0]['label'], 'S1')
        self.assertEqual(set(payload['transcript'][0]['words'][0]), {'position', 'text', 'printed', 'entry'})

    def test_no_draft_answers_none_and_a_signed_dictation_its_ids_only(self):
        fresh = ds.dictation(self.membership, state=dm.Dictation.TRANSCRIBED)
        self.assertIsNone(compose.review_payload(fresh))
        signed = ds.dictation(self.membership, state=dm.Dictation.SIGNED)
        payload = compose.review_payload(signed)
        self.assertEqual(set(payload), {'schema', 'dictation', 'signed', 'signature'})
        with self.assertRaises(compose.ComposeError):
            compose.compose(fresh)

    def test_an_unreadable_draft_offers_only_try_again_or_discard(self):
        broken = schema.read_answer(json.dumps(ns.clean_answer()))
        broken['sections'][0]['section'] = 'organs'
        dm.NoteDraft.objects.filter(pk=self.draft.pk).update(answer=broken)
        payload = self.payload(self.dictation)
        self.assertEqual((payload['readable'], payload['refusal'], payload['can_sign']),
                         (False, 'The note could not be written from this dictation. Try again, or discard it.', False))
        response = self.post(self.dictation, 'note', {'draft': self.draft.pk, 'op': {'op': 'delete', 'sentence': 's1'}})
        self.assertEqual((response.status_code, self.refusal(response)), (409, 'unreadable'))


class WriteAgainTests(NoteRouteCase):
    def setUp(self):
        super().setUp()
        raw = ns.clean_answer(sections={'procedure': [[S(src('S1'))]], 'indication': [[S(src('S2'))]],
                                        'sedation': [[S(src('S3'))]],
                                        'findings': [[S(src('S4', 'a 5 mm polyp was removed with a cold snare.'))]]},
                              set_aside=[ns.aside('S4', 'In the sigmoid colon', why='other')])
        self.dictation, self.draft = ns.review_dictation(self.membership, raw, ns.CLEAN_TEXTS)

    def test_write_it_again_replaces_the_draft_and_every_decision_with_it(self):
        self.act(self.dictation, {'op': 'decide', 'start': 14, 'end': 18, 'choice': 'leave_out'})
        response = self.post(self.dictation, 'write-again', {'template': 'gi.colonoscopy'})
        self.assertEqual(response.status_code, 200, response.content)
        answer = response.json()
        self.assertEqual(set(answer), {'dictation', 'job', 'state'})
        self.assertEqual(answer['state'], 'writing')
        self.draft.refresh_from_db()
        self.assertIsNotNone(self.draft.replaced_at)
        job = dm.DictationJob.objects.get(pk=answer['job'])
        self.assertEqual((job.kind, job.state, job.params, job.requested_by_id),
                         ('write_note', 'queued', {'template_id': 'gi.colonoscopy', 'template_version': 1},
                          self.user.pk))
        dictation = dm.Dictation.objects.get(pk=self.dictation.pk)
        self.assertEqual((dictation.state, dictation.template_id), (dm.Dictation.WRITING, 'gi.colonoscopy'))
        self.assertIsNone(compose.live_draft(dictation))
        event = house_models.AuditEvent.objects.get(event='dictation.write_again')
        self.assertEqual(event.data['same_template'], True)
        # lane T's stage stores the new answer (here by hand): the list starts undecided
        new = schema.read_answer(json.dumps(ns.clean_answer(
            sections={'procedure': [[S(src('S1'))]], 'indication': [[S(src('S2'))]], 'sedation': [[S(src('S3'))]],
                      'findings': [[S(src('S4', 'a 5 mm polyp was removed with a cold snare.'))]]},
            set_aside=[ns.aside('S4', 'In the sigmoid colon', why='other')])), template=ns.COLONOSCOPY)
        dm.NoteDraft.objects.create(dictation=dictation, run=self.draft.run, transcript=self.draft.transcript,
                                    template_id='gi.colonoscopy', template_version=1,
                                    template_sha256=ns.COLONOSCOPY['sha256'], answer=new,
                                    answer_sha256=schema.answer_sha256(new))
        dm.Dictation.objects.filter(pk=dictation.pk).update(state=dm.Dictation.REVIEW)
        payload = self.payload(dictation)
        self.assertEqual([(entry['id'], entry['decided']) for entry in payload['not_in_note']], [('14:18', False)])
        self.assertFalse(payload['can_sign'])

    def test_write_it_again_as_the_other_template(self):
        response = self.post(self.dictation, 'write-again', {'template': 'gi.egd'})
        self.assertEqual(response.status_code, 200, response.content)
        dictation = dm.Dictation.objects.get(pk=self.dictation.pk)
        self.assertEqual((dictation.template_id, dictation.template_version, dictation.template_sha256),
                         ('gi.egd', 1, ns.EGD['sha256']))
        self.assertEqual(dm.DictationJob.objects.get().params, {'template_id': 'gi.egd', 'template_version': 1})

    def test_never_a_second_paid_run_and_never_past_an_unknown_one(self):
        self.assertEqual(self.post(self.dictation, 'write-again', {'template': 'gi.colonoscopy'}).status_code, 200)
        dm.Dictation.objects.filter(pk=self.dictation.pk).update(state=dm.Dictation.REVIEW)
        response = self.post(self.dictation, 'write-again', {'template': 'gi.colonoscopy'})
        self.assertEqual((response.status_code, self.refusal(response)), (409, 'writing'))
        self.assertEqual(dm.DictationJob.objects.count(), 1)
        dm.DictationJob.objects.update(state=dm.DictationJob.FAILED)
        dm.DictationRun.objects.create(dictation=self.dictation, purpose=dm.DictationRun.WRITE_NOTE,
                                       account=dm.DictationRun.ANTHROPIC, state=dm.DictationRun.UNKNOWN, sent=True,
                                       request_sha256=ds.sha(uuid.uuid4().hex))
        response = self.post(self.dictation, 'write-again', {'template': 'gi.colonoscopy'})
        self.assertEqual((response.status_code, self.refusal(response)), (409, 'unknown_run'))
        self.assertEqual(dm.DictationJob.objects.count(), 1)

    def test_a_template_not_enabled_and_a_dictation_with_no_confirmed_words_are_refused(self):
        response = self.post(self.dictation, 'write-again', {'template': 'gi.flexsig'})
        self.assertEqual((response.status_code, self.refusal(response)), (409, 'template'))
        fresh = ds.dictation(self.membership, state=dm.Dictation.FAILED)
        response = self.post(fresh, 'write-again', {'template': 'gi.colonoscopy'})
        self.assertEqual((response.status_code, self.refusal(response)), (409, 'transcript'))
        self.assertEqual(dm.DictationJob.objects.count(), 0)

    def test_try_again_after_a_failed_note(self):
        dm.Dictation.objects.filter(pk=self.dictation.pk).update(state=dm.Dictation.FAILED, failure_kind='refusal')
        response = self.post(self.dictation, 'write-again', {'template': 'gi.colonoscopy'})
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(dm.Dictation.objects.get(pk=self.dictation.pk).failure_kind, '')

    @override_settings(DICTATION='off')
    def test_switched_off_every_note_route_answers_as_an_unknown_path(self):
        for route, body in (('note', {'draft': self.draft.pk, 'op': {'op': 'delete', 'sentence': 's1'}}),
                            ('write-again', {'template': 'gi.colonoscopy'}), ('sign', {'sha256': '0' * 64})):
            response = self.post(self.dictation, route, body)
            self.assertEqual(response.status_code, 404, route)
            self.assertNotIn(b'"error"', response.content)  # Django's own 404, not the API's JSON one
