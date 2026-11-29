"""Release 3, lane R: the official ICD-10-CM lists (RELEASE-3 R3-2 to R3-5; D-F-2, D-F-3, D-F-4, D-F-40, D-F-42,
D-F-50; D-X-46 to D-X-50). Synthetic data only. Every archive here is built in memory with zipfile from a small synthetic
release - codes, headers and titles made up for the test, in the official files' layouts, with the shapes that break
naive patterns (a letter second, third or fourth, a placeholder X, three-character codes) - and written to a temporary
file for the importer, which reads a path. No real archive is in git, under studio/reference/data/ or in the test
database (common rules): the real archives' acceptance (294,775 rows, a rerun writing 0, FY2027's delta 190/30/4, the
read-back) runs on a scratch database and on the test instance, never in the suite.

- The tables (R3-2): each constraint refuses its bad row; rows are immutable; nothing reaches an encounter.
- release_for: QuillMD's boundary table; the same release check_codes reads for every day around each boundary.
- check_codes (R3-5): every state and its exact sentence (spec 2.8); every installed release whose state differs is
  named, valid codes included; a dotless code compared dotted; no case folding; one statement; a corrected date picks
  its own release. recheck (D-F-40), not_checked, checker_facts (D-F-4).
- The property test: check_codes never changes a code or a status, over every recorded synthetic answer in the tests'
  fixtures and support, and no fact holds a line's key.
- The importer and its command (R3-3, D-X-48, D-X-49), written new: R3-3's refusals, each leaving nothing written;
  one transaction under its own exclusive advisory lock, held from its first read through its last write, on a first
  import and on one with its expected delta alike, so a second import of the same release waits for the first's
  commit and then writes nothing (ImportLockTests: under real commits, as the command runs).
- The ICD gate (D-X-46), the companion of tests/test_no_rule_engine.py's: no product module holds a table of
  ICD-10-CM codes; and the pinned module reads nothing at import and holds no importer.
- The staleness warning (R3-4, D-X-50): the daily record counts it from 60 days before the newest release ends with
  no successor installed; the operator console's front page shows it from that record, never a query of the lists,
  and says when none is installed.
"""
import ast
import copy
import hashlib
import inspect
import io
import json
import math
import os
import re
import tempfile
import threading
import time
import zipfile
from datetime import date, datetime, timedelta, timezone as dt_timezone
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.management import CommandError, call_command
from django.db import DatabaseError, IntegrityError, connection, transaction
from django.test import SimpleTestCase, TestCase, TransactionTestCase, override_settings
from django.test.utils import CaptureQueriesContext

from studio import jobs, maintenance, models, security_events
from studio.management.commands import import_icd10cm, provision
from studio.reference import icd10cm, icd10cm_import
from tests.support import coding as f
from tests.support import operator as ops
from tests.support import rounds as r
from tests.test_frontend import PLAIN_STATIC
from tests.test_maintenance import OriginalsCase

STUDIO = Path(settings.BASE_DIR) / 'studio'
FIXTURES = Path(settings.BASE_DIR) / 'tests' / 'fixtures'
FY26_OCT, FY26_APR, FY27 = 'FY2026-October', 'FY2026-April', 'FY2027'
RETRIEVED = datetime(2026, 11, 26, 3, 48, tzinfo=dt_timezone.utc)
STAMP = (2026, 6, 16, 0, 0, 0)  # every synthetic member's zip date, so a release's archive is the same bytes each time
# release -> (fiscal year, effective start, its official URL, the codes member's path, the order member's path): the
# three official archives' own layouts (R3-4's table)
LAYOUT = {
    FY26_OCT: (2026, date(2025, 10, 1), 'https://ftp.cdc.gov/pub/Health_Statistics/NCHS/Publications/ICD10CM/2026/'
               'icd10cm-Code%20Descriptions-2026.zip', 'icd10cm-codes-2026.txt', 'icd10cm-order-2026.txt'),
    FY26_APR: (2026, date(2026, 4, 1), 'https://www.cms.gov/files/zip/april-1-2026-code-descriptions-tabular-order.zip',
               'Code Descriptions/icd10cm_codes_2026.txt', 'Code Descriptions/icd10cm_order_2026.txt'),
    FY27: (2027, date(2026, 10, 1), 'https://ftp.cdc.gov/pub/Health_Statistics/NCHS/Publications/ICD10CM/2027/'
           'icd10cm-code-descriptions-2027.zip', 'icd10cm-code-descriptions-2027/icd10cm-codes-2027.txt',
           'icd10cm-code-descriptions-2027/icd10cm-order-2027.txt'),
    # a future April update of FY2027 in CMS's April layout (none is listed; never pinned): BareVersionLabelTests alone
    'FY2027-April': (2027, date(2027, 4, 1), 'https://www.cms.gov/files/zip/'
                     'april-1-2027-code-descriptions-tabular-order.zip', 'Code Descriptions/icd10cm_codes_2027.txt',
                     'Code Descriptions/icd10cm_order_2027.txt'),
}
# Each synthetic release's delta against the one before it (added, removed, revised): what its "addenda" say
DELTAS = {FY26_OCT: {'no_earlier': True}, FY26_APR: {'expected_delta': (1, 0, 0)}, FY27: {'expected_delta': (14, 4, 1)}}
ROW_KEYS = {'line', 'code', 'status', 'units', 'modifiers', 'reason', 'evidence', 'question', 'question_ids',
            'second_check', 'listed_by', 'diagnosis_pointers', 'verdict', 'correct_code', 'correct_status'}
OCT_WINDOW, APR_WINDOW, FY27_WINDOW = '(2025-10-01 to 2026-03-31)', '(2026-04-01 to 2026-09-30)', '(2026-10-01 to 2027-09-30)'
FY26_WINDOW = '(2025-10-01 to 2026-09-30)'


def sha(data) -> str:
    return hashlib.sha256(data).hexdigest()


def _tree() -> dict:
    """The synthetic codes every release holds: {dotted code: valid for submission?}."""
    codes = {'A09': True,  # a valid three-character code
             'C18': False, **{f'C18.{c}': True for c in '0123456789ABC'},  # a header over 13 valid codes
             'D12': False, **{f'D12.{c}': True for c in '0123456789AB'},  # a header over exactly 12
             'F64': False, 'F64.A': True,  # a letter fourth
             'J4B': False, 'J4B.0': True, 'J4B.9': True,  # a letter third
             'K21': False, 'K21.0': False, 'K21.00': True, 'K21.01': True, 'K21.9': True,  # a header with two children
             'K63': False, 'K63.5': True,
             'M86': False, 'M86.8': False, 'M86.8X': False, 'M86.8X1': True,  # a placeholder X
             'QA0': False, 'QA0.0': False, 'QA0.0101': True,  # a letter second
             'S72': False, 'S72.0': False,
             'X99': False, 'X99.1': True,
             'Z12': False, 'Z12.1': False, 'Z12.11': True,
             'Z68': False, 'Z68.1': True,
             'Z87': False, 'Z87.8': False, 'Z87.89': False, 'Z87.890': True}
    for level in '012':  # S72.0: 18 valid codes, under the three headers of the level below it
        codes[f'S72.0{level}'] = False
        for site in '12':
            codes[f'S72.0{level}{site}'] = False
            codes.update({f'S72.0{level}{site}{kind}': True for kind in 'ABC'})
    return codes


def synthetic_rows(version) -> dict:
    """{dotted code: (valid, title)} of one synthetic release: FY2026-April adds U09.9 to FY2026-October; FY2027 makes
    M86.8X1, Z68.1 and Z87.890 headers with valid codes under them, drops X99.1, adds K31.B, K6A.*, K74.0A and Z86.17,
    and revises K63.5's title - 14 added, 4 removed (1 deleted, 3 now headers), 1 title revised."""
    codes = _tree()
    if version in (FY26_APR, FY27):
        codes.update({'U09': False, 'U09.9': True})
    if version == FY27:
        for code in ('M86.8X1', 'Z68.1', 'Z87.890'):
            codes[code] = False
        codes.update({'M86.8X1A': True, 'Z68.10': True, 'Z68.11': True, **{f'Z87.890{c}': True for c in '12349'}})
        del codes['X99.1']
        codes.update({'K31': False, 'K31.B': True, 'K6A': False, 'K6A.0': False, 'K6A.01': True, 'K6A.09': True,
                      'K6A.8': True, 'K74': False, 'K74.0': False, 'K74.0A': True, 'Z86': False, 'Z86.1': False,
                      'Z86.17': True})
    return {code: (valid, f'Synthetic title of {code}' + (', revised' if version == FY27 and code == 'K63.5' else ''))
            for code, valid in sorted(codes.items())}


def codes_file(rows) -> str:
    """A codes file (CDC's layout): each valid code without its dot, padded to 7 columns, a space, its title; CRLF."""
    return ''.join(f'{code.replace(".", "").ljust(7)} {title}\r\n' for code, (valid, title) in rows.items() if valid)


def order_file(rows) -> str:
    """An order file (CDC's layout): order number, code padded to 7, the flag, the short title padded to 60, the
    title; CRLF."""
    return ''.join(f'{number:05d} {code.replace(".", "").ljust(7)} {int(valid)} {("Short " + code).ljust(60)} {title}\r\n'
                   for number, (code, (valid, title)) in enumerate(rows.items(), start=1))


def build_archive(version, rows, *, codes=None, order=None):
    """(archive bytes, codes member bytes, order member bytes) of a synthetic release in its official layout, with two
    members no pin names beside them (an addenda file and a guide), which the importer never opens."""
    codes_bytes = codes_file(rows) if codes is None else codes
    order_bytes = order_file(rows) if order is None else order
    codes_bytes = codes_bytes.encode('utf-8') if isinstance(codes_bytes, str) else codes_bytes
    order_bytes = order_bytes.encode('utf-8') if isinstance(order_bytes, str) else order_bytes
    _, _, _, codes_member, order_member = LAYOUT[version]
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w') as archive:
        for name, data in ((codes_member, codes_bytes), (order_member, order_bytes),
                           (codes_member.replace('codes', 'addenda'), b'Add:    K31.B   Synthetic addendum line\r\n'),
                           ('icd10cmCodesFile.pdf', b'%PDF-1.7 a synthetic guide, never opened\n')):
            archive.writestr(zipfile.ZipInfo(name, date_time=STAMP), data, compress_type=zipfile.ZIP_DEFLATED)
    return buffer.getvalue(), codes_bytes, order_bytes


def pins_for(version, data, codes_bytes, order_bytes, rows, **replaced):
    fiscal_year, start, url, codes_member, order_member = LAYOUT[version]
    valid = sum(1 for is_valid, _ in rows.values() if is_valid)
    values = dict(version=version, fiscal_year=fiscal_year, effective_start=start, url=url, archive_size=len(data),
                  archive_sha256=sha(data), codes_member=codes_member, codes_sha256=sha(codes_bytes),
                  order_member=order_member, order_sha256=sha(order_bytes), valid_count=valid,
                  header_count=len(rows) - valid, retrieved_at=RETRIEVED)
    values.update(replaced)
    return icd10cm_import.Pins(**values)


# a savepoint statement as Django writes it (CaptureQueriesContext records it): the statement, then its quoted name
SAVEPOINT_SQL = re.compile(r'(SAVEPOINT|RELEASE SAVEPOINT|ROLLBACK TO SAVEPOINT) ("[^"]+")')


def savepoints_open(statements, at) -> list:
    """The savepoints open when ``statements[at]`` runs (captured SQL, in order), outermost first, as PostgreSQL keeps
    them: SAVEPOINT opens one; RELEASE SAVEPOINT ends it and every one opened after it; ROLLBACK TO SAVEPOINT ends
    every one opened after it and keeps it open."""
    stack = []
    for sql in statements[:at]:
        found = SAVEPOINT_SQL.fullmatch(sql.strip())
        if found is None:
            continue
        kind, name = found.groups()
        if kind == 'SAVEPOINT':
            stack.append(name)
        elif name in stack:
            first_ended = stack.index(name) + (0 if kind == 'RELEASE SAVEPOINT' else 1)
            del stack[first_ended:]
    return stack


def command_argv(path, pins) -> list:
    return ['--zip', str(path), '--release', pins.version, '--fiscal-year', str(pins.fiscal_year),
            '--effective-start', pins.effective_start.isoformat(), '--url', pins.url,
            '--archive-size', str(pins.archive_size), '--archive-sha256', pins.archive_sha256,
            '--codes-member', pins.codes_member, '--codes-sha256', pins.codes_sha256,
            '--order-member', pins.order_member, '--order-sha256', pins.order_sha256,
            '--valid-count', str(pins.valid_count), '--header-count', str(pins.header_count),
            '--retrieved-at', pins.retrieved_at.isoformat()]


class SyntheticReleases:
    """Mixin: a folder of the test's own for archives, the importer's whole-release floor (MIN_VALID_CODES) lowered to
    the synthetic releases' size - one test puts it back -, and helpers that build a release's archive and import it."""

    def setUp(self):
        super().setUp()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        patcher = mock.patch.object(icd10cm_import, 'MIN_VALID_CODES', 1)
        patcher.start()
        self.addCleanup(patcher.stop)

    def archive(self, version, rows=None, *, codes=None, order=None, **replaced):
        """(path, pins, rows) of a synthetic release's archive written to the folder; ``replaced`` changes pins."""
        rows = synthetic_rows(version) if rows is None else rows
        data, codes_bytes, order_bytes = build_archive(version, rows, codes=codes, order=order)
        path = self.folder / f'{version}-{sha(data)[:12]}.zip'
        path.write_bytes(data)
        return path, pins_for(version, data, codes_bytes, order_bytes, rows, **replaced), rows

    def install(self, version, **kwargs):
        path, pins, _ = self.archive(version)
        return icd10cm_import.import_release(path, pins, **(kwargs or DELTAS[version]))

    def install_all(self):
        return [self.install(version) for version in (FY26_OCT, FY26_APR, FY27)]

    def ensure_installed(self, *versions):
        """Each of ``versions`` installed, in that order: imported here unless installed already."""
        for version in versions:
            if not models.DiagnosisRelease.objects.filter(version=version).exists():
                self.install(version)

    def written(self) -> dict:
        """What the import tables and records hold now: releases, code rows, import SecurityEvents, AuditEvents."""
        return {'releases': models.DiagnosisRelease.objects.count(), 'codes': models.DiagnosisCode.objects.count(),
                'events': models.SecurityEvent.objects.filter(event=icd10cm_import.EVENT).count(),
                'audit': models.AuditEvent.objects.count()}


