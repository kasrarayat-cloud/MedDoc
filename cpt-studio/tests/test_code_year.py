"""The sheets of the codes the models did not learn (studio.reference.code_year), of late 2026 and of 2027: which coding
rounds are told which, by their date of service alone; that both reads of a round are told the very same one, the
checker of a later pass what its paid reader was told; that a round dated before the first is asked what it was asked
before there was a sheet; that the sheet stands first, marked for the cache, and is paid for as it is billed; that a
file that is not the pinned one ends a round before anything is counted or sent; and that the judge of the paid tests
knows each round's texts by the names of its year. What each request holds byte for byte is
tests/test_request_identity.py's. Synthetic data only; a fake coder answers in memory."""
from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
from datetime import date
from decimal import Decimal
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.test import Client, SimpleTestCase, TestCase, override_settings

from studio import jobs, models, spend
from studio.fable import client as fable_client
from studio.fable import document as fable_document
from studio.fable import pricing, prompts
from studio.reference import code_year
from tests import test_dictation_coded_again as again
from tests.support import coding as f
from tests.support import rounds as r

Round, Run = models.CodingRound, models.ProviderRun
LIVE = {'ICD10': 'checker', 'AUTO_ANSWER': 'off', 'FEATURE_SPECIALTIES': ('all',)}
DX = [prompts.READER_SYSTEM_DX, prompts.CHECKER_SYSTEM_DX]
ANES = [prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES]
RELEASE_2 = [prompts.READER_SYSTEM, prompts.CHECKER_SYSTEM]
PAIRS = ((f.GI, DX), (f.ANESTHESIA, ANES))
LATE, YEAR = code_year.YEARS[:2]  # the second half of 2026, and 2027
MARK = {'cache_control': {'type': 'ephemeral'}}
# what both role texts of a year say of its sheet, written out here
SENTENCES = {
    2026: (' The reference text above says what changed in the procedure codes during 2026, and holds codes newer than '
           'you know. Code by it wherever your memory differs, each code from its own first day on and up to its own '
           'last day. A code it names, like any code, is used only when the documentation supports it.'),
    2027: (' The reference text above says what changed in the procedure codes on January 1, 2027, and holds codes '
           'newer than you know. For a service from that day on, code by it wherever your memory differs; for an '
           'earlier service, use the codes in force on its date. A code it names, like any code, is used only when '
           'the documentation supports it.')}


def of(year: int, text: str) -> str:
    """A role text of today as a round of ``year`` is sent it, written out: the year, and its words on the sheet after
    that sentence."""
    first, end, rest = text.partition('current as of 2026')
    stop = ').' if rest.startswith(').') else '.'
    return f'{first}current as of {year}{stop}{SENTENCES[year]}{rest[len(stop):]}'


def told(pair, sheet=None, row=YEAR) -> list:
    """What the reader and the checker of a round of ``row``'s time are sent as their system: its sheet (this release's,
    or ``sheet``) in a marked block of its own, then the role's text."""
    sheet = code_year.sheet(row) if sheet is None else sheet
    return [[{'type': 'text', 'text': sheet, **MARK}, {'type': 'text', 'text': of(row.year, text)}] for text in pair]


def told_on(service_date, pair) -> list:
    """What the reader and the checker of a round dated ``service_date`` are sent as their system, the borders written
    out here: today's texts up to June 30, 2026, then a sheet's; with no date (None) 2027's."""
    if service_date and service_date < '2026-07-01':
        return pair
    return told(pair, row=LATE if service_date and service_date < '2027-01-01' else YEAR)


def short(value):
    """``value`` with each long text in it as its beginning, its length and its sha256: different where the texts are,
    and a failure is read at once (a diff of two sheets takes minutes)."""
    if isinstance(value, str) and len(value) > 200:
        return f'{value[:60]}... ({len(value)} characters, sha256 {hashlib.sha256(value.encode()).hexdigest()[:16]})'
    if isinstance(value, dict):
        return {key: short(item) for key, item in value.items()}
    return [short(item) for item in value] if isinstance(value, list) else value


