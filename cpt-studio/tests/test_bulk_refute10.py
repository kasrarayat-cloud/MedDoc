"""The bulk upload's refutation 10 (the multi-lens workflow on 89699c9ab, repair 9's head: 0 HIGH, 4 MEDIUM, 12 LOW, none
refuted) and the lead's D643: the server's share, each test failing on 89699c9ab -
  R10S-2: the owner's one batch at a time until it finishes (D636) was checked on a new batch's first file alone, so a
          first batch's later files were taken while a second batch ran - two of one person's batches read at once, the
          first with no Stop offered. It is checked now on EVERY file of a batch, under intake's locks: a file of a batch
          is refused while another batch of the person's still runs (the simpler of the two rules the lead offered: the
          batch that runs takes its own files; any other waits until it has finished);
  R10S-4: API.md said a confirm takes 1 to 200 items; the server takes BULK_FILES_PER_BATCH (20).
R10S-1 has the installer's own module (ops/test_install_bulk_hazards.py); the card's and the page's findings are in
tests/frontend/bulk.test.cjs and, in real Chromium, tests/test_bulk_layout_browser.py. Synthetic notes; no worker runs a
job unless a test says so."""
import json
import threading
import uuid
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.db import connections
from django.test import TransactionTestCase

from studio import bulk, intake, models
from tests.support import bulk as b
from tests.support import rounds as r
from tests.test_bulk_limits import LimitCase, note

Encounter, Job = models.Encounter, models.Job
ROOT = Path(settings.BASE_DIR)
# the sentence, written out (a tree without it fails on what it says, not on a missing name)
EVERY_FILE = 'is still being read or coded, so no file of another batch can be uploaded until it has finished.'


class EveryFileTests(LimitCase):
    def waiting(self, batch, words='FIRST 1'):
        """A batch whose one file waits for a person's date: nothing of it is read or coded any more."""
        enc = self.made(words, batch)
        self.finish(batch)
        Encounter.objects.filter(pk=enc.pk).update(state=bulk.NEEDS_DATE)
        return enc

    def test_r10s_2_a_first_batch_s_later_files_are_refused_while_a_second_runs_with_a_true_sentence(self):
        first, second = uuid.uuid4(), uuid.uuid4()
        self.waiting(first)
        self.assertIsNone(bulk.running(self.reviewer), 'control: the first batch runs no more')
        self.made('SECOND 1', second)
        answers = [self.file(f'FIRST {i}', first) for i in range(2, 5)]
        self.assertEqual([answer.status_code for answer in answers], [409] * 3,
                         'a file of another batch was taken while a batch of the person\'s ran')
        body = answers[0].json()
        self.assertEqual((body['details']['bulk'], body['details']['batch']), ('batch_running', str(second)))
        self.assertTrue(body['error'].endswith(EVERY_FILE), body['error'])
        self.assertEqual(self.stored(first), 1, 'a refused file was stored')
        self.assertEqual([item['batch'] for item in bulk._batches(self.reviewer)], [str(second)],
                         'two of one person\'s batches run at once')
        # the batch that runs takes its own files; once it has finished, the first goes on
        self.assertEqual(self.file('SECOND 2', second).status_code, 201)
        self.finish(second)
        self.assertEqual(self.file('FIRST 5', first).status_code, 201)

    def test_through_the_api_one_person_never_has_two_batches_read_at_once(self):
        batches = [uuid.uuid4() for _ in range(3)]
        for n, batch in enumerate(batches):  # each started with one file and let finish, one after another (each allowed)
            self.waiting(batch, f'START {n}')
        later = [self.file(f'LATER {n}', batch).status_code for n, batch in enumerate(batches)]
        self.assertEqual(later, [201, 409, 409], 'the batches\' later files were all taken')
        self.assertEqual(len(bulk._batches(self.reviewer)), 1)


class EveryFileRaceTests(r.CustomerCase, TransactionTestCase):
    """A batch's later file and another batch's first file at the same moment, both past the view's own read: under the
    person's account lock exactly one is taken."""

    def test_r10s_2_a_later_file_and_another_batch_s_first_file_at_once_take_one(self):
        first, second = uuid.uuid4(), uuid.uuid4()
        client = self.client_for(self.reviewer)
        made = b.upload(client, note('FIRST 1'), batch=first, workspace=self.ws.pk)
        self.assertEqual(made.status_code, 201, made.content[:200])
        Job.objects.filter(encounter_id=made.json()['id']).update(state=Job.SUCCEEDED)  # the first runs no more
        barrier, out = threading.Barrier(2), [None, None]
        real = intake.create_encounter

        def both_in_intake(*args, **kwargs):
            barrier.wait(timeout=30)
            return real(*args, **kwargs)

        def post(index, batch):
            try:
                out[index] = b.upload(self.client_for(self.reviewer), note(f'TAB {index}'), batch=batch,
                                      workspace=self.ws.pk).status_code
            except Exception as exc:  # noqa: BLE001 - reported as the result
                out[index] = repr(exc)
            finally:
                connections.close_all()
        with mock.patch.object(intake, 'create_encounter', side_effect=both_in_intake):
            threads = [threading.Thread(target=post, args=(0, first)), threading.Thread(target=post, args=(1, second))]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join(timeout=120)
        self.assertEqual(sorted(out, key=str), [201, 409], out)
        self.assertEqual(len(bulk._batches(self.reviewer)), 1, 'two of one person\'s batches run at once')


class ApiDocumentTests(LimitCase):
    def test_r10s_4_the_api_s_confirm_limit_is_the_setting(self):
        text = (ROOT / 'API.md').read_text(encoding='utf-8')
        self.assertNotIn('(1 to 200,', text)
        self.assertIn('(1 to `BULK_FILES_PER_BATCH` - 20 -, each id and batch once)', text)
        items = {'items': [{'id': str(uuid.uuid4()), 'leave_out': True} for _ in range(settings.BULK_FILES_PER_BATCH + 1)]}
        answer = self.client.post('/api/bulk/dates', data=json.dumps(items), content_type='application/json')
        self.assertEqual(answer.status_code, 400)
