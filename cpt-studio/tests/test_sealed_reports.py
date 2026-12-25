"""Stored reports sealed (F1's second half; studio.exports and studio.record_bundle over studio.file_crypto).

- Off, as a release before this one has it, a report is stored as it was made: no key made, none asked for.
- On, the database holds a report sealed for its practice and its own id; its sha256 stays the file's as it was made.
- One reader (exports.stored_bytes) gives the download, the bundle and the practice export the same bytes, sealed or
  plain, whatever the switch says now.
- A report that is not the recorded file or does not open, or whose key cannot be had, answers as a stored file does
  then: 409, and nothing recorded; a bundle is refused, a practice export abandoned. A damaged one is never answered as
  the current report. Without a key no new report is stored.
- A report stored before is sealed in place (exports.seal_in_place), and the file it gives stays the same.

Synthetic data only; every key is made here and lives in the test's environment."""
from __future__ import annotations

import hashlib
import io
import os
import re
import tempfile
from pathlib import Path
from unittest import mock

from django.core.management import CommandError, call_command
from django.db import connection
from django.test import TestCase
from django.utils import timezone

from studio import customer, exports, file_crypto, models, read_audit, storage
from studio.fable.document import NOT_NOW_TEXT, STORAGE_TEXT
from tests.test_bundles import BundleCase, unzip
from tests.test_exports import Export, ExportCase
from tests.test_sealed_files import Sealing, kek_text

Access = models.AccessRecord


def damaged(blob) -> dict:
    """{what became of it: ``blob`` changed so that it is no more the bytes that were stored}. The first four take the sealed
    format from a sealed one: nothing but its recorded sha256 tells what it was."""
    def flipped(at):
        return blob[:at] + bytes([blob[at] ^ 1]) + blob[at + 1:]
    return {'its first byte changed': flipped(0), 'its fifth byte changed': flipped(4), 'cut to 36 bytes': blob[:36],
            'emptied': b'', 'its last byte changed': flipped(len(blob) - 1), 'its last byte lost': blob[:-1]}


OLD_TEXT = b'SYNTHETIC DATA. An export an earlier release stored: 45385, a 9 mm polyp, removed by snare.\n'


def in_the_database(export_id) -> bytes:
    """The column's own bytes, read past every reader of the app."""
    with connection.cursor() as cursor:
        cursor.execute('SELECT content FROM studio_exportartifact WHERE id = %s', [export_id])
        return bytes(cursor.fetchone()[0])


def pieces(data: bytes) -> list:
    """Every 32 bytes of ``data`` in a row, one after the other: none of them may stand in a sealed copy."""
    return [data[start:start + 32] for start in range(0, len(data) - 31, 32)]


class ReportCase(Sealing, ExportCase):
    def setUp(self):
        super().setUp()
        self.approve('45385')

    def made(self, kind='draft', fmt='pdf'):
        """(the row the API answered, the file as it was made): the file is caught where the writer returns it."""
        name = 'render_xlsx' if fmt == 'xlsx' else 'render_pdf'
        real, files = getattr(exports, name), []

        def render(*args):
            files.append(real(*args))
            return files[-1]
        with mock.patch.object(exports, name, side_effect=render):
            response = self.export(kind, fmt)
        self.assertEqual(response.status_code, 201, response.content)
        (content,) = files
        return response.json(), content

    def stored_earlier(self, content=OLD_TEXT, fmt='txt'):
        """An export as an earlier release stored it: plain, whatever the switch says."""
        return Export.objects.create(encounter=self.enc, round=self.round, kind='draft', fmt=fmt,
                                     filename=f'CPT-Studio-draft-r1-20261120T101500.{fmt}', content=content,
                                     sha256=hashlib.sha256(content).hexdigest(), created_by=self.reviewer)

    def overwrite(self, export_id, content):
        with connection.cursor() as cursor:
            cursor.execute('UPDATE studio_exportartifact SET content = %s WHERE id = %s', [content, export_id])
            self.assertEqual(cursor.rowcount, 1)

    def get(self, export_id, client=None):
        return (client or self.client).get(f'/api/reports/{export_id}/download')

    def assertRefused(self, export_id, said=STORAGE_TEXT):
        """The member's answer for a stored file that cannot be read back: 409 with its sentence, and no read recorded.
        NOT_NOW_TEXT while only its key cannot be had: nothing is said against the file."""
        served = Access.objects.filter(view=read_audit.MEMBER_REPORT_DOWNLOAD).count()
        answer = self.get(export_id)
        self.assertEqual((answer.status_code, answer.json()), (409, {'error': said, 'details': {}}))
        self.assertEqual(Access.objects.filter(view=read_audit.MEMBER_REPORT_DOWNLOAD).count(), served)


