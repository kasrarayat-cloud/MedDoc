"""Refutation round 1 of release 1, builder S's repairs (sessions by account, and bounded growth), each pinned by its
finding's own input (refute-int/findings-round1.json).

avail-0  ending one account's sessions read and decoded every live session of the site, and one member's own sign-ins
         made sessions without limit. Now the site's session store (studio.session_store) keeps which accounts each
         session names, end_sessions reads only the account's own, and one account holds at most
         SESSION_LIVE_PER_ACCOUNT live sessions of each kind.

The reproductions use only what existed before the repair - end_sessions, real sign-ins, the django_session table - so
they fail on the shipped code. Synthetic accounts and sessions only."""
from __future__ import annotations

import re
import sys
import tempfile
import uuid
from datetime import timedelta
from datetime import timezone as dt_timezone
from importlib import import_module
from pathlib import Path
from unittest import mock

from asgiref.sync import async_to_sync
from django.conf import settings
from django.contrib.auth import BACKEND_SESSION_KEY, HASH_SESSION_KEY, SESSION_KEY
from django.contrib.sessions.backends import db as django_db_store
from django.contrib.sessions.backends.base import SessionBase
from django.contrib.sessions.models import Session
from django.db import DatabaseError, connection
from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from studio import client_contract, maintenance, models, read_audit, request_meta, sessions
from studio.migrations import __path__ as MIGRATIONS
from tests.support import coding as f
from tests.support import operator as ops
from tests.test_frontend import PLAIN_STATIC

PASSWORD = 'synthetic-pass-123!'
NEW_PASSWORD = 'synthetic-new-pass-4567!'
ADDRESS = '203.0.113.7'  # the lens's own address (P9)


def store_class():
    return import_module(settings.SESSION_ENGINE).SessionStore


def signed_in_data(user, door=request_meta.CPT):
    """What a sign-in at ``door`` leaves in a session: django.contrib.auth's keys and this release's."""
    now = request_meta.epoch_seconds()
    return {SESSION_KEY: str(user.pk), BACKEND_SESSION_KEY: 'django.contrib.auth.backends.ModelBackend',
            HASH_SESSION_KEY: user.get_session_auth_hash(), request_meta.SESSION_DOOR: door,
            request_meta.SESSION_AUTH_AT: now, request_meta.SESSION_LAST_ACTIVE: now,
            request_meta.SESSION_SIGN_IN_REF: str(uuid.uuid4())}


def pending_data(operator):
    """What the admin door's checked password leaves in an anonymous session (studio.second_factor.begin)."""
    return {sessions.PENDING_SIGN_IN_KEY: {'user': str(operator.pk), 'at': request_meta.epoch_seconds(),
                                           'ref': str(uuid.uuid4()), 'next': '/ops/',
                                           'pw': operator.get_session_auth_hash()},
            request_meta.SESSION_SIGN_IN_REF: str(uuid.uuid4())}


def seed_live_sessions(user, count, *, linked=True, data=None):
    """``count`` live sessions signed in as ``user``, written straight into django_session as the lens's probe P2 wrote
    them (bulk, so no cap applies), each with its link when ``linked`` and the site's store keeps links: what one
    member's own sign-ins leave behind. Their keys."""
    encode = django_db_store.SessionStore().encode
    expire = timezone.now() + timedelta(hours=8)
    keys = [uuid.uuid4().hex + uuid.uuid4().hex[:8] for _ in range(count)]
    Session.objects.bulk_create([Session(session_key=key, session_data=encode(data or signed_in_data(user)),
                                         expire_date=expire) for key in keys], batch_size=2000)
    link = getattr(models, 'SessionAccountLink', None)
    if linked and link is not None:
        now = timezone.now()
        link.objects.bulk_create([link(session_key=key, account_id=user.pk, kind=link.SIGNED_IN, created_at=now)
                                  for key in keys], batch_size=2000)
    return keys


def store_session(data):
    """A session saved through the site's store, as every request saves one. Its key."""
    store = store_class()()
    store.update(data)
    store.create()
    return store.session_key


def live_keys_naming(user):
    """The keys of every live session signed in as ``user`` or waiting on it, read the slow way (the test's own)."""
    now = timezone.now()
    return {row.session_key for row in Session.objects.filter(expire_date__gt=now)
            if sessions.waits_on(row.get_decoded(), str(user.pk))}


class DecodeCounter:
    """Counts the session decodes made while it is active (every reader decodes through SessionBase.decode)."""

    def __enter__(self):
        self.count = 0
        real = SessionBase.decode

        def counting(store, data):
            self.count += 1
            return real(store, data)
        self._patch = mock.patch.object(SessionBase, 'decode', counting)
        self._patch.start()
        return self

    def __exit__(self, *exc):
        self._patch.stop()


# --- avail-0: the cost of ending one account's sessions -----------------------------------------------------------------

