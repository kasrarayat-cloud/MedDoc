"""A practice owner sees the team and can turn a person off (release 1, C4; ADM-14, REG-9; owner decision D15: owners
only). GET api/members lists everyone with a membership in the owner's practice - automated and operator-added accounts
included - with no password or hash; POST api/members/<id>/access {"active": false|true} sets that membership's access,
this practice only, never the account's; the owner's own membership and the last active owner are refused; a person
with no other active membership is signed out everywhere; each change writes an AuditEvent naming the owner. The shapes
are the contract's (ops/verification/customer-contract.json: members, member_access, the session's can_manage_team), which
Lane 2's Team panel is built against. DA-27: the same owner sees and sets the practice's time zone there
(api/practice-time-zone). Synthetic data only."""
import json
import threading
import time
import uuid
from datetime import timedelta, timezone as dt_timezone
from unittest import mock

from django.contrib.sessions.models import Session
from django.db import connection
from django.test import Client, TestCase, TransactionTestCase, override_settings
from django.utils import timezone

from studio import api, models, zones
from tests.support import coding as f
from tests.support import operator as ops
from tests.support import rounds as r
from tests.test_frontend import PLAIN_STATIC

Membership, User = models.Membership, models.User
CPT = 'cpt.quillmd.com'
# the shape Lane 2's Team panel reads (the lead's contract of 2026-11-24)
MEMBER_KEYS = {'id', 'label', 'username', 'role', 'active', 'actor_kind', 'last_sign_in', 'password_change_required'}


def signed_in(user):
    """A client signed in as ``user`` at the cpt door (the session keys the door writes)."""
    client = Client(HTTP_HOST=CPT)
    client.force_login(user)
    return ops.mark_signed_in(client, door='cpt')


