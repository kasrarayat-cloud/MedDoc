"""Release 3, D-X-71: the customer page's script and stylesheet against their size budgets - the binding gate; release 4
(PLAN section 3.1, lane CU) moved it in the open, by the same method, to release 3's files as installed.

The instrument is WhiteNoise's own compression (whitenoise.compress.Compressor.compress_gzip: gzip at level 9 with no
name and no time, the .gz collectstatic writes beside each hashed file), release 2's section 8 instrument. Release 2's
bench rows read those .gz files but are frozen for release 2 (D-R2-49), so this test carries the gate for release 4:
app.js may grow by 19,300 B and styles.css by 4,000 B over release 3's files as installed (04cce330) - app.js's 8,000
B moved to 8,500 B in the open by lane CU's round 2 repair, before its page changes. On main: to 9,100 B by D572's
specialty check, before its page changes (a measured prototype: +568 B by node's gzip-9, rounded up to 600 B), and to
9,200 B by that check's REPAIR-1, before its two page repairs (measured: +92 B by node's gzip-9, rounded up to 100 B).
On the bulk upload: to 8,600 B by its one app.js change (the registry's api takes bulk.js's FormData: +43 B by both
instruments), and to 8,800 B by its redesign (the lead's D630: the document page's part bulk.js draws, its read again,
the Need your date status: +194 B by both instruments, as its commit 963da52dd measures - first recorded as +123 B and
+124 B, measured before it was finished), and to 9,000 B by repair 8's own attack (R8A-1: the review column keeps an
element marked data-keep as it is when drawn again, and draws another script's parts first: +137 B by WhiteNoise, +139 B
by node's gzip-9), and to 9,200 B by repair 9 (REFUTE-9's R9-CARD-1: the review column is drawn again around that
element, which never leaves the page, on every path that draws the column, and the focus is never given again to the
element that has it - a date field taken out and put back began again at its month; R9-CARD-6: a bulk document's first
date named in the date panel by where it came from: +266 B by WhiteNoise, +257 B by node's gzip-9 over the file at
d461c7949, which sat 103 B under the early gate), and to 9,400 B by repair 11 (REFUTE-11's R11-CARD-1, the lead's D652
(1): no Stop, Resume or Retry drawn beside the "Needs your date" card, and an answer of one that lands once a card is
shown read as a poll reads: +118 B by WhiteNoise, +120 B by node's gzip-9 over the file at b9a5c8c50, which sat 4 B
under the early gate). The merge of main's release 4.2 into the bulk upload (2026-12-08) set both budgets in the open on
the merged files, by the lead's rule for it - no binding gate above the measured size plus its early warning's margin:
app.js 93,818 B by WhiteNoise and 94,045 B by node's gzip-9, so 10,002 B (binding 94,245 B, early 94,045 B); styles.css
(main's file) 9,650 B and 9,664 B, so -6,333 B (binding 9,762 B, early 9,664 B: release 4's new look is that much
smaller than release 3's file). The lead's D782 moved both again, in the open, before any CI run (CI's node is
unpinned, and that zero headroom would fail the early gate on a node gzipping 1 B more than v22.22.0): app.js to
10,066 B (binding 94,309 B, early 94,109 B: node's measure plus 64 B, the headroom each side kept before the merge,
43-59 B, rounded up), and styles.css back to 4,000 B, the budget both sides kept. Repair 13 of the bulk upload moved
app.js to 10,400 B in the open, before its page change (REFUTE-13's R13-CARD-1: the lead's D637 enforced where the page
applies its reads; R13-PAGE-2): +228 B by WhiteNoise and +223 B by node's gzip-9 over f07b41dc8's file, which sat 16 B
under the early gate (binding 94,643 B, early 94,443 B: node's measure plus D782's 64 B, rounded up). Repair 14 moved
app.js to 12,400 B in the open, before its page change (REFUTE-14's R14-CARD-1..3 and the lead's D794: the page's press
guard, at one place - a press is a choice only on a control the person could see where it is): +1,990 B by WhiteNoise and
by node's gzip-9 over 15569d6ec's file, which sat 127 B under the early gate (binding 96,643 B, early 96,443 B: node's
measure plus D782's 64 B, rounded up); and to 12,500 B by its own attack on that guard, before its change (one scan reads
each ancestor once, for every control under it, not once a control: +171 B by WhiteNoise, +173 B by node's gzip-9 over
1e4953c5c's file, which sat 137 B under the early gate - binding 96,743 B, early 96,543 B: node's measure plus D782's
64 B). Repair 15 (the lead's D799: the card's box empty on every draw closes by design the harm the guard chased, and the
guard is removed) moved app.js back to 10,400 B in the open, by the measured removal: -2,161 B by WhiteNoise (94,093 B
from 96,254 B) and -2,163 B by node's gzip-9 (94,316 B from 96,479 B) - 15569d6ec's file again, byte for byte (binding
94,643 B, early 94,443 B). Repair 16b of the bulk upload (the lead's D813 (1): after a redraw the page puts no focus
back into the date card drawn anew, and a focus the draw lost lands on its note or heading) moved app.js to 10,700 B in
the open, before its page change: +227 B by WhiteNoise (94,379 B from 94,152 B) and +225 B by node's gzip-9 (94,600 B
from 94,375 B) over dcad71d61's file, which sat 68 B under the early gate (binding 94,943 B, early 94,743 B: node's
measure plus D782's 64 B and the rest of a round hundred). Repair 17 of the bulk upload (the lead's D817 (A): a route to
a document asks the page's parts what stood before anything is written, and a read's draw computes the review column -
its parts measuring the page - before it writes the heading) moved app.js to 10,800 B in the open, before its page
change: +140 B by WhiteNoise (94,519 B from 94,379 B) and +136 B by node's gzip-9 (94,736 B from 94,600 B, v22.22.0)
over 0a1f80fc2's file, which then sat 7 B under the early gate (binding 95,043 B, early 94,843 B: node's measure plus
D782's 64 B and the rest of a round hundred). Release 4.5's page warnings (the Pages to check panel, each line's page
note, the review dialog's note) moved app.js to 11,200 B in the open, with its page change: +392 B by WhiteNoise
(94,936 B from 94,544 B) and +392 B by node's gzip-9 (95,155 B from 94,763 B, v22.22.0) over 897a0891f's file, which
sat 80 B under the early gate (binding 95,443 B, early 95,243 B). The page-warnings refutation's repair (D976: a coded
PDF or Word document with no page check says its pages were not checked) moved app.js to 11,500 B in the open, with its
page change: +270 B by WhiteNoise (95,206 B from 94,936 B) and +265 B by node's gzip-9 (95,420 B from 95,155 B,
v22.22.0) over f5997ec64's file, which sat 88 B under the early gate (binding 95,743 B, early 95,543 B). Release 4.6's
page words (R46-6, settlement 1.l: the viewer's note on a page with no text to search names, from the server's own page
check, a page whose words are an image or a scan or photo of a page) moved app.js to 11,700 B in the open, with its page
change: +141 B by Python's gzip-9 as WhiteNoise writes it (95,403 B from 95,262 B) and +143 B by node's gzip-9 (95,618 B
from 95,475 B, v22.22.0) over 318808dc1's file, which sat 68 B under the early gate (binding 95,943 B, early 95,743 B).
Release 4.6's common upload formats (R46-F: the file chooser and the upload's words name a PDF, Word, RTF, ODT or text
file, or a photo or scan; a word-processing upload downloads as C6 says under its own name, and a converted upload's
viewer note names what it was made from) moved app.js to 12,100 B in the open, with its page change: +382 B by Python's
gzip-9 as WhiteNoise writes it (95,785 B from 95,403 B) and +380 B by node's gzip-9 (95,998 B from 95,618 B, v22.22.0)
over 77852cbf3's file, which sat 125 B under the early gate (binding 96,343 B, early 96,143 B). Release 4.7's quote
check (each quote's second reading of the page image beside it, in the panel and under the viewer's note) moved app.js
to 12,000 B in the open, with its page change: +462 B by WhiteNoise (95,668 B from 95,206 B) and +463 B by node's gzip-9
(95,883 B from 95,420 B, v22.22.0; binding 96,243 B, early 96,043 B). The merge of main's release 4.6 into release 4.7
(2026-12-19) set app.js's budget in the open on the merged file, by D782's rule: both releases' page changes together
measure 96,190 B by Python's gzip-9 as WhiteNoise writes it and 96,401 B by node's gzip-9 (v22.22.0) - +405 B and +403 B
over release 4.6's file as merged (95,785 B, 95,998 B), +522 B and +518 B over release 4.7's own (95,668 B, 95,883 B) -
so 12,500 B (binding 96,743 B, early 96,543 B: node's measure plus D782's 64 B and the rest of a round hundred). The
anesthesia build's S6 (ruling R1: a code line's anesthesia details, its minutes on a time line, the second check's
details where they differ, CMS's base units on a Medicare claim) moved app.js to 13,000 B in the open, with its page
change: +977 B by Python's gzip-9 as WhiteNoise writes it (96,762 B from 95,785 B) and +970 B by node's gzip-9 (96,968 B
from 95,998 B, v22.22.0) over 2a9ff087c's file, which sat 145 B under the early gate (binding 97,243 B, early 97,043 B).
The merge of main's release 4.7 into the anesthesia build (2026-12-20, the lead's D1180) set app.js's budget in the open
on the merged file, by D782's rule: both builds' page changes together measure 97,168 B by Python's gzip-9 as WhiteNoise
writes it and 97,372 B by node's gzip-9 (v22.22.0) - +406 B and +404 B over the anesthesia build's file (96,762 B,
96,968 B), +978 B and +971 B over release 4.7's as merged (96,190 B, 96,401 B) - so 13,400 B (binding 97,643 B, early
97,443 B: node's measure plus D782's 64 B and the rest of a round hundred). The merge of the model-words item
(32f4baa7: release 4.8's other half, the owner's D1148) into the anesthesia build (2026-12-21, the lead's D1220) set
app.js's budget in the open on the merged file, by D782's rule: both changes together measure 97,227 B by Python's
gzip-9 as WhiteNoise writes it and 97,432 B by node's gzip-9 (v22.22.0) - +59 B and +60 B over the anesthesia build's
file (97,168 B, 97,372 B), +976 B and +969 B over the model-words item's (96,251 B, 96,463 B) - so 13,500 B (binding
97,743 B, early 97,543 B: node's measure plus D782's 64 B and the rest of a round hundred). Release 5.1's mark of a
quote on a scan (R51-3, R51-4: the place page_note.places gives, the box over it and its note; and what its refutation
changed: a line down a page scanned sideways, and the note of a line with no quote to show) moved app.js to 14,400 B in
the open, with its page change: +901 B by WhiteNoise (98,128 B from 97,227 B) and +889 B by node's gzip-9 (98,321 B from
97,432 B, v22.22.0) over da10186a0's file, which sat 111 B under the early gate - binding 98,643 B, early 98,443 B:
node's measure plus D782's 64 B and the rest of a round hundred. styles.css (its one rule, +38 B) keeps its budget.
An addendum to a signed document (ruling DA-18: the document page's sentence on a dictated note's signed addenda, with
the links to their files) moved app.js to 14,800 B in the open, with its page change: +324 B by WhiteNoise (98,578 B
from 98,254 B) and +325 B by node's gzip-9 (98,767 B from 98,442 B, v22.22.0) over a5a5b77aa's file, which sat 1 B under
the early gate - binding 99,043 B, early 98,843 B: node's measure plus D782's 64 B and the rest of a round hundred.
An addendum seen where the person who bills looks (ruling DA-18: the Overview's list of the documents added to of late,
with the others it was given opened beside it, the mark on a document's row, the review dialog's sentence, the word
after an act that names each addendum its dialog did not, the export dialog that reads a dictated note again, and the
line of an earlier download) moved app.js to 16,500 B in the open, with its page change: +1,706 B by WhiteNoise (100,297
B from 98,591 B) and +1,691 B by node's gzip-9 (100,473 B from 98,782 B, v22.22.0) over 546536663's file, which sat 61 B
under the early gate - binding 100,743 B, early 100,543 B: node's measure plus D782's 64 B and the rest of a round
hundred. styles.css (+53 B: two rules more, and the search field's) keeps its budget. Two lines decided at once (an
answer touches the review dialog only while it is its own, and each line has a guard of its own) moved app.js to 16,600
B in the open, with its page change: +101 B by WhiteNoise (100,398 B from 100,297 B) and +97 B by node's gzip-9 (100,570
B from 100,473 B, v22.22.0) over the file before it, which sat 70 B under the early gate - binding 100,843 B, early
100,643 B: node's measure plus D782's 64 B and the rest of a round hundred. A line's dialog opened again while its act
is on its way (it is that act's own by what the decision names, its button is freed without the busy mark, and a refusal
whose dialog is gone names its code) moved app.js to 16,700 B in the open, with its page change: +77 B by WhiteNoise
(100,475 B from 100,398 B) and +70 B by node's gzip-9 (100,640 B from 100,570 B, v22.22.0) over the file before it,
which sat 73 B under the early gate - binding 100,943 B, early 100,743 B: node's measure plus D782's 64 B and the rest
of a round hundred. A note coded again with its addenda (ruling DA-18: the button in the notice, the box before it
counts, what is sent, the notice of the addenda a review was made with, the review's own words, and the line beside a
question for the note's own doctor) moved app.js to 17,500 B in the open, with its page change: +804 B by WhiteNoise
(101,279 B from 100,475 B) and +817 B by node's gzip-9 (101,457 B from 100,640 B, v22.22.0) over the file before it,
which sat 103 B under the early gate - binding 101,743 B, early 101,543 B: node's measure plus D782's 64 B and the rest
of a round hundred. styles.css (+79 B: the notice's layout) keeps its budget. The review dialog opened again, which
closes only where the page shows its line decided, and one word of the start page moved app.js to 17,600 B in the open,
with their page change: +54 B by WhiteNoise (101,333 B from 101,279 B) and +52 B by node's gzip-9 (101,509 B from
101,457 B, v22.22.0) over the file before it, which sat 86 B under the early gate - binding 101,843 B, early 101,643 B:
node's measure plus D782's 64 B and the rest of a round hundred. What a review of the pages found (a box that asks
closes with the document it was opened on, and says when the codes go and that typed answers are lost; a refused send of
answers is said where its place is gone; the press on a second document; the address after a switch-back) moved app.js
to 17,700 B in the open, with its page change: +153 B by WhiteNoise (101,486 B from 101,333 B) and +154 B by node's
gzip-9 (101,663 B from 101,509 B, v22.22.0) over the file before it, which sat 134 B under the early gate - binding
101,943 B, early 101,743 B: node's measure plus D782's 64 B and the rest of a round hundred. What a second look at the
send of answers found (a refusal behind a press that was taken is said as a word too, a refused send's sentence goes
with its coding review, a send whose outcome is not known is not called unsent, and each document's send is its own)
moved app.js to 17,900 B in the open, with its page change: +155 B by WhiteNoise (101,641 B from 101,486 B) and +155 B
by node's gzip-9 (101,818 B from 101,663 B, v22.22.0) over the file before it, which sat 80 B under the early gate -
binding 102,143 B, early 101,943 B: node's measure plus D782's 64 B and the rest of a round hundred. A practice's own
time zone (ruling DA-27: every moment told in it, and an owner's part of the Team page that shows it and sets it) moved
app.js to 19,300 B in the open, with its page change: +1,239 B by WhiteNoise (102,996 B from 101,757 B) and +1,248 B by
node's gzip-9 (103,185 B from 101,937 B, v22.22.0) over the file before it, which sat 6 B under the early gate - binding
103,543 B, early 103,343 B: node's measure plus D782's 64 B and the rest of a round hundred. The early warning is node's
gzip-9 in tests/frontend/app.test.cjs, read from the same record (tests/frontend/static-weight.json), so the two gates
cannot drift apart. A baseline not yet recorded fails here and there: the gate is closed until release 3's own file has
been measured (from its blob, never from a later tree).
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
BASE = '04cce3303c025dc825cf7d06dbf56389241164dd'  # release 3 as installed (PR #1542's merge): release 4's baseline
BLOBS = {'app.js': '7eb9ff87ed34fcee0071a092d5f38b266f767e22', 'styles.css': 'c777211963b0526e684f7c355df30980e5ff6872'}
# release 4, lane CU's first commit; app.js's round 2 repair; main's D572 specialty check and its REPAIR-1; the bulk
# upload's registry change, its D630 redesign, repair 8's attack, repair 9 and repair 11 (D-X-71's method: each moved in
# the open, before the change it pays for); then the merge of main's release 4.2 into the bulk upload, both measured
# there (the module's docstring); release 4.5's page warnings, with its page change, and the repair of its refutation;
# release 4.6's page words (R46-6) and its common upload formats (R46-F);
# release 4.7's quote check, with its page change; and the merge of release 4.6 into release 4.7, measured there
# the anesthesia build's S6, with its page change; and the merge of release 4.7 into the anesthesia build, measured there
# the merge of the model-words item into the anesthesia build (release 4.8), measured there
# release 5.1's mark of a quote on a scan, with its page change
# an addendum's sentence on its document's page (ruling DA-18), with its page change; and an addendum seen where the
# person who bills looks, with its page change; then two lines decided at once, with its page change; then a
# line's dialog opened again, with its page change; then a note coded again with its addenda, with its page change; then
# that dialog closed only where its line is decided, with its page change; then what two reviews of the pages found,
# each with its page change; then the practice's own time zone (ruling DA-27), with its page change
BUDGETS = {'app.js': 19300, 'styles.css': 4000}
# WhiteNoise's gzip of BLOBS, measured from the blobs (release 4, lane CU) and pinned here as BLOBS and BUDGETS are, so
# the binding gate holds the record to them in every checkout - CI's depth-1 clone holds neither blob, and there the
# check against the blobs below skips (refutation round 1, contract-7)
BASELINES = {'app.js': 84243, 'styles.css': 16095}
# What ManifestStaticFilesStorage rewrites inside a file it serves: a CSS url() or @import, and a source map's address
# (CSS and JavaScript). With none of them the built file is the file itself, byte for byte, so its .gz is WhiteNoise's
# compression of these very bytes and no collectstatic is needed to measure it.
REWRITTEN = re.compile(rb'url\(|@import|sourceMappingURL')


def whitenoise_gzip(data: bytes) -> int:
    """How many bytes WhiteNoise serves ``data`` as, gzipped (the .gz it writes at collectstatic)."""
    return len(Compressor.compress_gzip(data))


def binding_gate(name: str) -> int:
    """The binding gate of ``name``: its recorded baseline plus its budget (D-X-71) - a baseline that is not release 3's
    file's own (BASELINES) closes it, wherever it runs."""
    item = WEIGHTS['files'][name]
    baseline = item['whitenoise_gzip']
    if type(baseline) is not int or baseline <= 0:
        raise AssertionError(f'{name}: the WhiteNoise baseline of release 3\'s file (blob {item["blob"]}) is not recorded '
                             f'in {RECORD.name}; the gate stays closed until it is measured from the blob (D-X-71)')
    if baseline != BASELINES[name]:
        raise AssertionError(f"{name}: the recorded baseline {baseline} is not release 3's file's own "
                             f"({BASELINES[name]}, measured from blob {item['blob']}, D-X-71)")
    return baseline + item['budget']


