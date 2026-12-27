"""What CMS's file says of a HCPCS Level II code the first coder wrote that is not in force on the date of service, told
to the second check, and the page's sentence of what the second check would report
(docs/foundation/rulings/2026-12-27-cpt-studio-hcpcs-entries.md, HE-1 to HE-6).

The importer on synthetic files in the Alpha-Numeric HCPCS file's layout: each code's long words and its days as the
file states them and nothing else of its record, the whole file refused for a code of another shape - CPT's, a dental
one - or a record out of its layout, and one zip loaded once as modifiers and once as codes, never twice as one kind
(ImportTests). The file a round is made with, the newest begun on its day (TheFileOfTheDayTests). The words, letter for
letter: the entry of each code written that is not in force on the day and of no other, the codes in force that began
the day after such a code's last one, and nothing when every code is in force; a day's codes left out whole where they
would pass the bound, and the line that says so (TheWordsTests). The round, through the shipped job path with the fake
coder: the second check alone is told, on every payer's claim, in its facts, and nothing but its words moves; a round
whose codes are all in force is asked what it is asked without the file, byte for byte; a later pass builds the request
first built; a file no longer installed as kept ends the round before anything is counted for its second check
(TheRoundTests). And the page's sentence, the second check's own stored answer (WhatItWouldReportTests), and the draft
report that prints it, one stored without it made again (WhereItIsPrintedTests).

The entries of J1885, J3370 and those CODES adds are CMS's own (its January 2027 file); every other code, word and day
here is made up. Nothing is sent; nothing reaches the network.
"""
import json
import re
from datetime import date
from unittest import mock

from django.core.management import call_command
from django.db import DatabaseError, connection
from django.test import SimpleTestCase, TestCase

from studio import customer, jobs, models
from studio.fable import client as fable_client
from studio.fable import prompts
from studio.fable import result as fable_result
from studio.models import ReferenceCodeFact, ReferenceSource
from studio.reference import cms_facts, hcpcs_codes, importers
from studio.reference.importers import HCPCS_CODES, HCPCS_MODIFIERS, ReferenceImportError
from tests.support import coding as f
from tests.support import rounds as r
from tests.test_cms_facts import (CHECKER_WITH_FACTS, HCPCS_MEMBER_OCT, HCPCS_URL, ICD_FACTS, OFF_WITH_FACTS,
                                  ON_NO_FACTS, ON_WITH_FACTS, Q1_2027, Q4, CodingPathCase, SourcesMixin, _Crash,
                                  hcpcs_line, hcpcs_members, line)
from tests.test_physician_report_r3 import listed_reports, recorded_state
from tests.test_reference import RETRIEVED

HCPCS_MEMBER_JAN = 'HCPC2027_JAN_ANWEB.txt'
APRIL = {'effective_start': date(2027, 4, 1), 'effective_end': date(2027, 6, 30)}
DAY = date(2027, 1, 12)


def entry(code, text, *, record_id='3', **fields):
    """One code's record in the file's layout: tests.test_cms_facts.hcpcs_line's, the code in positions 1-5 and the
    record id 3 (its first line) or 4 (a next line)."""
    record = hcpcs_line(code[3:], '7' if record_id == '3' else '8', text, **fields)
    return code + record[5:10] + record_id + record[11:]


LONG = 'SYNTHETIC service whose words run on past the first line of the record holding'
FILE = [
    # blanks written on past the record's last position, as one record of CMS's January 2026 file has them
    entry('G9871', LONG, short='SHORT service', added='20260101') + ' ' * 226,
    entry('G9871', 'them, to a second one', record_id='4', sequence='00200'),
    entry('J1885', 'Injection, ketorolac tromethamine, per 15 mg', short='SHORT ketorolac', added='19930101'),
    entry('J3370', 'Injection, vancomycin hcl, 500 mg', short='SHORT vancomycin', added='19860101',
          terminated='20250630'),
    hcpcs_line('LT', '7', 'SYNTHETIC left side descriptor'),
    ' ' * 296,  # the blank record the real files end with
]
CODES = [
    *FILE,
    # the day after J3370's last: two that are in force and one that has ended since; and one that ended with it
    entry('J3373', 'Injection, vancomycin hydrochloride, 10 mg', added='20250701'),
    entry('J0165', 'Injection, epinephrine, not otherwise specified, 0.1 mg', added='20250701'),
    entry('C9175', 'Injection, treosulfan, 50 mg', added='20250701', terminated='20250930'),
    entry('J0171', 'Injection, adrenalin, epinephrine, 0.1 mg', added='20110101', terminated='20250630'),
    # another last day and the code that began the day after, one after which none began, and two that meet in 2027
    entry('J1040', 'Injection, methylprednisolone acetate, 80 mg', added='19820101', terminated='20240331'),
    entry('J1010', 'Injection, methylprednisolone acetate, 1 mg', added='20240401'),
    entry('Q0247', 'Injection, sotrovimab, 500 mg', added='20210526', terminated='20241212'),
    entry('J7070', 'Infusion, d5w, 1000 cc', added='19820101', terminated='20270331'),
    entry('J7065', 'Infusion, dextrose 5% in water solution, 250 ml', added='20270401'),
]