@override_settings(STORAGES=PLAIN_STATIC)
class EndSessionsCostTests(TestCase):
    def setUp(self):
        self.ws = f.workspace()
        self.owner = f.member(self.ws, role=models.Membership.OWNER)
        self.reviewer = f.member(self.ws, role=models.Membership.REVIEWER)
        self.elsewhere = f.member(f.workspace('Another synthetic practice'))

    def test_ending_one_accounts_sessions_reads_that_accounts_sessions_and_no_other(self):
        mine = [store_session(signed_in_data(self.reviewer)) for _ in range(3)]
        others = seed_live_sessions(self.elsewhere, 600)  # the lens's input, scaled: another member's own sign-ins
        with DecodeCounter() as decoded:
            ended = sessions.end_sessions(self.reviewer)
        self.assertEqual(ended, 3)
        self.assertEqual(decoded.count, len(mine))  # each of the account's own read again once; none of the 600
        self.assertFalse(Session.objects.filter(session_key__in=mine).exists())
        self.assertEqual(Session.objects.filter(session_key__in=others).count(), 600)

    def test_an_owners_access_toggle_reads_the_colleagues_sessions_and_not_the_sites(self):
        """The finding's own path: the owner's POST /api/members/<id>/access {active: false}, which ends the colleague's
        sessions while it holds the practice's membership locks (api._set_member_access)."""
        client = Client()
        self.assertEqual(client.post('/login/', {'username': self.owner.username, 'password': PASSWORD},
                                     REMOTE_ADDR=ADDRESS).status_code, 302)
        colleague = Client()
        self.assertEqual(colleague.post('/login/', {'username': self.reviewer.username, 'password': PASSWORD},
                                        REMOTE_ADDR=ADDRESS).status_code, 302)
        seed_live_sessions(self.owner, 600)  # the owner's own inflated sessions (P4B's 28,800, scaled)
        with DecodeCounter() as decoded:
            answer = client.post(f'/api/members/{self.reviewer.pk}/access', '{"active": false}',
                                 content_type='application/json', HTTP_X_CPT_STUDIO_CLIENT=client_contract.VERSION)
        self.assertEqual(answer.status_code, 200, answer.content[:300])
        # the request's own session, and the colleague's one session read again before it ends: nothing else
        self.assertEqual(decoded.count, 2)
        self.assertNotEqual(colleague.get('/api/session').status_code, 200)


# --- avail-0: one account's own sign-ins are bounded ----------------------------------------------------------------------

@override_settings(STORAGES=PLAIN_STATIC)
class AccountCapTests(TestCase):
    @override_settings(SESSION_LIVE_PER_ACCOUNT=5)
    def test_a_members_own_sign_ins_never_hold_more_than_the_cap_and_the_oldest_end(self):
        """P9's input: one member signs in again and again from one address with no cookie, every sign-in right."""
        member = f.member(f.workspace(), role=models.Membership.OWNER)
        browsers = []
        for _ in range(8):
            browser = Client()
            self.assertEqual(browser.post('/login/', {'username': member.username, 'password': PASSWORD},
                                          REMOTE_ADDR=ADDRESS).status_code, 302)
            browsers.append(browser)
        self.assertEqual(len(live_keys_naming(member)), 5)
        signed_in = [browser.get('/api/session').status_code == 200 for browser in browsers]
        self.assertEqual(signed_in, [False] * 3 + [True] * 5)  # the three oldest ended; the five newest kept

    def test_the_deployed_cap(self):
        self.assertEqual(settings.SESSION_LIVE_PER_ACCOUNT, 20)
        member = f.member(f.workspace())
        for _ in range(23):
            Client().force_login(member)
        self.assertEqual(len(live_keys_naming(member)), 20)

    @override_settings(SESSION_LIVE_PER_ACCOUNT=3)
    def test_a_pending_sign_in_ends_only_an_older_pending_one_never_a_signed_in_session(self):
        """A checked password alone makes a pending sign-in at the admin door: its cap is its own, so whoever holds an
        operator's password but not the key can never sign the operator out. And it never ends a pending sign-in that
        can still complete (repair round 2, sessions-0, which changed what this pins: the cap used to end the oldest of
        six pending sign-ins made at once): only, beyond the limit, those older than SECOND_FACTOR_PENDING_SECONDS."""
        from tests.test_second_factor import Clock
        operator = f.user('capped-operator')

        def password_step():
            door = Client(HTTP_HOST=settings.ADMIN_HOST)
            self.assertEqual(door.post('/login/', {'username': operator.username, 'password': PASSWORD},
                                       REMOTE_ADDR=ADDRESS).status_code, 302)
            return door.cookies[settings.SESSION_COOKIE_NAME].value

        with Clock() as clock:
            signed = ops.admin_client(operator)  # signed in at the admin door, with the second factor
            signed_key = signed.session.session_key
            first = [password_step() for _ in range(6)]
            live = live_keys_naming(operator)
            self.assertIn(signed_key, live)
            self.assertEqual(live - {signed_key}, set(first))  # each can still complete: none ended, beyond 3 too
            clock.advance(settings.SECOND_FACTOR_PENDING_SECONDS + 1)
            later = password_step()
            live = live_keys_naming(operator)
            self.assertIn(signed_key, live)
            self.assertEqual(live - {signed_key}, {later, *first[-2:]})  # the limit: the new one and the two newest
            self.assertEqual(signed.get('/ops/').status_code, 200)


