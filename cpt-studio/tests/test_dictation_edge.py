"""Dictation Studio's answers at the edge (lane A; DS-12; revision 5's V1-D-4 and data-l6): an audio part, a transcript
read and a note read each answer Cache-Control: no-store (studio/access.py's middleware: every non-static answer), so no
part of a recording or a note is kept by a browser or a proxy; every Dictation answer keeps the house's microphone=()
(the page alone, lane P's, may name its own); and the vhost's own patterns, read from deploy/nginx/cpt-quillmd-https.conf,
give the 512k body to the segment route of dictation/urls.py alone and the download class to its audio and file routes
alone (ops/test_install_dictation_edge.py reads the rendered template the installer publishes). Synthetic data only."""
from __future__ import annotations

import re
import uuid

from dictation import models as dm
from tests import dictation_support as ds
from tests.test_dictation_api import ROOT, DictationCase, machine_transcript, with_files, with_wav

VHOST = (ROOT / 'deploy' / 'nginx' / 'cpt-quillmd-https.conf').read_text(encoding='utf-8')


def vhost_patterns():
    """(the segment location's pattern, the download class's Dictation pattern), as the vhost writes them."""
    location = re.search(r'location ~ (\^/api/dictations/\S+) \{\n\s+client_max_body_size 512k;', VHOST)
    downloads = re.search(r'"~\^0:\[A-Z\]\+ (/api/dictations/[^"]+)" \$cpt_client;', VHOST)
    assert location and downloads, 'the vhost names no Dictation location or download class'
    return re.compile(location.group(1)), re.compile('^' + downloads.group(1))


class NoStoreTests(DictationCase):
    def test_an_audio_part_a_transcript_read_and_a_note_read_answer_no_store(self):
        transcribed = ds.dictation(self.membership, state=dm.Dictation.TRANSCRIBING)
        machine_transcript(transcribed, 'The cecum was reached.')
        with_wav(self.store, transcribed)
        reviewed = ds.dictation(self.membership, state=dm.Dictation.SIGNED)
        with_files(self.store, reviewed)
        for label, path in (('audio part', f'/api/dictations/{transcribed.pk}/audio?part=0'),
                            ('transcript read', f'/api/dictations/{transcribed.pk}'),
                            ('note read', f'/api/dictations/{reviewed.pk}'),
                            ('list', '/api/dictations'),
                            ('file', f'/api/dictations/{reviewed.pk}/files/pdf')):
            with self.subTest(read=label):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response['Cache-Control'], 'no-store')
                self.assertEqual(response['Permissions-Policy'], 'camera=(), microphone=(), geolocation=()')
        self.assertIn('The cecum', self.client.get(f'/api/dictations/{transcribed.pk}').content.decode())
        self.assertIsNotNone(self.client.get(f'/api/dictations/{reviewed.pk}').json()['review'])

    def test_an_act_and_a_refusal_answer_no_store_too(self):
        response = self.post_json('/api/dictation-print-name', {'name': 'Dr Edge Synthetic'})
        refused = self.client.get(f'/api/dictations/{uuid.uuid4()}')
        for answer in (response, refused):
            self.assertEqual(answer['Cache-Control'], 'no-store')


class VhostRouteTests(DictationCase):
    def test_the_vhosts_patterns_choose_exactly_the_urlconfs_segment_audio_and_file_routes(self):
        from dictation import urls
        segment_location, downloads = vhost_patterns()
        dictation_id = uuid.uuid4()
        paths = {str(pattern.pattern): '/' + str(pattern.pattern).replace('<uuid:dictation_id>', str(dictation_id))
                 for pattern in urls.urlpatterns}
        self.assertEqual({route for route, path in paths.items() if segment_location.search(path)},
                         {'api/dictations/<uuid:dictation_id>/segments'})
        self.assertEqual({route for route, path in paths.items() if downloads.search(path)},
                         {'api/dictations/<uuid:dictation_id>/audio', 'api/dictations/<uuid:dictation_id>/files/pdf',
                          'api/dictations/<uuid:dictation_id>/files/docx'})
