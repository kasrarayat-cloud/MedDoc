"""Signing, through POST /api/dictations/<id>/sign behind the gate (lane N; DS-24, N12, N13, N16; V1-D-3, V1-D-19,
V1-D-20, V1-D-21, V1-D-26). Lane R's renderers and hand-off and lane F's note-file store are faked until they merge
(tests.dictation_note_support.FakeLanes): the hand-off is a real intake.create_encounter inside the real transaction.

Each test names the bad shape it fails on: a signature written while anything is open (one refusal per kind, each
sending the sha256 the page would send); the page's text trusted, or N12 composed without the identity lines; a sha256
that predates a change made in another tab; the name to print unset, the username or blank; the print zone patched
away; a failure in a rendering or the hand-off leaving a signature, a file, a link or an encounter behind; two
signatures for one dictation; CRLF or NFD typed in a box changing the signed bytes; the coding text holding an identity
line; a finding's answers moving to another item; a typed finding answer placed outside its item. And on a note
holding tables (lane B's B1, BUILD-PLAN 3.6, T7; RowSignTests): a Sign before its rows are checked, or while a row the
check doubted or could not judge is unanswered (DS-D-38); a row signed other than as he kept it, deleted it or had his
edit of it checked again. And Auto mode (lane B's B2, step A5; AutoSignTests): a note in the type Auto's reads agreed
on signs exactly the text the same note chosen by hand signs - nothing prints that Auto chose it - its Sign box
naming the type.
"""
import hashlib
import json
import tempfile
from unittest import mock

from django.test import override_settings

from dictation import handoff, printzone
from dictation import models as dm
from dictation.note import compose
from dictation.render import note_document, note_docx, note_pdf, note_text
from studio import models as house_models
from tests import dictation_line_check as lc
from tests import dictation_note_support as ns
from tests import dictation_support as ds
from tests import dictation_table_support as tables
from tests.dictation_table_support import AutomaticRowCheck  # D833 (B): (A) is tested with its gate on

S, src = ns.sentence, ns.src
NoteRouteCase = ns.make_route_case()
FACTS = [ns.fact('indication_type', 'dictated', src('S2', 'Screening,')),
         ns.fact('sedation_time', 'dictated', src('S3', 'from 9:02 to 9:20.')),
         ns.fact('lesion_site', 'dictated', src('S4', 'In the sigmoid colon'), item=1),
         ns.fact('lesion_action', 'dictated', src('S4', 'removed with a cold snare.'), item=1)]


def sections(findings=None, **others):
    made = {'procedure': [[S(src('S1'))]], 'indication': [[S(src('S2'))]], 'sedation': [[S(src('S3'))]],
            'findings': findings if findings is not None else [[S(src('S4'))]]}
    made.update(others)
    return {key: value for key, value in made.items() if value is not None}


class SignCase(NoteRouteCase):
    def draft(self, raw=None, texts=None):
        self.dictation, self.draft_row = ns.review_dictation(self.membership, raw or ns.clean_answer(),
                                                             texts or ns.CLEAN_TEXTS)
        return self.dictation

    def shown(self, dictation=None):
        return self.payload(dictation or self.dictation)['shown_sha256']

    def sign(self, dictation=None, sha=None):
        dictation = dictation or self.dictation
        return self.post(dictation, 'sign', {'shown_sha256': sha if sha is not None else self.shown(dictation)})

    def assertNothingSigned(self, dictation=None):
        dictation = dictation or self.dictation
        self.assertEqual(dm.NoteSignature.objects.filter(dictation=dictation).count(), 0)
        self.assertEqual(dm.NoteFile.objects.count(), 0)
        self.assertEqual(dm.DictationLink.objects.count(), 0)
        self.assertEqual(house_models.Encounter.objects.filter(workspace=self.workspace).count(), 0)
        self.assertEqual(dm.Dictation.objects.get(pk=dictation.pk).state, dm.Dictation.REVIEW)
        self.assertEqual(self.lanes.files, [])
        self.assertFalse(house_models.AuditEvent.objects.filter(event__in=('dictation.signed',
                                                                           'dictation.handed_off')).exists())

    def assertRefused(self, response, refusal, status=409):
        self.assertEqual(response.status_code, status, response.content)
        self.assertEqual(self.refusal(response), refusal, response.content)
        self.assertNothingSigned()