class SwitchedOffTests(ReportCase):
    """While the switch is off a report is stored and served as it was made, and no key is asked for."""
    switch = 'off'

    def setUp(self):
        super().setUp()
        self.kek(None)  # as every install is today: no key anywhere

    def test_every_report_is_stored_as_it_was_made_and_served_as_stored(self):
        with mock.patch.object(file_crypto, '_data_key') as key:
            for kind, fmt in (('draft', 'pdf'), ('approved', 'pdf'), ('approved', 'xlsx')):
                with self.subTest(kind=kind, fmt=fmt):
                    row, content = self.made(kind, fmt)
                    self.assertEqual(in_the_database(row['id']), content)
                    self.assertEqual(Export.objects.get(pk=row['id']).sha256, hashlib.sha256(content).hexdigest())
                    self.assertEqual(self.download(row).content, content)
        key.assert_not_called()
        self.assertFalse(models.FileKey.objects.exists())

    def test_a_plain_report_is_served_with_no_statement_and_a_changed_one_to_nobody(self):
        export = self.stored_earlier()
        with self.assertNumQueries(0):
            self.assertEqual(exports.stored_bytes(self.ws.pk, export), OLD_TEXT)
        for label, stored in damaged(OLD_TEXT).items():
            with self.subTest(label):
                self.overwrite(export.pk, stored)
                self.assertRefused(export.pk)
        self.overwrite(export.pk, OLD_TEXT)
        self.assertEqual(self.get(export.pk).content, OLD_TEXT)


