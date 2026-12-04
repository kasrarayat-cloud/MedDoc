"""Release 3, the lead's D-X-123 (decisions-23, after P1's stop): with ICD-10 on, both reads of a round - the reader
and the checker, with ICD10=on and with ICD10=checker - are told, after the practice's information, the codes the
release in force for the round's date of service added against the installed release before it, each with its official
title (studio.reference.icd10cm.release_added). It is read from the installed lists and the date alone - the date a
member corrected when there is one (studio.jobs._lists_date) - and never from the note; nothing is told when no release
before the one in force is installed or it added no code; and with ICD-10 off nothing is read and both reads are sent
release 2's texts.

A later pass of a round that reuses its paid reader - a Resume, a requeue - tells its checker the block that reader was
told, from the reader's own stored request, never the lists read again, so a release installed between two passes never
gives the checker another release in force than its reader; a stored reader text that is not the round's fails the
round before its checker is sent (lane DX repair, request-0: AcrossAnInstallTests).

The shipped job path with studio.reference.icd10cm itself (no seam replaced, as tests/test_r3_dx_lists.py runs it), over
three synthetic releases written into lane R's tables in the windows of the three pinned ones - FY2026-April adds K57.30
to FY2026-October, FY2027 adds K31.B and K6A.01 to FY2026-April (and a synthetic FY2027-April, installed between two
passes, adds K59.81 to FY2027). Synthetic data only; the codes are test values, never coding advice; no archive is read
and nothing reaches the network."""
import tempfile
from datetime import date, datetime
from datetime import timezone as dt_timezone
from pathlib import Path
from unittest import mock

from django.db import DatabaseError
from django.test import TestCase, override_settings

from studio import decisions, jobs, models
from studio.fable import client as fable_client
from studio.fable import prompts
from studio.fable import result as fable_result
from studio.reference import icd10cm
from tests.support import coding as f
from tests.support import rounds as r

Round = models.CodingRound
ON = override_settings(ICD10='on', AUTO_ANSWER='off', FEATURE_SPECIALTIES=('gastroenterology',))
CHECKER = override_settings(ICD10='checker', AUTO_ANSWER='off', FEATURE_SPECIALTIES=('gastroenterology',))
OFF = override_settings(ICD10='off', AUTO_ANSWER='off', FEATURE_SPECIALTIES=('gastroenterology',))
CLOSING = '\n\nCheck it against the document.'
BASE = (('Z12.11', True), ('K63.5', True), ('K21.0', False), ('K21.00', True))
# (version, fiscal year, effective start, its codes: (code, valid for submission)), each before the one after it
RELEASES = (('FY2026-October', 2026, date(2025, 10, 1), BASE),
            ('FY2026-April', 2026, date(2026, 4, 1), BASE + (('K57.30', True),)),
            ('FY2027', 2027, date(2026, 10, 1), BASE + (('K57.30', True), ('K31.B', True), ('K6A', False),
                                                        ('K6A.01', True))))
APRIL_LINE = 'K57.30 Synthetic title of K57.30'  # what FY2026-April added
FY27_LINES = ('K31.B Synthetic title of K31.B', 'K6A.01 Synthetic title of K6A.01')  # what FY2027 added
APRIL_DAY, FY27_DAY = '2026-05-01', '2026-10-05'


def install(*versions):
    """The synthetic releases named (all three when none is), in lane R's tables as the importer would leave them -
    every field fixed, never now."""
    for version, fiscal_year, start, codes in RELEASES:
        if versions and version not in versions:
            continue
        release = models.DiagnosisRelease.objects.create(
            version=version, fiscal_year=fiscal_year, effective_start=start, fiscal_year_end=date(fiscal_year, 9, 30),
            archive_url=f'https://ftp.cdc.gov/pub/synthetic-lane-dx-{version.lower()}.zip',
            archive_name=f'synthetic-lane-dx-{version.lower()}.zip', archive_size=1, archive_sha256='0' * 64,
            codes_member='codes.txt', codes_sha256='1' * 64, order_member='order.txt', order_sha256='2' * 64,
            valid_count=sum(1 for _, valid in codes if valid), header_count=sum(1 for _, valid in codes if not valid),
            retrieved_at=datetime(2026, 11, 1, 12, 0, tzinfo=dt_timezone.utc), source_note='Synthetic, for lane DX.')
        models.DiagnosisCode.objects.bulk_create([
            models.DiagnosisCode(release=release, code=code, valid=valid, order_number=number,
                                 short_title=f'Synthetic {code}', title=f'Synthetic title of {code}')
            for number, (code, valid) in enumerate(codes, start=1)])


