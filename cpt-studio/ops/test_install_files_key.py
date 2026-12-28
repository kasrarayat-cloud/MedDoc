"""The key of the stored files in the installer (F1; install.FILES_KEY): made once by --phase files-key and never shown;
given read-only to the web, the worker and the acts that open stored files, never to the converter; asked for before a
pair is started once something is sealed; the refusal of a way back to a release that reads no sealed file; and the act
that seals what is stored. Offline: no Docker, sudo, nginx or network; every helper and one-shot is a fake, under
test_install's host guard, except the questions asked in the image, which run on the test database. A key here is one the
test makes itself, in its own temporary folder.

Run from cpt-studio/:  python3 -B -m unittest ops.test_install_files_key -v
"""
import base64
import contextlib
import hashlib
import io
import json
import os
import re
import stat
import subprocess
import sys
import tarfile
import tempfile
import unittest
import uuid
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install  # noqa: E402
import test_install  # noqa: E402
import test_install_bluegreen as bluegreen  # noqa: E402  (the switches on their fake host, BlueGreenWorld)
from test_install import FakeOwnership, TemporaryDirectoryTest, guard_host, run_body  # noqa: E402
from test_install_harness import AppWorld, app_args  # noqa: E402
from test_install_harness2 import DatabaseTest, run_in_image  # noqa: E402
from test_install_harness2 import tearDownModule as close_database  # noqa: E402  (and the host guard)
from test_install_r1 import ManageWorld, refused  # noqa: E402
import test_install_r1_repair as r1_repair  # noqa: E402  (the pair rollback-app removes)
from test_install_r2 import run_rollback_app  # noqa: E402
import test_install_r2web as r2web  # noqa: E402  (the image phase's synthetic archive)
from test_install_r3 import halfway_world, keep_world  # noqa: E402  (what an app that stopped half way leaves)

REVISION, OTHER = 'a' * 40, 'b' * 40
IMAGE = 'sha256:' + 'c' * 64
WORKSPACE = '0f8fad5b-d9cb-469f-a165-70867728950e'
KEY = install.FILES_KEY
KEY_MOUNT = f'type=bind,src={KEY["target"]},dst={KEY["mounted"]},readonly'
KEY_ENV = f'{KEY["file_env"]}={KEY["mounted"]}'
KEY_BIND = {'Type': 'bind', 'Source': KEY['target'], 'Destination': KEY['mounted'], 'RW': False}
GIVEN = ['--mount', KEY_MOUNT, '-e', KEY_ENV]
NOT_GIVEN = f'{install.FILES_KEY_NOT_GIVEN}=1'
CODER_BIND = {'Type': 'bind', 'Source': install.CODER['target'], 'Destination': install.CODER['mounted'], 'RW': False}
FILES_VOLUME = f'type=volume,src={install.FILES_VOLUME},dst={install.STATE_DIR}'
AS_MADE = {'regular': True, 'uid': install.APP_UID, 'gid': install.APP_UID, 'mode': '0o400'}
INSTALLED = {'exists': True, 'kind': 'file', 'uid': install.APP_UID, 'gid': install.APP_UID, 'mode': '0o400'}
PARAMS = {'file': 'files-kek.env', 'name': 'CPT_STUDIO_FILES_KEK', 'prefix': 'cpt-studio-files-kek:',
          'uid': install.APP_UID}
NONE_SEALED = {'originals': False, 'reports': False, 'keys': 0, 'unopened': 0, 'usable': True}
ONE_KEY = {**NONE_SEALED, 'keys': 1}
DAMAGED = {**NONE_SEALED, 'keys': 3, 'unopened': 1}  # the right key, and one row it does not open
DAMAGED_SAID = (
    'the file keys of 1 practice(s) are damaged in the database (studio_filekey): their stored files open in no '
    'release until those rows are put back from a database backup; the key of the stored files itself is right: it '
    'opens every other practice\'s')
LOST = {**NONE_SEALED, 'originals': True}  # the right key, and a database from before the files were sealed
LOST_SAID = (
    'stored files are sealed, and the database holds no practice\'s file key (studio_filekey): it is from before they '
    'were sealed. They open in no release until the rows of studio_filekey and dictation_recordingkey are put back '
    'from the newest database there is; until then this release stores nothing new for their practices, and one that '
    'seals nothing stores it plain (ops/INSTALL.md, The key of the stored files)')
NO_KEY_IN_IT = (
    'holds no key the application could read (it must be the one line CPT_STUDIO_FILES_KEK=... and no other: a safe '
    'copy that holds more is mended to that line, never replaced)')


def setUpModule():
    guard_host()


@contextlib.contextmanager
def contexts():
    """The Context of each phase that is run inside: what it tells the owner stands in its ``told``."""
    made, real = [], install.Context

    def context(*args):
        made.append(real(*args))
        return made[-1]
    with mock.patch.object(install, 'Context', context):
        yield made


def tearDownModule():
    close_database()


def flags(argv, flag):
    return [argv[i + 1] for i, part in enumerate(argv) if part == flag]


def fingerprint(key: bytes) -> str:
    return hashlib.sha256(b'cpt-studio-files-kek:' + key).hexdigest()[:16]


def key_line(key: bytes) -> bytes:
    return b'CPT_STUDIO_FILES_KEK=' + base64.b64encode(key) + b'\n'


def key_in(path) -> bytes:
    """The 32 bytes of the one line a key file holds."""
    [line] = path.read_bytes().splitlines()
    name, _, value = line.partition(b'=')
    key = base64.b64decode(value, validate=True)
    assert (name, len(key)) == (b'CPT_STUDIO_FILES_KEK', 32)
    return key


class Died(BaseException):
    """The helper ended where it stood."""


def dying(name, *, done):
    """The helper's os, ended at its first call of ``name``: before it, or once it has done its work."""
    fake = FakeOwnership()
    real = getattr(fake, name)

    def call(*args, **kwargs):
        if done:
            real(*args, **kwargs)
        raise Died
    setattr(fake, name, call)
    return fake


class KeyMadeOnceTests(TemporaryDirectoryTest):
    """H_FILES_KEY itself, on a folder that stands for /etc/cpt-studio."""

    def setUp(self):
        super().setUp()
        self.etc, self.fake = self.tmp / 'etc-cpt-studio', FakeOwnership()
        self.etc.mkdir(mode=0o700)
        self.key, self.staged = self.etc / 'files-kek.env', self.etc / '.files-kek.env.new'

    def make(self, fake=None):
        return run_body(install.H_FILES_KEY, PARAMS, {"'/target'": repr(str(self.etc))}, fake or self.fake)

    def test_it_makes_one_key_of_which_only_the_fingerprint_leaves_it(self):
        made = self.make()
        key = key_in(self.key)
        self.assertEqual(made, {'state': 'created', 'file': AS_MADE, 'fingerprint': fingerprint(key)})
        self.assertEqual(self.key.read_bytes(), key_line(key))
        self.assertEqual(stat.S_IMODE(self.key.stat().st_mode), 0o400)
        self.assertEqual(list(self.etc.iterdir()), [self.key])
        self.assertNotIn(base64.b64encode(key).decode(), json.dumps(made))
        self.assertNotIn(key.hex(), json.dumps(made))
        self.assertEqual((KEY['name'], KEY['prefix'], Path(KEY['target']).name),
                         (PARAMS['name'], PARAMS['prefix'], PARAMS['file']))

    def test_a_second_run_changes_nothing_and_names_the_same_key(self):
        made = self.make()
        before = (self.key.read_bytes(), self.key.stat().st_ino, self.key.stat().st_mtime_ns)
        self.assertEqual(self.make(), {**made, 'state': 'present', 'leftover': False, 'second_name': False})
        self.assertEqual((self.key.read_bytes(), self.key.stat().st_ino, self.key.stat().st_mtime_ns), before)

    def test_wherever_a_run_dies_the_name_holds_a_whole_key_or_none_and_no_key_is_replaced(self):
        def half(fd, view):
            os.write(fd, view[:20])
            raise Died
        half_written = FakeOwnership()
        half_written.write = half
        linked = ('link', 'unlink')
        points = [(name, dying(name, done=done), done) for name in ('open', 'fchown', 'fchmod', 'write', 'fsync', *linked)
                  for done in (False, True)] + [('half the line', half_written, False)]
        for name, fake, done in points:
            with self.subTest(at=name, done=done):
                for path in (self.key, self.staged):
                    path.unlink(missing_ok=True)
                with self.assertRaises(Died):
                    self.make(fake)
                stands = name == 'unlink' or (name == 'link' and done)
                self.assertEqual(self.key.exists(), stands)
                before = {path.name: path.read_bytes() for path in self.etc.iterdir()}
                left = self.staged.exists()
                self.assertEqual(left, not (name == 'open' and not done or name == 'unlink' and done))
                of_the_key = (self.key.stat().st_ino, self.key.stat().st_mtime_ns) if stands else None
                after = self.make()
                if stands:  # what is left then is a second name of the key itself: it goes, no byte of the key touched
                    self.assertEqual((after['state'], after['fingerprint'], after['leftover'], after['second_name']),
                                     ('present', fingerprint(key_in(self.key)), False, left))
                    self.assertEqual((self.key.stat().st_ino, self.key.stat().st_mtime_ns), of_the_key)
                    before.pop(self.staged.name, None)
                else:  # nothing was ever sealed with a key that never took its name
                    self.assertEqual(after['state'], 'staged' if left else 'created')
                if stands or left:
                    self.assertEqual({path.name: path.read_bytes() for path in self.etc.iterdir()}, before)

    def test_a_staged_file_that_is_not_the_key_itself_stays(self):
        self.make()
        line = self.key.read_bytes()
        for what, stage in {'another key': lambda: self.staged.write_bytes(key_line(os.urandom(32))),
                            'a copy of the key': lambda: self.staged.write_bytes(line),
                            'a link to the key': lambda: self.staged.symlink_to(self.key)}.items():
            with self.subTest(what):
                stage()
                left = os.lstat(self.staged).st_ino
                found = self.make()
                self.assertEqual((found['leftover'], found['second_name']), (True, False))
                self.assertEqual((os.lstat(self.staged).st_ino, self.key.read_bytes()), (left, line))
                self.staged.unlink()

    def test_a_key_that_does_not_read_back_as_it_was_written_never_takes_the_name(self):
        fake = FakeOwnership()
        fake.fsync = lambda fd: os.ftruncate(fd, 30)  # the disk lost its end
        self.assertIn('did not read back', self.make(fake)['error'])
        self.assertFalse(self.key.exists())

    def test_a_key_that_took_the_name_meanwhile_is_never_replaced(self):
        other, fake = os.urandom(32), FakeOwnership()
        fake.fsync = lambda fd: self.key.write_bytes(key_line(other))  # put there as this one was being written
        with self.assertRaises(FileExistsError):
            self.make(fake)
        self.assertEqual(self.key.read_bytes(), key_line(other))
        after = self.make()
        self.assertEqual((after['state'], after['fingerprint'], after['leftover']), ('present', fingerprint(other), True))
        self.assertTrue(self.staged.exists())  # the one that was being written: no name of the key's

    def test_whatever_stands_under_the_name_is_left_as_it_is_and_a_link_is_never_followed(self):
        key, elsewhere = os.urandom(32), self.tmp / 'elsewhere.env'
        elsewhere.write_bytes(key_line(key))
        for what, stand in {'an empty file': lambda: self.key.write_bytes(b''),
                            'no key': lambda: self.key.write_bytes(b'SOMETHING=else\n'),
                            'a short key': lambda: self.key.write_bytes(key_line(key[:31])),
                            'a link': lambda: self.key.symlink_to(elsewhere),
                            'a dangling link': lambda: self.key.symlink_to(self.tmp / 'nowhere'),
                            'a folder': self.key.mkdir}.items():
            with self.subTest(what):
                stand()
                before = (os.lstat(self.key).st_ino, os.lstat(self.key).st_mtime_ns)
                found = self.make()
                self.assertEqual((found['state'], found['fingerprint']), ('present', None))
                self.assertEqual((os.lstat(self.key).st_ino, os.lstat(self.key).st_mtime_ns), before)
                self.assertEqual(found['file']['regular'], not ('link' in what or 'folder' in what))
                self.key.rmdir() if what == 'a folder' else self.key.unlink()


class KeyWorld:
    """The host of --phase files-key: /etc/cpt-studio a temporary folder, on which the key's helper runs for real; the
    application's own reading answered from the file it is given, unless ``reads`` says otherwise; ``sealed`` what the
    question about the stored files answers, an InstallError raised, and whether it was given the key in self.given."""

    def __init__(self, tmp, *, sealed=NONE_SEALED, reads=None):
        self.etc, self.sealed, self.reads = tmp / 'etc-cpt-studio', sealed, reads
        self.etc.mkdir(mode=0o700, exist_ok=True)
        self.key, self.fake = self.etc / 'files-kek.env', FakeOwnership()
        self.asked, self.helpers, self.given = [], [], []

    def sealed_files(self, image_id, env_bytes, *, files_key=False):
        self.given.append(files_key)
        if isinstance(self.sealed, Exception):
            raise self.sealed
        return dict(self.sealed)

    def run_helper(self, body, params, *, mounts, sensitive=False, **kwargs):
        self.helpers.append((body, params, mounts, sensitive))
        if body is install.H_ETC_DIR:
            return {}
        assert body is install.H_FILES_KEY and mounts == [f'type=bind,src={install.ETC_DIR},dst=/target'], mounts
        return run_body(body, params, {"'/target'": repr(str(self.etc))}, self.fake)

    def app_script(self, image_id, env_bytes, body, params, **kwargs):
        assert body is install.FILES_KEY_READ, body[:60]
        self.asked.append((image_id, params, kwargs))
        return {'fingerprint': self.reads or fingerprint(key_in(self.key))}

    def run(self):
        ctx = install.Context(SimpleNamespace(phase='files-key', revision=REVISION, receipts=str(self.etc.parent)),
                              self.etc.parent)
        with mock.patch.multiple(
                install, installed_image=mock.Mock(return_value=IMAGE), require_db=mock.Mock(),
                read_protected_env=mock.Mock(return_value=b'CPT_STUDIO_SECRET_KEY=synthetic\n'),
                helper_stat=lambda paths: run_body(
                    install.H_STAT, {'paths': paths}, {"'/host' + p": repr(str(self.key))}, self.fake)['paths'],
                sealed_files=self.sealed_files, run_helper=self.run_helper, app_script=self.app_script):
            return install.phase_files_key(ctx)

    def made(self):
        return [params for body, params, _, _ in self.helpers if body is install.H_FILES_KEY]


