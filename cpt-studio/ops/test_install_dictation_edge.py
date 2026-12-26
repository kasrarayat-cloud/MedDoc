"""Dictation Studio at the edge and in the kept logs (lane A; DS-12, DS-14, D-DB-12): the HTTPS template gives the
segment route alone its 512k body, every other Dictation route keeps the 64k default, the recording's parts and both
files are in the download class and nothing else of Dictation is, and no Upgrade header appears; ROUTE_WORDS holds every
fixed word of dictation/urls.py, so each Dictation path is kept in the copied access log (its query never is); the
dictation loop's own lines (ops/verification/dictation-contract.json's kept_log_lines) are kept with their ids and fixed
words, and the same lines carrying text are dropped. No nginx and no Docker: the template is rendered with
install.render() and read as the release-1 edge tests read it.

Run from cpt-studio/:  python3 -B -m unittest ops.test_install_dictation_edge -v
"""
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install  # noqa: E402
from test_install import guard_host, release_host, rendered  # noqa: E402
from test_install_r1_edge import chosen_location, locations, mapped, maps, size  # noqa: E402

APP_ROOT = Path(__file__).resolve().parents[1]
UUID = '0f8fad5b-d9cb-469f-a165-70867728950e'
CONTRACT = json.loads((APP_ROOT / 'ops' / 'verification' / 'dictation-contract.json').read_text(encoding='utf-8'))
SEGMENTS_LOCATION = ('~', '^/api/dictations/[0-9a-f-]+/segments$')
DICTATION_PATHS = ('/dictation/', '/api/dictations', f'/api/dictations/{UUID}', f'/api/dictations/{UUID}/segments',
                   f'/api/dictations/{UUID}/finish', f'/api/dictations/{UUID}/audio', f'/api/dictations/{UUID}/transcript',
                   f'/api/dictations/{UUID}/transcribe-again', f'/api/dictations/{UUID}/words',
                   f'/api/dictations/{UUID}/note', f'/api/dictations/{UUID}/write-again', f'/api/dictations/{UUID}/sign',
                   f'/api/dictations/{UUID}/check-again',  # the agents' version (D1304)
                   f'/api/dictations/{UUID}/by-hand',  # the doctor writes it themself
                   f'/api/dictations/{UUID}/choose-type',  # lane B's B2: Auto mode's "Choose the note type"
                   f'/api/dictations/{UUID}/files/pdf', f'/api/dictations/{UUID}/files/docx',
                   f'/api/dictations/{UUID}/discard', '/api/dictation-print-name',
                   f'/api/dictations/{UUID}/sign-options', '/api/dictation-passkeys', '/api/dictation-passkeys/options',
                   '/api/dictation-practice-details')
DOWNLOADS = (f'/api/dictations/{UUID}/audio', f'/api/dictations/{UUID}/files/pdf', f'/api/dictations/{UUID}/files/docx')


def setUpModule():
    guard_host()  # no test here reaches Docker, sudo, nginx or a live port (test_install)


def tearDownModule():
    release_host()


def dictation_routes():
    """Every route of dictation/urls.py as the installer's own route test reads one: a literal path('...')."""
    return re.findall(r"path\('([^']*)'", (APP_ROOT / 'dictation' / 'urls.py').read_text(encoding='utf-8'))


def as_path(route):
    return '/' + route.replace('<uuid:dictation_id>', UUID)


class VhostTests(unittest.TestCase):
    def test_the_segment_route_alone_takes_512k_and_hands_on_to_the_one_proxied_location(self):
        conf = rendered()['https']
        found = locations(conf)
        self.assertEqual(found[SEGMENTS_LOCATION], [['client_max_body_size', '512k'],
                                                    ['error_page', '418', '=', '@cpt_proxy'], ['return', '418']])
        self.assertGreaterEqual(size('512k'), 480_000)  # the largest segment the page sends (views.SEGMENT_MAX_BYTES)
        self.assertLess(size('512k'), size('1m'))
        # after the answers location, so it is read in the house's order
        self.assertLess(conf.index('location ~ ^/api/encounters/[0-9a-f-]+/answers$'),
                        conf.index('location ~ ^/api/dictations/[0-9a-f-]+/segments$'))
        for path in DICTATION_PATHS:
            with self.subTest(path=path):
                chosen = chosen_location(found, path)
                body = found[chosen][0]
                if path.endswith('/segments'):
                    self.assertEqual((chosen, body), (SEGMENTS_LOCATION, ['client_max_body_size', '512k']))
                else:
                    self.assertEqual((chosen, body), (('/',), ['client_max_body_size', '64k']))
        for path in (f'/api/dictations/{UUID}/segments/1', f'/api/dictations/{UUID}/segmentsx', '/api/dictations//segments',
                     f'/API/dictations/{UUID}/segments', f'/api/dictations/{UUID.upper()}/segments',
                     f'/api/encounters/{UUID}/segments'):
            with self.subTest(path=path):
                self.assertEqual(found[chosen_location(found, path)][0], ['client_max_body_size', '64k'])
        self.assertEqual([words[1:] for words in install.nginx_statements(conf) if words[0] == 'client_max_body_size'
                          and words[1:] == ['512k']], [['512k']])

    def test_the_recordings_parts_and_both_files_are_in_the_download_class_and_nothing_else_of_dictation(self):
        key = maps(rendered()['https'])['$cpt_bytes_key']
        for path in DOWNLOADS:
            for method in ('GET', 'HEAD'):
                with self.subTest(path=path, method=method):
                    self.assertEqual(mapped(key, f'0:{method} {path}'), '$cpt_client')
                    self.assertEqual(mapped(key, f'1:{method} {path}'), '')  # the host itself is exempt
        others = [path for path in DICTATION_PATHS if path not in DOWNLOADS] + [
            f'/api/dictations/{UUID}/audio/x', f'/api/dictations/{UUID}/files/pdf/x', f'/api/dictations/{UUID}/files/xlsx',
            f'/api/dictations/{UUID}/files', f'/api/dictations/{UUID}/audiox', '/api/dictations/audio']
        for path in others:
            with self.subTest(path=path, counted=False):
                self.assertEqual(mapped(key, f'0:GET {path}'), '')
        # every route of dictation/urls.py that serves bytes is one of the three, and each of the three is routed
        routed = {as_path(route) for route in dictation_routes()}
        self.assertLessEqual(set(DOWNLOADS), routed)
        self.assertEqual({path for path in routed if mapped(key, f'0:GET {path}')}, set(DOWNLOADS))

    def test_no_upgrade_header_appears(self):
        conf = rendered()['https']
        self.assertNotIn('Upgrade', conf)
        self.assertNotIn('upgrade', conf.lower().replace('upgraded', ''))


