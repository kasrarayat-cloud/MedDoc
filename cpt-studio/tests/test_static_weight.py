"""Release 3, D-X-71: the customer page's script and stylesheet against their size budgets - the binding gate.

The instrument is WhiteNoise's own compression (whitenoise.compress.Compressor.compress_gzip: gzip at level 9 with no
name and no time, the .gz collectstatic writes beside each hashed file), release 2's section 8 instrument. Release 2's
bench rows read those .gz files but are frozen for release 2 (D-R2-49), so this test carries the gate for release 3:
app.js may grow by 6,000 B and styles.css by 1,000 B over release 2's files as frozen at the base. The early warning is
node's gzip-9 in tests/frontend/app.test.cjs, read from the same record (tests/frontend/static-weight.json), so the two
gates cannot drift apart. A baseline not yet recorded fails here and there: the gate is closed until release 2's own
file has been measured (from its blob, never from a later tree).
"""
import json
import re
import shutil
import subprocess
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.test import SimpleTestCase
from whitenoise.compress import Compressor

ROOT = Path(settings.BASE_DIR)
STATIC = ROOT / 'studio' / 'static' / 'studio'
RECORD = ROOT / 'tests' / 'frontend' / 'static-weight.json'
WEIGHTS = json.loads(RECORD.read_text(encoding='utf-8'))
BASE = 'a680d837b0d1e9895683cb1eb27b3dc59a1af03e'  # release 2 frozen (D-R2-53): release 3's base (D-X-35)
BLOBS = {'app.js': 'a7b0ffe6b1be14b2776f70f130a6efbc9cefc23b', 'styles.css': 'c6b431f90cee86f91062480bec665ba40b33beaa'}
BUDGETS = {'app.js': 6000, 'styles.css': 1000}  # D-X-71; spec 2.2 for app.js
# WhiteNoise's gzip of BLOBS, measured from the blobs (c3e5b3872, D-X-71) and pinned here as BLOBS and BUDGETS are, so
# the binding gate holds the record to them in every checkout - CI's depth-1 clone holds neither blob, and there the
# check against the blobs below skips (refutation round 1, contract-7)
BASELINES = {'app.js': 78982, 'styles.css': 15714}
# What ManifestStaticFilesStorage rewrites inside a file it serves: a CSS url() or @import, and a source map's address
# (CSS and JavaScript). With none of them the built file is the file itself, byte for byte, so its .gz is WhiteNoise's
# compression of these very bytes and no collectstatic is needed to measure it.
REWRITTEN = re.compile(rb'url\(|@import|sourceMappingURL')


def whitenoise_gzip(data: bytes) -> int:
    """How many bytes WhiteNoise serves ``data`` as, gzipped (the .gz it writes at collectstatic)."""
    return len(Compressor.compress_gzip(data))


def binding_gate(name: str) -> int:
    """The binding gate of ``name``: its recorded baseline plus its budget (D-X-71) - a baseline that is not release 2's
    file's own (BASELINES) closes it, wherever it runs."""
    item = WEIGHTS['files'][name]
    baseline = item['whitenoise_gzip']
    if type(baseline) is not int or baseline <= 0:
        raise AssertionError(f'{name}: the WhiteNoise baseline of release 2\'s file (blob {item["blob"]}) is not recorded '
                             f'in {RECORD.name}; the gate stays closed until it is measured from the blob (D-X-71)')
    if baseline != BASELINES[name]:
        raise AssertionError(f"{name}: the recorded baseline {baseline} is not release 2's file's own "
                             f"({BASELINES[name]}, measured from blob {item['blob']}, D-X-71)")
    return baseline + item['budget']


class StaticWeightRecordTests(SimpleTestCase):
    def test_the_record_names_release_twos_frozen_files_and_their_budgets(self):
        self.assertEqual(WEIGHTS['base'], BASE)
        self.assertEqual({name: item['blob'] for name, item in WEIGHTS['files'].items()}, BLOBS)
        self.assertEqual({name: item['budget'] for name, item in WEIGHTS['files'].items()}, BUDGETS)
        # the early warning: app.js 200 B under its binding gate (node reads 148-197 B above WhiteNoise there), styles.css
        # at 99% of its own (node reads within -13..+3 B of WhiteNoise there)
        self.assertEqual(WEIGHTS['files']['app.js']['early'], {'below_binding': 200})
        self.assertEqual(WEIGHTS['files']['styles.css']['early'], {'ratio': 0.99})

    def test_each_file_is_served_as_it_is_written(self):
        for name in BLOBS:
            with self.subTest(file=name):
                self.assertIsNone(REWRITTEN.search((STATIC / name).read_bytes()),
                                  f'{name} holds something the static storage rewrites: measure the built file instead')

    def test_the_recorded_baselines_are_the_frozen_files_own(self):
        # the pinned baselines are checked against the blobs themselves wherever the repository holds them (a checkout
        # with git and the base commit); the image and a shallow clone - CI's depth-1 checkout among them - have neither,
        # and skip here: the binding gate holds the record to the pinned BASELINES there (refutation round 1, contract-7)
        git = shutil.which('git')
        if git is None:
            self.skipTest('git is not installed here; the baselines are checked where the repository is')
        for name, blob in BLOBS.items():
            with self.subTest(file=name):
                found = subprocess.run([git, 'cat-file', 'blob', blob], cwd=ROOT, capture_output=True, timeout=60)
                if found.returncode != 0:
                    self.skipTest(f'blob {blob} is not in this checkout (a shallow clone or the image)')
                self.assertEqual(whitenoise_gzip(found.stdout), BASELINES[name])
                self.assertEqual(binding_gate(name) - BUDGETS[name], BASELINES[name])


class StaticWeightGateTests(SimpleTestCase):
    def test_whitenoise_serves_each_file_within_its_binding_gate(self):
        for name in BLOBS:
            with self.subTest(file=name):
                gate = binding_gate(name)
                measured = whitenoise_gzip((STATIC / name).read_bytes())
                self.assertLessEqual(measured, gate, f'{name}: {measured:,} B gzipped by WhiteNoise, the gate {gate:,} B '
                                                     f'(release 2\'s file + {BUDGETS[name]:,} B, D-X-71)')

    def test_a_recorded_baseline_not_release_twos_own_closes_the_gate_in_every_checkout(self):
        # refutation round 1, contract-7: with no blob to check it against (CI's depth-1 checkout), a record moved by a
        # visible edit would carry the gate up with it; the pinned BASELINES close the gate instead
        for name in BLOBS:
            with self.subTest(file=name):
                self.assertEqual(binding_gate(name), BASELINES[name] + BUDGETS[name])
                with mock.patch.dict(WEIGHTS['files'][name], {'whitenoise_gzip': BASELINES[name] + 2518}):
                    with self.assertRaisesRegex(AssertionError, "is not release 2's file's own"):
                        binding_gate(name)
                self.assertEqual(WEIGHTS['files'][name]['whitenoise_gzip'], BASELINES[name], 'the record is restored')

    def test_the_instrument_is_whitenoises_own(self):
        # the gate measures what is served: gzip at level 9 with no file name and no time, so a file's .gz depends on
        # its bytes alone (two compressions of the same bytes are the same bytes)
        data = (STATIC / 'styles.css').read_bytes()
        once, again = Compressor.compress_gzip(data), Compressor.compress_gzip(data)
        self.assertEqual(once, again)
        self.assertEqual(once[:4], b'\x1f\x8b\x08\x00')  # gzip, deflate, no flags (no name)
        self.assertEqual(once[4:8], b'\x00\x00\x00\x00')  # mtime 0