class FilesKeyPhaseTests(TemporaryDirectoryTest):
    """The REAL phase_files_key."""

    def refusal(self, world) -> str:
        """What the phase is refused with, which never holds what the key's file holds."""
        with self.assertRaises(install.InstallError) as caught:
            world.run()
        said = str(caught.exception) + json.dumps(caught.exception.details or {})
        for line in world.key.read_text().splitlines() if world.key.is_file() else ():
            self.assertNotIn(line.partition('=')[2] or line, said)
        return str(caught.exception)

    def test_the_key_is_made_and_the_application_reads_the_same_one_and_neither_shows_it(self):
        world = KeyWorld(self.tmp)
        receipt = world.run()
        key = key_in(world.key)
        self.assertEqual(receipt['files_key'], {'state': 'created', 'file': AS_MADE, 'fingerprint': fingerprint(key)})
        self.assertIn(fingerprint(key), receipt['summary'])
        self.assertIn("the owner's safe copy", receipt['summary'])
        self.assertNotIn(base64.b64encode(key).decode(), json.dumps(receipt))
        [(image, params, kwargs)] = world.asked
        self.assertEqual((image, params, kwargs['files_key']), (IMAGE, {'prefix': KEY['prefix']}, True))
        # the helper keeps none of its output when it fails, and the folder is judged before it runs
        self.assertEqual([(body is install.H_ETC_DIR, sensitive) for body, _, _, sensitive in world.helpers],
                         [(True, False), (False, True)])

    def test_a_key_that_is_there_is_never_replaced_and_is_named_by_its_fingerprint(self):
        """How the owner's safe copy, put back by hand, is checked."""
        world = KeyWorld(self.tmp)
        world.run()
        line = world.key.read_bytes()
        said = self.refusal(world)
        self.assertIn(f'holds the key with the fingerprint {fingerprint(key_in(world.key))}', said)
        self.assertIn('made once and never replaced', said)
        self.assertNotIn('0400 file', said)
        self.assertEqual(world.key.read_bytes(), line)
        world.fake.owners.clear()  # put back as the person who runs it, not as the application's user
        self.assertIn('It is not a 10150:10150 0400 file, and no pair is given it until chown 10150:10150 and chmod 0400 '
                      'make it one', self.refusal(world))
        world.key.unlink()
        world.key.write_bytes(b'nothing\n')
        put_back = "Put the owner's safe copy back (ops/INSTALL.md, The key of the stored files)."
        for world.sealed, way_on in (
                (NONE_SEALED, 'No practice has a file key yet: move it aside (mv), then run this phase again.'),
                ({**NONE_SEALED, 'keys': 2, 'unopened': 2}, put_back), (LOST, put_back),
                ({**NONE_SEALED, 'reports': True}, put_back)):
            said = self.refusal(world)
            self.assertIn(f'{NO_KEY_IN_IT}: a key is made once', said)
            self.assertTrue(said.endswith(f' {way_on}'), said)
        self.assertEqual(len(world.asked), 1)

    def test_what_the_database_holds_is_told_beside_the_fingerprint(self):
        """Where a restored site's safe copy is checked, before a pair is started; and the fingerprint is named whatever
        else cannot be read."""
        world = KeyWorld(self.tmp)
        world.run()
        named = f'holds the key with the fingerprint {fingerprint(key_in(world.key))}'
        fails = 'Reading which stored files are sealed failed (exit 1)'
        for world.sealed, told in ((LOST, LOST_SAID), ({**NONE_SEALED, 'reports': True}, LOST_SAID),
                                   (DAMAGED, DAMAGED_SAID), (install.InstallError(f'{fails}.'), fails), (ONE_KEY, ''),
                                   (NONE_SEALED, '')):
            with self.subTest(told=told[:40]):
                said = self.refusal(world)
                self.assertIn(named, said)
                self.assertTrue(said.endswith(f'The file was left as it is.{told and " "}{told[:1].upper()}{told[1:]}'
                                              f'{told and "."}'), said)
        self.assertEqual(world.given, [False] + [True] * 6)  # asked with the key that is there

    def test_what_is_no_file_is_moved_aside_and_no_owner_or_mode_is_told(self):
        """docker makes a folder of a missing file that is mounted by hand; and through a link chown and chmod would
        change the file it leads to."""
        world = KeyWorld(self.tmp)
        aside, elsewhere = self.tmp / 'aside', self.tmp / 'elsewhere.env'
        world.key.mkdir()
        self.assertEqual(self.refusal(world),
                         f'{KEY["target"]} is a directory, not the key\'s file itself: move it aside (mv) and put the '
                         'key\'s file in its place (ops/INSTALL.md, The key of the stored files). Nothing was made.')
        self.assertEqual((world.made(), list(world.key.iterdir())), ([], []))
        world.key.rename(aside)  # as told: no key was ever made here, so this phase makes it
        made = world.run()['files_key']['fingerprint']
        world.key.rename(elsewhere)  # and a link in its place, to a whole key or to nothing
        for leads_to in (elsewhere, self.tmp / 'nowhere'):
            with self.subTest(leads_to=leads_to.name):
                world.key.symlink_to(leads_to)
                said = self.refusal(world)
                self.assertIn(f'{KEY["target"]} is a symbolic link, not the key\'s file itself: move it aside', said)
                for wrong in ('chown', 'chmod', 'holds', made):
                    self.assertNotIn(wrong, said)
                self.assertEqual((world.key.readlink(), len(world.made())), (leads_to, 1))
                world.key.unlink()
        elsewhere.rename(world.key)  # as told: the key's file itself, which is then named as one that is there
        world.fake.chown(world.key, install.APP_UID, install.APP_UID)
        said = self.refusal(world)
        self.assertIn(f'holds the key with the fingerprint {made}', said)
        self.assertNotIn('0400 file', said)

    def test_what_an_interrupted_run_left_is_named_and_removed_by_hand_alone(self):
        world = KeyWorld(self.tmp)
        staged = world.etc / '.files-kek.env.new'
        staged.write_bytes(b'CPT_STUDIO_FILES_KEK=half')
        self.assertIn(f'left {install.ETC_DIR}/.files-kek.env.new, which nothing was ever sealed with: remove it by hand '
                      '(shred -u), then run this phase again', self.refusal(world))
        self.assertEqual((staged.read_bytes(), world.key.exists()), (b'CPT_STUDIO_FILES_KEK=half', False))
        staged.unlink()
        world.run()
        staged.write_bytes(b'left once the key had its name')
        self.assertIn(f'{install.ETC_DIR}/.files-kek.env.new, which an interrupted run left, can be removed by hand: with '
                      'rm, never with shred', self.refusal(world))
        self.assertTrue(staged.exists())

    def test_nobody_is_sent_to_wipe_a_name_of_the_key_itself(self):
        """What a run leaves that ended between its link and its unlink: whoever shredded it would shred the key."""
        world, staged = KeyWorld(self.tmp), self.tmp / 'etc-cpt-studio' / '.files-kek.env.new'
        world.fake = dying('unlink', done=False)
        with self.assertRaises(Died):
            world.run()
        key, owners = key_in(world.key), world.fake.owners
        self.assertTrue(os.path.samefile(staged, world.key))
        world.fake = FakeOwnership()
        world.fake.owners = owners
        said = self.refusal(world)
        self.assertIn(f'holds the key with the fingerprint {fingerprint(key)}', said)
        self.assertIn(f'The file was left as it is. {install.ETC_DIR}/.files-kek.env.new, a second name an interrupted run '
                      'had left it, was taken away', said)
        self.assertNotIn('by hand', said)
        self.assertEqual((key_in(world.key), list(world.etc.iterdir())), (key, [world.key]))
        self.assertNotIn('second name', self.refusal(world))  # and that is told once

    def test_no_new_key_is_made_while_files_are_sealed_with_one_that_is_gone(self):
        for sealed, whose in (({**NONE_SEALED, 'keys': 2, 'unopened': 2}, 'The stored files of 2 practice(s)'),
                              (LOST, 'Stored files'), ({**NONE_SEALED, 'reports': True}, 'Stored files')):
            with self.subTest(sealed):
                world = KeyWorld(self.tmp, sealed=sealed)
                said = self.refusal(world)
                self.assertTrue(said.startswith(
                    f'{whose} are sealed with a key that is not on this host, and a new one would open none of them: '
                    'put the owner\'s safe copy back (ops/INSTALL.md, The key of the stored files)'), said)
                self.assertEqual((world.made(), world.key.exists()), ([], False))

    def test_a_key_the_application_reads_otherwise_fails_the_phase(self):
        self.assertIn('the application read another key from it',
                      self.refusal(KeyWorld(self.tmp, reads='0' * 16)))

    def test_the_phase_comes_before_app_and_takes_no_option(self):
        phases = list(install.PHASES)
        self.assertLess(phases.index('db'), phases.index('files-key'))
        self.assertLess(phases.index('files-key'), phases.index('app'))
        self.assertIs(install.PHASES['files-key'], install.phase_files_key)
        self.assertIn('--by is not used by --phase files-key', refused('--phase', 'files-key', '--by', 'Ada Lovelace'))


def container(role, *mounts, revision=REVISION):
    return {'Image': IMAGE, 'Config': {'Labels': {install.LABEL: '1', install.ROLE_LABEL: role,
                                                  install.REVISION_LABEL: revision},
                                       'User': f'{install.APP_UID}:{install.APP_UID}'},
            'HostConfig': {'ReadonlyRootfs': True, 'CapDrop': ['ALL'], 'SecurityOpt': ['no-new-privileges'],
                           'Memory': 1, 'MemorySwap': 2, 'Ulimits': [{'Name': 'core', 'Soft': 0, 'Hard': 0}],
                           'PortBindings': ({'8000/tcp': [{'HostIp': '127.0.0.1', 'HostPort': '9150'}]}
                                            if role == 'web' else {})},
            'Mounts': list(mounts)}


class GivenTests(unittest.TestCase):
    """Which container holds the key, and that nothing else of one moves."""

    def assertNoTrace(self, argv):
        self.assertNotIn('files-kek', ' '.join(argv))
        self.assertNotIn('FILES_KE', ' '.join(argv))

    def test_the_web_and_the_worker_are_each_given_it_read_only_and_only_when_it_is_there(self):
        for role in ('web', 'worker'):
            for modes in ({}, {'coding': 'live', 'billing': 'enforce'}):
                with self.subTest(role=role, modes=modes):
                    args = (role, IMAGE, REVISION, 'disabled', '')
                    plain = install.service_args(*args, **modes)
                    self.assertNoTrace(plain)
                    self.assertEqual(install.service_args(*args, **modes, files_key=False), plain)
                    given = install.service_args(*args, **modes, files_key=True)
                    at = given.index(KEY_MOUNT) - 1
                    self.assertEqual((given[at:at + 4], given[:at] + given[at + 4:]), (GIVEN, plain))

    def test_the_converter_is_never_given_it(self):
        self.assertNoTrace(install.converter_args(IMAGE, REVISION))
        self.assertIn('it holds a bind-mounted path', install.converter_problems(container('converter', KEY_BIND)))

    def test_a_pair_may_hold_it_read_only_at_its_own_place_and_nothing_wider(self):
        web = 'the web holds a bind-mounted file (only the worker holds credentials)'
        worker = 'a bind mount other than a read-only credentials file'
        for role, problem in (('web', web), ('worker', worker)):
            def problems(*mounts):
                return install.service_problems(container(role, *mounts), role, IMAGE,
                                                port=9150 if role == 'web' else None)
            with self.subTest(role=role):
                self.assertEqual(problems(KEY_BIND), [])
                for wrong in ({'RW': True}, {'Destination': '/run/elsewhere'}, {'Source': '/etc/cpt-studio'}):
                    self.assertEqual(problems({**KEY_BIND, **wrong}), [problem], wrong)
                self.assertEqual(problems(CODER_BIND, KEY_BIND), [problem] if role == 'web' else [])

    def one_shot(self, *command, **kwargs):
        calls = []

        def run(argv, **more):
            calls.append(argv)
            return SimpleNamespace(returncode=0, stdout=b'', stderr=b'')
        with mock.patch.object(install, 'run', run), mock.patch.object(install, 'inspect', return_value=None):
            install.oneshot(IMAGE, list(command or ('migrate',)), b'', **kwargs)
        return calls[0]

    def test_a_one_shot_is_as_it_was_while_files_are_not_sealed(self):
        with mock.patch.object(install, 'seals_files', return_value=False):
            argv = self.one_shot()
            self.assertNoTrace(argv)
            self.assertEqual(flags(argv, '-e'), install.runtime_env('disabled', '')[1::2])
            self.assertEqual(flags(self.one_shot(environment=['-e', 'A=1']), '-e'), ['A=1'])

    def test_a_one_shot_that_opens_stored_files_is_given_it(self):
        for sealing in (False, True):
            with self.subTest(sealing=sealing), mock.patch.object(install, 'seals_files', return_value=sealing):
                argv = self.one_shot(files_key=True, mounts=[FILES_VOLUME], environment=['-e', 'A=1'])
                self.assertEqual(flags(argv, '--mount'), [KEY_MOUNT, FILES_VOLUME])
                self.assertEqual(flags(argv, '-e'), ['A=1', KEY_ENV])

    def test_a_one_shot_without_it_is_told_so_once_files_are_sealed(self):
        """studio.E101 would refuse a migrate otherwise (cptstudio/settings.py, SILENCED_SYSTEM_CHECKS)."""
        with mock.patch.object(install, 'seals_files', return_value=True):
            self.assertEqual(flags(self.one_shot(), '-e'), [*install.runtime_env('disabled', '')[1::2], NOT_GIVEN])
            self.assertEqual(flags(self.one_shot(environment=['-e', 'A=1']), '-e'), ['A=1', NOT_GIVEN])
        settings = install.SETTINGS_SOURCE.read_text(encoding='utf-8')
        self.assertIn(f"if _flag('{install.FILES_KEY_NOT_GIVEN.removeprefix('CPT_STUDIO_')}')", settings)
        self.assertIn(f"_env('{KEY['file_env'].removeprefix('CPT_STUDIO_')}'", settings)

    def test_a_question_that_held_it_keeps_nothing_of_what_it_said_when_it_fails(self):
        said = b'ValueError: CPT_STUDIO_FILES_KEK=' + base64.b64encode(os.urandom(32))
        for files_key, kept in ((True, b''), (False, said)):
            with self.subTest(files_key=files_key), mock.patch.object(
                    install, 'oneshot', return_value=SimpleNamespace(returncode=1, stdout=b'', stderr=said)) as oneshot, \
                    self.assertRaises(install.InstallError) as caught:
                install.app_script(IMAGE, b'', 'pass', {}, what='A synthetic question', files_key=files_key)
            self.assertEqual((caught.exception.output, oneshot.call_args.kwargs.get('files_key')),
                             (kept, files_key or None))
            self.assertEqual(str(caught.exception), 'A synthetic question failed (exit 1)' + (
                '; what it said is not kept, since it held the key of the stored files.' if files_key else '.'))

    def test_the_file_is_the_hosts_key_only_as_the_phase_makes_it(self):
        real = test_install.REAL_FILES_KEY_INSTALLED
        for found, answer in (({'exists': False}, False), (INSTALLED, True)):
            with mock.patch.object(install, 'helper_stat', return_value={KEY['target']: found}) as asked:
                self.assertIs(real(), answer)
            asked.assert_called_once_with([KEY['target']])
        owner_or_mode = 'is there, but not as a 10150:10150 0400 file: chown 10150:10150 and chmod 0400 make it one'
        aside = ', not the key\'s file itself: move it aside (mv) and put the key\'s file in its place'
        for wrong, said in (({'mode': '0o440'}, owner_or_mode), ({'uid': 0}, owner_or_mode),
                            ({'gid': 0}, owner_or_mode), ({'kind': 'link'}, 'is a symbolic link' + aside),
                            ({'kind': 'dir'}, 'is a directory' + aside),
                            ({'kind': 'other'}, 'is a device, a pipe or a socket' + aside)):
            with self.subTest(wrong), self.assertRaises(install.InstallError) as caught, \
                    mock.patch.object(install, 'helper_stat', return_value={KEY['target']: {**INSTALLED, **wrong}}):
                real()
            self.assertEqual(str(caught.exception), f'{KEY["target"]} {said} (ops/INSTALL.md, The key of the stored '
                                                    'files); nothing was started.')
            with self.subTest(wrong, judged=False), \
                    mock.patch.object(install, 'helper_stat', return_value={KEY['target']: {**INSTALLED, **wrong}}):
                self.assertIs(real(judged=False), False)  # no key, for a pair that may be given none


