"""The day of service from the first two reads (docs/foundation/rulings/2026-12-27-cpt-studio-date-by-agents.md): the
two questions the specialty check's reads A and B are asked of a document whose date of service nobody typed, and the
reading of the date's own answer (studio.fable.first_reading). Both long texts are pinned, by pins made from the
design's words and not from the module, and end with today's text of the read; the rest of each request is today's, and
the referee's request is today's whole. A reply that loses its form never mixes its two answers up: its date is read or
there is none, its verdict stands or its read is missing.

Then the round, through the shipped job path with the fake coder: who is asked and who is not (AskedTests); that a
document whose date settled is coded byte for byte like the same document with that date typed (SettledTests); that one
whose date did not settle is coded as a document with no date is, whichever guard refused it and whatever broke
(LeftOpenTests); that no read is paid for twice and the date is written once (OnceTests); and that the page, the reports
and the console say where the date came from (ShownTests). Synthetic data only; no real AI call."""
import copy
import datetime as dt
import functools
import hashlib
import json
import logging
import os
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.db import transaction
from django.test import SimpleTestCase, override_settings
from django.utils import timezone

from studio import audit, bulk, dates, jobs, models, operator, record_bundle, specialty, state
from studio.fable import BUSY
from studio.fable import client as fable_client
from studio.fable import document as fable_document
from studio.fable import first_reading as fr
from studio.fable import result as fable_result
from studio.fable import specialty as fs
from tests import test_cms_facts as cms
from tests import test_hcpcs_codes as drugs
from tests import test_request_identity as identity
from tests.support import bulk as pdfs
from tests.support import coding as f
from tests.support import rounds as r
from tests.test_code_year import short
from tests.test_specialty_check import CheckCase, failed, other, ours, raising
from tests.test_specialty_requests import ANESTHESIA_PRACTICE, GI_PRACTICE, ROOT, documents, git_blob_id, sha

Round, Encounter, AuditEvent = models.CodingRound, models.Encounter, models.AuditEvent

PRACTICES = {'gi': GI_PRACTICE, 'anesthesia': ANESTHESIA_PRACTICE}
READS = (fs.TEXT, fs.PAGES)
# the module's git blob, pinned here alone; it moves only in the commit that changes the module
BLOBS = {'studio/fable/first_reading.py': 'f30007346d66e26e071a5077b213578b9e93c05a'}
# sha256 of the long text of read A (TEXT) and of read B (PAGES), for a GI practice and an anesthesia practice. Each
# ends with today's text of that read (tests/test_specialty_requests.py pins those), so a pin moves with it too
TEXT_PINS = {
    ('gi', fs.TEXT): 'bc9d0a65f3946783f8467bb4a2878d5e283e8d6101e9692ef9a7578fe8c95e3e',
    ('gi', fs.PAGES): 'd2bde11c78dc2c362f6797ace9d3aefab28b3582fc5a97bab45aa2421192e328',
    ('anesthesia', fs.TEXT): '4c19a1cb17c7ea94087750f15334f40bb7f83962a2024ed2e677126f62359d9c',
    ('anesthesia', fs.PAGES): 'fe00b7f4ae8e7ddc95eb0c687da6b93fba458782dc02f640a465f367f6254b9a',
}
WORDS = 'Date of service: 12/14/2026'
DATES = {fs.TEXT: {'date': '2026-12-14', 'quote': WORDS, 'page': 1},
         fs.PAGES: {'date': '2026-12-14', 'words': WORDS, 'page': 1, 'where': 'the first line',
                    'event': 'the office visit', 'this_encounter': True}}
VERDICT = f.specialty_result('ours', practice=f.GI)


class TextTests(SimpleTestCase):
    def test_both_long_texts_are_pinned_and_end_with_todays(self):
        measured, added = {}, {}
        for name, practice in PRACTICES.items():
            for purpose in READS:
                told = fr.instruction(practice, purpose=purpose)
                today = fs.instruction(practice, cite=purpose == fs.TEXT)
                with self.subTest(practice=name, read=purpose):
                    self.assertTrue(told.endswith(f'\n\n{today}'))
                measured[(name, purpose)] = sha(told)
                added.setdefault(purpose, set()).add(told.removesuffix(today))
        self.assertEqual(measured, TEXT_PINS)
        # what stands before today's text is one text for every practice, as long as the design counted it
        self.assertEqual({purpose: [len(text) for text in texts] for purpose, texts in added.items()},
                         {fs.TEXT: [1_640], fs.PAGES: [1_435]})

    def test_the_question_of_the_date_is_the_bulk_uploads_but_for_one_sentence(self):
        for purpose, question in ((fs.TEXT, dates.INSTRUCTION), (fs.PAGES, dates.VIEWER_INSTRUCTION)):
            with self.subTest(read=purpose):
                asked = fr.DATE_QUESTIONS[purpose]
                lines = zip(question.split('\n'), asked.split('\n'), strict=True)
                [(old, new)] = [(old, new) for old, new in lines if old != new]
                self.assertIn('as one JSON block and nothing after it:', old)
                self.assertIn('rite the answer to this question as one JSON block:', new)
                # one answer ends the reply, and it is the verdict's, asked for by today's text
                self.assertNotIn('nothing after it', asked)
                self.assertEqual(fr.instruction(GI_PRACTICE, purpose=purpose).replace('\n', ' ')
                                 .count('nothing after it'), 1)

    def test_the_form_asked_for_is_the_form_that_is_read(self):
        for purpose in READS:
            with self.subTest(read=purpose):
                asked = fr.DATE_QUESTIONS[purpose]
                [block] = fable_result._fenced_blocks(asked)
                self.assertEqual(set(json.loads(asked[block.body:block.end])), fr.KEYS[purpose])
                none = asked[asked.index('{"date": null'):asked.rindex('}') + 1]
                self.assertEqual(json.loads(none), dict.fromkeys(fr.KEYS[purpose]))
        # no answer is read as another: three answers, three sets of keys
        self.assertEqual(len({*map(frozenset, fr.KEYS.values()), frozenset(fs.KEYS)}), 3)