class SignTests(SignCase):
    def test_sign_writes_the_signature_the_files_and_the_link_and_hands_off_the_signed_text(self):
        self.draft()
        payload = self.payload(self.dictation)
        self.assertTrue(payload['can_sign'])
        response = self.sign(sha=payload['shown_sha256'])
        self.assertEqual(response.status_code, 200, response.content)
        answer = response.json()
        self.assertEqual(set(answer), {'dictation', 'signature', 'state', 'text_sha256', 'files'})
        signature = dm.NoteSignature.objects.get(dictation=self.dictation)
        self.assertEqual((answer['signature'], answer['state']), (str(signature.pk), 'signed'))
        self.assertEqual(signature.print_name, dm.PrintName.objects.filter(membership=self.membership).latest('id'))
        self.assertEqual((signature.shown_sha256, signature.signed_by_id), (payload['shown_sha256'], self.user.pk))
        lines = payload['shown_text'].split('\n')[2:]  # less the two identity lines
        self.assertEqual(signature.text.split('\n')[:-1], lines)
        self.assertTrue(signature.text.split('\n')[-1].startswith('Electronically signed by Dr Signer Synthetic on '))
        self.assertRegex(signature.text.split('\n')[-1], r' (PST|PDT)$')
        self.assertEqual(signature.text_sha256, hashlib.sha256(signature.text.encode()).hexdigest())
        self.assertNotIn('ZZPATIENTZZ', signature.text)
        files = {each.fmt: each for each in dm.NoteFile.objects.filter(signature=signature)}
        self.assertEqual(sorted(files), ['docx', 'pdf'])
        self.assertEqual(sorted(each.stored_name for each in files.values()), self.lanes.files)
        # lane R's reference (SPEC 3.8's "DS-7Q2K9": five Crockford characters), the one both files print
        self.assertEqual(files['pdf'].download_name, f'QuillMD-note-{note_document.reference(signature.pk)}-v1.pdf')
        self.assertEqual((files['pdf'].renderer_version, files['docx'].renderer_version),
                         (note_pdf.VERSION, note_docx.VERSION))
        link = dm.DictationLink.objects.get(dictation=self.dictation)
        self.assertEqual((link.revision.pasted_text, link.text_sha256), (signature.text, signature.text_sha256))
        encounter = link.revision.encounter
        self.assertEqual((encounter.client_key, encounter.title), (signature.pk, 'Dictated note'))
        self.assertEqual(encounter.user_values, {'service_date': '2027-01-14', 'insurance': 'commercial'})
        dictation = dm.Dictation.objects.get(pk=self.dictation.pk)
        self.assertEqual((dictation.state, dictation.signed_at), (dm.Dictation.SIGNED, signature.signed_at))
        for event in house_models.AuditEvent.objects.filter(event__in=('dictation.signed', 'dictation.handed_off')):
            text = json.dumps(event.data)
            self.assertNotIn('ZZPATIENTZZ', text)
            self.assertNotIn(ns.NAME, text)
            self.assertNotIn('polyp', text)
        self.assertEqual(house_models.AuditEvent.objects.get(event='dictation.handed_off').encounter, encounter)

    def test_a_second_sign_answers_the_first_signature(self):
        self.draft()
        sha = self.shown()
        first = self.sign(sha=sha).json()
        second = self.post(self.dictation, 'sign', {'shown_sha256': sha})
        self.assertEqual(second.status_code, 200)
        self.assertEqual(second.json(), first)
        self.assertEqual((dm.NoteSignature.objects.count(), dm.NoteFile.objects.count(),
                          house_models.Encounter.objects.filter(workspace=self.workspace).count()), (1, 2, 1))

    def test_the_sign_request_carries_the_sha256_only(self):
        """DICT-R-5: {shown_sha256} and nothing else - the old name lane N once read included."""
        self.draft()
        payload = self.payload(self.dictation)
        for body in ({'shown_sha256': payload['shown_sha256'], 'text': payload['shown_text']}, {'text': 'x'},
                     {'shown_sha256': payload['shown_sha256'].upper()}, {'shown_sha256': 'f' * 63},
                     {'sha256': payload['shown_sha256']},
                     {'sha256': payload['shown_sha256'], 'shown_sha256': payload['shown_sha256']}):
            response = self.post(self.dictation, 'sign', body)
            self.assertEqual(response.status_code, 400, body)
        self.assertNothingSigned()

    def test_a_template_version_released_since_leaves_the_drafts_version_in_force(self):
        self.draft()
        released = {**ns.COLONOSCOPY, 'version': 2, 'print_title': 'Colonoscopy Report Version Two'}
        self.lanes.templates[('gi.colonoscopy', 2)] = released
        self.lanes.enabled = [released, ns.EGD]
        response = self.sign()
        self.assertEqual(response.status_code, 200, response.content)
        self.assertTrue(dm.NoteSignature.objects.get().text.startswith('Colonoscopy Report\n'))

    def test_crlf_or_nfd_typed_in_a_box_never_changes_the_signed_bytes(self):
        raw = ns.clean_answer(facts=[ns.fact('indication_type', 'not_dictated')] + FACTS[1:])
        self.draft(raw)
        self.act(self.dictation, {'op': 'fact', 'fact': 'indication_type', 'item': '', 'answer': 'typed',
                                  'text': 'Screening\r\ncolonoscopy for the cafe\u0301   owner.'})
        payload = self.payload(self.dictation)
        self.assertIn('Screening colonoscopy for the caf\u00e9 owner.', payload['shown_text'])
        response = self.sign(sha=payload['shown_sha256'])
        self.assertEqual(response.status_code, 200, response.content)
        text = dm.NoteSignature.objects.get().text
        self.assertIn('Screening colonoscopy for the caf\u00e9 owner.', text)
        self.assertNotIn('\r', text)
        self.assertNotIn('\u0301', text)

    def test_a_typed_finding_answer_lands_in_its_item_and_answers_stay_on_their_items(self):
        texts = ns.CLEAN_TEXTS + ['In the rectum a 3 mm polyp was biopsied with cold forceps.']
        raw = ns.clean_answer(
            sections=sections(findings=[[S(src('S4'))], [S(src('S5'))]]),
            facts=FACTS[:2] + [ns.fact('lesion_site', 'not_dictated', item=1),
                               ns.fact('lesion_action', 'dictated', src('S4', 'removed with a cold snare.'), item=1),
                               ns.fact('lesion_site', 'dictated', src('S5', 'In the rectum'), item=2),
                               ns.fact('lesion_action', 'dictated', src('S5', 'biopsied with cold forceps.'), item=2)])
        self.draft(raw, texts)
        self.act(self.dictation, {'op': 'fact', 'fact': 'lesion_site', 'item': 'i4', 'answer': 'typed',
                                  'text': 'Sigmoid colon at 25 cm.'})
        made = compose.compose(dm.Dictation.objects.get(pk=self.dictation.pk))
        self.assertEqual(ns.composed_lines(made, 'findings'), [
            '1. In the sigmoid colon a 5 mm polyp was removed with a cold snare. Sigmoid colon at 25 cm.',
            '2. In the rectum a 3 mm polyp was biopsied with cold forceps.'])
        self.act(self.dictation, {'op': 'delete_item', 'item': 'i4'})
        facts = {(f['fact'], f['item']): f['state'] for f in self.payload(self.dictation)['facts']}
        self.assertEqual(facts[('lesion_site', 'i5')], 'resolved')
        self.assertEqual(facts[('lesion_action', 'i5')], 'resolved')
        self.assertNotIn(('lesion_site', 'i4'), facts)
        self.assertEqual(self.sign().status_code, 200)

    def test_the_sedation_line_signs_only_by_his_choice(self):
        texts = ns.CLEAN_TEXTS[:2] + ['Sedation is documented in the upper endoscopy note.'] + ns.CLEAN_TEXTS[3:]
        raw = ns.clean_answer(facts=[FACTS[0], ns.fact('sedation_time', 'not_dictated')] + FACTS[2:])
        self.draft(raw, texts)
        response = self.sign()
        self.assertEqual((response.status_code, self.refusal(response)), (409, 'open'))
        self.act(self.dictation, {'op': 'fact', 'fact': 'sedation_time', 'item': '', 'answer': 'sedation_elsewhere'})
        edit = dm.NoteEdit.objects.get()
        self.assertEqual((edit.created_by_id, edit.op['answer']), (self.user.pk, 'sedation_elsewhere'))
        # D609: the line he chose is checked before Sign (replay: it agrees with his dictation)
        self.assertEqual((self.sign().status_code, self.refusal(self.sign())), (409, 'check_lines'))
        with tempfile.TemporaryDirectory() as replay, override_settings(NOTE_MODE='replay', NOTE_REPLAY_DIR=replay):
            self.assertEqual(lc.check_now(self.dictation, self.user), dm.DictationJob.SUCCEEDED)
        self.assertEqual(self.sign().status_code, 200)
        self.assertIn('\nModerate sedation: documented in the upper endoscopy note of this session.\n',
                      dm.NoteSignature.objects.get().text)


