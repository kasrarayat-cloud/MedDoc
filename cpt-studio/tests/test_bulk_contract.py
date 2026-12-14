"""The bulk upload's page against the server it may meet after a switch-back (REFUTE-9's R9S-2, the lead's D637).

The bulk upload changes the customer contract - a batch's file names its batch and the practice it was started in, GET
/api/bulk and POST /api/bulk/dates answer the page, and a person's date is given on the document's own page - so its
page names a build of its own (studio.client_contract.VERSION). A server of an earlier build - release 4.2's since the
merge with main (release 4's before it), which a switch-back from the bulk upload returns to, and every build before it
(tests/test_cux_client_contract.py's BUILDS_BEFORE) - answers each call of this page 409 client_outdated before its view
runs, so the page stops and asks for a reload (bulk.js: an upload answered client_outdated stops). Before the bump the
page named release 4's own build, so a release-4 server took each file of a batch as a one-file upload, in the session's
practice, coded at once with no date read. The earlier server is the gate of this tree's own studio.api.api_view with
VERSION set to that build: the gate runs before any view, and is the one every release has had
(client_contract.current). Since the merge of release 4.3 into lane B (merge44; D795), the server a switch-back returns
to is release 4.3's (RELEASE_1_BUILD), with release 4.2's and the bulk upload's first build among the builds before
it. Synthetic data only."""
import re
import uuid
from pathlib import Path
from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from studio import client_contract, models
from tests.support import bulk as b
from tests.support import rounds as r
from tests.test_cux_client_contract import BUILDS_BEFORE, RELEASE_1_BUILD

ROOT = Path(__file__).resolve().parents[1]


def page_build() -> str:
    """The build the page names on every call: app.js's own CLIENT_VERSION, read from the file the browser loads."""
    script = (ROOT / 'studio' / 'static' / 'studio' / 'app.js').read_text(encoding='utf-8')
    found = re.findall(r"^const CLIENT_VERSION = '([^']+)';$", script, re.M)
    assert len(found) == 1, found
    return found[0]


class PreviousServerTests(r.CustomerCase, TestCase):
    def test_the_page_names_a_build_no_earlier_server_takes(self):
        self.assertEqual(page_build(), client_contract.VERSION)
        self.assertEqual(BUILDS_BEFORE[-1], RELEASE_1_BUILD)  # release 4.3's, the build a switch-back returns to
        self.assertNotIn(page_build(), BUILDS_BEFORE)

    def test_a_batch_file_sent_to_an_earlier_server_is_refused_client_outdated_and_nothing_is_stored(self):
        client = self.client_for(self.reviewer)
        page = {client_contract.WSGI_KEY: page_build()}
        for build in BUILDS_BEFORE:
            with self.subTest(server=build), mock.patch.object(client_contract, 'VERSION', build):
                before = (models.Encounter.objects.count(), models.CodingRound.objects.count(), models.Job.objects.count())
                # the page's own fields for a batch's file (bulk.js uploadForm): its batch, the practice it was started
                # in, the attempt's key, the attestation
                form = {'file': SimpleUploadedFile('synthetic-note.pdf', b.note(f'DOS 11/20/2026 synthetic {build}'),
                                                   content_type='application/pdf'),
                        'insurance': 'medicare', 'batch': str(uuid.uuid4()), 'workspace': str(self.ws.pk),
                        'client_key': str(uuid.uuid4()), 'synthetic_attestation': 'yes'}
                response = client.post('/api/encounters', data=form, **page)
                self.assertEqual((response.status_code, response.json()), (409, client_contract.OUTDATED))
                self.assertEqual((models.Encounter.objects.count(), models.CodingRound.objects.count(),
                                  models.Job.objects.count()), before)
