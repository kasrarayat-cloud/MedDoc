"""studio.file_crypto (release 1, F1; RELEASE-1-SPEC 3.3 and 3.7): AES-256-GCM sealing of stored files with a practice's
own data key, wrapped by a key-encryption key that never enters the database. Round trips; a flipped byte, another
practice or a changed AAD is refused; the key's sources and the system check. Synthetic keys and bytes only: every key
here is made by the test and lives in its temporary folder or its patched environment."""
from __future__ import annotations

import base64
import io
import os
import tempfile
from pathlib import Path
from unittest import mock

from django.core import checks
from django.core.management import call_command
from django.core.management.base import SystemCheckError
from django.test import TestCase, override_settings
from django.utils import timezone

from studio import file_crypto, models
from tests.support import coding as f
from tests.test_r1_foundation import load_settings

DATA = b'%PDF-1.7\n% a synthetic original, sealed and opened by the file_crypto tests\n%%EOF\n'
AAD = 'original:synthetic-storage-name.pdf'


def kek_text():
    return base64.b64encode(os.urandom(32)).decode('ascii')


class KeyCase(TestCase):
    def setUp(self):
        self.ws, self.other_ws = f.workspace(), f.workspace('Another synthetic practice')
        self.kek = kek_text()
        self.enterContext(override_settings(FILES_KEK_FILE=''))  # this key, never the one the tests were started with
        patcher = mock.patch.dict(os.environ, {file_crypto.KEK_NAME: self.kek})
        patcher.start()
        self.addCleanup(patcher.stop)


class RoundTripTests(KeyCase):
    def test_a_sealed_file_opens_to_its_bytes_and_shows_none_of_them(self):
        sealed = file_crypto.seal(self.ws.pk, DATA, AAD)
        self.assertTrue(sealed.startswith(b'CPTF1'))
        self.assertTrue(file_crypto.is_sealed(sealed))
        self.assertEqual(len(sealed), file_crypto.HEADER_BYTES + len(DATA) + file_crypto.TAG_BYTES)
        self.assertNotIn(b'synthetic original', sealed)
        self.assertEqual(file_crypto.open_sealed(self.ws.pk, sealed, AAD), DATA)
        self.assertEqual(file_crypto.open_sealed(str(self.ws.pk), memoryview(sealed), AAD.encode()), DATA)
        self.assertNotEqual(file_crypto.seal(self.ws, DATA, AAD), sealed)  # a fresh nonce every time
        for data in (b'', os.urandom(1024 * 1024)):
            with self.subTest(size=len(data)):
                self.assertEqual(file_crypto.open_sealed(self.ws.pk, file_crypto.seal(self.ws.pk, data, AAD), AAD), data)

    def test_a_flipped_byte_anywhere_is_refused(self):
        sealed = file_crypto.seal(self.ws.pk, b'synthetic', AAD)
        for position in range(len(sealed)):
            changed = bytearray(sealed)
            changed[position] ^= 0x01
            with self.subTest(position=position), self.assertRaises(file_crypto.NotAuthentic):
                file_crypto.open_sealed(self.ws.pk, bytes(changed), AAD)
        for cut in (sealed[:-1], sealed[:file_crypto.HEADER_BYTES + file_crypto.TAG_BYTES - 1], sealed + b'\x00'):
            with self.subTest(length=len(cut)), self.assertRaises(file_crypto.NotAuthentic):
                file_crypto.open_sealed(self.ws.pk, cut, AAD)

    def test_a_changed_aad_is_refused(self):
        sealed = file_crypto.seal(self.ws.pk, DATA, AAD)
        for other in ('original:synthetic-storage-name.pdg', 'view:synthetic-storage-name.pdf', AAD + ' ', AAD[:-1],
                      'export:00000000-0000-4000-8000-000000000001'):
            with self.subTest(aad=other), self.assertRaises(file_crypto.NotAuthentic):
                file_crypto.open_sealed(self.ws.pk, sealed, other)
        self.assertEqual(file_crypto.open_sealed(self.ws.pk, sealed, AAD), DATA)  # the control

    def test_a_blob_moved_to_another_practice_is_refused(self):
        sealed = file_crypto.seal(self.ws.pk, DATA, AAD)
        with self.assertRaises(file_crypto.KeyUnavailable):  # the other practice has sealed nothing: it has no key
            file_crypto.open_sealed(self.other_ws.pk, sealed, AAD)
        file_crypto.seal(self.other_ws.pk, b'its own', AAD)
        with self.assertRaises(file_crypto.NotAuthentic):  # with its own key: still not its blob
            file_crypto.open_sealed(self.other_ws.pk, sealed, AAD)

    def test_plain_data_is_not_a_sealed_file(self):
        for blob in (DATA, b'', b'CPTF1', b'CPTF1' + b'\x00' * 31, None, 'CPTF1' + 'x' * 40):
            with self.subTest(blob=blob[:8] if blob else blob):
                self.assertFalse(file_crypto.is_sealed(blob))
        with self.assertRaises(file_crypto.NotAuthentic):
            file_crypto.open_sealed(self.ws.pk, DATA, AAD)

    def test_arguments_outside_the_contract(self):
        for arguments in ((self.ws.pk, 'text, not bytes', AAD), (self.ws.pk, DATA, ''), (self.ws.pk, DATA, b''),
                          (self.ws.pk, DATA, None), ('not-a-practice', DATA, AAD)):
            with self.subTest(arguments=arguments[1:]), self.assertRaises(ValueError):
                file_crypto.seal(*arguments)


