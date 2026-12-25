"""A coded note coded again with the addenda signed to it (ruling DA-18; dictation.handoff.code_with_addenda, POST
/api/encounters/<id>/addenda): what the next coding round reads, when the press is refused, what the rounds after it read,
and what the page, the reports, the lists and the records say of the addenda then. Synthetic data only; a fake coder
answers in memory."""
from __future__ import annotations

import hashlib
import json
import threading
import time
import uuid
from datetime import timedelta
from unittest import mock

from django.db import connection, transaction
from django.db.models import QuerySet
from django.test import SimpleTestCase, TransactionTestCase, override_settings
from django.utils import timezone as clock

from dictation import export, handoff, printzone
from dictation import models as dm
from studio import api, billing, console, customer, decisions, disposal, jobs, physician_report, state
from studio import models as house
from studio.fable import client as fable_client
from studio.fable import document as fable_document
from tests import dictation_support as ds
from tests import test_dictation_addendum as added
from tests import test_dictation_disposal as disposed
from tests.support import coding as f
from tests.support import rounds as r
from tests.test_dictation_page import PLAIN_STATIC

Round, Job = house.CodingRound, house.Job
NOTE = 'Colonoscopy Report\n\nPOLYPS\nAscending colon, 6 mm, cold snare.\n\nElectronically signed by Dr A'
FIRST = 'Addendum: Colonoscopy Report\n\nCORRECTION\nThe polyp was in the transverse colon.\n\nElectronically signed by Dr A'
SECOND = 'Addendum: Colonoscopy Report\n\nPATHOLOGY\nTubular adenoma.\n\nElectronically signed by Dr A'
QUESTION = {'id': 'q1', 'text': 'Was a biopsy taken?', 'lines': ['L1'], 'codes': ['45385'], 'source': 'reader'}


def signed(membership, text, days, first=None):
    """A signed document of the doctor's that holds ``text``, signed ``days`` days ago: an addendum to ``first`` when one
    is given."""
    moment = clock.now() - timedelta(days=days)
    made = (ds.addendum_to(first, moment) if first is not None else
            ds.dictation(membership, state=dm.Dictation.SIGNED, signed_at=moment))
    QuerySet(dm.NoteSignature).filter(dictation=made).update(text=text, text_sha256=ds.sha(text))
    return dm.Dictation.objects.select_related('signature').get(pk=made.pk)


def coded(membership, *texts, **round_):
    """(the document a signed note became, coded in one round, the note, [an addendum signed to it with each of ``texts``,
    a day after the other])."""
    note = signed(membership, NOTE, 6)
    encounter = f.encounter(membership.workspace, membership.user)
    ds.handed_over(note, f.paste(encounter, membership.user, NOTE))
    r.write_round(encounter, **{'codes': [r.row('45385', 'ready')], **round_})
    return encounter, note, [signed(membership, text, 5 - place, note) for place, text in enumerate(texts)]


def press(client, encounter, addenda, number=1):
    """What the button sends: the round the page shows and the addenda it says the codes were made without."""
    return client.post(f'/api/encounters/{encounter.pk}/addenda', json.dumps(
        {'round': number, 'addenda': [str(one.pk) for one in addenda]}), content_type='application/json')


def ended(encounter, state_=Round.DONE, **fields):
    """The queued round ends in ``state_``, its job with it."""
    Job.objects.filter(encounter=encounter, state=Job.QUEUED).update(state=Job.SUCCEEDED, finished_at=clock.now())
    round_ = state.latest_round(encounter)
    Round.objects.filter(pk=round_.pk).update(state=state_, finished_at=clock.now(), **fields)
    state.refresh(encounter)


class CodedAgainCase(added.AddendumCase):
    def page(self, encounter, client=None) -> dict:
        """What the page is served, held to ops/verification/customer-contract.json."""
        answer, contract = (client or self.client).get(f'/api/encounters/{encounter.pk}'), r.scan_customer()
        self.assertEqual(answer.status_code, 200, answer.content[:300])
        self.assertEqual(contract.shape_problems(answer.json(), contract.CONTRACT['encounter']), [])
        return answer.json()

    def pressed(self, encounter, addenda, number=1):
        """The round a press started."""
        answer = press(self.client, encounter, addenda, number)
        self.assertEqual(answer.status_code, 201, answer.content[:300])
        round_ = state.latest_round(encounter)
        self.assertEqual((answer.json()['round']['number'], round_.number), (number + 1, number + 1))
        return round_


