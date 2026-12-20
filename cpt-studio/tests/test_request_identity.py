"""Release 2, R2-3 (measure M10; specification 2.1, D358): what the coder is sent, pinned.

Release 2 moves the coder's import (R2-4) and changes the Word package (R2-28 to R2-31). A byte diff cannot show that
the requests are unchanged, so this module holds them to release 1's - at the coder's effort R2-33 sets - three ways.

1. The requests. The shipped job path - jobs.start_round, then jobs.run_job of the claimed job: the round's document
   prepared from its stored original, the READER built and sent, its answer read, the CHECKER built from it and sent -
   runs with a coder that records every request it is sent (tests.support.coding.FakeCoder answering release 1's
   READER and CHECKER, kept below as literals), over a text file, a pasted text, a PDF of fixed bytes and the text cases
   the document step normalises (line ends, a byte-order mark, NFD). For each request it pins three things, for the
   reader and the checker:
   - request.sha256: the canonical stored request, which ProviderRun.request_sha256 records and replay reads;
   - the sha256 of the exact parameters the SDK would be given (studio.fable.client.canonical of request.params, the
     document's own bytes included, so a PDF sent re-encoded changes it while the stored form would not);
   - the attempts one send may bill (the requested model's and the server-side fallback's).
   The values are release 1's code at the coder's effort "high", release 2's setting (R2-33, owner D433 and D434;
   release 1's setting was "max"). They were first measured at "max" on this tree's cpt-studio/ while it was still
   release 1's (tree bc0729bb9596, main 9ee0c85be), before release 2 changed anything; R2-33 re-measured them on
   purpose, twice and independently (the lead's measurements m1 and m2, cpt-r2-20261125/lead/r2-33/), on release 1's
   commit 816045c7 (the same cpt-studio tree, bc0729bb9596) with CPT_STUDIO_CODING_EFFORT=high: this module's own
   helpers - the shipped job path, then the shipped LiveCoder - run on release 1's checkout in fresh processes. The two
   agree value for value, and each one's control run without the variable gives release 1's "max" values exactly. Only
   the effort moved: every request.sha256, parameters sha256 and body sha256 changed, and with output_config.effort
   taken out each digest equals release 1's at "max" (m1 checked it digest by digest); the attempts, the wire's method,
   path and headers and the PDF's bytes are as they were. The text file and the pasted text are the measure area's own
   two text cases; at "max" their four request hashes were the measure area's (55af66cb, 45b724da, 06d46117, 80f1d337
   of the eight its two runs on release 1 gave), and at "high" they are 36229e88, 56fa9c97, e97949fb and 99642f7a.
   Its other four come from PDFs reportlab generates, one of them drawn with the C library's unseeded rand() (Pillow's
   effect_noise), so its bytes depend on what ran before it in the process: a fixed PDF stands in for them here, built
   byte for byte below, and the bench's requests part (ops/bench, lane M) compares those four between the trees it
   measures. Nothing here needs reportlab or the network.
2. The wire (refutation round 1, gates[2]). The request is what the SDK is GIVEN; an anthropic, httpx2 or pydantic
   release could change what it SENDS from the same arguments (an effort clamped, a fallback dropped) and leave the
   request pin as it was. So each request also goes through the shipped LiveCoder - its own client construction, the
   SDK's token count, then its stream - over an in-memory httpx2.MockTransport that answers 400, and each HTTP request
   the SDK built is pinned: its method and path, its anthropic-beta and anthropic-version headers, the sha256 of its
   body, and the credentials' workspace as anthropic-workspace-id, run without one and with one (release 1's at "high",
   measured as above with requirements.txt's anthropic 2.11.0, httpx2 2.16.2 and pydantic 2.14.4: the count's body and
   the send's carry the effort; the method, path and headers do not). A retryable answer (529) and a read that times
   out leave the same one count and one send on the wire: release 1 sends nothing again automatically (refutation
   round 2, pins[0] to pins[2]). The SDK's x-stainless-* telemetry is not pinned. Nothing leaves the process: the base
   URL is a closed local port as a second guard, the key is synthetic, and the credentials loader is replaced, so no
   credentials file is read.
3. The blob gate (specification 2.1). The files that are what the coder is asked and how its answer is read and priced
   keep the git blob ids the blob table names (RELEASE_3_BLOBS): each file on disk hashed as git hashes a blob (so an
   edit that was never committed fails too), and - in a git checkout - git's own HEAD naming the same blobs. The image
   has no .git: there the second check says so and is skipped, and the first still runs. Release 2's table held seven
   files at the blobs they had at 9ee0c85be. Release 3 renamed it (FEATURES-SPEC 2.1 and R3-1) and, under the owner's
   decision D430, changes a row, or adds one (studio/fable/answers.py, studio/reference/icd10cm.py), only in the
   commit that changes that file, with the file's own pins: the table is the list, so no count is written here, and
   every row release 3 has not changed still names release 2's blob.

A failure here is the alarm working (R2-3's risk: a new SDK version - seen on the wire - or a changed document rebuild
breaks the equality), never a value to re-pin: what the coder is sent may change only through the coding-path gate
(D358), and a bump of the SDK, its transport or pydantic is re-measured on release 1's tree before it is pinned. R2-33
is such a change, made on purpose under the owner's permission (D433: a paid test of five synthetic documents at both
efforts, and leave to change the effort if the quality held); the lead set the coder's effort from "max" to "high"
after the paid test's result (D434: at "high" every code, unit and modifier matched "max", at 84% less cost), and these
pins were re-measured on release 1's tree at "high" rather than taken from release 2's. Synthetic data only; nothing
reaches the network.

Release 3 (FEATURES-SPEC 2.1 and R3-1; D430, D-X-41). With both of its features off - ICD10 and AUTO_ANSWER 'off',
the defaults, and in every workspace outside FEATURE_SPECIALTIES (D-F-55) - the coder is sent release 2's requests,
byte for byte, so this module is the flags-off expectation, beside release 2's clean-Word pin (tests/test_r2_word.py)
and the instructions fixture (tests/test_question_ids.py): its 22 request and 22 wire values and its two tests stay as
they are, and no release-3 lane re-pins them. The module grows: the settings test also holds release 3's four
settings at their defaults; two more tests hold the same 22 and 22 values in a practice inside FEATURE_SPECIALTIES
(gastroenterology, the category live's practices have), with the switches at their defaults - the two tests code in
f.workspace()'s category, which is outside the scope, where for_workspace answers 'off' and 'off' whatever the
switches say, so they alone cannot see a flags-off request that changes only in scope (release 3's refutation round
1, F-r1-flagsoff-0); and a third holds release 2's clean-Word pin there too (D-X-41's pin 2: tests/test_r2_word.py's
PIN_SHAPES and RELEASE_1_WORD_REQUESTS, its values untouched), since that pin's own test codes in the same category
outside the scope (refutation round 2, F-r2-repairs-0); the blob table is release 3's (RELEASE_3_BLOBS), whose rows
change on purpose under D430, each in the commit that changes its file, with that file's own pins (lanes R, C and A).
CI runs release 2's five tests by id, with release 3's pin tests (scripts/ci/verify-cpt-studio.sh), so none of them is
renamed.

The anesthesia build's S2 (ruling R1, the owner's D960): a round of an anesthesia practice made with ICD-10 on is sent
the anesthesia reader's and checker's texts, its checker listed each line's block - pinned in tables of their own
(ANESTHESIA_ON_REQUESTS, ANESTHESIA_CHECKER_REQUESTS), and no other table moves for them: the five other categories'
requests are byte for byte as before. S1's test that held such a round to the DX pins is replaced on purpose.
"""
from __future__ import annotations

import contextlib
import hashlib
import json
import logging
import subprocess
import tempfile
import unicodedata
from datetime import date, datetime
from datetime import timezone as dt_timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import anthropic
import httpx2
from django.conf import settings
from django.db import transaction
from django.test import SimpleTestCase, TestCase, override_settings

from studio import features, jobs, models
from studio.fable import client as fable_client
from studio.fable import prompts
from tests.support import coding as f
from tests.support import rounds as r

ROOT = Path(settings.BASE_DIR)

# The measure area's two text cases, verbatim: a UTF-8 text file uploaded as n.txt, and a paste of
# tests.support.coding.NOTE (copied here, so this pin does not move with that module's constant).
TEXT_FILE = b'SYNTHETIC NOTE polyp removed by cold snare.'
PASTED = ('SYNTHETIC PROCEDURE NOTE\nProcedure: colonoscopy to the cecum.\nFindings: one 6 mm polyp in the sigmoid '
          'colon, removed by cold snare.\nPlan: follow up per pathology.')
# Release 1's reader and checker answers, tests.support.rounds' READER and CHECKER at 9ee0c85be, copied here as
# literals for the same reason: the checker's request carries the reader's answer (fable.result.listing), so an
# edit to that shared fixture would move this pin with no change to what the coder is sent (refutation round 1,
# gates[5]); the checker's answer decides only the round's final state.
RELEASE_1_READER = {'document_kind': 'synthetic colonoscopy report',
                    'services_found': ['colonoscopy with polypectomy'],
                    'codes': [{'code': '45385',
                               'units': 1,
                               'modifiers': [],
                               'status': 'ready',
                               'reason': 'A 6 mm sigmoid polyp was removed by cold snare.',
                               'evidence': [{'quote': 'removed by cold snare', 'page': 1}],
                               'question': None},
                              {'code': '45380',
                               'units': 1,
                               'modifiers': [],
                               'status': 'needs_answer',
                               'reason': 'A biopsy may have been taken.',
                               'evidence': [{'quote': 'removed by cold snare', 'page': 1}],
                               'question': 'Was a biopsy taken from a separate site?'},
                              {'code': '43239',
                               'units': 1,
                               'modifiers': [],
                               'status': 'ready',
                               'reason': 'An upper endoscopy with biopsy is documented.',
                               'evidence': [{'quote': 'removed by cold snare', 'page': 1}],
                               'question': None},
                              {'code': '43251',
                               'units': 1,
                               'modifiers': [],
                               'status': 'not_supported',
                               'reason': 'No snare was used in the upper tract.',
                               'evidence': [{'quote': 'removed by cold snare', 'page': 1}],
                               'question': None}],
                    'documentation_problems': ['The note is not signed.'],
                    'questions': [{'question': 'Was a biopsy taken from a separate site?', 'affects': ['45380']}]}
RELEASE_1_CHECKER = {'reviews': [{'line': 'L1',
                                  'code': '45385',
                                  'verdict': 'agree',
                                  'correct_code': '45385',
                                  'correct_units': 1,
                                  'correct_modifiers': [],
                                  'correct_status': 'ready',
                                  'reason': 'The snare removal is documented.',
                                  'evidence': [{'quote': 'cold snare', 'page': 1}],
                                  'question': None},
                                 {'line': 'L2',
                                  'code': '45380',
                                  'verdict': 'agree',
                                  'correct_code': '45380',
                                  'correct_units': 1,
                                  'correct_modifiers': [],
                                  'correct_status': 'needs_answer',
                                  'reason': 'Supported as listed.',
                                  'evidence': [{'quote': 'cold snare', 'page': 1}],
                                  'question': None},
                                 {'line': 'L3',
                                  'code': '43239',
                                  'verdict': 'disagree',
                                  'correct_code': '43239',
                                  'correct_units': 1,
                                  'correct_modifiers': [],
                                  'correct_status': 'ready',
                                  'reason': 'The biopsy site is not stated.',
                                  'evidence': [{'quote': 'cold snare', 'page': 1}],
                                  'question': None},
                                 {'line': 'L4',
                                  'code': '43251',
                                  'verdict': 'agree',
                                  'correct_code': '43251',
                                  'correct_units': 1,
                                  'correct_modifiers': [],
                                  'correct_status': 'not_supported',
                                  'reason': 'Supported as listed.',
                                  'evidence': [{'quote': 'cold snare', 'page': 1}],
                                  'question': None}],
                     'missed_codes': [{'code': '45378',
                                       'units': 1,
                                       'modifiers': [],
                                       'status': 'ready',
                                       'reason': 'A diagnostic colonoscopy is documented.',
                                       'evidence': [{'quote': 'colonoscopy to the cecum', 'page': 1}],
                                       'question': None}],
                     'questions': [{'question': 'Which site was biopsied during the upper endoscopy?',
                                    'affects': ['43239']}]}


def synthetic_pdf() -> bytes:
    """A valid one-page PDF of three synthetic lines, built here byte for byte: the coding step never parses a PDF (it
    is sent as it was stored, studio.fable.document), so fixed bytes exercise the PDF request exactly as a generated
    file would, and stay the same wherever the suite runs."""
    lines = ('SYNTHETIC TEST DOCUMENT - FICTIONAL PATIENT - NOT FOR CLINICAL USE',
             'Colonoscopy to the cecum. One 6 mm sigmoid polyp was removed by cold snare.',
             'Release 2, R2-3: the request identity case.')
    stream = 'BT /F1 11 Tf 16 TL 56 740 Td ' + ' '.join(f'({line}) Tj T*' for line in lines) + ' ET'
    objects = ('<< /Type /Catalog /Pages 2 0 R >>',
               '<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
               '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> '
               '/Contents 5 0 R >>',
               '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',
               f'<< /Length {len(stream)} >>\nstream\n{stream}\nendstream')
    body, offsets = '%PDF-1.4\n', []
    for number, item in enumerate(objects, start=1):
        offsets.append(len(body))
        body += f'{number} 0 obj\n{item}\nendobj\n'
    xref = len(body)
    body += f'xref\n0 {len(objects) + 1}\n0000000000 65535 f \n' + ''.join(f'{at:010d} 00000 n \n' for at in offsets)
    body += f'trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n'
    return body.encode('ascii')


PDF = synthetic_pdf()
# The fixture's own identity: a change to synthetic_pdf fails here, before it can read as a changed request.
PDF_SHA256 = '094d41072aae677ca5c1c5cf2fa57a865c43fdb0350364105f063f9ddc790d23'

# Refutation round 1, item A: the normalisation the document step gives a text before the coder reads it
# (studio.fable.document, which lane D's Word changes edit beside: CRLF and CR line ends become LF, a leading
# byte-order mark is dropped, Unicode becomes NFC), reached by text files and a paste. The accented text also holds
# what NFC keeps and NFKC rewrites (cm², 10³ and the micro sign), so its pair tells NFC from NFKC too (refutation
# round 2, pins[3]).
LINES = ('SYNTHETIC NOTE', 'Procedure: colonoscopy to the cecum.',
         'Findings: one 6 mm polyp in the sigmoid colon, removed by cold snare.')
ACCENTED = ('SYNTHETIC NOTE: a caf\u00e9-au-lait macule on the flank, 2 cm\u00b2; WBC 6.4 x 10\u00b3/\u00b5L; '
            'one polyp removed by cold snare.')
# The other line boundaries str.splitlines knows - VT, FF, FS, GS, RS, NEL, U+2028, U+2029 - which canonical_text
# keeps as they are ('nothing else'): pdftotext ends each page with a form feed, Word's manual line break is VT
# (refutation round 2, pins[4]).
KEPT_BREAKS = '\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029'


def text_file(text: str, filename: str) -> dict:
    return {'data': text.encode('utf-8'), 'filename': filename, 'media_type': 'text/plain'}


# label -> the upload as the member made it, or {'paste': its text}. Item A's equal pins are what the normalisation
# does: the CRLF and CR files equal the LF one, the file with a BOM equals 'txt', the NFD file equals the NFC one (and
# neither equals what NFKC would give), and the CRLF paste equals 'paste'. 'txt-kept' keeps every other line boundary,
# so it equals no other case.
CASES = {
    'txt': {'data': TEXT_FILE, 'filename': 'n.txt', 'media_type': 'text/plain'},
    'paste': {'paste': PASTED},
    'pdf': {'data': PDF, 'filename': 'a.pdf', 'media_type': 'application/pdf'},
    'txt-lf': text_file('\n'.join(LINES) + '\n', 'lines.txt'),
    'txt-crlf': text_file('\r\n'.join(LINES) + '\r\n', 'lines.txt'),
    'txt-cr': text_file('\r'.join(LINES) + '\r', 'lines.txt'),
    'txt-kept': text_file(LINES[0] + '\x0c' + LINES[1] + KEPT_BREAKS + LINES[2] + '\x0c', 'lines.txt'),
    'txt-bom': {'data': b'\xef\xbb\xbf' + TEXT_FILE, 'filename': 'n.txt', 'media_type': 'text/plain'},
    'txt-nfc': text_file(unicodedata.normalize('NFC', ACCENTED), 'accent.txt'),
    'txt-nfd': text_file(unicodedata.normalize('NFD', ACCENTED), 'accent.txt'),
    'paste-crlf': {'paste': PASTED.replace('\n', '\r\n')},
}
# label -> each request the coder was sent, in order: (role, request.sha256, sha256 of the exact parameters, attempts).
# Release 1's at the coder's effort "high" (R2-33, D434): measured on release 1's commit 816045c7 (tree bc0729bb9596)
# with CPT_STUDIO_CODING_EFFORT=high, twice and independently (the lead's m1 and m2). At release 1's own "max" they
# were measured on the same tree by lane F (its PROOFS.md; item A's cases on 93c33dc1d's cpt-studio, exported
# read-only, in refutation round 1). A text request carries no base64, so its two hashes are equal.
RELEASE_1_REQUESTS = {
    'txt': (
        ('reader', '36229e881b0b7f5e7384ce73ab51fa90486a457a280b8de3206d852d539efb96',
         '36229e881b0b7f5e7384ce73ab51fa90486a457a280b8de3206d852d539efb96', 2),
        ('checker', '56fa9c972574f54683a5b2bf8dabd76598fc11d1d9855dc9a563f9d9422fb2a6',
         '56fa9c972574f54683a5b2bf8dabd76598fc11d1d9855dc9a563f9d9422fb2a6', 2),
    ),
    'paste': (
        ('reader', 'e97949fb43b854a1395f8b0b36b4e39fa8fa01ffa7053f6516161fcb0113c9ad',
         'e97949fb43b854a1395f8b0b36b4e39fa8fa01ffa7053f6516161fcb0113c9ad', 2),
        ('checker', '99642f7a9aa7cfb6172e656a2ab00707d36169d2b706f24b33b6bf5088380a77',
         '99642f7a9aa7cfb6172e656a2ab00707d36169d2b706f24b33b6bf5088380a77', 2),
    ),
    'pdf': (
        ('reader', '687b0ce0bf802f814ff6a0410e73fe02539918d9889665ca4289d9c5cd553316',
         '55f7a8b9fe9bad0e9420ce70f87903f1e51dae645d053c1be1ca283f5efee6ee', 2),
        ('checker', 'cfa16b98776a04b97fdc1ff5aff60c75d641f9d53754b79e5572df2aa35ced86',
         'e79755e33ef881cd402ab96c62d8d4726b422a9772517271cba402edd2938501', 2),
    ),
    'txt-lf': (
        ('reader', '88dfe4f6994754fd035bd2c3f3b95eb989d85ce7ae2d3846d1cd395d41b6afc0',
         '88dfe4f6994754fd035bd2c3f3b95eb989d85ce7ae2d3846d1cd395d41b6afc0', 2),
        ('checker', '1d2df021e52922b047a8a3ae7366c98015f227939be3c7b9574740c0974153f2',
         '1d2df021e52922b047a8a3ae7366c98015f227939be3c7b9574740c0974153f2', 2),
    ),
    'txt-crlf': (
        ('reader', '88dfe4f6994754fd035bd2c3f3b95eb989d85ce7ae2d3846d1cd395d41b6afc0',
         '88dfe4f6994754fd035bd2c3f3b95eb989d85ce7ae2d3846d1cd395d41b6afc0', 2),
        ('checker', '1d2df021e52922b047a8a3ae7366c98015f227939be3c7b9574740c0974153f2',
         '1d2df021e52922b047a8a3ae7366c98015f227939be3c7b9574740c0974153f2', 2),
    ),
    'txt-cr': (
        ('reader', '88dfe4f6994754fd035bd2c3f3b95eb989d85ce7ae2d3846d1cd395d41b6afc0',
         '88dfe4f6994754fd035bd2c3f3b95eb989d85ce7ae2d3846d1cd395d41b6afc0', 2),
        ('checker', '1d2df021e52922b047a8a3ae7366c98015f227939be3c7b9574740c0974153f2',
         '1d2df021e52922b047a8a3ae7366c98015f227939be3c7b9574740c0974153f2', 2),
    ),
    'txt-kept': (
        ('reader', '87c454dc9da59375dac11728007c68a7a2851872b64a5c92ad18f9a94d93dd9e',
         '87c454dc9da59375dac11728007c68a7a2851872b64a5c92ad18f9a94d93dd9e', 2),
        ('checker', '1d67ff9d3c2fd988c63cb67c6f92174d6cd27cc3a4514b80c6cfd0c64ce85406',
         '1d67ff9d3c2fd988c63cb67c6f92174d6cd27cc3a4514b80c6cfd0c64ce85406', 2),
    ),
    'txt-bom': (
        ('reader', '36229e881b0b7f5e7384ce73ab51fa90486a457a280b8de3206d852d539efb96',
         '36229e881b0b7f5e7384ce73ab51fa90486a457a280b8de3206d852d539efb96', 2),
        ('checker', '56fa9c972574f54683a5b2bf8dabd76598fc11d1d9855dc9a563f9d9422fb2a6',
         '56fa9c972574f54683a5b2bf8dabd76598fc11d1d9855dc9a563f9d9422fb2a6', 2),
    ),
    'txt-nfc': (
        ('reader', '4838c488b22fbdabf33baa37ad3fac243606ae70f1fd4eae5eee2e36235177fb',
         '4838c488b22fbdabf33baa37ad3fac243606ae70f1fd4eae5eee2e36235177fb', 2),
        ('checker', '1147b7d3b8f7f698aed3f2e9c84f67de2017a376ef7eb38651412a54e6c1ae84',
         '1147b7d3b8f7f698aed3f2e9c84f67de2017a376ef7eb38651412a54e6c1ae84', 2),
    ),
    'txt-nfd': (
        ('reader', '4838c488b22fbdabf33baa37ad3fac243606ae70f1fd4eae5eee2e36235177fb',
         '4838c488b22fbdabf33baa37ad3fac243606ae70f1fd4eae5eee2e36235177fb', 2),
        ('checker', '1147b7d3b8f7f698aed3f2e9c84f67de2017a376ef7eb38651412a54e6c1ae84',
         '1147b7d3b8f7f698aed3f2e9c84f67de2017a376ef7eb38651412a54e6c1ae84', 2),
    ),
    'paste-crlf': (
        ('reader', 'e97949fb43b854a1395f8b0b36b4e39fa8fa01ffa7053f6516161fcb0113c9ad',
         'e97949fb43b854a1395f8b0b36b4e39fa8fa01ffa7053f6516161fcb0113c9ad', 2),
        ('checker', '99642f7a9aa7cfb6172e656a2ab00707d36169d2b706f24b33b6bf5088380a77',
         '99642f7a9aa7cfb6172e656a2ab00707d36169d2b706f24b33b6bf5088380a77', 2),
    ),
}

# Refutation round 1, gates[2]: the HTTP requests the SDK builds for each request above, as the shipped LiveCoder
# makes them - the token count, then the send: each one's method and path, its anthropic-beta and anthropic-version
# headers (round 2, pins[0]), the same for every request, and per request (role, sha256 of the count's body, sha256 of
# the send's body). Release 1's at "high" (R2-33, D434), measured with the requests above (m1 and m2, on 816045c7's
# cpt-studio, the tree lane F measured them on at "max" as 93c33dc1d's, exported read-only), with requirements.txt's
# anthropic 2.11.0, httpx2 2.16.2 and pydantic 2.14.4. Both bodies carry the effort (the count's through
# client.COUNT_KEYS); the method, path and headers do not, and are release 1's at either effort.
COUNT_ON_THE_WIRE = ('POST /v1/messages/count_tokens', 'server-side-fallback-2026-07-01,token-counting-2024-11-01',
                     '2026-10-21')
SEND_ON_THE_WIRE = ('POST /v1/messages', 'server-side-fallback-2026-07-01', '2026-10-21')
RELEASE_1_WIRE = {
    'txt': (
        ('reader', 'f5f420c1ef1074146edb3f1a0e093319ded762e0dbf9804b2899314434ebd9b0',
         'a04d90cc3a0d51ed1ad6020f0b59640f2c09df0e1d0736c954acc2e9fac838c5'),
        ('checker', '04c2e21d5bd399476e94b52e8121ae5fed5bf2afc6905cb66ad792bb306e4564',
         '76c9a83e2eaf63bb90fb3f9f7a57de66c068c1653c4ba39539ad3cdf6c041170'),
    ),
    'paste': (
        ('reader', '507f1fbfa201bbdbf8713cf150bb6238db4aa6b63eecaecb40cc701b907ab307',
         'c33d7b2a862c7653e1fb6f26b86d3e06fae9cd51baf0c08fa3f5e6ed3ce0fdf6'),
        ('checker', 'f709a59e4d39eb9e0d1e3ddfe76a98b5375fe4a56c8326d794ab4ee4eeb91762',
         '3215c7339c71eb4c04a25ea809647db4eb95987411d062a821ba8db74d9225ab'),
    ),
    'pdf': (
        ('reader', '9aecfbedbc99f9aa5723bec51faba8a1446be7e98d842ab8e5686ea472e6113b',
         '67a7ca19049f2a660ff778bd87da52c55c384d825df8247eae843ac89e7b4ff0'),
        ('checker', 'd44a6e5732c84ffd10226beef04ad9e1f8f019da151efac7978f92e850fe04e8',
         'bc8dc935b166c17643192d8f11fbbd5ca794a720eeba0d61b97c9f38496b8f34'),
    ),
    'txt-lf': (
        ('reader', 'e895ae3a487228c651b75634ec9e37973acd1fce51d91681d97a007b8b13faba',
         'a85996dd7437209775831af937f52f7a643e29ca9551b698a4778f257a1a84fc'),
        ('checker', 'acd7e3a3e6eba97bdcb9dadace27f10fd0f076b756c83160ab54c86f69a8f953',
         '0f97c7f1cba4cbe17f9663f46007f394ba351a3702a2150466e342bd0fa9e1f2'),
    ),
    'txt-crlf': (
        ('reader', 'e895ae3a487228c651b75634ec9e37973acd1fce51d91681d97a007b8b13faba',
         'a85996dd7437209775831af937f52f7a643e29ca9551b698a4778f257a1a84fc'),
        ('checker', 'acd7e3a3e6eba97bdcb9dadace27f10fd0f076b756c83160ab54c86f69a8f953',
         '0f97c7f1cba4cbe17f9663f46007f394ba351a3702a2150466e342bd0fa9e1f2'),
    ),
    'txt-cr': (
        ('reader', 'e895ae3a487228c651b75634ec9e37973acd1fce51d91681d97a007b8b13faba',
         'a85996dd7437209775831af937f52f7a643e29ca9551b698a4778f257a1a84fc'),
        ('checker', 'acd7e3a3e6eba97bdcb9dadace27f10fd0f076b756c83160ab54c86f69a8f953',
         '0f97c7f1cba4cbe17f9663f46007f394ba351a3702a2150466e342bd0fa9e1f2'),
    ),
    'txt-kept': (
        ('reader', '2a789fda18a5945b36bfe09588dc0a1316826a4718f9662e1610bb091eb45020',
         '02b0ca155a0155d330791541d6a16416b6d99c5468e93a95a4e3c9165e1a7ead'),
        ('checker', '246129e9cf2cd98c52e052078a756c7963a154ac52b50494c50d61209b7dad3d',
         'f25d853c8da7fd318211a72ba7bb584361c6fd155711b79611adb6f668ab87d8'),
    ),
    'txt-bom': (
        ('reader', 'f5f420c1ef1074146edb3f1a0e093319ded762e0dbf9804b2899314434ebd9b0',
         'a04d90cc3a0d51ed1ad6020f0b59640f2c09df0e1d0736c954acc2e9fac838c5'),
        ('checker', '04c2e21d5bd399476e94b52e8121ae5fed5bf2afc6905cb66ad792bb306e4564',
         '76c9a83e2eaf63bb90fb3f9f7a57de66c068c1653c4ba39539ad3cdf6c041170'),
    ),
    'txt-nfc': (
        ('reader', '925a9decedfef735b6110e7b064ac227438f04b585b1f5b76839b4ecd4a51135',
         'caec197773abd36a839e8c313c577439cbad67ec8b5a53b78e3c6bf0659ef072'),
        ('checker', 'a7ef1895095a91dae938b276bbcef1588814a76d3fb32d5b204284032b6c5eb6',
         '1851068d818b4c20cc13f8ae777a9851736295b09a808b7dd10d0e1ef5f0a7fb'),
    ),
    'txt-nfd': (
        ('reader', '925a9decedfef735b6110e7b064ac227438f04b585b1f5b76839b4ecd4a51135',
         'caec197773abd36a839e8c313c577439cbad67ec8b5a53b78e3c6bf0659ef072'),
        ('checker', 'a7ef1895095a91dae938b276bbcef1588814a76d3fb32d5b204284032b6c5eb6',
         '1851068d818b4c20cc13f8ae777a9851736295b09a808b7dd10d0e1ef5f0a7fb'),
    ),
    'paste-crlf': (
        ('reader', '507f1fbfa201bbdbf8713cf150bb6238db4aa6b63eecaecb40cc701b907ab307',
         'c33d7b2a862c7653e1fb6f26b86d3e06fae9cd51baf0c08fa3f5e6ed3ce0fdf6'),
        ('checker', 'f709a59e4d39eb9e0d1e3ddfe76a98b5375fe4a56c8326d794ab4ee4eeb91762',
         '3215c7339c71eb4c04a25ea809647db4eb95987411d062a821ba8db74d9225ab'),
    ),
}
# A key no vendor would take, for the credentials loader this module replaces: no credentials file is read.
SYNTHETIC_CREDENTIALS = SimpleNamespace(api_key='synthetic-key-for-the-wire-pin-not-a-credential', workspace_id='')
# Release 1 sends the credentials' optional workspace as anthropic-workspace-id on the count and on the send
# (studio.fable.client: LiveCoder.client's default_headers, which anthropic 2.11.0 keeps on every request), so the wire
# pin runs each request without one and with this one (refutation round 2, pins[1]).
SYNTHETIC_WORKSPACE = 'wrkspc_synthetic_wire_pin'
WORKSPACE_CREDENTIALS = SimpleNamespace(api_key=SYNTHETIC_CREDENTIALS.api_key, workspace_id=SYNTHETIC_WORKSPACE)

