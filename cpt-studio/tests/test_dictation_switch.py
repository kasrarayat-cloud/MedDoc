"""The switch and the gate (lane F; DS-4 as revision 5 widens it; D-DB-7; V1-D-23): Dictation installs dark.

To anyone who may not dictate - signed out; signed in while the global switch is off, the practice's latest access row
is off or missing, the practice is closed, the member is a viewer, the member is CPT Studio's automated review agent
(D-DB-7), the membership or the account is inactive, or SYNTHETIC_ONLY is false while dictation.owed.OWED is not empty -
every Dictation URL, by every method, with a current or a stale build, with or without a CSRF token, and the page path
without its slash, answers exactly what an unknown URL ('/dictationx/...') answers the same caller: status, headers,
cookies and body. Every such answer carries microphone=(). Mutation rows F-2 (the gate inside api_view, or
should_append_slash left on), F-3 (may_dictate admitting an agent) and F-4 (on_for not asking SYNTHETIC_ONLY and OWED)
each fail here.

Lane A's routes are not written yet, so this module is also a URLconf: CPT Studio's own routes, plus probe routes in each
shape a Dictation route takes (the page; an API route inside api_view; a download inside api_view(contract=False)).
Every route of the real URLconf whose view is Dictation's joins the probes automatically, and every route of
dictation/urls.py must be reachable and gated outermost, so lane A's routes are held to the same answers the day they
land. A positive control shows the gate admits a doctor for whom on_for holds, and that api_view's 409 and the CSRF
check still reach him behind it.
"""
import ast
import re
import uuid
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.test import Client, TestCase, override_settings
from django.urls import URLPattern, URLResolver, get_resolver, path

from cptstudio import urls as house_urls
from dictation import access, owed
from dictation import urls as dictation_urls
from studio import client_contract, request_meta
from studio.api import api_view
from studio.models import Membership, User
from tests import dictation_support as ds
from tests.support import operator as ops
from tests.test_frontend import PLAIN_STATIC

PROBE_ANSWER = 'synthetic dictation probe'
STALE = 'customer-2026-01-01'
METHODS = ('GET', 'POST', 'PUT', 'DELETE', 'HEAD', 'OPTIONS')
DEFAULT_POLICY = 'camera=(), microphone=(), geolocation=()'


def _probe(request, dictation_id=None):
    return JsonResponse({'probe': PROBE_ANSWER, 'membership': str(request.dictation_membership.pk)})


def _page_probe(request):
    return HttpResponse(f'<p>{PROBE_ANSWER}</p>')


PROBES = [
    path('dictation-probe/', access.dictation_view(_page_probe)),
    path('api/dictation-probe', access.dictation_view(api_view(_probe))),
    path('api/dictation-probe/<uuid:dictation_id>', access.dictation_view(api_view(_probe))),
    path('api/dictation-probe/<uuid:dictation_id>/files/pdf', access.dictation_view(api_view(_probe, contract=False))),
]
urlpatterns = list(house_urls.urlpatterns) + PROBES
URLCONF = __name__


def walk(patterns, prefix=''):
    """(route, callback) of every URLPattern under ``patterns``, includes followed."""
    for pattern in patterns:
        if isinstance(pattern, URLResolver):
            yield from walk(pattern.url_patterns, prefix + str(pattern.pattern))
        elif isinstance(pattern, URLPattern):
            yield prefix + str(pattern.pattern), pattern.callback


# what the practice reads of the documents its doctors signed (D452): for every member, a viewer too, and whatever becomes
# of the switch, so these two views of Dictation's stand outside its gate, and no other (tests/test_dictation_practice.py)
FOR_THE_PRACTICE = {'dictation.practice.index', 'dictation.practice.signed_file'}


def name_of(callback) -> str:
    return f"{getattr(callback, '__module__', '') or ''}.{getattr(callback, '__name__', '')}"


def is_dictations(callback) -> bool:
    name = name_of(callback)
    return name.split('.')[0] == 'dictation' and name not in FOR_THE_PRACTICE


CONVERTER = re.compile(r'<(?:(\w+):)?(\w+)>')


def concrete(route) -> str:
    """A path for ``route``: each converter given a value of its kind (a fresh UUID for uuid)."""
    if route.startswith('^'):
        raise AssertionError(f'{route}: a Dictation route is a path(), never a regular expression (SPEC 3.3)')

    def value(match):
        return {'uuid': str(uuid.uuid4()), 'int': '1'}.get(match.group(1) or 'str', 'synthetic')
    return '/' + CONVERTER.sub(value, route)