# --- R3-2: the tables ----------------------------------------------------------------------------------------------------

def release_row(**replaced):
    values = dict(version='FY2027', fiscal_year=2027, effective_start=date(2026, 10, 1),
                  fiscal_year_end=date(2027, 9, 30), archive_url='https://ftp.cdc.gov/x.zip', archive_name='x.zip',
                  archive_size=1, archive_sha256='a' * 64, codes_member='c.txt', codes_sha256='b' * 64,
                  order_member='o.txt', order_sha256='c' * 64, valid_count=1, header_count=0, retrieved_at=RETRIEVED,
                  source_note='Synthetic.')
    values.update(replaced)
    return models.DiagnosisRelease(**values)


class ReleaseTableTests(TestCase):
    def refused(self, **replaced):
        with self.subTest(**{name: str(value) for name, value in replaced.items()}), \
                self.assertRaises(IntegrityError), transaction.atomic():
            release_row(**replaced).save()

    def test_each_constraint_refuses_its_bad_row_and_the_edges_are_accepted(self):
        self.refused(fiscal_year_end=date(2027, 9, 29))  # not 30 September
        self.refused(fiscal_year_end=date(2026, 9, 30))  # another year's 30 September
        self.refused(fiscal_year=2026, fiscal_year_end=date(2026, 9, 30), effective_start=date(2025, 9, 30))
        self.refused(effective_start=date(2025, 10, 1))  # the fiscal year before
        self.refused(effective_start=date(2027, 10, 1))  # after its fiscal year's end
        for url in ('http://ftp.cdc.gov/x.zip', 'ftp://ftp.cdc.gov/x.zip', 'https://example.org/x.zip',
                    'https://cdc.gov.example.org/x.zip', 'https://evilcdc.gov/x.zip', 'https://FTP.CDC.GOV/x.zip',
                    'https://user@ftp.cdc.gov/x.zip', 'https://ftp.cdc.gov.evil/x.zip'):
            self.refused(archive_url=url)
        release_row().save()  # the first day of the fiscal year, on CDC's FTP host
        release_row(version='FY2027-Last', effective_start=date(2027, 9, 30), archive_url='https://www.cms.gov/x.zip').save()
        release_row(version='FY2027-Bare', effective_start=date(2027, 1, 1), archive_url='https://cdc.gov/x.zip').save()
        self.refused(version='FY2027', effective_start=date(2027, 2, 1))  # UNIQUE version
        self.refused(version='FY2027-Again')  # UNIQUE (fiscal_year, effective_start)
        self.assertEqual(models.DiagnosisRelease.objects.count(), 3)

    def test_rows_are_immutable_and_a_code_is_listed_once_per_release(self):
        release = release_row()
        release.save()
        code = models.DiagnosisCode.objects.create(release=release, code='K63.5', valid=True, order_number=1,
                                                   short_title='Short', title='Synthetic title')
        for row, field in ((release, 'version'), (code, 'title')):
            model = type(row)
            with self.subTest(model=model.__name__):
                setattr(row, field, 'rewritten')
                self.assertRaises(ValidationError, row.save)
                self.assertRaises(ValidationError, row.delete)
                self.assertRaises(ValidationError, model.objects.all().update, **{field: 'rewritten'})
                self.assertRaises(ValidationError, model.objects.all().delete)
        self.assertRaises(ValidationError, release.codes.all().delete)
        self.assertEqual(models.DiagnosisCode.objects.get().title, 'Synthetic title')
        with self.assertRaises(IntegrityError), transaction.atomic():
            models.DiagnosisCode.objects.create(release=release, code='K63.5', valid=False, order_number=2,
                                                short_title='Short', title='Again')

    def test_nothing_reaches_an_encounter(self):
        """No disposal list holds these tables: no foreign key leads from them to an encounter's rows."""
        self.assertEqual([field.related_model for field in models.DiagnosisCode._meta.get_fields() if field.is_relation],
                         [models.DiagnosisRelease])
        self.assertEqual([field.related_model for field in models.DiagnosisRelease._meta.get_fields()
                          if field.is_relation], [models.DiagnosisCode])


# --- R3-5: the release by date of service ------------------------------------------------------------------------------

class ReleaseForTests(SyntheticReleases, TestCase):
    def setUp(self):
        super().setUp()
        self.install_all()

    def test_quillmds_boundary_table(self):
        """R-1's mutant (fiscal_year_end compared with <) fails the 2026-09-30 and 2027-09-30 rows."""
        table = {'2025-09-30': None, '2025-10-01': FY26_OCT, '2026-03-31': FY26_OCT, '2026-04-01': FY26_APR,
                 '2026-09-30': FY26_APR, '2026-10-01': FY27, '2027-09-30': FY27, '2027-10-01': None}
        for day, version in table.items():
            with self.subTest(day=day):
                release = icd10cm.release_for(day)
                self.assertEqual(release.version if release is not None else None, version)
                found = icd10cm.release_for(date.fromisoformat(day))
                self.assertEqual(found.version if found is not None else None, version)
        for value in (None, '', '2026-13-01', '20261001', '2026-10-01T00:00:00', datetime(2026, 10, 1, tzinfo=dt_timezone.utc),
                      20261001):
            with self.subTest(value=value):
                self.assertIsNone(icd10cm.release_for(value))
        with self.assertNumQueries(1):
            icd10cm.release_for('2026-10-01')

    def test_check_codes_reads_the_release_release_for_chooses_on_every_day_around_each_boundary(self):
        days = [start + timedelta(days=step) for start in (date(2025, 9, 28), date(2026, 3, 29), date(2026, 9, 28),
                                                           date(2027, 9, 28)) for step in range(6)]
        for day in days:
            release = icd10cm.release_for(day)
            fact = icd10cm.check_codes(['A09'], day)['A09']
            with self.subTest(day=day.isoformat()):
                self.assertEqual(fact['release'], release.version if release is not None else None)
                self.assertEqual(fact['state'], 'valid' if release is not None else 'no_release_for_date')


# --- R3-5: the official-list check -------------------------------------------------------------------------------------

class CheckCodesTests(SyntheticReleases, TestCase):
    def setUp(self):
        super().setUp()
        self.install_all()

    def fact(self, code, day):
        return icd10cm.check_codes([code], day)[code]

    def says(self, code, day, state, text):
        fact = self.fact(code, day)
        with self.subTest(code=code, day=day):
            self.assertEqual((fact['state'], fact['text']), (state, text))
        return fact

    def test_a_valid_code_and_every_release_whose_state_differs(self):
        fact = self.says('K63.5', '2026-10-03', 'valid', 'Valid for submission in ICD-10-CM FY2027 (date of service '
                                                         '2026-10-03).')
        self.assertEqual((fact['release'], fact['title'], fact['dotted']), (FY27, 'Synthetic title of K63.5, revised', 'K63.5'))
        self.assertEqual(fact['codes_sha256'], models.DiagnosisRelease.objects.get(version=FY27).codes_sha256)
        # the critic's probe (R-4's mutant, the differing release dropped, fails both)
        self.says('K74.0A', '2026-10-01', 'valid', 'Valid for submission in ICD-10-CM FY2027 (date of service '
                                                   f'2026-10-01). Not in FY2026 {FY26_WINDOW}.')
        self.says('Z87.890', '2026-09-30', 'valid', 'Valid for submission in ICD-10-CM FY2026 (date of service '
                                                    f'2026-09-30). A category in FY2027 {FY27_WINDOW}, not valid for '
                                                    'submission.')
        self.says('Z68.1', '2026-09-30', 'valid', 'Valid for submission in ICD-10-CM FY2026 (date of service '
                                                  f'2026-09-30). A category in FY2027 {FY27_WINDOW}, not valid for '
                                                  'submission.')

    def test_a_header_lists_its_valid_codes_up_to_twelve_else_their_total_and_the_level_below(self):
        """R-2's mutant (a header read as valid) fails here."""
        fact = self.says('K21.0', '2026-10-03', 'header', 'A category in FY2027, not valid for submission. Valid codes '
                                                          'under it: K21.00, K21.01.')
        self.assertEqual((fact['valid_under'], fact['valid_under_total'], fact['next_level']),
                         (['K21.00', 'K21.01'], 2, None))
        twelve = [f'D12.{c}' for c in '0123456789AB']
        fact = self.says('D12', '2026-10-03', 'header', 'A category in FY2027, not valid for submission. Valid codes '
                                                        f'under it: {", ".join(twelve)}.')
        self.assertEqual(fact['valid_under'], twelve)
        thirteen = [f'C18.{c}' for c in '0123456789ABC']
        fact = self.says('C18', '2026-10-03', 'header', 'A category in FY2027, not valid for submission. Valid codes '
                                                        f'under it: 13 in all; the level below: {", ".join(thirteen)}.')
        self.assertEqual((fact['valid_under'], fact['valid_under_total'], fact['next_level']), (None, 13, thirteen))
        fact = self.says('S72.0', '2026-10-03', 'header', 'A category in FY2027, not valid for submission. Valid codes '
                                                          'under it: 18 in all; the level below: S72.00, S72.01, S72.02.')
        self.assertEqual((fact['valid_under_total'], fact['next_level']), (18, ['S72.00', 'S72.01', 'S72.02']))
        # a code valid in one release and a header in the next, read on the later date
        self.says('Z87.890', '2026-10-01', 'header', 'A category in FY2027, not valid for submission. Valid codes under '
                                                     'it: Z87.8901, Z87.8902, Z87.8903, Z87.8904, Z87.8909. Valid in '
                                                     f'FY2026 {FY26_WINDOW}.')
        self.says('Z68.1', '2026-10-01', 'header', 'A category in FY2027, not valid for submission. Valid codes under '
                                                   f'it: Z68.10, Z68.11. Valid in FY2026 {FY26_WINDOW}.')
        self.says('M86.8X1', '2026-10-01', 'header', 'A category in FY2027, not valid for submission. Valid codes under '
                                                     f'it: M86.8X1A. Valid in FY2026 {FY26_WINDOW}.')

    def test_a_code_not_in_the_release_in_force_names_the_release_that_has_it(self):
        self.says('X99.1', '2026-10-01', 'not_in_release', f'Not in FY2027. Valid in FY2026 {FY26_WINDOW}.')
        self.says('K74.0A', '2026-09-30', 'not_in_release', f'Not in FY2026. Valid in FY2027 {FY27_WINDOW}.')  # new later
        self.says('Z86.17', '2025-12-01', 'not_in_release', f'Not in FY2026. Valid in FY2027 {FY27_WINDOW}.')
        # two releases of one fiscal year that read it differently are named apart, by their versions
        self.says('U09.9', '2026-05-01', 'valid', 'Valid for submission in ICD-10-CM FY2026-April (date of service '
                                                  f'2026-05-01). Not in FY2026-October {OCT_WINDOW}.')
        self.says('U09.9', '2026-01-15', 'not_in_release', f'Not in FY2026-October. Valid in FY2026-April {APR_WINDOW}. '
                                                           f'Valid in FY2027 {FY27_WINDOW}.')

    def test_no_such_code_no_code_shape_and_no_release_for_the_date(self):
        self.says('K99.9', '2026-10-03', 'not_icd10cm', 'Not a code in any installed ICD-10-CM release.')
        self.says('K99.9', None, 'not_icd10cm', 'Not a code in any installed ICD-10-CM release.')
        # R-3's mutant (a lower-case code folded) fails the first; nothing is folded, trimmed or corrected
        for written in ('k63.5', 'K63.5 ', ' K63.5', 'K63.', 'K6', 'K63.55555', '45385', 'Z86.0100 ', 'K63,5', ''):
            fact = self.says(written, '2026-10-03', 'not_a_shape', f'Written as {written}: not an ICD-10-CM code shape.')
            self.assertEqual((fact['dotted'], fact['release'], fact['releases']), (None, None, []))
        self.says('K63.5\nD2 Z12.11', '2026-10-03', 'not_a_shape',
                  'Written as K63.5\\nD2 Z12.11: not an ICD-10-CM code shape.')  # an unprintable character escaped
        long = 'X' * 100
        self.says(long, '2026-10-03', 'not_a_shape',
                  'Written as ' + 'X' * 60 + '\N{HORIZONTAL ELLIPSIS}: not an ICD-10-CM code shape.')
        # B2: a date outside every installed release is said so, never read against the nearest year
        self.says('K63.5', '2027-10-02', 'no_release_for_date', 'No installed ICD-10-CM release covers 2027-10-02.')
        self.says('K63.5', '2025-09-30', 'no_release_for_date', 'No installed ICD-10-CM release covers 2025-09-30.')
        self.says('K99.9', '2027-10-02', 'no_release_for_date', 'No installed ICD-10-CM release covers 2027-10-02.')

    def test_no_date_of_service_reads_every_installed_release(self):
        fact = self.says('K63.5', None, 'date_unknown', 'No date of service was entered: valid in every installed '
                                                        'release.')
        self.assertEqual((fact['title'], fact['release'], fact['date']), ('Synthetic title of K63.5, revised', None, None))
        self.says('Z87.890', '', 'date_unknown', 'No date of service was entered: it depends on the date. Valid in '
                                                 f'FY2026 {FY26_WINDOW}. A category in FY2027 {FY27_WINDOW}, not valid '
                                                 'for submission.')
        self.says('K21.0', None, 'date_unknown', 'No date of service was entered: a category in every installed '
                                                 'release, not valid for submission. Valid codes under it in FY2027: '
                                                 'K21.00, K21.01.')
        for unreadable in ('2026-13-01', '20261001', '01/10/2026', datetime(2026, 10, 1, tzinfo=dt_timezone.utc)):
            with self.subTest(date=unreadable):
                self.assertEqual(self.fact('Z87.890', unreadable)['state'], 'date_unknown')

    def test_a_dotless_code_is_read_dotted_and_shapes_are_valid_by_the_data(self):
        for written, dotted, state in (('K635', 'K63.5', 'valid'), ('Z1211', 'Z12.11', 'valid'),
                                       ('K2100', 'K21.00', 'valid'), ('K210', 'K21.0', 'header'),
                                       ('QA0.0101', 'QA0.0101', 'valid'), ('QA00101', 'QA0.0101', 'valid'),
                                       ('K6A.01', 'K6A.01', 'valid'), ('J4B.0', 'J4B.0', 'valid'),
                                       ('K31.B', 'K31.B', 'valid'), ('F64.A', 'F64.A', 'valid'), ('A09', 'A09', 'valid'),
                                       ('M86.8X1', 'M86.8X1', 'header'), ('K21', 'K21', 'header')):
            fact = self.fact(written, '2026-10-03')
            with self.subTest(written=written):
                self.assertEqual((fact['written'], fact['dotted'], fact['state']), (written, dotted, state))
        self.assertEqual(self.fact('K635', '2026-10-03')['text'], self.fact('K63.5', '2026-10-03')['text'])

    def test_a_corrected_date_picks_its_own_release(self):
        """D-F-31: the check reads the date it is given - the corrected one when the caller has one."""
        typed, corrected = '2026-09-30', '2026-10-01'
        self.assertEqual((self.fact('Z87.890', typed)['release'], self.fact('Z87.890', typed)['state']), (FY26_APR, 'valid'))
        self.assertEqual((self.fact('Z87.890', corrected)['release'], self.fact('Z87.890', corrected)['state']),
                         (FY27, 'header'))

    def test_one_statement_reads_every_code_and_none_runs_without_a_code_shape(self):
        codes = ['K63.5', 'K21.0', 'C18', 'S72.0', 'X99.1', 'K99.9', 'k63.5', 'Z87.890', 'K635', 'U09.9']
        with self.assertNumQueries(1):
            facts = icd10cm.check_codes(codes, '2026-10-01')
        self.assertEqual(list(facts), codes)
        with self.assertNumQueries(1):
            icd10cm.check_codes(codes, None)
        with self.assertNumQueries(0):
            facts = icd10cm.check_codes(['k63.5', '45385', 'Z86.0100 '], '2026-10-01')
        self.assertEqual({fact['state'] for fact in facts.values()}, {'not_a_shape'})

    def test_every_fact_has_every_key_and_none_of_a_lines(self):
        codes = ['K63.5', 'K21.0', 'X99.1', 'K99.9', 'k63.5', 'Z87.890']
        for day in ('2026-10-01', None, '2027-10-02'):
            for fact in icd10cm.check_codes(codes, day).values():
                with self.subTest(day=day, code=fact['written']):
                    self.assertEqual(set(fact), set(icd10cm.FACT_KEYS))
                    self.assertIn(fact['state'], icd10cm.STATES)
                    self.assertFalse(set(fact) & ROW_KEYS)
        self.assertEqual(icd10cm.check_codes('K63.5', '2026-10-01')['K63.5']['state'], 'valid')  # a code alone
        self.assertEqual(list(icd10cm.check_codes({'code': 'K63.5', 'status': 'ready'}, '2026-10-01')), ['K63.5'])
        self.assertEqual(icd10cm.check_codes(None, '2026-10-01'), {})