# --- avail-0: every session this release honours is indexed -------------------------------------------------------------

@override_settings(STORAGES=PLAIN_STATIC)
class IndexCompletenessTests(TestCase):
    def assert_index_exact(self):
        """Every live session's accounts are among its links, and every link names a live session that names it."""
        from studio import session_store
        now = timezone.now()
        live = {row.session_key: session_store.account_links(row.get_decoded())
                for row in Session.objects.filter(expire_date__gt=now)}
        links = {}
        for row in models.SessionAccountLink.objects.all():
            links.setdefault(row.session_key, set()).add((row.kind, str(row.account_id)))
        for key, named in live.items():
            self.assertLessEqual(set(named), links.get(key, set()), 'a live session is not indexed')
        for key, linked in links.items():
            self.assertIn(key, live, 'a link names a session that is gone')
            self.assertLessEqual(linked, set(live[key]), 'a link names an account its session does not')

    def test_every_flow_of_the_release_leaves_each_live_session_indexed(self):
        member = f.member(f.workspace())
        first, second = Client(), Client()
        for browser in (first, second):  # login(): cycle_key, then the save that signs in
            self.assertEqual(browser.post('/login/', {'username': member.username, 'password': PASSWORD})
                             .status_code, 302)
        self.assert_index_exact()
        before = first.session.session_key
        changed = first.post('/account/', {'current_password': PASSWORD, 'new_password': NEW_PASSWORD,
                                           'new_password_again': NEW_PASSWORD})
        self.assertEqual(changed.status_code, 302, changed.content[:300])  # update_session_auth_hash: cycle_key
        self.assertNotEqual(first.session.session_key, before)
        self.assertEqual(first.get('/api/session').status_code, 200)  # kept, under its new key
        self.assertNotEqual(second.get('/api/session').status_code, 200)  # ended
        self.assertEqual(live_keys_naming(member), {first.session.session_key})
        self.assert_index_exact()
        operator = f.user('indexed-operator')
        ops.grant(operator)
        door = Client(HTTP_HOST=settings.ADMIN_HOST)
        self.assertEqual(door.post('/login/', {'username': operator.username, 'password': PASSWORD}).status_code, 302)
        self.assertEqual(door.session[sessions.PENDING_SIGN_IN_KEY]['user'], str(operator.pk))
        console = ops.admin_client(operator)
        self.assert_index_exact()
        self.assertEqual(console.post('/logout/everywhere').status_code, 302)
        self.assertEqual(live_keys_naming(operator), set())  # the pending sign-in waited on the account: ended too
        self.assertEqual(first.post('/logout/').status_code, 302)
        self.assertEqual(live_keys_naming(member), set())
        self.assert_index_exact()
        self.assertFalse(models.SessionAccountLink.objects.exists())

    def test_cycle_key_moves_every_link_to_the_new_key(self):
        operator = f.user('cycled-operator')
        store = store_class()()
        store.update({**signed_in_data(operator, request_meta.ADMIN), **pending_data(operator),
                      sessions.SETUP_KEY: {'claim': str(uuid.uuid4()), 'token': str(uuid.uuid4()),
                                           'user': str(operator.pk)}})
        store.create()
        old = store.session_key
        store.cycle_key()
        self.assertNotEqual(store.session_key, old)
        self.assertFalse(models.SessionAccountLink.objects.filter(session_key=old).exists())
        # a session signed in at the admin door is its own kind (repair round 2, sessions-1; it was 'signed_in')
        self.assertEqual(set(models.SessionAccountLink.objects.filter(session_key=store.session_key)
                             .values_list('kind', flat=True)), {'signed_admin', 'pending', 'setup'})
        self.assert_index_exact()


@override_settings(STORAGES=PLAIN_STATIC)
class UnindexedSessionTests(TestCase):
    """A session row whose data names an account with no link - the revision before release 1 writes such rows, as
    does anything that bypasses the store - is never honoured: so end_sessions, which finds sessions by their links,
    never leaves one it cannot find signed in."""

    def test_a_session_written_without_its_link_signs_no_one_in(self):
        member = f.member(f.workspace())
        unlinked = seed_live_sessions(member, 1, linked=False)[0]
        linked = seed_live_sessions(member, 1, linked=True)[0]
        answers = {}
        for name, key in (('unlinked', unlinked), ('linked', linked)):
            browser = Client()
            browser.cookies[settings.SESSION_COOKIE_NAME] = key
            answers[name] = browser.get('/api/session').status_code
        self.assertEqual(answers, {'unlinked': 401, 'linked': 200})  # the control: the same data with its link
        self.assertEqual(sessions.end_sessions(member), 1)

    def test_a_pending_sign_in_written_without_its_link_waits_on_no_one(self):
        operator = f.user('unlinked-operator')
        key = seed_live_sessions(operator, 1, linked=False, data=pending_data(operator))[0]
        self.assertEqual(store_class()(key).load(), {})
        self.assertEqual(store_class()(store_session(pending_data(operator))).load()[sessions.PENDING_SIGN_IN_KEY]
                         ['user'], str(operator.pk))  # the control: saved through the store

    def test_an_account_id_in_another_spelling_is_indexed_and_ended(self):
        """django.contrib.auth reads the signed-in id with the primary key's to_python, so an upper-case spelling signs
        the account in: the index reads it the same way, and so does end_sessions."""
        member = f.member(f.workspace())
        key = store_session({**signed_in_data(member), SESSION_KEY: str(member.pk).upper()})
        self.assertEqual(live_keys_naming(member), {key})
        self.assertEqual(sessions.end_sessions(member), 1)
        self.assertFalse(Session.objects.filter(session_key=key).exists())