class KeyHandlingTests(KeyCase):
    def test_one_wrapped_key_per_practice_and_neither_key_is_stored(self):
        file_crypto.seal(self.ws.pk, DATA, AAD)
        file_crypto.seal(self.ws.pk, DATA, AAD)
        self.assertEqual(models.FileKey.objects.count(), 1)
        row = models.FileKey.objects.get(workspace_id=self.ws.pk)
        version, data_key = file_crypto._data_key(self.ws.pk, create=False)
        self.assertEqual((version, row.key_version, len(data_key)), (1, 1, 32))
        stored = bytes(row.wrapped_key)
        self.assertEqual(len(stored), file_crypto.NONCE_BYTES + 32 + file_crypto.TAG_BYTES)
        self.assertNotIn(data_key, stored)
        self.assertNotIn(base64.b64decode(self.kek), stored)
        file_crypto.seal(self.other_ws.pk, DATA, AAD)
        self.assertNotEqual(file_crypto._data_key(self.other_ws.pk, create=False)[1], data_key)

    def test_another_key_encryption_key_opens_nothing(self):
        sealed = file_crypto.seal(self.ws.pk, DATA, AAD)
        with mock.patch.dict(os.environ, {file_crypto.KEK_NAME: kek_text()}):
            with self.assertRaises(file_crypto.KeyUnavailable):
                file_crypto.open_sealed(self.ws.pk, sealed, AAD)
            with self.assertRaises(file_crypto.KeyUnavailable):
                file_crypto.seal(self.ws.pk, DATA, AAD)

    def test_a_first_key_is_made_only_under_the_key_that_opens_the_keys_there_are(self):
        file_crypto.seal(self.ws.pk, DATA, AAD)
        with mock.patch.dict(os.environ, {file_crypto.KEK_NAME: kek_text()}):
            with self.assertRaises(file_crypto.KeyUnavailable):
                file_crypto.seal(self.other_ws.pk, DATA, AAD)
        self.assertFalse(models.FileKey.objects.filter(workspace_id=self.other_ws.pk).exists())
        sealed = file_crypto.seal(self.other_ws.pk, DATA, AAD)  # the right key back: as if nothing had been
        self.assertEqual(file_crypto.open_sealed(self.other_ws.pk, sealed, AAD), DATA)

    def test_a_first_key_is_made_beside_a_damaged_one_and_beside_none_that_opens(self):
        """The site's key is the one that opens any of the keys there are, whichever of their rows is asked first."""
        spaces = [f.workspace(f'Synthetic {number}') for number in range(3)]
        for ws in spaces:
            file_crypto.seal(ws.pk, DATA, AAD)
        rows = [(models.FileKey.objects.filter(pk=row.pk), bytes(row.wrapped_key))
                for row in models.FileKey.objects.order_by('pk')]

        def damage(*which):
            for number, (row, whole) in enumerate(rows):
                row.update(wrapped_key=whole[:-1] + bytes([whole[-1] ^ (number in which)]))
        for which in ((0,), (2,), (0, 1), (1, 2)):
            with self.subTest(damaged=which):
                damage(*which)
                new = f.workspace('Synthetic, with no key yet')
                self.assertEqual(file_crypto.open_sealed(new.pk, file_crypto.seal(new.pk, DATA, AAD), AAD), DATA)
                models.FileKey.objects.filter(workspace_id=new.pk).delete()
                with mock.patch.dict(os.environ, {file_crypto.KEK_NAME: kek_text()}), \
                        self.assertRaises(file_crypto.KeyUnavailable):  # another key opens none of them, damaged or not
                    file_crypto.seal(new.pk, DATA, AAD)
        damage(0, 1, 2)
        with self.assertRaises(file_crypto.KeyUnavailable):  # none tells it from another key: none is made
            file_crypto.seal(self.other_ws.pk, DATA, AAD)
        self.assertEqual(models.FileKey.objects.count(), 3)

    def test_a_practice_whose_own_key_is_fine_beside_a_damaged_and_a_destroyed_one(self):
        """Another practice's key is asked for a first one alone: a damaged row, whichever of them it is, holds up no
        file of a practice that has its own."""
        spaces = [f.workspace(f'Synthetic {number}') for number in range(4)]
        sealed = {ws.pk: file_crypto.seal(ws.pk, DATA, AAD) for ws in spaces}
        rows = list(models.FileKey.objects.order_by('pk'))
        for damaged in (rows[0], rows[-1]):
            row, whole = models.FileKey.objects.filter(pk=damaged.pk), bytes(damaged.wrapped_key)
            row.update(wrapped_key=whole[:-1] + bytes([whole[-1] ^ 1]))
            with self.assertRaises(file_crypto.KeyUnavailable):
                file_crypto.seal(damaged.workspace_id, DATA, AAD)
            for ws in spaces:
                if ws.pk != damaged.workspace_id:
                    self.assertEqual(file_crypto.open_sealed(ws.pk, sealed[ws.pk], AAD), DATA)
                    self.assertEqual(file_crypto.open_sealed(ws.pk, file_crypto.seal(ws.pk, DATA, AAD), AAD), DATA)
            row.update(wrapped_key=whole)
        models.FileKey.objects.filter(pk=rows[0].pk).update(wrapped_key=b'\x00' * 60, destroyed_at=timezone.now())
        file_crypto.seal(self.ws.pk, DATA, AAD)

    def test_a_destroyed_key_seals_and_opens_nothing(self):
        sealed = file_crypto.seal(self.ws.pk, DATA, AAD)
        models.FileKey.objects.filter(workspace_id=self.ws.pk).update(wrapped_key=b'\x00' * 60,
                                                                     destroyed_at=timezone.now())
        for act in (lambda: file_crypto.open_sealed(self.ws.pk, sealed, AAD),
                    lambda: file_crypto.seal(self.ws.pk, DATA, AAD)):
            with self.assertRaisesMessage(file_crypto.KeyUnavailable, 'destroyed'):
                act()
        file_crypto.seal(self.other_ws.pk, DATA, AAD)  # and holds up no other practice's first

    def test_a_data_key_is_bound_to_its_practice(self):
        file_crypto.seal(self.ws.pk, DATA, AAD)
        row = models.FileKey.objects.get(workspace_id=self.ws.pk)
        models.FileKey.objects.create(workspace_id=self.other_ws.pk, key_version=1, wrapped_key=bytes(row.wrapped_key))
        with self.assertRaises(file_crypto.KeyUnavailable):  # a wrapped key copied onto another practice opens nothing
            file_crypto.seal(self.other_ws.pk, DATA, AAD)