class BareVersionLabelTests(SyntheticReleases, TestCase):
    """Refutation round 1, R-r1-read-4: FY2027's version is its year's name alone, so when an April update of that
    year reads a code apart from it, the October release is named 'FY2027-October' in the sentence (its stored version
    unchanged), never 'FY2027', which reads as the whole year; a code both read alike keeps 'FY2027'. The old _label
    said 'Not in FY2027. Valid in FY2027-April (...)'. No fact over the three pinned releases changes (FY2027 is alone
    in its year, and both FY2026 versions carry their month)."""

    def setUp(self):
        super().setUp()
        self.install_all()
        rows = synthetic_rows(FY27)  # April adds K74.0B, and makes K63.5 a category over K63.50 and K63.51
        rows.update({'K74.0B': (True, 'Synthetic title of K74.0B'), 'K63.5': (False, rows['K63.5'][1]),
                     'K63.50': (True, 'Synthetic title of K63.50'), 'K63.51': (True, 'Synthetic title of K63.51')})
        path, pins, _ = self.archive('FY2027-April', dict(sorted(rows.items())))
        icd10cm_import.import_release(path, pins, expected_delta=(3, 1, 0))

    def test_an_october_release_named_by_its_year_alone_is_named_with_its_month_where_its_year_reads_apart(self):
        def text(code, day):
            return icd10cm.check_codes([code], day)[code]['text']
        self.assertEqual(text('K74.0B', '2027-01-15'),
                         'Not in FY2027-October. Valid in FY2027-April (2027-04-01 to 2027-09-30).')
        self.assertEqual(text('K74.0B', '2027-05-01'),
                         'Valid for submission in ICD-10-CM FY2027-April (date of service 2027-05-01). Not in FY2026 '
                         '(2025-10-01 to 2026-09-30). Not in FY2027-October (2026-10-01 to 2027-03-31).')
        fact = icd10cm.check_codes(['K63.5'], '2026-12-01')['K63.5']
        self.assertEqual(fact['text'], 'Valid for submission in ICD-10-CM FY2027-October (date of service 2026-12-01). '
                                       'A category in FY2027-April (2027-04-01 to 2027-09-30), not valid for submission.')
        self.assertEqual(fact['release'], FY27)  # the stored version, as the reports print it
        self.assertEqual([release['version'] for release in fact['releases']], [FY26_OCT, FY26_APR, FY27, 'FY2027-April'])
        # read alike by both releases of the year: the year's name, both windows joined
        self.assertEqual(text('K74.0A', '2027-05-01'),
                         'Valid for submission in ICD-10-CM FY2027 (date of service 2027-05-01). Not in FY2026 '
                         '(2025-10-01 to 2026-09-30).')


class NotInstalledTests(TestCase):
    def test_no_release_installed_and_a_failed_lookup_have_their_own_sentences(self):
        fact = icd10cm.check_codes(['K63.5'], '2026-10-03')['K63.5']
        self.assertEqual((fact['state'], fact['text'], fact['dotted']),
                         ('not_installed', 'The ICD-10-CM code lists are not installed yet; this code was not checked.',
                          'K63.5'))
        self.assertEqual(icd10cm.check_codes(['k63.5'], None)['k63.5']['state'], 'not_a_shape')
        self.assertIsNone(icd10cm.release_for('2026-10-03'))
        failed = icd10cm.not_checked([{'code': 'K63.5', 'status': 'ready'}, 'k63.5'], '2026-10-03')
        self.assertEqual({code: (fact['state'], fact['text'], fact['dotted'], fact['date']) for code, fact in failed.items()},
                         {'K63.5': ('not_checked', 'The ICD-10-CM code lists could not be read when this was coded; '
                                    'this code was not checked.', 'K63.5', '2026-10-03'),
                          'k63.5': ('not_checked', 'The ICD-10-CM code lists could not be read when this was coded; '
                                    'this code was not checked.', None, '2026-10-03')})
        self.assertEqual(set(failed['K63.5']), set(icd10cm.FACT_KEYS))


class RecheckTests(SyntheticReleases, TestCase):
    """D-F-40: a stored not_checked, not_installed or no_release_for_date fact is checked again when read."""

    def test_a_stored_not_installed_fact_reads_as_the_real_state_once_a_release_is_imported(self):
        """R-8's mutant (a stored not_installed not checked again) fails here."""
        stored = list(icd10cm.check_codes(['K74.0A', 'k63.5'], '2026-10-01').values())
        stored.append(icd10cm.not_checked(['X99.1'], '2026-10-01')['X99.1'])
        self.assertEqual([fact['state'] for fact in stored], ['not_installed', 'not_a_shape', 'not_checked'])
        kept = copy.deepcopy(stored)
        self.install_all()
        with self.assertNumQueries(1):  # one statement for every stored fact to check again
            shown = icd10cm.recheck(stored, '2026-10-01')
        self.assertEqual(stored, kept)  # the stored facts are never rewritten
        self.assertEqual([(fact['state'], fact['checked_on_read']) for fact in shown],
                         [('valid', True), ('not_a_shape', False), ('not_in_release', True)])
        self.assertEqual(shown[0]['text'], 'Valid for submission in ICD-10-CM FY2027 (date of service 2026-10-01). Not '
                                           f'in FY2026 {FY26_WINDOW}. Checked when this page was opened.')
        self.assertEqual(shown[1]['text'], 'Written as k63.5: not an ICD-10-CM code shape.')
        self.assertEqual(shown[2]['text'], f'Not in FY2027. Valid in FY2026 {FY26_WINDOW}. Checked when this page was '
                                           'opened.')
        shown[1]['releases'].append('changed')  # what is shown is a copy
        self.assertEqual(stored, kept)

    def test_a_stored_fact_of_any_other_state_is_shown_as_stored_with_no_statement(self):
        self.install_all()
        stored = list(icd10cm.check_codes(['K63.5', 'K21.0', 'K99.9', 'k63.5'], '2026-10-03').values())
        with self.assertNumQueries(0):
            shown = icd10cm.recheck(stored, '2026-10-03')
        self.assertEqual([{**fact, 'checked_on_read': False} for fact in stored], shown)

    def test_a_stored_no_release_for_date_fact_is_checked_again_with_the_rounds_date(self):
        self.install_all()
        stored = [icd10cm.check_codes(['K63.5'], '2027-10-02')['K63.5']]
        self.assertEqual(stored[0]['state'], 'no_release_for_date')
        again = icd10cm.recheck(stored, '2027-10-02')[0]  # no FY2028 yet: the same answer, checked when read
        self.assertEqual((again['state'], again['text'], again['checked_on_read']),
                         ('no_release_for_date', 'No installed ICD-10-CM release covers 2027-10-02. Checked when this '
                          'page was opened.', True))
        corrected = icd10cm.recheck(stored, '2026-10-03')[0]  # the round's date as the caller reads it now
        self.assertEqual((corrected['state'], corrected['release']), ('valid', FY27))


class CheckerFactsTests(SyntheticReleases, TestCase):
    def test_the_heading_then_one_line_per_diagnosis_with_its_official_title(self):
        self.install_all()
        facts = icd10cm.check_codes(['K63.5', 'K21.0', 'k63.5'], '2026-10-03')
        text = icd10cm.checker_facts([('D1', facts['K63.5']), ('D2', facts['K21.0']), ('D3', facts['k63.5'])])
        self.assertEqual(text, "Official ICD-10-CM facts for the date of service (from CDC's code files; facts to check "
                               'the list against, not advice):\n'
                               'D1 K63.5: Valid for submission in ICD-10-CM FY2027 (date of service 2026-10-03). '
                               'Official title: Synthetic title of K63.5, revised.\n'
                               'D2 K21.0: A category in FY2027, not valid for submission. Valid codes under it: K21.00, '
                               'K21.01. Official title: Synthetic title of K21.0.\n'
                               'D3 k63.5: Written as k63.5: not an ICD-10-CM code shape.')
        self.assertEqual(icd10cm.checker_facts([]), '')
        # a written code holding a line break cannot add a line of facts of its own
        written = 'K63.5\nD9 Z12.11: Valid for submission'
        fact = icd10cm.check_codes([written], '2026-10-03')[written]
        self.assertEqual(len(icd10cm.checker_facts([('D1', fact)]).splitlines()), 2)


# --- the lead's D-X-123: the codes the release in force added, told to both reads ----------------------------------------

# synthetic_rows: FY2026-April adds U09.9 to FY2026-October; FY2027 adds these 14 to FY2026-April (valid now, valid in
# no form before: new codes, and none a header then), in the order file's order - its rows are written sorted by code
FY27_ADDED = ('K31.B', 'K6A.01', 'K6A.09', 'K6A.8', 'K74.0A', 'M86.8X1A', 'Z68.10', 'Z68.11', 'Z86.17', 'Z87.8901',
              'Z87.8902', 'Z87.8903', 'Z87.8904', 'Z87.8909')
ADDED_HEADING = ('ICD-10-CM {release} is the release in force for the date of service {day}. The codes it added '
                 'against {earlier}, the release before it, each with its official title (official facts from the code '
                 'files, not advice):')


def added_block(release, day, earlier, codes) -> str:
    """The block release_added renders: its heading, then each code with its synthetic official title."""
    return '\n'.join([ADDED_HEADING.format(release=release, day=day, earlier=earlier),
                       *(f'{code} Synthetic title of {code}' for code in codes)])