class RequestTests(SimpleTestCase):
    def test_everything_but_the_question_is_todays(self):
        for kind, document in documents().items():
            for name, practice in PRACTICES.items():
                for purpose in READS:
                    for given in ({'effort': 'high'}, {'effort': 'low', 'model': 'claude-opus-5-6'}):
                        with self.subTest(document=kind, practice=name, read=purpose, **given):
                            made = fr.request(document, purpose=purpose, practice=practice, **given)
                            today = fs.request(document, purpose=purpose, practice=practice, **given)
                            told = [copy.deepcopy(today.params), copy.deepcopy(today.stored)]
                            for body in told:
                                body['messages'][0]['content'][1]['text'] = fr.instruction(practice, purpose=purpose)
                            self.assertEqual([made.params, made.stored], told)
                            self.assertEqual(made.attempts, today.attempts)
                            # a request of its own, found again by its own identity and never by today's
                            self.assertEqual(made.sha256,
                                             hashlib.sha256(fable_client.canonical(made.stored)).hexdigest())
                            self.assertNotEqual(made.sha256, today.sha256)

    def test_the_referee_is_told_of_no_date(self):
        told = {'purpose': fs.REFEREE, 'practice': GI_PRACTICE, 'effort': 'high', 'model': 'claude-opus-5-6',
                'a': fs.Read(verdict='ours', practice_slug=f.GI), 'b': fs.Read(verdict='unsure')}
        for kind, document in documents().items():
            with self.subTest(document=kind):
                self.assertEqual(fr.request(document, **told), fs.request(document, **told))
        with self.assertRaises(ValueError):
            fr.request(document, purpose='reader', practice=GI_PRACTICE, effort='high')


class ModuleTests(SimpleTestCase):
    def test_importing_it_loads_no_django(self):  # nor the SDK: tests/test_web_process.py
        step = 'import sys, studio.fable.first_reading; print("django" in sys.modules)'
        done = subprocess.run([sys.executable, '-B', '-c', step], cwd=ROOT, env=dict(os.environ), capture_output=True,
                              check=True)
        self.assertEqual(done.stdout.decode().strip(), 'False')

    def test_the_modules_blob_is_pinned(self):
        for path, blob in BLOBS.items():
            with self.subTest(path=path):
                self.assertEqual(git_blob_id((ROOT / path).read_bytes()), blob)
        try:
            prefix = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', '--show-prefix'], capture_output=True,
                                    check=False)
        except FileNotFoundError:
            self.skipTest('no git here (the image has no .git); the file on disk is checked above')
        if prefix.returncode != 0 or prefix.stdout.decode().strip() != 'cpt-studio/':
            self.skipTest('not a git checkout of the repository; the file on disk is checked above')
        listed = subprocess.run(['git', '-C', str(ROOT), 'ls-tree', '--full-name', 'HEAD', '--', *BLOBS],
                                capture_output=True, check=True).stdout.decode()
        found = {line.split('\t', 1)[1].removeprefix('cpt-studio/'): line.split()[2] for line in listed.splitlines()}
        self.assertEqual(found, BLOBS)


def fence(value, *, closed=True) -> str:
    """``value`` - an object, or text as written - in a fenced block of its own."""
    return f'```json\n{value if isinstance(value, str) else json.dumps(value)}\n' + ('```\n' if closed else '')


def replies(purpose) -> dict:
    """{what became of a reply's form: (the reply, whether its date is read, whether its verdict stands)}."""
    day, written = DATES[purpose], json.dumps(DATES[purpose])
    date, verdict = f'It says: {WORDS}.\n{fence(day)}', f'\nAn office visit for reflux.\n{fence(VERDICT)}'
    other = DATES[fs.PAGES if purpose == fs.TEXT else fs.TEXT]
    return {
        'both, as asked': (date + verdict, True, True),
        'both, the last fence open': (date + fence(VERDICT, closed=False), True, True),
        'a third block between them': (date + fence({'names': []}) + verdict, True, True),
        # a slip in the date is no date, and never touches the verdict
        'no date block': (verdict, False, True),
        'the date outside a fence': (written + verdict, False, True),
        'a date block cut short': (fence(written[:-9]) + verdict, False, True),
        'a date block with a comma too many': (fence(f'{written[:-1]},}}') + verdict, False, True),
        'a date block with its date twice': (fence('{"date": "2026-12-10", ' + written[1:]) + verdict, False, True),
        'the date block twice': (date + date + verdict, False, True),
        'two date blocks of two dates': (date + fence({**day, 'date': '2026-12-10'}) + verdict, False, True),
        'a key more': (fence({**day, 'sure': True}) + verdict, False, True),
        'a key less': (fence({key: value for key, value in day.items() if key != 'page'}) + verdict, False, True),
        "the other read's keys": (fence(other) + verdict, False, True),
        'the date block in a list': (fence([day]) + verdict, False, True),
        # a reply that does not end with the verdict's own block gives no verdict: the read is missing
        'the date block last': (verdict + date, True, False),
        'the date block last, its fence open': (verdict + fence(day, closed=False), True, False),
        'the date last, outside a fence': (verdict + written, False, False),
        'the date block first, its fence open': (fence(day, closed=False) + verdict, False, False),
        'one block for both': (fence({**day, **VERDICT}), False, False),
        'one block for both, each its own object': (fence(f'{written}\n{json.dumps(VERDICT)}'), False, False),
    }


