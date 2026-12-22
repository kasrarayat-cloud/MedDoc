"""Release 4.5's page check in the coding stage (studio.jobs._page_check): computed in the worker on exactly the PDF the
round sends, after the document is prepared and its Word view kept and before the specialty check and the coder; the
coder's requests byte for byte what they are with the check taken out; a resumed pass and a later round of the same bytes
parse nothing; a Word file's facts are each round's own conversion's; a text file and a paste are never checked; and
neither a parse failure nor a database failure ever fails, stops or changes a round - each logged by its class alone.
Synthetic documents only (tests/support/pdf_corpus.py); nothing reaches the network."""
import contextlib
import hashlib
import tempfile
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.db import DatabaseError
from django.test import TestCase, override_settings

from studio import jobs, models, pagecheck, specialty
from studio.fable import client as fable_client
from studio.fable import docx_package
from studio.fable import document as fable_document
from studio.fable import specialty as fable_specialty
from tests.support import coding as f
from tests.support import pdf_corpus as corpus

Round, Run = models.CodingRound, models.ProviderRun
READER = f.reader_result([f.code('45385', 'ready')])
CHECKER = f.checker_result([f.review('45385', 'agree', line='L1')])
WORD = b'PK\x03\x04 synthetic word bytes, never opened by anything'