class ReleaseAddedTests(SyntheticReleases, TestCase):
    """D-X-123: release_added - the release in force for a date of service, read as release_for reads it, the installed
    release before it, and the codes valid in the first and not in the second, each with its official title - from the
    installed lists and the date alone; '' when there is none to tell."""

    def added(self, service_date):
        found = getattr(icd10cm, 'release_added', None)
        self.assertTrue(callable(found), 'icd10cm.release_added is missing (D-X-123)')
        return found(service_date)

    def test_the_release_in_force_on_each_boundary_against_the_one_before_it(self):
        outcomes = {outcome.release: outcome for outcome in self.install_all()}
        april = added_block(FY26_APR, '{day}', FY26_OCT, ['U09.9'])
        fy27 = added_block(FY27, '{day}', FY26_APR, FY27_ADDED)
        # the boundary table release_for reads (QuillMD's, D-F-3): no release; FY2026-October, which has none installed
        # before it; FY2026-April against FY2026-October; FY2027 against FY2026-April; no release
        table = {'2025-09-30': '', '2025-10-01': '', '2026-03-31': '', '2026-04-01': april, '2026-09-30': april,
                 '2026-10-01': fy27, '2027-09-30': fy27, '2027-10-01': ''}
        for day, expected in table.items():
            with self.subTest(day=day):
                text = self.added(day)
                self.assertEqual(text, expected.replace('{day}', day))
                self.assertEqual(self.added(date.fromisoformat(day)), text)  # a date and its ISO text alike
                release = icd10cm.release_for(day)
                if text:  # the heading names the release release_for chooses, the latest before it, and the date
                    self.assertTrue(text.startswith(f'ICD-10-CM {release.version} is the release in force for the '
                                                    f'date of service {day}. '))
        # the count the importer gave its delta's 'added' against the release before (D-X-48) - a count only: the
        # codes themselves are held to the importer's in test_a_header_made_valid_is_told_as_the_importer_counts_it_added
        self.assertEqual(outcomes[FY27].delta['added'], len(FY27_ADDED))
        self.assertEqual(outcomes[FY26_APR].delta['added'], 1)

    def test_every_day_around_each_boundary_reads_the_release_release_for_chooses(self):
        self.install_all()
        for start in (date(2025, 9, 28), date(2026, 3, 29), date(2026, 9, 28), date(2027, 9, 28)):
            for step in range(6):
                day = start + timedelta(days=step)
                release = icd10cm.release_for(day)
                with self.subTest(day=day.isoformat()):
                    text = self.added(day)
                    expected = {None: '', FY26_OCT: '', FY26_APR: added_block(FY26_APR, day, FY26_OCT, ['U09.9']),
                                FY27: added_block(FY27, day, FY26_APR, FY27_ADDED)}
                    self.assertEqual(text, expected[release.version if release is not None else None])

    def test_none_when_no_release_before_the_one_in_force_is_installed(self):
        self.install(FY27, no_earlier=True)
        self.assertEqual(self.added('2026-10-01'), '')  # FY2027 alone: nothing to compare it with
        self.assertEqual(self.added('2027-09-30'), '')

    def test_none_when_the_release_in_force_added_no_code(self):
        # the real FY2026-April: CMS's members are byte-identical to CDC's FY2026, so its delta is 0, 0, 0
        self.install(FY26_OCT)
        path, pins, _rows = self.archive(FY26_APR, synthetic_rows(FY26_OCT))
        icd10cm_import.import_release(path, pins, expected_delta=(0, 0, 0))
        for day in ('2026-04-01', '2026-06-15', '2026-09-30'):
            with self.subTest(day=day):
                self.assertEqual(icd10cm.release_for(day).version, FY26_APR)
                self.assertEqual(self.added(day), '')

    def test_read_from_the_date_alone(self):
        self.install_all()
        found = getattr(icd10cm, 'release_added', None)
        self.assertTrue(callable(found), 'icd10cm.release_added is missing (D-X-123)')
        # nothing but a date of service reaches it: no note, no context, no answer
        self.assertEqual(list(inspect.signature(found).parameters), ['service_date'])
        # no date - or none that reads as one - reads nothing and tells nothing
        for value in (None, '', '2026-13-01', '20261001', '2026-10-01T00:00:00', ' 2026-10-01',
                      datetime(2026, 10, 1, tzinfo=dt_timezone.utc), 20261001, {'date': '2026-10-01'}):
            with self.subTest(value=value), self.assertNumQueries(0):
                self.assertEqual(found(value), '')
        with self.assertNumQueries(2):  # the releases, then the codes
            self.assertTrue(found('2026-10-01'))
        with self.assertNumQueries(1):  # no release covers the date: the releases alone
            self.assertEqual(found('2027-10-01'), '')
        with self.assertNumQueries(1):  # no release before the one in force
            self.assertEqual(found('2025-10-01'), '')

    def test_a_title_that_is_not_printable_stays_on_its_line(self):
        # the importer refuses such a title; a row made any other way still cannot break the block's lines - every
        # boundary str.splitlines reads, each in its own code's title, and how its line shows it, written as literals
        # (lane DX repair, falsegreen-3: a line feed alone let an escape of '\n' alone pass)
        release_row(version='FY2026-April', fiscal_year=2026, effective_start=date(2026, 4, 1),
                    fiscal_year_end=date(2026, 9, 30)).save()
        later = release_row()
        later.save()
        planted = {'\n': '\\n', '\r': '\\r', '\x0b': '\\x0b', '\x0c': '\\x0c', '\x1c': '\\x1c', '\x1d': '\\x1d',
                   '\x1e': '\\x1e', '\x85': '\\x85', '\u2028': '\\u2028', '\u2029': '\\u2029'}
        for boundary in planted:  # the control: each plant is a line boundary of its own
            self.assertEqual(f'a{boundary}b'.splitlines(), ['a', 'b'])
        codes = FY27_ADDED[:len(planted)]
        for number, (code, boundary) in enumerate(zip(codes, planted), start=1):
            models.DiagnosisCode.objects.create(release=later, code=code, valid=True, order_number=number,
                                                short_title='Synthetic', title=f'Synthetic{boundary}K99.9 a planted line')
        text = self.added('2026-10-01')
        self.assertEqual(text.splitlines(), [added_block('FY2027', '2026-10-01', 'FY2026-April', []),
                                             *(f'{code} Synthetic{shown}K99.9 a planted line'
                                               for code, shown in zip(codes, planted.values()))])

    def test_a_title_the_importer_accepts_keeps_its_letters_and_escapes_only_its_unprintable_characters(self):
        # lane DX repair, request-3: the importer refuses only what can break a line (Cc, Zl, Zp), so a no-break space,
        # a soft hyphen or a zero-width space reaches the block through the real importer; only that character is
        # escaped - never the title's accented letters, nor a backslash it holds
        self.install(FY26_OCT)
        self.install(FY26_APR)
        rows = synthetic_rows(FY27)
        planted = {'K31.B': ('Ménière disease of right ear', 'Ménière\\xa0disease of right ear'),
                   'K6A.01': ('Synthetic Zürich­type title', 'Synthetic Zürich\\xadtype title'),
                   'K6A.09': ('Synthetic zero​width \\ title', 'Synthetic zero\\u200bwidth \\ title')}
        for code, (title, _shown) in planted.items():
            rows[code] = (True, title)
        path, pins, _ = self.archive(FY27, rows)
        icd10cm_import.import_release(path, pins, expected_delta=(14, 4, 1))
        for code, (title, _shown) in planted.items():  # stored exactly as the order file holds it
            self.assertEqual(models.DiagnosisCode.objects.get(release__version=FY27, code=code).title, title)
            self.assertFalse(title.isprintable())
        expected = added_block(FY27, '2026-10-01', FY26_APR, FY27_ADDED).splitlines()
        for index, line in enumerate(expected):
            code = line.split(' ', 1)[0]
            if code in planted:
                expected[index] = f'{code} {planted[code][1]}'
        self.assertEqual(self.added('2026-10-01').splitlines(), expected)
        self.assertEqual(len(expected), 1 + len(FY27_ADDED))  # one line per code, the heading first

    def test_a_header_made_valid_is_told_as_the_importer_counts_it_added(self):
        # R3-3 step 7's "header to valid" (lane DX repair, falsegreen-1): X99's only child deleted and X99 made valid -
        # added, though X99 had a row in the release before (a header then); the block's codes are the importer's added
        # codes, compared as codes and not as a count
        self.install(FY26_OCT)
        rows = synthetic_rows(FY26_APR)
        del rows['X99.1']
        rows['X99'] = (True, 'Synthetic title of X99')
        path, pins, _ = self.archive(FY26_APR, rows)
        outcome = icd10cm_import.import_release(path, pins, expected_delta=(2, 1, 0))
        self.assertEqual(outcome.delta['headers_now_valid'], 1)
        october = synthetic_rows(FY26_OCT)
        self.assertEqual(october['X99'][0], False)  # a header in the release before
        added = [code for code, (valid, _title) in rows.items() if valid and not october.get(code, (False,))[0]]
        self.assertEqual(added, ['U09.9', 'X99'])
        self.assertEqual(len(added), outcome.delta['added'])
        self.assertEqual(self.added('2026-05-01'), added_block(FY26_APR, '2026-05-01', FY26_OCT, added))

    def test_the_lines_keep_the_order_file_s_order_where_it_is_not_the_code_s_sort(self):
        # lane DX repair, falsegreen-2 and request-4: the tabular list places C4A before C44 (FY2027's numbers 1605 and
        # 1608) and C7A and C7B after C75 and before C76, so its order is not the codes' sort; the rows are written in
        # neither order, so a block read in code order, or in the order the rows were written, fails here (FY27_ADDED's
        # rows are written sorted by code, so their block is in both orders at once)
        release_row(version='FY2026-April', fiscal_year=2026, effective_start=date(2026, 4, 1),
                    fiscal_year_end=date(2026, 9, 30)).save()
        later = release_row(valid_count=5)
        later.save()
        numbers = {'C4A.9': 1605, 'C44.00': 1608, 'C7A.00': 2110, 'C7B.00': 2120, 'C76.1': 2150}
        written = ('C7B.00', 'C44.00', 'C76.1', 'C4A.9', 'C7A.00')
        for code in written:
            models.DiagnosisCode.objects.create(release=later, code=code, valid=True, order_number=numbers[code],
                                                short_title='Synthetic', title=f'Synthetic title of {code}')
        in_order = sorted(numbers, key=numbers.get)
        by_code = list(later.codes.order_by('code').values_list('code', flat=True))
        self.assertEqual(len({tuple(in_order), tuple(by_code), written}), 3)  # the control: three orders, all apart
        self.assertEqual(self.added('2026-10-01'), added_block('FY2027', '2026-10-01', 'FY2026-April', in_order))


class ReleaseAddedNamesTests(SyntheticReleases, TestCase):
    """D-X-123's heading names each release as R-r1-read-4 names it: FY2027's version is its year's name alone, so once
    an April update of that year is installed the October release is named 'FY2027-October', never 'FY2027', which
    reads as the whole year (BareVersionLabelTests' releases: FY2027-April adds K63.50, K63.51 and K74.0B, and makes
    K63.5 a category). With FY2027 alone in its year it is named 'FY2027' (ReleaseAddedTests)."""

    def setUp(self):
        super().setUp()
        self.install_all()
        rows = synthetic_rows(FY27)
        rows.update({'K74.0B': (True, 'Synthetic title of K74.0B'), 'K63.5': (False, rows['K63.5'][1]),
                     'K63.50': (True, 'Synthetic title of K63.50'), 'K63.51': (True, 'Synthetic title of K63.51')})
        path, pins, _ = self.archive('FY2027-April', dict(sorted(rows.items())))
        icd10cm_import.import_release(path, pins, expected_delta=(3, 1, 0))

    def test_an_october_release_named_by_its_year_alone_is_named_with_its_month_beside_an_april_update(self):
        added = getattr(icd10cm, 'release_added', None)
        self.assertTrue(callable(added), 'icd10cm.release_added is missing (D-X-123)')
        self.assertEqual(added('2027-05-01'), added_block('FY2027-April', '2027-05-01', 'FY2027-October',
                                                          ['K63.50', 'K63.51', 'K74.0B']))
        self.assertEqual(added('2026-12-01'), added_block('FY2027-October', '2026-12-01', FY26_APR, FY27_ADDED))
        self.assertEqual(icd10cm.release_for('2026-12-01').version, FY27)  # the stored version is unchanged
        # both FY2026 versions carry their month already: named as stored
        self.assertEqual(added('2026-05-01'), added_block(FY26_APR, '2026-05-01', FY26_OCT, ['U09.9']))


# --- F12 (spec 8.1): the lookup's plan at a release's order of size ---------------------------------------------------

def plan_nodes(node):
    yield node
    for child in node.get('Plans', ()):
        yield from plan_nodes(child)