class TheYearTests(SimpleTestCase):
    def test_a_year_begins_on_its_first_day_and_there_is_none_before_the_first(self):
        self.assertEqual((LATE.first_day, LATE.year), (date(2026, 7, 1), 2026))
        self.assertEqual((YEAR.first_day, YEAR.year), (date(2027, 1, 1), 2027))
        for day in (date(2025, 12, 31), date(2026, 1, 1), date(2026, 6, 30)):
            self.assertIsNone(code_year.for_date(day), day)
        for day in (date(2026, 7, 1), date(2026, 10, 1), date(2026, 12, 31)):
            self.assertEqual(code_year.for_date(day), LATE, day)
        for day in (date(2027, 1, 1), date(2027, 10, 1), date(2027, 12, 31)):
            self.assertEqual(code_year.for_date(day), YEAR, day)
        self.assertEqual(code_year.for_date(None), YEAR)  # the document states its date: the newest year's sheet

    def test_the_next_year_is_one_more_row_and_one_more_file(self):
        later = code_year.CodeYear(date(2028, 1, 1), 2028, 'cpt-2028.txt', '0' * 64,
                                   code_year.OF_THE_SHEET.format(2028))
        with mock.patch.object(code_year, 'YEARS', (LATE, YEAR, later)):
            for day, year in ((date(2026, 12, 31), LATE), (date(2027, 1, 1), YEAR), (date(2027, 12, 31), YEAR),
                              (date(2028, 1, 1), later), (date(2029, 5, 1), later), (None, later)):
                self.assertEqual(code_year.for_date(day), year, day)
            for role, text in zip(DX, code_year.role_texts(2028, DX)):
                self.assertEqual(text, of(2027, role).replace('2027', '2028'))
                self.assertEqual(code_year.named_in(text), 2028)


class TheSheetTests(SimpleTestCase):
    def setUp(self):
        code_year.sheet.cache_clear()  # it is read once a process
        self.addCleanup(code_year.sheet.cache_clear)

    def test_each_year_s_sheet_is_the_real_one_in_plain_text(self):
        for year in code_year.YEARS:
            with self.subTest(year=year.year):
                text = code_year.sheet(year)
                self.assertFalse('STAND-IN' in text, 'the text this was built with, not the real sheet')
                self.assertTrue(text.isascii())
                self.assertIn(str(year.year), text.split('\n')[0])
                self.assertTrue(10_000 < len(text) < 60_000, len(text))  # every round of the year pays for it
                self.assertEqual([number for number, line in enumerate(text.split('\n'), start=1)
                                  if line != line.rstrip() or '\t' in line or '\r' in line], [])

    def test_a_file_that_is_not_the_pinned_one_is_refused(self):
        for year in code_year.YEARS:
            right = (code_year.FOLDER / year.file).read_bytes()
            with tempfile.TemporaryDirectory() as folder, mock.patch.object(code_year, 'FOLDER', Path(folder)):
                for name, data in (('one letter', right.replace(b'2026', b'2028', 1)), ('cut short', right[:-1]),
                                   ('a line end more', right + b'\n'), ('empty', b'')):
                    with self.subTest(name, year=year.year):
                        self.assertNotEqual(data, right)
                        (Path(folder) / year.file).write_bytes(data)
                        self.assertRaisesRegex(code_year.SheetChanged, year.file, code_year.sheet, year)
                (Path(folder) / year.file).write_bytes(right)  # the control, and a refusal is never kept
                self.assertEqual(code_year.sheet(year).encode(), right)


class TheRoleTextsTests(SimpleTestCase):
    def test_each_is_today_s_text_with_the_year_and_one_sentence_more(self):
        for year, pair in ((year, pair) for year in SENTENCES for pair in (DX, ANES)):
            texts = code_year.role_texts(year, pair)
            self.assertEqual(short(list(texts)), short([of(year, text) for text in pair]))
            for today, text in zip(pair, texts):
                with self.subTest(today[:60], year=year):
                    self.assertEqual((today.count('2026'), today.count('2027')), (1, 0))
                    # the first sentence, the year's sentence, and then today's words to the last: the task, the rules
                    # and the form of the answer are the same
                    first, rest = text.split(SENTENCES[year])
                    self.assertTrue(first.endswith((f'current as of {year}.', f'current as of {year}).')))
                    self.assertEqual(first.replace(str(year), '2026') + rest, today)
                    self.assertEqual(code_year.named_in(text), year)
                    self.assertRaises(ValueError, code_year.named_in, today)  # which speaks of no sheet
                    (other,) = set(SENTENCES) - {year}  # nor is a year known by the words on the other's sheet
                    self.assertRaises(ValueError, code_year.named_in, SENTENCES[other].join((first, rest)))

    def test_a_text_that_names_its_year_elsewhere_or_not_at_all_is_not_changed_by_halves(self):
        for reader in (DX[0].replace('current as of 2026', 'current'), DX[0] + ' It is current as of 2026.'):
            for year in SENTENCES:
                self.assertRaises(AssertionError, code_year.role_texts, year, (reader, DX[1]))