class TheNextRoundTests(CodedAgainCase):
    def test_it_reads_the_note_and_its_addendum_as_they_were_signed(self):
        """Written, checked and signed through the real routes, and coded through the shipped job path."""
        note = self.signed()
        document = note.link.revision.encounter

        def code() -> list:
            fake = f.FakeCoder(reader=f.succeeded(r.reader_message(r.READER)),
                               checker=f.succeeded(r.checker_message(r.CHECKER)))
            with mock.patch.object(fable_client, 'coder', return_value=fake):
                jobs.run_job(jobs.claim_next())
            self.assertEqual(state.latest_round(document).state, Round.DONE)
            return [request.params for _role, request in fake.calls]
        code()
        addendum = self.signed(self.addendum(note))
        before = customer.document_json(document)
        shown = self.page(document)
        self.assertIs(shown['document']['can_code_addenda'], True)
        first, biller = note.link.revision, ds.reviewer(self.practice)[0]  # who presses need not be the doctor
        self.client = ds.doctor_client(biller)
        round_ = self.pressed(document, [addendum])
        document.refresh_from_db()
        text = f'{note.signature.text}\n\n{addendum.signature.text}'
        self.assertIn('\nAddendum: Colonoscopy Report\n', text)  # it names itself, and nothing else is written there
        revision = document.current_revision
        self.assertEqual((revision.number, revision.kind, revision.pasted_text, revision.parent, revision.created_by),
                         (2, house.SourceRevision.PASTE, text, first, biller))
        self.assertEqual((revision.synthetic_attested_by, revision.synthetic_attested_at),
                         (first.synthetic_attested_by, first.synthetic_attested_at))
        self.assertEqual(fable_document.prepare(revision).sha256, ds.sha(text))
        self.assertEqual((round_.revision, round_.trigger, round_.state), (revision, Round.RETRY, Round.QUEUED))
        self.assertEqual({(link.dictation, link.signature, link.revision, link.text_sha256)
                          for link in dm.DictationLink.objects.all()},
                         {(note, note.signature, first, ds.sha(note.signature.text)),
                          (addendum, addendum.signature, revision, ds.sha(addendum.signature.text))})
        self.assertEqual([(row.actor, row.data) for row in house.AuditEvent.objects.filter(
            event='encounter.addenda_added')], [(biller, {'count': 1, 'revision': str(revision.pk),
                                                          'addenda': [str(addendum.pk)]})])
        sent = code()
        self.assertEqual(len(sent), 2)
        for request in sent:
            self.assertIn(json.dumps(text), json.dumps(request))  # each agent's document, whole and in one piece
        # the page shows that text, and draws its viewer again for it
        self.assertEqual(self.client.get(f'/api/encounters/{document.pk}/original?view=1').content.decode(), text)
        now = customer.document_json(document)
        self.assertEqual((before['view_conversion'], now['view_conversion'], now['converted'], now['size']),
                         (None, str(revision.pk), False, len(text.encode())))
        self.assertEqual((now['name'], now['kind'], now['view_url']), (before['name'], 'paste', before['view_url']))
        self.assertEqual(now['addenda_coded'], [{'id': str(addendum.pk), 'signed': printzone.stamp(addendum.signed_at)}])

    def test_every_signed_addendum_comes_in_oldest_first_and_none_that_is_not_signed(self):
        document, note, [first, second] = coded(self.membership, FIRST, SECOND)
        begun = ds.addendum_to(note)
        dm.Dictation.objects.filter(pk=first.pk).update(signed_at=clock.now())
        self.pressed(document, [first, second])
        document.refresh_from_db()
        self.assertEqual(document.current_revision.pasted_text, f'{NOTE}\n\n{SECOND}\n\n{FIRST}')
        self.assertFalse(dm.DictationLink.objects.filter(dictation=begun).exists())
        self.assertEqual([one['id'] for one in customer.document_json(document)['addenda_coded']],
                         [str(second.pk), str(first.pk)])

    def test_every_round_after_it_reads_the_same_text(self):
        """The practice's answers, a corrected date, a Retry, a Stop and its Resume."""
        with override_settings(ICD10='on', FEATURE_SPECIALTIES=(ds.GI,)):
            document, _note, addenda = coded(self.membership, FIRST)
            joined = self.pressed(document, addenda).revision

            def act(route, body=None):
                answer = self.client.post(f'/api/encounters/{document.pk}/{route}', json.dumps(body or {}),
                                          content_type='application/json')
                self.assertIn(answer.status_code, (200, 201), answer.content[:300])
                last = Job.objects.filter(encounter=document).latest('created_at')
                self.assertEqual((state.latest_round(document).revision, last.revision), (joined, joined), route)
            ended(document, questions=[QUESTION])
            question = self.page(document)['questions'][0]['id']
            act('answers', {'answers': [{'question_id': question, 'text': 'No biopsy was taken.'}]})
            ended(document)
            act('answers', {'service_date': '2027-01-13'})
            ended(document, Round.FAILED, failure_kind='provider')
            act('retry')
            act('stop')
            act('resume')
            self.assertEqual(state.latest_round(document).number, 5)
        self.assertEqual(house.SourceRevision.objects.filter(encounter=document).count(), 2)

    def test_after_a_review_that_failed_or_was_stopped_too(self):
        for ended_as in ({'state_': Round.FAILED, 'failure_kind': 'provider'}, {'state_': Round.CANCELLED}):
            with self.subTest(ended_as):
                document, _note, addenda = coded(self.membership, FIRST, **ended_as)
                self.assertIs(self.page(document)['document']['can_code_addenda'], True)
                self.assertEqual(self.pressed(document, addenda).number, 2)

    @override_settings(BILLING='enforce')
    def test_the_document_is_charged_once(self):
        def document(**round_):
            admission = billing.check_upload(self.membership)
            made = coded(self.membership, FIRST, **round_)
            billing.record_billable(made[0], admission)
            return made

        def charged(encounter) -> list:
            with self.captureOnCommitCallbacks(execute=True):
                billing.settle_soon(encounter.pk)
            return list(house.LedgerEntry.objects.filter(encounter=encounter).values_list('kind', 'round_number'))
        done, _note, addenda = document()
        self.assertEqual(charged(done), [('document_charge', 1)])
        self.pressed(done, addenda)
        ended(done)
        self.assertEqual(charged(done), [('document_charge', 1)])
        # one never charged waits, as its Retry does, while the practice's uploads are paused
        failed, _note, addenda = document(state_=Round.FAILED, failure_kind='provider')
        charged(failed)
        document(state_=Round.QUEUED)
        answer = press(self.client, failed, addenda)
        self.assertEqual((answer.status_code, answer.json()), (409, {'error': billing.RESTART_PAUSED,
                                                                     'details': {'billing': 'funds'}}))
        self.assertEqual(Round.objects.filter(encounter=failed).count(), 1)