class PageCheckCase(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.originals = tempfile.TemporaryDirectory()
        cls.override = override_settings(ORIGINALS_DIR=Path(cls.originals.name))
        cls.override.enable()

    @classmethod
    def tearDownClass(cls):
        cls.override.disable()
        cls.originals.cleanup()
        super().tearDownClass()

    def setUp(self):
        self.ws = f.workspace()
        self.user = f.member(self.ws)

    def answers(self, seen=None):
        def reader(request):
            if seen is not None:
                seen.append('reader')
            return f.succeeded(f.reader_message(READER))
        return {'reader': reader, 'checker': f.succeeded(f.checker_message(CHECKER))}

    def document(self, data=None, **upload):
        self.enc = f.encounter(self.ws, self.user, service_date='2026-10-05', insurance='medicare')
        self.rev = (f.paste(self.enc, self.user) if data is None and not upload
                    else f.upload(self.enc, self.user, data=data, **upload))
        return self.rev

    def code(self, trigger=Round.UPLOAD, seen=None):
        fake = f.FakeCoder(**self.answers(seen))
        with mock.patch.object(fable_client, 'coder', return_value=fake):
            round_ = jobs.start_round(self.enc, self.rev, trigger, self.user)
            job = jobs.claim_next()
            jobs.run_job(job)
        round_.refresh_from_db()
        return round_, fake


class WhereItRunsTests(PageCheckCase):
    def test_a_scan_gets_its_facts_before_the_specialty_check_and_the_coder(self):
        data = corpus.scan()
        self.document(data)
        seen, real_facts, real_gate = [], pagecheck.facts, specialty.gate

        def facts(*args, **kwargs):
            seen.append('facts')
            return real_facts(*args, **kwargs)

        def gate(*args, **kwargs):
            seen.append('specialty')
            return real_gate(*args, **kwargs)

        with mock.patch.object(pagecheck, 'facts', facts), mock.patch.object(specialty, 'gate', gate):
            round_, fake = self.code(seen=seen)
        self.assertEqual(round_.state, Round.DONE)
        self.assertEqual(seen, ['facts', 'specialty', 'reader'])
        self.assertEqual(fake.roles(), ['reader', 'checker'])
        stored = round_.page_facts
        self.assertEqual((stored['version'], stored['pdf_sha256'], stored['ok']),
                         (pagecheck.VERSION, hashlib.sha256(data).hexdigest(), True))
        self.assertEqual(stored['warnings'], [{'kind': 'picture', 'pages': [1]}])

    def test_the_coders_requests_are_byte_identical_with_the_check_taken_out(self):
        data = corpus.joined(corpus.scan(ocr=30), corpus.typed())
        sent = []
        for stub in (False, True):
            self.document(data)
            with mock.patch.object(jobs, '_page_check', lambda *args: None) if stub else contextlib.nullcontext():
                round_, fake = self.code()
            self.assertEqual(round_.state, Round.DONE)
            self.assertEqual(round_.page_facts is None, stub)
            sent.append([(fable_client.canonical(request.params), request.sha256) for _, request in fake.calls]
                        + [fable_client.canonical(fable_client.count_params(request)) for request in fake.counts])
        self.assertEqual(sent[0], sent[1])
        self.assertEqual(len(sent[0]), 4)

    def test_a_text_file_and_a_paste_are_never_checked(self):
        for upload in ({'data': b'Synthetic note.\nColonoscopy, cold snare.\n', 'filename': 'synthetic.txt',
                        'media_type': 'text/plain'}, None):
            with self.subTest(kind='paste' if upload is None else 'txt'):
                self.document(**(upload or {}))
                with mock.patch.object(pagecheck, 'facts', side_effect=AssertionError('never parsed')):
                    round_, _fake = self.code()
                self.assertEqual((round_.state, round_.page_facts), (Round.DONE, None))

    def test_the_time_budget_still_covers_a_round(self):
        """The rule (as tests/test_answer_step.py holds it), now with the page check's longest wait and parse - a wait
        that grows with the documents coded at once (release 4.6's repair round 2, R46C-3): at the settings default of
        4 and at the installer's 8 (ops/install.py INSTALLED_FIGURES). The sum counts the document's conversion as
        docx_package.CONVERT_SECONDS (70 s, a conversion's own bound), not the worker's wait for the converter's queue
        (document.converter_wait_seconds(): 300 s at 4, 580 s at 8 - with it the sums are 7,215 s and 7,695 s, past
        CODE_STALE_SECONDS): a known limit (the re-attack's R46D-MEM-1, the lead's D1104) with no practical effect -
        mark_stale never sweeps a job one of the worker's own threads runs, and its startup sweep settles every other
        running one. Release 4.7, with its switch on: the quote check's one send too, whose purpose is in no
        jobs.PURPOSES, named by hand (without it the sum would read the seven and pass for the wrong reason) - 7,945 s
        at 4 and 8,145 s at 8, under the threshold the switch on gives; with the switch off a round makes the seven,
        under the threshold the switch off keeps (the refutation's R47-ID-4)."""
        from studio.fable import quotecheck as fable_quotecheck

        seven = len(fable_specialty.PURPOSES) + len(jobs.PURPOSES)
        for switch, sends, totals in (('off', seven, ((4, 6985), (8, 7185))),
                                      ('on', seven + len(fable_quotecheck.PURPOSES), ((4, 7945), (8, 8145)))):
            for figure, total in totals:
                with self.subTest(quote_check=switch, figure=figure), override_settings(
                        QUOTE_CHECK=switch, CONCURRENT_DOCUMENTS=figure):
                    worst = (sends * fable_client.MAX_TOKENS / 100 + docx_package.CONVERT_SECONDS
                             + pagecheck.turn_wait_seconds() + pagecheck.SECONDS)
                    self.assertEqual(worst, total)
                    self.assertLessEqual(worst, jobs.stale_threshold(jobs.CODE))
        self.assertLessEqual(7185, jobs.CODE_STALE_SECONDS)
        self.assertLessEqual(8145, jobs.CODE_STALE_SECONDS_QUOTE_CHECK)

    def test_the_budget_counts_a_conversions_own_bound_not_the_converter_queues_wait(self):
        """The known limit the time budget's words state (the re-attack's R46D-MEM-1, the lead's D1104): with the
        worker's wait for the converter's queue in place of CONVERT_SECONDS the sums pass CODE_STALE_SECONDS - 7,215 s
        at 4, 7,695 s at 8 - and jobs.py's comment and the budget test's docstring both say the sum counts
        CONVERT_SECONDS, not that wait, and why it has no practical effect."""
        sends = len(fable_specialty.PURPOSES) + len(jobs.PURPOSES)
        for figure, total in ((4, 7215), (8, 7695)):
            with self.subTest(figure=figure), override_settings(CONCURRENT_DOCUMENTS=figure):
                waited = (sends * fable_client.MAX_TOKENS / 100 + fable_document.converter_wait_seconds()
                          + pagecheck.turn_wait_seconds() + pagecheck.SECONDS)
                self.assertEqual(waited, total)
                self.assertGreater(waited, jobs.CODE_STALE_SECONDS)
        # release 4.7 (the merge of release 4.6): with the quote check's switch on the same limit stands - 8,175 s at 4,
        # under CODE_STALE_SECONDS_QUOTE_CHECK, and 8,655 s at 8, past it - and jobs.py's comment says so
        from studio.fable import quotecheck as fable_quotecheck

        for figure, total in ((4, 8175), (8, 8655)):
            with self.subTest(quote_check='on', figure=figure), override_settings(QUOTE_CHECK='on',
                                                                                  CONCURRENT_DOCUMENTS=figure):
                waited = ((sends + len(fable_quotecheck.PURPOSES)) * fable_client.MAX_TOKENS / 100
                          + fable_document.converter_wait_seconds() + pagecheck.turn_wait_seconds() + pagecheck.SECONDS)
                self.assertEqual(waited, total)
                self.assertEqual(waited > jobs.stale_threshold(jobs.CODE), figure == 8)
        lines = Path(jobs.__file__).read_text(encoding='utf-8').splitlines()
        at = next(index for index, line in enumerate(lines) if line.startswith('CODE_STALE_SECONDS = '))
        top = at
        while lines[top - 1].startswith('#'):  # the comment just above it
            top -= 1
        comment = ' '.join(' '.join(line.lstrip('#') for line in lines[top:at]).split())
        docstring = ' '.join(WhereItRunsTests.test_the_time_budget_still_covers_a_round.__doc__.split())
        for name, said in (('jobs.py', comment), ('the budget test', docstring)):
            for phrase in ('CONVERT_SECONDS (70 s, a conversion\'s own bound), not the worker\'s wait for the '
                           'converter\'s queue', '300 s at 4, 580 s at 8', '7,215 s and 7,695 s', 'R46D-MEM-1',
                           'D1104', 'mark_stale never sweeps a job one of',
                           'startup sweep settles every other running'):
                with self.subTest(text=name, phrase=phrase):
                    self.assertIn(phrase, said)
        for phrase in ('8,175 s and 8,655 s', 'past CODE_STALE_SECONDS_QUOTE_CHECK', "release 4.6's known limit"):
            with self.subTest(text='jobs.py, the switch on', phrase=phrase):
                self.assertIn(phrase, comment)


class ReuseTests(PageCheckCase):
    def test_a_resumed_pass_parses_nothing(self):
        data = corpus.scan()
        self.document(data)
        round_ = jobs.start_round(self.enc, self.rev, Round.UPLOAD, self.user)
        document = fable_document.prepare(self.rev)
        jobs._page_check(round_, document)
        first = Round.objects.get(pk=round_.pk).page_facts
        self.assertEqual(first['warnings'], [{'kind': 'picture', 'pages': [1]}])
        with mock.patch.object(pagecheck, 'facts', side_effect=AssertionError('parsed again')):
            jobs._page_check(Round.objects.get(pk=round_.pk), document)
        self.assertEqual(Round.objects.get(pk=round_.pk).page_facts, first)

    def test_a_check_that_was_busy_is_made_again_on_the_next_pass(self):
        data = corpus.scan()
        self.document(data)
        round_ = jobs.start_round(self.enc, self.rev, Round.UPLOAD, self.user)
        document = fable_document.prepare(self.rev)
        with mock.patch.object(pagecheck, 'facts', return_value={'ok': False, 'error': 'busy'}):
            jobs._page_check(round_, document)
        self.assertEqual(Round.objects.get(pk=round_.pk).page_facts['error'], 'busy')
        jobs._page_check(Round.objects.get(pk=round_.pk), document)
        self.assertTrue(Round.objects.get(pk=round_.pk).page_facts['ok'])

    def test_a_later_round_of_the_same_bytes_reuses_the_record(self):
        self.document(corpus.scan(ocr=30))
        first, _ = self.code()
        with mock.patch.object(pagecheck, 'facts', side_effect=AssertionError('parsed again')):
            second, _ = self.code(trigger=Round.ANSWERS)
        self.assertEqual((first.number, second.number, second.state), (1, 2, Round.DONE))
        self.assertEqual(second.page_facts, first.page_facts)
        self.assertEqual(second.page_facts['warnings'], [{'kind': 'hidden_text', 'pages': [1]}])

    def test_a_word_files_facts_are_each_rounds_own_conversion(self):
        scanned, typed = corpus.scan(), corpus.typed()
        self.document(WORD, filename='synthetic.docx', media_type=fable_document.DOCX)
        with mock.patch.object(fable_document, 'convert_docx', side_effect=[scanned, typed]), \
                mock.patch.object(fable_document, 'needs_fresh_conversion', return_value=True):
            first, _ = self.code()
            second, _ = self.code(trigger=Round.ANSWERS)
        for round_, data, warnings in ((first, scanned, [{'kind': 'picture', 'pages': [1]}]), (second, typed, [])):
            with self.subTest(round=round_.number):
                self.assertEqual(round_.state, Round.DONE)
                self.assertEqual(round_.view_pdf_sha256, hashlib.sha256(data).hexdigest())
                self.assertEqual(round_.page_facts['pdf_sha256'], round_.view_pdf_sha256)
                self.assertEqual(round_.page_facts['warnings'], warnings)


class FailureTests(PageCheckCase):
    def test_a_parse_that_raises_never_fails_the_round(self):
        self.document(corpus.scan())
        with mock.patch.object(pagecheck, 'facts', side_effect=RuntimeError('a word from the file: QUOKKA')), \
                self.assertLogs('studio.jobs', level='ERROR') as logs:
            round_, fake = self.code()
        # release 5.1 (R51-6): stored as not checked, so the page never reads as a round coded before there was a check
        self.assertEqual((round_.state, round_.page_facts['ok'], round_.page_facts['error']), (Round.DONE, False, 'failed'))
        self.assertEqual(fake.roles(), ['reader', 'checker'])
        self.assertEqual(len(logs.output), 1)
        self.assertIn('its pages were not checked (RuntimeError)', logs.output[0])
        self.assertNotIn('QUOKKA', logs.output[0])

    def test_a_database_failure_writing_the_facts_never_fails_the_round(self):
        self.document(corpus.scan())
        real = jobs._update_round

        def update(round_, **fields):
            if 'page_facts' in fields:
                raise DatabaseError('a refused row, quoting QUOKKA')
            return real(round_, **fields)

        with mock.patch.object(jobs, '_update_round', update), \
                self.assertLogs('studio.jobs', level='ERROR') as logs:
            round_, fake = self.code()
        self.assertEqual((round_.state, round_.page_facts), (Round.DONE, None))
        self.assertEqual(fake.roles(), ['reader', 'checker'])
        self.assertIn('(DatabaseError)', logs.output[0])
        self.assertNotIn('QUOKKA', '\n'.join(logs.output))

    def test_a_file_that_cannot_be_checked_is_recorded_not_checked_and_coded(self):
        self.document(f.PDF_BYTES)  # the coding tests' bytes, which no reader can open
        round_, fake = self.code()
        self.assertEqual(round_.state, Round.DONE)
        self.assertEqual((round_.page_facts['ok'], round_.page_facts['error']), (False, 'unreadable'))
        self.assertEqual(pagecheck.page_check(round_.page_facts)['state'], 'not_checked')
        self.assertEqual(fake.roles(), ['reader', 'checker'])

    def test_a_check_past_its_limits_is_not_checked_and_the_round_goes_on(self):
        self.document(corpus.scan())
        with mock.patch.object(pagecheck, 'facts', return_value={'ok': False, 'error': 'time'}):
            round_, _fake = self.code()
        self.assertEqual((round_.state, round_.page_facts['error']), (Round.DONE, 'time'))
        self.assertEqual(settings.STALE_RUNNING_SECONDS, 600)