# --- avail-0: what the revision before release 1 and the installer leave behind is harmless -------------------------------

@override_settings(STORAGES=PLAIN_STATIC)
class StaleLinkTests(TestCase):
    def test_a_sign_out_by_the_revision_before_release_1_leaves_a_link_nothing_trusts(self):
        member = f.member(f.workspace())
        browser = Client()
        browser.force_login(member)
        key = browser.session.session_key
        django_db_store.SessionStore(key).delete()  # the older revision's own store: nothing refuses it
        self.assertFalse(Session.objects.filter(session_key=key).exists())
        self.assertTrue(models.SessionAccountLink.objects.filter(session_key=key).exists())
        self.assertEqual(sessions.end_sessions(member), 0)  # a link is never taken for a session
        self.assertFalse(models.SessionAccountLink.objects.filter(session_key=key).exists())

    def test_the_installers_delete_of_every_session_leaves_links_nothing_trusts(self):
        members = [f.member(f.workspace()) for _ in range(2)]
        for member in members:
            Client().force_login(member)
        with connection.cursor() as cursor:
            cursor.execute('DELETE FROM django_session')  # a forward from a revision before release 1
        self.assertEqual(models.SessionAccountLink.objects.count(), 2)
        again = Client()
        again.force_login(members[0])
        self.assertEqual(again.get('/api/session').status_code, 200)
        self.assertEqual([sessions.end_sessions(member) for member in members], [1, 0])
        self.assertFalse(models.SessionAccountLink.objects.exists())

    def test_the_revision_before_release_1_keeps_its_sessions_on_the_new_schema(self):
        member = f.member(f.workspace())
        old = django_db_store.SessionStore()
        old.update(signed_in_data(member))
        old.create()  # its own store, which writes no link
        self.assertEqual(django_db_store.SessionStore(old.session_key).load()[SESSION_KEY], str(member.pk))
        old['counted'] = 1
        old.save()
        old.cycle_key()
        self.assertEqual(django_db_store.SessionStore(old.session_key).load()['counted'], 1)
        old.flush()
        self.assertFalse(Session.objects.exists())

    def test_both_stores_read_each_others_session_data(self):
        """The site's store keeps Django's class name, so its key salt and its encoding are the older revision's."""
        data = {'synthetic': 'value'}
        self.assertEqual(store_class()().decode(django_db_store.SessionStore().encode(data)), data)
        self.assertEqual(django_db_store.SessionStore().decode(store_class()().encode(data)), data)


@override_settings(STORAGES=PLAIN_STATIC)
class MaintenanceLinkTests(TestCase):
    def test_the_daily_maintenance_removes_links_whose_session_is_gone_or_expired(self):
        from studio import session_store
        member = f.member(f.workspace())
        keys = [store_session(signed_in_data(member)) for _ in range(3)]
        Session.objects.filter(session_key=keys[0]).delete()  # gone, as an older revision or the installer leaves it
        Session.objects.filter(session_key=keys[1]).update(expire_date=timezone.now() - timedelta(minutes=1))
        with tempfile.TemporaryDirectory() as scratch, override_settings(ORIGINALS_DIR=Path(scratch) / 'originals'), \
                mock.patch('tempfile.gettempdir', return_value=scratch):
            counts = maintenance.run_daily()
        self.assertEqual(counts['session_links_pruned'], 2)
        self.assertEqual(models.SecurityEvent.objects.get(event=maintenance.DAILY_EVENT).data['session_links_pruned'], 2)
        self.assertEqual(list(models.SessionAccountLink.objects.values_list('session_key', flat=True)), [keys[2]])
        self.assertEqual(session_store.prune_session_links(), 0)


@override_settings(STORAGES=PLAIN_STATIC)
class AsyncStoreTests(TestCase):
    def test_the_async_methods_keep_the_links_and_refuse_the_unindexed(self):
        member = f.member(f.workspace())
        store = store_class()()
        store.update(signed_in_data(member))
        async_to_sync(store.asave)()
        key = store.session_key
        self.assertTrue(models.SessionAccountLink.objects.filter(session_key=key).exists())
        self.assertEqual(async_to_sync(store_class()(key).aload)()[SESSION_KEY], str(member.pk))
        async_to_sync(store.acycle_key)()
        self.assertTrue(models.SessionAccountLink.objects.filter(session_key=store.session_key).exists())
        self.assertFalse(models.SessionAccountLink.objects.filter(session_key=key).exists())
        async_to_sync(store.adelete)()
        self.assertFalse(models.SessionAccountLink.objects.exists())
        unlinked = seed_live_sessions(member, 1, linked=False)[0]
        self.assertEqual(async_to_sync(store_class()(unlinked).aload)(), {})


