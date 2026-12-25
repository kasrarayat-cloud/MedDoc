"""The first minutes of the release that seals (F1): a site on which nothing is sealed yet, and no practice has a key
of its own, taken over while it works.

One run through them, every act by the route, the stage or the command that does it:
1. a practice's first upload, first report, first signature and first piece of a recording at the same moment: one key
   is made, all four are stored sealed, and none of the four acts fails;
2. the act that seals what was stored before, beside members who go on working and a worker that codes and transcribes;
3. a disposal planned before that act: refused as stale, planned again and done, and nobody else's file goes with it;
4. the way back to a release that reads sealed files and seals none: it codes a document that stands sealed, and joins
   a recording of which one piece is sealed and the next is not.

All the while two web processes open every file that a row of the site names, over and over, each compared with its
record: one of this release, and one of the release before it, which serves on while this one takes over and serves
again after a way back.

Synthetic data only; the key is made here and lives in the test's environment."""
from __future__ import annotations

import hashlib
import io
import json
import os
import signal
import tempfile
import threading
import time
import traceback
import uuid
from collections import Counter
from contextlib import suppress
from pathlib import Path
from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db import connection
from django.test import TransactionTestCase, override_settings

from dictation import audio_store, recording_key, worker
from dictation import models as dm
from dictation.speech import client as speech_client
from dictation.speech import fake
from studio import customer, disposal, exports, file_crypto, jobs, models, sealing, storage
from studio.fable import client as fable_client
from tests import dictation_speech_support as speech
from tests import dictation_support as ds
from tests.support import coding as f
from tests.support import rounds as r
from tests.test_dictation_review import NAME, ReviewCase
from tests.test_disposal import installer_idle
from tests.test_sealed_files import Sealing

DOCUMENTS, REPORTS = 245, 22  # what the live site held, all of it plain, when this release was made
BY, APPROVED_BY = 'Synthetic Operator', 'Synthetic Approver'
ON, BEFORE = 'on', 'off'  # what the switch says in this release, and in the release before it
PATIENCE = 120  # seconds any one step may take on a slow machine


class Beside:
    """``work`` in a process of its own beside the test's, as a web's, the worker's or a one-shot's is; ``switch`` is
    what its release's says."""

    def __init__(self, work, switch=ON):
        answer, says = os.pipe()
        self.pid = os.fork()
        if self.pid == 0:
            try:
                self.parents, connection.connection = connection.connection, None  # neither used nor closed over there
                with override_settings(FILES_ENCRYPTION=switch):
                    said = {'done': work()}
            except BaseException:  # noqa: BLE001 - told to the test, and the process ends here whatever it is
                said = {'failed': traceback.format_exc()}
            with suppress(OSError):
                os.write(says, json.dumps(said).encode('utf-8'))
            os._exit(0)
        os.close(says)
        self.answer, self.words = os.fdopen(answer, 'rb'), None

    def said(self, *, wait=True) -> dict | None:
        """{'done': what ``work`` returned}, or {'failed': its traceback}, once the process has ended; None while it has
        not, where the caller does not ``wait``."""
        if self.pid is not None and os.waitpid(self.pid, 0 if wait else os.WNOHANG)[0]:
            self.pid = None
            with self.answer:
                self.words = json.loads(self.answer.read() or b'{"failed": "it ended without a word"}')
        return self.words

    def tell(self, number):
        if self.pid is not None:
            os.kill(self.pid, number)


def stored_files() -> list:
    """[(what it is, the row that names it, how the app reads it)] of every stored file of the site. Each reader
    compares what it opened with the recorded sha256."""
    return [
        *(('original', row, lambda row=row: storage.read_own_original(row.encounter.workspace_id, row))
          for row in models.SourceFile.objects.select_related('encounter')),
        *(('report', row, lambda row=row: exports.stored_bytes(row.encounter.workspace_id, row))
          for row in models.ExportArtifact.objects.select_related('encounter')),
        *(('signed file', row, lambda row=row: customer.signed_file(row.signature, row.fmt))
          for row in dm.NoteFile.objects.select_related('signature__dictation')),
        *(('piece', row, lambda row=row: audio_store.read_segment(row.dictation, row.stored_name, row.sha256))
          for row in dm.AudioSegment.objects.filter(removed_at=None).select_related('dictation')),
        *(('recording', row, lambda row=row: audio_store.read_wav(row, row.wav_name, row.wav_sha256))
          for row in dm.Dictation.objects.exclude(wav_name=''))]


