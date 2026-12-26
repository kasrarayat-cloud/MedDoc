"""The recording's upload and its Finish (lane A; DS-11; revision 5's V1-D-24): an odd byte count, an empty body, a body
over 480,000 bytes, a segment past the recording's length or its 60 pieces, an index that is missing or no number, a
segment after Finish, the same index with other bytes and the same key on another index are each refused and store
nothing; a true repeat answers the stored row; V1-D-24's offset headers are digits and commas only, press and pre-roll
lists of equal length, stored on the segment verbatim; the member's segment limit answers 429; Finish needs the count and
the byte total of the stored segments, numbered 1 to the count, and X-Dictation-Capture's two counts, and queues the
transcription. Synthetic PCM only (a sawtooth, no voice)."""
from __future__ import annotations

import hashlib

from django.test import override_settings

from dictation import models as dm
from dictation import views
from studio import models
from tests import dictation_support as ds
from tests.test_dictation_api import REQUEST_ID, DictationCase, pcm


class SegmentCase(DictationCase):
    def setUp(self):
        super().setUp()
        self.dictation = ds.dictation(self.membership)

    def assertStoredNothing(self, writes_before, rows_before=0):
        self.assertEqual(len(self.store.writes), writes_before)
        self.assertEqual(dm.AudioSegment.objects.filter(dictation=self.dictation).count(), rows_before)


