"""The console says in time that a file of codes runs out (rulings TW-1 to TW-3,
docs/foundation/rulings/2026-12-27-cpt-studio-tables-watch.md): which files are watched; that the daily maintenance
records their last days beside what it recorded before; from which day on, to the day, and in which words the front page
warns, of each file what is true of it; that on no day it is silent while a coding round of the next day would lack what
one of that day has; and that the operator's page alone says it. Every day here is given, never today's. Synthetic rows:
the windows are the real files', and no row holds a fact."""
from __future__ import annotations

import hashlib
import html
import tempfile
from datetime import date, datetime, timedelta
from datetime import timezone as dt_timezone
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.db import DatabaseError, connection
from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.test.utils import CaptureQueriesContext

from studio import maintenance, models, operator, security_events
from studio.reference import cms_facts, code_year, hcpcs_codes, importers, store
from tests.support import coding as f
from tests.support import operator as ops
from tests.test_frontend import PLAIN_STATIC
from tests.test_maintenance import OriginalsCase

MUE, PTP, BASE_UNITS = store.MUE, importers.PTP, importers.ANESTHESIA_BASE_UNITS
MODIFIERS, CODES, SHEET = importers.HCPCS_MODIFIERS, importers.HCPCS_CODES, 'code-year'
WORDS = {MUE: 'unit limits', PTP: 'pairs of codes not paid together', MODIFIERS: 'modifiers',
         CODES: 'drug and supply codes', BASE_UNITS: 'anesthesia base units', SHEET: 'yearly sheet of procedure codes'}
MARCH, JUNE, DECEMBER = date(2027, 3, 31), date(2027, 6, 30), date(2027, 12, 31)
QUARTERS = ((date(2026, 1, 1), date(2026, 3, 31)), (date(2026, 4, 1), date(2026, 6, 30)),
            (date(2026, 7, 1), date(2026, 9, 30)), (date(2026, 10, 1), date(2026, 12, 31)), (date(2027, 1, 1), MARCH))
# what live holds on 2026-12-27 (the fee schedule, which no round reads, among it), and what release 6.10 adds
LIVE = [(BASE_UNITS, date(2022, 1, 1), DECEMBER), (store.PFS, date(2026, 10, 1), date(2026, 12, 31)),
        *((kind, *quarter) for kind in (MODIFIERS, MUE) for quarter in QUARTERS)]
RELEASE_6_10 = [*LIVE, *((CODES, *quarter) for quarter in QUARTERS)]
LATER, PLACE = 'A document dated later is coded', "(ops/INSTALL.md, Release 4.1's reference facts)."
QUARTER_S = f"Install the next quarter's files {PLACE}"
SHEET_OF_2028 = (f'{LATER} without the changes of 2028. Have the sheet of 2028 made and installed (ops/INSTALL.md, The '
                 'procedure codes of a new year).')


def noon(day) -> datetime:
    return datetime(day.year, day.month, day.day, 12, tzinfo=dt_timezone.utc)


def install(rows):
    """A source row for each (kind, first day, last day) of ``rows``, and no other."""
    models.ReferenceSource.objects.all().delete()
    for kind, start, end in rows:
        key = f'{kind}-{start}'
        models.ReferenceSource.objects.create(
            key=key, kind=kind, publisher='synthetic', title='synthetic', release=str(start), url='https://a.invalid/',
            sha256=hashlib.sha256(key.encode()).hexdigest(), retrieved_at=noon(start), effective_start=start,
            effective_end=end)


def card(today, ends, sheet=DECEMBER) -> tuple:
    """The card's lines and mark on ``today``, from a record of the last days ``ends``, {kind: day}, and ``sheet``."""
    files = [[name, day.isoformat()] for name, day in {**ends, SHEET: sheet}.items()]
    view = operator.code_files_view({'created_at': noon(today), 'data': {'failed': [], 'code_files': files}}, today)
    return view['lines'], view['warn']


class WhatIsWatchedTests(TestCase):
    def test_each_kind_a_round_reads_by_its_date_and_no_other(self):
        read = {*cms_facts.KINDS, CODES}
        self.assertEqual(set(importers.IMPORTERS) - {store.PFS}, read)
        self.assertEqual(set(operator.CODE_FILES), read)  # and each has its words

    def test_the_last_day_of_each_kind_s_newest_file_and_of_the_newest_sheet_in_one_statement(self):
        install(RELEASE_6_10)
        with self.assertNumQueries(1):
            found = maintenance.code_files()
        self.assertEqual(dict(found), {MUE: MARCH, MODIFIERS: MARCH, CODES: MARCH, BASE_UNITS: DECEMBER,
                                       SHEET: DECEMBER})
        install([(MUE, *QUARTERS[-1]), (MUE, date(2027, 4, 1), JUNE)])
        next_year = code_year.YEARS[-1]._replace(first_day=date(2028, 1, 1), year=2028)
        with mock.patch.object(code_year, 'YEARS', (*code_year.YEARS, next_year)):
            self.assertEqual(dict(maintenance.code_files()), {MUE: JUNE, SHEET: date(2028, 12, 31)})