def went(row) -> bool:
    """Whether ``row`` names no file any more: a disposal took it, or the pieces of a recording were joined."""
    for _ in range(50):  # the file goes a moment before, or after, its row says so
        now = type(row).objects.filter(pk=row.pk).values().first()
        if now is None or now.get('removed_at') is not None:
            return True
        time.sleep(0.1)
    return False


@override_settings(DICTATION='on', SYNTHETIC_ONLY=True, BILLING='record')
class FirstMinutesTests(Sealing, TransactionTestCase):
    switch = BEFORE
    in_review, detail, review = ReviewCase.in_review, ReviewCase.detail, ReviewCase.review
    drawn, post, sign = ReviewCase.drawn, ReviewCase.post, ReviewCase.sign

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.notes, state = Path(folder.name, 'notes'), Path(folder.name, 'state')
        self.notes.mkdir()
        override = override_settings(STATE_DIR=state, ORIGINALS_DIR=state / 'originals')
        override.enable()
        self.addCleanup(override.disable)
        super().setUp()
        self.practice = ds.practice('Synthetic practice')
        self.user, self.membership = ds.reviewer(self.practice, name_to_print=NAME)
        self.client = ds.doctor_client(self.user)
        self.webs, self.closing, self.processes = {}, self.notes / 'closing', []
        self.addCleanup(self.end_processes)

    # --- the site ---------------------------------------------------------------------------------------------------

    def documents(self, practice, user, count) -> list:
        """``count`` coded documents of the practice, each of another file."""
        made = []
        for index in range(count):
            encounter = f.encounter(practice, user, title=f'Synthetic note {index}', service_date='2026-11-02',
                                    insurance='medicare')
            f.upload(encounter, user, data=self.pdf())
            r.write_round(encounter, codes=[r.row('45385', 'ready')])
            made.append(encounter)
        return made

    @staticmethod
    def pdf() -> bytes:
        return f.PDF_BYTES + b'% ' + uuid.uuid4().hex.encode('ascii') + b'\n'

    def beside(self, work, switch=ON) -> Beside:
        self.processes.append(Beside(work, switch))
        return self.processes[-1]

    def end_processes(self):
        for process in self.processes:
            process.tell(signal.SIGKILL)
            process.said()

    # --- the web processes ------------------------------------------------------------------------------------------

    def web(self, switch):
        """A web process of a release: one pass over every stored file after another until the site closes, and the
        newest of each kind by its address, as a member asks for it."""
        passes = self.notes / f'web-{switch}'
        passes.touch()

        def serve():
            client = ds.doctor_client(self.user)
            while not self.closing.exists():
                opened, refused = Counter(), []
                for what, row, read in stored_files():
                    try:
                        read()
                        opened[what] += 1
                    except Exception as failed:  # noqa: BLE001 - told to the test
                        if not went(row):
                            refused.append([what, str(row.pk), f'{type(failed).__name__}: {failed}'])
                for address, sha256 in self.addresses():
                    answer = client.get(address)
                    if (answer.status_code, hashlib.sha256(answer.content).hexdigest()) != (200, sha256):
                        refused.append([address, answer.status_code, answer.content.decode('utf-8', 'replace')[:300]])
                with passes.open('a', encoding='utf-8') as log:
                    log.write(json.dumps({'opened': opened, 'refused': refused}) + '\n')
        self.webs[switch] = (self.beside(serve, switch), passes)

    def addresses(self):
        original = models.SourceFile.objects.filter(encounter__workspace=self.practice).latest('uploaded_at')
        report = models.ExportArtifact.objects.filter(encounter__workspace=self.practice).latest('created_at')
        signed = dm.NoteFile.objects.filter(fmt='pdf').latest('signature__signed_at')
        return ((f'/api/encounters/{original.encounter_id}/original', original.sha256),
                (f'/api/reports/{report.pk}/download', report.sha256),
                (f'/signed/{signed.signature.dictation_id}/pdf', signed.sha256))

    def passes(self, log) -> list:
        return [json.loads(line) for line in log.read_text(encoding='utf-8').split('\n')[:-1]]

    def assertEveryFileOpens(self):
        """In both releases' webs: every stored file in a whole pass begun from here on, and in every pass before it."""
        expected = Counter(what for what, _, _ in stored_files())
        before = {switch: len(self.passes(log)) for switch, (_, log) in self.webs.items()}
        for switch, (_, log) in self.webs.items():
            self.until(lambda log=log, switch=switch: len(self.passes(log)) >= before[switch] + 2,
                       f'the web whose switch says {switch!r} stands still')
            self.assertEqual([found['refused'] for found in self.passes(log) if found['refused']], [], switch)
            self.assertEqual(Counter(self.passes(log)[-1]['opened']), expected, switch)

    # --- the worker -------------------------------------------------------------------------------------------------

    def worker(self, switch) -> Beside:
        """The worker of a release: `manage.py run_worker` with its threads, a coder and a speech service that answer at
        once, and its loops looking more often than they do."""
        start = worker.start

        def run():
            coder = f.FakeCoder(reader=f.succeeded(r.reader_message(r.READER)),
                                checker=f.succeeded(r.checker_message(r.CHECKER)))
            with mock.patch.object(fable_client, 'coder', return_value=coder), \
                    mock.patch.object(speech_client, 'engine', return_value=fake.FakeTransport()), \
                    mock.patch.object(worker, 'start', lambda stopping, **more: start(
                        stopping, tick_seconds=0.2, poll_seconds=0.05, start_delay=0, **more)):
                call_command('run_worker', poll_seconds=0.05, stdout=io.StringIO())
        return self.beside(run, switch)

    def assertEnds(self, process):
        """The worker told to stop, as docker stop tells it, ends well."""
        process.tell(signal.SIGTERM)
        self.assertEqual(process.said(), {'done': None})

    def coded(self, answer) -> models.Encounter:
        """The document of an upload's ``answer`` once the worker has coded it."""
        encounter = models.Encounter.objects.get(pk=answer.json()['id'])
        self.until(lambda: encounter.rounds.filter(state=models.CodingRound.DONE).exists(), 'a document was not coded')
        return encounter

    def transcribed(self, dictation):
        self.until(lambda: dm.Dictation.objects.filter(pk=dictation.pk, state=dm.Dictation.TRANSCRIBED).exists(),
                   'a recording was not transcribed')
        dictation.refresh_from_db()

    def until(self, done, otherwise):
        """Wait for it; a process that has failed meanwhile says so at once."""
        deadline = time.monotonic() + PATIENCE
        while not done():
            for process in self.processes:
                if 'failed' in (process.said(wait=False) or {}):
                    self.fail(f'{otherwise}: {process.words["failed"]}')
            if time.monotonic() > deadline:
                self.fail(otherwise)
            time.sleep(0.05)

    # --- what the members do ----------------------------------------------------------------------------------------

    def upload(self, client=None):
        return (client or self.client).post('/api/encounters', {
            'file': SimpleUploadedFile('synthetic.pdf', self.pdf()), 'synthetic_attestation': 'yes',
            'service_date': '2026-11-02', 'insurance': 'medicare'})

    def report(self, encounter, client=None):
        return (client or self.client).post(f'/api/encounters/{encounter.pk}/reports', json.dumps(
            {'kind': 'draft', 'fmt': 'pdf', 'round': 1}), content_type='application/json')

    def piece(self, dictation, index, client=None):
        return (client or self.client).post(
            f'/api/dictations/{dictation.pk}/segments', speech.pcm(16_000), content_type='application/octet-stream',
            HTTP_X_DICTATION_SEGMENT=str(index), HTTP_X_DICTATION_KEY=str(uuid.uuid4()),
            HTTP_X_DICTATION_START=str(dictation.client_key))

    def about_to_sign(self):
        """The signature of a note that stands on the doctor's page, all but the send."""
        dictation = self.in_review()
        shown, drawn = self.review(dictation)['shown_sha256'], self.drawn(dictation)
        return lambda: self.sign(dictation, shown, **drawn)

    def finish(self, dictation):
        rows = dm.AudioSegment.objects.filter(dictation=dictation)
        return self.client.post(f'/api/dictations/{dictation.pk}/finish', json.dumps(
            {'segment_count': rows.count(), 'byte_total': sum(rows.values_list('size', flat=True))}),
            content_type='application/json', HTTP_X_DICTATION_CAPTURE='0,0',
            HTTP_X_DICTATION_START=str(dictation.client_key))

    def at_the_same_moment(self, acts) -> dict:
        """{what: its answer} of ``acts``, each on a connection of its own, and each held at the making of the
        practice's key until all of them have found that there is none."""
        found_none, made, answers = threading.Barrier(len(acts)), [], {}
        make = models.FileKey.objects.get_or_create

        def together(**key):
            found_none.wait(PATIENCE)
            made.append(make(**key))
            return made[-1]

        def run(what, act):
            try:
                answers[what] = act()
            except Exception:  # noqa: BLE001 - told by the assertion on the answers
                answers[what] = traceback.format_exc()
            finally:
                connection.close()
        threads = [threading.Thread(target=run, args=item) for item in acts.items()]
        with mock.patch.object(models.FileKey.objects, 'get_or_create', together):
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join(PATIENCE)
        self.assertEqual(sorted(new for _, new in made), [False] * (len(acts) - 1) + [True], answers)
        return answers

    # --- what stands sealed -----------------------------------------------------------------------------------------

    def sealed(self) -> Counter:
        """{(what it is, whether it is stored sealed): files}, told by the stored bytes themselves."""
        found = Counter()
        for what, row, _ in stored_files():
            if what == 'original':
                blob = storage.stored_path(row.storage_name).read_bytes()
            elif what == 'report':
                blob = bytes(row.content)
            else:
                dictation = row if what == 'recording' else row.signature.dictation if what == 'signed file' else \
                    row.dictation
                name = row.wav_name if what == 'recording' else row.stored_name
                blob = (audio_store.practice_folder(dictation.workspace_id) / str(dictation.pk) / name).read_bytes()
            found[what, file_crypto.is_sealed(blob) or recording_key.is_sealed(blob)] += 1
        return found

    def plain(self) -> dict:
        return {what: count for (what, sealed), count in self.sealed().items() if not sealed}

    @staticmethod
    def seal_stored_files() -> str:
        said = io.StringIO()
        call_command('seal_stored_files', '--write', '--by', BY, stdout=said)
        return said.getvalue()

    def test_every_file_opens_at_every_moment(self):
        # the site as the release before left it: three practices, every file plain, and no key of any practice
        mine = self.documents(self.practice, self.user, 180)
        others = [ds.owner(ds.practice())[1] for _ in range(2)]
        neighbours = self.documents(others[0].workspace, others[0].user, 50)
        leaving = self.documents(others[1].workspace, others[1].user, DOCUMENTS - 230)
        for encounter in (*mine[:16], *neighbours[:4], *leaving[:2]):
            exports.create(encounter, encounter.created_by, 'draft', 'pdf', round_number=1)
        self.assertEqual(self.about_to_sign()().status_code, 200)
        signature, later = self.about_to_sign(), self.about_to_sign()
        self.assertEqual(self.sealed(), {('original', False): DOCUMENTS, ('report', False): REPORTS,
                                         ('signed file', False): 2})
        leaves = others[1].workspace
        disposal.close(leaves.pk, by=BY, reason='Synthetic: the practice ended its contract.')
        planned = self.plan(leaves)
        self.web(BEFORE)  # it serves on while this release takes over
        self.web(ON)
        self.assertEveryFileOpens()

        # 1. this release's worker runs and its web is given the address: four first files at the same moment
        self.turn(ON)
        coder = self.worker(ON)
        spoken = ds.dictation(self.membership, state=dm.Dictation.RECORDING)
        clients = [ds.doctor_client(self.user) for _ in range(3)]
        answers = self.at_the_same_moment({
            'upload': lambda: self.upload(clients[0]), 'report': lambda: self.report(mine[20], clients[1]),
            'signature': signature, 'piece': lambda: self.piece(spoken, 1, clients[2])})
        self.assertEqual({what: getattr(answer, 'status_code', answer) for what, answer in answers.items()},
                         {'upload': 201, 'report': 201, 'signature': 200, 'piece': 201})
        self.assertEqual(models.FileKey.objects.get().workspace_id, self.practice.pk)
        self.coded(answers['upload'])
        self.assertEqual(self.sealed(), {
            ('original', False): DOCUMENTS, ('report', False): REPORTS, ('signed file', False): 2,
            ('original', True): 1, ('report', True): 1, ('signed file', True): 2, ('piece', True): 1})
        self.assertEveryFileOpens()

        # 2. what was stored before is sealed, while the members and the worker go on
        act = self.beside(self.seal_stored_files)
        for index in range(2, 6):
            uploaded = self.upload()
            self.assertEqual((uploaded.status_code, self.report(mine[20 + index]).status_code,
                              self.piece(spoken, index).status_code), (201, 201, 201))
        self.assertEqual(self.finish(spoken).status_code, 200)
        self.transcribed(spoken)
        self.assertIn(f'Sealed now: {DOCUMENTS + REPORTS + 2} (originals {DOCUMENTS}, converted PDFs 0, reports '
                      f'{REPORTS}, recording segments 0, recordings 0, signed files 2).',
                      act.said().get('done', act.words))
        self.coded(uploaded)
        self.assertEqual(self.plain(), {})
        self.assertEqual({key.workspace_id for key in models.FileKey.objects.all()},
                         {self.practice.pk, *(membership.workspace_id for membership in others)})
        self.assertEveryFileOpens()

        # 3. the disposal planned before the act: its plan names every file as it lay then
        with self.assertRaisesRegex(disposal.Refused, 'stale'):
            self.execute(planned)
        self.assertEveryFileOpens()
        self.execute(self.plan(leaves))
        self.assertFalse(models.SourceFile.objects.filter(encounter__workspace=leaves).exists())
        self.assertFalse(storage.workspace_folder(leaves.pk).exists())
        self.assertEqual([key.workspace_id for key in models.FileKey.objects.exclude(destroyed_at=None)], [leaves.pk])
        self.assertEveryFileOpens()

        # 4. the way back: this worker stops first, and what its web still takes stands sealed and waits; then the
        # release before serves again, its worker beside it, and seals none of what it stores
        self.assertEnds(coder)
        waiting, spoken = self.upload(), ds.dictation(self.membership, state=dm.Dictation.RECORDING)
        self.assertEqual((waiting.status_code, self.piece(spoken, 1).status_code, self.plain()), (201, 201, {}))
        self.turn(BEFORE)
        coder = self.worker(BEFORE)
        self.coded(waiting)
        self.assertEqual((self.piece(spoken, 2).status_code, self.plain()), (201, {'piece': 1}))
        self.assertEqual(self.finish(spoken).status_code, 200)
        self.transcribed(spoken)
        self.coded(self.upload())
        self.assertEqual((self.report(mine[30]).status_code, later().status_code), (201, 200))
        self.assertEqual(self.plain(), {'original': 1, 'report': 1, 'signed file': 2, 'recording': 1})
        self.assertEveryFileOpens()
        self.assertEnds(coder)
        self.closing.touch()
        self.assertEqual([process.said() for process, _ in self.webs.values()], [{'done': None}, {'done': None}])

        # and when a release that seals is installed again, the act has what was stored meanwhile alone to seal
        self.turn(ON)
        found = sealing.run().counts
        self.assertEqual({kind: found[kind, outcome] for kind, outcome in found if outcome == sealing.PLAIN},
                         {'original': 1, 'report': 1, 'note': 2, 'recording': 1})

    def plan(self, practice):
        return disposal.plan(disposal.workspace_scope(practice.pk), by=BY, reason='Synthetic: destroyed on request.')

    def execute(self, plan):
        with installer_idle():
            return disposal.execute(plan.pk, by=BY, approved_by=APPROVED_BY, authorization_ref='synthetic@0000000')