class ReplyTests(SimpleTestCase):
    def test_the_date_is_read_or_there_is_none_and_the_verdict_stands_or_its_read_is_missing(self):
        document = documents()['pdf']
        for purpose, read in ((fs.TEXT, dates.read_answer), (fs.PAGES, dates.read_view)):
            shown = fs.variant(document, citations=purpose == fs.TEXT)
            for name, (reply, dated, judged) in replies(purpose).items():
                with self.subTest(read=purpose, reply=name):
                    message = f.message([f.text_block(reply)])
                    self.assertEqual(read(fr.date_block(message, purpose)), DATES[purpose] if dated else {})
                    found = fs.read_answer(message, purpose=purpose, practice_slugs=[f.GI], document=shown)
                    self.assertEqual((found.verdict, found.practice_slug, found.why),
                                     (fs.OURS, f.GI, '') if judged else (None, None, fs.SHAPE))

    def test_a_read_that_found_no_date_says_so_in_the_same_form(self):
        for purpose, read in ((fs.TEXT, dates.read_answer), (fs.PAGES, dates.read_view)):
            with self.subTest(read=purpose):
                none = dict.fromkeys(fr.KEYS[purpose])
                message = f.message([f.text_block(fence(none) + fence(VERDICT))])
                self.assertEqual(read(fr.date_block(message, purpose)), none)

    def test_the_dates_own_guards_take_the_block_with_the_citations_of_the_whole_reply(self):
        day = dt.date(2027, 1, 5)

        def settled(citations):
            said = f.message([f.text_block('It says: '), f.text_block(WORDS, citations),
                              f.text_block(f'.\n{fence(DATES[fs.TEXT])}{fence(VERDICT)}')])
            seen = f.message([f.text_block(fence(DATES[fs.PAGES]) + fence(VERDICT))])
            first = dates.verify(dates.read_answer(fr.date_block(said, fs.TEXT)), said, {}, today=day)
            second = dates.check_view(dates.read_view(fr.date_block(seen, fs.PAGES)), {}, today=day)
            return dates.agreed(first, second, today=day, uploaded=day), first['reason']
        self.assertEqual(settled([f.specialty_citation(f'{WORDS} Provider: A. Synthetic, MD')]), ('2026-12-14', None))
        self.assertEqual(settled(None), (None, 'quote_not_found'))  # the model's own words prove nothing


# --- the round: who is asked, what settles, and what the coders are then told -----------------------------------------

ASKED, CODERS = ['specialty_text', 'specialty_pages'], ['reader', 'checker']
DAY = '2026-12-14'
UPLOADED = dt.datetime(2027, 1, 5, 12, tzinfo=dt.timezone.utc)  # when every document below was uploaded
# a day of each time a round is told other things: before the first installed list of diagnosis codes, before the first
# sheet, the late sheet with the third and with the fourth quarter's files, and the sheet of 2027 - and the first and
# the last day that settle for that upload
DAYS = ('2025-01-05', '2025-06-15', '2026-06-15', '2026-08-10', DAY, '2027-01-04', '2027-01-06')
NOTE = f'SYNTHETIC OFFICE NOTE\n{WORDS}\nProcedure: colonoscopy to the cecum.\n'
FILES = {'pdf': {}, 'txt': {'data': NOTE.encode(), 'filename': 'synthetic-note.txt', 'media_type': 'text/plain'},
         'docx': {'data': b'PK synthetic', 'filename': 'synthetic-note.docx', 'media_type': fable_document.DOCX}}


def says(purpose, day=DAY, *, cited=WORDS, text=None, verdict=VERDICT, **changes):
    """A read's reply: the ``day`` it found - with the same words whatever the day, as no code reads them for a date -,
    read A's words cited (in ``text``, the document's own, or on page 1 of a PDF), then its verdict. ``changes``: to the
    date's own answer."""
    cites = [f.specialty_citation(cited, text=text)] if cited and purpose == fs.TEXT else None
    return f.succeeded(f.message([
        f.text_block('It says: '), f.text_block(WORDS, cites),
        f.text_block(f'.\n{fence({**DATES[purpose], "date": day, **changes})}{fence(verdict)}')]))