def iso(moment):
    """A time as the contract carries it: UTC, to the second, with Z."""
    return moment.astimezone(dt_timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')


def sessions_of(user):
    return sum(1 for item in Session.objects.all() if item.get_decoded().get('_auth_user_id') == str(user.pk))


class MembersCase(r.CustomerCase, TestCase):
    def setUp(self):
        super().setUp()
        self.owner = f.member(self.ws, role=Membership.OWNER)
        self.sc = r.scan_customer()

    def access(self, client, user, active):
        return client.post(f'/api/members/{user.pk}/access', data=json.dumps({'active': active}),
                           content_type='application/json')


class ListTests(MembersCase):
    def test_an_owner_sees_everyone_with_a_membership_and_nothing_secret(self):
        operator_added = f.member(self.ws, role=Membership.VIEWER)
        ops.grant(operator_added)  # an operator who is also a member is listed as a member
        Membership.objects.filter(user=self.viewer).update(active=False)
        User.objects.filter(pk=self.reviewer.pk).update(password_change_required_at=timezone.now())
        models.LoginAttempt.objects.create(username=self.reviewer.username, client='198.51.100.7', succeeded=True)
        latest = models.LoginAttempt.objects.create(username=self.reviewer.username, client='198.51.100.7',
                                                    succeeded=True)
        models.LoginAttempt.objects.create(username=self.reviewer.username, client='198.51.100.7', succeeded=False)
        answer = signed_in(self.owner).get('/api/members')
        self.assertEqual(answer.status_code, 200)
        self.assertEqual(self.sc.shape_problems(answer.json(), self.sc.CONTRACT['members']), [])
        rows = {row['username']: row for row in answer.json()['members']}
        self.assertEqual(set(rows), {self.owner.username, self.reviewer.username, self.viewer.username,
                                     self.agent.username, operator_added.username})  # never another practice's
        for row in rows.values():
            self.assertEqual(set(row), MEMBER_KEYS)
        self.assertEqual((rows[self.agent.username]['actor_kind'], rows[self.reviewer.username]['actor_kind']),
                         ('agent', 'human'))
        self.assertEqual(rows[self.agent.username]['label'], 'Reviewbot (automated agent)')
        self.assertEqual(rows[self.viewer.username]['active'], False)
        self.assertEqual(rows[self.reviewer.username]['password_change_required'], True)
        self.assertEqual(rows[self.owner.username]['password_change_required'], False)
        latest.refresh_from_db()
        self.assertEqual(rows[self.reviewer.username]['last_sign_in'],
                         iso(latest.created_at))
        self.assertIsNone(rows[self.viewer.username]['last_sign_in'])
        body = answer.content.decode()
        for secret in ('pbkdf2', 'argon2', '"password"', self.outsider.username, 'synthetic-pass-123!'):
            self.assertNotIn(secret, body)
        # the customer scanner's reading: nothing but the username key, which its denylist forbids in other payloads
        # and this one carries by the contract (a reader of this payload must exempt it: Lane 6, scan and walk)
        hits = [hit for hit in self.sc.scan_json(answer.json(), self.sc.scan_context()) if hit['severity'] == 'hard']
        self.assertEqual({(hit['id'], hit['where'].rsplit('.', 1)[-1]) for hit in hits}, {('forbidden_key', 'username')})
        self.assertEqual(len(hits), len(rows))

    def test_reviewers_viewers_and_strangers_are_refused(self):
        for label, user in (('reviewer', self.reviewer), ('viewer', self.viewer), ('agent', self.agent)):
            client = signed_in(user)
            with self.subTest(label):
                listed = client.get('/api/members')
                self.assertEqual((listed.status_code, listed.json()['error']), (403, api.OWNERS_ONLY))
                changed = self.access(client, self.viewer, False)
                self.assertEqual(changed.status_code, 403)
        self.assertEqual(Client(HTTP_HOST=CPT).get('/api/members').status_code, 401)
        self.assertTrue(Membership.objects.get(user=self.viewer).active)
        self.assertFalse(models.AuditEvent.objects.filter(event__startswith='member.').exists())

    def test_the_session_says_who_may_manage_the_team(self):
        self.assertTrue(signed_in(self.owner).get('/api/session').json()['can_manage_team'])
        self.assertFalse(signed_in(self.reviewer).get('/api/session').json()['can_manage_team'])
        self.assertFalse(signed_in(self.viewer).get('/api/session').json()['can_manage_team'])


@override_settings(STORAGES=PLAIN_STATIC)  # R2-26: the console names its fonts by the static tag
class AccessTests(MembersCase):
    def test_an_owner_turns_a_reviewer_off_who_loses_the_practice_at_the_next_request(self):
        reviewer = signed_in(self.reviewer)
        self.assertEqual(reviewer.get('/api/session').status_code, 200)
        answer = self.access(signed_in(self.owner), self.reviewer, False)
        self.assertEqual(answer.status_code, 200)
        self.assertEqual(self.sc.shape_problems(answer.json(), self.sc.CONTRACT['member_access']), [])
        self.assertEqual((answer.json()['member']['username'], answer.json()['member']['active']),
                         (self.reviewer.username, False))
        self.assertFalse(Membership.objects.get(user=self.reviewer).active)
        self.assertTrue(User.objects.get(pk=self.reviewer.pk).is_active)  # never the account itself
        self.assertNotEqual(reviewer.get('/api/session').status_code, 200)
        self.assertEqual(sessions_of(self.reviewer), 0)  # it was their only practice: every session ended
        event = models.AuditEvent.objects.get(event='member.access_off')
        self.assertEqual((event.workspace_id, event.actor_id, event.encounter_id), (self.ws.pk, self.owner.pk, None))
        self.assertEqual((event.data['user'], event.data['role'], event.data['sessions_ended']),
                         (str(self.reviewer.pk), Membership.REVIEWER, 1))
        back = self.access(signed_in(self.owner), self.reviewer, True)
        self.assertEqual((back.status_code, back.json()['member']['active']), (200, True))
        self.assertTrue(Membership.objects.get(user=self.reviewer).active)
        self.assertEqual(models.AuditEvent.objects.filter(event='member.access_on').count(), 1)
        again = self.access(signed_in(self.owner), self.reviewer, True)  # nothing to change: nothing recorded
        self.assertEqual(again.status_code, 200)
        self.assertEqual(models.AuditEvent.objects.filter(event__startswith='member.').count(), 2)

    def test_a_person_in_two_practices_keeps_the_other_one(self):
        Membership.objects.create(user=self.reviewer, workspace=self.other_ws, role=Membership.VIEWER)
        reviewer = signed_in(self.reviewer)
        self.access(signed_in(self.owner), self.reviewer, False)
        self.assertTrue(User.objects.get(pk=self.reviewer.pk).is_active)
        self.assertTrue(Membership.objects.get(user=self.reviewer, workspace=self.other_ws).active)
        self.assertEqual(sessions_of(self.reviewer), 1)
        self.assertEqual(reviewer.get('/api/session').json()['workspace']['id'], str(self.other_ws.pk))
        self.assertNotIn('sessions_ended', models.AuditEvent.objects.get(event='member.access_off').data)

    def test_the_owner_cannot_turn_off_themself(self):
        answer = self.access(signed_in(self.owner), self.owner, False)
        self.assertEqual((answer.status_code, answer.json()['error']), (409, api.OWN_ACCESS))
        self.assertTrue(Membership.objects.get(user=self.owner).active)

    def test_the_last_active_owner_is_never_turned_off(self):
        # two owners at once: each request began while both were active owners; the one decided second finds the
        # other already off, so turning that last active owner off is refused (the change is decided under one lock)
        second = f.member(self.ws, role=Membership.OWNER)
        first_membership = Membership.objects.get(user=self.owner)
        stale = Membership.objects.get(user=second)  # the second owner's request, read before the first one's change
        self.assertEqual(self.access(signed_in(self.owner), second, False).status_code, 200)
        with self.assertRaises(api.ApiError) as refused:
            api._set_member_access(stale, self.owner.pk, False, second)
        self.assertEqual((refused.exception.status, refused.exception.message), (409, api.LAST_OWNER))
        first_membership.refresh_from_db()
        self.assertTrue(first_membership.active)
        self.assertEqual(Membership.objects.filter(workspace=self.ws, role=Membership.OWNER, active=True).count(), 1)

    def test_another_practices_person_is_not_found(self):
        answer = self.access(signed_in(self.owner), self.outsider, False)
        self.assertEqual(answer.status_code, 404)
        self.assertTrue(Membership.objects.get(user=self.outsider).active)
        missing = signed_in(self.owner).post(f'/api/members/{uuid.uuid4()}/access', data=json.dumps({'active': False}),
                                             content_type='application/json')
        self.assertEqual(missing.status_code, 404)

    def test_the_body_must_say_true_or_false(self):
        client = signed_in(self.owner)
        for body in ({}, {'active': 'false'}, {'active': 0}, {'active': None}):
            with self.subTest(body=body):
                answer = client.post(f'/api/members/{self.reviewer.pk}/access', data=json.dumps(body),
                                     content_type='application/json')
                self.assertEqual((answer.status_code, answer.json()['error']), (400, api.ACTIVE_REQUIRED))
        self.assertEqual(client.get(f'/api/members/{self.reviewer.pk}/access').status_code, 405)
        self.assertTrue(Membership.objects.get(user=self.reviewer).active)

    def test_the_csrf_check_holds(self):
        strict = Client(HTTP_HOST=CPT, enforce_csrf_checks=True)
        strict.force_login(self.owner)
        ops.mark_signed_in(strict, door='cpt')
        self.assertEqual(self.access(strict, self.reviewer, False).status_code, 403)
        self.assertTrue(Membership.objects.get(user=self.reviewer).active)

    def test_the_owners_change_shows_in_the_practices_activity(self):
        self.access(signed_in(self.owner), self.viewer, False)
        operator_user = f.user('platform-operator')
        page = ops.admin_client(operator_user).get(f'/ops/activity?workspace={self.ws.pk}').content.decode()
        self.assertIn('Access turned off by an owner', page)
        self.assertIn(self.owner.label(), page)


class ConcurrentOwnersTests(TransactionTestCase):
    """Two owners turning each other off at the same moment: the changes are decided one at a time under the
    practice's lock, so the practice always keeps an active owner."""

    def test_two_owners_turning_each_other_off_leave_one_active(self):
        ws = f.workspace('Synthetic concurrent practice')
        first, second = f.member(ws, role=Membership.OWNER), f.member(ws, role=Membership.OWNER)
        stale = {first.pk: Membership.objects.get(user=first), second.pk: Membership.objects.get(user=second)}
        barrier, results = threading.Barrier(2), {}

        def turn_off(owner, other):
            try:
                barrier.wait(timeout=10)
                api._set_member_access(stale[owner.pk], other.pk, False, owner)
                results[owner.pk] = 'changed'
            except api.ApiError as exc:
                results[owner.pk] = exc.status
            finally:
                connection.close()

        threads = [threading.Thread(target=turn_off, args=(first, second)),
                   threading.Thread(target=turn_off, args=(second, first))]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=30)
        self.assertEqual(sorted(map(str, results.values())), ['409', 'changed'])
        self.assertEqual(Membership.objects.filter(workspace=ws, role=Membership.OWNER, active=True).count(), 1)