class ImageCheckTests(TemporaryDirectoryTest):
    def test_the_images_own_system_check_is_told_there_is_no_key_only_once_files_are_sealed(self):
        image = {'Id': IMAGE, 'Config': {'User': f'{install.APP_UID}:{install.APP_UID}',
                                         'Env': [f'CPT_STUDIO_RELEASE_SHA={REVISION}'],
                                         'Labels': {install.LABEL: '1', install.ROLE_LABEL: 'app-image',
                                                    install.REVISION_LABEL: REVISION}}}
        archive = SimpleNamespace(returncode=0, stdout=r2web.ImageCheckTests.archive(self))
        for sealing in (False, True):
            checks = []

            def docker(*args, **kwargs):
                if 'check' not in args:
                    return SimpleNamespace(returncode=0, stdout=b'', stderr=b'')
                checks.append(list(args))
                return SimpleNamespace(returncode=1, stdout=b'', stderr=b'synthetic')  # the phase stops here
            with self.subTest(sealing=sealing), mock.patch.object(install, 'run', return_value=archive), \
                    mock.patch.object(install, 'docker', docker), \
                    mock.patch.object(install, 'inspect', return_value=image), \
                    mock.patch.object(install, 'seals_files', return_value=sealing), \
                    self.assertRaises(install.InstallError):
                install.phase_image(install.Context(SimpleNamespace(phase='image', revision=REVISION), self.tmp))
            [check] = checks
            self.assertEqual(flags(check, '-e'), ['CPT_STUDIO_SECRET_KEY=image-smoke-check-only',
                                                  *([NOT_GIVEN] if sealing else [])])
            self.assertEqual(check[check.index(IMAGE):], [IMAGE, 'manage', 'check', '--deploy', '--fail-level', 'ERROR'])


class SealsFilesTests(unittest.TestCase):
    def test_whether_this_revision_seals_is_read_from_its_settings(self):
        text = install.SETTINGS_SOURCE.read_text(encoding='utf-8')
        self.assertIs(test_install.REAL_SEALS_FILES(), "\nFILES_ENCRYPTION = 'on'\n" in text)
        for source, answer in (("FILES_ENCRYPTION = 'off'\n", False), ("A = 1\nFILES_ENCRYPTION = 'on'\n", True)):
            self.assertIs(test_install.REAL_SEALS_FILES(source), answer)
        for source in ('', 'FILES_ENCRYPTION = True\n', "FILES_ENCRYPTION = _env('X', 'on')\n", "FILES_ENCRYPTION = 'ON'\n",
                       "FILES_ENCRYPTION = 'off'\nFILES_ENCRYPTION = 'on'\n", "if 1:\n    FILES_ENCRYPTION = 'on'\n"):
            with self.subTest(source), self.assertRaisesRegex(install.InstallError, 'is not known. Nothing was started'):
                test_install.REAL_SEALS_FILES(source)


class RefusalTests(unittest.TestCase):
    """What stands sealed decides which release may serve next, and that no pair starts without the key."""

    def way_back(self, target, answer, *, held=0):
        with mock.patch.object(install, 'app_script', return_value=answer) as script, \
                mock.patch.object(install, 'sealed_files', test_install.REAL_SEALED_FILES), \
                mock.patch.object(test_install, 'LEGAL_HOLDS_ANSWER', held), \
                mock.patch.object(test_install, 'PRE_LEGAL_HOLD_REVISIONS', {OTHER} if held else set()), \
                mock.patch.object(test_install, 'PRE_SEALED_FILES_REVISIONS', {OTHER}):
            refusal, counts = install.disposal_refusal(IMAGE, b'ENV', target)
        return refusal, counts, script.call_args_list

    def test_no_way_back_to_a_release_that_reads_no_sealed_file_while_one_stands(self):
        for originals, reports, named in ((True, False, 'stored originals are'), (False, True, 'stored reports are'),
                                          (True, True, 'stored originals and reports are')):
            answer = {**ONE_KEY, 'originals': originals, 'reports': reports, 'unopened': 1, 'usable': False}
            with self.subTest(named):
                refusal, counts, [asked] = self.way_back(OTHER, answer)
                self.assertIn(f'{named} sealed, and revision {OTHER[:12]} cannot read them', refusal)
                self.assertIn('Fix forward', refusal)
                self.assertIsNone(counts)
                self.assertEqual(asked.args, (IMAGE, b'ENV', install.SEALED_FILES, {}))
                self.assertEqual(asked.kwargs['mounts'], [f'{FILES_VOLUME},readonly'])
                self.assertNotIn('files_key', asked.kwargs)
                refusal, counts, _ = self.way_back(None, answer)  # with nothing closed or destroyed
                self.assertIn('the revision that runs next is not known and may not read them', refusal)
                self.assertEqual(counts, {'closed': 0, 'destroyed': 0})
        self.assertEqual(self.way_back(OTHER, {**NONE_SEALED, 'keys': 3, 'unopened': 3})[0], '')  # keys, and neither sealed
        self.assertEqual(self.way_back(REVISION, {**ONE_KEY, 'originals': True, 'reports': True}), ('', None, []))
        self.assertIn('under a legal hold', self.way_back(OTHER, NONE_SEALED, held=1)[0])  # either refuses

    def test_an_answer_that_cannot_be_judged_is_never_read_as_none(self):
        for wrong in ({}, None, [], {'originals': False, 'reports': False}, {**NONE_SEALED, 'originals': None},
                      {**NONE_SEALED, 'reports': 0}, {**ONE_KEY, 'unopened': True}, {**NONE_SEALED, 'unopened': -1},
                      {**NONE_SEALED, 'unopened': '0'}, {**NONE_SEALED, 'keys': None}, {**ONE_KEY, 'unopened': 2},
                      {**NONE_SEALED, 'usable': None}, {**NONE_SEALED, 'usable': 1},
                      {name: found for name, found in NONE_SEALED.items() if name != 'usable'}):
            with self.subTest(wrong), self.assertRaisesRegex(install.InstallError, 'could be judged by'):
                self.way_back(OTHER, wrong)

    def test_which_release_reads_them_is_read_from_its_tree(self):
        def git(commit, file):
            def run(argv, **kwargs):
                self.assertEqual(argv[:5], ['git', '-C', str(install.ROOT), 'cat-file', '-e'])
                return SimpleNamespace(returncode=commit if argv[5].endswith('^{commit}') else file)
            return run
        real = test_install.REAL_READS_SEALED_FILES
        for file, reads in ((0, True), (128, False)):
            with mock.patch.object(install, 'run', git(0, file)):
                self.assertIs(real(REVISION), reads)
        for commit, revision in ((128, REVISION), (0, 'abc')):
            with mock.patch.object(install, 'run', git(commit, 0)), \
                    self.assertRaisesRegex(install.InstallError, 'cannot read'):
                real(revision)
        self.assertEqual(install.SEALED_FILES_FILES, ('cpt-studio/studio/sealing.py',))
        self.assertTrue((install.ROOT / install.SEALED_FILES_FILES[0]).is_file())

    def test_no_pair_starts_without_the_key_its_files_were_sealed_with(self):
        def refusal(files_key, **found):
            answer = {**NONE_SEALED, **found}
            with mock.patch.object(install, 'app_script', return_value=answer) as script:
                asked = test_install.REAL_SEALED_FILES(IMAGE, b'ENV', files_key=files_key)
            self.assertEqual((asked, script.call_args.kwargs.get('files_key', False)), (answer, files_key))
            [either] = {install.files_key_refusal(asked, files_key, seals) for seals in (False, True)}
            return either  # whether the pair to be started seals decides nothing here
        for found in ({'originals': True}, {'reports': True}, {'keys': 1, 'unopened': 1}):  # the last: Dictation's own
            with self.subTest(no_key=found):
                said, told = refusal(False, **found)
                self.assertIn('the key that opens them is not on this host', said)
                self.assertEqual(told, '')
        for keys in (1, 3):  # it opens none: another key, or, when it is the right one, damaged rows
            said, told = refusal(True, keys=keys, unopened=keys)
            for part in (f'opens none of the file keys of {keys} practice(s): it is not the key their files were '
                         'sealed with, or their rows in studio_filekey are damaged', "Put the owner's safe copy back",
                         'if it is that copy already, put the rows back from a database backup'):
                self.assertIn(part, said)
            self.assertEqual(told, '')
        # a key that opens one of them made them all: the others are damaged, and no key put back would open them
        self.assertEqual(refusal(True, keys=3, unopened=1), ('', DAMAGED_SAID))
        self.assertEqual(refusal(True, keys=3, unopened=2)[0], '')
        # nor would one help a database without the rows: it is told, since refused it left an owner whose newer rows
        # are gone without a way on, and the application makes such a practice no second key
        for found in ({'originals': True}, {'reports': True}, {'originals': True, 'reports': True}):
            with self.subTest(no_rows=found):
                self.assertEqual(refusal(True, **found), ('', LOST_SAID))
        for files_key, found in ((False, {}), (True, {}), (True, {'originals': True, 'reports': True, 'keys': 3})):
            with self.subTest(files_key=files_key, found=found):
                self.assertEqual(refusal(files_key, **found), ('', ''))

    def test_a_file_that_holds_no_key_starts_no_pair_that_needs_one(self):
        """A release that seals could store nothing with it, and its worker would end on the application's own check."""
        unusable = {**NONE_SEALED, 'usable': False}
        one_key = {**unusable, 'keys': 1, 'unopened': 1}
        put_back = "Put the owner's safe copy back"
        made_anew = 'No practice has a file key yet: move it aside (mv), then run --phase files-key'
        for seals, found, way_on in ((True, unusable, made_anew), (False, one_key, put_back), (True, one_key, put_back),
                                     (False, {**unusable, 'originals': True}, put_back),
                                     (True, {**unusable, 'reports': True}, put_back), (False, unusable, '')):
            with self.subTest(seals=seals, found=found):
                said, told = install.files_key_refusal(found, True, seals)
                self.assertEqual(f'{KEY["target"]} {NO_KEY_IN_IT}. ' in said, bool(way_on))
                self.assertEqual([each for each in (made_anew, put_back) if each in said], [way_on] if way_on else [])
                self.assertEqual((bool(said), told), (bool(way_on), ''))
        # no file at all: sealing_refusal's to say
        self.assertEqual(install.files_key_refusal(unusable, False, True), ('', ''))

    def test_whether_an_earlier_release_seals_is_read_from_its_own_settings(self):
        real = test_install.REAL_REVISION_SEALS

        def git(argv, **kwargs):
            self.assertEqual(argv, ['git', '-C', str(install.ROOT), 'show', f'{REVISION}:cpt-studio/cptstudio/settings.py'])
            return SimpleNamespace(returncode=0, stdout=settings)
        for settings, seals in ((b"FILES_ENCRYPTION = 'on'\n", True), (b"FILES_ENCRYPTION = 'off'\n", False)):
            with mock.patch.object(install, 'run', git):
                self.assertIs(real(REVISION), seals)
        settings = b''
        with mock.patch.object(install, 'run', git), self.assertRaisesRegex(install.InstallError, 'is not known'):
            real(REVISION)
        with mock.patch.object(test_install, 'PRE_SEALED_FILES_REVISIONS', {REVISION}), \
                mock.patch.object(install, 'run', side_effect=AssertionError('a release without sealing was asked')):
            self.assertIs(real(REVISION), False)

    def test_nothing_is_sealed_until_the_pair_that_serves_could_read_it(self):
        def refusal(files_key=True, **pair):
            pair = {install.SERVICES[role]: found for role, found in pair.items()}
            with mock.patch.object(install, 'inspect', side_effect=lambda kind, name: pair.get(name)), \
                    mock.patch.object(test_install, 'PRE_SEALED_FILES_REVISIONS', {OTHER}):
                return install.sealing_refusal(files_key)
        web, worker = container('web', KEY_BIND), container('worker', CODER_BIND, KEY_BIND)
        self.assertEqual(refusal(web=web, worker=worker), '')
        self.assertEqual(refusal(), '')  # no pair at all: a new server
        self.assertIn('run --phase files-key first', refusal(False))
        self.assertIn('run --phase files-key first', refusal(False, web=web, worker=worker))
        for role, whole in (('web', web), ('worker', worker)):
            pair = {'web': web, 'worker': worker}
            with self.subTest(role=role):
                self.assertIn(f'{install.SERVICES[role]} was started without the key', refusal(**{
                    **pair, role: container(role, CODER_BIND)}))
                self.assertIn('was started without the key', refusal(**{**pair, role: container(role, {
                    **KEY_BIND, 'RW': True})}))
                self.assertIn(f'is revision {OTHER[:12]}, which reads no sealed file', refusal(**{
                    **pair, role: container(role, KEY_BIND, revision=OTHER)}))
                self.assertIn('is not known', refusal(**{**pair, role: {**whole, 'Config': {'Labels': {}}}}))


