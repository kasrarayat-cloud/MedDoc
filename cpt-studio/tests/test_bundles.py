"""Release 1, D2: returning a document's or a whole practice's data (studio.record_bundle, studio.bundle_api and the
export_workspace command).

- A member's bundle of one document: the original, the converted PDF of a Word document, the latest report, record.json
  - whose document block IS the app's own payload, and whose rounds are what the app shows of each - and manifest.json,
  whose sha256s verify. Nothing of another document or practice enters it.
- Another practice's document answers 404 with a refused row; over the cap 413 with the sentence; the eleventh bundle in
  ten minutes 429; a read that cannot be recorded 503 with nothing of the document in it.
- The practice export holds every document of one practice and nothing of the other.
- Release 3.1 (R4-7): both carry the AMA's line (studio.ama.AMA_LINE) - record.json's "notice" and NOTICE.txt in a
  bundle and in each document's folder; the practice manifest's "notice" and NOTICE.txt beside the tables - named in
  every manifest and in SHA256SUMS, and clean under the customer scan. The line costs no document its bundle (its
  refutation, regress-0): the cap judges the bundle as release 3 built it, written out here (release_3_zip).
- Release 4 (lane SV; CONTRACT J7): record.json's document is the app's payload, so its round block carries J7's icd10
  and date_correction; the cap sets them aside with the line (lane SV's refutation round 1, SV-r1-0-0). Release 3's
  build is written out here from release 3's own keys (release_3_files), so the pin fails when the payload grows.
- Release 4.5 (the page warnings): the document's own block carries page_check and every code and diagnosis row its
  page_note; the cap sets them aside too (the page-warnings refutation, D976) - and release_3_files pins the nested
  key lists (the document block, a code row, a diagnosis row), so a key added inside a row fails here as well.

Synthetic practices only, on originals and export folders of the tests' own."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import stat
import tempfile
import uuid
import zipfile
from datetime import timedelta, timezone as dt_timezone
from pathlib import Path
from unittest import mock

from django.core.management import CommandError, call_command
from django.db import connection
from django.test import SimpleTestCase, TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from studio import ama, audit, bundle_api, jobs, models, pagecheck, rate, read_audit, record_bundle, storage
from studio.fable import document as fable_document
from tests.support import coding as f
from tests.support import rounds

Round, Access = models.CodingRound, models.AccessRecord
DOCX = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
DOCX_BYTES = b'PK\x03\x04 synthetic word bytes, never opened by the tests'
CONVERTED = b'%PDF-1.7\n% the synthetic conversion of a Word file\n%%EOF\n'
NOTICE = ('CPT® is a registered trademark of the American Medical Association. CPT © 2026 American Medical Association. '
          'All rights reserved.\n').encode('utf-8')  # release 3.1 (R4-7): NOTICE.txt, the AMA's line and a line break


def unzip(data) -> dict:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        return {name: archive.read(name) for name in archive.namelist()}


class BundleCase(rounds.CustomerCase):
    def coded(self, *, ws=None, member=None, marker='X'):
        """A coded PDF document: two rounds (the second after an answer), a decision on each, and a report."""
        ws, member = ws or self.ws, member or self.reviewer
        enc = f.encounter(ws, member, service_date='2026-11-02', insurance='medicare',
                          title=f'ZZ-TITLE-MARKER-{marker}')
        f.upload(enc, member, data=f.PDF_BYTES + f'ZZ-TEXT-MARKER-{marker}'.encode(),
                 filename=f'zz-file-marker-{marker}.pdf')
        audit.record(ws, 'encounter.created', encounter=enc, actor=member, kind='upload')
        jobs.start_round(enc, enc.current_revision, Round.UPLOAD, member)
        self.code_round(enc)
        self.assertEqual(self.decide(enc, 'L1', '45385', 'approve', user=member, note=f'ZZ-NOTE-{marker}').status_code,
                         201)
        client = self.client_for(member)
        question = client.get(f'/api/encounters/{enc.pk}').json()['questions'][0]['id']
        self.assertEqual(client.post(f'/api/encounters/{enc.pk}/answers', json.dumps(
            {'answers': [{'question_id': question, 'text': f'ZZ-ANSWER-MARKER-{marker}'}]}),
            content_type='application/json').status_code, 201)
        self.code_round(enc)
        self.assertEqual(self.decide(enc, 'L3', '43239', 'reject', user=member).status_code, 201)
        self.assertEqual(client.post(f'/api/encounters/{enc.pk}/reports', json.dumps(
            {'kind': 'draft', 'fmt': 'pdf', 'round': 2}), content_type='application/json').status_code, 201)
        enc.refresh_from_db()
        return enc

    def word(self, *, ws=None, member=None, marker='W'):
        ws, member = ws or self.ws, member or self.reviewer
        enc = f.encounter(ws, member, title=f'ZZ-TITLE-MARKER-{marker}')
        f.upload(enc, member, data=DOCX_BYTES + marker.encode(), filename=f'zz-file-marker-{marker}.docx',
                 media_type=DOCX)
        jobs.start_round(enc, enc.current_revision, Round.UPLOAD, member)
        with mock.patch.object(fable_document, 'convert_docx', return_value=CONVERTED + marker.encode()):
            self.code_round(enc)
        return enc

    def get_bundle(self, enc, user=None, **headers):
        return self.client_for(user or self.reviewer).get(f'/api/encounters/{enc.pk}/bundle', **headers)


@override_settings(STORAGES={'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
                             'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}})
class DocumentBundleTests(BundleCase, TestCase):
    def test_the_bundle_holds_the_document_and_its_json_is_the_apps_own(self):
        enc = self.coded()
        client = self.client_for(self.reviewer)
        moment = timezone.now()
        with mock.patch('django.utils.timezone.now', return_value=moment):
            app = client.get(f'/api/encounters/{enc.pk}').json()
            answer = client.get(f'/api/encounters/{enc.pk}/bundle')
        self.assertEqual(answer.status_code, 200)
        self.assertEqual(answer['Content-Type'], 'application/zip')
        self.assertEqual(answer['Content-Disposition'], f'attachment; filename="cpt-studio-document-{enc.pk}.zip"')
        files = unzip(answer.content)
        export = models.ExportArtifact.objects.get(encounter=enc)
        self.assertEqual(sorted(files), sorted(['original/zz-file-marker-X.pdf', f'reports/{export.filename}',
                                                'record.json', 'NOTICE.txt', 'manifest.json']))
        # release 3.1 (R4-7): the AMA's line beside record.json, and in it after its format
        self.assertEqual(files['NOTICE.txt'], NOTICE)
        self.assertEqual(files['NOTICE.txt'], f'{ama.AMA_LINE}\n'.encode('utf-8'))
        self.assertEqual(files['original/zz-file-marker-X.pdf'], f.PDF_BYTES + b'ZZ-TEXT-MARKER-X')
        self.assertEqual(files[f'reports/{export.filename}'], f.report_bytes(export.pk))
        record = json.loads(files['record.json'])
        # the app's own payload, byte for byte as JSON - its code rows main 2a9ff087's (the lead's D1152: the three
        # anesthesia keys, null on this GI round's rows, set aside; an anesthesia round's keep them,
        # tests/test_anesthesia_surfaces.py)
        self.assertEqual(record['document'], {**app, 'codes': main_rows(self, app['codes'])})
        self.assertEqual(record['format'], record_bundle.FORMAT)
        self.assertEqual(list(record), ['format', 'notice', 'generated_at', 'document', 'rounds'])
        self.assertEqual(record['notice'], ama.AMA_LINE)
        self.assertEqual([item['number'] for item in record['rounds']], [1, 2])
        self.assertEqual(record['rounds'][-1]['codes'], main_rows(self, app['codes']))  # the latest round, as shown
        self.assertTrue(all(code['quotes'] for code in record['rounds'][0]['codes']))  # the citations, as shown
        self.assertEqual([(row['line'], row['code'], row['action'], row['note']) for row in record['rounds'][0]['decisions']],
                         [('L1', '45385', 'approve', 'ZZ-NOTE-X')])
        self.assertEqual([row['action'] for row in record['rounds'][1]['decisions']], ['reject'])
        self.assertTrue(all(row['by'] == self.reviewer.label() and row['at'] for round_ in record['rounds']
                            for row in round_['decisions']))
        self.assertEqual([row['answer'] for row in record['rounds'][0]['answers']], ['ZZ-ANSWER-MARKER-X'])
        self.assertEqual(record['document']['activity'], app['activity'])
        manifest = json.loads(files['manifest.json'])
        self.assertEqual(manifest['document'], str(enc.pk))
        self.assertEqual({item['path'] for item in manifest['files']}, set(files) - {'manifest.json'})
        self.assertEqual(list(manifest), ['format', 'document', 'generated_at', 'files'])  # no human text, no notice
        for item in manifest['files']:  # the sha256s verify
            with self.subTest(path=item['path']):
                self.assertEqual((len(files[item['path']]), hashlib.sha256(files[item['path']]).hexdigest()),
                                 (item['bytes'], item['sha256']))
        (row,) = Access.objects.filter(view=read_audit.MEMBER_BUNDLE_DOWNLOAD)
        self.assertEqual((row.outcome, row.workspace_id, row.encounter_ids, row.actor_id, row.actor_role),
                         (read_audit.SERVED, self.ws.pk, [str(enc.pk)], self.reviewer.pk, models.Membership.REVIEWER))

    def test_a_word_documents_bundle_holds_its_converted_pdf(self):
        enc = self.word()
        files = unzip(self.get_bundle(enc).content)
        self.assertEqual(files['original/zz-file-marker-W.docx'], DOCX_BYTES + b'W')
        self.assertEqual(files['converted/zz-file-marker-W.pdf'], CONVERTED + b'W')
        self.assertNotIn('reports', ' '.join(files))  # no report was made
        self.assertEqual(files['NOTICE.txt'], NOTICE)  # release 3.1 (R4-7): with or without a report

    def test_a_pasted_documents_bundle_holds_its_text(self):
        enc = self.done(pdf=False)
        with CaptureQueriesContext(connection) as asked:
            files = unzip(self.get_bundle(enc).content)
        self.assertEqual(files['original/pasted-text.txt'], f.NOTE.encode('utf-8'))
        # no dictation made it, so nothing asks for an addendum (a dictated note's: tests/test_dictation_export.py)
        self.assertEqual([item['sql'] for item in asked.captured_queries
                          if item['sql'].startswith('SELECT "dictation_dictation"')], [])

    def test_every_view_of_the_bundle_is_recorded_and_each_download_writes_its_row(self):
        enc = self.coded()
        for _ in range(3):
            self.assertEqual(self.get_bundle(enc).status_code, 200)
        self.assertEqual(Access.objects.filter(view=read_audit.MEMBER_BUNDLE_DOWNLOAD, outcome='served').count(), 3)

    def test_the_bundle_is_marked_as_a_read_and_keeps_the_csrf_check(self):
        from django.urls import resolve
        callback = resolve(f'/api/encounters/{uuid.uuid4()}/bundle').func
        self.assertEqual(read_audit.read_kind(callback), read_audit.MEMBER_BUNDLE_DOWNLOAD)
        self.assertFalse(getattr(callback, 'csrf_exempt', False))

    def test_signed_out_and_other_methods_serve_nothing(self):
        enc = self.coded()
        self.assertEqual(self.client.get(f'/api/encounters/{enc.pk}/bundle').status_code, 401)
        member = self.client_for(self.reviewer)
        for method in ('head', 'post', 'put', 'delete'):
            with self.subTest(method=method):
                self.assertEqual(getattr(member, method)(f'/api/encounters/{enc.pk}/bundle').status_code, 405)
        self.assertFalse(Access.objects.filter(view=read_audit.MEMBER_BUNDLE_DOWNLOAD).exists())


@override_settings(STORAGES={'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
                             'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}})
class BundleRefusalTests(BundleCase, TestCase):
    def test_another_practices_document_answers_404_with_a_refused_row(self):
        enc = self.coded()
        unknown = self.client_for(self.outsider).get(f'/api/encounters/{uuid.uuid4()}/bundle')
        refused = self.get_bundle(enc, self.outsider)
        self.assertEqual((refused.status_code, refused.json()), (404, bundle_api.NOT_FOUND))
        self.assertEqual((unknown.status_code, unknown.content), (404, refused.content))  # the same answer
        (row,) = Access.objects.filter(view=read_audit.MEMBER_BUNDLE_DOWNLOAD)
        self.assertEqual((row.outcome, row.actor_id, row.encounter_ids, row.actor_role),
                         (read_audit.REFUSED, self.outsider.pk, [str(enc.pk)], ''))

    def test_a_refused_row_that_cannot_be_written_still_answers_the_same_404(self):
        enc = self.coded()
        with mock.patch.object(read_audit, 'record', side_effect=read_audit.NotRecorded(read_audit.NOT_RECORDED)):
            refused = self.get_bundle(enc, self.outsider)
        self.assertEqual((refused.status_code, refused.json()), (404, bundle_api.NOT_FOUND))

    def test_a_destroyed_document_answers_404(self):
        enc = self.coded()
        models.Encounter.objects.filter(pk=enc.pk).update(destroyed_at=timezone.now())
        self.assertEqual(self.get_bundle(enc).status_code, 404)
        self.assertFalse(Access.objects.filter(view=read_audit.MEMBER_BUNDLE_DOWNLOAD).exists())

    def test_over_the_cap_answers_413_with_the_sentence_and_records_nothing(self):
        enc = self.coded()
        with override_settings(BUNDLE_MAX_BYTES=2_000):
            answer = self.get_bundle(enc)
        self.assertEqual((answer.status_code, answer.json()['error']), (413, record_bundle.TOO_LARGE))
        self.assertEqual(record_bundle.TOO_LARGE, 'This document is too large for one bundle; download the original '
                                                  'and the report separately.')
        self.assertFalse(Access.objects.filter(view=read_audit.MEMBER_BUNDLE_DOWNLOAD).exists())

    def test_the_eleventh_bundle_in_ten_minutes_is_refused_per_member(self):
        enc = self.coded()
        limit, window = (10, 600)
        # One moment for the whole window, never the real clock (refutation round 3, regression-5): a member's window is
        # aligned to multiples of 600 s since the epoch, so bundles made on the real clock across a boundary were counted
        # in two windows and the eleventh was served (200). The moment is a second into the next window - never earlier
        # than the session's own stamps, and within its idle limit (as tests.test_exports' eleventh report).
        moment = rate.window_start(window) + timedelta(seconds=window + 1)
        with mock.patch.object(timezone, 'now', return_value=moment), \
                override_settings(BUNDLE_LIMIT_PER_MEMBER=(limit, window)):
            for _ in range(limit):
                self.assertEqual(self.get_bundle(enc).status_code, 200)
            for _ in range(2):
                refused = self.get_bundle(enc)
                self.assertEqual(refused.status_code, 429)
                self.assertEqual(set(refused.json()), {'error', 'retry_after'})
                self.assertEqual(refused.json()['error'], 'rate_limited')
                self.assertTrue(0 < refused.json()['retry_after'] <= window)
                self.assertEqual(refused['Retry-After'], str(refused.json()['retry_after']))
            other = f.member(self.ws)
            self.assertEqual(self.get_bundle(enc, other).status_code, 200)  # per member
            (event,) = models.SecurityEvent.objects.filter(event=bundle_api.LIMITED_EVENT)  # the first refusal only
            self.assertEqual((event.actor_id, event.workspace_id, event.data),
                             (self.reviewer.pk, self.ws.pk, {'limit': limit, 'window_seconds': window}))
            self.assertEqual(rate.count(bundle_api.RATE_SCOPE, str(self.reviewer.pk),
                                        since=rate.window_start(window)), limit + 2)
            self.assertEqual(Access.objects.filter(view=read_audit.MEMBER_BUNDLE_DOWNLOAD).count(), limit + 1)

    def test_a_read_that_cannot_be_recorded_serves_nothing(self):
        enc = self.coded()
        with mock.patch.object(read_audit.AccessRecord.objects, 'create', side_effect=RuntimeError('synthetic')):
            answer = self.get_bundle(enc)
        self.assertEqual((answer.status_code, answer.json()), (503, {'error': read_audit.NOT_RECORDED}))
        for marker in (b'ZZ-TITLE-MARKER', b'ZZ-TEXT-MARKER', b'ZZ-ANSWER-MARKER', b'zz-file-marker', b'%PDF', b'PK'):
            self.assertNotIn(marker, answer.content)

    def test_a_stored_file_that_changed_answers_409_and_records_nothing(self):
        enc = self.coded()
        path = Path(self._originals.name) / enc.files.get().storage_name
        path.write_bytes(b'%PDF-1.7 changed on the disk %%EOF')
        answer = self.get_bundle(enc)
        self.assertEqual(answer.status_code, 409)
        self.assertFalse(Access.objects.filter(view=read_audit.MEMBER_BUNDLE_DOWNLOAD).exists())


# record.json's keys as release 3 wrote them: the record's, its document block's (the app's payload) and that block's
# round's - each in its order, as json.dumps writes them
RELEASE_3_RECORD = ['format', 'generated_at', 'document', 'rounds']
RELEASE_3_DOCUMENT = ['id', 'title', 'created_at', 'updated_at', 'state', 'state_label', 'permissions', 'document',
                      'context', 'progress', 'round', 'codes', 'diagnoses', 'questions', 'answers', 'notes',
                      'readiness', 'reports', 'activity', 'service_date_corrected', 'can_correct_date']
RELEASE_3_ROUND = ['number', 'trigger', 'finished_at', 'automatic', 'found_used']
RELEASE_4_ROUND = ('icd10', 'date_correction')  # lane SV, CONTRACT J7: added to the document's round block
LATER_DOCUMENT = ('date_read',)  # the bulk upload (the lead's D630): added to the document block
# release 3's own nested keys (04cce330, unchanged to release 4.4): the document's own block, a code row, a diagnosis row
RELEASE_3_BLOCK = ['name', 'media_type', 'size', 'kind', 'original_url', 'view_url', 'view_media_type', 'converted',
                   'view_conversion']
RELEASE_3_CODE = ['line', 'code', 'units', 'modifiers', 'status', 'status_label', 'reason', 'second_check', 'question',
                  'quotes', 'decision', 'allowed_actions', 'diagnoses', 'second_check_diagnoses', 'reference']
RELEASE_3_DIAGNOSIS = ['line', 'letter', 'code', 'title', 'status', 'status_label', 'reason', 'second_check', 'question',
                       'quotes', 'reference', 'decision', 'allowed_actions']
RELEASE_45_BLOCK = ('page_check',)  # release 4.5 (the page warnings): added to the document's own block
RELEASE_45_LINE = ('page_note',)  # release 4.5: added to every code and diagnosis row, the document's and each round's
# the anesthesia build's S6: the keys every code row of the app's payload carries (record_bundle.ANESTHESIA_LINE_KEYS) -
# null on a round that is no anesthesia round, whose rows record.json carries as main 2a9ff087's, without them (the
# lead's D1152: record_bundle.plain_rows)
ANESTHESIA_LINE = ('anesthesia', 'second_check_anesthesia', 'base_units')


def main_rows(test, codes) -> list:
    """The app's code rows of a round that is no anesthesia round as record.json carries them (the lead's D1152): each
    without the three anesthesia keys, asserted null first; every other key, in its order, the app's."""
    out = []
    for row in codes:
        test.assertEqual(tuple(row[key] for key in ANESTHESIA_LINE), (None, None, None))
        out.append({key: value for key, value in row.items() if key not in ANESTHESIA_LINE})
    return out


