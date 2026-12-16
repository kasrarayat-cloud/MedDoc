"""Dictation Studio's review-and-sign path with every lane real (the sign repair, laneINT2/SIGN-REPAIR.md; DICT-R-1 to
DICT-R-6). SPEC 5.5 lens 1: "what the doctor saw is what is signed, coded and printed: the header lines included, no
invisible character between; the signed text is byte-identical to the coded text and to the text of both files"; N12,
N13, N16.

One replayed synthetic dictation at a time goes through lane T's write_note stage (NOTE_MODE replay: the hand-written
answer dictation.note.replay_answers stores, read by lane N's reader on lane W's jobs); lane A's detail read and page
on the site's own URLconf; the page's own code (the shipped dictation.js under node, tests/frontend/
dictation_review_driver.cjs) drawing that review and building every request the doctor's clicks send - each act on an
open part, the [Edit] of a typed field, the Sign - which the real server is sent as the page built them; lane N's
checks and sign; lane R's note document, renderings and hand-off into CPT Studio (a paste of the signed text, coded as
any paste); lane F's note-file store; lane A's two downloads. No neighbour is patched at any seam: only the replay
directory and STATE_DIR are temporary.

What each walk holds, byte for byte:
- the page draws exactly the review payload's lines; joined by LF they are the shown text; the page's count is the
  server's; the payload is lane A's contract's (types.review, types.review_signed);
- the sha256 the page's own Sign request carries is the drawn text's, and the signature stores it (N12);
- the signed text is the drawn text less its two identity lines, then one line end and lane R's signature line;
- the coded document (studio.fable.document.prepare of the hand-off's revision: what the coder is sent) is the signed
  text, with the signature's and the link's sha256 (N13);
- the Word file's paragraphs, read back from the bytes lane A's download serves, are the letterhead, the title, the
  identity lines the page drew, then exactly the signed text's lines - an item's number followed by a tab, as the file
  lays a number out, and an item's later line its own paragraph (DICT-R-6) - the signature line last; the PDF's text
  holds the same lines in order, its line wrapping aside;
- a note with tables (lane B's B1; BUILD-PLAN 3.8, T5; TableSignPathTests): each row the page drew is its one line
  ("Title: words; Title: words") in the signed and the coded text, and both files draw it as a row of a real table whose
  cells are the cells the review gave that line - the Word file's read back from its tables (python-docx), the header
  row the column titles, an empty cell empty; the PDF's text the column titles, then each cell that is not empty, in
  order;
- the page draws each table section's row lines as one table (BUILD-PLAN 3.7, T8) - its column titles as its headers,
  each row's cells the review's, in column order - and the line it hashes for a row is the one it reads back from that
  grid (N12): a drawing with a value under another column's title is no note, and its Sign sends nothing;
- what is refused writes nothing: a Sign while parts are open (a request made by hand: the page offers none), a Sign
  whose sha256 predates an [Edit] made since the page drew the note, and another doctor of the same practice.
Synthetic data only.
"""
import hashlib
import io
import json
import re
import shutil
import subprocess
import tempfile
import zipfile
from datetime import datetime, timezone as dt_timezone
from html.parser import HTMLParser
from pathlib import Path

from django.conf import settings
from django.test import TestCase, override_settings

from dictation import library
from dictation import models as dm
from dictation.note import replay_answers, stage
from dictation.note import request as note_request
from dictation.render import note_document, note_docx, note_pdf
from studio import client_contract
from studio import models as house
from studio.fable import document as fable_document
from tests import dictation_line_check as lc
from tests import dictation_support as ds
from tests import dictation_table_support as tables
from tests.support import rounds as r

DRIVER = Path(settings.BASE_DIR) / 'tests' / 'frontend' / 'dictation_review_driver.cjs'
CONTRACT = json.loads((Path(settings.BASE_DIR) / 'ops' / 'verification' / 'dictation-contract.json')
                      .read_text(encoding='utf-8'))