class _Crash(BaseException):
    """A worker that dies: nothing catches it."""


class ReleaseInForceCase(TestCase):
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

    def setUp(self):
        self.ws = f.workspace('GI practice', slug=f.GI)
        self.user = f.member(self.ws)

    def document(self, service_date=FY27_DAY, corrected=None, text=None):
        enc = f.encounter(self.ws, self.user, service_date=service_date, insurance='medicare')
        if corrected is not None:  # the answers endpoint's correction, beside the date entered at upload (D-X-65)
            models.Encounter.objects.filter(pk=enc.pk).update(user_values={
                'service_date': service_date, 'insurance': 'medicare', 'service_date_corrected': corrected})
            enc.refresh_from_db()
        rev = f.paste(enc, self.user, text=text) if text is not None else f.upload(enc, self.user)
        return enc, rev

    def code(self, enc, rev, reader=r.READER_DX, checker=r.CHECKER_DX):
        fake = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(reader)),
                           checker=f.succeeded(r.dx_checker_message(checker)))
        round_ = jobs.start_round(enc, rev, Round.UPLOAD, self.user)
        with mock.patch.object(fable_client, 'coder', return_value=fake):
            jobs.run_job(jobs.claim_next())
        round_.refresh_from_db()
        self.assertEqual(round_.state, Round.DONE)
        return round_, fake

    @staticmethod
    def texts(fake):
        """{role: the user text} of each request sent."""
        return {role: request.params['messages'][0]['content'][1]['text'] for role, request in fake.calls}

    def block(self, service_date):
        """icd10cm.release_added's block for ``service_date``, the function D-X-123 names."""
        found = getattr(icd10cm, 'release_added', None)
        self.assertTrue(callable(found), 'icd10cm.release_added is missing (D-X-123)')
        return found(service_date)

    def expected(self, round_, block, *, facts=''):
        """(the reader's text, the checker's text) a round coded with ICD-10 on is sent with ``block``: release 2's
        reader text and the DX checker text, each with the block after the practice's information - the reader's last
        part, the checker's before its closing request."""
        context = round_.context
        reader = prompts.reader_instruction(context)
        checker = prompts.checker_instruction_dx(context, fable_result.listing(r.READER_DX, diagnoses=True), facts)
        self.assertTrue(checker.endswith(f'{prompts.practice_context(context)}{CLOSING}'))
        if block:
            reader, checker = f'{reader}\n\n{block}', f'{checker[:-len(CLOSING)]}\n\n{block}{CLOSING}'
        return reader, checker

    def checker_facts(self, round_):
        facts = icd10cm.checker_facts([(row['line'], row['reference']) for row in round_.diagnoses[:2]])
        # release 4.1 (D-R41-6, the lead's D569; moved on purpose): a round coded with ICD10=checker is also given the
        # official ICD-10-CM text, for the release and the date its first lookup kept - no archive installed here, so
        # the guidelines alone, under the heading that names them alone (REPAIR-1, INST-2); the rows are the reader's
        # diagnoses whose code the release's list holds (D-R41-6 as amended, ID-1); studio.reference.icd10cm_official
        # renders it (tests/test_r41_icd_official.py holds it)
        from studio.reference import icd10cm_official
        lookup = round_.diagnosis_reference['lookups'][0]
        releases = {fact.get('release') for fact in jobs._references(lookup).values() if isinstance(fact, dict)} - {None}
        self.assertEqual(len(releases), 1)
        release = releases.pop()
        block = icd10cm_official.checker_block(jobs._official_rows(r.READER_DX, lookup, release), release,
                                               date.fromisoformat(round_.diagnosis_reference['service_date_used']), None)
        self.assertTrue(block.startswith('Official ICD-10-CM text for the date of service '))
        self.assertIn("the Official Guidelines' sections below - reference, not advice.", block.split('\n')[0])
        return f'{facts}\n\n{block}'