# Specification 2.1: the files of the coding path that keep the blob ids they have at 9ee0c85be (the request's prompts,
# its pricing, the reading of its answer, the credentials it is sent with, the package's kinds, the client, and the
# decision rules). Release 3 (FEATURES-SPEC 2.1; the owner's decision D430, which changes what the coder is sent and how
# its answers are read): this is release 3's table, renamed from release 2's with its seven values as they were. A row
# changes, or is added (studio/fable/answers.py, studio/reference/icd10cm.py), on purpose under D430 and only in the
# commit that changes its file, with that file's pins; every row not changed keeps release 2's blob.
# Release 3 changes three of them on purpose, under the owner's D430 (release 3 specification 2.1),
# each row in the commit that changes its file: studio/fable/prompts.py (R3-6: the ICD-10-CM texts, release 2's texts
# kept byte for byte - tests/test_r3_dx_prompts.py compares them with release 2's pinned copy), studio/fable/result.py
# (R3-7) and studio/decisions.py (R3-9). Release 2's blob ids: prompts b353b913, result fc0ad228, decisions adf92a6c.
RELEASE_3_BLOBS = {
    # (lane A, refutation round 1, A-r1-idempotent-1: practice_context's corrected-date sentence, D-X-65 - pinned with
    # TheCoderIsToldTheCorrectedDateTests; every request of a round with no correction keeps its pin; it was 4837f763)
    # (lane A, phase A2: practice_context's found block, R3-12 and D-X-66 - pinned with TheDocumentSearchIsPinnedTests;
    # every request of a round with no found answer in force keeps its pin; it was f470d99a)
    # (lane A2, refutation round 1, guess-3 and compliance-1: the found block's question, passages and reading each on
    # one line, every run of white space one space - a value already on one line is written as it was, so no pinned
    # request's bytes move; it was 7727f555)
    # (lane DX fix, 2026-11-29: the lead's decisions-23 - the follow-up arm and its category sentence, D-X-122; the
    # release in force and the checker's reason for a less specific code, D-X-123's instruction half; the claim's
    # limit of four pointers, D-X-124; reader_instruction_dx and checker_instruction_dx's release block, D-X-123's
    # input half - every ICD-10-on request moves, re-measured twice with these pins; release 2's texts and every
    # flags-off request are as they were; it was 09469aa8)
    # (lane DX repair, 2026-11-29: the adversarial pass over decisions-23's fix - the follow-up arm bounded by the
    # Guidelines (not an exam done for a symptom; a current condition that is the reason for the exam first; no
    # personal history code for a malignancy found again at its former site), the category sentence the diagnoses'
    # and never the procedure codes', the checker's pointer differences that are a reason to disagree - every
    # ICD-10-on request moves again, re-measured twice with these pins; release 2's texts and every flags-off
    # request are as they were; it was 98a98283)
    # (lane DX principle fix, 2026-11-29: the lead's D-X-127 - the first-listed rule by principle, not by arms: the
    # reader's first-listed sentence, its arms and bounds, and its category sentence one principle, the checker's
    # pointer rule the same principle with D-X-122's coding sentence after it; the procedure-codes sentence, the
    # later rules, the checker's reason and its pointer latitude kept - every ICD-10-on request moves again,
    # re-measured twice with these pins; release 2's texts and every flags-off request are as they were; it was
    # f0ed31ea)
    # (lane DX principle repair, 2026-11-29: the focused pass over D-X-127, D-X-129 - gi-0, the procedure clause yields
    # to IV.A's precedence; other-0, the facts say whether what was treated is still under care while it heals or
    # recovers; other-1, the integral-sign rule yields where the classification or the Guidelines direct it, in both DX
    # texts and in principle wording only - every ICD-10-on request moves again, re-measured twice with these pins after
    # each part; release 2's texts and every flags-off request are as they were; it was 711e986a before this repair)
    # (release 3.2's instruction fixes, 2026-12-01, D-R32-T3 on this branch: the owner's trimmed sentences, one constant
    # each in both DX texts - fix 2 - the ask sentence in both DX texts, and the reader's documentation problems in the
    # checker's user text; fix 3 - the claim sentences, a paragraph of their own in both; fix 4 - the diagnosis
    # sentences in place of the reader's specificity sentence and after the checker's agreement sentence, and D-X-123's
    # merged clause out of both - every ICD-10-on coder request moves, re-measured twice with these pins after each fix;
    # release 2's texts and every flags-off request are as they were; it was 408828d7)
    # (release 3.2's round-1 repair, 2026-12-01, D-R32-T3 (d) as amended: the checker's agreement sentence loses
    # release 3's specificity clause, and the docstrings say the checker's problems block is the reader's documentation
    # problems as combine reads them - only the ICD-10-on checker's requests move, 60 rows, re-measured twice with
    # these pins; every reader, answer-step and flags-off request kept; it was 77864215)
    # (release 3.2's round-2 repair, 2026-12-01, D-R32-T3 (d) as amended again and (e): the checker's reason "more
    # specific than the document" and release 3's link rule - the reader's sentence and the checker's reason - leave
    # the DX texts - every ICD-10-on reader and checker request moves, 120 rows, re-measured twice with these pins;
    # every answer-step and flags-off request kept; it was 36eec565)
    # (release 3.2's D504 amendment, 2026-12-01, D-R32-T3 (a) as amended a third time: fix 2's sentence takes back
    # the two clauses the owner's trim cut - once the office has answered, or has nothing to add, decide and don't
    # ask again; a result not yet known is not a question - every ICD-10-on reader and checker request moves, 120
    # rows, re-measured twice with these pins; every answer-step and flags-off request kept; it was b902dd5e)
    # (release 3.2's round-3 repair, 2026-12-01, D-R32-T3 (a) as amended a fourth time: fix 2's sentence loses
    # "answered, or has " and ", or about a result not yet known" - the question released only once the
    # office has nothing to add, and no result a code depends on exempted - every ICD-10-on reader and checker
    # request moves, 120 rows, re-measured twice with these pins; every answer-step and flags-off request kept;
    # it was aa6d545a)
    # (release 3.2's round-3 repair, 2026-12-01, D-R32-T3 as amended a fourth time, and D-X-127: the
    # procedure-codes sentence loses its payer clause in both DX texts - every ICD-10-on reader and checker
    # request moves, 120 rows, re-measured twice with these pins; every answer-step and flags-off request kept;
    # it was b02c82d2)
    # (release 3.2's link sentence, 2026-12-01, D-R32-T3 as amended a fifth time, the lead's D507: a link a guideline
    # requires the provider to document is coded only when the provider documents it, the sentence right after the
    # diagnosis sentences in both DX texts - every ICD-10-on reader and checker request moves, 120 rows, re-measured
    # twice with these pins; every answer-step and flags-off request kept; it was 4740b2d8)
    # (release 3.2's merged fix, refutation round 1 repair, 2026-12-01, D-R32-T3 as amended a sixth time, the
    # lead's D510: the link sentence loses " between two conditions" in both DX texts, F-r1-0-1 and F-r1-2-0, its
    # docstring and comments saying what it reaches - every ICD-10-on reader and checker request moves, 120
    # rows, re-measured twice with these pins; every answer-step and flags-off request kept; it was 0160d8a1)
    # (release 3.2's final fix, 2026-12-02, D-R32-T3 as amended a seventh time, the lead's D511 (1): the link
    # sentence loses "; otherwise ask" in both DX texts, F-r1-2-3 and F-r1-2-2, its docstring and comments
    # saying what it reaches and that its ask is _ASK's - every ICD-10-on reader and checker request moves, 120
    # rows, re-measured twice with these pins; every answer-step and flags-off request kept; it was 076a8453)
    # (release 3.2's final fix, 2026-12-02, D-R32-T3 as amended a seventh time, the lead's D511 (2):
    # READER_SYSTEM_DX's needs_answer meaning gains ", until the office has nothing to add", F-r1-0-3;
    # READER_SYSTEM, release 2's, unchanged - every ICD-10-on reader request moves, 60 rows, and no checker
    # request, re-measured twice with these pins; every answer-step and flags-off request kept; it was 0145c6b4)
    # (release 4.1's instruction fixes, 2026-12-03, D-R41-1 to D-R41-3, the lead's D564: READER_SYSTEM_DX's "List each
    # code once." becomes the site-line sentence, and the bilateral and interpretation sentences are a paragraph of
    # their own after the claim paragraph in both DX texts; release 2's texts unchanged - every ICD-10-on reader and
    # checker request moves, 120 rows, re-measured twice with these pins in two fresh processes on two test
    # databases, equal value for value; every answer-step and flags-off request kept; it was d3dcba04)
    # (release 4.1's ICD-10 follow-up, 2026-12-03, the lead's D569 on the owner's D568: READER_SYSTEM_DX's "diagnoses"
    # shape gains the index_entry line - every ICD-10-on reader request moves (60 rows), and with ICD10=checker every
    # checker request too (26 rows; 86 values in all), told the official text studio.reference.icd10cm_official retrieves (the
    # guidelines of the release in force; the tables' notes and Index entries where the archive is installed, never
    # here); re-measured twice in two fresh processes on two test databases, equal value for value; every answer-step,
    # ICD10=on checker and flags-off request kept; it was dbd2967a)
    # (REPAIR-1 of release 4.1, 2026-12-03, the lead's D592 after the mandatory refutation: the index_entry line out of
    # READER_SYSTEM_DX's "diagnoses" shape again, the Index lookup deferred - every ICD-10-on reader request back to its
    # classes-1-3 value (60 rows, equal to 5c3428d74's pins value for value), and with ICD10=checker every checker
    # request moves (26 rows), its official block's heading naming the guidelines alone, as it now does where no
    # archive is installed (INST-2); re-measured twice in two fresh processes on two test databases, equal value for
    # value; every answer-step, ICD10=on checker and flags-off request kept; it was 4f4046a8)
    # (REPAIR-1, 2026-12-03, D-R41-1 as amended after the refutation, OVR-1 and OVR-2: READER_SYSTEM_DX's site sentence
    # narrowed by principle - a line per site only where one unit of the code covers one site; a code whose unit can
    # cover several sites stays one line, and a procedure done on both sides whose code takes the bilateral modifier is
    # listed as _BILATERAL says - every ICD-10-on reader request moves (60 rows), no checker request; re-measured twice
    # in two fresh processes on two test databases (c3a, c3b), equal value for value; every answer-step, checker and
    # flags-off request kept; it was 3e075e5f)
    # (REPAIR-2, 2026-12-03, D-R41-2 as amended by the lead's D597 after round 2 of the refutation, SENT-1: the bilateral
    # sentence gains its pairing - each unit of the bilateral line one site done on both sides, never more units than
    # such sites, a site done on one side only a line of its own - in both DX texts: every ICD-10-on reader and checker
    # request moves (82 values each, the with-archive pins among them); re-measured twice in two fresh processes on
    # two test databases (r2a, r2b), equal value for value; every answer-step and flags-off request kept; it was
    # d538fcd0)
    # (REPAIR-3, 2026-12-03, D-R41-2 as restated by the lead's D601 after the re-check of the second repair, R2C-1: the
    # bilateral sentence's units count what the code counts, each one done on both sides, the structures one unit
    # covers on a side counting as one - no longer sites; every ICD-10-on reader and checker request moves again (82
    # values each), re-measured twice in two fresh processes on two test databases (r3a, r3b), equal value for value;
    # every answer-step and flags-off request kept; it was 334ccea5)
    # (REPAIR-4, 2026-12-03, the lead's D604 - D601's fallback: D-R41-1 and D-R41-2 reverted for release 4.1, both DX
    # texts main's but for D-R41-3's paragraph; every ICD-10-on reader and checker request moves again (82 values each),
    # re-measured twice in two fresh processes on two test databases (r4a, r4b), equal value for value; every
    # answer-step and flags-off request kept; it was 3ebd5a4b)
    # (the anesthesia build's S2, 2026-12-17, ruling R1 on the owner's D960: READER_SYSTEM_ANES and CHECKER_SYSTEM_ANES,
    # each the DX text rebuilt by checked replacement at import, and the output contract they give - appended at the
    # module's end, the DX texts, release 2's and every constant they read unchanged (tests/test_anesthesia_prompts.py
    # holds their sha256 as measured before): no pinned request moves; it was f79d59b5)
    # (S2's clinical refutation, 2026-12-17, the lead's decisions: both anesthesia texts amended by checked replacement
    # before any paid read - still anesthesia@1 - and the provider's assistant value written out; the DX texts, release
    # 2's and every shared constant byte-identical: only ANESTHESIA_ON_REQUESTS and ANESTHESIA_CHECKER_REQUESTS move,
    # re-measured; it was 75dff84f)
    # (S2's second clinical refutation, 2026-12-17, the lead's Clarification 2: both anesthesia texts amended again by
    # checked replacement before any paid read - still anesthesia@1 -: any trainee's part among A5's facts the office
    # answers and no trainee's provider value (R2-CLIN-3), the code chosen from the procedure done and where, which
    # the note of the procedure may show (R2-CLIN-4), and minutes null on a line not paid by time; the DX texts,
    # release 2's and every shared constant byte-identical: only ANESTHESIA_ON_REQUESTS and
    # ANESTHESIA_CHECKER_REQUESTS move, re-measured; it was 0e228abc)
    # (S2's third clinical re-attack, 2026-12-17, R3-CLIN-1, the lead's D1057: both anesthesia texts amended by
    # checked replacement of the second repair's words - the direction facts one named set, in full once in each
    # text (A5), referred to whole by the reader's needs_answer meaning and the checker's pricing-modifier check;
    # still anesthesia@1 by his decision -; the DX texts, release 2's and every shared constant byte-identical: only
    # ANESTHESIA_ON_REQUESTS and ANESTHESIA_CHECKER_REQUESTS move, re-measured; it was 15d007d4)
    # (S2's fourth repair, 2026-12-17, the lead's decisions: both anesthesia texts amended by checked replacement
    # of the third repair's words - A8's last sentence names the section markers' words exactly as the texts'
    # marker formats write them, read from the marker constants (D1060), and the reader's A3 loses its example
    # (R4-CLIN-4); still anesthesia@1 by his decision -; the DX texts, release 2's and every shared constant
    # byte-identical: only ANESTHESIA_ON_REQUESTS and ANESTHESIA_CHECKER_REQUESTS move, re-measured; it was
    # 78dd251d)
    # (S2's fifth repair, 2026-12-18, the lead's D1072 - the rulings' Clarification 4: both anesthesia texts amended
    # by checked replacement of the fourth repair's words - A8's last sentence also names the shared section
    # reader's other marker-like leads, "Diagnosis" followed by a line label or a number, a longer word that
    # begins with a section marker's word and is followed by a line label, and a section marker's word after a
    # list letter or any other mark (R5-CLIN-2); still anesthesia@1 until the first install -; the DX texts,
    # release 2's and every shared constant byte-identical: only ANESTHESIA_ON_REQUESTS and
    # ANESTHESIA_CHECKER_REQUESTS move, re-measured; it was 71227b2d)
    # (S2's sixth repair, 2026-12-18, the lead's D1088 - the rulings' Clarification 5: both anesthesia texts amended
    # by one checked replacement of the fifth repair's words - A8's last sentence states a principle, not a list
    # of lead forms: every analysis line a full sentence that begins with an ordinary word, never a heading or a
    # label, and no line begun with a section marker's word or with "Diagnosis", in any letter case and after
    # any mark, unless it is that marker (R6-CLIN-1 and R6-CLIN-2); still anesthesia@1 until the first install -;
    # the DX texts, release 2's and every shared constant byte-identical: only ANESTHESIA_ON_REQUESTS and
    # ANESTHESIA_CHECKER_REQUESTS move, re-measured; it was 139a53e4)
    # (S2's seventh repair, 2026-12-18, the lead's D1093 - the rulings' Clarification 6: both anesthesia texts
    # amended by one checked replacement of the sixth repair's words - A8's principle gains back the fifth
    # repair's longer-word clause: no line begun with a section marker's word, with a longer word that begins
    # with one, or with "Diagnosis", in any letter case and after any mark, unless it is that marker
    # (R7-CLIN-1); still anesthesia@1 until the first install -; the DX texts, release 2's and every shared
    # constant byte-identical: only ANESTHESIA_ON_REQUESTS and ANESTHESIA_CHECKER_REQUESTS move, re-measured;
    # it was 86ec4e37)
    # (S2's eighth repair, 2026-12-18, the lead's D1096 - the rulings' Clarification 7: both anesthesia texts
    # amended by one checked replacement of the seventh repair's words - A8's principle speaks of analysis
    # lines only, "no analysis line begins" where it said "no line begins", so read literally it no longer
    # covers the final JSON's own keys; still anesthesia@1 until the first install -; the DX texts, release
    # 2's and every shared constant byte-identical: only ANESTHESIA_ON_REQUESTS and
    # ANESTHESIA_CHECKER_REQUESTS move, re-measured; it was b8b616de)
    # (S8's repair, 2026-12-20, the lead's D1176 (6) - the rulings' Clarification 11: both anesthesia texts
    # amended by one checked replacement of the eighth repair's words in each - neuraxial labor analgesia's
    # time stated once, after A3's rule in the reader and after the time check's in the checker; still
    # anesthesia@1 until the first install -; the DX texts, release 2's and every shared constant
    # byte-identical: only ANESTHESIA_ON_REQUESTS and ANESTHESIA_CHECKER_REQUESTS move, re-measured; it
    # was bb25caa6)
    'studio/fable/prompts.py': '1e05901a8b70856ebf7a0ed00aaad7d8fc5891ea',
    'studio/fable/pricing.py': 'bbb4d81e4fabec01d592d5859a403677e49b417f',
    # (lane C, refutation round 3, 2026-11-28: D-X-83's normalizations built out - the line read as written and
    # folded, its parts after another line break, the list lead, the review order, END after a diagnosis section - no
    # request's bytes move, the F2 pins unchanged; it was de78256e742906b7 after refutation round 2's fail-closed
    # reader, 6257018c6577cd12 before it, and d72d014b4eed5070 before refutation round 1's emphasis and dotted-code
    # reading and the console's lists with a round's diagnoses)
    # (lane CF, 2026-11-29: the lead's D-X-134 - in a round whose diagnosis sections cannot be read exactly, a D line
    # the reader ruled not_supported stays not_supported and every other D and E line goes to needs_review as before,
    # _unread_status; the marker-like reading unchanged; the reader's and the checker's requests are built before the
    # combination and never read it, so no coder request's bytes move and no pin moves; the answer step's finder and
    # answer checker are given each affected line's status (answers._lines), so their requests move, by design, in such
    # a round whose askable question names a D line the reader ruled not_supported (not_supported where it was
    # needs_review) - no pinned request is such a round, and the paid judge's template pins read only those requests'
    # system text and parameters; it was dce028d5d144b5f7)
    # (lane CF repair, 2026-11-29: the adversarial pass over D-X-134, clinical-0 - that keep holds only where the
    # reader's own reply read exactly (reader_sections_read); where the reader's is the reply that cannot be read, its
    # line is what an exact read makes it, not_supported only where an exact agreement holds it; still no coder
    # request's bytes move and no pin moves; the finder's and the answer checker's requests of the shape above move
    # only where the line ends not_supported - a reader-unread round's line an exact read sends to a person is
    # listed needs_review again, as at dce028d5d144b5f7; it was 4767e21bbbd4f1cc)
    # (lane CF repair, 2026-11-29: two docstrings of that repair made exact - diagnosis_sections_read's and
    # _unread_status's -, the code unchanged: its syntax tree without docstrings is 4f68eb72's; it was
    # 4f68eb726f85b844)
    # (release 3.2 fix 1, 2026-12-01: D-R32-1 - in a round coded with ICD-10 on, a ready line holds when a review of it
    # states another correct_* field or a question of the round names it, a not_supported line goes to a person when an
    # agreeing review supports that very code, CPT Studio's sentence where the check agreed; the reader's and the
    # checker's requests are built before the combination and never read it, so no coder request's bytes move and no
    # pin moves; the answer step's finder and answer checker are given each affected line's status and its second
    # check's reason (answers._lines), so their requests move, by design, in a round whose askable question names a
    # line D-R32-1 holds (needs_review where it was ready) - no pinned request is such a round; with ICD-10 off the
    # combination is release 2's (tests/test_r3_dx_parity.py); it was ee723c060ca860c7)
    # (release 3.2 fix 5, 2026-12-01: D-R32-5 - the official list's reading of the stored D rows, list_reading over every
    # state of the lists, diagnosis_corrections and checked_diagnoses, which studio.jobs calls after the combination;
    # combine is unchanged and no coder request reads them, so no coder request's bytes move and no pin moves; the
    # answer step's finder and answer checker are given each affected line's code and status (answers._lines), so
    # their requests move, by design, in a round whose askable question names a D line D-R32-5 holds or corrects -
    # no pinned request is such a round; it was 6d89ed82af91ac3a)
    # (release 3.2 fix 6, 2026-12-01: D-R32-6 - one dispute, one hold: in a round coded with ICD-10 on whose diagnosis
    # sections read exactly, a ready line held only by a disagreement its diagnosis disputes already carry is ready
    # again; no coder request's bytes move and no pin moves; the answer step's requests never list such a line, which no
    # question names; it was 23effcbc0701bdf5)
    # (release 3.2 logic fixes, refutation round 1 repair, 2026-12-01: D-R32-6 as amended - a diagnosis is disputed only
    # while the round holds it for a person, needs_review and a decision recordable on it (studio.state.decidable_code,
    # imported where it is read), L-r1-0-0; it only narrows the release toward ready; no coder request's bytes move and no
    # pin moves; it was c71f222e712d73bd)
    # (release 3.2 logic fixes, refutation round 1 repair, 2026-12-01: D-R32-6 as amended - a disputed line explains a
    # pointer difference only where one list leaves it out, L-r1-0-1, and an empty pointer list of the check's is never
    # carried, L-r1-0-3; it only narrows the release toward ready; no coder request's bytes move and no pin moves; it was
    # 26b72808b2be6a93)
    # (release 3.2 logic fixes, refutation round 1 repair, 2026-12-01: D-R32-1 (a) and D-R32-6 as amended - a question a
    # review of a line writes on itself, or a reference to one, holds a ready line and blocks the release, L-r1-0-4 and
    # L-r1-0-2; it only holds; no coder request's bytes move and no pin moves; the answer step's requests move only in a
    # round whose askable question names a line this holds - no pinned request is such a round; it was b6b5281711c84fe8)
    # (release 3.2 logic fixes, refutation round 1 repair, 2026-12-01: D-R32-1 (d) as amended - the second check shows the
    # contrary agreeing review only on a line D-R32-1 (a) or (b) holds; every other line shows what release 3 shows, so
    # fix 1's note above holds as written: the answer step's requests move only in a round whose askable question names a
    # line D-R32-1 holds, L-r1-1-0; no coder request's bytes move and no pin moves; it was 2716b8ab3eff228b)
    # (release 3.2 logic fixes, refutation round 2 repair, 2026-12-01: D-R32-1 (a) and D-R32-6 as amended - a reference
    # a line writes on itself that names no question (an id naming none, an item of question_ids naming nothing, a
    # diagnosis's question in a shape no question has) holds the ready line and blocks the release, as the same reference
    # on its review does, L-r2-0-0; it only holds; no coder request's bytes move and no pin moves; the answer step's
    # requests move only in a round whose askable question names a line this holds - no pinned request is such a round;
    # it was a5fe9effb8d559cb)
    # (release 3.2 logic fixes, refutation round 2 repair, 2026-12-01: D-R32-6 as amended - the reader's pointers name
    # only its own D lines, so an E label it writes names no diagnosis and is never carried, L-r2-0-1; it only narrows the
    # release toward ready; no coder request's bytes move and no pin moves; it was 74be35b1caa95aef)
    # (release 3.2 logic fixes, refutation round 2 repair, 2026-12-01: D-R32-5 (b) as amended - unplaced_diagnosis_reviews
    # places a D row that took the second check's code by the code it listed, as the combination placed its reviews, so the
    # page, the draft PDF and record.json no longer show such a line's own review as a note tied to no line, L-r2-1-0; no
    # status moves; no coder request's bytes move and no pin moves; it was 2fd9f3884f0eb624)
    # (release 3.2's instruction fixes, 2026-12-01, D-R32-T3 (b) on this branch: listing with diagnoses gains
    # 'problems', the reader's documentation problems as combine reads them, for the checker's user text - every
    # ICD-10-on checker request moves with fix 2's pins; the listing without diagnoses, which a round coded with ICD-10
    # off is given, is release 2's; it was ee723c06)
    # (release 3.2's merged fix F, 2026-12-01: the logic fixes' file (947b668a, D-R32-1, D-R32-5, D-R32-6 and their two
    # repair rounds) and the instruction fixes' (535e293e, D-R32-T3 (b): listing's 'problems') merged into one file,
    # their hunks apart, and re-measured on the merged tree with git hash-object - neither side's pin; the instruction
    # fixes' 'problems' moves every ICD-10-on checker request with fix 2's pins, the logic fixes move no coder request,
    # the request pins re-measured on the merged tree; it was 947b668a on the logic branch and 535e293e on the
    # instruction branch)
    # (release 3.2's merged fix, refutation round 1 repair, 2026-12-01: D-R32-5 (b) as amended - a line takes the
    # second check's code only when every review of it gives correct_status exactly ready, never needs_answer, a code
    # the second check did not decide, F-r1-0-0; it only narrows the adoption; no coder request's bytes move and no pin
    # moves; the answer step's requests move only in a round whose askable question names a D line that now keeps the
    # code listed - no pinned request is such a round; it was 60144f8e)
    # (release 3.2's merged fix, refutation round 1 repair, 2026-12-01: D-R32-1 (a) as amended - a question of the
    # round that names no line holds every line the reader listed ready, code and diagnosis lines alike, and D-R32-6
    # releases none of them while it is open, F-r1-0-2; it only holds; no coder request's bytes move and no pin moves;
    # the answer step's requests move only in a round whose askable question names a line this holds - no pinned
    # request is such a round; it was 8624b221)
    # (release 3.2's merged fix, refutation round 2 repair, 2026-12-01: D-R32-5 (b) as amended again - a line takes the
    # second check's code only when no review of it writes a question, or a reference to one, on itself: its code then
    # depends on a question still open, F-r2-0-1; it only narrows the adoption; no coder request's bytes move and no pin
    # moves; the answer step's requests move only in a round whose askable question names a D line that now keeps the
    # code listed - no pinned request is such a round; it was 88e7b7a6)
    # (release 3.2's merged fix, refutation round 2 repair, 2026-12-01: D-R32-1 (a) as amended again - a question a
    # review names by an id, or writes on itself with one, is not a question that names no line even when its stored
    # lines are empty (a review placed nowhere adds no line), so it holds no line by itself and the review holds what
    # D-X-52 lets it reach, F-r2-0-0; it narrows round 1's hold to its words - every line it moves toward ready, F
    # before round 1 left ready too; no coder request's bytes move and no pin moves; the answer step's requests move
    # only in a round whose askable question names a line this releases - none can: a question naming a line holds it;
    # it was 2bd1bef5)
    # (release 3.2's final fix, its refutation repair, 2026-12-02: D-R32-1 (a) as amended by the lead's D519 - a
    # question the reader writes that names no line holds every line the reader listed ready, whatever review names
    # it, round 2's exception left to every other question; it only holds; no coder request's bytes move and no pin
    # moves; the answer step's requests move only in a round whose askable question names a line this holds - no
    # pinned request is such a round; it was 70ca71d0)
    # (release 3.2's final fix, its refutation repair, 2026-12-02: D-R32-5 (b) as amended by the lead's D519 - "a
    # correction is never adopted on a line the round asks about": asked_about gives the lines the reader listed that
    # combine's asks() holds, by combine's own code (its body now _combination; combine's dict unchanged, nothing
    # stored), and diagnosis_corrections and checked_diagnoses take them and adopt on none, nothing when given no list;
    # it only narrows the adoption; no coder request's bytes move and no pin moves; the answer step's requests move
    # only in a round whose askable question names a D line that now keeps the code listed - no pinned request is such
    # a round; it was 078fedaa)
    # (the anesthesia build's S2, 2026-12-17, ruling R1 on the owner's D960: anesthesia_block, the lenient reading of
    # a line's anesthesia block, and combine's and listing's ``anesthesia``, read only in a round marked anesthesia@1 -
    # without it every function reads as before (tests/test_anesthesia_result.py); no coder request's bytes move and no
    # pin moves; it was 48d05bc1)
    # (S2's clinical refutation, S2-CLIN-1, 2026-12-17: an unread anesthesia block holds a ready line alone and keeps
    # every other status - combine with ``anesthesia`` only; no coder request's bytes move and no pin moves; it was
    # 3ca9fca5)
    # (S2's clinical refutation, S2-CLIN-4, 2026-12-17: anesthesia_block reads minutes written as ASCII digits as their
    # whole number - read only in an anesthesia round; no coder request's bytes move and no pin moves; it was 107ac82c,
    # then de6294a6 with a second, equal _DIGITS, taken out again)
    # (S2's second clinical refutation, R2-CLIN-1 and R2-CLIN-2, 2026-12-17, the lead's Clarification 2: in an
    # anesthesia round a waiting line stays waiting whatever the second check says, a missed code listed needs_answer
    # among them, and a round that asked the office nothing holds them for a person (DIRECTION_UNASKED) - combine with
    # ``anesthesia`` only; no coder request's bytes move and no pin moves; it was 4d5da3e6)
    # (S2's third clinical re-attack, R3-CLIN-3, 2026-12-17, the lead's D1057: an anesthesia round's waiting rule
    # applied after every rule a DX round applies, so its diagnoses, every line not waiting and every question of the
    # reader's or the checker's are a DX round's given the same reads - a waiting line no question names asked about by
    # CPT Studio's own question, never by a review's own text -, and asked_about and combine read it alike; combine with
    # ``anesthesia`` only; no coder request's bytes move and no pin moves; it was 15b65084)
    # (S2's third clinical re-attack, R3-CLIN-4, 2026-12-17, the lead's D1057: combine's ``answered`` - whether the
    # office had answered anything when the round was made, studio.jobs passing its context's answers - and the
    # never-asked hold only when it had not; an answered round's waiting line no question names waits on CPT Studio's
    # own question as in a DX round; read with ``anesthesia`` only; no coder request's bytes move and no pin moves; it
    # was 4caa173f)
    # (S2's fourth repair, R4-CLIN-1, 2026-12-17, the lead's decision: a waiting line is a needs_answer row, so the DX
    # round's fallback applies to it - the question its own review writes on itself with no id, when no question names
    # the line and the text is none of the round's questions yet, asked about it as a question of the checker's after
    # the DX round's questions, and counted by the never-asked hold; combine with ``anesthesia`` only; no coder
    # request's bytes move and no pin moves; it was 2daed2a2)
    # (S2's fourth repair, R4-CLIN-2, 2026-12-17, the lead's decision: the never-asked hold drops only the questions
    # about the waiting lines it holds, and nothing else - a D or E line SECTIONS_UNREAD moved off needs_answer keeping
    # the question the DX round of the same reads asks; combine with ``anesthesia`` only; no coder request's bytes move
    # and no pin moves; it was 20a7b201)
    # (S2's fourth repair, R4-CLIN-3, 2026-12-17, the lead's decision - the build plan's S5 floor, brought forward: in a
    # round made before any office answer, a time line - the kind its own block declares, never its code - that the DX
    # reading leaves ready or needs_review waits for the office as a waiting line does, a person deciding it in a round
    # that asked nothing; combine with ``anesthesia`` only; no coder request's bytes move and no pin moves; it was
    # 0c19ce7f)
    # (S2's fifth repair, R5-CLIN-1, 2026-12-18, the lead's D1072 - the rulings' Clarification 4: the round-1 floor
    # reads a time line's kind from its block as written - an object whose "kind" is exactly 'time' - whether or not the
    # rest of the block reads, so a near miss that declares a time line waits as one that reads does; a block that
    # cannot be read at all keeps the unread block's rule; combine with ``anesthesia`` only; no coder request's bytes
    # move and no pin moves; it was f14424d0)
    # (S2's sixth repair, R6-CLIN-3, 2026-12-18, the lead's D1088 - the rulings' Clarification 5: CPT Studio's own
    # question for a waiting line, asked by an anesthesia round's waiting rule, is always its own question naming
    # only that line (_Questions.apart) - never folded into a question with the same words, and none folded into
    # it; every other question merges as before; combine with ``anesthesia`` only; no coder request's bytes move
    # and no pin moves; it was f00f4a7f)
    # (S2's seventh repair, R7-CLIN-2 with R6-CLIN-3, 2026-12-18, the lead's D1093 - the rulings' Clarification 6:
    # CPT Studio's own questions merge only with each other (_Questions.studio, in place of _Questions.apart) - two
    # waiting lines of one code named by one question again, as before the sixth repair - and never with a
    # question of the reader's or the checker's, in either direction; the DX round's fallback merges as before;
    # combine with ``anesthesia`` only; no coder request's bytes move and no pin moves; it was 10759bf8)
    # (S2's eighth repair, 2026-12-18, the lead's D1096 - the rulings' Clarification 7: in an anesthesia round a
    # final answer that lacks a key its form requires - the form read from the anesthesia texts at import - is
    # read as that part unread, never as nothing there: a gap in the diagnosis part reads the diagnoses as unread
    # sections do (form_reads; citations' form_read), and any gap sends every ready line to needs_review with
    # CPT Studio's reason, the gap in the problems; a block that lacks a field, or a procedure its page, reads
    # no more; combine with ``anesthesia`` only - every other round, and a key present and empty, read as
    # before; no coder request's bytes move and no pin moves; it was c7e72679)
    # (S2's ninth repair, R9-1, 2026-12-18, the lead's D1103 - the rulings' Clarification 8: a gap never makes a
    # readable review disappear - a gap of the checker's alone in its diagnosis part, in a round whose sections read
    # exactly, leaves form_reads' reader_read False, so each D line takes the status the round's reading of what is
    # there gives it, never less review; combine with ``anesthesia`` only; no coder request's bytes move and no pin
    # moves; it was fdac42ec)
    # (S2's ninth repair, R9-4, 2026-12-18, the lead's D1103: each line's anesthesia block key is required, so a
    # block written under another key, or left out, is a gap, named in place of its 'as written' line; combine with
    # ``anesthesia`` only; no coder request's bytes move and no pin moves; it was ec73c8d2)
    # (S2's ninth repair, R9-5, 2026-12-18, the lead's D1103: a value that is neither a list nor null where the
    # anesthesia form gives a list of objects is a gap, GAP_LIST, never walked as a list of one; combine with
    # ``anesthesia`` only; no coder request's bytes move and no pin moves; it was 664c5eab)
    # (S2's tenth repair, R10-1, 2026-12-18, the lead's D1105 - the rulings' Clarification 9: in an anesthesia round
    # the sections are read past the gaps - a marker naming a line a named gap took away is the gap's, never an
    # unplaced marker (round_reads, gap_lines; diagnosis_sections_read's, reader_sections_read's and citations'
    # ``taken``, given only in an anesthesia round); without it every function reads as before; no coder request's
    # bytes move and no pin moves; it was 1c65f87b)
    # (S2's tenth repair, R10-2, 2026-12-18, the lead's D1105 - the rulings' Clarification 9: in an anesthesia round
    # every value present in a shape the anesthesia form does not give its key is a gap, GAP_TEXT, GAP_NUMBER,
    # GAP_LIST or GAP_OBJECT, as a missing key is, and what a review states so written states nothing (_said's
    # ``shapes``); combine with ``anesthesia`` only; no coder request's bytes move and no pin moves; it was b6ecd3d8)
    # (S2's eleventh repair, R11-1, 2026-12-18, the lead's D1108 - the rulings' Clarification 10: in an anesthesia
    # round a list a gap broke has lost its places from the first item the gap took on - a marker naming that item's
    # line or any later one that no line places is the gap's (GapLines.takes, _taken_place; ``taken``, given only in
    # an anesthesia round); without it every function reads as before; no coder request's bytes move and no pin
    # moves; it was f6b1f25f)
    # (S2's eleventh repair, R11-2, 2026-12-18, the lead's D1108 - the rulings' Clarification 10: in an anesthesia
    # round each item of a list of words the form gives that is not text is a gap where it stands, GAP_TEXT, what reads
    # of it reading as before; checked at import that the forms give such lists text alone; combine with
    # ``anesthesia`` only; no coder request's bytes move and no pin moves; it was e7db5ac2)
    # (S2's eleventh repair, R11-3, 2026-12-18, the lead's D1108 - the rulings' Clarification 10: in an anesthesia
    # round a line's block is walked as any object of the form is - a field it leaves out a gap, GAP_KEY, a value in
    # another shape a gap where it stands, minutes written as digits stored as their number with the gap named - while
    # it keeps its own reading (anesthesia_block, unchanged); combine with ``anesthesia`` only; no coder request's
    # bytes move and no pin moves; it was c5619f32)
    # (the anesthesia build's S5, item 3, 2026-12-18 - the plan's section 5: in an anesthesia round a review's
    # correct_modifiers is compared with its line's in order, not as a multiset (_said's ``ordered``); combine with
    # ``anesthesia`` only; no coder request's bytes move and no pin moves; it was 0640025c)
    # (the anesthesia build's S5, item 1, 2026-12-18 - the plan's section 6: in an anesthesia round each line's block
    # is checked - its times, its minutes against its segments, a time line's units and minutes, another line's
    # minutes, its date against the round's date of service (combine's ``service_date``) - a ready line failing one
    # held with CPT Studio's reason, nothing else of it changed; combine with ``anesthesia`` only; no coder request's
    # bytes move and no pin moves; it was 05a957af)
    # (the anesthesia build's S5, item 1, 2026-12-18 - the plan's section 6, its last three: across an anesthesia
    # round's lines not ruled not_supported, one primary time line per provider, an add-on naming a listed primary and
    # one code on two providers' time lines with equal minutes, a ready line failing one held with CPT Studio's reason;
    # combine with ``anesthesia`` only; no coder request's bytes move and no pin moves; it was 288e7ece)
    # (the anesthesia build's S5, item 2, 2026-12-18 - the plan's section 5: in an anesthesia round a review placed on a
    # line stating other minutes, segments, kind, provider or add_on_to in its correct_anesthesia holds a ready line,
    # read leniently and kept out of the form's gaps; combine with ``anesthesia`` only; no coder request's bytes move
    # and no pin moves; it was 4e4e23f7)
    # (the anesthesia build's S6, 2026-12-19 - the plan's section 5: in an anesthesia round a reader line's second check
    # also keeps the anesthesia details its shown review states, read whole as a line's block is, for the page alone;
    # combine with ``anesthesia`` only; no coder request's bytes move and no pin moves; it was aadbf166)
    # (S8's repair, 2026-12-20, the lead's D1176 - the rulings' Clarification 11: in an anesthesia round the
    # floor holds every line whose own modifiers carry a pricing modifier resting on the direction facts, and
    # in an answered one releases a line only when the previous round's questions that concern it have an
    # answer (prior_round, read by studio.jobs); ordered modifiers read the first and the last in place; the
    # one-primary check never counts a line both reads leave not supported; combine with ``anesthesia``
    # only; no coder request's bytes move and no pin moves; it was 45cb0dad)
    'studio/fable/result.py': 'd8f5ae2d77753bd2605e06f5cceab09f7b3af78e',
    'studio/fable/credentials.py': 'f327fb2d743b1788324a82c92211e137fc833ec4',
    'studio/fable/__init__.py': 'fefa89f55c8f6ebf4988fac56f90fd3856b720a3',
    # (release 4.6, R46-7, 2026-12-18: a token count the API refused keeps what it answered - its status, error type
    # and stable code - in LiveCoder.refused_count, count_control is one free count of a fixed request with no
    # document, and hold_reason reads the documented spend cap's code; count_input_tokens still never raises and
    # gives None, so no request's bytes move, the wire stays a count then a send, and no pin moves; it was 6fdc4640)
    # (and the same day: the spend cap's code is read on the coder's own sends alone - status_outcome's spend_cap,
    # which LiveCoder.send passes - so Dictation's note writer, sharing status_outcome, keeps release 4.5's reading;
    # no request's bytes move; it was 41db0222)
    # (release 4.6's repair round 1, 2026-12-18, the clinical lens's R46-LENS-4 and R46-LENS-5, 1c3637cd: every
    # spend-limit code the pinned SDK documents is a quota hold at the status it is documented with
    # (SPEND_LIMIT_CODES), and a refused token count's 429 with no error type and no such code is no evidence of the
    # account (count_hold_reason), so its round stays busy - a send keeps hold_reason's reading; no request's bytes
    # move and no pin moves; the row moved in repair round 2 (R46C-SIS-1, D1099); it was 3bb69a82)
    'studio/fable/client.py': 'd65cc79ce9e5519637d01be7a3aa742717e62a5f',
    # release 3 (FEATURES-SPEC R3-14; lane A): the decision rules move on purpose - the answers endpoint's found answers,
    # changes, chosen passages and corrected date, the agent's refusal on a round carrying a withdrawn found answer, and
    # Retry of a round the withdrawal cancelled - and are pinned at lane A's commit; lane C's diagnosis decisions move
    # them again, and the merge pins the merged file's blob (release 1's was adf92a6c91a788abb7b5145fd106bb9edb606c2f)
    # (the integration's merge of lane A, 2026-11-28: lane C's d072c5a7 and lane A's c95cff7d merged into one file)
    # (lane A, the lead's decisions-5 of 2026-11-28: the action list withholds an agent's approval record refuses;
    # A-12's one constant for the two same-word refusals)
    # (lane A, refutation round 1: a send of the answers endpoint waits for an unknown outcome's reconcile,
    # A-r1-idempotent-0, and the correction in force sent again alone is a page left open, A-r1-idempotent-3; it was
    # cbb89bbe)
    # (lane A, repair round 2, 2026-11-28: that refusal only when the latest round was coded with the correction - the
    # round the send would start reads exactly what it read -, A-r2-clinical-3; no request's bytes move; it was 65ab3f41)
    # (lane A2, refutation round 1, guess-0 - a change to lane A1's file, for the lead's merge: a typed answer to the
    # question of a found answer in force replaces it, replaces_found and a CHANGED act, typed_replaces; no request of a
    # round with no found answer in force moves; it was f5a4f6b6)
    # (lane A2, repair round 2 - lane A1's file again, for the lead's merge: the lead's D-X-95, a found answer leaves
    # force too when he answers a later round's question naming its lines or codes, or any question of a round whose
    # context carried it, fail closed; D-X-94, an agent's such answer refused 403 on real documents; no request of a
    # round with no found answer in force moves, and no pinned request moves; it was 66a46060)
    # (lane A2, repair round 3 - lane A1's file again, for the lead's merge: the lead's D-X-99, his change of a found
    # answer takes out of force every other found answer in force that its answer answers by D-X-95's three conditions,
    # in the changed one's own round (changes_replace), fail closed, before any write; no request of a round with no
    # found answer in force moves, and no pinned request moves; it was c2179558)
    # (lane A2, repair round 4 - lane A1's file again, for the lead's merge: the lead's D-X-100, his change also takes
    # out of force every found answer in force of the changed one's own round or a later round whose question names a
    # line or a code its question names, fail closed, before any write (changes_replace, _names_in_common); no request
    # of a round with no found answer in force moves, and no pinned request moves; it was dbee523b)
    # (lane INT, repair round 1, 2026-11-28: the lead's D-X-103, replace_unjudged - a typed answer release 2's web
    # recorded after a switch-back takes the found answers it answers by D-X-95 out of force, by CHANGED acts, before
    # release 3 snapshots a round's context again; with no found answer in force it reads one statement and writes
    # nothing, so no request of a round with no found answer in force moves, and no pinned request moves; it was
    # 33e217a9)
    # (lane INT, repair round 1, 2026-11-28: records-3, the lead's D-X-104 - a passage he chose in a conflict stored on
    # one line, chosen_answer, so release 2's answers block after a switch-back holds no document line of its own; the
    # page sends the option exactly, as before; release 3's context already wrote it on one line, so no request's bytes
    # move; it was b681b92f)
    # (lane INT, repair round 2, 2026-11-29: the lead's D-X-108 (3) - replace_unjudged records an agent's release-2
    # answer on real documents that it lists, once, as an answers.found_unjudged audit row (ids and counts only); with
    # no found answer in force it still reads one statement and writes nothing, so no request's bytes move; it was
    # 22e4ea28)
    'studio/decisions.py': '6145ac02f3857fb0d7547257479eb7a3071289c3',
    # release 3 (D430; D-F-42, lane R): the official ICD-10-CM facts, whose rendering can join the checker's request
    # (lane R, test wave 1, 2026-11-28: re-pinned with _lookup's OFFSET 0 - the statement's plan, F12 - which renders
    # no fact differently, so no request's bytes move; it was 189189774f7fced9292ad2a1e24028f617a78434)
    # (lane R, refutation round 1, 2026-11-28, R-r1-read-4: re-pinned with _label naming a release whose version is its
    # year's name alone 'FY<year>-<its first month>' where its year's releases read a code apart - never the case over
    # the three pinned releases, so no fact over them, and no request's bytes, move; it was
    # 14ad7f49b0e63d9582887752363998d6d17bb738)
    # (lane DX fix, 2026-11-29: the lead's D-X-123 - release_added, the codes the release in force added against the
    # installed release before it, from the lists and the date alone, told to both reads of a round coded with
    # ICD-10 on; pinned with TheCoderIsToldTheReleaseInForceTests - the facts' rendering is unchanged, so no
    # request of a round whose lists hold one release or none moves for it; it was e0bf0302)
    # (lane DX fix, 2026-11-29: the heading names a release whose version is its year's name alone with the month it
    # starts beside another installed release of its year - R-r1-read-4's rule, _named; never the case over the
    # three pinned releases or the pins' synthetic ones, so no request's bytes move; it was 468718af)
    # (lane DX repair, 2026-11-29, request-3: _on_one_line escapes each unprintable character of a title and keeps
    # every other one, so a title the importer accepts with a no-break space, a soft hyphen or a zero-width space
    # keeps its letters - every title of the three pinned releases and of the pins' synthetic ones is printable,
    # so no request's bytes move; it was f2af1ec8)
    'studio/reference/icd10cm.py': 'b80f85dc8a204819e1521b249c7e751cbfb1e522',
    # release 3 (FEATURES-SPEC 2.1 and R3-10; the owner's D430): the document search's module - what the finder and the
    # answer checker are asked and how their replies are read - new, and pinned from the commit that adds it (lane A)
    # (lane A, refutation round 1: the marker-like line read wider, A-r1-support-0; a repeated marker keeps no passage,
    # A-r1-support-1; options told apart by the page's key, A-r1-support-2 - nothing either request carries moves; it
    # was 43af6ef4)
    # (lane A, repair round 2, 2026-11-28: the lead's D-X-83 - the replies' sections read exactly or not at all, a
    # malformed reply filing nothing and recorded as MALFORMED; A-r2-repairs-0 and -1, A-r2-clinical-0 and -2 - the
    # replies are read, never sent, so nothing either request carries moves; it was 631d97f8)
    # (lane A, repair round 2, 2026-11-28: a hyphen read as punctuation in D-X-83's first word, so "END-OF-SECTIONS"
    # is marker-like - nothing either request carries moves; it was 3a5d69bb)
    # (lane A, repair round 3, 2026-11-28: a reply whose last section no END line or fence closes before its final
    # answer is malformed (MALFORMED_OPEN) - the replies are read, never sent, so nothing either request carries moves;
    # it was 3223226f)
    # (lane A, repair round 3, 2026-11-28: D-X-83's diagnosis words DX, DXREVIEW and DXMISSED are section words of
    # both replies' reading too - the replies are read, never sent, so nothing either request carries moves; it was
    # 9a5e11f9)
    # (lane A, repair round 3, 2026-11-28: D-X-83's reading of a line derived from its normalizations, every line
    # boundary a line's end, and a line inside a section naming another question by its id refusing the reply - the
    # replies are read, never sent, so nothing either request carries moves; it was a8805d05)
    # (lane A, repair round 3, 2026-11-28: the docstring's and a comment's lines wrapped - no code moves; it was
    # 0a4bf65d)
    'studio/fable/answers.py': '9ee65ce64fa2c1dac9a0b8828d72078b082531f6',
    # release 3.2 (D503; the owner's D499): the second check's CMS reference facts - what a checker is told of the codes
    # and modifiers its first coder wrote, read from the sources its round keeps (studio.jobs._with_cms_facts) - new,
    # and pinned from the commit that adds it. Only a round coded with ICD-10 on and made with CMS_FACTS 'checker'
    # reads it (off by default, as every pinned request here is coded), so no pin moves: tests/test_cms_facts.py pins
    # its block and the requests that carry it
    # (refutation round 1, 2026-12-01, F-r1-0-0 and F-r1-0-2: Medicare's NCCI tables - the MUEs and the PTP edits -
    # kept only for a Medicare claim, chosen when the round is made and checked when it is read; no pinned request
    # moves; it was 5caadf46)
    # (refutation round 1, F-r1-1-0: the PTP edits read from the newest installed version whose window does not end
    # before the date of service, its rows' own dates applied, and named by their version alone; no pinned request
    # moves; it was ed30eb29)
    # (refutation round 1, F-r1-0-1: a modifier told by CMS's short descriptor, the one text the importer keeps - never
    # its long descriptor, which can carry payment and billing policy; a row of any other shape fails closed; no pinned
    # request moves; it was 88e5adef)
    # (refutation round 2, F-r2-0-1 and F-r2-1-0: a modifier told by CMS's long descriptor again - its definition; the
    # short descriptor is an abbreviation that can drop the modifier's condition or name a payment effect in its place
    # - a row of any other shape, the short one's among them, failing closed; no pinned request moves; it was e75c3a56)
    # (refutation round 2, F-r2-0-0: an MUE of 0 - Medicare's non-payment of the code under another column's name -
    # told on no claim, its row's shape still checked first; no pinned request moves; it was d5b7c1a4)
    # (the anesthesia build's S4, 2026-12-18: CMS's anesthesia base units, a fourth kind, kept only for an anesthesia
    # round of a Medicare claim and told to its checker for the codes on its lines, a row the reader cannot read told
    # nothing; every other round keeps and is told exactly what it was, so no pinned request moves; it was 38acf531)
    # (the anesthesia build's S5, 2026-12-18, the lead's D1119: a base unit of 0 - the unlisted code's - told on no
    # claim, its row's shape still checked first, as an MUE of 0 is not; only an anesthesia round of a Medicare claim
    # keeps the kind and none is pinned here, so no pinned request moves; it was 80426cd1)
    'studio/reference/cms_facts.py': '6fb7b19da99ff9ff46dde0ba7a76b6b3a32613b6',
    # release 3.2 (D503): the window rule cms_facts reuses to choose a round's sources (store.applied_sources), so a
    # change to it is a change to what a checker can be told (the design's refutation, finding 11) - pinned at release
    # 3's blob, unchanged
    'studio/reference/store.py': 'd9c260700648b8c6ef60c2ab58356ffb9e10bd32',
    # (release 4.1's ICD-10 follow-up, the lead's D569: the official text the checker of a round coded with
    # ICD10=checker is given - the module that retrieves it and the guidelines' sections it gives, word for word from
    # CMS's PDF of each fiscal year; added with this file's pins, re-measured as above)
    # (the build's own refutation, 2026-12-03: a first word several main terms share is never resolved by the file's
    # order, a level given for an earlier diagnosis is named and not repeated, the whole block bounded - no pinned
    # request moves, the tests installing no archive; it was 347bcec3)
    # (REPAIR-1, 2026-12-03, D-R41-6 as amended by the lead's D592: the Index lookup out; only a code the release's list
    # holds enters the block, written as the lists' facts write it (ID-1); the heading states what follows (INST-2); a
    # level named given above only when its notes are in the block, the bound holding with the left-out line (RET-9,
    # ID-4); the seventh character's meanings (RET-11) - the 26 ICD10=checker checker rows above move, for the heading;
    # it was ced306f9)
    # (REPAIR-1, 2026-12-03, INST-4 and INST-3: a release's archive read once a process, the first reads serialized; a
    # missing or unpinned archive looked for again once its file changes, a read error on the next request - what is
    # rendered is unchanged, so no pinned request moves; it was 20735025)
    'studio/reference/icd10cm_official.py': 'caa8a0d8592e3722fd06d5e22a12fc3065f52733',
    'studio/reference/guidelines/icd10cm-guidelines-fy2026.json': '70b77c1093561df5f87996a4cf3588b7b458845b',
    'studio/reference/guidelines/icd10cm-guidelines-fy2027.json': '1e7d531881fc398688aba57069e4d4bfe6e1fc40',
}