@override_settings(ICD10='checker', AUTO_ANSWER='off', CMS_FACTS='checker', FEATURE_SPECIALTIES=('all',))
class DateCase(drugs.CodesMixin, cms.BaseUnitsMixin, CheckCase):
    """Documents coded through the shipped job path, with the files installed that a date of service chooses among:
    Medicare's tables of two quarters and its base units, CMS's code files of two, and two releases of the diagnosis
    codes."""

    def setUp(self):
        super().setUp()
        self.load_all()
        self.load_base_units()
        self.load_codes()
        self.load_october()
        identity.install_pinned_releases_with_a_delta()
        patcher = mock.patch.object(fable_document, 'convert_docx', return_value=f.PDF_BYTES)
        patcher.start()
        self.addCleanup(patcher.stop)

    def made(self, kind='pdf', *, ws=None, insurance='medicare', **values):
        """A document uploaded on UPLOADED, ``values`` among what is kept of its upload, its round 1 queued."""
        ws, by = (self.ws, self.reviewer) if ws is None else (ws, f.member(ws))
        enc = f.encounter(ws, by, insurance=insurance)
        Encounter.objects.filter(pk=enc.pk).update(created_at=UPLOADED, user_values={**enc.user_values, **values})
        enc.refresh_from_db()
        revision = f.paste(enc, by, text=NOTE) if kind == 'paste' else f.upload(enc, by, **FILES[kind])
        jobs.start_round(enc, revision, Round.UPLOAD, by)
        return enc

    def coded(self, enc, a=None, b=None, c=None, **others):
        """The queued round of ``enc`` run, its reads answered ``a``, ``b`` and ``c``: (the round, the fake coder). What
        it logs holds no date and no word of the document."""
        reader, checker = ((cms.READER_ANES_BU, cms.CHECKER_ANES_BU) if enc.workspace.category.slug == f.ANESTHESIA
                           else (drugs.READER, drugs.CHECKER))
        fake = self.use(f.FakeCoder(**{'reader': f.succeeded(r.dx_reader_message(reader)),
                                       'checker': f.succeeded(r.dx_checker_message(checker)),
                                       'specialty_text': a, 'specialty_pages': b, 'specialty_ref': c, **others}))
        with self.assertLogs('studio', 'DEBUG') as logged:
            logging.getLogger('studio').debug('a round is run')
            self.run_next()
        for record in logged.records:
            self.assertNotRegex(record.getMessage(), r'[0-9]{4}-[0-9]{2}-[0-9]{2}|[0-9]/[0-9]|Date of service')
        return self.round_of(enc), fake

    def sent(self, fake):
        """What each of the two coders was sent."""
        return {role: short(request.params) for role, request in fake.calls if role in CODERS}

    def typed(self, day=DAY, kind='pdf', **kwargs):
        """(the round, what its coders were sent) of a document with the date ``day`` typed at its upload, or none."""
        with override_settings(SPECIALTY_CHECK='off'):
            round_, fake = self.coded(self.made(kind, **({'service_date': day} if day else {}), **kwargs))
        self.assertEqual(round_.state, Round.DONE)
        return round_, self.sent(fake)

    def kept(self, enc) -> tuple:
        """(what ``enc`` keeps of its upload, the words of its date on the trail, the rows that a date was read). The
        check's rows hold nothing else that is new, and that a date was read is no person's act."""
        rows = AuditEvent.objects.filter(encounter=enc).order_by('created_at', 'pk')
        checked, read = rows.filter(event='specialty.checked'), rows.filter(event=bulk.READ_EVENT)
        for row in checked:
            self.assertLessEqual(set(row.data), {'round', 'outcome', 'settled_by', 'mode', 'practice', 'found', 'date'})
        self.assertFalse(read.exclude(actor=None).exists())
        return (Encounter.objects.get(pk=enc.pk).user_values, [row.data.get('date') for row in checked],
                [row.data for row in read])

    def assert_settled(self, enc, day=DAY, word='settled', **read):
        """``enc`` keeps ``day`` and where it was read, once; the trail names no day and no word of the document."""
        values, words, rows = self.kept(enc)
        record = values.pop(bulk.DATE_READ_KEY)
        self.assertEqual((values, words), ({'insurance': 'medicare', 'service_date': day}, [word]))
        runs = {key: str(models.ProviderRun.objects.get(encounter=enc, purpose=purpose, state='succeeded').pk)
                for key, purpose in (('a', fs.TEXT), ('b', fs.PAGES))}
        self.assertTrue(dt.datetime.fromisoformat(record.pop('at')).tzinfo)
        self.assertEqual(record, {'source': bulk.AGREED, 'reads': ['a', 'b'], 'quote': WORDS, 'page': 1, 'runs': runs,
                                  **read})
        self.assertEqual(rows, [{'source': bulk.AGREED, 'reads': ['a', 'b'], 'runs': sorted(runs.values())}])

    def assert_left_open(self, enc, round_, word, values=None):
        """``enc`` keeps what its upload gave (``values``) and its round what it was made with; the trail says why."""
        self.assertEqual(self.kept(enc), (values or {'insurance': 'medicare'}, [word], []))
        self.assertIsNone(round_.context['service_date'])