@override_settings(STORAGES=PLAIN_STATIC)
class TimeZoneTests(MembersCase):
    """DA-27: an owner of the practice sees its time zone and sets it; each change of what is stored writes one row."""
    URL = '/api/practice-time-zone'

    def choose(self, client, name, shown=None):
        body = {'workspace': str((shown or self.ws).pk), 'time_zone': name}
        return client.post(self.URL, data=json.dumps(body), content_type='application/json')

    def stored(self, workspace=None):
        return models.Workspace.objects.get(pk=(workspace or self.ws).pk).time_zone

    def rows(self):
        return [(event.workspace_id, event.actor_id, event.encounter_id, event.data)
                for event in models.AuditEvent.objects.filter(event='practice.time_zone').order_by('created_at')]

    def test_an_owner_sees_the_zone_in_force_and_sets_another(self):
        client = signed_in(self.owner)
        first = client.get(self.URL)
        self.assertEqual(first.status_code, 200)
        self.assertEqual(self.sc.shape_problems(first.json(), self.sc.CONTRACT['practice_time_zone']), [])
        self.assertEqual(first.json(), {'time_zone': 'America/Los_Angeles', 'chosen': False,
                                        'choices': [{'name': name, 'label': label} for name, label in zones.ZONES]})
        changed = self.choose(client, 'America/New_York')
        self.assertEqual((changed.status_code, changed.json()),
                         (200, {**first.json(), 'time_zone': 'America/New_York', 'chosen': True}))
        self.assertEqual((client.get(self.URL).json(), self.stored()), (changed.json(), 'America/New_York'))
        for reader in (client, signed_in(self.viewer)):  # everyone's pages tell their times in it from now on
            self.assertEqual(reader.get('/api/session').json()['workspace']['time_zone'], 'America/New_York')
        recorded = [(self.ws.pk, self.owner.pk, None, {'from': 'America/Los_Angeles', 'to': 'America/New_York'})]
        self.assertEqual(self.rows(), recorded)
        again = self.choose(client, 'America/New_York')  # nothing to change: answered the same, nothing recorded
        self.assertEqual((again.status_code, again.json(), self.rows()), (200, changed.json(), recorded))

    def test_the_sites_own_zone_is_a_choice_like_any_other(self):
        answer = self.choose(signed_in(self.owner), 'America/Los_Angeles')  # kept, should the site's ever change
        self.assertEqual((answer.json()['time_zone'], answer.json()['chosen'], self.stored()),
                         ('America/Los_Angeles', True, 'America/Los_Angeles'))
        self.assertEqual(len(self.rows()), 1)

    def test_no_one_else_sees_it_there_or_sets_it(self):
        for label, user in (('reviewer', self.reviewer), ('viewer', self.viewer), ('agent', self.agent)):
            client = signed_in(user)
            for answer in (client.get(self.URL), self.choose(client, 'America/New_York')):
                with self.subTest(label):
                    self.assertEqual((answer.status_code, answer.json()['error']), (403, api.OWNERS_ONLY))
        Membership.objects.filter(user=self.agent).update(role=Membership.OWNER)  # an automated account sets none
        answer = self.choose(signed_in(self.agent), 'America/New_York')
        self.assertEqual((answer.status_code, answer.json()['error']), (403, api.OWNERS_ONLY))
        self.assertEqual(Client(HTTP_HOST=CPT).get(self.URL).status_code, 401)
        # the owner of another practice sets theirs, and never this one - as a reviewer here neither
        Membership.objects.filter(user=self.outsider).update(role=Membership.OWNER)
        for role in (None, Membership.REVIEWER):
            if role:
                Membership.objects.create(user=self.outsider, workspace=self.ws, role=role)
            answer = self.choose(signed_in(self.outsider), 'America/Chicago')
            with self.subTest(role=role):
                self.assertEqual((answer.status_code, answer.json()['error']), (409, api.OTHER_PRACTICE))
                self.assertEqual((self.stored(self.other_ws), self.stored(), self.rows()), (None, None, []))
        answer = self.choose(signed_in(self.outsider), 'America/Chicago', self.other_ws)
        self.assertEqual((answer.status_code, self.stored(self.other_ws), self.stored()), (200, 'America/Chicago', None))
        self.assertEqual([row[0] for row in self.rows()], [self.other_ws.pk])

    def test_an_open_page_never_sets_the_other_practice_of_a_person_who_owns_two(self):
        """Such a person is in their older practice; while a page is open, access to it can end or come back."""
        Membership.objects.create(user=self.owner, workspace=self.other_ws, role=Membership.OWNER)
        client = signed_in(self.owner)
        older = Membership.objects.filter(user=self.owner, workspace=self.ws)
        for label, in_older, shown, there in (('the older one is shown, access to it ended', False, self.ws, self.other_ws),
                                              ('the second one is shown, access to the older came back', True,
                                               self.other_ws, self.ws)):
            older.update(active=in_older)
            before = self.rows()
            with self.subTest(label):
                answer = self.choose(client, 'America/New_York', shown)
                self.assertEqual((answer.status_code, answer.json()['error']), (409, api.OTHER_PRACTICE))
                self.assertEqual((self.stored(), self.stored(self.other_ws), self.rows()), (None, None, before))
                # the page read again shows the practice the person is in, and that one is set
                self.assertEqual(client.get('/api/session').json()['workspace']['id'], str(there.pk))
                self.assertEqual(self.choose(client, 'America/New_York', there).status_code, 200)
                self.assertEqual((self.stored(there), self.stored(shown)), ('America/New_York', None))
                self.assertEqual([row[0] for row in self.rows()[len(before):]], [there.pk])
            models.Workspace.objects.update(time_zone=None)
        for body in ({}, {'workspace': None}, {'workspace': [str(self.ws.pk)]}, {'workspace': 'x'}):  # none named
            with self.subTest(body=body):
                answer = client.post(self.URL, data=json.dumps({**body, 'time_zone': 'America/New_York'}),
                                     content_type='application/json')
                self.assertEqual((answer.status_code, answer.json()['error']), (409, api.OTHER_PRACTICE))
        self.assertEqual((self.stored(), self.stored(self.other_ws), len(self.rows())), (None, None, 2))

    def test_a_refused_choice_is_said_and_writes_nothing(self):
        client = signed_in(self.owner)
        for name in ('UTC', 'Europe/Berlin', 'Eastern time', '', None, 5, ['America/New_York']):
            with self.subTest(name=name):
                answer = self.choose(client, name)
                self.assertEqual((answer.status_code, answer.json()['error']), (400, zones.CHOOSE))
        with mock.patch.object(zones, 'loads', return_value=False):
            answer = self.choose(client, 'America/New_York')
        self.assertEqual((answer.status_code, answer.json()['error']), (503, zones.NOT_LOADED))
        # a request that began before the practice was closed, or before its sender stopped being an owner with access
        for change, back, status, said in (
                (lambda: models.Workspace.objects.filter(pk=self.ws.pk).update(closed_at=timezone.now()),
                 lambda: models.Workspace.objects.filter(pk=self.ws.pk).update(closed_at=None), 409, zones.CLOSED),
                (lambda: Membership.objects.filter(user=self.owner).update(active=False),
                 lambda: Membership.objects.filter(user=self.owner).update(active=True), 403, api.OWNERS_ONLY),
                (lambda: Membership.objects.filter(user=self.owner).update(role=Membership.REVIEWER),
                 lambda: Membership.objects.filter(user=self.owner).update(role=Membership.OWNER), 403, api.OWNERS_ONLY),
                (lambda: User.objects.filter(pk=self.owner.pk).update(is_active=False),
                 lambda: User.objects.filter(pk=self.owner.pk).update(is_active=True), 403, api.OWNERS_ONLY)):
            read = Membership.objects.select_related('workspace').get(user=self.owner)
            change()
            with self.subTest(said=said), self.assertRaises(api.ApiError) as refused:
                api._set_time_zone(read, 'America/New_York', self.owner)
            self.assertEqual((refused.exception.status, refused.exception.message), (status, said))
            back()
        self.assertEqual((self.stored(), self.rows()), (None, []))

    def test_the_csrf_check_holds_and_the_methods_are_fixed(self):
        strict = Client(HTTP_HOST=CPT, enforce_csrf_checks=True)
        strict.force_login(self.owner)
        ops.mark_signed_in(strict, door='cpt')
        self.assertEqual(self.choose(strict, 'America/New_York').status_code, 403)
        self.assertEqual(signed_in(self.owner).put(self.URL).status_code, 405)
        self.assertIsNone(self.stored())

    def test_the_change_shows_in_the_practices_activity_in_words(self):
        self.choose(signed_in(self.owner), 'America/New_York')
        page = ops.admin_client(f.user('platform-operator')).get(f'/ops/activity?workspace={self.ws.pk}').content.decode()
        self.assertIn('Time zone set by an owner', page)
        self.assertIn('from Pacific time \u00b7 to Eastern time', page)
        self.assertNotIn('America/', page)  # never the name of a zone's file