def told(*lines, file='January-2027 (for 2027-01-01 to 2027-03-31)', day='date of service 2027-01-12',
         listed='whose days do not include the date of service') -> str:
    """The part with ``lines`` between its second and its last, written out here and never read from the module."""
    return '\n'.join((
        f"From CMS's HCPCS Level II file {file}, word for word; {day}. In brackets: the first and the last day a code "
        'may be used, both included. An entry says what a code means and when it may be used, not whether this '
        'document supports it or whether the thing has a line of its own on this claim.',
        f'Codes the first coder listed {listed}:', *lines,
        'For a code that was not in force on the day of the service: if you find its successor, here or from what you '
        "know, give it with its own units; if not, tell the office to look for it in CMS's current list, and do not "
        'write that there is none.'))


def began(day, after, *codes) -> tuple:
    """The lines of the ``codes`` that began on ``day``, written out here as well."""
    return (f"Codes that began on {day}, the day after the last one of {after}. CMS often begins a code's successor on "
            'that day, but the successor can also be an older code, or one that began later:', *codes)


def left_out(day, after, count) -> str:
    """The line that says the ``count`` codes that began on ``day`` are left out, written out here as well."""
    return (f'Codes that began on {day}, the day after the last one of {after}: {count}, not shown here for lack of '
            'room. The successor may be one of them.')


VANCOMYCIN = 'J3370 [1986-01-01 to 2025-06-30] Injection, vancomycin hcl, 500 mg'
METHYLPREDNISOLONE = 'J1040 [1982-01-01 to 2024-03-31] Injection, methylprednisolone acetate, 80 mg'
JULY = began('2025-07-01', 'J3370', 'J0165 Injection, epinephrine, not otherwise specified, 0.1 mg',
             'J3373 Injection, vancomycin hydrochloride, 10 mg')
APRIL_2024 = began('2024-04-01', 'J1040', 'J1010 Injection, methylprednisolone acetate, 1 mg')
UNDATED = {'day': 'no date of service was given, so go by the day the document states',
           'listed': 'that have a last day'}
PAST_THE_FILE = ', for which no newer file is installed here, so later changes are missing'


class CodesMixin(SourcesMixin):
    def load_codes(self, lines=None, *, release='January-2027', member=HCPCS_MEMBER_JAN, window=Q1_2027, **overrides):
        path, sha = self.archive(hcpcs_members(CODES if lines is None else lines, member), f'{release}.zip')
        return importers.import_cms_hcpcs_codes(path, **{
            'expected_sha256': sha, 'release': release, 'url': HCPCS_URL, 'retrieved_at': RETRIEVED, **window,
            **overrides})

    def load_october(self, lines=None):
        return self.load_codes(lines, release='October-2026', member=HCPCS_MEMBER_OCT, window=Q4)