class TheRequestTests(SimpleTestCase):
    """studio.fable.client.build_request's ``reference``."""

    def request(self, **kwargs):
        document = fable_document.prepare(models.SourceRevision(kind=models.SourceRevision.PASTE, pasted_text=f.NOTE))
        return fable_client.build_request(system='THE ROLE', document=document, instruction='Read it.', effort='high',
                                          **kwargs)

    def test_the_sheet_stands_first_in_a_block_of_its_own_that_is_always_marked(self):
        sheet, role = {'type': 'text', 'text': 'THE SHEET', **MARK}, {'type': 'text', 'text': 'THE ROLE'}
        for cache, system in ((False, [sheet, role]), (True, [sheet, {**role, **MARK}])):
            with self.subTest(cache=cache):
                request = self.request(cache=cache, reference='THE SHEET')
                self.assertEqual((request.params['system'], request.stored['system'],
                                  fable_client.count_params(request)['system']), (system,) * 3)
                bare = self.request(cache=cache)  # and nothing else of the request moves
                self.assertEqual({**request.params, 'system': bare.params['system']}, bare.params)
                self.assertEqual((request.attempts, request.stored.keys()), (bare.attempts, bare.stored.keys()))
        with override_settings(PROMPT_CACHE='on'):
            self.assertEqual(self.request(reference='THE SHEET').params['system'], [sheet, {**role, **MARK}])

    def test_with_none_the_request_is_what_it_was(self):
        self.assertEqual(self.request().params['system'], 'THE ROLE')
        self.assertEqual(self.request(cache=True).params['system'], [{'type': 'text', 'text': 'THE ROLE', **MARK}])
        self.assertEqual(self.request(reference='').sha256, self.request().sha256)


class RoundCase(TestCase):
    """Rounds of a gastroenterology and an anesthesia practice through the shipped job path, in live's ICD-10 mode."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._originals, cls._state = tempfile.TemporaryDirectory(), tempfile.TemporaryDirectory()
        cls._override = override_settings(ORIGINALS_DIR=Path(cls._originals.name), STATE_DIR=Path(cls._state.name),
                                          **LIVE)
        cls._override.enable()

    @classmethod
    def tearDownClass(cls):
        cls._override.disable()
        cls._originals.cleanup()
        cls._state.cleanup()
        super().tearDownClass()

    @staticmethod
    def made(service_date=None, *, slug=f.GI, **values):
        """The first round, queued, of a document pasted in a practice of ``slug`` with the date typed (None: none);
        ``values``: more of what the practice entered."""
        ws = f.workspace(f'Synthetic {slug}', slug=slug)
        user = f.member(ws)
        enc = f.encounter(ws, user, service_date=service_date, insurance='medicare')
        if values:
            enc.user_values = {**enc.user_values, **values}
            enc.save(update_fields=['user_values'])
        return jobs.start_round(enc, f.paste(enc, user), Round.UPLOAD, user)

    @staticmethod
    def coder(round_, **answers):
        """A fake coder answering as ``round_``'s own mode asks."""
        if jobs.round_anesthesia(round_):
            reader, checker = r.dx_reader_message(r.READER_ANES), r.dx_checker_message(r.CHECKER_ANES)
        elif jobs.round_icd10(round_):
            reader, checker = r.dx_reader_message(r.READER_DX), r.dx_checker_message(r.CHECKER_DX)
        else:
            reader, checker = r.reader_message(r.READER), r.checker_message(r.CHECKER)
        return f.FakeCoder(**{'reader': f.succeeded(reader), 'checker': f.succeeded(checker), **answers})

    def code(self, round_, coder=None, ends=Round.DONE) -> list:
        """Run the queued job of ``round_``: the system each of its reads was sent, in order."""
        coder = coder or self.coder(round_)
        with mock.patch.object(fable_client, 'coder', return_value=coder):
            jobs.run_job(jobs.claim_next())
        round_.refresh_from_db()
        self.assertEqual(round_.state, ends)
        return [request.params['system'] for _role, request in coder.calls]

    def assert_told(self, sent, expected):
        """What the reads of a round were ``sent`` as their system is ``expected``, text for text."""
        self.assertEqual(short(sent), short(expected))