class SegmentTests(SegmentCase):
    def test_a_segment_is_stored_with_its_offsets_and_a_true_repeat_answers_the_stored_row(self):
        data = pcm(2000)
        key = '0f8fad5b-d9cb-469f-a165-70867728950e'
        before = self.dictation.last_change_at
        response = self.segment(self.dictation, 1, data, key=key, x_dictation_presses='0,1500',
                                x_dictation_prerolls='400,6400', x_dictation_releases='1999')
        self.assertEqual(response.status_code, 201, response.content)
        row = dm.AudioSegment.objects.get(dictation=self.dictation)
        self.assertEqual(response.json(), {'id': row.pk, 'index': 1, 'size': 4000,
                                           'sha256': hashlib.sha256(data).hexdigest()})
        self.assertEqual((row.presses, row.prerolls, row.releases), ('0,1500', '400,6400', '1999'))
        self.assertEqual((str(row.client_key), row.request_id), (key, REQUEST_ID))
        self.assertEqual(self.store.files[(str(self.dictation.pk), row.stored_name)], data)
        self.dictation.refresh_from_db()
        self.assertGreater(self.dictation.last_change_at, before)
        repeat = self.segment(self.dictation, 1, data, key=key, x_dictation_presses='0,1500',
                              x_dictation_prerolls='400,6400', x_dictation_releases='1999')
        self.assertEqual((repeat.status_code, repeat.json()), (200, response.json()))
        self.assertEqual(len(self.store.writes), 1)
        self.assertFalse(models.AuditEvent.objects.exists())  # no audit row per segment (DS-D-48)
        # absent and empty offset headers are both "none"
        self.assertEqual(self.segment(self.dictation, 2, pcm(10)).status_code, 201)
        self.assertEqual(self.segment(self.dictation, 3, pcm(10), x_dictation_presses='', x_dictation_prerolls='',
                                      x_dictation_releases='').status_code, 201)
        self.assertEqual(list(dm.AudioSegment.objects.filter(dictation=self.dictation, index__gt=1).values_list(
            'presses', 'prerolls', 'releases')), [('', '', ''), ('', '', '')])

    def test_the_body_refusals_store_nothing(self):
        writes = len(self.store.writes)
        cases = (
            ('an odd byte count', self.segment(self.dictation, 1, pcm(100) + b'\x00'), 400, 'segment_not_whole'),
            ('one byte', self.segment(self.dictation, 1, b'\x01'), 400, 'segment_not_whole'),
            ('an empty body', self.segment(self.dictation, 1, b''), 400, 'segment_empty'),
            ('over 480,000 bytes', self.segment(self.dictation, 1, b'\x00\x01' * 240_001), 413, 'segment_too_large'),
            ('not raw audio', self.client.post(f'/api/dictations/{self.dictation.pk}/segments', pcm(10),
                                               content_type='text/plain', HTTP_X_DICTATION_SEGMENT='1',
                                               HTTP_X_DICTATION_KEY='0f8fad5b-d9cb-469f-a165-70867728950e'),
             400, 'segment_raw_only'),
            ('a form', self.client.post(f'/api/dictations/{self.dictation.pk}/segments', {'audio': 'x'},
                                        HTTP_X_DICTATION_SEGMENT='1',
                                        HTTP_X_DICTATION_KEY='0f8fad5b-d9cb-469f-a165-70867728950e'),
             400, 'segment_raw_only'),
        )
        for label, response, status, name in cases:
            with self.subTest(case=label):
                self.assertRefusedWith(response, status, name)
        self.assertStoredNothing(writes)
        self.assertEqual(self.segment(self.dictation, 1, b'\x00\x01' * 240_000).status_code, 201)  # 480,000 exactly

    def test_an_index_that_is_no_number_or_past_the_last_piece_and_a_key_that_is_no_uuid_are_refused(self):
        writes = len(self.store.writes)
        for index in ('', '0', '01', '+1', '-1', 'one', '1.0', ' 1', '1 ', '١', '1000'):
            with self.subTest(index=repr(index)):
                self.assertRefusedWith(self.segment(self.dictation, index, pcm(10)), 400, 'segment_index_required')
        for index in (61, 480, 999):
            with self.subTest(index=index):
                self.assertRefusedWith(self.segment(self.dictation, index, pcm(10)), 409, 'recording_full')
        missing = self.client.post(f'/api/dictations/{self.dictation.pk}/segments', pcm(10),
                                   content_type='application/octet-stream',
                                   HTTP_X_DICTATION_KEY='0f8fad5b-d9cb-469f-a165-70867728950e')
        self.assertRefusedWith(missing, 400, 'segment_index_required')
        for key in ('', 'key-1', '0f8fad5bd9cb469fa16570867728950e', '{0f8fad5b-d9cb-469f-a165-70867728950e}'):
            with self.subTest(key=repr(key)):
                self.assertRefusedWith(self.segment(self.dictation, 1, pcm(10), key=key), 400, 'segment_key_required')
        self.assertStoredNothing(writes)
        self.assertEqual(self.segment(self.dictation, 60, pcm(10)).status_code, 201)

    def test_the_same_index_with_other_bytes_or_key_and_a_key_on_another_index_are_refused(self):
        key = '0f8fad5b-d9cb-469f-a165-70867728950e'
        self.assertEqual(self.segment(self.dictation, 1, pcm(100), key=key).status_code, 201)
        writes = len(self.store.writes)
        self.assertRefusedWith(self.segment(self.dictation, 1, pcm(100, seed=2), key=key), 409, 'segment_conflict')
        self.assertRefusedWith(self.segment(self.dictation, 1, pcm(100)), 409, 'segment_conflict')  # another key
        self.assertRefusedWith(self.segment(self.dictation, 2, pcm(100), key=key), 409, 'segment_conflict')
        self.assertStoredNothing(writes, rows_before=1)

    @override_settings(DICTATION_MAX_SECONDS=30)
    def test_a_segment_past_the_recordings_length_is_refused_whole_never_cut(self):
        cap = 30 * views.BYTES_PER_SECOND  # 960,000 bytes at 30 s
        self.assertEqual(self.segment(self.dictation, 1, b'\x00\x01' * 240_000).status_code, 201)
        self.assertEqual(self.segment(self.dictation, 2, b'\x00\x01' * 239_999).status_code, 201)
        writes = len(self.store.writes)
        self.assertRefusedWith(self.segment(self.dictation, 3, pcm(2)), 409, 'recording_full')
        self.assertStoredNothing(writes, rows_before=2)
        self.assertEqual(sum(dm.AudioSegment.objects.filter(dictation=self.dictation).values_list('size', flat=True)),
                         cap - 2)
        self.assertEqual(self.segment(self.dictation, 3, pcm(1)).status_code, 201)  # exactly the cap is allowed
        self.assertRefusedWith(self.segment(self.dictation, 4, pcm(1)), 409, 'recording_full')

    def test_a_segment_after_finish_is_refused(self):
        self.assertEqual(self.segment(self.dictation, 1, pcm(100)).status_code, 201)
        self.assertEqual(self.finish(self.dictation, 1, 200).status_code, 200)
        writes = len(self.store.writes)
        self.assertRefusedWith(self.segment(self.dictation, 2, pcm(100)), 409, 'dictation_finished')
        for state in (dm.Dictation.TRANSCRIBING, dm.Dictation.REVIEW, dm.Dictation.SIGNED, dm.Dictation.FAILED):
            with self.subTest(state=state):
                other = ds.dictation(self.membership, state=state)
                self.assertRefusedWith(self.segment(other, 1, pcm(100)), 409, 'dictation_finished')
        self.assertEqual(len(self.store.writes), writes)