class BothReadsAreToldTests(ReleaseInForceCase):
    def test_both_reads_are_told_what_the_release_in_force_added_with_icd10_on_and_checker(self):
        install()
        for mode in (ON, CHECKER):
            with self.subTest(icd10=mode.options['ICD10']):
                with mode:
                    enc, rev = self.document()
                    round_, fake = self.code(enc, rev)
                texts = self.texts(fake)
                self.assertEqual(list(texts), ['reader', 'checker'])
                for role, text in texts.items():
                    with self.subTest(role=role):
                        for line in FY27_LINES:  # FY2027's own additions, each once, after the practice's information
                            self.assertEqual(text.count(f'\n{line}'), 1, line)
                            self.assertGreater(text.index(line), text.index('Information from the practice'))
                        self.assertNotIn(APRIL_LINE, text)  # the release before it had that one already
                block = self.block(FY27_DAY)
                self.assertEqual(block.splitlines()[1:], list(FY27_LINES))
                facts = self.checker_facts(round_) if mode.options['ICD10'] == 'checker' else ''
                self.assertEqual((texts['reader'], texts['checker']), self.expected(round_, block, facts=facts))

    def test_each_installed_release_tells_its_own_additions(self):
        # the right release for a date in each of the three windows: FY2026-October has none installed before it,
        # FY2026-April tells K57.30, FY2027 K31.B and K6A.01
        install()
        for day, lines in (('2026-01-15', ()), (APRIL_DAY, (APRIL_LINE,)), (FY27_DAY, FY27_LINES)):
            with self.subTest(day=day):
                with ON:
                    enc, rev = self.document(service_date=day)
                    round_, fake = self.code(enc, rev)
                texts = self.texts(fake)
                for line in (APRIL_LINE, *FY27_LINES):
                    for role, text in texts.items():
                        self.assertEqual(f'\n{line}' in text, line in lines, (role, line))
                self.assertEqual((texts['reader'], texts['checker']), self.expected(round_, self.block(day)))

    def test_icd10_off_reads_no_release_and_is_sent_release_2_s_texts(self):
        # D-X-41 with D-X-123: a round coded with ICD-10 off is sent release 2's texts byte for byte, though the lists
        # hold releases that would tell something for its date - the block is never even read
        install()
        self.assertTrue(hasattr(jobs, '_icd10_release'), 'studio.jobs reads no release block (D-X-123)')
        with OFF, mock.patch.object(jobs, '_icd10_release', wraps=jobs._icd10_release) as read:
            enc, rev = self.document()
            round_, fake = self.code(enc, rev, r.READER, r.CHECKER)
        read.assert_not_called()
        texts = self.texts(fake)
        self.assertEqual(texts, {'reader': prompts.reader_instruction(round_.context),
                                 'checker': prompts.checker_instruction(round_.context, fable_result.listing(r.READER))})
        self.assertNotIn('icd10', round_.context)
        self.assertTrue(self.block(FY27_DAY))  # the control: the same lists do tell something for this date