class OpenItemRefusalTests(SignCase):
    """N16: one refusal per kind of open item, each sending the sha256 of the text the page shows (the server's own
    composition), each writing nothing."""

    def assertOpen(self, raw, texts=None, kind=None):
        self.draft(raw, texts)
        payload = self.payload(self.dictation)
        self.assertFalse(payload['can_sign'])
        if kind:
            self.assertIn(kind, {item['kind'] for item in payload['open']}, payload['open'])
        self.assertRefused(self.sign(sha=payload['shown_sha256']), 'open')

    def test_n2_a_source_not_found(self):
        self.assertOpen(ns.clean_answer(sections=sections(procedure=[[S(src('S1', 'Colonoscopy with hot snare'))]])),
                        kind='not_found')

    def test_n6_a_word_not_in_the_note(self):
        self.assertOpen(ns.clean_answer(sections=sections(procedure=[[S(src('S1', 'Colonoscopy with cold snare'))]])),
                        kind='entry')

    def test_n6_a_word_used_twice(self):
        self.assertOpen(ns.clean_answer(sections=sections(impression=[[S(src('S4', 'a 5 mm polyp'))]])),
                        kind='used_twice')

    def test_n7_an_undecided_correction(self):
        texts = ns.CLEAN_TEXTS[:3] + ['In the sigmoid colon a five five mm polyp was removed with a cold snare.']
        raw = ns.clean_answer(sections=sections(findings=[[S(src('S4', 'In the sigmoid colon a five'),
                                                             src('S4', 'mm polyp was removed with a cold snare.'))]]),
                              set_aside=[ns.aside('S4', 'five', why='repetition', kept_as=[src('S4', 'five')])])
        self.assertOpen(raw, texts, kind='entry')

    def test_n8_a_flag_and_a_fact_found_in_another_place(self):
        self.assertOpen(ns.clean_answer(facts=[ns.fact('indication_type', 'not_dictated')] + FACTS[1:]), kind='flag')

    def test_n8_found_in_another_place(self):
        raw = ns.clean_answer(facts=FACTS[:2] + [ns.fact('lesion_site', 'dictated', src('S2', 'Screening,'), item=1),
                                                 FACTS[3]])
        self.assertOpen(raw, kind='flag')
        self.assertIn('found_elsewhere', {f['reason'] for f in self.payload(self.dictation)['facts']})

    def test_n9_a_gap(self):
        raw = ns.clean_answer(sections=sections(procedure=None, additional=[[S(src('S1'))]]))
        self.assertOpen(raw, kind='gap')

    def test_n10_a_misfit_both_ways(self):
        self.assertOpen(ns.clean_answer(fits=False), kind='fit')
        self.assertEqual(self.payload(self.dictation)['fit']['kind'], 'none')

    def test_n10_a_better_template_naming_the_other(self):
        self.assertOpen(ns.clean_answer(fits=True, better='gi.egd'), kind='fit')
        self.assertEqual(self.payload(self.dictation)['fit']['kind'], 'other')

    def test_n11_a_character_the_note_cannot_print(self):
        texts = ['Colonoscopy with cold snare\u200b polypectomy.'] + ns.CLEAN_TEXTS[1:]
        self.assertOpen(ns.clean_answer(), texts, kind='unprintable')

    def test_n14_an_undecided_identifier(self):
        texts = ['ZZPATIENTZZ colonoscopy with cold snare polypectomy.'] + ns.CLEAN_TEXTS[1:]
        raw = ns.clean_answer(sections=sections(procedure=[[S(src('S1', 'colonoscopy with cold snare polypectomy.'))]]),
                              set_aside=[ns.aside('S1', 'ZZPATIENTZZ', why='identifier')])
        self.assertOpen(raw, texts, kind='entry')

    def test_n15_joined_from_two_places(self):
        raw = ns.clean_answer(sections=sections(findings=[[S(src('S4', 'In the sigmoid colon'),
                                                             src('S4', 'removed with a cold snare.'))],
                                                          [S(src('S4', 'a 5 mm polyp was'))]]))
        self.assertOpen(raw, kind='joined')

    def test_an_undecided_entry_with_the_right_sha256(self):
        """N-14's shape: the server's own check refuses, whatever the page sends."""
        texts = ['Colonoscopy with cold snare um polypectomy.'] + ns.CLEAN_TEXTS[1:]
        raw = ns.clean_answer(sections=sections(procedure=[[S(src('S1', 'Colonoscopy with cold snare'),
                                                             src('S1', 'polypectomy.'))]]),
                              set_aside=[ns.aside('S1', 'um')])
        self.assertOpen(raw, texts, kind='entry')


