"""Release 4.8: the model-words item's class rule on the anesthesia build's own fields (the lead's D1220; the owner's
rule D1148 - no customer may learn which AI vendor or model CPT Studio uses - as the item applies it, D1160 and D1171:
EVERY field the coding review writes, and everything CPT Studio writes, passes the vendor-name filter (customer.shown)
on every customer surface, while a quote that is the document's own words verbatim, a code, a value the block's
shapes hold and the practice's own data stay as written).

The anesthesia build's fields at the item's merge into it, and the one path each takes (tests/test_model_words.py
holds the item's own fields; these plant a vendor or model name in each anesthesia field as the coding review would
write it, and read every surface):

- a line's anesthesia details (customer.anesthesia_json, through anesthesia_shown): its physical status and its
  procedure's quote are the coding review's own text, through the filter; its kind, role and anesthetic are words of
  the contract, its segments HH:MM, its date a day of the calendar, its add-on a reader line's label and its minutes
  a whole number - fable.result.anesthesia_block reads nothing else - so they hold no name and are shown as read;
- the second check's details where they differ (second_check_anesthesia_json): the same reading and the same filter;
- CPT Studio's own reason a code row's reason opens with in an anesthesia round, then the coding review's (code_reason,
  studio_reason_shown);
- the round's notes (notes_json), among them what a block that does not read was written as (fable.result's
  ANESTHESIA_WRITTEN), and its questions (questions_json); a line's question, its quotes (release 4.7's rule) and its
  modifiers (the item's _modifiers), as on a line of any other round;
- every surface they reach: the page's API, record.json and the bundle, the practice export (its tables, its manifest
  - which carries the three anesthesia keys - and each document's files), the draft and approved PDFs (their
  anesthesia lines, physician_report._anesthesia_words) and the approved Excel file (columns O to R).

CMS's base units are CMS's numbers, never the coding review's words. Not routed here, by design: the procedure's quote
is never VERIFIED (no passage check reads it), so it is filtered like any quote of the coding review's that is not the
document's own words - the PDF and the Excel file never print it. Synthetic values in the code shape, never coding
advice; no real AI call."""
import io
import json
import tempfile
import zipfile
from datetime import date
from pathlib import Path

from django.test import Client, override_settings
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from studio import customer, jobs, models, record_bundle
from studio.fable import prompts, result
from studio.reference import cms_facts
from tests.support import coding as f
from tests.support import rounds as r
from tests.test_cms_facts import BaseUnitsMixin, CHECKER_ANES_BU, CodingPathCase, READER_ANES_BU
from tests.test_model_words import leaks  # the item's one list of names no customer surface may carry (NAMES)
from tests.test_physician_xlsx import cells_of, rows_of

# what the coding review writes, planted (each holds a name the filter replaces: test_the_plants_hold_names)
STATUS = 'P2 per Claude 3 Opus'                    # L1's physical status
PROCEDURE = 'Colonoscopy, as Gemini read the record'  # L1's procedure's quote
SECOND_STATUS = 'P3 per Anthropic'                 # the second check's stated physical status: it differs, so shown
SECOND_PROCEDURE = 'Colonoscopy, OpenAI read it'   # the second check's procedure's quote
UNREAD_STATUS = 'P1 per Fable'                     # L2's block, which does not read (its anesthetic: no contract word)
REASON = 'The anesthesia record, per Corti, documents the times.'  # L1's reason (the coding review's)
CHECK_REASON = 'The times match, as OpenAI read them.'  # the second check's reason on L1
QUESTION = 'Did Astra read a separate site?'       # L2's question and the round's
EVIDENCE = 'anesthesia per Claude notes'           # L1's quote: no passage holds it, so not the document's own words
MODIFIERS = ['QZ', 'per Gemini']                   # L1's modifiers (the item's DQR-2 on an anesthesia line)
STUDIO_NAME = ' (Claude)'  # planted after CPT Studio's own reason on L1: it writes none, and what any holds is filtered
PLANTS = (STATUS, PROCEDURE, SECOND_STATUS, SECOND_PROCEDURE, UNREAD_STATUS, REASON, CHECK_REASON, QUESTION, EVIDENCE,
          MODIFIERS[1], STUDIO_NAME)
