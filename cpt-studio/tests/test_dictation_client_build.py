"""Dictation's client build (studio.client_contract; tests/test_cux_client_contract.py holds every copy of it), B2's
repair WT-1 and IDEN-B2-1 (the lead's D795; refute-b2's WT-1, confirmed LOW).

Dictation's page names its client build on every call (dictation.js CLIENT_VERSION), as the customer page does, and the
server answers a call naming another build 409 client_outdated before any view runs. B2 left the build at the one
release 4.2's page sends, so a Dictation tab of release 4.2 kept open across this release's install was served: it drew
an Auto pick with no "Written as" banner and a Sign box naming no type, and signed it. B2 now moves the build to its own,
the build of 2026-12-09 (every copy in one commit), so that page - the build before this one, RELEASE_1_BUILD - is told to
reload on every dictation call it makes, reads and writes nothing, and never signs an Auto pick it cannot name. Fails on
958452fe6, where release 4.2's build is this release's: its detail answers 200 and its Sign signs. Since the merge of
release 4.3 into lane B (merge44; D795: the release that lands second keeps its own build), the build before this one
is release 4.3's - the build of 2026-12-10, whose Dictation page is release 4.2's with that build - and it is refused
the same way. Release 4.5 (the page warnings) moves the build again, so the build before this one is release
4.4's - the build of 2026-12-09, Dictation's table sections and Auto mode - whose page is refused the same way. Synthetic
data only.
"""
import json

from dictation import models as dm
from dictation.note import pick
from studio import client_contract
from tests import dictation_note_support as ns
from tests.test_cux_client_contract import RELEASE_1_BUILD  # the build before this one: release 4.3's page's

NoteRouteCase = ns.make_route_case()


class AStalePageOfTheBuildBeforeIsToldToReloadTests(NoteRouteCase):

    def auto_pick(self):
        """(dictation, draft): an Auto dictation in review in the colonoscopy, the type its two reads agreed on (its read
        2's PICKED record) and its one write, settled."""
        dictation, draft = ns.review_dictation(self.membership, ns.clean_answer(), ns.CLEAN_TEXTS)
        dm.Dictation.objects.filter(pk=dictation.pk).update(choose_mode=dm.Dictation.AUTO)
        dm.DictationJob.objects.create(
            dictation=dictation, kind=dm.DictationJob.PICK_TYPE, state=dm.DictationJob.SUCCEEDED, requested_by=self.user,
            params={pick.READ: 2, pick.NAMED: ns.COLONOSCOPY['id']},
            result={pick.READ: 2, pick.RUN: '', pick.FIRST: ns.COLONOSCOPY['id'], pick.SECOND: '', pick.QUOTE_FOUND: True,
                    pick.OUTCOME: pick.PICKED, pick.KIND: '', pick.OFFERED: []})
        dm.DictationJob.objects.create(dictation=dictation, kind=dm.DictationJob.WRITE_NOTE,
                                       state=dm.DictationJob.SUCCEEDED, requested_by=self.user,
                                       params={'template_id': ns.COLONOSCOPY['id'], 'template_version': 1})
        return dm.Dictation.objects.get(pk=dictation.pk), draft

    def calls(self, dictation, review, build):
        """Every dictation call a page of ``build`` makes on a note in review: its reads first, then its acts."""
        header = {client_contract.WSGI_KEY: build}
        posted = dict(content_type='application/json', **header)
        return {
            'the list': lambda: self.client.get('/api/dictations', **header),
            'the detail': lambda: self.client.get(f'/api/dictations/{dictation.pk}', **header),
            'check the lines': lambda: self.client.post(f'/api/dictations/{dictation.pk}/check-lines', data='{}', **posted),
            'the sign': lambda: self.client.post(f'/api/dictations/{dictation.pk}/sign', data=json.dumps(
                {'shown_sha256': review['shown_sha256']}), **posted),
            'a note act': lambda: self.client.post(f'/api/dictations/{dictation.pk}/note', data=json.dumps(
                {'draft': review['draft'], 'revision': review['revision'],
                 'op': {'op': 'edit', 'sentence': 's1', 'text': 'Typed in a stale tab.'}}),
                **posted),
            'write it again': lambda: self.client.post(f'/api/dictations/{dictation.pk}/write-again', data=json.dumps(
                {'template': ns.EGD['id']}), **posted),
        }

    def test_every_dictation_call_of_a_page_of_the_build_before_is_refused_and_an_auto_pick_is_not_signed(self):
        dictation, draft = self.auto_pick()
        review = self.payload(dictation)
        self.assertEqual((review['note_type']['chosen_by'], review['can_sign']), ('auto', True))
        for name, call in self.calls(dictation, review, RELEASE_1_BUILD).items():
            with self.subTest(call=name):
                response = call()
                self.assertEqual((response.status_code, response.json()), (409, client_contract.OUTDATED))
        self.assertFalse(dm.NoteSignature.objects.filter(dictation=dictation).exists(), 'nothing signed')
        self.assertFalse(dm.NoteEdit.objects.filter(draft=draft).exists(), 'nothing edited')
        self.assertEqual(dm.Dictation.objects.get(pk=dictation.pk).state, dm.Dictation.REVIEW)
        self.assertEqual(dm.DictationJob.objects.filter(dictation=dictation, kind=dm.DictationJob.WRITE_NOTE).count(), 1)
        self.assertNotEqual(RELEASE_1_BUILD, client_contract.VERSION, "release 4.3's page names another build")
        # the control: this release's own page is served, and its Sign signs the note it drew
        response = self.client.get(f'/api/dictations/{dictation.pk}')
        self.assertEqual(response.status_code, 200, response.content[:300])
        signed = self.post(dictation, 'sign', {'shown_sha256': review['shown_sha256']})
        self.assertEqual(signed.status_code, 200, signed.content[:300])
        self.assertTrue(dm.NoteSignature.objects.filter(dictation=dictation).exists())