class ChangedTextRefusalTests(SignCase):
    def test_an_identity_line_changed_after_the_page_loaded(self):
        self.draft()
        loaded = self.shown()
        self.act(self.dictation, {'op': 'field', 'field': 'patient', 'value': 'ZZPATIENTZZ Other'})
        self.assertRefused(self.sign(sha=loaded), 'changed')
        self.act(self.dictation, {'op': 'field', 'field': 'date_of_birth', 'value': '1970-01-02'})
        self.assertRefused(self.sign(sha=loaded), 'changed')
        self.assertEqual(self.sign().status_code, 200)

    def test_a_sha256_that_predates_a_put_back_made_in_another_tab(self):
        texts = ['Colonoscopy with cold snare um polypectomy.'] + ns.CLEAN_TEXTS[1:]
        raw = ns.clean_answer(sections=sections(procedure=[[S(src('S1', 'Colonoscopy with cold snare'),
                                                             src('S1', 'polypectomy.'))]]),
                              set_aside=[ns.aside('S1', 'um')])
        self.draft(raw, texts)
        loaded = self.shown()
        self.act(self.dictation, {'op': 'decide', 'start': 4, 'end': 5, 'choice': 'put_back', 'sentence': 's1'})
        self.assertRefused(self.sign(sha=loaded), 'changed')
        self.assertEqual(self.sign().status_code, 200)
        self.assertIn('Colonoscopy with cold snare um polypectomy.', dm.NoteSignature.objects.get().text)

    def test_the_name_to_print_unset_the_username_or_blank(self):
        self.draft()
        sha = self.shown()
        for name in (self.user.username, '...'):
            with self.subTest(name=name):
                ds.print_name(self.membership, name)
                self.assertRefused(self.sign(sha=sha), 'name_to_print')
        user, membership = ds.reviewer(self.workspace, name_to_print='')
        self.client.force_login(user)
        theirs, _ = ns.review_dictation(membership, ns.clean_answer(), ns.CLEAN_TEXTS)
        response = self.post(theirs, 'sign', {'shown_sha256': self.shown(theirs)})
        self.assertEqual((response.status_code, self.refusal(response)), (409, 'name_to_print'))
        self.assertNothingSigned(theirs)

    def test_the_print_zone_patched_away(self):
        self.draft()
        sha = self.shown()
        with override_settings(DICTATION_PRINT_TIME_ZONE='Nowhere/Synthetic_Zone'):
            response = self.sign(sha=sha)
        self.assertRefused(response, 'zone')
        self.assertEqual(response.json()['error'], printzone.ZONE_UNAVAILABLE)

    def test_no_attestation_or_not_in_review(self):
        self.draft()
        sha = self.shown()
        dm.Dictation.objects.filter(pk=self.dictation.pk).update(attested_by=None)
        self.assertRefused(self.sign(sha=sha), 'attestation')
        dm.Dictation.objects.filter(pk=self.dictation.pk).update(attested_by=self.user, state=dm.Dictation.WRITING)
        response = self.sign(sha=sha)
        self.assertEqual((response.status_code, self.refusal(response)), (409, 'state'))