# the document's own words (release 4.7: a quote verbatim inside a passage the API cited, on its page, shows as stored)
PASSAGE = 'Anesthesia record. Dr. Claude Martin, CRNA, gave monitored anesthesia care for a screening colonoscopy.'
DOCTOR = 'Dr. Claude Martin, CRNA, gave monitored anesthesia care'
ANSWER = 'Dr. Claude Martin was not medically directed.'  # the practice's own typed answer: never filtered


def planted_answers():
    """(reader, checker): the anesthesia round's two answers (tests/test_cms_facts.py's READER_ANES_BU and
    CHECKER_ANES_BU, codes 00812 and 00811) with a vendor or model name in each field the anesthesia build serves - L1
    a time line whose details the second check states otherwise (its minutes, so CPT Studio's own reason opens L1's,
    and its physical status and procedure), L2 a separate line whose block does not read."""
    reader, checker = json.loads(json.dumps(READER_ANES_BU)), json.loads(json.dumps(CHECKER_ANES_BU))
    first, second = reader['codes']
    first.update(reason=REASON, modifiers=list(MODIFIERS), evidence=[{'quote': EVIDENCE, 'page': 1}],
                 anesthesia=f.anesthesia(physical_status=STATUS, procedure=PROCEDURE))
    second.update(question=QUESTION, anesthesia={**f.anesthesia('separate', segments=(), minutes=None, mode='general',
                                                                physical_status=UNREAD_STATUS), 'mode': 'MAC'})
    reader['questions'] = [{'question': QUESTION, 'affects': ['00811']}]
    review = checker['reviews'][0]
    review.update(reason=CHECK_REASON, correct_modifiers=list(MODIFIERS),
                  correct_anesthesia=f.anesthesia(minutes=25, physical_status=SECOND_STATUS,
                                                  procedure=SECOND_PROCEDURE))
    return reader, checker


def text_of(name, data: bytes) -> str:
    """What a customer reads of one file: a PDF's text, an Excel file's parts, any other file as text - the
    synthetic upload (tests/support/coding.PDF_BYTES, no PDF a reader opens) as its bytes say."""
    if name.endswith('.pdf'):
        try:
            pages = PdfReader(io.BytesIO(data)).pages
        except PdfReadError:
            return data.decode('utf-8', errors='replace')
        return ' '.join(' '.join(page.extract_text() or '' for page in pages).split())
    if name.endswith('.xlsx'):
        with zipfile.ZipFile(io.BytesIO(data)) as book:
            return ' '.join(book.read(part).decode('utf-8') for part in book.namelist() if part.endswith('.xml'))
    return data.decode('utf-8', errors='replace')


