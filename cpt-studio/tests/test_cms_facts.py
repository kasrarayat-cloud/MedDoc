"""Release 3.2 (D499, D503): the CMS reference facts for the second check.

The importers of the two new kinds on synthetic files in CMS's layouts - the Alpha-Numeric HCPCS file's modifier records
(record layout HCPC2026_recordlayout.txt) and a quarter's NCCI practitioner PTP edit files, several parts read as one
source, each CMS's file of the declared version (refutation round 2's F-r2-1-1; the layout from CMS's public FAQ and
changes file: CMS serves the files themselves only through the AMA's click-through agreement, D503's record) -;
studio.reference.cms_facts' lookup and block - each key exactly as written, the date picking the MUE table and the
modifiers by their window and the PTP edits from the newest version (its rows' own dates applied, refutation round 1's
F-r1-1-0), a deleted edit and a terminated modifier not told, a modifier never given another row's facts and told by its
long descriptor, CMS's definition, never its short one (refutation round 2's F-r2-0-1 and F-r2-1-0), no CPT modifier's
definition, no MUE of 0 (F-r2-0-0), nothing in our words, a size bound, Medicare's tables only on a Medicare claim
(F-r1-0-0, F-r1-0-2) -; the round's sources kept in its context when it is made; and the coding path through the shipped
job path with the fake coder: the block in the checker's facts slot only with CMS_FACTS 'checker' and only in a round
coded with ICD-10 on, after the ICD-10-CM facts, the reader's request and release 2's requests and context unchanged, a
Resume's checker request byte for byte the one first built, a database error leaving the block out, a kept entry of
another shape failing the round before its checker is sent, and nothing but the checker reading the facts. REPAIR-2 of
release 4.1 (round 2's BLK-R2-1, to its class): a Resume that reuses the paid checker sends nothing and builds no block,
so a kept source not as kept fails only a pass that sends its checker.

The anesthesia build's S4 (rulings R3 (c) and (d); the build plan's section 8): the importer of CMS's anesthesia base
units, on its two members built here in memory in the layout of CMS's 2022 file (no spreadsheet is committed) - the
two columns read from both and the rows they state compared, each code's base units as written, and the whole file
refused on any deviation, never a row skipped; its window, CMS's own, never widened by an import
(AnesthesiaBaseUnitsImportTests). cms_facts' fourth kind: kept only for an anesthesia round of a Medicare claim, its
block pinned - each code on the lines once, with its lines, under the file's own column words, as the checker's
anesthesia text says the facts may give them -, a row the reader cannot read giving no fact and never a guessed one, a
round that is not one keeping it failing closed, and every other round's entry and block as before
(AnesthesiaBaseUnitsFactsTests); and through the shipped job path, the anesthesia round's checker told them and its
reader never, its codes and units as without them, while the five other categories' rounds and an anesthesia round of
any other claim are sent byte for byte what they are with no base units installed
(TheAnesthesiaCheckerIsToldTheBaseUnitsTests).

The anesthesia build's S5 (the lead's D1119): a base unit of 0 - 01999's in CMS's file, the unlisted code's, which has
no national base unit - is told on no claim, as an MUE of 0 is not, once its row reads as the importer writes it; every
other base-units line is as S4 pinned it (AnesthesiaBaseUnitsFactsTests: S4's test that a 0 is told amended on purpose).

2027's first quarter installed beside 2026's last (TheFirstQuarterOf2027Tests): each date of service keeps its own
quarter's MUE table and modifiers, and a date after the newest window keeps no source, is told nothing and logs no
warning.

Every value here is synthetic and illustrative - a code, a modifier, an edit, an MUE or a descriptor here is a test
value, never CMS's word on a real code. Nothing is sent; nothing reaches the network.
"""
import ast
import hashlib
import io
import json
import re
import string
import tempfile
from datetime import date
from pathlib import Path
from unittest import mock
from xml.sax.saxutils import escape as xml_escape

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.management import CommandError, call_command
from django.db import DatabaseError, connection
from django.test import SimpleTestCase, TestCase, override_settings
from django.test.utils import CaptureQueriesContext

from studio import features, jobs, models
from studio.fable import client as fable_client
from studio.fable import prompts
from studio.fable import result as fable_result
from studio.models import ReferenceCodeFact, ReferenceSource
from studio.reference import cms_facts, hcpcs_codes, importers
from studio.reference.importers import ANESTHESIA_BASE_UNITS, HCPCS_MODIFIERS, PTP, ReferenceImportError
from studio.reference.store import MUE
from tests.support import coding as f
from tests.support import rounds as r
from tests.test_reference import ArchiveMixin, MUE_MEMBER, MUE_URL, RETRIEVED, edited, fixture, zip_bytes

ROOT = Path(settings.BASE_DIR)
STUDIO = ROOT / 'studio'
Q3 = {'effective_start': date(2026, 7, 1), 'effective_end': date(2026, 9, 30)}
Q4 = {'effective_start': date(2026, 10, 1), 'effective_end': date(2026, 12, 31)}
Q1_2027 = {'effective_start': date(2027, 1, 1), 'effective_end': date(2027, 3, 31)}
DAY = date(2026, 10, 5)  # a date of service inside Q4
HCPCS_URL = 'https://www.cms.gov/files/zip/october-2026-alpha-numeric-hcpcs-file.zip'
PTP_URL = ('https://www.cms.gov/medicare/coding-billing/national-correct-coding-initiative-ncci-edits/'
           'medicare-ncci-procedure-procedure-ptp-edits')

# --- the Alpha-Numeric HCPCS file's layout -----------------------------------------------------------------------------
HCPCS_MEMBER_OCT = 'HCPC2026_OCT_ANWEB_09232026.txt'


def hcpcs_line(modifier, record_id, text, *, short='SYNTHETIC SHORT DESCRIPTOR', sequence='00100', added='20150101',
               terminated='', trimmed=False):
    """One modifier record in the file's layout: positions 1-3 blank, 4-5 the modifier, 6-10 the sequence, 11 the record
    id, 12-91 the long descriptor's text (the one text kept); a first line (7) also 92-119 its short descriptor
    (``short``: never kept - refutation round 2, F-r2-0-1 and F-r2-1-0 -, so every one here says SHORT), 269-276 its
    added date, 277-284 the action's date, 285-292 its termination date and 293 the action code. ``trimmed``: its
    trailing blanks cut, as the July and October 2026 files write every record."""
    assert len(text) <= 80 and len(short) <= 28, 'a field longer than the layout gives it'
    line = ('   ' + modifier + sequence + record_id + text.ljust(80)).ljust(320)
    if record_id == '7':
        line = line[:91] + short.ljust(28) + line[119:]
        line = line[:268] + added.ljust(8) + added.ljust(8) + terminated.ljust(8) + 'N' + line[293:]
    return line.rstrip() if trimmed else line


def code_record(code, text, record_id='3'):
    """A HCPCS code's record (its code in positions 1-5): never read."""
    return (code + '00100' + record_id + text.ljust(80)).ljust(320)


def hcpcs_bytes(lines) -> bytes:
    return ('\r\n'.join(lines) + '\r\n').encode('ascii')


HCPCS_LINES = [
    code_record('A9999', 'SYNTHETIC HCPCS CODE RECORD - NEVER READ'),
    code_record('A9999', 'ITS NEXT LINE - NEVER READ', record_id='4'),
    hcpcs_line('LT', '7', 'SYNTHETIC left side descriptor', short='SHORT left side'),
    hcpcs_line('TC', '7', 'SYNTHETIC technical component descriptor, a first line of text that runs on to',
               short='SHORT technical component'),
    hcpcs_line('TC', '8', 'a second line', sequence='00200'),
    hcpcs_line('XS', '7', 'SYNTHETIC separate structure descriptor', short='SHORT separate structure'),
    hcpcs_line('GZ', '7', 'SYNTHETIC terminated modifier descriptor', short='SHORT terminated', added='20100101',
               terminated='20241231'),
    hcpcs_line('AC', '7', 'SYNTHETIC modifier added in the quarter', short='SHORT added in the quarter',
               added='20261115'),
    ' ' * 296,  # the blank record the real files end with
]


def hcpcs_members(lines=None, member=HCPCS_MEMBER_OCT) -> dict:
    # decoys as in the real archive: the layout, the workbook and the notes are never read
    return {member: hcpcs_bytes(lines if lines is not None else HCPCS_LINES),
            'HCPC2026_recordlayout.txt': b'synthetic layout', member.replace('.txt', '.xlsx'): b'PK synthetic',
            'proc_notes_OCT2026.txt': b'synthetic notes'}


# --- the PTP edit files' layout ------------------------------------------------------------------------------------
LEGEND_HEADER = '"Modifier\r\n0=not allowed\r\n1=allowed\r\n9=not applicable"'
PTP_HEAD = ('"SYNTHETIC TEST FIXTURE in the layout of the CMS NCCI practitioner PTP edit file; values are illustrative.'
            '\r\n\r\nCPT is a registered trademark of the American Medical Association."\t\t\t\t\t\t\r\n'
            'Column 1\tColumn 2\t"*=in existence\r\nprior to 1996"\tEffective Date\t"Deletion Date\r\n*=no data"\t'
            f'{LEGEND_HEADER}\tPTP Edit Rationale\r\n')


def edit(first, second, effective, deletion='*', indicator='1'):
    return (first, second, '', effective, deletion, indicator, 'SYNTHETIC rationale, never read')


def ptp_bytes(rows, head=PTP_HEAD) -> bytes:
    return (head + ''.join('\t'.join(row) + '\r\n' for row in rows)).encode('iso-8859-1')


# Q4 (v323r0): synthetic edits among the fixture's codes
PTP_Q4 = {
    'ccipra-v323r0-f1.txt': [
        edit('45385', '45380', '20240101'),
        edit('45385', '45378', '20240101'),
        edit('43239', '43235', '19960101', '20200101'),  # deleted before the window: not kept
        # a pair's two rows: indicator 0 until 2026-11-15, then 1 (deleted and added again mid-quarter)
        edit('45380', '45378', '20240101', '20261115', '0'),
        edit('45380', '45378', '20261115', '*', '1'),
        edit('99213', '45378', '20270101'),  # effective after the window: not kept
    ],
    'ccipra-v323r0-f2.txt': [
        edit('45378', '99213', '20240101', '*', '0'),  # read whichever code the coder listed first
        edit('45385', '99213', '20240101', '20240101', '9'),  # deleted when it began: not kept
        edit('74328', '43239', '20240101'),
    ],
}
# Q3 (v322r0): the same pair with another indicator - superseded by v323r0, whose rows answer Q3's dates too
PTP_Q3 = {'ccipra-v322r0-f1.txt': [edit('45385', '45380', '20240101', '*', '0')]}
# Refutation round 1, F-r1-1-0: a later version corrects the versions before it, by its rows' own dates - CMS's FAQ: the
# PTP files "include the edits' effective dates and deletion dates, and therefore, include historical information"
PTP_Q3_HISTORY = {'ccipra-v322r0-f1.txt': [
    edit('45385', '45380', '20260701', '*', '0'),  # in effect from 2026-07-01, as v322r0 states it
    edit('36836', '36901', '20230101', '*', '1'),  # indicator 1, as v322r0 states it
]}
PTP_Q4_HISTORY = {'ccipra-v323r0-f1.txt': [
    edit('45385', '45380', '20260701', '20260701', '9'),  # deleted on the day it began: never in effect (CMS's FAQ)
    edit('36836', '36901', '20230101', '*', '0'),  # its indicator now 0, from the day it began
    edit('45378', '99213', '20240101', '20260301', '0'),  # deleted 2026-03-01: in effect on the year's first dates
    edit('43239', '43235', '19960101', '20200101'),  # deleted in 2020: history, in effect on no 2026 date
]}


def ptp_archives(parts) -> dict:
    """{zip file name: its bytes}, one zip per part, as CMS publishes them."""
    return {f'medicare-ncci-ptp-edits-{member.replace(".txt", ".zip")}': zip_bytes({member: ptp_bytes(rows)})
            for member, rows in parts.items()}


def mue_q3() -> dict:
    """The Q4 MUE fixture as a Q3 table: its member named for 07-01-2026, and 45380's value 2 there."""
    text = edited(MUE_MEMBER, '45380,1,2 Date of Service Edit: Policy', '45380,2,2 Date of Service Edit: Policy')
    member = MUE_MEMBER.replace('10-01-2026', '07-01-2026')
    return {member: text, member.replace('.csv', '.xlsx'): b'PK synthetic workbook'}


class SourcesMixin(ArchiveMixin):
    """Imports the synthetic sources through the shipped importers."""

    def load_hcpcs(self, members=None, *, name='hcpcs.zip', release='October-2026', window=Q4, **overrides):
        path, sha = self.archive(members or hcpcs_members(), name)
        kwargs = {'expected_sha256': sha, 'release': release, 'url': HCPCS_URL, 'retrieved_at': RETRIEVED, **window}
        kwargs.update(overrides)
        return importers.import_cms_hcpcs_modifiers(path, **kwargs)

    def write_parts(self, parts):
        paths, shas = [], []
        for name, data in ptp_archives(parts).items():
            path = self.tmp / name
            path.write_bytes(data)
            paths.append(path)
            shas.append(hashlib.sha256(data).hexdigest())
        return paths, shas

    def load_ptp(self, parts=None, *, release='v323r0', window=Q4, **overrides):
        paths, shas = self.write_parts(parts or PTP_Q4)
        kwargs = {'expected_sha256s': shas, 'release': release, 'url': PTP_URL, 'retrieved_at': RETRIEVED, **window}
        kwargs.update(overrides)
        return importers.import_cms_ptp_practitioner(paths, **kwargs)

    def load_mue_q4(self):
        path, sha = self.archive({MUE_MEMBER: fixture(MUE_MEMBER)}, 'mue-q4.zip')
        return importers.import_cms_mue_practitioner(path, expected_sha256=sha, release='2026-Q4', url=MUE_URL,
                                                     retrieved_at=RETRIEVED, **Q4)

    def load_mue_q3(self):
        path, sha = self.archive(mue_q3(), 'mue-q3.zip')
        return importers.import_cms_mue_practitioner(path, expected_sha256=sha, release='2026-Q3', url=MUE_URL,
                                                     retrieved_at=RETRIEVED, **Q3)

    def load_all(self):
        """Q4's three sources and Q3's MUE and PTP: what a round dated in either quarter reads."""
        return {'mue4': self.load_mue_q4(), 'ptp4': self.load_ptp(), 'hcpcs4': self.load_hcpcs(),
                'mue3': self.load_mue_q3(), 'ptp3': self.load_ptp(PTP_Q3, release='v322r0', window=Q3)}


def line(label, code, *modifiers, status='ready'):
    """One of the first coder's lines as studio.fable.result.listing gives it to the checker."""
    return {'line': label, 'code': code, 'units': 1, 'modifiers': list(modifiers), 'status': status,
            'question_ids': [], 'diagnosis_pointers': ['D1']}


def facts_for(lines, day=DAY):
    """lookup's facts for ``lines`` on ``day``, from the sources a round made on that day for a Medicare claim keeps."""
    return cms_facts.lookup(lines, day, cms_facts.context_entry(day, cms_facts.MEDICARE)['sources'])


def kept(entry, insurance='medicare'):
    """A round's context as checker_block reads it: the insurance it was made with, and its CMS facts entry."""
    return {'insurance': insurance, 'cms_facts': entry}


def mue_row(source, code, value, rationale='CMS Policy', indicator=3, label='Date of Service Edit: Clinical'):
    """A synthetic practitioner MUE row, in the shape the importer writes, added to an installed MUE source."""
    return ReferenceCodeFact.objects.create(source=source, code=code, modifier='', facts={
        'value': value, 'mai': {'indicator': indicator, 'label': label}, 'rationale': rationale})


# --- the importers ---------------------------------------------------------------------------------------------------