class RollbackTests(SignCase):
    def test_a_failure_in_the_hand_off_rolls_back_the_signature_the_files_and_the_link(self):
        self.draft()
        sha = self.shown()

        def failing(**kwargs):
            ns.fake_hand_off(**kwargs)  # the encounter is made inside the transaction, then the hand-off fails
            raise RuntimeError('synthetic hand-off failure')
        with mock.patch.object(handoff, 'hand_off', failing):
            response = self.sign(sha=sha)
        self.assertRefused(response, 'not_signed', status=503)
        self.assertEqual(len(self.lanes.removed), 2)
        self.assertEqual(self.sign(sha=sha).status_code, 200)

    def test_a_rendering_that_fails_signs_nothing(self):
        self.draft()
        with mock.patch.object(note_pdf, 'render', mock.Mock(side_effect=ValueError('a 31-page note'))):
            self.assertRefused(self.sign(), 'not_signed', status=503)

    def test_a_coding_text_that_is_not_the_shown_text_signs_nothing(self):
        self.draft()

        def with_identity(document):
            return '\n'.join(document.composition['lines'] + ['Patient: ZZPATIENTZZ Synthetic',
                                                               ns.signature_line(document)])

        def reworded(document):
            return ns.fake_text(document).replace('polyp', 'lesion')
        for render in (with_identity, reworded, lambda document: ns.fake_text(document) + '\n',
                       lambda document: ns.fake_text(document).replace(' on ', '\r\n on ')):
            with mock.patch.object(note_text, 'render', render):
                self.assertRefused(self.sign(), 'not_signed', status=503)

    def test_a_hand_off_whose_revision_holds_other_text_signs_nothing(self):
        self.draft()

        def other_text(**kwargs):
            revision = ns.fake_hand_off(**kwargs)
            revision.pasted_text = revision.pasted_text + ' '
            return revision
        with mock.patch.object(handoff, 'hand_off', other_text):
            self.assertRefused(self.sign(), 'not_signed', status=503)


