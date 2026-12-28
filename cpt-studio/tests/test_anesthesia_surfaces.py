"""The anesthesia build's S6 (the plan's section 7; ruling R1 on the owner's D960; S2's third clinical re-attack,
R3-CLIN-5): the surfaces of an anesthesia round - what combine keeps of the second check's anesthesia details, the
page's API (each code row's anesthesia details, the second check's where they differ, CMS's base units of its code on a
Medicare claim, and every CPT Studio reason on a code row first in its reason), the page's words beside the reports',
the PDF and the approved Excel file, the record bundle and the practice export. Every other round's rows, reasons,
reports and bundles are what they were: the new keys are null there and nothing else moves.

Synthetic values in the code shape, never coding advice; no real AI call (the shared fake coder)."""
import dataclasses
import json
import re
from datetime import date, datetime, timezone as dt_timezone
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.db import connection
from django.test import Client, SimpleTestCase, TestCase
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from studio import (customer, exports, jobs, models, physician_report, physician_xlsx, record_bundle, state,
                    zones)
from studio.fable import client as fable_client
from studio.fable import prompts
from studio.fable import result
from studio.reference import base_units, cms_facts, importers
from tests.support import coding as f
from tests.support import report_times
from tests.support import rounds as r
from tests.test_cms_facts import (ANES_ON_WITH_FACTS, BU_ROWS, BaseUnitsMixin, CHECKER_ANES_BU, CHECKER_DX_BU,
                                  CodingPathCase, READER_ANES_BU, READER_DX_BU)
from tests.test_physician_xlsx import cells_of, rows_of

ROOT = Path(settings.BASE_DIR)
TIME, CANDIDATE = '00812', '00811'
DX = [f.diagnosis('Z12.11', 'ready', reason='The visit is a screening colonoscopy.')]
CONTRACT = json.loads((ROOT / 'ops' / 'verification' / 'customer-contract.json').read_text(encoding='utf-8'))


def combine(reader, checker, **kwargs):
    """result.combine of the two answers as the anesthesia form requires them (tests/support/coding.formed)."""
    return result.combine(f.formed(reader, 'reader'), f.formed(checker, 'checker'), **kwargs)


def reviewed(items, stated=(), *, verdicts=()):
    """(reader, checker) of ``items`` (reader lines), each reviewed once - agreeing, its correct_* its own - and
    ``stated`` its correct_anesthesia where given (the sentinel 'absent' leaves it out)."""
    reader = f.reader_result(items, diagnoses=DX)
    reviews = []
    for number, item in enumerate(items, start=1):
        review = {**r.review(f'L{number}', item['code'], 'agree', status=item['status']),
                  'correct_units': item['units'], 'correct_modifiers': list(item['modifiers'])}
        given = stated[number - 1] if number <= len(stated) else 'absent'
        if given != 'absent':
            review['correct_anesthesia'] = given
        if number <= len(verdicts):
            review['verdict'] = verdicts[number - 1]
        reviews.append(review)
    return reader, f.checker_result(reviews, diagnosis_reviews=[f.dx_review('D1', 'Z12.11')])


def time_line(status='ready', block=None):
    return f.anesthetized(f.code(TIME, status, units=None, modifiers=('QX', 'QS', 'P2')), block)


