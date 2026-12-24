"""A Dictation page left open across a release is told to reload (studio.client_contract; tests/test_cux_client_contract.py
holds every copy of the build): it draws another note, so none of its calls is served and it never signs what it cannot
draw (the lead's D795). Synthetic data only."""
import json

from dictation import models as dm
from studio import client_contract
from tests import dictation_agent_support as a
from tests.test_cux_client_contract import RELEASE_1_BUILD  # the build before this one
from tests.test_dictation_review import ReviewCase


class AStalePageOfTheBuildBeforeIsToldToReloadTests(ReviewCase):
    def test_every_dictation_call_of_a_page_of_the_build_before_is_refused(self):
        dictation = self.in_review()
        review = self.review(dictation)
        rows = dm.NoteEdit.objects.count(), dm.DictationJob.objects.count()
        stale = {client_contract.WSGI_KEY: RELEASE_1_BUILD}
        acts = {'note': {'draft': review['draft'], 'revision': review['revision'],
                         'op': {'op': 'line', 'id': 'N1', 'text': 'Typed in a stale tab.'}},
                'check-again': {'draft': review['draft']}, 'write-again': {'template': a.LETTER}, 'by-hand': {'template': a.LETTER},
                'choose-type': {'template': a.LETTER}, 'sign': {'shown_sha256': review['shown_sha256']}}
        answers = {'the list': self.client.get('/api/dictations', **stale),
                   'the detail': self.client.get(f'/api/dictations/{dictation.pk}', **stale),
                   **{route: self.client.post(f'/api/dictations/{dictation.pk}/{route}', json.dumps(body),
                                              content_type='application/json', **stale) for route, body in acts.items()}}
        for name, answer in answers.items():
            with self.subTest(name):
                self.assertEqual((answer.status_code, answer.json()), (409, client_contract.OUTDATED))
        self.assertNotEqual(RELEASE_1_BUILD, client_contract.VERSION)
        self.assertEqual((dm.NoteEdit.objects.count(), dm.DictationJob.objects.count()), rows)
        self.assert_nothing_signed(dictation)
        self.assertEqual(self.sign(dictation, review['shown_sha256']).status_code, 200)  # this release's own page