@override_settings(NOTE_MODE='replay')
class RowSignTests(AutomaticRowCheck, tables.RouteMixin, SignCase):
    """DS-D-38 on a note holding tables (lane B's B1, BUILD-PLAN 3.6, T7), the made-up @4 fixture in the case's library,
    every open part answered by his typed words: Sign asks for the check of its rows first; a row the check doubted, or
    could not judge, is must-act until his Keep the row, his Delete the row, or an edit of the row that the check then
    reads again; what he keeps is what is signed."""
    QUOTE = 'Mid thigh five millimeters no reflux.'

    def setUp(self):
        replay = tempfile.TemporaryDirectory()
        self.addCleanup(replay.cleanup)
        settings_override = override_settings(NOTE_REPLAY_DIR=replay.name)
        settings_override.enable()
        self.addCleanup(settings_override.disable)
        super().setUp()

    def draft(self, raw=None, texts=None):
        self.dictation = self.table()
        return self.dictation

    def row(self, text):
        [item] = [item for item in self.row_items(self.dictation) if item['label'].endswith(f"This row says: '{text}'.")]
        return item

    def choice(self, item, name):
        return next(choice['op'] for choice in item['choices'] if choice['choice'] == name)

    def test_a_table_note_signs_only_once_its_rows_are_checked_and_its_doubted_row_kept(self):
        from tests.test_dictation_tables import ROW_2
        self.draft()
        self.assertEqual(self.payload(self.dictation)['open_count'], 0)
        self.assertRefused(self.sign(), 'check_lines')
        self.assertEqual(lc.check_now(self.dictation, self.user, {ROW_2: self.QUOTE}), dm.DictationJob.SUCCEEDED)
        item = self.row(ROW_2)
        self.assertEqual(item['label'], f"You dictated: '{self.QUOTE}'. This row says: '{ROW_2}'.")
        response = self.sign()
        self.assertRefused(response, 'open')
        self.assertEqual(response.json()['details']['open'], 1)
        self.act(self.dictation, self.choice(item, 'keep_row'))
        payload = self.payload(self.dictation)
        self.assertEqual((payload['open_count'], payload['line_check']['state'], payload['can_sign']), (0, 'done', True))
        self.assertEqual(self.sign().status_code, 200)
        self.assertIn(f'\n{ROW_2}\n', dm.NoteSignature.objects.get(dictation=self.dictation).text)

    def test_delete_the_row_takes_it_out_and_the_note_is_checked_again_before_sign(self):
        from tests.test_dictation_tables import ROW_1, ROW_2
        self.draft()
        lc.check_now(self.dictation, self.user, {ROW_2: self.QUOTE})
        self.act(self.dictation, self.choice(self.row(ROW_2), 'delete_item'))
        self.assertEqual(self.row_items(self.dictation), [])
        self.assertRefused(self.sign(), 'check_lines')
        self.assertEqual(lc.check_now(self.dictation, self.user), dm.DictationJob.SUCCEEDED)
        self.assertEqual(self.sign().status_code, 200)
        signed = dm.NoteSignature.objects.get(dictation=self.dictation).text
        self.assertNotIn('Mid thigh', signed)
        self.assertIn(f'\n{ROW_1}\n', signed)

    def test_an_edit_of_a_doubted_rows_cell_answers_its_finding_and_the_row_is_checked_again_before_sign(self):
        from tests.test_dictation_tables import ROW_2
        self.draft()
        lc.check_now(self.dictation, self.user, {ROW_2: self.QUOTE})
        line = next(line for line in self.payload(self.dictation)['lines'] if line['text'] == ROW_2)
        cell = next(cell for cell in line['cells'] if cell['column'] == 'reflux')
        self.act(self.dictation, {'op': 'edit', 'sentence': cell['sentences'][0]['id'], 'text': 'reflux of one second'})
        self.assertEqual(self.row_items(self.dictation), [])
        self.assertRefused(self.sign(), 'check_lines')
        edited = ROW_2.replace('no reflux.', 'reflux of one second')
        self.assertEqual(lc.check_now(self.dictation, self.user, {edited: self.QUOTE}), dm.DictationJob.SUCCEEDED)
        self.assertRefused(self.sign(), 'open')  # the row as it now reads, doubted again: his answer again
        self.act(self.dictation, self.choice(self.row(edited), 'keep_row'))
        self.assertEqual(self.sign().status_code, 200)
        self.assertIn(f'\n{edited}\n', dm.NoteSignature.objects.get(dictation=self.dictation).text)

    def test_a_row_the_check_could_not_judge_is_his_to_keep_never_a_block(self):
        self.draft()
        self.assertEqual(lc.check_now(self.dictation, self.user, answer='not the answer shape'),
                         dm.DictationJob.FAILED)
        items = self.row_items(self.dictation)
        self.assertEqual(len(items), 3)
        self.assertRefused(self.sign(), 'open')
        for item in items:
            self.act(self.dictation, self.choice(item, 'keep_row'))
        self.assertEqual(self.sign().status_code, 200)