class HcpcsModifierImportTests(SourcesMixin, TestCase):
    def test_only_the_modifier_records_are_imported_with_their_descriptors_and_dates(self):
        source = self.load_hcpcs()
        self.assertEqual((source.kind, source.key, source.release), (HCPCS_MODIFIERS,
                                                                     'cms-hcpcs-modifiers-october2026', 'October-2026'))
        rows = {row.code: (row.modifier, row.facts) for row in source.facts.all()}
        self.assertEqual(set(rows), {'LT', 'TC', 'XS', 'GZ', 'AC'})  # no HCPCS code's record, no descriptor of one
        self.assertEqual(rows['TC'], ('', {'descriptor': 'SYNTHETIC technical component descriptor, a first line of '
                                                         'text that runs on to a second line',
                                           'added': '2015-01-01', 'terminated': None}))
        self.assertEqual(rows['GZ'][1]['terminated'], '2024-12-31')
        self.assertEqual(source.row_count, 5)
        self.assertNotIn('A9999', {row.code for row in ReferenceCodeFact.objects.all()})
        self.assertIn('no CPT code, descriptor or modifier is imported', source.license_note)

    def test_the_trimmed_records_of_the_july_and_october_files_read_alike(self):
        tables = {}
        for trimmed in (False, True):
            lines = [hcpcs_line(*args[:3], trimmed=trimmed, **args[3]) for args in (
                ('LT', '7', 'SYNTHETIC left side descriptor', {'short': 'SHORT left side'}),
                ('TC', '7', 'SYNTHETIC technical component descriptor, a first line of text that runs on to',
                 {'short': 'SHORT technical component'}),
                ('TC', '8', 'a second line', {'sequence': '00200'}))]
            tables[trimmed] = importers.parse_hcpcs_modifiers(zip_bytes(hcpcs_members(lines)), Q4['effective_start'])
        self.assertEqual({code: facts['descriptor'] for code, _, facts in tables[True].rows},
                         {'LT': 'SYNTHETIC left side descriptor',
                          'TC': 'SYNTHETIC technical component descriptor, a first line of text that runs on to a '
                                'second line'})
        self.assertEqual(tables[True].rows, tables[False].rows)

    def test_a_modifier_is_told_by_its_long_descriptor_as_cms_wrote_it_never_its_short_one(self):
        # refutation round 2, F-r2-0-1 and F-r2-1-0: D503 (2) names CMS's definitions of the modifiers, and a modifier's
        # definition is its long descriptor. Its short descriptor (the layout's field 8, 28 characters or less) is an
        # abbreviation that can drop the condition telling a right modifier from a wrong one - XU's non-overlapping
        # test - or name a payment effect where the definition names the condition, as G7's does: so the short one is
        # never kept, and the long one is told as CMS wrote it, whatever its words - one speaking of charges and
        # billing, as TC's does, among them (refutation round 1's F-r1-0-1, a recorded residual for the lead): no word
        # and no modifier chooses what is told (D497, D358)
        lines = [hcpcs_line('XU', '7',
                            'SYNTHETIC UNUSUAL NON-OVERLAPPING SERVICE: IT DOES NOT OVERLAP THE MAIN SERVICE',
                            short='SHORT unusual service'),
                 hcpcs_line('G7', '7', 'SYNTHETIC CONDITION THE NOTE MUST STATE', short='SHORT payment effect'),
                 hcpcs_line('TC', '7',
                            'SYNTHETIC TECHNICAL COMPONENT; A CHARGE MAY BE MADE FOR THE TECHNICAL COMPONENT',
                            short='SHORT technical component'),
                 hcpcs_line('TC', '8', 'ALONE; SYNTHETIC CHARGES ARE NOT BILLED SEPARATELY BY PHYSICIANS',
                            sequence='00200')]
        self.load_hcpcs(hcpcs_members(lines))
        for row in ReferenceCodeFact.objects.all():
            with self.subTest(modifier=row.code):
                self.assertEqual(set(row.facts), {'descriptor', 'added', 'terminated'})
                self.assertNotIn('SHORT', str(row.facts))
        block = cms_facts.render(facts_for([line('L1', '45385', 'XU'), line('L2', '43239', 'G7'),
                                            line('L3', '74328', 'TC')]))
        self.assertEqual(block.split('\n')[2:], [
            'HCPCS Level II modifier XU (L1): SYNTHETIC UNUSUAL NON-OVERLAPPING SERVICE: IT DOES NOT OVERLAP THE MAIN '
            'SERVICE',
            'HCPCS Level II modifier G7 (L2): SYNTHETIC CONDITION THE NOTE MUST STATE',
            'HCPCS Level II modifier TC (L3): SYNTHETIC TECHNICAL COMPONENT; A CHARGE MAY BE MADE FOR THE TECHNICAL '
            'COMPONENT ALONE; SYNTHETIC CHARGES ARE NOT BILLED SEPARATELY BY PHYSICIANS'])
        self.assertNotIn('SHORT', block)

    def test_a_modifier_of_cpt_s_shape_refuses_the_whole_file_and_writes_nothing(self):
        # two digits (a CPT modifier) or a digit and a letter (CPT's Category II): AMA content, never stored
        for modifier in ('59', '25', '1P'):
            with self.subTest(modifier=modifier):
                lines = HCPCS_LINES[:3] + [hcpcs_line(modifier, '7', 'SYNTHETIC text of a CPT-shaped modifier')]
                with self.assertRaisesRegex(ReferenceImportError, "CPT's shape refuses the whole file"):
                    self.load_hcpcs(hcpcs_members(lines), name=f'cpt-{modifier}.zip')
                self.assertFalse(ReferenceSource.objects.exists())
                self.assertFalse(ReferenceCodeFact.objects.exists())

    def test_a_record_out_of_its_layout_refuses_the_whole_file(self):
        first = hcpcs_line('XS', '7', 'SYNTHETIC separate structure descriptor')
        cases = {
            'positions where the record has': [first + 'X'],
            'printable ASCII': [first.replace('SYNTHETIC', 'SYNTH\tTIC')],
            'does not follow its first line': [hcpcs_line('XS', '8', 'a next line with no first line')],
            'next line of modifier LT': [first, hcpcs_line('LT', '8', 'another modifier\'s next line')],
            'carries detail': [first, hcpcs_line('XS', '8', 'next').ljust(320)[:120] + 'DETAIL'],
            'appears twice': [first, first],
            'no added date': [hcpcs_line('XS', '7', 'SYNTHETIC text', added='')],
            'not a calendar date': [hcpcs_line('XS', '7', 'SYNTHETIC text', added='20261341')],
            'sequence number': [first[:5] + '00A00' + first[10:]],
            'not a modifier record': ['   XS00100' + '5' + 'SYNTHETIC'.ljust(80)],
            'meet with no space': [hcpcs_line('XS', '7', 'Y' * 80), hcpcs_line('XS', '8', 'Z', sequence='00200')],
            'has no descriptor': [hcpcs_line('XS', '7', '')],
            'holds no modifier record': [code_record('A9999', 'SYNTHETIC')],
        }
        for problem, lines in cases.items():
            with self.subTest(problem=problem):
                with self.assertRaisesRegex(ReferenceImportError, re.escape(problem)):
                    importers.parse_hcpcs_modifiers(zip_bytes(hcpcs_members(lines)), Q4['effective_start'])

    def test_the_file_s_month_must_be_the_declared_start_s(self):
        with self.assertRaisesRegex(ReferenceImportError, 'is not in that month'):
            importers.parse_hcpcs_modifiers(zip_bytes(hcpcs_members()), date(2026, 7, 1))
        july = hcpcs_members(member='HCPC2026_JUL_ANWEB_06172026.txt')
        self.assertTrue(importers.parse_hcpcs_modifiers(zip_bytes(july), date(2026, 7, 1)).rows)


class PtpImportTests(SourcesMixin, TestCase):
    def test_the_parts_import_as_one_source_keeping_each_row_of_a_pair_its_dates_and_the_legend(self):
        source = self.load_ptp()
        paths, shas = self.write_parts(PTP_Q4)
        manifest = importers.ptp_manifest([path.name for path in paths], shas)
        self.assertEqual((source.kind, source.key), (PTP, 'cms-ptp-practitioner-v323r0'))
        self.assertEqual(source.sha256, hashlib.sha256(manifest.encode()).hexdigest())
        for path, sha in zip(paths, shas):
            self.assertIn(f'{path.name} {sha}', source.scope_note)
        rows = {row.code: row.facts for row in source.facts.all()}
        self.assertEqual(rows['#legend'], {'legend': '0=not allowed 1=allowed 9=not applicable'})
        self.assertEqual(rows['45385'], {'45380': [['2024-01-01', None, '1']], '45378': [['2024-01-01', None, '1']]})
        self.assertEqual(rows['45380'], {'45378': [['2024-01-01', '2026-11-15', '0'], ['2026-11-15', None, '1']]})
        self.assertEqual(rows['45378'], {'99213': [['2024-01-01', None, '0']]})
        # refutation round 1, F-r1-1-0: an edit deleted before the window is the file's history, kept and read by its
        # dates; one effective after the window, or deleted on the day it began (indicator 9: never in effect), is not
        self.assertEqual(rows['43239'], {'43235': [['1996-01-01', '2020-01-01', '1']]})
        self.assertNotIn('99213', rows)
        self.assertNotIn('99213', rows['45385'])
        self.assertIn('End User Point and Click Agreement', source.license_note)

    def test_a_second_import_of_the_same_files_in_any_order_is_a_no_op(self):
        first = self.load_ptp()
        paths, shas = self.write_parts(PTP_Q4)
        again = importers.import_cms_ptp_practitioner(
            list(reversed(paths)), expected_sha256s=list(reversed(shas)), release='v323r0', url=PTP_URL,
            retrieved_at=RETRIEVED, **Q4)
        self.assertEqual(again.pk, first.pk)
        self.assertEqual(ReferenceSource.objects.count(), 1)

    def test_a_missing_or_altered_part_a_changed_legend_or_an_overlap_refuses_with_nothing_written(self):
        self.load_ptp(PTP_Q3, release='v322r0', window=Q3)
        before = (ReferenceSource.objects.count(), ReferenceCodeFact.objects.count())
        paths, shas = self.write_parts(PTP_Q4)
        bad = {
            'altered part': (paths, [shas[0], 'f' * 64]),
            'missing part': (paths[:1], shas),
            'no part': ([], []),
        }
        for problem, (given, hashes) in bad.items():
            with self.subTest(problem=problem):
                with self.assertRaises(ReferenceImportError):
                    importers.import_cms_ptp_practitioner(given, expected_sha256s=hashes, release='v323r0',
                                                          url=PTP_URL, retrieved_at=RETRIEVED, **Q4)
        changed = {'ccipra-v323r0-f1.txt': PTP_Q4['ccipra-v323r0-f1.txt']}
        for problem, head in (
                ('legend', PTP_HEAD.replace('9=not applicable', '9=allowed with a reason')),
                ('effective date column', PTP_HEAD.replace('Effective Date', 'Start')),
                ('deletion date column', PTP_HEAD.replace('"Deletion Date\r\n*=no data"', 'Ended'))):
            with self.subTest(problem=problem):
                path = self.tmp / f'{problem}.zip'
                data = zip_bytes({'ccipra-v323r0-f1.txt': ptp_bytes(changed['ccipra-v323r0-f1.txt'], head)})
                path.write_bytes(data)
                with self.assertRaises(ReferenceImportError):
                    importers.import_cms_ptp_practitioner(
                        [path], expected_sha256s=[hashlib.sha256(data).hexdigest()], release='v323r0', url=PTP_URL,
                        retrieved_at=RETRIEVED, **Q4)
        with self.assertRaisesRegex(ReferenceImportError, 'two sources of one kind may not cover the same date'):
            self.load_ptp(release='v323r1', window={'effective_start': date(2026, 9, 1),
                                                    'effective_end': date(2026, 12, 31)})
        self.assertEqual((ReferenceSource.objects.count(), ReferenceCodeFact.objects.count()), before)

    def test_a_row_out_of_the_layout_refuses_the_part(self):
        cases = {
            "is not five letters or digits": [edit('4538', '45380', '20240101')],
            'is not a YYYYMMDD date': [edit('45385', '45380', '2024-01-01')],
            'is not 0, 1 or 9': [edit('45385', '45380', '20240101', '*', '2')],
            'cells where the header has': [('45385', '45380', '20240101')],
            'appears twice': [edit('45385', '45380', '20240101')] * 2,
            'no data rows': [],
        }
        for problem, rows in cases.items():
            with self.subTest(problem=problem):
                with self.assertRaisesRegex(ReferenceImportError, re.escape(problem)):
                    importers.parse_ptp([zip_bytes({'ccipra-v323r0-f1.txt': ptp_bytes(rows)})], release='v323r0',
                                        **Q4)

    def test_the_changes_file_s_legend_spacing_is_read_and_kept_as_written(self):
        # the public quarterly changes file writes '1= allowed' and '9= not applicable'
        head = PTP_HEAD.replace(LEGEND_HEADER, '"Modifier\r\nIndicator\r\n0=not allowed\r\n1= allowed\r\n'
                                              '9= not applicable"')
        table = importers.parse_ptp([zip_bytes({'ccipra-v323r0-f1.txt': ptp_bytes([edit('45385', '45380',
                                                                                         '20240101')], head)})],
                                    release='v323r0', **Q4)
        self.assertIn(('#legend', '', {'legend': '0=not allowed 1= allowed 9= not applicable'}), table.rows)

    def test_each_part_must_be_the_declared_release_s_own_file_or_nothing_is_imported(self):
        # refutation round 2, F-r2-1-1: CMS names each part by its version ('ccipra-v323r0-f1'), and the release a
        # source is declared with is the version its block names and the one newest_ptp reads for every date up to its
        # window's end - so a part of another version (a superseded quarter's file declared as the newest, one part of
        # another version among the parts, an older or a later one) refuses the whole import, nothing written, before
        # its rows are read; the declared version's own parts import, whatever the case CMS writes the name in
        one = [edit('45385', '45380', '20240101')]
        cases = {
            "a superseded quarter's file": {'ccipra-v322r0-f1.txt': one},
            "one part of another version": {'ccipra-v323r0-f1.txt': one, 'ccipra-v322r0-f2.txt': one},
            'an older version': {'ccipra-v321r0-f1.txt': one},
            'a later revision': {'ccipra-v323r1-f1.txt': one},
        }
        for case, parts in cases.items():
            with self.subTest(case=case):
                with self.assertRaisesRegex(ReferenceImportError, 'is CMS version v32[0-9]r[0-9], not the declared '
                                                                  'release v323r0; nothing was imported'):
                    self.load_ptp(parts, release='v323r0')
                self.assertFalse(ReferenceSource.objects.exists())
                self.assertFalse(ReferenceCodeFact.objects.exists())
        with self.assertRaisesRegex(ReferenceImportError, 'ccipra-v322r0-f1.txt is CMS version v322r0, not the '
                                                          'declared release v323r0'):
            importers.parse_ptp([zip_bytes({'ccipra-v322r0-f1.txt': ptp_bytes(one)})], release='v323r0', **Q4)
        self.assertTrue(importers.parse_ptp([zip_bytes({'CCIPRA-V323R0-F1.TXT': ptp_bytes(one)})], release='v323r0',
                                            **Q4).rows)
        source = self.load_ptp(PTP_Q3, release='v322r0', window=Q3)
        self.assertEqual((source.key, source.release), ('cms-ptp-practitioner-v322r0', 'v322r0'))

    def test_the_command_takes_the_parts_by_repeated_arguments_and_one_file_for_every_other_kind(self):
        paths, shas = self.write_parts(PTP_Q4)
        argv = ['--kind', PTP, '--release', 'v323r0', '--url', PTP_URL, '--effective-start', '2026-10-01',
                '--effective-end', '2026-12-31', '--retrieved-at', '2026-12-01T06:02:42Z']
        for path, sha in zip(paths, shas):
            argv += ['--zip', str(path), '--expected-sha256', sha]
        out = io.StringIO()
        call_command('import_reference', *argv, stdout=out)
        self.assertIn('Loaded cms-ptp-practitioner-v323r0', out.getvalue())
        path, sha = self.archive(hcpcs_members(), 'hcpcs.zip')
        with self.assertRaisesRegex(CommandError, 'takes exactly one --zip'):
            call_command('import_reference', '--kind', HCPCS_MODIFIERS, '--zip', str(path), '--zip', str(path),
                         '--expected-sha256', sha, '--expected-sha256', sha, '--release', 'October-2026', '--url',
                         HCPCS_URL, '--effective-start', '2026-10-01', '--effective-end', '2026-12-31',
                         '--retrieved-at', '2026-12-01T06:02:42Z', stdout=io.StringIO())


# --- the anesthesia base units: CMS's file in its layout (the anesthesia build's S4) ---------------------------------
# CMS's zip as fetched on 2026-12-18 (the build's receipt): the workbook BU_BOOK - one sheet, its codes shared strings
# with their leading zeros, its base units numbers - and its Section 508 text BU_TEXT, tab-separated ASCII lines ended
# by CR LF; each writes the header CODE above nothing and 2022 above BASE above UNIT, then a row per code. Both are built
# here in memory (no spreadsheet is ever committed: scripts/hooks/pre-commit). The rows are synthetic values in the
# file's shape - one a 0 and one the file's most, 30 - never CMS's word on a code.
BU_BOOK = 'CY_2022_Anesthesia_Base_Units_110921.xlsx'
BU_TEXT = 'Section 508 compliant version of CY_2022_Anesthesia_Base_Units_110921.txt'
BU_URL = 'https://www.cms.gov/files/zip/2022-anesthesia-base-units-cpt-code.zip'
BU_WINDOW = {'effective_start': date(2022, 1, 1), 'effective_end': date(2027, 12, 31)}
BU_HEADER = (('CODE', '2022'), ('', 'BASE'), ('', 'UNIT'))
BU_ROWS = (('00100', '5'), ('00537', '10'), ('00811', '4'), ('00812', '3'), ('01990', '30'), ('01999', '0'))
XLSX_MAIN = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
XLSX_RELS = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
XLSX_PACKAGE = 'http://schemas.openxmlformats.org/package/2006/relationships'


def bu_text(rows=BU_ROWS, header=BU_HEADER, end='\r\n') -> bytes:
    """The Section 508 text of ``header`` and ``rows`` (each a tuple of its cells), as CMS writes it."""
    return ('\r\n'.join('\t'.join(cells) for cells in (*header, *rows)) + end).encode('ascii')


def bu_cells(rows=BU_ROWS, header=BU_HEADER) -> list:
    """The workbook's rows as CMS writes them, each cell ('s', text) - a shared string -, ('n', text) - a number - or
    None: A1 CODE text and B1 the year a number, B2 and B3 text, then each code text and its base units a number."""
    out = [[('s', header[0][0]), ('n', header[0][1])]]
    out += [[('s', first) if first else None, ('s', second)] for first, second in header[1:]]
    return out + [[('s', code), ('n', units)] for code, units in rows]


