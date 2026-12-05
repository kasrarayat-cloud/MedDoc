"""DS-19, the speech price, the worst case and the ceiling (dictation.speech.pricing, dictation.jobs; lane W). An injected
clock everywhere: no test reads or pins the calendar.

Mutations killed here: W-2 (the browser's duration used for the worst case), W-9 (the ceiling ignoring unknown runs; a
rate row that stops sends on a date).
"""
import dataclasses
import json
from datetime import date, datetime, timedelta, timezone as dt_timezone
from decimal import Decimal
from unittest import mock

from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone

from dictation import jobs, worker
from dictation import models as dm
from dictation.speech import audio, client, elevenlabs, fake, pricing
from tests import dictation_speech_support as speech
from tests import dictation_support as ds

RATE = pricing.rate_for('scribe_v2_medical')


class RateTableTests(SimpleTestCase):
    def test_one_dated_row_with_its_basis_and_no_end_date(self):
        self.assertEqual(len(pricing.RATES), 1)
        row = pricing.RATES[0]
        self.assertEqual((row.engine, row.usd_per_hour), ('scribe_v2_medical', Decimal('0.20')))
        self.assertEqual(date.fromisoformat(row.read_on).isoformat(), row.read_on)
        self.assertIn('$0.20 per hour', row.basis)
        self.assertEqual({field.name for field in dataclasses.fields(pricing.Rate)},
                         {'engine', 'usd_per_hour', 'read_on', 'basis'})  # no field could hold an end date

    def test_no_rate_stops_on_a_date(self):
        read_on = datetime.combine(date.fromisoformat(RATE.read_on), datetime.min.time(), tzinfo=dt_timezone.utc)
        for later in (timedelta(days=1), timedelta(days=366), timedelta(days=3650)):
            with self.subTest(later=later):
                self.assertEqual(pricing.rate_for('scribe_v2_medical', now=read_on + later), RATE)

    def test_a_missing_or_malformed_rate_refuses(self):
        for engine in ('scribe_v3', '', 'SCRIBE_V2_MEDICAL'):
            with self.subTest(engine=engine):
                with self.assertRaises(pricing.RateUnavailable):
                    pricing.rate_for(engine)
        for rows in ((), (RATE, RATE), (dataclasses.replace(RATE, usd_per_hour=Decimal('0.000000001')),),
                     (dataclasses.replace(RATE, usd_per_hour=Decimal('0')),),
                     (dataclasses.replace(RATE, usd_per_hour=Decimal('NaN')),),
                     (dataclasses.replace(RATE, usd_per_hour=0.2),)):
            with self.subTest(rows=rows), mock.patch.object(pricing, 'RATES', rows):
                with self.assertRaises(pricing.RateUnavailable):
                    pricing.rate_for('scribe_v2_medical')


class WorstCaseTests(SimpleTestCase):
    def test_fifteen_minutes_is_exactly_5011112_units(self):
        self.assertEqual(pricing.worst_case_units(900, RATE), 5_011_112)  # rounded up from 5,011,111.1
        self.assertEqual(pricing.usd(5_011_112), Decimal('0.05011112'))
        info = audio.info_for(900 * audio.BYTES_PER_SECOND)
        self.assertEqual(pricing.worst_case_units(info.whole_seconds, RATE), 5_011_112)

    def test_every_figure_rounds_up_to_a_whole_unit(self):
        self.assertEqual(pricing.worst_case_units(0, RATE), 11_112)  # 2 s of margin: 11,111.1 rounded up
        self.assertEqual(pricing.worst_case_units(1, RATE), 16_667)
        self.assertEqual(pricing.cost_units(61, RATE), 338_889)  # a 61-second run: 338,888.9 rounded up
        self.assertEqual(pricing.cost_units(60.2, RATE), 338_889)  # a part of a second is billed as a second
        self.assertEqual(pricing.cost_units(0, RATE), 0)
        for nonsense in (None, -1, float('inf'), float('nan'), '61', True):
            with self.subTest(nonsense=nonsense):
                self.assertIsNone(pricing.cost_units(nonsense, RATE))

    def test_the_worst_case_takes_whole_seconds_counted_from_samples(self):
        for nonsense in (1.5, -1, '900', None):
            with self.subTest(nonsense=nonsense):
                with self.assertRaises(ValueError):
                    pricing.worst_case_units(nonsense, RATE)