class RouteWordTests(unittest.TestCase):
    def test_every_fixed_word_of_the_dictation_urlconf_is_a_route_word(self):
        routes = dictation_routes()
        self.assertGreaterEqual(len(routes), 14)
        words = {segment for route in routes for segment in route.split('/') if segment and not segment.startswith('<')}
        self.assertEqual(words, {'dictation', 'api', 'dictations', 'segments', 'finish', 'audio', 'transcript', 'note',
                                 'write-again', 'sign', 'files', 'pdf', 'docx', 'discard', 'dictation-print-name',
                                 'transcribe-again',  # the review repair's FAIL-5
                                 'words',  # what was said on a visit (DA-21)
                                 'check-again',  # the agents' version (D1304)
                                 'by-hand',  # the doctor writes it themself
                                 'dictation-passkeys', 'options', 'sign-options',  # the passkey a signature asks for
                                 'dictation-practice-details',  # what prints under the practice's name
                                 'choose-type'})  # lane B's B2 (D777): Auto mode's "Choose the note type"
        self.assertLessEqual(words, set(install.ROUTE_WORDS))
        self.assertNotIn('dictation-settings', install.ROUTE_WORDS)  # revision 5: no settings route (V1-D-3)

    def test_each_dictation_path_is_kept_in_the_access_log_and_never_a_query_or_a_number(self):
        def kept(path):
            line = f'[24/Nov/2026:10:00:01 +0000] 203.0.113.9 "GET {path} HTTP/1.1" 200 1 1ms - -'
            return any(pattern.fullmatch(line) for pattern in install.KEPT_LOG_FORMATS['web'])
        for route in dictation_routes():
            with self.subTest(route=route):
                self.assertTrue(kept(as_path(route)))
        for path in (f'/api/dictations/{UUID}/audio?part=0', f'/api/dictations/{UUID}/segments/3',
                     '/api/dictations/ZZPATIENTZZ', f'/api/dictations/{UUID}/files/ZZPATIENTZZ.pdf',
                     f'/api/dictations/{UUID.upper()}', '/dictation/settings', '/api/dictation-settings'):
            with self.subTest(path=path, kept=False):
                self.assertFalse(kept(path))


class KeptLoopLineTests(unittest.TestCase):
    SAMPLES = {'<uuid>': UUID, '<word>': 'unreadable'}

    def filled(self, line):
        for placeholder, value in self.SAMPLES.items():
            line = line.replace(placeholder, value)
        return line

    def test_the_dictation_loops_lines_are_kept_with_ids_and_words_and_dropped_with_text(self):
        lines = CONTRACT['kept_log_lines']['lines']
        self.assertGreaterEqual(len(lines), 8)
        stamped = [f'2026-11-28T10:00:{i:02d}.000000001Z {self.filled(line)}' for i, line in enumerate(lines)]
        kept, dropped = install.ids_only_lines('worker', '\n'.join(stamped).encode())
        self.assertEqual((kept, dropped), (stamped, 0))
        texts = ['the dictation loop stopped (ZZPATIENTZZ said)', f'dictation job {UUID}: stage Write Note failed',
                 f'dictation run {UUID.upper()} could not be settled (unknown)', 'a dictation tick failed (KeyError: x)',
                 f'the dictation sweep failed ({"a" * 41})', 'CPT Studio dictation loop started: ZZPATIENTZZ',
                 'the vendor copy drain failed (403 Forbidden)']
        stamped = [f'2026-11-28T10:01:{i:02d}.000000001Z {line}' for i, line in enumerate(texts)]
        self.assertEqual(install.ids_only_lines('worker', '\n'.join(stamped).encode()), ([], len(texts)))

    def test_the_contracts_lines_are_the_installers_patterns(self):
        worker = install.KEPT_LOG_FORMATS['worker']
        for line in CONTRACT['kept_log_lines']['lines']:
            with self.subTest(line=line):
                self.assertTrue(any(pattern.fullmatch(self.filled(line)) for pattern in worker))


if __name__ == '__main__':
    unittest.main()