def dictation_routes(urlconf):
    """Every Dictation route of ``urlconf``: its Dictation views (lane A's, once included) and, here, the probes."""
    return sorted({route for route, callback in walk(get_resolver(urlconf).url_patterns)
                   if is_dictations(callback) or callback in {pattern.callback for pattern in PROBES}})


def signed_in(user, **headers):
    client = Client(**headers)
    client.force_login(user)
    return ops.mark_signed_in(client, door=request_meta.CPT)


def answer(client, method, url, **headers):
    return client.generic(method, url, data=b'{}', content_type='application/json', **headers)


def cookies(response):
    return {name: (morsel.value, morsel['max-age'], morsel['path'], morsel['secure'], morsel['httponly'],
                   morsel['samesite']) for name, morsel in response.cookies.items()}


@override_settings(ROOT_URLCONF=URLCONF, DICTATION='on')
class GateCase(TestCase):
    def setUp(self):
        self.ws = ds.practice()
        self.doctor, self.membership = ds.reviewer(self.ws)

    def assert_answers_as_unknown(self, client, label, **headers):
        """Every Dictation route, every method, and every slash-ended route without its slash, answer ``client``
        exactly as '/dictationx' plus the same path answers it."""
        routes = dictation_routes(URLCONF)
        self.assertGreaterEqual(len(routes), len(PROBES))
        urls = []
        for route in routes:
            url = concrete(route)
            urls.append(url)
            if url.endswith('/'):
                urls.append(url[:-1])  # the page path without its slash: never a redirect to it
        for url in urls:
            for method in METHODS:
                with self.subTest(caller=label, method=method, url=url):
                    unknown = answer(client, method, '/dictationx' + url, **headers)
                    got = answer(client, method, url, **headers)
                    self.assertEqual(unknown.status_code, 404)
                    self.assertEqual(got.status_code, unknown.status_code)
                    self.assertEqual(got.content, unknown.content)
                    self.assertEqual(dict(got.headers), dict(unknown.headers))
                    self.assertEqual(cookies(got), cookies(unknown))
                    self.assertEqual(got.get('Permissions-Policy'), DEFAULT_POLICY)
                    self.assertNotIn(PROBE_ANSWER.encode(), got.content)

    def member_callers(self, user):
        return {'signed in': (signed_in(user), {}),
                'signed in, current build': (signed_in(user), {'HTTP_' + client_contract.HEADER.upper().replace('-', '_'):
                                                              client_contract.VERSION}),
                'signed in, stale build': (signed_in(user), {'HTTP_' + client_contract.HEADER.upper().replace('-', '_'):
                                                            STALE}),
                'signed in, CSRF enforced, no token': (self.csrf_client(user), {})}

    def csrf_client(self, user):
        client = Client(enforce_csrf_checks=True)
        client.force_login(user)
        return ops.mark_signed_in(client, door=request_meta.CPT)


