"""The bulk upload's page in real Chromium: the lead's D626 (A) - nothing but the person's own act changes the page's
layout. tests/frontend/bulk_layout_browser.cjs drives the real page (the dev preview server's shell, app.js, billing.js,
bulk.js and bulk.css; the bulk routes answered by the driver; the page's timers on Playwright's clock) through every read
the page can meet after the person's acts - an upload's progress and end, its batch's rows moving, the dates to confirm
changing three ways, a batch going moving, a new one, one ended, a read that fails, another practice, the page's own
again - and measures every control, row, card and the status place's foot before and after each: none may move, be drawn
or be taken away, and the page may not scroll (REFUTE-7's R7-PAGE-1, -2, -3, -4, R7-READS-2: a row's change mark, the
notices, the going card and steady()'s scroll moved what the person was about to press). At 1280x800 and 390x844.

It is skipped where node or Playwright is not installed, the reason beginning 'no Playwright at' (as
tests/test_session_news.py's). CPT_STUDIO_PREVIEW_PORT names the preview's port, else the system gives one. Synthetic
data only; nothing beyond 127.0.0.1."""
from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import time
import unittest
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

ROOT = Path(settings.BASE_DIR)
DRIVER = ROOT / 'tests' / 'frontend' / 'bulk_layout_browser.cjs'
STEPS = 12  # the reads each viewport meets (the driver's own list)


def _playwright() -> str:
    return os.environ.get('CPT_VERIFY_PLAYWRIGHT') or '/opt/meddoc-pro/node_modules/playwright'  # as ops/walk.cjs reads it


def _port() -> int:
    if os.environ.get('CPT_STUDIO_PREVIEW_PORT'):
        return int(os.environ['CPT_STUDIO_PREVIEW_PORT'])
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', 0))
        return probe.getsockname()[1]


class BulkLayoutBrowserTests(SimpleTestCase):
    """D626 (A), swept in real Chromium: no read moves, draws or takes away anything on the bulk upload's page."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if shutil.which('node') is None:
            raise unittest.SkipTest('no Playwright at any path: node is not installed')
        if not (Path(_playwright()) / 'package.json').exists():
            raise unittest.SkipTest(f'no Playwright at {_playwright()}')

    def test_no_read_moves_anything_on_the_page(self):
        port = _port()
        server = subprocess.Popen(['node', str(ROOT / 'ops' / 'dev_preview_server.cjs'), f'--port={port}'], cwd=ROOT,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(100):  # the preview answers once it listens
                try:
                    with socket.create_connection(('127.0.0.1', port), timeout=0.2):
                        break
                except OSError:
                    time.sleep(0.1)
            done = subprocess.run(['node', str(DRIVER), f'http://127.0.0.1:{port}'], cwd=ROOT, capture_output=True,
                                  text=True, timeout=600, check=False)
        finally:
            server.terminate()
            server.wait(timeout=10)
        lines = done.stdout.splitlines()
        self.assertIn('DONE', lines, done.stdout[-3000:] + done.stderr[-3000:])
        results = [json.loads(line.split(' ', 2)[2]) for line in lines if line.startswith('RESULT ')]
        self.assertEqual([result['viewport'] for result in results], ['1280x800', '390x844'])
        for result in results:
            with self.subTest(viewport=result['viewport']):
                self.assertEqual(result['errors'], [])
                self.assertEqual(len(result['steps']), STEPS, [step['step'] for step in result['steps']])
                moved = {step['step']: step['changes'] for step in result['steps'] if step['changes']}
                self.assertEqual(moved, {}, f'a read changed the page at {result["viewport"]}')