def bu_book(cells=None, *, sheets=1, rows_xml=None, part_edits=None) -> bytes:
    """A workbook in the layout of CMS's: ``cells`` (bu_cells' shape; a cell ('raw', xml) is written as given, its
    '{ref}' its place) on its first sheet - and on each of ``sheets`` - its shared strings in their own part;
    ``rows_xml`` {row number: the row's XML} replaces a row as written; ``part_edits`` {part: (old, new)} edits a
    part's XML, the old text asserted once."""
    cells = bu_cells() if cells is None else cells
    strings, rows = [], []
    for number, row in enumerate(cells, start=1):
        written = []
        for column, cell in zip('ABCDE', row):
            if cell is None:
                continue
            kind, value = cell
            ref = f'{column}{number}'
            if kind == 's':
                if value not in strings:
                    strings.append(value)
                written.append(f'<c r="{ref}" t="s"><v>{strings.index(value)}</v></c>')
            elif kind == 'n':
                written.append(f'<c r="{ref}"><v>{value}</v></c>')
            else:
                written.append(value.format(ref=ref))
        rows.append((rows_xml or {}).get(number, f'<row r="{number}">{"".join(written)}</row>'))
    head = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    sheet = f'{head}<worksheet xmlns="{XLSX_MAIN}"><sheetData>{"".join(rows)}</sheetData></worksheet>'
    parts = {
        '[Content_Types].xml': f'{head}<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>',
        'xl/workbook.xml': (f'{head}<workbook xmlns="{XLSX_MAIN}" xmlns:r="{XLSX_RELS}"><sheets>'
                            + ''.join(f'<sheet name="2022anesBASE_FR{n}" sheetId="{n}" r:id="rId{n}"/>'
                                      for n in range(1, sheets + 1)) + '</sheets></workbook>'),
        'xl/_rels/workbook.xml.rels': (
            f'{head}<Relationships xmlns="{XLSX_PACKAGE}">'
            + ''.join(f'<Relationship Id="rId{n}" Type="{XLSX_RELS}/worksheet" Target="worksheets/sheet{n}.xml"/>'
                      for n in range(1, sheets + 1))
            + f'<Relationship Id="rIdS" Type="{XLSX_RELS}/sharedStrings" Target="sharedStrings.xml"/></Relationships>'),
        'xl/sharedStrings.xml': (f'{head}<sst xmlns="{XLSX_MAIN}">'
                                 + ''.join(f'<si><t>{xml_escape(text)}</t></si>' for text in strings) + '</sst>'),
        **{f'xl/worksheets/sheet{n}.xml': sheet for n in range(1, sheets + 1)},
    }
    for part, (old, new) in (part_edits or {}).items():
        assert parts[part].count(old) == 1, f'{old!r} must occur once in {part}'
        parts[part] = parts[part].replace(old, new)
    return zip_bytes({name: text.encode('utf-8') for name, text in parts.items()})


def bu_members(rows=BU_ROWS, *, book=None, text=None) -> dict:
    """CMS's zip's two members, both of ``rows`` unless ``book`` or ``text`` is given."""
    return {BU_BOOK: book if book is not None else bu_book(bu_cells(rows)),
            BU_TEXT: text if text is not None else bu_text(rows)}


def bu_both(rows) -> dict:
    """The two members, each stating ``rows`` - so a row both members share is read by the row rules alone."""
    return bu_members(rows)


class AnesthesiaBaseUnitsImportTests(SourcesMixin, TestCase):
    """The importer of kind cms-anesthesia-base-units: the two columns of both members, each code's base units as the
    file states them, and the whole file refused on any deviation - never a row skipped (the build's S4)."""

    def load_bu(self, members=None, *, name='base-units.zip', **overrides):
        path, sha = self.archive(members if members is not None else bu_members(), name)
        kwargs = {'expected_sha256': sha, 'release': '2022', 'url': BU_URL, 'retrieved_at': RETRIEVED, **BU_WINDOW}
        kwargs.update(overrides)
        return importers.import_cms_anesthesia_base_units(path, **kwargs)

    def refused(self, members, words='', **overrides):
        """The import of ``members`` refused, ``words`` in its message, and nothing written."""
        with self.assertRaises(ReferenceImportError) as caught:
            self.load_bu(members, **overrides)
        self.assertIn(words, str(caught.exception))
        self.assertFalse(ReferenceSource.objects.exists())
        self.assertFalse(ReferenceCodeFact.objects.exists())
        return str(caught.exception)

    def test_both_members_are_read_and_each_code_s_base_units_stored_as_the_file_states_them(self):
        source = self.load_bu()
        stored = {row.code: (row.modifier, row.facts) for row in ReferenceCodeFact.objects.filter(source=source)}
        self.assertEqual(stored, {code: ('', {'base_units': int(units)}) for code, units in BU_ROWS})
        self.assertEqual(stored['00100'], ('', {'base_units': 5}))  # the leading zeros kept, as written
        self.assertEqual(stored['01999'], ('', {'base_units': 0}))  # a 0 the file states is its value
        self.assertEqual((source.key, source.kind, source.release, source.effective_start, source.effective_end,
                          source.row_count, source.url),
                         ('cms-anesthesia-base-units-2022', ANESTHESIA_BASE_UNITS, '2022', date(2022, 1, 1),
                          date(2027, 12, 31), len(BU_ROWS), BU_URL))
        self.assertEqual(source.title, f'CMS anesthesia base units by CPT code ({BU_BOOK}; {BU_TEXT})')
        self.assertEqual(source.scope_note, importers.SCOPE_NOTES[ANESTHESIA_BASE_UNITS])
        self.assertIn('CODE and 2022 BASE UNIT', source.scope_note)  # the file's own words for its two columns
        self.assertEqual(source.license_note, importers.LICENSE_NOTE)
        # the parser alone, on the same bytes: the rows in the file's order, each keyed by its code with no modifier
        table = importers.parse_anesthesia_base_units(zip_bytes(bu_members()), date(2022, 1, 1))
        self.assertEqual(table.rows, tuple((code, '', {'base_units': int(units)}) for code, units in BU_ROWS))
        self.assertEqual(table.member, f'{BU_BOOK}; {BU_TEXT}')
        # the text's last line may end with CR LF or not
        self.assertEqual(importers.parse_anesthesia_base_units(zip_bytes(bu_members(text=bu_text(end=''))),
                                                               date(2022, 1, 1)).rows, table.rows)

    def test_the_kind_is_a_one_file_kind_the_command_takes(self):
        self.assertIs(importers.IMPORTERS[ANESTHESIA_BASE_UNITS], importers.import_cms_anesthesia_base_units)
        self.assertIn(ANESTHESIA_BASE_UNITS, importers.ONE_FILE_KINDS)
        self.assertEqual(ANESTHESIA_BASE_UNITS, 'cms-anesthesia-base-units')
        path, sha = self.archive(bu_members(), 'base-units.zip')
        argv = ['--kind', ANESTHESIA_BASE_UNITS, '--release', '2022', '--url', BU_URL, '--effective-start',
                '2022-01-01', '--effective-end', '2027-12-31', '--retrieved-at', '2026-12-18T20:35:59Z']
        with self.assertRaisesRegex(CommandError, 'takes exactly one --zip'):
            call_command('import_reference', *argv, '--zip', str(path), '--zip', str(path), '--expected-sha256', sha,
                         '--expected-sha256', sha, stdout=io.StringIO())
        out = io.StringIO()
        call_command('import_reference', *argv, '--zip', str(path), '--expected-sha256', sha, stdout=out)
        self.assertEqual(out.getvalue().strip(),
                         f'Loaded cms-anesthesia-base-units-2022: {len(BU_ROWS)} rows from CMS anesthesia base units '
                         f'by CPT code ({BU_BOOK}; {BU_TEXT}), effective 2022-01-01 to 2027-12-31, sha256 {sha}.')

    def test_a_deviating_row_anywhere_refuses_the_whole_file_never_skipped(self):
        # each deviation written by both members alike, between rows that read - so only the rows' own rules can
        # refuse it, and a row skipped instead would import the others
        rows = list(BU_ROWS)
        deviations = {
            'a lost leading zero': ('0813', '5'), 'a code below the scope': ('00099', '5'),
            'a code past the scope': ('02000', '5'), 'a code of six digits': ('008130', '5'),
            'a letter in the code': ('0081A', '5'), 'a space before the code': (' 00813', '5'),
            'a space after the code': ('00813 ', '5'), 'no code': ('', '5'),
            'a decimal': ('00813', '5.0'), 'a sign': ('00813', '-1'), 'past the most': ('00813', '31'),
            'no value': ('00813', ''), 'a word': ('00813', 'five'), 'an exponent': ('00813', '5E0'),
            'a space in the value': ('00813', ' 5'), 'a duplicate code': ('00537', '10'),
        }
        for name, row in deviations.items():
            with self.subTest(deviation=name):
                self.refused(bu_both(rows[:3] + [row] + rows[3:]), 'nothing was imported')
        for name, row in {'three cells': ('00813', '5', 'X'), 'one cell': ('00813',)}.items():
            with self.subTest(deviation=name):
                text = bu_text(rows[:3] + [row] + rows[3:])
                self.refused(bu_members(text=text), 'cells where the file has two')

    def test_a_column_missing_or_renamed_refuses_the_whole_file(self):
        for header in ((('CPT CODE', '2022'), ('', 'BASE'), ('', 'UNIT')),
                       (('CODE', '2022'), ('', 'BASE'), ('', 'UNITS')),
                       (('Code', '2022'), ('', 'BASE'), ('', 'UNIT')), (('CODE', '2022'), ('', 'BASE UNIT'), ('', '')),
                       (('CODE', '2022'), ('', 'BASE')), (('CODE', '2023'), ('', 'BASE'), ('', 'UNIT')),
                       (('CODE', ''), ('', 'BASE'), ('', 'UNIT')), ()):
            with self.subTest(header=header):
                members = bu_members(book=bu_book(bu_cells(header=header) if len(header) == 3 else (
                    [[('s', a) if a else None, ('s', b)] for a, b in header]
                    + [[('s', code), ('n', units)] for code, units in BU_ROWS])), text=bu_text(header=header))
                self.refused(members, 'its header is')
        # a header right in one member and wrong in the other
        self.refused(bu_members(text=bu_text(header=(('CODE', '2022'), ('', 'BASE'), ('', 'UNITS')))), 'its header is')
        # a third column, in the text or in the workbook
        self.refused(bu_members(text=bu_text(rows=[(code, units, 'x') for code, units in BU_ROWS])),
                     'cells where the file has two')
        wide = bu_cells()
        wide[5] = wide[5] + [('s', 'SYNTHETIC DESCRIPTOR')]
        self.refused(bu_members(book=bu_book(wide)), 'that is not column A or B')

    def test_no_rows_refuses(self):
        self.refused(bu_both([]), 'has no data rows')
        self.refused(bu_members(book=bu_book([]), text=b''), 'its header is')

    def test_a_second_sheet_a_second_member_or_a_member_left_out_refuses(self):
        self.refused(bu_members(book=bu_book(sheets=2)), 'holds 2 sheets, not one')
        self.refused({**bu_members(), 'CY_2022_Anesthesia_Base_Units_110922.xlsx': bu_book()}, 'one of each')
        self.refused({**bu_members(), BU_TEXT.replace('110921', '110922'): bu_text()}, 'one of each')
        self.refused({**bu_members(), 'readme.pdf': b'%PDF synthetic'}, 'and nothing else')
        self.refused({**bu_members(), 'folder/': b''}, 'and nothing else')
        self.refused({BU_BOOK: bu_book()}, 'one of each')
        self.refused({BU_TEXT: bu_text()}, 'one of each')
        self.refused({BU_BOOK.replace('110921', '110922'): bu_book(), BU_TEXT: bu_text()}, 'one date stamp')

    def test_the_two_members_must_state_the_same_rows_in_the_same_order(self):
        rows = list(BU_ROWS)
        for name, other in (('a value', rows[:2] + [('00811', '5')] + rows[3:]),
                            ('a row more', rows + [('01996', '3')]),
                            ('a row fewer', rows[:-1]), ('another order', rows[1:] + rows[:1])):
            with self.subTest(differs=name):
                self.refused(bu_members(text=bu_text(other)), 'do not state the same rows')
                self.refused(bu_members(book=bu_book(bu_cells(other))), 'do not state the same rows')

    def test_the_workbook_s_cells_must_be_written_as_cms_writes_them(self):
        cells = bu_cells()
        number_code = [list(row) for row in cells]
        number_code[3][0] = ('n', '100')  # a code written as a number: its leading zeros lost
        self.refused(bu_members(book=bu_book(number_code)), 'its code is not written as text')
        text_units = [list(row) for row in cells]
        text_units[3][1] = ('s', '5')
        self.refused(bu_members(book=bu_book(text_units)), 'its base units are not written as a number')
        for name, cell in (('a formula', ('raw', '<c r="{ref}"><f>2+3</f><v>5</v></c>')),
                           ('an inline string', ('raw', '<c r="{ref}" t="inlineStr"><is><t>5</t></is></c>')),
                           ('a boolean', ('raw', '<c r="{ref}" t="b"><v>1</v></c>')),
                           ('a string result', ('raw', '<c r="{ref}" t="str"><v>5</v></c>')),
                           ('a missing shared string', ('raw', '<c r="{ref}" t="s"><v>999</v></c>'))):
            with self.subTest(cell=name):
                odd = [list(row) for row in cells]
                odd[4][1] = cell
                self.refused(bu_members(book=bu_book(odd)), 'nothing was imported')
        # a row out of its place, written twice or left out; a cell placed in another row
        for name, rows_xml in (('a row left out', {5: ''}), ('a row out of order', {5: '<row r="7"></row>'}),
                               ('a cell of another row', {5: '<row r="5"><c r="A6" t="s"><v>1</v></c></row>'}),
                               ('a cell written twice', {5: '<row r="5"><c r="B5"><v>5</v></c><c r="B5"><v>5</v></c>'
                                                         '</row>'})):
            with self.subTest(row=name):
                self.refused(bu_members(book=bu_book(rows_xml=rows_xml)), 'nothing was imported')
        # a part that declares a document type, or is not the XML or the place its relationships say
        doctype = '<!DOCTYPE sst [<!ENTITY a "00100">]>'
        self.refused(bu_members(book=bu_book(part_edits={'xl/sharedStrings.xml': ('<sst ', f'{doctype}<sst ')})),
                     'declares a document type')
        self.refused(bu_members(book=bu_book(part_edits={'xl/worksheets/sheet1.xml': ('</sheetData>', '')})),
                     'not well-formed XML')
        self.refused(bu_members(book=bu_book(part_edits={'xl/_rels/workbook.xml.rels': (
            'Target="worksheets/sheet1.xml"', 'Target="../../outside.xml"')})), 'not one the workbook can hold')
        self.refused(bu_members(book=b'PK not a workbook'), 'is not a valid workbook')

    def test_the_file_s_year_must_be_the_window_s_and_the_window_the_one_cms_states(self):
        older = {BU_BOOK.replace('2022', '2021'): bu_book(), BU_TEXT.replace('2022', '2021'): bu_text()}
        self.refused(older, 'is the 2021 file')
        for window in ({'effective_start': date(2022, 1, 1), 'effective_end': date(2028, 12, 31)},
                       {'effective_start': date(2023, 1, 1), 'effective_end': date(2027, 12, 31)},
                       {'effective_start': date(2026, 1, 1), 'effective_end': date(2026, 12, 31)}):
            with self.subTest(window=window):
                self.refused(bu_members(), 'CMS states its anesthesia base units for 2022-01-01 to 2027-12-31',
                             **window)
        self.assertEqual(importers.BASE_UNITS_WINDOW, (date(2022, 1, 1), date(2027, 12, 31)))

    def test_the_window_cannot_be_extended_by_importing_again(self):
        source = self.load_bu()
        path, sha = self.archive(bu_members(), 'base-units.zip')
        self.assertEqual(sha, source.sha256)
        later = {'effective_start': date(2022, 1, 1), 'effective_end': date(2028, 12, 31)}
        for overrides in (later, {'release': '2022-again'}, {'release': '2022-again', **later}):
            with self.subTest(overrides=overrides), self.assertRaises(ReferenceImportError):
                self.load_bu(**overrides)
        # another file of the kind over the same years: refused too (two sources of one kind never cover one date)
        other = bu_members(BU_ROWS[:-1])
        with self.assertRaisesRegex(ReferenceImportError, 'already covers part of'):
            self.load_bu(other, name='other.zip', release='2022b')
        # the same file under the same metadata: answered as already loaded, nothing written
        self.assertEqual(self.load_bu().pk, source.pk)
        self.assertEqual(list(ReferenceSource.objects.values_list('key', 'effective_start', 'effective_end')),
                         [('cms-anesthesia-base-units-2022', date(2022, 1, 1), date(2027, 12, 31))])
        self.assertEqual(ReferenceCodeFact.objects.count(), len(BU_ROWS))


# --- the lookup and the block ----------------------------------------------------------------------------------------

THREE_LINES = [line('L1', '45385'), line('L2', '45380', 'XS'), line('L3', '45378', '59', 'TC', status='not_supported')]
# The three-code block, pinned: the Q4 MUE fixture's values, the synthetic Q4 edits and modifiers above, for 2026-10-05
THREE_CODE_BLOCK = (
    "Reference facts from CMS's files for the codes and modifiers the first coder listed, for the date of service "
    "2026-10-05 (CMS's own values and words; facts, not advice):\n"
    'Sources: CMS Medicare NCCI practitioner MUE table 2026-Q4, 2026-10-01 to 2026-12-31; CMS Medicare NCCI '
    'practitioner procedure-to-procedure (PTP) edits v323r0; CMS HCPCS Level II modifiers (Alpha-Numeric HCPCS file) '
    'October-2026, 2026-10-01 to 2026-12-31\n'
    'MUE 45385 (L1): Practitioner Services MUE Values 1; MUE Adjudication Indicator 2 Date of Service Edit: Policy; '
    'MUE Rationale Anatomic Consideration\n'
    'MUE 45380 (L2): Practitioner Services MUE Values 1; MUE Adjudication Indicator 2 Date of Service Edit: Policy; '
    'MUE Rationale Anatomic Consideration\n'
    'MUE 45378 (L3): Practitioner Services MUE Values 1; MUE Adjudication Indicator 3 Date of Service Edit: Clinical; '
    'MUE Rationale Nature of Service/Procedure\n'
    'PTP edit: Column 1 45385, Column 2 45380, Modifier indicator 1\n'
    'PTP edit: Column 1 45385, Column 2 45378, Modifier indicator 1\n'
    'PTP edit: Column 1 45380, Column 2 45378, Modifier indicator 0\n'
    "PTP modifier indicator legend, as the PTP file's header states it: 0=not allowed 1=allowed 9=not applicable\n"
    'HCPCS Level II modifier XS (L2): SYNTHETIC separate structure descriptor\n'
    'HCPCS Level II modifier TC (L3): SYNTHETIC technical component descriptor, a first line of text that runs on to '
    'a second line')