class AskedTests(DateCase):
    def test_a_typed_date_a_bulk_file_and_icd_10_off_are_asked_and_kept_as_today(self):
        batch = {jobs.BATCH_KEY: str(uuid.uuid4()), bulk.DATE_READ_KEY: {'source': bulk.AGREED, 'quote': WORDS}}
        cases = [(kind, {'service_date': DAY}, 'checker') for kind in (*FILES, 'paste')]
        cases += [('pdf', {'service_date': DAY, **batch}, 'checker'), ('pdf', {}, 'off')]
        for kind, values, icd10 in cases:
            with (self.subTest(kind, icd10=icd10, values=sorted(values)),
                  mock.patch.object(specialty, 'first_reading', None)):  # whatever would read it fails the round
                with override_settings(ICD10=icd10):  # as its round was made, whatever the switch says once it is coded
                    enc = self.made(kind, **values)
                before = self.round_of(enc).context
                round_, fake = self.coded(enc, ours(), ours())
                self.assertEqual((round_.state, fake.roles()), (Round.DONE, [*ASKED, *CODERS]))
                document = fable_document.prepare(round_.revision)
                self.assertEqual([request.sha256 for _, request in fake.calls[:2]], [fs.request(
                    document, purpose=purpose, practice=GI_PRACTICE, effort=settings.SPECIALTY_CHECK_EFFORT,
                    model=settings.MODEL_SPECIALTY).sha256 for purpose in READS])
                self.assertEqual((round_.context, self.kept(enc)), (before, (enc.user_values, [None], [])))
                row = AuditEvent.objects.get(encounter=enc, event='specialty.checked')
                self.assertNotIn('date', row.data)
                self.assertEqual(self.page(enc)['date_read'] is None, jobs.BATCH_KEY not in values)

    def test_an_undated_document_is_asked_both_questions_and_its_referee_what_it_is_asked_today(self):
        enc = self.made()
        round_, fake = self.coded(enc, says(fs.TEXT), says(fs.PAGES, verdict=f.specialty_result('unsure')),
                                  ours(sure=True))
        self.assertEqual(fake.roles(), [*ASKED, 'specialty_ref', *CODERS])
        document = fable_document.prepare(round_.revision)
        told = {'practice': GI_PRACTICE, 'effort': settings.SPECIALTY_CHECK_EFFORT, 'model': settings.MODEL_SPECIALTY}
        self.assertEqual([request.sha256 for _, request in fake.calls[:3]], [
            *(fr.request(document, purpose=purpose, **told).sha256 for purpose in READS),
            fs.request(document, purpose=fs.REFEREE, a=fs.Read(verdict='ours', practice_slug=f.GI),
                       b=fs.Read(verdict='unsure'), **told).sha256])
        self.assert_settled(enc)


class SettledTests(DateCase):
    def test_a_settled_document_is_coded_byte_for_byte_like_the_same_with_that_date_typed(self):
        anesthesia = f.workspace('Synthetic anesthesia group', slug=f.ANESTHESIA)
        with (tempfile.TemporaryDirectory() as folder, override_settings(STATE_DIR=Path(folder)),
              identity.installed_archive()):
            for ws, day in (*((self.ws, day) for day in DAYS), (anesthesia, DAY)):
                verdict = f.specialty_result('ours', practice=ws.category.slug)
                with self.subTest(practice=ws.category.slug, day=day):
                    enc = self.made(ws=ws)
                    round_, fake = self.coded(enc, *(says(purpose, day, verdict=verdict) for purpose in READS))
                    self.assertEqual((round_.state, fake.roles()), (Round.DONE, [*ASKED, *CODERS]))
                    self.assert_settled(enc, day)
                    typed, sent = self.typed(day, ws=ws)
                    self.assertEqual(self.sent(fake), sent)
                    self.assertEqual([(done.context, done.codes, done.diagnoses, done.questions) for done in (round_,)],
                                     [(typed.context, typed.codes, typed.diagnoses, typed.questions)])
                    # whatever a round keeps by its date, a key added later included
                    self.assertEqual(round_.context, jobs.context_snapshot(Encounter.objects.get(pk=enc.pk)))

    def test_a_round_given_its_date_keeps_what_one_made_with_it_keeps(self):
        for slug in (f.GI, f.ANESTHESIA):
            ws = f.workspace(f'Synthetic {slug} practice', slug=slug)
            for insurance in ('medicare', 'commercial', None):
                enc = f.encounter(ws, f.member(ws), insurance=insurance)
                for facts in ('checker', 'off'):
                    with self.subTest(practice=slug, insurance=insurance, facts=facts), override_settings(
                            CMS_FACTS=facts):
                        round_ = Round(encounter=enc, context=jobs.context_snapshot(enc))
                        for day in DAYS:
                            enc.user_values['service_date'] = day
                            with override_settings(CMS_FACTS='off', ICD10='off'):  # its own modes, never the live ones
                                given = jobs.dated_context(round_, day)
                            self.assertEqual(given, jobs.context_snapshot(enc), day)
                        del enc.user_values['service_date']
                        self.assertEqual(round_.context, jobs.context_snapshot(enc), 'the round itself is not touched')

    def test_every_later_round_of_the_document_is_made_with_the_date(self):
        knee = f.specialty_result('other', other=f.ORTHOPEDICS, quote=WORDS, page=1)
        typed, sent = self.typed()
        enc = self.made()
        round_, fake = self.coded(enc, *(says(purpose, verdict=knee) for purpose in READS))
        self.assertEqual((fake.roles(), round_.failure_kind), (ASKED, state.SPECIALTY_STOP))
        self.assert_settled(enc)
        for step, answers in (('Code it', {'reader': failed(BUSY, 529, 'overloaded_error')}), ('Retry', {})):
            with self.subTest(step):
                self.assertEqual(self.post(enc, 'retry').status_code, 201)
                round_, fake = self.coded(enc, **answers)  # no read of the check is answered: none is sent
                self.assertEqual((round_.context, self.sent(fake)), (
                    typed.context, {role: sent[role] for role in fake.roles()}))
        self.assertEqual((round_.number, round_.state), (3, Round.DONE))
        with transaction.atomic():
            automatic = jobs._queue_automatic_round(models.Job.objects.filter(encounter=enc).latest('created_at'),
                                                    round_, jobs._locked(enc))
        self.assertEqual(automatic.context, typed.context)
        self.assert_settled(enc)