def git_blob_id(data: bytes) -> str:
    """The id git gives a blob of ``data`` (no filter applies to these files: the repository sets no attributes)."""
    return hashlib.sha1(b'blob %d\x00' % len(data) + data).hexdigest()


def coded(ws, user, case) -> tuple:
    """Code one document of ``case`` in practice ``ws``, uploaded by ``user``, through the shipped job path: the
    (role, Request) pairs the coder was sent, in order, and the round's final state."""
    enc = f.encounter(ws, user, service_date='2026-11-02', insurance='medicare', title='Request identity case')
    made = CASES[case]
    revision = f.paste(enc, user, text=made['paste']) if 'paste' in made else f.upload(enc, user, **made)
    jobs.start_round(enc, revision, models.CodingRound.UPLOAD, user)
    fake = f.FakeCoder(reader=f.succeeded(r.reader_message(RELEASE_1_READER)),
                       checker=f.succeeded(r.checker_message(RELEASE_1_CHECKER)))
    with mock.patch.object(fable_client, 'coder', return_value=fake):
        jobs.run_job(jobs.claim_next())
    return list(fake.calls), models.CodingRound.objects.get(encounter=enc).state


def requests_sent(ws, user, case) -> tuple:
    """Every request the coder was sent for ``case``, in order, as (role, request.sha256, sha256 of the exact
    parameters, attempts), and the round's final state."""
    calls, final = coded(ws, user, case)
    sent = tuple((role, request.sha256, hashlib.sha256(fable_client.canonical(request.params)).hexdigest(),
                  request.attempts) for role, request in calls)
    return sent, final