class KeyAppWorld(AppWorld):
    """test_install_harness's AppWorld, with the key on the host when ``key`` is its file's facts, what stands sealed,
    and whether replace_services was named with the key."""

    def __init__(self, tmp, *, key=None, sealed=None):
        super().__init__(tmp)
        self.stat[KEY['target']] = key or {'exists': False}
        self.sealed, self.files_key, self.asked = sealed or NONE_SEALED, None, []

    def sealed_files(self, image_id, env_bytes, *, files_key=False):
        self.timeline.append(('sealed_files',))
        self.asked.append((image_id, files_key))
        return dict(self.sealed)

    def replace(self, ctx, image_id, env_bytes, mode, reference, participants=None, **named):
        self.files_key = named.pop('files_key', None)
        return super().replace(ctx, image_id, env_bytes, mode, reference, participants, **named)

    def patches(self):
        return super().patches() + [
            mock.patch.object(install, 'sealed_files', self.sealed_files),
            mock.patch.object(install, 'files_key_installed', test_install.REAL_FILES_KEY_INSTALLED)]


class AppPhaseTests(TemporaryDirectoryTest):
    """The REAL phase_app in a KeyAppWorld."""

    def app(self, world, *, seals=False, pair=()):
        containers = {install.SERVICES[role]: found for role, found in dict(pair).items()}
        patches = world.patches() + [
            mock.patch.object(install, 'seals_files', return_value=seals),
            mock.patch.object(install, 'inspect', side_effect=lambda kind, name: containers.get(name))]
        self.ctx = install.Context(app_args(self.tmp, coding='disabled'), self.tmp)
        for patcher in patches:
            patcher.start()
        try:
            return install.phase_app(self.ctx)
        finally:
            for patcher in reversed(patches):
                patcher.stop()

    def refused(self, world, **kwargs) -> str:
        """The refusal, with no pair started or stopped."""
        with self.assertRaises(install.InstallError) as caught:
            self.app(world, **kwargs)
        self.assertFalse([event for event in world.timeline if event[0] == 'replace'])
        self.assertIn('othing was started', str(caught.exception))
        return str(caught.exception)

    def test_a_host_without_a_key_installs_as_it_did(self):
        world = KeyAppWorld(self.tmp)
        receipt = self.app(world)
        self.assertIsNone(world.files_key)  # replace_services was not named with it
        self.assertNotIn('files_key', receipt)
        self.assertEqual(world.asked, [(IMAGE, False)])

    def test_the_pair_is_started_with_the_key_of_a_host_that_has_one(self):
        world = KeyAppWorld(self.tmp, key=INSTALLED, sealed={**ONE_KEY, 'originals': True})
        receipt = self.app(world)
        self.assertIs(world.files_key, True)
        self.assertIs(receipt['files_key'], True)
        self.assertEqual(world.asked, [(IMAGE, True)])
        names = [event[0] for event in world.timeline]
        self.assertLess(names.index('sealed_files'), names.index('replace'))  # asked before anything is started

    def test_a_key_file_that_is_not_as_it_was_made_stops_before_anything_changes(self):
        world = KeyAppWorld(self.tmp, key={**INSTALLED, 'mode': '0o644'})
        self.assertIn('not as a 10150:10150 0400 file', self.refused(world))
        self.assertEqual(world.timeline, [])

    def test_sealed_files_without_their_key_or_with_another_start_no_pair(self):
        self.assertIn('the key that opens them is not on this host',
                      self.refused(KeyAppWorld(self.tmp, sealed={**ONE_KEY, 'reports': True})))
        self.assertIn('it is not the key their files were sealed with',
                      self.refused(KeyAppWorld(self.tmp, key=INSTALLED, sealed={**ONE_KEY, 'unopened': 1})))

    def test_a_damaged_file_key_or_none_at_all_is_told_to_the_owner_and_stops_no_install(self):
        for sealed, told in ((DAMAGED, DAMAGED_SAID), (LOST, LOST_SAID), (ONE_KEY, '')):
            with self.subTest(sealed):
                world = KeyAppWorld(self.tmp, key=INSTALLED, sealed=sealed)
                self.app(world)
                self.assertIs(world.files_key, True)
                self.assertEqual(self.ctx.told, told)

    def test_a_key_file_that_holds_no_key_stops_the_install_that_needs_one(self):
        """Before anything is started, not once the new web serves and the new worker ends on the application's own check."""
        keyed = {'web': container('web', KEY_BIND), 'worker': container('worker', KEY_BIND)}
        unusable = {**NONE_SEALED, 'usable': False}
        for seals, sealed in ((True, unusable), (False, {**unusable, 'keys': 1, 'unopened': 1})):
            with self.subTest(seals=seals):
                self.assertIn('holds no key the application could read', self.refused(
                    KeyAppWorld(self.tmp, key=INSTALLED, sealed=sealed), seals=seals, pair=keyed))
        world = KeyAppWorld(self.tmp, key=INSTALLED, sealed=unusable)  # it seals nothing, and nothing is sealed
        self.app(world, pair=keyed)
        self.assertIs(world.files_key, True)

    def test_a_release_that_seals_is_not_installed_over_a_pair_that_could_not_read_what_it_seals(self):
        """A failed replacement starts the old pair again, over what the new web sealed meanwhile."""
        keyed = {'web': container('web', KEY_BIND), 'worker': container('worker', KEY_BIND)}
        self.assertIn('run --phase files-key first', self.refused(KeyAppWorld(self.tmp), seals=True))
        self.assertIn('was started without the key', self.refused(
            KeyAppWorld(self.tmp, key=INSTALLED), seals=True, pair={**keyed, 'worker': container('worker')}))
        for pair in (keyed, {}):
            world = KeyAppWorld(self.tmp, key=INSTALLED)
            self.app(world, seals=True, pair=pair)
            self.assertIs(world.files_key, True)
        self.app(KeyAppWorld(self.tmp, key=INSTALLED), pair={'web': container('web')})  # one that seals nothing


class SwitchTests(TemporaryDirectoryTest):
    """The pair the REAL phases start on the fake host of test_install_bluegreen, web and worker."""

    def started(self, world, phase, args, *, files_key=True, sealed=None, seals=False, file=None):
        """``file``: the facts of the host's key file, which the real look at it judges, in the place of ``files_key``;
        ``seals``: whether an earlier revision seals. What the question in the image was given is kept in self.asked."""
        self.asked = []

        def look(**named):
            if file is None:
                return files_key
            with mock.patch.object(install, 'helper_stat', return_value={KEY['target']: file}):
                return test_install.REAL_FILES_KEY_INSTALLED(**named)

        def found(image_id, env_bytes, *, files_key=False):
            self.asked.append(files_key)
            return dict(sealed or NONE_SEALED)
        with mock.patch.object(install, 'files_key_installed', side_effect=look), \
                mock.patch.object(install, 'sealed_files', side_effect=found), \
                mock.patch.object(install, 'revision_seals', return_value=seals, create=True), contexts() as made:
            details, error = bluegreen.run_holding_the_key(world, phase, args)
        self.told = made[-1].told
        return details, error, {argv[-1]: argv for argv in world.runs.values()}

    def test_an_install_starts_both_with_the_key(self):
        for files_key in (False, True):
            with self.subTest(files_key=files_key):
                world = bluegreen.BlueGreenWorld(self.tmp)
                details, error, runs = self.started(world, install.phase_app, bluegreen.live_app_args(self.tmp),
                                                    files_key=files_key)
                self.assertIsNone(error, error and str(error))
                self.assertEqual({role: flags(argv, '--mount').count(KEY_MOUNT) + flags(argv, '-e').count(KEY_ENV)
                                  for role, argv in runs.items()},
                                 dict.fromkeys(('web', 'worker'), 2 if files_key else 0))
                self.assertEqual(details.get('files_key'), files_key or None)

    def test_a_release_that_seals_goes_over_a_pair_that_was_started_with_the_key_and_back(self):
        """The pair that serves is told by the binds an earlier release really started it with."""
        def binds(argv):
            told = [dict(part.partition('=')[::2] for part in mount.split(',')) for mount in flags(argv, '--mount')]
            return [{'Type': 'bind', 'Source': each['src'], 'Destination': each['dst'], 'RW': 'readonly' not in each}
                    for each in told if each['type'] == 'bind']

        class Served(bluegreen.BlueGreenWorld):
            started = {}

            def inspect(self, kind, name):
                found = super().inspect(kind, name)
                if kind == 'container' and found:
                    role = found['Config']['Labels'][install.ROLE_LABEL]
                    found['Mounts'] = binds(self.runs.get(name) or self.started[role])
                return found
        for files_key in (False, True):
            with self.subTest(files_key=files_key):
                _, error, Served.started = self.started(bluegreen.BlueGreenWorld(self.tmp), install.phase_app,
                                                        bluegreen.live_app_args(self.tmp), files_key=files_key)
                self.assertIsNone(error, error and str(error))
                world = Served(self.tmp)
                with mock.patch.object(install, 'seals_files', return_value=True):
                    _, error, runs = self.started(world, install.phase_app, bluegreen.live_app_args(self.tmp))
                    if not files_key:  # the earlier release was installed before the host had a key
                        self.assertIn('was started without the key and could not read a sealed file', str(error))
                        self.assertIn('Nothing was started or stopped', str(error))
                        self.assertEqual(world.acts('run', 'stop', 'rename', 'vhost'), [])
                        continue
                    self.assertIsNone(error, error and str(error))
                    self.assertEqual({role: KEY_BIND in binds(argv) for role, argv in runs.items()},
                                     {'web': True, 'worker': True})
                    _, error, runs = self.started(
                        self.switched_in(), install.phase_switch_back, bluegreen.switch_back_args(self.tmp),
                        sealed={**ONE_KEY, 'originals': True})
                    self.assertIsNone(error, error and str(error))
                    self.assertEqual({role: KEY_BIND in binds(argv) for role, argv in runs.items()},
                                     {'web': True, 'worker': True})

    def switched_in(self):
        return bluegreen.InterpreterBlueGreenTests.switched_in(self)

    def test_a_switch_back_starts_the_earlier_pair_with_the_key_when_it_can_use_it(self):
        """A revision that reads no sealed original has a use for it only for Dictation's own sealed files; without one its
        pair starts as its own installer starts it, whose verify would call the web's bind a problem."""
        older = {bluegreen.OLD}
        for files_key, found, reads_none, given in ((False, NONE_SEALED, set(), False), (True, NONE_SEALED, set(), True),
                                                    (True, NONE_SEALED, older, False), (True, ONE_KEY, older, True),
                                                    (False, NONE_SEALED, older, False)):
            with self.subTest(files_key=files_key, found=found, older=bool(reads_none)), \
                    mock.patch.object(test_install, 'PRE_SEALED_FILES_REVISIONS', reads_none):
                details, error, runs = self.started(self.switched_in(), install.phase_switch_back,
                                                    bluegreen.switch_back_args(self.tmp), files_key=files_key, sealed=found)
                self.assertIsNone(error, error and str(error))
                self.assertEqual({role: flags(argv, '--mount').count(KEY_MOUNT) + flags(argv, '-e').count(KEY_ENV)
                                  for role, argv in runs.items()},
                                 dict.fromkeys(('web', 'worker'), 2 if given else 0))
                self.assertEqual(details.get('files_key'), given or None)

    def test_a_switch_back_that_could_not_read_the_files_starts_and_stops_nothing(self):
        sealed = {**ONE_KEY, 'originals': True}
        for files_key, found, earlier, said in (
                (False, sealed, set(), 'the key that opens them is not on this host'),
                (True, {**sealed, 'unopened': 1}, set(), 'it is not the key their files were sealed with'),
                (True, {**sealed, 'unopened': 1, 'usable': False}, set(), 'holds no key the application could read'),
                (True, sealed, {bluegreen.OLD}, f'revision {bluegreen.OLD[:12]} cannot read them')):
            with self.subTest(said), mock.patch.object(test_install, 'PRE_SEALED_FILES_REVISIONS', earlier):
                world = self.switched_in()
                _, error, _ = self.started(world, install.phase_switch_back, bluegreen.switch_back_args(self.tmp),
                                           files_key=files_key, sealed=found)
                self.assertIn(said, str(error))
                self.assertIn('nothing was started or stopped', str(error))
                self.assertEqual(world.acts('run', 'stop', 'rename', 'vhost'), [])

    def test_a_switch_back_goes_on_beside_a_damaged_file_key_or_none_at_all_and_says_so(self):
        for found, told in ((DAMAGED, DAMAGED_SAID), (LOST, LOST_SAID), (ONE_KEY, '')):
            with self.subTest(found):
                _, error, runs = self.started(self.switched_in(), install.phase_switch_back,
                                              bluegreen.switch_back_args(self.tmp), sealed=found)
                self.assertIsNone(error, error and str(error))
                self.assertEqual(set(runs), {'web', 'worker'})
                self.assertEqual(self.told, told)

    def test_a_file_that_holds_no_key_holds_up_only_the_way_back_to_a_release_that_seals(self):
        for seals in (True, False):
            with self.subTest(seals=seals):
                world = self.switched_in()
                _, error, runs = self.started(world, install.phase_switch_back, bluegreen.switch_back_args(self.tmp),
                                              sealed={**NONE_SEALED, 'usable': False}, seals=seals)
                if seals:
                    self.assertIn('holds no key the application could read', str(error))
                    self.assertEqual(world.acts('run', 'stop', 'rename', 'vhost'), [])
                else:
                    self.assertIsNone(error, error and str(error))
                    self.assertEqual(set(runs), {'web', 'worker'})

    def test_a_host_without_a_key_holds_up_only_the_way_back_to_a_release_that_seals(self):
        """Nothing is sealed yet, so nothing is lost; but its web could take no upload, and its worker not start."""
        for seals in (True, False):
            with self.subTest(seals=seals):
                world = self.switched_in()
                _, error, runs = self.started(world, install.phase_switch_back, bluegreen.switch_back_args(self.tmp),
                                              files_key=False, seals=seals)
                if seals:
                    self.assertEqual(str(error), f'There is no key to seal with ({KEY["target"]}): run --phase '
                                                 'files-key first; nothing was started or stopped.')
                    self.assertEqual(world.acts('run', 'stop', 'rename', 'vhost'), [])
                else:
                    self.assertIsNone(error, error and str(error))
                    self.assertEqual(set(runs), {'web', 'worker'})

    def test_the_hosts_key_file_is_judged_only_when_the_earlier_pair_is_given_it(self):
        """Another owner or mode never holds up the way back to a release that is started without a key, and such a file is
        given to no container on the way there."""
        older = {bluegreen.OLD}
        for wrong, told in (({'mode': '0o600'}, 'chown 10150:10150 and chmod 0400'),
                            ({'uid': 0, 'gid': 0}, 'chown 10150:10150 and chmod 0400'),
                            ({'kind': 'link'}, 'is a symbolic link, not the key\'s file itself')):
            for reads_none, found, given in ((older, NONE_SEALED, False), (older, {**ONE_KEY, 'unopened': 1}, True),
                                             (set(), NONE_SEALED, True)):
                with self.subTest(wrong, older=bool(reads_none), keys=found['keys']), \
                        mock.patch.object(test_install, 'PRE_SEALED_FILES_REVISIONS', reads_none):
                    world = self.switched_in()
                    details, error, runs = self.started(world, install.phase_switch_back,
                                                        bluegreen.switch_back_args(self.tmp), sealed=found,
                                                        file={**INSTALLED, **wrong})
                    self.assertNotIn(True, self.asked)
                    if given:
                        self.assertIn(told, str(error))
                        self.assertEqual(world.acts('run', 'stop', 'rename', 'vhost'), [])
                    else:
                        self.assertIsNone(error, error and str(error))
                        self.assertNotIn('files_key', details)
                        self.assertEqual([KEY_MOUNT in flags(argv, '--mount') for argv in runs.values()], [False, False])

    def test_a_fresh_host_is_swapped_with_the_key(self):
        started = []

        def docker(*args, **kwargs):
            started.append(list(args))
            return SimpleNamespace(returncode=0, stdout=b'', stderr=b'')
        ctx = install.Context(SimpleNamespace(phase='app', revision=REVISION, receipts=str(self.tmp)), self.tmp)
        with mock.patch.multiple(install, inspect=mock.Mock(return_value=None), park=mock.Mock(return_value=None),
                                 docker=docker, wait_service=mock.Mock(return_value={'running': True})):
            install.swap_services(ctx, IMAGE, b'ENV=1\n', 'disabled', '', None, port=9150, files_key=True)
        runs = {argv[-1]: argv for argv in started if argv[:2] == ['run', '-d']}
        self.assertEqual({role: (flags(argv, '--mount').count(KEY_MOUNT), flags(argv, '-e').count(KEY_ENV))
                          for role, argv in runs.items()}, {'web': (1, 1), 'worker': (1, 1)})


