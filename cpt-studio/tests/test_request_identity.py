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
    'studio/fable/prompts.py': '0160d8a1ce0a6e88f9278852350f750aefd83a30',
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
    'studio/fable/result.py': '88e7b7a6219bfda5df2dffcd25923befd751582c',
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


def install_pinned_release():
    """R3_SYNTHETIC_RELEASE and its codes in lane R's tables (R3-2's fields), as the importer would leave them - every
    field the facts can carry fixed, never now - and nothing read from another test module."""
    release = models.DiagnosisRelease.objects.create(**R3_SYNTHETIC_RELEASE)
    models.DiagnosisCode.objects.bulk_create([
        models.DiagnosisCode(release=release, code=code, valid=valid, order_number=number,
                             short_title=f'Synthetic {code}', title=f'Synthetic title of {code}')
        for number, (code, valid) in enumerate(R3_SYNTHETIC_CODES, start=1)])
    return release


# label -> each request the coder was sent, as RELEASE_1_REQUESTS (measured after the hold, AFTER-HOLD.md)
R3_ICD10_ON_REQUESTS = {
    'paste': (
        ('reader', '975f1003ddcd4b236c86b7a840a13ab08536aa78efde43ec2e44686157cd8fdf',
         '975f1003ddcd4b236c86b7a840a13ab08536aa78efde43ec2e44686157cd8fdf', 2),
        ('checker', 'f5a373ad08d0a6d99916e2ffe9804c258f832cf24c8a841bb6f6a647a8466fae',
         'f5a373ad08d0a6d99916e2ffe9804c258f832cf24c8a841bb6f6a647a8466fae', 2),
    ),
    'paste-crlf': (
        ('reader', '975f1003ddcd4b236c86b7a840a13ab08536aa78efde43ec2e44686157cd8fdf',
         '975f1003ddcd4b236c86b7a840a13ab08536aa78efde43ec2e44686157cd8fdf', 2),
        ('checker', 'f5a373ad08d0a6d99916e2ffe9804c258f832cf24c8a841bb6f6a647a8466fae',
         'f5a373ad08d0a6d99916e2ffe9804c258f832cf24c8a841bb6f6a647a8466fae', 2),
    ),
    'pdf': (
        ('reader', 'ced7c5436bd4e67a3f9d0f406e6d90e21fc4d93517f6fb76bc79f2528ad2e983',
         '293e77d014def92b7d1fe5338a0933b20bdc9511af6f14bc4a24abb94bc429fa', 2),
        ('checker', 'a13a2013e037ce3b19e51d782a4134c7468db3416748f12ca26c6f3aa2e012d7',
         '5c30439f434b474fd39ec6c76cbd15a2491421df396f983ae5249131685f5025', 2),
    ),
    'txt': (
        ('reader', '2be07cd0fce351761152b6d739abb5ab295fd0294ef138179e73e06328ddd58f',
         '2be07cd0fce351761152b6d739abb5ab295fd0294ef138179e73e06328ddd58f', 2),
        ('checker', 'cb5e54e7ded5581cb2dbc021d2c925c3a986cd24509cf2115edd0fc3e64965e6',
         'cb5e54e7ded5581cb2dbc021d2c925c3a986cd24509cf2115edd0fc3e64965e6', 2),
    ),
    'txt-bom': (
        ('reader', '2be07cd0fce351761152b6d739abb5ab295fd0294ef138179e73e06328ddd58f',
         '2be07cd0fce351761152b6d739abb5ab295fd0294ef138179e73e06328ddd58f', 2),
        ('checker', 'cb5e54e7ded5581cb2dbc021d2c925c3a986cd24509cf2115edd0fc3e64965e6',
         'cb5e54e7ded5581cb2dbc021d2c925c3a986cd24509cf2115edd0fc3e64965e6', 2),
    ),
    'txt-cr': (
        ('reader', '3e386bb0a1a37fdfb1f61456be1f6964a74a975ab7732c99dee8d13e346d7b0b',
         '3e386bb0a1a37fdfb1f61456be1f6964a74a975ab7732c99dee8d13e346d7b0b', 2),
        ('checker', 'b173f14b695cf6a96ac37ae162fdaa10ba14618370eadcdece23a5a8f8e15411',
         'b173f14b695cf6a96ac37ae162fdaa10ba14618370eadcdece23a5a8f8e15411', 2),
    ),
    'txt-crlf': (
        ('reader', '3e386bb0a1a37fdfb1f61456be1f6964a74a975ab7732c99dee8d13e346d7b0b',
         '3e386bb0a1a37fdfb1f61456be1f6964a74a975ab7732c99dee8d13e346d7b0b', 2),
        ('checker', 'b173f14b695cf6a96ac37ae162fdaa10ba14618370eadcdece23a5a8f8e15411',
         'b173f14b695cf6a96ac37ae162fdaa10ba14618370eadcdece23a5a8f8e15411', 2),
    ),
    'txt-kept': (
        ('reader', 'af262f51310e4d804226843fbddb5dd7fa7686d951c9f3d719afea098b23848e',
         'af262f51310e4d804226843fbddb5dd7fa7686d951c9f3d719afea098b23848e', 2),
        ('checker', '300fdbb4e74f5f7049efcde8b90072727839252dcd51db4e9dfa818542d159d6',
         '300fdbb4e74f5f7049efcde8b90072727839252dcd51db4e9dfa818542d159d6', 2),
    ),
    'txt-lf': (
        ('reader', '3e386bb0a1a37fdfb1f61456be1f6964a74a975ab7732c99dee8d13e346d7b0b',
         '3e386bb0a1a37fdfb1f61456be1f6964a74a975ab7732c99dee8d13e346d7b0b', 2),
        ('checker', 'b173f14b695cf6a96ac37ae162fdaa10ba14618370eadcdece23a5a8f8e15411',
         'b173f14b695cf6a96ac37ae162fdaa10ba14618370eadcdece23a5a8f8e15411', 2),
    ),
    'txt-nfc': (
        ('reader', 'c8fe9480ed0f771a3aca358082bad2d91ab114e0ff16b97ff65c965e28f16b7a',
         'c8fe9480ed0f771a3aca358082bad2d91ab114e0ff16b97ff65c965e28f16b7a', 2),
        ('checker', '89271105a797a44d93ae9b751248d2682f8968f4f40fd7d9e6612816741f2dae',
         '89271105a797a44d93ae9b751248d2682f8968f4f40fd7d9e6612816741f2dae', 2),
    ),
    'txt-nfd': (
        ('reader', 'c8fe9480ed0f771a3aca358082bad2d91ab114e0ff16b97ff65c965e28f16b7a',
         'c8fe9480ed0f771a3aca358082bad2d91ab114e0ff16b97ff65c965e28f16b7a', 2),
        ('checker', '89271105a797a44d93ae9b751248d2682f8968f4f40fd7d9e6612816741f2dae',
         '89271105a797a44d93ae9b751248d2682f8968f4f40fd7d9e6612816741f2dae', 2),
    ),
}
R3_ICD10_CHECKER_REQUESTS = {
    'paste': (
        ('reader', '975f1003ddcd4b236c86b7a840a13ab08536aa78efde43ec2e44686157cd8fdf',
         '975f1003ddcd4b236c86b7a840a13ab08536aa78efde43ec2e44686157cd8fdf', 2),
        ('checker', '944c4411e7d52386ec1e46d8c5095997db5d636083d41d839b355ccd8fdcec22',
         '944c4411e7d52386ec1e46d8c5095997db5d636083d41d839b355ccd8fdcec22', 2),
    ),
    'paste-crlf': (
        ('reader', '975f1003ddcd4b236c86b7a840a13ab08536aa78efde43ec2e44686157cd8fdf',
         '975f1003ddcd4b236c86b7a840a13ab08536aa78efde43ec2e44686157cd8fdf', 2),
        ('checker', '944c4411e7d52386ec1e46d8c5095997db5d636083d41d839b355ccd8fdcec22',
         '944c4411e7d52386ec1e46d8c5095997db5d636083d41d839b355ccd8fdcec22', 2),
    ),
    'pdf': (
        ('reader', 'ced7c5436bd4e67a3f9d0f406e6d90e21fc4d93517f6fb76bc79f2528ad2e983',
         '293e77d014def92b7d1fe5338a0933b20bdc9511af6f14bc4a24abb94bc429fa', 2),
        ('checker', '861191917b9186e54612c87885397d096c07e0aae0091db57cde2e16827761a8',
         '04fdfe815210f3ce1cb9531a4e710b05ee179b7f0728d115c0aaaf1ddf252436', 2),
    ),
    'txt': (
        ('reader', '2be07cd0fce351761152b6d739abb5ab295fd0294ef138179e73e06328ddd58f',
         '2be07cd0fce351761152b6d739abb5ab295fd0294ef138179e73e06328ddd58f', 2),
        ('checker', '6189fc70f76b80e1a87bf735a39a96607141a94b50d3adc7b3bf8a9256ffde03',
         '6189fc70f76b80e1a87bf735a39a96607141a94b50d3adc7b3bf8a9256ffde03', 2),
    ),
    'txt-bom': (
        ('reader', '2be07cd0fce351761152b6d739abb5ab295fd0294ef138179e73e06328ddd58f',
         '2be07cd0fce351761152b6d739abb5ab295fd0294ef138179e73e06328ddd58f', 2),
        ('checker', '6189fc70f76b80e1a87bf735a39a96607141a94b50d3adc7b3bf8a9256ffde03',
         '6189fc70f76b80e1a87bf735a39a96607141a94b50d3adc7b3bf8a9256ffde03', 2),
    ),
    'txt-cr': (
        ('reader', '3e386bb0a1a37fdfb1f61456be1f6964a74a975ab7732c99dee8d13e346d7b0b',
         '3e386bb0a1a37fdfb1f61456be1f6964a74a975ab7732c99dee8d13e346d7b0b', 2),
        ('checker', '1482871ced19171fd7c21efb19c739a0efad3832af970e3536b2a6afadd0c5e5',
         '1482871ced19171fd7c21efb19c739a0efad3832af970e3536b2a6afadd0c5e5', 2),
    ),
    'txt-crlf': (
        ('reader', '3e386bb0a1a37fdfb1f61456be1f6964a74a975ab7732c99dee8d13e346d7b0b',
         '3e386bb0a1a37fdfb1f61456be1f6964a74a975ab7732c99dee8d13e346d7b0b', 2),
        ('checker', '1482871ced19171fd7c21efb19c739a0efad3832af970e3536b2a6afadd0c5e5',
         '1482871ced19171fd7c21efb19c739a0efad3832af970e3536b2a6afadd0c5e5', 2),
    ),
    'txt-kept': (
        ('reader', 'af262f51310e4d804226843fbddb5dd7fa7686d951c9f3d719afea098b23848e',
         'af262f51310e4d804226843fbddb5dd7fa7686d951c9f3d719afea098b23848e', 2),
        ('checker', 'cfcf1197da3510397e8032579b4996e5d7f6d29f1a14f1de0142e60dd80d7f51',
         'cfcf1197da3510397e8032579b4996e5d7f6d29f1a14f1de0142e60dd80d7f51', 2),
    ),
    'txt-lf': (
        ('reader', '3e386bb0a1a37fdfb1f61456be1f6964a74a975ab7732c99dee8d13e346d7b0b',
         '3e386bb0a1a37fdfb1f61456be1f6964a74a975ab7732c99dee8d13e346d7b0b', 2),
        ('checker', '1482871ced19171fd7c21efb19c739a0efad3832af970e3536b2a6afadd0c5e5',
         '1482871ced19171fd7c21efb19c739a0efad3832af970e3536b2a6afadd0c5e5', 2),
    ),
    'txt-nfc': (
        ('reader', 'c8fe9480ed0f771a3aca358082bad2d91ab114e0ff16b97ff65c965e28f16b7a',
         'c8fe9480ed0f771a3aca358082bad2d91ab114e0ff16b97ff65c965e28f16b7a', 2),
        ('checker', 'b340bb5b645d7041aade85b3bbe7a1cbac5b7aa4f41260c2411f1de2b2eb6b8a',
         'b340bb5b645d7041aade85b3bbe7a1cbac5b7aa4f41260c2411f1de2b2eb6b8a', 2),
    ),
    'txt-nfd': (
        ('reader', 'c8fe9480ed0f771a3aca358082bad2d91ab114e0ff16b97ff65c965e28f16b7a',
         'c8fe9480ed0f771a3aca358082bad2d91ab114e0ff16b97ff65c965e28f16b7a', 2),
        ('checker', 'b340bb5b645d7041aade85b3bbe7a1cbac5b7aa4f41260c2411f1de2b2eb6b8a',
         'b340bb5b645d7041aade85b3bbe7a1cbac5b7aa4f41260c2411f1de2b2eb6b8a', 2),
    ),
}
# label -> (role, sha256 of the count's body, sha256 of the send's body), as RELEASE_1_WIRE (measured after the hold)
R3_ICD10_ON_WIRE = {
    'paste': (
        ('reader', '004c15fdfaf3a171e8450c7548bf1dcf02d22ebca231a846104a1adc5e9fa0cb',
         'ee72ce4cdfdd15e9b4e1b41464d23a3a4bff9a94d3d4ce60ff751667a06c1147'),
        ('checker', '177102be4adae6daf32fd4e3d16d6cb70d90dad18544448be3a0c6cf2391a0e3',
         'd0ce8b4b8a296be190699c23891fcaf93b9dfa66c624e85cafbc3b693dbcbea3'),
    ),
    'paste-crlf': (
        ('reader', '004c15fdfaf3a171e8450c7548bf1dcf02d22ebca231a846104a1adc5e9fa0cb',
         'ee72ce4cdfdd15e9b4e1b41464d23a3a4bff9a94d3d4ce60ff751667a06c1147'),
        ('checker', '177102be4adae6daf32fd4e3d16d6cb70d90dad18544448be3a0c6cf2391a0e3',
         'd0ce8b4b8a296be190699c23891fcaf93b9dfa66c624e85cafbc3b693dbcbea3'),
    ),
    'pdf': (
        ('reader', 'd0626c212897c5a00205eafc94956f07a4097af03ccbcbf9b5ddc36ff2a4ce1c',
         '997237d9e21a2ed19da77cbd61e5d1799d41ed648a5bef311d54136525edad22'),
        ('checker', '68dafec4d6ce6f519a4f3a93ab28429ce89d76b0dac523d41da06aa18370220e',
         'cd22f8f754791e7aaa93cd936d5df609619b5b3504992b5886865fbcbf91d3ed'),
    ),
    'txt': (
        ('reader', 'c2593ba12dc36d1ea8707aa9f27201d77219dfc3fa25285556e850bc20049d27',
         '396820765ae3edb3666ab0b679382de0c3d7d86e866f0280e72245f09df89792'),
        ('checker', 'a9a06309c2280d0fe10a5a6b7ff6bb109144dbbd52fdf15330440ab9092570aa',
         '35c4fd85adf5d9cb96d4c99319d735a2a70d5e4cfa29a5de4a6687e4d5d2c71a'),
    ),
    'txt-bom': (
        ('reader', 'c2593ba12dc36d1ea8707aa9f27201d77219dfc3fa25285556e850bc20049d27',
         '396820765ae3edb3666ab0b679382de0c3d7d86e866f0280e72245f09df89792'),
        ('checker', 'a9a06309c2280d0fe10a5a6b7ff6bb109144dbbd52fdf15330440ab9092570aa',
         '35c4fd85adf5d9cb96d4c99319d735a2a70d5e4cfa29a5de4a6687e4d5d2c71a'),
    ),
    'txt-cr': (
        ('reader', 'cdc1bfe9767b1dbd68ea7dbf149464e6722a18ba6553aa6c691c8eb4ee73426e',
         '3abea064799918e987ff01fcad591ff4b6cb6c72e2ecd43c45ade59a0071db7c'),
        ('checker', '4f14196934761ed3ec7230cfeb7774e2ae42f077ec656b49e2017fd178a305f4',
         '89fe70f67ebb0df068968de053a764fd976cd26dc58e1e7b8992aa7eb3417ab6'),
    ),
    'txt-crlf': (
        ('reader', 'cdc1bfe9767b1dbd68ea7dbf149464e6722a18ba6553aa6c691c8eb4ee73426e',
         '3abea064799918e987ff01fcad591ff4b6cb6c72e2ecd43c45ade59a0071db7c'),
        ('checker', '4f14196934761ed3ec7230cfeb7774e2ae42f077ec656b49e2017fd178a305f4',
         '89fe70f67ebb0df068968de053a764fd976cd26dc58e1e7b8992aa7eb3417ab6'),
    ),
    'txt-kept': (
        ('reader', '7314b638bacd07789ffa50b31894086a6e81fb96478788c3f99403b768ed1286',
         '52f9a0f4a742b15fb3391040d87f31ace96f3b402bc94410290aafcf2ea4789f'),
        ('checker', 'b9472cab95242ebe69d01fa2415c7bfdaf11dbb9fab361f5b42becd87b822573',
         '403034d39683ccec4ee50b11ddc9184e7c7ca78232d1694ac4630c451c028fc9'),
    ),
    'txt-lf': (
        ('reader', 'cdc1bfe9767b1dbd68ea7dbf149464e6722a18ba6553aa6c691c8eb4ee73426e',
         '3abea064799918e987ff01fcad591ff4b6cb6c72e2ecd43c45ade59a0071db7c'),
        ('checker', '4f14196934761ed3ec7230cfeb7774e2ae42f077ec656b49e2017fd178a305f4',
         '89fe70f67ebb0df068968de053a764fd976cd26dc58e1e7b8992aa7eb3417ab6'),
    ),
    'txt-nfc': (
        ('reader', 'a9c7f56a153a8d682d2c5e25c12a93ea0d89b1f4918dbb61cd6737d12de68c40',
         '005db487816e3a638fac6edd155731889fabc558b7b95ca5b85cfb7d333bb639'),
        ('checker', '0e4712de501714d90f3d4316360dd8b2cc5d1d7d7a8ec7d4efb7ae20054a16ff',
         '36234b5825123c7b347efe8a7b44f79b19081a404cab60c39348e56ceb6f3975'),
    ),
    'txt-nfd': (
        ('reader', 'a9c7f56a153a8d682d2c5e25c12a93ea0d89b1f4918dbb61cd6737d12de68c40',
         '005db487816e3a638fac6edd155731889fabc558b7b95ca5b85cfb7d333bb639'),
        ('checker', '0e4712de501714d90f3d4316360dd8b2cc5d1d7d7a8ec7d4efb7ae20054a16ff',
         '36234b5825123c7b347efe8a7b44f79b19081a404cab60c39348e56ceb6f3975'),
    ),
}
R3_ICD10_CHECKER_WIRE = {
    'paste': (
        ('reader', '004c15fdfaf3a171e8450c7548bf1dcf02d22ebca231a846104a1adc5e9fa0cb',
         'ee72ce4cdfdd15e9b4e1b41464d23a3a4bff9a94d3d4ce60ff751667a06c1147'),
        ('checker', '5b572d48a4640485950d1105c62ba16bda9150580bd599ec7d8b4ba6f3702fe7',
         '646c170cf78a5cd25d72fce6a08f2bae461ae263a6a8d4d9faa27ad27d4fd4bc'),
    ),
    'paste-crlf': (
        ('reader', '004c15fdfaf3a171e8450c7548bf1dcf02d22ebca231a846104a1adc5e9fa0cb',
         'ee72ce4cdfdd15e9b4e1b41464d23a3a4bff9a94d3d4ce60ff751667a06c1147'),
        ('checker', '5b572d48a4640485950d1105c62ba16bda9150580bd599ec7d8b4ba6f3702fe7',
         '646c170cf78a5cd25d72fce6a08f2bae461ae263a6a8d4d9faa27ad27d4fd4bc'),
    ),
    'pdf': (
        ('reader', 'd0626c212897c5a00205eafc94956f07a4097af03ccbcbf9b5ddc36ff2a4ce1c',
         '997237d9e21a2ed19da77cbd61e5d1799d41ed648a5bef311d54136525edad22'),
        ('checker', '28f1f86368ba59b096dd765d03ef6f570002e01d0a25f60ff00b6a3c43c0ca77',
         'dcde3568dfd2e62343feef96134441d8178d51613e347bf4b28644f08c62a405'),
    ),
    'txt': (
        ('reader', 'c2593ba12dc36d1ea8707aa9f27201d77219dfc3fa25285556e850bc20049d27',
         '396820765ae3edb3666ab0b679382de0c3d7d86e866f0280e72245f09df89792'),
        ('checker', '5dded2d7ba32e99146cbcb4c26915843582ffd86270088863f2c4c772035a303',
         '74864eae266cac99faff8f6196a3774a3d7231ad3c46f7bf52ec441f778728c6'),
    ),
    'txt-bom': (
        ('reader', 'c2593ba12dc36d1ea8707aa9f27201d77219dfc3fa25285556e850bc20049d27',
         '396820765ae3edb3666ab0b679382de0c3d7d86e866f0280e72245f09df89792'),
        ('checker', '5dded2d7ba32e99146cbcb4c26915843582ffd86270088863f2c4c772035a303',
         '74864eae266cac99faff8f6196a3774a3d7231ad3c46f7bf52ec441f778728c6'),
    ),
    'txt-cr': (
        ('reader', 'cdc1bfe9767b1dbd68ea7dbf149464e6722a18ba6553aa6c691c8eb4ee73426e',
         '3abea064799918e987ff01fcad591ff4b6cb6c72e2ecd43c45ade59a0071db7c'),
        ('checker', '2b067d41c719d735d05d378fb0f3a3c23fd8f82c34844aa3f88bb024bbe4b217',
         '866c6a304d9e48b7e32887171dc040f5f4f373a7c41105a9d858eb0d518df5e0'),
    ),
    'txt-crlf': (
        ('reader', 'cdc1bfe9767b1dbd68ea7dbf149464e6722a18ba6553aa6c691c8eb4ee73426e',
         '3abea064799918e987ff01fcad591ff4b6cb6c72e2ecd43c45ade59a0071db7c'),
        ('checker', '2b067d41c719d735d05d378fb0f3a3c23fd8f82c34844aa3f88bb024bbe4b217',
         '866c6a304d9e48b7e32887171dc040f5f4f373a7c41105a9d858eb0d518df5e0'),
    ),
    'txt-kept': (
        ('reader', '7314b638bacd07789ffa50b31894086a6e81fb96478788c3f99403b768ed1286',
         '52f9a0f4a742b15fb3391040d87f31ace96f3b402bc94410290aafcf2ea4789f'),
        ('checker', 'e9829dec0193f0587b9db93a5425a1f14ac5266638b21de920c67fa89004bb0c',
         'a1ca95d97e5eda36d429a89121cc17662722c7943e1fcaba474156be015a2018'),
    ),
    'txt-lf': (
        ('reader', 'cdc1bfe9767b1dbd68ea7dbf149464e6722a18ba6553aa6c691c8eb4ee73426e',
         '3abea064799918e987ff01fcad591ff4b6cb6c72e2ecd43c45ade59a0071db7c'),
        ('checker', '2b067d41c719d735d05d378fb0f3a3c23fd8f82c34844aa3f88bb024bbe4b217',
         '866c6a304d9e48b7e32887171dc040f5f4f373a7c41105a9d858eb0d518df5e0'),
    ),
    'txt-nfc': (
        ('reader', 'a9c7f56a153a8d682d2c5e25c12a93ea0d89b1f4918dbb61cd6737d12de68c40',
         '005db487816e3a638fac6edd155731889fabc558b7b95ca5b85cfb7d333bb639'),
        ('checker', '0503e3214b35e4c86f4cce30aec9b0b04436d0486674a589142a3ec72349af82',
         'afc96cb84716ae113ec117a8c081e0a7849015c6c50345a09aa35d074f1aaa13'),
    ),
    'txt-nfd': (
        ('reader', 'a9c7f56a153a8d682d2c5e25c12a93ea0d89b1f4918dbb61cd6737d12de68c40',
         '005db487816e3a638fac6edd155731889fabc558b7b95ca5b85cfb7d333bb639'),
        ('checker', '0503e3214b35e4c86f4cce30aec9b0b04436d0486674a589142a3ec72349af82',
         'afc96cb84716ae113ec117a8c081e0a7849015c6c50345a09aa35d074f1aaa13'),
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
    A failure here is the alarm working - a pin moves only through the coding-path gate, re-measured on purpose."""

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
R3_CORRECTED_DATE = '2026-10-30'
R3_CORRECTED_CASES = ('paste', 'pdf')
R3_CORRECTED_DATE_SENTENCE = ('The practice corrected the date of service after upload (not part of the document): '
                              f'{R3_CORRECTED_DATE}.')
R3_CORRECTED_DATE_REQUESTS = {
    'paste': (
        ('reader', '9698073130903b122a96ebe51963d255289adec755eab271c7208c0d2f8dcc2f',
         '9698073130903b122a96ebe51963d255289adec755eab271c7208c0d2f8dcc2f', 2),
        ('checker', '5e9db99c6552194aef20fb27a3678b3dd792b335e130062814741a846a4204d6',
         '5e9db99c6552194aef20fb27a3678b3dd792b335e130062814741a846a4204d6', 2),
    ),
    'pdf': (
        ('reader', 'd1f8371eba44ab3c431af64dbca93bcba7ac90d7e30cb3b0bce44c7669f03cec',
         '3d5a52d85c3a6c4a5a4df4e9f6fd1f1c415fc48d4fad830fab89b4949e05c413', 2),
        ('checker', 'f0e17eb56779fb2d6a04a062c58393fa59bfd7acfe9bb787339b5feab1124aed',
         '59e56edcc783394864fb6b9ab924df845a880e1a0a2e5a5be73e35a2a8d06af7', 2),
    ),
}
R3_CORRECTED_DATE_WIRE = {
    'paste': (
        ('reader', '09dd119871a3defa5a2dce35006634e2d568e1f950f0bc4015b34d5c134f6a7f',
         'ecd7f3918c18b45269dfb7e16f2729fa449d72cc6a34d8ac0e1781089353e008'),
        ('checker', '6c6ce054172bab429f624c56bbf5ded3a5420943f2ef6c23da861c7d514e9074',
         '92b8a032e00d7867d86fecc5e3840b415f397d61232a260f91e61e571f29edcc'),
    ),
    'pdf': (
        ('reader', '77b823841b28ae4466cd36325c7988763b7c156c6fbc779abf410e10a9cee873',
         '5f7713e6346e7e6de358c488b3a701b083e7dfa9e858cbfcaf1ded85a3ff1fb3'),
        ('checker', '091ec127cce5fe8a10aae454bcddd34ad73e3cb0d021af68395776b7cbed50eb',
         'ec3c0e3aad4395f9eb9edc4ef4f332911252ba8a1f7aba3136e61400959e00a1'),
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
        ('reader', '62ce69fdde8617f2b5f3769477be353beac66aeaf283028e642fcca23e2be7c0',
         '62ce69fdde8617f2b5f3769477be353beac66aeaf283028e642fcca23e2be7c0', 2),
        ('checker', '8abe183e309508d0e3440e410a851ecbae28b5233724489547f8f79f4275346a',
         '8abe183e309508d0e3440e410a851ecbae28b5233724489547f8f79f4275346a', 2),
    ),
    'pdf': (
        ('answer_finder', 'ca2b8119ebf64622c7df22e5371b4817dce61deb083ec99b31195a803ffe6da7',
         'b831a370981aa475485f081191f4c5914d54ec299bb3492c11c24492b47ba651', 2),
        ('answer_checker', 'd7f3fa265345cb10315df712788928f2980d120a824462a3df64b94c40d85de8',
         '6bec81a4c3f680c02e0e0f8686d77ab389af9917ad15425dd649ef6281a47ffd', 2),
        ('reader', 'ca169c55929e00c6673b8e6ee71eacf3533e91a1c5d7ba4e204b27cce8edfce5',
         'f9980e0b949c485daf24554c4fbac409df4fee2edb6db05df4bd2b1d3af11b95', 2),
        ('checker', '4804b68d379dfa59d9e64c44b751fabb9f6afa964408a3fb121b57769a78d677',
         '5b70186b24c3509f52f390d16e4e3287a64fa59496e5d46840706c0d35c30cbf', 2),
    ),
}
R3_SEARCH_CORRECTED_WIRE = {
    'paste': (
        ('answer_finder', 'e736fba76343e985c44dc0212df6e7edab44b8a16a60538ee818890360836e42',
         '905c15ebd5d75ca10f66d7fc847d75a1850043127327cc96879e2c8b03313f75'),
        ('answer_checker', '872aac8920a862e6dd2986748bd30dde56ef600a541e77b895794934c7fcb8db',
         'd223b00a558d9317bf7a1845416ee1c7d598a33c57ad254a7df67691b5232bbc'),
        ('reader', 'd0b7b63543e3d8b8be5b2d3ea051c68228e45bb8a2d648ce79e2d81ce3ee118a',
         'fc8f4666158e177a0959868f85554d7e6b58e3aa67fa1fe01ab9eafa43801034'),
        ('checker', 'badf81fdea5b6143c2766fd3850629462fdabd2e4267e28456b29d4243aa22fb',
         'd7af97776377f5bb1c3fad9d89248877b7957741bf2fbdf20eea2f3558c62563'),
    ),
    'pdf': (
        ('answer_finder', 'a85e9531e154e6195a0a176ef2723e98b2b6ab0e81038e6d74393692745eddf1',
         '813132f3d36c19775348050e5c48dd22ff9024e1c55face253fe1450a1693d04'),
        ('answer_checker', 'de7480a43b13e5bd0acc7f70e206744d6f506e6e24fdd9e600b678ed4d004271',
         '65432d6243c1f5895c7af529e9deaa0c5db8a8e96d525b563830f6faefd88157'),
        ('reader', 'f116693609ce0b0cb78935a180a524202a99b0024d69ad0795361db8bbc4f904',
         'fdd6409c410f463f2517b17f62c16c226938822e94e78cef3d7f62a66a0f1054'),
        ('checker', '75d35e1138fc0edab3820bfd74316183a2eaca69c47a9521812bf3473862452c',
         'e485d03af98f6e7a1ff45080e7efff33686e6ed6c8535643adceb54e72fb7633'),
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
        ('reader', '686e029001fdd5dc51650555f847cb28da8aaa585bcfa1eba9f7089e6cd679ae',
         '686e029001fdd5dc51650555f847cb28da8aaa585bcfa1eba9f7089e6cd679ae', 2),
        ('checker', '5b7596231b2ee6c5cfa727214a80356d32ffe90f4761dc6ecfcd4878ad965064',
         '5b7596231b2ee6c5cfa727214a80356d32ffe90f4761dc6ecfcd4878ad965064', 2),
    ),
    'pdf': (
        ('reader', '5c93e91b012d1aa56ff191d7c22b8a680439ce0bc6b709226076d7946274ee39',
         'ffa6527fcd34fab7d4868ce6ad2fde75f8d5cd38eff28124a9b66bf420f09c8f', 2),
        ('checker', '4f7ec2334ce6664f3813875cc97d450e706362305d4a81cc27b17428ef0d9bcc',
         'f1d11eb3cd1383e5326e514ebdb83011efacc149382ce7dfcfe53c2a991639ae', 2),
    ),
}
R3_RELEASE_ON_WIRE = {
    'paste': (
        ('reader', '8d14f72fafbf7cfa91eb15185df1daf792016c4019e9d631bac1ba0096d64685',
         '2222cd0c02bd34e7b0af1880410ff8c84f53d07ca5c4b2a9e68bc0520d5a6cda'),
        ('checker', '7bb78dacf1611a965cd0139d9f6e41df263096300d9f61a67cb0c7628a413c8b',
         'f004974ffd46b146685b021956f04debf78e499e49480a6ae6a1efbd415ea1e5'),
    ),
    'pdf': (
        ('reader', '2281280760f0a6588148cf684a6eaa2ebd76cbc7c1ddce3a29420790f7e06ad3',
         '78722313bb05f05cb706a5bc0663ede47998328d4b411cb17b588015d6d568d4'),
        ('checker', 'c0302d09bc9d6385ad2dd811c07940758e7089ed61702cb8ecf7ec18e246959a',
         '1b2d12a6df79202efd3ef6cde1ba6c53cd2c9bde1ebb129d99746f5b62dd7709'),
    ),
}
R3_RELEASE_CHECKER_REQUESTS = {
    'paste': (
        ('reader', '686e029001fdd5dc51650555f847cb28da8aaa585bcfa1eba9f7089e6cd679ae',
         '686e029001fdd5dc51650555f847cb28da8aaa585bcfa1eba9f7089e6cd679ae', 2),
        ('checker', 'ff18425c190ddd201c881d403def28614dbc81dfa45e2337e902b983827fd1a7',
         'ff18425c190ddd201c881d403def28614dbc81dfa45e2337e902b983827fd1a7', 2),
    ),
    'pdf': (
        ('reader', '5c93e91b012d1aa56ff191d7c22b8a680439ce0bc6b709226076d7946274ee39',
         'ffa6527fcd34fab7d4868ce6ad2fde75f8d5cd38eff28124a9b66bf420f09c8f', 2),
        ('checker', 'cecf0a71fbef2088d04f589828563951af4a8674cc6e37d4049475fca06c468c',
         'e759abc9a89a68320b5646849ace1888308b5aa924404f8faeafdbce36ac5dd2', 2),
    ),
}
R3_RELEASE_CHECKER_WIRE = {
    'paste': (
        ('reader', '8d14f72fafbf7cfa91eb15185df1daf792016c4019e9d631bac1ba0096d64685',
         '2222cd0c02bd34e7b0af1880410ff8c84f53d07ca5c4b2a9e68bc0520d5a6cda'),
        ('checker', '062b8bd84e4158cb740cdb3a5af881b48981e7bcdae92ca7e3aab0c9c1b8b38a',
         '8a1dfc3e9b54156acf40134591e0aca3a36a3a1c4c445b7fda66811e7a0931ef'),
    ),
    'pdf': (
        ('reader', '2281280760f0a6588148cf684a6eaa2ebd76cbc7c1ddce3a29420790f7e06ad3',
         '78722313bb05f05cb706a5bc0663ede47998328d4b411cb17b588015d6d568d4'),
        ('checker', '6638a81950e295fd4e38a9129f08e5061269c58ce5d58b53039af50902b73699',
         '4ab70ad35425e54a981e0fca2b027a729f351509c93f54b390876f53604eea55'),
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
    installed release before it, pinned; each carries the block once, after the practice's information."""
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