def overloaded_answer(http_request):
    """A retryable answer, 529 (the API overloaded): the SDK would send again unless told not to (max_retries=0)."""
    return httpx2.Response(529, json={'type': 'error', 'error': {'type': 'overloaded_error', 'message': 'in memory'}})


def timed_out_answer(http_request):
    """A read that times out, which the SDK's exception branch would retry unless told not to."""
    raise httpx2.ReadTimeout('in memory', request=http_request)


def on_the_wire(request, credentials=SYNTHETIC_CREDENTIALS, answer=None) -> tuple:
    """What the SDK puts on the wire for ``request`` through the shipped LiveCoder - its own client construction, the
    token count, then the send - over an in-memory httpx2.MockTransport that answers 400, or as ``answer`` does.
    Nothing leaves the process: the base URL is a closed local port as a second guard, the key is synthetic and the
    credentials loader is replaced (it hands over ``credentials``). ((method and path, sha256 of the body,
    anthropic-beta, anthropic-version, anthropic-workspace-id) of each HTTP request, the send's status, the count)."""
    captured = []

    def refuse(http_request):
        captured.append(http_request)
        if answer is not None:
            return answer(http_request)
        return httpx2.Response(400, json={'type': 'error', 'error': {
            'type': 'invalid_request_error', 'message': 'in memory: nothing was sent'}})

    def sdk(**kwargs):
        kwargs['base_url'] = 'http://127.0.0.1:9'
        return anthropic.Anthropic(http_client=httpx2.Client(transport=httpx2.MockTransport(refuse)), **kwargs)

    coder = fable_client.LiveCoder(credentials_file='(synthetic: the loader is replaced)', read_timeout=5, sdk=sdk)
    quiet = logging.root.manager.disable
    logging.disable(logging.CRITICAL)  # the transport's request lines and the coder's warnings about the 400s
    try:
        with mock.patch.object(fable_client.fable_credentials, 'load', return_value=credentials):
            counted = coder.count_input_tokens(request)
            outcome = coder.send(request)
    finally:
        logging.disable(quiet)
    wire = tuple((f'{sent.method} {sent.url.raw_path.decode()}', hashlib.sha256(sent.content).hexdigest(),
                  sent.headers.get('anthropic-beta', ''), sent.headers.get('anthropic-version', ''),
                  sent.headers.get('anthropic-workspace-id')) for sent in captured)
    return wire, outcome.http_status, counted


class TheCoderIsSentWhatRelease1SentTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._originals = tempfile.TemporaryDirectory()
        cls._override = override_settings(ORIGINALS_DIR=Path(cls._originals.name))
        cls._override.enable()

    @classmethod
    def tearDownClass(cls):
        cls._override.disable()
        cls._originals.cleanup()
        super().tearDownClass()

    def test_the_settings_are_those_the_pins_were_measured_at(self):
        # the owner's effort (class d, D358): 'high' since R2-33 (D433, D434; release 1's setting was 'max'), the effort
        # every pin here was measured at; a run under another one is sent another request, so say it first
        self.assertEqual(settings.CODING_EFFORT, 'high')
        self.assertEqual(hashlib.sha256(PDF).hexdigest(), PDF_SHA256)
        # release 3 (R3-1; D-F-8, D-F-55): both features off by default and scoped to gastroenterology, the answer sends
        # at 'high' - the settings under which the pins below are release 2's requests; a default that is not 'off'
        # changes every request at the install, so say it here too
        self.assertEqual((settings.ICD10, settings.AUTO_ANSWER), ('off', 'off'))
        self.assertEqual(settings.ANSWER_EFFORT, 'high')
        self.assertEqual(settings.FEATURE_SPECIALTIES, ('gastroenterology',))

    def test_each_request_is_release_1_s(self):
        ws = f.workspace('Requests')
        user = f.member(ws)
        for case in CASES:
            with self.subTest(case=case):
                sent, final = requests_sent(ws, user, case)
                self.assertEqual(final, models.CodingRound.DONE)  # the whole path ran: read, checked, combined
                self.assertEqual([role for role, *_ in sent], ['reader', 'checker'])  # each sent once, in this order
                self.assertEqual(sent, RELEASE_1_REQUESTS[case])

    def test_each_request_goes_on_the_wire_as_release_1_s(self):
        ws = f.workspace('Requests')
        user = f.member(ws)
        for case in CASES:
            with self.subTest(case=case):
                calls, final = coded(ws, user, case)
                self.assertEqual(final, models.CodingRound.DONE)
                sent = []
                for role, request in calls:
                    plain = on_the_wire(request)
                    named = on_the_wire(request, WORKSPACE_CREDENTIALS)
                    for (wire, status, counted), workspace in ((plain, None), (named, SYNTHETIC_WORKSPACE)):
                        # the in-memory transport answered both (a 400: no count, a failed send): it saw all there was
                        self.assertEqual((status, counted), (400, None))
                        self.assertEqual([(where, beta, version) for where, _, beta, version, _ in wire],
                                         [COUNT_ON_THE_WIRE, SEND_ON_THE_WIRE])
                        self.assertEqual([named_as for *_, named_as in wire], [workspace, workspace])
                    # the workspace is a header only: the bodies are the same either way
                    self.assertEqual([body for _, body, *_ in named[0]], [body for _, body, *_ in plain[0]])
                    sent.append((role, plain[0][0][1], plain[0][1][1]))
                    # nothing is sent again automatically: a 529 and a timeout leave the same one count and one send
                    for answer, expected in ((overloaded_answer, (529, None)), (timed_out_answer, (None, None))):
                        again, status, counted = on_the_wire(request, answer=answer)
                        self.assertEqual((status, counted), expected)
                        self.assertEqual(again, plain[0])
                self.assertEqual(tuple(sent), RELEASE_1_WIRE[case])

    # Release 3 (R3-1, D-F-55; refutation round 1, F-r1-flagsoff-0): the two tests above code in f.workspace(), whose
    # category is outside FEATURE_SPECIALTIES - for_workspace answers 'off' and 'off' there whatever the switches say,
    # so they cannot see a flags-off request that changes only in scope. Live's practices are gastroenterology, inside
    # it: these two hold the same 11 cases to the same 22 and 22 values there, with the switches at their defaults, and
    # the third holds release 2's clean-Word pin there, whose own test codes in f.workspace() too (refutation round 2).
    def in_scope_practice(self):
        """A gastroenterology practice: inside the features' scope, so 'off' and 'off' come from the switches."""
        ws = f.workspace('Requests in the features scope', slug=f.GI)
        loaded = models.Workspace.objects.select_related('category').get(pk=ws.pk)
        self.assertIn(loaded.category.slug, settings.FEATURE_SPECIALTIES)  # in scope, or this tests the branch above
        self.assertEqual(features.for_workspace(loaded), ('off', 'off'))
        return ws

    def test_each_request_in_the_features_scope_is_release_1_s(self):
        ws = self.in_scope_practice()
        user = f.member(ws)
        for case in CASES:
            with self.subTest(case=case):
                sent, final = requests_sent(ws, user, case)
                self.assertEqual(final, models.CodingRound.DONE)
                self.assertEqual([role for role, *_ in sent], ['reader', 'checker'])
                self.assertEqual(sent, RELEASE_1_REQUESTS[case])
        # release 2's round context: no ICD-10 mode stored (studio.jobs.context_snapshot), as out of scope (F1)
        self.assertFalse(models.CodingRound.objects.filter(encounter__workspace=ws, context__has_key='icd10').exists())

    def test_each_request_in_the_features_scope_goes_on_the_wire_as_release_1_s(self):
        ws = self.in_scope_practice()
        user = f.member(ws)
        for case in CASES:
            with self.subTest(case=case):
                calls, final = coded(ws, user, case)
                self.assertEqual(final, models.CodingRound.DONE)
                sent = []
                for role, request in calls:
                    wire, status, counted = on_the_wire(request)
                    self.assertEqual((status, counted), (400, None))
                    self.assertEqual([(where, beta, version) for where, _, beta, version, _ in wire],
                                     [COUNT_ON_THE_WIRE, SEND_ON_THE_WIRE])
                    sent.append((role, wire[0][1], wire[1][1]))
                self.assertEqual(tuple(sent), RELEASE_1_WIRE[case])

    def test_each_clean_word_file_in_the_features_scope_is_sent_as_release_1_sent_it(self):
        # D-X-41's second flags-off pin, release 2's clean-Word requests (refutation round 2, F-r2-repairs-0): its own
        # test, tests.test_r2_word.CleanWordRequestTests, codes in f.workspace()'s category, outside the scope, and
        # R2-3's 11 cases above hold no Word file - so a change keyed on a gastroenterology practice in code only a Word
        # upload reaches (prepare's Word branch, a checker text built for Word files) passed every gate. Its shapes and
        # values are read from that module, untouched (D-X-41). The module is imported here, never at the top: it
        # imports this one (git_blob_id) at its own top; and it is the module, never its TestCase, which would then run
        # here too.
        from tests import test_r2_word as word
        self.assertEqual(sorted(word.PIN_SHAPES), sorted(word.RELEASE_1_WORD_REQUESTS))
        ws = self.in_scope_practice()
        user = f.member(ws)
        with override_settings(CONVERTER_SOCKET='', CONVERTER_REQUIRED=False):  # as CleanWordRequestTests sets them
            for label, data in word.PIN_SHAPES.items():
                with self.subTest(label):
                    docx_sha256, package_sha256, requests = word.RELEASE_1_WORD_REQUESTS[label]
                    self.assertEqual(hashlib.sha256(data).hexdigest(), docx_sha256)  # the upload measured on release 1
                    package, state, sent = word.pin_requests(ws, user, data)
                    self.assertEqual(state, models.CodingRound.DONE)
                    self.assertEqual([role for role, *_ in sent], ['reader', 'checker'])
                    self.assertEqual((package, sent), (package_sha256, requests))
        # release 2's round context for a Word file too: no ICD-10 mode stored (studio.jobs.context_snapshot)
        self.assertFalse(models.CodingRound.objects.filter(encounter__workspace=ws, context__has_key='icd10').exists())


class TheCodingFilesKeepTheirBlobsTests(SimpleTestCase):
    def test_each_file_on_disk_is_release_1_s_blob(self):
        for path, blob in RELEASE_3_BLOBS.items():
            with self.subTest(path=path):
                self.assertEqual(git_blob_id((ROOT / path).read_bytes()), blob)

    def test_git_s_head_names_the_same_blobs(self):
        try:
            prefix = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', '--show-prefix'], capture_output=True,
                                    check=False)
        except FileNotFoundError:
            self.skipTest('no git here (the image has no .git); the files on disk are checked above')
        if prefix.returncode != 0 or prefix.stdout.decode().strip() != 'cpt-studio/':
            self.skipTest('not a git checkout of the repository (the image has no .git); the files on disk are checked '
                          'above')
        listed = subprocess.run(['git', '-C', str(ROOT), 'ls-tree', '--full-name', 'HEAD', '--', *RELEASE_3_BLOBS],
                                capture_output=True, check=True).stdout.decode()
        found = {}
        for line in listed.splitlines():
            meta, path = line.split('\t', 1)
            found[path.removeprefix('cpt-studio/')] = meta.split()[2]
        self.assertEqual(found, RELEASE_3_BLOBS)


# --- release 3, lane C: the requests of a round coded with ICD-10 (R3-6; D430, D-X-41, D-X-42, D-F-42, D-F-55) ---
# F1: a workspace outside the features' scope (neurosurgery, orthopedic surgery) is sent release 1's requests above byte
# for byte with ICD10=checker and AUTO_ANSWER=auto - its rounds carry no ICD-10 mode (studio.jobs.context_snapshot).
# F2: the requests of a round coded with ICD10=on and with ICD10=checker, over R2-3's cases, pinned three ways as above
# (request.sha256, the parameters' sha256, the attempts; and the wire). The reader's request is the same in both modes
# (READER_SYSTEM_DX and release 2's user text); the checker's carries the reader's diagnoses and pointers, and with
# 'checker' the official facts lane R's studio/reference/icd10cm.py renders (D-F-42: a change to that rendering is a
# request change, and these pins are its gate). Both run on lane R's real module, the 'checker' pins over a synthetic
# release copied here as literals (R3_SYNTHETIC_RELEASE, install_pinned_release: the one tests/test_r3_dx_lists.py
# installs, its times fixed - copied, as RELEASE_1_READER is, so an edit to that module's fixture never moves these
# pins: refutation gates[5], and lane C's refutation round 1, C-r1-falsegreen-4), so they need lane R's head on the
# branch (D-F-42: every ICD-on replay that judges a fix runs where the lists are installed). With ICD10=checker and no
# release installed the
# checker is told no facts at all (decisions-2 C-Q8): each request is then ICD10=on's, byte for byte, on lane R's real
# module with nothing installed (test_with_icd10_checker_and_no_release_installed_each_request_is_icd10_on_s).
#
# MEASURED AFTER THE HOLD (lane C's AFTER-HOLD.md): the four tables below were written during release 2's B hold, when
# nothing could run, and filled on 2026-11-28, in the commit that records them, from two independent measurements on
# lane C's merge of release 3's integration head (2a76b8ebc): two fresh processes on two test databases (r3lanec and
# r3lanecb), equal value for value (44 of 44). Each ran these four tests unchanged with each table replaced by a
# recorder that keeps the value the test compares (a failing assertion prints it shortened past 80 characters).
# An empty table makes every one of these tests FAIL - none passes on an empty table.
# RE-MEASURED 2026-11-29 (lane DX fix; the lead's decisions-23, D-X-122 to D-X-124): READER_SYSTEM_DX and
# CHECKER_SYSTEM_DX gained the follow-up arm, the release in force and the claim's pointer limit, so all 88 values
# of the four tables below moved - each value of each table, the reader's and the checker's, none kept - and were
# measured twice with tests/test_request_identity.py's own helpers, in two fresh processes each on a fresh test
# database (r3dxfix), equal value for value. These rounds' lists hold one release (R3_SYNTHETIC_RELEASE) or none,
# so D-X-123's block tells them nothing (TheCoderIsToldTheReleaseInForceTests pins the requests that carry it).
# RE-MEASURED AGAIN 2026-11-29 (lane DX repair: the adversarial pass over that fix bounds the follow-up arm, scopes
# the category sentence to the diagnoses and tells the checker which pointer differences are a reason to disagree):
# all 88 values moved again, none kept; measured twice in two fresh processes on two test databases (r3dxrep and
# r3dxrepb), equal value for value.
# RE-MEASURED 2026-11-29 (lane DX principle fix: the lead's D-X-127 - the first-listed rule by principle, not by
# arms, in both DX texts): all 88 values moved again, none kept; measured twice in two fresh processes on two test
# databases (r3dxpr and r3dxprb), equal value for value.
# RE-MEASURED 2026-11-29 (lane DX principle repair: the focused pass over D-X-127, D-X-129 - gi-0, the procedure clause
# yields to IV.A's precedence; other-0, the facts say whether what was treated is still under care while it heals or
# recovers; other-1, the integral-sign rule yields where the classification or the Guidelines direct it), re-measured
# after each part: all 88 values moved each time, none kept; each time measured twice in two fresh processes on two test
# databases (r3dxpr2 and r3dxpr2b), equal value for value.
# RE-MEASURED 2026-12-01 (release 3.2's instruction fixes, D-R32-T3, on this branch: fix 2 - the ask sentence in both DX
# texts, and the reader's documentation problems in the checker's user text; fix 3 - the claim sentences, a paragraph of
# their own in both; fix 4 - the diagnosis sentences in place of the reader's specificity sentence and after the
# checker's agreement sentence, and D-X-123's merged clause out of both; RELEASE_3_DX_READER writes a documentation
# problem): all 88 values of the four tables below moved, re-measured after each fix, none kept; each time measured
# twice in two fresh processes on two test databases (r32ime and r32imf the last), equal value for value.
# RE-MEASURED AGAIN 2026-12-01 (D-R32-T3 (d), as amended after the round-1 refutation: the checker's agreement
# sentence loses release 3's specificity clause): the checker's 44 values of the four tables below moved, the
# reader's 44 kept; twice in two fresh processes on two test databases (r32j1a and r32j1b), equal value for value.
# RE-MEASURED AGAIN 2026-12-01 (D-R32-T3 (d) as amended again and (e), after the round-2 refutation: the checker's
# reason "more specific than the document" and the link rule leave the DX texts): all 88 values of the four tables
# below moved, the reader's 44 and the checker's 44; twice in two fresh processes on two test databases (r32j2a and
# r32j2b), equal value for value.
# RE-MEASURED AGAIN 2026-12-01 (D-R32-T3 (a) as amended a third time, the lead's D504: fix 2's sentence takes back
# the two clauses the owner's trim cut): all 88 values of the four tables below moved, the reader's 44 and the
# checker's 44; twice in two fresh processes on two test databases (r32ma and r32mb), equal value for value.
# RE-MEASURED AGAIN 2026-12-01 (D-R32-T3 (a) as amended a fourth time, the round-3 repair: "answered, or
# has " and ", or about a result not yet known" out of fix 2's sentence): all 88 values of the four tables
# below moved, the reader's 44 and the checker's 44; twice in two fresh processes on two test databases
# (r32qa and r32qb), equal value for value.
# RE-MEASURED AGAIN 2026-12-01 (D-R32-T3 as amended a fourth time, and D-X-127: the procedure-codes
# sentence's payer clause out of both DX texts): all 88 values of the four tables below moved, the reader's
# 44 and the checker's 44; twice in two fresh processes on two test databases (r32qd and r32qe), equal
# value for value.
# RE-MEASURED AGAIN 2026-12-01 (D-R32-T3 as amended a fifth time, the lead's D507: the link sentence right after the
# diagnosis sentences in both DX texts): all 88 values of the four tables below moved, the reader's 44 and the
# checker's 44; twice in two fresh processes on two test databases (r32lka and r32lkb), equal value for value.
# RE-MEASURED AGAIN 2026-12-01 (D-R32-T3 as amended a sixth time, the lead's D510: " between two conditions" out of
# the link sentence in both DX texts): all 88 values of the four tables below moved, the reader's 44 and the
# checker's 44; twice in two fresh processes on two test databases (r32fr1ma and r32fr1mb), equal value for value.
# RE-MEASURED AGAIN 2026-12-02 (D-R32-T3 as amended a seventh time, the lead's D511: "; otherwise ask" out of
# the link sentence in both DX texts): all 88 values of the four tables below moved, the reader's 44 and the
# checker's 44; twice in two fresh processes on two test databases (r32gl1a and r32gl1b), equal value for value.
# RE-MEASURED AGAIN 2026-12-02 (D-R32-T3 as amended a seventh time, the lead's D511: READER_SYSTEM_DX's
# needs_answer meaning ends at "nothing to add"): the reader's 44 values of the four tables below moved and
# the checker's 44 kept; twice in two fresh processes on two test databases (r32gm1a and r32gm1b), equal value
# for value.
RELEASE_3_DX_READER = {'document_kind': 'synthetic colonoscopy report',
                       'services_found': ['colonoscopy with polypectomy'],
                       'codes': [{'code': '45385', 'units': 1, 'modifiers': [], 'status': 'ready',
                                  'reason': 'A 6 mm sigmoid polyp was removed by cold snare.',
                                  'evidence': [{'quote': 'removed by cold snare', 'page': 1}],
                                  'question_ids': [], 'diagnosis_pointers': ['D1', 'D2']},
                                 {'code': '45380', 'units': 1, 'modifiers': [], 'status': 'needs_answer',
                                  'reason': 'A biopsy may have been taken.',
                                  'evidence': [{'quote': 'removed by cold snare', 'page': 1}],
                                  'question_ids': ['Q1'], 'diagnosis_pointers': ['D2']},
                                 {'code': 'Z1211', 'units': 1, 'modifiers': [], 'status': 'ready',
                                  'reason': 'A screening is documented.',
                                  'evidence': [{'quote': 'removed by cold snare', 'page': 1}],
                                  'question_ids': [], 'diagnosis_pointers': ['D1']}],
                       'diagnoses': [{'code': 'Z12.11', 'status': 'ready',
                                      'reason': 'The visit is a screening colonoscopy.',
                                      'evidence': [{'quote': 'a 6 mm sessile polyp', 'page': 1}], 'question_ids': []},
                                     {'code': 'K63.5', 'status': 'needs_answer',
                                      'reason': 'A polyp of the colon is stated; its pathology is awaited.',
                                      'evidence': [{'quote': 'a 6 mm sessile polyp', 'page': 1}],
                                      'question_ids': ['Q2']},
                                     {'code': 'K21.0', 'status': 'ready', 'reason': 'Reflux is stated in the history.',
                                      'evidence': [{'quote': 'a 6 mm sessile polyp', 'page': 1}], 'question_ids': []}],
                       'documentation_problems': ['The note is not signed.'],
                       'questions': [{'id': 'Q1', 'question': 'Was a biopsy taken from a separate site?',
                                      'affects': ['L2']},
                                     {'id': 'Q2', 'question': 'Does the pathology report confirm the polyp?',
                                      'affects': ['D2']}]}
# The anesthesia build's S2 (ruling R1, the owner's D960): RELEASE_3_DX_READER as an anesthesia round's reader answers
# it, each line with its anesthesia block - copied as literals, so an edit to a support module's fixture never moves the
# anesthesia pins: the checker's request lists each block (the plan's section 5). Synthetic: the codes, times and roles
# are test values for the shape, never coding advice
RELEASE_ANES_BLOCKS = (
    {'kind': 'time', 'provider': 'crna', 'add_on_to': None, 'date': '2026-11-02',
     'segments': [{'start': '08:02', 'stop': '08:29'}], 'minutes': 27, 'physical_status': 'P2', 'mode': 'mac',
     'procedure': {'quote': 'removed by cold snare', 'page': 1}},
    {'kind': 'separate', 'provider': 'anesthesiologist', 'add_on_to': None, 'date': '2026-11-02', 'segments': [],
     'minutes': None, 'physical_status': None, 'mode': 'general', 'procedure': None},
    {'kind': 'qualifying', 'provider': 'not_documented', 'add_on_to': 'L1', 'date': None, 'segments': [],
     'minutes': None, 'physical_status': None, 'mode': 'not_documented', 'procedure': None},
)
RELEASE_ANES_READER = {**{key: value for key, value in RELEASE_3_DX_READER.items() if key != 'codes'},
                       'codes': [{**code, 'anesthesia': block}
                                 for code, block in zip(RELEASE_3_DX_READER['codes'], RELEASE_ANES_BLOCKS)]}
# its checker answer decides only the round's final state; it enters no request
RELEASE_3_DX_CHECKER = {'reviews': [{'line': f'L{number}', 'code': code, 'verdict': 'agree', 'correct_code': code,
                                     'correct_units': 1, 'correct_modifiers': [], 'correct_status': status,
                                     'reason': 'Supported as listed.', 'evidence': [{'quote': 'cold snare', 'page': 1}],
                                     'question_ids': []}
                                    for number, (code, status) in enumerate(
                                        (('45385', 'ready'), ('45380', 'needs_answer'), ('Z1211', 'ready')), start=1)],
                        'missed_codes': [], 'questions': [],
                        'diagnosis_reviews': [{'line': f'D{number}', 'code': code, 'verdict': 'agree',
                                               'correct_code': code, 'correct_status': status,
                                               'reason': 'The provider states it.',
                                               'evidence': [{'quote': 'a 6 mm sessile polyp', 'page': 1}],
                                               'question_ids': []}
                                              for number, (code, status) in enumerate(
                                                  (('Z12.11', 'ready'), ('K63.5', 'needs_answer'), ('K21.0', 'ready')),
                                                  start=1)],
                        'missed_diagnoses': []}
# The synthetic ICD-10-CM release the 'checker' pins are measured over, copied as literals from tests/test_r3_dx_lists.py
# (install_synthetic_release, as it stood when they were measured): its release fields and its codes, (code, valid for
# submission) - K21.0 a category, the others valid. The checker's facts render from these rows (lane R's icd10cm: a
# title, the valid codes under a category), so an edit to that module's fixture would otherwise move the pins with no
# change to what the coder is sent (refutation gates[5]; lane C's refutation round 1, C-r1-falsegreen-4). Synthetic: no
# archive is read, and the codes are test values, never coding advice.
R3_SYNTHETIC_RELEASE = {
    'version': 'FY2027', 'fiscal_year': 2027, 'effective_start': date(2026, 10, 1), 'fiscal_year_end': date(2027, 9, 30),
    'archive_url': 'https://ftp.cdc.gov/pub/synthetic-lane-c.zip', 'archive_name': 'synthetic-lane-c.zip',
    'archive_size': 1, 'archive_sha256': '0' * 64, 'codes_member': 'codes.txt', 'codes_sha256': '1' * 64,
    'order_member': 'order.txt', 'order_sha256': '2' * 64, 'valid_count': 4, 'header_count': 1,
    'retrieved_at': datetime(2026, 11, 1, 12, 0, tzinfo=dt_timezone.utc), 'source_note': 'Synthetic, for lane C tests.'}
R3_SYNTHETIC_CODES = (('Z12.11', True), ('K63.5', True), ('K21.0', False), ('K21.00', True), ('K57.30', True))


class _Undone(Exception):
    """Raised to undo a savepoint's work on purpose (ImmutableModel rows cannot be deleted)."""


# REPAIR-1 of release 4.1 (the refutation's ID-3): the ICD10=checker pins are measured both ways. With no Table-and-Index
# archive - every class here that codes with ICD10=checker runs with a STATE_DIR of its own, empty, and the archive
# cache cleared before and after it (forget_archives), so no file on the host, the files volume's
# reference/<sha256>.zip as the icd10cm-tables phase places it, can move them (R3_SYNTHETIC_RELEASE's 'FY2027' is a
# real TABLES key) - and with the tests' fixture archive installed and pinned as R3_SYNTHETIC_RELEASE's
# (installed_archive): the checker request a live round sends, every listed code's Tabular notes in it
# (R3_ICD10_CHECKER_TABLES_REQUESTS and _WIRE, below R3_ICD10_CHECKER_WIRE).
def forget_archives():
    """Every Table-and-Index archive this process read, or found missing, forgotten (studio.reference.icd10cm_official
    keeps them by release, whatever STATE_DIR it read them from)."""
    from studio.reference import icd10cm_official
    icd10cm_official.tables.cache_clear()


@contextlib.contextmanager
def installed_archive():
    """The tests' fixture Table-and-Index archive (tests/test_r41_icd_official.fixture_zip: a subset of CMS's FY2026-April
    Tabular List) in STATE_DIR's reference/ folder, pinned in icd10cm_official.TABLES as R3_SYNTHETIC_RELEASE's version's
    archive; removed and unpinned after, the cache forgotten both times."""
    from studio.reference import icd10cm_official
    from tests.test_r41_icd_official import fixture_zip
    data = fixture_zip()
    pin = {'name': 'fixture.zip', 'size': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'year': '2026',
           'url': 'https://www.cms.gov/files/zip/april-1-2026-code-tables-tabular-index.zip'}
    folder = Path(settings.STATE_DIR) / 'reference'
    folder.mkdir(exist_ok=True)
    path = folder / f"{pin['sha256']}.zip"
    path.write_bytes(data)
    forget_archives()
    try:
        with mock.patch.dict(icd10cm_official.TABLES, {R3_SYNTHETIC_RELEASE['version']: pin}):
            yield pin
    finally:
        path.unlink()
        forget_archives()