def release_3_files(enc, membership, now) -> list:
    """The files release 3's record_bundle.bundle put in the same document's bundle at ``now``, written out here: no
    NOTICE.txt, and record.json without its "notice" (release 3.1, R4-7, added both) and without the two keys release 4
    adds to its document's round block (RELEASE_4_ROUND). Lane SV's refutation round 1 (SV-r1-0-0): taken from the live
    record alone, this oracle moved with the payload, so the cap's pin could not fail; what is left must now be release
    3's own keys (RELEASE_3_RECORD, RELEASE_3_DOCUMENT, RELEASE_3_ROUND), so a key added later fails here instead.
    Release 4.5 (the page-warnings refutation, D976): the same failure one level down - page_check in the document's
    own block and page_note on every row moved with the payload - so release 4.5's keys are taken out (RELEASE_45_BLOCK,
    RELEASE_45_LINE) and the nested key lists pinned too (RELEASE_3_BLOCK, RELEASE_3_CODE, RELEASE_3_DIAGNOSIS)."""
    record = record_bundle.record_json(enc, membership, now=now)
    record.pop('notice')
    for key in LATER_DOCUMENT:
        del record['document'][key]
    round_ = record['document']['round']
    if round_ is not None:
        for key in RELEASE_4_ROUND:
            del round_[key]
    for key in RELEASE_45_BLOCK:
        del record['document']['document'][key]
    rows = {'codes': [], 'diagnoses': []}
    for holder in [record['document'], *record['rounds']]:
        for kind in rows:
            for row in holder[kind]:
                for key in RELEASE_45_LINE:
                    del row[key]
                rows[kind].append(list(row))
    shapes = (list(record), list(record['document']), RELEASE_3_ROUND if round_ is None else list(round_),
              list(record['document']['document']))
    if shapes != (RELEASE_3_RECORD, RELEASE_3_DOCUMENT, RELEASE_3_ROUND, RELEASE_3_BLOCK):
        raise AssertionError(f'record.json holds keys release 3 did not write: {shapes}')
    for kind, expected in (('codes', RELEASE_3_CODE), ('diagnoses', RELEASE_3_DIAGNOSIS)):
        if any(keys != expected for keys in rows[kind]):
            raise AssertionError(f'record.json\'s {kind} hold keys release 3 did not write: {rows[kind]}')
    return record_bundle.document_files(enc) + [
        ('record.json', (json.dumps(record, indent=1, ensure_ascii=False) + '\n').encode('utf-8'))]


