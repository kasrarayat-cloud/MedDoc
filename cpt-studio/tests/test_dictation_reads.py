"""Dictation's read records and the times its reads show (lane A; DS-13, SPEC 3.10; revision 5's V1-D-3, V1-D-4,
V1-D-11): each of the four kinds writes its row, naming the dictation in its filters and holding no text; a row that
cannot be written answers 503 and sends no byte; the detail writes one row a minute per sign-in and dictation, polled or
read back after an act; each part of the recording writes its own row; the console's reads page filters by each kind;
every time a read shows is the print zone's, named (14 Jan 2027 21:30 America/Los_Angeles reads "Signed 14 Jan 2027,
9:30 PM PST"), never UTC, and with the zone's data removed the reads answer V1-D-3's sentence and carry no time. The
recording and both files run twice, FILES_ENCRYPTION pinned off and on with a test key, through lane F's real store.
Synthetic data only; every file a test stores is in a temporary folder the test removes."""
from __future__ import annotations

import base64
import datetime as dt
import json
import os
import tempfile
import uuid
import zoneinfo
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.db import DatabaseError
from django.test import RequestFactory, override_settings

from dictation import audio_store, reads, recording_key, views
from dictation import models as dm
from studio import file_crypto, models, read_audit, request_meta
from tests import dictation_support as ds
from tests.support import operator as ops
from tests.test_dictation_api import (DictationCase, FakeStore, doctor_client, machine_transcript, pcm, with_files,
                                      with_wav)
from tests.test_frontend import PLAIN_STATIC

UTC = dt.timezone.utc
JANUARY = dt.datetime(2027, 1, 15, 5, 30, tzinfo=UTC)  # 21:30 America/Los_Angeles on 14 Jan 2027 (PST, UTC-8)
JULY = dt.datetime(2027, 7, 15, 4, 30, tzinfo=UTC)  # 21:30 America/Los_Angeles on 14 Jul 2027 (PDT, UTC-7)
TEXT_MARKERS = ('ZZPATIENTZZ', 'cecum', 'Synthetic Endoscopy Center', 'Dr Reviewer Synthetic')


def write_fails():
    """Every AccessRecord write fails, as a full disk or a lost connection would make it (tests/test_read_audit.py)."""
    return mock.patch.object(models.AccessRecord.objects, 'create', side_effect=DatabaseError('synthetic failure'))