def install_pinned_release():
    """R3_SYNTHETIC_RELEASE and its codes in lane R's tables (R3-2's fields), as the importer would leave them - every
    field the facts can carry fixed, never now - and nothing read from another test module."""
    release = models.DiagnosisRelease.objects.create(**R3_SYNTHETIC_RELEASE)
    models.DiagnosisCode.objects.bulk_create([
        models.DiagnosisCode(release=release, code=code, valid=valid, order_number=number,
                             short_title=f'Synthetic {code}', title=f'Synthetic title of {code}')
        for number, (code, valid) in enumerate(R3_SYNTHETIC_CODES, start=1)])
    return release


# label -> each request the coder was sent, as RELEASE_1_REQUESTS (measured after the hold, AFTER-HOLD.md; every
# ICD-10-on table here re-measured on purpose with each change of the DX texts, as the blob row's comments name -
# the last, release 4.1's instruction fixes, D-R41-1 to D-R41-3, 2026-12-03)
R3_ICD10_ON_REQUESTS = {
    'paste': (
        ('reader', 'eabff8df990832929096878262d7d2df6269da4d30783b4e047feecf0bc34606',
         'eabff8df990832929096878262d7d2df6269da4d30783b4e047feecf0bc34606', 2),
        ('checker', 'ed23bee4eb48736838d5e6b20473ead04fd49b4d2de6df9ee7cf95ba1825729d',
         'ed23bee4eb48736838d5e6b20473ead04fd49b4d2de6df9ee7cf95ba1825729d', 2),
    ),
    'paste-crlf': (
        ('reader', 'eabff8df990832929096878262d7d2df6269da4d30783b4e047feecf0bc34606',
         'eabff8df990832929096878262d7d2df6269da4d30783b4e047feecf0bc34606', 2),
        ('checker', 'ed23bee4eb48736838d5e6b20473ead04fd49b4d2de6df9ee7cf95ba1825729d',
         'ed23bee4eb48736838d5e6b20473ead04fd49b4d2de6df9ee7cf95ba1825729d', 2),
    ),
    'pdf': (
        ('reader', '187691c54d21995a6233bb33855c7efe1373a5c4da9b4b19d5ea4a70ccbbe629',
         '02dbdef21b909205e1e32510da3adf406d1116654862b6a692554f830ea9a5d3', 2),
        ('checker', 'e887a633b80be71be0c0aa5e297b67a451eb7baab970df16557c2c00f98f530b',
         'c07ed982dd7f0043a6809ba1647cf3e759ac197a880674e0336c1e40ee47c8bc', 2),
    ),
    'txt': (
        ('reader', '17bc9adc9c0484a7066a938baab6ce4fbe9f5a836cfd9590b2f791152186641c',
         '17bc9adc9c0484a7066a938baab6ce4fbe9f5a836cfd9590b2f791152186641c', 2),
        ('checker', '566683a9ee10512c45695bb639b71d6a7291d0bdbc7091d68a54785c1b993daa',
         '566683a9ee10512c45695bb639b71d6a7291d0bdbc7091d68a54785c1b993daa', 2),
    ),
    'txt-bom': (
        ('reader', '17bc9adc9c0484a7066a938baab6ce4fbe9f5a836cfd9590b2f791152186641c',
         '17bc9adc9c0484a7066a938baab6ce4fbe9f5a836cfd9590b2f791152186641c', 2),
        ('checker', '566683a9ee10512c45695bb639b71d6a7291d0bdbc7091d68a54785c1b993daa',
         '566683a9ee10512c45695bb639b71d6a7291d0bdbc7091d68a54785c1b993daa', 2),
    ),
    'txt-cr': (
        ('reader', '0875f94118fd0107f05dba6dbf108b716113276719e5579142be9bacdc0566cd',
         '0875f94118fd0107f05dba6dbf108b716113276719e5579142be9bacdc0566cd', 2),
        ('checker', '24eb82a9d2bd16a0a5ce1d7ed8e14ed4a1780cad9328d4ef714ba1aa43b16380',
         '24eb82a9d2bd16a0a5ce1d7ed8e14ed4a1780cad9328d4ef714ba1aa43b16380', 2),
    ),
    'txt-crlf': (
        ('reader', '0875f94118fd0107f05dba6dbf108b716113276719e5579142be9bacdc0566cd',
         '0875f94118fd0107f05dba6dbf108b716113276719e5579142be9bacdc0566cd', 2),
        ('checker', '24eb82a9d2bd16a0a5ce1d7ed8e14ed4a1780cad9328d4ef714ba1aa43b16380',
         '24eb82a9d2bd16a0a5ce1d7ed8e14ed4a1780cad9328d4ef714ba1aa43b16380', 2),
    ),
    'txt-kept': (
        ('reader', '5493d22439eb0d0aaa6ccadc4314bae18e109d3b18853a42a343723a4a4f9e81',
         '5493d22439eb0d0aaa6ccadc4314bae18e109d3b18853a42a343723a4a4f9e81', 2),
        ('checker', '9b69c99e1a9b461dd8ac4b5524c73550d566f7bd6265e352caf7d97aa6ed93bc',
         '9b69c99e1a9b461dd8ac4b5524c73550d566f7bd6265e352caf7d97aa6ed93bc', 2),
    ),
    'txt-lf': (
        ('reader', '0875f94118fd0107f05dba6dbf108b716113276719e5579142be9bacdc0566cd',
         '0875f94118fd0107f05dba6dbf108b716113276719e5579142be9bacdc0566cd', 2),
        ('checker', '24eb82a9d2bd16a0a5ce1d7ed8e14ed4a1780cad9328d4ef714ba1aa43b16380',
         '24eb82a9d2bd16a0a5ce1d7ed8e14ed4a1780cad9328d4ef714ba1aa43b16380', 2),
    ),
    'txt-nfc': (
        ('reader', '69936268b01285955736cce1d4f1055f1de83b0a81b1267e27cbea6ebda1dfee',
         '69936268b01285955736cce1d4f1055f1de83b0a81b1267e27cbea6ebda1dfee', 2),
        ('checker', 'ea36ae90c13ef6d5e522b34966c56b85cdb359a21fb8bef5b37d7afdb52155a1',
         'ea36ae90c13ef6d5e522b34966c56b85cdb359a21fb8bef5b37d7afdb52155a1', 2),
    ),
    'txt-nfd': (
        ('reader', '69936268b01285955736cce1d4f1055f1de83b0a81b1267e27cbea6ebda1dfee',
         '69936268b01285955736cce1d4f1055f1de83b0a81b1267e27cbea6ebda1dfee', 2),
        ('checker', 'ea36ae90c13ef6d5e522b34966c56b85cdb359a21fb8bef5b37d7afdb52155a1',
         'ea36ae90c13ef6d5e522b34966c56b85cdb359a21fb8bef5b37d7afdb52155a1', 2),
    ),
}
R3_ICD10_CHECKER_REQUESTS = {
    'paste': (
        ('reader', 'eabff8df990832929096878262d7d2df6269da4d30783b4e047feecf0bc34606',
         'eabff8df990832929096878262d7d2df6269da4d30783b4e047feecf0bc34606', 2),
        ('checker', '5380b541b258509bf709e9841eccd53df4e783b3da26a6271f8250dcc517adb8',
         '5380b541b258509bf709e9841eccd53df4e783b3da26a6271f8250dcc517adb8', 2),
    ),
    'paste-crlf': (
        ('reader', 'eabff8df990832929096878262d7d2df6269da4d30783b4e047feecf0bc34606',
         'eabff8df990832929096878262d7d2df6269da4d30783b4e047feecf0bc34606', 2),
        ('checker', '5380b541b258509bf709e9841eccd53df4e783b3da26a6271f8250dcc517adb8',
         '5380b541b258509bf709e9841eccd53df4e783b3da26a6271f8250dcc517adb8', 2),
    ),
    'pdf': (
        ('reader', '187691c54d21995a6233bb33855c7efe1373a5c4da9b4b19d5ea4a70ccbbe629',
         '02dbdef21b909205e1e32510da3adf406d1116654862b6a692554f830ea9a5d3', 2),
        ('checker', 'a2d37af0c10c356e7ec33e1e06b2ef49e4325de435d2d3bc99c35b8ce97d8aa4',
         '4ed2ef63bc10a2f593bf11906764fb938841290dd9ea80ff5b8790535393812e', 2),
    ),
    'txt': (
        ('reader', '17bc9adc9c0484a7066a938baab6ce4fbe9f5a836cfd9590b2f791152186641c',
         '17bc9adc9c0484a7066a938baab6ce4fbe9f5a836cfd9590b2f791152186641c', 2),
        ('checker', '9b5f0d602eafa80e4e2b6118363201884560419c0e10e4bd975d9839744b9e36',
         '9b5f0d602eafa80e4e2b6118363201884560419c0e10e4bd975d9839744b9e36', 2),
    ),
    'txt-bom': (
        ('reader', '17bc9adc9c0484a7066a938baab6ce4fbe9f5a836cfd9590b2f791152186641c',
         '17bc9adc9c0484a7066a938baab6ce4fbe9f5a836cfd9590b2f791152186641c', 2),
        ('checker', '9b5f0d602eafa80e4e2b6118363201884560419c0e10e4bd975d9839744b9e36',
         '9b5f0d602eafa80e4e2b6118363201884560419c0e10e4bd975d9839744b9e36', 2),
    ),
    'txt-cr': (
        ('reader', '0875f94118fd0107f05dba6dbf108b716113276719e5579142be9bacdc0566cd',
         '0875f94118fd0107f05dba6dbf108b716113276719e5579142be9bacdc0566cd', 2),
        ('checker', 'bc983479c1ba38c642209af2f17d6c367a63f8a3022f74658d85e6e999f2509a',
         'bc983479c1ba38c642209af2f17d6c367a63f8a3022f74658d85e6e999f2509a', 2),
    ),
    'txt-crlf': (
        ('reader', '0875f94118fd0107f05dba6dbf108b716113276719e5579142be9bacdc0566cd',
         '0875f94118fd0107f05dba6dbf108b716113276719e5579142be9bacdc0566cd', 2),
        ('checker', 'bc983479c1ba38c642209af2f17d6c367a63f8a3022f74658d85e6e999f2509a',
         'bc983479c1ba38c642209af2f17d6c367a63f8a3022f74658d85e6e999f2509a', 2),
    ),
    'txt-kept': (
        ('reader', '5493d22439eb0d0aaa6ccadc4314bae18e109d3b18853a42a343723a4a4f9e81',
         '5493d22439eb0d0aaa6ccadc4314bae18e109d3b18853a42a343723a4a4f9e81', 2),
        ('checker', 'c4b413edd2b62f8975d09a2526c33830c223f9ca80e11c8279f9fd37de44feab',
         'c4b413edd2b62f8975d09a2526c33830c223f9ca80e11c8279f9fd37de44feab', 2),
    ),
    'txt-lf': (
        ('reader', '0875f94118fd0107f05dba6dbf108b716113276719e5579142be9bacdc0566cd',
         '0875f94118fd0107f05dba6dbf108b716113276719e5579142be9bacdc0566cd', 2),
        ('checker', 'bc983479c1ba38c642209af2f17d6c367a63f8a3022f74658d85e6e999f2509a',
         'bc983479c1ba38c642209af2f17d6c367a63f8a3022f74658d85e6e999f2509a', 2),
    ),
    'txt-nfc': (
        ('reader', '69936268b01285955736cce1d4f1055f1de83b0a81b1267e27cbea6ebda1dfee',
         '69936268b01285955736cce1d4f1055f1de83b0a81b1267e27cbea6ebda1dfee', 2),
        ('checker', '43d37957f3f95b3b9095f0a796974fdbf4fe5999fab8392aef996aef1ba9afa6',
         '43d37957f3f95b3b9095f0a796974fdbf4fe5999fab8392aef996aef1ba9afa6', 2),
    ),
    'txt-nfd': (
        ('reader', '69936268b01285955736cce1d4f1055f1de83b0a81b1267e27cbea6ebda1dfee',
         '69936268b01285955736cce1d4f1055f1de83b0a81b1267e27cbea6ebda1dfee', 2),
        ('checker', '43d37957f3f95b3b9095f0a796974fdbf4fe5999fab8392aef996aef1ba9afa6',
         '43d37957f3f95b3b9095f0a796974fdbf4fe5999fab8392aef996aef1ba9afa6', 2),
    ),
}
# label -> (role, sha256 of the count's body, sha256 of the send's body), as RELEASE_1_WIRE (measured after the hold)
# REPAIR-1 (ID-3): the ICD10=checker requests with the tests' fixture archive installed and pinned as
# R3_SYNTHETIC_RELEASE's (installed_archive) - the reader's as with none, the checker's with each listed code's Tabular
# notes - measured twice in two fresh processes on two test databases, equal value for value
R3_ICD10_CHECKER_TABLES_REQUESTS = {
    'paste': (
        ('reader', 'eabff8df990832929096878262d7d2df6269da4d30783b4e047feecf0bc34606',
         'eabff8df990832929096878262d7d2df6269da4d30783b4e047feecf0bc34606', 2),
        ('checker', '7f6a48422e86e556add6fc46db03ffdc54bbc81f136e7c6537d47fce804c81d9',
         '7f6a48422e86e556add6fc46db03ffdc54bbc81f136e7c6537d47fce804c81d9', 2),
    ),
    'paste-crlf': (
        ('reader', 'eabff8df990832929096878262d7d2df6269da4d30783b4e047feecf0bc34606',
         'eabff8df990832929096878262d7d2df6269da4d30783b4e047feecf0bc34606', 2),
        ('checker', '7f6a48422e86e556add6fc46db03ffdc54bbc81f136e7c6537d47fce804c81d9',
         '7f6a48422e86e556add6fc46db03ffdc54bbc81f136e7c6537d47fce804c81d9', 2),
    ),
    'pdf': (
        ('reader', '187691c54d21995a6233bb33855c7efe1373a5c4da9b4b19d5ea4a70ccbbe629',
         '02dbdef21b909205e1e32510da3adf406d1116654862b6a692554f830ea9a5d3', 2),
        ('checker', '0b3b4f58439fe33222c1bc04c148cba69cbd2c21ffa4a34a98c7c9d04cc28fa4',
         'ac8d051fe8cf671d14a6f94f6cfb0336ecadeee42544e45549f8051f9f60492c', 2),
    ),
    'txt': (
        ('reader', '17bc9adc9c0484a7066a938baab6ce4fbe9f5a836cfd9590b2f791152186641c',
         '17bc9adc9c0484a7066a938baab6ce4fbe9f5a836cfd9590b2f791152186641c', 2),
        ('checker', '101c590ddd5c1f4d7a8359a153e4b89794371ffcbe108f88e275deac86909fa5',
         '101c590ddd5c1f4d7a8359a153e4b89794371ffcbe108f88e275deac86909fa5', 2),
    ),
    'txt-bom': (
        ('reader', '17bc9adc9c0484a7066a938baab6ce4fbe9f5a836cfd9590b2f791152186641c',
         '17bc9adc9c0484a7066a938baab6ce4fbe9f5a836cfd9590b2f791152186641c', 2),
        ('checker', '101c590ddd5c1f4d7a8359a153e4b89794371ffcbe108f88e275deac86909fa5',
         '101c590ddd5c1f4d7a8359a153e4b89794371ffcbe108f88e275deac86909fa5', 2),
    ),
    'txt-cr': (
        ('reader', '0875f94118fd0107f05dba6dbf108b716113276719e5579142be9bacdc0566cd',
         '0875f94118fd0107f05dba6dbf108b716113276719e5579142be9bacdc0566cd', 2),
        ('checker', 'ef78e26a42bd5fe3fad1d0e0fd3acb0467ab225b9f74dddf706dabcba70b87f0',
         'ef78e26a42bd5fe3fad1d0e0fd3acb0467ab225b9f74dddf706dabcba70b87f0', 2),
    ),
    'txt-crlf': (
        ('reader', '0875f94118fd0107f05dba6dbf108b716113276719e5579142be9bacdc0566cd',
         '0875f94118fd0107f05dba6dbf108b716113276719e5579142be9bacdc0566cd', 2),
        ('checker', 'ef78e26a42bd5fe3fad1d0e0fd3acb0467ab225b9f74dddf706dabcba70b87f0',
         'ef78e26a42bd5fe3fad1d0e0fd3acb0467ab225b9f74dddf706dabcba70b87f0', 2),
    ),
    'txt-kept': (
        ('reader', '5493d22439eb0d0aaa6ccadc4314bae18e109d3b18853a42a343723a4a4f9e81',
         '5493d22439eb0d0aaa6ccadc4314bae18e109d3b18853a42a343723a4a4f9e81', 2),
        ('checker', '0215069f61bb69f54d8aaa9591108cafbc0295353b00497d5928ce05576615ea',
         '0215069f61bb69f54d8aaa9591108cafbc0295353b00497d5928ce05576615ea', 2),
    ),
    'txt-lf': (
        ('reader', '0875f94118fd0107f05dba6dbf108b716113276719e5579142be9bacdc0566cd',
         '0875f94118fd0107f05dba6dbf108b716113276719e5579142be9bacdc0566cd', 2),
        ('checker', 'ef78e26a42bd5fe3fad1d0e0fd3acb0467ab225b9f74dddf706dabcba70b87f0',
         'ef78e26a42bd5fe3fad1d0e0fd3acb0467ab225b9f74dddf706dabcba70b87f0', 2),
    ),
    'txt-nfc': (
        ('reader', '69936268b01285955736cce1d4f1055f1de83b0a81b1267e27cbea6ebda1dfee',
         '69936268b01285955736cce1d4f1055f1de83b0a81b1267e27cbea6ebda1dfee', 2),
        ('checker', '4dea8fe8a47c9536ccb9906c48fe67f722a2e34a52baee20c3a638f3d2996efb',
         '4dea8fe8a47c9536ccb9906c48fe67f722a2e34a52baee20c3a638f3d2996efb', 2),
    ),
    'txt-nfd': (
        ('reader', '69936268b01285955736cce1d4f1055f1de83b0a81b1267e27cbea6ebda1dfee',
         '69936268b01285955736cce1d4f1055f1de83b0a81b1267e27cbea6ebda1dfee', 2),
        ('checker', '4dea8fe8a47c9536ccb9906c48fe67f722a2e34a52baee20c3a638f3d2996efb',
         '4dea8fe8a47c9536ccb9906c48fe67f722a2e34a52baee20c3a638f3d2996efb', 2),
    ),
}
R3_ICD10_CHECKER_TABLES_WIRE = {
    'paste': (
        ('reader', '68daa6b640f55d9954a29ee226c425b2af67c7e0d000b5cda7903dd3008ea86c',
         '853ded3fb239043cb22b0649dd11d931acba00b9264a88a1a45cc8aaeab763f7'),
        ('checker', 'cdbc4edec9c18c92a47da95fec0d689806f1838c760bbb5b9f812379c1793e5c',
         '3d22c6797b057a1b66e706d3b42fa56c3fe1d362876276e6e60fdae182dd6306'),
    ),
    'paste-crlf': (
        ('reader', '68daa6b640f55d9954a29ee226c425b2af67c7e0d000b5cda7903dd3008ea86c',
         '853ded3fb239043cb22b0649dd11d931acba00b9264a88a1a45cc8aaeab763f7'),
        ('checker', 'cdbc4edec9c18c92a47da95fec0d689806f1838c760bbb5b9f812379c1793e5c',
         '3d22c6797b057a1b66e706d3b42fa56c3fe1d362876276e6e60fdae182dd6306'),
    ),
    'pdf': (
        ('reader', 'a3b6af49081f56eb3a58181a381d2777a530ddf57bc2a7953a3df8424b34582b',
         '00dee2329e2489a4a264f9195396b4312a5971bc31a2f062cd296e12ef0c79a3'),
        ('checker', '09383849558333cd4c6eb40f0d4b3ad225932af8300b55fa0bf79e67ea380372',
         'b29e18b78303f07d227223ede1a204d2b36f125afe96063a2d05435d15d3624b'),
    ),
    'txt': (
        ('reader', 'acd56ef94dd7a31c9cedec96d5d7b867d54b015ebe42d716cbdcbe194443f94e',
         '78a59caef07b6d6a99afa4dae9d4fe11a3f2f7356e7e694e92f78ac5e64e1d9f'),
        ('checker', 'ac949f2a2894f8751af59aa12827103a2b3942203b639a48b5b375be93e72e43',
         '50c1c5aca6530db3fc3cfb8663b5c735c98e0cd6b4e4fd76ba6d0267f8847bea'),
    ),
    'txt-bom': (
        ('reader', 'acd56ef94dd7a31c9cedec96d5d7b867d54b015ebe42d716cbdcbe194443f94e',
         '78a59caef07b6d6a99afa4dae9d4fe11a3f2f7356e7e694e92f78ac5e64e1d9f'),
        ('checker', 'ac949f2a2894f8751af59aa12827103a2b3942203b639a48b5b375be93e72e43',
         '50c1c5aca6530db3fc3cfb8663b5c735c98e0cd6b4e4fd76ba6d0267f8847bea'),
    ),
    'txt-cr': (
        ('reader', 'a9fee175c6856b21f877631920582fb7fcd0c3ac8afe6dcf0b8392ede83bced1',
         '361b1fa1a404870372028deee5af7bea4eec0d0e7b03f5f94ac972a47f8d6509'),
        ('checker', '8f3c23ed10703a350c1826247db3041fc91bd0321757765fc9856d44a14fd68a',
         '2b3f27d89043e11c2663d342e413f2ac9cd41d7ea92badd2f51400eb3f872281'),
    ),
    'txt-crlf': (
        ('reader', 'a9fee175c6856b21f877631920582fb7fcd0c3ac8afe6dcf0b8392ede83bced1',
         '361b1fa1a404870372028deee5af7bea4eec0d0e7b03f5f94ac972a47f8d6509'),
        ('checker', '8f3c23ed10703a350c1826247db3041fc91bd0321757765fc9856d44a14fd68a',
         '2b3f27d89043e11c2663d342e413f2ac9cd41d7ea92badd2f51400eb3f872281'),
    ),
    'txt-kept': (
        ('reader', '4a5d2aa7f162acf526fbca06e8260d04b7bf72ff77ba6d4c6a7e348b32b65c75',
         '4976db40d1a8e779ac510b24e24ad157823637b193997aae4a73b3748194d5a7'),
        ('checker', 'b5ae812b4ac6ba61456defba35cff9fd2ed0c4d02742a3f21a07924be36feaae',
         'b587ffdaf20d253bee308e049594d86624ba7b09c2c7c19fc7b18b8d7d7010ef'),
    ),
    'txt-lf': (
        ('reader', 'a9fee175c6856b21f877631920582fb7fcd0c3ac8afe6dcf0b8392ede83bced1',
         '361b1fa1a404870372028deee5af7bea4eec0d0e7b03f5f94ac972a47f8d6509'),
        ('checker', '8f3c23ed10703a350c1826247db3041fc91bd0321757765fc9856d44a14fd68a',
         '2b3f27d89043e11c2663d342e413f2ac9cd41d7ea92badd2f51400eb3f872281'),
    ),
    'txt-nfc': (
        ('reader', '0afad1bcd568fac0fa41f437a6a14429c62aa4969087887356478cbb83a7bd3b',
         '2e79620ff2b9fc8597db34ddeb7189228917862954cae12a3744d3fcef62ecf7'),
        ('checker', '34e48bdd4df8782f0b3509c5407b387b03df698b5014a7ac79c57144be1022c7',
         'fac53c37be6b8afcf28623e315e1585e3dacbb0c9edd2fd9a0c720a84dd81383'),
    ),
    'txt-nfd': (
        ('reader', '0afad1bcd568fac0fa41f437a6a14429c62aa4969087887356478cbb83a7bd3b',
         '2e79620ff2b9fc8597db34ddeb7189228917862954cae12a3744d3fcef62ecf7'),
        ('checker', '34e48bdd4df8782f0b3509c5407b387b03df698b5014a7ac79c57144be1022c7',
         'fac53c37be6b8afcf28623e315e1585e3dacbb0c9edd2fd9a0c720a84dd81383'),
    ),
}
R3_ICD10_ON_WIRE = {
    'paste': (
        ('reader', '68daa6b640f55d9954a29ee226c425b2af67c7e0d000b5cda7903dd3008ea86c',
         '853ded3fb239043cb22b0649dd11d931acba00b9264a88a1a45cc8aaeab763f7'),
        ('checker', 'b1c4319cf3e26939389e4c30924d3ded6c4ec20272c026d442788bcf8265f8d8',
         '09782ef67be4d692a988e9f1f0330b5ca920269022b2b6f0a068f1e2fcca532a'),
    ),
    'paste-crlf': (
        ('reader', '68daa6b640f55d9954a29ee226c425b2af67c7e0d000b5cda7903dd3008ea86c',
         '853ded3fb239043cb22b0649dd11d931acba00b9264a88a1a45cc8aaeab763f7'),
        ('checker', 'b1c4319cf3e26939389e4c30924d3ded6c4ec20272c026d442788bcf8265f8d8',
         '09782ef67be4d692a988e9f1f0330b5ca920269022b2b6f0a068f1e2fcca532a'),
    ),
    'pdf': (
        ('reader', 'a3b6af49081f56eb3a58181a381d2777a530ddf57bc2a7953a3df8424b34582b',
         '00dee2329e2489a4a264f9195396b4312a5971bc31a2f062cd296e12ef0c79a3'),
        ('checker', '7f4d37ee6e464fcacac0712b3f9d2e16ceca6fda532e33d73cf1b061494b3029',
         '51907422f3e3f77238ae5f22ee2e77215ef392282f59c398add2b3668ee78cdd'),
    ),
    'txt': (
        ('reader', 'acd56ef94dd7a31c9cedec96d5d7b867d54b015ebe42d716cbdcbe194443f94e',
         '78a59caef07b6d6a99afa4dae9d4fe11a3f2f7356e7e694e92f78ac5e64e1d9f'),
        ('checker', 'c1964ac67cf9e752d7d0d68bbd7692ab7dc7bdb4aff34532118246f6d5d1534b',
         'b752a1dca6735bcbd7fe5a4f9761f3e73e02adfe8a80da13f983613ff18b5430'),
    ),
    'txt-bom': (
        ('reader', 'acd56ef94dd7a31c9cedec96d5d7b867d54b015ebe42d716cbdcbe194443f94e',
         '78a59caef07b6d6a99afa4dae9d4fe11a3f2f7356e7e694e92f78ac5e64e1d9f'),
        ('checker', 'c1964ac67cf9e752d7d0d68bbd7692ab7dc7bdb4aff34532118246f6d5d1534b',
         'b752a1dca6735bcbd7fe5a4f9761f3e73e02adfe8a80da13f983613ff18b5430'),
    ),
    'txt-cr': (
        ('reader', 'a9fee175c6856b21f877631920582fb7fcd0c3ac8afe6dcf0b8392ede83bced1',
         '361b1fa1a404870372028deee5af7bea4eec0d0e7b03f5f94ac972a47f8d6509'),
        ('checker', '3b4a42b4c591b94bfc320b2b844d14218cab4039dd8bee9eb3fe93894701c3fa',
         'f9d333f6e5b128d68caa182da8c8722cce433d8654c9d507687ae85bfaa0be4b'),
    ),
    'txt-crlf': (
        ('reader', 'a9fee175c6856b21f877631920582fb7fcd0c3ac8afe6dcf0b8392ede83bced1',
         '361b1fa1a404870372028deee5af7bea4eec0d0e7b03f5f94ac972a47f8d6509'),
        ('checker', '3b4a42b4c591b94bfc320b2b844d14218cab4039dd8bee9eb3fe93894701c3fa',
         'f9d333f6e5b128d68caa182da8c8722cce433d8654c9d507687ae85bfaa0be4b'),
    ),
    'txt-kept': (
        ('reader', '4a5d2aa7f162acf526fbca06e8260d04b7bf72ff77ba6d4c6a7e348b32b65c75',
         '4976db40d1a8e779ac510b24e24ad157823637b193997aae4a73b3748194d5a7'),
        ('checker', '7d9a8f1b0cc6cb004b5d38939d0521196d5d8f0b9f43c82f06b3557e611137de',
         '068367ce8685dec29799251e4b8cac7970b64a149a16cefef8bcbbffcdcd7f33'),
    ),
    'txt-lf': (
        ('reader', 'a9fee175c6856b21f877631920582fb7fcd0c3ac8afe6dcf0b8392ede83bced1',
         '361b1fa1a404870372028deee5af7bea4eec0d0e7b03f5f94ac972a47f8d6509'),
        ('checker', '3b4a42b4c591b94bfc320b2b844d14218cab4039dd8bee9eb3fe93894701c3fa',
         'f9d333f6e5b128d68caa182da8c8722cce433d8654c9d507687ae85bfaa0be4b'),
    ),
    'txt-nfc': (
        ('reader', '0afad1bcd568fac0fa41f437a6a14429c62aa4969087887356478cbb83a7bd3b',
         '2e79620ff2b9fc8597db34ddeb7189228917862954cae12a3744d3fcef62ecf7'),
        ('checker', '9944b3256e1d9787cf2be564aa32fa6f5b645584b5202b6919b6786cbeecf2af',
         'b3f732b3b7fe0b00dad4a0fed8b6668841532ebb7b1b48b6fc830e977280ef37'),
    ),
    'txt-nfd': (
        ('reader', '0afad1bcd568fac0fa41f437a6a14429c62aa4969087887356478cbb83a7bd3b',
         '2e79620ff2b9fc8597db34ddeb7189228917862954cae12a3744d3fcef62ecf7'),
        ('checker', '9944b3256e1d9787cf2be564aa32fa6f5b645584b5202b6919b6786cbeecf2af',
         'b3f732b3b7fe0b00dad4a0fed8b6668841532ebb7b1b48b6fc830e977280ef37'),
    ),
}
R3_ICD10_CHECKER_WIRE = {
    'paste': (
        ('reader', '68daa6b640f55d9954a29ee226c425b2af67c7e0d000b5cda7903dd3008ea86c',
         '853ded3fb239043cb22b0649dd11d931acba00b9264a88a1a45cc8aaeab763f7'),
        ('checker', '54c74076c1e800b06ab294a7400290f87b17599b7fd8640e4f177142c9bac6e2',
         'be0fd12932adf78975ed64baa1d9d043b9593a093673c1fddd53400b4ea76aba'),
    ),
    'paste-crlf': (
        ('reader', '68daa6b640f55d9954a29ee226c425b2af67c7e0d000b5cda7903dd3008ea86c',
         '853ded3fb239043cb22b0649dd11d931acba00b9264a88a1a45cc8aaeab763f7'),
        ('checker', '54c74076c1e800b06ab294a7400290f87b17599b7fd8640e4f177142c9bac6e2',
         'be0fd12932adf78975ed64baa1d9d043b9593a093673c1fddd53400b4ea76aba'),
    ),
    'pdf': (
        ('reader', 'a3b6af49081f56eb3a58181a381d2777a530ddf57bc2a7953a3df8424b34582b',
         '00dee2329e2489a4a264f9195396b4312a5971bc31a2f062cd296e12ef0c79a3'),
        ('checker', 'bc86a59651a2bcaf55c41793fbdb94e48f1eb0df5432633959e094b7cd9389b0',
         '154a2f03da3e43a203de834dbf6159e3b4c963c5773b978130664f097979cdc4'),
    ),
    'txt': (
        ('reader', 'acd56ef94dd7a31c9cedec96d5d7b867d54b015ebe42d716cbdcbe194443f94e',
         '78a59caef07b6d6a99afa4dae9d4fe11a3f2f7356e7e694e92f78ac5e64e1d9f'),
        ('checker', '94ed57b443cf7152685272319e1fe1a7ee395797b13574b04879ec5c64978578',
         '5ebb6907cbbfcd34f57dd3a7d2fa127a7ae0c1ec200afa43c9ebe7a75e339089'),
    ),
    'txt-bom': (
        ('reader', 'acd56ef94dd7a31c9cedec96d5d7b867d54b015ebe42d716cbdcbe194443f94e',
         '78a59caef07b6d6a99afa4dae9d4fe11a3f2f7356e7e694e92f78ac5e64e1d9f'),
        ('checker', '94ed57b443cf7152685272319e1fe1a7ee395797b13574b04879ec5c64978578',
         '5ebb6907cbbfcd34f57dd3a7d2fa127a7ae0c1ec200afa43c9ebe7a75e339089'),
    ),
    'txt-cr': (
        ('reader', 'a9fee175c6856b21f877631920582fb7fcd0c3ac8afe6dcf0b8392ede83bced1',
         '361b1fa1a404870372028deee5af7bea4eec0d0e7b03f5f94ac972a47f8d6509'),
        ('checker', 'f8d82a2c97138794b5733222c6c49b76005fd21ae88ca310d4fad061a39bbde2',
         'fbd955314e287a06bd97003199452a36e70ed59b45ab91d0445fef66e5457c6a'),
    ),
    'txt-crlf': (
        ('reader', 'a9fee175c6856b21f877631920582fb7fcd0c3ac8afe6dcf0b8392ede83bced1',
         '361b1fa1a404870372028deee5af7bea4eec0d0e7b03f5f94ac972a47f8d6509'),
        ('checker', 'f8d82a2c97138794b5733222c6c49b76005fd21ae88ca310d4fad061a39bbde2',
         'fbd955314e287a06bd97003199452a36e70ed59b45ab91d0445fef66e5457c6a'),
    ),
    'txt-kept': (
        ('reader', '4a5d2aa7f162acf526fbca06e8260d04b7bf72ff77ba6d4c6a7e348b32b65c75',
         '4976db40d1a8e779ac510b24e24ad157823637b193997aae4a73b3748194d5a7'),
        ('checker', '79a09d1c3ce1354dbfdfe085aa0584cb5b9e1a23a1a9e4c6a6bf5cff8819cae6',
         '51505ee2e976b335684add8090422079953c7f897f1111933ec89ca98b8eb8ca'),
    ),
    'txt-lf': (
        ('reader', 'a9fee175c6856b21f877631920582fb7fcd0c3ac8afe6dcf0b8392ede83bced1',
         '361b1fa1a404870372028deee5af7bea4eec0d0e7b03f5f94ac972a47f8d6509'),
        ('checker', 'f8d82a2c97138794b5733222c6c49b76005fd21ae88ca310d4fad061a39bbde2',
         'fbd955314e287a06bd97003199452a36e70ed59b45ab91d0445fef66e5457c6a'),
    ),
    'txt-nfc': (
        ('reader', '0afad1bcd568fac0fa41f437a6a14429c62aa4969087887356478cbb83a7bd3b',
         '2e79620ff2b9fc8597db34ddeb7189228917862954cae12a3744d3fcef62ecf7'),
        ('checker', '8cd8380b13b9367985e2851df80d99799e0d275a1ea07713b4f88c2b5dbaaa45',
         '97ae5d24abab6913a3404a551ba660f899773782222abacf2f4befa1ec5fb18f'),
    ),
    'txt-nfd': (
        ('reader', '0afad1bcd568fac0fa41f437a6a14429c62aa4969087887356478cbb83a7bd3b',
         '2e79620ff2b9fc8597db34ddeb7189228917862954cae12a3744d3fcef62ecf7'),
        ('checker', '8cd8380b13b9367985e2851df80d99799e0d275a1ea07713b4f88c2b5dbaaa45',
         '97ae5d24abab6913a3404a551ba660f899773782222abacf2f4befa1ec5fb18f'),
    ),
}
R3_ON = {'ICD10': 'on', 'AUTO_ANSWER': 'off', 'FEATURE_SPECIALTIES': ('gastroenterology',)}
R3_CHECKER = {'ICD10': 'checker', 'AUTO_ANSWER': 'off', 'FEATURE_SPECIALTIES': ('gastroenterology',)}
# The anesthesia build's S2 (ruling R1, the owner's D960): label -> each request an anesthesia practice's round made with
# ICD-10 on, then ICD10=checker over the pinned release (install_pinned_release), is sent - the anesthesia texts, its
# checker listed each block (coded_anes) - measured 2026-12-17 twice in two fresh processes on two test databases
# (anes1 and anes2), equal value for value. Pins of their own: no other table moves for them
# (S2's clinical refutation, 2026-12-17: both tables re-measured on purpose, the anesthesia texts amended before any paid
# read - still anesthesia@1 - twice in two fresh processes on two test databases, anes1 and anes2, equal value for
# value; every reader and checker request of these tables moves, and no other table moves)
# (S2's second clinical refutation, 2026-12-17: both tables re-measured on purpose, the anesthesia texts amended
# again before any paid read by the lead's Clarification 2 - still anesthesia@1 - twice in two fresh processes on
# two test databases, anes1 and anes2, equal value for value; every reader and checker request of these tables
# moves, and no other table moves)
# (S2's third clinical re-attack, 2026-12-17, R3-CLIN-1: both tables re-measured on purpose, the anesthesia texts
# naming the direction facts as one set - still anesthesia@1 by the lead's decision, D1057 - twice in two fresh
# processes on two test databases, anes1 and anes2, equal value for value; every reader and checker request of
# these tables moves, and no other table moves)
# (S2's fourth repair, 2026-12-17: both tables re-measured on purpose, the anesthesia texts' A8 naming the section
# markers' words (D1060) and the reader's A3 without its example (R4-CLIN-4) - still anesthesia@1 by the lead's
# decision - twice in two fresh processes on two test databases, anes1 and anes2, equal value for value; every
# reader and checker request of these tables moves, and no other table moves)
# (S2's fifth repair, 2026-12-18: both tables re-measured on purpose, the anesthesia texts' A8 naming the shared
# section reader's other marker-like leads too (R5-CLIN-2, the lead's D1072) - still anesthesia@1 until the first
# install - twice in two fresh processes on two test databases, anes1 and anes2, equal value for value, the
# harness giving HEAD's pins at the texts before the change; every reader and checker request of these tables
# moves, and no other table moves)
# (S2's sixth repair, 2026-12-18: both tables re-measured on purpose, the anesthesia texts' A8 stating the
# section-word sentence as a principle, not a list of lead forms (R6-CLIN-1 and R6-CLIN-2, the lead's D1088 -
# the rulings' Clarification 5) - still anesthesia@1 until the first install - twice in two fresh processes on
# two test databases, anes1 and anes2, equal value for value, the harness giving HEAD's pins (7df6c7bc) at the
# texts before the change on a third, anes3; every reader and checker request of these tables moves, and no
# other table moves)
# (S2's seventh repair, 2026-12-18: both tables re-measured on purpose, the anesthesia texts' A8 principle
# given back the fifth repair's longer-word clause (R7-CLIN-1, the lead's D1093 - the rulings' Clarification
# 6) - still anesthesia@1 until the first install - twice in two fresh processes on two test databases, anes1
# and anes2, equal value for value, the harness giving HEAD's pins (cd6307c1) at the texts before the change
# on a third, anes3; every reader and checker request of these tables moves, and no other table moves)
# (S2's eighth repair, 2026-12-18: both tables re-measured on purpose, the anesthesia texts' A8 principle
# speaking of analysis lines only - "no analysis line begins" where it said "no line begins" (the lead's
# D1096 - the rulings' Clarification 7) - still anesthesia@1 until the first install - twice in two fresh
# processes on two test databases, anes1 and anes2, equal value for value, the harness giving HEAD's pins
# (b1ba3739) at the texts before the change on a third, anes3; every reader and checker request of these
# tables moves, and no other table moves)
# (S8's repair, 2026-12-20: both tables re-measured on purpose, the anesthesia texts stating neuraxial
# labor analgesia's time once in each - after A3's rule in the reader, after the time check's in the
# checker (the lead's D1176 (6) - the rulings' Clarification 11; S7's paid pair G, c13h) - still
# anesthesia@1 until the first install - twice in two fresh processes on two test databases, anes37 and
# anes38, equal value for value, the harness giving these tables' pins as 77317aa56e held them at the
# texts before the change on a third, anes39, the rest of the tree this repair's; every reader and
# checker request of these tables moves, and no other table moves)
ANESTHESIA_ON_REQUESTS = {
    'paste': (
        ('reader', '0db7746e26dfd55981834f198206ef791b7c5e5c765c62d415af51286c0bdc07',
         '0db7746e26dfd55981834f198206ef791b7c5e5c765c62d415af51286c0bdc07', 2),
        ('checker', 'd77828d42a0ec67046b86639d3e369740d40141c7651a3c2a744bbe63aa70296',
         'd77828d42a0ec67046b86639d3e369740d40141c7651a3c2a744bbe63aa70296', 2),
    ),
    'paste-crlf': (
        ('reader', '0db7746e26dfd55981834f198206ef791b7c5e5c765c62d415af51286c0bdc07',
         '0db7746e26dfd55981834f198206ef791b7c5e5c765c62d415af51286c0bdc07', 2),
        ('checker', 'd77828d42a0ec67046b86639d3e369740d40141c7651a3c2a744bbe63aa70296',
         'd77828d42a0ec67046b86639d3e369740d40141c7651a3c2a744bbe63aa70296', 2),
    ),
    'pdf': (
        ('reader', 'd0e850a7b063862f38ba76ad0999248b69f6595ab9514bf607db3bd51a0a1c07',
         '86b4ebd4096b0897492d2763d59aa4be0f8cfeb3ade792df85d711b711227f65', 2),
        ('checker', '0decb608a57fa99cdf2ff1f9afbb1fb794f048e22838dbc909a93f78d64636ae',
         'ef683e0e8f6432433bb8ac5d8cf21b31d86e78a0b5559509b9bc76f7f51647f3', 2),
    ),
    'txt': (
        ('reader', 'fb883e1ea28d1a138733aacae042e6863db6cd6a677894187ceac72138c006e0',
         'fb883e1ea28d1a138733aacae042e6863db6cd6a677894187ceac72138c006e0', 2),
        ('checker', '26a7cc8f891d8a220eeef6be073dffcb53225ed05f45f4a34260f2569cb08192',
         '26a7cc8f891d8a220eeef6be073dffcb53225ed05f45f4a34260f2569cb08192', 2),
    ),
    'txt-bom': (
        ('reader', 'fb883e1ea28d1a138733aacae042e6863db6cd6a677894187ceac72138c006e0',
         'fb883e1ea28d1a138733aacae042e6863db6cd6a677894187ceac72138c006e0', 2),
        ('checker', '26a7cc8f891d8a220eeef6be073dffcb53225ed05f45f4a34260f2569cb08192',
         '26a7cc8f891d8a220eeef6be073dffcb53225ed05f45f4a34260f2569cb08192', 2),
    ),
    'txt-cr': (
        ('reader', '887402f24c6883d9d658d91cf66bd64afb36001a43feb09338ff505d423f4f6f',
         '887402f24c6883d9d658d91cf66bd64afb36001a43feb09338ff505d423f4f6f', 2),
        ('checker', 'c57d05fce12ca218eeefb3b82a1fcb4e9e652a6151e2983683be462aff073b9b',
         'c57d05fce12ca218eeefb3b82a1fcb4e9e652a6151e2983683be462aff073b9b', 2),
    ),
    'txt-crlf': (
        ('reader', '887402f24c6883d9d658d91cf66bd64afb36001a43feb09338ff505d423f4f6f',
         '887402f24c6883d9d658d91cf66bd64afb36001a43feb09338ff505d423f4f6f', 2),
        ('checker', 'c57d05fce12ca218eeefb3b82a1fcb4e9e652a6151e2983683be462aff073b9b',
         'c57d05fce12ca218eeefb3b82a1fcb4e9e652a6151e2983683be462aff073b9b', 2),
    ),
    'txt-kept': (
        ('reader', '7a48a6753ac421152144a2056fec11171cb3cc1900655de2e9f360d2515e89b1',
         '7a48a6753ac421152144a2056fec11171cb3cc1900655de2e9f360d2515e89b1', 2),
        ('checker', 'f72a4993ad9223d00751a3e8c93581970eb923d32de4bd44db795950f953e61e',
         'f72a4993ad9223d00751a3e8c93581970eb923d32de4bd44db795950f953e61e', 2),
    ),
    'txt-lf': (
        ('reader', '887402f24c6883d9d658d91cf66bd64afb36001a43feb09338ff505d423f4f6f',
         '887402f24c6883d9d658d91cf66bd64afb36001a43feb09338ff505d423f4f6f', 2),
        ('checker', 'c57d05fce12ca218eeefb3b82a1fcb4e9e652a6151e2983683be462aff073b9b',
         'c57d05fce12ca218eeefb3b82a1fcb4e9e652a6151e2983683be462aff073b9b', 2),
    ),
    'txt-nfc': (
        ('reader', 'ac4f0c9f77f246732d42c90fe4788426c69654b3629172ad0b915af542bf10e4',
         'ac4f0c9f77f246732d42c90fe4788426c69654b3629172ad0b915af542bf10e4', 2),
        ('checker', '919b09352e0fb58d0243cb8f3e309692f8ce778a149904e9fc880df7cb963803',
         '919b09352e0fb58d0243cb8f3e309692f8ce778a149904e9fc880df7cb963803', 2),
    ),
    'txt-nfd': (
        ('reader', 'ac4f0c9f77f246732d42c90fe4788426c69654b3629172ad0b915af542bf10e4',
         'ac4f0c9f77f246732d42c90fe4788426c69654b3629172ad0b915af542bf10e4', 2),
        ('checker', '919b09352e0fb58d0243cb8f3e309692f8ce778a149904e9fc880df7cb963803',
         '919b09352e0fb58d0243cb8f3e309692f8ce778a149904e9fc880df7cb963803', 2),
    ),
}
ANESTHESIA_CHECKER_REQUESTS = {
    'paste': (
        ('reader', '0db7746e26dfd55981834f198206ef791b7c5e5c765c62d415af51286c0bdc07',
         '0db7746e26dfd55981834f198206ef791b7c5e5c765c62d415af51286c0bdc07', 2),
        ('checker', '981b91ab72cece35837da89a836648e713d53d2d60cfc02f50f33dcae16b2998',
         '981b91ab72cece35837da89a836648e713d53d2d60cfc02f50f33dcae16b2998', 2),
    ),
    'paste-crlf': (
        ('reader', '0db7746e26dfd55981834f198206ef791b7c5e5c765c62d415af51286c0bdc07',
         '0db7746e26dfd55981834f198206ef791b7c5e5c765c62d415af51286c0bdc07', 2),
        ('checker', '981b91ab72cece35837da89a836648e713d53d2d60cfc02f50f33dcae16b2998',
         '981b91ab72cece35837da89a836648e713d53d2d60cfc02f50f33dcae16b2998', 2),
    ),
    'pdf': (
        ('reader', 'd0e850a7b063862f38ba76ad0999248b69f6595ab9514bf607db3bd51a0a1c07',
         '86b4ebd4096b0897492d2763d59aa4be0f8cfeb3ade792df85d711b711227f65', 2),
        ('checker', '3c23d2a8b8ed4281e5cf90d0b3b4beb73d938186d0bd48f8532b1ea58b47e200',
         '09a3963c6b65e335a4218a417f65e1a57e25d6eaad276afef446d8c3c1f7880c', 2),
    ),
    'txt': (
        ('reader', 'fb883e1ea28d1a138733aacae042e6863db6cd6a677894187ceac72138c006e0',
         'fb883e1ea28d1a138733aacae042e6863db6cd6a677894187ceac72138c006e0', 2),
        ('checker', '87efb99c54befa58bd969bdd56d75db0dcd9fab63350e1e01ec052ad917523cd',
         '87efb99c54befa58bd969bdd56d75db0dcd9fab63350e1e01ec052ad917523cd', 2),
    ),
    'txt-bom': (
        ('reader', 'fb883e1ea28d1a138733aacae042e6863db6cd6a677894187ceac72138c006e0',
         'fb883e1ea28d1a138733aacae042e6863db6cd6a677894187ceac72138c006e0', 2),
        ('checker', '87efb99c54befa58bd969bdd56d75db0dcd9fab63350e1e01ec052ad917523cd',
         '87efb99c54befa58bd969bdd56d75db0dcd9fab63350e1e01ec052ad917523cd', 2),
    ),
    'txt-cr': (
        ('reader', '887402f24c6883d9d658d91cf66bd64afb36001a43feb09338ff505d423f4f6f',
         '887402f24c6883d9d658d91cf66bd64afb36001a43feb09338ff505d423f4f6f', 2),
        ('checker', '94aff8762e2d7397d2aebba90ff30b16d99e7cca6302c76c17572bbea8b694d6',
         '94aff8762e2d7397d2aebba90ff30b16d99e7cca6302c76c17572bbea8b694d6', 2),
    ),
    'txt-crlf': (
        ('reader', '887402f24c6883d9d658d91cf66bd64afb36001a43feb09338ff505d423f4f6f',
         '887402f24c6883d9d658d91cf66bd64afb36001a43feb09338ff505d423f4f6f', 2),
        ('checker', '94aff8762e2d7397d2aebba90ff30b16d99e7cca6302c76c17572bbea8b694d6',
         '94aff8762e2d7397d2aebba90ff30b16d99e7cca6302c76c17572bbea8b694d6', 2),
    ),
    'txt-kept': (
        ('reader', '7a48a6753ac421152144a2056fec11171cb3cc1900655de2e9f360d2515e89b1',
         '7a48a6753ac421152144a2056fec11171cb3cc1900655de2e9f360d2515e89b1', 2),
        ('checker', '232a5780c14ffc5f1c9cc67452ff613074d988b6c7b207dd7927a564230969cc',
         '232a5780c14ffc5f1c9cc67452ff613074d988b6c7b207dd7927a564230969cc', 2),
    ),
    'txt-lf': (
        ('reader', '887402f24c6883d9d658d91cf66bd64afb36001a43feb09338ff505d423f4f6f',
         '887402f24c6883d9d658d91cf66bd64afb36001a43feb09338ff505d423f4f6f', 2),
        ('checker', '94aff8762e2d7397d2aebba90ff30b16d99e7cca6302c76c17572bbea8b694d6',
         '94aff8762e2d7397d2aebba90ff30b16d99e7cca6302c76c17572bbea8b694d6', 2),
    ),
    'txt-nfc': (
        ('reader', 'ac4f0c9f77f246732d42c90fe4788426c69654b3629172ad0b915af542bf10e4',
         'ac4f0c9f77f246732d42c90fe4788426c69654b3629172ad0b915af542bf10e4', 2),
        ('checker', 'c1b4ec1466ff8032463086e41ad35880c38008a9c6c1fa2ae378e9bdf7218687',
         'c1b4ec1466ff8032463086e41ad35880c38008a9c6c1fa2ae378e9bdf7218687', 2),
    ),
    'txt-nfd': (
        ('reader', 'ac4f0c9f77f246732d42c90fe4788426c69654b3629172ad0b915af542bf10e4',
         'ac4f0c9f77f246732d42c90fe4788426c69654b3629172ad0b915af542bf10e4', 2),
        ('checker', 'c1b4ec1466ff8032463086e41ad35880c38008a9c6c1fa2ae378e9bdf7218687',
         'c1b4ec1466ff8032463086e41ad35880c38008a9c6c1fa2ae378e9bdf7218687', 2),
    ),
}
ANES_ON = {'ICD10': 'on', 'AUTO_ANSWER': 'off', 'FEATURE_SPECIALTIES': ('all',)}
ANES_CHECKER = {'ICD10': 'checker', 'AUTO_ANSWER': 'off', 'FEATURE_SPECIALTIES': ('all',)}