class ClosedToEveryoneWhoMayNotDictateTests(GateCase):
    def test_signed_out_visitors_get_the_unknown_url_even_while_dictation_is_on(self):
        for label, client in (('signed out', Client()), ('signed out, CSRF enforced', Client(enforce_csrf_checks=True))):
            self.assert_answers_as_unknown(client, label)

    def test_a_doctor_while_the_global_switch_is_off(self):
        with override_settings(DICTATION='off'):
            for label, (client, headers) in self.member_callers(self.doctor).items():
                self.assert_answers_as_unknown(client, f'switch off, {label}', **headers)

    def test_a_doctor_while_the_practices_latest_row_is_off_or_there_is_none(self):
        ds.set_access(self.ws, False)
        for label, (client, headers) in self.member_callers(self.doctor).items():
            self.assert_answers_as_unknown(client, f'row off, {label}', **headers)
        never = ds.practice(on=False)
        user, _ = ds.reviewer(never)
        self.assert_answers_as_unknown(signed_in(user), 'no row')

    def test_a_doctor_of_a_closed_practice(self):
        closed = ds.practice(closed=True)
        user, _ = ds.owner(closed)
        for label, (client, headers) in self.member_callers(user).items():
            self.assert_answers_as_unknown(client, f'closed, {label}', **headers)

    def test_a_viewer(self):
        user, _ = ds.viewer(self.ws)
        for label, (client, headers) in self.member_callers(user).items():
            self.assert_answers_as_unknown(client, f'viewer, {label}', **headers)

    def test_the_automated_review_agent_as_the_installer_provisions_it(self):
        """D-DB-7: the installer provisions 'CPT Studio review agent' as a reviewer in every practice; can_review is
        true for it, and it must never dictate or sign (mutation F-3)."""
        agent, membership = ds.agent(self.ws)
        self.assertTrue(membership.can_review)
        self.assertEqual((agent.actor_kind, membership.role), (User.AGENT, Membership.REVIEWER))
        for label, (client, headers) in self.member_callers(agent).items():
            self.assert_answers_as_unknown(client, f'agent, {label}', **headers)
        owner_agent, _ = ds.member(self.ws, Membership.OWNER, kind=User.AGENT)
        self.assert_answers_as_unknown(signed_in(owner_agent), 'agent as owner')

    def test_an_inactive_membership_or_account(self):
        user, _ = ds.reviewer(self.ws, active=False)
        self.assert_answers_as_unknown(signed_in(user), 'membership inactive')
        self.doctor.is_active = False
        self.doctor.save(update_fields=['is_active'])
        self.assert_answers_as_unknown(signed_in(self.doctor), 'account inactive')

    def test_everyone_while_synthetic_only_is_lifted_and_dictation_still_owes_its_real_patient_work(self):
        """V1-D-23 (mutation F-4): a release that lifts SYNTHETIC_ONLY without Dictation's owed work leaves it dark."""
        self.assertTrue(owed.OWED)
        with override_settings(SYNTHETIC_ONLY=False):
            for label, (client, headers) in self.member_callers(self.doctor).items():
                self.assert_answers_as_unknown(client, f'synthetic-only lifted, {label}', **headers)


class TheDoctorIsAdmittedTests(GateCase):
    """The control: a doctor for whom on_for holds reaches the view, and the layers inside the gate still answer him."""

    def test_a_doctor_reaches_each_probe_with_his_membership(self):
        client = signed_in(self.doctor)
        header = {'HTTP_' + client_contract.HEADER.upper().replace('-', '_'): client_contract.VERSION}
        page = client.get('/dictation-probe/')
        self.assertEqual((page.status_code, page.content), (200, f'<p>{PROBE_ANSWER}</p>'.encode()))
        for url in ('/api/dictation-probe', f'/api/dictation-probe/{uuid.uuid4()}',
                    f'/api/dictation-probe/{uuid.uuid4()}/files/pdf'):
            with self.subTest(url=url):
                got = client.get(url, **header)
                self.assertEqual(got.status_code, 200)
                self.assertEqual(got.json(), {'probe': PROBE_ANSWER, 'membership': str(self.membership.pk)})
                self.assertEqual(got['Permissions-Policy'], DEFAULT_POLICY)  # only lane P's page widens it
        owner, owner_membership = ds.owner(ds.practice())
        self.assertEqual(signed_in(owner).get('/api/dictation-probe', **header).json()['membership'],
                         str(owner_membership.pk))

    def test_api_views_contract_and_the_csrf_check_answer_him_behind_the_gate(self):
        stale = {'HTTP_' + client_contract.HEADER.upper().replace('-', '_'): STALE}
        got = signed_in(self.doctor).get('/api/dictation-probe', **stale)
        self.assertEqual((got.status_code, got.json()), (409, client_contract.OUTDATED))
        # a download is outside the contract (contract=False), as the house's downloads are
        self.assertEqual(signed_in(self.doctor).get(f'/api/dictation-probe/{uuid.uuid4()}/files/pdf', **stale)
                         .status_code, 200)
        current = {'HTTP_' + client_contract.HEADER.upper().replace('-', '_'): client_contract.VERSION}
        refused = self.csrf_client(self.doctor).post('/api/dictation-probe', **current)
        self.assertEqual(refused.status_code, 403)  # csrf_protect runs after the gate, for the doctor only
        self.assertNotIn(PROBE_ANSWER.encode(), refused.content)

    def test_the_page_path_without_its_slash_is_never_redirected_even_for_him(self):
        got = signed_in(self.doctor).get('/dictation-probe')
        self.assertEqual(got.status_code, 404)
        self.assertNotIn('Location', got)