def big_wav(data_bytes: int) -> bytes:
    """A 16 kHz mono 16-bit WAV holding ``data_bytes`` bytes of a synthetic ramp (built fast: no per-sample packing)."""
    import io
    import wave
    out = io.BytesIO()
    with wave.open(out, 'wb') as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(16000)
        handle.writeframes((bytes(range(256)) * (data_bytes // 256 + 1))[:data_bytes])
    return out.getvalue()


@override_settings(STORAGES=PLAIN_STATIC)
class ReadRowTests(DictationCase):
    def setUp(self):
        super().setUp()
        self.unsigned = ds.dictation(self.membership, state=dm.Dictation.REVIEW)
        self.wav = with_wav(self.store, self.unsigned)
        machine_transcript(self.unsigned, 'The cecum was reached.', state=dm.Dictation.REVIEW)
        self.signed = ds.dictation(self.membership, state=dm.Dictation.SIGNED)
        self.files = with_files(self.store, self.signed)

    def only_row(self, kind):
        rows = self.records(view=kind)
        self.assertEqual(len(rows), 1, kind)
        row = rows[0]
        self.assertEqual((row.outcome, row.actor_id, row.actor_role, row.workspace_id, row.encounter_ids),
                         (read_audit.SERVED, self.user.pk, 'reviewer', self.ws.pk, []))
        text = json.dumps(row.filters)
        for marker in TEXT_MARKERS:
            self.assertNotIn(marker, text)
        return row

    def test_each_kind_writes_one_row_naming_the_dictation_and_no_text(self):
        listing = self.client.get('/api/dictations')
        self.assertEqual(listing.status_code, 200)
        row = self.only_row(read_audit.DICTATION_LIST)
        shown = [item['id'] for item in listing.json()['dictations']]
        self.assertEqual(row.filters, {'dictations': shown})
        self.assertEqual((row.count, shown), (2, [str(self.unsigned.pk), str(self.signed.pk)]))
        self.assertIsNotNone(row.as_of)
        self.assertEqual(self.client.get(f'/api/dictations/{self.unsigned.pk}').status_code, 200)
        self.assertEqual(self.only_row(read_audit.DICTATION_DETAIL).filters, {'dictation': str(self.unsigned.pk)})
        part = self.client.get(f'/api/dictations/{self.unsigned.pk}/audio?part=0')
        self.assertEqual((part.status_code, part.content), (200, self.wav))
        self.assertEqual(self.only_row(read_audit.DICTATION_AUDIO).filters,
                         {'dictation': str(self.unsigned.pk), 'part': 0})
        pdf = self.client.get(f'/api/dictations/{self.signed.pk}/files/pdf')
        self.assertEqual((pdf.status_code, pdf.content, pdf['Content-Type']), (200, self.files['pdf'],
                                                                               'application/pdf'))
        self.assertEqual(pdf['Content-Disposition'], 'attachment; filename="QuillMD-note-DS-SYNTH-v1.pdf"')
        self.assertEqual(self.only_row(read_audit.DICTATION_FILE).filters,
                         {'dictation': str(self.signed.pk), 'format': 'pdf'})
        docx = self.client.get(f'/api/dictations/{self.signed.pk}/files/docx')
        self.assertEqual((docx.status_code, docx.content), (200, self.files['docx']))
        self.assertTrue(docx['Content-Type'].startswith('application/vnd.openxmlformats-officedocument'))
        self.assertEqual(len(self.records(view=read_audit.DICTATION_FILE)), 2)

    def test_a_row_that_cannot_be_written_answers_503_and_sends_no_byte(self):
        sentence = {'error': read_audit.NOT_RECORDED, 'details': {}}
        for path in ('/api/dictations', f'/api/dictations/{self.unsigned.pk}',
                     f'/api/dictations/{self.unsigned.pk}/audio?part=0', f'/api/dictations/{self.signed.pk}/files/pdf',
                     f'/api/dictations/{self.signed.pk}/files/docx'):
            with self.subTest(path=path), write_fails():
                response = self.client.get(path)
                self.assertEqual((response.status_code, response.json()), (503, sentence))
                self.assertNotIn(b'RIFF', response.content)
                self.assertNotIn(b'PDF', response.content)
                self.assertNotIn(b'ZZPATIENTZZ', response.content)
        self.assertEqual(self.records(), [])

    def test_the_detail_writes_one_row_a_minute_per_sign_in_polled_or_read_back_after_an_act(self):
        path = f'/api/dictations/{self.unsigned.pk}'
        self.assertEqual(self.client.get(path).status_code, 200)
        self.assertEqual(self.client.get(path, HTTP_X_CPT_POLL='1').status_code, 200)  # a poll
        self.assertEqual(self.client.post(f'/api/dictations/{ds.dictation(self.membership).pk}/discard').status_code,
                         200)  # an act, then the detail read back
        self.assertEqual(self.client.get(path).status_code, 200)
        self.assertEqual(len(self.records(view=read_audit.DICTATION_DETAIL)), 1)
        # another sign-in of the same doctor writes its own row; another dictation is its own row
        self.assertEqual(doctor_client(self.user).get(path).status_code, 200)
        self.assertEqual(self.client.get(f'/api/dictations/{self.signed.pk}').status_code, 200)
        self.assertEqual(len(self.records(view=read_audit.DICTATION_DETAIL)), 3)
        # a minute later the same sign-in records again
        later = dt.datetime.now(UTC) + dt.timedelta(seconds=settings.READ_AUDIT_DETAIL_DEDUPE_SECONDS + 1)
        with mock.patch('dictation.reads.timezone.now', return_value=later):
            self.assertEqual(self.client.get(path).status_code, 200)
        self.assertEqual(len(self.records(view=read_audit.DICTATION_DETAIL)), 4)

    def test_the_list_writes_one_row_a_minute_for_the_same_dictations_in_the_same_order(self):
        for _ in range(3):
            self.assertEqual(self.client.get('/api/dictations').status_code, 200)
        self.assertEqual(len(self.records(view=read_audit.DICTATION_LIST)), 1)
        newer = ds.dictation(self.membership)  # the list now shows another dictation: its own row
        self.assertEqual(self.client.get('/api/dictations').json()['dictations'][0]['id'], str(newer.pk))
        self.assertEqual(len(self.records(view=read_audit.DICTATION_LIST)), 2)
        self.assertEqual(doctor_client(self.user).get('/api/dictations').status_code, 200)  # another sign-in
        self.assertEqual(len(self.records(view=read_audit.DICTATION_LIST)), 3)
        later = dt.datetime.now(UTC) + dt.timedelta(seconds=settings.READ_AUDIT_DETAIL_DEDUPE_SECONDS + 1)
        with mock.patch('dictation.reads.timezone.now', return_value=later):
            self.assertEqual(self.client.get('/api/dictations').status_code, 200)
        self.assertEqual(len(self.records(view=read_audit.DICTATION_LIST)), 4)
        rows = self.records(view=read_audit.DICTATION_LIST)
        self.assertEqual(rows[0].filters['dictations'], [str(self.unsigned.pk), str(self.signed.pk)])
        self.assertEqual(rows[1].filters['dictations'], [str(newer.pk), str(self.unsigned.pk), str(self.signed.pk)])

    def test_each_part_of_the_recording_writes_its_own_row_and_the_parts_join_to_the_stored_wav(self):
        long = ds.dictation(self.membership, state=dm.Dictation.TRANSCRIBED)
        data = big_wav(views.AUDIO_PART_BYTES + 100_000)
        saved = self.store.store_wav(long, data)
        dm.Dictation.objects.filter(pk=long.pk).update(wav_name=saved.name, wav_sha256=saved.sha256, wav_size=saved.size)
        detail = self.client.get(f'/api/dictations/{long.pk}').json()
        self.assertEqual(detail['audio'], {'parts': 2, 'bytes': len(data), 'ms': None})
        parts = [self.client.get(f'/api/dictations/{long.pk}/audio?part={n}') for n in (0, 1)]
        self.assertEqual([part.status_code for part in parts], [200, 200])
        self.assertTrue(parts[0].content.startswith(b'RIFF'))
        self.assertEqual(len(parts[0].content), views.AUDIO_PART_BYTES)
        self.assertEqual(parts[0].content + parts[1].content, data)
        rows = self.records(view=read_audit.DICTATION_AUDIO)
        self.assertEqual([row.filters['part'] for row in rows], [0, 1])
        for query in ('', '?part=2', '?part=01', '?part=-1', '?part=0&part=1', '?part=x', '?part=1.0', '?part=١'):
            with self.subTest(query=query):
                self.assertRefusedWith(self.client.get(f'/api/dictations/{long.pk}/audio{query}'), 400,
                                       'audio_part_required')
        self.assertEqual(len(self.records(view=read_audit.DICTATION_AUDIO)), 2)
        not_ready = ds.dictation(self.membership, state=dm.Dictation.TRANSCRIBING)
        self.assertRefusedWith(self.client.get(f'/api/dictations/{not_ready.pk}/audio?part=0'), 409, 'audio_not_ready')
        dm.Dictation.objects.filter(pk=long.pk).update(audio_deleted_at=JANUARY)
        self.assertRefusedWith(self.client.get(f'/api/dictations/{long.pk}/audio?part=0'), 409, 'audio_deleted')
        changed = ds.dictation(self.membership, state=dm.Dictation.TRANSCRIBED)
        stored = self.store.store_wav(changed, data)
        dm.Dictation.objects.filter(pk=changed.pk).update(wav_name=stored.name, wav_sha256='0' * 64,
                                                          wav_size=stored.size)
        self.assertRefusedWith(self.client.get(f'/api/dictations/{changed.pk}/audio?part=0'), 409, 'audio_unreadable')
        self.assertEqual(len(self.records(view=read_audit.DICTATION_AUDIO)), 2)

    def test_an_unsigned_note_has_no_file_and_a_changed_file_is_never_served(self):
        self.assertRefusedWith(self.client.get(f'/api/dictations/{self.unsigned.pk}/files/pdf'), 409, 'file_not_signed')
        row = dm.NoteFile.objects.get(signature__dictation=self.signed, fmt='docx')
        self.store.files[(str(self.signed.pk), row.stored_name)] = b'changed bytes'
        self.assertRefusedWith(self.client.get(f'/api/dictations/{self.signed.pk}/files/docx'), 409, 'file_unreadable')
        self.assertEqual(self.records(view=read_audit.DICTATION_FILE), [])

    def test_the_consoles_reads_page_filters_by_each_dictation_kind(self):
        self.client.get('/api/dictations')
        self.client.get(f'/api/dictations/{self.unsigned.pk}')
        self.client.get(f'/api/dictations/{self.unsigned.pk}/audio?part=0')
        self.client.get(f'/api/dictations/{self.signed.pk}/files/pdf')
        self.client.get(f'/api/dictations/{self.signed.pk}/files/docx')
        from studio import console
        from tests.test_admin_console import use_throttle
        use_throttle(self)
        operator_user = models.User.objects.create_user(username='synthetic-operator-reads', password='synthetic-P-91!')
        auditor = ops.admin_client(operator_user)
        for kind, count in ((read_audit.DICTATION_LIST, 1), (read_audit.DICTATION_DETAIL, 1),
                            (read_audit.DICTATION_AUDIO, 1), (read_audit.DICTATION_FILE, 2)):
            with self.subTest(kind=kind):
                self.assertIn(kind, console.READ_KINDS)
                page = auditor.get(f'/ops/activity/reads?kind={kind}')
                self.assertEqual(page.status_code, 200)
                own = models.AccessRecord.objects.filter(view=read_audit.OPS_READS).order_by('-created_at').first()
                self.assertEqual((own.filters['kind'], own.count), (kind, count))
                self.assertIn(console.READ_KINDS[kind], page.content.decode())


class DetailRepeatHelperTests(DictationCase):
    """dictation.reads.detail_seen_recently on its own: the same sign-in and dictation within a minute, on the same UTC
    day, is seen; anything else is not."""

    def request(self, sign_in):
        request = RequestFactory().get('/api/dictations/x', HTTP_HOST='cpt.quillmd.com')
        request.user = self.user
        request.session = {} if sign_in is None else {request_meta.SESSION_SIGN_IN_REF: str(sign_in)}
        return request

    def row(self, request, dictation, at, outcome=read_audit.SERVED):
        with mock.patch('django.utils.timezone.now', return_value=at):
            read_audit.record(request, view=read_audit.DICTATION_DETAIL, workspace_id=self.ws.pk,
                              filters=reads.dictation_filters(dictation.pk), outcome=outcome)

    def seen(self, request, dictation, at):
        with mock.patch('django.utils.timezone.now', return_value=at):
            return reads.detail_seen_recently(request, dictation.pk)

    def test_the_minute_the_day_the_sign_in_and_the_dictation_each_bound_it(self):
        dictation, other = ds.dictation(self.membership), ds.dictation(self.membership)
        sign_in = uuid.uuid4()
        request = self.request(sign_in)
        noon = dt.datetime(2027, 1, 14, 12, 0, 0, tzinfo=UTC)
        self.row(request, dictation, noon)
        self.assertTrue(self.seen(request, dictation, noon + dt.timedelta(seconds=59)))
        self.assertFalse(self.seen(request, dictation, noon + dt.timedelta(seconds=61)))
        self.assertFalse(self.seen(request, other, noon + dt.timedelta(seconds=10)))
        self.assertFalse(self.seen(self.request(uuid.uuid4()), dictation, noon + dt.timedelta(seconds=10)))
        self.assertFalse(self.seen(self.request(None), dictation, noon + dt.timedelta(seconds=10)))
        late = dt.datetime(2027, 1, 14, 23, 59, 50, tzinfo=UTC)
        self.row(request, other, late)
        self.assertTrue(self.seen(request, other, late + dt.timedelta(seconds=5)))
        self.assertFalse(self.seen(request, other, late + dt.timedelta(seconds=20)))  # 00:00:10 the next UTC day
        refused_at = dt.datetime(2027, 1, 13, 9, 0, 0, tzinfo=UTC)
        third = ds.dictation(self.membership)
        self.row(request, third, refused_at, outcome=read_audit.REFUSED)
        self.assertFalse(self.seen(request, third, refused_at + dt.timedelta(seconds=5)))


class TimeTests(DictationCase):
    """V1-D-3: every time a read shows is computed by the server in the zone its dictation was started in (DA-27) and
    sent as text, named."""

    def answers_text(self, *paths):
        return ''.join(self.client.get(path).content.decode() for path in paths)

    def test_january_reads_pst_and_the_deletion_is_the_print_zone_date_of_the_moment(self):
        self.assertEqual(settings.DICTATION_PRINT_TIME_ZONE, 'America/Los_Angeles')  # the shipped default
        signed = ds.dictation(self.membership, state=dm.Dictation.SIGNED, now=JANUARY, signed_at=JANUARY)
        unsigned = ds.dictation(self.membership, state=dm.Dictation.REVIEW, now=JANUARY)
        rows = {row['id']: row['times'] for row in self.client.get('/api/dictations').json()['dictations']}
        self.assertEqual(rows[str(signed.pk)], {'started': '14 Jan 2027, 9:30 PM PST',
                                                'signed': 'Signed 14 Jan 2027, 9:30 PM PST',
                                                'deletion': 'The recording is deleted on 13 Feb 2027'})
        self.assertEqual(rows[str(unsigned.pk)], {'started': '14 Jan 2027, 9:30 PM PST', 'signed': None,
                                                  'deletion': 'Deleted on 13 Feb if not signed'})
        self.assertEqual(self.client.get(f'/api/dictations/{signed.pk}').json()['times'], rows[str(signed.pk)])
        self.assertEqual(self.client.get(f'/api/dictations/{unsigned.pk}').json()['times'], rows[str(unsigned.pk)])
        # the stored value's own UTC date is the 15th, plus 30 days the 14th of February: never shown
        self.assertEqual((JANUARY.date().isoformat(), (JANUARY + dt.timedelta(days=30)).date().isoformat()),
                         ('2027-01-15', '2027-02-14'))
        text = self.answers_text('/api/dictations', f'/api/dictations/{signed.pk}', f'/api/dictations/{unsigned.pk}')
        for refused in ('UTC', '+00:00', '14 Feb', '15 Jan', '05:30', '5:30 AM'):
            self.assertNotIn(refused, text)
        dm.Dictation.objects.filter(pk=signed.pk).update(audio_deleted_at=dt.datetime(2027, 2, 14, 6, 0, tzinfo=UTC))
        self.assertEqual(self.client.get(f'/api/dictations/{signed.pk}').json()['times']['deletion'],
                         'The recording was deleted on 13 Feb 2027')

    def test_each_reads_in_the_zone_it_was_started_in_whatever_the_practice_chooses(self):
        review, signed, older = (ds.dictation(self.membership, state=state, now=ds.NIGHT, time_zone=zone)
                                 for state, zone in ((dm.Dictation.REVIEW, ds.NEW_YORK), (dm.Dictation.SIGNED, ds.NEW_YORK),
                                                     (dm.Dictation.REVIEW, '')))  # '': of a release before the column
        said = {str(review.pk): {'started': '15 Jan 2027, 1:00 AM EST', 'signed': None,
                                 'deletion': 'Deleted on 14 Feb if not signed'},
                str(signed.pk): {'started': '15 Jan 2027, 1:00 AM EST', 'signed': 'Signed 15 Jan 2027, 1:00 AM EST',
                                 'deletion': 'The recording is deleted on 14 Feb 2027'},
                str(older.pk): {'started': '14 Jan 2027, 10:00 PM PST', 'signed': None,
                                'deletion': 'Deleted on 13 Feb if not signed'}}
        for chosen in (None, ds.NEW_YORK, 'Pacific/Honolulu'):
            models.Workspace.objects.filter(pk=self.ws.pk).update(time_zone=chosen)
            with self.subTest(chosen=chosen):
                self.assertEqual({row['id']: row['times'] for row in
                                  self.client.get('/api/dictations').json()['dictations']}, said)
                self.assertEqual({pk: self.client.get(f'/api/dictations/{pk}').json()['times'] for pk in said}, said)
        dm.Dictation.objects.filter(pk=signed.pk).update(audio_deleted_at=ds.NIGHT)
        self.assertEqual(self.client.get(f'/api/dictations/{signed.pk}').json()['times']['deletion'],
                         'The recording was deleted on 15 Jan 2027')

    def test_july_reads_pdt(self):
        signed = ds.dictation(self.membership, state=dm.Dictation.SIGNED, now=JULY, signed_at=JULY)
        times = self.client.get(f'/api/dictations/{signed.pk}').json()['times']
        self.assertEqual(times, {'started': '14 Jul 2027, 9:30 PM PDT', 'signed': 'Signed 14 Jul 2027, 9:30 PM PDT',
                                 'deletion': 'The recording is deleted on 13 Aug 2027'})

    @override_settings(TIME_ZONE='Asia/Tokyo')
    def test_the_servers_own_zone_and_the_process_zone_change_nothing(self):
        signed = ds.dictation(self.membership, state=dm.Dictation.SIGNED, now=JANUARY, signed_at=JANUARY)
        with mock.patch.dict(os.environ, {'TZ': 'Australia/Sydney'}):
            times = self.client.get(f'/api/dictations/{signed.pk}').json()['times']
        self.assertEqual(times['signed'], 'Signed 14 Jan 2027, 9:30 PM PST')

    def test_with_the_zone_database_removed_the_reads_answer_v1_d_3s_sentence_and_carry_no_time(self):
        signed = ds.dictation(self.membership, state=dm.Dictation.SIGNED, now=JANUARY, signed_at=JANUARY)
        sentence = {'error': views.SENTENCES['zone_unavailable'], 'details': {}}
        with mock.patch('dictation.printzone.zoneinfo.ZoneInfo',
                        side_effect=zoneinfo.ZoneInfoNotFoundError('synthetic: the zone data was removed')):
            for path in ('/api/dictations', f'/api/dictations/{signed.pk}'):
                with self.subTest(path=path):
                    response = self.client.get(path)
                    self.assertEqual((response.status_code, response.json()), (503, sentence))
                    for refused in ('2027', 'PM', 'Jan', 'UTC'):
                        self.assertNotIn(refused, response.content.decode())
        self.assertEqual(self.records(), [])  # nothing was shown, so no read row

    def test_one_in_a_zone_that_cannot_be_loaded_has_no_other_zones_time(self):
        lost = ds.dictation(self.membership, now=JANUARY, time_zone='Nowhere/Synthetic_Zone')
        beside = ds.dictation(self.membership, now=JANUARY)
        for path in ('/api/dictations', f'/api/dictations/{lost.pk}'):
            answer = self.client.get(path)
            self.assertEqual((answer.status_code, answer.json()['error']), (503, views.SENTENCES['zone_unavailable']), path)
        self.assertEqual(self.records(), [])
        self.assertEqual(self.client.get(f'/api/dictations/{beside.pk}').status_code, 200)


class SealedFileTestMixin:
    """V1-D-11: the recording and both downloads, run through lane F's real store (dictation.audio_store), with
    FILES_ENCRYPTION pinned off and pinned on with a test key-encryption key (one key source: the environment)."""

    encryption = 'off'

    def setUp(self):
        super().setUp()
        for name in FakeStore.NAMES:  # lane F's real store again, not DictationCase's in-memory one
            patcher = mock.patch.object(audio_store, name, REAL[name])
            patcher.start()
            self.addCleanup(patcher.stop)
        folder = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(folder.cleanup)
        self.state = Path(folder.name)
        pinned = override_settings(STATE_DIR=self.state, FILES_ENCRYPTION=self.encryption, FILES_KEK_FILE='')
        pinned.enable()
        self.addCleanup(pinned.disable)
        key = mock.patch.dict(os.environ, {file_crypto.KEK_NAME: base64.b64encode(os.urandom(32)).decode()})
        key.start()
        self.addCleanup(key.stop)
        probe = ds.dictation(self.membership)
        try:
            audio_store.store_wav(probe, b'')
        except NotImplementedError:
            self.fail("lane F's dictation.audio_store is still the contract stub: this test runs once F1's head is "
                      'merged (lane A AFTER.md)')
        except Exception:  # noqa: BLE001 - an empty WAV may be refused; the store is real
            pass

    def stored_bytes(self, name):
        found = [path for path in (self.state / 'dictation').rglob(name)]
        self.assertEqual(len(found), 1, name)
        return found[0].read_bytes()

    def test_the_recordings_parts_are_the_wav_opened_by_its_format(self):
        dictation = ds.dictation(self.membership, state=dm.Dictation.TRANSCRIBED)
        data = big_wav(views.AUDIO_PART_BYTES + 4_000)
        saved = audio_store.store_wav(dictation, data)
        dm.Dictation.objects.filter(pk=dictation.pk).update(wav_name=saved.name, wav_sha256=saved.sha256,
                                                          wav_size=saved.size)
        on_disk = self.stored_bytes(saved.name)
        self.assertEqual(on_disk.startswith(recording_key.MAGIC), self.encryption == 'on')
        self.assertEqual(on_disk == data, self.encryption == 'off')
        parts = [self.client.get(f'/api/dictations/{dictation.pk}/audio?part={n}') for n in (0, 1)]
        self.assertEqual([part.status_code for part in parts], [200, 200], parts[0].content[:200])
        self.assertTrue(parts[0].content.startswith(b'RIFF'))
        self.assertEqual(parts[0].content + parts[1].content, data)

    def test_each_download_is_the_bytes_rendered_at_signing(self):
        signed = ds.dictation(self.membership, state=dm.Dictation.SIGNED)
        files = with_files(audio_store, signed)
        for fmt, data in files.items():
            with self.subTest(fmt=fmt):
                row = dm.NoteFile.objects.get(signature__dictation=signed, fmt=fmt)
                self.assertEqual(self.stored_bytes(row.stored_name).startswith(file_crypto.MAGIC),
                                 self.encryption == 'on')
                response = self.client.get(f'/api/dictations/{signed.pk}/files/{fmt}')
                self.assertEqual((response.status_code, response.content), (200, data))

    def test_segments_go_through_the_store_and_open(self):
        dictation = ds.dictation(self.membership)
        data = pcm(4000)
        self.assertEqual(self.segment(dictation, 1, data).status_code, 201)
        row = dm.AudioSegment.objects.get(dictation=dictation)
        self.assertEqual(self.stored_bytes(row.stored_name).startswith(recording_key.MAGIC), self.encryption == 'on')
        self.assertEqual(audio_store.read_segment(dictation, row.stored_name, row.sha256), data)

    def test_the_parts_of_a_visits_sound_are_its_pieces_opened_one_by_one(self):
        made, pieces = ds.visit(self.membership), [pcm(4000), pcm(2000, seed=3)]
        for index, data in enumerate(pieces, 1):
            self.assertEqual(self.segment(made, index, data).status_code, 201)
        self.assertEqual(self.finish(made, 2, 12_000).status_code, 200)
        parts = [self.client.get(f'/api/dictations/{made.pk}/audio?part={number}') for number in (0, 1)]
        self.assertEqual([(part.status_code, part.content) for part in parts], [(200, data) for data in pieces])


REAL = {name: getattr(audio_store, name) for name in FakeStore.NAMES}  # lane F's functions, as imported


class SealedOffTests(SealedFileTestMixin, DictationCase):
    encryption = 'off'


class SealedOnTests(SealedFileTestMixin, DictationCase):
    encryption = 'on'