class TheRecordTests(OriginalsCase, TestCase):
    def run_daily(self):
        with tempfile.TemporaryDirectory() as scratch, mock.patch('tempfile.gettempdir', return_value=scratch):
            counts = maintenance.run_daily(noon(MARCH))
        return counts, models.SecurityEvent.objects.get(event=maintenance.DAILY_EVENT).data

    def test_the_daily_record_holds_the_last_days_after_all_it_held_before(self):
        install([(MUE, *QUARTERS[-1]), (BASE_UNITS, date(2022, 1, 1), DECEMBER)])
        counts, data = self.run_daily()
        self.assertEqual(data['code_files'], [[BASE_UNITS, '2027-12-31'], [MUE, '2027-03-31'], [SHEET, '2027-12-31']])
        self.assertEqual(data['failed'], [])
        self.assertEqual([name for name in counts if name in data], [
            'session_links_pruned', 'sessions_cleared', 'rate_windows_pruned', 'signin_names_hashed',
            'login_attempts_pruned', 'sweep_folders', 'sweep_files', 'sweep_named', 'sweep_orphans', 'sweep_young',
            'sweep_unexpected', 'icd10cm_releases', 'icd10cm_days_left', 'icd10cm_stale', 'code_files', 'failed'])

    def test_a_failed_read_is_named_and_the_other_steps_still_run(self):
        with mock.patch.object(maintenance, 'code_files', side_effect=DatabaseError('synthetic')), \
                self.assertLogs('studio.maintenance', 'ERROR') as logged:
            _, data = self.run_daily()
        self.assertEqual([line.getMessage() for line in logged.records],
                         ['the daily maintenance step code_files failed (DatabaseError)'])
        self.assertEqual((data['failed'], data['icd10cm_releases'], data['login_attempts_pruned']), (['code_files'], 0, 0))
        self.assertNotIn('code_files', data)