class CaptureHeaderTests(SegmentCase):
    """V1-D-24: each offset header is digits and commas only, press and pre-roll lists are of equal length, and each
    value fits the segment (a press inside it, a release at most its end, a pre-roll at most DICTATION_PREROLL_MS x 16)."""

    def test_every_other_shape_is_refused_and_stores_nothing(self):
        writes = len(self.store.writes)
        samples = 1000
        bad = (
            {'x_dictation_presses': 'a'}, {'x_dictation_presses': '1,,2', 'x_dictation_prerolls': '1,1,1'},
            {'x_dictation_presses': ',1', 'x_dictation_prerolls': ',1'}, {'x_dictation_presses': '1,', 'x_dictation_prerolls': '1,'},
            {'x_dictation_presses': '1 2', 'x_dictation_prerolls': '1 2'}, {'x_dictation_presses': '-1', 'x_dictation_prerolls': '1'},
            {'x_dictation_presses': '1, 2', 'x_dictation_prerolls': '1, 2'},  # int() would read ' 2' as 2
            {'x_dictation_releases': ' 5'}, {'x_dictation_releases': '5\t'},
            {'x_dictation_presses': '١', 'x_dictation_prerolls': '1'}, {'x_dictation_presses': '1;2', 'x_dictation_prerolls': '1;2'},
            {'x_dictation_presses': '12345678', 'x_dictation_prerolls': '1'},
            {'x_dictation_releases': '5,'}, {'x_dictation_releases': '0x10'}, {'x_dictation_prerolls': '+5', 'x_dictation_presses': '5'},
            # press and pre-roll lists of unequal length
            {'x_dictation_presses': '1,2', 'x_dictation_prerolls': '3'}, {'x_dictation_presses': '1'},
            {'x_dictation_prerolls': '400'},
            # values that do not fit the segment
            {'x_dictation_presses': str(samples), 'x_dictation_prerolls': '0'},
            {'x_dictation_releases': str(samples + 1)},
            {'x_dictation_presses': '0', 'x_dictation_prerolls': '6401'},
        )
        for headers in bad:
            with self.subTest(headers=headers):
                self.assertRefusedWith(self.segment(self.dictation, 1, pcm(samples), **headers), 400,
                                       'segment_timing_unreadable')
        self.assertStoredNothing(writes)
        ok = self.segment(self.dictation, 1, pcm(samples), x_dictation_presses=str(samples - 1),
                          x_dictation_prerolls='6400', x_dictation_releases=str(samples))
        self.assertEqual(ok.status_code, 201, ok.content)

    @override_settings(DICTATION_PREROLL_MS=300)
    def test_the_pre_roll_bound_follows_the_setting(self):
        self.assertRefusedWith(self.segment(self.dictation, 1, pcm(100), x_dictation_presses='0',
                                            x_dictation_prerolls='4801'), 400, 'segment_timing_unreadable')
        self.assertEqual(self.segment(self.dictation, 1, pcm(100), x_dictation_presses='0',
                                      x_dictation_prerolls='4800').status_code, 201)


class SegmentLimitTests(SegmentCase):
    @override_settings(DICTATION_SEGMENT_LIMIT_PER_MEMBER=(2, 600))
    def test_over_the_members_segment_limit_the_answer_is_429_and_nothing_is_stored(self):
        for index in (1, 2):
            self.assertEqual(self.segment(self.dictation, index, pcm(10)).status_code, 201)
        response = self.segment(self.dictation, 3, pcm(10))
        self.assertEqual(response.status_code, 429)
        self.assertEqual(response.json()['error'], 'rate_limited')
        self.assertGreaterEqual(int(response['Retry-After']), 1)
        self.assertEqual(dm.AudioSegment.objects.filter(dictation=self.dictation).count(), 2)
        self.assertEqual(self.segment(self.dictation, 3, pcm(10)).status_code, 429)
        events = list(models.SecurityEvent.objects.filter(event='dictation.rate_limited'))
        self.assertEqual(len(events), 1)  # the window's first refusal only
        self.assertEqual(events[0].data, {'scope': views.SEGMENT_SCOPE, 'limit': 2, 'window_seconds': 600})
        self.assertEqual((events[0].actor_id, events[0].workspace_id), (self.user.pk, self.ws.pk))