class TheDateChoosesTheReleaseTests(ReleaseInForceCase):
    def test_the_corrected_date_chooses_the_release_when_there_is_one(self):
        install()
        for typed, corrected, told, untold in ((APRIL_DAY, '2026-10-30', FY27_LINES, (APRIL_LINE,)),
                                               (FY27_DAY, APRIL_DAY, (APRIL_LINE,), FY27_LINES)):
            with self.subTest(typed=typed, corrected=corrected):
                with ON:
                    enc, rev = self.document(service_date=typed, corrected=corrected)
                    round_, fake = self.code(enc, rev)
                self.assertEqual(round_.context['service_date_corrected'], corrected)
                for role, text in self.texts(fake).items():
                    for line in told:
                        self.assertIn(f'\n{line}', text, role)
                    for line in untold:
                        self.assertNotIn(line, text, role)
                block = self.block(corrected)
                self.assertNotEqual(block, self.block(typed))  # the typed date would have told another release
                self.assertIn(f'the date of service {corrected}.', block.splitlines()[0])
                texts = self.texts(fake)
                self.assertEqual((texts['reader'], texts['checker']), self.expected(round_, block))

    def test_the_note_never_reaches_the_computation(self):
        # what is told is computed from the round's date alone: release_added is called with that date and nothing
        # else, once a pass, and two documents of different words with the same date are told the same block
        install()
        found = getattr(icd10cm, 'release_added', None)
        self.assertTrue(callable(found), 'icd10cm.release_added is missing (D-X-123)')
        marker = 'ZQX-NOTE-MARKER-9137'
        notes = (f'SYNTHETIC NOTE {marker}: colonoscopy to the cecum; a 6 mm polyp removed by cold snare.',
                 'SYNTHETIC NOTE: an unrelated pasted text, of other words entirely.')
        blocks = []
        with ON, mock.patch.object(icd10cm, 'release_added', wraps=found) as computed:
            for note in notes:
                enc, rev = self.document(text=note)
                _round, fake = self.code(enc, rev)
                texts = self.texts(fake)
                blocks.append(texts['reader'][len(prompts.reader_instruction(_round.context)):])
                self.assertTrue(texts['checker'].endswith(f'{blocks[-1]}{CLOSING}'))
        self.assertEqual([(call.args, call.kwargs) for call in computed.call_args_list],
                         [((date(2026, 10, 5),), {}), ((date(2026, 10, 5),), {})])
        self.assertTrue(all(type(call.args[0]) is date for call in computed.call_args_list))
        self.assertEqual(blocks[0], blocks[1])
        self.assertEqual(blocks[0], f'\n\n{self.block(FY27_DAY)}')
        self.assertNotIn(marker, blocks[0])
        self.assertFalse(any(marker in repr(call) for call in computed.call_args_list))


class NothingToTellTests(ReleaseInForceCase):
    def assert_untold(self, service_date):
        with ON:
            enc, rev = self.document(service_date=service_date)
            round_, fake = self.code(enc, rev)
        texts = self.texts(fake)
        self.assertEqual((texts['reader'], texts['checker']), self.expected(round_, ''))
        self.assertNotIn('Synthetic title of', texts['reader'] + texts['checker'])

    def test_no_block_when_no_release_is_before_the_one_in_force_or_none_covers_the_date(self):
        install()
        self.assert_untold('2026-01-15')  # FY2026-October: none installed before it
        self.assert_untold('2027-10-05')  # no installed release covers it
        self.assert_untold(None)  # no date entered

    def test_no_block_when_the_release_before_is_not_installed(self):
        install('FY2027')
        self.assert_untold(FY27_DAY)

    def test_no_block_when_the_release_in_force_added_no_code(self):
        install('FY2026-October')
        version, fiscal_year, start, _codes = RELEASES[1]
        release = models.DiagnosisRelease.objects.create(  # an April release with October's codes: its delta is empty
            version=version, fiscal_year=fiscal_year, effective_start=start, fiscal_year_end=date(fiscal_year, 9, 30),
            archive_url='https://www.cms.gov/files/zip/synthetic-lane-dx-empty.zip',
            archive_name='synthetic-lane-dx-empty.zip', archive_size=1, archive_sha256='3' * 64,
            codes_member='codes.txt', codes_sha256='4' * 64, order_member='order.txt', order_sha256='5' * 64,
            valid_count=3, header_count=1, retrieved_at=datetime(2026, 11, 1, 12, 0, tzinfo=dt_timezone.utc),
            source_note='Synthetic, for lane DX.')
        models.DiagnosisCode.objects.bulk_create([
            models.DiagnosisCode(release=release, code=code, valid=valid, order_number=number,
                                 short_title=f'Synthetic {code}', title=f'Synthetic title of {code}')
            for number, (code, valid) in enumerate(BASE, start=1)])
        self.assert_untold(APRIL_DAY)