class RefusedTests(CodedAgainCase):
    def assert_refused(self, answer, status, sentence, encounter):
        self.assertEqual((answer.status_code, answer.json()['error']), (status, sentence))
        self.assertEqual((house.SourceRevision.objects.filter(encounter=encounter).count(),
                          Round.objects.filter(encounter=encounter).count(),
                          dm.DictationLink.objects.filter(revision__encounter=encounter).count(),
                          Job.objects.filter(encounter=encounter, state=Job.QUEUED, kind=jobs.CODE).count(),
                          house.AuditEvent.objects.filter(encounter=encounter).count()),
                         (1, 1, 1, 0, 0), 'nothing is written')
        encounter.refresh_from_db()
        self.assertEqual(encounter.current_revision.number, 1)

    def test_a_page_that_is_not_the_newest(self):
        """Another round, another set of addenda - one signed since, one named that is not there -, or none at all."""
        document, note, addenda = coded(self.membership, FIRST)
        other, _note, others = coded(self.membership, SECOND)
        alone, _note, _none = coded(self.membership)
        pasted, earlier = (f.encounter(self.practice, self.user) for _ in range(2))  # the second with no round at all
        for one in (pasted, earlier):
            f.paste(one, self.user)
        r.write_round(pasted)
        changed = decisions.ROUND_CHANGED
        for number in (2, None, '1'):
            self.assert_refused(press(self.client, document, addenda, number), 409, changed, document)
        for named in ([], others, addenda + others):
            self.assert_refused(press(self.client, document, named), 409, changed, document)
        for body in ({'round': 1}, {'round': 1, 'addenda': str(addenda[0].pk)}, {'round': 1, 'addenda': [{}]}, {}):
            answer = self.client.post(f'/api/encounters/{document.pk}/addenda', json.dumps(body),
                                      content_type='application/json')
            self.assert_refused(answer, 409, changed, document)
        self.assert_refused(press(self.client, alone, []), 409, changed, alone)
        for one in (pasted, earlier):
            answer = press(self.client, one, [])
            self.assertEqual((answer.status_code, answer.json()['error']), (409, changed))
        late = signed(self.membership, SECOND, 1, note)
        self.assert_refused(press(self.client, document, addenda), 409, changed, document)
        self.pressed(document, [*addenda, late])
        for number in (1, 2):  # and once they came in there is none left, on the page before and on the one after
            answer = press(self.client, document, [*addenda, late] if number == 1 else [], number)
            self.assertEqual((answer.status_code, answer.json()['error']), (409, changed))

    def test_as_an_answer_is_refused(self):
        stopped, declined = ({'state_': Round.FAILED, 'failure_kind': kind}
                             for kind in (state.SPECIALTY_STOP, state.SPECIALTY_NOT_CODED))
        for round_, sentence in ((stopped, jobs.SPECIALTY_CHOOSE_FIRST), (declined, jobs.NOT_CODED_MESSAGE)):
            document, _note, addenda = coded(self.membership, FIRST, **round_)
            self.assertNotIn('can_code_addenda', self.page(document)['document'])
            self.assert_refused(press(self.client, document, addenda), 409, sentence, document)
        document, _note, addenda = coded(self.membership, FIRST, state_=Round.QUEUED)
        job = Job.objects.create(encounter=document, revision=document.current_revision, kind=jobs.CODE,
                                 idempotency_key='synthetic', state=Job.RUNNING, deadline_at=clock.now())
        self.assertNotIn('can_code_addenda', self.page(document)['document'])
        with mock.patch.object(jobs, 'awaiting_reconcile', return_value=True):  # a send under way looks like that too
            self.assert_refused(press(self.client, document, addenda), 409, jobs.BUSY_MESSAGE, document)
        job.delete()
        document, _note, addenda = coded(self.membership, FIRST)
        with mock.patch.object(jobs, 'awaiting_reconcile', return_value=True):
            self.assert_refused(press(self.client, document, addenda), 409, jobs.RECONCILE_FIRST, document)
        house.Workspace.objects.filter(pk=self.practice.pk).update(closed_at=clock.now())
        self.assert_refused(press(self.client, document, addenda), 409, jobs.CLOSED_MESSAGE, document)

    def test_by_whom(self):
        document, _note, addenda = coded(self.membership, FIRST)
        viewer = ds.doctor_client(ds.viewer(self.practice)[0])
        self.assertNotIn('can_code_addenda', self.page(document, viewer)['document'])
        self.assert_refused(press(viewer, document, addenda), 403, api.REVIEWER_ONLY, document)
        elsewhere = ds.doctor_client(ds.reviewer(ds.practice('Another synthetic practice'))[0])
        self.assert_refused(press(elsewhere, document, addenda), 404, 'Not found.', document)
        agent = ds.doctor_client(ds.agent(self.practice)[0])
        with override_settings(SYNTHETIC_ONLY=False):
            self.assertNotIn('can_code_addenda', self.page(document, agent)['document'])
            self.assert_refused(press(agent, document, addenda), 403, handoff.PERSON_ADDS, document)
            self.assertIs(self.page(document)['document']['can_code_addenda'], True)  # a person's page beside it
        self.assertIs(self.page(document, agent)['document']['can_code_addenda'], True)
        self.assertEqual(press(agent, document, addenda).status_code, 201)

    def test_a_text_that_is_not_the_one_signed_or_is_too_long(self):
        document, note, addenda = coded(self.membership, FIRST)
        with override_settings(MAX_PASTE_CHARS=1200):
            QuerySet(dm.NoteSignature).filter(dictation=note).update(text='x' * 1100, text_sha256=ds.sha('x' * 1100))
            self.assert_refused(press(self.client, document, addenda), 409,
                                'The note and its addenda are too long to be coded together: at most 1,200 characters.',
                                document)
        for changed, text in ((note, NOTE), (addenda[0], FIRST)):
            rows = QuerySet(dm.NoteSignature)
            rows.filter(dictation=note).update(text=NOTE, text_sha256=ds.sha(NOTE))
            rows.filter(dictation=changed).update(text=text.replace('colon', 'bowel'))
            with self.assertLogs('dictation.handoff', 'ERROR') as logged:
                self.assert_refused(press(self.client, document, addenda), 409, api.NOT_SAVED, document)
            self.assertEqual(logged.output, [f'ERROR:dictation.handoff:document {document.pk} was not coded with its '
                                             'addenda (not_the_signed_text)'])

    def test_an_addendum_a_release_before_addenda_coded_alone(self):
        document, _note, addenda = coded(self.membership, FIRST)
        alone = f.encounter(self.practice, self.user)
        ds.handed_over(addenda[0], f.paste(alone, self.user, FIRST))
        self.assert_refused(press(self.client, document, addenda), 409, handoff.ADDENDUM_CODED, document)