class SecondCheckDetailsTests(SimpleTestCase):
    """combine keeps, on a reader line's second check, the anesthesia details the review it shows states - read whole
    as a line's block is (result.anesthesia_block), None where none that reads - in an anesthesia round alone; nothing
    else of any row changes (tests/test_anesthesia_result.py's differentials set it aside with the round's own block)."""

    def test_the_shown_review_s_details_are_kept_read_whole(self):
        block = f.anesthesia()
        for stated, kept in (({**block, 'minutes': 25}, result.anesthesia_block({**block, 'minutes': 25})),
                             ({**block, 'minutes': '25'}, result.anesthesia_block({**block, 'minutes': 25})),
                             (dict(block), result.anesthesia_block(block)),
                             ({'minutes': 25}, None), ('25 minutes', None), (None, None), ('absent', None),
                             ({**block, 'mode': 'MAC'}, None)):
            with self.subTest(stated=stated):
                reader, checker = reviewed([time_line()], [stated])
                (row,) = combine(reader, checker, diagnoses=True, anesthesia=True, answered=True)['codes']
                self.assertIn(prompts.ANESTHESIA_BLOCK, row['second_check'])
                self.assertEqual(row['second_check'][prompts.ANESTHESIA_BLOCK], kept)
        self.assertEqual(result.anesthesia_block({**block, 'minutes': '25'})['minutes'], 25)

    def test_the_review_the_second_check_shows_is_the_one_kept(self):
        block = f.anesthesia()
        reader, checker = reviewed([time_line()], [dict(block)])
        other = {**checker['reviews'][0], 'verdict': 'disagree', 'correct_anesthesia': {**block, 'minutes': 25},
                 'reason': 'The record documents 25 minutes.'}
        checker = {**checker, 'reviews': [checker['reviews'][0], other]}
        (row,) = combine(reader, checker, diagnoses=True, anesthesia=True, answered=True)['codes']
        self.assertEqual(row['second_check']['reason'], 'The record documents 25 minutes.')  # the disagreeing one
        self.assertEqual(row['second_check'][prompts.ANESTHESIA_BLOCK]['minutes'], 25)

    def test_a_round_that_is_no_anesthesia_round_never_keeps_them(self):
        block = f.anesthesia()
        reader, checker = reviewed([time_line()], [{**block, 'minutes': 25}])
        plain_reader = {**reader, 'codes': [{key: value for key, value in item.items() if key != 'anesthesia'}
                                            for item in reader['codes']]}
        plain_checker = {**checker, 'reviews': [{key: value for key, value in item.items()
                                                 if key != 'correct_anesthesia'} for item in checker['reviews']]}
        with_it = combine(reader, checker, diagnoses=True)
        without = combine(plain_reader, plain_checker, diagnoses=True)
        self.assertNotIn(prompts.ANESTHESIA_BLOCK, with_it['codes'][0]['second_check'])
        self.assertEqual(json.dumps(with_it, sort_keys=True), json.dumps(without, sort_keys=True))

    def test_a_line_the_second_check_added_and_a_line_no_review_belongs_to_keep_none(self):
        missed = f.anesthetized(r.missed(CANDIDATE, 'ready', units=None), f.anesthesia())
        reader = f.reader_result([time_line(), f.anesthetized(f.code(CANDIDATE, 'not_supported', units=None))],
                                 diagnoses=DX)
        checker = f.checker_result([], missed=[missed], diagnosis_reviews=[f.dx_review('D1', 'Z12.11')])
        rows = combine(reader, checker, diagnoses=True, anesthesia=True, answered=True)['codes']
        self.assertEqual([row['line'] for row in rows], ['L1', 'L2', 'M1'])
        for row in rows[:2]:
            self.assertNotIn(prompts.ANESTHESIA_BLOCK, row['second_check'])
        self.assertIsNone(rows[2]['second_check'])