class LaterRoundsAreToldTests(ReleaseInForceCase):
    """Lane DX repair, falsegreen-0: D-X-123 holds for every round coded with ICD-10 on, not the first alone - an answers
    round (the one D-X-125 judges the line on), a Retry, and a round after a date corrected with the answers (a
    corrected date exists only after a round: decisions.record_changes refuses one with none) - each read from that
    round's own date."""

    def next_round(self, round_):
        fake = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(r.READER_DX)),
                           checker=f.succeeded(r.dx_checker_message(r.CHECKER_DX)))
        with mock.patch.object(fable_client, 'coder', return_value=fake):
            jobs.run_job(jobs.claim_next())
        round_.refresh_from_db()
        self.assertEqual(round_.state, Round.DONE)
        return self.texts(fake)

    def test_an_answers_round_is_told_the_release_in_force(self):
        install()
        for mode in (ON, CHECKER):
            with self.subTest(icd10=mode.options['ICD10']), mode:
                enc, rev = self.document()
                first, _ = self.code(enc, rev)
                second = decisions.record_answers(enc, self.user, [(decisions.round_questions(first)[0][0], 'No.')])
                self.assertEqual((second.number, second.trigger), (2, Round.ANSWERS))
                texts = self.next_round(second)
                facts = self.checker_facts(second) if mode.options['ICD10'] == 'checker' else ''
                self.assertEqual((texts['reader'], texts['checker']),
                                 self.expected(second, self.block(FY27_DAY), facts=facts))
                for text in texts.values():
                    for line in FY27_LINES:
                        self.assertIn(f'\n{line}', text)

    def test_a_retry_is_told_the_release_in_force(self):
        install()
        with ON:
            enc, rev = self.document()
            first = jobs.start_round(enc, rev, Round.UPLOAD, self.user)
            unreadable = f.FakeCoder(reader=f.succeeded(f.message([f.text_block('No result.')])))
            with mock.patch.object(fable_client, 'coder', return_value=unreadable):
                jobs.run_job(jobs.claim_next())
            first.refresh_from_db()
            self.assertEqual(first.state, Round.FAILED)
            second = decisions.retry(enc, self.user)
            self.assertEqual((second.number, second.trigger), (2, Round.RETRY))
            texts = self.next_round(second)
        self.assertEqual((texts['reader'], texts['checker']), self.expected(second, self.block(FY27_DAY)))
        for text in texts.values():
            for line in FY27_LINES:
                self.assertIn(f'\n{line}', text)

    def test_a_date_corrected_with_the_answers_chooses_the_next_round_s_release(self):
        # round 1 is told what FY2026-April added, for its typed date; round 2 what FY2027 added, for its corrected one
        install()
        corrected = '2026-10-30'
        with ON:
            enc, rev = self.document(service_date=APRIL_DAY)
            first, fake = self.code(enc, rev)
            told = self.texts(fake)
            self.assertEqual((told['reader'], told['checker']), self.expected(first, self.block(APRIL_DAY)))
            second = decisions.record_changes(enc, self.user,
                                              decisions.change_send({'service_date': corrected}, service_date=corrected))
            self.assertEqual((second.trigger, second.context.get('service_date_corrected')), (Round.ANSWERS, corrected))
            texts = self.next_round(second)
        self.assertEqual((texts['reader'], texts['checker']), self.expected(second, self.block(corrected)))
        for text in texts.values():
            self.assertNotIn(APRIL_LINE, text)
            for line in FY27_LINES:
                self.assertIn(f'\n{line}', text)