class LeftOpenTests(DateCase):
    def test_whichever_guard_refuses_the_date_the_document_is_coded_as_one_with_none(self):
        a, b = functools.partial(says, fs.TEXT), functools.partial(says, fs.PAGES)
        nothing = [says(purpose, **dict.fromkeys(fr.KEYS[purpose])) for purpose in READS]
        _, undated = self.typed(None)
        for name, first, second, word in (
                ('read A found none', nothing[0], b(), 'none'),
                ('read B found none', a(), nothing[1], 'none'),
                ('read A gave no date block', ours(), b(), 'none'),
                ('read B gave no date block', a(), ours(), 'none'),
                ('no real day', a(day='2026-02-30'), b(day='2026-02-30'), 'none'),
                ('two days after the upload', a(day='2027-01-07'), b(day='2027-01-07'), 'refused'),
                ('two days', a(), b(day='2026-12-10'), 'apart'),
                ("the next visit's day", a(), b(day='2027-03-14'), 'apart'),
                ('words the document does not hold', a(cited=None), b(), 'refused'),
                ('words cut short', a(quote=WORDS[:-2]), b(), 'refused'),
                ('no words of read A', a(quote=None), b(), 'refused'),
                ('no words of read B', a(), b(words=None), 'refused'),
                ('no page', a(), b(page=None), 'refused'),
                ('no place on it', a(), b(where=None), 'refused'),
                ("another encounter's day", a(), b(this_encounter=False), 'refused'),
                ('not said to be this one', a(), b(this_encounter=None), 'refused'),
                ('two years and a day before the upload', a(day='2025-01-04'), b(day='2025-01-04'), 'refused'),
                ('a day of 1999', a(day='1999-05-01'), b(day='1999-05-01'), 'refused')):
            with self.subTest(name):
                enc = self.made()
                round_, fake = self.coded(enc, first, second)
                self.assertEqual((round_.state, fake.roles()), (Round.DONE, [*ASKED, *CODERS]))
                self.assert_left_open(enc, round_, word)
                self.assertEqual(self.sent(fake), undated)
        # a page the document has, and one it has not: its round's page check counted one
        with mock.patch.dict(FILES, {'one page': {'data': pdfs.note('SYNTHETIC OFFICE NOTE', WORDS)}}):
            for page, word in ((1, 'settled'), (2, 'refused')):
                with self.subTest(page=page):
                    enc = self.made('one page')
                    round_, _fake = self.coded(enc, a(), b(page=page))
                    self.assertEqual((round_.page_facts['pages'], self.kept(enc)[1]), (1, [word]))

    def test_an_error_at_any_step_codes_the_document_as_one_with_none(self):
        def lost(function, after):
            """``function``, but a call from _keep_date itself fails: before it does its work, or ``after``."""
            def called(*args, **kwargs):
                ends = '_keep_date' in sys._getframe(1).f_code.co_qualname
                if ends and not after:
                    raise RuntimeError(WORDS)
                value = function(*args, **kwargs)
                if ends:
                    raise RuntimeError(WORDS)
                return value
            return called
        _, undated = self.typed(None)
        for module, name in ((jobs, 'stored_message'), (dates, 'today_utc'), (fr, 'date_block'), (dates, 'read_answer'),
                             (dates, 'verify'), (dates, 'read_view'), (dates, 'check_view'), (dates, 'agreed'),
                             (jobs, '_locked'), (jobs, '_reused'), (audit, 'record'), (jobs, 'dated_context'),
                             (jobs, '_update_round')):
            for after in (False, True):
                with self.subTest(name, after=after):
                    enc = self.made()
                    with (mock.patch.object(module, name, lost(getattr(module, name), after)),
                          self.assertLogs('studio.specialty', 'ERROR') as logged):
                        round_, fake = self.coded(enc, says(fs.TEXT), says(fs.PAGES))
                    self.assertEqual((round_.state, fake.roles()), (Round.DONE, [*ASKED, *CODERS]))
                    self.assert_left_open(enc, round_, 'error')
                    self.assertEqual(self.sent(fake), undated)  # the round in memory is the one in the database
                    self.assertEqual([record.getMessage() for record in logged.records], [
                        f'round {round_.pk}: its date of service was not kept (RuntimeError)'])

    def test_nothing_is_written_over_a_date_or_into_a_document_that_is_gone(self):
        given = {'insurance': 'medicare', 'service_date': '2026-12-10'}
        corrected = {'insurance': 'medicare', jobs.CORRECTED_DATE_KEY: '2026-12-10'}
        lock, keep = jobs._locked, specialty._keep_date
        for name, change in (('a date given', {'user_values': given}), ('a correction', {'user_values': corrected}),
                             ('destroyed', {'destroyed_at': timezone.now()})):
            for when in ('while read B is out', 'just before the lock'):
                with self.subTest(name, when=when):
                    enc = self.made()

                    def read_b(request):
                        if when == 'while read B is out':
                            Encounter.objects.filter(pk=enc.pk).update(**change)
                        return says(fs.PAGES)

                    def locked(encounter):
                        if when == 'just before the lock':
                            Encounter.objects.filter(pk=enc.pk).update(**change)
                        return lock(encounter)

                    def kept(*args):
                        with mock.patch.object(jobs, '_locked', locked):  # the lock the date is kept under, no other
                            return keep(*args)
                    with mock.patch.object(specialty, '_keep_date', kept):
                        round_, _fake = self.coded(enc, says(fs.TEXT), read_b)
                    self.assert_left_open(enc, round_, 'stands', change.get('user_values'))

    def test_a_date_never_reaches_a_round_whose_first_coder_was_paid_without_it(self):
        enc = self.made()

        def reader_then_stop(request):
            jobs.stop_encounter(enc, self.reviewer)
            return f.succeeded(r.dx_reader_message(drugs.READER))
        # an earlier release's pass under the switch's record: it asked for no date, and its coder was paid
        with override_settings(SPECIALTY_CHECK='record'), mock.patch.object(specialty, '_asks_date',
                                                                            return_value=False):
            _, first = self.coded(enc, other(), other(cited=False), reader=reader_then_stop)
        self.assertEqual(first.roles(), [*ASKED, 'reader'])
        self.assertEqual(self.post(enc, 'resume').status_code, 201)
        round_, fake = self.coded(enc, says(fs.TEXT), says(fs.PAGES))
        self.assertEqual((round_.state, fake.roles()), (Round.DONE, [*ASKED, 'checker']))
        self.assertEqual(self.kept(enc), ({'insurance': 'medicare'}, [None, 'stands'], []))
        self.assertEqual(self.sent(fake)['checker'], self.typed(None)[1]['checker'])