class TheDateChoosesTests(RoundCase):
    def test_both_reads_are_told_each_sheet_from_its_first_day_on_and_none_a_day_before_the_first(self):
        # a rule that read the clock instead would tell every one of these rounds the same
        for service_date, row in (('2025-12-31', None), ('2026-06-30', None), ('2026-07-01', LATE),
                                  ('2026-10-01', LATE), ('2026-12-31', LATE), ('2027-01-01', YEAR),
                                  ('2027-10-01', YEAR)):
            for slug, pair in PAIRS:
                with self.subTest(service_date=service_date, practice=slug):
                    self.assert_told(self.code(self.made(service_date, slug=slug)),
                                     pair if row is None else told(pair, row=row))

    def test_with_no_date_or_one_that_is_none_the_document_s_own_is_read_with_the_sheet(self):
        for service_date in (None, 'not known', '2026-13-01', '2027-02-30', '12/31/2026'):
            for slug, pair in PAIRS:
                with self.subTest(service_date=service_date, practice=slug):
                    self.assert_told(self.code(self.made(service_date, slug=slug)), told(pair))

    def test_a_corrected_date_stands_before_the_typed_one(self):
        for typed, corrected in (('2026-12-31', '2027-01-01'), ('2027-01-01', '2026-12-31'),
                                 ('2026-06-30', '2026-07-01'), ('2026-07-01', '2026-06-30'),
                                 (None, '2026-06-30'), (None, '2026-12-31'), (None, '2027-01-01')):
            with self.subTest(typed=typed, corrected=corrected):
                self.assert_told(self.code(self.made(typed, service_date_corrected=corrected)), told_on(corrected, DX))

    def test_with_icd10_off_a_round_stays_release_2_s(self):
        for service_date in ('2026-07-01', '2027-01-01', None):
            for slug in (f.GI, f.ANESTHESIA):
                with self.subTest(service_date=service_date, practice=slug), override_settings(ICD10='off'):
                    self.assert_told(self.code(self.made(service_date, slug=slug)), RELEASE_2)

    def test_the_year_leaves_nothing_in_the_round_s_context(self):
        for slug, _pair in PAIRS:
            for day, next_day in (('2026-06-30', '2026-07-01'), ('2026-12-31', '2027-01-01')):
                before, after = (self.made(day, slug=slug) for day in (day, next_day))
                self.assertEqual({**before.context, 'service_date': next_day}, after.context)
                self.code(before)
                self.code(after)
                self.assertEqual({**before.context, 'service_date': next_day}, after.context)


class EveryRoundOfADocumentTests(RoundCase):
    def test_each_is_told_by_the_date_it_is_made_with(self):
        """The first, one after the office answered, one after each correction across a sheet's border, and a Retry."""
        round_ = self.made('2027-01-04')
        document, client = round_.encounter, Client()
        client.force_login(document.created_by)

        def act(route, body=None):
            answer = client.post(f'/api/encounters/{document.pk}/{route}', json.dumps(body or {}),
                                 content_type='application/json')
            self.assertIn(answer.status_code, (200, 201), answer.content[:300])
            return Round.objects.filter(encounter=document).latest('number')
        self.assert_told(self.code(round_), told(DX))
        question = client.get(f'/api/encounters/{document.pk}').json()['questions'][0]['id']
        self.assert_told(self.code(act('answers', {'answers': [{'question_id': question, 'text': 'No.'}]})), told(DX))
        for corrected in ('2026-12-31', '2026-06-30', '2026-07-01', '2027-01-01'):
            self.assert_told(self.code(act('answers', {'service_date': corrected})), told_on(corrected, DX))
        Round.objects.filter(encounter=document, number=6).update(state=Round.FAILED, failure_kind=jobs.FAILED)
        retried = act('retry')
        self.assertEqual((retried.number, retried.trigger), (7, Round.RETRY))
        self.assert_told(self.code(retried), told(DX))