class ListsUnreadableTests(ReleaseInForceCase):
    def test_a_database_error_reading_the_block_fails_the_round_before_any_send(self):
        # the block is read before the reader is built: a database error there is the coding stage's own unexpected
        # error - the round fails and nothing is sent, so no read is ever sent without the block its round should carry
        install()
        self.assertTrue(callable(getattr(icd10cm, 'release_added', None)), 'icd10cm.release_added is missing')
        fake = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(r.READER_DX)),
                           checker=f.succeeded(r.dx_checker_message(r.CHECKER_DX)))
        with ON:
            enc, rev = self.document()
            round_ = jobs.start_round(enc, rev, Round.UPLOAD, self.user)
            with mock.patch.object(icd10cm, 'release_added', side_effect=DatabaseError('synthetic: unreadable')), \
                    mock.patch.object(fable_client, 'coder', return_value=fake), \
                    self.assertLogs('studio.jobs', 'ERROR'):
                jobs.run_job(jobs.claim_next())
        round_.refresh_from_db()
        self.assertEqual(round_.state, Round.FAILED)
        self.assertEqual(fake.calls, [])
        self.assertFalse(models.ProviderRun.objects.filter(encounter=enc).exists())


class ResumeTests(ReleaseInForceCase):
    def test_a_resumed_checker_is_sent_as_first_built_with_the_block(self):
        # a Resume reuses the reader's paid read and builds the checker again, with the same block read again from the
        # same lists and the same date: the request first built, byte for byte (R3-6)
        install()
        with ON:
            enc, rev = self.document()
            reader_fake = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(r.READER_DX)))
            round_ = jobs.start_round(enc, rev, Round.UPLOAD, self.user)
            job = jobs.claim_next()
            real_send, built = jobs._send, {}

            def send(job_, round_arg, purpose, request, coder):
                if purpose == jobs.CHECKER:
                    built['checker'] = request
                    raise _Crash()
                return real_send(job_, round_arg, purpose, request, coder)
            with mock.patch.object(fable_client, 'coder', return_value=reader_fake), \
                    mock.patch.object(jobs, '_send', side_effect=send):
                with self.assertRaises(_Crash):
                    jobs.run_job(job)
            jobs.mark_stale(startup=True)
            fake = f.FakeCoder(checker=f.succeeded(r.dx_checker_message(r.CHECKER_DX)))
            jobs.resume(enc, self.user)
            with mock.patch.object(fable_client, 'coder', return_value=fake):
                jobs.run_job(jobs.claim_next())
        round_.refresh_from_db()
        self.assertEqual(round_.state, Round.DONE)
        self.assertEqual([role for role, _ in fake.calls], ['checker'])  # the reader's paid read reused
        resumed = fake.calls[0][1]
        self.assertEqual(resumed.sha256, built['checker'].sha256)
        for line in FY27_LINES:
            self.assertIn(f'\n{line}', resumed.params['messages'][0]['content'][1]['text'])


# a synthetic FY2027-April installed between two passes of one round, as an April update is: the release in force from
# 2027-04-01 (it adds K59.81 to FY2027), and beside it FY2027 is named FY2027-October (R-r1-read-4)
APRIL_UPDATE_CODES = RELEASES[2][3] + (('K59.81', True),)
APRIL_UPDATE_LINE = 'K59.81 Synthetic title of K59.81'
APRIL_UPDATE_DAY = '2027-04-05'


def install_april_update():
    release = models.DiagnosisRelease.objects.create(
        version='FY2027-April', fiscal_year=2027, effective_start=date(2027, 4, 1), fiscal_year_end=date(2027, 9, 30),
        archive_url='https://www.cms.gov/files/zip/synthetic-lane-dx-fy2027-april.zip',
        archive_name='synthetic-lane-dx-fy2027-april.zip', archive_size=1, archive_sha256='6' * 64,
        codes_member='codes.txt', codes_sha256='7' * 64, order_member='order.txt', order_sha256='8' * 64,
        valid_count=sum(1 for _, valid in APRIL_UPDATE_CODES if valid),
        header_count=sum(1 for _, valid in APRIL_UPDATE_CODES if not valid),
        retrieved_at=datetime(2026, 11, 1, 12, 0, tzinfo=dt_timezone.utc), source_note='Synthetic, for lane DX.')
    models.DiagnosisCode.objects.bulk_create([
        models.DiagnosisCode(release=release, code=code, valid=valid, order_number=number,
                             short_title=f'Synthetic {code}', title=f'Synthetic title of {code}')
        for number, (code, valid) in enumerate(APRIL_UPDATE_CODES, start=1)])


