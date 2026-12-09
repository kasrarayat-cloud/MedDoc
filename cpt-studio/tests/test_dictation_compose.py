"""The composition, the review payload and "Write it again" (lane N; DS-24; V1-D-3, V1-D-9, V1-D-19, V1-D-20, V1-D-21).

Each test names the bad shape it fails on: identity or header lines read from the typed form as started after an
[Edit], or from User.display_name; N12's text without the identity lines; a template version released since the draft
used in its place; a payload key lane P draws missing; "Write it again" keeping the old draft or any of its decisions,
queuing a second paid run, or running while a send is in flight or unknown. Lane B's B2, step A5 (NoteTypeTests): the
review's note_type and the Sign box's note type for an Auto note, the write again's audit of a Change of Auto's pick,
and a review chosen by hand unchanged but those two keys.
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
                                                          'revision': self.revision(self.dictation),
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
            'schema', 'dictation', 'draft', 'revision', 'signed', 'readable', 'reason', 'template', 'identity_lines',
            'header_lines', 'lines', 'items', 'sections', 'transcript', 'not_in_note', 'not_in_note_count',
            'used_and_set_aside', 'facts', 'fit', 'open', 'open_count', 'line_check', 'can_sign', 'shown_text',
            'shown_sha256',
            'sign_box', 'note_type'})  # note_type: lane B's B2 (BUILD-PLAN 4.4)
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
                                               'name_to_print': ns.NAME, 'note_type': '', 'printed_as': ''})  # B2: by hand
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
        response = self.post(self.dictation, 'note', {'draft': self.draft.pk, 'revision': payload['revision'],
                                                      'op': {'op': 'delete', 'sentence': 's1'}})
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


# --- lane B's B2, step A5: the note type on the review and in the Sign box (the lead's D777; BUILD-PLAN 2.2, 4.4) ----

# The sha256 of a review payload chosen by hand less its ids and B2's two keys (review_rest_sha256), computed on
# 43ed061f9 (A4, before A5) - the payload every dictation started by hand drew before Auto - for ns.clean_answer() and
# for WriteAgainTests' draft with one entry set aside
BY_HAND_CLEAN_SHA256 = '778aa47090d3b8a0b9eb2d7bb9be19737baa5b2821c0175caa19b425ee074903'
BY_HAND_ASIDE_SHA256 = '7647e713214882129f4ce1b66a94943f79644a8e6a7aae44f9a1157d32a7316f'


def review_rest_sha256(payload) -> str:
    """The sha256 of a review payload's canonical JSON less its ids (dictation, draft, and since the lead's D800 (2) the
    revision of the draft's log) and lane B's B2 keys (note_type, and the Sign box's note_type and printed_as): what a
    dictation chosen by hand draws, which B2 leaves exactly as it was - and less the lead's D805 key of each list entry,
    `within` (the table row it sits inside), only where it is '' as in every note without a table: a value there moves
    the digest."""
    rest = {key: value for key, value in payload.items() if key not in ('dictation', 'draft', 'revision', 'note_type')}
    if isinstance(rest.get('sign_box'), dict):
        rest['sign_box'] = {key: value for key, value in rest['sign_box'].items()
                            if key not in ('note_type', 'printed_as')}
    for listed in ('not_in_note', 'used_and_set_aside'):
        if isinstance(rest.get(listed), list):
            rest[listed] = [{key: value for key, value in entry.items() if (key, value) != ('within', '')}
                            if isinstance(entry, dict) else entry for entry in rest[listed]]
    return hashlib.sha256(json.dumps(rest, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
                          .encode('utf-8')).hexdigest()


class NoteTypeTests(NoteRouteCase):
    """Lane B's B2, step A5 (BUILD-PLAN 2.2, 4.4, 4.5). The review payload names the note type it is written in and how it
    was chosen - note_type {print_title, choose_mode, chosen_by} - chosen_by `auto` only while the type is the one Auto's
    two reads agreed on (dictation.note.pick's PICKED record) and nobody has written the note in another type since, else
    `doctor`; the Sign box names the type of an Auto note (its printed title; '' for a note whose type he chose), so
    nothing is signed before he has seen it; the write again's audit row of an Auto dictation says whether the type
    it replaces was Auto's pick (auto), so a Change of a pick is counted apart; a review chosen by hand is what it was but
    those two keys, and its audit rows too. Each test names the bad shape it fails on: a type he chose read as Auto's; a
    pick still named Auto's after his Change; a Sign box that does not name an Auto note's type, or names one he chose;
    a review or audit row of a dictation chosen by hand changed. Fails first on 43ed061f9 (A4): no note_type."""

    def auto(self, *, outcome='picked', template=ns.COLONOSCOPY, writes=None, raw=None):
        """An Auto dictation in review in ``template``: its read's record ends ``outcome`` (picked: the two reads agreed
        on it; choosing: he chose it at "Choose the note type"), each write_note job of it names ``writes`` (template
        ids; its own by default), settled."""
        from dictation.note import pick
        dictation, draft = ns.review_dictation(self.membership, raw or ns.clean_answer(), ns.CLEAN_TEXTS,
                                               template=template)
        dm.Dictation.objects.filter(pk=dictation.pk).update(choose_mode=dm.Dictation.AUTO)
        named = template['id'] if outcome == pick.PICKED else ''
        dm.DictationJob.objects.create(
            dictation=dictation, kind=dm.DictationJob.PICK_TYPE, state=dm.DictationJob.SUCCEEDED, requested_by=self.user,
            params={pick.READ: 2, pick.NAMED: template['id']} if named else {},
            result={pick.READ: 2 if named else 1, pick.RUN: '', pick.FIRST: named, pick.SECOND: '',
                    pick.QUOTE_FOUND: bool(named), pick.OUTCOME: outcome, pick.KIND: '' if named else pick.NONE,
                    pick.OFFERED: []})
        for template_id in (writes if writes is not None else [template['id']]):
            dm.DictationJob.objects.create(dictation=dictation, kind=dm.DictationJob.WRITE_NOTE,
                                           state=dm.DictationJob.SUCCEEDED, requested_by=self.user,
                                           params={'template_id': template_id, 'template_version': 1})
        return dm.Dictation.objects.get(pk=dictation.pk), draft

    def rewritten(self, dictation, template):
        """The note written again in ``template`` as lane T's stage stores it (here by hand), the dictation in review."""
        old = dm.NoteDraft.objects.filter(dictation=dictation).order_by('-id').first()
        new = ns.stored(ns.clean_answer(), template)
        dm.NoteDraft.objects.create(dictation=dictation, run=old.run, transcript=old.transcript,
                                    template_id=template['id'], template_version=1, template_sha256=template['sha256'],
                                    answer=new, answer_sha256=schema.answer_sha256(new))
        dm.DictationJob.objects.filter(dictation=dictation, state=dm.DictationJob.QUEUED).update(
            state=dm.DictationJob.SUCCEEDED)
        dm.Dictation.objects.filter(pk=dictation.pk).update(state=dm.Dictation.REVIEW)
        return dm.Dictation.objects.get(pk=dictation.pk)

    def test_a_note_in_the_type_autos_reads_agreed_on_names_it_and_its_sign_box_names_it(self):
        dictation, _draft = self.auto()
        payload = self.payload(dictation)
        self.assertEqual(payload['note_type'], {'title': 'Colonoscopy', 'print_title': 'Colonoscopy Report',
                                                'choose_mode': 'auto', 'chosen_by': 'auto'})
        # B2's repair, WT-2 (D795): the Sign box names the type by the picker title he knows, then the printed title
        self.assertEqual(payload['sign_box'], {'patient': 'ZZPATIENTZZ Synthetic', 'date_of_birth': '1 Jan 1970',
                                               'name_to_print': ns.NAME, 'note_type': 'Colonoscopy',
                                               'printed_as': 'Colonoscopy Report'})
        # a write job that names no type writes in the dictation's own (dictation.note.stage): no Change
        unnamed, _draft = self.auto()
        dm.DictationJob.objects.create(dictation=unnamed, kind=dm.DictationJob.WRITE_NOTE,
                                       state=dm.DictationJob.SUCCEEDED, requested_by=self.user, params={})
        self.assertEqual(self.payload(unnamed)['note_type']['chosen_by'], 'auto')
        egd, _draft = self.auto(template=ns.EGD)
        egd_review = self.payload(egd)
        self.assertEqual((egd_review['note_type']['title'], egd_review['note_type']['print_title'],
                          egd_review['sign_box']['note_type'], egd_review['sign_box']['printed_as']),
                         ('Upper endoscopy', 'Upper Endoscopy (EGD) Report', 'Upper endoscopy',
                          'Upper Endoscopy (EGD) Report'))
        # nothing prints that Auto chose it (BUILD-PLAN 2.2): the shown text is the note chosen by hand's
        by_hand, _draft = ns.review_dictation(self.membership, ns.clean_answer(), ns.CLEAN_TEXTS)
        self.assertEqual((payload['shown_text'], payload['shown_sha256']),
                         (self.payload(by_hand)['shown_text'], self.payload(by_hand)['shown_sha256']))

    def test_a_type_he_chose_is_his_whether_auto_asked_him_or_he_chose_it_at_the_start(self):
        chosen, _draft = self.auto(outcome='choosing')
        payload = self.payload(chosen)
        self.assertEqual((payload['note_type'], payload['sign_box']['note_type']),
                         ({'title': 'Colonoscopy', 'print_title': 'Colonoscopy Report', 'choose_mode': 'auto',
                           'chosen_by': 'doctor'}, ''))
        self.assertEqual(payload['sign_box']['printed_as'], '')
        # read 1 named this type, read 2 another: he chose it himself among the two - his, not Auto's
        from dictation.note import pick
        disagreed, _draft = self.auto(outcome='choosing')
        dm.DictationJob.objects.filter(dictation=disagreed, kind=dm.DictationJob.PICK_TYPE).update(
            result={pick.READ: 2, pick.RUN: '', pick.FIRST: ns.EGD['id'], pick.SECOND: '', pick.QUOTE_FOUND: True,
                    pick.OUTCOME: pick.CHOOSING, pick.KIND: pick.DISAGREE,
                    pick.OFFERED: [ns.COLONOSCOPY['id'], ns.EGD['id']]})
        dm.DictationJob.objects.create(
            dictation=disagreed, kind=dm.DictationJob.PICK_TYPE, state=dm.DictationJob.SUCCEEDED, requested_by=self.user,
            params={}, result={pick.READ: 1, pick.RUN: '', pick.FIRST: ns.COLONOSCOPY['id'], pick.SECOND: '',
                               pick.QUOTE_FOUND: True, pick.OUTCOME: pick.READ_AGAIN, pick.KIND: '', pick.OFFERED: []})
        payload = self.payload(disagreed)
        self.assertEqual((payload['note_type']['chosen_by'], payload['sign_box']['note_type']), ('doctor', ''))
        # a record naming another type than the one written is no pick of it
        other, _draft = self.auto(template=ns.EGD, writes=[ns.EGD['id']])
        from dictation.note import pick
        job = dm.DictationJob.objects.get(dictation=other, kind=dm.DictationJob.PICK_TYPE)
        dm.DictationJob.objects.filter(pk=job.pk).update(result={**job.result, pick.FIRST: ns.COLONOSCOPY['id']})
        self.assertEqual(self.payload(other)['note_type']['chosen_by'], 'doctor')
        by_hand, _draft = ns.review_dictation(self.membership, ns.clean_answer(), ns.CLEAN_TEXTS)
        payload = self.payload(by_hand)
        self.assertEqual((payload['note_type'], payload['sign_box']['note_type']),
                         ({'title': 'Colonoscopy', 'print_title': 'Colonoscopy Report', 'choose_mode': 'doctor',
                           'chosen_by': 'doctor'}, ''))
        # a dictation started by hand is his whatever record it holds (never made so: a read of its type)
        held, _draft = self.auto()
        dm.Dictation.objects.filter(pk=held.pk).update(choose_mode=dm.Dictation.DOCTOR)
        payload = self.payload(held)
        self.assertEqual((payload['note_type']['chosen_by'], payload['sign_box']['note_type']), ('doctor', ''))

    def test_his_change_to_another_type_makes_it_his_and_writing_it_again_in_its_own_type_does_not(self):
        changed, _draft = self.auto()
        response = self.post(changed, 'write-again', {'template': ns.EGD['id']})
        self.assertEqual(response.status_code, 200, response.content)
        event = house_models.AuditEvent.objects.get(event='dictation.write_again', data__dictation=str(changed.pk))
        self.assertEqual((event.data['same_template'], event.data['auto']), (False, True), "a Change of Auto's pick")
        changed = self.rewritten(changed, ns.EGD)
        payload = self.payload(changed)
        self.assertEqual((payload['note_type'], payload['sign_box']['note_type']),
                         ({'title': 'Upper endoscopy', 'print_title': 'Upper Endoscopy (EGD) Report',
                           'choose_mode': 'auto', 'chosen_by': 'doctor'}, ''))
        # and back to the type Auto picked: his now, for he chose it
        self.assertEqual(self.post(changed, 'write-again', {'template': ns.COLONOSCOPY['id']}).status_code, 200)
        back = house_models.AuditEvent.objects.get(event='dictation.write_again', data__dictation=str(changed.pk),
                                                   data__template=ns.COLONOSCOPY['id'])
        self.assertEqual((back.data['same_template'], back.data['auto']), (False, False))
        self.assertEqual(self.payload(self.rewritten(changed, ns.COLONOSCOPY))['note_type']['chosen_by'], 'doctor')
        # written again in its own type (Try again, Write it again): still the type Auto chose
        again, _draft = self.auto()
        self.assertEqual(self.post(again, 'write-again', {'template': ns.COLONOSCOPY['id']}).status_code, 200)
        event = house_models.AuditEvent.objects.get(event='dictation.write_again', data__dictation=str(again.pk))
        self.assertEqual((event.data['same_template'], event.data['auto']), (True, True))
        payload = self.payload(self.rewritten(again, ns.COLONOSCOPY))
        self.assertEqual((payload['note_type']['chosen_by'], payload['sign_box']['note_type'],
                          payload['sign_box']['printed_as']), ('auto', 'Colonoscopy', 'Colonoscopy Report'))

    def test_the_write_again_audit_of_a_dictation_chosen_by_hand_is_as_it_was_and_a_choice_of_his_is_not_autos(self):
        by_hand, _draft = ns.review_dictation(self.membership, ns.clean_answer(), ns.CLEAN_TEXTS)
        self.assertEqual(self.post(by_hand, 'write-again', {'template': ns.EGD['id']}).status_code, 200)
        event = house_models.AuditEvent.objects.get(event='dictation.write_again', data__dictation=str(by_hand.pk))
        self.assertEqual(set(event.data), {'dictation', 'job', 'template', 'version', 'same_template', 'drafts_replaced'})
        chosen, _draft = self.auto(outcome='choosing')
        self.assertEqual(self.post(chosen, 'write-again', {'template': ns.EGD['id']}).status_code, 200)
        event = house_models.AuditEvent.objects.get(event='dictation.write_again', data__dictation=str(chosen.pk))
        self.assertEqual((event.data['same_template'], event.data['auto']), (False, False))

    def test_a_review_chosen_by_hand_is_what_it_was_but_its_two_keys(self):
        clean, _draft = ns.review_dictation(self.membership, ns.clean_answer(), ns.CLEAN_TEXTS)
        aside = ns.clean_answer(sections={'procedure': [[S(src('S1'))]], 'indication': [[S(src('S2'))]],
                                          'sedation': [[S(src('S3'))]],
                                          'findings': [[S(src('S4', 'a 5 mm polyp was removed with a cold snare.'))]]},
                                set_aside=[ns.aside('S4', 'In the sigmoid colon', why='other')])
        held, _draft = ns.review_dictation(self.membership, aside, ns.CLEAN_TEXTS)
        for name, dictation, pinned in (('clean', clean, BY_HAND_CLEAN_SHA256), ('an entry set aside', held,
                                                                                  BY_HAND_ASIDE_SHA256)):
            with self.subTest(review=name):
                payload = self.payload(dictation)
                self.assertEqual(review_rest_sha256(payload), pinned, 'the review drawn by hand before Auto')
                self.assertEqual(payload['note_type'], {'title': 'Colonoscopy', 'print_title': 'Colonoscopy Report',
                                                        'choose_mode': 'doctor', 'chosen_by': 'doctor'})
                self.assertEqual((payload['sign_box']['note_type'], payload['sign_box']['printed_as']), ('', ''))
        # an unreadable draft's review and a signed note's are as they were: no key of B2's (an unreadable draft's names
        # its draft's revision beside its draft since the lead's D800 (2): the contract's review_unreadable)
        broken = schema.read_answer(json.dumps(ns.clean_answer()))
        broken['sections'][0]['section'] = 'organs'
        dm.NoteDraft.objects.filter(dictation=clean).update(answer=broken)
        self.assertEqual(set(self.payload(clean)), {'schema', 'dictation', 'draft', 'revision', 'signed', 'readable',
                                                    'reason', 'refusal', 'open_count', 'can_sign'})
        signed = ds.dictation(self.membership, state=dm.Dictation.SIGNED)
        self.assertEqual(set(compose.review_payload(signed)), {'schema', 'dictation', 'signed', 'signature'})


class ATypeIsNamedOnceWhenItsTitlesAgreeTests(NoteRouteCase):
    """B2's repair, WT-2 (the lead's D795): the Sign box says the printed title after the picker title only when they
    differ - a template whose printed title is its picker title is named once (printed_as ''), and one with no picker
    title is named by its printed title. Pure: the review lane N's checks give for an Auto pick."""

    def review_of(self, **titles):
        import copy
        template = {**copy.deepcopy(ns.COLONOSCOPY), **titles}
        return ns.Session(ns.clean_answer(), ns.CLEAN_TEXTS, template=template).evaluation().review(
            choose_mode='auto', chosen_by='auto')

    def test_the_printed_title_is_said_only_when_it_differs(self):
        differs = self.review_of()
        self.assertEqual((differs['sign_box']['note_type'], differs['sign_box']['printed_as']),
                         ('Colonoscopy', 'Colonoscopy Report'))
        same = self.review_of(title='Colonoscopy Report')
        self.assertEqual((same['note_type']['title'], same['sign_box']['note_type'], same['sign_box']['printed_as']),
                         ('Colonoscopy Report', 'Colonoscopy Report', ''))
        untitled = self.review_of(title='')
        self.assertEqual((untitled['note_type']['title'], untitled['sign_box']['note_type'],
                          untitled['sign_box']['printed_as']), ('Colonoscopy Report', 'Colonoscopy Report', ''))