class RollbackAppTests(TemporaryDirectoryTest):
    """The REAL phase_rollback_app, in each layout it finds. The containers it stops may hold the last copy of the key,
    and the pair it leaves to serve starts as it was made: with the host's file, or not at all."""
    DICTATIONS = {**ONE_KEY, 'unopened': 1}  # one practice's, its key not open: no original and no report sealed

    def rollback(self, layout, *, files_key, found, bound=False) -> tuple:
        """(the error, what was started, stopped, renamed or removed, whether the question was given the key); what the
        owner is told is kept in self.told."""
        given = []

        def sealed(image_id, env_bytes, *, files_key=False):
            given.append(files_key)
            return dict(found)
        for path in self.tmp.iterdir():
            path.unlink()
        world = {'keep': keep_world, 'back': halfway_world}[layout](self.tmp) if layout in ('keep', 'back') else None
        mark = len(world.events) if world else 0
        with mock.patch.object(install, 'files_key_installed', return_value=files_key), \
                mock.patch.object(install, 'sealed_files', side_effect=sealed), \
                mock.patch.object(install, 'binds_of', return_value=[install.FILES_KEY_BIND] if bound else []), \
                contexts() as made:
            if world:
                _, error = run_rollback_app(world)
                acts = [event for event in world.events[mark:]
                        if event[0] in ('start', 'stop', 'rename', 'rm', 'vhost', 'reload')]
            else:
                removal = r1_repair.RollbackRemovalDisposalTests()
                removal.tmp = self.tmp
                parked = {'a parked pair': bluegreen.OLD, 'no parked pair': None}[layout]
                _, error, acts = removal.run_phase(removal.containers(parked), {'closed': 0, 'destroyed': 0})
        self.told = made[-1].told
        return error, acts, given

    LAYOUTS = ('a parked pair', 'no parked pair', 'keep', 'back')

    def test_nothing_is_stopped_while_the_key_of_what_is_sealed_is_not_on_the_host(self):
        for layout in self.LAYOUTS:
            for files_key, found, said in (
                    (False, self.DICTATIONS, 'the key that opens them is not on this host'),
                    (True, self.DICTATIONS, 'it is not the key their files were sealed with'),
                    (True, {**self.DICTATIONS, 'usable': False}, 'holds no key the application could read')):
                with self.subTest(layout, said=said):
                    error, acts, given = self.rollback(layout, files_key=files_key, found=found)
                    self.assertIn(said, str(error))
                    self.assertIn('nothing was stopped or removed', str(error))
                    self.assertEqual((acts, given[-1]), ([], files_key))

    def test_a_damaged_file_key_or_none_at_all_holds_up_no_way_back_and_is_said(self):
        for layout in self.LAYOUTS:
            for found, told in ((DAMAGED, DAMAGED_SAID), (LOST, LOST_SAID), (ONE_KEY, '')):
                if found is LOST and layout == 'no parked pair':
                    continue  # which release serves next is not known: sealed originals alone refuse that
                for bound in (True, False):  # the pair it leaves was started with the key, or without one
                    with self.subTest(layout, found=found, bound=bound):
                        error, acts, _ = self.rollback(layout, files_key=True, found=found, bound=bound)
                        self.assertIsNone(error, error and str(error))
                        self.assertIn('rm', [act[0] for act in acts])
                        self.assertEqual(self.told, told)

    def test_a_pair_that_was_started_with_the_key_is_not_left_to_start_without_one(self):
        """Nothing is sealed yet, but docker starts no container whose file is not there."""
        for layout in ('a parked pair', 'keep', 'back'):
            for files_key, found, said in (
                    (False, NONE_SEALED, 'run --phase files-key first'),
                    (True, {**NONE_SEALED, 'usable': False}, 'move it aside (mv), then run --phase files-key')):
                with self.subTest(layout, said=said):
                    error, acts, _ = self.rollback(layout, files_key=files_key, found=found, bound=True)
                    self.assertIn(said, str(error))
                    self.assertEqual(acts, [])

    def test_with_the_key_or_nothing_sealed_it_goes_as_it_did(self):
        for layout in self.LAYOUTS:
            for files_key, found, bound in ((True, ONE_KEY, True), (True, NONE_SEALED, True),
                                            (False, NONE_SEALED, False)):
                with self.subTest(layout, files_key=files_key, keys=found['keys']):
                    error, acts, _ = self.rollback(layout, files_key=files_key, found=found, bound=bound)
                    self.assertIsNone(error, error and str(error))
                    self.assertIn('rm', [act[0] for act in acts])


class ToldTests(TemporaryDirectoryTest):
    """What a phase tells the owner of the stored files' keys, through the REAL main: in the one line it prints, where
    nobody has to look for it, and in the receipt, however the phase ends."""

    def run_main(self, phase) -> tuple:
        """(whether it went well, the line's summary, the receipt) with ``phase`` in the place of `verify`."""
        printed = io.StringIO()
        with mock.patch.object(install, 'check_door', return_value={'declaration_commit': OTHER}), \
                mock.patch.object(install, 'check_tree', return_value={'mode': 'exact'}), \
                mock.patch.dict(install.PHASES, {'verify': phase}), mock.patch('sys.stdout', printed):
            install.main(['--phase', 'verify', '--revision', REVISION, '--receipts',
                          str(Path(tempfile.mkdtemp(dir=self.tmp)) / 'receipts')])  # a run holds its folder's lock
        [line] = [json.loads(line) for line in printed.getvalue().splitlines()]
        return line['ok'], line['summary'], json.loads(Path(line['receipt']).read_text(encoding='utf-8'))

    def test_the_line_and_the_receipt_say_it_however_the_phase_ends(self):
        for ends, ok, own in ((None, True, 'the pair serves'), (install.InstallError('No worker.'), False, 'No worker.'),
                              (KeyError('a fault'), False, 'unexpected KeyError; see failure log'),
                              (install.Interrupted('SIGTERM'), False, 'interrupted by SIGTERM before the phase finished')):
            for told in (LOST_SAID, ''):
                def phase(ctx, told=told, ends=ends):
                    ctx.told = told
                    if ends is not None:
                        raise ends
                    return {'summary': 'the pair serves'}
                with self.subTest(ends=ends, told=bool(told)):
                    went, summary, receipt = self.run_main(phase)
                    self.assertEqual((went, summary), (ok, f'{own}; FOR THE OWNER: {told}' if told else own))
                    self.assertEqual(receipt.get('told'), told or None)
                    self.assertEqual(receipt['details']['summary'] if ok else receipt['error'], own)


class KeyedPairWorld(ManageWorld):
    """ManageWorld whose serving pair was started with the key, but for the roles in ``keyless``."""

    def __init__(self, tmp, *, keyless=(), **more):
        super().__init__(tmp, **more)
        self.keyless = {install.SERVICES[role] for role in keyless}

    def inspect(self, kind, name):
        found = super().inspect(kind, name)
        return found if found is None or name in self.keyless else {**found, 'Mounts': [KEY_BIND]}


class SealingActTests(TemporaryDirectoryTest):
    """--phase manage --command seal-stored-files (studio/sealing.py) through the REAL phase_manage, Docker faked."""
    ACT = ('--command', 'seal-stored-files', '--by', 'Ada Lovelace')

    def run_act(self, world, *extra, files_key=True, act=ACT):
        with mock.patch.object(install, 'files_key_installed', return_value=files_key):
            return world.run(*act, *extra)

    def test_a_count_reads_the_volume_with_the_key_and_names_nobody(self):
        for extra in ((), ('--workspace-id', WORKSPACE)):
            with self.subTest(extra=extra):
                world = KeyedPairWorld(self.tmp, keyless=('web', 'worker'),  # it needs no pair that could read them
                                       output=b'Counted, nothing written. Still plain: 3 (originals 3).\nTwo lines.\n')
                receipt = self.run_act(world, *extra)
                self.assertEqual(world.acts(), [['manage', 'seal_stored_files', *extra]])
                kwargs = world.oneshots[-1][1]
                self.assertEqual((kwargs['mounts'], kwargs['files_key'], kwargs['what']),
                                 ([f'{FILES_VOLUME},readonly'], True, 'manage seal_stored_files'))
                self.assertIn('Counted, nothing written. Still plain: 3 (originals 3). Two lines.', receipt['summary'])

    def test_with_write_it_seals_for_the_person_who_runs_it(self):
        world = KeyedPairWorld(self.tmp, output=b'Sealed now: 3 (originals 3).\n')
        receipt = self.run_act(world, '--workspace-id', WORKSPACE, '--write', '--limit', '500')
        self.assertEqual(world.acts(), [['manage', 'seal_stored_files', '--workspace-id', WORKSPACE, '--write', '--by',
                                         'Ada Lovelace', '--limit', '500']])
        kwargs = world.oneshots[-1][1]
        self.assertEqual((kwargs['mounts'], kwargs['files_key'], kwargs['by']), ([FILES_VOLUME], True, 'Ada Lovelace'))
        self.assertNotIn('user', kwargs)  # the application's own, whose files they are
        self.assertIn('Sealed now: 3 (originals 3).', receipt['summary'])
        world = KeyedPairWorld(self.tmp, serving={})  # no pair at all: a new server
        self.run_act(world, '--write')
        self.assertEqual(world.acts(), [['manage', 'seal_stored_files', '--write', '--by', 'Ada Lovelace']])

    def test_nothing_is_sealed_while_a_pair_that_could_not_read_it_serves_or_may_come_back(self):
        parked = install.SERVICES['web'] + '-previous'
        for said, files_key, world in (
                ('run --phase files-key first', False, KeyedPairWorld(self.tmp)),
                ('was started without the key', True, KeyedPairWorld(self.tmp, keyless=('worker',))),
                (f'an install or switch-back is in progress \\({parked}\\)', True,
                 KeyedPairWorld(self.tmp, containers={parked})),
                ('reads no sealed file', True, KeyedPairWorld(self.tmp, serving={'web': OTHER, 'worker': REVISION}))):
            with self.subTest(said), mock.patch.object(test_install, 'PRE_SEALED_FILES_REVISIONS', {OTHER}), \
                    self.assertRaisesRegex(install.InstallError, f'(?i){said}.*nothing was sealed'):
                self.run_act(world, '--write', files_key=files_key)
            self.assertEqual(world.acts(), [])

    def test_the_acts_that_open_stored_files_are_given_the_key_and_no_other(self):
        reason = ('--reason-file', 'REASON', '--by', 'Ada Lovelace')
        for act, opens in ((('--command', 'export-workspace', '--workspace-id', WORKSPACE, *reason), True),
                           (('--command', 'dispose', '--dispose-step', 'plan', '--workspace-id', WORKSPACE, *reason), False),
                           (('--command', 'revoke-operator', '--username', 'ops-agent', *reason), False)):
            for files_key in (True, False):
                with self.subTest(act=act[1], files_key=files_key):
                    world = ManageWorld(Path(tempfile.mkdtemp(dir=self.tmp)))
                    self.run_act(world, act=act, files_key=files_key)
                    self.assertEqual(world.oneshots[-1][1].get('files_key', False), opens and files_key)

    def test_its_arguments_are_its_own(self):
        manage = ('--phase', 'manage')
        self.assertIn('needs --by', refused(*manage, *self.ACT[:2]))
        for extra in (('--limit', '3'), ('--write', '--limit', '0')):
            self.assertIn('--limit is a whole number of files, at least 1, and goes with --write',
                          refused(*manage, *self.ACT, *extra))
        self.assertIn('--reason-file is not used by --command seal-stored-files',
                      refused(*manage, *self.ACT, '--reason-file', '/srv/reason.txt'))
        for flag in (('--write',), ('--limit', '3')):
            self.assertIn(f'{flag[0]} is not used by --command export-workspace', refused(
                *manage, '--command', 'export-workspace', '--workspace-id', WORKSPACE, '--reason-file', '/r', '--by',
                'Ada Lovelace', *flag))
            self.assertIn(f'{flag[0]} is not used by --phase app', refused('--phase', 'app', '--coding-mode', 'disabled',
                                                                           *flag))