class LookupPlanTests(TestCase):
    """F12 (spec 8.1: the ICD lookup by an index, at most 1 ms), as lane R's measurement over the three real releases
    found it (test wave 1, 2026-11-28; laneR/F12-MEASURE.json): the lookup's one statement read studio_diagnosiscode
    whole - the planner flattened its LATERAL read into a hash join, where neither index serves the twenty OR'd prefixes
    without the release that leads both - 116.8 ms for twenty codes; read release by release through
    icd10cm_code_prefix, the same rows took about 1.2 ms of execution (laneR/F12-DIAG2.json). Here three synthetic
    releases of a release's order of size are written straight into the table (the importer's whole-release checks are
    not what this measures), ANALYZEd as the server's autovacuum soon would be, and the statement check_codes sends for
    twenty codes is EXPLAINed: it reads the codes table through icd10cm_code_prefix, never sequentially."""

    CATEGORIES = 2600  # A00 to Z99, each a header over ten valid codes (A00.0 to A00.9): 28,600 rows a release
    CODES = ('K21', 'K21.9', 'K63.5', 'Z12.1', 'K57.3', 'D12.5', 'K21.0', 'Z87.8', 'R10.9', 'Q99.9', 'D12.6', 'K92.1',
             'Z86.0', 'K31', 'K60.1', 'Z83.7', 'Z83.1', 'K63.8', 'XX1.1', 'B99.9')

    def setUp(self):
        super().setUp()
        table = models.DiagnosisCode._meta.db_table
        column = models.DiagnosisCode._meta.get_field('release').column
        category = "chr(65 + n / 100) || lpad((n %% 100)::text, 2, '0')"
        with connection.cursor() as cursor:
            for release in (release_row(version=FY26_OCT, fiscal_year=2026, effective_start=date(2025, 10, 1),
                                        fiscal_year_end=date(2026, 9, 30)),
                            release_row(version=FY26_APR, fiscal_year=2026, effective_start=date(2026, 4, 1),
                                        fiscal_year_end=date(2026, 9, 30)),
                            release_row()):
                release.save()
                cursor.execute(f'INSERT INTO {table} ({column}, code, valid, order_number, short_title, title) '
                               "SELECT %s, code, valid, row_number() OVER (ORDER BY code), 'Short ' || code, "
                               "'Synthetic title of ' || code FROM ("
                               f'SELECT {category} AS code, false AS valid FROM generate_series(0, %s) n UNION ALL '
                               f"SELECT {category} || '.' || digit, true FROM generate_series(0, %s) n, "
                               'generate_series(0, 9) digit) codes',
                               [release.pk, self.CATEGORIES - 1, self.CATEGORIES - 1])
            cursor.execute(f'ANALYZE {table}')
            cursor.execute(f'ANALYZE {models.DiagnosisRelease._meta.db_table}')
        self.assertEqual(models.DiagnosisCode.objects.count(), 3 * 11 * self.CATEGORIES)

    def test_twenty_codes_over_three_releases_are_read_through_the_prefix_index(self):
        seen = []

        def capture(execute, sql, params, many, context):
            seen.append((sql, params))
            return execute(sql, params, many, context)
        with connection.execute_wrapper(capture):
            facts = icd10cm.check_codes(self.CODES, '2026-10-03')
        self.assertEqual(len(seen), 1)  # one statement still (R3-5)
        self.assertEqual((facts['K21']['state'], facts['K21']['valid_under_total'], facts['K21.9']['state'],
                          facts['XX1.1']['state'], facts['K21.9']['release']), ('header', 10, 'valid', 'not_icd10cm', FY27))
        with connection.cursor() as cursor:
            cursor.execute('EXPLAIN (FORMAT JSON) ' + seen[0][0], seen[0][1])
            found = cursor.fetchone()[0]
        nodes = list(plan_nodes((json.loads(found) if isinstance(found, str) else found)[0]['Plan']))
        shown = [' '.join(str(node.get(key) or '-') for key in ('Node Type', 'Relation Name', 'Index Name'))
                 for node in nodes]
        table = models.DiagnosisCode._meta.db_table
        self.assertFalse([node for node in nodes if node.get('Node Type') == 'Seq Scan'
                          and node.get('Relation Name') == table], shown)
        self.assertIn('icd10cm_code_prefix', {node.get('Index Name') for node in nodes}, shown)


# --- the property test: the check never changes a code or a status ------------------------------------------------------

def coded_lists(value):
    """Every list of coded lines (dicts holding 'code') inside a JSON value or a built answer."""
    if isinstance(value, list):
        if value and all(isinstance(item, dict) and 'code' in item for item in value):
            yield value
        for item in value:
            yield from coded_lists(item)
    elif isinstance(value, dict):
        for item in value.values():
            yield from coded_lists(item)


def recorded_answers() -> dict:
    """{where: coded lines} of every recorded synthetic answer: each JSON fixture under tests/fixtures (the customer
    payloads' codes, and whatever coded lists later fixtures add), the support factories' answers (tests.support.coding
    and tests.support.rounds), and diagnosis-shaped lines in every status."""
    found = {}
    for path in sorted(FIXTURES.rglob('*.json')):
        for number, lines in enumerate(coded_lists(json.loads(path.read_text(encoding='utf-8')))):
            found[f'{path.relative_to(FIXTURES)}#{number}'] = lines
    statuses = ('ready', 'needs_review', 'needs_answer', 'not_supported')
    reader = f.reader_result([f.code('45385', status) for status in statuses] + [f.code('G0105'), f.code('Z1211')])
    checker = f.checker_result([f.review('45385'), r.review('L1', '45380', 'disagree')], missed=[r.missed('45378')])
    found.update({'support reader codes': reader['codes'], 'support checker reviews': checker['reviews'],
                  'support checker missed': checker['missed_codes']})
    found['diagnosis-shaped lines'] = [
        {'line': f'D{number}', 'code': code, 'status': status, 'reason': 'Synthetic.', 'evidence': [], 'question': None}
        for number, (code, status) in enumerate((('K21.0', 'ready'), ('Z87.890', 'needs_answer'), ('k63.5', 'not_supported'),
                                                  ('Z1211', 'needs_review'), ('K74.0A', 'ready'), ('X99.1', 'ready'),
                                                  ('K99.9', 'needs_review'), ('U09.9', 'ready')), start=1)]
    return found


class PropertyTests(SyntheticReleases, TestCase):
    def test_the_check_never_changes_a_code_or_a_status_over_every_recorded_synthetic_answer(self):
        """R3-5's property (R-9's mutant, a check that rewrites a status, fails here): every line passed in is the same
        afterwards, codes and statuses included; each written code has its fact, keyed by it exactly; no fact holds a
        line's key; showing the stored facts again changes none of them either."""
        self.install_all()
        answers = recorded_answers()
        self.assertGreaterEqual(len(answers), 10, sorted(answers))  # the property is not vacuous
        self.assertTrue(any(name.startswith('customer/') for name in answers), sorted(answers))
        states = set()
        for where, lines in answers.items():
            for day in (None, '2026-09-30', '2026-10-01', '2027-10-02'):
                before = copy.deepcopy(lines)
                facts = icd10cm.check_codes(lines, day)
                with self.subTest(where=where, day=day):
                    self.assertEqual(lines, before)
                    written = {line['code'] if isinstance(line['code'], str) else str(line['code']) for line in lines}
                    self.assertEqual(set(facts), written)
                    for code, fact in facts.items():
                        self.assertEqual(fact['written'], code)
                        self.assertFalse(set(fact) & ROW_KEYS, code)
                    stored = copy.deepcopy(list(facts.values()))
                    icd10cm.recheck(stored, day)
                    self.assertEqual(stored, list(facts.values()))
                    states.update(fact['state'] for fact in facts.values())
        self.assertLessEqual({'valid', 'header', 'not_in_release', 'not_icd10cm', 'not_a_shape', 'date_unknown',
                              'no_release_for_date'}, states)  # every state the lookup reaches was exercised


# --- R3-3: the importer ------------------------------------------------------------------------------------------------------