def coded_dx(ws, user, case) -> tuple:
    """coded() for a round of ``ws`` coded with ICD-10 on: the shipped job path answered by RELEASE_3_DX_READER and
    RELEASE_3_DX_CHECKER (each section under its marker, tests.support.rounds' DX builders). The (role, Request) pairs
    the coder was sent, in order, and the round's final state."""
    enc = f.encounter(ws, user, service_date='2026-11-02', insurance='medicare', title='Request identity case')
    made = CASES[case]
    revision = f.paste(enc, user, text=made['paste']) if 'paste' in made else f.upload(enc, user, **made)
    jobs.start_round(enc, revision, models.CodingRound.UPLOAD, user)
    fake = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(RELEASE_3_DX_READER)),
                       checker=f.succeeded(r.dx_checker_message(RELEASE_3_DX_CHECKER)))
    with mock.patch.object(fable_client, 'coder', return_value=fake):
        jobs.run_job(jobs.claim_next())
    return list(fake.calls), models.CodingRound.objects.get(encounter=enc).state


def coded_anes(ws, user, case) -> tuple:
    """coded_dx() for a round of an anesthesia practice made with ICD-10 on (ruling R1; the build's S2): the shipped job
    path answered by RELEASE_ANES_READER - each line with its block - and RELEASE_3_DX_CHECKER. The (role, Request) pairs
    the coder was sent, in order, and the round's final state."""
    enc = f.encounter(ws, user, service_date='2026-11-02', insurance='medicare', title='Request identity case')
    made = CASES[case]
    revision = f.paste(enc, user, text=made['paste']) if 'paste' in made else f.upload(enc, user, **made)
    jobs.start_round(enc, revision, models.CodingRound.UPLOAD, user)
    fake = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(RELEASE_ANES_READER)),
                       checker=f.succeeded(r.dx_checker_message(RELEASE_3_DX_CHECKER)))
    with mock.patch.object(fable_client, 'coder', return_value=fake):
        jobs.run_job(jobs.claim_next())
    return list(fake.calls), models.CodingRound.objects.get(encounter=enc).state