class KeySourceTests(TestCase):
    def setUp(self):
        self.enterContext(override_settings(FILES_KEK_FILE=''))
        folder = tempfile.TemporaryDirectory(prefix='lane1_kek_')
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name)
        environment = mock.patch.dict(os.environ)
        environment.start()
        self.addCleanup(environment.stop)
        os.environ.pop(file_crypto.KEK_NAME, None)

    def env_file(self, text):
        path = self.tmp / 'files-kek.env'
        path.write_text(text, encoding='utf-8')
        path.chmod(0o600)
        return str(path)

    def test_the_key_comes_from_the_named_file_or_else_the_environment(self):
        value = kek_text()
        named = self.env_file(f'# the protected environment file\nCPT_STUDIO_SECRET_KEY=synthetic\n'
                              f'{file_crypto.KEK_NAME}={value}\n\n')
        with self.settings(FILES_KEK_FILE=named):
            self.assertEqual(file_crypto.key_encryption_key(), base64.b64decode(value))
        os.environ[file_crypto.KEK_NAME] = value
        self.assertEqual(file_crypto.key_encryption_key(), base64.b64decode(value))

    def test_every_unusable_source_is_refused_and_no_message_holds_the_key(self):
        value = kek_text()
        cases = {
            'nothing configured': ('', None),
            'both sources': (self.env_file(f'{file_crypto.KEK_NAME}={value}\n'), value),
            'no such file': (str(self.tmp / 'missing.env'), None),
            'two key lines': (self.env_file(f'{file_crypto.KEK_NAME}={value}\n{file_crypto.KEK_NAME}={value}\n'), None),
            'no key line': (self.env_file('CPT_STUDIO_SECRET_KEY=synthetic\n'), None),
            'a line that is not NAME=value': (self.env_file(f'{file_crypto.KEK_NAME}={value}\nexport\n'), None),
            'not base64': (self.env_file(f'{file_crypto.KEK_NAME}={value[:-2]}!!\n'), None),
            'sixteen bytes': (self.env_file(f'{file_crypto.KEK_NAME}={base64.b64encode(os.urandom(16)).decode()}\n'),
                              None),
            'an environment value of the wrong length': ('', base64.b64encode(os.urandom(31)).decode()),
        }
        for label, (path, environment) in cases.items():
            with self.subTest(label):
                os.environ.pop(file_crypto.KEK_NAME, None)
                if environment is not None:
                    os.environ[file_crypto.KEK_NAME] = environment
                with self.settings(FILES_KEK_FILE=path), self.assertRaises(file_crypto.KeyUnavailable) as refused:
                    file_crypto.key_encryption_key()
                self.assertNotIn(value, str(refused.exception))
                if environment:
                    self.assertNotIn(environment, str(refused.exception))