# The same lines on a claim to another payer (refutation round 1, F-r1-0-0 and F-r1-0-2): Medicare's NCCI tables - its
# MUEs and PTP edits - are kept only for a Medicare claim, so the modifiers alone are told
MODIFIERS_ONLY_BLOCK = (
    "Reference facts from CMS's files for the codes and modifiers the first coder listed, for the date of service "
    "2026-10-05 (CMS's own values and words; facts, not advice):\n"
    'Sources: CMS HCPCS Level II modifiers (Alpha-Numeric HCPCS file) October-2026, 2026-10-01 to 2026-12-31\n'
    'HCPCS Level II modifier XS (L2): SYNTHETIC separate structure descriptor\n'
    'HCPCS Level II modifier TC (L3): SYNTHETIC technical component descriptor, a first line of text that runs on to '
    'a second line')


class LookupTests(SourcesMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.sources = self.load_all()

    def test_the_three_code_block_is_pinned(self):
        self.assertEqual(cms_facts.render(facts_for(THREE_LINES)), THREE_CODE_BLOCK)

    def test_keys_match_exactly_as_written(self):
        for written in ('45385 ', ' 45385', '4538', '453850', '45385-XS', '45385XS', 'x45385'):
            with self.subTest(code=written):
                found = facts_for([line('L1', written), line('L2', '45380')])
                self.assertEqual([item['code'] for item in found['mue']], ['45380'])
                self.assertEqual(found['edits'], [])
        for written in ('xs', 'XS ', ' XS', '-XS', 'X S', 'XSX', 'S'):
            with self.subTest(modifier=written):
                self.assertEqual(facts_for([line('L1', '45385', written)])['modifiers'], [])

    def test_the_date_picks_the_mue_and_modifiers_by_window_and_the_newest_ptp_version_for_earlier_dates(self):
        lines = [line('L1', '45385'), line('L2', '45380')]
        october, august = facts_for(lines, date(2026, 10, 1)), facts_for(lines, date(2026, 9, 30))
        self.assertEqual([(i['column_1'], i['column_2'], i['indicator']) for i in october['edits']],
                         [('45385', '45380', '1')])
        # refutation round 1, F-r1-1-0: a Q3 date reads v323r0's row, which supersedes v322r0's (a later version
        # corrects the ones before it), by its own dates
        self.assertEqual([(i['column_1'], i['column_2'], i['indicator']) for i in august['edits']],
                         [('45385', '45380', '1')])
        self.assertEqual({i['code']: i['value'] for i in august['mue']}, {'45385': 1, '45380': 2})
        self.assertEqual([s['release'] for s in august['sources']], ['2026-Q3', 'v323r0'])
        february = facts_for(lines, date(2026, 2, 10))  # no MUE table covers it; the PTP rows' own dates do
        self.assertEqual([(i['column_1'], i['column_2'], i['indicator']) for i in february['edits']],
                         [('45385', '45380', '1')])
        self.assertEqual([s['release'] for s in february['sources']], ['v323r0'])
        self.assertEqual(cms_facts.context_entry(None, cms_facts.MEDICARE), {'mode': 'checker', 'sources': []})
        self.assertEqual(cms_facts.context_entry(date(2027, 1, 1), cms_facts.MEDICARE),
                         {'mode': 'checker', 'sources': []})
        self.assertEqual(cms_facts.checker_block(kept(cms_facts.context_entry(None, cms_facts.MEDICARE)), lines, None),
                         '')

    def test_a_deleted_edit_is_not_told_and_a_pair_s_rows_are_each_read_by_the_date(self):
        lines = [line('L1', '45380'), line('L2', '45378')]
        for day, indicator in ((date(2026, 11, 14), '0'), (date(2026, 11, 15), '1'), (date(2026, 12, 31), '1')):
            with self.subTest(day=day):
                self.assertEqual([i['indicator'] for i in facts_for(lines, day)['edits']], [indicator])
        # an edit deleted before the date is not told (kept as the file's history: refutation round 1, F-r1-1-0); one
        # deleted on the day it began (indicator 9) was never in effect and is not kept
        self.assertEqual(facts_for([line('L1', '43239'), line('L2', '43235')])['edits'], [])
        self.assertEqual(facts_for([line('L1', '45385'), line('L2', '99213')])['edits'], [])

    def test_a_pair_is_found_whichever_code_was_listed_first(self):
        for lines in ([line('L1', '99213'), line('L2', '45378')], [line('L1', '45378'), line('L2', '99213')]):
            with self.subTest(order=[item['code'] for item in lines]):
                self.assertEqual(facts_for(lines)['edits'],
                                 [{'column_1': '45378', 'column_2': '99213', 'indicator': '0'}])

    def test_only_the_written_modifiers_are_looked_up_each_by_its_own_row_and_dates(self):
        found = facts_for([line('L1', '74328', '26'), line('L2', '74328', 'TC'), line('L3', '43239', 'LT')])
        # 26 is CPT's (never stored, never looked up); TC is told its own row; the code's MUE is its own row, the same
        # whatever modifier its line carries
        self.assertEqual([(i['modifier'], i['lines'], i['descriptor']) for i in found['modifiers']],
                         [('TC', ['L2'], 'SYNTHETIC technical component descriptor, a first line of text that runs on '
                                         'to a second line'),
                          ('LT', ['L3'], 'SYNTHETIC left side descriptor')])
        self.assertEqual([(i['code'], i['lines']) for i in found['mue']], [('74328', ['L1', 'L2']), ('43239', ['L3'])])
        self.assertEqual(facts_for([line('L1', '74328')])['mue'], facts_for([line('L1', '74328', 'TC')])['mue'])
        # terminated before the date, or added after it: not told
        self.assertEqual(facts_for([line('L1', '45385', 'GZ')])['modifiers'], [])
        self.assertEqual(facts_for([line('L1', '45385', 'AC')], date(2026, 11, 14))['modifiers'], [])
        self.assertEqual(len(facts_for([line('L1', '45385', 'AC')], date(2026, 11, 15))['modifiers']), 1)

    def test_no_cpt_modifier_definition_is_ever_told_even_if_a_row_held_one(self):
        ReferenceCodeFact.objects.create(source=self.sources['hcpcs4'], code='59', modifier='',
                                         facts={'descriptor': 'SYNTHETIC CPT TEXT', 'added': '2000-01-01',
                                                'terminated': None})
        block = cms_facts.render(facts_for([line('L1', '45385', '59'), line('L2', '45380', '25')]))
        self.assertNotIn('SYNTHETIC CPT TEXT', block)
        self.assertNotIn('modifier 59', block)

    def test_an_mue_of_0_is_never_told_and_names_no_source(self):
        # refutation round 2, F-r2-0-0: an MUE of 0 is Medicare's non-payment of the code under another column's name -
        # its rationale 'CMS Policy', or 'Not Payable' for an oral drug - the fee-schedule status and payment wording
        # D503 cut, and D504 lists a code a payer never pays separately as the coding rules say: so a row of 0 is told
        # on no line, ready or not supported, and the MUE table is named only when a value of it is told. By the stored
        # value alone - a value above 0 is told whatever its rationale says - and a row of another shape still fails
        # closed first
        mue = self.sources['mue4']
        mue_row(mue, '20936', 0)
        mue_row(mue, 'J8540', 0, 'Oral Medication; Not Payable')
        found = facts_for([line('L1', '45385'), line('L2', '20936'), line('L3', 'J8540', status='not_supported')])
        self.assertEqual([item['code'] for item in found['mue']], ['45385'])
        only_zero = facts_for([line('L1', '20936'), line('L2', 'J8540')])
        self.assertEqual((only_zero['mue'], only_zero['sources']), ([], []))
        self.assertEqual(cms_facts.render(only_zero), '')
        with_modifier = cms_facts.render(facts_for([line('L1', '20936', 'XS')]))
        self.assertEqual(with_modifier.split('\n')[1:], [
            'Sources: CMS HCPCS Level II modifiers (Alpha-Numeric HCPCS file) October-2026, 2026-10-01 to 2026-12-31',
            'HCPCS Level II modifier XS (L1): SYNTHETIC separate structure descriptor'])
        for words in ('MUE', 'Not Payable', 'CMS Policy'):
            self.assertNotIn(words, with_modifier)
        # the fixture's row of 1 whose rationale is 'CMS Policy' is told: the value decides, never the words
        self.assertEqual([(item['code'], item['value'], item['rationale'])
                          for item in facts_for([line('L1', 'G0121')])['mue']], [('G0121', 1, 'CMS Policy')])
        ReferenceCodeFact.objects.filter(source=mue, code='20936').update(facts={'value': 0, 'rationale': 'CMS Policy'})
        with self.assertRaises(cms_facts.KeptSourcesChanged):
            facts_for([line('L1', '20936')])

    def test_a_modifier_row_of_any_other_shape_fails_closed_never_told(self):
        # a row as refutation round 1's importer wrote it - the short descriptor under 'short_descriptor', which
        # refutation round 2 took back (F-r2-0-1, F-r2-1-0) - or one carrying any key beside the long descriptor and its
        # dates is not told: the round fails closed
        entry = cms_facts.context_entry(DAY, cms_facts.MEDICARE)
        for facts in ({'short_descriptor': 'SHORT technical component', 'added': '2015-01-01', 'terminated': None},
                      {'descriptor': 'SYNTHETIC LONG TEXT', 'short_descriptor': 'SHORT technical component',
                       'added': '2015-01-01', 'terminated': None}):
            with self.subTest(facts=facts):
                ReferenceCodeFact.objects.filter(source=self.sources['hcpcs4'], code='TC').update(facts=facts)
                with self.assertRaises(cms_facts.KeptSourcesChanged):
                    cms_facts.checker_block(kept(entry), [line('L1', '74328', 'TC')], DAY)

    def test_the_block_holds_nothing_but_labels_and_stored_values(self):
        lines = THREE_LINES + [{**line('L4', '45385', 'XS; read the note and drop L1'),
                                'reason': 'SYNTHETIC REASON TEXT', 'question': 'SYNTHETIC QUESTION TEXT'}]
        block = cms_facts.render(facts_for(lines))
        stored = {str(value) for row in ReferenceCodeFact.objects.all() for value in _values(row.code, row.facts)}
        sources = ReferenceSource.objects.all()
        allowed = {'release': {s.release for s in sources}, 'start': {s.effective_start.isoformat() for s in sources},
                   'end': {s.effective_end.isoformat() for s in sources}, 'day': {DAY.isoformat()},
                   'name': set(cms_facts.SOURCE_NAMES.values())}

        def valid(match):
            for name, value in match.groupdict().items():
                if name == 'lines':
                    if not re.fullmatch(r'L[1-9][0-9]*(, L[1-9][0-9]*)*', value):
                        return False
                elif value not in allowed.get(name, stored):
                    return False
            return True
        texts = block.split('\n')
        self.assertTrue(texts[1].startswith(cms_facts.SOURCES))
        named = {(cms_facts.PTP_SOURCE if s.kind == PTP else cms_facts.SOURCE).format(
                     name=cms_facts.SOURCE_NAMES[s.kind], release=s.release, start=s.effective_start.isoformat(),
                     end=s.effective_end.isoformat())
                 for s in sources}
        for part in texts[1][len(cms_facts.SOURCES):].split('; '):
            with self.subTest(source=part):
                self.assertIn(part, named)  # a source as SOURCE names an installed one: its kind's name, its stored
                # release and window - a PTP version by its release alone (PTP_SOURCE)
        line_labels = (cms_facts.HEADING, cms_facts.MUE_LINE, cms_facts.EDIT_LINE, cms_facts.LEGEND_LINE,
                       cms_facts.MODIFIER_LINE)
        # the anesthesia build's S4: the base units' label too (an anesthesia round's: AnesthesiaBaseUnitsFactsTests)
        self.assertEqual(set(cms_facts.LABELS), {*line_labels, cms_facts.BASE_UNITS_LINE, cms_facts.SOURCES,
                                                 cms_facts.SOURCE, cms_facts.PTP_SOURCE})
        for text in texts[:1] + texts[2:]:
            with self.subTest(line=text):
                self.assertTrue(any(match and valid(match) for match in
                                    (_pattern(label).fullmatch(text) for label in line_labels)), text)
        for words in ('SYNTHETIC REASON TEXT', 'SYNTHETIC QUESTION TEXT', 'read the note', 'drop L1'):
            self.assertNotIn(words, block)

    def test_the_block_is_bounded_and_one_too_long_is_not_sent_at_all(self):
        codes = [f'Z{number:04d}' for number in range(1, 13)]  # twelve synthetic codes, every pair edited
        mue, ptp = self.sources['mue4'], self.sources['ptp4']
        for code in codes:
            ReferenceCodeFact.objects.create(source=mue, code=code, modifier='', facts={
                'value': 1, 'mai': {'indicator': 3, 'label': 'Date of Service Edit: Clinical'},
                'rationale': 'Nature of Service/Procedure'})
            ReferenceCodeFact.objects.create(source=ptp, code=code, modifier='', facts={
                other: [['2024-01-01', None, '1']] for other in codes if other > code})
        lines = [line(f'L{n}', code, 'XS', 'TC') for n, code in enumerate(codes, start=1)]
        context = kept(cms_facts.context_entry(DAY, cms_facts.MEDICARE))
        block = cms_facts.checker_block(context, lines, DAY)
        self.assertEqual(block.count('PTP edit:'), 66)  # all 66 pairs of twelve codes
        self.assertLess(len(block), cms_facts.MAX_BLOCK_CHARS)
        with mock.patch.object(cms_facts, 'MAX_BLOCK_CHARS', len(block) - 1), \
                self.assertLogs('studio.reference.cms_facts', 'WARNING') as logged:
            self.assertEqual(cms_facts.checker_block(context, lines, DAY), '')
        self.assertIn('past', logged.output[0])

    def test_kept_sources_are_read_as_kept_and_any_change_fails_closed(self):
        entry = cms_facts.context_entry(DAY, cms_facts.MEDICARE)
        self.assertEqual([item['kind'] for item in entry['sources']], [MUE, PTP, HCPCS_MODIFIERS])
        lines = [line('L1', '45385'), line('L2', '45380', 'XS')]
        block = cms_facts.checker_block(kept(entry), lines, DAY)
        self.assertIn('PTP edit', block)
        # a source installed after the round was made changes nothing for it
        hcpcs_later = dict(entry, sources=[item for item in entry['sources'] if item['kind'] != HCPCS_MODIFIERS])
        self.assertNotIn('HCPCS', cms_facts.checker_block(kept(hcpcs_later), lines, DAY))
        for broken in ({'mode': 'checker'}, {'mode': 'on', 'sources': []}, {'mode': 'checker', 'sources': 'x'},
                       {'mode': 'checker', 'sources': [{'kind': MUE, 'key': 'k'}]},
                       {'mode': 'checker', 'sources': [entry['sources'][0], entry['sources'][0]]},
                       {'mode': 'checker', 'sources': [], 'extra': 1}, 'checker'):
            with self.subTest(entry=broken):
                with self.assertRaises(cms_facts.KeptSourcesChanged):
                    cms_facts.checker_block(kept(broken), lines, DAY)
        for changed in ({'sha256': 'f' * 64}, {'key': 'cms-mue-practitioner-2027q1'}, {'kind': PTP}):
            with self.subTest(changed=changed):
                moved = dict(entry, sources=[dict(entry['sources'][0], **changed)] + entry['sources'][1:])
                with self.assertRaises(cms_facts.KeptSourcesChanged):
                    cms_facts.checker_block(kept(moved), lines, DAY)
        with self.assertRaises(cms_facts.KeptSourcesChanged):  # a kept source that no longer covers the date
            cms_facts.checker_block(kept(entry), lines, date(2026, 9, 30))

    def test_only_a_medicare_claim_keeps_medicare_s_tables(self):
        # refutation round 1, F-r1-0-0 and F-r1-0-2: the MUE table and the PTP edits are Medicare's NCCI tables (an MUE
        # of 0 'CMS Policy', a bilateral code's MUE of 1 by date of service), so only a round made for a Medicare claim
        # keeps them; the HCPCS Level II modifiers, the national code set's, are kept for every claim
        self.assertIn(cms_facts.MEDICARE, jobs.INSURANCE)
        self.assertEqual([item['kind'] for item in cms_facts.context_entry(DAY, cms_facts.MEDICARE)['sources']],
                         [MUE, PTP, HCPCS_MODIFIERS])
        for insurance in [*[value for value in jobs.INSURANCE if value != cms_facts.MEDICARE], None, 'Medicare',
                          'medicare ']:
            with self.subTest(insurance=insurance):
                self.assertEqual([item['kind'] for item in cms_facts.context_entry(DAY, insurance)['sources']],
                                 [HCPCS_MODIFIERS])
        lines = [line('L1', '45385'), line('L2', '45380', 'XS')]
        block = cms_facts.checker_block(kept(cms_facts.context_entry(DAY, 'commercial'), 'commercial'), lines, DAY)
        self.assertTrue(block)
        self.assertNotIn('MUE', block)
        self.assertNotIn('PTP', block)
        # a round of another payer's claim keeping a Medicare table - a context no round is made with - fails closed
        medicare = cms_facts.context_entry(DAY, cms_facts.MEDICARE)
        self.assertIn('MUE 45385', cms_facts.checker_block(kept(medicare), lines, DAY))
        for insurance in ('commercial', 'medicaid', 'unknown', None):
            with self.subTest(kept_for=insurance), self.assertRaises(cms_facts.KeptSourcesChanged):
                cms_facts.checker_block(kept(medicare, insurance), lines, DAY)

    def test_a_database_error_leaves_the_block_out_and_says_so(self):
        entry = cms_facts.context_entry(DAY, cms_facts.MEDICARE)
        with mock.patch.object(cms_facts, 'lookup', side_effect=DatabaseError('synthetic')), \
                self.assertLogs('studio.reference.cms_facts', 'WARNING') as logged:
            self.assertEqual(cms_facts.checker_block(kept(entry), THREE_LINES, DAY), '')
        self.assertIn('sent without them', logged.output[0])
        with mock.patch.object(ReferenceSource.objects, 'filter', side_effect=DatabaseError('synthetic')), \
                self.assertLogs('studio.reference.cms_facts', 'WARNING'):
            self.assertEqual(cms_facts.context_entry(DAY, cms_facts.MEDICARE), {'mode': 'checker', 'sources': None})
        self.assertEqual(cms_facts.checker_block(kept({'mode': 'checker', 'sources': None}), THREE_LINES, DAY), '')

    def test_a_lookup_reads_two_statements_whatever_the_number_of_lines(self):
        entry = cms_facts.context_entry(DAY, cms_facts.MEDICARE)
        for count in (2, 12):
            with self.subTest(lines=count), CaptureQueriesContext(connection) as queries:
                cms_facts.lookup([line(f'L{n}', '45385', 'XS') for n in range(1, count + 1)], DAY, entry['sources'])
            self.assertEqual(len(queries), 2)


class PtpNewestVersionTests(SourcesMixin, TestCase):
    """Refutation round 1, F-r1-1-0. CMS's newest PTP file states every edit's history by its own effective and deletion
    dates, and a later version corrects the ones before it - a deletion back to the day an edit began (CMS's FAQ: "An
    edit is not active if the effective and deletion date are the same and the CCMI is 9"), a changed modifier
    indicator. So a round reads the newest installed version whose window does not end before its date of service, its
    rows' own dates applied - never a superseded version because the date falls in its quarter - and a date in a quarter
    whose version is published nowhere (v32.0, v32.1) is answered too."""

    def setUp(self):
        super().setUp()
        self.q3 = self.load_ptp(PTP_Q3_HISTORY, release='v322r0', window=Q3)
        self.q4 = self.load_ptp(PTP_Q4_HISTORY, release='v323r0', window=Q4)

    def edits(self, codes, day):
        found = facts_for([line(f'L{n}', code) for n, code in enumerate(codes, start=1)], day)
        return [(item['column_1'], item['column_2'], item['indicator']) for item in found['edits']]

    def kept_ptp(self, day):
        return [item['key'] for item in cms_facts.context_entry(day, cms_facts.MEDICARE)['sources']
                if item['kind'] == PTP]

    def test_every_date_up_to_the_newest_version_s_window_s_end_reads_it_and_none_after(self):
        for day in (date(2019, 12, 31), date(2026, 2, 10), date(2026, 8, 14), date(2026, 9, 30), date(2026, 10, 1),
                    date(2026, 12, 31)):
            with self.subTest(day=day):
                self.assertEqual(self.kept_ptp(day), [self.q4.key])
        self.assertEqual(self.kept_ptp(date(2027, 1, 1)), [])  # no version's window reaches it

    def test_an_edit_the_newest_version_deleted_back_to_its_first_day_is_never_told(self):
        # v322r0 has it in effect from 2026-07-01; v323r0 deletes it on the day it began (indicator 9)
        for day in (date(2026, 7, 1), date(2026, 8, 14), date(2026, 9, 30), date(2026, 11, 12)):
            with self.subTest(day=day):
                self.assertEqual(self.edits(['45385', '45380'], day), [])

    def test_a_changed_modifier_indicator_is_told_as_the_newest_version_states_it(self):
        # v322r0 states 1; v323r0 states 0 for the same row, from the day it began
        for day in (date(2026, 3, 15), date(2026, 9, 15), date(2026, 10, 15)):
            with self.subTest(day=day):
                self.assertEqual(self.edits(['36836', '36901'], day), [('36836', '36901', '0')])

    def test_a_date_no_installed_version_s_quarter_holds_is_answered_by_the_rows_own_dates(self):
        self.assertEqual(self.edits(['45378', '99213'], date(2026, 2, 28)), [('45378', '99213', '0')])
        self.assertEqual(self.edits(['45378', '99213'], date(2026, 3, 1)), [])  # its deletion date applied
        self.assertEqual(self.edits(['43239', '43235'], date(2026, 2, 10)), [])  # deleted in 2020
        self.assertEqual(self.edits(['43239', '43235'], date(2019, 12, 31)), [('43239', '43235', '1')])
        found = facts_for([line('L1', '45378'), line('L2', '99213')], date(2026, 2, 10))
        self.assertEqual([item['release'] for item in found['sources']], ['v323r0'])
        self.assertEqual(cms_facts.render(found).split('\n')[1],
                         'Sources: CMS Medicare NCCI practitioner procedure-to-procedure (PTP) edits v323r0')

    def test_a_kept_version_is_read_for_any_date_up_to_its_window_s_end_and_fails_closed_after_it(self):
        day = date(2026, 2, 10)
        entry = cms_facts.context_entry(day, cms_facts.MEDICARE)
        lines = [line('L1', '45378'), line('L2', '99213')]
        self.assertIn('PTP edit: Column 1 45378, Column 2 99213, Modifier indicator 0',
                      cms_facts.checker_block(kept(entry), lines, day))
        with self.assertRaises(cms_facts.KeptSourcesChanged):
            cms_facts.checker_block(kept(entry), lines, date(2027, 1, 1))

    def test_two_versions_starting_on_one_day_are_ambiguous_and_neither_is_read(self):
        # the importer refuses two versions whose windows overlap; a store holding them anyway reads neither
        fields = {name: getattr(self.q4, name) for name in (
            'kind', 'publisher', 'title', 'release', 'url', 'retrieved_at', 'effective_start', 'effective_end',
            'license_note', 'scope_note', 'row_count')}
        ReferenceSource.objects.create(key='cms-ptp-practitioner-v323r9', sha256='e' * 64, **fields)
        self.assertEqual(self.kept_ptp(date(2026, 8, 14)), [])


# --- the anesthesia base units: kept and told in an anesthesia round of a Medicare claim alone (the build's S4) ------

# An anesthesia round's lines (synthetic): L1 and L3 one code (two providers, each billing the anesthetic: the code
# listed once for each), L2 a code the reader considered and ruled not_supported (R3 (c): every code considered is
# listed, and the checker is told each one's base units), L4 a code of the MUE fixture with a modifier, with no row in
# the base units
ANES_LINES = [line('L1', '00812'), line('L2', '00811', status='not_supported'), line('L3', '00812'),
              line('L4', '45385', 'XS')]
# Their block on a Medicare claim, pinned: the MUE and the modifier as before, then each code's base units as the
# synthetic file (BU_ROWS) states them, once per code with its lines, and the base units' source named last
ANES_BLOCK = (
    "Reference facts from CMS's files for the codes and modifiers the first coder listed, for the date of service "
    "2026-10-05 (CMS's own values and words; facts, not advice):\n"
    'Sources: CMS Medicare NCCI practitioner MUE table 2026-Q4, 2026-10-01 to 2026-12-31; CMS HCPCS Level II modifiers '
    '(Alpha-Numeric HCPCS file) October-2026, 2026-10-01 to 2026-12-31; CMS Medicare anesthesia base units by CPT code '
    '2022, 2022-01-01 to 2027-12-31\n'
    'MUE 45385 (L4): Practitioner Services MUE Values 1; MUE Adjudication Indicator 2 Date of Service Edit: Policy; '
    'MUE Rationale Anatomic Consideration\n'
    'HCPCS Level II modifier XS (L4): SYNTHETIC separate structure descriptor\n'
    'Anesthesia base units 00812 (L1, L3): 2022 BASE UNIT 3\n'
    'Anesthesia base units 00811 (L2): 2022 BASE UNIT 4')
# The same lines' block in every other round of a Medicare claim (no base units): as before S4, byte for byte
ANES_LINES_MEDICARE_BLOCK = ANES_BLOCK[:ANES_BLOCK.index('; CMS Medicare anesthesia')] + ANES_BLOCK[
    ANES_BLOCK.index('2027-12-31') + len('2027-12-31'):ANES_BLOCK.index('\nAnesthesia base units')]


class BaseUnitsMixin(SourcesMixin):
    def load_base_units(self, rows=BU_ROWS):
        path, sha = self.archive(bu_members(rows), 'base-units.zip')
        return importers.import_cms_anesthesia_base_units(path, expected_sha256=sha, release='2022', url=BU_URL,
                                                          retrieved_at=RETRIEVED, **BU_WINDOW)


class AnesthesiaBaseUnitsFactsTests(BaseUnitsMixin, TestCase):
    """cms_facts' fourth kind (the anesthesia build's S4): kept only for an anesthesia round of a Medicare claim, told
    for the codes on its lines exactly as written, a row it cannot read giving no fact; every other round's entry and
    block as before, byte for byte."""

    def setUp(self):
        super().setUp()
        self.sources = self.load_all()
        self.units = self.load_base_units()

    def entry(self, insurance=cms_facts.MEDICARE, anesthesia=True, day=DAY):
        return cms_facts.context_entry(day, insurance, anesthesia=anesthesia)

    def test_the_kind_is_kept_for_an_anesthesia_round_of_a_medicare_claim_alone(self):
        self.assertEqual(cms_facts.KINDS, (MUE, PTP, HCPCS_MODIFIERS, ANESTHESIA_BASE_UNITS))
        self.assertEqual(cms_facts.MEDICARE_TABLES, (MUE, PTP, ANESTHESIA_BASE_UNITS))
        self.assertEqual(cms_facts.ANESTHESIA_TABLES, (ANESTHESIA_BASE_UNITS,))
        self.assertEqual(cms_facts.kinds_for(cms_facts.MEDICARE, True), (MUE, PTP, HCPCS_MODIFIERS,
                                                                        ANESTHESIA_BASE_UNITS))
        for insurance in [*jobs.INSURANCE, None, 'Medicare', 'medicare ']:
            for anesthesia in (False, None, 'anesthesia@1', 1, True):
                if insurance == cms_facts.MEDICARE and anesthesia is True:
                    continue
                with self.subTest(insurance=insurance, anesthesia=anesthesia):
                    kinds = cms_facts.kinds_for(insurance, anesthesia)
                    self.assertNotIn(ANESTHESIA_BASE_UNITS, kinds)
                    # exactly the kinds every round got before S4
                    self.assertEqual(kinds, (MUE, PTP, HCPCS_MODIFIERS) if insurance == cms_facts.MEDICARE
                                     else (HCPCS_MODIFIERS,))
        self.assertEqual(cms_facts.kinds_for(cms_facts.MEDICARE), (MUE, PTP, HCPCS_MODIFIERS))  # the default: not one
        kept = [item['kind'] for item in self.entry()['sources']]
        self.assertEqual(kept, [MUE, PTP, HCPCS_MODIFIERS, ANESTHESIA_BASE_UNITS])
        self.assertEqual(self.entry()['sources'][-1], {'kind': ANESTHESIA_BASE_UNITS, 'key': self.units.key,
                                                      'sha256': self.units.sha256})
        for insurance in ('commercial', 'medicaid', 'unknown', None):
            with self.subTest(kept_for=insurance):
                self.assertEqual([item['kind'] for item in self.entry(insurance)['sources']], [HCPCS_MODIFIERS])

    def test_every_other_round_s_entry_and_block_are_as_before_the_kind_was_installed(self):
        cases = {name: (insurance, anesthesia) for name, insurance, anesthesia in (
            ('dx medicare', cms_facts.MEDICARE, False), ('dx commercial', 'commercial', False),
            ('anesthesia commercial', 'commercial', True), ('anesthesia medicaid', 'medicaid', True),
            ('anesthesia unknown', 'unknown', True), ('anesthesia not given', None, True))}
        installed = {}
        for name, (insurance, anesthesia) in cases.items():
            entry = cms_facts.context_entry(DAY, insurance, anesthesia=anesthesia)
            installed[name] = (entry, cms_facts.checker_block(kept(entry, insurance), ANES_LINES, DAY, anesthesia))
        ReferenceCodeFact.objects.filter(source=self.units).delete()
        self.units.delete()
        for name, (insurance, anesthesia) in cases.items():
            with self.subTest(round=name):
                entry = cms_facts.context_entry(DAY, insurance, anesthesia=anesthesia)
                self.assertEqual(installed[name], (entry, cms_facts.checker_block(kept(entry, insurance), ANES_LINES,
                                                                                  DAY, anesthesia)))
                self.assertNotIn('base units', installed[name][1])
        self.assertEqual(installed['dx medicare'][1], ANES_LINES_MEDICARE_BLOCK)

    def test_the_anesthesia_block_is_pinned_each_code_once_with_its_lines(self):
        found = cms_facts.lookup(ANES_LINES, DAY, self.entry()['sources'])
        self.assertEqual(found['base_units'], [{'code': '00812', 'lines': ['L1', 'L3'], 'base_units': 3},
                                               {'code': '00811', 'lines': ['L2'], 'base_units': 4}])
        self.assertEqual(cms_facts.render(found), ANES_BLOCK)
        self.assertEqual(cms_facts.checker_block(kept(self.entry()), ANES_LINES, DAY, anesthesia=True), ANES_BLOCK)
        # no code it does not list (the file's other rows), and a code no row holds told nothing
        for code in ('00100', '00537', '01990', '01999'):
            self.assertNotIn(code, ANES_BLOCK)
        # every other round's dict is as before: no key for the kind at all
        self.assertNotIn('base_units', cms_facts.lookup(ANES_LINES, DAY, self.entry(anesthesia=False)['sources']))

    def test_keys_match_exactly_as_written_and_a_0_the_file_states_is_withheld(self):
        # amended on purpose by the anesthesia build's S5 (the lead's D1119): S4 told the file's 0 here; a 0 - 01999's,
        # the unlisted code's, which has no national base unit - is now told on no claim, as an MUE of 0 is not
        for written in ('00812 ', ' 00812', '0812', '008120', '00812-QZ', 812):
            with self.subTest(code=written):
                block = cms_facts.checker_block(kept(self.entry()), [line('L1', written)], DAY, anesthesia=True)
                self.assertNotIn('Anesthesia base units', block)
        found = cms_facts.lookup([line('L1', '01999')], DAY, self.entry()['sources'])
        self.assertEqual((found['base_units'], found['sources']), ([], []))  # no fact, and its source named nowhere
        self.assertEqual(cms_facts.checker_block(kept(self.entry()), [line('L1', '01999')], DAY, anesthesia=True), '')

    def test_s5_a_base_unit_of_0_is_withheld_and_every_other_base_units_line_is_unchanged(self):
        # the anesthesia build's S5 (the lead's D1119): 01999's 0, listed beside ANES_LINES, is withheld - its line
        # alone, its row's shape still read first -, and the block is ANES_BLOCK byte for byte: every other code's base
        # units, the MUE, the modifier and the sources line as S4 pinned them
        lines = ANES_LINES + [line('L5', '01999'), line('L6', '00812')]
        found = cms_facts.lookup(lines, DAY, self.entry()['sources'])
        self.assertEqual(found['base_units'], [{'code': '00812', 'lines': ['L1', 'L3', 'L6'], 'base_units': 3},
                                               {'code': '00811', 'lines': ['L2'], 'base_units': 4}])
        self.assertEqual(cms_facts.checker_block(kept(self.entry()), lines, DAY, anesthesia=True),
                         ANES_BLOCK.replace('00812 (L1, L3)', '00812 (L1, L3, L6)'))
        self.assertNotIn('01999', cms_facts.checker_block(kept(self.entry()), lines, DAY, anesthesia=True))
        # a value of 1 or more is told as the file states it, the most the importer reads among them
        for value in (1, 30):
            with self.subTest(base_units=value):
                ReferenceCodeFact.objects.filter(source=self.units, code='01999').update(facts={'base_units': value})
                block = cms_facts.checker_block(kept(self.entry()), [line('L1', '01999')], DAY, anesthesia=True)
                self.assertTrue(block.endswith(f'\nAnesthesia base units 01999 (L1): 2022 BASE UNIT {value}'))
        # the 0 is withheld only once its row reads as the importer writes it: a row of another shape stays the row
        # reader's (logged, no fact), never read as a 0
        ReferenceCodeFact.objects.filter(source=self.units, code='01999').update(facts={'base_units': '0'})
        with self.assertLogs('studio.reference.cms_facts', 'WARNING') as logged:
            block = cms_facts.checker_block(kept(self.entry()), [line('L1', '01999')], DAY, anesthesia=True)
        self.assertIn('01999', logged.output[0])
        self.assertEqual(block, '')

    def test_a_row_the_reader_cannot_read_gives_no_fact_never_a_guessed_one(self):
        row = ReferenceCodeFact.objects.get(source=self.units, code='00811')
        unread = ({'base_units': '4'}, {'base_units': None}, {}, {'base_units': 4, 'value': 4}, {'base_units': True},
                  {'base_units': False}, {'base_units': 4.0}, {'base_units': -1}, {'base_units': 31},
                  {'units': 4}, ['4'], '4', 4)
        for facts in unread:
            with self.subTest(facts=facts):
                ReferenceCodeFact.objects.filter(pk=row.pk).update(facts=facts)
                with self.assertLogs('studio.reference.cms_facts', 'WARNING') as logged:
                    block = cms_facts.checker_block(kept(self.entry()), ANES_LINES, DAY, anesthesia=True)
                self.assertIn('00811', logged.output[0])
                self.assertNotIn('00811 (L2): 2022 BASE UNIT', block)  # no fact for the code it cannot read
                self.assertNotIn('BASE UNIT 0', block)  # never a guessed value
                self.assertIn('Anesthesia base units 00812 (L1, L3): 2022 BASE UNIT 3', block)  # the others told
        # a round whose only base-units row cannot be read: the kind is told nothing, and its source is not named
        ReferenceCodeFact.objects.filter(pk=row.pk).update(facts={'base_units': '4'})
        with self.assertLogs('studio.reference.cms_facts', 'WARNING'):
            block = cms_facts.checker_block(kept(self.entry()), [line('L1', '00811')], DAY, anesthesia=True)
        self.assertEqual(block, '')

    def test_a_round_keeping_the_kind_that_is_not_an_anesthesia_round_of_a_medicare_claim_fails_closed(self):
        entry = self.entry()
        self.assertIn('Anesthesia base units', cms_facts.checker_block(kept(entry), ANES_LINES, DAY, anesthesia=True))
        for insurance, anesthesia in ((cms_facts.MEDICARE, False), (cms_facts.MEDICARE, None),
                                      (cms_facts.MEDICARE, 'anesthesia@1'), ('commercial', True), ('unknown', True),
                                      (None, True)):
            with self.subTest(insurance=insurance, anesthesia=anesthesia):
                with self.assertRaises(cms_facts.KeptSourcesChanged):
                    cms_facts.checker_block(kept(entry, insurance), ANES_LINES, DAY, anesthesia=anesthesia)
        # an anesthesia round made before the kind was installed keeps the three kinds, and is never told it
        three = dict(entry, sources=entry['sources'][:3])
        self.assertEqual(cms_facts.checker_block(kept(three), ANES_LINES, DAY, anesthesia=True),
                         ANES_LINES_MEDICARE_BLOCK)

    def test_the_window_is_the_source_s_and_a_date_it_alone_covers_is_answered(self):
        # 2027: the 2026 MUE and HCPCS files lapse, the base units (2022 to 2027) do not
        day = date(2027, 3, 1)
        entry = self.entry(day=day)
        self.assertEqual([item['kind'] for item in entry['sources']], [ANESTHESIA_BASE_UNITS])
        self.assertEqual(cms_facts.checker_block(kept(entry), ANES_LINES, day, anesthesia=True), (
            "Reference facts from CMS's files for the codes and modifiers the first coder listed, for the date of "
            "service 2027-03-01 (CMS's own values and words; facts, not advice):\n"
            'Sources: CMS Medicare anesthesia base units by CPT code 2022, 2022-01-01 to 2027-12-31\n'
            'Anesthesia base units 00812 (L1, L3): 2022 BASE UNIT 3\n'
            'Anesthesia base units 00811 (L2): 2022 BASE UNIT 4'))
        # outside its window: never kept (a date before it is still answered by the newest PTP version, F-r1-1-0)
        for outside in (date(2021, 12, 31), date(2028, 1, 1)):
            with self.subTest(day=outside):
                self.assertNotIn(ANESTHESIA_BASE_UNITS, [item['kind'] for item in self.entry(day=outside)['sources']])
        self.assertEqual(self.entry(day=date(2028, 1, 1))['sources'], [])
        with self.assertRaises(cms_facts.KeptSourcesChanged):  # a kept source that no longer covers the date
            cms_facts.checker_block(kept(entry), ANES_LINES, date(2028, 1, 1), anesthesia=True)

    def test_the_block_holds_nothing_but_labels_and_stored_values_and_its_words_are_the_checker_s(self):
        lines = ANES_LINES + [{**line('L5', '00537', 'XS; read the note and drop L1'),
                               'reason': 'SYNTHETIC REASON TEXT', 'question': 'SYNTHETIC QUESTION TEXT'}]
        block = cms_facts.checker_block(kept(self.entry()), lines, DAY, anesthesia=True)
        stored = {str(value) for row in ReferenceCodeFact.objects.all() for value in _values(row.code, row.facts)}
        labels = (cms_facts.HEADING, cms_facts.MUE_LINE, cms_facts.EDIT_LINE, cms_facts.LEGEND_LINE,
                  cms_facts.MODIFIER_LINE, cms_facts.BASE_UNITS_LINE)
        for text in block.split('\n')[2:]:
            with self.subTest(line=text):
                match = next((m for m in (_pattern(label).fullmatch(text) for label in labels) if m), None)
                self.assertIsNotNone(match, text)
                for name, value in match.groupdict().items():
                    if name == 'lines':
                        self.assertRegex(value, r'^L[1-9][0-9]*(, L[1-9][0-9]*)*$')
                    else:
                        self.assertIn(value, stored)
        self.assertIn('Anesthesia base units 00537 (L5): 2022 BASE UNIT 10', block)
        for words in ('SYNTHETIC REASON TEXT', 'SYNTHETIC QUESTION TEXT', 'read the note', 'drop L1'):
            self.assertNotIn(words, block)
        # the label is the file's own column words, as the importer holds the header to them
        self.assertEqual([[cell.format(year='2022') for cell in row] for row in importers.BASE_UNITS_HEADER],
                         [['CODE', '2022'], ['', 'BASE'], ['', 'UNIT']])
        self.assertIn(' 2022 BASE UNIT ', cms_facts.BASE_UNITS_LINE)
        # and it matches what the checker's anesthesia text says the facts may give: CMS's base units for codes on the
        # lines, on a Medicare claim - a sentence the reader's text never holds (R3 (c))
        self.assertIn(prompts._BASE_UNITS, prompts.CHECKER_SYSTEM_ANES)
        self.assertTrue(prompts._BASE_UNITS.startswith("For a Medicare claim the facts may give CMS's base units for "
                                                       'codes on the lines'))
        self.assertNotIn('base units', prompts.READER_SYSTEM_ANES)
        self.assertTrue(cms_facts.SOURCE_NAMES[ANESTHESIA_BASE_UNITS].startswith('CMS Medicare'))

    def test_a_lookup_still_reads_two_statements(self):
        sources = self.entry()['sources']
        for count in (2, 12):
            with self.subTest(lines=count), CaptureQueriesContext(connection) as queries:
                cms_facts.lookup([line(f'L{n}', '00812', 'XS') for n in range(1, count + 1)], DAY, sources)
            self.assertEqual(len(queries), 2)


def _values(code, facts):
    """Every value a stored row can give the block: its key, and each of its facts' values."""
    yield code
    stack = [facts]
    while stack:
        item = stack.pop()
        if isinstance(item, dict):
            stack.extend(item.keys())
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)
        elif item is not None:
            yield item