class ImportTests(CodesMixin, TestCase):
    def test_each_code_is_kept_by_its_long_words_and_its_days_and_nothing_else_of_its_record(self):
        source = self.load_codes(FILE)
        self.assertEqual((source.kind, source.key, source.row_count), (HCPCS_CODES, 'cms-hcpcs-codes-january2027', 3))
        self.assertEqual({row.code: (row.modifier, row.facts) for row in source.facts.all()}, {
            'G9871': ('', {'descriptor': f'{LONG} them, to a second one', 'added': '2026-01-01', 'terminated': None}),
            'J1885': ('', {'descriptor': 'Injection, ketorolac tromethamine, per 15 mg', 'added': '1993-01-01',
                           'terminated': None}),
            'J3370': ('', {'descriptor': 'Injection, vancomycin hcl, 500 mg', 'added': '1986-01-01',
                           'terminated': '2025-06-30'})})
        self.assertIn('no CPT code or descriptor and no dental (D) code is imported', source.license_note)

    def test_three_lines_whose_trailing_blanks_are_cut_meet_with_one_space(self):
        source = self.load_codes([entry('G9871', 'SYNTHETIC first line', trimmed=True), *(
            entry('G9871', text, record_id='4', sequence=sequence, trimmed=True)
            for text, sequence in (('its second', '00200'), ('and its third', '00300')))])
        self.assertEqual(source.facts.get().facts['descriptor'], 'SYNTHETIC first line its second and its third')

    def test_a_file_that_is_not_as_cms_lays_it_out_is_refused_whole(self):
        first = entry('J3370', 'SYNTHETIC words')
        cases = {
            "code '99213' is not a Level II code": [first, entry('99213', 'SYNTHETIC words of a CPT-shaped code')],
            "code '0001F' is not a Level II code": [first, entry('0001F', 'SYNTHETIC words of a Category II code')],
            "code 'D0120' is not a Level II code": [first, entry('D0120', 'SYNTHETIC words of a dental code')],
            "code 'J337A' is not a Level II code": [first, entry('J337A', 'SYNTHETIC words')],
            'code J3370 appears twice': [first, first],
            'a next line of code J3370 that does not follow its first line': [entry('J3370', 'next', record_id='4')],
            'a next line of code J1885 that does not follow its first line': [
                first, entry('J1885', 'next', record_id='4')],
            'line of code J3370 that does not follow its first line': [
                first, ' ' * 296, entry('J3370', 'next', record_id='4')],  # a blank record between the two
            'a next line of code J3370 carries detail': [
                first, entry('J3370', 'next', record_id='4')[:120] + 'DETAIL'],
            "code J3370 has no descriptor": [entry('J3370', '')],
            "two lines of code J3370's descriptor meet with no space": [
                entry('J3370', 'Y' * 80), entry('J3370', 'Z', record_id='4')],
            'code J3370 has no added date': [entry('J3370', 'SYNTHETIC words', added='')],
            "added date '20261341' is not a calendar date": [entry('J3370', 'SYNTHETIC words', added='20261341')],
            "termination date '2025' is not a YYYYMMDD date": [entry('J3370', 'SYNTHETIC words', terminated='2025')],
            '321 positions where the record has 320': [first + 'X'],
            'printable ASCII': [first.replace('SYNTHETIC', 'SYNTH\tTIC')],
            "sequence number '00A00' is not five digits": [first[:5] + '00A00' + first[10:]],
            'not a code record (record id 3 or 4)': [first[:10] + '5' + first[11:]],
            'holds no code record': [hcpcs_line('LT', '7', 'SYNTHETIC left side descriptor')],
        }
        for problem, lines in cases.items():
            with self.subTest(problem=problem):
                with self.assertRaisesRegex(ReferenceImportError, re.escape(problem)):
                    self.load_codes(lines)
                self.assertFalse(ReferenceSource.objects.exists() or ReferenceCodeFact.objects.exists())
        with self.assertRaisesRegex(ReferenceImportError, 'is not in that month'):
            self.load_codes(release='October-2026', window=Q4)

    def test_one_zip_is_loaded_once_as_modifiers_and_once_as_codes_and_never_twice_as_one_kind(self):
        lines = [*FILE[:-1], hcpcs_line('RT', '7', 'SYNTHETIC right side descriptor')]
        modifiers = self.load_hcpcs(hcpcs_members(lines))
        codes = self.load_october(lines)
        self.assertEqual((modifiers.kind, codes.kind), (HCPCS_MODIFIERS, HCPCS_CODES))
        self.assertEqual(modifiers.sha256, codes.sha256)
        self.assertEqual([set(source.facts.values_list('code', flat=True)) for source in (modifiers, codes)],
                         [{'LT', 'RT'}, {'G9871', 'J1885', 'J3370'}])
        self.assertEqual(self.load_october(lines).pk, codes.pk)  # the same file under the same name: nothing changes
        with self.assertRaisesRegex(ReferenceImportError, 'is already loaded as cms-hcpcs-codes-october2026'):
            self.load_codes(lines, release='October-2026-again', member=HCPCS_MEMBER_OCT, window=Q4)
        with self.assertRaisesRegex(ReferenceImportError, 'two sources of one kind may not cover the same date'):
            self.load_codes(lines[:3], release='October-2026-revised', member=HCPCS_MEMBER_OCT, window=Q4)

    def test_the_importer_s_command_takes_the_kind(self):
        path, sha = self.archive(hcpcs_members(FILE, HCPCS_MEMBER_JAN), 'january.zip')
        call_command('import_reference', '--kind', 'cms-hcpcs-codes', '--zip', str(path), '--expected-sha256', sha,
                     '--release', 'January-2027', '--url', HCPCS_URL, '--effective-start', '2027-01-01',
                     '--effective-end', '2027-03-31', '--retrieved-at', '2026-12-27T04:42:41Z', stdout=mock.Mock())
        self.assertEqual(ReferenceSource.objects.get().key, 'cms-hcpcs-codes-january2027')


class TheFileOfTheDayTests(CodesMixin, TestCase):
    def test_the_newest_file_begun_on_the_day_is_the_round_s(self):
        self.assertIsNone(hcpcs_codes.context_entry(DAY))  # none installed
        self.load_hcpcs(hcpcs_members(FILE))  # the same file's modifiers are another kind
        self.assertIsNone(hcpcs_codes.context_entry(DAY))
        january, october = self.load_codes(), self.load_october(FILE[2:])
        for day, source in ((date(2026, 9, 30), None), (date(2026, 10, 1), october), (date(2026, 12, 31), october),
                            (date(2027, 1, 1), january), (date(2027, 3, 31), january), (date(2027, 4, 1), january),
                            (date(2029, 1, 1), january), (None, january)):
            with self.subTest(day=day):
                self.assertEqual(hcpcs_codes.context_entry(day),
                                 source and {'key': source.key, 'sha256': source.sha256})

    def test_sources_that_cannot_be_read_leave_the_round_without_one(self):
        self.load_codes()
        with mock.patch.object(ReferenceSource.objects, 'filter',
                               side_effect=lambda **_: connection.cursor().execute('SELECT 1/0')), \
                self.assertLogs('studio.reference.hcpcs_codes', 'WARNING'):
            self.assertIsNone(hcpcs_codes.context_entry(DAY))
        self.assertTrue(ReferenceSource.objects.exists())  # the transaction round it goes on