class InTheImageTests(DatabaseTest):
    """The questions asked in the image, on the test database, and the one key both sides must read alike."""

    def setUp(self):
        super().setUp()
        from django.test import override_settings
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name)
        environment = {name: value for name, value in os.environ.items() if name != KEY['name']}
        for patcher in (mock.patch.dict(os.environ, environment, clear=True),
                        override_settings(ORIGINALS_DIR=self.tmp / 'originals', FILES_KEK_FILE='')):
            patcher.__enter__()
            self.addCleanup(patcher.__exit__, None, None, None)

    def key(self, key):
        """The site's key from here on; None: none."""
        os.environ.pop(KEY['name'], None)
        if key is not None:
            os.environ[KEY['name']] = base64.b64encode(key).decode()

    def report(self, encounter, seal):
        from studio import exports, file_crypto, models
        text = b'A synthetic report.'
        number = models.CodingRound.objects.filter(encounter=encounter).count() + 1
        made = models.CodingRound.objects.create(encounter=encounter, revision=encounter.current_revision, number=number,
                                                 trigger='upload', context={}, state=models.CodingRound.FAILED)
        pk = uuid.uuid4()
        content = file_crypto.seal(encounter.workspace_id, text, f'report:{pk}') if seal else text
        report = models.ExportArtifact.objects.create(
            pk=pk, encounter=encounter, round=made, kind='draft', fmt='txt', filename='CPT-Studio-draft.txt',
            content=content, sha256=hashlib.sha256(text).hexdigest(), created_by=encounter.created_by)
        self.assertEqual(exports.stored_bytes(encounter.workspace_id, report), text)

    def test_what_stands_sealed_and_whose_key_does_not_open(self):
        from django.db import connection
        from django.utils import timezone
        from studio import file_crypto, models
        right = os.urandom(32)

        def asked():
            return run_in_image(install.SEALED_FILES, {})
        encounter = self.encounter('sealed')
        self.key(right)
        self.report(encounter, seal=False)
        self.assertEqual(asked(), NONE_SEALED)
        file_crypto.seal(encounter.workspace_id, b'', 'a key and nothing sealed')
        self.assertEqual(asked(), ONE_KEY)
        self.report(encounter, seal=True)
        self.assertEqual(asked(), {**ONE_KEY, 'reports': True})
        for other in (os.urandom(32), None):
            self.key(other)
            self.assertEqual(asked(), {**ONE_KEY, 'reports': True, 'unopened': 1, 'usable': other is not None})
        self.key(right)
        second = uuid.uuid4()
        file_crypto.seal(second, b'', 'a second practice has a key')
        row = models.FileKey.objects.filter(workspace_id=second)
        whole = bytes(row.get().wrapped_key)
        row.update(wrapped_key=whole[:-1] + bytes([whole[-1] ^ 1]))
        two = {**ONE_KEY, 'reports': True, 'keys': 2}
        self.assertEqual(asked(), {**two, 'unopened': 1})  # the right key, and a damaged row
        self.key(os.urandom(32))
        self.assertEqual(asked(), {**two, 'unopened': 2})  # another key opens none
        self.key(right)
        models.FileKey.objects.update(wrapped_key=bytes(60), destroyed_at=timezone.now())  # a destroyed practice's row
        self.assertEqual(asked(), {**NONE_SEALED, 'reports': True})
        with connection.cursor() as cursor:  # a database restored from a backup older than the keys, its files sealed
            cursor.execute('DELETE FROM studio_filekey')
            self.assertEqual(asked(), {**NONE_SEALED, 'reports': True})
            for table, found in (('studio_filekey', {**NONE_SEALED, 'reports': True}),
                                 ('studio_exportartifact', NONE_SEALED)):  # and before anything was sealed, or no table
                cursor.execute(f'ALTER TABLE {table} RENAME TO {table}_away')
                self.assertEqual(asked(), found)
            for table in ('studio_filekey', 'studio_exportartifact'):
                cursor.execute(f'ALTER TABLE {table}_away RENAME TO {table}')

    def test_whether_the_file_it_is_given_holds_a_key_is_told_while_no_practice_has_its_own(self):
        """Nothing else would tell it before the first file is to be sealed."""
        from django.test import override_settings
        path, line = self.tmp / 'files-kek.env', key_line(os.urandom(32))
        for what, text, usable in (('the key', line, True), ('an emptied file', b'', False), ('no file', None, False),
                                   ('a cut line', line[:40], False), ('another line', b'NOTE=see the safe\n', False)):
            with self.subTest(what), override_settings(FILES_KEK_FILE=str(path)):
                path.unlink(missing_ok=True) if text is None else path.write_bytes(text)
                self.assertEqual(run_in_image(install.SEALED_FILES, {}), {**NONE_SEALED, 'usable': usable})
        self.assertEqual(run_in_image(install.SEALED_FILES, {}), {**NONE_SEALED, 'usable': False})  # given none

    def test_a_sealed_original_is_told_too(self):
        from django.test import override_settings
        from studio import file_crypto, models, storage
        encounter = self.encounter('original')
        self.key(os.urandom(32))
        file_crypto.seal(encounter.workspace_id, b'', 'the practice has a key')
        text = b'%PDF-1.7\n% synthetic\n%%EOF\n'
        with override_settings(FILES_ENCRYPTION='off'):  # as an earlier release stored it
            name, digest, _ = storage.store_original(encounter.workspace_id, text, 'note.pdf')
        models.SourceFile.objects.create(
            encounter=encounter, original_name='note.pdf', storage_name=name,
            media_type='application/pdf', size=len(text), sha256=digest, uploaded_by=encounter.created_by)
        self.assertEqual(run_in_image(install.SEALED_FILES, {}), ONE_KEY)
        path = storage.stored_path(name)
        path.write_bytes(file_crypto.seal(encounter.workspace_id, text, f'original:{name}'))
        self.assertEqual(run_in_image(install.SEALED_FILES, {}), {**ONE_KEY, 'originals': True})

    def test_the_helper_and_the_application_read_one_key_from_a_file_or_neither_does(self):
        from django.test import override_settings
        from studio import file_crypto
        key, other = os.urandom(32), os.urandom(32)
        line, path = key_line(key), self.tmp / 'files-kek.env'
        value = base64.b64encode(key)
        for what, text, holds in (
                ('as it is made', line, True), ('no line end', line.rstrip(), True),
                ('Windows line ends', line[:-1] + b'\r\n', True),
                ('a comment and a blank line', b'# the owner\'s safe copy\n\n  # two\n' + line, True),
                ('another line beside it', b'SOMETHING=else\n' + line, True),
                ('spaces around the value', b'CPT_STUDIO_FILES_KEK=  ' + value + b'  \n', True),
                ('spaces before the name', b' ' + line, False), ('export before the name', b'export ' + line, False),
                ('two keys', line + key_line(other), False), ('the same key twice', line * 2, False),
                ('a line that is none', line + b'note\n', False),
                ('quotes', b'CPT_STUDIO_FILES_KEK="' + value + b'"\n', False),
                ('31 bytes', key_line(key[:31]), False), ('33 bytes', key_line(key + b'x'), False),
                ('no value', b'CPT_STUDIO_FILES_KEK=\n', False), ('nothing', b'', False),
                ('not text', b'\xff\xfe' + line, False), ('a break in the key', line[:40] + b'\n' + line[40:], False)):
            with self.subTest(what):
                path.write_bytes(text)
                with override_settings(FILES_KEK_FILE=str(path)):
                    try:
                        reads = run_in_image(install.FILES_KEY_READ, {'prefix': KEY['prefix']})['fingerprint']
                    except file_crypto.KeyUnavailable:
                        reads = None
                found = run_body(install.H_FILES_KEY, PARAMS, {"'/target'": repr(str(self.tmp))})
                self.assertEqual((reads, found['fingerprint']), (fingerprint(key) if holds else None,) * 2)
                path.unlink()