NOW = datetime(2027, 1, 15, 5, 30, tzinfo=dt_timezone.utc)
NAME = 'Dr Walk Synthetic'
TYPED = 'Synthetic typed answer.'
PLACE = 'Synthetic Endoscopy Center Two'
# the page shell renders {% static %} names; the test run has no collected manifest (as tests/test_dictation_page.py)
PLAIN_STATIC = {**settings.STORAGES, 'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}}
# the page's NOT_DRAWN_TEXT: what its Sign says, sending nothing, when what is drawn is not the note (ID-1, PAGE-2; T8)
NOT_DRAWN = 'A line of the note is not on the screen, so it cannot be signed. Reload the page and check it again.'
SIGNATURE_LINE = re.compile(rf'^Electronically signed by {re.escape(NAME)} on [0-9]{{1,2}} [A-Z][a-z]{{2}} [0-9]{{4}} at '
                            r'[0-9]{1,2}:[0-9]{2} (AM|PM) P[SD]T$')


class _Body(HTMLParser):
    """The page shell's body data-* attributes, named as a browser's dataset names them (data-templates-json is
    templatesJson)."""

    def __init__(self):
        super().__init__()
        self.dataset = None

    def handle_starttag(self, tag, attrs):
        if tag == 'body' and self.dataset is None:
            self.dataset = {re.sub(r'-([a-z])', lambda m: m.group(1).upper(), name[5:]): value or ''
                            for name, value in attrs if name.startswith('data-')}


def squeeze(text) -> str:
    return ' '.join(text.split())


@override_settings(DICTATION='on', NOTE_MODE='replay', SYNTHETIC_ONLY=True, FILES_ENCRYPTION='off', FILES_KEK_FILE='',
                   STORAGES=PLAIN_STATIC)
class SignPathTests(TestCase):
    maxDiff = None
    SLUG = ds.GI  # the practice's specialty (its category's slug)

    def setUp(self):
        self.node = shutil.which('node')
        if self.node is None:
            self.skipTest('node is not installed; the page code that draws the review and builds its requests needs it')
        replay, state = tempfile.TemporaryDirectory(), tempfile.TemporaryDirectory()
        self.addCleanup(replay.cleanup)
        self.addCleanup(state.cleanup)
        settings_override = override_settings(NOTE_REPLAY_DIR=replay.name, STATE_DIR=state.name)
        settings_override.enable()
        self.addCleanup(settings_override.disable)
        replay_answers.store_all(replay.name)
        self.practice = ds.practice(slug=self.SLUG)
        self.user, self.membership = ds.reviewer(self.practice, name_to_print=NAME)
        self.client.force_login(self.user)
        page = self.client.get('/dictation/')
        self.assertEqual(page.status_code, 200)
        body = _Body()
        body.feed(page.content.decode('utf-8'))
        self.dataset = body.dataset  # the page's own shell: the enabled templates as lane T's library gives them

    # --- the lanes, as the page and the server meet --------------------------------------------------------------------
    def replayed(self, name):
        """A dictation in review: the replayed answer for ``name`` written by lane T's stage (no paid call)."""
        fixed = replay_answers.FIXED[name]
        template = library.load(*fixed.template)
        dictation = ds.dictation(self.membership, state=dm.Dictation.WRITING, template_id=fixed.template[0],
                                 template_version=fixed.template[1], now=NOW)
        dm.Dictation.objects.filter(pk=dictation.pk).update(template_sha256=template.sha256)
        text = replay_answers.confirmed_text(name)
        dm.TranscriptVersion.objects.create(dictation=dictation, kind=dm.TranscriptVersion.DOCTOR, text=text,
                                            segments=replay_answers.segment_rows(name), sha256=ds.sha(text),
                                            created_by=self.user)
        job = dm.DictationJob.objects.create(dictation=dictation, kind=dm.DictationJob.WRITE_NOTE,
                                             state=dm.DictationJob.RUNNING, params={}, requested_by=self.user)
        outcome = stage.write_note(job, now=NOW)
        self.assertEqual(outcome.state, dm.DictationJob.SUCCEEDED, outcome)
        dictation.refresh_from_db()
        self.assertEqual(dictation.state, dm.Dictation.REVIEW)
        if dm.DictationJob.objects.filter(dictation=dictation, kind=dm.DictationJob.CHECK_TABLE).exists():
            self.table_checked(dictation, template, dm.TranscriptVersion.objects.get(
                dictation=dictation, kind=dm.TranscriptVersion.DOCTOR))  # lane B's B6k: a table note's check first
        return dictation, template

    def table_checked(self, dictation, template, transcript):
        """Lane B's B6k (the owner's D889): the stage queued the table check with the draft, and Sign waits for it - the
        dictation loop runs it, its read answered as agreeing with every cell (a fixture, recorded for the replay writer
        by its request's sha256), before the doctor reads the note."""
        from dictation import worker
        from dictation.note import compose
        from dictation.note import labels as note_labels
        from tests import dictation_table_checker_support as checker_support
        if not dm.DictationJob.objects.filter(dictation=dictation, kind=dm.DictationJob.CHECK_TABLE).exists():
            return  # the parked check over each row on (AutomaticRowCheck): no table check is queued
        checker = note_labels.build_check(template, [row['text'] for row in transcript.segments])
        agreeing = checker_support.agreeing_answer(compose.load(dictation).evaluation)
        (Path(settings.NOTE_REPLAY_DIR) / f'{checker.sha256}.json').write_text(
            json.dumps(checker_support.message(agreeing)), encoding='utf-8')
        [check] = dm.DictationJob.objects.filter(dictation=dictation, kind=dm.DictationJob.CHECK_TABLE,
                                                 state=dm.DictationJob.QUEUED)
        dm.DictationJob.objects.filter(pk=check.pk).update(state=dm.DictationJob.RUNNING)  # as the loop claims it
        check.refresh_from_db()
        self.assertEqual(worker.run_job(check, now=NOW), dm.DictationJob.SUCCEEDED)
        self.assertFalse([item for item in compose.load(dictation).evaluation.open if item.get('table_check')],
                         'an agreeing check opens nothing')

    def page(self, detail, action):
        """The page's own code over ``detail`` (the driver): what it draws, or the requests one click sends."""
        done = subprocess.run([self.node, str(DRIVER)], capture_output=True, text=True, timeout=120, check=False,
                              input=json.dumps({'detail': detail, 'dataset': self.dataset, 'action': action}))
        self.assertEqual(done.returncode, 0, done.stderr[-3000:])
        return json.loads(done.stdout)

    def detail(self, dictation, client=None, status=200):
        response = (client or self.client).get(f'/api/dictations/{dictation.pk}',
                                               HTTP_X_CPT_STUDIO_CLIENT=client_contract.VERSION)
        self.assertEqual(response.status_code, status, response.content[:300])
        return response.json() if status == 200 else None

    def send(self, request, client=None):
        """The page's request to the real server as the page built it: its address, method, headers and body."""
        headers = {name.lower(): value for name, value in request['headers'].items()}
        self.assertEqual(headers.get(client_contract.HEADER.lower()), client_contract.VERSION, 'the page names the build')
        meta = {'HTTP_ACCEPT': headers.get('accept', ''),
                f'HTTP_{client_contract.HEADER.upper().replace("-", "_")}': headers[client_contract.HEADER.lower()]}
        if 'x-csrftoken' in headers:
            meta['HTTP_X_CSRFTOKEN'] = headers['x-csrftoken']
        return (client or self.client).generic(request['method'], request['url'], data=request['body'] or '',
                                               content_type=headers.get('content-type', 'application/json'), **meta)

    def click(self, detail, dataset, typed=None):
        """The one request a click of the page's (with ``typed`` in the box it opens, then Save) sends."""
        action = {'kind': 'click', 'dataset': dataset}
        if typed is not None:
            action['typed'] = typed
        made = self.page(detail, action)
        self.assertIsNone(made['ask'], f'{dataset}: the page asked for a held sentence\'s entries first')
        self.assertEqual(len(made['requests']), 1, (dataset, made['requests']))
        return made['requests'][0]

    def contract_problems(self, value, type_name):
        return r.scan_customer().shape_problems(value, {'ref': type_name}, types=CONTRACT['types'])

    def drawn(self, detail):
        """What the page draws of ``detail``'s review, held to the payload, the shown text and the contract."""
        review = detail['review']
        self.assertEqual(self.contract_problems(review, 'review'), [])
        page = self.page(detail, {'kind': 'draw'})
        self.assertEqual(page['tables'], self.tables_of(review))  # T8: each table section's rows drawn as its grid
        self.assertEqual(page['lines'], [line['text'] for line in review['lines']])
        self.assertEqual('\n'.join(page['lines']), review['shown_text'])
        # N12: the digest the page's own Sign carries of this drawing is the server's - since release 4.5 (the lead's
        # D958) the drawn note and the bold runs it drew; a note none of whose cells is drawn bold signs its shown text's
        # own sha256, as before
        self.assertEqual(page['digest'], review['shown_sha256'])
        if not any(cell.get('strong') for line in review['lines'] for cell in line['cells']):
            self.assertEqual(hashlib.sha256('\n'.join(page['lines']).encode('utf-8')).hexdigest(), review['shown_sha256'])
        self.assertEqual((page['count']['page'], page['count']['server']), (review['open_count'], review['open_count']))
        self.assertEqual(page['count']['signable'], review['can_sign'])
        return page

    @staticmethod
    def tables_of(review):
        """The tables the page draws of ``review`` (lane B's T8, BUILD-PLAN 3.7): each run of one section's row lines as
        one table - its column titles (the titles of its first row's cells), its rows' numbers as the dictation view
        beside it says them ('Row 1' its first: lane B's B6e, D843 (C)), then each row's cells' words, in column order
        ('' for a cell he said nothing in); [] for a note without a table."""
        tables, section = [], None
        for line in review['lines']:
            if line['kind'] != 'row':
                section = None
                continue
            if line['section'] != section:
                section = line['section']
                tables.append({'titles': [cell['title'] for cell in line['cells']], 'numbers': [], 'rows': []})
            tables[-1]['rows'].append([cell['text'] for cell in line['cells']])
            tables[-1]['numbers'].append(f"Row {len(tables[-1]['rows'])}")
        return tables

    def assertNothingSigned(self, dictation):
        self.assertFalse(dm.NoteSignature.objects.filter(dictation=dictation).exists())
        self.assertFalse(dm.NoteFile.objects.filter(signature__dictation=dictation).exists())
        self.assertFalse(dm.DictationLink.objects.filter(dictation=dictation).exists())
        self.assertFalse(house.Encounter.objects.filter(workspace=self.practice).exists())
        self.assertEqual(dm.Dictation.objects.get(pk=dictation.pk).state, dm.Dictation.REVIEW)
        self.assertFalse(house.AuditEvent.objects.filter(event__in=('dictation.signed', 'dictation.handed_off')).exists())

    def assertRefused(self, response, status, refusal=None):
        self.assertEqual(response.status_code, status, response.content[:300])
        if refusal is not None:
            self.assertEqual(response.json()['details']['refusal'], refusal, response.content[:300])

    # --- the doctor's acts ------------------------------------------------------------------------------------------
    def next_click(self, review, buttons, chosen):
        """The next button of the page's to click: each undecided entry of "Not in the note" first (the identifier put
        back into the first sentence offered, the rest left out: one per entry), then each open item's (the first flag
        typed, V1-D-26's third answer where it is offered, else Not done, else Not applicable - a question offers only the
        fixed answers that can read true (FID2R-2 of round 2) - else typed; a gap typed)."""
        decide = [button['dataset'] for button in buttons if button['dataset'].get('action') == 'decide']
        for entry in review['not_in_note'] + review['used_and_set_aside']:
            if entry['decision'] or not entry['choices']:
                continue
            mine = [dataset for dataset in decide if dataset.get('entry') == entry['id']]
            self.assertTrue(mine, f'the page draws no choice for the open entry {entry["id"]}')
            if entry['reason'] == 'identifier':
                return next(d for d in mine if d['choice'] == 'put_back' and d.get('sentence')), None
            return next(d for d in mine if d['choice'] == 'leave_out'), None
        answer = [button['dataset'] for button in buttons if button['dataset'].get('action') == 'answer']
        for item in review['items']:
            mine = {dataset['choice']: dataset for dataset in answer if dataset.get('item') == item['id']}
            self.assertTrue(mine, f'the page draws no choice for the open item {item["id"]}')
            keep = next((dataset for choice, dataset in mine.items() if choice.startswith(('keep_printed:',
                                                                                           'keep_table:'))), None)
            if keep is not None:  # D811 (2) / D828 (3): a row item or a segment question kept as the table prints
                return keep, None
            if 'sedation_elsewhere' in mine:
                return mine['sedation_elsewhere'], None
            if 'typed' in mine and (item['kind'] == 'gap' or not chosen.get('typed')):
                chosen['typed'] = True
                return mine['typed'], TYPED
            for fixed in ('not_done', 'not_applicable', 'leave_out'):
                if fixed in mine:
                    return mine[fixed], None
            self.assertIn('typed', mine, f'the open item {item["id"]} offers nothing to answer it')
            return mine['typed'], TYPED  # a question answered by typing alone (a value every such note has)
        self.fail(f'nothing left to click while the page counts {review["open_count"]} open')

    def resolve(self, dictation):
        """Every open part resolved by the page's own clicks, each request the page built sent to the server."""
        chosen, acts = {}, 0
        while True:
            detail = self.detail(dictation)
            page = self.drawn(detail)
            if page['count']['signable']:
                return detail, page, acts
            self.assertLess(acts, 40, 'the walk does not converge')
            dataset, typed = self.next_click(detail['review'], page['buttons'], chosen)
            request = self.click(detail, dataset, typed)
            self.assertEqual((request['method'], request['url']), ('POST', f'/api/dictations/{dictation.pk}/note'))
            body = json.loads(request['body'])
            self.assertEqual(set(body), {'draft', 'revision', 'op'})  # the lead's D800 (2): the review's revision too
            self.assertEqual((body['draft'], body['revision']), (detail['review']['draft'], detail['review']['revision']))
            response = self.send(request)
            self.assertEqual(response.status_code, 200, (dataset, request['body'], response.content[:400]))
            self.assertEqual(r.scan_customer().shape_problems(response.json(), {'keys': self.route('note')['answer']['keys']},
                                                              types=CONTRACT['types']), [])
            self.assertLess(response.json()['open'], detail['review']['open_count'], (dataset, request['body']))
            acts += 1

    def checked(self, dictation, detail, page, contradicted=None):
        """D609: Sign's first step as the page takes it - its Sign asks for the check of the fixed lines he chose (the
        page's own request, sent to the real server), the dictation loop runs it (replay: every line agrees but those
        ``contradicted`` names, {line id or text: the quote}); the review as it then stands."""
        if detail['review']['line_check']['state'] != 'needed':
            return detail, page
        request = self.click(detail, {'action': 'sign'})
        self.assertEqual((request['method'], request['url']), ('POST', f'/api/dictations/{dictation.pk}/check-lines'))
        self.assertEqual(json.loads(request['body']), {'draft': detail['review']['draft']})
        response = self.send(request)
        self.assertEqual(response.status_code, 200, response.content[:300])
        self.assertEqual(r.scan_customer().shape_problems(response.json(), {'keys': self.route('check_lines')['answer']['keys']},
                                                          types=CONTRACT['types']), [])
        self.assertEqual(response.json()['state'], 'checking')
        self.assertEqual(lc.run_queued(dictation, contradicted), dm.DictationJob.SUCCEEDED)
        detail = self.detail(dictation)
        self.assertEqual(detail['review']['line_check']['state'], 'done')
        return detail, self.drawn(detail)

    def route(self, name):
        return next(route for route in CONTRACT['routes'] if route['name'] == name)

    # --- the files, as stored and served -------------------------------------------------------------------------------
    def downloaded(self, dictation, fmt):
        response = self.client.get(f'/api/dictations/{dictation.pk}/files/{fmt}')
        self.assertEqual(response.status_code, 200, response.content[:200])
        return b''.join(response.streaming_content) if getattr(response, 'streaming', False) else response.content

    def word_paragraphs(self, data):
        """The Word file's body in its order: each paragraph's text, and each table (lane B's B1) as a list of its rows,
        each a list of its cells' texts - its header row the column titles, an empty cell ''."""
        import docx  # python-docx, a dev requirement: a reader of the file, never its writer
        from docx.table import Table as WordTable
        return [[[cell.text for cell in row.cells] for row in part.rows] if isinstance(part, WordTable) else part.text
                for part in docx.Document(io.BytesIO(data)).iter_inner_content()]

    def pdf_text(self, data):
        from pypdf import PdfReader  # a dev requirement, as every test that reads a PDF
        return '\n'.join(page.extract_text() or '' for page in PdfReader(io.BytesIO(data)).pages)

    def as_word(self, review):
        """The signed body's lines - each heading and each line of its items - as the Word file lays them out
        (DICT-R-6), from the review's own structure: a numbered item's first line "1. text" is the paragraph "1.", a
        tab, "text"; its later lines are paragraphs of their own without the indent; every other line is its own
        paragraph as it is; a table's row lines (lane B's B1) are one table - its header row the titles of the review's
        cells of its first row, then each row line's cells' texts, in column order."""
        shapes = {section['key']: section['shape'] for section in review['sections']}
        out, table = [], None
        for line in review['lines']:
            if line['kind'] == 'row':
                if table is None or table[0] != line['section']:
                    table = (line['section'], [[cell['title'] for cell in line['cells']]])
                    out.append(table[1])
                table[1].append([cell['text'] for cell in line['cells']])
                continue
            table = None
            if line['kind'] not in ('heading', 'sentence', 'fixed'):
                continue
            if line['kind'] == 'heading' or shapes[line['section']] != 'numbered':
                out.append(line['text'])
            elif line['text'].startswith(' '):  # no printed string starts with a space: an item's later line
                out.append(line['text'].lstrip(' '))
            elif re.fullmatch(r'([0-9]+\.) (.+)', line['text'], re.S) is None:
                out.append(line['text'])  # a fixed line alone, unnumbered (repair 3's attack, F1): its own paragraph
            else:
                number, rest = re.fullmatch(r'([0-9]+\.) (.+)', line['text'], re.S).groups()
                out.append(f'{number}\t{rest}')
        return out

    # --- the walk ----------------------------------------------------------------------------------------------------
    def walk(self, name):
        dictation, template = self.replayed(name)
        detail = self.detail(dictation)
        first = self.drawn(detail)
        self.assertFalse(first['count']['signable'])
        self.assertGreater(detail['review']['open_count'], 0)

        # refused, writing nothing: a Sign made by hand while parts are open (the page's own digest of what it drew)
        by_hand = {'url': f'/api/dictations/{dictation.pk}/sign', 'method': 'POST',
                   'headers': {'Accept': 'application/json', client_contract.HEADER: client_contract.VERSION,
                               'Content-Type': 'application/json'},
                   'body': self.page(detail, {'kind': 'digest'})['body']}
        self.assertRefused(self.send(by_hand), 409, 'open')
        self.assertNothingSigned(dictation)
        # refused, writing nothing: another doctor of the same practice, reading or signing with the page's own body
        colleague, _ = ds.reviewer(self.practice, name_to_print='Dr Colleague Synthetic')
        other = self.client_class()
        other.force_login(colleague)
        self.detail(dictation, client=other, status=404)
        self.assertRefused(self.send(by_hand, client=other), 404)
        self.assertNothingSigned(dictation)

        detail, page, acts = self.resolve(dictation)
        self.assertGreater(acts, 0)
        detail, page = self.checked(dictation, detail, page)  # D609: the lines he chose, checked first
        self.assertTrue(page['count']['signable'])
        # refused, writing nothing: the page's own Sign, built before an [Edit] made since (another tab's, say)
        stale = self.click(detail, {'action': 'sign-go'})
        place = next(button['dataset'] for button in page['buttons']
                     if button['dataset'] == {'action': 'edit-typed', 'field': 'place_of_service'})
        edited = self.send(self.click(detail, place, PLACE))
        self.assertEqual(edited.status_code, 200, edited.content[:300])
        self.assertRefused(self.send(stale), 409, 'changed')
        self.assertNothingSigned(dictation)

        # the page's own Sign, on the note as it now stands
        detail = self.detail(dictation)
        page = self.drawn(detail)
        self.assertTrue(page['count']['signable'])
        self.assertIn(f'Place of service: {PLACE}', page['lines'])
        sign = self.click(detail, {'action': 'sign-go'})
        self.assertEqual((sign['method'], sign['url']), ('POST', f'/api/dictations/{dictation.pk}/sign'))
        response = self.send(sign)
        self.assertEqual(response.status_code, 200, response.content[:400])
        self.assertEqual(r.scan_customer().shape_problems(response.json(), {'keys': self.route('sign')['answer']['keys']},
                                                          types=CONTRACT['types']), [])
        return dictation, template, detail, page, json.loads(sign['body']), response.json()

    def assertShownSignedCodedPrinted(self, dictation, template, detail, page, body, answer, coded=True):
        """The byte identity of the walk's note. ``coded`` False (a letter, never coded: SPEC 3.7, D562): the same
        identity of what was shown, signed and printed, and nothing handed off - no link, no encounter."""
        shown = '\n'.join(page['lines'])
        signature = dm.NoteSignature.objects.get(dictation=dictation)
        # N12: the page's Sign carries the sha256 of exactly what it drew, and the signature stores it
        self.assertEqual(set(body), {'shown_sha256'})
        self.assertEqual(body['shown_sha256'], hashlib.sha256(shown.encode('utf-8')).hexdigest())
        self.assertEqual(signature.shown_sha256, body['shown_sha256'])
        # the shown text: the two identity lines, the title, the header lines, a blank line, the body
        identity, rest = page['lines'][:2], page['lines'][2:]
        self.assertEqual(identity, ['Patient: ZZPATIENTZZ Synthetic', 'Date of birth: 1 Jan 1970'])
        # the clinician line under the template's own label (lane T's record: "Endoscopist" for gi.*; D562)
        self.assertEqual(rest[:6], [template.print_title, 'Date of service: 14 Jan 2027', f'Place of service: {PLACE}',
                                    f'{template.clinician_label}: {NAME}', 'Referring clinician: Dr Referring Example',
                                    ''])
        # the signed text: the shown text less its identity lines, a line end, lane R's one signature line
        signed = signature.text
        signature_line = signed.split('\n')[-1]
        self.assertEqual(signed, '\n'.join(rest) + '\n' + signature_line)
        self.assertRegex(signature_line, SIGNATURE_LINE)
        self.assertNotIn('ZZPATIENTZZ', signed)
        self.assertNotIn('1 Jan 1970', signed)
        self.assertEqual(signature.text_sha256, hashlib.sha256(signed.encode('utf-8')).hexdigest())
        self.assertEqual(answer['text_sha256'], signature.text_sha256)
        if coded:
            # N13: the coded document is the signed text - what the coder is sent, and its sha256
            link = dm.DictationLink.objects.get(dictation=dictation)
            revision = link.revision
            self.assertEqual((link.signature_id, revision.kind, revision.number), (signature.pk, 'paste', 1))
            self.assertEqual(revision.pasted_text, signed)
            document = fable_document.prepare(revision)
            self.assertEqual(document.block['source']['data'], signed)
            self.assertEqual(document.data, signed.encode('utf-8'))
            self.assertEqual((document.sha256, link.text_sha256), (signature.text_sha256, signature.text_sha256))
            encounter = house.Encounter.objects.get(workspace=self.practice)
            self.assertEqual((encounter.pk, encounter.client_key), (revision.encounter_id, signature.pk))
        else:  # a letter is never coded: no link, no encounter, no hand-off's audit row
            self.assertFalse(dm.DictationLink.objects.filter(dictation=dictation).exists())
            self.assertFalse(house.Encounter.objects.filter(workspace=self.practice).exists())
            self.assertFalse(house.AuditEvent.objects.filter(event='dictation.handed_off').exists())
        # both files, as stored and served: named by lane R's reference, versioned by its renderers
        reference = note_document.reference(signature.pk)
        files = {row.fmt: row for row in dm.NoteFile.objects.filter(signature=signature)}
        self.assertEqual(sorted(files), ['docx', 'pdf'])
        self.assertEqual(sorted((item['fmt'], item['sha256']) for item in answer['files']),
                         sorted((row.fmt, row.sha256) for row in files.values()))
        for fmt, module in (('pdf', note_pdf), ('docx', note_docx)):
            self.assertEqual(files[fmt].download_name, f'QuillMD-note-{reference}-v1.{fmt}')
            self.assertEqual(files[fmt].renderer_version, module.VERSION)
        data = {fmt: self.downloaded(dictation, fmt) for fmt in files}
        for fmt in files:
            self.assertEqual(hashlib.sha256(data[fmt]).hexdigest(), files[fmt].sha256)
        # the Word file's text is the signed text, its own layout of a number aside (DICT-R-6)
        header = rest[:rest.index('')]
        word = self.word_paragraphs(data['docx'])
        self.assertEqual(word, [self.practice.name] + header[:1] + identity + header[1:]
                         + [line for line in self.as_word(detail['review'])] + [signature_line])
        self.assertEqual([line for line in signed.split('\n') if line][len(header):-1],
                         [line['text'] for line in detail['review']['lines']
                          if line['kind'] in ('heading', 'sentence', 'fixed', 'row')])
        with zipfile.ZipFile(io.BytesIO(data['docx'])) as archive:
            footer = archive.read('word/footer2.xml').decode('utf-8')
        self.assertIn(f'Copy of note {reference} version 1', footer)  # the file names the signed note it came from
        # the PDF's text holds every signed line in order (its wrapping aside), the identity lines once on page 1; a
        # table's row as the PDF draws it: its table's column titles before its first row, then each cell not empty
        rows = {line['text']: line['cells'] for line in detail['review']['lines'] if line['kind'] == 'row'}
        printed, previous = [], None
        for line in [self.practice.name] + header[:1] + identity + [line for line in signed.split('\n')[1:] if line]:
            if line in rows:
                printed += [cell['title'] for cell in rows[line]] if previous not in rows else []
                printed += [cell['text'] for cell in rows[line] if cell['text']]
            else:
                printed.append(line)
            previous = line
        pdf = squeeze(self.pdf_text(data['pdf']))
        at = 0
        for line in printed:
            self.assertEqual(squeeze(line), line.strip(), 'squeezing changes no signed line')
            found = pdf.find(squeeze(line), at)
            self.assertNotEqual(found, -1, f'not in the PDF in order: {line!r}')
            at = found + len(squeeze(line))
        self.assertIn(f'Note {reference}, version 1, signed ', pdf)  # its footer names the signed note too
        # the page's signed screen reads the server's signed detail
        signed_detail = self.detail(dictation)
        self.assertEqual(signed_detail['state'], dm.Dictation.SIGNED)
        self.assertEqual(self.contract_problems(signed_detail['review'], 'review_signed'), [])
        shown_signed = self.page(signed_detail, {'kind': 'signed'})['html']
        self.assertIn(f'>{signed_detail["times"]["signed"]}</h1>', shown_signed)
        if coded:
            self.assertEqual(signed_detail['coded_document'], str(encounter.pk))
            self.assertIn(f'href="/#doc/{encounter.pk}"', shown_signed)
        else:
            self.assertIsNone(signed_detail['coded_document'])
            self.assertIn('A letter is not sent for coding.', shown_signed)
            self.assertNotIn('Sent for coding', shown_signed)
        # the audit rows name ids, never a word of the note or a typed field
        for event in house.AuditEvent.objects.filter(event__in=('dictation.signed', 'dictation.handed_off')):
            recorded = json.dumps(event.data)
            for word in ('ZZPATIENTZZ', NAME, PLACE, TYPED):
                self.assertNotIn(word, recorded)

    def test_a_replayed_colonoscopy_is_signed_shown_coded_and_printed_byte_for_byte(self):
        dictation, template, detail, page, body, answer = self.walk('colonoscopy')
        self.assertShownSignedCodedPrinted(dictation, template, detail, page, body, answer)
        signed = dm.NoteSignature.objects.get(dictation=dictation).text
        self.assertIn(TYPED, signed)  # the first flag's typed answer
        # a finding's fixed line, under its item (version 2: the jar is its own question, which takes Not applicable
        # alone; the walk presses the one fixed answer a question offers)
        self.assertIn('\n   Specimen jar: not applicable.\n', signed)
        self.assertIn('the record number is nine nine one.', signed)  # the identifier the doctor kept, as he chose

    def test_a_replayed_upper_endoscopy_signs_v1_d_26s_line_from_lane_ts_template(self):
        dictation, template, detail, page, body, answer = self.walk('upper_endoscopy')
        self.assertShownSignedCodedPrinted(dictation, template, detail, page, body, answer)
        line = template.sedation_elsewhere.line
        self.assertEqual(line, 'Moderate sedation: documented in the colonoscopy note of this session.')
        self.assertIn(line, page['lines'])
        self.assertIn(f'\n{line}\n', dm.NoteSignature.objects.get(dictation=dictation).text)


class TableSignPathTests(SignPathTests):
    """The same path for a note holding tables (lane B's B1; BUILD-PLAN 3.8, T5): drawn = signed = coded = printed, each
    row the page drew its one line in the signed and the coded text, and both files drawing it as a row of a real table
    whose cells are the review's (the module). The walk's template is vein.duplex@3, the table template lane T offers
    the vein practice (T9: nothing of the library is patched - until then this class put the made-up @4 fixture in it,
    whose tables vein.duplex@3's are word for word), and its replayed answer the made-up fixture's (table_answer, whose
    tables and facts are vein.duplex@3's), stored under the request lane T's stage builds for it (request.for_draft).
    Every lane is real."""
    SLUG = tables.CATEGORY
    TEMPLATE = ('vein.duplex', 3)
    test_a_replayed_colonoscopy_is_signed_shown_coded_and_printed_byte_for_byte = None
    test_a_replayed_upper_endoscopy_signs_v1_d_26s_line_from_lane_ts_template = None
    ROWS = [  # the fixture's three rows as their lines (tests/test_dictation_tables.py's ROW_1, ROW_2, PERFORATOR_ROW)
        'Vein and segment: Great saphenous vein at the junction; Diameter: six millimeters; Reflux: with reflux of two '
        'seconds',
        'Vein and segment: Mid thigh; Diameter: five millimeters; Reflux: no reflux',
        'Perforator and site: Perforator at the mid calf; Diameter: three millimeters; Reflux: with reflux']

    def replayed(self, name):
        """The table dictation in review: table_answer() replayed for TABLE_SEGMENTS in vein.duplex@3, written by lane
        T's stage."""
        self.assertEqual(name, 'table')
        self.assertIn(self.TEMPLATE, library.offered(self.SLUG))  # offered as released: no patch of the library
        template = library.load(*self.TEMPLATE)
        dictation = ds.dictation(self.membership, state=dm.Dictation.WRITING, template_id=template.id,
                                 template_version=template.version, now=NOW)
        dm.Dictation.objects.filter(pk=dictation.pk).update(template_sha256=template.sha256)
        dictation.refresh_from_db()
        text = ' '.join(tables.TABLE_SEGMENTS)
        transcript = dm.TranscriptVersion.objects.create(
            dictation=dictation, kind=dm.TranscriptVersion.DOCTOR, text=text, sha256=ds.sha(text), created_by=self.user,
            segments=[{'label': f'S{index}', 'text': each} for index, each in enumerate(tables.TABLE_SEGMENTS, 1)])
        request = note_request.for_draft(dictation, transcript, template)
        message = {'id': 'msg_synthetic_replay_table', 'type': 'message', 'role': 'assistant',
                   'model': note_request.NOTE_MODEL,
                   'content': [{'type': 'text', 'text': json.dumps(tables.tag(tables.table_answer()), ensure_ascii=False,
                                                                   separators=(',', ':'))}],
                   'stop_reason': 'end_turn', 'stop_sequence': None, 'usage': {'input_tokens': 0, 'output_tokens': 0}}
        (Path(settings.NOTE_REPLAY_DIR) / f'{request.sha256}.json').write_text(json.dumps(message), encoding='utf-8')
        # lane B's B6b (D828 (1)): the stage labels a table draft before it is stored - its read answered as true
        from tests import dictation_label_support as label_support
        label_support.store(template, label_support.segment_truth(tables.TABLE_SEGMENTS, tables.table_answer()))
        job = dm.DictationJob.objects.create(dictation=dictation, kind=dm.DictationJob.WRITE_NOTE,
                                             state=dm.DictationJob.RUNNING, params={}, requested_by=self.user)
        outcome = stage.write_note(job, now=NOW)
        self.assertEqual(outcome.state, dm.DictationJob.SUCCEEDED, outcome)
        dictation.refresh_from_db()
        self.assertEqual(dictation.state, dm.Dictation.REVIEW)
        self.table_checked(dictation, template, transcript)
        return dictation, template

    def test_a_replayed_table_note_is_signed_shown_coded_and_printed_byte_for_byte(self):
        dictation, template, detail, page, body, answer = self.walk('table')
        self.assertShownSignedCodedPrinted(dictation, template, detail, page, body, answer)
        rows = [line for line in detail['review']['lines'] if line['kind'] == 'row']
        self.assertEqual([line['text'] for line in rows], self.ROWS)
        # T8: the page drew the two tables as grids (drawn() holds every drawing to the review), each row's cells
        self.assertEqual(page['tables'], [
            {'titles': ['Vein and segment', 'Diameter', 'Reflux'], 'numbers': ['Row 1', 'Row 2'],
             'rows': [['Great saphenous vein at the junction', 'six millimeters', 'with reflux of two seconds'],
                      ['Mid thigh', 'five millimeters', 'no reflux']]},
            {'titles': ['Perforator and site', 'Diameter', 'Reflux'], 'numbers': ['Row 1'],
             'rows': [['Perforator at the mid calf', 'three millimeters', 'with reflux']]}])
        self.assertEqual(rows, [line for line in detail['review']['lines'] if line['text'] in self.ROWS])
        signed = dm.NoteSignature.objects.get(dictation=dictation).text
        for line in self.ROWS:
            self.assertIn(f'\n{line}\n', signed)
        files = {row.fmt: row for row in dm.NoteFile.objects.filter(signature__dictation=dictation)}
        # release 4.5 (the lead's D958): the files are named version 3, which prints a table with no bold run as
        # version 2 did
        self.assertEqual((files['pdf'].renderer_version, files['docx'].renderer_version),
                         ('note-pdf@3', 'note-docx@3'))
        tables_read = [part for part in self.word_paragraphs(self.downloaded(dictation, 'docx')) if isinstance(part, list)]
        self.assertEqual(tables_read, [
            [['Vein and segment', 'Diameter', 'Reflux'],
             ['Great saphenous vein at the junction', 'six millimeters', 'with reflux of two seconds'],
             ['Mid thigh', 'five millimeters', 'no reflux']],
            [['Perforator and site', 'Diameter', 'Reflux'],
             ['Perforator at the mid calf', 'three millimeters', 'with reflux']]])

    def test_t8_a_value_drawn_under_another_column_is_never_signed(self):
        """Lane B's T8 (BUILD-PLAN 3.7; N12) over the real payload of the table note, resolved and checked: the page
        reads each row line back from the grid it drew, so a drawing whose row holds a value under another column's
        title is not the note - the page's Sign says so and sends nothing, and nothing is signed."""
        dictation, _template = self.replayed('table')
        detail, page, _acts = self.resolve(dictation)
        detail, page = self.checked(dictation, detail, page)
        self.assertTrue(page['count']['signable'])
        line = next(at for at, each in enumerate(detail['review']['lines']) if each['text'] == self.ROWS[0])
        made = self.page(detail, {'kind': 'swap-cells', 'line': line, 'cells': [0, 1]})
        self.assertTrue(made['swapped'], 'the page drew the row as its cells')
        self.assertIsNone(made['drawn'], 'six millimeters under Vein and segment is not the note')
        self.assertEqual(made['requests'], [])
        self.assertEqual(made['error'], NOT_DRAWN)
        self.assertNothingSigned(dictation)