def release_3_zip(enc, files, now) -> bytes:
    """Release 3's zip of ``files`` (release_3_files): each entry as release 3 wrote it, then manifest.json."""
    stamp = now.astimezone(timezone.get_default_timezone()).timetuple()[:6]
    manifest = {'format': record_bundle.FORMAT, 'document': str(enc.pk),
                'generated_at': now.astimezone(dt_timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z'),
                'files': [{'path': path, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
                          for path, data in files]}
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w') as archive:
        for path, data in files + [('manifest.json',
                                    (json.dumps(manifest, indent=1, ensure_ascii=False) + '\n').encode('utf-8'))]:
            info = zipfile.ZipInfo(path, date_time=stamp)
            info.compress_type = (zipfile.ZIP_STORED if path.lower().endswith(('.pdf', '.docx', '.zip'))
                                  else zipfile.ZIP_DEFLATED)
            info.external_attr = 0o600 << 16
            archive.writestr(info, data)
    return buffer.getvalue()


@override_settings(STORAGES={'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
                             'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}})
class BundleCapLineTests(BundleCase, TestCase):
    """Release 3.1's refutation, regress-0: the AMA's line costs no document its bundle. The cap
    (settings.BUNDLE_MAX_BYTES) - the zip's size and the outer bound on its files - judges the bundle as release 3 built
    it, without the line, so a document release 3 served at a cap is served at it still, with the line, and one byte
    less refuses it as release 3 did. Release 4 (lane SV's refutation round 1, SV-r1-0-0): nor do CONTRACT J7's two
    keys in record.json's document round block - served, and set aside by the cap with the line."""

    def membership(self):
        return models.Membership.objects.get(user=self.reviewer, workspace=self.ws)

    def test_a_document_at_the_cap_keeps_its_bundle_and_a_byte_less_refuses_it_as_before(self):
        enc = self.coded()
        moment = timezone.now().replace(microsecond=0)
        old = release_3_zip(enc, release_3_files(enc, self.membership(), moment), moment)
        served = record_bundle.bundle(enc, self.membership(), now=moment, max_bytes=len(old))
        self.assertEqual(unzip(served)['NOTICE.txt'], NOTICE)
        self.assertEqual(json.loads(unzip(served)['record.json'])['notice'], ama.AMA_LINE)
        # release 4 (CONTRACT J7): the served record.json's document is the app's payload, J7's two keys included
        served_round = json.loads(unzip(served)['record.json'])['document']['round']
        self.assertEqual(list(served_round), RELEASE_3_ROUND + list(RELEASE_4_ROUND))
        self.assertEqual({key: served_round[key] for key in RELEASE_4_ROUND},
                         {'icd10': False, 'date_correction': False})
        # the bulk upload's date_read (the lead's D630) served too - null for a single upload's document - and set aside
        self.assertIsNone(json.loads(unzip(served)['record.json'])['document']['date_read'])
        # the control: written out here with the line's two entries, the zip is the served bundle byte for byte
        lined = record_bundle.document_files(enc) + [
            ('record.json', (json.dumps(record_bundle.record_json(enc, self.membership(), now=moment), indent=1,
                                        ensure_ascii=False) + '\n').encode('utf-8')), ('NOTICE.txt', NOTICE)]
        self.assertEqual(release_3_zip(enc, lined, moment), served)
        self.assertGreater(len(served), len(old))  # past the cap by the line's own bytes and J7's two keys alone
        self.assertLess(len(served) - len(old), 2 * len(NOTICE) + 400)
        with self.assertRaisesMessage(record_bundle.TooLarge, record_bundle.TOO_LARGE):
            record_bundle.bundle(enc, self.membership(), now=moment, max_bytes=len(old) - 1)
        # through the route, as the refutation measured it (413 at release 3's own size before this repair)
        for cap, status in ((len(old), 200), (len(old) - 1, 413)):
            with self.subTest(cap=cap), mock.patch('django.utils.timezone.now', return_value=moment):
                again = release_3_zip(enc, release_3_files(enc, self.membership(), moment), moment)
                self.assertEqual(len(again), len(old))  # the document is the same as it was
                with override_settings(BUNDLE_MAX_BYTES=cap):
                    answer = self.get_bundle(enc)
                self.assertEqual(answer.status_code, status)
                if status == 200:
                    self.assertEqual(answer.content, served)

    def test_release_4_5s_page_check_and_notes_cost_no_document_its_bundle(self):
        # the page-warnings refutation (D976, MEDIUM): page_check and every row's page_note counted toward the cap, so a
        # document release 4.4 served at it was refused (413) after the install. A round with a check that found a
        # picture page, a code and a diagnosis quoted from it: every new key set, none of them judged
        enc = self.coded()
        scan = {'n': 1, 'read': True, 'chars': 0, 'hidden': 0, 'cover': 1.0, 'dpi': 300.0, 'paints': 0,
                'turn': [0, 0, 0, 0], 'rotate': 0, 'wide': False, 'widgets': 0}
        facts = pagecheck.record({'ok': True, 'pages': 2, 'fields': 0, 'xfa': False, 'late': False,
                                  'page': [scan, {**scan, 'n': 2, 'chars': 900, 'cover': 0.0, 'dpi': None,
                                                  'turn': [900, 0, 0, 0]}]}, 'e' * 64)
        quoted = [{'quote': 'A made-up passage on the scanned page.', 'page': 1}]
        round_ = rounds.write_round(enc, codes=[rounds.row('45385', 'ready', evidence=quoted)],
                                    diagnoses=[rounds.diagnosis_row('D1', 'K63.5', 'ready', evidence=quoted)],
                                    diagnosis_reference={'service_date_used': None, 'lookups': [], 'cpt_lines': {}})
        Round.objects.filter(pk=round_.pk).update(page_facts=facts, context={**round_.context, 'icd10': 'on'})
        moment = timezone.now().replace(microsecond=0)
        record = record_bundle.record_json(enc, self.membership(), now=moment)
        self.assertEqual(record['document']['document']['page_check'], pagecheck.page_check(facts))
        self.assertTrue(record['document']['codes'][0]['page_note'] and record['document']['diagnoses'][0]['page_note'])
        self.assertTrue(record['rounds'][-1]['diagnoses'][0]['page_note'])
        old = release_3_zip(enc, release_3_files(enc, self.membership(), moment), moment)
        served = record_bundle.bundle(enc, self.membership(), now=moment, max_bytes=len(old))
        self.assertEqual(json.loads(unzip(served)['record.json'])['document']['codes'][0]['page_note'],
                         record['document']['codes'][0]['page_note'])  # served with them
        with self.assertRaisesMessage(record_bundle.TooLarge, record_bundle.TOO_LARGE):
            record_bundle.bundle(enc, self.membership(), now=moment, max_bytes=len(old) - 1)  # as release 3 refused it

    def test_the_per_line_notes_cost_no_document_its_bundle_with_no_page_check(self):
        # the lead's D988: an uncited line is noted whatever the check - here a round with none (page_facts NULL, as
        # release 4.4 coded it), its code and its diagnosis quoted by the coding review alone - and the cap sets the
        # notes aside with page_note, so a document release 4.4 served at the cap is served at it still
        enc = self.coded()
        quoted = [{'quote': 'A made-up passage the coding review typed.', 'page': 1}]
        round_ = rounds.write_round(enc, codes=[rounds.row('45385', 'ready', evidence=quoted)],
                                    diagnoses=[rounds.diagnosis_row('D1', 'K63.5', 'ready', evidence=quoted)],
                                    diagnosis_reference={'service_date_used': None, 'lookups': [], 'cpt_lines': {}})
        Round.objects.filter(pk=round_.pk).update(page_facts=None, context={**round_.context, 'icd10': 'on'})
        moment = timezone.now().replace(microsecond=0)
        record = record_bundle.record_json(enc, self.membership(), now=moment)
        self.assertIsNone(record['document']['document']['page_check'])
        per_line = {'code': pagecheck.NOTE_UNCITED.format(noun='code', page='page'),
                    'diagnosis': pagecheck.NOTE_UNCITED.format(noun='diagnosis', page='page')}
        for holder in (record['document'], record['rounds'][-1]):
            self.assertEqual([row['page_note'] for row in holder['codes']],
                             [{'kinds': [], 'pages': [], 'text': per_line['code'], 'reads': None}])
            self.assertEqual([row['page_note'] for row in holder['diagnoses']],
                             [{'kinds': [], 'pages': [], 'text': per_line['diagnosis'], 'reads': None}])
        old = release_3_zip(enc, release_3_files(enc, self.membership(), moment), moment)
        served = record_bundle.bundle(enc, self.membership(), now=moment, max_bytes=len(old))
        self.assertEqual(json.loads(unzip(served)['record.json'])['document']['codes'][0]['page_note']['text'],
                         per_line['code'])  # served with them
        with self.assertRaisesMessage(record_bundle.TooLarge, record_bundle.TOO_LARGE):
            record_bundle.bundle(enc, self.membership(), now=moment, max_bytes=len(old) - 1)  # as release 3 refused it

    def test_the_outer_bound_on_its_files_sets_the_line_aside_too(self):
        enc = f.encounter(self.ws, self.reviewer, title='ZZ-TITLE-MARKER-PASTE')
        f.paste(enc, self.reviewer, text='Synthetic repeated note line for the outer bound. ' * 8000)
        moment = timezone.now().replace(microsecond=0)
        files = release_3_files(enc, self.membership(), moment)
        raw = sum(len(data) for _, data in files)
        cap = -(-raw // 4)  # the least cap whose outer bound (4 times the cap) holds release 3's files
        self.assertLessEqual(len(release_3_zip(enc, files, moment)), cap)  # release 3 built it and served it
        self.assertGreater(raw + len(NOTICE), 4 * cap)  # counted with the line, the bound would refuse it unbuilt
        served = record_bundle.bundle(enc, self.membership(), now=moment, max_bytes=cap)
        self.assertEqual(unzip(served)['NOTICE.txt'], NOTICE)
        with self.assertRaisesMessage(record_bundle.TooLarge, record_bundle.TOO_LARGE):
            record_bundle.bundle(enc, self.membership(), now=moment, max_bytes=cap - 1)  # as release 3 refused it


@override_settings(STORAGES={'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
                             'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}})
class IsolationTests(BundleCase, TestCase):
    def test_a_bundle_holds_nothing_of_another_document_or_practice(self):
        mine = self.coded(marker='MINE')
        neighbour = self.coded(marker='NEXT')  # same practice
        foreign = self.coded(ws=self.other_ws, member=self.outsider, marker='FAR')  # another practice
        files = unzip(self.get_bundle(mine).content)
        blob = b'\n'.join(files.values())
        self.assertIn(b'ZZ-TITLE-MARKER-MINE', blob)  # the control: the markers are in the bundle at all
        others = [neighbour, foreign]
        for other in others:
            ids = [str(other.pk)] + [str(pk) for pk in Round.objects.filter(encounter=other).values_list('pk', flat=True)]
            ids += [str(pk) for pk in models.CodeDecision.objects.filter(encounter=other).values_list('pk', flat=True)]
            ids += [str(pk) for pk in models.ExportArtifact.objects.filter(encounter=other).values_list('pk', flat=True)]
            for value in ids:
                with self.subTest(other=other.title, id=value):
                    self.assertNotIn(value.encode(), blob)
        for marker in (b'MARKER-NEXT', b'ZZ-NOTE-NEXT', b'MARKER-FAR', b'ZZ-NOTE-FAR'):
            self.assertNotIn(marker, blob)
        record = json.loads(files['record.json'])
        self.assertEqual(len(record['rounds']), 2)
        self.assertEqual(sum(len(round_['decisions']) for round_ in record['rounds']), 2)


@override_settings(STORAGES={'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
                             'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}})
class ForeignFolderTests(BundleCase, TestCase):
    """Finding 6 (refute-lane4, data loss P8): a row of practice A that names a file in practice B's folder - a corrupted
    or crafted row - never puts B's bytes into A's bundle or export."""

    def crafted(self):
        word = self.word(marker='W')
        foreign = self.coded(ws=self.other_ws, member=self.outsider, marker='FAR')
        source = foreign.files.get()
        Round.objects.filter(encounter=word).update(view_pdf_storage_name=source.storage_name,
                                                    view_pdf_sha256=source.sha256)
        return word, source

    def test_a_bundle_never_serves_a_file_named_in_another_practices_folder(self):
        word, source = self.crafted()
        answer = self.get_bundle(word)
        self.assertEqual(answer.status_code, 409)
        self.assertNotIn(f.file_bytes(self.other_ws.pk, source.storage_name, source.sha256), answer.content)
        self.assertNotIn(b'ZZ-TEXT-MARKER-FAR', answer.content)
        self.assertFalse(Access.objects.filter(view=read_audit.MEMBER_BUNDLE_DOWNLOAD).exists())  # nothing was served, so nothing was recorded as served
        membership = models.Membership.objects.get(user=self.reviewer, workspace=self.ws)
        with self.assertRaises(storage.OriginalCorrupted):
            record_bundle.bundle(models.Encounter.objects.get(pk=word.pk), membership)

    def test_an_original_named_in_another_practices_folder_is_refused_too(self):
        note = self.coded(marker='MINE')
        name, digest, _ = storage.store_original(self.other_ws.pk, b'%PDF-1.7 ZZ-TEXT-MARKER-FAR %%EOF', 'far.pdf')
        with connection.cursor() as cursor:  # SourceFile refuses updates through the ORM: a crafted row
            cursor.execute('UPDATE studio_sourcefile SET storage_name = %s, sha256 = %s WHERE encounter_id = %s',
                           [name, digest, note.pk])
        answer = self.get_bundle(note)
        self.assertEqual(answer.status_code, 409)
        self.assertNotIn(b'ZZ-TEXT-MARKER-FAR', answer.content)

    def test_a_name_that_leaves_the_folder_through_dotdot_is_refused_too(self):
        # the lens's probe (refute-lane4 repairs, R6): '<A>/../<B>/<file>' passed the first-segment test, and B's bytes
        # went into A's bundle and A's practice export
        note, word = self.coded(marker='MINE'), self.word(marker='W')
        name, digest, _ = storage.store_original(self.other_ws.pk, b'%PDF-1.7 ZZ-TEXT-MARKER-FAR %%EOF', 'far.pdf')
        crafted = f'{self.ws.pk}/../{name}'
        with connection.cursor() as cursor:  # a crafted row, as above
            cursor.execute('UPDATE studio_sourcefile SET storage_name = %s, sha256 = %s WHERE encounter_id = %s',
                           [crafted, digest, note.pk])
        Round.objects.filter(encounter=word).update(view_pdf_storage_name=crafted, view_pdf_sha256=digest)
        for enc in (note, word):  # the original, and the converted PDF
            with self.subTest(enc=enc.title):
                answer = self.get_bundle(enc)
                self.assertEqual(answer.status_code, 409)
                self.assertNotIn(b'ZZ-TEXT-MARKER-FAR', answer.content)
        self.assertFalse(Access.objects.filter(view=read_audit.MEMBER_BUNDLE_DOWNLOAD).exists())
        with tempfile.TemporaryDirectory() as scratch:
            reason = Path(scratch) / 'reason.txt'
            reason.write_text('Synthetic: the practice asked for its data.', encoding='utf-8')
            with self.assertRaisesMessage(CommandError, "lies outside the practice's folder"):
                call_command('export_workspace', '--workspace', str(self.ws.pk), '--out', str(Path(scratch) / 'out'),
                             '--by', 'Synthetic Operator', '--reason-file', str(reason), stdout=io.StringIO())
            self.assertFalse((Path(scratch) / 'out').exists())

    def test_a_practice_export_with_such_a_row_is_abandoned_and_keeps_nothing(self):
        self.crafted()
        with tempfile.TemporaryDirectory() as scratch:
            reason = Path(scratch) / 'reason.txt'
            reason.write_text('Synthetic: the practice asked for its data.', encoding='utf-8')
            with self.assertRaisesMessage(CommandError, "lies outside the practice's folder"):
                call_command('export_workspace', '--workspace', str(self.ws.pk), '--out', str(Path(scratch) / 'out'),
                             '--by', 'Synthetic Operator', '--reason-file', str(reason), stdout=io.StringIO())
            self.assertFalse((Path(scratch) / 'out').exists())
        self.assertFalse(models.DisposalEvent.objects.exists())


# --- a whole practice -------------------------------------------------------------------------------------------------------

@override_settings(STORAGES={'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
                             'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}})
class PracticeExportTests(BundleCase, TestCase):
    def setUp(self):
        super().setUp()
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.scratch = Path(scratch.name)
        self.reason = self.scratch / 'reason.txt'
        self.reason.write_text('Synthetic: the practice ended its contract and asked for its data.', encoding='utf-8')

    def export(self, ws, name='export'):
        out = io.StringIO()
        call_command('export_workspace', '--workspace', str(ws.pk), '--out', str(self.scratch / name),
                     '--by', 'Synthetic Operator', '--reason-file', str(self.reason), stdout=out)
        return self.scratch / name, out.getvalue()

    def test_the_practice_export_holds_every_document_of_one_practice_and_nothing_of_the_other(self):
        note, word, paste = self.coded(marker='ONE'), self.word(marker='TWO'), self.done(pdf=False)
        foreign = self.coded(ws=self.other_ws, member=self.outsider, marker='FAR')
        folder, output = self.export(self.ws)
        documents = sorted(path.name for path in (folder / 'documents').iterdir())
        self.assertEqual(documents, sorted(str(enc.pk) for enc in (note, word, paste)))
        everything = b'\n'.join(path.read_bytes() for path in folder.rglob('*') if path.is_file())
        for value in (str(foreign.pk).encode(), b'MARKER-FAR', b'ZZ-NOTE-FAR', str(self.other_ws.pk).encode()):
            self.assertNotIn(value, everything)
        for value in (b'ZZ-TITLE-MARKER-ONE', b'ZZ-ANSWER-MARKER-ONE', CONVERTED + b'TWO'):
            self.assertIn(value, everything)  # the control: the practice's own data is there
        note_folder = folder / 'documents' / str(note.pk)
        self.assertEqual((note_folder / 'original' / 'zz-file-marker-ONE.pdf').read_bytes(),
                         f.PDF_BYTES + b'ZZ-TEXT-MARKER-ONE')
        self.assertEqual(json.loads((note_folder / 'record.json').read_text())['document']['id'], str(note.pk))
        manifest = json.loads((folder / 'manifest.json').read_text())
        self.assertEqual(manifest['workspace']['id'], str(self.ws.pk))
        self.assertEqual({item['id'] for item in manifest['documents']}, set(documents))
        self.assertTrue(manifest['decisions'] and manifest['answers'] and manifest['codes'])
        self.assertTrue(all(row['by'] and row['at'] for row in manifest['decisions']))
        self.assertEqual({row['event'] for row in manifest['audit_trail']} >= {'encounter.created', 'decision.recorded'},
                         True)
        with open(folder / 'codes.csv', newline='', encoding='utf-8') as handle:
            self.assertEqual({row['document'] for row in csv.DictReader(handle)}, {str(note.pk), str(word.pk),
                                                                                    str(paste.pk)})
        sums = dict(reversed(line.split('  ', 1)) for line in (folder / 'SHA256SUMS').read_text().splitlines())
        on_disk = {str(path.relative_to(folder)) for path in folder.rglob('*') if path.is_file()} - {'SHA256SUMS'}
        self.assertEqual(set(sums), on_disk)
        # release 3.1 (R4-7): the AMA's line beside the tables and in every document's folder, each named in SHA256SUMS
        # and its manifest; the practice manifest and every record.json carry it as "notice"
        self.assertEqual((folder / 'NOTICE.txt').read_bytes(), NOTICE)
        self.assertEqual(manifest['notice'], ama.AMA_LINE)
        self.assertEqual(list(manifest)[:3], ['format', 'notice', 'generated_at'])
        self.assertIn('NOTICE.txt', {item['path'] for item in manifest['files']})
        for document in documents:
            with self.subTest(document=document):
                home = folder / 'documents' / document
                self.assertEqual((home / 'NOTICE.txt').read_bytes(), NOTICE)
                self.assertEqual(json.loads((home / 'record.json').read_text(encoding='utf-8'))['notice'], ama.AMA_LINE)
                listed = {item['path'] for item in json.loads((home / 'manifest.json').read_text())['files']}
                self.assertEqual(listed, {str(path.relative_to(home)) for path in home.rglob('*') if path.is_file()}
                                 - {'manifest.json'})
                self.assertIn('NOTICE.txt', listed)
                self.assertIn(f'documents/{document}/NOTICE.txt', sums)
        for path, digest in sums.items():  # every file's sha256 verifies
            self.assertEqual(hashlib.sha256((folder / path).read_bytes()).hexdigest(), digest)
        self.assertEqual(stat.S_IMODE(folder.stat().st_mode), 0o700)
        self.assertTrue(all(stat.S_IMODE(path.stat().st_mode) == (0o700 if path.is_dir() else 0o600)
                            for path in folder.rglob('*')))
        event = models.DisposalEvent.objects.get(stage=models.DisposalEvent.EXPORTED)
        self.assertEqual((event.workspace_id, sorted(event.encounter_ids), event.run_by),
                         (self.ws.pk, documents, 'Synthetic Operator'))
        self.assertEqual(event.manifest_digest, hashlib.sha256((folder / 'manifest.json').read_bytes()).hexdigest())
        self.assertIn(event.manifest_digest, output)
        for marker in ('ZZ-TITLE-MARKER', 'zz-file-marker', 'ZZ-ANSWER-MARKER'):
            self.assertNotIn(marker, output)  # the receipt carries counts and digests only

    def test_an_export_is_written_once_into_a_new_folder(self):
        self.coded()
        self.export(self.ws)
        with self.assertRaises(CommandError):
            self.export(self.ws)
        self.assertEqual(models.DisposalEvent.objects.filter(stage=models.DisposalEvent.EXPORTED).count(), 1)

    def test_an_export_that_fails_midway_leaves_no_folder(self):
        self.coded()
        with mock.patch.object(record_bundle, '_audit_trail', side_effect=RuntimeError('synthetic failure')):
            with self.assertRaises(RuntimeError):
                self.export(self.ws, 'broken')
        self.assertFalse((self.scratch / 'broken').exists())
        self.assertFalse(models.DisposalEvent.objects.exists())
        self.assertEqual(os.listdir(self.scratch), ['reason.txt'])


# --- release 3 (R3-17): what record.json and the practice export add ------------------------------------------------------

@override_settings(STORAGES={'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
                             'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}})
class ReleaseThreeRecordTests(BundleCase, TestCase):
    """Each round of record.json carries release 3's keys, always present and empty for a round coded with ICD-10 off
    (as the document block's own keys are, D-X-74); the latest round's code rows are the page's, key for key; the
    practice export's release-2 tables keep their columns and its release-3 tables are written, header only when empty."""

    def test_each_round_carries_release_3s_keys_empty_for_a_round_coded_with_icd10_off(self):
        enc = self.coded()
        app = self.client_for(self.reviewer).get(f'/api/encounters/{enc.pk}').json()
        record = json.loads(unzip(self.get_bundle(enc).content)['record.json'])
        # the page's rows, the release-3 keys included (and the three anesthesia keys not, the lead's D1152)
        self.assertEqual(record['rounds'][-1]['codes'], main_rows(self, app['codes']))
        for round_ in record['rounds']:
            with self.subTest(round=round_['number']):
                self.assertEqual((round_['diagnoses'], round_['found_answers'], round_['automatic'],
                                  round_['context']['service_date_corrected']), ([], [], False, None))
                self.assertEqual([(code['diagnoses'], code['second_check_diagnoses'], code['reference'])
                                  for code in round_['codes']], [([], None, None)] * len(round_['codes']))
                self.assertEqual({(answer['kind'], answer['chosen_from'], answer['replaces_found'], len(answer['quotes']))
                                  for answer in round_['answers']} - {('practice', None, None, 0)}, set())
        self.assertEqual([row['answer'] for row in record['rounds'][0]['answers']], ['ZZ-ANSWER-MARKER-X'])

    def test_release_2s_tables_keep_their_columns_and_release_3s_are_written(self):
        self.coded()
        reason = Path(self.enterContext(tempfile.TemporaryDirectory())) / 'reason.txt'
        reason.write_text('Synthetic: the practice asked for its data.', encoding='utf-8')
        folder = reason.parent / 'out'
        call_command('export_workspace', '--workspace', str(self.ws.pk), '--out', str(folder), '--by',
                     'Synthetic Operator', '--reason-file', str(reason), stdout=io.StringIO())
        head = lambda name: (folder / name).read_text(encoding='utf-8').splitlines()[0]  # noqa: E731
        self.assertEqual(head('codes.csv'), 'document,round,line,code,units,modifiers,status,decision,decided_by,'
                                            'decided_at')
        self.assertEqual(head('decisions.csv'), 'document,round,line,code,id,action,by,at,note')
        self.assertEqual(head('answers.csv'), 'document,round,question,answer,by,at')
        self.assertEqual(head('documents.csv'), 'id,folder,title,created_at,state,service_date,insurance')
        self.assertEqual(head('audit.csv'), 'at,event,document,by,data')
        self.assertEqual((folder / 'diagnoses.csv').read_text(encoding='utf-8').splitlines(),
                         ['document,round,line,letter,code,title,status,note,checked_on_read,decision,decided_by,'
                          'decided_at'])
        self.assertEqual((folder / 'found_answers.csv').read_text(encoding='utf-8').splitlines(),
                         ['document,round,id,question,state,quotes,reading,acts'])
        manifest = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
        self.assertEqual((manifest['diagnoses'], manifest['found_answers']), ([], []))
        self.assertTrue(all(code['diagnoses'] == [] and code['fact'] is None for code in manifest['codes']))
        event = models.DisposalEvent.objects.get(stage=models.DisposalEvent.EXPORTED)
        self.assertEqual((event.counts['diagnoses'], event.counts['found_answers']), (0, 0))


class ReleaseThreeFoundRecordTests(TestCase):
    """record.json's found answers of a round (record_bundle._found_answers): only what the page could show, its
    passages and, apart, the reading of an accepted one, and every act with who and when."""

    def test_only_what_the_page_could_show_with_its_passages_reading_and_acts(self):
        from types import SimpleNamespace
        from studio import customer
        round_ = SimpleNamespace(pk=uuid.uuid4())
        member = SimpleNamespace(pk=uuid.uuid4(), label=lambda: 'Reviewer')
        now = timezone.now()

        def row(outcome, accepted=True, quotes=({'text': 'The cecum was reached.', 'page': 3},), round_id=None):
            return SimpleNamespace(pk=uuid.uuid4(), round_id=round_id or round_.pk, question='Was the cecum reached?',
                                   outcome=outcome, accepted=accepted, answer='It was reached.', quotes=list(quotes))

        accepted, unconfirmed, conflict, missing = row('answered'), row('answered', False), row('conflicting'), \
            row('not_documented', quotes=())
        elsewhere, asked = row('answered', round_id=uuid.uuid4()), row('not_in_document')
        acts = {accepted.pk: [SimpleNamespace(action='used', actor=member, actor_id=member.pk, created_at=now)]}
        found = customer.FoundRecord({item.pk: item for item in (accepted, unconfirmed, conflict, missing, elsewhere,
                                                                 asked)}, acts)
        out = record_bundle._found_answers(round_, found, {member.pk})
        self.assertEqual([item['state'] for item in out], ['found', 'conflicting', 'not_found'])
        self.assertEqual(out[0]['reading'], 'It was reached.')
        self.assertEqual((out[1]['reading'], out[2]['reading'], out[2]['quotes']), (None, None, []))
        self.assertEqual(out[0]['acts'], [{'action': 'used', 'by': 'Reviewer', 'at': customer.iso(now)}])
        self.assertEqual(out[0]['quotes'], [{'text': 'The cecum was reached.', 'page': 3}])


class ReleaseThreeLabelTests(SimpleTestCase):
    """The lead's U-Q3 and M-Q3: record.json and the practice export carry their labels always (U-Q4: @1), and the
    customer denylist allows exactly these two, so the walk's scan and ops/scan_customer.py read them as labels, never
    as an id; a later label is a hit until the denylist allows it too (the list's vectors hold both readers to it)."""

    def test_the_ama_line_is_clean_under_the_customer_scan_as_json_and_as_a_file(self):
        # release 3.1 (R4-7): record.json's and the practice manifest's "notice", and NOTICE.txt, are customer surfaces
        sc = rounds.scan_customer()
        self.assertEqual(sc.scan_json({'format': record_bundle.FORMAT, 'notice': ama.AMA_LINE},
                                      sc.scan_context()), [])
        hits = []
        sc.scan_text(record_bundle.notice_bytes().decode('utf-8'), sc.scan_context(), 'file', 'NOTICE.txt', hits)
        self.assertEqual(hits, [])
        planted = []
        sc.scan_text('A notice from Claude', sc.scan_context(), 'file', 'NOTICE.txt', planted)
        self.assertTrue(planted, 'the control: the scan reads a file this way')

    def test_the_record_and_practice_export_labels_are_allowed_and_a_later_one_is_not(self):
        sc = rounds.scan_customer()
        self.assertLessEqual({record_bundle.FORMAT, record_bundle.PRACTICE_FORMAT}, set(rounds.denylist()['allowed']))
        for label in (record_bundle.FORMAT, record_bundle.PRACTICE_FORMAT):
            with self.subTest(label=label):
                self.assertEqual(sc.scan_json({'format': label}, sc.scan_context()), [])
                name, number = label.rsplit('@', 1)
                later = f'{name}@{int(number) + 1}'
                self.assertEqual({hit['id'] for hit in sc.scan_json({'format': later}, sc.scan_context())},
                                 {'versioned_id'}, 'the control: a label the denylist does not allow is an id')