@override_settings(DICTATION_CEILING_USD='3')
class CeilingTests(TestCase):
    def setUp(self):
        workspace = ds.practice()
        _, self.membership = ds.reviewer(workspace)
        self.dictation = ds.dictation(self.membership, state=dm.Dictation.TRANSCRIBING)

    def run_of(self, state, *, worst=1_000_000, cost=None, sent=True, http_status=None, usage=None, purpose='transcribe'):
        return dm.DictationRun.objects.create(
            dictation=self.dictation, purpose=purpose, account=jobs.ACCOUNT_OF[purpose], state=state, sent=sent,
            request_sha256='0' * 64, worst_case_units=worst, cost_units=cost, http_status=http_status,
            usage=usage or {})

    def test_a_run_of_unknown_cost_counts_at_its_reserve(self):
        self.run_of(dm.DictationRun.UNKNOWN, worst=7_000_000)
        self.run_of(dm.DictationRun.SUCCEEDED, worst=9_000_000)  # succeeded, but no priced cost: its reserve
        # a 5xx answered with no usage is not billed: the coder's reading (studio/jobs.py _held_cost; the review
        # repair's FAIL-3), so it holds nothing
        self.run_of(dm.DictationRun.FAILED, worst=2_000_000, http_status=500)
        self.assertEqual(jobs.spent_units(self.dictation), 16_000_000)
        self.assertEqual(jobs.spent_usd(self.dictation), Decimal('0.16'))

    def test_what_counts_nothing_and_what_counts_its_price(self):
        self.run_of(dm.DictationRun.NOT_SENT)
        self.run_of(dm.DictationRun.CANCELLED)
        self.run_of(dm.DictationRun.SUCCEEDED, sent=False)  # the fake or a replay: calls nothing, bills nothing
        self.run_of(dm.DictationRun.FAILED, http_status=401)  # an answered refusal
        self.run_of(dm.DictationRun.SUCCEEDED, cost=338_889)
        self.assertEqual(jobs.spent_units(self.dictation), 338_889)
        dm.DictationRun.objects.create(dictation=self.dictation, purpose='transcribe', account='elevenlabs',
                                       state=dm.DictationRun.UNKNOWN, sent=True, request_sha256='1' * 64)
        self.assertEqual(jobs.spent_units(self.dictation), 338_889 + jobs.ceiling_units())  # no reserve known

    def test_spent_plus_the_worst_case_over_the_ceiling_refuses_and_writes_nothing(self):
        ceiling = jobs.ceiling_units()
        self.assertEqual(ceiling, 300_000_000)
        self.run_of(dm.DictationRun.UNKNOWN, worst=ceiling - 100)
        dm.DictationRun.objects.filter(dictation=self.dictation).update(reconciled_at=timezone.now(),
                                                                        reconciled_by='Synthetic Operator')
        before = dm.DictationRun.objects.count()
        with self.assertRaises(jobs.CeilingReached):
            jobs.reserve_run(self.dictation, 'transcribe', 101)
        self.assertEqual(dm.DictationRun.objects.count(), before)
        made = jobs.reserve_run(self.dictation, 'transcribe', 100)  # exactly at the ceiling still fits
        self.assertEqual((made.state, made.worst_case_units), (dm.DictationRun.RESERVED, 100))

    def test_speech_and_notes_share_one_ceiling(self):
        self.run_of(dm.DictationRun.SUCCEEDED, purpose='write_note', cost=299_000_000)
        with self.assertRaises(jobs.CeilingReached):
            jobs.reserve_run(self.dictation, 'transcribe', 5_011_112)
        self.assertEqual(jobs.reserve_run(self.dictation, 'transcribe', 1_000_000).purpose, 'transcribe')