@override_settings(DICTATION='on', SYNTHETIC_ONLY=True, BILLING='off')
class TwoPressesTests(TransactionTestCase):
    def test_two_presses_at_once_make_one_round(self):
        """Both wait for the document's row, held here until they do; each then reads what the other left."""
        membership = ds.reviewer(ds.practice('Synthetic practice of two presses'))[1]
        document, _note, addenda = coded(membership, FIRST)
        clients, answers = [ds.doctor_client(membership.user) for _ in range(2)], []

        def act(client):
            try:
                answers.append(press(client, document, addenda).status_code)
            finally:
                connection.close()
        threads = [threading.Thread(target=act, args=(client,), daemon=True) for client in clients]
        with transaction.atomic():
            house.Encounter.objects.select_for_update().get(pk=document.pk)
            for thread in threads:
                thread.start()
            until = time.monotonic() + 20
            waiting = 0
            while waiting < 2 and time.monotonic() < until:
                with connection.cursor() as cursor:
                    cursor.execute('SELECT pg_stat_clear_snapshot()')  # else a transaction reads its first answer again
                    cursor.execute("SELECT count(*) FROM pg_stat_activity WHERE datname = current_database() "
                                   "AND wait_event_type = 'Lock'")
                    waiting = cursor.fetchone()[0]
                time.sleep(0.02)
            self.assertEqual(waiting, 2)
        for thread in threads:
            thread.join(20)
        self.assertEqual(sorted(answers), [201, 409])
        self.assertEqual((Round.objects.filter(encounter=document).count(), Job.objects.filter(encounter=document).count(),
                          house.SourceRevision.objects.filter(encounter=document).count()), (2, 1, 2))