class SystemCheckTests(TestCase):
    def test_off_needs_no_key_and_on_needs_a_usable_one(self):
        with mock.patch.dict(os.environ):
            os.environ.pop(file_crypto.KEK_NAME, None)
            with override_settings(FILES_ENCRYPTION='off', FILES_KEK_FILE=''):
                self.assertEqual(file_crypto.check_files_key(), [])
            with override_settings(FILES_ENCRYPTION='on', FILES_KEK_FILE=''):
                found = file_crypto.check_files_key()
                self.assertEqual([error.id for error in found], ['studio.E101'])
                self.assertTrue(found[0].is_serious())
                # registered: the security checks Django runs at `manage.py check` and the worker's start report it
                self.assertIn('studio.E101', [error.id for error in checks.run_checks(tags=[checks.Tags.security])])
                os.environ[file_crypto.KEK_NAME] = kek_text()
                self.assertEqual(file_crypto.check_files_key(), [])

    def test_a_one_shot_told_it_was_given_no_key_runs_and_still_seals_nothing_without_one(self):
        # ops/install.py's files_key_not_given: the check would refuse a migrate, which opens no stored file
        self.assertEqual(load_settings().SILENCED_SYSTEM_CHECKS, [])
        told = load_settings(CPT_STUDIO_FILES_KEY_NOT_GIVEN='1').SILENCED_SYSTEM_CHECKS
        self.assertEqual(told, ['studio.E101'])
        ws = f.workspace()
        with mock.patch.dict(os.environ), override_settings(FILES_ENCRYPTION='on', FILES_KEK_FILE=''):
            os.environ.pop(file_crypto.KEK_NAME, None)
            with self.assertRaisesRegex(SystemCheckError, 'studio.E101'):
                call_command('check', stdout=io.StringIO(), stderr=io.StringIO())
            with override_settings(SILENCED_SYSTEM_CHECKS=told):
                call_command('check', stdout=io.StringIO(), stderr=io.StringIO())
                with self.assertRaises(file_crypto.KeyUnavailable):
                    file_crypto.seal(ws.pk, DATA, AAD)