class CodeRowTests(SimpleTestCase):
    """studio.customer's three new keys and the reason of a code row (code_json), from rows as combine stores them."""

    def row(self, stated='absent', block=None, **kwargs):
        reader, checker = reviewed([time_line(block=block)], [stated])
        return combine(reader, checker, diagnoses=True, anesthesia=True, **{'answered': True, **kwargs})['codes'][0]

    def test_the_line_s_details_are_shown_with_its_role_and_every_written_word_through_shown(self):
        planted = f.anesthesia(physical_status='P2 per Claude', procedure='Colonoscopy, per gpt-6 notes')
        shown = customer.anesthesia_json(self.row(block=planted))
        self.assertEqual(list(shown), ['kind', 'role', 'add_on_to', 'date', 'segments', 'minutes', 'physical_status',
                                       'mode', 'procedure'])
        self.assertEqual((shown['kind'], shown['role'], shown['minutes'], shown['mode']), ('time', 'crna', 27, 'mac'))
        self.assertEqual(shown['physical_status'], 'P2 per the system')
        self.assertNotIn('gpt-6', json.dumps(shown))
        # every other row - a row of another round, a block that did not read, a stored value of another shape - none
        self.assertIsNone(customer.anesthesia_json(r.row('45385', 'ready')))
        self.assertIsNone(customer.anesthesia_json(self.row(block={**f.anesthesia(), 'mode': 'MAC'})))
        for stored in ('time', ['time'], {'kind': 'time'}, {**f.anesthesia(), 'segments': '08:02-08:29'}):
            with self.subTest(stored=stored):
                self.assertIsNone(customer.anesthesia_json({**r.row(TIME, 'ready'), prompts.ANESTHESIA_BLOCK: stored}))

    def test_the_second_check_s_details_are_shown_where_they_differ_from_the_line_s(self):
        block = f.anesthesia()
        self.assertIsNone(customer.second_check_anesthesia_json(self.row(dict(block))))
        # a procedure quoted in its own excerpt is no difference: the claim's fields alone are compared
        self.assertIsNone(customer.second_check_anesthesia_json(self.row({**block, 'procedure': None})))
        for changes in ({'minutes': 25}, {'segments': [{'start': '08:04', 'stop': '08:29'}]}, {'provider': 'anesthesiologist'},
                        {'physical_status': 'P3'}, {'mode': 'general'}, {'date': '2026-10-04'}, {'kind': 'no_time'}):
            with self.subTest(changes=changes):
                shown = customer.second_check_anesthesia_json(self.row({**block, **changes}))
                self.assertEqual(shown, customer.anesthesia_shown(result.anesthesia_block({**block, **changes})))
        # the line's own block unread, the second check's read: shown; its own unread: none
        shown = customer.second_check_anesthesia_json(self.row(dict(block), block={**block, 'mode': 'MAC'}))
        self.assertEqual(shown['mode'], 'mac')
        self.assertIsNone(customer.second_check_anesthesia_json(self.row({**block, 'mode': 'MAC'})))
        # a line the second check added has no second check of its own
        self.assertIsNone(customer.second_check_anesthesia_json({**self.row(dict(block)), 'listed_by': 'checker'}))

    def test_r3_clin_5_every_cpt_studio_reason_on_a_code_row_opens_its_reason(self):
        block = f.anesthesia()
        unasked = time_line('needs_answer')
        cases = {
            'direction unasked': combine(*reviewed([unasked]), diagnoses=True, anesthesia=True,
                                         answered=False)['codes'][0],
            'details unread': self.row(block={**block, 'mode': 'MAC'}),
            'block checks': self.row(block={**block, 'minutes': 28}),
            'stated details': self.row({**block, 'minutes': 25}),
            'part unread': result.combine(*reviewed([time_line()]), diagnoses=True, anesthesia=True,
                                          answered=True)['codes'][0],
        }
        wanted = {'direction unasked': result.DIRECTION_UNASKED, 'details unread': result.ANESTHESIA_UNREAD,
                  'block checks': result.TIMES_NOT_THE_SUM.format(minutes=28, total=27),
                  'stated details': result.STATED_ANESTHESIA.format(fields='its minutes'),
                  'part unread': result.ANSWER_PART_UNREAD}
        for name, row in cases.items():
            with self.subTest(case=name):
                self.assertEqual(row['studio_reason'], wanted[name])
                shown = customer.code_json(row, {}, None, False)
                self.assertEqual(shown['reason'], f'{wanted[name]} {row["reason"]}')
                self.assertEqual(customer.studio_reason_shown(row), wanted[name])

    def test_held_while_agreeing_stays_the_second_check_s_and_a_dx_round_s_reasons_are_as_before(self):
        held = {**r.row('45385', 'needs_review', reason='Documented.'), 'studio_reason': result.HELD_WHILE_AGREEING}
        shown = customer.code_json(held, {}, None, False)
        self.assertEqual(shown['reason'], 'Documented.')
        self.assertTrue(shown['second_check']['reason'].startswith(result.HELD_WHILE_AGREEING))
        # every row of a DX round: its reason as written, the three keys null
        dx = result.combine(r.READER_DX, r.CHECKER_DX, diagnoses=True)
        for row in dx['codes']:
            with self.subTest(line=row['line']):
                shown = customer.code_json(row, {}, None, False)
                self.assertEqual(shown['reason'], customer._shown_or(row.get('reason'), ''))
                self.assertEqual((shown[prompts.ANESTHESIA_BLOCK], shown['second_check_anesthesia'],
                                  shown['base_units']), (None, None, None))


