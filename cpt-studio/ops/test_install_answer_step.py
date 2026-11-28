"""Release 3, lane A, phase A2 (FEATURES-SPEC R3-11, 9.7 and R3-19's X7; D-F-43): the installer's side of the answer
step, run as `manage shell -c` runs it, on a disposable PostgreSQL with this tree's code (test_install_harness2's
DatabaseTest: skipped, never passed, without one), and the installer's reader of its answer:

  CLOSE_STAGES  an undo's close settles the document search's sends as it settles the coder's - studio.jobs.PURPOSES
                holds all four - and an answer run never decides how the closed round ends (studio.jobs'
                DECIDING_PURPOSES, through abandoned_outcome): a round whose two coder reads succeeded is cancelled for
                a Resume that reuses them, its answer run in flight recorded unknown;
  CODING_MADE   the declared note of every undo lists, ids only, the encounters whose latest round rests on a found
                answer (X7: its context names one, studio.jobs.found_named): release 2 shows no found answer and its
                approved report lists none; the note says how many (install.coding_note).

Synthetic data only: every encounter, round, run and value is made in the test.

Run from cpt-studio/:  python3 -B -m unittest discover -s ops -p 'test_install_answer_step.py' -v
"""
import sys
import unittest
import uuid
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install  # noqa: E402
from test_install import guard_host, release_host  # noqa: E402
from test_install_fable_scripts import CODE_NOTE, EARLIER_KINDS, FableRows  # noqa: E402
from test_install_harness2 import run_in_image  # noqa: E402

IMAGE = 'sha256:' + 'c' * 64


def setUpModule():
    guard_host()  # no test here reaches Docker, sudo, nginx or a live port (test_install)


def tearDownModule():
    release_host()


def found_context(*found_ids):
    """A round's context naming found answers as studio.jobs.context_snapshot writes them (FOUND_KEY entries)."""
    return {'service_date': None, 'insurance': 'unknown', 'answers': [],
            'found': [{'found_answer': str(ident), 'question': 'Was a biopsy taken?', 'reading': 'Two were taken.',
                       'quotes': [{'text': 'Biopsies x2.', 'page': 1}]} for ident in found_ids]}


class CloseSettlesTheAnswerRunsTests(FableRows):
    def test_an_answer_run_in_flight_is_settled_and_never_decides_the_closed_round(self):
        from studio import jobs, models
        encounter, round_ = self.coded('searching', state='running', codes=[{'code': '45380', 'status': 'needs_answer'}])
        job = self.code_job(encounter, round_, models.Job.RUNNING)
        self.coding_run(encounter, round_, purpose=jobs.READER)
        self.coding_run(encounter, round_, purpose=jobs.CHECKER)
        finder = self.coding_run(encounter, round_, purpose=jobs.ANSWER_FINDER, state='sending')
        reserved = self.coding_run(encounter, round_, purpose=jobs.ANSWER_CHECKER, state='reserved', sent=False)
        answer = self.close(EARLIER_KINDS)  # a switch-back to a worker that runs no coding job
        finder.refresh_from_db()
        reserved.refresh_from_db()
        round_.refresh_from_db()
        job.refresh_from_db()
        self.assertEqual((finder.state, finder.sent), (models.ProviderRun.UNKNOWN, True))  # never left sending
        self.assertEqual(reserved.state, models.ProviderRun.NOT_SENT)
        # the round's codes are the reader's and the checker's, both read: cancelled for a Resume that reuses them
        self.assertEqual(round_.state, models.CodingRound.CANCELLED)
        self.assertEqual((job.state, job.error), (models.Job.FAILED, CODE_NOTE))
        self.assertEqual((answer['runs_unknown'], answer['runs_not_sent'], answer['stopped'], answer['unknown']),
                         (1, 1, 1, 0))
        self.assertEqual(answer['rounds'], {'cancelled': 1, 'failed': 0})


class FoundRestingOnTheDatabaseTests(FableRows):
    def test_the_note_lists_the_encounters_whose_latest_round_rests_on_a_found_answer(self):
        from studio import models
        resting, first = self.coded('resting', codes=[{'code': '45380', 'status': 'ready'}])
        models.CodingRound.objects.filter(pk=first.pk).update(context=found_context(uuid.uuid4()))
        earlier, round_one = self.coded('earlier', codes=[{'code': '45380', 'status': 'ready'}])
        models.CodingRound.objects.filter(pk=round_one.pk).update(context=found_context(uuid.uuid4()))
        self.round(earlier, number=2, codes=[{'code': '45380', 'status': 'ready'}])  # its latest names none
        plain, _ = self.coded('plain', codes=[{'code': '45378', 'status': 'ready'}])
        answer = run_in_image(install.CODING_MADE, {})
        self.assertEqual(answer['found_resting'], [str(resting.pk)])
        self.assertEqual(sorted(answer['coding']['encounters']), sorted(str(e.pk) for e in (resting, earlier, plain)))
        with mock.patch.object(install, 'app_script', return_value=answer):
            note = install.coding_note(IMAGE, b'', 'a' * 40)
        self.assertEqual(note['found_resting'], [str(resting.pk)])
        self.assertIn('1 encounter ("found_resting") rests on a found answer in its latest round: the earlier revision '
                      'shows none of those found answers and its approved report lists none', note['note'])


class FoundRestingNoteTests(unittest.TestCase):
    GOOD = {'coding': {'encounters': ['e1', 'e2'], 'created': ['e1'], 'rounds': 3, 'answers': 0,
                       'decisions': {'approve': 0, 'reject': 0, 'revoke': 0}, 'approved': 0,
                       'exports': {'draft': 0, 'approved': 0}}}

    def note(self, answer):
        with mock.patch.object(install, 'app_script', return_value=answer):
            return install.coding_note(IMAGE, b'', 'a' * 40)

    def test_ids_and_a_count_only(self):
        note = self.note({**self.GOOD, 'found_resting': ['e1', 'e2']})
        self.assertEqual(note['found_resting'], ['e1', 'e2'])
        self.assertIn('2 encounters ("found_resting") rest on a found answer in their latest round', note['note'])
        none = self.note({**self.GOOD, 'found_resting': []})
        self.assertEqual(none['found_resting'], [])
        self.assertIn("no encounter's latest round rests on a found answer", none['note'])

    def test_a_list_that_does_not_say_what_it_read_is_said_so_and_never_stops_the_undo(self):
        for broken in (None, 'e1', ['e1', 'e1'], ['e9'], [''], [7]):
            with self.subTest(broken=broken):
                note = self.note({**self.GOOD, 'found_resting': broken})
                self.assertIsNone(note['found_resting'])
                self.assertIn(install.FOUND_RESTING_UNREAD, note['note'])
                self.assertEqual(note['encounters'], ['e1', 'e2'])  # the rest of the note stands
        with mock.patch.object(install, 'app_script', side_effect=install.InstallError('Counting failed (exit 1).')):
            failed = install.coding_note(IMAGE, b'', 'a' * 40)
        self.assertIsNone(failed['found_resting'])
        self.assertIn(install.FOUND_RESTING_UNREAD, failed['note'])

    def test_an_answer_without_the_key_is_a_stand_ins_and_adds_nothing(self):
        note = self.note(self.GOOD)
        self.assertNotIn('found_resting', note)
        self.assertNotIn('found answer', note['note'])


if __name__ == '__main__':
    unittest.main()
