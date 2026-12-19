"""The merge of main's release 4.2 (a9ccfd92: release 4.1's specialty check, D572, and Dictation Studio) into the bulk
upload: where the two sides meet, which neither side's own tests could reach (the bulk upload's merge record, MERGE.md).

- D572's build specification (DESIGN.md 9.3) names the integration test the bulk upload's merge adds: a batch file whose
  round 1 the specialty check stops shows "Other specialty?" in its batch's list, is never charged, and its hold ends -
  and, under the owner's one batch at a time a person (D636), a stopped file is no batch work left. Billing's settle runs
  on its commit (state.refresh registers it with transaction.on_commit), so the test runs each commit's callbacks as
  production's commits do and reads what the settle writes - one $0 not-charged row, then one charge only once Code it's
  round is coded (REFUTE-12's R12-MERGE-1: inside a TestCase nothing commits, so "never charged" was read before any
  settle had run, and a billing that charged the stopped round passed it).
- operator.RUN_LABELS: both sides defined it and git's merge kept both definitions; the later one, main's, replaced the
  first at import, so every date read would have been labelled by its raw purpose. One map holds all three sides'.
- spend: SPENDING_PURPOSES holds both sides' purposes, and the average document cost counts a document once it has a
  run that is not a date read - a document the specialty check stopped (its reads alone) as main counts it, and never a
  document with date reads alone (the bulk upload's R3-DATE-8).
Synthetic data only; every send is a fake's, nothing reaches the network."""
import ast
import uuid
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone

from studio import billing, bulk, dates, jobs, models, operator, spend, state
from studio.fable import client as fable_client
from studio.fable import specialty as fable_specialty
from tests.support import bulk as b
from tests.support import coding as f
from tests.support import rounds as r
from tests.test_bulk_flow import SEEN_US, agreeing_coder