class WordsTests(SimpleTestCase):
    """The page's words (studio/static/studio/app.js) and the reports' (studio.physician_report) are one set, keyed by
    the anesthesia contract's own values (studio.fable.prompts) - and the contract the tools read lists the same."""

    def js_map(self, script, name):
        found = re.search(rf"^const {name} = \{{ (.*) \}};$", script, re.MULTILINE)
        self.assertIsNotNone(found, name)
        pairs = re.findall(r"(\w+): (?:'([^']*)'|\"([^\"]*)\")", found.group(1))
        return {key: single or double for key, single, double in pairs}

    def test_the_page_and_the_reports_name_each_value_alike(self):
        script = (ROOT / 'studio' / 'static' / 'studio' / 'app.js').read_text(encoding='utf-8')
        for name, words, values in (('ANESTHESIA_KINDS', physician_report.ANESTHESIA_KIND_WORDS, prompts.ANESTHESIA_KINDS),
                                    ('ANESTHESIA_ROLES', physician_report.ANESTHESIA_ROLE_WORDS,
                                     prompts.ANESTHESIA_PROVIDERS),
                                    ('ANESTHETIC_MODES', physician_report.ANESTHETIC_MODE_WORDS,
                                     prompts.ANESTHETIC_MODES)):
            with self.subTest(map=name):
                self.assertEqual(self.js_map(script, name), words)
                self.assertEqual(tuple(words), values)
        self.assertIn(f"const MINUTES_NOT_GIVEN = '{physician_report.MINUTES_NOT_GIVEN}';", script)
        anesthesia = CONTRACT['types']['anesthesia']['keys']
        self.assertEqual(tuple(anesthesia['kind']['enum']), prompts.ANESTHESIA_KINDS)
        self.assertEqual(tuple(anesthesia['role']['enum']), prompts.ANESTHESIA_PROVIDERS)
        self.assertEqual(tuple(anesthesia['mode']['enum']), prompts.ANESTHETIC_MODES)
        self.assertEqual(CONTRACT['types']['code']['keys']['base_units'], 'integer?')
        denylist = json.loads((ROOT / 'ops' / 'verification' / 'customer-denylist.json').read_text(encoding='utf-8'))
        keys = {'anesthesia', 'second_check_anesthesia', 'base_units', *anesthesia, 'start', 'stop', 'quote', 'page'}
        self.assertFalse(keys & set(denylist['forbidden_keys']))

    def test_the_details_words_read_as_the_page_reads_them(self):
        block = customer.anesthesia_shown(result.anesthesia_block(f.anesthesia(add_on_to='L1')))
        self.assertEqual(physician_report.anesthesia_details(block),
                         'Nurse anesthetist (CRNA) · Paid by anesthesia time · 08:02 to 08:29 · 27 minutes · '
                         'physical status P2 · Monitored anesthesia care · add-on to L1 · 2026-10-05')
        none = {**block, 'kind': 'separate', 'segments': [], 'minutes': None, 'role': 'not_documented',
                'mode': 'not_documented', 'physical_status': None, 'add_on_to': None, 'date': None}
        self.assertEqual(physician_report.anesthesia_details(none),
                         "Clinician's role not documented · Reported apart from the anesthesia · "
                         'Anesthetic not documented')
        self.assertEqual(physician_report.minutes_words(None), 'Minutes not given')
        self.assertEqual(physician_report.minutes_words(1), '1 minute')