class StoreContractTests(SimpleTestCase):
    def test_the_migration_is_judged_safe_by_the_installers_own_gate(self):
        sys.path.insert(0, str(Path(MIGRATIONS[0]).parents[1] / 'ops'))
        import install
        verdicts = install.migration_safety(Path(MIGRATIONS[0]))
        self.assertTrue(all(verdict['safe'] for verdict in verdicts.values()), verdicts)
        self.assertIn('SessionAccountLink: a new table no older revision reads',
                      verdicts['0018_r1_availability']['why'])

    def test_the_store_the_site_runs_is_the_one_end_sessions_accepts(self):
        from studio import second_factor, session_store
        self.assertEqual(settings.SESSION_ENGINE, 'studio.session_store')
        self.assertEqual(sessions.SESSION_STORES, ('studio.session_store',))
        self.assertEqual((session_store.SIGNED_IN, session_store.SIGNED_IN_ADMIN, session_store.PENDING,
                          session_store.SETUP),  # each door its own kind (repair round 2, sessions-1)
                         (models.SessionAccountLink.SIGNED_IN, models.SessionAccountLink.SIGNED_IN_ADMIN,
                          models.SessionAccountLink.PENDING, models.SessionAccountLink.SETUP))
        self.assertEqual((second_factor.PENDING, second_factor.ENROLMENT),
                         (sessions.PENDING_SIGN_IN_KEY, sessions.SETUP_KEY))
        self.assertEqual(session_store.SessionStore.__qualname__, django_db_store.SessionStore.__qualname__)
        for engine in ('django.contrib.sessions.backends.db', 'django.contrib.sessions.backends.cached_db'):
            with self.subTest(engine=engine), self.settings(SESSION_ENGINE=engine):
                with self.assertRaises(sessions.Refused):
                    sessions.end_sessions(mock.Mock(pk=uuid.uuid4()))


# --- avail-3: the read records - bounded growth per session, and the reads page on an index -----------------------------

from tests.test_read_audit import TITLE_MARKER, ReadCase, member_client  # noqa: E402 - the read records' own fixtures

LIST = '/api/encounters'