@override_settings(STORAGES=PLAIN_STATIC)
class SignInTests(GateCase):
    def test_whoever_signs_in_where_a_doctors_dictation_tab_was_sent_comes_to_a_page_that_there_is_for_them(self):
        """The sign-in names the Dictation page as the next one; at a shared computer somebody without it may sign in there."""
        elsewhere, _ = ds.owner(ds.practice(on=False))
        for user, address, lands in (
                (self.doctor, '/dictation/', '/dictation/'), (self.doctor, '/dictation/#/x/back', '/dictation/#/x/back'),
                (ds.viewer(self.ws)[0], '/dictation/', '/'), (ds.viewer(self.ws)[0], '/dictation/#/x/back', '/'),
                (elsewhere, '/dictation/', '/'), (elsewhere, '/signed/', '/signed/'), (elsewhere, '/', '/')):
            with self.subTest(user.username, address=address):
                client = Client(HTTP_HOST='cpt.quillmd.com')
                came = client.post('/login/', {'username': user.username, 'password': 'synthetic-pass-123!', 'next': address})
                self.assertEqual((came.status_code, came['Location']), (302, lands))
                self.assertEqual(client.get(lands).status_code, 200)


class RoutesAreGatedTests(GateCase):
    def test_every_route_of_dictations_urlconf_is_reachable_and_gated_outermost(self):
        """Lane A's dictation/urls.py: each route's callback is the gate itself (GATE_MARK names the callback), never a
        decorator around it, and each is reachable from CPT Studio's own URLconf."""
        reachable = {callback for _, callback in walk(get_resolver(settings.ROOT_URLCONF).url_patterns)}
        for route, callback in walk(dictation_urls.urlpatterns):
            with self.subTest(route=route):
                self.assertIs(getattr(callback, access.GATE_MARK, None), callback)
                self.assertTrue(getattr(callback, 'csrf_exempt', False))
                self.assertIs(getattr(callback, 'should_append_slash', True), False)
                self.assertIn(callback, reachable)
        for pattern in PROBES:  # the probes are built the way lane A builds its routes
            self.assertIs(getattr(pattern.callback, access.GATE_MARK), pattern.callback)

    def test_of_dictations_views_only_the_practices_two_stand_outside_the_gate(self):
        outside = {name_of(callback) for _, callback in walk(get_resolver(settings.ROOT_URLCONF).url_patterns)
                   if name_of(callback).startswith('dictation.') and getattr(callback, access.GATE_MARK, None) is not callback}
        self.assertEqual(outside, FOR_THE_PRACTICE)

    def test_a_decorator_put_around_the_gate_loses_the_mark(self):
        """The control for the test above: api_view outside the gate copies the mark (functools.wraps) but it then
        names the inner wrapper, so the check refuses it."""
        wrong = api_view(access.dictation_view(_probe))
        self.assertTrue(getattr(wrong, access.GATE_MARK))
        self.assertIsNot(getattr(wrong, access.GATE_MARK), wrong)


class OnForTests(TestCase):
    """on_for's five conditions, read at call time; may_dictate's person-only rule (D-DB-7)."""

    def setUp(self):
        self.ws = ds.practice()
        _, self.membership = ds.reviewer(self.ws)

    def fresh(self, membership):
        return Membership.objects.select_related('workspace', 'user').get(pk=membership.pk)

    @override_settings(DICTATION='on')
    def test_each_condition_alone_turns_it_off(self):
        self.assertTrue(access.on_for(self.fresh(self.membership)))
        with override_settings(DICTATION='off'):
            self.assertFalse(access.on_for(self.fresh(self.membership)))
        ds.set_access(self.ws, False)
        self.assertFalse(access.on_for(self.fresh(self.membership)))
        ds.set_access(self.ws, True)  # the latest row decides
        self.assertTrue(access.on_for(self.fresh(self.membership)))
        self.ws.closed_at = self.ws.created_at
        self.ws.save(update_fields=['closed_at'])
        self.assertFalse(access.on_for(self.fresh(self.membership)))

    @override_settings(DICTATION='on')
    def test_may_dictate_is_an_active_owner_or_reviewer_who_is_a_person(self):
        cases = {
            'reviewer': (ds.reviewer(self.ws), True), 'owner': (ds.owner(self.ws), True),
            'viewer': (ds.viewer(self.ws), False), 'agent reviewer': (ds.agent(self.ws), False),
            'agent owner': (ds.member(self.ws, Membership.OWNER, kind=User.AGENT), False),
            'inactive reviewer': (ds.reviewer(self.ws, active=False), False),
        }
        for label, ((user, membership), expected) in cases.items():
            with self.subTest(member=label):
                self.assertIs(access.may_dictate(self.fresh(membership)), expected)
                self.assertIs(access.on_for(self.fresh(membership)), expected)
        user, membership = ds.reviewer(self.ws)
        user.is_active = False
        user.save(update_fields=['is_active'])
        self.assertFalse(access.may_dictate(self.fresh(membership)))
        self.assertFalse(access.may_dictate(None))

    @override_settings(DICTATION='on')
    def test_synthetic_only_and_owed_are_read_at_call_time(self):
        membership = self.fresh(self.membership)
        self.assertTrue(owed.OWED)
        with override_settings(SYNTHETIC_ONLY=False):
            self.assertFalse(access.on_for(membership))
            with mock.patch.object(owed, 'OWED', ()):
                self.assertTrue(access.on_for(membership))  # with nothing owed, the other four conditions decide
                with override_settings(DICTATION='off'):
                    self.assertFalse(access.on_for(membership))
                ds.set_access(self.ws, False)
                self.assertFalse(access.on_for(membership))
        ds.set_access(self.ws, True)
        self.assertTrue(access.on_for(membership))  # SYNTHETIC_ONLY back on: owed items do not matter

    def test_owed_names_revision_fives_items(self):
        """Five of its eleven are built: the doctor's own document, the practice's way to every signed one, what is
        signed in a leaving practice's export, the legal hold, and the passkey a signature asks for. One is decided: a
        recording is not scanned for malware (DA-13). The key per recording is built; its item now asks for the sealing
        that uses it."""
        self.assertEqual(len(owed.OWED), 5)
        self.assertEqual(len(set(owed.OWED)), 5)
        for words in ('FILES_ENCRYPTION on', 'accuracy harness', 'Zero Retention Mode', 'pre-roll', 'moderate sedation'):
            with self.subTest(item=words):
                self.assertEqual(sum(words in item for item in owed.OWED), 1)