@override_settings(DICTATION='on', SPEECH_AUTHORIZATION_REF='docs/foundation/rulings/synthetic-speech-go.md',
                   SYNTHETIC_ONLY=True, DICTATION_CEILING_USD='3')
class WorkerMoneyTests(TestCase):
    """The worker's own figures: the worst case from the WAV's samples, a missing rate, a clock a year on."""

    def setUp(self):
        workspace = ds.practice()
        _, self.membership = ds.reviewer(workspace)

    def transcribe(self, parts, *, transport, now=None, page_total=None):
        with speech.memory_store() as store:
            dictation, job = speech.recorded(self.membership, parts, store=store)
            if page_total is not None:  # what the page declared at Finish and its browser clock said
                dm.Dictation.objects.filter(pk=dictation.pk).update(byte_total=page_total, audio_ms=page_total // 32)
            with mock.patch.object(client, 'engine', return_value=transport), \
                    mock.patch('dictation.sweeps.run', return_value={}):
                worker.tick(now or timezone.now(), engine=transport)
        dictation.refresh_from_db()
        return dictation, dm.DictationRun.objects.filter(dictation=dictation).order_by('created_at').last()

    def test_the_worst_case_comes_from_the_wavs_samples_never_the_browsers_figure(self):
        transport = fake.FakeTransport(bills=True)
        three_seconds = [speech.pcm(16_000), speech.pcm(16_000, start=16_000), speech.pcm(16_000, start=32_000)]
        dictation, run = self.transcribe(three_seconds, transport=transport, page_total=32_000)
        self.assertEqual(run.worst_case_units, pricing.worst_case_units(3, RATE))
        self.assertNotEqual(run.worst_case_units, pricing.worst_case_units(1, RATE))
        self.assertIn('3 s counted from the samples', run.worst_case_basis)

    def test_a_clock_a_year_past_the_basis_date_still_sends(self):
        transport = fake.FakeTransport(bills=True)
        read_on = datetime.combine(date.fromisoformat(RATE.read_on), datetime.min.time(), tzinfo=dt_timezone.utc)
        dictation, run = self.transcribe([speech.pcm(16_000)], transport=transport,
                                         now=read_on + timedelta(days=366))
        self.assertEqual(len(transport.sent), 1)
        self.assertEqual((run.state, dictation.state), (dm.DictationRun.SUCCEEDED, dm.Dictation.TRANSCRIBED))
        self.assertEqual(run.cost_units, pricing.cost_units(1.0, RATE))  # the vendor's duration, priced

    def test_a_missing_rate_sends_nothing(self):
        transport = fake.FakeTransport(bills=True)
        with mock.patch.object(pricing, 'RATES', ()):
            dictation, run = self.transcribe([speech.pcm(16_000)], transport=transport)
        self.assertEqual((transport.sent, run), ([], None))
        self.assertEqual((dictation.state, dictation.failure_kind), (dm.Dictation.FAILED, jobs.UNAVAILABLE))

    def test_the_ceiling_refuses_a_send_and_sends_nothing(self):
        transport = fake.FakeTransport(bills=True)
        with override_settings(DICTATION_CEILING_USD='0.0001'):  # 10,000 units: less than 1 s's worst case
            dictation, run = self.transcribe([speech.pcm(16_000)], transport=transport)
        self.assertEqual((transport.sent, run), ([], None))
        self.assertEqual((dictation.state, dictation.failure_kind), (dm.Dictation.FAILED, jobs.CEILING))

    def test_the_fake_bills_nothing(self):
        transport = fake.FakeTransport()
        dictation, run = self.transcribe([speech.pcm(16_000)], transport=transport)
        self.assertEqual((run.worst_case_units, run.cost_units, run.sent), (0, None, False))
        self.assertEqual(jobs.spent_units(dictation), 0)