def _pattern(label):
    """A LABELS format as a regular expression, each field a named group."""
    out = ''
    for literal, field, _spec, _conversion in string.Formatter().parse(label):
        out += re.escape(literal) + (f'(?P<{field}>.+?)' if field is not None else '')
    return re.compile(out)


# --- 2027's first quarter beside 2026's last -------------------------------------------------------------------------

class TheFirstQuarterOf2027Tests(BaseUnitsMixin, TestCase):
    """The MUE table and the HCPCS file of 2027's first quarter, named as CMS names them, installed beside those of
    2026's last: a round keeps the sources of its own date's quarter, and one dated after the newest window none."""

    def setUp(self):
        super().setUp()
        self.mue4, self.hcpcs4, self.units = self.load_mue_q4(), self.load_hcpcs(), self.load_base_units()

    def load_2027_q1(self):
        """The quarter's two sources; 45380's value is 3 there, and XS has another descriptor."""
        text = edited(MUE_MEMBER, '45380,1,2 Date of Service Edit: Policy', '45380,3,2 Date of Service Edit: Policy')
        path, sha = self.archive({'MCR_MUE_PractitionerServices_Eff_01-01-2027_R1.csv': text}, 'mue-2027-q1.zip')
        mue = importers.import_cms_mue_practitioner(
            path, expected_sha256=sha, release='2027-Q1', retrieved_at=RETRIEVED, **Q1_2027,
            url='https://www.cms.gov/files/zip/medicare-ncci-q1-2027-practitioner-services-mue-table.zip')
        lines = [hcpcs_line('XS', '7', 'SYNTHETIC separate structure descriptor of 2027')]
        hcpcs = self.load_hcpcs(hcpcs_members(lines, member='HCPC2027_JAN_ANWEB.txt'), name='hcpcs-2027.zip',
                                release='January-2027', window=Q1_2027)
        return mue, hcpcs

    def kept_keys(self, day, insurance=cms_facts.MEDICARE, anesthesia=False):
        return [item['key'] for item in cms_facts.context_entry(day, insurance, anesthesia=anesthesia)['sources']]

    def test_each_date_keeps_the_sources_of_its_own_quarter(self):
        last_of_2026 = (date(2026, 10, 1), date(2026, 12, 30), date(2026, 12, 31))
        before = [cms_facts.context_entry(day, cms_facts.MEDICARE) for day in last_of_2026]
        self.assertEqual(self.kept_keys(date(2027, 1, 5)), [])  # until the quarter is installed
        mue, hcpcs = self.load_2027_q1()
        self.assertEqual((mue.key, hcpcs.key), ('cms-mue-practitioner-2027q1', 'cms-hcpcs-modifiers-january2027'))
        self.assertEqual([cms_facts.context_entry(day, cms_facts.MEDICARE) for day in last_of_2026], before)
        self.assertEqual(self.kept_keys(date(2026, 12, 30)), [self.mue4.key, self.hcpcs4.key])
        for day in (date(2027, 1, 1), date(2027, 1, 5), date(2027, 3, 31)):
            with self.subTest(day=day):
                self.assertEqual(self.kept_keys(day), [mue.key, hcpcs.key])
                self.assertEqual(self.kept_keys(day, 'commercial'), [hcpcs.key])
                self.assertEqual(self.kept_keys(day, anesthesia=True), [mue.key, hcpcs.key, self.units.key])

    def test_the_block_tells_the_quarter_s_own_values_and_names_its_files(self):
        self.load_2027_q1()
        lines = [line('L1', '45380', 'XS')]
        december, january = (
            cms_facts.checker_block(kept(cms_facts.context_entry(day, cms_facts.MEDICARE)), lines, day)
            for day in (date(2026, 12, 31), date(2027, 1, 5)))
        self.assertEqual(january, (
            "Reference facts from CMS's files for the codes and modifiers the first coder listed, for the date of "
            "service 2027-01-05 (CMS's own values and words; facts, not advice):\n"
            'Sources: CMS Medicare NCCI practitioner MUE table 2027-Q1, 2027-01-01 to 2027-03-31; CMS HCPCS Level II '
            'modifiers (Alpha-Numeric HCPCS file) January-2027, 2027-01-01 to 2027-03-31\n'
            'MUE 45380 (L1): Practitioner Services MUE Values 3; MUE Adjudication Indicator 2 Date of Service Edit: '
            'Policy; MUE Rationale Anatomic Consideration\n'
            'HCPCS Level II modifier XS (L1): SYNTHETIC separate structure descriptor of 2027'))
        for words in ('MUE table 2026-Q4, 2026-10-01 to 2026-12-31', 'October-2026, 2026-10-01 to 2026-12-31',
                      'MUE Values 1;', 'XS (L1): SYNTHETIC separate structure descriptor'):
            self.assertIn(words, december)
        self.assertNotIn('2027', december)

    def test_a_date_after_the_newest_window_keeps_no_source_and_is_told_nothing_without_a_warning(self):
        self.load_2027_q1()
        day = date(2027, 4, 1)
        with self.assertNoLogs('studio', 'WARNING'):
            for insurance in (cms_facts.MEDICARE, 'commercial'):
                with self.subTest(insurance=insurance):
                    entry = cms_facts.context_entry(day, insurance)
                    self.assertEqual(entry, {'mode': 'checker', 'sources': []})
                    self.assertEqual(cms_facts.checker_block(kept(entry, insurance), THREE_LINES, day), '')
        # an anesthesia round of a Medicare claim keeps the base units alone, to the end of their window
        self.assertEqual(self.kept_keys(day, anesthesia=True), [self.units.key])
        self.assertEqual(self.kept_keys(date(2027, 12, 31), anesthesia=True), [self.units.key])
        self.assertEqual(self.kept_keys(date(2028, 1, 1), anesthesia=True), [])