class ConcurrentTimeZoneTests(TransactionTestCase):
    """DA-27: two saves at once are taken one after the other under the practice's row lock: one of the two zones
    stands, and a save that changed nothing leaves no row."""

    def test_two_saves_at_once_leave_one_zone_and_a_row_for_each_change(self):
        change = zones.change

        def slow(workspace, name):  # each has read what stands before the other writes, but for the lock
            time.sleep(0.3)
            return change(workspace, name)
        for names in (('America/New_York', 'America/Chicago'), ('America/New_York', 'America/New_York')):
            ws = f.workspace('Synthetic concurrent practice')
            owners = [f.member(ws, role=Membership.OWNER) for _ in names]
            read = [Membership.objects.select_related('workspace').get(user=owner) for owner in owners]
            barrier, errors = threading.Barrier(2), []

            def save(position):
                try:
                    barrier.wait(timeout=10)
                    api._set_time_zone(read[position], names[position], owners[position])
                except Exception as exc:  # noqa: BLE001 - told below, not lost with its thread
                    errors.append(repr(exc))
                finally:
                    connection.close()
            threads = [threading.Thread(target=save, args=(position,)) for position in range(2)]
            with self.subTest(names=names), mock.patch.object(zones, 'change', slow):
                for thread in threads:
                    thread.start()
                for thread in threads:
                    thread.join(timeout=30)
                self.assertEqual(errors, [])
                told = [(event.data['from'], event.data['to']) for event in models.AuditEvent.objects.filter(
                    workspace=ws, event='practice.time_zone').order_by('created_at')]
                stands = models.Workspace.objects.get(pk=ws.pk).time_zone
                self.assertEqual(sorted({to for _from, to in told}), sorted(set(names)))
                self.assertEqual(len(told), len(set(names)))
                # each began from what the one before it left, and the last one stands
                self.assertEqual([was for was, _to in told], ['America/Los_Angeles', *(to for _from, to in told)][:len(told)])
                self.assertEqual(stands, told[-1][1])


class LastSignInTests(MembersCase):
    def test_an_old_sign_in_of_another_account_with_the_same_name_in_another_case_is_not_read(self):
        models.LoginAttempt.objects.create(username=self.reviewer.username.upper(), client='198.51.100.7',
                                           succeeded=True)
        row = {item['username']: item for item in signed_in(self.owner).get('/api/members').json()['members']}
        self.assertIsNone(row[self.reviewer.username]['last_sign_in'])
        old = timezone.now() - timedelta(days=400)
        attempt = models.LoginAttempt.objects.create(username=self.reviewer.username, client='198.51.100.7',
                                                     succeeded=True)
        models.LoginAttempt.objects.filter(pk=attempt.pk).update(created_at=old)
        row = {item['username']: item for item in signed_in(self.owner).get('/api/members').json()['members']}
        self.assertEqual(row[self.reviewer.username]['last_sign_in'], iso(old))