class TheCoderIsSentRelease3sDiagnosisRequestsTests(TestCase):
    """Release 3, lane C: F1 (out of scope, flags on: release 1's requests) and F2 (ICD10=on and ICD10=checker, pinned).
    A failure here is the alarm working - a pin moves only through the coding-path gate, re-measured on purpose. Release
    4.1 (REPAIR-1, ID-3): a STATE_DIR of its own, so the ICD10=checker pins are measured without an archive wherever
    they run, and with the fixture archive installed (installed_archive) by the tables pinned for it."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._originals, cls._state = tempfile.TemporaryDirectory(), tempfile.TemporaryDirectory()
        cls._override = override_settings(ORIGINALS_DIR=Path(cls._originals.name), STATE_DIR=Path(cls._state.name))
        cls._override.enable()
        forget_archives()

    @classmethod
    def tearDownClass(cls):
        cls._override.disable()
        cls._originals.cleanup()
        cls._state.cleanup()
        forget_archives()
        super().tearDownClass()

    def test_the_out_of_scope_workspaces_are_sent_release_1_s_requests(self):
        # F1 (D-F-55): both features on, a neurosurgery, an orthopedic, a vein and a bariatrics practice (D558), an eye
        # practice (D1120) and an anesthesia practice (D960) - release 1's requests, byte for byte
        with override_settings(ICD10='checker', AUTO_ANSWER='auto', FEATURE_SPECIALTIES=('gastroenterology',)):
            for slug in (f.NEUROSURGERY, f.ORTHOPEDICS, f.VEIN, f.BARIATRICS, f.EYES, f.ANESTHESIA):
                ws = f.workspace(f'Out of scope: {slug}', slug=slug)
                user = f.member(ws)
                for case in CASES:
                    with self.subTest(slug=slug, case=case):
                        sent, final = requests_sent(ws, user, case)
                        self.assertEqual(final, models.CodingRound.DONE)
                        self.assertEqual(sent, RELEASE_1_REQUESTS[case])
                self.assertFalse(models.CodingRound.objects.filter(encounter__workspace=ws, context__has_key='icd10')
                                 .exists())
                # ruling R1 (the owner's D960): outside the scope ICD-10 is off, so an anesthesia practice's round is
                # never marked
                self.assertFalse(models.CodingRound.objects.filter(encounter__workspace=ws,
                                                                  context__has_key=jobs.ANESTHESIA_KEY).exists())

    def dx_requests(self, settings_):
        ws = f.workspace('Requests with ICD-10', slug=f.GI)
        user = f.member(ws)
        out = {}
        with override_settings(**settings_):
            for case in CASES:
                calls, final = coded_dx(ws, user, case)
                self.assertEqual(final, models.CodingRound.DONE, case)
                self.assertEqual([role for role, _ in calls], ['reader', 'checker'], case)
                out[case] = calls
        return out

    def assert_pinned(self, measured, pinned):
        for case, calls in measured.items():
            with self.subTest(case=case):
                sent = tuple((role, request.sha256, hashlib.sha256(fable_client.canonical(request.params)).hexdigest(),
                              request.attempts) for role, request in calls)
                self.assertEqual(sent, pinned.get(case))  # an empty table shows the measured value here

    def assert_wire_pinned(self, measured, pinned):
        for case, calls in measured.items():
            with self.subTest(case=case):
                sent = []
                for role, request in calls:
                    wire, status, counted = on_the_wire(request)
                    self.assertEqual((status, counted), (400, None))
                    self.assertEqual([(where, beta, version) for where, _, beta, version, _ in wire],
                                     [COUNT_ON_THE_WIRE, SEND_ON_THE_WIRE])
                    sent.append((role, wire[0][1], wire[1][1]))
                self.assertEqual(tuple(sent), pinned.get(case))

    def test_each_request_with_icd10_on_is_pinned(self):
        self.assert_pinned(self.dx_requests(R3_ON), R3_ICD10_ON_REQUESTS)

    def test_each_request_with_icd10_on_goes_on_the_wire_as_pinned(self):
        self.assert_wire_pinned(self.dx_requests(R3_ON), R3_ICD10_ON_WIRE)

    def anes_requests(self, settings_):
        """The requests an anesthesia practice's rounds are sent under ``settings_`` (coded_anes), each round marked
        'anesthesia@1' and each send the anesthesia text of its role."""
        ws = f.workspace('Requests of an anesthesia practice', slug=f.ANESTHESIA)
        user = f.member(ws)
        measured = {}
        with override_settings(**settings_):
            for case in CASES:
                calls, final = coded_anes(ws, user, case)
                self.assertEqual(final, models.CodingRound.DONE, case)
                self.assertEqual([(role, request.params['system']) for role, request in calls],
                                 [('reader', prompts.READER_SYSTEM_ANES), ('checker', prompts.CHECKER_SYSTEM_ANES)], case)
                measured[case] = calls
        rounds = models.CodingRound.objects.filter(encounter__workspace=ws)
        self.assertEqual([jobs.round_anesthesia(round_) for round_ in rounds], ['anesthesia@1'] * len(CASES))
        return measured

    def test_an_anesthesia_practices_round_with_icd10_on_is_sent_the_anesthesia_texts_as_pinned(self):
        # ruling R1 (the owner's D960), the anesthesia build's S2: a round of an anesthesia practice made with ICD-10 on
        # is marked 'anesthesia@1' and sent the anesthesia texts in place of the DX pair - its own pins, measured apart;
        # S1's test, which held it to the DX pins above, is replaced on purpose, and no other table moves for it
        measured = self.anes_requests(ANES_ON)
        self.assert_pinned(measured, ANESTHESIA_ON_REQUESTS)
        for case, calls in measured.items():  # and none of them is a DX round's request
            with self.subTest(case=case):
                self.assertFalse({request.sha256 for _role, request in calls}
                                 & {pin[1] for pin in R3_ICD10_ON_REQUESTS.get(case, ())})

    def test_an_anesthesia_practices_round_with_icd10_checker_is_sent_the_anesthesia_texts_as_pinned(self):
        install_pinned_release()
        self.assert_pinned(self.anes_requests(ANES_CHECKER), ANESTHESIA_CHECKER_REQUESTS)

    def test_each_request_with_icd10_checker_is_pinned(self):
        install_pinned_release()
        measured = self.dx_requests(R3_CHECKER)
        self.assert_pinned(measured, R3_ICD10_CHECKER_REQUESTS)
        # the reader's request is the same in both modes: the facts reach only the checker (D-F-4)
        on = self.dx_requests(R3_ON)
        self.assertEqual([calls[0][1].sha256 for calls in measured.values()],
                         [calls[0][1].sha256 for calls in on.values()])
        self.assertNotEqual([calls[1][1].sha256 for calls in measured.values()],
                            [calls[1][1].sha256 for calls in on.values()])

    def test_each_request_with_icd10_checker_goes_on_the_wire_as_pinned(self):
        install_pinned_release()
        self.assert_wire_pinned(self.dx_requests(R3_CHECKER), R3_ICD10_CHECKER_WIRE)

    def test_the_checker_pins_never_move_with_another_test_module_s_fixture(self):
        # refutation round 1, C-r1-falsegreen-4: a test-only edit to tests/test_r3_dx_lists.py's synthetic codes - one
        # more valid code under the K21.0 category, which changes the checker's facts rendered from it ("Valid codes
        # under it") - moves no pin: these pins install their own copy (R3_SYNTHETIC_RELEASE), and the sibling's own
        # installer does see the edit (the control), so the edit reached what a shared fixture would have rendered
        from tests import test_r3_dx_lists
        edited = test_r3_dx_lists.SYNTHETIC_CODES + (('K21.01', True),)
        with mock.patch.object(test_r3_dx_lists, 'SYNTHETIC_CODES', edited):
            with self.assertRaises(_Undone), transaction.atomic():  # the control, in a savepoint undone at once
                test_r3_dx_lists.install_synthetic_release()
                self.assertIn('K21.01', models.DiagnosisCode.objects.values_list('code', flat=True))
                raise _Undone()
            self.assertFalse(models.DiagnosisRelease.objects.exists())
            install_pinned_release()
            self.assert_pinned(self.dx_requests(R3_CHECKER), R3_ICD10_CHECKER_REQUESTS)

    def test_each_request_with_icd10_checker_and_the_archive_installed_is_pinned(self):
        # REPAIR-1 (ID-3): the checker request a live round sends - the official block with every listed code's Tabular
        # notes - pinned; the reader's request is the one sent with no archive (the block reaches only the checker)
        install_pinned_release()
        with installed_archive():
            measured = self.dx_requests(R3_CHECKER)
        self.assert_pinned(measured, R3_ICD10_CHECKER_TABLES_REQUESTS)
        for case, calls in measured.items():
            with self.subTest(case=case):
                self.assertEqual(calls[0][1].sha256, R3_ICD10_CHECKER_REQUESTS[case][0][1])
                self.assertNotEqual(calls[1][1].sha256, R3_ICD10_CHECKER_REQUESTS[case][1][1])
                text = calls[1][1].params['messages'][0]['content'][1]['text']
                for line in ('D1 Z12.11, the Tabular List on its code:', 'D2 K63.5, the Tabular List on its code:',
                             'D3 K21.0, the Tabular List on its code:'):
                    self.assertEqual(text.count(line), 1, line)

    def test_each_request_with_icd10_checker_and_the_archive_installed_goes_on_the_wire_as_pinned(self):
        install_pinned_release()
        with installed_archive():
            measured = self.dx_requests(R3_CHECKER)
        self.assert_wire_pinned(measured, R3_ICD10_CHECKER_TABLES_WIRE)

    def test_with_icd10_checker_and_no_release_installed_each_request_is_icd10_on_s(self):
        # decisions-2 C-Q8: no ICD-10-CM release installed - the checker is told no facts at all, so every request of a
        # round coded with ICD10=checker is the one a round coded with ICD10=on is sent (pinned above), reader and
        # checker alike, three ways; the lists' staleness warning tells the operator
        self.assertFalse(models.DiagnosisRelease.objects.exists())
        measured, on = self.dx_requests(R3_CHECKER), self.dx_requests(R3_ON)

        def identities(calls):
            return [(role, request.sha256, hashlib.sha256(fable_client.canonical(request.params)).hexdigest(),
                     request.attempts) for role, request in calls]
        self.assertEqual({case: identities(calls) for case, calls in measured.items()},
                         {case: identities(calls) for case, calls in on.items()})


# --- release 3, lane A: a round made after a member corrected the date of service (R3-14, D-F-31; ruling D-X-65;
# refutation round 1, A-r1-idempotent-1) ----------------------------------------------------------------------------------
# With ICD-10 on, a round started after a correction carries it in its context (studio.jobs.context_snapshot's
# service_date_corrected), and both of its requests tell the coder in D-X-65's own sentence, after the upload sentence:
# "The practice corrected the date of service after upload (not part of the document): <date>." A round with no
# correction is sent the requests pinned above (F2), byte for byte. Pinned three ways and on the wire, as F2 is, over a
# pasted text and a PDF; measured twice, in two fresh processes on two test databases (r3a2 and r3a3, lane A's repair
# round 1), equal value for value. A failure here is the alarm working: these move only through the coding-path gate.
# Re-measured 2026-11-29 with decisions-23's DX texts (lane DX fix): all 8 values moved; twice, equal value for value.
# Re-measured again 2026-11-29 with the repaired DX texts (lane DX repair): all 8 moved; twice (r3dxrep, r3dxrepb),
# equal value for value. Re-measured 2026-11-29 with D-X-127's DX texts (lane DX principle fix): all 8 moved; twice
# (r3dxpr, r3dxprb), equal value for value.
# Re-measured 2026-11-29 with the focused pass's repair (lane DX principle repair, gi-0, the procedure clause yields to
# IV.A's precedence; other-0, the facts say whether what was treated is still under care while it heals or recovers;
# other-1, the integral-sign rule yields where the classification or the Guidelines direct it): all 8 moved each time;
# twice (r3dxpr2, r3dxpr2b), equal value for value.
# Re-measured 2026-12-01 with release 3.2's instruction fixes (D-R32-T3: fix 2 - the ask sentence in both DX texts, and
# the reader's documentation problems in the checker's user text; fix 3 - the claim sentences, a paragraph of their own
# in both; fix 4 - the diagnosis sentences in place of the reader's specificity sentence and after the checker's
# agreement sentence, and D-X-123's merged clause out of both): all 8 moved, re-measured after each fix; twice (r32ime,
# r32imf the last), equal value for value.
# Re-measured again 2026-12-01 (D-R32-T3 (d), as amended: the checker's agreement sentence loses its specificity
# clause): the checker's 4 moved, the reader's 4 kept; twice (r32j1a, r32j1b), equal value for value.
# Re-measured again 2026-12-01 (D-R32-T3 (d) as amended again and (e): the checker's "more specific" reason and the
# link rule out): all 8 moved, the reader's 4 and the checker's 4; twice (r32j2a, r32j2b), equal value for value.
# Re-measured again 2026-12-01 (D-R32-T3 (a) as amended a third time, D504: fix 2's two cut clauses back): all 8
# moved, the reader's 4 and the checker's 4; twice (r32ma, r32mb), equal value for value.
# Re-measured again 2026-12-01 (D-R32-T3 (a) as amended a fourth time, the round-3 repair: two parts of
# fix 2's sentence out): all 8 moved, the reader's 4 and the checker's 4; twice (r32qa, r32qb), equal
# value for value.
# Re-measured again 2026-12-01 (D-R32-T3 as amended a fourth time, and D-X-127: the payer clause out):
# all 8 moved, the reader's 4 and the checker's 4; twice (r32qd, r32qe), equal value for value.
# Re-measured again 2026-12-01 (D-R32-T3 as amended a fifth time, the lead's D507: the link sentence): all 8 moved,
# the reader's 4 and the checker's 4; twice (r32lka, r32lkb), equal value for value.
# Re-measured again 2026-12-01 (D-R32-T3 as amended a sixth time, the lead's D510: " between two conditions" out of
# the link sentence): all 8 moved, the reader's 4 and the checker's 4; twice (r32fr1ma, r32fr1mb), equal value for
# value.
# Re-measured again 2026-12-02 (D-R32-T3 as amended a seventh time, the lead's D511: "; otherwise ask" out of the
# link sentence): all 8 moved, the reader's 4 and the checker's 4; twice (r32gl1a, r32gl1b), equal value for
# value.
# Re-measured again 2026-12-02 (D-R32-T3 as amended a seventh time, the lead's D511: READER_SYSTEM_DX's
# needs_answer meaning ends at "nothing to add"): the reader's 4 moved, the checker's 4
# kept; twice (r32gm1a, r32gm1b), equal value for value.
R3_CORRECTED_DATE = '2026-10-30'
R3_CORRECTED_CASES = ('paste', 'pdf')
R3_CORRECTED_DATE_SENTENCE = ('The practice corrected the date of service after upload (not part of the document): '
                              f'{R3_CORRECTED_DATE}.')
R3_CORRECTED_DATE_REQUESTS = {
    'paste': (
        ('reader', '218820f493bdc5bbf0c990fc3903d2c0d9b01bf523875ee9f739c31744b1cd79',
         '218820f493bdc5bbf0c990fc3903d2c0d9b01bf523875ee9f739c31744b1cd79', 2),
        ('checker', '03b83b0141e09f3aa1e451b2172b749a5f9e7b519b275a720822731963fcb23e',
         '03b83b0141e09f3aa1e451b2172b749a5f9e7b519b275a720822731963fcb23e', 2),
    ),
    'pdf': (
        ('reader', 'd78c81e7417653d4fc691f9cd37dc9b72bee46b451f76393103d8692cb1a87d1',
         'd3f3bfea10d66b35ae7b9e23185ea782c5948a3e2a9b21e6a31a97e2b4df549f', 2),
        ('checker', '802f74d8a389a83cdaafb9b618d75c71206ee4ceaa3f3456c5f1b244af7521eb',
         '998db9a5173ba8919e2aee6bb9e6349befb4bad60aa655d35829a585bbbc3921', 2),
    ),
}
R3_CORRECTED_DATE_WIRE = {
    'paste': (
        ('reader', 'b824ae020de1fed86e71526675e9457e73d727fb7d801cf9b86d6818e94a9ede',
         '3b8a99c6f233559c4178cfb5e8edb05620c2bbd2ce70ffc8e04ac932a99681a1'),
        ('checker', 'f27ce3e0dd8445dbec5859ffa9300d1936184e5785dc79ab5959b63241ba4cd1',
         'c2d873a8109d85543f80f2ff0fd5cab954065875062bfe7236455ef2516b79ee'),
    ),
    'pdf': (
        ('reader', '33024c17a3e49ac663db7c9ee9e358b0c700c98ee1d315ca6bc45309676185ec',
         '219a5c70700c4a961914c279c1896045851af8358868ebca5b5f6b5cdb621546'),
        ('checker', '20ccd695de345ed0c8ca897543267fceef8072855f710ff021db38882a729107',
         'a048c27acc0973d92d1d798b2abba3213c96c8d724bc6c7365eef6176c42b352'),
    ),
}


def coded_with_corrected_date(ws, user, case) -> tuple:
    """coded_dx() for a round made after a member corrected the date of service to R3_CORRECTED_DATE (the answers
    endpoint's user_values.service_date_corrected, beside the date entered at upload): the (role, Request) pairs the coder
    was sent, in order, the round's final state and its context."""
    enc = f.encounter(ws, user, service_date='2026-11-02', insurance='medicare', title='Request identity case')
    models.Encounter.objects.filter(pk=enc.pk).update(user_values={
        'service_date': '2026-11-02', 'insurance': 'medicare', 'service_date_corrected': R3_CORRECTED_DATE})
    enc.refresh_from_db()
    made = CASES[case]
    revision = f.paste(enc, user, text=made['paste']) if 'paste' in made else f.upload(enc, user, **made)
    jobs.start_round(enc, revision, models.CodingRound.UPLOAD, user)
    fake = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(RELEASE_3_DX_READER)),
                       checker=f.succeeded(r.dx_checker_message(RELEASE_3_DX_CHECKER)))
    with mock.patch.object(fable_client, 'coder', return_value=fake):
        jobs.run_job(jobs.claim_next())
    round_ = models.CodingRound.objects.get(encounter=enc)
    return list(fake.calls), round_.state, round_.context