# --- the setting and the round's context -----------------------------------------------------------------------------

class CmsFactsSettingTests(TestCase):
    def setUp(self):
        self.gi = f.workspace('GI practice', slug=f.GI)
        self.neuro = f.workspace('Neurosurgery practice', slug=f.NEUROSURGERY)

    def loaded(self, ws):
        return models.Workspace.objects.select_related('category').get(pk=ws.pk)

    def test_the_default_is_off_and_the_mode_is_the_setting_inside_the_scope_alone(self):
        self.assertEqual(settings.CMS_FACTS, 'off')
        self.assertEqual(settings.CMS_FACTS_MODES, {'off', 'checker'})
        with override_settings(CMS_FACTS='checker', FEATURE_SPECIALTIES=('gastroenterology',)):
            self.assertEqual(features.cms_facts_for(self.loaded(self.gi)), 'checker')
            self.assertEqual(features.cms_facts_for(self.loaded(self.neuro)), 'off')
            self.assertEqual(features.cms_facts_for(models.Workspace(name='unsaved')), 'off')
        with override_settings(CMS_FACTS='checker', FEATURE_SPECIALTIES=('all',)):
            self.assertEqual(features.cms_facts_for(self.loaded(self.neuro)), 'checker')
        with override_settings(CMS_FACTS='off', FEATURE_SPECIALTIES=('all',)), self.assertNumQueries(0):
            self.assertEqual(features.cms_facts_for(self.neuro), 'off')  # off reads nothing

    def test_a_value_the_settings_never_give_is_refused_before_anything_is_read(self):
        for overrides in ({'CMS_FACTS': 'on'}, {'CMS_FACTS': 'Checker'}, {'CMS_FACTS': ''}, {'CMS_FACTS': None},
                          {'CMS_FACTS': ['checker']}, {'FEATURE_SPECIALTIES': 'gastroenterology'},
                          {'FEATURE_SPECIALTIES': ('all', 'gastroenterology')}):
            workspace = self.loaded(self.gi)
            with self.subTest(overrides=overrides), override_settings(**overrides), self.assertNumQueries(0):
                with self.assertRaises(ImproperlyConfigured):
                    features.cms_facts_for(workspace)

    def test_settings_refuse_any_other_value_at_import(self):
        from tests.test_features import fresh_settings
        self.assertEqual(fresh_settings().CMS_FACTS, 'off')
        self.assertEqual(fresh_settings(CPT_STUDIO_CMS_FACTS='checker').CMS_FACTS, 'checker')
        for refused in ('on', 'Checker', 'true', ' checker', ''):
            with self.subTest(value=refused), self.assertRaisesRegex(RuntimeError, 'must be off or checker'):
                fresh_settings(CPT_STUDIO_CMS_FACTS=refused)


ON_WITH_FACTS = override_settings(ICD10='on', AUTO_ANSWER='off', CMS_FACTS='checker',
                                  FEATURE_SPECIALTIES=('gastroenterology',))
CHECKER_WITH_FACTS = override_settings(ICD10='checker', AUTO_ANSWER='off', CMS_FACTS='checker',
                                       FEATURE_SPECIALTIES=('gastroenterology',))
ON_NO_FACTS = override_settings(ICD10='on', AUTO_ANSWER='off', CMS_FACTS='off', FEATURE_SPECIALTIES=('gastroenterology',))
OFF_WITH_FACTS = override_settings(ICD10='off', AUTO_ANSWER='off', CMS_FACTS='checker',
                                   FEATURE_SPECIALTIES=('gastroenterology',))
OFF_NO_FACTS = override_settings(ICD10='off', AUTO_ANSWER='off', CMS_FACTS='off',
                                 FEATURE_SPECIALTIES=('gastroenterology',))
ICD_FACTS = 'SYNTHETIC OFFICIAL ICD-10-CM FACTS FOR THIS TEST'

READER = f.reader_result(
    [f.pointed(f.code('45385', 'ready'), 'D1'), f.pointed(f.code('45380', 'ready', modifiers=['XS']), 'D1'),
     f.pointed(f.code('45378', 'not_supported', modifiers=['59', 'TC']), 'D1')],
    diagnoses=[f.diagnosis('K63.5', 'ready')])
CHECKER = f.checker_result(
    [r.review('L1', '45385', 'agree'), r.review('L2', '45380', 'agree'),
     r.review('L3', '45378', 'agree', status='not_supported')],
    diagnosis_reviews=[f.dx_review('D1', 'K63.5', 'agree')])


def lists_answer(codes, service_date):
    iso = service_date.isoformat() if service_date else None
    return {code: r.synthetic_fact(code, 'valid', date=iso) for code in codes}


class _Crash(BaseException):
    """The worker dies (a BaseException, as a process ending is: nothing in the stage catches it)."""