@override_settings(STORAGES=PLAIN_STATIC)
class ToldTests(CodedAgainCase):
    def test_the_history_and_the_console_say_it(self):
        for texts, word in (((FIRST,), 'addendum'), ((FIRST, SECOND), 'addenda')):
            document, _note, addenda = coded(self.membership, *texts)
            self.pressed(document, addenda)
            self.assertEqual([row['text'] for row in self.page(document)['activity']],
                             [f'{self.user.label()} added the signed {word} to the text that is coded.',
                              f'{self.user.label()} asked for the coding review again.'])
        self.assertEqual(console.EVENT_LABELS['encounter.addenda_added'], 'Signed addenda added to the coded text')
        self.assertIn('encounter.addenda_added', console.KINDS['coding'][1])

    def test_an_addendum_taken_in_leaves_the_list_of_documents_no_coding_holds_and_keeps_its_files_address(self):
        """And its own page and the practice's export name the document whose codes are made with it."""
        document, note, addenda = coded(self.membership, FIRST)
        member = ds.doctor_client(ds.viewer(self.practice)[0])
        address = f'/signed/{addenda[0].pk}/'
        self.assertIn(address, member.get('/signed/').content.decode())
        self.pressed(document, addenda)
        self.assertNotIn(address, member.get('/signed/').content.decode())
        text = member.get(f'{address}text')
        self.assertEqual((text.status_code, text.content.decode()), (200, FIRST))
        self.assertEqual(self.client.get(f'/api/dictations/{addenda[0].pk}').json()['coded_document'], str(document.pk))
        signature = dm.NoteSignature.objects.get(dictation=addenda[0])
        self.assertEqual((export.record(signature)['document'], export.folder(signature)),
                         (str(document.pk), f'{note.pk}/addendum-{addenda[0].pk}'))