class CodedAgainWithTheAddendumTests(again.CodedAgainCase):
    def test_that_round_is_told_by_the_document_s_date_too(self):
        for service_date in ('2026-06-30', '2026-12-31', '2027-01-01', None):
            with self.subTest(service_date=service_date), override_settings(**LIVE):
                document, _note, addenda = again.coded(self.membership, again.FIRST)
                document.user_values = {'service_date': service_date} if service_date else {}
                document.save(update_fields=['user_values'])
                round_ = self.pressed(document, addenda)
                RoundCase.assert_told(self, RoundCase.code(self, round_, RoundCase.coder(round_)),
                                      told_on(service_date, DX))


class ALaterPassTests(RoundCase):
    """A pass that reuses the round's paid reader - after a Stop and its Resume, or queued again with every provider
    slot in use - sends its checker alone, and tells it what that reader was told."""

    def paid(self, way, service_date='2027-01-04', slug=f.GI):
        """(a round whose reader answered and whose checker was not sent, queued again; what that reader was told)."""
        round_ = self.made(service_date, slug=slug)
        document, user = round_.encounter, round_.encounter.created_by
        if way == 'resume':
            coder = self.coder(round_)
            answer = coder.answers['reader']

            def stopped(_request):
                jobs.stop_encounter(models.Encounter.objects.get(pk=document.pk), user)
                return answer
            coder.answers['reader'] = stopped
            (system,) = self.code(round_, coder, ends=Round.CANCELLED)
            jobs.resume(models.Encounter.objects.get(pk=document.pk), user)
        else:
            free, taken = jobs._take_slot, []

            def take():
                taken.append(way)
                if len(taken) > 1:
                    raise jobs.Requeue('every provider slot is in use')
                return free()
            with mock.patch.object(jobs, '_take_slot', take), mock.patch.object(jobs, 'REQUEUE_SECONDS', 0):
                (system,) = self.code(round_, ends=Round.QUEUED)
        return round_, system

    @staticmethod
    def as_sent(round_, system):
        """The paid reader's stored request as another release sent it: with the system ``system``."""
        run = Run.objects.get(scope__round=str(round_.pk), purpose=jobs.READER)
        Run.objects.filter(pk=run.pk).update(request_body={**run.request_body, 'system': system})

    def test_a_reader_paid_here_and_its_checker_are_told_the_very_same_sheet(self):
        for way in ('resume', 'requeue'):
            for service_date in ('2026-10-15', '2027-01-04', None):
                for slug, pair in PAIRS:
                    with self.subTest(way=way, service_date=service_date, practice=slug):
                        round_, reader = self.paid(way, service_date, slug)
                        (checker,) = self.code(round_)
                        self.assert_told([reader, checker], told_on(service_date, pair))
                        self.assertEqual(short(reader[0]), short(checker[0]))

    def test_a_reader_release_6_8_paid_was_told_no_sheet_and_neither_is_its_checker(self):
        """Nor the checker of a round of late 2026 whose reader release 6.9 paid, which had 2027's sheet alone."""
        for way, service_date in ((way, day) for way in ('resume', 'requeue') for day in ('2026-10-15', '2027-01-04')):
            for slug, pair in PAIRS:
                for system in (pair[0], [{'type': 'text', 'text': pair[0], **MARK}]):  # its prompt cache off, and on
                    with self.subTest(way=way, service_date=service_date, practice=slug, marked=system is not pair[0]):
                        round_, _reader = self.paid(way, service_date, slug)
                        self.as_sent(round_, system)
                        self.assert_told(self.code(round_), [pair[1]])

    def test_a_reader_told_another_release_s_sheet_gives_its_checker_that_one(self):
        other = 'WHAT CHANGED\nThe sheet of another release, which the installed one does not hold.\n'
        for way, row in ((way, row) for way in ('resume', 'requeue') for row in code_year.YEARS):
            for slug, pair in PAIRS:
                with self.subTest(way=way, year=row.year, practice=slug):
                    round_, _reader = self.paid(way, row.first_day.isoformat(), slug)
                    self.as_sent(round_, told(pair, other, row)[0])
                    coder = self.coder(round_, sheets=(other,))
                    self.assert_told(self.code(round_, coder), [told(pair, other, row)[1]])

    def test_a_reader_of_another_mode_or_an_unknown_year_ends_the_round_with_no_checker(self):
        unknown = json.loads(json.dumps(told(DX)[0]).replace('current as of 2027', 'current as of 2031'))
        for name, slug, system in (("the year's anesthesia reader in an ordinary round", f.GI, told(ANES)[0]),
                                   ("the year's ordinary reader in an anesthesia round", f.ANESTHESIA, told(DX)[0]),
                                   ("late 2026's anesthesia reader in an ordinary round", f.GI,
                                    told(ANES, row=LATE)[0]),
                                   ("late 2026's ordinary reader in an anesthesia round", f.ANESTHESIA,
                                    told(DX, row=LATE)[0]),
                                   ("an anesthesia reader of 2026 in an ordinary round", f.GI, ANES[0]),
                                   ('a sheet before a text that speaks of none', f.GI,
                                    [told(DX, row=LATE)[0][0], {'type': 'text', 'text': DX[0]}]),
                                   ('a year this release does not have', f.GI, unknown)):
            with self.subTest(name):
                round_, _reader = self.paid('resume', slug=slug)
                self.as_sent(round_, system)
                with self.assertLogs('studio.jobs', level='ERROR'):
                    self.assert_told(self.code(round_, ends=Round.FAILED), [])
                self.assertEqual(round_.failure_kind, jobs.FAILED)