class AcrossAnInstallTests(ReleaseInForceCase):
    """Lane DX repair, request-0: a later pass of a round that reuses its paid reader - a Resume after the worker died, a
    requeue when every provider slot was in use - tells its checker the block that reader was told, from the reader's
    own stored request: a release installed between the two passes never gives the checker another release in force
    than its reader, and the checker sent is the request first built (R3-6; D-X-54). A stored reader text that is not
    this round's fails the round before its checker is sent."""

    def interrupted(self, mode, day, interrupt):
        """Pass one of a round coded on ``day``: the reader sent and paid, then the checker's send interrupted - 'crash'
        (the worker dies at the send: the stale sweep, then a member's Resume) or 'requeue' (no provider slot free: the
        job queued again) - and the checker request that pass built."""
        reader_fake = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(r.READER_DX)))
        real_send, real_take, built, taken = jobs._send, jobs._take_slot, {}, []

        def send(job_, round_arg, purpose, request, coder, **kwargs):
            if purpose == jobs.CHECKER:
                built['checker'] = request
                if interrupt == 'crash':
                    raise _Crash()
            return real_send(job_, round_arg, purpose, request, coder, **kwargs)

        def take():
            taken.append(True)
            if interrupt == 'requeue' and len(taken) > 1:  # the checker's turn: every provider slot in use
                raise jobs.Requeue('every provider slot is in use')
            return real_take()
        with mode:  # the round's mode is fixed when it is made (D-X-54)
            enc, rev = self.document(service_date=day)
            round_ = jobs.start_round(enc, rev, Round.UPLOAD, self.user)
            job = jobs.claim_next()
            with mock.patch.object(fable_client, 'coder', return_value=reader_fake), \
                    mock.patch.object(jobs, '_send', side_effect=send), mock.patch.object(jobs, '_take_slot', take), \
                    mock.patch.object(jobs, 'REQUEUE_SECONDS', 0):
                if interrupt == 'crash':
                    with self.assertRaises(_Crash):
                        jobs.run_job(job)
                    jobs.mark_stale(startup=True)
                    jobs.resume(enc, self.user)
                else:
                    jobs.run_job(job)
        round_.refresh_from_db()
        self.assertEqual(round_.state, Round.QUEUED)
        self.assertEqual([role for role, _ in reader_fake.calls], ['reader'])
        self.assertIn('checker', built)
        return enc, round_, built['checker']

    def second_pass(self, mode, round_):
        fake = f.FakeCoder(checker=f.succeeded(r.dx_checker_message(r.CHECKER_DX)))
        with mode, mock.patch.object(fable_client, 'coder', return_value=fake):
            jobs.run_job(jobs.claim_next())
        round_.refresh_from_db()
        return fake

    def stored_reader_text(self, round_):
        run = models.ProviderRun.objects.get(pk=round_.reader_run_id)
        return run.request_body['messages'][0]['content'][1]['text']

    def assert_told_as_its_reader(self, mode, day, interrupt):
        install()
        told = self.block(day)  # what the reader is told on pass one
        self.assertTrue(told)
        enc, round_, first_built = self.interrupted(mode, day, interrupt)
        install_april_update()  # between the two passes
        self.assertNotEqual(self.block(day), told)  # the control: the lists read again now tell another block
        fake = self.second_pass(mode, round_)
        self.assertEqual(round_.state, Round.DONE)
        self.assertEqual([role for role, _ in fake.calls], ['checker'])  # the paid reader reused, never sent again
        resumed = fake.calls[0][1]
        self.assertEqual(resumed.sha256, first_built.sha256)  # the request first built (R3-6)
        facts = self.checker_facts(round_) if mode.options['ICD10'] == 'checker' else ''
        reader, checker = self.expected(round_, told, facts=facts)
        self.assertEqual(self.stored_reader_text(round_), reader)
        self.assertEqual(resumed.params['messages'][0]['content'][1]['text'], checker)
        self.assertNotIn(APRIL_UPDATE_LINE, checker)

    def test_a_resumed_checker_is_told_its_reader_s_block_after_an_april_update_with_icd10_on(self):
        self.assert_told_as_its_reader(ON, APRIL_UPDATE_DAY, 'crash')

    def test_a_resumed_checker_is_told_its_reader_s_block_after_an_april_update_with_icd10_checker(self):
        self.assert_told_as_its_reader(CHECKER, APRIL_UPDATE_DAY, 'crash')

    def test_a_requeued_checker_is_told_its_reader_s_block_after_an_april_update(self):
        self.assert_told_as_its_reader(ON, APRIL_UPDATE_DAY, 'requeue')

    def test_a_resumed_checker_keeps_its_reader_s_name_of_the_release_the_april_update_renames(self):
        # the release in force is FY2027 on both passes, but the April update names it FY2027-October in a block read
        # again: the checker keeps the heading its reader was told
        self.assert_told_as_its_reader(ON, FY27_DAY, 'crash')

    def test_a_reader_told_no_block_gives_its_checker_none_after_a_release_before_it_is_installed(self):
        install('FY2027')
        self.assertEqual(self.block(FY27_DAY), '')  # no release before FY2027: the reader is told nothing
        enc, round_, first_built = self.interrupted(ON, FY27_DAY, 'crash')
        install('FY2026-October', 'FY2026-April')  # between the two passes
        self.assertTrue(self.block(FY27_DAY))  # the control: the lists read again now tell FY2027's additions
        fake = self.second_pass(ON, round_)
        self.assertEqual(round_.state, Round.DONE)
        self.assertEqual([role for role, _ in fake.calls], ['checker'])
        resumed = fake.calls[0][1]
        self.assertEqual(resumed.sha256, first_built.sha256)
        self.assertEqual((self.stored_reader_text(round_), resumed.params['messages'][0]['content'][1]['text']),
                         self.expected(round_, ''))

    def test_a_reused_reader_whose_stored_text_is_not_this_round_s_fails_the_round_before_its_checker(self):
        # fail closed: a stored reader text that is neither the round's reader text alone nor that text and a release
        # block - another context's text, or the round's with a passage that is no block after it (a shorter practice
        # context's text read against a longer one) - fails the round, and no checker is sent
        install()
        others = {'another reader text': lambda base: prompts.reader_instruction({'service_date': '2026-10-06'}),
                  'no block after it': lambda base: f'{base}\n\nThe practice answered earlier questions:\nQ: A?\nA: B.'}
        for name, stored in others.items():
            with self.subTest(stored=name):
                enc, round_, _built = self.interrupted(ON, FY27_DAY, 'crash')
                real_reused = jobs._reused

                def reused(round_arg, purpose):
                    run = real_reused(round_arg, purpose)
                    if run is not None and purpose == jobs.READER:  # the stored request, changed in memory only
                        body = run.request_body
                        body['messages'][0]['content'][1]['text'] = stored(
                            prompts.reader_instruction(round_arg.context))
                        run.request_body = body
                    return run
                fake = f.FakeCoder(checker=f.succeeded(r.dx_checker_message(r.CHECKER_DX)))
                with ON, mock.patch.object(fable_client, 'coder', return_value=fake), \
                        mock.patch.object(jobs, '_reused', side_effect=reused), self.assertLogs('studio.jobs', 'ERROR'):
                    jobs.run_job(jobs.claim_next())
                round_.refresh_from_db()
                self.assertEqual(round_.state, Round.FAILED)
                self.assertEqual(fake.calls, [])  # no checker sent
                self.assertFalse(models.ProviderRun.objects.filter(scope__round=str(round_.pk),
                                                                   purpose=jobs.CHECKER).exists())