class ImporterTests(SyntheticReleases, TestCase):
    def refused(self, path, pins, match, **kwargs):
        before = self.written()
        with self.assertRaisesRegex(icd10cm_import.IcdImportError, match):
            icd10cm_import.import_release(path, pins, **(kwargs or {'no_earlier': True}))
        self.assertEqual(self.written(), before)  # nothing was written

    def test_a_release_is_loaded_with_one_security_event_on_a_database_with_no_workspace(self):
        """D-F-50 (R-7's mutant, an AuditEvent instead, fails here: an AuditEvent needs a workspace)."""
        self.assertEqual(models.Workspace.objects.count(), 0)
        path, pins, rows = self.archive(FY26_OCT)
        outcome = icd10cm_import.import_release(path, pins, no_earlier=True)
        self.assertEqual((outcome.written, outcome.already_loaded, outcome.checked, outcome.delta),
                         (len(rows), False, False, None))
        release = models.DiagnosisRelease.objects.get()
        self.assertEqual((release.version, release.fiscal_year, release.effective_start, release.fiscal_year_end),
                         (FY26_OCT, 2026, date(2025, 10, 1), date(2026, 9, 30)))
        self.assertEqual((release.archive_url, release.archive_name, release.archive_sha256, release.codes_member,
                          release.order_member, release.retrieved_at),
                         (pins.url, 'icd10cm-Code Descriptions-2026.zip', pins.archive_sha256, pins.codes_member,
                          pins.order_member, RETRIEVED))
        self.assertTrue(release.source_note.startswith('Published by the National Center for Health Statistics'))
        self.assertEqual({code: (row.valid, row.title) for code, row in
                          ((row.code, row) for row in models.DiagnosisCode.objects.filter(release=release))}, rows)
        self.assertEqual(models.DiagnosisCode.objects.get(code='K21.00').short_title, 'Short K21.00')
        event = models.SecurityEvent.objects.get(event='reference.icd10cm_imported')
        self.assertEqual((event.workspace_id, event.actor_id, event.subject_id), (None, None, None))
        self.assertEqual(event.data, {'version': FY26_OCT, 'rows': len(rows), 'valid': pins.valid_count,
                                      'headers': pins.header_count, 'archive_sha256': pins.archive_sha256,
                                      'codes_sha256': pins.codes_sha256, 'order_sha256': pins.order_sha256,
                                      'url': pins.url})
        self.assertEqual(self.written()['audit'], 0)

    def test_a_rerun_with_the_same_pins_verifies_every_row_and_writes_nothing(self):
        """R-6's mutant (a rerun that writes rows) fails here."""
        path, pins, rows = self.archive(FY26_OCT)
        icd10cm_import.import_release(path, pins, no_earlier=True)
        before = self.written()
        outcome = icd10cm_import.import_release(path, pins, no_earlier=True)
        self.assertEqual((outcome.written, outcome.already_loaded, outcome.rows), (0, True, len(rows)))
        self.assertEqual(self.written(), before)
        # downloaded again later, the same bytes are the same release
        again = icd10cm_import.import_release(path, pins_for(FY26_OCT, path.read_bytes(), codes_file(rows).encode(),
                                                             order_file(rows).encode(), rows,
                                                             retrieved_at=RETRIEVED + timedelta(days=1)),
                                              no_earlier=True)
        self.assertEqual((again.written, self.written()), (0, before))

    def test_an_installed_release_is_never_changed(self):
        self.install(FY26_OCT)
        rows = synthetic_rows(FY26_OCT)
        rows['K63.5'] = (True, 'Synthetic title of K63.5, rewritten')
        path, pins, _ = self.archive(FY26_OCT, rows)
        self.refused(path, pins, 'installed with other pins')
        # a row changed behind the importer's back is found on the rerun, row by row
        with connection.cursor() as cursor:
            cursor.execute(f'UPDATE {models.DiagnosisCode._meta.db_table} SET title = %s WHERE code = %s',
                           ['Synthetic title, tampered', 'K21.00'])
        path, pins, _ = self.archive(FY26_OCT)
        self.refused(path, pins, 'rows differ')
        # another release for the same fiscal year and start (the archive's layout is FY2026-October's; only the pins'
        # version differs - archive()'s and pins_for()'s first parameter is the layout's release, so it is replaced here)
        path, pins, _ = self.archive(FY26_OCT)
        self.refused(path, icd10cm_import.Pins(**{**pins.__dict__, 'version': 'FY2026-Other'}), 'never replaced')

    def test_the_archive_must_be_the_pinned_file(self):
        """R-5's mutant (the archive's sha256 not checked) fails the second refusal: its members are the pinned ones."""
        path, pins, _ = self.archive(FY26_OCT)
        self.refused(path, pins_for(FY26_OCT, path.read_bytes() + b'x', b'', b'', synthetic_rows(FY26_OCT),
                                    codes_sha256=pins.codes_sha256, order_sha256=pins.order_sha256), 'bytes, not')
        self.refused(path, icd10cm_import.Pins(**{**pins.__dict__, 'archive_sha256': '0' * 64}), 'sha256 differs')
        self.refused(path, icd10cm_import.Pins(**{**pins.__dict__, 'codes_sha256': '0' * 64}), 'not the pinned member')
        self.refused(path, icd10cm_import.Pins(**{**pins.__dict__, 'order_member': 'icd10cm-order-2027.txt'}),
                     'holds no member')
        link = self.folder / 'link.zip'
        link.symlink_to(path)
        self.refused(link, pins, 'not a link')
        self.refused(os.path.relpath(path), pins, 'absolute path')
        self.refused(self.folder, pins, 'not a regular file')
        self.refused(self.folder / 'absent.zip', pins, 'could not be opened')

    def test_only_the_two_pinned_members_are_opened(self):
        path, pins, _ = self.archive(FY26_APR)
        opened, real_open = [], zipfile.ZipFile.open

        def spy(archive, name, *args, **kwargs):
            opened.append(name.filename if isinstance(name, zipfile.ZipInfo) else name)
            return real_open(archive, name, *args, **kwargs)
        with mock.patch.object(zipfile.ZipFile, 'open', spy):
            icd10cm_import.import_release(path, pins, no_earlier=True)
        self.assertEqual(opened, ['Code Descriptions/icd10cm_codes_2026.txt', 'Code Descriptions/icd10cm_order_2026.txt'])

    def test_the_pins_must_name_an_official_release(self):
        path, pins, _ = self.archive(FY27)
        for replaced, said in (({'url': 'https://example.org/icd10cm.zip'}, 'cdc.gov or cms.gov'),
                               ({'url': 'http://ftp.cdc.gov/icd10cm.zip'}, 'cdc.gov or cms.gov'),
                               ({'url': 'https://cdc.gov.example.org/icd10cm.zip'}, 'cdc.gov or cms.gov'),
                               ({'url': 'https://FTP.CDC.GOV/icd10cm.zip'}, 'cdc.gov or cms.gov'),
                               ({'url': 'https://ftp.cdc.gov/' + 'a' * 200 + '.zip'}, 'cdc.gov or cms.gov'),
                               ({'url': 'https://ftp.cdc.gov/icd10cm.txt'}, 'names no zip'),
                               ({'version': 'FY2027', 'fiscal_year': 2026}, 'not a release of fiscal year'),
                               ({'version': 'fy2027'}, 'no release name'),
                               ({'effective_start': date(2026, 9, 30)}, 'outside fiscal year'),
                               ({'effective_start': date(2027, 10, 1)}, 'outside fiscal year'),
                               ({'codes_member': '../icd10cm-codes-2027.txt'}, 'relative path'),
                               ({'codes_member': '/icd10cm-codes-2027.txt'}, 'relative path'),
                               ({'order_member': LAYOUT[FY27][3]}, 'must differ'),
                               ({'archive_sha256': 'A' * 64}, 'lower-case hexadecimal'),
                               ({'valid_count': -1}, 'whole number'),
                               ({'retrieved_at': datetime(2026, 11, 26, 3, 48)}, 'UTC offset'),
                               ({'retrieved_at': datetime(2999, 1, 1, tzinfo=dt_timezone.utc)}, 'future')):
            with self.subTest(replaced=replaced):
                self.refused(path, icd10cm_import.Pins(**{**pins.__dict__, **replaced}), said)

    def test_the_codes_file_and_the_order_file_are_read_strictly(self):
        rows = synthetic_rows(FY26_OCT)
        good_codes, good_order = codes_file(rows), order_file(rows)
        first = good_codes.split('\r\n')[0]
        cases = (
            ({'codes': good_codes.encode('utf-8').replace(b'Synthetic title of A09', b'Synthetic title \xff of A09')},
             'not UTF-8'),
            ({'codes': good_codes + first + '\r\n'}, 'lists A09 again'),
            ({'order': good_order + good_order.split('\r\n')[0].replace('00001', '99999') + '\r\n'}, 'again'),
            ({'codes': good_order}, 'not a codes-file record'),  # an order file given as the codes file
            ({'codes': 'Add:    K31.B   Synthetic addendum line\r\n' + good_codes}, 'not a codes-file record'),
            ({'order': good_codes}, 'not an order-file record'),
            ({'codes': good_codes.replace('A09    ', 'A09   ', 1)}, 'not a codes-file record'),
            ({'codes': good_codes.replace('Synthetic title of A09', 'Synthetic\ttitle of A09')}, 'control character'),
            ({'order': good_order.replace('00001 A09    ', '00001 A09   ')}, 'not an order-file record'),
        )
        for built, said in cases:
            with self.subTest(said=said, built=sorted(built)):
                path, pins, _ = self.archive(FY26_OCT, rows, **built)
                self.refused(path, pins, said)

    def test_titles_of_400_characters_are_kept_and_of_401_refused(self):
        for length, kept in ((400, True), (401, False)):
            rows = synthetic_rows(FY26_OCT)
            rows['K63.5'] = (True, 'T' * length)
            path, pins, _ = self.archive(FY26_OCT, rows)
            with self.subTest(length=length):
                if kept:
                    icd10cm_import.import_release(path, pins, no_earlier=True)
                    self.assertEqual(models.DiagnosisCode.objects.get(code='K63.5').title, 'T' * length)
                else:
                    self.refused(path, pins, 'a title is 1 to 400')

    def test_a_byte_order_mark_crlf_and_blank_lines_are_read_and_nothing_else_is_skipped(self):
        rows = synthetic_rows(FY26_OCT)
        codes = '\N{ZERO WIDTH NO-BREAK SPACE}' + codes_file(rows).replace('\r\n', '\r\n\r\n', 3) + '   \r\n'
        path, pins, _ = self.archive(FY26_OCT, rows, codes=codes, order=order_file(rows) + '\n')
        outcome = icd10cm_import.import_release(path, pins, no_earlier=True)
        self.assertEqual(outcome.rows, len(rows))

    def test_the_order_file_and_the_codes_file_must_agree(self):
        rows = synthetic_rows(FY26_OCT)
        missing = {code: row for code, row in rows.items() if code != 'K63.5'}
        path, pins, _ = self.archive(FY26_OCT, rows, codes=codes_file(missing))
        self.refused(path, pins, 'disagree: 1 valid code')
        retitled = dict(rows, **{'K63.5': (True, 'Synthetic title of K63.5 in the codes file only')})
        path, pins, _ = self.archive(FY26_OCT, rows, codes=codes_file(retitled))
        self.refused(path, pins, 'another title')

    def test_counts_must_be_the_pinned_ones_and_a_whole_release_s_worth(self):
        path, pins, _ = self.archive(FY26_OCT)
        self.refused(path, icd10cm_import.Pins(**{**pins.__dict__, 'valid_count': pins.valid_count + 1}), 'not the pinned')
        self.refused(path, icd10cm_import.Pins(**{**pins.__dict__, 'header_count': pins.header_count - 1}), 'not the pinned')
        with mock.patch.object(icd10cm_import, 'MIN_VALID_CODES', 70_000):  # the real floor: a subset is refused
            self.refused(path, pins, 'at least 70000')

    def test_the_delta_against_the_release_before_is_held_to_the_expected_counts(self):
        self.refused(*self.archive(FY26_OCT)[:2], 'no delta to compare', expected_delta=(0, 0, 0))
        self.install(FY26_OCT)
        self.refused(*self.archive(FY26_APR)[:2], 'give the expected delta', no_earlier=True)
        self.refused(*self.archive(FY26_APR)[:2], 'not both', expected_delta=(1, 0, 0), no_earlier=True)
        self.refused(*self.archive(FY26_APR)[:2], 'not the expected 0, 0 and 0', expected_delta=(0, 0, 0))
        april = self.install(FY26_APR)
        self.assertEqual(april.delta, {'against': FY26_OCT, 'added': 1, 'removed': 0, 'removed_deleted': 0,
                                       'removed_now_headers': 0, 'headers_now_valid': 0, 'revised': 0})
        self.refused(*self.archive(FY27)[:2], 'not the expected 190, 30 and 4', expected_delta=(190, 30, 4))
        fy27 = self.install(FY27)
        self.assertEqual(fy27.delta, {'against': FY26_APR, 'added': 14, 'removed': 4, 'removed_deleted': 1,
                                      'removed_now_headers': 3, 'headers_now_valid': 0, 'revised': 1})
        # its own rerun reads the same delta against the same release, and writes nothing
        self.assertEqual((self.install(FY27).delta, self.install(FY27).written), (fy27.delta, 0))

    def test_a_header_retitled_is_no_revision_as_the_codes_addenda_count_none(self):
        """Refutation round 1, R-r1-import-0: titles revised counts codes valid in both releases, as the codes addenda's
        Revise lines do (CDC's FY2026: 38 there; its order addenda count 45, 7 of them headers). A release whose only
        change is a header's title is held to 0, 0, 0 and accepted; it was refused (1 title revised)."""
        self.install(FY26_OCT)
        rows = synthetic_rows(FY26_OCT)
        rows['K21'] = (False, 'Synthetic title of K21, revised')
        outcome = icd10cm_import.import_release(*self.archive(FY27, rows)[:2], expected_delta=(0, 0, 0))
        self.assertEqual(outcome.delta, {'against': FY26_OCT, 'added': 0, 'removed': 0, 'removed_deleted': 0,
                                         'removed_now_headers': 0, 'headers_now_valid': 0, 'revised': 0})
        self.assertEqual(outcome.written, len(rows))

    def test_a_code_made_a_header_with_a_new_title_is_removed_and_not_revised(self):
        """R-r1-import-0: K63.5 made a category with a reworded title and two valid codes under it - the codes addenda's
        2 added, 1 deleted and no revision (a title is revised only while its code stays valid). It was refused (1 title
        revised)."""
        self.install(FY26_OCT)
        rows = synthetic_rows(FY26_OCT)
        rows['K63.5'] = (False, 'Synthetic title of K63.5, now a category')
        rows.update({'K63.50': (True, 'Synthetic title of K63.50'), 'K63.51': (True, 'Synthetic title of K63.51')})
        outcome = icd10cm_import.import_release(*self.archive(FY27, dict(sorted(rows.items())))[:2],
                                                expected_delta=(2, 1, 0))
        self.assertEqual(outcome.delta, {'against': FY26_OCT, 'added': 2, 'removed': 1, 'removed_deleted': 0,
                                         'removed_now_headers': 1, 'headers_now_valid': 0, 'revised': 0})

    def test_a_header_made_valid_is_counted_in_the_delta(self):
        """R-r1-import-3, R3-3 step 7's "header to valid": X99's only child deleted and X99 itself made valid, so the
        count is not 0 (no other synthetic release, nor the real FY2027, makes a header valid), and added counts it.
        Refutation round 2, R-r2-repairs-3: X99 becomes valid with a reworded title, as a code made valid can, and it
        is still no revision - the codes addenda list it as an Add, never a Revise (a title is revised only while its
        code stays valid). With X99's title kept, counting revisions over every code valid now passed here."""
        self.install(FY26_OCT)
        rows = synthetic_rows(FY26_APR)
        del rows['X99.1']
        rows['X99'] = (True, 'Synthetic title of X99, reworded as it becomes valid')
        try:
            outcome = icd10cm_import.import_release(*self.archive(FY26_APR, rows)[:2], expected_delta=(2, 1, 0))
        except icd10cm_import.IcdImportError as error:
            self.fail(f'a correct release was refused: {error}')
        self.assertEqual(outcome.delta, {'against': FY26_OCT, 'added': 2, 'removed': 1, 'removed_deleted': 1,
                                         'removed_now_headers': 0, 'headers_now_valid': 1, 'revised': 0})
        self.assertIn('2 added, 1 removed (1 deleted, 0 now headers), 1 headers now valid, 0 titles revised',
                      outcome.sentence())

    def test_check_writes_nothing(self):
        before = self.written()
        path, pins, rows = self.archive(FY26_OCT)
        outcome = icd10cm_import.import_release(path, pins, no_earlier=True, check=True)
        self.assertEqual((outcome.checked, outcome.written, outcome.rows), (True, 0, len(rows)))
        self.assertEqual(self.written(), before)
        self.install(FY26_OCT)
        before = self.written()
        path, pins, _ = self.archive(FY26_APR)
        outcome = icd10cm_import.import_release(path, pins, check=True)  # no expectation: the delta read, unjudged
        self.assertEqual((outcome.delta['added'], outcome.written), (1, 0))
        self.refused(path, pins, 'not the expected', expected_delta=(2, 0, 0), check=True)
        self.assertEqual(self.written(), before)

    def test_one_transaction_under_the_importer_s_own_lock_rows_in_batches(self):
        """On both of the importer's paths (refutation round 2's check, its second MEDIUM): a first release
        (no_earlier) and a later one with its expected delta - every import after the first passes one (the command
        takes --expected-delta or --no-earlier-release; the phase gives FY2026-April and FY2027 theirs, and every annual
        update its own). Only the first was run, so a lock skipped whenever a delta was expected passed."""
        for version, before in ((FY26_OCT, ()), (FY26_APR, (FY26_OCT,))):
            with self.subTest(version=version, path=DELTAS[version]):
                self.ensure_installed(*before)
                self.one_transaction_under_the_lock(version)
        self.assertEqual(icd10cm_import.BATCH, 5000)
        others = {maintenance.LOCK_KEY, provision.PROVISION_LOCK}
        self.assertNotIn(icd10cm_import.LOCK_KEY, others)
        self.assertFalse(jobs.PROVIDER_LOCK_KEY <= icd10cm_import.LOCK_KEY < jobs.PROVIDER_LOCK_KEY + 1024)

    def one_transaction_under_the_lock(self, version):
        """One import of ``version`` (with DELTAS' arguments) takes the importer's own exclusive transaction lock once,
        inside its own transaction, before its first read, and keeps it through its last write."""
        path, pins, rows = self.archive(version)
        with mock.patch.object(icd10cm_import, 'BATCH', 10), CaptureQueriesContext(connection) as queries:
            icd10cm_import.import_release(path, pins, **DELTAS[version])
        statements = [query['sql'] for query in queries.captured_queries]
        # Refutation round 2's check, its first MEDIUM: one advisory-lock statement in all, and it is the importer's
        # EXCLUSIVE transaction lock, word for word. The lock was picked by the substring 'pg_advisory_xact_lock', which
        # 'pg_advisory_xact_lock_shared(' holds too: a shared lock, which a second import of the same release is
        # granted as well, so it reads the releases before this one commits (ImportLockTests' second importer). A
        # session lock, a try-lock or another key differs from this statement too.
        locks = [sql for sql in statements if 'advisory' in sql]
        self.assertEqual(locks, [f'SELECT pg_advisory_xact_lock({icd10cm_import.LOCK_KEY})'])
        # R-r1-import-1: the lock is taken inside the importer's own transaction (a savepoint here, inside the test's)
        # and before its first read of the releases - never outside the block, where autocommit releases a transaction
        # lock at once, nor after installed() and held_delta() have read (check, then lock).
        # Refutation round 2, R-r2-repairs-0: and it covers every read and write until the import commits. A
        # transaction lock is held until its transaction ends, or until a rollback to a savepoint opened before it;
        # under the command's autocommit (import_icd10cm opens no transaction) the importer's outermost block is that
        # transaction - here, the outermost savepoint still open at the lock (not the first in the capture, which
        # can be a block that ended before the lock). It is released only after the last write (the SecurityEvent),
        # no savepoint open at the lock is rolled back to before then, nothing ends the transaction in between, and
        # every statement on the import tables lies between the lock and that write: a block that ended at the lock,
        # or before the writes, would let a second import read the releases before this one commits (ImportLockTests
        # shows the same under real commits).
        lock = statements.index(locks[0])
        opened = savepoints_open(statements, lock)
        self.assertTrue(opened, "the lock is taken inside a savepoint of the importer's own")
        event = next(index for index, sql in enumerate(statements)
                     if sql.startswith(f'INSERT INTO "{models.SecurityEvent._meta.db_table}"'))
        ends = {f'RELEASE SAVEPOINT {opened[0]}', *(f'ROLLBACK TO SAVEPOINT {name}' for name in opened)}
        ended = next((index for index, sql in enumerate(statements) if index > lock and sql in ends), None)
        self.assertIsNotNone(ended, 'the savepoint the lock was taken in ends inside the import')
        tables = (models.DiagnosisRelease._meta.db_table, models.DiagnosisCode._meta.db_table)
        touched = [index for index, sql in enumerate(statements) if any(table in sql for table in tables)]
        self.assertLess(lock, touched[0])  # the lock before the first read of the releases
        self.assertLess(touched[-1], event)
        self.assertLess(event, ended)
        self.assertEqual([sql for sql in statements[lock:ended]
                          if re.match(r'(BEGIN|START|COMMIT|END|ROLLBACK)\b(?! TO SAVEPOINT)', sql)], [])
        inserts = [sql for sql in statements if sql.startswith(f'INSERT INTO "{models.DiagnosisCode._meta.db_table}"')]
        self.assertEqual(len(inserts), math.ceil(len(rows) / 10))

    def test_a_failure_at_the_last_write_leaves_nothing_and_the_rerun_writes_every_row(self):
        """R-r1-import-1: the release, its rows and its SecurityEvent are one unit. A failure at the last write (the
        event) leaves none of them, so the rerun is a first import and writes every row. Under a TestCase the
        importer's transaction is a savepoint whose rollback this sees; without that transaction the release and its
        rows would stay, every rerun refused (an installed release is never changed or deleted)."""
        path, pins, rows = self.archive(FY26_OCT)
        before = self.written()
        with mock.patch.object(security_events, 'record', side_effect=RuntimeError('synthetic: the event write failed')):
            with self.assertRaisesRegex(RuntimeError, 'the event write failed'):
                icd10cm_import.import_release(path, pins, no_earlier=True)
        self.assertEqual(self.written(), before)
        outcome = icd10cm_import.import_release(path, pins, no_earlier=True)
        self.assertEqual((outcome.written, outcome.already_loaded), (len(rows), False))
        self.assertEqual(self.written(), {**before, 'releases': 1, 'codes': len(rows), 'events': 1})