class SealedReportTests(ReportCase):
    """While files are sealed the database holds none of a report's bytes, and every reader gives the file itself."""

    def test_a_report_is_sealed_for_its_practice_and_its_id_and_served_as_it_was_made(self):
        for kind, fmt in (('draft', 'pdf'), ('approved', 'pdf'), ('approved', 'xlsx')):
            with self.subTest(kind=kind, fmt=fmt):
                row, content = self.made(kind, fmt)
                blob, export = in_the_database(row['id']), Export.objects.get(pk=row['id'])
                self.assertTrue(file_crypto.is_sealed(blob))
                self.assertEqual([piece for piece in pieces(content) if piece in blob], [])
                self.assertEqual(export.sha256, hashlib.sha256(content).hexdigest())  # the file's, not the blob's
                self.assertEqual(file_crypto.open_sealed(self.ws.pk, blob, f'report:{row["id"]}'), content)
                answer = self.download(row)
                self.assertEqual(answer.content, content)
                self.assertEqual((answer['Content-Type'], answer['Content-Disposition']),
                                 (exports.CONTENT_TYPES[fmt], f'attachment; filename="{row["filename"]}"'))
        self.assertEqual(models.FileKey.objects.get().workspace_id, self.ws.pk)
        self.assertEqual(self.get(row['id'], self.client_for(self.outsider)).status_code, 404)  # as ever

    def test_a_report_still_current_is_answered_again_and_none_is_stored_twice(self):
        row, content = self.made()
        again = self.export('draft')
        self.assertEqual((again.status_code, again.json()['id']), (200, row['id']))
        self.assertEqual(Export.objects.count(), 1)
        self.assertEqual(self.download(again.json()).content, content)

    def test_without_a_key_no_report_is_stored_and_the_member_is_told_so(self):
        keys = list(models.FileKey.objects.values())  # the document's own: it was stored sealed
        for text in (None, 'not base64!'):
            self.kek(text)
            for kind, fmt, sentence in (('draft', 'pdf', exports.PDF_NOT_MADE), ('approved', 'xlsx', exports.XLSX_NOT_MADE)):
                with self.subTest(kek=text, fmt=fmt), self.assertLogs('studio.exports', 'ERROR') as logged:
                    refused = self.export(kind, fmt)
                self.assertEqual((refused.status_code, refused.json()['error']), (503, sentence))
                self.assertIn('StoreKeyUnavailable', logged.output[0])
        self.assertFalse(Export.objects.exists())
        self.assertEqual(list(models.FileKey.objects.values()), keys)
        self.assertFalse(models.AuditEvent.objects.filter(event=customer.EXPORT_MADE).exists())

    def test_a_report_that_does_not_open_answers_as_a_changed_file_and_is_not_recorded(self):
        (first, content), (second, _) = self.made(), self.made('approved')
        blob = in_the_database(first['id'])
        elsewhere = file_crypto.seal(self.other_ws.pk, content, f'report:{first["id"]}')
        others_words = file_crypto.seal(self.ws.pk, b'%PDF-1.7 other words', f'report:{first["id"]}')
        for label, stored in {**damaged(blob), 'another report\'s': in_the_database(second['id']),
                              'another practice\'s': elsewhere, 'not the recorded words': others_words}.items():
            with self.subTest(label):
                self.overwrite(first['id'], stored)
                with self.assertRaises(storage.OriginalCorrupted):
                    exports.stored_bytes(self.ws.pk, Export.objects.get(pk=first['id']))
                self.assertRefused(first['id'])
        self.overwrite(first['id'], blob)
        self.assertEqual(self.get(first['id']).content, content)

    def test_a_request_answers_a_stored_report_only_while_it_is_whole(self):
        """Else no request could ever make a new one in its place: the same report is asked for again and again."""
        for switch in ('off', 'on'):
            with self.subTest(switch=switch):
                self.turn(switch)
                Export.objects.all()._raw_delete(Export.objects.db)
                (first, _), again = self.made(), self.export('draft')
                self.assertEqual((again.status_code, again.json()['id']), (200, first['id']))  # the control
                whole = in_the_database(first['id'])
                self.overwrite(first['id'], damaged(whole)['its last byte changed'])
                second, content = self.made()  # a new one, 201
                self.assertEqual(self.get(second['id']).content, content)
                again = self.export('draft')
                self.assertEqual((again.status_code, again.json()['id']), (200, second['id']))
                self.overwrite(first['id'], whole)  # an older one that is whole, and the newest damaged
                self.overwrite(second['id'], damaged(whole)['emptied'])
                again = self.export('draft')
                self.assertEqual((again.status_code, again.json()['id']), (200, first['id']))
                self.assertEqual(Export.objects.count(), 2)

    def test_a_report_whose_key_cannot_be_had_is_still_the_current_one(self):
        """It opens again with the key: nothing is made in its place."""
        right, (row, content) = os.environ[file_crypto.KEK_NAME], self.made()
        for text in (None, kek_text()):
            with self.subTest(kek=text and len(text)):
                self.kek(text)
                again = self.export('draft')
                self.assertEqual((again.status_code, again.json()['id']), (200, row['id']))
        self.kek(right)
        self.assertEqual((self.get(row['id']).content, Export.objects.count()), (content, 1))

    def test_a_missing_or_wrong_key_is_never_told_as_a_changed_report(self):
        right, (row, content) = os.environ[file_crypto.KEK_NAME], self.made()
        export = Export.objects.get(pk=row['id'])

        def unreadable():
            with self.assertRaises(storage.StoreKeyUnavailable) as refused:
                exports.stored_bytes(self.ws.pk, export)
            self.assertIsInstance(refused.exception, OSError)
            self.assertRefused(row['id'], NOT_NOW_TEXT)
        for text in (None, kek_text()):
            with self.subTest(kek=text and len(text)):
                self.kek(text)
                unreadable()
        self.kek(right)
        self.assertEqual(self.get(row['id']).content, content)
        models.FileKey.objects.update(destroyed_at=timezone.now())
        unreadable()


class MixedReportTests(ReportCase):
    """Plain and sealed reports stand side by side, and each is served as it was made, the switch on or off."""

    def test_every_report_is_served_whatever_the_switch_says_now(self):
        lookalike = file_crypto.MAGIC + b' is how this synthetic report begins. ' + OLD_TEXT
        old, odd = self.stored_earlier(), self.stored_earlier(lookalike, 'csv')
        row, content = self.made()
        self.assertEqual((in_the_database(old.pk), in_the_database(odd.pk)), (OLD_TEXT, lookalike))
        self.assertTrue(file_crypto.is_sealed(in_the_database(row['id'])))
        self.assertTrue(file_crypto.is_sealed(lookalike))  # by its first bytes alone
        for switch in ('on', 'off'):
            self.turn(switch)
            for pk, made in ((old.pk, OLD_TEXT), (odd.pk, lookalike), (row['id'], content)):
                with self.subTest(switch=switch, begins=made[:8]):
                    self.assertEqual(self.get(pk).content, made)
        self.kek(None)  # a plain report never needs a key
        for pk, made in ((old.pk, OLD_TEXT), (odd.pk, lookalike)):
            self.assertEqual(self.get(pk).content, made)
        self.assertRefused(row['id'], NOT_NOW_TEXT)