class AChangedSheetTests(RoundCase):
    @override_settings(SPECIALTY_CHECK='on')  # whose reads come before the reader's, as on live
    def test_it_ends_a_round_of_the_year_before_anything_is_counted_or_sent_and_no_other(self):
        for row, others in ((LATE, ('2026-06-30', '2027-01-01', None)), (YEAR, ('2026-06-30', '2026-12-31'))):
            with self.subTest(year=row.year):
                self.ends_with_another_file(row, others)

    def ends_with_another_file(self, row, others):
        day = row.first_day.isoformat()
        systems = {other: told_on(other, DX) for other in (day, *others)}
        code_year.sheet.cache_clear()
        self.addCleanup(code_year.sheet.cache_clear)
        with tempfile.TemporaryDirectory() as folder:
            shutil.copytree(code_year.FOLDER, folder, dirs_exist_ok=True)
            (Path(folder) / row.file).write_text('WHAT CHANGED: not the pinned file.\n')
            with mock.patch.object(code_year, 'FOLDER', Path(folder)):
                round_ = self.made(day)
                coder = self.coder(round_)
                with self.assertLogs('studio.jobs', level='ERROR') as logged:
                    self.assert_told(self.code(round_, coder, ends=Round.FAILED), [])
                self.assertIn(f'{row.file} is ', '\n'.join(logged.output))
                with override_settings(SPECIALTY_CHECK='off'):
                    for other in others:
                        self.assert_told(self.code(self.made(other)), systems[other])
        document = round_.encounter
        self.assertEqual((coder.counts, Run.objects.filter(encounter=document).count()), ([], 0))
        self.assertFalse(models.AuditEvent.objects.filter(encounter=document, event__startswith='provider.').exists())
        # the person reads the sentence of any round that did not finish, and may try again
        client = Client()
        client.force_login(document.created_by)
        shown = client.get(f'/api/encounters/{document.pk}').json()
        self.assertEqual((round_.failure_kind, round_.error), (jobs.FAILED, 'Coding did not finish. Try again.'))
        self.assertIn('Coding did not finish. Try again.', json.dumps(shown))
        self.assertEqual(client.post(f'/api/encounters/{document.pk}/retry').status_code, 201)
        with override_settings(SPECIALTY_CHECK='off'):  # the right file again
            self.assert_told(self.code(Round.objects.get(encounter=document, number=2)), systems[day])