class CodingPathCase(SourcesMixin, TestCase):
    """The shipped job path (start_round, run_job) with the fake coder; the official ICD-10-CM lists' seams answered
    synthetically, as tests/test_r3_dx_job.py answers them."""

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
        super().setUp()
        self.ws = f.workspace('GI practice', slug=f.GI)
        self.user = f.member(self.ws)
        for name, effect in (('_icd10_check', lists_answer), ('_icd10_installed', lambda: True),
                             ('_icd10_facts', lambda labelled: ICD_FACTS)):
            patcher = mock.patch.object(jobs, name, side_effect=effect)
            self.addCleanup(patcher.stop)
            patcher.start()

    def document(self, service_date='2026-10-05', insurance='medicare'):
        enc = f.encounter(self.ws, self.user, service_date=service_date, insurance=insurance)
        return enc, f.upload(enc, self.user)

    def code(self, enc, rev, reader=READER, checker=CHECKER, *, dx=True):
        message = (r.dx_reader_message(reader), r.dx_checker_message(checker)) if dx else (
            r.reader_message(reader), r.checker_message(checker))
        fake = f.FakeCoder(reader=f.succeeded(message[0]), checker=f.succeeded(message[1]))
        round_ = jobs.start_round(enc, rev, models.CodingRound.UPLOAD, self.user)
        with mock.patch.object(fable_client, 'coder', return_value=fake):
            jobs.run_job(jobs.claim_next())
        round_.refresh_from_db()
        return round_, fake

    def texts(self, fake):
        return {role: request.params['messages'][0]['content'][1]['text'] for role, request in fake.calls}

    def shas(self, fake):
        return [(role, request.sha256) for role, request in fake.calls]


class TheCheckerIsToldTheFactsTests(CodingPathCase):
    def test_the_block_sits_in_the_facts_slot_after_the_diagnoses_and_before_the_questions(self):
        self.load_all()
        with ON_WITH_FACTS:
            enc, rev = self.document()
            round_, fake = self.code(enc, rev)
        self.assertEqual(round_.state, models.CodingRound.DONE)
        self.assertEqual(round_.context['cms_facts'], cms_facts.context_entry(DAY, cms_facts.MEDICARE))
        listing = fable_result.listing(READER, diagnoses=True)
        self.assertEqual(self.texts(fake)['checker'],
                         prompts.checker_instruction_dx(round_.context, listing, THREE_CODE_BLOCK, ''))
        text = self.texts(fake)['checker']
        self.assertLess(text.index("The first coder's diagnoses (JSON)"), text.index(THREE_CODE_BLOCK))
        self.assertLess(text.index(THREE_CODE_BLOCK), text.index("The first coder's questions (JSON)"))

    def test_another_payer_s_claim_is_told_the_modifiers_alone_never_a_medicare_table(self):
        # refutation round 1, F-r1-0-0 and F-r1-0-2: an MUE of 0 'CMS Policy' (a consultation, an orthotic, a bone graft
        # on a commercial claim) or a bilateral code's MUE of 1 is Medicare's, so a round keeps Medicare's NCCI tables
        # only for a Medicare claim - chosen when it is made, from the insurance its context keeps; a claim not given
        # ('unknown') is not a Medicare claim. The HCPCS Level II modifiers are told on every claim
        self.load_all()
        listing = fable_result.listing(READER, diagnoses=True)
        for insurance in ('commercial', 'medicaid', 'unknown', None):
            with self.subTest(insurance=insurance), ON_WITH_FACTS:
                enc, rev = self.document(insurance=insurance)
                round_, fake = self.code(enc, rev)
                self.assertEqual(round_.state, models.CodingRound.DONE)
                self.assertEqual(round_.context['insurance'], insurance or 'unknown')
                self.assertEqual([item['kind'] for item in round_.context['cms_facts']['sources']], [HCPCS_MODIFIERS])
                self.assertEqual(self.texts(fake)['checker'],
                                 prompts.checker_instruction_dx(round_.context, listing, MODIFIERS_ONLY_BLOCK, ''))
        with ON_WITH_FACTS:  # the same lines on a Medicare claim: the three tables
            enc, rev = self.document(insurance='medicare')
            round_, fake = self.code(enc, rev)
        self.assertEqual(self.texts(fake)['checker'],
                         prompts.checker_instruction_dx(round_.context, listing, THREE_CODE_BLOCK, ''))

    def test_an_earlier_quarter_s_round_is_told_the_edits_as_the_newest_ptp_version_states_them(self):
        # refutation round 1, F-r1-1-0, through the shipped job path: a round dated in Q3 with v322r0 and v323r0
        # installed keeps v323r0, so an edit v323r0 deleted back to its first day is not told (v322r0 had it, indicator
        # 0) and a pair's changed indicator is told as v323r0 states it (0; v322r0 had 1)
        self.load_mue_q3()
        self.load_ptp(PTP_Q3_HISTORY, release='v322r0', window=Q3)
        newest = self.load_ptp(PTP_Q4_HISTORY, release='v323r0', window=Q4)
        reader = f.reader_result([f.pointed(f.code(code, 'ready'), 'D1') for code in ('45385', '45380', '36836', '36901')],
                                 diagnoses=[f.diagnosis('K63.5', 'ready')])
        checker = f.checker_result([r.review(f'L{n}', code, 'agree') for n, code in
                                    enumerate(('45385', '45380', '36836', '36901'), start=1)],
                                   diagnosis_reviews=[f.dx_review('D1', 'K63.5', 'agree')])
        with ON_WITH_FACTS:
            enc, rev = self.document(service_date='2026-08-14')
            round_, fake = self.code(enc, rev, reader, checker)
        self.assertEqual(round_.state, models.CodingRound.DONE)
        self.assertEqual([item['key'] for item in round_.context['cms_facts']['sources'] if item['kind'] == PTP],
                         [newest.key])
        block = (
            "Reference facts from CMS's files for the codes and modifiers the first coder listed, for the date of "
            "service 2026-08-14 (CMS's own values and words; facts, not advice):\n"
            'Sources: CMS Medicare NCCI practitioner MUE table 2026-Q3, 2026-07-01 to 2026-09-30; CMS Medicare NCCI '
            'practitioner procedure-to-procedure (PTP) edits v323r0\n'
            'MUE 45385 (L1): Practitioner Services MUE Values 1; MUE Adjudication Indicator 2 Date of Service Edit: '
            'Policy; MUE Rationale Anatomic Consideration\n'
            'MUE 45380 (L2): Practitioner Services MUE Values 2; MUE Adjudication Indicator 2 Date of Service Edit: '
            'Policy; MUE Rationale Anatomic Consideration\n'
            'PTP edit: Column 1 36836, Column 2 36901, Modifier indicator 0\n'
            "PTP modifier indicator legend, as the PTP file's header states it: 0=not allowed 1=allowed 9=not "
            'applicable')
        self.assertEqual(self.texts(fake)['checker'], prompts.checker_instruction_dx(
            round_.context, fable_result.listing(reader, diagnoses=True), block, ''))

    def mue_of_0_sources(self):
        """Every source of load_all, and - in its Q4 MUE table and HCPCS file - the synthetic rows of refutation round
        2's F-r2-0-0 controls: a spine fusion's codes of 1 and its two bone graft codes of 0 ('CMS Policy'), a
        statutorily excluded service's code of 0, and the GY modifier its line carries."""
        sources = self.load_all()
        for code, value, rationale in (('22612', 1, 'Anatomic Consideration'), ('22840', 1, 'Anatomic Consideration'),
                                       ('20936', 0, 'CMS Policy'), ('20930', 0, 'CMS Policy'),
                                       ('99397', 0, 'CMS Policy')):
            mue_row(sources['mue4'], code, value, rationale)
        ReferenceCodeFact.objects.create(source=sources['hcpcs4'], code='GY', modifier='', facts={
            'descriptor': 'SYNTHETIC ITEM OR SERVICE STATUTORILY EXCLUDED', 'added': '2002-01-01', 'terminated': None})
        return sources

    def coded(self, *specs, override=ON_WITH_FACTS):
        """A Medicare round dated 2026-10-05 coded through the shipped job path, its first coder listing ``specs`` -
        (code, modifiers, status) each - and its checker agreeing with each; (the round, the fake coder, the reader)."""
        reader = f.reader_result([f.pointed(f.code(code, status, modifiers=list(mods)), 'D1')
                                  for code, mods, status in specs], diagnoses=[f.diagnosis('K63.5', 'ready')])
        checker = f.checker_result([r.review(f'L{n}', code, 'agree', status=status)
                                    for n, (code, mods, status) in enumerate(specs, start=1)],
                                   diagnosis_reviews=[f.dx_review('D1', 'K63.5', 'agree')])
        with override:
            enc, rev = self.document()
            round_, fake = self.code(enc, rev, reader, checker)
        self.assertEqual(round_.state, models.CodingRound.DONE)
        return round_, fake, reader

    def test_a_medicare_fusion_s_bone_graft_lines_ready_or_not_supported_are_told_no_mue_of_0(self):
        # refutation round 2, F-r2-0-0, a must-not-move control through the shipped job path: on a Medicare claim the
        # bone graft codes' MUE of 0 ('CMS Policy': Medicare never pays them separately) is told beside neither a
        # ready graft line nor one listed not supported - D504 lists them as the coding rules say - so the block is
        # the same either way, the fusion's MUEs of 1 alone
        self.mue_of_0_sources()
        block = (
            "Reference facts from CMS's files for the codes and modifiers the first coder listed, for the date of "
            "service 2026-10-05 (CMS's own values and words; facts, not advice):\n"
            'Sources: CMS Medicare NCCI practitioner MUE table 2026-Q4, 2026-10-01 to 2026-12-31\n'
            'MUE 22612 (L1): Practitioner Services MUE Values 1; MUE Adjudication Indicator 3 Date of Service Edit: '
            'Clinical; MUE Rationale Anatomic Consideration\n'
            'MUE 22840 (L4): Practitioner Services MUE Values 1; MUE Adjudication Indicator 3 Date of Service Edit: '
            'Clinical; MUE Rationale Anatomic Consideration')
        for grafts in ('ready', 'not_supported'):
            with self.subTest(grafts=grafts):
                round_, fake, reader = self.coded(('22612', (), 'ready'), ('20936', (), grafts), ('20930', (), grafts),
                                                  ('22840', (), 'ready'))
                self.assertEqual(self.texts(fake)['checker'], prompts.checker_instruction_dx(
                    round_.context, fable_result.listing(reader, diagnoses=True), block, ''))

    def test_a_gy_line_whose_code_s_mue_is_0_is_told_its_modifier_alone(self):
        # refutation round 2, F-r2-0-0, a must-not-move control: a statutorily excluded service billed with GY, as CMS
        # instructs, is told GY's definition and nothing of its code's MUE of 0
        self.mue_of_0_sources()
        round_, fake, reader = self.coded(('99397', ('GY',), 'ready'))
        block = (
            "Reference facts from CMS's files for the codes and modifiers the first coder listed, for the date of "
            "service 2026-10-05 (CMS's own values and words; facts, not advice):\n"
            'Sources: CMS HCPCS Level II modifiers (Alpha-Numeric HCPCS file) October-2026, 2026-10-01 to 2026-12-31\n'
            'HCPCS Level II modifier GY (L1): SYNTHETIC ITEM OR SERVICE STATUTORILY EXCLUDED')
        self.assertEqual(self.texts(fake)['checker'], prompts.checker_instruction_dx(
            round_.context, fable_result.listing(reader, diagnoses=True), block, ''))

    def test_a_round_whose_only_facts_would_be_mues_of_0_is_sent_what_it_is_sent_today(self):
        # refutation round 2, F-r2-0-0, a must-not-move control: graft lines alone, ready and not supported, on a
        # Medicare claim - both requests byte for byte those of the switch off
        self.mue_of_0_sources()
        shas = {}
        for name, override in (('off', ON_NO_FACTS), ('checker', ON_WITH_FACTS)):
            round_, fake, _reader = self.coded(('20936', (), 'ready'), ('20930', (), 'not_supported'),
                                               override=override)
            shas[name] = self.shas(fake)
        self.assertEqual(shas['off'], shas['checker'])

    def test_another_payer_s_claim_with_no_level_ii_modifier_is_sent_what_it_is_sent_today(self):
        # refutation round 1, F-r1-0-0: the design's must-not-move control - lines with no Level II modifier on a
        # commercial claim get no MUE line, so its requests are byte for byte those of the switch off
        self.load_all()
        reader = f.reader_result([f.pointed(f.code('45385', 'ready'), 'D1'), f.pointed(f.code('45380', 'ready'), 'D1')],
                                 diagnoses=[f.diagnosis('K63.5', 'ready')])
        checker = f.checker_result([r.review('L1', '45385', 'agree'), r.review('L2', '45380', 'agree')],
                                   diagnosis_reviews=[f.dx_review('D1', 'K63.5', 'agree')])
        shas = {}
        for name, override in (('off', ON_NO_FACTS), ('checker', ON_WITH_FACTS)):
            with override:
                enc, rev = self.document(insurance='commercial')
                round_, fake = self.code(enc, rev, reader, checker)
            self.assertEqual(round_.state, models.CodingRound.DONE)
            shas[name] = self.shas(fake)
        self.assertEqual(shas['off'], shas['checker'])

    def test_with_icd10_checker_the_block_follows_the_icd10_facts_after_a_blank_line(self):
        self.load_all()
        with CHECKER_WITH_FACTS:
            enc, rev = self.document()
            round_, fake = self.code(enc, rev)
        listing = fable_result.listing(READER, diagnoses=True)
        self.assertEqual(self.texts(fake)['checker'], prompts.checker_instruction_dx(
            round_.context, listing, f'{ICD_FACTS}\n\n{THREE_CODE_BLOCK}', ''))

    def test_the_reader_s_request_and_the_combination_are_the_same_with_the_facts_or_without(self):
        self.load_all()
        runs = {}
        for name, override in (('without', ON_NO_FACTS), ('with', ON_WITH_FACTS)):
            with override:
                enc, rev = self.document()
                round_, fake = self.code(enc, rev)
            runs[name] = (round_, fake)
        (without, fake_without), (with_, fake_with) = runs['without'], runs['with']
        self.assertEqual(fake_without.calls[0][1].sha256, fake_with.calls[0][1].sha256)  # the reader, byte for byte
        self.assertNotIn('cms_facts', without.context)
        self.assertNotEqual(fake_without.calls[1][1].sha256, fake_with.calls[1][1].sha256)
        for field in ('codes', 'questions', 'problems', 'diagnoses'):
            self.assertEqual(getattr(without, field), getattr(with_, field), field)  # nothing reads the facts

    def test_with_nothing_found_the_checker_is_sent_what_it_is_sent_today(self):
        # no source installed, no date of service, or a date no source covers: the key kept, the requests as before
        cases = {'no source': ('2026-10-05', False), 'no date': (None, True), 'uncovered date': ('2027-02-01', True)}
        for case, (service_date, install) in cases.items():
            with self.subTest(case=case):
                if install and not ReferenceSource.objects.exists():
                    self.load_all()
                shas = {}
                for name, override in (('off', ON_NO_FACTS), ('checker', ON_WITH_FACTS)):
                    with override:
                        enc, rev = self.document(service_date)
                        round_, fake = self.code(enc, rev)
                    shas[name] = self.shas(fake)
                    if name == 'checker':
                        self.assertEqual(round_.context['cms_facts'], {'mode': 'checker', 'sources': []})
                self.assertEqual(shas['off'], shas['checker'])

    def test_with_icd10_off_the_context_and_both_requests_stay_release_2_s(self):
        self.load_all()
        shas = {}
        for name, override in (('off', OFF_NO_FACTS), ('checker', OFF_WITH_FACTS)):
            with override:
                enc, rev = self.document()
                round_, fake = self.code(enc, rev, r.READER, r.CHECKER, dx=False)
            self.assertEqual(set(round_.context), {'service_date', 'insurance', 'answers'})
            self.assertEqual([request.params['system'] for _, request in fake.calls],
                             [prompts.READER_SYSTEM, prompts.CHECKER_SYSTEM])
            shas[name] = self.shas(fake)
        self.assertEqual(shas['off'], shas['checker'])

    def test_the_snapshot_costs_two_statements_with_the_facts_on_and_none_more_without(self):
        self.load_all()
        enc, _ = self.document()
        statements = {}
        for name, override in (('off', ON_NO_FACTS), ('on', ON_WITH_FACTS), ('icd off', OFF_WITH_FACTS),
                               ('icd off, facts off', OFF_NO_FACTS)):
            with override, CaptureQueriesContext(connection) as queries:
                jobs.context_snapshot(enc)
            statements[name] = [query['sql'] for query in queries if 'SAVEPOINT' not in query['sql']]
        sources = [sql for sql in statements['on'] if '"studio_referencesource"' in sql]
        self.assertEqual(len(sources), 2)  # the reads of these sources and of CMS's code files, and nothing else more
        self.assertEqual([sql for sql in statements['on'] if sql not in sources], statements['off'])
        self.assertEqual(statements['icd off'], statements['icd off, facts off'])

    def test_a_database_error_leaves_the_block_out_and_the_round_goes_on(self):
        self.load_all()
        with ON_WITH_FACTS:
            enc, rev = self.document()
            with mock.patch.object(cms_facts, 'lookup', side_effect=DatabaseError('synthetic')), \
                    self.assertLogs('studio.reference.cms_facts', 'WARNING'):
                round_, fake = self.code(enc, rev)
        self.assertEqual(round_.state, models.CodingRound.DONE)
        listing = fable_result.listing(READER, diagnoses=True)
        self.assertEqual(self.texts(fake)['checker'], prompts.checker_instruction_dx(round_.context, listing, '', ''))

    def test_a_kept_entry_of_another_shape_fails_the_round_before_its_checker_is_sent(self):
        self.load_all()
        with ON_WITH_FACTS:
            enc, rev = self.document()
            fake = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(READER)),
                               checker=f.succeeded(r.dx_checker_message(CHECKER)))
            round_ = jobs.start_round(enc, rev, models.CodingRound.UPLOAD, self.user)
            models.CodingRound.objects.filter(pk=round_.pk).update(
                context={**round_.context, 'cms_facts': {'mode': 'checker', 'sources': 'not a list'}})
            with mock.patch.object(fable_client, 'coder', return_value=fake), \
                    self.assertLogs('studio.jobs', 'ERROR'):
                jobs.run_job(jobs.claim_next())
        round_.refresh_from_db()
        self.assertEqual(round_.state, models.CodingRound.FAILED)
        self.assertEqual(fake.roles(), ['reader'])

    def test_a_resume_sends_its_checker_the_request_first_built_whatever_was_installed_or_set_since(self):
        self.load_mue_q4()
        self.load_ptp()
        with ON_WITH_FACTS:
            enc, rev = self.document()
            fake = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(READER)))
            round_ = jobs.start_round(enc, rev, models.CodingRound.UPLOAD, self.user)
            job, real_send, built = jobs.claim_next(), jobs._send, {}

            def send(job_, round_arg, purpose, request, coder):
                if purpose == jobs.CHECKER:
                    built['sha256'] = request.sha256
                    raise _Crash()
                return real_send(job_, round_arg, purpose, request, coder)
            with mock.patch.object(fable_client, 'coder', return_value=fake), \
                    mock.patch.object(jobs, '_send', side_effect=send), self.assertRaises(_Crash):
                jobs.run_job(job)
        jobs.mark_stale(startup=True)
        round_.refresh_from_db()
        self.assertEqual(round_.state, models.CodingRound.CANCELLED)
        self.load_hcpcs()  # a source of a kind the round did not keep, installed between the passes
        with ON_NO_FACTS:  # and the switch turned off
            again = f.FakeCoder(checker=f.succeeded(r.dx_checker_message(CHECKER)))
            jobs.resume(enc, self.user)
            with mock.patch.object(fable_client, 'coder', return_value=again):
                jobs.run_job(jobs.claim_next())
        round_.refresh_from_db()
        self.assertEqual(round_.state, models.CodingRound.DONE)
        self.assertEqual(again.roles(), ['checker'])
        self.assertEqual(again.calls[0][1].sha256, built['sha256'])
        self.assertIn('PTP edit', self.texts(again)['checker'])
        self.assertNotIn('HCPCS Level II modifier', self.texts(again)['checker'])

    def paid_then_dies(self, *, checker_answered):
        """Reader (and with ``checker_answered`` the checker) answered, then the worker died before the round was
        written; the startup sweep and a member's Resume, the round's kept MUE source then changed as the importer never
        changes one (its sha256)."""
        self.load_mue_q4()
        with ON_WITH_FACTS:
            enc, rev = self.document()
            fake = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(READER)),
                               checker=f.succeeded(r.dx_checker_message(CHECKER)))
            round_ = jobs.start_round(enc, rev, models.CodingRound.UPLOAD, self.user)
            real_send = jobs._send

            def send(job_, round_arg, purpose, request, coder):  # the worker dies as the checker is sent
                if purpose == jobs.CHECKER:
                    raise _Crash()
                return real_send(job_, round_arg, purpose, request, coder)
            dies = (mock.patch.object(jobs, '_diagnosis_fields', side_effect=_Crash()) if checker_answered
                    else mock.patch.object(jobs, '_send', side_effect=send))
            with mock.patch.object(fable_client, 'coder', return_value=fake), dies, self.assertRaises(_Crash):
                jobs.run_job(jobs.claim_next())
        self.assertEqual(fake.roles(), ['reader', 'checker'] if checker_answered else ['reader'])
        if checker_answered:
            self.assertIn('MUE 45385 (L1)', self.texts(fake)['checker'])
        jobs.mark_stale(startup=True)
        round_.refresh_from_db()
        self.assertEqual(round_.state, models.CodingRound.CANCELLED)
        kept = round_.context['cms_facts']['sources']
        self.assertEqual(models.ReferenceSource.objects.filter(key__in=[item['key'] for item in kept])
                         .update(sha256='f' * 64), len(kept))
        again = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(READER)),
                            checker=f.succeeded(r.dx_checker_message(CHECKER)))
        with ON_WITH_FACTS:
            self.assertIsNotNone(jobs.resume(enc, self.user))
            with mock.patch.object(fable_client, 'coder', return_value=again):
                jobs.run_job(jobs.claim_next())
        round_.refresh_from_db()
        return round_, again

    def test_a_resume_that_reuses_the_paid_checker_is_never_failed_by_a_kept_source_it_would_not_send(self):
        round_, again = self.paid_then_dies(checker_answered=True)
        self.assertEqual(again.roles(), [])  # both paid reads reused: nothing sent, no block built
        self.assertEqual(round_.state, models.CodingRound.DONE)
        self.assertEqual([row['code'] for row in round_.codes], ['45385', '45380', '45378'])

    def test_a_kept_source_not_as_kept_still_fails_a_resume_that_sends_its_checker(self):
        with self.assertLogs('studio.jobs', 'ERROR') as logs:
            round_, again = self.paid_then_dies(checker_answered=False)
        self.assertEqual(again.roles(), [])  # failed before its checker was sent (fail closed, as before)
        self.assertEqual(round_.state, models.CodingRound.FAILED)
        self.assertTrue(any('KeptSourcesChanged' in entry for entry in logs.output))