class ManualTests(unittest.TestCase):
    """ops/INSTALL.md, which the installer's refusals send the reader to."""

    @classmethod
    def setUpClass(cls):
        cls.text = (Path(install.__file__).resolve().parent / 'INSTALL.md').read_text(encoding='utf-8')

    def section(self, title) -> str:
        start = self.text.index(f'\n## {title}\n')
        return self.text[start:].split('\n## ')[1]

    def test_the_phase_has_its_row_and_its_checks_before_app(self):
        rows = [line for line in self.section('Phases, in order').splitlines() if line.startswith('| ')]
        phases = [row.split('|')[2].strip() for row in rows]
        self.assertEqual(phases.count('`files-key`'), 1)
        self.assertLess(phases.index('`db`'), phases.index('`files-key`'))
        self.assertLess(phases.index('`files-key`'), phases.index('`app`'))
        self.assertLess(self.text.index('\n- **files-key** ('), self.text.index('\n- **app** ('))

    def test_every_refusal_that_names_the_section_names_one_that_is_there(self):
        named = Path(install.__file__).read_text(encoding='utf-8').count('The key of the stored files')
        self.assertGreaterEqual(named, 5)
        self.assertEqual(self.text.count('\n## The key of the stored files\n'), 1)

    def test_the_safe_copy_s_check_passes_only_a_copy_the_installer_reads_the_key_from(self):
        """The fingerprint and the count of lines, each run as the manual prints it: who copies the whole entry of a
        password manager has the key's line and the fingerprint kept beside it."""
        section = self.section('The key of the stored files')
        [command] = re.findall(r'```bash\n([^`]*sha256sum[^`]*)```', section)
        self.assertEqual(section.count('`grep -c . copy.env`'), 2)  # step 3, and where the copy is put back
        key = os.urandom(32)
        with tempfile.TemporaryDirectory() as folder:
            for more, passes in ((b'', True), (b'\n', True), (fingerprint(key).encode() + b'\n', False),
                                 (b'fingerprint: ' + fingerprint(key).encode() + b'\n', False),
                                 (b'The key of the stored files\n', False)):
                (Path(folder) / 'copy.env').write_bytes(key_line(key) + more)
                named, lines = (subprocess.run(['bash', '-c', each], cwd=folder, capture_output=True, text=True,
                                               check=True).stdout for each in (command, 'grep -c . copy.env'))
                self.assertEqual((named.strip(), lines), (fingerprint(key), '1\n' if passes else '2\n'), more)
                read = run_body(install.H_FILES_KEY, {**PARAMS, 'file': 'copy.env'}, {"'/target'": repr(folder)})
                self.assertEqual(read['fingerprint'], fingerprint(key) if passes else None, more)

    def test_the_safe_copy_s_check_is_the_receipts_fingerprint_and_shows_nothing_of_the_key(self):
        """The command is run as the manual prints it."""
        section = self.section('The key of the stored files')
        [command] = re.findall(r'```bash\n([^`]*sha256sum[^`]*)```', section)
        key, other = os.urandom(32), os.urandom(32)
        with tempfile.TemporaryDirectory() as folder:
            for copy, holds in ((key_line(key), True), (key_line(key).rstrip(), True), (key_line(other), False),
                                (key_line(key)[:-6], False), (key_line(key)[1:], False), (b'', False)):
                (Path(folder) / 'copy.env').write_bytes(copy)
                shown = subprocess.run(['bash', '-c', command], cwd=folder, capture_output=True, text=True)
                self.assertRegex(shown.stdout, r'\A[0-9a-f]{16}\n\Z')
                self.assertEqual(shown.stdout.strip() == fingerprint(key), holds, copy[:21])
                self.assertNotIn(base64.b64encode(key).decode()[:12], shown.stdout + shown.stderr)

    def test_a_key_whose_file_is_gone_is_taken_back_from_the_web_that_runs_and_is_not_shown(self):
        """The command is run as the manual prints it, with a docker that knows the one container and the one file."""
        section = self.section('The key of the stored files')
        passage = section[section.index('**Its file is gone'):section.index('The steps, in this order')]
        [command] = re.findall(r'```bash\n(.*?)```', passage, re.DOTALL)
        key = key_line(os.urandom(32))
        web, worker = install.SERVICES['web'], install.SERVICES['worker']
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder) / 'copy.env'

            def take(asked, runs):
                shown = self.with_docker(folder, asked, f'exec {runs} cat {KEY["mounted"]}', key)
                self.assertEqual((shown.stdout, shown.stderr), (b'', b''))
                return shown.returncode, copy.exists() and copy.read_bytes()
            self.assertEqual(take(command, runs=worker), (1, False))  # the web is down, and the worker has it
            self.assertEqual(take(command.replace(web, worker), runs=worker), (0, key))
            self.assertEqual(take(command, runs='none'), (1, key))  # run again once both are: the copy stays
            copy.unlink()
            self.assertEqual(take(command, runs=web), (0, key))
            self.assertEqual(stat.S_IMODE(copy.stat().st_mode), 0o600)
        said = ' '.join(passage.split())
        self.assertIn('do not stop, restart or replace the web or the worker, and do not restart the server', said)
        self.assertIn(f'or from `{worker}` where the web is the one that is down', said)

    @staticmethod
    def last_words(stderr: bytes) -> bytes:
        """All that a command said, or ``exists`` where it ends with ``ln``'s words for a name that is there: ``File
        exists`` here, ``Already exists`` on a newer system (Ubuntu 26.04, as GitHub runs these tests)."""
        return b'exists' if re.search(rb': (?:File|Already) exists\n\Z', stderr) else stderr

    def with_docker(self, folder, command, answers, output):
        """``command`` run in ``folder`` with a docker that knows only ``answers``, its arguments, and prints
        ``output``."""
        docker = Path(folder) / 'docker'
        docker.write_text(f'#!/bin/sh\n[ "$*" = "{answers}" ] && printf "%s\\n" "{output.decode().strip()}"\n',
                          encoding='utf-8')
        docker.chmod(0o700)
        return subprocess.run(['bash', '-c', command], cwd=folder, capture_output=True,
                              env={**os.environ, 'LC_ALL': 'C', 'PATH': f'{folder}:{os.environ["PATH"]}'})

    def test_the_backup_s_command_is_the_site_s_own_database_into_a_file_for_root_alone(self):
        asked = f'exec {install.DB_CONTAINER} pg_dump -U {install.DB_USER} -d {install.DB_NAME} -Fc'
        [backup], [restore] = (re.findall(r'```bash\n([^`]*pg_dump[^`]*)```', self.section(where)) for where in (
            'The key of the stored files', 'Disposal, returns and the ledger (release 1, D1, D2)'))
        # step 7's, the same in the words of the damaged rows, and that of a restore, begun again before a pair was started
        for name, command, again, holds in (
                ('cptstudio.dump', backup, (0, b''), b'the next\n'),
                ('before.dump', backup.replace('cptstudio.dump', 'before.dump'), (0, b''), b'the next\n'),
                ('newest.dump', restore, (1, b'exists'), b'the first\n')):
            with self.subTest(name), tempfile.TemporaryDirectory() as folder:
                dump = Path(folder) / name
                for answers, output, (code, told), kept in (
                        (asked, b'the first\n', (0, b''), b'the first\n'),
                        ('nothing', b'the first\n', (1, b''), b'the first\n'),  # a database that is down empties no dump
                        (asked, b'the next\n', again, holds)):
                    shown = self.with_docker(folder, command, answers, output)
                    self.assertEqual((shown.returncode, shown.stdout, self.last_words(shown.stderr)), (code, b'', told))
                    self.assertEqual((dump.read_bytes(), stat.S_IMODE(dump.stat().st_mode)), (kept, 0o600))

    def test_a_restore_copies_the_files_volume_aside_whole_and_over_no_other_copy(self):
        """The command is run as the manual prints it, with a docker that knows the one volume."""
        [command] = re.findall(r'```bash\n([^`]*volume inspect[^`]*)```',
                               self.section('Disposal, returns and the ledger (release 1, D1, D2)'))
        asked = f'volume inspect -f {{{{.Mountpoint}}}} {install.FILES_VOLUME}'
        with tempfile.TemporaryDirectory() as folder:
            volume, copy = Path(folder) / 'volume', Path(folder) / 'newest.tar'

            def stands() -> dict:
                """Every file and folder of the volume: its bytes, mode and owner."""
                return {str(path.relative_to(volume)): (path.is_file() and path.read_bytes(), stat.S_IMODE(path.stat().st_mode),
                                                        path.stat().st_uid, path.stat().st_gid, '')
                        for path in (volume, *volume.rglob('*'))}

            def take(answers=asked) -> tuple:
                shown = self.with_docker(folder, command, answers, str(volume).encode())
                self.assertEqual(shown.stdout, b'')
                return shown.returncode, self.last_words(shown.stderr)

            def held(of) -> dict:
                with tarfile.open(of) as tar:
                    return {str(Path(each.name)): (each.isfile() and tar.extractfile(each).read(), each.mode, each.uid,
                                                   each.gid, each.uname + each.gname) for each in tar}
            for name in ('originals/a/b.pdf', 'dictation/c/d/e.pcm'):
                (volume / name).parent.mkdir(parents=True, mode=0o700)
                (volume / name).write_bytes(os.urandom(4_096))
                (volume / name).chmod(0o600)
            self.assertNotEqual(take('nothing')[0], 0)  # a docker that has no such volume
            self.assertFalse(copy.exists())
            first = stands()
            self.assertEqual(take(), (0, b''))
            self.assertEqual((held(copy), stat.S_IMODE(copy.stat().st_mode)), (first, 0o600))
            (volume / 'originals/a/b.pdf').unlink()  # a pair was started since, and swept
            self.assertEqual(take(), (1, b'exists'))
            self.assertEqual(held(copy), first)
            copy.rename(Path(folder) / 'older.tar')  # that of another restore, moved aside
            self.assertEqual(take(), (0, b''))
            self.assertEqual((held(copy), held(Path(folder) / 'older.tar')), (stands(), first))
            self.assertFalse((Path(folder) / 'files.new').exists())

    def test_a_copy_of_a_restore_that_was_cut_off_between_its_two_names_is_not_written_over(self):
        """It has both names then. The command, begun again once the older database and its files stand there, must not
        write through the first name into the only copy of what was there before."""
        section = self.section('Disposal, returns and the ledger (release 1, D1, D2)')
        for name, first_name, words, answers in (
                ('newest.dump', 'newest.new', 'pg_dump',
                 f'exec {install.DB_CONTAINER} pg_dump -U {install.DB_USER} -d {install.DB_NAME} -Fc'),
                ('newest.tar', 'files.new', 'volume inspect',
                 f'volume inspect -f {{{{.Mountpoint}}}} {install.FILES_VOLUME}')):
            [command] = re.findall(rf'```bash\n([^`]*{words}[^`]*)```', section)
            with self.subTest(name), tempfile.TemporaryDirectory() as folder:
                kept, older = Path(folder) / name, Path(folder) / 'older'
                older.mkdir()  # the volume put back from the backup, and what the older database prints
                kept.write_bytes(b'what was there before the restore')
                os.link(kept, kept.with_name(first_name))
                shown = self.with_docker(folder, command, answers, str(older).encode())
                self.assertEqual((shown.returncode, self.last_words(shown.stderr)), (1, b'exists'))
                self.assertEqual(kept.read_bytes(), b'what was there before the restore')

    def test_a_copy_put_back_as_the_manual_says_is_the_file_the_installer_takes(self):
        section, mode = ' '.join(self.section('The key of the stored files').split()), INSTALLED['mode'][2:]
        self.assertIn(f'install -o {INSTALLED["uid"]} -g {INSTALLED["gid"]} -m 0{mode} copy.env {KEY["target"]}', section)

    def test_a_safe_copy_is_checked_before_it_is_put_back_and_is_put_over_no_key(self):
        """The command is run as the manual prints it, but for the file's owner, which takes root."""
        section = self.section('The key of the stored files')
        passage = section[section.index('another server, needs the same key**'):section.index('**Files stand sealed')]
        [command] = re.findall(r'```bash\n(.*?)```', passage, re.DOTALL)
        self.assertEqual((command.count(KEY['target']), command.count(' -o 10150 -g 10150')), (2, 1))
        with tempfile.TemporaryDirectory() as folder:
            target, copy = Path(folder) / 'files-kek.env', Path(folder) / 'copy.env'
            [taken] = re.findall(r'stays in no\s+shell\'s history: `([^`]+)`', passage)
            line = key_line(os.urandom(32))  # one mistyped from the printed sheet, whose check nobody made
            shown = subprocess.run(['bash', '-c', taken], cwd=folder, input=line, capture_output=True, check=True)
            self.assertEqual((shown.stdout + shown.stderr, copy.read_bytes(), stat.S_IMODE(copy.stat().st_mode)),
                             (b'', line, 0o600))
            here = command.replace(KEY['target'], str(target)).replace(' -o 10150 -g 10150', '')
            for standing in (key_line(os.urandom(32)), b'', None):
                target.unlink(missing_ok=True)
                if standing is not None:
                    target.write_bytes(standing)
                    target.chmod(0o400)
                with self.subTest(standing=standing is not None and len(standing)):
                    subprocess.run(['bash', '-c', here], cwd=folder, capture_output=True, check=True)
                    self.assertEqual(target.read_bytes(), copy.read_bytes() if standing is None else standing)
                    self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o400)
        said = ' '.join(passage.split())
        steps = [said.index(step) for step in (
            'when it is the one of step 1 nothing is put back and nothing changed', 'Only where the host has none',
            'the command of step 3 is run on it: it must print the fingerprint of step 1, and `grep -c . copy.env` '
            'must print `1`', '|| install -o', 'then `files-key` is run', 'Where it says that the file holds no key, '
            'that file is moved aside and the copy, mended to its one line, is put in its place',
            'last `shred -u copy.env`', 'it is moved aside first (`mv`, never `shred`)')]
        self.assertEqual(steps, sorted(steps))

    def test_what_the_owner_must_know_is_said(self):
        section = ' '.join(self.section('The key of the stored files').split())
        for said in ('**This release seals.**',
                     'everything that was sealed, for good. With its file gone, no safe copy and no container left '
                     'that was started with it,',
                     'Nor is any install or any way back possible from then on while a practice has a file key: `app`, '
                     '`switch-back`, `rollback-app` and `files-key` all refuse.',
                     'What was never sealed is served by the pair that runs, and by no other;',
                     'neither on this server nor with its backups',
                     'The fingerprint of step 1 is kept beside each',
                     '**A pair reads the key it was started with**, whatever has come into its place since.',
                     '`app`, `switch-back` and `rollback-app` refuse a key that opens no practice\'s own, starting and '
                     'stopping nothing: it is another key than the files were sealed with, and the safe copy is put '
                     'back; or, when it has the fingerprint of step 1, the practices\' rows in `studio_filekey` are '
                     'damaged, and are put back from a database backup.',
                     'One that opens some of them and not the others is the right key and is not refused: the phase '
                     'tells the owner how many practices\' rows are damaged, and their stored files open in no release '
                     'until those rows are put back from a database backup. It tells it in the line it prints, after '
                     '`FOR THE OWNER:`, however it ends, and its receipt keeps it as `told`.',
                     'The line never goes through an agent, a chat, an e-mail, a ticket or a log',
                     '**A restored database, or another server, needs the same key**',
                     'Never make a new key for files that are sealed already.',
                     'A run whose time is up ends with the installer\'s words alone (`did not finish within`): what '
                     'was sealed stays sealed, nothing is lost, and the same command is run again for the rest.',
                     'A practice whose own key is damaged beside others that open (its row in `studio_filekey`) is '
                     'left out whole: the act names it, seals what is stored of the others, and fails; it is run '
                     'again once that row is back from a database backup.',
                     'Nothing is sealed with a key that opens no practice\'s own,',
                     'a database restored from a backup older than they are does not open what was sealed since',
                     'and again after every later `--write` and after the first file a practice stores: each can make '
                     'a key that no earlier backup holds. Take the two while no dictation is being recorded or written: '
                     'of one that the worker joins between them, neither holds the whole.',
                     '`f`: the piece is lost, unless this database was restored and the volume stayed as it is '
                     '(**Restoring the database**, step 6).',
                     'A file that is missing, that no key opens, that cannot be read now, or whose bytes are not the '
                     'recorded ones is left as it is, and the act fails naming the id of its row.',
                     'It prints the fingerprint of step 1, and `grep -c . copy.env` prints `1`: the file holds that '
                     'one line and no other.',
                     'So a file there is moved aside, never written over.',
                     '`files-key` refuses to while the host has none and an original, a converted PDF, a report or a '
                     'practice\'s own key says that something stands sealed; where that is Dictation\'s files alone it '
                     'does not see it, and it cannot know of what is restored after it.',
                     'What is still plain of a practice under a legal hold is left too, and counted',
                     '**Files stand sealed and the database holds no practice\'s key:** it is from before they were '
                     'sealed. The same phases, and `files-key`, tell the owner so, and refuse nothing for it.',
                     'until the rows of `studio_filekey` and `dictation_recordingkey` are put back from the newest '
                     'database there is.',
                     'A second key would open none of them: this release makes none, and stores nothing new for their '
                     'practices until then. The releases before it, from 6.2 on, make none either: they open none of '
                     'those files, and store plain what comes in while they serve.',
                     'such a practice stores again once nothing of it lies sealed any more (`dispose` destroys a '
                     'document with its files), and its people can go on in a new one, with new logins (`provision`).',
                     'Never the converter'):
            self.assertIn(said, section)
        for title, said in (('Disposal, returns and the ledger (release 1, D1, D2)', 'never made anew'),
                            ('Switching back (post-success rollback without interruption)',
                             'No way back to a revision that cannot read a sealed file while one stands'),
                            ('Switching back (post-success rollback without interruption)',
                             'A `switch-back` and a `rollback-app` are refused too, as `app` is, while something is '
                             'sealed and the host does not have the key that opens it'),
                            ('Switching back (post-success rollback without interruption)',
                             'and, sealed or not, to a revision that seals what it stores while the host has no key'),
                            ('Switching back (post-success rollback without interruption)',
                             '`studio/sealing.py` (every one before release 6.2, a5a5b77aa) reads only plain'),
                            ('Switching back (post-success rollback without interruption)',
                             "With the host's key, which it is given, the earlier pair opens, converts, codes, "
                             'downloads, exports and deletes what lies sealed as it does a plain file. What comes in '
                             'while it serves it stores plain'),
                            ('Reinstalling an older revision',
                             'refuses while one practice\'s row in `studio_filekey` is damaged, and calls the host\'s '
                             'key the wrong one: the key is right, and the row is put back first'),
                            ('Known limits', "never the database's other rows"),
                            ('Known limits', 'The bytes of a deleted recording\'s key also stay in the database\'s '
                                             'freed pages until a later row is written over them.'),
                            ('Recovery notes', '.files-kek.env.new'),
                            ('Recovery notes', 'Never `shred` it while `files-kek.env` stands')):
            self.assertIn(said, ' '.join(self.section(title).split()))
        whole = ' '.join(self.text.split())
        self.assertIn('stays installable (once a file stands sealed, back to release 6.2 and no further: **Switching '
                      'back**), by more steps first', whole)
        self.assertNotIn('must check the key itself when F1 is switched on', whole)

    def test_a_restore_looks_for_the_key_before_it_stops_the_containers_that_may_hold_the_last_one(self):
        section = ' '.join(self.section('Disposal, returns and the ledger (release 1, D1, D2)').split())
        restore = section[section.index('**Restoring the database.**'):]
        steps = [restore.index(step) for step in (
            f'run as root on `{KEY["target"]}`', '`docker stop cpt-studio-worker`',
            'Last, while the database that is about to be replaced still answers, take a dump of it, as root: it alone '
            'has the newest keys of sealed files. (That of a fresh server is empty: none is taken.)',
            'ln newest.new newest.dump && rm newest.new)', '`File exists` (on a newer system `Already exists`) says that '
            'there is a `newest.dump`: one of this same restore, begun again before a pair was started, stays; any other '
            'is moved aside, and the command is run again. So it is with `newest.tar` in step 2.',
            '2. First copy the files volume aside as it is now, whole and as root, and keep that copy with `newest.dump`: '
            'it alone holds what was stored since the backup. The pair of step 5 deletes every file that the '
            'restored database does not name: at its worker\'s first pass the recordings made or joined since, and within a '
            'day, or at once, the documents; the newest of them go last. (A fresh server has none to copy.)',
            'ln files.new newest.tar && rm files.new)', 'Then restore the database, and the files volume from the same',
            'the database opens no file whose key was made since that backup: put the rows of `studio_filekey` and '
            '`dictation_recordingkey` back from `newest.dump`, or from the newest dump there is, before a pair is started',
            'Start a pair.', '6. Where files are sealed, `--command seal-stored-files --by <person>`, without `--write`, '
            'must say of no file that `no key opens it`: where it does, the rows of step 2 are not all back, and no dump is '
            'thrown away before they are. Nor that it `cannot be read or sealed now`: where it does, the files came back '
            'with another owner or mode, or the disk does not give them. `missing` is not the rows\' matter: where the '
            'volume stayed as it is, that file was deleted since the backup, or its recording joined.',
            'it is sealed again with `--write`, and backed up.')]
        self.assertEqual(steps, sorted(steps))

    def test_the_papers_name_what_is_given_the_key_and_every_phase_that_asks_what_is_sealed(self):
        self.assertIn('| `SEALED_FILES` | this revision\'s | `app`, before the switch; `switch-back`; `rollback-app`; '
                      '`files-key` | ', self.text)
        architecture = (Path(install.__file__).resolve().parents[1] / 'ARCHITECTURE.md').read_text(encoding='utf-8')
        self.assertIn('mounts it into the web, the worker and its own one-shots that open stored files, and into nothing '
                      'else', ' '.join(architecture.split()))