class OnceTests(DateCase):
    def test_a_stop_during_either_read_asks_each_once_and_settles_once(self):
        for stopped in READS:
            with self.subTest(stopped=stopped):
                enc = self.made()

                def reply(purpose):
                    def answer(request):
                        if purpose == stopped:
                            jobs.stop_encounter(enc, self.reviewer)
                        return says(purpose)
                    return answer
                round_, fake = self.coded(enc, reply(fs.TEXT), reply(fs.PAGES))
                self.assertEqual(round_.state, Round.CANCELLED)
                self.assertEqual(self.post(enc, 'resume').status_code, 201)
                round_, again = self.coded(enc, says(fs.TEXT), says(fs.PAGES))
                self.assertEqual((round_.state, fake.roles() + again.roles()), (Round.DONE, [*ASKED, *CODERS]))
                self.assert_settled(enc)
                self.assertEqual(self.sent(again), self.typed()[1])

    def test_a_worker_lost_between_the_date_and_the_record_asks_nothing_again(self):
        enc, real = self.made(), jobs._update_round

        def lost(round_, **fields):
            if 'specialty_check' in fields:
                raise cms._Crash()
            real(round_, **fields)
        with mock.patch.object(jobs, '_update_round', lost), self.assertRaises(cms._Crash):
            self.coded(enc, says(fs.TEXT), says(fs.PAGES))
        self.assertEqual((self.round_of(enc).context['service_date'], self.kept(enc)[1]), (DAY, []))
        jobs.mark_stale(startup=True)
        self.assertEqual(self.post(enc, 'resume').status_code, 201)
        round_, fake = self.coded(enc)  # no read is answered: both are found again, by the question they were asked
        self.assertEqual((round_.state, fake.roles()), (Round.DONE, CODERS))
        self.assert_settled(enc, word='stands')
        self.assertEqual(self.sent(fake), self.typed()[1])

    def test_a_pass_that_finds_the_date_given_by_another_of_its_round_goes_on_with_it(self):
        enc = self.made()

        def another(request):
            Encounter.objects.filter(pk=enc.pk).update(user_values={**enc.user_values, 'service_date': DAY})
            jobs._update_round(self.round_of(enc), context=jobs.dated_context(self.round_of(enc), DAY))
            return says(fs.PAGES)
        _round, fake = self.coded(enc, says(fs.TEXT), another)
        self.assertEqual(self.kept(enc)[1], ['stands'])
        self.assertEqual(self.sent(fake), self.typed()[1])

    def test_a_retry_asks_only_what_was_not_paid(self):
        enc = self.made()
        round_, fake = self.coded(enc, says(fs.TEXT), failed(BUSY, 529, 'overloaded_error'))
        self.assertEqual((round_.failure_kind, self.kept(enc)), (BUSY, ({'insurance': 'medicare'}, [], [])))
        self.assertEqual(self.post(enc, 'retry').status_code, 201)
        round_, again = self.coded(enc, None, says(fs.PAGES), reader=failed(BUSY, 529, 'overloaded_error'))
        self.assertEqual((round_.failure_kind, again.roles()), (BUSY, [fs.PAGES, 'reader']))
        self.assertEqual(self.post(enc, 'retry').status_code, 201)
        round_, last = self.coded(enc)  # the check passed and is not made again; the date it read is this round's too
        self.assertEqual((round_.number, round_.state, last.roles()), (3, Round.DONE, CODERS))
        self.assert_settled(enc)
        self.assertEqual(self.sent(last), self.typed()[1])

    def test_a_read_of_unknown_end_is_no_answer_and_is_never_sent_again(self):
        _, undated = self.typed(None)
        cut = f.succeeded({**says(fs.TEXT).message, 'stop_reason': 'max_tokens'})  # its date whole, its reply not
        for name, a, b in (('read A', raising(), says(fs.PAGES)), ('read B', says(fs.TEXT), raising()),
                           ('read A cut off', cut, says(fs.PAGES))):
            with self.subTest(name):
                enc = self.made()
                round_, fake = self.coded(enc, a, b, ours(sure=True), reader=failed(BUSY, 529, 'overloaded_error'))
                self.assertEqual(fake.roles(), [*ASKED, 'specialty_ref', 'reader'])
                self.assertEqual(self.post(enc, 'retry').status_code, 201)
                round_, again = self.coded(enc)
                self.assertEqual((round_.state, again.roles()), (Round.DONE, CODERS))
                self.assert_left_open(enc, round_, 'none')
                self.assertEqual(self.sent(again), undated)


