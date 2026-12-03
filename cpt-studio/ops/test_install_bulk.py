"""The bulk upload and the installer (cpt-bulk-20261202). The installer changes by two route words: the kept container
log copies a request line only when each segment of its path is a route word, an id or a hashed static name
(ops/install.py ROUTE_WORDS, held to both urlconfs by test_install_r1_logs), so the bulk upload's two routes add theirs.
The vhost does not change, and admits both routes as it is; each file of a batch is the one-file upload itself, POST
/api/encounters, with that route's own location (20 MiB) and zones.

Run from cpt-studio/:  python3 -B -m unittest discover -s ops -p 'test_install_bulk.py' -v
"""
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install  # noqa: E402
import test_install_release4 as release4  # noqa: E402  (its vhost reader, imported as a module so its own tests run once)

APP_ROOT = Path(__file__).resolve().parent.parent
UUID = '3f1c2b4a-5d6e-4f70-8a9b-0c1d2e3f4a5b'


def kept(method, path):
    """Whether the web's access line for ``method path`` is one the kept container log copies."""
    line = f'[03/Dec/2026:10:00:01 +0000] 203.0.113.9 "{method} {path} HTTP/1.1" 200 1 1ms - -'
    return any(pattern.fullmatch(line) for pattern in install.KEPT_LOG_FORMATS['web'])


class KeptBulkLinesTests(unittest.TestCase):
    def test_a_request_line_of_either_bulk_route_is_kept(self):
        for method, path in (('GET', '/api/bulk'), ('POST', '/api/bulk/dates')):
            with self.subTest(path=path):
                self.assertTrue(kept(method, path))  # was dropped (and counted): 'bulk' and 'dates' were no route words

    def test_the_two_words_open_no_other_path(self):
        # a batch's list names the batch in its query, which no kept line carries (as for every query); a segment that
        # is not a route word is still dropped; and the reader is the real one (a control: the one-file upload's line)
        self.assertFalse(kept('GET', f'/api/bulk?batch={UUID}'))
        self.assertFalse(kept('GET', '/api/bulk/jane-doe'))
        self.assertFalse(kept('POST', '/api/dates/bulk/x'))
        self.assertTrue(kept('POST', '/api/encounters'))


class VhostAdmitsBulkTests(release4.VhostAdmitsBillingTests):
    """The vhost the bulk upload does not change admits its two routes as it is: neither has a location of its own, so
    each takes the proxied location's 64 KiB body limit, the POST counts in the write zone and no other zone, the read
    in the site-wide zone alone (release 4's reader, run over these routes)."""
    ROUTES = (('GET', '/api/bulk'), ('POST', '/api/bulk/dates'))

    def test_the_largest_confirm_fits_the_proxied_locations_body_limit(self):
        # POST /api/bulk/dates carries at most bulk.CONFIRM_LIMIT items of an id and a date, as bulk.js sends them
        limit = int(re.search(r'^CONFIRM_LIMIT = (\d+)', (APP_ROOT / 'studio' / 'bulk.py').read_text(encoding='utf-8'),
                              re.M).group(1))
        body = json.dumps({'items': [{'id': UUID, 'service_date': '2026-12-03'}] * limit}, separators=(',', ':'))
        self.assertEqual(limit, 200)
        self.assertLess(len(body.encode()), 64 * 1024 // 4)  # about 14 KiB: a quarter of the limit, with room