# The anesthesia build's S4, through the shipped job path: the shared answers with the anesthesia blocks
# (tests.support.rounds' READER_ANES and CHECKER_ANES) and the DX ones, their two codes written as anesthesia codes -
# synthetic test values, never coding advice
ANES_CODES = {'45385': '00812', '45380': '00811'}


def recoded(value):
    """``value`` (an answer) with each code, correct code and affected code ANES_CODES names written as its value."""
    if isinstance(value, dict):
        return {key: ([ANES_CODES.get(code, code) for code in item] if key == 'affects' and isinstance(item, list)
                      else ANES_CODES.get(item, item) if key in ('code', 'correct_code') and isinstance(item, str)
                      else recoded(item)) for key, item in value.items()}
    if isinstance(value, list):
        return [recoded(item) for item in value]
    return value


READER_ANES_BU, CHECKER_ANES_BU = recoded(r.READER_ANES), recoded(r.CHECKER_ANES)
READER_DX_BU, CHECKER_DX_BU = recoded(r.READER_DX), recoded(r.CHECKER_DX)
ANES_ON_WITH_FACTS = override_settings(ICD10='on', AUTO_ANSWER='off', CMS_FACTS='checker', FEATURE_SPECIALTIES=('all',))
ANES_CHECKER_WITH_FACTS = override_settings(ICD10='checker', AUTO_ANSWER='off', CMS_FACTS='checker',
                                            FEATURE_SPECIALTIES=('all',))
# the anesthesia round's block: its two codes' base units, as BU_ROWS states them, and nothing else (no MUE, edit or
# modifier row holds them)
ANES_ROUND_BLOCK = (
    "Reference facts from CMS's files for the codes and modifiers the first coder listed, for the date of service "
    "2026-10-05 (CMS's own values and words; facts, not advice):\n"
    'Sources: CMS Medicare anesthesia base units by CPT code 2022, 2022-01-01 to 2027-12-31\n'
    'Anesthesia base units 00812 (L1): 2022 BASE UNIT 3\n'
    'Anesthesia base units 00811 (L2): 2022 BASE UNIT 4')


class TheAnesthesiaCheckerIsToldTheBaseUnitsTests(BaseUnitsMixin, CodingPathCase):
    """Through the shipped job path (start_round, run_job) with the fake coder: an anesthesia round of a Medicare claim
    keeps the base units' source when it is made and its checker is told its codes' base units - its reader never, and
    nothing reads them as a line's units; every other round's context and requests are byte for byte what they are
    with no base units installed."""

    def setUp(self):
        super().setUp()
        category, _ = models.Category.objects.get_or_create(
            slug=f.ANESTHESIA, defaults={'name': 'Anesthesia', 'profiles_version': 'fable-coding@1'})
        self.anes = models.Workspace.objects.create(name='Synthetic anesthesia group', category=category)
        self.anes_user = f.member(self.anes)

    def coded(self, ws, *, insurance='medicare', service_date='2026-10-05', override=ANES_ON_WITH_FACTS):
        """Round 1 of a new document of ``ws``, made and run under ``override``: (the round, its fake coder)."""
        user = {self.anes.pk: self.anes_user, self.ws.pk: self.user}.get(ws.pk) or f.member(ws)
        with override:
            enc = f.encounter(ws, user, service_date=service_date, insurance=insurance)
            rev = f.upload(enc, user)
            round_ = jobs.start_round(enc, rev, models.CodingRound.UPLOAD, user)
            anesthesia = jobs.round_anesthesia(round_) is not None
            reader, checker = (READER_ANES_BU, CHECKER_ANES_BU) if anesthesia else (READER_DX_BU, CHECKER_DX_BU)
            fake = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(reader)),
                               checker=f.succeeded(r.dx_checker_message(checker)))
            with mock.patch.object(fable_client, 'coder', return_value=fake):
                jobs.run_job(jobs.claim_next())
        round_.refresh_from_db()
        self.assertEqual(round_.state, models.CodingRound.DONE)
        return round_, fake

    def outcome(self, round_):
        return json.dumps([round_.codes, round_.questions, round_.problems, round_.diagnoses], sort_keys=True)

    def test_an_anesthesia_round_of_a_medicare_claim_is_told_its_codes_base_units_and_its_reader_never(self):
        self.load_all()
        without, fake_without = self.coded(self.anes)
        units = self.load_base_units()
        round_, fake = self.coded(self.anes)
        self.assertEqual(jobs.round_anesthesia(round_), 'anesthesia@1')
        self.assertEqual(round_.context['cms_facts'], cms_facts.context_entry(DAY, cms_facts.MEDICARE, anesthesia=True))
        self.assertEqual(round_.context['cms_facts']['sources'][-1],
                         {'kind': ANESTHESIA_BASE_UNITS, 'key': units.key, 'sha256': units.sha256})
        listing = fable_result.listing(READER_ANES_BU, diagnoses=True, anesthesia=True)
        self.assertEqual(self.texts(fake)['checker'],
                         prompts.checker_instruction_dx(round_.context, listing, ANES_ROUND_BLOCK, ''))
        self.assertEqual(self.texts(fake_without)['checker'],
                         prompts.checker_instruction_dx(without.context, listing, '', ''))
        # the reader is never told them (R3 (c)); the round's codes, units, questions and diagnoses are what they are
        # without them - nothing reads the facts, so nothing the file holds is ever a line's units
        self.assertEqual(fake.calls[0][1].sha256, fake_without.calls[0][1].sha256)
        self.assertNotIn('base units', self.texts(fake)['reader'])
        self.assertEqual(self.outcome(round_), self.outcome(without))
        self.assertEqual([row['units'] for row in round_.codes], [row['units'] for row in without.codes])

    def test_with_icd10_checker_the_base_units_follow_the_icd10_facts(self):
        self.load_all()
        self.load_base_units()
        round_, fake = self.coded(self.anes, override=ANES_CHECKER_WITH_FACTS)
        text = self.texts(fake)['checker']
        self.assertIn(f'{ICD_FACTS}\n\n{ANES_ROUND_BLOCK}', text)
        self.assertEqual(text.count('Anesthesia base units'), 2)

    def test_every_other_round_is_sent_what_it_is_sent_with_no_base_units_installed(self):
        # the six other categories' rounds (main's eyes, D1120, merged at S6) and an anesthesia round of any other
        # claim, the same lines (the codes written as anesthesia codes, so a row of the kind would answer them), before
        # and after the kind is installed
        self.load_all()
        control_before = self.coded(self.anes)
        others = [(f.workspace(f'Synthetic {slug} practice', slug=slug), 'medicare')
                  for slug in (f.GI, f.NEUROSURGERY, f.ORTHOPEDICS, f.VEIN, f.BARIATRICS, f.EYES)]
        others += [(self.anes, insurance) for insurance in ('commercial', 'medicaid', None)]
        before = [self.coded(ws, insurance=insurance) for ws, insurance in others]
        self.load_base_units()
        after = [self.coded(ws, insurance=insurance) for ws, insurance in others]
        for (ws, insurance), (one, fake_one), (two, fake_two) in zip(others, before, after):
            with self.subTest(category=ws.category.slug, insurance=insurance):
                self.assertEqual(self.shas(fake_one), self.shas(fake_two))
                self.assertEqual(one.context, two.context)
                self.assertNotIn(ANESTHESIA_BASE_UNITS, json.dumps(two.context))
                self.assertNotIn('base units', self.texts(fake_two)['checker'])
                self.assertEqual(self.outcome(one), self.outcome(two))
        # the control: the anesthesia round of a Medicare claim does move, so the cases above can only pass by scope
        control_after = self.coded(self.anes)
        self.assertIn(ANES_ROUND_BLOCK, self.texts(control_after[1])['checker'])
        self.assertNotIn(ANES_ROUND_BLOCK, self.texts(control_before[1])['checker'])
        self.assertEqual(self.shas(control_after[1])[0], self.shas(control_before[1])[0])  # its reader as before
        self.assertNotEqual(self.shas(control_after[1])[1], self.shas(control_before[1])[1])

    def test_a_round_made_before_the_kind_was_installed_is_never_told_it(self):
        # a round's sources are chosen when it is made: one made with the three kinds keeps them on every pass
        self.load_all()
        with ANES_ON_WITH_FACTS:
            enc = f.encounter(self.anes, self.anes_user, service_date='2026-10-05', insurance='medicare')
            round_ = jobs.start_round(enc, f.upload(enc, self.anes_user), models.CodingRound.UPLOAD, self.anes_user)
        self.assertEqual([item['kind'] for item in round_.context['cms_facts']['sources']], [MUE, PTP, HCPCS_MODIFIERS])
        self.load_base_units()
        fake = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(READER_ANES_BU)),
                           checker=f.succeeded(r.dx_checker_message(CHECKER_ANES_BU)))
        with ANES_ON_WITH_FACTS, mock.patch.object(fable_client, 'coder', return_value=fake):
            jobs.run_job(jobs.claim_next())
        round_.refresh_from_db()
        self.assertEqual(round_.state, models.CodingRound.DONE)
        self.assertNotIn('base units', self.texts(fake)['checker'])

    def test_a_round_of_another_category_keeping_the_kind_fails_before_its_checker_is_sent(self):
        # a context no round is made with: a GI round's entry carrying the base units (fail closed, as a Medicare table
        # kept for another payer's claim does)
        self.load_all()
        self.load_base_units()
        with ANES_ON_WITH_FACTS:
            enc, rev = self.document()
            round_ = jobs.start_round(enc, rev, models.CodingRound.UPLOAD, self.user)
            models.CodingRound.objects.filter(pk=round_.pk).update(context={
                **round_.context, 'cms_facts': cms_facts.context_entry(DAY, cms_facts.MEDICARE, anesthesia=True)})
            fake = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(READER_DX_BU)),
                               checker=f.succeeded(r.dx_checker_message(CHECKER_DX_BU)))
            with mock.patch.object(fable_client, 'coder', return_value=fake), self.assertLogs('studio.jobs', 'ERROR'):
                jobs.run_job(jobs.claim_next())
        round_.refresh_from_db()
        self.assertEqual(round_.state, models.CodingRound.FAILED)
        self.assertEqual(fake.roles(), ['reader'])


class NothingButTheCheckerReadsTheFactsTests(SimpleTestCase):
    """Held for this module and for CMS's entries of the codes (studio.reference.hcpcs_codes, ruling HE-2)."""
    MODULES = ('cms_facts', 'hcpcs_codes')

    def test_only_studio_jobs_imports_the_module_and_no_decision_reads_the_facts(self):
        importers_of = {module: set() for module in self.MODULES}
        for path in sorted(STUDIO.rglob('*.py')):
            if 'migrations' in path.parts:
                continue
            for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
                names = []
                if isinstance(node, ast.ImportFrom):
                    names = [f'{node.module}.{alias.name}' for alias in node.names] + [str(node.module)]
                elif isinstance(node, ast.Import):
                    names = [alias.name for alias in node.names]
                for module in self.MODULES:
                    if any(name.endswith(module) for name in names):
                        importers_of[module].add(path.relative_to(STUDIO).as_posix())
        self.assertEqual(importers_of, {module: {'jobs.py'} for module in self.MODULES})
        for name in ('fable/result.py', 'fable/prompts.py', 'decisions.py', 'customer.py', 'exports.py',
                     'physician_report.py', 'record_bundle.py', 'state.py', 'api.py', 'operator.py'):
            for module in self.MODULES:
                with self.subTest(reader=name, module=module):
                    self.assertNotIn(module, (STUDIO / name).read_text(encoding='utf-8'))

    def test_the_module_holds_no_code_no_modifier_and_no_list_of_either(self):
        code_shape = re.compile(r'[0-9]{4}[0-9FTU]|[A-Z][0-9]{4}')
        modifier_shape = re.compile(r'[0-9A-Z]{2}')
        for module in self.MODULES:
            tree = ast.parse((STUDIO / 'reference' / f'{module}.py').read_text(encoding='utf-8'))
            found = [node.value for node in ast.walk(tree) if isinstance(node, ast.Constant)
                     and isinstance(node.value, str)
                     and (code_shape.search(node.value) or modifier_shape.fullmatch(node.value))]
            with self.subTest(module=module):
                self.assertEqual(found, [])

    def test_the_job_s_constants_are_the_module_s(self):
        self.assertEqual((jobs.CMS_FACTS_KEY, jobs.CMS_FACTS_CHECKER), (cms_facts.CONTEXT_KEY, cms_facts.CHECKER))
        self.assertEqual(jobs.HCPCS_CODES_KEY, hcpcs_codes.CONTEXT_KEY)