class ShownTests(DateCase):
    def test_every_kind_of_upload_settles_and_says_where_its_date_came_from(self):
        for kind in (*FILES, 'paste'):
            text = NOTE if kind in ('txt', 'paste') else None
            page = None if text else 1  # a text has no pages; and its own words are proof enough, cited or not
            # read B's words are proven by the text they stand in, or by where they were seen; read A's are those kept
            seen = {'page': None, 'where': None} if text else {'words': 'DOS 12/14/2026', 'page': 2, 'where': 'stamp'}
            with self.subTest(kind):
                enc = self.made(kind)
                self.coded(enc, says(fs.TEXT, text=text, cited=None if kind == 'txt' else WORDS),
                           says(fs.PAGES, **seen))
                shown = self.page(enc)
                self.assertEqual((shown['context']['service_date'], shown['date_read']), (DAY, {
                    'source': 'agreed', 'turns': 0, 'copy': None, 'quote': WORDS, 'page': page, 'reads': ['a', 'b'],
                    'reason': None, 'again': False, 'checking': False, 'found': [], 'suggested': None}))
                self.assertEqual(self.kept(enc)[0][bulk.DATE_READ_KEY].get('page'), page)

    def test_the_words_kept_hold_no_hidden_mark_and_say_that_they_were_cut(self):
        long = ' '.join(['The patient was seen in this office'] * 7) + f'. {WORDS}'
        for name, quote, kept in (
                ('hidden marks', f'{WORDS} \u202e6202/01/21\u202c by\u200b day', f'{WORDS} 6202/01/21 by day'),
                ('as long as they may be', f'{long[:199]}x', f'{long[:199]}x'), ('longer', long, f'{long[:200]}…')):
            with self.subTest(name):
                enc = self.made()
                self.coded(enc, says(fs.TEXT, cited=quote, quote=quote), says(fs.PAGES))
                self.assert_settled(enc, quote=kept)
                self.assertEqual(self.page(enc)['date_read']['quote'], kept)

    def test_where_the_date_came_from_is_told_once_no_review_runs(self):
        """Its line would come in above the running card, whose Stop is about to be pressed. A bulk file has its own all
        along, as before, and so has a corrected document, whose own line names it; a record made meanwhile says it."""
        batch = {'service_date': DAY, jobs.BATCH_KEY: str(uuid.uuid4()),
                 bulk.DATE_READ_KEY: {'source': bulk.AGREED, 'quote': WORDS}}
        member = models.Membership.objects.get(workspace=self.ws, user=self.reviewer)
        for name, values, meanwhile in (('a single upload', {}, None), ('a bulk file', batch, 'agreed')):
            with self.subTest(name):
                enc, seen = self.made(**values), []

                def looked(request):
                    seen.extend((self.page(enc), record_bundle.record_json(
                        Encounter.objects.get(pk=enc.pk), member)['document']))
                    return f.succeeded(r.dx_checker_message(drugs.CHECKER))
                self.coded(enc, says(fs.TEXT), says(fs.PAGES), checker=looked)
                self.assertEqual([(shown['progress']['busy'], shown['context']['service_date'],
                                   (shown['date_read'] or {}).get('source')) for shown in (*seen, self.page(enc))],
                                 [(True, DAY, meanwhile), (True, DAY, 'agreed'), (False, DAY, 'agreed')])
                self.assertEqual(self.post(enc, 'answers', service_date='2026-12-10').status_code, 201)
                shown = self.page(enc)
                self.assertEqual((shown['progress']['busy'], shown['date_read']['source']), (True, 'agreed'))
                self.assertEqual(self.coded(enc)[0].state, Round.DONE)  # nothing is left waiting for the next one

    def test_a_corrected_date_is_shown_beside_where_the_first_came_from(self):
        for name, values, first in (('read', {}, 'read from the note'), ('typed', {'service_date': DAY},
                                                                         'entered at upload')):
            with self.subTest(name):
                enc = self.made(**values)
                self.coded(enc, *((says(fs.TEXT), says(fs.PAGES)) if not values else (ours(), ours())))
                self.assertEqual(self.post(enc, 'answers', service_date='2026-12-10').status_code, 201)
                round_, _fake = self.coded(enc)
                self.assertEqual(self.page(enc)['service_date_corrected']['date'], '2026-12-10')
                rows = self.client_for(self.reviewer).get('/api/encounters').json()['encounters']
                self.assertEqual({row['id']: row['service_date'] for row in rows}[str(enc.pk)], '2026-12-10')
                self.assertIn(f'10 Dec 2026 ({first}: 14 Dec 2026)', self.report_text(enc, 'draft'))
                self.assertEqual(operator.round_view(round_, content=True)['first_how'], first)