class StaticWeightRecordTests(SimpleTestCase):
    def test_the_record_names_release_threes_installed_files_and_their_budgets(self):
        self.assertEqual(WEIGHTS['base'], BASE)
        self.assertEqual({name: item['blob'] for name, item in WEIGHTS['files'].items()}, BLOBS)
        self.assertEqual({name: item['budget'] for name, item in WEIGHTS['files'].items()}, BUDGETS)
        # the early warning: app.js 200 B under its binding gate (node reads 100-197 B above WhiteNoise there), styles.css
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
                                                     f'(release 3\'s file + {BUDGETS[name]:,} B, D-X-71)')

    def test_a_recorded_baseline_not_release_threes_own_closes_the_gate_in_every_checkout(self):
        # refutation round 1, contract-7: with no blob to check it against (CI's depth-1 checkout), a record moved by a
        # visible edit would carry the gate up with it; the pinned BASELINES close the gate instead
        for name in BLOBS:
            with self.subTest(file=name):
                self.assertEqual(binding_gate(name), BASELINES[name] + BUDGETS[name])
                with mock.patch.dict(WEIGHTS['files'][name], {'whitenoise_gzip': BASELINES[name] + 2518}):
                    with self.assertRaisesRegex(AssertionError, "is not release 3's file's own"):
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