class TheCardTests(SimpleTestCase):
    def test_a_file_of_cms_is_warned_of_from_thirty_days_before_its_last_day_until_a_newer_one_is_installed(self):
        for today, when in ((date(2027, 3, 1), 'end on March 31, 2027, in 30 days'),
                            (date(2027, 3, 30), 'end on March 31, 2027, in 1 day'),
                            (MARCH, 'end today, March 31, 2027'),
                            (date(2027, 4, 1), 'ended on March 31, 2027, 1 day ago'),
                            (date(2027, 10, 1), 'ended on March 31, 2027, 184 days ago')):
            with self.subTest(today=today):
                self.assertEqual(card(today, {MUE: MARCH}), (
                    [f'The CMS files for the unit limits {when}. {LATER} without the unit limits. {QUARTER_S}'], True))
        for today, last, least in ((date(2027, 2, 28), MARCH, 'March 31'), (date(2027, 3, 1), JUNE, 'June 30'),
                                   (date(2027, 5, 30), JUNE, 'June 30')):
            with self.subTest(today=today, last=last):
                self.assertEqual(card(today, {MUE: last}),
                                 ([f'All of them reach at least {least}, 2027.'], False))

    def test_files_that_end_on_one_day_stand_in_one_line_which_says_of_each_what_is_true_of_it(self):
        """A round dated after the last day is told nothing of a file but the drug and supply codes', whose newest goes
        on being read; and the base units are no quarter's file."""
        first, sheet = date(2027, 3, 1), f'The yearly sheet of procedure codes ends on December 31, 2027, in 26 days. ' \
                                         f'{SHEET_OF_2028}'
        for today, ends, lines in (
                (first, {CODES: MARCH, MUE: MARCH, MODIFIERS: MARCH, BASE_UNITS: DECEMBER}, [
                    'The CMS files for the unit limits, the modifiers and the drug and supply codes end on March 31, 2027, '
                    f'in 30 days. {LATER} without the unit limits, without the modifiers and with the old drug and supply '
                    f'codes. {QUARTER_S}']),
                (first, {CODES: MARCH, MUE: JUNE, MODIFIERS: MARCH}, [  # one renewed and two not
                    'The CMS files for the modifiers and the drug and supply codes end on March 31, 2027, in 30 days. '
                    f'{LATER} without the modifiers and with the old drug and supply codes. {QUARTER_S}']),
                (date(2027, 6, 1), {PTP: JUNE, MODIFIERS: MARCH}, [
                    f'The CMS files for the modifiers ended on March 31, 2027, 62 days ago. {LATER} without the '
                    f'modifiers. {QUARTER_S}',
                    'The CMS files for the pairs of codes not paid together end on June 30, 2027, in 29 days. '
                    f'{LATER} without the pairs of codes not paid together. {QUARTER_S}']),
                (date(2027, 12, 5), {MUE: date(2028, 3, 31), BASE_UNITS: DECEMBER}, [
                    'The CMS files for the anesthesia base units end on December 31, 2027, in 26 days. '
                    f'{LATER} without the anesthesia base units. Install the next anesthesia base units {PLACE}', sheet]),
                (date(2027, 12, 5), {MUE: DECEMBER, BASE_UNITS: DECEMBER}, [
                    'The CMS files for the unit limits and the anesthesia base units end on December 31, 2027, in 26 '
                    f"days. {LATER} without the unit limits and without the anesthesia base units. Install the next "
                    f"quarter's files and the next anesthesia base units {PLACE}", sheet])):
            with self.subTest(today=today, ends=ends):
                self.assertEqual(card(today, ends), (lines, True))

    def test_the_yearly_sheet_is_warned_of_from_sixty_days_before_its_year_ends(self):
        renewed = {MUE: date(2028, 3, 31)}
        for today, when in ((date(2027, 11, 1), 'ends on December 31, 2027, in 60 days'),
                            (DECEMBER, 'ends today, December 31, 2027'),
                            (date(2028, 1, 1), 'ended on December 31, 2027, 1 day ago')):
            with self.subTest(today=today):
                self.assertEqual(card(today, renewed),
                                 ([f'The yearly sheet of procedure codes {when}. {SHEET_OF_2028}'], True))
        for today, sheet, least in ((date(2027, 10, 31), DECEMBER, 'December 31, 2027'),
                                    (date(2028, 1, 1), date(2028, 12, 31), 'March 31, 2028')):
            with self.subTest(today=today, sheet=sheet):
                self.assertEqual(card(today, renewed, sheet),
                                 ([f'All of them reach at least {least}.'], False))

    def test_with_no_file_of_cms_installed_one_sentence_says_so_and_the_sheet_is_watched_still(self):
        none = ("No CMS file is installed here, so documents are coded without CMS's unit limits, modifiers and drug and "
                'supply codes.')
        self.assertEqual(card(MARCH, {}), ([none], False))
        self.assertEqual(card(DECEMBER, {}), (
            [f'The yearly sheet of procedure codes ends today, December 31, 2027. {SHEET_OF_2028}', none], True))

    def test_a_kind_only_a_later_release_knows_is_not_named(self):
        """After a switch-back the last record is the later release's for up to a day."""
        self.assertEqual(card(MARCH, {'cms-later': MARCH, MUE: JUNE}),
                         (['All of them reach at least June 30, 2027.'], False))

    def test_the_manual_has_the_two_places_the_operator_is_sent_to(self):
        manual = (Path(settings.BASE_DIR) / 'ops' / 'INSTALL.md').read_text(encoding='utf-8')
        for sentence in (QUARTER_S, SHEET_OF_2028):
            self.assertIn(f"\n## {sentence.split('(ops/INSTALL.md, ')[1].removesuffix(').')}", manual)


class NoDayIsSilentTests(TestCase):
    def told(self, day) -> set:
        """What a round of ``day`` is told in full, asked of the code that makes the rounds: for a Medicare claim of an
        anesthesia practice, which is told every kind."""
        kept, year = hcpcs_codes.context_entry(day), code_year.for_date(day)
        current = kept and day <= models.ReferenceSource.objects.get(key=kept['key']).effective_end
        return ({source['kind'] for source in cms_facts.context_entry(day, cms_facts.MEDICARE, True)['sources']}
                | ({CODES} if current else set()) | ({SHEET} if year.year == day.year else set()))

    def test_every_day_to_march_2028_with_live_s_files_and_with_release_6_10_s(self):
        """Each file is named from its first day of warning on and to the end, and before the first round that lacks it."""
        first, march, december = date(2026, 12, 27), date(2027, 3, 1), date(2027, 12, 1)
        days = [first + timedelta(days=count) for count in range((date(2028, 3, 31) - first).days + 1)]
        live = {MODIFIERS: march, MUE: march, BASE_UNITS: december, SHEET: date(2027, 11, 1)}
        for rows, named_from in ((LIVE, live), (RELEASE_6_10, {**live, CODES: march})):
            install(rows)
            security_events.record(maintenance.DAILY_EVENT, code_files=maintenance.code_files(), failed=[])
            daily, today_s = operator.last_daily_maintenance(), self.told(first)
            self.assertEqual(today_s, set(named_from))
            for day in days:
                with self.subTest(rows=len(rows), day=day):
                    view = operator.code_files_view(daily, day)
                    named = {name for name, words in WORDS.items() if words in ' '.join(view['lines'])}
                    self.assertEqual((named, view['warn']),
                                     ({name for name, since in named_from.items() if since <= day}, bool(named)))
                    self.assertLessEqual(today_s - self.told(day + timedelta(days=1)), named)

    def test_the_newest_pairs_of_codes_are_told_on_every_day_before_their_last_one_and_never_after(self):
        install([(PTP, *QUARTERS[0]), (PTP, *QUARTERS[-1])])
        self.assertEqual([PTP in self.told(day) for day in (date(2026, 11, 2), MARCH, date(2027, 4, 1))],
                         [True, True, False])