class TheCoderIsToldTheCorrectedDateTests(TestCase):
    """Release 3, lane A (D-X-65): the requests of a round coded with ICD-10 on after a correction of the date of
    service, pinned; each is F2's request with the correction's sentence added, and nothing else moves."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._originals = tempfile.TemporaryDirectory()
        cls._override = override_settings(ORIGINALS_DIR=Path(cls._originals.name))
        cls._override.enable()

    @classmethod
    def tearDownClass(cls):
        cls._override.disable()
        cls._originals.cleanup()
        super().tearDownClass()

    def corrected(self):
        ws = f.workspace('Requests with a corrected date', slug=f.GI)
        user = f.member(ws)
        out = {}
        with override_settings(**R3_ON):
            for case in R3_CORRECTED_CASES:
                calls, final, context = coded_with_corrected_date(ws, user, case)
                self.assertEqual(final, models.CodingRound.DONE, case)
                self.assertEqual(context.get('service_date_corrected'), R3_CORRECTED_DATE, case)
                self.assertEqual([role for role, _ in calls], ['reader', 'checker'], case)
                out[case] = calls
        return out

    def test_each_request_tells_the_coder_the_corrected_date_and_is_pinned(self):
        measured = self.corrected()
        for case, calls in measured.items():
            with self.subTest(case=case):
                sent = tuple((role, request.sha256,
                              hashlib.sha256(fable_client.canonical(request.params)).hexdigest(), request.attempts)
                             for role, request in calls)
                self.assertEqual(sent, R3_CORRECTED_DATE_REQUESTS.get(case))  # an empty table shows the value here
                for (role, request), uncorrected in zip(calls, R3_ICD10_ON_REQUESTS[case]):
                    self.assertIn(R3_CORRECTED_DATE_SENTENCE, json.dumps(request.params), role)
                    self.assertNotEqual(request.sha256, uncorrected[1], role)  # F2's round has no correction

    def test_each_request_goes_on_the_wire_as_pinned(self):
        for case, calls in self.corrected().items():
            with self.subTest(case=case):
                sent = []
                for role, request in calls:
                    wire, status, counted = on_the_wire(request)
                    self.assertEqual((status, counted), (400, None))
                    self.assertEqual([(where, beta, version) for where, _, beta, version, _ in wire],
                                     [COUNT_ON_THE_WIRE, SEND_ON_THE_WIRE])
                    sent.append((role, wire[0][1], wire[1][1]))
                self.assertEqual(tuple(sent), R3_CORRECTED_DATE_WIRE.get(case))


# --- release 3, lane A, phase A2: the document search's two requests, and the coder's requests carrying a found block
# (FEATURES-SPEC R3-10, R3-12, F2; D-X-41, D-X-42, D-X-65, D-X-66, D-X-67) ------------------------------------------------
# With AUTO_ANSWER on in a practice inside FEATURE_SPECIALTIES, round 1 of a document is read by the reader and the
# checker - sent release 2's requests (ICD-10 off) or F2's (ICD-10 on), byte for byte, since no found answer is in force
# yet - and then searched: the finder is sent the askable questions with their lines and the practice context, and
# the answer checker the proposals with their passages (studio.fable.answers). Every question found and accepted, the
# automatic round 2 (AUTO_ANSWER=auto) is coded with the found block in its context: its reader's and checker's
# requests carry it after the practice's answers (prompts.practice_context: each passage as the document's own words,
# apart from the coding review's reading). Pinned three ways and on the wire, as F2 is, over a pasted text (a passage
# with no page, D-X-66) and a PDF, with ICD-10 off and - with a corrected date of service, which every one of these
# requests then carries in D-X-65's sentence - with ICD-10 on. Measured twice, in two fresh processes on two test
# databases (lane A phase A2, r3a2 and r3a2b), equal value for value. A failure here is the alarm working: these move
# only through the coding-path gate. Re-measured 2026-11-29 with decisions-23's DX texts (lane DX fix), twice, equal
# value for value: with ICD-10 off nothing moved (R3_SEARCH_*); with ICD-10 on round 2's reader and checker moved (8
# of R3_SEARCH_CORRECTED_*'s 16 values) and the finder's and the answer checker's requests did not (they carry no DX
# text and no release block). Re-measured again 2026-11-29 with the repaired DX texts (lane DX repair; r3dxrep and
# r3dxrepb), equal value for value: the same 8 moved, and nothing else. Re-measured 2026-11-29 with D-X-127's DX
# texts (lane DX principle fix; r3dxpr and r3dxprb), equal value for value: the same 8 moved, and nothing else.
# Re-measured 2026-11-29 with the focused pass's repair (lane DX principle repair, gi-0, the procedure clause yields to
# IV.A's precedence; other-0, the facts say whether what was treated is still under care while it heals or recovers;
# other-1, the integral-sign rule yields where the classification or the Guidelines direct it; r3dxpr2 and r3dxpr2b),
# each time equal value for value: the same 8 moved, and nothing else.
# Re-measured 2026-12-01 with release 3.2's instruction fixes (D-R32-T3: fix 2 - the ask sentence in both DX texts, and
# the reader's documentation problems in the checker's user text; fix 3 - the claim sentences, a paragraph of their own
# in both; fix 4 - the diagnosis sentences in place of the reader's specificity sentence and after the checker's
# agreement sentence, and D-X-123's merged clause out of both; r32ime and r32imf the last), re-measured after each fix,
# equal value for value: the same 8 moved, and nothing else - the finder's and the answer checker's requests, and every
# request with ICD-10 off, kept.
# Re-measured again 2026-12-01 (D-R32-T3 (d), as amended: the checker's agreement sentence loses its specificity
# clause; r32j1a and r32j1b, equal value for value): round 2's checker 4 moved and nothing else - round 2's reader,
# the finder's and the answer checker's requests, and every request with ICD-10 off, kept.
# Re-measured again 2026-12-01 (D-R32-T3 (d) as amended again and (e); r32j2a and r32j2b, equal value for value):
# round 2's reader 4 and checker 4 moved and nothing else - the finder's and the answer checker's requests, and
# every request with ICD-10 off, kept.
# Re-measured again 2026-12-01 (D-R32-T3 (a) as amended a third time, D504; r32ma and r32mb, equal value for
# value): round 2's reader 4 and checker 4 moved and nothing else - the finder's and the answer checker's requests,
# and every request with ICD-10 off, kept.
# Re-measured again 2026-12-01 (D-R32-T3 (a) as amended a fourth time, the round-3 repair; r32qa and
# r32qb, equal value for value): round 2's reader 4 and checker 4 moved and nothing else - the finder's
# and the answer checker's requests, and every request with ICD-10 off, kept.
# Re-measured again 2026-12-01 (D-R32-T3 as amended a fourth time, and D-X-127: the payer clause out;
# r32qd and r32qe, equal value for value): round 2's reader 4 and checker 4 moved and nothing else - the
# finder's and the answer checker's requests, and every request with ICD-10 off, kept.
# Re-measured again 2026-12-01 (D-R32-T3 as amended a fifth time, the lead's D507: the link sentence; r32lka and
# r32lkb, equal value for value): round 2's reader 4 and checker 4 moved and nothing else - the finder's and the
# answer checker's requests, and every request with ICD-10 off, kept.
# Re-measured again 2026-12-01 (D-R32-T3 as amended a sixth time, the lead's D510: " between two conditions" out of
# the link sentence; r32fr1ma and r32fr1mb, equal value for value): round 2's reader 4 and checker 4 moved and
# nothing else - the finder's and the answer checker's requests, and every request with ICD-10 off, kept.
# Re-measured again 2026-12-02 (D-R32-T3 as amended a seventh time, the lead's D511: "; otherwise ask" out of the
# link sentence; r32gl1a and r32gl1b, equal value for value): round 2's reader 4 and checker 4 moved and
# nothing else - the finder's and the answer checker's requests, and every request with ICD-10 off, kept.
# Re-measured again 2026-12-02 (D-R32-T3 as amended a seventh time, the lead's D511: READER_SYSTEM_DX's
# needs_answer meaning ends at "nothing to add"; r32gm1a and r32gm1b, equal value for value):
# round 2's reader 4 moved and nothing else - its checker's, the finder's and the answer checker's
# requests, and every request with ICD-10 off, kept.
R3_SEARCH = {'ICD10': 'off', 'AUTO_ANSWER': 'auto', 'FEATURE_SPECIALTIES': ('gastroenterology',)}
R3_SEARCH_CORRECTED = {'ICD10': 'on', 'AUTO_ANSWER': 'auto', 'FEATURE_SPECIALTIES': ('gastroenterology',)}
R3_SEARCH_CASES = ('paste', 'pdf')
R3_SEARCH_ROLES = ['reader', 'checker', 'answer_finder', 'answer_checker', 'reader', 'checker']
R3_FOUND_PASSAGE = 'removed by cold snare'  # in PASTED, and cited on page 1 of the PDF
R3_FOUND_READINGS = ('Yes: a biopsy was taken from a separate site.', 'Yes: the document answers it.')
# case -> the four requests the search adds: round 1's finder and answer checker, round 2's reader and checker - each
# (role, request.sha256, sha256 of the exact parameters, attempts); and their wire: (role, the count's body sha256, the
# send's body sha256)
R3_SEARCH_REQUESTS = {
    'paste': (
        ('answer_finder', '8f7e7175b93dbcc011404453b0d664ba907d33edd63d267463e025d29a91a2b3',
         '8f7e7175b93dbcc011404453b0d664ba907d33edd63d267463e025d29a91a2b3', 2),
        ('answer_checker', '84ac9c9df39dcf9949f5cb07b61afeaaa46d8ac2460f0477e7ae1890be6eefa1',
         '84ac9c9df39dcf9949f5cb07b61afeaaa46d8ac2460f0477e7ae1890be6eefa1', 2),
        ('reader', '7360eec2bc7765a7df4793d59fae9726710e2bfdeb2f0857afb4e94a74690d7b',
         '7360eec2bc7765a7df4793d59fae9726710e2bfdeb2f0857afb4e94a74690d7b', 2),
        ('checker', 'f333c87107dd3509839dda4e0b336e8783eb1523c9a9a4712453e1c1fe1c9807',
         'f333c87107dd3509839dda4e0b336e8783eb1523c9a9a4712453e1c1fe1c9807', 2),
    ),
    'pdf': (
        ('answer_finder', 'd45a01d7c893d357c39f9fdf2d736603dccc6f19ca1fe50297ae87de238cea28',
         '41c78844cbf296d208b5f76e54523c97507380f77de69274683d9358978ea730', 2),
        ('answer_checker', '75ffb04f71f1f50ee8749c5dbb1b72799b78db566e72d5dc5240d479a4c76723',
         '02c671da5f876d49c8cd8af23fc6c85174b0e4808abd6df3f07b349d173f4ff9', 2),
        ('reader', '4521ee9ea32d3b6862242aab0dc74cf07fbef77d28755b2c208b30a0a7632f3e',
         '698e07a39467597d46c19ae7356d18ccf894095a9f3bec03ba5fb0e039659707', 2),
        ('checker', '94624725549ec206a5fd1f665287109f487766f735ab1ea3e2225ae059d67616',
         'f51265736fde1328602ad2a650da1b171b2c801ace0e28b4ce6b41d072ba8d19', 2),
    ),
}
R3_SEARCH_WIRE = {
    'paste': (
        ('answer_finder', '661e1af42615c9745b1f2bac75ccd740ac274d4f5dcd05e4756e5fdb45d04074',
         '01fd0cfd44a4d11c4fedf66b433b25357df002951cf10837d12260530ca8e127'),
        ('answer_checker', '1b99d282a27592b42422c5ea2f0788928ca892ebc86fabe23d13461b4d779745',
         'ad0b320f88a036140176203dc1523dc86aa0ad28fed416c1904c7ac3d1cc0620'),
        ('reader', '5c5093bd7dc31bd1c4173fe3ef0b0096e19f376dc345502d7232de4952d7e14e',
         'e51127a47224776a500de2c0e97da5363f24751893ee16cd0de1f67bb5d3c3de'),
        ('checker', '972a164354bb8a85e1353038ee40afc1510b9feb17c092770bef06224f6fd258',
         '7fcf3eaa3170df51df535fbdbd016905e0472564e607829e4f3eda2e2f287f6c'),
    ),
    'pdf': (
        ('answer_finder', '6362da983a245975a6e489c2cde15c9a3e3c8dede47e728fbb65bebe85d5e7e3',
         '35d5fa70ea905bde6d4849b95b7d6a4b420ea31ac34870cf0bfad1e8c57bc594'),
        ('answer_checker', '723a687b741d42c7ea4a99a9d5f165a6300ff82420358b65f96a23e262c12485',
         '6211a109905d3df73218b49e8ce8352d5b37866cda9f794bb93da3178d228022'),
        ('reader', 'dd68eff781af8f79f5039dc01ca536ae94723d985b4c28683601a15b73ea6ca9',
         'b956d2ca1e3002e0c10996f2e77fd9b49b90a80bed9692e116dfdf8882bd82e9'),
        ('checker', '7001b10b8664e3b78e6d34e100f0e1c6b762a3b214e822031f555000ae15ff68',
         '5ed6b4232108e1dd32dd8415518d888d50fef9f3bbcaf689514e21a672fe0a8a'),
    ),
}
R3_SEARCH_CORRECTED_REQUESTS = {
    'paste': (
        ('answer_finder', 'c781446298a84f392e24cba8114c480c0f33a74eeba788fb54e54628f32678ae',
         'c781446298a84f392e24cba8114c480c0f33a74eeba788fb54e54628f32678ae', 2),
        ('answer_checker', 'bfb3c6dc2dfc730c447df63ea72c262a05c1513b7efa59c461735d440fb92e75',
         'bfb3c6dc2dfc730c447df63ea72c262a05c1513b7efa59c461735d440fb92e75', 2),
        ('reader', '5f9c624027f4eb7ce0dbb71f4b6453d93cab4c755208fe3aefa0d7e76a2e0eda',
         '5f9c624027f4eb7ce0dbb71f4b6453d93cab4c755208fe3aefa0d7e76a2e0eda', 2),
        ('checker', 'd7fd8e73e5c3a70af519904f5a7e95031d357eb99e1db40573605beeb6c50211',
         'd7fd8e73e5c3a70af519904f5a7e95031d357eb99e1db40573605beeb6c50211', 2),
    ),
    'pdf': (
        ('answer_finder', 'ca2b8119ebf64622c7df22e5371b4817dce61deb083ec99b31195a803ffe6da7',
         'b831a370981aa475485f081191f4c5914d54ec299bb3492c11c24492b47ba651', 2),
        ('answer_checker', 'd7f3fa265345cb10315df712788928f2980d120a824462a3df64b94c40d85de8',
         '6bec81a4c3f680c02e0e0f8686d77ab389af9917ad15425dd649ef6281a47ffd', 2),
        ('reader', '3154e0a39cea10da7881ce6063c1574660ad2938da1d8a1a09222fc20ec1a379',
         'd7d27678a03e0da08009b2fa9972cffd65c9a08aef3109a725d4200c9fc6f2b1', 2),
        ('checker', 'a08b5420700b59ca2ac00a9be6832d2f2792e817f8a17e2e4381af46ad497907',
         '2092a6af917ee85578d10a9d3c809edaa70f82a694ff8ba0c8ae09dedabe8737', 2),
    ),
}
R3_SEARCH_CORRECTED_WIRE = {
    'paste': (
        ('answer_finder', 'e736fba76343e985c44dc0212df6e7edab44b8a16a60538ee818890360836e42',
         '905c15ebd5d75ca10f66d7fc847d75a1850043127327cc96879e2c8b03313f75'),
        ('answer_checker', '872aac8920a862e6dd2986748bd30dde56ef600a541e77b895794934c7fcb8db',
         'd223b00a558d9317bf7a1845416ee1c7d598a33c57ad254a7df67691b5232bbc'),
        ('reader', '87315a287f58adb625984fdec3170f569bac1646b75f8693b92d10a30645ea02',
         '4152d0e2748a59fe6ef26d465bd3f2761768125f413a3ab123df766f75c43baf'),
        ('checker', 'ffc7fa7af3d9bea5576f6a5a0da0e5ee7440cae3e03ea689925f55641fe23355',
         'fc8302ed85c746905882598cf2a6d406ca81b56d7bbf0013f82379741aded1c0'),
    ),
    'pdf': (
        ('answer_finder', 'a85e9531e154e6195a0a176ef2723e98b2b6ab0e81038e6d74393692745eddf1',
         '813132f3d36c19775348050e5c48dd22ff9024e1c55face253fe1450a1693d04'),
        ('answer_checker', 'de7480a43b13e5bd0acc7f70e206744d6f506e6e24fdd9e600b678ed4d004271',
         '65432d6243c1f5895c7af529e9deaa0c5db8a8e96d525b563830f6faefd88157'),
        ('reader', '38364ca92294166ae352e451a407b45031244e86767fb8ed4136dbe8f82892f7',
         'f6069a31fb95a26b443897f78c09f1b4b6e1a662de4b2032eeba524630b5209c'),
        ('checker', 'ffc7bf754c75c6963886e36839bc18c8891bf10b422f5053b7d73ffa958a78c5',
         'c24e60466b380361d494194c02a8327890a8b3a98f0688735bcc94ba7b033a70'),
    ),
}


def r3_found_cite(case) -> dict:
    """The API's citation of R3_FOUND_PASSAGE in ``case``'s document: character indices into the pasted text, or page 1
    of the PDF, titled as the document block is."""
    if case == 'paste':
        return f.char_cite(R3_FOUND_PASSAGE, PASTED.index(R3_FOUND_PASSAGE))
    return {**f.page_cite(R3_FOUND_PASSAGE, 1), 'document_title': CASES[case]['filename']}


def searched_requests(ws, user, case, *, corrected=False) -> tuple:
    """The shipped job path with the document search on, in practice ``ws``: round 1 of ``case``'s document (the reader,
    the checker, then the finder - every askable question answered and cited - and the answer checker, agreeing), then
    the automatic round 2 it starts (the reader and the checker). With ``corrected``, the encounter's date of service
    corrected to R3_CORRECTED_DATE beforehand, and the reader and checker answers ICD-10's. (the (role, Request) pairs
    of both rounds, in order; the rounds' states; round 2's context)."""
    enc = f.encounter(ws, user, service_date='2026-11-02', insurance='medicare', title='Request identity case')
    if corrected:
        models.Encounter.objects.filter(pk=enc.pk).update(user_values={
            'service_date': '2026-11-02', 'insurance': 'medicare', 'service_date_corrected': R3_CORRECTED_DATE})
        enc.refresh_from_db()
    made = CASES[case]
    revision = f.paste(enc, user, text=made['paste']) if 'paste' in made else f.upload(enc, user, **made)
    jobs.start_round(enc, revision, models.CodingRound.UPLOAD, user)
    if corrected:
        reader, checker = r.dx_reader_message(RELEASE_3_DX_READER), r.dx_checker_message(RELEASE_3_DX_CHECKER)
    else:
        reader, checker = r.reader_message(RELEASE_1_READER), r.checker_message(RELEASE_1_CHECKER)
    cite = r3_found_cite(case)
    # every value that reaches a request or the next round's context is written here, not left to the shared builders'
    # defaults (only the replies' prose comes from them, and no request carries it)
    found = [r.found('q1', 'answered', answer=R3_FOUND_READINGS[0], value='yes', read='page 1'),
             r.found('q2', 'answered', answer=R3_FOUND_READINGS[1], value='yes', read='page 1')]
    verdicts = [r.verdict('q1', 'agree', alone=True), r.verdict('q2', 'agree', alone=True)]
    fake = f.FakeCoder(reader=f.succeeded(reader), checker=f.succeeded(checker),
                       answer_finder=f.succeeded(r.finder_message(found, cites={'q1': [cite], 'q2': [cite]})),
                       answer_checker=f.succeeded(r.answer_checker_message(verdicts)))
    with mock.patch.object(fable_client, 'coder', return_value=fake):
        jobs.run_job(jobs.claim_next())
        jobs.run_job(jobs.claim_next())  # the automatic round
    rounds = list(models.CodingRound.objects.filter(encounter=enc).order_by('number'))
    return list(fake.calls), [round_.state for round_ in rounds], rounds[-1].context


def r3_identities(calls) -> tuple:
    return tuple((role, request.sha256, hashlib.sha256(fable_client.canonical(request.params)).hexdigest(),
                  request.attempts) for role, request in calls)


class TheDocumentSearchIsPinnedTests(TestCase):
    """Release 3, lane A, phase A2 (F2): the finder's and the answer checker's requests, and the automatic round's coder
    requests carrying the found block, pinned - with ICD-10 off, and with ICD-10 on after a corrected date - and F1: a
    practice outside FEATURE_SPECIALTIES is never searched, whatever AUTO_ANSWER says. Round 1's coder requests are the
    ones pinned above (release 2's; F2's with the correction), byte for byte: the search changes nothing they carry."""
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._originals = tempfile.TemporaryDirectory()
        cls._override = override_settings(ORIGINALS_DIR=Path(cls._originals.name))
        cls._override.enable()

    @classmethod
    def tearDownClass(cls):
        cls._override.disable()
        cls._originals.cleanup()
        super().tearDownClass()

    def measured(self, settings_, *, corrected):
        ws = f.workspace('Requests with the document search', slug=f.GI)
        user = f.member(ws)
        out = {}
        with override_settings(**settings_):
            for case in R3_SEARCH_CASES:
                calls, states, context = searched_requests(ws, user, case, corrected=corrected)
                self.assertEqual(states, [models.CodingRound.DONE, models.CodingRound.DONE], case)
                self.assertEqual([role for role, _ in calls], R3_SEARCH_ROLES, case)
                self.assertEqual([entry['reading'] for entry in context['found']], list(R3_FOUND_READINGS), case)
                out[case] = calls
        return out

    def assert_carried(self, calls, *, corrected):
        """Each request the search adds carries what it must: the finder and the answer checker the practice context
        (and the correction), round 2's coder requests the found block, each passage as the document's own words."""
        for role, request in calls[2:]:
            text = request.params['messages'][0]['content'][1]['text']
            self.assertIn('Information from the practice, entered at upload (not part of the document)', text, role)
            self.assertEqual(R3_CORRECTED_DATE_SENTENCE in text, corrected, role)
        for role, request in calls[4:]:
            text = request.params['messages'][0]['content'][1]['text']
            self.assertIn(prompts.FOUND_HEADING, text, role)
            self.assertIn(f"the document's own words: \"{R3_FOUND_PASSAGE}\"", text, role)
            self.assertIn(f'{prompts.FOUND_READING}{R3_FOUND_READINGS[0]}', text, role)

    def test_the_document_searchs_requests_are_pinned(self):
        for case, calls in self.measured(R3_SEARCH, corrected=False).items():
            with self.subTest(case=case):
                sent = r3_identities(calls)
                self.assertEqual(sent[:2], RELEASE_1_REQUESTS[case])  # no found answer in force: release 2's
                self.assertEqual(sent[2:], R3_SEARCH_REQUESTS.get(case))  # an empty table shows the value here
                self.assert_carried(calls, corrected=False)

    def test_the_document_searchs_requests_go_on_the_wire_as_pinned(self):
        for case, calls in self.measured(R3_SEARCH, corrected=False).items():
            with self.subTest(case=case):
                self.assertEqual(self.wire(calls[2:]), R3_SEARCH_WIRE.get(case))

    def test_with_a_corrected_date_each_request_is_pinned(self):
        for case, calls in self.measured(R3_SEARCH_CORRECTED, corrected=True).items():
            with self.subTest(case=case):
                sent = r3_identities(calls)
                self.assertEqual(sent[:2], R3_CORRECTED_DATE_REQUESTS[case])  # F2's with the correction, byte for byte
                self.assertEqual(sent[2:], R3_SEARCH_CORRECTED_REQUESTS.get(case))
                self.assert_carried(calls, corrected=True)

    def test_with_a_corrected_date_each_request_goes_on_the_wire_as_pinned(self):
        for case, calls in self.measured(R3_SEARCH_CORRECTED, corrected=True).items():
            with self.subTest(case=case):
                self.assertEqual(self.wire(calls[2:]), R3_SEARCH_CORRECTED_WIRE.get(case))

    def wire(self, calls) -> tuple:
        sent = []
        for role, request in calls:
            wire, status, counted = on_the_wire(request)
            self.assertEqual((status, counted), (400, None))
            self.assertEqual([(where, beta, version) for where, _, beta, version, _ in wire],
                             [COUNT_ON_THE_WIRE, SEND_ON_THE_WIRE])
            sent.append((role, wire[0][1], wire[1][1]))
        return tuple(sent)

    def test_a_practice_outside_the_features_scope_is_never_searched(self):
        # F1 (D-F-55): AUTO_ANSWER=auto, a neurosurgery, an orthopedic, a vein and a bariatrics practice (D558), an eye
        # practice (D1120) and an anesthesia practice (D960) - release 1's requests, no search
        with override_settings(ICD10='off', AUTO_ANSWER='auto', FEATURE_SPECIALTIES=('gastroenterology',)):
            for slug in (f.NEUROSURGERY, f.ORTHOPEDICS, f.VEIN, f.BARIATRICS, f.EYES, f.ANESTHESIA):
                ws = f.workspace(f'Out of scope: {slug}', slug=slug)
                user = f.member(ws)
                for case in CASES:
                    with self.subTest(slug=slug, case=case):
                        sent, final = requests_sent(ws, user, case)
                        self.assertEqual(final, models.CodingRound.DONE)
                        self.assertEqual(sent, RELEASE_1_REQUESTS[case])
                self.assertFalse(models.FoundAnswer.objects.filter(round__encounter__workspace=ws).exists())
                self.assertFalse(models.CodingRound.objects.filter(encounter__workspace=ws,
                                                                   answer_result__isnull=False).exists())
                self.assertFalse(models.AuditEvent.objects.filter(workspace=ws, event='answers.searched').exists())
                self.assertEqual(models.CodingRound.objects.filter(encounter__workspace=ws).count(), len(CASES))


# --- the lead's D-X-123 (decisions-23, after P1's stop): both reads told what the release in force added -------------------
# With ICD-10 on, both requests of a round end the practice's information with the codes the release in force for its
# date of service added against the installed release before it, each with its official title
# (studio.reference.icd10cm.release_added, from the installed lists and the round's date alone; widening D435's
# exception to this one block, the lead's ruling). F2's rounds install one release or none, so they are told nothing:
# their pins above move with decisions-23's instruction texts alone. Here a second synthetic release is installed before
# R3_SYNTHETIC_RELEASE (R3_SYNTHETIC_EARLIER, FY2026-April, which lacks K57.30: FY2027 added it), so both requests of a
# round coded on 2026-11-02 with ICD10=on and with ICD10=checker carry the block - pinned three ways and on the wire, as
# F2 is, over a pasted text and a PDF; the reader's request is the same in both modes (the facts reach only the checker,
# D-F-4). Copied here as literals, so an edit to another module's fixture never moves these pins (refutation gates[5]).
# Measured twice, in two fresh processes on two test databases (lane DX's r3dxfix and r3dxfixb), equal value for value.
# Re-measured 2026-11-29 with the repaired DX texts (lane DX repair; r3dxrep and r3dxrepb): all 16 moved, twice
# equal value for value. Re-measured 2026-11-29 with D-X-127's DX texts (lane DX principle fix; r3dxpr and r3dxprb):
# all 16 moved, twice equal value for value; each request's user text, the block with it, is the one before.
# Re-measured 2026-11-29 with the focused pass's repair (lane DX principle repair, gi-0, the procedure clause yields to
# IV.A's precedence; other-0, the facts say whether what was treated is still under care while it heals or recovers;
# other-1, the integral-sign rule yields where the classification or the Guidelines direct it; r3dxpr2 and r3dxpr2b):
# all 16 moved each time, twice equal value for value; each request's user text, the block with it, is the one before.
# Re-measured 2026-12-01 with release 3.2's instruction fixes (D-R32-T3: fix 2 - the ask sentence in both DX texts, and
# the reader's documentation problems in the checker's user text; fix 3 - the claim sentences, a paragraph of their own
# in both; fix 4 - the diagnosis sentences in place of the reader's specificity sentence and after the checker's
# agreement sentence, and D-X-123's merged clause out of both; r32ime and r32imf the last): all 16 moved, re-measured
# after each fix, twice equal value for value.
# Re-measured again 2026-12-01 (D-R32-T3 (d), as amended: the checker's agreement sentence loses its specificity
# clause): the checker's 8 moved, the reader's 8 kept; twice (r32j1a, r32j1b), equal value for value.
# Re-measured again 2026-12-01 (D-R32-T3 (d) as amended again and (e)): all 16 moved, the reader's 8 and the
# checker's 8; twice (r32j2a, r32j2b), equal value for value.
# Re-measured again 2026-12-01 (D-R32-T3 (a) as amended a third time, D504): all 16 moved, the reader's 8 and the
# checker's 8; twice (r32ma, r32mb), equal value for value.
# Re-measured again 2026-12-01 (D-R32-T3 (a) as amended a fourth time, the round-3 repair): all 16
# moved, the reader's 8 and the checker's 8; twice (r32qa, r32qb), equal value for value.
# Re-measured again 2026-12-01 (D-R32-T3 as amended a fourth time, and D-X-127: the payer clause out):
# all 16 moved, the reader's 8 and the checker's 8; twice (r32qd, r32qe), equal value for value.
# Re-measured again 2026-12-01 (D-R32-T3 as amended a fifth time, the lead's D507: the link sentence): all 16 moved,
# the reader's 8 and the checker's 8; twice (r32lka, r32lkb), equal value for value.
# Re-measured again 2026-12-01 (D-R32-T3 as amended a sixth time, the lead's D510: " between two conditions" out of
# the link sentence): all 16 moved, the reader's 8 and the checker's 8; twice (r32fr1ma, r32fr1mb), equal value for
# value.
# Re-measured again 2026-12-02 (D-R32-T3 as amended a seventh time, the lead's D511: "; otherwise ask" out of the
# link sentence): all 16 moved, the reader's 8 and the checker's 8; twice (r32gl1a, r32gl1b), equal value for
# value.
# Re-measured again 2026-12-02 (D-R32-T3 as amended a seventh time, the lead's D511: READER_SYSTEM_DX's
# needs_answer meaning ends at "nothing to add"): the reader's 8 moved, the checker's 8
# kept; twice (r32gm1a, r32gm1b), equal value for value.
# An empty table makes every one of these tests FAIL. A failure here is the alarm working: these move only through the
# coding-path gate.
R3_SYNTHETIC_EARLIER = {
    'version': 'FY2026-April', 'fiscal_year': 2026, 'effective_start': date(2026, 4, 1),
    'fiscal_year_end': date(2026, 9, 30), 'archive_url': 'https://www.cms.gov/files/zip/synthetic-lane-dx.zip',
    'archive_name': 'synthetic-lane-dx.zip', 'archive_size': 1, 'archive_sha256': '3' * 64, 'codes_member': 'codes.txt',
    'codes_sha256': '4' * 64, 'order_member': 'order.txt', 'order_sha256': '5' * 64, 'valid_count': 3,
    'header_count': 1, 'retrieved_at': datetime(2026, 11, 1, 12, 0, tzinfo=dt_timezone.utc),
    'source_note': 'Synthetic, for lane DX tests.'}
R3_SYNTHETIC_EARLIER_CODES = (('Z12.11', True), ('K63.5', True), ('K21.0', False), ('K21.00', True))
R3_RELEASE_LINE = 'K57.30 Synthetic title of K57.30'  # the one code R3_SYNTHETIC_RELEASE added, with its title
R3_RELEASE_CASES = ('paste', 'pdf')
R3_RELEASE_ON_REQUESTS = {
    'paste': (
        ('reader', '324c5f0f2f2edbd41f39929847dbf9cf727bc0f6034c6e36503b90033e6c5757',
         '324c5f0f2f2edbd41f39929847dbf9cf727bc0f6034c6e36503b90033e6c5757', 2),
        ('checker', '5006d020e8c61d2ce25e6c8be5f3c1e0607d9fb831c27baa183cc1304040c5d5',
         '5006d020e8c61d2ce25e6c8be5f3c1e0607d9fb831c27baa183cc1304040c5d5', 2),
    ),
    'pdf': (
        ('reader', '68cb611de5afcc290e1a0f24a458f6c418d6294fa1de15d01e33682624b296db',
         '3ae1f83b33932caeffdbf868125701bcecb3f49c27c922ea618e294b20e75f6b', 2),
        ('checker', '7a997bfe6d1c132ceb0890d25e560822f662389935d44052c95630a5c7ab5592',
         '6fd850865503c7f83adeeae5d7b53ace5ea1d6a7235ee0c1f92c75dc2945db22', 2),
    ),
}
R3_RELEASE_ON_WIRE = {
    'paste': (
        ('reader', '84ea5cd9579fcde86c05c131a2a911e3df8ac0a13958bb6d8244a80e1d6c20c1',
         '5d6f101b931a03ec66ff5c482e676b71fe5ae08d674cfd2301f9705789bbcdb0'),
        ('checker', 'ccaf9489f43f6f5cfdbcaf2247eacc01d8575fe941060b87a2c8ec4e6503d944',
         'b9a7553f96bb9722f011c73bbf2b0c600c609bad1fa0ab7a5adb3cdb66578976'),
    ),
    'pdf': (
        ('reader', 'c188ae74d974699cabcca57e3cb006a84a9dfa5dd82537fb2bcc7602434cd891',
         'b97017540eb9ed38c0e2e6e533b7766bee0c2dba13df370d8bc9014136df2724'),
        ('checker', '99f510efbbb9187af09c87a983a8ebe246104b8aa9567acf4ff140f69900141b',
         '688a8a12f251b5396f444f5be076a93132579aab820704cc38550639772d6708'),
    ),
}
R3_RELEASE_CHECKER_REQUESTS = {
    'paste': (
        ('reader', '324c5f0f2f2edbd41f39929847dbf9cf727bc0f6034c6e36503b90033e6c5757',
         '324c5f0f2f2edbd41f39929847dbf9cf727bc0f6034c6e36503b90033e6c5757', 2),
        ('checker', 'a2456eae2f301f161e22b1757f38a1804a90a1e8917ff5b98aa04427852ee260',
         'a2456eae2f301f161e22b1757f38a1804a90a1e8917ff5b98aa04427852ee260', 2),
    ),
    'pdf': (
        ('reader', '68cb611de5afcc290e1a0f24a458f6c418d6294fa1de15d01e33682624b296db',
         '3ae1f83b33932caeffdbf868125701bcecb3f49c27c922ea618e294b20e75f6b', 2),
        ('checker', '61c6c4e72e3a7a7f95198fa3ed29b395572752aedd58bb41716da054b55eb78c',
         '999ca205f27a672b77e7ec966d06ee1b1700b026df457ae0d897b6bd9ecfebae', 2),
    ),
}
R3_RELEASE_CHECKER_WIRE = {
    'paste': (
        ('reader', '84ea5cd9579fcde86c05c131a2a911e3df8ac0a13958bb6d8244a80e1d6c20c1',
         '5d6f101b931a03ec66ff5c482e676b71fe5ae08d674cfd2301f9705789bbcdb0'),
        ('checker', 'cae657839b7778c73ce702740326000cd158f1934cf2ad2b3e9596764ef3e53d',
         '9a53f09506e18fa6d0eeee11007fa6b4c172968d61e739cadd1244709943a024'),
    ),
    'pdf': (
        ('reader', 'c188ae74d974699cabcca57e3cb006a84a9dfa5dd82537fb2bcc7602434cd891',
         'b97017540eb9ed38c0e2e6e533b7766bee0c2dba13df370d8bc9014136df2724'),
        ('checker', '00eecaafa98fc317407534942850e5aec8b5b9f7ad006317a977cb548622eaf2',
         '6e0eaf020b095ccaef9d79f5e92974d9269affb8956182b85618395d33094913'),
    ),
}


def install_pinned_releases_with_a_delta():
    """R3_SYNTHETIC_EARLIER and its codes, then R3_SYNTHETIC_RELEASE (install_pinned_release): FY2026-April, then
    FY2027, which added K57.30 to it."""
    earlier = models.DiagnosisRelease.objects.create(**R3_SYNTHETIC_EARLIER)
    models.DiagnosisCode.objects.bulk_create([
        models.DiagnosisCode(release=earlier, code=code, valid=valid, order_number=number,
                             short_title=f'Synthetic {code}', title=f'Synthetic title of {code}')
        for number, (code, valid) in enumerate(R3_SYNTHETIC_EARLIER_CODES, start=1)])
    return install_pinned_release()


class TheCoderIsToldTheReleaseInForceTests(TestCase):
    """The lead's D-X-123: the requests of a round coded with ICD-10 on whose release in force added a code to the
    installed release before it, pinned; each carries the block once, after the practice's information. Release 4.1
    (REPAIR-1, ID-3): a STATE_DIR of its own, so no archive on the host moves the ICD10=checker pins."""
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._originals, cls._state = tempfile.TemporaryDirectory(), tempfile.TemporaryDirectory()
        cls._override = override_settings(ORIGINALS_DIR=Path(cls._originals.name), STATE_DIR=Path(cls._state.name))
        cls._override.enable()
        forget_archives()

    @classmethod
    def tearDownClass(cls):
        cls._override.disable()
        cls._originals.cleanup()
        cls._state.cleanup()
        forget_archives()
        super().tearDownClass()

    def measured(self, settings_):
        install_pinned_releases_with_a_delta()
        ws = f.workspace('Requests told the release in force', slug=f.GI)
        user = f.member(ws)
        out = {}
        with override_settings(**settings_):
            for case in R3_RELEASE_CASES:
                calls, final = coded_dx(ws, user, case)
                self.assertEqual(final, models.CodingRound.DONE, case)
                self.assertEqual([role for role, _ in calls], ['reader', 'checker'], case)
                for role, request in calls:  # the block once, after the practice's information
                    text = request.params['messages'][0]['content'][1]['text']
                    self.assertEqual(text.count(f'\n{R3_RELEASE_LINE}'), 1, (case, role))
                    self.assertGreater(text.index(R3_RELEASE_LINE),
                                       text.index('Information from the practice, entered at upload'), (case, role))
                out[case] = calls
        return out

    def assert_pinned(self, measured, pinned, untold):
        for case, calls in measured.items():
            with self.subTest(case=case):
                self.assertEqual(r3_identities(calls), pinned.get(case))  # an empty table shows the value here
                for (role, request), told_nothing in zip(calls, untold[case]):
                    self.assertNotEqual(request.sha256, told_nothing[1], role)  # F2's request carried no block

    def assert_wire_pinned(self, measured, pinned):
        for case, calls in measured.items():
            with self.subTest(case=case):
                sent = []
                for role, request in calls:
                    wire, status, counted = on_the_wire(request)
                    self.assertEqual((status, counted), (400, None))
                    self.assertEqual([(where, beta, version) for where, _, beta, version, _ in wire],
                                     [COUNT_ON_THE_WIRE, SEND_ON_THE_WIRE])
                    sent.append((role, wire[0][1], wire[1][1]))
                self.assertEqual(tuple(sent), pinned.get(case))

    def test_with_icd10_on_each_request_is_told_the_release_in_force_and_is_pinned(self):
        self.assert_pinned(self.measured(R3_ON), R3_RELEASE_ON_REQUESTS, R3_ICD10_ON_REQUESTS)

    def test_with_icd10_on_each_request_goes_on_the_wire_as_pinned(self):
        self.assert_wire_pinned(self.measured(R3_ON), R3_RELEASE_ON_WIRE)

    def test_with_icd10_checker_each_request_is_told_the_release_in_force_and_is_pinned(self):
        measured = self.measured(R3_CHECKER)
        self.assert_pinned(measured, R3_RELEASE_CHECKER_REQUESTS, R3_ICD10_CHECKER_REQUESTS)
        # the reader's request is the one a round coded with ICD10=on is sent: the block reaches both reads, the facts
        # only the checker (D-F-4)
        self.assertEqual([calls[0][1].sha256 for calls in measured.values()],
                         [R3_RELEASE_ON_REQUESTS.get(case, ((None, None),))[0][1] for case in measured])

    def test_with_icd10_checker_each_request_goes_on_the_wire_as_pinned(self):
        self.assert_wire_pinned(self.measured(R3_CHECKER), R3_RELEASE_CHECKER_WIRE)