class FinishTests(SegmentCase):
    def upload(self, *sizes):
        rows = []
        for index, samples in enumerate(sizes, start=1):
            response = self.segment(self.dictation, index, pcm(samples, seed=index))
            self.assertEqual(response.status_code, 201, response.content)
            rows.append(response.json())
        return rows

    def test_finish_stores_the_counts_queues_the_transcription_and_records_ids_and_counts(self):
        rows = self.upload(1000, 700, 300)
        total = sum(row['size'] for row in rows)
        response = self.finish(self.dictation, 3, total, capture='2,1')
        self.assertEqual(response.status_code, 200, response.content)
        joined = hashlib.sha256('\n'.join(row['sha256'] for row in rows).encode('ascii')).hexdigest()
        job = dm.DictationJob.objects.get(dictation=self.dictation)
        self.assertEqual(response.json(), {'id': str(self.dictation.pk), 'state': 'transcribing', 'segment_count': 3,
                                           'byte_total': total, 'segments_sha256': joined, 'job': job.pk})
        self.assertEqual((job.kind, job.state, job.requested_by_id), ('transcribe', 'queued', self.user.pk))
        self.dictation.refresh_from_db()
        self.assertEqual((self.dictation.state, self.dictation.segment_count, self.dictation.byte_total,
                          self.dictation.capture_drift_takes, self.dictation.capture_clipped_takes),
                         ('transcribing', 3, total, 2, 1))
        self.assertIsNotNone(self.dictation.finished_at)
        event = models.AuditEvent.objects.get(event='dictation.finished')
        self.assertEqual(event.data, {'dictation': str(self.dictation.pk), 'count': 3, 'bytes': total,
                                      'segments_sha256': joined})
        # the page's repeat answers the stored values; other values are refused
        again = self.finish(self.dictation, 3, total, capture='2,1')
        self.assertEqual((again.status_code, again.json()), (200, response.json()))
        self.assertRefusedWith(self.finish(self.dictation, 3, total, capture='0,0'), 409, 'already_finished')
        self.assertEqual(dm.DictationJob.objects.filter(dictation=self.dictation).count(), 1)
        self.assertEqual(models.AuditEvent.objects.filter(event='dictation.finished').count(), 1)

    def test_each_refusal_writes_nothing(self):
        rows = self.upload(500, 500)
        total = sum(row['size'] for row in rows)
        empty = ds.dictation(self.membership)
        gap = ds.dictation(self.membership)
        for index in (1, 3):
            self.assertEqual(self.segment(gap, index, pcm(10)).status_code, 201)
        cases = (
            ('no counts', self.post_json(f'/api/dictations/{self.dictation.pk}/finish', {},
                                         HTTP_X_DICTATION_CAPTURE='0,0'), 400, 'finish_counts_required'),
            ('a negative count', self.finish(self.dictation, -1, total), 400, 'finish_counts_required'),
            ('a count as text', self.finish(self.dictation, '2', total), 400, 'finish_counts_required'),
            ('a total as a boolean', self.finish(self.dictation, 2, True), 400, 'finish_counts_required'),
            ('no capture counts', self.post_json(f'/api/dictations/{self.dictation.pk}/finish',
                                                 {'segment_count': 2, 'byte_total': total}), 400, 'capture_unreadable'),
            ('one capture count', self.finish(self.dictation, 2, total, capture='1'), 400, 'capture_unreadable'),
            ('three capture counts', self.finish(self.dictation, 2, total, capture='1,2,3'), 400, 'capture_unreadable'),
            ('capture words', self.finish(self.dictation, 2, total, capture='a,b'), 400, 'capture_unreadable'),
            ('capture with a semicolon', self.finish(self.dictation, 2, total, capture='1;2'), 400, 'capture_unreadable'),
            ('capture too long', self.finish(self.dictation, 2, total, capture='1234567,1'), 400, 'capture_unreadable'),
            ('capture with a space', self.finish(self.dictation, 2, total, capture='1, 2'), 400, 'capture_unreadable'),
            ('a count short', self.finish(self.dictation, 1, total), 409, 'recording_incomplete'),
            ('a count over', self.finish(self.dictation, 3, total), 409, 'recording_incomplete'),
            ('a byte total off', self.finish(self.dictation, 2, total - 2), 409, 'recording_incomplete'),
            ('nothing recorded', self.finish(empty, 0, 0), 409, 'nothing_recorded'),
            ('a missing piece', self.finish(gap, 2, 40), 409, 'recording_incomplete'),
        )
        for label, response, status, name in cases:
            with self.subTest(case=label):
                self.assertRefusedWith(response, status, name)
        for item in (self.dictation, empty, gap):
            item.refresh_from_db()
            self.assertEqual((item.state, item.finished_at, item.capture_drift_takes),
                             (dm.Dictation.RECORDING, None, None))
        self.assertFalse(dm.DictationJob.objects.exists())
        self.assertFalse(models.AuditEvent.objects.filter(event='dictation.finished').exists())