class TheJudgeTests(RoundCase):
    """ops/eval/judge.py refuses a paid request whose role text is not one its acceptance file names."""

    def test_a_round_s_texts_are_those_named_with_its_own_year_and_no_other_s(self):
        from ops.eval import export_round, judge

        def pins(mode, year):
            return judge.template_pins(settings.BASE_DIR, {'pins': {'system_constants': {
                purpose: [f'studio.fable.prompts:{role}_SYSTEM_{mode}{year}']
                for purpose, role in ((jobs.READER, 'READER'), (jobs.CHECKER, 'CHECKER'))}}})
        for slug, mode in ((f.GI, 'DX'), (f.ANESTHESIA, 'ANES')):
            named = {year: pins(mode, year) for year in ('', '@2026', '@2027')}
            for service_date, its_own in (('2026-06-30', ''), ('2026-07-01', '@2026'), ('2026-12-31', '@2026'),
                                          ('2027-01-01', '@2027'), (None, '@2027')):
                with self.subTest(practice=slug, service_date=service_date):
                    round_ = self.made(service_date, slug=slug)
                    self.code(round_)
                    sent = [{'sent': True, 'purpose': run.purpose, **export_round.request_parts(run.request_body)}
                            for run in Run.objects.filter(encounter=round_.encounter)]
                    refused = {year: len(judge.report_problems({'runs': sent}, {'pins': {'template': {
                        run['purpose']: {'system_sha256': pinned[run['purpose']], 'params': run['params']}
                        for run in sent}}}, sealed=False)) for year, pinned in named.items()}
                    self.assertEqual(refused, {year: 0 if year == its_own else 2 for year in named})  # both reads
        for no_year in ('@', '@2031'):  # nor is any sha256 given for a year this release does not have
            self.assertRaises(ValueError, pins, 'DX', no_year)


@override_settings(MODEL_READER='claude-opus-5-6', MODEL_CHECKER='claude-opus-5-6')  # live's
class WhatItCostsTests(RoundCase):
    """The reader writes the sheet to the cache and the checker reads it from there: $5.00 and $0.20 a million tokens on
    Claude Opus 5.6, beside $4.00 for the rest of the input and $20.00 for the output (studio.fable.pricing)."""

    def test_the_run_cards_and_the_money_count_what_was_written_and_read(self):
        from tests.support import operator as ops
        from tests.test_frontend import PLAIN_STATIC
        round_ = self.made('2027-01-04')
        used = {jobs.READER: f.usage(2_400, 3_000, cache_creation_input_tokens=20_000,
                                      cache_creation={'ephemeral_5m_input_tokens': 20_000,
                                                      'ephemeral_1h_input_tokens': 0}),
                jobs.CHECKER: f.usage(4_100, 2_000, cache_read_input_tokens=20_000)}
        coder = self.coder(round_, reader=f.succeeded(r.dx_reader_message(r.READER_DX, used=used[jobs.READER])),
                           checker=f.succeeded(r.dx_checker_message(r.CHECKER_DX, used=used[jobs.CHECKER])))
        self.code(round_, coder)
        # in millionths of a dollar: 9,600 + 100,000 + 60,000 for the reader; 16,400 + 4,000 + 40,000 for the checker
        cost = {jobs.READER: Decimal('0.169600'), jobs.CHECKER: Decimal('0.060400')}
        for run in Run.objects.filter(encounter=round_.encounter):
            self.assertEqual(spend.run_spend(run)[0], cost[run.purpose], run.purpose)
        self.assertEqual(jobs.spent_usd(round_.revision), sum(cost.values()))
        with override_settings(STORAGES=PLAIN_STATIC):
            console = ops.admin_client(f.user('platform-operator'))
            page = console.get(f'/ops/encounters/{round_.encounter_id}').content.decode()
        for line in ('input 2400 · output 3000 · cache write 20000 · cache read -',
                     'input 4100 · output 2000 · cache write - · cache read 20000'):
            self.assertEqual(page.count(line), 1, line)

    def test_the_worst_case_is_never_under_what_can_be_billed(self):
        round_ = self.made('2027-01-04')
        coder = self.coder(round_)
        coder.counted = 24_000
        self.code(round_, coder)
        runs = Run.objects.filter(encounter=round_.encounter).order_by('created_at')
        for run, (_role, request) in zip(runs, coder.calls, strict=True):
            # every token of the input written to the cache, and the longest answer
            most = pricing.cost_usd(f.usage(0, request.params['max_tokens'], cache_creation_input_tokens=24_000),
                                    'claude-opus-5-6')
            self.assertGreater(Decimal(run.scope['worst_usd']), most, run.purpose)
            self.assertEqual(Decimal(run.scope['worst_usd']), pricing.send_worst_case_usd(24_000, request))