class SealReportInPlaceTests(ReportCase):
    """A report stored plain is sealed where it stands: its row holds the old bytes or the new ones, and both read."""

    def seal(self, export):
        return exports.seal_in_place(self.ws.pk, Export.objects.get(pk=export.pk))

    def test_a_plain_report_is_sealed_once_and_gives_the_same_file(self):
        lookalike = file_crypto.MAGIC + b' is how this synthetic report begins. ' + OLD_TEXT
        for content in (OLD_TEXT, lookalike):
            with self.subTest(content=content[:5]):
                export = self.stored_earlier(content)
                before = Export.objects.filter(pk=export.pk).values().get()
                self.assertIs(self.seal(export), True)
                blob = in_the_database(export.pk)
                self.assertTrue(file_crypto.is_sealed(blob))
                self.assertNotIn(b'9 mm polyp', blob)
                self.assertEqual(self.get(export.pk).content, content)
                after = Export.objects.filter(pk=export.pk).values().get()
                self.assertEqual({**after, 'content': None}, {**before, 'content': None})  # nothing else of it moved
                self.assertIs(self.seal(export), False)  # sealed already: left byte for byte
                self.assertEqual(in_the_database(export.pk), blob)

    def test_a_report_that_is_not_the_recorded_one_is_left_as_it_is(self):
        export = self.stored_earlier()
        self.overwrite(export.pk, OLD_TEXT + b'changed')
        with self.assertRaises(storage.OriginalCorrupted):
            self.seal(export)
        self.assertEqual(in_the_database(export.pk), OLD_TEXT + b'changed')

    def test_stopped_anywhere_the_row_holds_bytes_that_read(self):
        export, real = self.stored_earlier(), exports._as_made
        with mock.patch.object(file_crypto, 'seal', side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            self.seal(export)
        self.assertEqual(in_the_database(export.pk), OLD_TEXT)
        for label, read_back in {'it stops': KeyboardInterrupt(), 'it reads other bytes': (b'other', True),
                                 'it reads them plain': (OLD_TEXT, False)}.items():
            answers = iter([None, read_back])  # the first look at the row is the real one; the second is the check

            def as_made(workspace_id, row):
                answer = next(answers)
                if isinstance(answer, BaseException):
                    raise answer
                return answer or real(workspace_id, row)
            with self.subTest(label), mock.patch.object(exports, '_as_made', side_effect=as_made):
                with self.assertRaises((KeyboardInterrupt, storage.OriginalCorrupted)):
                    self.seal(export)
            self.assertEqual(in_the_database(export.pk), OLD_TEXT)
        self.assertIs(self.seal(export), True)  # run again
        self.assertEqual(self.get(export.pk).content, OLD_TEXT)


class SealedBundleTests(Sealing, BundleCase, TestCase):
    """A bundle and a practice export hold every file as it was made, though the disk and the database hold them sealed."""

    def test_a_bundle_and_a_practice_export_hold_the_files_themselves(self):
        note, word = self.coded(marker='ONE'), self.word(marker='TWO')
        report = Export.objects.get(encounter=note)
        self.assertTrue(file_crypto.is_sealed(in_the_database(report.pk)))
        for stored in Path(self._originals.name).rglob('*'):
            if stored.is_file():
                self.assertTrue(file_crypto.is_sealed(stored.read_bytes()))
        made = file_crypto.open_sealed(self.ws.pk, in_the_database(report.pk), f'report:{report.pk}')
        self.assertTrue(made.startswith(b'%PDF-'))
        original = unzip(self.get_bundle(note).content)
        self.assertEqual(original[f'reports/{report.filename}'], made)
        self.assertIn(b'ZZ-TEXT-MARKER-ONE', original['original/zz-file-marker-ONE.pdf'])
        converted = unzip(self.get_bundle(word).content)
        self.assertIn(b'PK\x03\x04 synthetic word bytes', converted['original/zz-file-marker-TWO.docx'])
        self.assertIn(b'the synthetic conversion of a Word file', converted['converted/zz-file-marker-TWO.pdf'])
        with tempfile.TemporaryDirectory() as scratch:
            folder = self.practice_export(Path(scratch))
            home = folder / 'documents' / str(note.pk) / 'reports'
            self.assertEqual((home / f'{report.pk}-{report.filename}').read_bytes(), made)
            for path in folder.rglob('*'):
                if path.is_file():
                    self.assertFalse(file_crypto.is_sealed(path.read_bytes()), path.name)

    def practice_export(self, scratch):
        (scratch / 'reason.txt').write_text('Synthetic: the practice asked for its data.', encoding='utf-8')
        call_command('export_workspace', '--workspace', str(self.ws.pk), '--out', str(scratch / 'export'),
                     '--by', 'Synthetic Operator', '--reason-file', str(scratch / 'reason.txt'), stdout=io.StringIO())
        return scratch / 'export'

    def test_a_bundle_with_a_report_that_does_not_open_is_refused_and_a_practice_export_abandoned(self):
        note = self.coded()
        self.turn('off')
        plain = self.coded(marker='PLAIN')  # its files need no key: what refuses below is the sealed ones alone
        with mock.patch.object(exports, 'stored_bytes', side_effect=storage.StoreKeyUnavailable('synthetic')):
            refused = self.get_bundle(note)
        self.assertEqual((refused.status_code, refused.json()['error']), (409, NOT_NOW_TEXT))
        self.kek(None)
        refused = self.get_bundle(note)
        self.assertEqual((refused.status_code, refused.json()['error']), (409, NOT_NOW_TEXT))
        self.assertFalse(Access.objects.filter(view=read_audit.MEMBER_BUNDLE_DOWNLOAD).exists())
        self.assertEqual(self.get_bundle(plain).status_code, 200)
        with tempfile.TemporaryDirectory() as scratch:
            with self.assertRaisesRegex(CommandError, 'abandoned and nothing was kept'):
                self.practice_export(Path(scratch))
            self.assertEqual(os.listdir(scratch), ['reason.txt'])
        self.assertFalse(models.DisposalEvent.objects.exists())

    def test_a_damaged_report_goes_into_no_bundle_and_no_practice_export(self):
        """As a damaged original does not. A bundle holds the newest report: one made again in its place makes it whole; a
        practice export holds every one, the damaged one too."""
        for switch in ('off', 'on'):
            with self.subTest(switch=switch):
                self.turn(switch)
                note = self.coded(marker=switch)
                report = Export.objects.get(encounter=note)
                with connection.cursor() as cursor:
                    cursor.execute('UPDATE studio_exportartifact SET content = %s WHERE id = %s',
                                   [damaged(in_the_database(report.pk))['its first byte changed'], report.pk])
                refused = self.get_bundle(note)
                self.assertEqual((refused.status_code, refused.json()['error']), (409, STORAGE_TEXT))
                again = self.client_for(self.reviewer).post(
                    f'/api/encounters/{note.pk}/reports', {'kind': 'draft', 'fmt': 'pdf', 'round': 2},
                    content_type='application/json')
                self.assertEqual(again.status_code, 201, again.content)
                files = unzip(self.get_bundle(note).content)
                self.assertTrue(files[f'reports/{again.json()["filename"]}'].startswith(b'%PDF-'))
                with tempfile.TemporaryDirectory() as scratch, self.assertRaisesRegex(CommandError, 'abandoned'):
                    self.practice_export(Path(scratch))


class OneReaderTests(TestCase):
    def test_the_column_is_read_by_the_one_reader_alone(self):
        """A reader that takes the column itself would hand a member sealed bytes once the switch is on: every place in
        the app that names a report's ``content`` attribute is the one reader's."""
        app = Path(exports.__file__).resolve().parents[1]
        found = []
        for package in ('studio', 'dictation', 'cptstudio'):
            for path in sorted((app / package).rglob('*.py')):
                if 'migrations' in path.parts or 'cred' in path.name:
                    continue
                for number, line in enumerate(path.read_text(encoding='utf-8').splitlines(), start=1):
                    if re.search(r'\b(export|report|artifact|stored|row|item)\.content\b', line):
                        found.append((str(path.relative_to(app)), line.strip()))
        self.assertEqual(found, [('studio/exports.py', 'stored = bytes(export.content)')])