class RowsPutBackTests(DatabaseTest):
    """The manual's command that puts the rows of the keys back from a newer dump, run as it is printed, with a docker
    that knows its two calls: pg_restore prints the two tables of the newer database as it does (PostgreSQL 17.11), and
    what psql is given is run on the test database."""

    def setUp(self):
        super().setUp()
        from django.test import override_settings
        from dictation import models as dm
        from dictation import recording_key
        from studio import file_crypto, models
        from tests import dictation_support as ds
        self.dm, self.models, self.ds = dm, models, ds
        self.file_crypto, self.recording_key = file_crypto, recording_key
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        for patcher in (mock.patch.dict(os.environ, {KEY['name']: base64.b64encode(os.urandom(32)).decode()}),
                        override_settings(ORIGINALS_DIR=self.folder / 'originals', STATE_DIR=self.folder,
                                          FILES_KEK_FILE='')):
            patcher.__enter__()
            self.addCleanup(patcher.__exit__, None, None, None)
        ManualTests.setUpClass()
        self.section = ManualTests.section(ManualTests, 'The key of the stored files')

    def practice(self):
        """(practice, dictation, what was sealed for each): a practice with a key, and a recording with one."""
        practice = self.ds.practice()
        dictation = self.ds.dictation(self.ds.owner(practice)[1])
        return practice, dictation, (self.file_crypto.seal(practice.pk, b'a file', 'a file'),
                                     self.recording_key.seal(practice.pk, dictation.pk, b'a sound', 'a sound'))

    def assertOpens(self, practice, dictation, sealed):
        self.assertEqual(self.file_crypto.open_sealed(practice.pk, sealed[0], 'a file'), b'a file')
        self.assertEqual(self.recording_key.open_sealed(practice.pk, dictation.pk, sealed[1], 'a sound'), b'a sound')

    def rows(self) -> tuple:
        """What stands in the two tables, but for a recording's row number."""
        return tuple([tuple(bytes(value) if isinstance(value, memoryview) else value for value in row)
                      for row in model.objects.order_by(first).values_list(first, *more)]
                     for model, first, more in (
                         (self.models.FileKey, 'workspace_id', ('pk', 'key_version', 'wrapped_key', 'created_at',
                                                                'destroyed_at')),
                         (self.dm.RecordingKey, 'dictation_id', ('wrapped_key', 'created_at'))))

    def sql(self, statement, *values):
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute(statement, values)
            self.assertNotEqual(cursor.rowcount, 0, statement)

    def printed(self) -> str:
        """The two tables as they stand, as pg_restore prints them out of a dump."""
        from django.db import connection
        text = "\\restrict 3hD8lk3Ysi\n\nSET client_encoding = 'UTF8';\n" \
               "SELECT pg_catalog.set_config('search_path', '', false);\n\n"
        with connection.cursor() as cursor:
            for table, columns in (('dictation_recordingkey', 'id, wrapped_key, created_at, dictation_id'),
                                   ('studio_filekey', 'id, workspace_id, key_version, wrapped_key, created_at, '
                                                      'destroyed_at')):
                with cursor.copy(f'COPY public.{table} ({columns}) TO STDOUT') as copy:
                    rows = b''.join(bytes(block) for block in copy).decode()
                text += f'--\n-- Data for Name: {table}; Type: TABLE DATA\n--\n\n' \
                        f'COPY public.{table} ({columns}) FROM stdin;\n{rows}\\.\n\n\n'
        return text + '\\unrestrict 3hD8lk3Ysi\n\n'

    def command(self, printed, status=0) -> tuple:
        """(its exit status, what psql is given) of the command, as the manual prints it."""
        [command] = [each for each in re.findall(r'```bash\n(.*?)```', self.section, re.DOTALL) if 'pg_restore' in each]
        (self.folder / 'newest.dump').write_bytes(b'the newest dump')
        (self.folder / 'printed').write_text(printed, encoding='utf-8')
        docker = self.folder / 'docker'
        docker.write_text(
            f'#!/bin/sh\ncase "$*" in\n"exec -i {install.DB_CONTAINER} pg_restore --data-only --table=studio_filekey '
            f'--table=dictation_recordingkey -f -") cmp -s - newest.dump && cat printed; exit {status};;\n'
            f'"exec -i {install.DB_CONTAINER} psql -U {install.DB_USER} -d {install.DB_NAME} -XAtq1 '
            '-v ON_ERROR_STOP=1 -f -") cat > given;;\n*) exit 64;;\nesac\n', encoding='utf-8')
        docker.chmod(0o700)
        done = subprocess.run(['bash', '-c', command], cwd=self.folder, capture_output=True, text=True,
                              env={**os.environ, 'PATH': f'{self.folder}:{os.environ["PATH"]}'})
        self.assertEqual(done.stdout + done.stderr, '')
        return done.returncode, (self.folder / 'given').read_text(encoding='utf-8')

    def put_back(self, printed) -> list:
        """What the command shows once psql, a session of its own in one transaction, has run what it is given."""
        from django.db import connection, transaction
        status, given = self.command(printed)
        self.assertEqual(status, 0)
        shown, statement, lines = [], '', iter(given.splitlines(keepends=True))
        with transaction.atomic(), connection.cursor() as cursor:
            for line in lines:
                if not statement and (not line.strip() or line.startswith(('--', '\\'))):
                    continue
                statement += line
                if not line.endswith(';\n'):
                    continue
                if statement.startswith('COPY '):
                    with cursor.copy(statement) as copy:
                        for row in iter(lines.__next__, '\\.\n'):
                            copy.write(row)
                else:
                    cursor.execute(statement)
                    shown += [row[0] for row in cursor.fetchall()] if cursor.description else []
                statement = ''
            cursor.execute('RESET search_path; DISCARD TEMP')
        self.assertEqual(statement, '')
        return [line for line in shown if line]  # an empty one: set_config's

    def test_what_is_missing_is_put_back_and_no_row_that_stands_is_written_over(self):
        from django.utils import timezone
        one, other = self.practice(), self.practice()
        over = self.ds.dictation(one[0].memberships.get())  # its sound is deleted after the dump
        self.recording_key.seal(one[0].pk, over.pk, b'a sound', 'a sound')
        whole = self.rows()
        # a practice and a dictation of the newer database that this one does not have
        self.models.FileKey.objects.create(workspace_id=uuid.uuid4(), wrapped_key=bytes(60))
        self.dm.RecordingKey.objects.create(dictation_id=uuid.uuid4(), wrapped_key=bytes(98))
        printed = self.printed()
        number = self.dm.RecordingKey.objects.get(dictation=one[1]).pk
        ours = 'select id from dictation_dictation where workspace_id = %s'
        self.sql(f'delete from dictation_recordingkey where dictation_id in ({ours}) '
                 'or dictation_id not in (select id from dictation_dictation)', one[0].pk)
        self.sql('delete from studio_filekey where workspace_id <> %s', other[0].pk)
        self.sql('update dictation_dictation set audio_deleted_at = %s where id = %s', timezone.now(), over.pk)
        # a recording that stands has the number of one that is gone; and the other practice's row is damaged
        self.sql('update dictation_recordingkey set id = %s where dictation_id = %s', number, other[1].pk)
        self.sql('update studio_filekey set wrapped_key = %s where workspace_id = %s', bytes(60), other[0].pk)
        with self.assertRaises(self.file_crypto.KeyUnavailable):
            self.assertOpens(*one)
        self.assertEqual(self.put_back(printed), ['practice keys put back: 1', 'recording keys put back: 1'])
        self.assertOpens(*one)
        keys, recordings = self.rows()
        self.assertEqual(recordings, [row for row in whole[1] if row[0] != over.pk])
        self.assertEqual([row for row in keys if row[0] == one[0].pk], [row for row in whole[0] if row[0] == one[0].pk])
        self.assertEqual([row[3] for row in keys if row[0] != one[0].pk], [bytes(60)])
        self.assertEqual(self.put_back(printed), ['practice keys put back: 0', 'recording keys put back: 0'])
        self.assertEqual(self.rows(), (keys, recordings))
        [delete] = re.findall(r'"(delete from studio_filekey [^"]+)"', self.section)  # the damaged row, as the manual says
        self.sql(delete.replace('<id>', str(other[0].pk)))
        self.assertEqual(self.put_back(printed), ['practice keys put back: 1', 'recording keys put back: 0'])
        self.assertOpens(*other)
        self.assertEqual(self.rows()[0], whole[0])

    def test_a_database_from_before_the_files_were_sealed_gets_every_row_a_destroyed_practices_too(self):
        from django.utils import timezone
        practices, gone = [self.practice() for _ in range(2)], self.ds.practice()
        self.models.FileKey.objects.create(workspace_id=gone.pk, wrapped_key=bytes(60), destroyed_at=timezone.now())
        whole, printed = self.rows(), self.printed()
        for table in ('studio_filekey', 'dictation_recordingkey'):
            self.sql(f'delete from {table}')
        self.assertEqual(self.put_back(printed), ['practice keys put back: 3', 'recording keys put back: 2'])
        self.assertEqual(self.rows(), whole)
        for practice in practices:
            self.assertOpens(*practice)
        for said in ('`practice keys put back: <n>` and `recording keys put back: <n>`; run again, both say `0`',
                     'Where the first run says `0` twice, the dump holds no key that is missing here: if step 6 still '
                     'says so of a file, first see whether a row that stands is damaged (below); if none is, the dump is '
                     'from before that file\'s key, and a newer one is taken.',
                     'Without those two lines it was an error, and nothing was changed, or it was interrupted, and is '
                     'run again.'):
            self.assertIn(said, ' '.join(self.section.split()))

    def test_a_practice_destroyed_since_the_dump_gets_no_key_back(self):
        """Its row of the ledger says so. That of a document of another practice destroys no key."""
        from studio.models import DisposalEvent
        kept, gone = self.practice(), self.practice()
        printed = self.printed()
        for table in ('studio_filekey', 'dictation_recordingkey'):
            self.sql(f'delete from {table}')
        for (practice, *_), scope in ((kept, DisposalEvent.DOCUMENT), (gone, DisposalEvent.WORKSPACE)):
            for stage in (DisposalEvent.PLANNED, DisposalEvent.COMMITTED):
                DisposalEvent.objects.create(stage=stage, scope=scope, workspace_id=practice.pk)
        DisposalEvent.objects.create(stage=DisposalEvent.PLANNED, scope=DisposalEvent.WORKSPACE, workspace_id=kept[0].pk)
        self.assertEqual(self.put_back(printed)[0], 'practice keys put back: 1')
        self.assertOpens(*kept)

    def test_a_recordings_damaged_key_is_put_back_by_the_id_that_the_act_names(self):
        made = self.practice()
        piece = self.dm.AudioSegment.objects.create(dictation=made[1], index=1, client_key=uuid.uuid4(), size=7,
                                                    sha256='0' * 64, stored_name='a sound')
        other, printed = self.practice(), self.printed()
        whole = self.rows()
        [delete] = re.findall(r'"(delete from dictation_recordingkey [^"]+)"', self.section)
        for named in (piece.pk, made[1].pk):
            with self.subTest(named):
                self.sql('update dictation_recordingkey set wrapped_key = %s where dictation_id = %s', bytes(98), made[1].pk)
                with self.assertRaises(self.file_crypto.KeyUnavailable):
                    self.assertOpens(*made)
                self.sql(delete.replace('<id>', str(named)))
                self.assertOpens(*other)
                self.assertEqual(self.put_back(printed), ['practice keys put back: 0', 'recording keys put back: 1'])
                self.assertEqual([row[1:] for row in self.rows()[1]], [row[1:] for row in whole[1]])
                self.assertOpens(*made)

    def test_a_row_is_deleted_only_where_the_act_says_that_no_key_opens_it_and_after_a_dump(self):
        """The words the manual goes by are the act's own."""
        from studio import sealing
        from studio.management.commands.seal_stored_files import PROBLEMS
        no_key, missing, failed = (PROBLEMS[each] for each in (sealing.NO_KEY, sealing.MISSING, sealing.FAILED))
        said = ' '.join(self.section.split())
        steps = [said.index(step) for step in (
            f'Step 6\'s command without `--write` then says of no file any more that `{no_key}`.',
            'Before the first row is deleted, take a dump of the database as it is, by step 7\'s command with `before.dump` in the '
            'place of `cptstudio.dump`, and keep it: it alone has the row again if that was good.',
            '"delete from studio_filekey',
            'Where step 6 says of all that is stored of one recording, and of nothing else of its practice, that '
            f'`{no_key}`, the damaged row is the recording\'s own. No row is deleted for a file that is `{missing}` or that '
            f'`{failed}`: neither says that a row is damaged.',
            'Where step 6 still says so of the same files afterwards, the row may have been good: the command puts it back '
            'from `before.dump`.', '"delete from dictation_recordingkey')]
        self.assertEqual(steps, sorted(steps))
        restore = ' '.join(ManualTests.section(ManualTests, 'Disposal, returns and the ledger (release 1, D1, D2)').split())
        for each in (f'must say of no file that `{no_key}`', f'Nor that it `{failed}`', f'`{missing}` is not the rows\' matter'):
            self.assertIn(each, restore)

    def test_a_good_row_that_was_deleted_comes_back_from_the_dump_taken_before_it(self):
        older, made = self.printed(), self.practice()
        before, whole = self.printed(), self.rows()
        [delete] = re.findall(r'"(delete from dictation_recordingkey [^"]+)"', self.section)
        self.sql(delete.replace('<id>', str(made[1].pk)))
        self.assertEqual(self.put_back(older), ['practice keys put back: 0', 'recording keys put back: 0'])
        with self.assertRaises(self.file_crypto.KeyUnavailable):
            self.assertOpens(*made)
        self.assertEqual(self.put_back(before), ['practice keys put back: 0', 'recording keys put back: 1'])
        self.assertEqual(self.rows(), whole)
        self.assertOpens(*made)

    def test_a_dump_that_does_not_read_to_its_end_puts_nothing_back(self):
        self.practice()
        status, given = self.command(self.printed()[:-200], status=1)
        self.assertNotEqual(status, 0)
        self.assertIn('COPY pg_temp.studio_filekey', given)
        self.assertNotIn('insert into', given)


if __name__ == '__main__':
    unittest.main()