class ImportLockTests(SyntheticReleases, TransactionTestCase):
    """Refutation round 2, R-r2-repairs-0, and its check's two MEDIUMs, under real commits: manage.py import_icd10cm
    opens no transaction, so the importer runs in autocommit and its outermost block is a real transaction (R3-3 step
    6: one transaction under a PostgreSQL advisory lock). Each test runs both of the importer's paths (PATHS): a first
    release (no_earlier), and a later one with its expected delta, as every import after the first runs - the check's
    second MEDIUM: only the first was run here, so a lock skipped whenever a delta was expected passed.

    - A second import of the same release, started while the first is held at its last write (the SecurityEvent),
      waits at the importer's lock until the first commits, then finds the release installed, verifies it and writes
      nothing (already_loaded) - rather than reading the releases before the first lands and stopping on the unique
      version with an IntegrityError, no IcdImportError and no answer line. The check's first MEDIUM: this was asked
      of another connection's EXCLUSIVE try-lock alone, which a SHARED lock refuses too, though a second importer -
      asking in the same mode as the first - is granted it; so the second importer is run here, as it runs.
    - Another connection - a thread's own - asks for the lock in SHARED mode while the import reads (installed,
      held_delta), writes (write_release) and records (the SecurityEvent): refused at each, as only an exclusive holder
      refuses it, so the lock is held exclusively from the first read through the last write; granted before the import
      and after it, so the probe answers both ways."""

    PATHS = ((FY26_OCT, ()), (FY26_APR, (FY26_OCT,)))  # (the release imported, the releases installed before it)

    def shared_lock_granted_elsewhere(self) -> bool:
        """Whether another connection is granted the importer's advisory lock in SHARED mode now (given back at once
        when it is): it is refused only while somebody holds the lock exclusively."""
        answer = {}

        def ask():
            try:
                with connection.cursor() as cursor:
                    cursor.execute('SELECT pg_try_advisory_lock_shared(%s)', [icd10cm_import.LOCK_KEY])
                    answer['granted'] = cursor.fetchone()[0]
                    if answer['granted']:
                        cursor.execute('SELECT pg_advisory_unlock_shared(%s)', [icd10cm_import.LOCK_KEY])
            finally:
                connection.close()
        probe = threading.Thread(target=ask)
        probe.start()
        probe.join(timeout=30)
        self.assertIn('granted', answer, 'the other connection answered')
        return answer['granted']

    def test_the_lock_is_held_from_the_first_read_through_the_last_write_until_the_import_commits(self):
        for version, before in self.PATHS:
            with self.subTest(version=version, path=DELTAS[version]):
                self.ensure_installed(*before)
                path, pins, rows = self.archive(version)
                seen = []

                def watched(name, real):
                    def call(*args, **kwargs):
                        seen.append((name, self.shared_lock_granted_elsewhere()))
                        return real(*args, **kwargs)
                    return call
                self.assertTrue(self.shared_lock_granted_elsewhere())  # before the import
                with mock.patch.multiple(icd10cm_import, installed=watched('installed', icd10cm_import.installed),
                                         held_delta=watched('held_delta', icd10cm_import.held_delta),
                                         write_release=watched('write_release', icd10cm_import.write_release)), \
                        mock.patch.object(security_events, 'record', watched('event', security_events.record)):
                    outcome = icd10cm_import.import_release(path, pins, **DELTAS[version])
                self.assertEqual(seen, [('installed', False), ('held_delta', False), ('write_release', False),
                                        ('event', False)])
                self.assertEqual((outcome.written, outcome.already_loaded, self.written()['releases'],
                                  self.written()['events']), (len(rows), False, len(before) + 1, len(before) + 1))
                self.assertTrue(self.shared_lock_granted_elsewhere())  # given back at the import's commit

    def test_a_second_import_of_the_same_release_waits_at_the_lock_then_finds_it_installed_and_writes_nothing(self):
        for version, before in self.PATHS:
            with self.subTest(version=version, path=DELTAS[version]):
                self.ensure_installed(*before)
                path, pins, rows = self.archive(version)
                first, second, waited = self.two_imports_at_once(path, pins, DELTAS[version])
                self.assertIsInstance(first, icd10cm_import.Outcome, f'the first import answered: {first!r}')
                self.assertEqual(waited, 'advisory', "the second import waits at the importer's lock while the "
                                                     'first holds it')
                self.assertIsInstance(second, icd10cm_import.Outcome, f'the second import answered: {second!r}')
                self.assertEqual((first.written, first.already_loaded, second.written, second.already_loaded),
                                 (len(rows), False, 0, True))
                self.assertEqual((self.written()['releases'], self.written()['events']),
                                 (len(before) + 1, len(before) + 1))  # one event for the release: the first import's

    def two_imports_at_once(self, path, pins, kwargs) -> tuple:
        """(the first import's answer, the second's, the kind of lock the second was seen waiting for) for two imports
        of one release, each in a thread - and so a connection - of its own. The first runs to its last write (the
        SecurityEvent) and is held there; the second starts then; once the second waits for a lock (waiting_for), has
        ended, or 30 s have passed, the first goes on and commits. An answer is the import's Outcome, or what it
        raised."""
        held, go, named = threading.Event(), threading.Event(), threading.Event()
        answers, threads, waited = {}, {}, None
        real = security_events.record

        def record(*args, **options):  # the first import alone is held at its last write
            if threading.current_thread() is threads.get('first'):
                held.set()
                go.wait(30)
            return real(*args, **options)

        def run(name):
            try:
                with connection.cursor() as cursor:
                    cursor.execute('SELECT pg_backend_pid()')
                    answers[f'{name} pid'] = cursor.fetchone()[0]
                if name == 'second':
                    named.set()
                answers[name] = icd10cm_import.import_release(path, pins, **kwargs)
            except Exception as error:  # noqa: BLE001 - the answer, which the test asserts
                answers[name] = error
            finally:
                connection.close()
        with mock.patch.object(security_events, 'record', record):
            try:
                threads['first'] = threading.Thread(target=run, args=('first',))
                threads['first'].start()
                if held.wait(30):
                    threads['second'] = threading.Thread(target=run, args=('second',))
                    threads['second'].start()
                    if named.wait(30):
                        waited = self.waiting_for(answers['second pid'], threads['second'])
            finally:
                go.set()
                for thread in threads.values():
                    thread.join(60)
        self.assertTrue(held.is_set(), 'the first import reached its last write')
        self.assertFalse([name for name, thread in threads.items() if thread.is_alive()], 'both imports ended')
        return answers.get('first'), answers.get('second'), waited

    def waiting_for(self, pid, thread):
        """The kind of lock the backend ``pid`` is seen waiting for - pg_locks' locktype of its ungranted lock:
        'advisory' for the importer's lock, 'transactionid' for another transaction's row (an insert that the unique
        version makes wait) - or None when ``thread`` ends first or 30 s pass."""
        deadline = time.monotonic() + 30
        while thread.is_alive() and time.monotonic() < deadline:
            with connection.cursor() as cursor:
                cursor.execute('SELECT locktype FROM pg_locks WHERE pid = %s AND NOT granted', [pid])
                found = cursor.fetchone()
            if found is not None:
                return found[0]
            time.sleep(0.005)
        return None


# --- R3-3, R3-4: the command ----------------------------------------------------------------------------------------------

class CommandTests(SyntheticReleases, TestCase):
    def run_command(self, *argv) -> list:
        out = io.StringIO()
        call_command('import_icd10cm', *argv, stdout=out)
        return out.getvalue().splitlines()

    def answer(self, lines, marker):
        return json.loads(next(line for line in reversed(lines) if line.startswith(marker))[len(marker):])

    def test_an_import_says_what_it_wrote_and_answers_the_installer(self):
        path, pins, rows = self.archive(FY26_OCT)
        lines = self.run_command(*command_argv(path, pins), '--no-earlier-release')
        self.assertTrue(lines[0].startswith(f'{FY26_OCT}: {len(rows)} rows ({pins.valid_count} valid, '
                                            f'{pins.header_count} headers)'), lines[0])
        self.assertIn('no release before it is installed, so it has no delta', lines[0])
        answer = self.answer(lines, import_icd10cm.ANSWER)
        self.assertEqual(answer, {'release': FY26_OCT, 'rows': len(rows), 'valid': pins.valid_count,
                                  'headers': pins.header_count, 'written': len(rows), 'already_loaded': False,
                                  'checked': False, 'archive_sha256': pins.archive_sha256,
                                  'codes_sha256': pins.codes_sha256, 'order_sha256': pins.order_sha256, 'delta': None})
        again = self.answer(self.run_command(*command_argv(path, pins), '--no-earlier-release'), import_icd10cm.ANSWER)
        self.assertEqual((again['written'], again['already_loaded']), (0, True))
        path, pins, _ = self.archive(FY26_APR)
        lines = self.run_command(*command_argv(path, pins), '--expected-delta', '1,0,0')
        self.assertIn(f'against {FY26_OCT}: 1 added, 0 removed (0 deleted, 0 now headers), 0 headers now valid, 0 titles '
                      'revised', lines[0])

    def test_check_writes_nothing_and_a_refusal_is_a_command_error_with_nothing_written(self):
        path, pins, rows = self.archive(FY26_OCT)
        before = self.written()
        answer = self.answer(self.run_command(*command_argv(path, pins), '--check'), import_icd10cm.ANSWER)
        self.assertEqual((answer['checked'], answer['written']), (True, 0))
        self.assertEqual(self.written(), before)
        argv = command_argv(path, pins)
        argv[argv.index('--archive-sha256') + 1] = '0' * 64
        with self.assertRaisesRegex(CommandError, 'sha256 differs'):
            self.run_command(*argv, '--no-earlier-release')
        self.assertEqual(self.written(), before)

    def test_an_import_needs_every_pin_and_its_delta_expectation(self):
        path, pins, _ = self.archive(FY26_OCT)
        argv = command_argv(path, pins)
        index = argv.index('--header-count')
        with self.assertRaisesRegex(CommandError, '--header-count'):
            self.run_command(*(argv[:index] + argv[index + 2:]), '--no-earlier-release')
        with self.assertRaisesRegex(CommandError, 'names the delta it expects'):
            self.run_command(*argv)
        with self.assertRaises(CommandError):
            self.run_command(*argv, '--expected-delta', '1,0')
        with self.assertRaisesRegex(CommandError, 'read by --read-back alone'):
            self.run_command(*argv, '--no-earlier-release', '--date', '2026-10-01')
        self.assertEqual(self.written()['releases'], 0)

    def test_the_read_back_writes_nothing_and_names_the_release_each_date_selects(self):
        self.install_all()
        before = self.written()
        with self.assertNumQueries(5):
            lines = self.run_command('--read-back')
        self.assertEqual(lines[:5], ['2025-09-30 none', '2025-10-01 FY2026-October', '2026-04-01 FY2026-April',
                                     '2026-10-01 FY2027', '2027-10-01 none'])
        self.assertEqual(self.answer(lines, import_icd10cm.READ_BACK),
                         {'2025-09-30': None, '2025-10-01': FY26_OCT, '2026-04-01': FY26_APR, '2026-10-01': FY27,
                          '2027-10-01': None})
        self.assertEqual(self.written(), before)
        lines = self.run_command('--read-back', '--date', '2026-05-01', '--date', '2026-03-31')
        self.assertEqual(lines[:2], ['2026-05-01 FY2026-April', '2026-03-31 FY2026-October'])
        with self.assertRaisesRegex(CommandError, '--date alone'):
            self.run_command('--read-back', '--check')
        with self.assertRaisesRegex(CommandError, '--date alone'):
            self.run_command('--read-back', '--release', FY27)

    def test_the_read_back_dates_are_d_x_49_s(self):
        self.assertEqual(import_icd10cm.READ_BACK_DATES, ('2025-09-30', '2025-10-01', '2026-04-01', '2026-10-01',
                                                          '2027-10-01'))