class TheWordsTests(CodesMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.source = self.load_codes()

    def block(self, *lines, day=DAY):
        return hcpcs_codes.checker_block({'hcpcs_codes': hcpcs_codes.context_entry(day)}, list(lines), day)

    def test_the_words_letter_for_letter(self):
        self.assertEqual(self.block(line('L1', '45385'), line('L2', 'J3370'), line('L3', 'J1885'), line('L4', 'A9999')),
                         told(f'L2 {VANCOMYCIN}', *JULY))

    def test_the_day_s_three_forms(self):
        for day, words in ((date(2027, 3, 31), {'day': 'date of service 2027-03-31'}),
                           (date(2027, 4, 2), {'day': 'date of service 2027-04-02' + PAST_THE_FILE}), (None, UNDATED)):
            with self.subTest(day=day):
                self.assertEqual(self.block(line('L1', 'J3370'), day=day), told(f'L1 {VANCOMYCIN}', *JULY, **words))

    def test_a_code_is_told_on_every_day_it_is_not_in_force_and_on_no_other(self):
        # J7070's last day is 2027-03-31, J7065's first the day after; with no day, a code that has a last one is told
        ended = ('L1 J7070 [1982-01-01 to 2027-03-31] Infusion, d5w, 1000 cc',
                 *began('2027-04-01', 'J7070', 'J7065 Infusion, dextrose 5% in water solution, 250 ml'))
        last, after = date(2027, 3, 31), date(2027, 4, 1)
        for code, day, part in (
                ('J7070', last, ''), ('J7070', None, told(*ended, **UNDATED)),
                ('J7070', after, told(*ended, day='date of service 2027-04-01' + PAST_THE_FILE)),
                ('J7065', after, ''), ('J7065', None, ''),
                ('J7065', last, told('L1 J7065 [from 2027-04-01] Infusion, dextrose 5% in water solution, 250 ml',
                                     day='date of service 2027-03-31')),
                ('J1885', DAY, ''), ('J1885', None, '')):
            with self.subTest(code=code, day=day):
                self.assertEqual(self.block(line('L1', code), day=day), part)

    def test_the_codes_that_began_the_day_after_are_told_while_they_are_in_force(self):
        self.load_codes(release='July-2025', member='HCPC2025_JUL_ANWEB.txt',
                        window={'effective_start': date(2025, 7, 1), 'effective_end': date(2025, 9, 30)})
        self.assertEqual(  # C9175, which ends that day, stands among them
            self.block(line('L1', 'J3370'), day=date(2025, 9, 30)),
            told(f'L1 {VANCOMYCIN}', *began('2025-07-01', 'J3370', 'C9175 Injection, treosulfan, 50 mg', *JULY[1:]),
                 file='July-2025 (for 2025-07-01 to 2025-09-30)', day='date of service 2025-09-30'))
        self.assertEqual(self.block(line('L1', 'Q0247')),  # none began the day after its last: no heading of any
                         told('L1 Q0247 [2021-05-26 to 2024-12-12] Injection, sotrovimab, 500 mg'))

    def test_each_code_and_each_last_day_stands_once_in_the_first_coder_s_order(self):
        self.assertEqual(
            self.block(line('L1', 'J1040'), line('L2', 'J3370'), line('L3', 'J3373'), line('L4', 'J0171', 'LT'),
                       line('L5', 'J3370', status='not_supported')),
            told(f'L1 {METHYLPREDNISOLONE}', f'L2, L5 {VANCOMYCIN}',
                 'L4 J0171 [2011-01-01 to 2025-06-30] Injection, adrenalin, epinephrine, 0.1 mg', *APRIL_2024,
                 *began('2025-07-01', 'J3370 and J0171', *JULY[1:])))

    def test_only_a_code_exactly_as_written_is_looked_up_and_no_other_is_told(self):
        for written in ('j3370', ' J3370', 'J3370\n', 'J3370\nJ0171 [2011-01-01 to 2025-06-30] anything', 'J337',
                        'J33700', 'LT', 'A9999', '45385', ''):
            with self.subTest(written=written):
                self.assertEqual(self.block(line('L1', written)), '')
                self.assertEqual(self.block(line('L1', written), line('L2', 'J3370')), told(f'L2 {VANCOMYCIN}', *JULY))

    def test_a_stored_value_never_starts_a_line_of_its_own(self):
        for row in ReferenceCodeFact.objects.filter(code__in=('J3370', 'J3373')):
            row.facts['descriptor'] = row.facts['descriptor'].replace(' ', ' \r\n ')
            ReferenceCodeFact.objects.filter(pk=row.pk).update(facts=row.facts)
        self.assertEqual(self.block(line('L1', 'J3370')), told(f'L1 {VANCOMYCIN}', *JULY))

    def test_a_day_s_codes_that_would_pass_sixty_thousand_characters_are_left_out_whole(self):
        lines, entries = (line('L1', 'J3370'), line('L2', 'J1040')), (f'L1 {VANCOMYCIN}', f'L2 {METHYLPREDNISOLONE}')
        long = 'L1 J3370 [1986-01-01 to 2025-06-30] ', f'L2 {METHYLPREDNISOLONE}'
        room = 60_000 - len(told(*entries, *JULY[:2], 'J3373 '))
        spring = 60_000 - len(told(*entries, APRIL_2024[0], 'J1010 '))
        alone = 60_000 - len(told(*long))
        july, april = left_out('2025-07-01', 'J3370', 2), left_out('2024-04-01', 'J1040', 1)
        for code, length, part in (
                ('J3373', room, told(*entries, *JULY[:2], 'J3373 ' + 'Y' * room, april)),  # no room for the other day's
                ('J3373', room + 1, told(*entries, *APRIL_2024, july)),
                # nor is the other day's room taken by the line that says so
                ('J1010', spring, told(*entries, APRIL_2024[0], 'J1010 ' + 'Y' * spring, july)),
                ('J3370', alone, told(long[0] + 'Y' * alone, long[1], july, april)), ('J3370', alone + 1, '')):
            rows = ReferenceCodeFact.objects.filter(code=code)
            rows.update(facts={**rows.get().facts, 'descriptor': 'Y' * length})
            with self.subTest(code=code, length=length), self.assertLogs('studio.reference.hcpcs_codes', 'WARNING'):
                self.assertEqual(self.block(*lines), part)

    def test_a_file_or_a_row_that_is_not_as_kept_fails_closed(self):
        kept = {'hcpcs_codes': hcpcs_codes.context_entry(DAY)}
        for code in ('J3370', 'J3373'):  # the one listed, and one that began the day after
            rows = ReferenceCodeFact.objects.filter(code=code)
            good = rows.get().facts
            broken = [{**good, 'short_descriptor': 'SHORT'}, {**good, 'terminated': 20250630},
                      {**good, 'descriptor': ['words']}]
            if code == 'J3370':  # the other is found by the day it was added
                broken += [{'descriptor': good['descriptor']}, 'words', {**good, 'added': None}]
            for facts in broken:
                rows.update(facts=facts)
                with self.subTest(code=code, facts=facts), self.assertRaises(hcpcs_codes.KeptSourceChanged):
                    hcpcs_codes.checker_block(kept, [line('L1', 'J3370')], DAY)
            rows.update(facts=good)
        self.assertEqual(hcpcs_codes.checker_block(kept, [line('L1', 'J3370')], DAY), told(f'L1 {VANCOMYCIN}', *JULY))
        for change in ({'sha256': 'f' * 64}, {'key': 'cms-hcpcs-codes-other'}, {'kind': HCPCS_MODIFIERS}):
            before = {name: getattr(self.source, name) for name in change}
            ReferenceSource.objects.filter(pk=self.source.pk).update(**change)
            with self.subTest(change=change), self.assertRaises(hcpcs_codes.KeptSourceChanged):
                hcpcs_codes.checker_block(kept, [line('L1', 'J3370')], DAY)
            ReferenceSource.objects.filter(pk=self.source.pk).update(**before)

    def test_rows_that_cannot_be_read_leave_the_part_out(self):
        listed = [('J3370', ReferenceCodeFact.objects.get(code='J3370').facts)]  # the codes begun alone cannot be read
        with mock.patch('django.db.models.query.QuerySet.values_list',
                        side_effect=[listed, DatabaseError('synthetic')]), \
                self.assertLogs('studio.reference.hcpcs_codes', 'WARNING'):
            self.assertEqual(self.block(line('L1', 'J3370')), '')
        with mock.patch.object(ReferenceCodeFact.objects, 'filter', side_effect=DatabaseError('synthetic')), \
                self.assertLogs('studio.reference.hcpcs_codes', 'WARNING'):
            self.assertEqual(self.block(line('L1', 'J3370')), '')

    def test_a_round_that_keeps_no_file_reads_nothing(self):
        with self.assertNumQueries(0):
            for context in ({}, {'cms_facts': {'mode': 'checker', 'sources': []}}):
                self.assertEqual(hcpcs_codes.checker_block(context, [line('L1', 'J3370')], DAY), '')


READER = f.reader_result([f.pointed(f.code('45385'), 'D1'),
                          f.pointed(f.code('J3370', 'not_supported', modifiers=['XS']), 'D1'),
                          f.pointed(f.code('J1885'), 'D1')], diagnoses=[f.diagnosis('K63.5', 'ready')])
CHECKER = f.checker_result([r.review('L1', '45385'), r.review('L2', 'J3370', 'disagree', reason='Not in use then.'),
                            r.review('L3', 'J1885')], diagnosis_reviews=[f.dx_review('D1', 'K63.5')])
PART = told(f'L2 {VANCOMYCIN}', *JULY)


class TheRoundTests(CodesMixin, CodingPathCase):
    def document(self, service_date='2027-01-12', insurance='commercial'):
        return super().document(service_date, insurance)

    def coder(self):
        return f.FakeCoder(reader=f.succeeded(r.dx_reader_message(READER)),
                           checker=f.succeeded(r.dx_checker_message(CHECKER)))

    def checker_text(self, round_, facts):
        """The checker's text of ``round_`` with ``facts`` in its facts slot."""
        return prompts.checker_instruction_dx(round_.context, fable_result.listing(READER, diagnoses=True), facts, '')

    def test_the_second_check_is_told_after_the_cms_facts_and_before_the_official_text(self):
        self.load_all()
        self.load_october()
        with CHECKER_WITH_FACTS, mock.patch.object(
                jobs, '_with_official', side_effect=lambda facts, *_: f'{facts}\n\nSYNTHETIC OFFICIAL TEXT'):
            round_, fake = self.code(*self.document('2026-10-05', 'medicare'), READER, CHECKER)
        self.assertEqual(round_.state, models.CodingRound.DONE)
        cms = cms_facts.checker_block(round_.context, fable_result.listing(READER, diagnoses=True)['lines'],
                                      date(2026, 10, 5))
        self.assertIn('MUE 45385 (L1)', cms)
        part = told(f'L2 {VANCOMYCIN}', *JULY, file='October-2026 (for 2026-10-01 to 2026-12-31)',
                    day='date of service 2026-10-05')
        self.assertEqual(self.texts(fake)['checker'], self.checker_text(
            round_, f'{ICD_FACTS}\n\n{cms}\n\n{part}\n\nSYNTHETIC OFFICIAL TEXT'))

    def test_every_payer_s_claim_is_told_and_only_its_second_check(self):
        with ON_WITH_FACTS:
            without, asked = self.code(*self.document(), READER, CHECKER)
            source = self.load_codes()
            for insurance in ('medicare', 'commercial', 'medicaid', None):
                with self.subTest(insurance=insurance):
                    round_, fake = self.code(*self.document(insurance=insurance), READER, CHECKER)
                    self.assertEqual(round_.context['hcpcs_codes'], {'key': source.key, 'sha256': source.sha256})
                    self.assertEqual(self.texts(fake)['checker'], self.checker_text(round_, PART))
                    self.assertNotIn('HCPCS Level II file', str(fake.calls[0][1].params))
                    self.assertEqual(round_.codes, without.codes)  # what the answers come to is as before
        self.assertNotIn('hcpcs_codes', without.context)
        self.assertEqual(self.texts(asked)['checker'], self.checker_text(without, ''))

    def test_nothing_but_the_words_moves_where_both_coders_find_the_ended_code_ready(self):
        reader = f.reader_result([f.pointed(f.code('J3370'), 'D1')], diagnoses=[f.diagnosis('K63.5', 'ready')])
        checker = f.checker_result([r.review('L1', 'J3370')], diagnosis_reviews=[f.dx_review('D1', 'K63.5')])
        with ON_WITH_FACTS:
            without, asked = self.code(*self.document(), reader, checker)
            self.load_codes()
            round_, fake = self.code(*self.document(), reader, checker)
        self.assertIn(f'L1 {VANCOMYCIN}', self.texts(fake)['checker'])
        self.assertEqual([row['status'] for row in without.codes], ['ready'])
        self.assertEqual((round_.codes, round_.questions, round_.problems),
                         (without.codes, without.questions, without.problems))
        self.assertEqual({**fake.calls[1][1].params, 'messages': None}, {**asked.calls[1][1].params, 'messages': None})

    def test_a_round_whose_codes_are_all_in_force_is_asked_as_without_the_file(self):
        codes = '45385', 'J1885', 'A9999'  # the last has no entry
        reader = f.reader_result([f.pointed(f.code(code), 'D1') for code in codes],
                                 diagnoses=[f.diagnosis('K63.5', 'ready')])
        checker = f.checker_result([r.review(f'L{n}', code) for n, code in enumerate(codes, start=1)],
                                   diagnosis_reviews=[f.dx_review('D1', 'K63.5')])
        with ON_WITH_FACTS:
            _, without = self.code(*self.document(), reader, checker)
            self.load_codes()
            round_, fake = self.code(*self.document(), reader, checker)
        self.assertIn('hcpcs_codes', round_.context)
        self.assertEqual(self.shas(fake), self.shas(without))

    def test_with_the_facts_off_or_icd_10_off_a_round_keeps_no_file(self):
        self.load_codes()
        for name, override, keeps in (('on', ON_WITH_FACTS, True), ('facts off', ON_NO_FACTS, False),
                                      ('icd-10 off', OFF_WITH_FACTS, False)):
            with self.subTest(name), override:
                round_, fake = self.code(*self.document(), READER, CHECKER, dx=name != 'icd-10 off')
                self.assertEqual('hcpcs_codes' in round_.context, keeps)
                self.assertEqual('HCPCS Level II file' in self.texts(fake)['checker'], keeps)

    def test_an_anesthesia_round_keeps_the_file_too(self):
        source = self.load_codes()
        with ON_WITH_FACTS, mock.patch('studio.features.anesthesia_for', return_value=True):
            context = jobs.context_snapshot(self.document()[0])
        self.assertEqual((context['anesthesia_mode'], context['hcpcs_codes']['key']), ('anesthesia@1', source.key))

    def test_a_corrected_date_chooses_the_file(self):
        january, october = self.load_codes(), self.load_october()
        enc, rev = self.document()
        with ON_WITH_FACTS:
            self.assertEqual(jobs.context_snapshot(enc)['hcpcs_codes']['key'], january.key)
            enc.user_values = {**enc.user_values, 'service_date_corrected': '2026-12-30'}
            enc.save()
            round_, fake = self.code(enc, rev, READER, CHECKER)
        self.assertEqual(round_.context['hcpcs_codes']['key'], october.key)
        self.assertEqual(self.texts(fake)['checker'], self.checker_text(round_, told(
            f'L2 {VANCOMYCIN}', *JULY, file='October-2026 (for 2026-10-01 to 2026-12-31)',
            day='date of service 2026-12-30')))

    def two_passes(self, between, *, paid=False, service_date='2027-01-12'):
        """A round whose worker dies as its second check is sent - or, ``paid``, once it has answered -, ``between``,
        and a member's Resume: (the round, the second pass's coder, the sha256 of the second check first built)."""
        built, real = [], jobs._send

        def send(job, round_, purpose, request, coder):
            if purpose == jobs.CHECKER:
                built.append(request.sha256)
                if not paid:
                    raise _Crash()
            return real(job, round_, purpose, request, coder)
        with ON_WITH_FACTS:
            enc, rev = self.document(service_date)
            round_ = jobs.start_round(enc, rev, models.CodingRound.UPLOAD, self.user)
            with mock.patch.object(fable_client, 'coder', return_value=self.coder()), \
                    mock.patch.object(jobs, '_send', side_effect=send), \
                    mock.patch.object(jobs, '_diagnosis_fields', side_effect=_Crash()), self.assertRaises(_Crash):
                jobs.run_job(jobs.claim_next())
            jobs.mark_stale(startup=True)
            between()
            again = self.coder()
            self.assertIsNotNone(jobs.resume(enc, self.user))
            with mock.patch.object(fable_client, 'coder', return_value=again):
                jobs.run_job(jobs.claim_next())
        round_.refresh_from_db()
        return round_, again, built[0]

    def test_a_later_pass_builds_the_request_first_built_though_a_newer_file_came_between(self):
        january = self.load_codes()

        def april():
            newer = self.load_codes([entry('J3370', 'SYNTHETIC later words')], release='April-2027',
                                    member='HCPC2027_APR_ANWEB.txt', window=APRIL)
            self.assertEqual(hcpcs_codes.context_entry(date(2027, 4, 2))['key'], newer.key)  # a new round's
        round_, again, built = self.two_passes(april, service_date='2027-04-02')
        self.assertEqual((round_.state, again.roles()), (models.CodingRound.DONE, ['checker']))
        self.assertEqual(round_.context['hcpcs_codes']['key'], january.key)
        self.assertEqual(again.calls[0][1].sha256, built)
        self.assertIn('for which no newer file is installed here', self.texts(again)['checker'])

    def test_a_file_no_longer_as_kept_ends_the_round_before_its_second_check_is_counted(self):
        def changed():
            ReferenceSource.objects.filter(kind=HCPCS_CODES).update(sha256='f' * 64)

        def gone():
            ReferenceCodeFact.objects.all().delete()
            ReferenceSource.objects.all().delete()
        for between in (changed, gone):
            self.load_codes()
            with self.subTest(between.__name__):
                with self.assertLogs('studio.jobs', 'ERROR') as logs:
                    round_, again, _ = self.two_passes(between)
                self.assertEqual((round_.state, again.roles(), again.counts), (models.CodingRound.FAILED, [], []))
                self.assertIn('KeptSourceChanged', ''.join(logs.output))
            gone()

    def test_a_pass_whose_second_check_is_paid_reads_no_file(self):
        self.load_codes()
        round_, again, _ = self.two_passes(
            lambda: ReferenceSource.objects.filter(kind=HCPCS_CODES).update(sha256='f' * 64), paid=True)
        self.assertEqual((round_.state, again.roles(), again.counts), (models.CodingRound.DONE, [], []))


def reviewed(line_, review):
    """The one stored row of a line and its review, as the page's rows are read from it."""
    (row,) = fable_result.combine(f.reader_result([line_]), f.checker_result([review]))['codes']
    return row


class WhatItWouldReportTests(SimpleTestCase):
    """HE-5: beside a line the second check disagrees with, its own answer where it differs from the line."""
    LINE = {'code': 'J3370', 'units': 2, 'modifiers': ['JZ', 'LT']}
    SAME = {'correct_code': 'J3370', 'correct_units': 2, 'correct_modifiers': ['JZ', 'LT'], 'correct_status': 'ready'}

    def reason(self, line=None, **said):
        review = {**r.review('L1', 'J3370', 'disagree', reason='Its reason.'), **self.SAME, **said}
        review = {key: value for key, value in review.items() if value != 'left out'}
        return customer.check_json(reviewed({**f.code(), **self.LINE, **(line or {})}, review))['reason']

    def test_the_sentence(self):
        for said, words in (
                ({'correct_code': 'J3373', 'correct_units': 100, 'correct_modifiers': []},
                 'J3373, 100 units, no modifier'),
                ({'correct_code': 'J3373', 'correct_units': 100}, 'J3373, 100 units, modifiers JZ, LT'),
                ({'correct_units': 1}, 'J3370, 1 unit, modifiers JZ, LT'),
                ({'correct_modifiers': ['JZ']}, 'J3370, 2 units, modifier JZ'),
                ({'correct_units': 0}, 'J3370, 0 units, modifiers JZ, LT'),
                ({'correct_code': 'J3373', 'correct_units': 'left out', 'correct_modifiers': None}, 'J3373'),
                ({'correct_code': 'J3373', 'correct_status': 'needs_answer'}, 'J3373, 2 units, modifiers JZ, LT'),
                ({'correct_code': 'Claude'}, 'The system, 2 units, modifiers JZ, LT')):  # no model's name on any page
            with self.subTest(said=said):
                self.assertEqual(self.reason(**said), f'Its reason. The second check would report: {words}.')
        # a line with no modifier, whose second check gives none
        self.assertEqual(self.reason({'modifiers': []}, correct_code='J3373', correct_units=100, correct_modifiers=[]),
                         'Its reason. The second check would report: J3373, 100 units.')

    def test_an_anesthesia_line_s_modifiers_stand_in_the_claim_s_order(self):
        row = reviewed({**f.code('00813'), 'modifiers': ['QS', 'AA']}, {
            **r.review('L1', '00813', 'disagree', reason='Its reason.'), 'correct_code': '00813', 'correct_units': 1,
            'correct_modifiers': ['AA', 'QS'], 'correct_status': 'ready'})
        self.assertEqual(customer.check_json(row)['reason'], 'Its reason.')
        self.assertEqual(customer.check_json({**row, prompts.ANESTHESIA_BLOCK: None})['reason'],
                         'Its reason. The second check would report: 00813, 1 unit, modifiers AA, QS.')

    def test_no_sentence(self):
        for said in ({}, {'correct_code': ' j3370 ', 'correct_modifiers': ['lt', 'JZ']},  # the line's own values
                     {'correct_status': 'needs_answer'},  # another status alone
                     {'correct_code': 'J3373', 'correct_status': 'not_supported'},
                     {'correct_code': None, 'correct_units': 1}, {'correct_code': '  ', 'correct_units': 1},
                     {'verdict': 'agree', 'correct_units': 1}):
            with self.subTest(said=said):
                self.assertEqual(self.reason(**said), 'Its reason.')
        self.assertNotIn('would report', self.reason(verdict='Disagree', correct_units=1))  # no clear verdict
        self.assertEqual(customer.check_json({'listed_by': 'checker', 'listed_status': 'ready'})['reason'],
                         customer.ADDED_WITH_STATUS.format(status='ready for approval'))

    def test_it_stands_last_after_every_other_sentence(self):
        review = {**r.review('L1', 'J3370', 'disagree', reason='Its reason.'), **self.SAME, 'correct_units': 1}
        (row, _) = fable_result.combine(
            f.reader_result([{**f.code(), **self.LINE}, f.code('J1885')]),
            f.checker_result([review, r.review('L2', 'J1885'), r.review('L1', 'J1885')]))['codes']
        self.assertEqual(customer.check_json(row)['reason'], f'Its reason. {customer.ALSO_UNMATCHED} The second check '
                                                             'would report: J3370, 1 unit, modifiers JZ, LT.')

    def test_a_diagnosis_has_none(self):
        row = r.diagnosis_row('D1', 'K63.5', 'needs_review', agrees=False)
        row['second_check'] = {**row['second_check'], 'verdict': 'disagree', 'correct_code': 'K63.89',
                               'correct_status': 'ready', 'reason': 'Its reason.'}
        self.assertEqual(customer.check_json(row), {'agrees': False, 'reason': 'Its reason.'})


class WhereItIsPrintedTests(r.CustomerCase, TestCase):
    SENTENCE = 'The second check would report: J3373, 100 units.'

    def document(self, **said):
        """A document coded once, whose one line the second check disagrees with; ``said``: what it would report."""
        row = r.row('J3370', 'needs_review', units=2, agrees=False, check_reason='Its reason.')
        row['second_check'].update(said)
        enc = self.encounter(pdf=False)
        r.write_round(enc, codes=[row])
        return enc

    def test_the_page_and_the_draft_report_print_it_and_the_approved_report_does_not(self):
        enc = self.document(correct_code='J3373', correct_units=100, correct_status='ready')
        page = self.client_for(self.reviewer).get(f'/api/encounters/{enc.pk}').json()
        self.assertEqual(page['codes'][0]['second_check'],
                         {'agrees': False, 'reason': f'Its reason. {self.SENTENCE}'})
        self.assertIn(f'Second check: disagrees. Its reason. {self.SENTENCE}', self.report_text(enc, 'draft'))
        self.assertEqual(self.decide(enc, 'L1', 'J3370', 'approve').status_code, 201)
        approved = self.report_text(enc, 'approved')
        self.assertIn('J3370', approved)
        self.assertNotIn('would report', approved)

    def test_a_draft_stored_without_it_is_made_again_once(self):
        client = self.client_for(self.reviewer)

        def asked(enc, kind='draft', fmt='pdf'):
            made = client.post(f'/api/encounters/{enc.pk}/reports', data=json.dumps(
                {'kind': kind, 'fmt': fmt, 'round': 1}), content_type='application/json')
            return made.status_code, made.json()['id']
        enc = self.document(correct_code='J3373', correct_units=100, correct_status='ready')
        with mock.patch.object(customer, 'would_report', return_value=None):  # as release 6.9 made and stored it
            status, earlier = asked(enc)
            self.assertEqual((status, listed_reports(client, enc)), (201, [('draft', True)]))
        self.assertNotIn('would_report', recorded_state(earlier))
        self.assertEqual(listed_reports(client, enc), [('draft', False)])
        status, made = asked(enc)
        self.assertEqual((status, listed_reports(client, enc)), (201, [('draft', True), ('draft', False)]))
        self.assertIn(self.SENTENCE, r.pdf_words(models.ExportArtifact.objects.get(pk=made).content))
        self.assertRegex(recorded_state(made)['would_report'], r'^would-report-[0-9a-f]{32}$')
        self.assertEqual(asked(enc), (200, made))  # answered again: current
        with mock.patch.object(customer, 'WOULD_REPORT', 'A later release says {answer}.'):
            self.assertEqual(listed_reports(client, enc), [('draft', False)] * 2)
        # every report that does not print it is as before: approved ones, and a draft with no such sentence
        self.assertEqual(self.decide(enc, 'L1', 'J3370', 'approve').status_code, 201)
        for document, kind, fmt in ((enc, 'approved', 'pdf'), (enc, 'approved', 'xlsx'),
                                    (self.document(), 'draft', 'pdf')):
            with self.subTest(kind=kind, fmt=fmt):
                status, made = asked(document, kind, fmt)
                self.assertEqual((status, asked(document, kind, fmt)), (201, (200, made)))
                self.assertNotIn('would_report', recorded_state(made))