class OneReaderTests(TestCase):
    """SPEC 3.11: nothing but dictation/access.py (and the settings that define it) reads settings.DICTATION."""
    ALLOWED = {'dictation/access.py', 'cptstudio/settings.py'}
    NAMES = ('DICTATION', 'CPT_STUDIO_DICTATION')

    def reads(self, source):
        found = []
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.Attribute) and node.attr == 'DICTATION':
                found.append(node.lineno)
            elif isinstance(node, ast.Name) and node.id == 'DICTATION':
                found.append(node.lineno)
            elif isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value in self.NAMES:
                found.append(node.lineno)
            elif isinstance(node, ast.ImportFrom) and any(alias.name in ('DICTATION', '*') for alias in node.names) \
                    and node.module == 'cptstudio.settings':
                found.append(node.lineno)
        return found

    def test_the_detector_finds_each_way_of_reading_it(self):
        for source in ('x = settings.DICTATION', "getattr(settings, 'DICTATION')", "os.getenv('CPT_STUDIO_DICTATION')",
                       'from cptstudio.settings import DICTATION', 'from cptstudio.settings import *'):
            with self.subTest(source=source):
                self.assertTrue(self.reads(source))
        for source in ('x = settings.DICTATION_CEILING_USD', '"""DICTATION is read by access only."""'):
            with self.subTest(source=source):
                self.assertFalse(self.reads(source))

    def test_only_access_reads_the_switch(self):
        root = Path(settings.BASE_DIR)
        readers = []
        for top in ('studio', 'dictation', 'cptstudio'):
            for path in sorted((root / top).rglob('*.py')):
                name = path.relative_to(root).as_posix()
                if self.reads(path.read_text(encoding='utf-8')):
                    readers.append(name)
        self.assertEqual(sorted(readers), sorted(self.ALLOWED))