@override_settings(STORAGES=PLAIN_STATIC)  # the console names its fonts by the static tag (R2-26)
class ThePageTests(TestCase):
    TITLE = 'Other code files and their last days'

    def setUp(self):
        self.console = ops.admin_client(f.user('tables-watch-operator'))

    def section(self, today=MARCH) -> str:
        """The card as the front page serves it on ``today``."""
        with mock.patch.object(operator.timezone, 'localdate', return_value=today):
            response = self.console.get('/ops/')
        self.assertEqual(response.status_code, 200)
        page = html.unescape(' '.join(response.content.decode('utf-8').split()))
        start = page.rindex('<section', 0, page.index(self.TITLE))
        return page[start:page.index('</section>', start)]

    def daily(self, **data):
        return security_events.record(maintenance.DAILY_EVENT, failed=data.pop('failed', []), **data)

    def test_the_operator_reads_a_warning_marked_and_the_quiet_sentence_plain(self):
        event = self.daily(code_files=[(MUE, MARCH), (BASE_UNITS, DECEMBER), (SHEET, DECEMBER)])
        stamp = f'<span class="muted mono">(daily maintenance of {event.created_at:%Y-%m-%d %H:%M:%S})</span></p> '
        title = f'aria-labelledby="code-files-title"> <h2 id="code-files-title">{self.TITLE}</h2>'
        self.assertEqual(self.section(date(2027, 3, 1)), (
            f'<section class="card hold" {title} <p>The CMS files for the unit limits end on March 31, 2027, in 30 days. '
            f'{LATER} without the unit limits. {QUARTER_S} {stamp}'))
        self.assertEqual(self.section(date(2027, 2, 28)), (
            f'<section class="card" {title} <p>All of them reach at least March 31, 2027. {stamp}'))
        self.assertEqual(self.section(date(2027, 12, 1)).count('<p>'), 3)  # March's, December's and the sheet's

    def test_no_run_yet_an_earlier_release_s_record_and_a_failed_read_each_have_their_sentence(self):
        section = self.section()
        self.assertIn('<section class="card" ', section)
        self.assertIn('<p>No daily maintenance has run yet, so these days are not known.</p>', section)
        self.daily(icd10cm_releases=3, icd10cm_days_left=183, icd10cm_stale=0)
        section = self.section()
        self.assertIn('<section class="card" ', section)
        self.assertIn('<p>The last daily maintenance did not read these days yet; the next one does. <span', section)
        self.daily(failed=['code_files'])
        section = self.section()
        self.assertIn('<section class="card hold" ', section)
        self.assertIn('<p>The last daily maintenance could not read these days. <span', section)

    def test_the_two_cards_take_one_statement_and_the_page_reads_no_table_of_codes(self):
        install(LIVE)
        self.daily(code_files=maintenance.code_files())
        with CaptureQueriesContext(connection) as queries:
            self.section()
        read = [query['sql'] for query in queries.captured_queries]
        self.assertEqual(len([sql for sql in read if maintenance.DAILY_EVENT in sql]), 1)
        self.assertFalse([sql for sql in read if 'studio_reference' in sql])

    def test_nobody_else_is_told(self):
        self.daily(code_files=[(MUE, MARCH), (SHEET, DECEMBER)])
        practice = Client(HTTP_HOST='cpt.quillmd.com')
        practice.force_login(f.member(f.workspace()))
        ops.mark_signed_in(practice, door='cpt')
        password_alone = ops.admin_client(f.user('password-alone'), second_factor=False)
        for client, path, status in ((practice, '/ops/', 404), (practice, '/api/session', 200),
                                     (password_alone, '/ops/', 404), (Client(HTTP_HOST='admin.quillmd.com'), '/ops/', 302)):
            with self.subTest(path=path, status=status):
                response = client.get(path)
                self.assertEqual(response.status_code, status)
                for words in (self.TITLE, 'March 31, 2027', '2027-03-31'):
                    self.assertNotIn(words, response.content.decode('utf-8'))