ROOT = Path(__file__).resolve().parents[1]
Round, Run = models.CodingRound, models.ProviderRun
PLAIN_STATIC = {**settings.STORAGES, 'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}}
KNEE = 'right total knee arthroplasty, cemented'
# a labelled operative note of another specialty's care: its date settles with no person (reads A and B agree on DOS)
KNEE_NOTE = b.note('OPERATIVE REPORT (synthetic)', 'Patient DOB: 01/02/1960', f'DOS: {SEEN_US}',
                   f'Procedure: {KNEE}.', 'Findings: tricompartmental osteoarthritis (synthetic).')


def other(cited=True):
    """A check read naming Orthopedic Surgery on the note's own words (tests/test_specialty_check.py's ``other``)."""
    return f.succeeded(f.specialty_message('other', other=f.ORTHOPEDICS, quote=KNEE, page=1,
                                           cite=KNEE if cited else None))


@override_settings(BILLING='enforce', SPECIALTY_CHECK='on', STORAGES=PLAIN_STATIC)
class StoppedBatchFileTests(r.CustomerCase, TestCase):
    """A funded gastroenterology practice (a specialty the check reads against) and a reviewer who uploads one batch;
    the real one batch at a time a person (D636: bulk.running, never patched here)."""

    def setUp(self):
        super().setUp()
        self.ws = f.workspace('Synthetic digestive care', slug=f.GI)
        self.reviewer = f.member(self.ws)
        self.client = self.client_for(self.reviewer)
        patcher = mock.patch.object(jobs, 'REQUEUE_SECONDS', 0)
        patcher.start()
        self.addCleanup(patcher.stop)
        account = billing.account_for(self.ws, create=True)  # $40 paid: $80 available, ten documents at $8
        billing.record_payment(account, amount_cents=4000, paid_by=billing.CHECK, reference='Check 1001',
                               received_on=timezone.now().date(), requested_by='Dr Synthetic, by phone',
                               by=f.user('synthetic-billing-operator'), nonce=str(uuid.uuid4()))

    def held(self):
        return billing.figures(billing.account_for(self.ws)).held_cents

    def run_stage(self, kind):
        job = jobs.claim_next()
        self.assertIsNotNone(job, 'no job was queued')
        self.assertEqual(job.kind, kind)
        with self.captureOnCommitCallbacks(execute=True):  # the stage's commit: billing's settle runs
            return jobs.run_job(job)

    def ledger(self, enc):
        return list(models.LedgerEntry.objects.filter(encounter=enc).order_by('created_at', 'pk')
                    .values_list('kind', 'amount_cents', 'reason', 'round_number', 'idem_key'))

    def test_a_batch_file_whose_round_1_is_stopped_shows_other_specialty_is_never_charged_and_its_hold_ends(self):
        batch = uuid.uuid4()
        with self.captureOnCommitCallbacks(execute=True):  # the upload's commit
            response = b.upload(self.client, KNEE_NOTE, batch=batch, workspace=self.ws.pk)
        self.assertEqual(response.status_code, 201, response.content[:300])
        enc = models.Encounter.objects.get(pk=response.json()['id'])
        self.assertEqual((enc.state, self.held()), (bulk.READING, 800))  # held from its upload, with no round yet
        self.use(agreeing_coder())
        self.run_stage(jobs.DATE)  # its date read: reads A and B agree, so round 1 is queued with no person
        self.assertEqual((state.latest_round(enc).state, self.held()), (Round.QUEUED, 800))  # the hold runs on into it
        self.assertIsNotNone(bulk.running(self.reviewer), 'its batch is read and coded until round 1 ends')
        # round 1: the check's two reads name Orthopedic Surgery on the note's own words - stopped before the coder
        fake = self.use(f.FakeCoder(specialty_text=other(), specialty_pages=other(cited=False)))
        self.run_stage(jobs.CODE)
        self.assertEqual(fake.roles(), [f.SPECIALTY_TEXT_ROLE, f.SPECIALTY_PAGES_ROLE], 'no coder send')
        round_ = state.latest_round(enc)
        self.assertEqual((round_.number, round_.state, round_.failure_kind), (1, Round.FAILED, state.SPECIALTY_STOP))
        enc.refresh_from_db()
        self.assertEqual(enc.state, state.OTHER_SPECIALTY)
        # its batch's list names it as every other list does
        listed = self.client.get(f'/api/bulk?batch={batch}')
        self.assertEqual(listed.status_code, 200, listed.content[:300])
        row = next(item for item in listed.json()['documents'] if item['id'] == str(enc.pk))
        self.assertEqual((row['state'], row['state_label']), (state.OTHER_SPECIALTY, 'Other specialty?'))
        # never charged, and its hold ended: the settle wrote one $0 row for the failed round, and the sweep (billing's
        # safety net) changes nothing
        stopped = [(billing.NOT_CHARGED, 0, billing.FAILED_ENDING, 1, f'nocharge:{enc.pk}:1:failed')]
        self.assertEqual((self.ledger(enc), self.held()), (stopped, 0))
        with self.captureOnCommitCallbacks(execute=True):
            billing.sweep()
        self.assertEqual((self.ledger(enc), self.held()), (stopped, 0))
        # no batch work is left: the person may start the next batch (D636)
        self.assertIsNone(bulk.running(self.reviewer))
        # Code it (D572): the practice codes it after all - held again from that round, charged once it is coded
        with self.captureOnCommitCallbacks(execute=True):
            code_it = self.client.post(f'/api/encounters/{enc.pk}/retry', data='{}', content_type='application/json')
        self.assertEqual(code_it.status_code, 201, code_it.content[:300])
        self.assertEqual((self.ledger(enc), self.held()), (stopped, 800))
        self.use(f.FakeCoder(reader=f.succeeded(r.reader_message(r.READER)), checker=f.succeeded(r.checker_message(r.CHECKER))))
        self.run_stage(jobs.CODE)
        self.assertEqual((state.latest_round(enc).number, state.latest_round(enc).state), (2, Round.DONE))
        self.assertEqual((self.ledger(enc), self.held()),
                         (stopped + [(billing.DOCUMENT_CHARGE, -800, '', 2, f'charge:{enc.pk}')], 0))


class RunLabelsTests(SimpleTestCase):
    def test_one_map_names_the_coders_the_date_reads_and_the_specialty_checks_runs(self):
        # release 4.6 (R46-7): and the run a token count the account refused leaves (the standing hold's run)
        # release 4.7 (R47-5): and the quote check's one
        self.assertEqual(operator.RUN_LABELS, {**jobs.PURPOSE_LABELS,
                                               dates.DATE_READER: 'Date of service read (the text)',
                                               dates.DATE_VIEWER: 'Date of service read (the pages as printed)',
                                               dates.DATE_REFEREE: 'Date of service referee',
                                               **fable_specialty.RUN_LABELS,
                                               jobs.COUNT_REFUSED: 'Token count refused',
                                               'quote_check': 'Quote check (page images)'})
        tree = ast.parse((ROOT / 'studio' / 'operator.py').read_text(encoding='utf-8'))
        defined = [node for node in tree.body if isinstance(node, ast.Assign)
                   and any(isinstance(target, ast.Name) and target.id == 'RUN_LABELS' for target in node.targets)]
        self.assertEqual(len(defined), 1, 'one definition: a second replaces the first at import')


class SpendingTests(r.CustomerCase, TestCase):
    def test_both_sides_runs_are_spending(self):
        # release 4.7 (R47-5): the quote check's run counts on the Spending page, as the specialty check's do
        self.assertEqual(spend.SPENDING_PURPOSES, jobs.PURPOSES + dates.PURPOSES + fable_specialty.PURPOSES
                         + ('quote_check',))

    def test_the_average_counts_a_document_the_check_stopped_and_never_one_with_date_reads_alone(self):
        now = timezone.now()

        def document(title):
            enc = f.encounter(self.ws, self.reviewer, title=title)
            f.paste(enc, self.reviewer)
            enc.refresh_from_db()
            return enc

        def run(enc, purpose, output_tokens):
            return Run.objects.create(encounter=enc, revision=enc.current_revision, provider='anthropic',
                                      adapter_version='x', request_body={}, contexts=[], state=Run.SUCCEEDED, sent=True,
                                      purpose=purpose, endpoint=fable_client.ENDPOINT, started_at=now,
                                      usage={'input_tokens': 2_000, 'output_tokens': output_tokens})
        stopped, dated = document('Stopped (synthetic)'), document('Dated (synthetic)')
        coded = document('Coded (synthetic)')
        runs = {stopped: [run(stopped, fable_specialty.TEXT, 900), run(stopped, fable_specialty.PAGES, 700)],
                dated: [run(dated, dates.DATE_READER, 1_000), run(dated, dates.DATE_VIEWER, 1_000)],
                coded: [run(coded, dates.DATE_READER, 1_000), run(coded, jobs.READER, 40_000)]}
        for item in runs[dated]:
            self.assertIsNotNone(spend.run_spend(item)[0], 'priced, so only the rule can leave it out')
        expected = sorted(sum((spend.run_spend(item)[0] for item in runs[enc]), start=0) for enc in (stopped, coded))
        self.assertEqual(sorted(spend.document_costs(30)), expected)