class ListRepeatTests(ReadCase):
    """The finding's input: one member's GET /api/encounters again and again. One session listing the same practice's
    list again within READ_AUDIT_LIST_REPEAT_SECONDS adds no row: its record counts the repeats and the latest time."""

    def lists(self):
        return self.rows(view=read_audit.MEMBER_LIST)

    def at(self, start, seconds):
        return mock.patch.object(timezone, 'now', return_value=start + timedelta(seconds=seconds))

    def start(self):
        """Now - or, when now is less than two minutes before UTC midnight, half a minute after it: a repeat is counted
        only on a record of its own UTC day (refutation round 2, phi-3), so these reads, at most 61 s apart, fall on one
        day whenever the suite runs. Never earlier than now: a session's times are never in the future."""
        now = timezone.now()
        if (now + timedelta(minutes=2)).date() != now.date():
            return now.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1, seconds=30)
        return now

    def test_one_session_listing_again_and_again_is_one_record_with_a_count(self):
        start = self.start()
        for second in range(0, 50, 10):  # five reads in 40 seconds
            with self.at(start, second):
                self.assertEqual(self.member.get(LIST).status_code, 200)
        (first,) = self.lists()
        repeat = models.AccessRecordRepeat.objects.get(record_id=first.pk)
        self.assertEqual((repeat.repeats, repeat.last_at, first.as_of), (4, start + timedelta(seconds=40), start))
        # what an auditor reads: who, the practice, how many rows, from when to when, how many times - and since release
        # 2 (R2-21) which documents, in the order shown, and which list and part of it
        self.assertEqual((first.actor_id, first.workspace_id, first.count, first.outcome),
                         (self.reviewer.pk, self.ws.pk, self.ws.encounters.count(), read_audit.SERVED))
        self.assertEqual((first.encounter_ids, first.filters),
                         ([str(self.text.pk), str(self.enc.pk)], {'list': 'documents', 'before': None}))
        with self.at(start, 61):  # past the window: a record of its own
            self.member.get(LIST)
        self.assertEqual(len(self.lists()), 2)

    def test_anything_new_in_a_list_read_is_a_record_of_its_own(self):
        start = self.start()
        with self.at(start, 0):
            self.member.get(LIST)
        with self.at(start, 1):
            member_client(self.reviewer).get(LIST)  # another session of the same person
            self.member.get(LIST, REMOTE_ADDR='198.51.100.9')  # the same session from another address
            member_client(self.viewer).get(LIST)  # another person
        f.encounter(self.ws, self.reviewer, title=f'{TITLE_MARKER} one more synthetic note')
        with self.at(start, 2):
            self.member.get(LIST)  # the practice's list changed: another count
        self.assertEqual(len(self.lists()), 5)
        self.assertFalse(models.AccessRecordRepeat.objects.exists())

    def test_the_same_number_of_other_documents_is_a_record_of_its_own(self):
        # release 2 (R2-21): a list record names its documents, so a read showing as many documents - but others, or the
        # same in another order - is its own record, where release 1's rule (count and filters) counted it a repeat
        start = self.start()
        with self.at(start, 0):
            self.member.get(LIST)
        swapped = f.encounter(self.ws, self.reviewer, title=f'{TITLE_MARKER} another synthetic note')
        models.Encounter.objects.filter(pk=self.text.pk).update(destroyed_at=timezone.now(), title='')
        with self.at(start, 1):
            self.member.get(LIST)
        models.Encounter.objects.filter(pk=swapped.pk).update(created_at=self.enc.created_at - timedelta(seconds=1))
        with self.at(start, 2):
            self.member.get(LIST)
        records = self.lists()
        self.assertEqual([row.count for row in records], [2, 2, 2])
        self.assertEqual([row.encounter_ids for row in records],
                         [[str(self.text.pk), str(self.enc.pk)], [str(swapped.pk), str(self.enc.pk)],
                          [str(self.enc.pk), str(swapped.pk)]])
        self.assertFalse(models.AccessRecordRepeat.objects.exists())

    def test_a_later_page_again_within_the_window_is_counted_and_after_it_or_midnight_is_its_own(self):
        for index in range(50):  # 52 documents: a later page of 2
            f.encounter(self.ws, self.reviewer, title=f'{TITLE_MARKER} synthetic page note {index}')
        start = self.start()
        with self.at(start, 0):
            later = f'{LIST}?before={self.member.get(LIST).json()["next"]}'
        for second in (1, 30, 59):
            with self.at(start, second):
                self.assertEqual(len(self.member.get(later).json()['encounters']), 2)
        pages = [row for row in self.lists() if row.filters['before']]
        self.assertEqual(len(pages), 1)
        self.assertEqual(models.AccessRecordRepeat.objects.get(record_id=pages[0].pk).repeats, 2)
        with self.at(start, 62):  # past the window of the page's record (made at 1 s): a record of its own
            self.member.get(later)
        self.assertEqual(len([row for row in self.lists() if row.filters['before']]), 2)
        # over UTC midnight, in a session signed in a moment before it (a session's times are never in the future, and
        # the next midnight may be past this session's cap)
        midnight = (start + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
        with self.at(midnight - timedelta(seconds=5), 0):
            evening = member_client(self.reviewer)
        with self.at(midnight - timedelta(seconds=1), 0):
            self.assertEqual(evening.get(later).status_code, 200)
        with self.at(midnight, 0):  # 1 s later, a new UTC day: a record of its own, not a repeat
            self.assertEqual(evening.get(later).status_code, 200)
        pages = [row for row in self.lists() if row.filters['before']]
        self.assertEqual(len(pages), 4)
        self.assertFalse(models.AccessRecordRepeat.objects.filter(record_id__in=[row.pk for row in pages[2:]]).exists())

    def test_every_detail_view_and_download_read_still_writes_its_own_record(self):
        start = self.start()
        reads = self.reads()
        for second in range(3):
            with self.at(start, second):
                for kind, url in reads.items():
                    self.assertEqual(self.member.get(url).status_code, 200, kind)
        for kind in reads:
            with self.subTest(kind=kind):
                self.assertEqual(len(self.rows(view=kind)), 1 if kind == read_audit.MEMBER_LIST else 3)

    def test_a_repeat_whose_count_cannot_be_written_serves_nothing(self):
        # its three lists on one UTC day, as its siblings' (refutation round 4, rows-2: on the real clock, a midnight
        # between the first list and the second made the second a new day's read, served with a row of its own)
        start = self.start()
        with self.at(start, 0):
            self.assertEqual(self.member.get(LIST).status_code, 200)

        class CountFails:
            ops = connection.ops

            def cursor(self):
                raise DatabaseError('synthetic count failure')
        with self.at(start, 1), mock.patch.object(read_audit, 'connection', CountFails()):
            answer = self.member.get(LIST)
        self.assertEqual((answer.status_code, answer.json()['error']), (503, read_audit.NOT_RECORDED))
        self.assertNotIn(TITLE_MARKER.encode(), answer.content)
        with self.at(start, 2):
            self.assertEqual(self.member.get(LIST).status_code, 200)  # the control: counted again
        self.assertEqual(models.AccessRecordRepeat.objects.get().repeats, 1)


@override_settings(STORAGES=PLAIN_STATIC)
class ReadsPageIndexTests(TestCase):
    """The finding's other half: the console's reads page read the whole table unfiltered, by kind and by day. Each of
    its views now reads an index, a rare kind's included."""

    def window_query(self, path):
        with CaptureQueriesContext(connection) as seen:
            self.assertEqual(self.ops.get(path).status_code, 200)
        found = [item['sql'] for item in seen.captured_queries if 'FROM "studio_accessrecord"' in item['sql']
                 and 'ORDER BY "studio_accessrecord"."created_at" DESC' in item['sql'] and 'LIMIT 101' in item['sql']]
        self.assertEqual(len(found), 1, path)
        return found[0]

    def plan(self, sql):
        with connection.cursor() as cursor:
            cursor.execute('EXPLAIN ' + sql)
            return '\n'.join(row[0] for row in cursor.fetchall())

    def test_every_view_of_the_reads_page_reads_an_index_not_the_table(self):
        ws = f.workspace()
        member = f.member(ws)
        kinds = [read_audit.MEMBER_LIST] * 19 + [read_audit.MEMBER_DETAIL]
        models.AccessRecord.objects.bulk_create([models.AccessRecord(
            host='cpt', view=kinds[index % 20], actor_id=member.pk, actor_kind='human', actor_role='reviewer',
            workspace_id=ws.pk, count=3, outcome=read_audit.SERVED) for index in range(20_000)], batch_size=5000)
        operator = f.user('reads-auditor')
        self.ops = ops.admin_client(operator)
        self.ops.get('/ops/activity/reads')  # an ops.reads row: the rare kind
        with connection.cursor() as cursor:
            cursor.execute('ANALYZE studio_accessrecord')
        newest = models.AccessRecord.objects.order_by('-created_at', '-pk')[150]
        cursor_text = f'{newest.created_at.astimezone(dt_timezone.utc):%Y%m%dT%H%M%S.%fZ}~{newest.pk}'
        today = timezone.now().date().isoformat()
        by_time, by_kind = 'studio_access_time', 'studio_access_view_time'
        for query, index in (('', by_time), ('?kind=member.list', None), ('?kind=ops.reads', by_kind),
                             (f'?day={today}', by_time), ('?day=2001-01-01', by_time),
                             (f'?kind=ops.reads&day={today}', by_kind), (f'?before={cursor_text}', by_time)):
            with self.subTest(query=query):
                plan = self.plan(self.window_query('/ops/activity/reads' + query))
                self.assertNotIn('Seq Scan on studio_accessrecord', plan)
                self.assertIn(index or 'studio_access', plan)  # a common kind may read either index


# --- avail-5: sign-in rows read by an index, however many one name holds ---------------------------------------------------

from studio import customer, throttle  # noqa: E402


@override_settings(STORAGES=PLAIN_STATIC)
class SignInRowsTests(TestCase):
    """The finding's input, scaled: one owner's own right-password sign-ins hold most of LoginAttempt."""

    def setUp(self):
        self.ws = f.workspace()
        self.owner = f.member(self.ws, role=models.Membership.OWNER)
        self.colleague = f.member(self.ws)
        key = models.LoginAttempt.key_of  # each row's client key, as release 1 writes every row (refutation round 2)
        rows = [models.LoginAttempt(username=self.owner.username, client=f'203.0.113.{index % 200}', succeeded=True,
                                    client_key=key(f'203.0.113.{index % 200}'), door='cpt',
                                    outcome=models.LoginAttempt.SIGNED_IN) for index in range(20_000)]
        rows += [models.LoginAttempt(username=f'unknown-{index}', client='198.51.100.7', succeeded=False, door='cpt',
                                     client_key='198.51.100.7', outcome=models.LoginAttempt.UNKNOWN_ACCOUNT)
                 for index in range(2_000)]
        rows.append(models.LoginAttempt(username=self.colleague.username, client='192.0.2.44', succeeded=True,
                                        client_key='192.0.2.44', door='cpt', outcome=models.LoginAttempt.SIGNED_IN))
        models.LoginAttempt.objects.bulk_create(rows, batch_size=5000)
        with connection.cursor() as cursor:  # 12 days of them, as the lens seeded them (60 a minute)
            cursor.execute("UPDATE studio_loginattempt SET created_at = now() - random() * interval '12 days'")
        self.newest_client = '203.0.113.250'  # the owner's newest sign-in, from an address no other row holds
        models.LoginAttempt.objects.create(username=self.owner.username, client=self.newest_client, succeeded=True,
                                           door='cpt', outcome=models.LoginAttempt.SIGNED_IN)
        with connection.cursor() as cursor:
            cursor.execute('ANALYZE studio_loginattempt')

    def plan(self, sql, *, analyze=False, seqscan=True):
        """The plan of ``sql``; without ``seqscan``, planned with the sequential scan off, inside the test's own
        transaction, and the setting as it was again for the next plan."""
        with connection.cursor() as cursor:
            if not seqscan:
                cursor.execute('SHOW enable_seqscan')
                before = cursor.fetchone()[0]
                cursor.execute('SET LOCAL enable_seqscan = off')
            try:
                cursor.execute(('EXPLAIN (ANALYZE, BUFFERS OFF) ' if analyze else 'EXPLAIN ') + sql)
                return '\n'.join(row[0] for row in cursor.fetchall())
            finally:
                if not seqscan:
                    cursor.execute(f'SET LOCAL enable_seqscan = {before}')

    def sql_of(self, call, needle):
        with CaptureQueriesContext(connection) as seen:
            call()
        found = [item['sql'] for item in seen.captured_queries
                 if 'FROM "studio_loginattempt"' in item['sql'] and needle in item['sql']]
        self.assertTrue(found, needle)
        return found

    def test_the_sign_ins_page_reads_an_index_by_time_and_by_result(self):
        auditor = ops.admin_client(f.user('sign-ins-auditor'))
        newest = models.LoginAttempt.objects.order_by('-created_at', '-pk')[150]
        cursor_text = f'{newest.created_at.astimezone(dt_timezone.utc):%Y%m%dT%H%M%S.%fZ}~{newest.pk}'
        for query, index in (('', 'studio_login_time'), ('?result=failed', 'studio_login_result_time'),
                             ('?result=succeeded', None),  # most rows: either index, filtered, is the plan
                             (f'?before={cursor_text}', 'studio_login_time')):
            with self.subTest(query=query):
                (sql,) = self.sql_of(lambda: self.assertEqual(
                    auditor.get('/ops/activity/sign-ins' + query).status_code, 200), 'LIMIT 101')
                plan = self.plan(sql)
                self.assertNotIn('Seq Scan on studio_loginattempt', plan)
                self.assertIn(index or 'studio_login_', plan)

    def test_a_case_insensitive_name_is_read_by_an_index_never_the_table(self):
        # the inflated name: clear_failures reads its last day of rows, through whichever index bounds them best (the
        # name holds most rows, so the day's own index may be the narrower one). At this scale the planner's own choice
        # for that read sits within a few per cent of a sequential scan once the table holds the dead rows earlier tests
        # leave, and the seeding's random times move it further (one full suite in eight picked the scan: release 3.2's
        # final build, its run 1). So the read is planned with the sequential scan off, in this test's own transaction
        # (release 3.2's final fix, its second repair, at the lead's request): a sequential scan is then planned only
        # when no index can serve the read at all, and the index condition must bound the read by the day - a read of
        # the whole table, or of the name's every row, fails here as it failed before
        (sql,) = self.sql_of(lambda: throttle.clear_failures(self.owner.username.upper()), 'UPPER(')
        plan = self.plan(sql, seqscan=False)
        self.assertNotIn('Seq Scan on studio_loginattempt', plan)
        self.assertRegex(plan, r'Index Cond: .*\bcreated_at >= ', plan)  # the day bounds the index read
        # an ordinary name beside it: only the case-insensitive index finds it - in clear_failures, and in the
        # disposal's hashing of a closed account's rows (username__iexact with no time bound)
        name = self.colleague.username.upper()
        (bounded,) = self.sql_of(lambda: throttle.clear_failures(name), 'UPPER(')
        (unbounded,) = self.sql_of(lambda: list(models.LoginAttempt.objects.filter(username__iexact=name)
                                                .values_list('pk', flat=True)), 'UPPER(')
        for sql in (bounded, unbounded):
            with self.subTest(sql=sql[-90:]):
                plan = self.plan(sql)
                self.assertNotIn('Seq Scan on studio_loginattempt', plan)
                self.assertIn('studio_login_upper_name_time', plan)

    def test_the_latest_sign_ins_read_one_row_a_name_and_answer_as_before(self):
        from django.db.models import Max
        names = [self.owner.username, self.colleague.username, 'never-signed-in']
        shipped = dict(models.LoginAttempt.objects.filter(succeeded=True, username__in=names).values('username')
                       .annotate(last=Max('created_at')).values_list('username', 'last'))  # every succeeded row
        self.assertEqual(models.LoginAttempt.objects.latest_sign_ins(names), shipped)
        self.assertEqual(customer.last_sign_ins(names), shipped)
        # every name in one statement (refutation round 2, phi-0), each name's lookup one row of the partial index
        (sql,) = self.sql_of(lambda: models.LoginAttempt.objects.latest_sign_ins(names), 'LIMIT 1')
        plan = self.plan(sql, analyze=True)
        scans = [line for line in plan.splitlines() if re.search(r'Scan.* on studio_loginattempt', line)]
        self.assertTrue(scans, plan)
        for line in scans:
            self.assertIn('studio_login_name_signed_in', line)
            self.assertNotRegex(line, r'actual time=\S+ rows=(?:[2-9]|\d{2,}) ')  # at most one row a name

    def test_a_known_address_is_one_index_row_however_many_times_the_name_signed_in(self):
        # refutation round 2 (regression-1): the bounded read this test pinned (the name's newest 1,000 sign-ins) left an
        # older address out; the read is now exact, and still one index row: any address the name signed in from, the
        # oldest among its 20,000 rows included, and the newest
        since = timezone.now() - timedelta(days=settings.KNOWN_DEVICE_DAYS)
        oldest = models.LoginAttempt.objects.filter(username=self.owner.username).order_by('created_at').first().client
        found = models.LoginAttempt.objects.signed_in_from
        for client, known in ((oldest, True), (self.newest_client, True), ('192.0.2.44', False)):
            with self.subTest(client=client):
                self.assertEqual(found(self.owner.username, client, since), known)
                (sql,) = self.sql_of(lambda: found(self.owner.username, client, since), '"client_key" =')
                plan = self.plan(sql, analyze=True)
                self.assertIn('studio_login_name_key_ok', plan)
                read = [int(rows) for rows in re.findall(r'Index (?:Only )?Scan .*? rows=(\d+) loops', plan)]
                self.assertTrue(read and max(read) <= 1, plan)