class BaseUnitsReaderTests(BaseUnitsMixin, TestCase):
    """studio.reference.base_units, the display's own reader: the round's kept source, a Medicare anesthesia round
    alone, one statement, a 0 and a row of another shape never shown."""

    def setUp(self):
        super().setUp()
        self.load_all()
        self.units = self.load_base_units()

    def round_of(self, *, insurance='medicare', mark=True, kept=True):
        entry = cms_facts.context_entry(date(2026, 10, 5), insurance, anesthesia=True)
        context = {'service_date': '2026-10-05', 'insurance': insurance, jobs.ICD10_KEY: 'checker',
                   jobs.CMS_FACTS_KEY: entry if kept else {'mode': 'checker', 'sources': []}}
        if mark:
            context[jobs.ANESTHESIA_KEY] = jobs.ANESTHESIA_MODE
        return mock.Mock(context=context, state=models.CodingRound.DONE)

    def test_the_constants_are_cms_facts_own(self):
        self.assertEqual((base_units.MEDICARE, base_units.KEPT_MODE), (cms_facts.MEDICARE, cms_facts.CHECKER))
        source = (ROOT / 'studio' / 'reference' / 'base_units.py').read_text(encoding='utf-8')
        self.assertNotIn('import cms_facts', source)
        self.assertNotIn('from studio.reference.cms_facts', source)

    def test_a_medicare_anesthesia_round_reads_its_codes_base_units_in_one_statement(self):
        round_ = self.round_of()
        with self.assertNumQueries(1):
            found = base_units.for_round(round_, date(2026, 10, 5), [TIME, CANDIDATE, '45385', '01999', TIME])
        # 01999's 0 is never shown (D1119), a code with no row has none
        self.assertEqual(found, {TIME: 3, CANDIDATE: 4})
        self.assertEqual(dict(BU_ROWS)['01999'], '0')

    def test_every_other_round_reads_nothing_and_shows_nothing(self):
        for name, round_, day in (('commercial', self.round_of(insurance='commercial'), date(2026, 10, 5)),
                                  ('no mark', self.round_of(mark=False), date(2026, 10, 5)),
                                  ('nothing kept', self.round_of(kept=False), date(2026, 10, 5)),
                                  ('no date', self.round_of(), None)):
            with self.subTest(round=name), self.assertNumQueries(0):
                self.assertEqual(base_units.for_round(round_, day, [TIME]), {})
        medicare = self.round_of()
        with self.assertNumQueries(0):
            self.assertEqual(base_units.for_round(medicare, date(2026, 10, 5), []), {})
        # a context that keeps CMS's file for a claim that is not Medicare's (written by any other means: studio.jobs
        # never keeps it so) shows nothing all the same - a Medicare value is never shown beside another payer's claim
        crafted = self.round_of()
        crafted.context = {**crafted.context, 'insurance': 'commercial'}
        self.assertIsNotNone(base_units.kept_source(crafted.context))
        with self.assertNumQueries(0):
            self.assertEqual(base_units.for_round(crafted, date(2026, 10, 5), [TIME]), {})

    def test_a_source_not_installed_as_kept_or_not_covering_the_date_and_a_row_of_another_shape_show_nothing(self):
        round_ = self.round_of()
        entry = round_.context[jobs.CMS_FACTS_KEY]
        changed = {**entry, 'sources': [{**item, 'sha256': '0' * 64} if item['kind'] == importers.ANESTHESIA_BASE_UNITS
                                        else item for item in entry['sources']]}
        round_.context = {**round_.context, jobs.CMS_FACTS_KEY: changed}
        self.assertEqual(base_units.for_round(round_, date(2026, 10, 5), [TIME]), {})
        self.assertEqual(base_units.for_round(self.round_of(), date(2028, 1, 3), [TIME]), {})
        models.ReferenceCodeFact.objects.filter(source=self.units, code=TIME).update(facts={'base_units': '3'})
        with self.assertLogs('studio.reference.base_units', 'WARNING'):
            self.assertEqual(base_units.for_round(self.round_of(), date(2026, 10, 5), [TIME, CANDIDATE]),
                             {CANDIDATE: 4})
        for value in (True, 3.0, -1, 31, {'base_units': 3}):
            self.assertIsNone(base_units.shown_value({'base_units': value}))
        self.assertIsNone(base_units.shown_value({'base_units': 3, 'note': 'x'}))
        self.assertEqual(base_units.shown_value({'base_units': 30}), 30)