class SaidInTheReportTests(SimpleTestCase):
    def test_what_its_codes_were_made_with_and_what_they_were_made_without(self):
        first, second, third, untold = ({'id': stamp, 'signed': stamp} for stamp in (
            '14 Jan 2027, 9:30 PM PST', '16 Jan 2027, 8:00 AM PST', '18 Jan 2027, 7:15 AM PST', None))
        for coded_with, without, codes, said in (
                ([first], [], True, 'The codes in this report were made from the note and its addendum signed on 14 Jan '
                                    '2027, 9:30 PM PST.'),
                ([first], [], False, 'The coding review was made from the note and its addendum signed on 14 Jan 2027, '
                                     '9:30 PM PST.'),
                ([first, second], [], True, 'The codes in this report were made from the note and its addenda signed on 14 '
                                            'Jan 2027, 9:30 PM PST and on 16 Jan 2027, 8:00 AM PST.'),
                ([first, untold], [], True, 'The codes in this report were made from the note and its addenda.'),
                ([first], [second], True, 'The codes in this report were made from the note and its addendum signed on 14 '
                                          'Jan 2027, 9:30 PM PST. An addendum to this note was signed on 16 Jan 2027, '
                                          '8:00 AM PST. The codes in this report were made without it.'),
                ([first], [second, third], False,
                 'The coding review was made from the note and its addendum signed on 14 Jan 2027, 9:30 PM PST. Addenda to '
                 'this note were signed on 16 Jan 2027, 8:00 AM PST and on 18 Jan 2027, 7:15 AM PST. The coding review was '
                 'made without them.'),
                (None, [first], True, 'An addendum to this note was signed on 14 Jan 2027, 9:30 PM PST. The codes in this '
                                      'report were made without it.')):
            with self.subTest(said):
                self.assertEqual(physician_report._addenda_fields(without, codes=codes, coded=coded_with),
                                 {'addenda_note': said})
        self.assertEqual(physician_report._addenda_fields(None, codes=True), {})


class DisposedTests(disposed.DisposalCase):
    def test_a_note_coded_with_its_addendum_goes_whole(self):
        """With its document or with its practice: both texts, both links, and no document of the addendum's own first."""
        for dispose in (self.dispose_document, lambda _encounter: self.dispose_practice()):
            first, encounter = self.signed(document=True)
            addendum = self.signed()[0]
            dm.Dictation.objects.filter(pk=addendum.pk).update(adds_to=first)
            r.write_round(encounter)
            handoff.code_with_addenda(encounter, self.doctor, 1, [str(addendum.pk)])
            ended(encounter)
            self.assertEqual(house.SourceRevision.objects.filter(encounter=encounter).count(), 2)
            event = dispose(encounter)[1]
            self.assertEqual(event.stage, house.DisposalEvent.COMPLETED, disposal.certificate(event))
            self.assertFalse(house.SourceRevision.objects.filter(encounter=encounter).exists())
            for one in (first, addendum):
                self.assertFalse(dm.Dictation.objects.filter(pk=one.pk).exists() or self.folder(one).exists())
            with self.assertRaisesMessage(decisions.Refused, decisions.ROUND_CHANGED):  # a page open since before
                handoff.code_with_addenda(encounter, self.doctor, 2, [str(addendum.pk)])