class AutoSignTests(SignCase):
    """Lane B's B2, step A5 (BUILD-PLAN 2.2, 4.4): a note written in the type Auto's two reads agreed on is signed exactly
    as the same note chosen by hand - the same shown text, the same signed text but for the signature line's own time,
    the same hand-off - nothing prints that Auto chose it (the record says so: Dictation.choose_mode and the read's
    record); and the Sign box the doctor reads before he signs names its type, where a note chosen by hand names none.
    Fails first on 43ed061f9 (A4): the Sign box names no type."""

    def picked(self):
        from dictation.note import pick
        dictation, _draft = ns.review_dictation(self.membership, ns.clean_answer(), ns.CLEAN_TEXTS)
        dm.Dictation.objects.filter(pk=dictation.pk).update(choose_mode=dm.Dictation.AUTO)
        dm.DictationJob.objects.create(
            dictation=dictation, kind=dm.DictationJob.PICK_TYPE, state=dm.DictationJob.SUCCEEDED, requested_by=self.user,
            params={pick.READ: 2, pick.NAMED: 'gi.colonoscopy'},
            result={pick.READ: 2, pick.RUN: '', pick.FIRST: 'gi.colonoscopy', pick.SECOND: '', pick.QUOTE_FOUND: True,
                    pick.OUTCOME: pick.PICKED, pick.KIND: '', pick.OFFERED: []})
        dm.DictationJob.objects.create(dictation=dictation, kind=dm.DictationJob.WRITE_NOTE,
                                       state=dm.DictationJob.SUCCEEDED, requested_by=self.user,
                                       params={'template_id': 'gi.colonoscopy', 'template_version': 1})
        return dm.Dictation.objects.get(pk=dictation.pk)

    def test_an_auto_note_signs_the_text_the_note_chosen_by_hand_signs_and_its_sign_box_names_the_type(self):
        by_hand, auto = self.draft(), self.picked()
        hand_review, auto_review = self.payload(by_hand), self.payload(auto)
        self.assertEqual((auto_review['sign_box']['note_type'], auto_review['sign_box']['printed_as'],
                          hand_review['sign_box']['note_type'], hand_review['sign_box']['printed_as']),
                         ('Colonoscopy', 'Colonoscopy Report', '', ''))
        for key in ('lines', 'shown_text', 'shown_sha256', 'items', 'open_count', 'can_sign', 'header_lines'):
            with self.subTest(key=key):
                self.assertEqual(auto_review[key], hand_review[key])
        signed = {}
        for name, dictation, review in (('by hand', by_hand, hand_review), ('auto', auto, auto_review)):
            response = self.post(dictation, 'sign', {'shown_sha256': review['shown_sha256']})
            self.assertEqual(response.status_code, 200, (name, response.content))
            signed[name] = dm.NoteSignature.objects.get(dictation=dictation)
        hand_lines, auto_lines = signed['by hand'].text.split('\n'), signed['auto'].text.split('\n')
        self.assertEqual(auto_lines[:-1], hand_lines[:-1], 'the same note, line for line')
        self.assertEqual(auto_lines[0], 'Colonoscopy Report')
        self.assertTrue(auto_lines[-1].startswith(f'Electronically signed by {ns.NAME} on '))
        for name in signed:
            self.assertEqual(dm.DictationLink.objects.get(dictation=signed[name].dictation).text_sha256,
                             signed[name].text_sha256, f'{name}: coded as signed')
        self.assertEqual(dm.Dictation.objects.get(pk=auto.pk).state, dm.Dictation.SIGNED)