@override_settings(EXPORT_LIMIT_PER_MEMBER=(10_000, 600), EXPORT_LIMIT_PER_WORKSPACE=(10_000, 3600))
class AnesthesiaModelWordsTests(BaseUnitsMixin, CodingPathCase):
    """An answered anesthesia round of a Medicare claim, its rows as combine gives them from planted_answers, its
    context as studio.jobs keeps one (tests/test_anesthesia_surfaces.py's ThroughTheApiTests.stored), read on every
    customer surface."""

    def setUp(self):
        super().setUp()
        self.load_all()
        self.load_base_units()
        category, _ = models.Category.objects.get_or_create(
            slug=f.ANESTHESIA, defaults={'name': 'Anesthesia', 'profiles_version': 'fable-coding@1'})
        self.anes = models.Workspace.objects.create(name='Synthetic anesthesia group', category=category)
        self.anes_user = f.member(self.anes, role=models.Membership.OWNER)
        self.client = Client()
        self.client.force_login(self.anes_user)
        self.membership = models.Membership.objects.get(user=self.anes_user, workspace=self.anes)

    def stored(self, *, citations=None, evidence=None):
        """(the encounter, its round): planted_answers combined as an answered anesthesia round - L1 needs review (the
        second check states its minutes otherwise) - with STUDIO_NAME after CPT Studio's reason on L1 and, when given,
        L1's evidence and the round's citations."""
        reader, checker = planted_answers()
        if evidence is not None:
            reader['codes'][0]['evidence'] = evidence
        out = result.combine(f.formed(reader, 'reader'), f.formed(checker, 'checker'), diagnoses=True, anesthesia=True,
                             answered=True, service_date=date(2026, 10, 5))
        first, second = out['codes']
        self.assertEqual((first['status'], first['studio_reason']),
                         ('needs_review', result.STATED_ANESTHESIA.format(fields='its minutes')))
        self.assertEqual(second['studio_reason'], result.ANESTHESIA_UNREAD)
        self.assertTrue(any(UNREAD_STATUS in problem for problem in out['problems']), out['problems'])
        first['studio_reason'] += STUDIO_NAME
        enc = f.encounter(self.anes, self.anes_user, service_date='2026-10-05', insurance='medicare')
        f.upload(enc, self.anes_user)
        round_ = r.write_round(enc, codes=out['codes'], questions=out['questions'], problems=out['problems'],
                               diagnoses=out['diagnoses'], citations=citations)
        context = {**round_.context, 'service_date': '2026-10-05', 'insurance': 'medicare', jobs.ICD10_KEY: 'checker',
                   jobs.ANESTHESIA_KEY: jobs.ANESTHESIA_MODE,
                   jobs.CMS_FACTS_KEY: cms_facts.context_entry(date(2026, 10, 5), 'medicare', anesthesia=True)}
        models.CodingRound.objects.filter(pk=round_.pk).update(context=context)
        round_.refresh_from_db()
        self.assertEqual(jobs.round_anesthesia(round_), jobs.ANESTHESIA_MODE)
        return enc, round_

    def detail(self, enc) -> dict:
        answer = self.client.get(f'/api/encounters/{enc.pk}')
        self.assertEqual(answer.status_code, 200)
        return answer.json()

    def made(self, enc, round_, kind, fmt) -> bytes:
        answer = self.client.post(f'/api/encounters/{enc.pk}/reports', data=json.dumps(
            {'kind': kind, 'fmt': fmt, 'round': round_.number}), content_type='application/json')
        self.assertIn(answer.status_code, (200, 201), answer.content)
        return bytes(models.ExportArtifact.objects.get(pk=answer.json()['id']).content)

    def approve_l1(self, enc, round_):
        models.CodeDecision.objects.create(encounter=enc, round=round_, line='L1', code=round_.codes[0]['code'],
                                           action=models.CodeDecision.APPROVE, reviewer=self.anes_user,
                                           reviewer_kind=self.anes_user.actor_kind)

    def assert_shown(self, block, status, procedure, minutes=27):
        """``block`` (a served anesthesia block) shows ``status`` and ``procedure`` through the filter, and every value
        the block's shapes hold as read (``minutes`` among them)."""
        self.assertEqual(block['physical_status'], customer.shown(status))
        self.assertEqual(block['procedure'], {'quote': customer.shown(procedure), 'page': 1})
        read = ('kind', 'role', 'add_on_to', 'date', 'segments', 'minutes', 'mode')
        self.assertEqual({key: block[key] for key in read},
                         {'kind': 'time', 'role': 'crna', 'add_on_to': None, 'date': '2026-10-05',
                          'segments': [{'start': '08:02', 'stop': '08:29'}], 'minutes': minutes, 'mode': 'mac'})

    def test_the_plants_hold_names(self):
        # each planted text is one the filter changes - so no test below passes because a plant holds no name - and
        # what it is shown as holds none
        for text in PLANTS:
            with self.subTest(text=text):
                self.assertNotEqual(customer.shown(text), text)
                self.assertTrue(leaks(text))
                self.assertEqual(leaks(customer.shown(text)), [])
        self.assertEqual(customer._modifiers(MODIFIERS), ['QZ', 'per the system'])

    def test_the_page_s_api_shows_every_anesthesia_field_through_the_filter(self):
        enc, _round = self.stored()
        payload = self.detail(enc)
        codes = {row['line']: row for row in payload['codes']}
        first, second = codes['L1'], codes['L2']
        self.assert_shown(first[prompts.ANESTHESIA_BLOCK], STATUS, PROCEDURE)
        self.assert_shown(first['second_check_anesthesia'], SECOND_STATUS, SECOND_PROCEDURE, 25)
        self.assertEqual(first['reason'], customer.shown(
            f"{result.STATED_ANESTHESIA.format(fields='its minutes')}{STUDIO_NAME} {REASON}"))
        self.assertEqual(first['second_check']['reason'], customer.shown(CHECK_REASON))
        self.assertEqual(first['modifiers'], ['QZ', 'per the system'])
        self.assertEqual(first['quotes'], [{'text': customer.shown(EVIDENCE), 'page': 1}])
        self.assertEqual(first['base_units'], 3)  # CMS's number
        self.assertIsNone(second[prompts.ANESTHESIA_BLOCK])  # its block did not read
        self.assertTrue(second['reason'].startswith(result.ANESTHESIA_UNREAD), second['reason'])
        self.assertEqual(second['question'], customer.shown(QUESTION))
        self.assertIn(customer.shown(QUESTION), [item['text'] for item in payload['questions']])
        written = [note for note in payload['notes'] if 'anesthesia details as written' in note]
        self.assertEqual(len(written), 1, payload['notes'])
        self.assertIn(customer.shown(UNREAD_STATUS), written[0])
        self.assertEqual(leaks(json.dumps(payload)), [])
        # the shipped scanner, as the walk reads the page: no hard rule catches a word (a soft hit is a word such as
        # 'provider', which the fixtures' sentences and a block written as JSON hold - never a vendor's or model's name)
        sc = r.scan_customer()
        hits = sc.scan_json(payload, sc.scan_context(sc.quotations(payload)))
        self.assertEqual([hit for hit in hits if hit['severity'] == 'hard'], [])

    def test_record_json_the_bundle_and_the_practice_export_carry_them_filtered(self):
        enc, round_ = self.stored()
        self.made(enc, round_, 'draft', 'pdf')  # the bundle and the export carry the latest report too
        record = record_bundle.record_json(enc, self.membership)
        for name, block in (('document', record['document']), ('round', record['rounds'][0])):
            with self.subTest(block=name):
                first = block['codes'][0]
                self.assert_shown(first[prompts.ANESTHESIA_BLOCK], STATUS, PROCEDURE)
                self.assert_shown(first['second_check_anesthesia'], SECOND_STATUS, SECOND_PROCEDURE, 25)
        self.assertEqual(leaks(json.dumps(record)), [])
        answer = self.client.get(f'/api/encounters/{enc.pk}/bundle')
        self.assertEqual(answer.status_code, 200)
        with zipfile.ZipFile(io.BytesIO(answer.content)) as bundle:
            names = bundle.namelist()
            self.assertIn('record.json', names)
            # the latest report, which prints L1's anesthesia line (so the leak check below reads it, not nothing)
            reports = [name for name in names if name.endswith('.pdf') and not name.startswith('original/')]
            self.assertEqual(len(reports), 1, names)
            self.assertIn(f'physical status {customer.shown(STATUS)}', text_of(reports[0], bundle.read(reports[0])))
            for name in names:
                with self.subTest(bundle=name):
                    self.assertEqual(leaks(text_of(name, bundle.read(name))), [])
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name) / 'export'
        record_bundle.export_practice(self.anes, root)
        files = sorted(path for path in root.rglob('*') if path.is_file())
        self.assertIn(root / 'manifest.json', files)
        manifest = json.loads((root / 'manifest.json').read_text(encoding='utf-8'))
        rows = [row for row in manifest.get('codes') or () if row.get('line') == 'L1']
        self.assertEqual(len(rows), 1, manifest.keys())
        self.assert_shown(rows[0][prompts.ANESTHESIA_BLOCK], STATUS, PROCEDURE)
        reports = [path for path in files if path.suffix == '.pdf' and 'original' not in path.parts]
        self.assertEqual(len(reports), 1, [str(path.relative_to(root)) for path in files])
        self.assertIn(f'physical status {customer.shown(STATUS)}', text_of(reports[0].name, reports[0].read_bytes()))
        for path in files:
            with self.subTest(export=str(path.relative_to(root))):
                self.assertEqual(leaks(text_of(path.name, path.read_bytes())), [])

    def test_the_pdfs_and_the_excel_file_print_them_filtered(self):
        enc, round_ = self.stored()
        draft = text_of('draft.pdf', self.made(enc, round_, 'draft', 'pdf'))
        for words in (f'physical status {customer.shown(STATUS)}', f'physical status {customer.shown(SECOND_STATUS)}',
                      customer.shown(REASON), 'export@5'):
            with self.subTest(words=words):
                self.assertIn(' '.join(words.split()), draft)
        self.assertEqual(leaks(draft), [])
        self.approve_l1(enc, round_)
        approved = text_of('approved.pdf', self.made(enc, round_, 'approved', 'pdf'))
        self.assertIn(' '.join(f'physical status {customer.shown(STATUS)}'.split()), approved)
        self.assertEqual(leaks(approved), [])
        book = self.made(enc, round_, 'approved', 'xlsx')
        row = rows_of(cells_of(book)['Approved codes'])[5]
        self.assertIn(f'physical status {customer.shown(STATUS)}', row['O'][1])
        self.assertIn(f'physical status {customer.shown(SECOND_STATUS)}', row['R'][1])
        self.assertEqual(leaks(text_of('approved.xlsx', book)), [])

    def test_the_document_s_own_words_and_the_practice_s_answers_stay_as_written(self):
        # a quote of L1 that is the document's own words, verbatim in a passage the API cited on its page, is shown as
        # stored (release 4.7), in the page's API and the PDF alike; the practice's typed answer is its own data
        enc, round_ = self.stored(citations={'_document': [{'text': PASSAGE, 'page': 1, 'source': 'reader'}]},
                                  evidence=[{'quote': DOCTOR, 'page': 1}])
        models.CodingAnswer.objects.create(encounter=enc, round=round_, question=QUESTION, answer=ANSWER,
                                           answered_by=self.anes_user)
        payload = self.detail(enc)
        first = payload['codes'][0]
        self.assertEqual(first['quotes'], [{'text': DOCTOR, 'page': 1}])
        self.assertIn(ANSWER, [item.get('answer') for item in payload['answers']])
        self.assert_shown(first[prompts.ANESTHESIA_BLOCK], STATUS, PROCEDURE)  # the coding review's words: filtered
        draft = text_of('draft.pdf', self.made(enc, round_, 'draft', 'pdf'))
        self.assertIn(' '.join(DOCTOR.split()), draft)
        self.assertEqual(leaks(draft.replace(' '.join(DOCTOR.split()), '').replace(' '.join(ANSWER.split()), '')), [])
        record = record_bundle.record_json(enc, self.membership)
        self.assertEqual(record['document']['codes'][0]['quotes'], [{'text': DOCTOR, 'page': 1}])
        self.assertEqual(leaks(json.dumps(record).replace(DOCTOR, '').replace(ANSWER, '')), [])
