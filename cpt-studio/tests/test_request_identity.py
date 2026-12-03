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
    'studio/fable/prompts.py': 'd538fcd060eea59d1762c88926442d2aeb6ce807',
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
    'studio/fable/result.py': '48d05bc1e85e2eec06c43c0c5f14d47cf073638d',
    'studio/fable/credentials.py': 'f327fb2d743b1788324a82c92211e137fc833ec4',
    'studio/fable/__init__.py': 'fefa89f55c8f6ebf4988fac56f90fd3856b720a3',
    'studio/fable/client.py': '6fdc46407c2f1da5190b5a44b82bfa7963dd4700',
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
    'studio/reference/cms_facts.py': '38acf531e1184eb4a6d79a3761df5eba9fdfe3d3',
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
        ('reader', '067cafec08b825e403a5e0c9ef2ffa1312887a657e9e4d5b95c1d592ce22543b',
         '067cafec08b825e403a5e0c9ef2ffa1312887a657e9e4d5b95c1d592ce22543b', 2),
        ('checker', 'e2a5f249eee6ce266f670ed5b8e07dae19f88f230217f3f1fd7796307d07d152',
         'e2a5f249eee6ce266f670ed5b8e07dae19f88f230217f3f1fd7796307d07d152', 2),
    ),
    'paste-crlf': (
        ('reader', '067cafec08b825e403a5e0c9ef2ffa1312887a657e9e4d5b95c1d592ce22543b',
         '067cafec08b825e403a5e0c9ef2ffa1312887a657e9e4d5b95c1d592ce22543b', 2),
        ('checker', 'e2a5f249eee6ce266f670ed5b8e07dae19f88f230217f3f1fd7796307d07d152',
         'e2a5f249eee6ce266f670ed5b8e07dae19f88f230217f3f1fd7796307d07d152', 2),
    ),
    'pdf': (
        ('reader', '89842f3d2438e0e07dc0a9bb2771efa778815026a1b5614bdca5e020933e35e3',
         '2f6e85fc475a70737fc87674a2e26e81bd1b1859aa514b254d59a37ef5b58f14', 2),
        ('checker', '7c238e6be77660ab7e968fd6dce7740a6079e6c47c15bf3dc353da1fb4dc9b87',
         'b1bc548ec957252e36c480a9153c3631cdcccf7055cfcb94258483c253cb3d1f', 2),
    ),
    'txt': (
        ('reader', '6924915da8a1d95e5ed413a11184b762169b523e78caab9a303a9951efa615ac',
         '6924915da8a1d95e5ed413a11184b762169b523e78caab9a303a9951efa615ac', 2),
        ('checker', '8ca1346d362d9ef0c30899d5a1d214d2953470f1c85b98f5da3a957d3352d555',
         '8ca1346d362d9ef0c30899d5a1d214d2953470f1c85b98f5da3a957d3352d555', 2),
    ),
    'txt-bom': (
        ('reader', '6924915da8a1d95e5ed413a11184b762169b523e78caab9a303a9951efa615ac',
         '6924915da8a1d95e5ed413a11184b762169b523e78caab9a303a9951efa615ac', 2),
        ('checker', '8ca1346d362d9ef0c30899d5a1d214d2953470f1c85b98f5da3a957d3352d555',
         '8ca1346d362d9ef0c30899d5a1d214d2953470f1c85b98f5da3a957d3352d555', 2),
    ),
    'txt-cr': (
        ('reader', '41a67153eeec27ac8b64421cb942c393e65b90c05cdc8e3e8e5c644283f3f9c1',
         '41a67153eeec27ac8b64421cb942c393e65b90c05cdc8e3e8e5c644283f3f9c1', 2),
        ('checker', 'fc8f4337f18b531ddce67e943196f083c3d0f96185feb25d76b42e3b09c45fc9',
         'fc8f4337f18b531ddce67e943196f083c3d0f96185feb25d76b42e3b09c45fc9', 2),
    ),
    'txt-crlf': (
        ('reader', '41a67153eeec27ac8b64421cb942c393e65b90c05cdc8e3e8e5c644283f3f9c1',
         '41a67153eeec27ac8b64421cb942c393e65b90c05cdc8e3e8e5c644283f3f9c1', 2),
        ('checker', 'fc8f4337f18b531ddce67e943196f083c3d0f96185feb25d76b42e3b09c45fc9',
         'fc8f4337f18b531ddce67e943196f083c3d0f96185feb25d76b42e3b09c45fc9', 2),
    ),
    'txt-kept': (
        ('reader', '408be5815ec2391713aeeb33ccef88411521c6bc5b96538508f01de14d2959aa',
         '408be5815ec2391713aeeb33ccef88411521c6bc5b96538508f01de14d2959aa', 2),
        ('checker', 'b7afb5709538132212f756b06632aa523272ca39e9c9444b84b49bd8ae52883e',
         'b7afb5709538132212f756b06632aa523272ca39e9c9444b84b49bd8ae52883e', 2),
    ),
    'txt-lf': (
        ('reader', '41a67153eeec27ac8b64421cb942c393e65b90c05cdc8e3e8e5c644283f3f9c1',
         '41a67153eeec27ac8b64421cb942c393e65b90c05cdc8e3e8e5c644283f3f9c1', 2),
        ('checker', 'fc8f4337f18b531ddce67e943196f083c3d0f96185feb25d76b42e3b09c45fc9',
         'fc8f4337f18b531ddce67e943196f083c3d0f96185feb25d76b42e3b09c45fc9', 2),
    ),
    'txt-nfc': (
        ('reader', '24e3aa6c55499d3033a80d4f72eddfd8f0c17622d83ab5743f01749af569d24c',
         '24e3aa6c55499d3033a80d4f72eddfd8f0c17622d83ab5743f01749af569d24c', 2),
        ('checker', '75c477b6e8eff40364085e9477ec99ca4640b38e8fcb93431f3cb944168de41b',
         '75c477b6e8eff40364085e9477ec99ca4640b38e8fcb93431f3cb944168de41b', 2),
    ),
    'txt-nfd': (
        ('reader', '24e3aa6c55499d3033a80d4f72eddfd8f0c17622d83ab5743f01749af569d24c',
         '24e3aa6c55499d3033a80d4f72eddfd8f0c17622d83ab5743f01749af569d24c', 2),
        ('checker', '75c477b6e8eff40364085e9477ec99ca4640b38e8fcb93431f3cb944168de41b',
         '75c477b6e8eff40364085e9477ec99ca4640b38e8fcb93431f3cb944168de41b', 2),
    ),
}
R3_ICD10_CHECKER_REQUESTS = {
    'paste': (
        ('reader', '067cafec08b825e403a5e0c9ef2ffa1312887a657e9e4d5b95c1d592ce22543b',
         '067cafec08b825e403a5e0c9ef2ffa1312887a657e9e4d5b95c1d592ce22543b', 2),
        ('checker', '661abe6cf790baf8ae53ab52a555f2043b0a35677ab7bd77bc2b8368992786c5',
         '661abe6cf790baf8ae53ab52a555f2043b0a35677ab7bd77bc2b8368992786c5', 2),
    ),
    'paste-crlf': (
        ('reader', '067cafec08b825e403a5e0c9ef2ffa1312887a657e9e4d5b95c1d592ce22543b',
         '067cafec08b825e403a5e0c9ef2ffa1312887a657e9e4d5b95c1d592ce22543b', 2),
        ('checker', '661abe6cf790baf8ae53ab52a555f2043b0a35677ab7bd77bc2b8368992786c5',
         '661abe6cf790baf8ae53ab52a555f2043b0a35677ab7bd77bc2b8368992786c5', 2),
    ),
    'pdf': (
        ('reader', '89842f3d2438e0e07dc0a9bb2771efa778815026a1b5614bdca5e020933e35e3',
         '2f6e85fc475a70737fc87674a2e26e81bd1b1859aa514b254d59a37ef5b58f14', 2),
        ('checker', '1f7a83d7eb9e4f6fa2b7cea083c0fd72b2e89472142cc957bb61ffcc37c33580',
         'a4b19183baf0ae82f423099b7a0c6d7c149cf073d2e6c97b18be168f484313d9', 2),
    ),
    'txt': (
        ('reader', '6924915da8a1d95e5ed413a11184b762169b523e78caab9a303a9951efa615ac',
         '6924915da8a1d95e5ed413a11184b762169b523e78caab9a303a9951efa615ac', 2),
        ('checker', '7b67f29ef9166b307fb99eb8dd42de6a84ee519b94d6a8878b4f5dc0a7c13bbf',
         '7b67f29ef9166b307fb99eb8dd42de6a84ee519b94d6a8878b4f5dc0a7c13bbf', 2),
    ),
    'txt-bom': (
        ('reader', '6924915da8a1d95e5ed413a11184b762169b523e78caab9a303a9951efa615ac',
         '6924915da8a1d95e5ed413a11184b762169b523e78caab9a303a9951efa615ac', 2),
        ('checker', '7b67f29ef9166b307fb99eb8dd42de6a84ee519b94d6a8878b4f5dc0a7c13bbf',
         '7b67f29ef9166b307fb99eb8dd42de6a84ee519b94d6a8878b4f5dc0a7c13bbf', 2),
    ),
    'txt-cr': (
        ('reader', '41a67153eeec27ac8b64421cb942c393e65b90c05cdc8e3e8e5c644283f3f9c1',
         '41a67153eeec27ac8b64421cb942c393e65b90c05cdc8e3e8e5c644283f3f9c1', 2),
        ('checker', '9fe9be6f6960cb8907386d10d8c06518f7365410c3c885b6502cb6619ec82ece',
         '9fe9be6f6960cb8907386d10d8c06518f7365410c3c885b6502cb6619ec82ece', 2),
    ),
    'txt-crlf': (
        ('reader', '41a67153eeec27ac8b64421cb942c393e65b90c05cdc8e3e8e5c644283f3f9c1',
         '41a67153eeec27ac8b64421cb942c393e65b90c05cdc8e3e8e5c644283f3f9c1', 2),
        ('checker', '9fe9be6f6960cb8907386d10d8c06518f7365410c3c885b6502cb6619ec82ece',
         '9fe9be6f6960cb8907386d10d8c06518f7365410c3c885b6502cb6619ec82ece', 2),
    ),
    'txt-kept': (
        ('reader', '408be5815ec2391713aeeb33ccef88411521c6bc5b96538508f01de14d2959aa',
         '408be5815ec2391713aeeb33ccef88411521c6bc5b96538508f01de14d2959aa', 2),
        ('checker', 'b41ac8f2e30c0d546fb985be4b6c2e3965e3037475ef1ea88475e0cf94adef50',
         'b41ac8f2e30c0d546fb985be4b6c2e3965e3037475ef1ea88475e0cf94adef50', 2),
    ),
    'txt-lf': (
        ('reader', '41a67153eeec27ac8b64421cb942c393e65b90c05cdc8e3e8e5c644283f3f9c1',
         '41a67153eeec27ac8b64421cb942c393e65b90c05cdc8e3e8e5c644283f3f9c1', 2),
        ('checker', '9fe9be6f6960cb8907386d10d8c06518f7365410c3c885b6502cb6619ec82ece',
         '9fe9be6f6960cb8907386d10d8c06518f7365410c3c885b6502cb6619ec82ece', 2),
    ),
    'txt-nfc': (
        ('reader', '24e3aa6c55499d3033a80d4f72eddfd8f0c17622d83ab5743f01749af569d24c',
         '24e3aa6c55499d3033a80d4f72eddfd8f0c17622d83ab5743f01749af569d24c', 2),
        ('checker', '9dfed390daaa905f6c0658e6fe4b769d06952ce6896c70797e67786e2249b556',
         '9dfed390daaa905f6c0658e6fe4b769d06952ce6896c70797e67786e2249b556', 2),
    ),
    'txt-nfd': (
        ('reader', '24e3aa6c55499d3033a80d4f72eddfd8f0c17622d83ab5743f01749af569d24c',
         '24e3aa6c55499d3033a80d4f72eddfd8f0c17622d83ab5743f01749af569d24c', 2),
        ('checker', '9dfed390daaa905f6c0658e6fe4b769d06952ce6896c70797e67786e2249b556',
         '9dfed390daaa905f6c0658e6fe4b769d06952ce6896c70797e67786e2249b556', 2),
    ),
}
# label -> (role, sha256 of the count's body, sha256 of the send's body), as RELEASE_1_WIRE (measured after the hold)
# REPAIR-1 (ID-3): the ICD10=checker requests with the tests' fixture archive installed and pinned as
# R3_SYNTHETIC_RELEASE's (installed_archive) - the reader's as with none, the checker's with each listed code's Tabular
# notes - measured twice in two fresh processes on two test databases, equal value for value
R3_ICD10_CHECKER_TABLES_REQUESTS = {
    'paste': (
        ('reader', '067cafec08b825e403a5e0c9ef2ffa1312887a657e9e4d5b95c1d592ce22543b',
         '067cafec08b825e403a5e0c9ef2ffa1312887a657e9e4d5b95c1d592ce22543b', 2),
        ('checker', '4cc6aaf29eb6507ffa8cc5798d3cb961b909bb17710e1d9ec9a051124a831cbe',
         '4cc6aaf29eb6507ffa8cc5798d3cb961b909bb17710e1d9ec9a051124a831cbe', 2),
    ),
    'paste-crlf': (
        ('reader', '067cafec08b825e403a5e0c9ef2ffa1312887a657e9e4d5b95c1d592ce22543b',
         '067cafec08b825e403a5e0c9ef2ffa1312887a657e9e4d5b95c1d592ce22543b', 2),
        ('checker', '4cc6aaf29eb6507ffa8cc5798d3cb961b909bb17710e1d9ec9a051124a831cbe',
         '4cc6aaf29eb6507ffa8cc5798d3cb961b909bb17710e1d9ec9a051124a831cbe', 2),
    ),
    'pdf': (
        ('reader', '89842f3d2438e0e07dc0a9bb2771efa778815026a1b5614bdca5e020933e35e3',
         '2f6e85fc475a70737fc87674a2e26e81bd1b1859aa514b254d59a37ef5b58f14', 2),
        ('checker', 'b9df19753f24c5c72a669d718cfd27b0c441a9b15a28b3b2b9e8d98b2b7f9464',
         '37f7df1f7a6c9f938b9b5a3796f40a9a76689444f98b6ae1cd425f33324f93e1', 2),
    ),
    'txt': (
        ('reader', '6924915da8a1d95e5ed413a11184b762169b523e78caab9a303a9951efa615ac',
         '6924915da8a1d95e5ed413a11184b762169b523e78caab9a303a9951efa615ac', 2),
        ('checker', '793a4ce9b86de3f651cec1ab4d3931334500ed379e21e31032e777b2448166fe',
         '793a4ce9b86de3f651cec1ab4d3931334500ed379e21e31032e777b2448166fe', 2),
    ),
    'txt-bom': (
        ('reader', '6924915da8a1d95e5ed413a11184b762169b523e78caab9a303a9951efa615ac',
         '6924915da8a1d95e5ed413a11184b762169b523e78caab9a303a9951efa615ac', 2),
        ('checker', '793a4ce9b86de3f651cec1ab4d3931334500ed379e21e31032e777b2448166fe',
         '793a4ce9b86de3f651cec1ab4d3931334500ed379e21e31032e777b2448166fe', 2),
    ),
    'txt-cr': (
        ('reader', '41a67153eeec27ac8b64421cb942c393e65b90c05cdc8e3e8e5c644283f3f9c1',
         '41a67153eeec27ac8b64421cb942c393e65b90c05cdc8e3e8e5c644283f3f9c1', 2),
        ('checker', '4969d6643ac612ab2dee8b62396913e5b74d39c41f4fb32a7d4105840be6ac63',
         '4969d6643ac612ab2dee8b62396913e5b74d39c41f4fb32a7d4105840be6ac63', 2),
    ),
    'txt-crlf': (
        ('reader', '41a67153eeec27ac8b64421cb942c393e65b90c05cdc8e3e8e5c644283f3f9c1',
         '41a67153eeec27ac8b64421cb942c393e65b90c05cdc8e3e8e5c644283f3f9c1', 2),
        ('checker', '4969d6643ac612ab2dee8b62396913e5b74d39c41f4fb32a7d4105840be6ac63',
         '4969d6643ac612ab2dee8b62396913e5b74d39c41f4fb32a7d4105840be6ac63', 2),
    ),
    'txt-kept': (
        ('reader', '408be5815ec2391713aeeb33ccef88411521c6bc5b96538508f01de14d2959aa',
         '408be5815ec2391713aeeb33ccef88411521c6bc5b96538508f01de14d2959aa', 2),
        ('checker', 'e18238fcf659ecf8b48b7251d48787754822d09f03d87bde4f19d3ed3bbed972',
         'e18238fcf659ecf8b48b7251d48787754822d09f03d87bde4f19d3ed3bbed972', 2),
    ),
    'txt-lf': (
        ('reader', '41a67153eeec27ac8b64421cb942c393e65b90c05cdc8e3e8e5c644283f3f9c1',
         '41a67153eeec27ac8b64421cb942c393e65b90c05cdc8e3e8e5c644283f3f9c1', 2),
        ('checker', '4969d6643ac612ab2dee8b62396913e5b74d39c41f4fb32a7d4105840be6ac63',
         '4969d6643ac612ab2dee8b62396913e5b74d39c41f4fb32a7d4105840be6ac63', 2),
    ),
    'txt-nfc': (
        ('reader', '24e3aa6c55499d3033a80d4f72eddfd8f0c17622d83ab5743f01749af569d24c',
         '24e3aa6c55499d3033a80d4f72eddfd8f0c17622d83ab5743f01749af569d24c', 2),
        ('checker', 'd634d0ebe8801044a59e55d4e84d75b5d51baf1534567120a358582d3e45a039',
         'd634d0ebe8801044a59e55d4e84d75b5d51baf1534567120a358582d3e45a039', 2),
    ),
    'txt-nfd': (
        ('reader', '24e3aa6c55499d3033a80d4f72eddfd8f0c17622d83ab5743f01749af569d24c',
         '24e3aa6c55499d3033a80d4f72eddfd8f0c17622d83ab5743f01749af569d24c', 2),
        ('checker', 'd634d0ebe8801044a59e55d4e84d75b5d51baf1534567120a358582d3e45a039',
         'd634d0ebe8801044a59e55d4e84d75b5d51baf1534567120a358582d3e45a039', 2),
    ),
}
R3_ICD10_CHECKER_TABLES_WIRE = {
    'paste': (
        ('reader', 'a220e2ed08ddfbd93c619cc4b32b8162c7c0e3f6689dd203f7ff3646710bc604',
         'e611167270da848dadb27d5701a0ab3aa09dc4283b698571951024f62650d7c8'),
        ('checker', '7fe1c39047c0d1e5a4d0555e242ab6eab0328a0fbf4c47457784721393330b6e',
         'da1eadab15926c726c7494ccd9d6af8900dd9767f3ec0c6ec7183e8224df6f1b'),
    ),
    'paste-crlf': (
        ('reader', 'a220e2ed08ddfbd93c619cc4b32b8162c7c0e3f6689dd203f7ff3646710bc604',
         'e611167270da848dadb27d5701a0ab3aa09dc4283b698571951024f62650d7c8'),
        ('checker', '7fe1c39047c0d1e5a4d0555e242ab6eab0328a0fbf4c47457784721393330b6e',
         'da1eadab15926c726c7494ccd9d6af8900dd9767f3ec0c6ec7183e8224df6f1b'),
    ),
    'pdf': (
        ('reader', '3aa88d3eac7ec37305b723c8b39b921b8c875a54cab8d4cb6b6a081ccb0eaeb1',
         '55f7f618297bde5a78c6c1f8f7ba1650aa63767482d04dfbd374c9bd35c22d06'),
        ('checker', 'dbac04909e05d034c4d83f654e213482feea9e6962fee5be5a472b45c4e639cd',
         '0451dc608d67e572268478054e60435e80c91fe367fe75c3b17e33641c25d8b5'),
    ),
    'txt': (
        ('reader', '1dda4705e023371dfbdcb00f16411165ab227353aee4cb593722028a62d2a767',
         '0f78c6fcd548b2cc8ebabe76f2d8145d4918cd20f6b10d7a80a0b89069188631'),
        ('checker', 'b6d810a471937a208baf2d3cca74734164eb1c948a74cb2444c6c0ad9c215ba7',
         'acbff386021a21d36200a4d133d300d695dcb5052e10d53a6d5f70cc379f5e80'),
    ),
    'txt-bom': (
        ('reader', '1dda4705e023371dfbdcb00f16411165ab227353aee4cb593722028a62d2a767',
         '0f78c6fcd548b2cc8ebabe76f2d8145d4918cd20f6b10d7a80a0b89069188631'),
        ('checker', 'b6d810a471937a208baf2d3cca74734164eb1c948a74cb2444c6c0ad9c215ba7',
         'acbff386021a21d36200a4d133d300d695dcb5052e10d53a6d5f70cc379f5e80'),
    ),
    'txt-cr': (
        ('reader', 'd1450c66588392ed15e7d70db0e84542fd870cbef75872bcd33a53d3a4ae661d',
         '764670bd871a396309b863b5d9a94c91d717ccaa3e631ff8d0392fb6b1d8c599'),
        ('checker', '32faacaeb2c1b20e6aeaf4f95c6826bf312517849ee42e1a4e62a2aa909b1410',
         '5ab600ba739fe69da325deb6aeb6e6cec7e9fe4028bcef8bf17783c25cfa5d7f'),
    ),
    'txt-crlf': (
        ('reader', 'd1450c66588392ed15e7d70db0e84542fd870cbef75872bcd33a53d3a4ae661d',
         '764670bd871a396309b863b5d9a94c91d717ccaa3e631ff8d0392fb6b1d8c599'),
        ('checker', '32faacaeb2c1b20e6aeaf4f95c6826bf312517849ee42e1a4e62a2aa909b1410',
         '5ab600ba739fe69da325deb6aeb6e6cec7e9fe4028bcef8bf17783c25cfa5d7f'),
    ),
    'txt-kept': (
        ('reader', '13a68c442736f6cba2152c0728c2e2d2327f7989df4091f3a5c557ba049461bc',
         '353b4b83fff588ad50e811d09ef010b7100d5286bad9410528df975cf926d47e'),
        ('checker', '578e62bc74b863156486b551a1ea3b58723afa1c7b7ab134128916e264a540f0',
         'dd6899b26f51416c763d21090036ad747e73ff82aae967a15c743d110f0aef7b'),
    ),
    'txt-lf': (
        ('reader', 'd1450c66588392ed15e7d70db0e84542fd870cbef75872bcd33a53d3a4ae661d',
         '764670bd871a396309b863b5d9a94c91d717ccaa3e631ff8d0392fb6b1d8c599'),
        ('checker', '32faacaeb2c1b20e6aeaf4f95c6826bf312517849ee42e1a4e62a2aa909b1410',
         '5ab600ba739fe69da325deb6aeb6e6cec7e9fe4028bcef8bf17783c25cfa5d7f'),
    ),
    'txt-nfc': (
        ('reader', '9991dbe2d3842d808c49cdfdd1a9a2595c16724c6a60338fcacd11e0baf7c74e',
         'cc77771ba001255985483168568861571d9c798b7ab9322a9179c26554385f0f'),
        ('checker', 'e30fe0cf0f305e2a74772a9648f42cae038f2f8e0cd67fc0a0fc2ca0014d7ca7',
         '4457dbd505a92c530bc131f394b51734fc94274ac7601e7c35091a89166af362'),
    ),
    'txt-nfd': (
        ('reader', '9991dbe2d3842d808c49cdfdd1a9a2595c16724c6a60338fcacd11e0baf7c74e',
         'cc77771ba001255985483168568861571d9c798b7ab9322a9179c26554385f0f'),
        ('checker', 'e30fe0cf0f305e2a74772a9648f42cae038f2f8e0cd67fc0a0fc2ca0014d7ca7',
         '4457dbd505a92c530bc131f394b51734fc94274ac7601e7c35091a89166af362'),
    ),
}
R3_ICD10_ON_WIRE = {
    'paste': (
        ('reader', 'a220e2ed08ddfbd93c619cc4b32b8162c7c0e3f6689dd203f7ff3646710bc604',
         'e611167270da848dadb27d5701a0ab3aa09dc4283b698571951024f62650d7c8'),
        ('checker', '16e8dd13374eedac4a9df75fdf5a5f20ba227ba884b36d716a1bf35ab2d4b164',
         '7a7b37a83b91dfdf6e8fd66e75fd54f27460e3d2c9e4b41a53b09f1a0d1f6030'),
    ),
    'paste-crlf': (
        ('reader', 'a220e2ed08ddfbd93c619cc4b32b8162c7c0e3f6689dd203f7ff3646710bc604',
         'e611167270da848dadb27d5701a0ab3aa09dc4283b698571951024f62650d7c8'),
        ('checker', '16e8dd13374eedac4a9df75fdf5a5f20ba227ba884b36d716a1bf35ab2d4b164',
         '7a7b37a83b91dfdf6e8fd66e75fd54f27460e3d2c9e4b41a53b09f1a0d1f6030'),
    ),
    'pdf': (
        ('reader', '3aa88d3eac7ec37305b723c8b39b921b8c875a54cab8d4cb6b6a081ccb0eaeb1',
         '55f7f618297bde5a78c6c1f8f7ba1650aa63767482d04dfbd374c9bd35c22d06'),
        ('checker', '2b109255f105408b84fd9ffe5b51567ce664815d874d1fc034e45830ca140058',
         'd6f170ce1ae73c3ccd3d771c7590ef747b0cfca7528e060c0c2ab4ce1416b2f5'),
    ),
    'txt': (
        ('reader', '1dda4705e023371dfbdcb00f16411165ab227353aee4cb593722028a62d2a767',
         '0f78c6fcd548b2cc8ebabe76f2d8145d4918cd20f6b10d7a80a0b89069188631'),
        ('checker', 'edaea2380686761cd1d821fc6cce61b7c5a227bdab40dafe3c76c3ff17049209',
         'f49d4337de29f9e3669d61eba01e8b7cb74303c426faee4cd67363246522c88b'),
    ),
    'txt-bom': (
        ('reader', '1dda4705e023371dfbdcb00f16411165ab227353aee4cb593722028a62d2a767',
         '0f78c6fcd548b2cc8ebabe76f2d8145d4918cd20f6b10d7a80a0b89069188631'),
        ('checker', 'edaea2380686761cd1d821fc6cce61b7c5a227bdab40dafe3c76c3ff17049209',
         'f49d4337de29f9e3669d61eba01e8b7cb74303c426faee4cd67363246522c88b'),
    ),
    'txt-cr': (
        ('reader', 'd1450c66588392ed15e7d70db0e84542fd870cbef75872bcd33a53d3a4ae661d',
         '764670bd871a396309b863b5d9a94c91d717ccaa3e631ff8d0392fb6b1d8c599'),
        ('checker', '09a71f63590157545460542a86fc904eaa50176e1fe89937e7684d3e080dcb43',
         '2ed96ae07975f1f8863db6c0125e9e4a8685ae07a066755dfe728a898536d33b'),
    ),
    'txt-crlf': (
        ('reader', 'd1450c66588392ed15e7d70db0e84542fd870cbef75872bcd33a53d3a4ae661d',
         '764670bd871a396309b863b5d9a94c91d717ccaa3e631ff8d0392fb6b1d8c599'),
        ('checker', '09a71f63590157545460542a86fc904eaa50176e1fe89937e7684d3e080dcb43',
         '2ed96ae07975f1f8863db6c0125e9e4a8685ae07a066755dfe728a898536d33b'),
    ),
    'txt-kept': (
        ('reader', '13a68c442736f6cba2152c0728c2e2d2327f7989df4091f3a5c557ba049461bc',
         '353b4b83fff588ad50e811d09ef010b7100d5286bad9410528df975cf926d47e'),
        ('checker', 'e3f1248cc8fd238aec13178b37573b027961f563785859bf751cc3b0bb42188d',
         'afa693c6d5a92d64612cef92ad121b130b38f7c9cbdfedc7e34774a40dac7fd2'),
    ),
    'txt-lf': (
        ('reader', 'd1450c66588392ed15e7d70db0e84542fd870cbef75872bcd33a53d3a4ae661d',
         '764670bd871a396309b863b5d9a94c91d717ccaa3e631ff8d0392fb6b1d8c599'),
        ('checker', '09a71f63590157545460542a86fc904eaa50176e1fe89937e7684d3e080dcb43',
         '2ed96ae07975f1f8863db6c0125e9e4a8685ae07a066755dfe728a898536d33b'),
    ),
    'txt-nfc': (
        ('reader', '9991dbe2d3842d808c49cdfdd1a9a2595c16724c6a60338fcacd11e0baf7c74e',
         'cc77771ba001255985483168568861571d9c798b7ab9322a9179c26554385f0f'),
        ('checker', '5766d8017c6ff3b444c2c2428de4fde5caa8b276241c62e05c9ca79d8261be97',
         '89947638eece4c6a58facd309a74bee9ab753aea838564d257a2b29a19023dc6'),
    ),
    'txt-nfd': (
        ('reader', '9991dbe2d3842d808c49cdfdd1a9a2595c16724c6a60338fcacd11e0baf7c74e',
         'cc77771ba001255985483168568861571d9c798b7ab9322a9179c26554385f0f'),
        ('checker', '5766d8017c6ff3b444c2c2428de4fde5caa8b276241c62e05c9ca79d8261be97',
         '89947638eece4c6a58facd309a74bee9ab753aea838564d257a2b29a19023dc6'),
    ),
}
R3_ICD10_CHECKER_WIRE = {
    'paste': (
        ('reader', 'a220e2ed08ddfbd93c619cc4b32b8162c7c0e3f6689dd203f7ff3646710bc604',
         'e611167270da848dadb27d5701a0ab3aa09dc4283b698571951024f62650d7c8'),
        ('checker', '8b81426570f29476b9c418988b90a9a8d39e539ad4fff8d0c82e409e5cf84b5d',
         '57cbe3e1e274036d422ddebfb12855eda9d08465083805aa403d2bbaefc29685'),
    ),
    'paste-crlf': (
        ('reader', 'a220e2ed08ddfbd93c619cc4b32b8162c7c0e3f6689dd203f7ff3646710bc604',
         'e611167270da848dadb27d5701a0ab3aa09dc4283b698571951024f62650d7c8'),
        ('checker', '8b81426570f29476b9c418988b90a9a8d39e539ad4fff8d0c82e409e5cf84b5d',
         '57cbe3e1e274036d422ddebfb12855eda9d08465083805aa403d2bbaefc29685'),
    ),
    'pdf': (
        ('reader', '3aa88d3eac7ec37305b723c8b39b921b8c875a54cab8d4cb6b6a081ccb0eaeb1',
         '55f7f618297bde5a78c6c1f8f7ba1650aa63767482d04dfbd374c9bd35c22d06'),
        ('checker', '355ac6db532cab1d9eaf2fb22246eee665590428aec31101662b47cf9b3584e7',
         'c63c9a2564f28486b63125907aaf590f832e86b2c3e9cbfa0ed0b7d19e8ad536'),
    ),
    'txt': (
        ('reader', '1dda4705e023371dfbdcb00f16411165ab227353aee4cb593722028a62d2a767',
         '0f78c6fcd548b2cc8ebabe76f2d8145d4918cd20f6b10d7a80a0b89069188631'),
        ('checker', '9bd7d5598a11ae3827d7500be742ccac656fdebeb9c9c76acf45a98ede8afc71',
         'a5168e3d689e8d35f55cf2da43c6c7047b93e03a297bfa9a613d069c1922b816'),
    ),
    'txt-bom': (
        ('reader', '1dda4705e023371dfbdcb00f16411165ab227353aee4cb593722028a62d2a767',
         '0f78c6fcd548b2cc8ebabe76f2d8145d4918cd20f6b10d7a80a0b89069188631'),
        ('checker', '9bd7d5598a11ae3827d7500be742ccac656fdebeb9c9c76acf45a98ede8afc71',
         'a5168e3d689e8d35f55cf2da43c6c7047b93e03a297bfa9a613d069c1922b816'),
    ),
    'txt-cr': (
        ('reader', 'd1450c66588392ed15e7d70db0e84542fd870cbef75872bcd33a53d3a4ae661d',
         '764670bd871a396309b863b5d9a94c91d717ccaa3e631ff8d0392fb6b1d8c599'),
        ('checker', 'e2742d603164bae2d9b128be3f62c05977894f03a954388f6eb8eeb9291b7d2c',
         '3478c200fab7ce6f6c144ec863f629d216333ad632b39b8a088f958bf8f33f57'),
    ),
    'txt-crlf': (
        ('reader', 'd1450c66588392ed15e7d70db0e84542fd870cbef75872bcd33a53d3a4ae661d',
         '764670bd871a396309b863b5d9a94c91d717ccaa3e631ff8d0392fb6b1d8c599'),
        ('checker', 'e2742d603164bae2d9b128be3f62c05977894f03a954388f6eb8eeb9291b7d2c',
         '3478c200fab7ce6f6c144ec863f629d216333ad632b39b8a088f958bf8f33f57'),
    ),
    'txt-kept': (
        ('reader', '13a68c442736f6cba2152c0728c2e2d2327f7989df4091f3a5c557ba049461bc',
         '353b4b83fff588ad50e811d09ef010b7100d5286bad9410528df975cf926d47e'),
        ('checker', 'c6757b992ee5f534372367ef4d0640ebc3bba5d6459aae9d0d90561fc2bd126f',
         'b6b338d8962541e186aba1e760ae4b959deb969e2cf3bb69de1133167c5333f3'),
    ),
    'txt-lf': (
        ('reader', 'd1450c66588392ed15e7d70db0e84542fd870cbef75872bcd33a53d3a4ae661d',
         '764670bd871a396309b863b5d9a94c91d717ccaa3e631ff8d0392fb6b1d8c599'),
        ('checker', 'e2742d603164bae2d9b128be3f62c05977894f03a954388f6eb8eeb9291b7d2c',
         '3478c200fab7ce6f6c144ec863f629d216333ad632b39b8a088f958bf8f33f57'),
    ),
    'txt-nfc': (
        ('reader', '9991dbe2d3842d808c49cdfdd1a9a2595c16724c6a60338fcacd11e0baf7c74e',
         'cc77771ba001255985483168568861571d9c798b7ab9322a9179c26554385f0f'),
        ('checker', '75f661a2496a4ba9b8ca6395eb02be7fc42f74720a0edc86d22825d08ffa77e6',
         '4b8f8039c42ffc3a58478f2eca0012b67c2b70ef6f9bf9651a9d847b69b7d691'),
    ),
    'txt-nfd': (
        ('reader', '9991dbe2d3842d808c49cdfdd1a9a2595c16724c6a60338fcacd11e0baf7c74e',
         'cc77771ba001255985483168568861571d9c798b7ab9322a9179c26554385f0f'),
        ('checker', '75f661a2496a4ba9b8ca6395eb02be7fc42f74720a0edc86d22825d08ffa77e6',
         '4b8f8039c42ffc3a58478f2eca0012b67c2b70ef6f9bf9651a9d847b69b7d691'),
    ),
}
R3_ON = {'ICD10': 'on', 'AUTO_ANSWER': 'off', 'FEATURE_SPECIALTIES': ('gastroenterology',)}
R3_CHECKER = {'ICD10': 'checker', 'AUTO_ANSWER': 'off', 'FEATURE_SPECIALTIES': ('gastroenterology',)}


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
        # F1 (D-F-55): both features on, a neurosurgery and an orthopedic practice - release 1's requests, byte for byte
        with override_settings(ICD10='checker', AUTO_ANSWER='auto', FEATURE_SPECIALTIES=('gastroenterology',)):
            for slug in (f.NEUROSURGERY, f.ORTHOPEDICS):
                ws = f.workspace(f'Out of scope: {slug}', slug=slug)
                user = f.member(ws)
                for case in CASES:
                    with self.subTest(slug=slug, case=case):
                        sent, final = requests_sent(ws, user, case)
                        self.assertEqual(final, models.CodingRound.DONE)
                        self.assertEqual(sent, RELEASE_1_REQUESTS[case])
                self.assertFalse(models.CodingRound.objects.filter(encounter__workspace=ws, context__has_key='icd10')
                                 .exists())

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
        ('reader', 'e1ab1894da1c91b5629694a1474bd1651c941a82621b30f184d51f8028a0f426',
         'e1ab1894da1c91b5629694a1474bd1651c941a82621b30f184d51f8028a0f426', 2),
        ('checker', 'ea58bf50a80cdcb713c50bbe1d98292340576306f734468115a92a3629b6a459',
         'ea58bf50a80cdcb713c50bbe1d98292340576306f734468115a92a3629b6a459', 2),
    ),
    'pdf': (
        ('reader', '327f4338ce90a7e01a4abafd9fdbb7a557656482862cd5c170f73251fb639364',
         '82531d1a1365b6dc22ae71cbec2f53d82c4522b961a009a9487ab9d9d75253e8', 2),
        ('checker', 'e9d2bbd6cae175ae060a1ee14ac89e1f25a277ff1fcd748e2f3e27fa253cd10a',
         'df301becafcedf85c3048b591289233b4997df3208bc98b0036b712e5994849f', 2),
    ),
}
R3_CORRECTED_DATE_WIRE = {
    'paste': (
        ('reader', '29a5141b47027d1d81badafb449a377b333a0f028c49411e7f60b121c155e8d1',
         'fa2f217d7bcc9e5881e69f586d77296c0222414a1e20d2d3a2246d9b37cef040'),
        ('checker', '5efaf14adcb3cee65ef3127785561a78630e26a41b143fa028a80dd6e69d9c93',
         '4ac6e45ea354ff09fb9a66c1e628775a35cdd789e38a859e93f68f5789281efe'),
    ),
    'pdf': (
        ('reader', 'ba5f2f0fb5927dc4fc2c00c50d8b9947c54c87b04761610f30e5c390cfc1186d',
         '1bfc4f69b64e7fda9a8613bfe613b3e8b339e9eca8ba388d61c8a78dc1418f85'),
        ('checker', '32a29ba9af7877be19003964edf7c30114161c238cf6438c381def7e8bf1fec8',
         '4bbf31b67af710ae9251af521f99e2f66994234b013d9692f04d34a1774db1c2'),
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
        ('reader', '018a8acf2b9a8caa501c3d2eed2bda970d095ce595c78d4bb51770fb2a16ed88',
         '018a8acf2b9a8caa501c3d2eed2bda970d095ce595c78d4bb51770fb2a16ed88', 2),
        ('checker', 'add33a86337005f1a29faa521064033f77877b4a582f3ad4e9458f2a2f374987',
         'add33a86337005f1a29faa521064033f77877b4a582f3ad4e9458f2a2f374987', 2),
    ),
    'pdf': (
        ('answer_finder', 'ca2b8119ebf64622c7df22e5371b4817dce61deb083ec99b31195a803ffe6da7',
         'b831a370981aa475485f081191f4c5914d54ec299bb3492c11c24492b47ba651', 2),
        ('answer_checker', 'd7f3fa265345cb10315df712788928f2980d120a824462a3df64b94c40d85de8',
         '6bec81a4c3f680c02e0e0f8686d77ab389af9917ad15425dd649ef6281a47ffd', 2),
        ('reader', '3bb230fc1ad1f05c7f31483cec3e926ace8111365b8b8d1d0f00f213996d5a9f',
         '1d24ecd7b6706b1ad4d1366e8bdf30e82efc82ffd2a024eebbf31246a5552218', 2),
        ('checker', '0e999e62c27581392a585ec30a8220284f22fb04c13052dfbb13135efbb7b8a5',
         'bac277cb3f40abf5616df64a58bf9cd4447228d0dfe80f012f1ad97e43a6ef4d', 2),
    ),
}
R3_SEARCH_CORRECTED_WIRE = {
    'paste': (
        ('answer_finder', 'e736fba76343e985c44dc0212df6e7edab44b8a16a60538ee818890360836e42',
         '905c15ebd5d75ca10f66d7fc847d75a1850043127327cc96879e2c8b03313f75'),
        ('answer_checker', '872aac8920a862e6dd2986748bd30dde56ef600a541e77b895794934c7fcb8db',
         'd223b00a558d9317bf7a1845416ee1c7d598a33c57ad254a7df67691b5232bbc'),
        ('reader', '6889aa8b5beb1bcad903810bd9557222dff2052b51605330210bea93a8263de1',
         '0ce0b6e36270ae714f0c186e131f1ab75019c0c7e58c921ff9eb0a62810a83d0'),
        ('checker', 'b3f0954b64ce0ba826305e58c1152649aae8c11c78078a42e1011d426057b673',
         '037a20d1eab5fc40ebd394c922d5e1b3dcce5f102405bbeeede5078df307674b'),
    ),
    'pdf': (
        ('answer_finder', 'a85e9531e154e6195a0a176ef2723e98b2b6ab0e81038e6d74393692745eddf1',
         '813132f3d36c19775348050e5c48dd22ff9024e1c55face253fe1450a1693d04'),
        ('answer_checker', 'de7480a43b13e5bd0acc7f70e206744d6f506e6e24fdd9e600b678ed4d004271',
         '65432d6243c1f5895c7af529e9deaa0c5db8a8e96d525b563830f6faefd88157'),
        ('reader', '19452f43b1e999b63b013376f8aecf9d38eca447d801accda2d5e02ad4923fd1',
         '080959552165ecaf3395b29c3f91d3736bc0862f7fe9459906185a9ff7d53f38'),
        ('checker', '7c0f81243fc09ed977c6476937685ef1f35c63360be59da347bd6816b8c8b667',
         'd19e72b07e60c9e5012407d7613de4861cdce0e1ec5e8d790ef390b84b2437a4'),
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
        # F1 (D-F-55): AUTO_ANSWER=auto, a neurosurgery and an orthopedic practice - release 1's requests, no search
        with override_settings(ICD10='off', AUTO_ANSWER='auto', FEATURE_SPECIALTIES=('gastroenterology',)):
            for slug in (f.NEUROSURGERY, f.ORTHOPEDICS):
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
        ('reader', '1bb1b0efa4ede7540367d022b88a334eb5abae96bb5acb3c062be711a4d50b70',
         '1bb1b0efa4ede7540367d022b88a334eb5abae96bb5acb3c062be711a4d50b70', 2),
        ('checker', '35fa29fd0906365b8ec70abb6f8fcc2474ae510a4f78dc3792a8869b52b993e7',
         '35fa29fd0906365b8ec70abb6f8fcc2474ae510a4f78dc3792a8869b52b993e7', 2),
    ),
    'pdf': (
        ('reader', '7c2334a171e05f619efbe9ce6a53979257b1bb31049e7abd2ec24e565765a423',
         'dcf6c3ff236a3ecab7df050e1102b67a85bafd788f0d65697d05c4c1d453ec5d', 2),
        ('checker', 'e528125a572535d6b719bee81cd3ec214caf6694b28101ed919ca7bc23c495ad',
         '3c3380545274b8e03fa36c5eebfe7434941135452b95abf4c29fd9d8d3ba0dcf', 2),
    ),
}
R3_RELEASE_ON_WIRE = {
    'paste': (
        ('reader', '3db4b5957eee1bbff07ea926f770fb823305660b1e9737fcd5fd21b000f64749',
         'cb29d7d44ad802b672e6bfb5a4a4bc0062156c18e7c5ea495b8cf3d446c11c90'),
        ('checker', '2d2d31b138ee54d5323bf3ac3e938c5f09cb0845e76a9f434670c255ed71cf0d',
         '52b915f8f0cd52ac70404bd859f95273cb7d451dacdd0013405425887f646090'),
    ),
    'pdf': (
        ('reader', 'be338102b0211414cb966d6792720ba37926138b609494a16012c6c5747ef10c',
         '25d427d7d02880448222e54abf3e209075add39bb81551ef36f1dc034b6a9907'),
        ('checker', '177dff9bdf072c662cc8d685f518fa9acc980caf08e5add179a97f5045a679fa',
         'f46707301e503633006649ad1ca7d05dedaf785b31eeb495d67e758617066c50'),
    ),
}
R3_RELEASE_CHECKER_REQUESTS = {
    'paste': (
        ('reader', '1bb1b0efa4ede7540367d022b88a334eb5abae96bb5acb3c062be711a4d50b70',
         '1bb1b0efa4ede7540367d022b88a334eb5abae96bb5acb3c062be711a4d50b70', 2),
        ('checker', '0d64256da834f62d6be089741cec70996833c8902bf1f3893015f9b951c717f9',
         '0d64256da834f62d6be089741cec70996833c8902bf1f3893015f9b951c717f9', 2),
    ),
    'pdf': (
        ('reader', '7c2334a171e05f619efbe9ce6a53979257b1bb31049e7abd2ec24e565765a423',
         'dcf6c3ff236a3ecab7df050e1102b67a85bafd788f0d65697d05c4c1d453ec5d', 2),
        ('checker', 'd1f56a9fb3f3cab137fdb1134115ca42af12f94aaa8b566e23ede5842d4de08e',
         'b1b75c03cf03e569d32724d08cbcea45e968d247cfd958ed7bccb523d348fcb5', 2),
    ),
}
R3_RELEASE_CHECKER_WIRE = {
    'paste': (
        ('reader', '3db4b5957eee1bbff07ea926f770fb823305660b1e9737fcd5fd21b000f64749',
         'cb29d7d44ad802b672e6bfb5a4a4bc0062156c18e7c5ea495b8cf3d446c11c90'),
        ('checker', '3c69c862d2f885caaceb7751b5241c39fce4256c4792480e144716c6348f8599',
         'cea2ab3fbc0e6e94174327bdc2f8987008c27dda7e9e7ce8f690c9a06f4880f5'),
    ),
    'pdf': (
        ('reader', 'be338102b0211414cb966d6792720ba37926138b609494a16012c6c5747ef10c',
         '25d427d7d02880448222e54abf3e209075add39bb81551ef36f1dc034b6a9907'),
        ('checker', 'd80a216841be01c292e5843396bcc5235c659821b3b7b281e8fed90583423e57',
         '1b0508abd5de694143d621705c7e9e3b0b063395398377c068e097ade9c82bd2'),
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
