"""The bulk upload's refutation 9 (the multi-lens workflow on 957d0915a, repair 8's head: 0 HIGH, 5 MEDIUM, 14 LOW, none
refuted) and the lead's D637: the server's LOWs, each failing on 957d0915a - R9-CARD-3 and R9S-4 (a closed practice's
waiting file offered a read again every press of which was refused 'closed'), R9-CARD-7 (a date the readings settled,
whose coding could not start, said "could not be read") and R9S-5 (a Stop of another person's batch recorded in every
practice where the stopper reviews). R9S-2 (the client contract's build) has its own module, tests/test_bulk_contract.py,
R9S-3 (the switch-back's hazards) the installer's, ops/test_install_bulk_hazards.py; the page's and the card's findings
are in tests/frontend/bulk.test.cjs and, in real Chromium, tests/test_bulk_layout_browser.py.

Synthetic notes drawn with reportlab; nothing reaches the network."""
import uuid

from django.utils import timezone

from studio import bulk, models
from tests.support import bulk as b
from tests.support import coding as f
from tests.test_bulk_refute8 import CardCase

# the sentence, written out (a tree without it fails on what it says, not on a missing name)
NOT_STARTED_PAGE = ('The date of service was read from this note, but its coding could not start. A person who reviews in '
                    'this practice starts it on this page, under Needs your date.')
SETTLED = {'date': '2026-09-15', 'quote': 'DOS: 09/15/2026', 'page': 1, 'read': 'ab'}


class ClosedPracticeTests(CardCase):
    def test_r9_card_3_and_r9s_4_a_closed_practice_s_waiting_file_waits_for_closed_whatever_stopped_its_date(self):
        made = {'stopped': {}, 'busy': {'not_made': ['busy']}, 'not_run': {'not_made': ['not_run']}, 'unsure': {},
                'billing': {'suggested': SETTLED, 'found': []}}
        docs = {reason: self.waiting(reason=reason, **read) for reason, read in made.items()}
        for reason, enc in docs.items():  # while the practice is open: as each waits
            self.assertEqual(self.client.get(f'/api/encounters/{enc.pk}').json()['date_read']['reason'], reason)
        models.Workspace.objects.filter(pk=self.ws.pk).update(closed_at=timezone.now())
        for reason, enc in docs.items():
            with self.subTest(reason=reason):
                read = self.client.get(f'/api/encounters/{enc.pk}').json()['date_read']
                self.assertEqual((read['reason'], read['again'], read['checking']), ('closed', False, False))
                rows = self.client.get(f'/api/bulk?batch={enc.user_values[bulk.BATCH_KEY]}').json()['documents']
                self.assertEqual([(row['date']['reason'], row['date']['again']) for row in rows], [('closed', False)])
        # what the card offers there is taken: Don't code it (never charged)
        answer = self.confirm([{'id': str(docs['busy'].pk), 'leave_out': True}]).json()['results'][0]
        self.assertEqual(answer['outcome'], 'left_out')


class NotStartedTests(CardCase):
    def test_r9_card_7_a_date_the_readings_settled_whose_coding_could_not_start_is_never_said_not_read(self):
        for reason in ('billing', 'not_started'):
            with self.subTest(reason=reason):
                enc = self.waiting(reason=reason, suggested=SETTLED, found=[])
                doc = self.client.get(f'/api/encounters/{enc.pk}').json()
                self.assertEqual(doc['progress']['message'], NOT_STARTED_PAGE)
                self.assertEqual(doc['date_read']['suggested']['date'], '2026-09-15')


class OtherPersonsStopTests(CardCase):
    def test_r9s_5_a_stop_of_another_person_s_batch_is_recorded_nowhere_and_stops_nothing(self):
        models.Membership.objects.create(user=self.reviewer, workspace=self.other_ws, role=models.Membership.REVIEWER)
        colleague = f.member(self.ws)
        theirs = self.client_for(colleague)
        batch = uuid.uuid4()
        self.uploaded(b.note('COLLEAGUE VISIT (synthetic)', 'Seen.'), batch=batch, client=theirs)
        answer = self.confirm([{'batch': str(batch), 'stop': True}]).json()['results']
        self.assertEqual([(item['outcome'], item.get('reason')) for item in answer], [('refused', 'batch_person')])
        recorded = list(models.AuditEvent.objects.filter(event=bulk.STOP_EVENT, data__batch=str(batch))
                        .values_list('workspace_id', flat=True))
        self.assertEqual(recorded, [], 'a Stop that stopped nothing was recorded')
        self.uploaded(b.note('COLLEAGUE VISIT 2 (synthetic)', 'Seen again.'), batch=batch, client=theirs)  # it goes on
        # the person's own batch's Stop is still recorded where its files are (R8-READS-7)
        own = uuid.uuid4()
        self.uploaded(b.note('OFFICE VISIT (synthetic)', 'Seen.'), batch=own)
        self.confirm([{'batch': str(own), 'stop': True}])
        self.assertEqual(list(models.AuditEvent.objects.filter(event=bulk.STOP_EVENT, data__batch=str(own))
                              .values_list('workspace_id', flat=True)), [self.ws.pk])