class ThroughTheApiTests(BaseUnitsMixin, CodingPathCase):
    """An anesthesia round of a Medicare claim read through GET /api/encounters/<id>: coded through the shipped job path
    (the fake coder's anesthesia answers, tests/test_cms_facts.py's READER_ANES_BU and CHECKER_ANES_BU), or - for the
    reports, which need an answered round's ready line - stored as combine stores an answered round's rows. Each code row
    carries its details, the second check's where they differ and CMS's base units; the payload is the contract's; the
    detail and its poll read within D-F-23's 22 and 19; the reports print the lines and say @5; the approved Excel file
    carries them in O to R and passes its gate; the record bundle and the practice export carry the keys and the cap
    sets them aside. A GI round of the same claim: the keys null."""

    def setUp(self):
        super().setUp()
        self.load_all()
        self.load_base_units()
        category, _ = models.Category.objects.get_or_create(
            slug=f.ANESTHESIA, defaults={'name': 'Anesthesia', 'profiles_version': 'fable-coding@1'})
        self.anes = models.Workspace.objects.create(name='Synthetic anesthesia group', category=category)
        self.anes_user = f.member(self.anes, role=models.Membership.OWNER)

    def coded(self, ws, user, reader, checker, *, insurance='medicare'):
        """Round 1 of a new document of ``ws``, through start_round and run_job: (its encounter, the round)."""
        with ANES_ON_WITH_FACTS:
            enc = f.encounter(ws, user, service_date='2026-10-05', insurance=insurance)
            rev = f.upload(enc, user)
            round_ = jobs.start_round(enc, rev, models.CodingRound.UPLOAD, user)
            fake = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(reader)),
                               checker=f.succeeded(r.dx_checker_message(checker)))
            with mock.patch.object(fable_client, 'coder', return_value=fake):
                jobs.run_job(jobs.claim_next())
        round_.refresh_from_db()
        self.assertEqual(round_.state, models.CodingRound.DONE)
        return enc, round_

    def checker(self, minutes):
        checker = json.loads(json.dumps(CHECKER_ANES_BU))
        checker['reviews'][0]['correct_anesthesia'] = {**checker['reviews'][0]['correct_anesthesia'], 'minutes': minutes}
        return checker

    def stored(self, minutes, *, insurance='medicare'):
        """An answered anesthesia round of a new document, its rows as combine gives an answered round (the second
        check stating ``minutes`` for L1), its context as studio.jobs keeps one: (its encounter, the round)."""
        out = result.combine(READER_ANES_BU, self.checker(minutes), diagnoses=True, anesthesia=True, answered=True,
                             service_date=date(2026, 10, 5))
        enc = f.encounter(self.anes, self.anes_user, service_date='2026-10-05', insurance=insurance)
        f.upload(enc, self.anes_user)
        round_ = r.write_round(enc, codes=out['codes'], questions=out['questions'], problems=out['problems'],
                               diagnoses=out['diagnoses'])
        context = {**round_.context, 'service_date': '2026-10-05', 'insurance': insurance, jobs.ICD10_KEY: 'checker',
                   jobs.ANESTHESIA_KEY: jobs.ANESTHESIA_MODE,
                   jobs.CMS_FACTS_KEY: cms_facts.context_entry(date(2026, 10, 5), insurance, anesthesia=True)}
        models.CodingRound.objects.filter(pk=round_.pk).update(context=context)
        round_.refresh_from_db()
        return enc, round_

    def client_of(self, user):
        client = Client()
        client.force_login(user)
        return client

    def test_the_rows_carry_the_details_the_second_check_s_where_they_differ_and_the_base_units(self):
        enc, round_ = self.coded(self.anes, self.anes_user, READER_ANES_BU, self.checker(25))
        self.assertEqual(jobs.round_anesthesia(round_), jobs.ANESTHESIA_MODE)
        response = self.client_of(self.anes_user).get(f'/api/encounters/{enc.pk}')
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        codes = {row['line']: row for row in payload['codes']}
        first = codes['L1']
        self.assertEqual((first['anesthesia']['kind'], first['anesthesia']['role'], first['anesthesia']['minutes']),
                         ('time', 'crna', 27))
        self.assertEqual(first['second_check_anesthesia']['minutes'], 25)
        self.assertEqual((first['base_units'], codes['L2']['base_units']), (3, 4))
        self.assertIsNone(codes['L2']['second_check_anesthesia'])
        stored = {row['line']: row for row in round_.codes}
        for line, row in codes.items():
            self.assertEqual(row['reason'], customer.code_reason(stored[line]))
        problems = r.scan_customer().shape_problems(payload, {'keys': CONTRACT['encounter']['keys']})
        self.assertEqual(problems, [])
        # D-F-23: the detail and its poll within 22 and 19
        client = self.client_of(self.anes_user)
        with CaptureQueriesContext(connection) as detail:
            self.assertEqual(client.get(f'/api/encounters/{enc.pk}').status_code, 200)
        with CaptureQueriesContext(connection) as poll:
            self.assertEqual(client.get(f'/api/encounters/{enc.pk}', HTTP_X_CPT_POLL='1').status_code, 200)
        self.assertLessEqual(len(detail.captured_queries), 22)
        self.assertLessEqual(len(poll.captured_queries), 19)

    def test_a_claim_of_another_payer_shows_no_base_units_and_a_gi_round_none_of_it(self):
        enc, _round = self.coded(self.anes, self.anes_user, READER_ANES_BU, self.checker(25), insurance='commercial')
        codes = self.client_of(self.anes_user).get(f'/api/encounters/{enc.pk}').json()['codes']
        self.assertEqual([row['base_units'] for row in codes], [None, None])
        self.assertEqual(codes[0]['anesthesia']['kind'], 'time')
        gi_enc, _gi = self.coded(self.ws, self.user, READER_DX_BU, CHECKER_DX_BU)
        codes = self.client_of(self.user).get(f'/api/encounters/{gi_enc.pk}').json()['codes']
        self.assertTrue(codes)
        for row in codes:
            self.assertEqual((row['anesthesia'], row['second_check_anesthesia'], row['base_units']), (None, None, None))

    def report(self, enc, round_, kind, fmt, approve=()):
        for line in approve:
            row = next(item for item in round_.codes if item['line'] == line)
            models.CodeDecision.objects.create(encounter=enc, round=round_, line=line, code=row['code'],
                                               action=models.CodeDecision.APPROVE, reviewer=self.anes_user,
                                               reviewer_kind=self.anes_user.actor_kind)
        made = self.client_of(self.anes_user).post(f'/api/encounters/{enc.pk}/reports', data=json.dumps(
            {'kind': kind, 'fmt': fmt, 'round': round_.number}), content_type='application/json')
        self.assertIn(made.status_code, (200, 201), made.content)
        return f.report_bytes(made.json()['id'])

    def test_the_draft_pdf_prints_the_lines_and_says_at_5(self):
        enc, round_ = self.stored(25)
        first = round_.codes[0]
        self.assertEqual((first['status'], first['studio_reason']),
                         ('needs_review', result.STATED_ANESTHESIA.format(fields='its minutes')))
        content = self.report(enc, round_, 'draft', 'pdf')
        # the shipped scanner reads the report as a customer does: no hard rule catches a word of it - its format label
        # @5 among them (allowed beside @3 and @4); a soft hit is the fixture's own coding review's words
        scanner = r.scan_customer()
        hits = scanner.scan_pdf(scanner.read_pdf(content), scanner.scan_context(), 'draft')
        self.assertEqual([hit for hit in hits if hit['severity'] == 'hard'], [])
        text = r.pdf_words(content)
        for words in ('Anesthesia: Nurse anesthetist (CRNA) · Paid by anesthesia time · 08:02 to 08:29 · 27 minutes',
                      'CMS base units (Medicare): 3', "Second check's anesthesia details:", 'export@5',
                      result.STATED_ANESTHESIA.format(fields='its minutes')):
            with self.subTest(words=words):
                self.assertIn(' '.join(words.split()), text)

    def test_the_approved_excel_file_carries_the_lines_in_o_to_r_and_passes_its_gate(self):
        enc, round_ = self.stored(27)
        self.assertEqual(round_.codes[0]['status'], 'ready')
        content = self.report(enc, round_, 'approved', 'xlsx', approve=('L1',))
        self.assertEqual(physician_xlsx.problems(content), ())
        scanner = r.scan_customer()
        hits = scanner.scan_xlsx(scanner.read_xlsx(content), scanner.scan_context(), 'approved')
        self.assertEqual([hit for hit in hits if hit['severity'] == 'hard'], [])
        codes = rows_of(cells_of(content)['Approved codes'])
        self.assertEqual([codes[4][letter][1] for letter in 'OPQR'], list(physician_xlsx.HEADERS[14:]))
        row = codes[5]
        self.assertEqual(row['O'][1], 'Nurse anesthetist (CRNA) · Paid by anesthesia time · 08:02 to 08:29 · 27 minutes · '
                                      'physical status P2 · Monitored anesthesia care · 2026-10-05')
        self.assertEqual((row['P'], row['Q']), (('number', '27', 3), ('number', '3', 3)))
        self.assertNotIn('R', row)  # the second check states the line's own details
        about = {item['A'][1]: item.get('B') for item in rows_of(cells_of(content)['About this file']).values()}
        self.assertEqual(about['Report format'][1], 'Excel · cpt-studio-customer-export@5')

    def test_every_time_of_its_reports_is_in_the_practice_s_zone_and_names_it(self):
        """DA-27, in New York: coded and approved, a diagnosis too, on a winter's evening and made in summer. The times of
        the anesthesia are the record's own words, which name no zone."""
        coded = datetime(2026, 12, 15, 1, 10, tzinfo=dt_timezone.utc)
        made = datetime(2027, 7, 1, 3, 30, tzinfo=dt_timezone.utc)
        zones.change(self.anes, 'America/New_York')
        with mock.patch.object(timezone, 'now', return_value=coded):
            enc, round_ = self.stored(27)
            for row in (round_.codes[0], round_.diagnoses[0]):
                models.CodeDecision.objects.create(encounter=enc, round=round_, line=row['line'], code=row['code'],
                                                   action=models.CodeDecision.APPROVE, reviewer=self.anes_user,
                                                   reviewer_kind=self.anes_user.actor_kind)
        for kind, fmt in (('draft', 'pdf'), ('approved', 'pdf'), ('approved', 'xlsx')):
            with self.subTest(report=(kind, fmt)):
                with mock.patch.object(timezone, 'now', return_value=made):
                    export = exports.create(enc, self.anes_user, kind, fmt, round_number=1)
                content = f.report_bytes(export.pk)
                text = r.pdf_words(content) if fmt == 'pdf' else ' '.join(
                    value for sheet in cells_of(content).values() for _kind, value, _style in sheet.values())
                self.assertIn('customer-export@5', text)
                self.assertIn('Z12.11', text)
                self.assertEqual(set(re.findall(report_times.TIME, text)),
                                 {'14 Dec 2026, 8:10 PM EST', '30 Jun 2027, 11:30 PM EDT'})
                rest = re.sub(report_times.TIME, '', text)
                self.assertNotIn('UTC', rest)
                self.assertEqual(set(re.findall(r'\d*:\d\d', rest)), {'08:02', '08:29'})

    def test_an_anesthesia_line_the_layout_cannot_rebuild_refuses_the_file(self):
        enc, round_ = self.stored(25)
        models.CodeDecision.objects.create(encounter=enc, round=round_, line='L1', code=TIME,
                                           action=models.CodeDecision.APPROVE, reviewer=self.anes_user,
                                           reviewer_kind=self.anes_user.actor_kind)
        snap = exports.snapshot(enc, round_, state.current_decisions(round_), exports.APPROVED, self.anes_user,
                                round_.finished_at)
        report = physician_report.build(snap, encounter=enc, round_=round_, all_lines=len(round_.codes))
        made = physician_xlsx.write(report, snap['items'], snap['release_3'])
        self.assertEqual(physician_xlsx.problems(made), ())
        self.assertEqual(rows_of(cells_of(made)['Approved codes'])[5]['R'][1].split(' · ')[3], '25 minutes')
        row = report.rows[0]
        for broken in (row.details[:-1], (*row.details[:-1], row.details[-1] + '.'),
                       (*row.details, 'CMS base units (Medicare): 9')):
            with self.subTest(details=broken[-1]):
                changed = dataclasses.replace(report, rows=(dataclasses.replace(row, details=tuple(broken)),))
                with self.assertRaises(physician_xlsx.Refused) as caught:
                    physician_xlsx.write(changed, snap['items'], snap['release_3'])
                self.assertEqual(caught.exception.args, ('line-notes-differ',))

    def test_the_bundle_and_the_practice_export_carry_the_keys_and_the_cap_sets_them_aside(self):
        enc, _round = self.stored(25)
        membership = models.Membership.objects.get(user=self.anes_user, workspace=self.anes)
        record = record_bundle.record_json(enc, membership)
        rows = record['document']['codes'] + [row for item in record['rounds'] for row in item['codes']]
        self.assertTrue(rows)
        for row in rows:
            self.assertLessEqual(set(record_bundle.ANESTHESIA_LINE_KEYS), set(row))
        self.assertEqual(record['document']['codes'][0]['base_units'], 3)
        files = [('record.json', b'{}'), (record_bundle.NOTICE_FILE, b'x')]
        plain = dict(record_bundle._without_line(files, record))['record.json']
        for row in json.loads(plain)['document']['codes'] + [row for item in json.loads(plain)['rounds']
                                                             for row in item['codes']]:
            self.assertFalse(set(record_bundle.ANESTHESIA_LINE_KEYS) & set(row))
        self.assertEqual(record_bundle.ANESTHESIA_LINE_KEYS, ('anesthesia', 'second_check_anesthesia', 'base_units'))