class AccessCommandTests(TestCase):
    """manage.py dictation_access (DS-4; SPEC 3.11; V1-D-23): one append-only row per act, the reason by its sha256, one
    SecurityEvent with ids only; refusals write nothing; the output names each item Dictation still owes."""

    def setUp(self):
        import tempfile
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.reason = Path(self.tmp.name) / 'reason.txt'
        self.reason.write_bytes(b'Ticket 9001: the synthetic test practice tries Dictation.\n')
        self.ws = ds.practice(on=False)

    def act(self, workspace_id, value, *, by='Ada Lovelace', reason=None):
        from io import StringIO
        from django.core.management import call_command
        out = StringIO()
        call_command('dictation_access', '--workspace-id', str(workspace_id), '--access', value, '--reason-file',
                     str(reason or self.reason), '--by', by, stdout=out)
        return out.getvalue()

    def rows(self, workspace):
        from dictation.models import DictationAccess
        return list(DictationAccess.objects.filter(workspace=workspace).order_by('id').values_list('on', 'by',
                                                                                                  'reason_sha256'))

    def events(self):
        """The acts' SecurityEvents in the order of the rows they record (SecurityEvent's key is a UUID, whose order
        is random: the access row's id is the act's order)."""
        from studio.models import SecurityEvent
        return sorted(SecurityEvent.objects.filter(event='dictation.access_set'), key=lambda event: event.data['row'])

    def test_on_then_off_append_rows_and_the_latest_decides(self):
        import hashlib
        digest = hashlib.sha256(self.reason.read_bytes()).hexdigest()
        said = self.act(self.ws.pk, 'on')
        self.assertIn(f'Dictation for practice {self.ws.pk}: on', said)
        self.assertTrue(access.practice_on(self.ws.pk))
        self.act(self.ws.pk, 'off')
        self.assertFalse(access.practice_on(self.ws.pk))
        self.assertEqual(self.rows(self.ws), [(True, 'Ada Lovelace', digest), (False, 'Ada Lovelace', digest)])
        events = self.events()
        self.assertEqual([(event.workspace_id, event.actor_label, event.data['access'], event.data['previous'])
                          for event in events],
                         [(self.ws.pk, 'Ada Lovelace', 'on', 'none'), (self.ws.pk, 'Ada Lovelace', 'off', 'on')])
        for event in events:  # ids and states only: no reason, no practice name
            self.assertEqual(set(event.data), {'access', 'row', 'previous'})
            self.assertNotIn('Ticket', str(event.data))
            self.assertNotIn(self.ws.name, str(event.data))

    def test_the_output_names_every_owed_item_and_the_switch(self):
        with override_settings(DICTATION='off'):
            said = self.act(self.ws.pk, 'on')
        self.assertIn('The global switch is off', said)
        for item in (*owed.OWED, *owed.VISIT):
            self.assertIn(f'- {item}\n', said)
        self.assertIn(f'Recording a whole visit still owes its real-patient release {len(owed.VISIT)} item(s):\n', said)
        self.assertNotIn('stays dark', said)
        self.assertNotIn('no visit can be started', said)
        with override_settings(SYNTHETIC_ONLY=False, DICTATION='on'):
            said = self.act(self.ws.pk, 'off')
        self.assertIn('SYNTHETIC_ONLY is off, so Dictation stays dark for every member', said)
        self.assertIn('SYNTHETIC_ONLY is off, so no visit can be started until each is settled:', said)
        self.assertNotIn('global switch is off', said)
        self.assertNotIn('Ticket', said)
        with mock.patch.object(owed, 'VISIT', ()):
            self.assertNotIn('whole visit', self.act(self.ws.pk, 'off'))

    def test_refusals_write_nothing(self):
        from django.core.management.base import CommandError
        closed = ds.practice(on=False, closed=True)
        empty = Path(self.tmp.name) / 'empty.txt'
        empty.write_bytes(b'  \n')
        cases = {
            'no such practice': (uuid.uuid4(), 'on', {}),
            'a closed practice switched on': (closed.pk, 'on', {}),
            'an empty reason': (self.ws.pk, 'on', {'reason': empty}),
            'a role as --by': (self.ws.pk, 'on', {'by': 'operator'}),
            'not a uuid': ('Gastroenterology', 'on', {}),
        }
        for label, (workspace_id, value, extra) in cases.items():
            with self.subTest(case=label), self.assertRaises(CommandError) as refused:
                self.act(workspace_id, value, **extra)
            self.assertIn('nothing was recorded', str(refused.exception))
        for workspace in (self.ws, closed):
            self.assertEqual(self.rows(workspace), [])
        self.assertEqual(self.events(), [])

    def test_off_is_never_refused_for_a_practice_that_exists(self):
        closed = ds.practice(on=False, closed=True)
        other_specialty = ds.practice(on=False, slug='neurosurgery')
        for workspace in (closed, other_specialty):
            self.act(workspace.pk, 'off')
            self.assertEqual([row[0] for row in self.rows(workspace)], [False])

    def test_a_practice_of_any_specialty_may_be_switched_on(self):
        """The library holds documents for every specialty and any doctor may dictate any of them (D1304)."""
        for slug in ('ophthalmology-eyes', 'anesthesia', 'neurosurgery'):
            with self.subTest(specialty=slug):
                workspace = ds.practice(on=False, slug=slug)
                self.act(workspace.pk, 'on')
                self.assertTrue(access.practice_on(workspace.pk))