# --- D-X-46: the ICD gate, and the pinned module's shape ------------------------------------------------------------------

ICD_SHAPE = re.compile(r'[A-Z][A-Z0-9]{2}(?:\.?[A-Z0-9]{1,4})?')


def icd_code_literal(node) -> bool:
    """A literal that reads as an ICD-10-CM code: the diagnosis shape with at least one digit (so 'GET' is none)."""
    return (isinstance(node, ast.Constant) and isinstance(node.value, str) and ICD_SHAPE.fullmatch(node.value) is not None
            and any(character.isdigit() for character in node.value))


def icd_tables(source) -> list:
    """The lines of every tuple, list or set in ``source`` that holds an ICD-10-CM code literal."""
    return [node.lineno for node in ast.walk(ast.parse(source))
            if isinstance(node, (ast.Tuple, ast.List, ast.Set)) and any(icd_code_literal(item) for item in node.elts)]


class IcdGateTests(SimpleTestCase):
    def test_no_product_module_holds_a_table_of_icd10cm_codes(self):
        """D-X-46, the companion of tests/test_no_rule_engine.py's CPT gate (R-10's mutant, a tuple of ICD-10-CM codes
        in a studio module, fails here)."""
        found = [f'{path.relative_to(STUDIO)}:{line}' for path in sorted(STUDIO.rglob('*.py'))
                 if 'migrations' not in path.parts for line in icd_tables(path.read_text(encoding='utf-8'))]
        self.assertEqual(found, [])

    def test_the_gate_reads_a_code_table_and_leaves_words_alone(self):
        self.assertEqual(icd_tables("CODES = ('K21.0', 'Z12.11')\n"), [1])
        self.assertEqual(icd_tables("SCREENING = ['Z1211']\nCATEGORY = {'K63'}\nHCPCS = ('G0105',)\n"), [1, 2, 3])
        self.assertEqual(icd_tables("METHODS = ('GET', 'POST', 'HEAD')\nWORDS = ['valid', 'utf-8', 'SHA', 'CRLF']\n"
                                    "CPT = ('45385',)\nTEXT = 'K21.0'\n"), [])

    def test_the_pinned_module_reads_nothing_at_import_and_holds_no_importer(self):
        """D-X-46: studio/reference/icd10cm.py holds release_for, check_codes (and the facts of a failed lookup), the
        re-check on read, the checker's rendering and, by the lead's D-X-123, the release in force's added codes
        (release_added), and nothing runs at its import but compiling a pattern and making
        a named tuple; the importer, its archive reading and its parsing live in the unpinned module."""
        tree = ast.parse((STUDIO / 'reference' / 'icd10cm.py').read_text(encoding='utf-8'))
        modules = ({alias.name for node in tree.body if isinstance(node, ast.Import) for alias in node.names}
                   | {node.module for node in tree.body if isinstance(node, ast.ImportFrom)})
        self.assertFalse(modules & {'zipfile', 'os', 'hashlib', 'studio.reference.icd10cm_import', 'studio.reference'},
                         modules)
        for node in tree.body:
            with self.subTest(line=node.lineno):
                self.assertIsInstance(node, (ast.Import, ast.ImportFrom, ast.Assign, ast.FunctionDef, ast.Expr))
                if isinstance(node, ast.Expr):
                    self.assertIsInstance(node.value, ast.Constant)  # the docstring
                calls = [ast.unparse(call.func) for call in ast.walk(node) if isinstance(call, ast.Call)]
                if not isinstance(node, ast.FunctionDef):
                    self.assertLessEqual(set(calls), {'re.compile', 'namedtuple'})
        public = sorted(node.name for node in tree.body if isinstance(node, ast.FunctionDef) and not node.name.startswith('_'))
        self.assertEqual(public, ['check_codes', 'checker_facts', 'not_checked', 'recheck', 'release_added',
                                  'release_for'])  # release_added: the lead's D-X-123
        self.assertTrue(hasattr(icd10cm_import, 'import_release') and not hasattr(icd10cm, 'import_release'))


# --- R3-4, D-X-50: the staleness warning ------------------------------------------------------------------------------------

THREE = ((FY26_OCT, 2026, date(2025, 10, 1)), (FY26_APR, 2026, date(2026, 4, 1)), (FY27, 2027, date(2026, 10, 1)))
STALE_COUNTS = ('icd10cm_releases', 'icd10cm_days_left', 'icd10cm_stale')


def installed_windows(*releases):
    """DiagnosisRelease rows for (version, fiscal year, effective start): their windows alone, which is all the warning
    reads."""
    for version, fiscal_year, start in releases:
        release_row(version=version, fiscal_year=fiscal_year, effective_start=start,
                    fiscal_year_end=date(fiscal_year, 9, 30)).save()


def noon(day) -> datetime:
    return datetime(day.year, day.month, day.day, 12, tzinfo=dt_timezone.utc)


class StalenessTests(TestCase):
    def test_the_count_is_1_from_sixty_days_before_the_newest_release_ends_with_no_successor(self):
        """R3-4's acceptance (2027-08-01, the clock passed: 1, and not with FY2028 installed); R-12's mutant, the warning
        at 59 days, fails the 2027-08-01 row."""
        self.assertEqual(maintenance.icd10cm_staleness(noon(date(2027, 8, 1))),
                         {'icd10cm_releases': 0, 'icd10cm_days_left': None, 'icd10cm_stale': 0})
        installed_windows(*THREE)
        for day, days_left, stale in ((date(2027, 8, 1), 60, 1), (date(2027, 7, 31), 61, 0), (date(2026, 12, 1), 303, 0),
                                      (date(2027, 9, 30), 0, 1), (date(2027, 10, 5), -5, 1)):
            with self.subTest(day=day.isoformat()):
                self.assertEqual(maintenance.icd10cm_staleness(noon(day)),
                                 {'icd10cm_releases': 3, 'icd10cm_days_left': days_left, 'icd10cm_stale': stale})
        installed_windows(('FY2028', 2028, date(2027, 10, 1)))  # its successor installed: no warning
        with self.assertNumQueries(1):
            self.assertEqual(maintenance.icd10cm_staleness(noon(date(2027, 8, 1))),
                             {'icd10cm_releases': 4, 'icd10cm_days_left': 426, 'icd10cm_stale': 0})
        self.assertEqual(maintenance.ICD10CM_STALE_DAYS, 60)


class StalenessRecordTests(OriginalsCase, TestCase):
    def run_daily(self, now):
        with tempfile.TemporaryDirectory() as scratch, mock.patch('tempfile.gettempdir', return_value=scratch):
            counts = maintenance.run_daily(now)
        return counts, models.SecurityEvent.objects.get(event=maintenance.DAILY_EVENT)

    def test_the_daily_record_holds_the_lists_counts(self):
        installed_windows(*THREE)
        counts, event = self.run_daily(noon(date(2027, 8, 1)))
        expected = {'icd10cm_releases': 3, 'icd10cm_days_left': 60, 'icd10cm_stale': 1}
        self.assertEqual({key: event.data[key] for key in STALE_COUNTS}, expected)
        self.assertEqual({key: counts[key] for key in STALE_COUNTS}, expected)
        self.assertEqual(event.data['failed'], [])

    def test_a_failed_read_of_the_lists_is_named_and_the_other_steps_still_run(self):
        with mock.patch.object(maintenance, 'icd10cm_staleness', side_effect=DatabaseError('synthetic')), \
                self.assertLogs('studio.maintenance', 'ERROR') as logged:
            _, event = self.run_daily(noon(date(2027, 8, 1)))
        self.assertIn('the daily maintenance step icd10cm_lists failed (DatabaseError)',
                      [record.getMessage() for record in logged.records])
        self.assertEqual(event.data['failed'], [maintenance.ICD10CM_STEP])
        self.assertFalse(set(event.data) & set(STALE_COUNTS))
        self.assertIn('login_attempts_pruned', event.data)


@override_settings(STORAGES=PLAIN_STATIC)  # the console names its fonts by the static tag (R2-26)
class OpsIndexTests(TestCase):
    """D-X-50: the operator console's front page shows the count from the last maintenance.daily record."""

    def setUp(self):
        self.console = ops.admin_client(f.user('icd-lists-operator'))

    def page(self) -> str:
        response = self.console.get('/ops/')
        self.assertEqual(response.status_code, 200)
        return ' '.join(response.content.decode('utf-8').split())

    def daily(self, **data):
        return security_events.record(maintenance.DAILY_EVENT, failed=data.pop('failed', []), **data)

    def test_no_daily_record_yet(self):
        page = self.page()
        self.assertIn('<section class="card" aria-labelledby="icd10cm-title">', page)
        self.assertIn('ICD-10-CM lists: no daily maintenance has run yet, so their state is not known.', page)

    def test_a_record_from_before_release_3_counts_nothing_of_the_lists(self):
        self.daily(session_links_pruned=0)
        self.assertIn('ICD-10-CM lists: not read by a daily maintenance yet.', self.page())

    def test_none_installed_is_said_and_warned(self):
        self.daily(icd10cm_releases=0, icd10cm_days_left=None, icd10cm_stale=0)
        page = self.page()
        self.assertIn('<section class="card hold" aria-labelledby="icd10cm-title">', page)
        self.assertIn('ICD-10-CM lists: none installed.', page)

    def test_a_stale_count_is_warned_with_its_days(self):
        self.daily(icd10cm_releases=3, icd10cm_days_left=60, icd10cm_stale=1)
        page = self.page()
        self.assertIn('<section class="card hold" aria-labelledby="icd10cm-title">', page)
        self.assertIn('ICD-10-CM lists: 3 releases installed; the newest ends in 60 days and no successor is installed '
                      '(staleness count: 1). Install the next release before 1 October (ops/INSTALL.md, The ICD-10-CM '
                      'lists).', page)

    def test_a_list_in_date_is_said_plainly_and_an_ended_one_warned(self):
        self.daily(icd10cm_releases=4, icd10cm_days_left=426, icd10cm_stale=0)
        page = self.page()
        self.assertIn('<section class="card" aria-labelledby="icd10cm-title">', page)
        self.assertIn('ICD-10-CM lists: 4 releases installed; the newest ends in 426 days (staleness count: 0).', page)

    def test_an_ended_release_is_warned(self):
        """Refutation round 1, R-r1-read-3: once the newest release has ended, its 1 October has passed (every fiscal
        year ends on 30 September), so the held card says to install the next release now - never "before 1 October",
        which reads as next year's while every new date of service has no facts."""
        self.daily(icd10cm_releases=1, icd10cm_days_left=-5, icd10cm_stale=1)
        page = self.page()
        self.assertIn('<section class="card hold" aria-labelledby="icd10cm-title">', page)
        self.assertIn('ICD-10-CM lists: 1 release installed; the newest ended 5 days ago and no successor is installed '
                      '(staleness count: 1). Install the next release now (ops/INSTALL.md, The ICD-10-CM lists).', page)
        self.assertNotIn('before 1 October', page)

    def test_the_last_day_and_one_day_either_side_are_said_in_words(self):
        """R-r1-read-3's sentence on 30 September and the days beside it: never "ends in 0 days" or "1 days"."""
        for days, when, by in ((0, 'ends today', 'before 1 October'), (1, 'ends in 1 day', 'before 1 October'),
                               (-1, 'ended 1 day ago', 'now')):
            with self.subTest(days=days):
                self.daily(icd10cm_releases=3, icd10cm_days_left=days, icd10cm_stale=1)
                self.assertIn(f'ICD-10-CM lists: 3 releases installed; the newest {when} and no successor is installed '
                              f'(staleness count: 1). Install the next release {by} (ops/INSTALL.md, The ICD-10-CM '
                              'lists).', self.page())

    def test_a_read_the_daily_run_could_not_make_is_warned(self):
        self.daily(failed=[maintenance.ICD10CM_STEP])
        page = self.page()
        self.assertIn('<section class="card hold" aria-labelledby="icd10cm-title">', page)
        self.assertIn('ICD-10-CM lists: the last daily maintenance could not read them.', page)

    def test_the_last_record_is_read_and_the_lists_never_are(self):
        older = self.daily(icd10cm_releases=3, icd10cm_days_left=400, icd10cm_stale=0)
        self.daily(icd10cm_releases=3, icd10cm_days_left=60, icd10cm_stale=1)
        with connection.cursor() as cursor:  # the older one a day older, so the order reads no tie
            cursor.execute(f'UPDATE {models.SecurityEvent._meta.db_table} SET created_at = created_at - interval '
                           "'1 day' WHERE id = %s", [older.pk])
        with CaptureQueriesContext(connection) as queries:
            page = self.page()
        self.assertIn('(staleness count: 1)', page)
        self.assertNotIn('(staleness count: 0)', page)
        self.assertFalse([query['sql'] for query in queries.captured_queries if 'studio_diagnosis' in query['sql']])
