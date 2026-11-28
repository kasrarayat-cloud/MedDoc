"""Core repair (2026-11-03), decision (l): the customer page's client contract (studio/client_contract.py). A customer API
call that does not name the current page build - a tab left open on the previous release - is answered 409
client_outdated before the view runs; a download (a browser navigation) and the operator console are outside it; every
copy of the value (the server's, the page's app.js, ops/verify_login.py's and the walk's, ops/walk.cjs, and the contract
file the tools read, ops/verification/customer-contract.json) is the same one.

The fix pass's line identity (FIX-SPEC section 1) made the build customer-2026-11-21; the second fix pass (FIX-SPEC-2
section 5) made the build of 2026-11-22: an Undo names the decision it undoes and a download names the round shown, so
a page of the build before it would post an Undo the server refuses and a download that names no round. Its copies
landed in two lanes - the server's and the contract file's (G1), the page's and the tools' (G2) - so in a tree holding
only some of them OneValueTests failed, naming the copy that differed, until both were merged. Release 1
(RELEASE-1-SPEC 3.6) made it the build of 2026-11-24, every copy in one commit, so a tab opened before its install was
told to reload instead of meeting the new API. Release 2 (RELEASE-2-SPEC R2-24 and section 7, D-R2-3) makes it
customer-2026-11-26, every copy in one commit: release 1's page would read a page of a list as the whole list, so it is
told to reload on every list call, and release 1's build is named nowhere in this tree but here, where it is refused
(the old value left in one copy fails that test). Release 3 (FEATURES-SPEC section 7 and R3-1, D-X-43) makes it
customer-2026-11-28, every copy in one commit by lane F (the copy list is git grep -l of release 2's value at the branch
point, 22 files: section 7's table missed ARCHITECTURE.md and tests/frontend/session_news_browser.cjs, which join
VERSION_COPIES): a page of release 2 left open across release 3's install is told to reload, and release 2's build, the
build before this one, is now the one named nowhere but here, where it is refused, beside release 1's."""
from __future__ import annotations

import importlib.util
import json
import os
import re
import uuid
from pathlib import Path

from django.conf import settings
from django.db import connection
from django.test import Client, RequestFactory, SimpleTestCase, TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import Resolver404, resolve

from studio import client_contract, jobs, models, request_meta
from tests.support import coding as f
from tests.support import rounds as r

ROOT = Path(__file__).resolve().parents[1]
# release 3 (FEATURES-SPEC section 7 and R3-1, D-X-43; lane F's build date): the build every copy names
CURRENT_BUILD = 'customer-2026-11-28'
# The build before this one: release 2's (RELEASE-2-SPEC R2-24, D-R2-3), the installed build, what a page left open
# across release 3's switch sends. The name is release 2's, when the build before was release 1's, and is kept so that
# its importers (tests/test_lists.py, and any lane's test written against release 2's tree) keep working: it names the
# build before this one, whichever release made it, never one not yet installed (D-X-43). This module is the only file
# of the tree that names it (OneValueTests.test_the_build_before_this_one_is_named_nowhere_else): another lane's test or
# tool that must name it (a search refused to an earlier page, a bench of an earlier release) imports RELEASE_1_BUILD
# from here, or reads the measured tree's own client_contract.VERSION.
RELEASE_1_BUILD = 'customer-2026-11-26'
# Every build before this one that the tree once named and must name nowhere now: release 1's (RELEASE-1-SPEC 3.6) and
# release 2's, the build before this one
BUILDS_BEFORE = ('customer-2026-11-24', RELEASE_1_BUILD)
# A later page's cursor as a list's `next` gives it (RELEASE-2-SPEC R2-19: the console's format, a UTC time to the
# microsecond and an id, studio.console.CURSOR_RE)
LATER_PAGE_CURSOR = '20261126T101500.123456Z~0b7f3a52-9c1e-4d2a-8f61-2a9e5d0c4b17'
# Generated or installed trees inside cpt-studio/ that are not the tree's own files (cpt-studio/.gitignore and
# deploy/.dockerignore list .runtime too)
NOT_THE_TREES_OWN_FILES = {'.git', '__pycache__', 'node_modules', 'staticfiles', '.venv', 'venv', '.runtime'}
# The sealed acceptance material (docs/gemini-migration/acceptance-a1), which this release's tooling never reads
SEALED_FOLDERS = {'acceptance-a1'}
# Records that name release 1's build because they record it, never a copy of the value: the decisions log, synced from
# the working log, which names release 1's build where it was decided (refutation round 1, compat[1]); as release 1's
# install declaration, outside this tree, is left as written.
RECORDS = {'docs/gemini-migration/DECISIONS.md'}
# Every file that holds a copy of the value: RELEASE-2-SPEC section 7's table, and the two copies release 2 added
# outside it (ARCHITECTURE.md's client-version paragraph; the session-news browser test's own header), which release 3
# lists (FEATURES-SPEC section 7, D-X-43): with this module, the 22 files git grep -l named at release 3's branch point
VERSION_COPIES = (
    'studio/client_contract.py', 'studio/static/studio/app.js', 'ops/verify_login.py', 'ops/walk.cjs',
    'ops/scan_customer.py', 'ops/verification/customer-contract.json', 'tests/test_frontend.py',
    'tests/test_api_customer.py', 'tests/test_stale_actions.py', 'tests/frontend/app.test.cjs',
    'ops/test_verify_login.py', 'ops/test_walk.cjs', 'ops/verification/test_contract_v2.py', 'API.md',
    'CORE-UX-DESIGN.md', 'ops/INSTALL.md', 'studio/api.py', 'studio/customer.py', 'ops/dev_preview_server.cjs',
    'ARCHITECTURE.md', 'tests/frontend/session_news_browser.cjs',
    # Dictation Studio's page script (DS-29, the build plan's D-DB-9): release 3's value until the integration's bump
    'dictation/static/dictation/dictation.js')
# The customer API's downloads, each a browser navigation that sends no header of the page's and so outside the contract
# (studio.client_contract): a report's download and the in-page view of the original (api_view(contract=False)), and the
# record bundle (studio.bundle_api, release 1's D2). ContractTests proves the server serves each without the header
# (the view's own 404 for an id that is not there, never the 409), so OneValueTests lets the walk fetch these, and only
# these, without CLIENT_HEADERS, as the browser does (release 3: lane M's walk fetches the bundle that way). {id} is the
# path's id.
DOWNLOADS = ('/api/reports/{id}/download', '/api/encounters/{id}/original', '/api/encounters/{id}/bundle')


def without_contract(client):
    client.defaults.pop(client_contract.WSGI_KEY, None)
    return client


class ContractTests(TestCase):
    def setUp(self):
        self.ws = f.workspace()
        self.reviewer = f.member(self.ws)

    def signed_in(self, **defaults):
        client = Client(**defaults)
        client.force_login(self.reviewer)
        return client

    def test_the_current_page_build_is_served(self):
        self.assertEqual(self.signed_in().get('/api/session').status_code, 200)

    def test_a_call_naming_no_build_or_another_is_told_to_reload(self):
        for client in (without_contract(self.signed_in()),
                       self.signed_in(**{client_contract.WSGI_KEY: 'customer-2026-10-23'}),
                       self.signed_in(**{client_contract.WSGI_KEY: ''})):
            for method, path in (('get', '/api/session'), ('get', '/api/encounters'),
                                 ('post', '/api/encounters')):
                with self.subTest(path=path, header=client.defaults.get(client_contract.WSGI_KEY)):
                    response = getattr(client, method)(path)
                    self.assertEqual(response.status_code, 409)
                    self.assertEqual(response.json(), client_contract.OUTDATED)

    def test_release_1_s_page_is_told_to_reload_on_every_list_call(self):
        # R2-24: release 1's page would read a page of a list as the whole list, so whatever list it asks for - any
        # list, a later page - is answered 409 before the view runs, and reads nothing (the search is lane S's route)
        client = self.signed_in(**{client_contract.WSGI_KEY: RELEASE_1_BUILD})
        for path in ('/api/session', '/api/encounters', '/api/encounters?list=documents', '/api/encounters?list=queue',
                     '/api/encounters?list=recent', f'/api/encounters?list=documents&before={LATER_PAGE_CURSOR}'):
            with self.subTest(path=path):
                response = client.get(path)
                self.assertEqual((response.status_code, response.json()), (409, client_contract.OUTDATED))

    def test_sign_in_is_asked_first(self):
        self.assertEqual(without_contract(Client()).get('/api/session').status_code, 401)

    def test_a_download_is_a_navigation_and_outside_the_contract(self):
        client = without_contract(self.signed_in())
        # the views run (and answer their own 404 for a report or document that is not there), never 409: every download
        # the walk may fetch without the header (DOWNLOADS) is one the server serves without it. Each is first held to a
        # route the server has: a path that names none is answered the router's 404 too, so the status alone would let
        # a mistyped or removed download pass (lane F's refutation repair round 1: proof FX-3 survived once lane M's
        # walk named the build on its bundle request too, 5c045eb21, and no other check read the list's entries)
        self.assertEqual(len(DOWNLOADS), 3)
        for path in DOWNLOADS:
            with self.subTest(path=path):
                url = path.format(id=uuid.uuid4())
                try:
                    resolve(url)
                except Resolver404:
                    self.fail(f'{path} names no route the server has')
                self.assertEqual(client.get(url).status_code, 404)

    def test_the_operator_console_is_outside_the_contract(self):
        # a member who is no operator is answered the operator gate's 404, never the contract's 409
        self.assertEqual(without_contract(self.signed_in()).get('/ops/').status_code, 404)


class ARefusedPageWritesNothingTests(r.CustomerCase, TestCase):
    """Refutation round 1, item B: every customer API call a release-1 page makes (816045c72 app.js, api()) - the
    session, every list, a later page, a document, a paste, an answer, a decision, a stop, a resume, a retry, an export,
    the team and a member's access - is answered 409 client_outdated before its view runs, so it reads and writes
    nothing: no INSERT, UPDATE or DELETE, and the rows that record or change anything stay as they were. Each call that
    would record or change anything is one its view would act on (a document with questions, a coded document to
    decide, one being coded to stop, a stopped one to resume, a failed round to retry, a whole paste, another coded
    document to export, an owner turning a member's access off), so a guard moved after the view shows. The last five
    were added in refutation round 2 (gates[0]). The page's POST /session/activity (views.activity_ping) is not an API
    call: it is outside the contract by design and answers 200.

    Refutation round 2, gates[2]: before each call, the activity stamp of each signed-in page is made one write window
    (SESSION_ACTIVITY_WRITE_SECONDS) old. Signed in moments before, a call counted as the person's activity would have
    nothing to write (note_activity writes at most once a window), so a session write let through for a refused call
    could not show; with the stamp aged it would be an UPDATE the write check sees. A control at the end shows a call
    the contract lets through does write the aged stamp, so the aging cannot quietly stop working."""
    WATCHED = (models.AccessRecord, models.AccessRecordRepeat, models.Encounter, models.SourceRevision,
               models.CodingRound, models.Job, models.RateWindow, models.AuditEvent, models.SecurityEvent,
               models.CodeDecision)
    WRITES = ('INSERT', 'UPDATE', 'DELETE')

    @staticmethod
    def age_activity_stamps(*pages):
        """Each page's activity stamp one write window old: a call counted as activity would write it."""
        one_window_ago = request_meta.epoch_seconds() - settings.SESSION_ACTIVITY_WRITE_SECONDS
        for signed_in in pages:
            stamp = signed_in.session
            stamp[request_meta.SESSION_LAST_ACTIVE] = one_window_ago
            stamp.save()

    def test_every_call_of_a_release_1_page_is_refused_and_writes_nothing(self):
        coded = self.done()
        exported = self.done(title='Synthetic note to export')
        decided = self.done(title='Synthetic note to decide')
        running = self.started(title='Synthetic note being coded')  # after every done(): run_next claims the next job
        stopped = self.started(title='Synthetic note that was stopped')
        self.assertEqual(self.client_for(self.reviewer).post(f'/api/encounters/{stopped.pk}/stop', data='{}',
                                                             content_type='application/json').status_code, 200)
        owner = f.member(self.ws, role=models.Membership.OWNER)
        failed = self.encounter(title='Synthetic note that could not be coded')
        r.write_round(failed, state_=models.CodingRound.FAILED, failure_kind='busy', error=jobs.FAILURE_TEXT['busy'])
        question = self.client_for(self.reviewer).get(f'/api/encounters/{coded.pk}').json()['questions'][0]['id']
        page = self.client_for(self.reviewer, **{client_contract.WSGI_KEY: RELEASE_1_BUILD})
        owners_page = self.client_for(owner, **{client_contract.WSGI_KEY: RELEASE_1_BUILD})
        answer = {'answers': [{'question_id': question, 'text': 'Yes, from the rectum.'}]}
        decision = {'round': 1, 'line': 'L1', 'code': '45385', 'action': 'approve', 'note': '',
                    'acknowledgement': r.ACKNOWLEDGEMENTS['human']}
        calls = {
            'session': lambda: page.get('/api/session'),
            'list': lambda: page.get('/api/encounters'),
            'documents': lambda: page.get('/api/encounters?list=documents'),
            'queue': lambda: page.get('/api/encounters?list=queue'),
            'recent': lambda: page.get('/api/encounters?list=recent'),
            'a later page': lambda: page.get(f'/api/encounters?list=documents&before={LATER_PAGE_CURSOR}'),
            'a document': lambda: page.get(f'/api/encounters/{coded.pk}'),
            'a paste': lambda: page.post('/api/encounters', {'text': f.NOTE, 'synthetic_attestation': 'yes',
                                                             'insurance': 'medicare', 'client_key': str(uuid.uuid4())}),
            'an answer': lambda: page.post(f'/api/encounters/{coded.pk}/answers', data=json.dumps(answer),
                                           content_type='application/json'),
            'a retry': lambda: page.post(f'/api/encounters/{failed.pk}/retry', data='{}',
                                         content_type='application/json'),
            'an export': lambda: page.post(f'/api/encounters/{exported.pk}/reports', data=json.dumps(
                {'kind': 'draft', 'fmt': 'pdf', 'round': 1}), content_type='application/json'),
            'a decision': lambda: page.post(f'/api/encounters/{decided.pk}/decisions', data=json.dumps(decision),
                                            content_type='application/json'),
            'a stop': lambda: page.post(f'/api/encounters/{running.pk}/stop', data='{}',
                                        content_type='application/json'),
            'a resume': lambda: page.post(f'/api/encounters/{stopped.pk}/resume', data='{}',
                                          content_type='application/json'),
            'the team': lambda: owners_page.get('/api/members'),
            "a member's access": lambda: owners_page.post(f'/api/members/{self.viewer.pk}/access',
                                                          data=json.dumps({'active': False}),
                                                          content_type='application/json'),
        }
        for name, call in calls.items():
            with self.subTest(call=name):
                self.age_activity_stamps(page, owners_page)
                before = {model.__name__: model.objects.count() for model in self.WATCHED}
                with CaptureQueriesContext(connection) as ran:
                    response = call()
                self.assertEqual((response.status_code, response.json()), (409, client_contract.OUTDATED))
                self.assertEqual([query['sql'] for query in ran.captured_queries
                                  if query['sql'].lstrip().upper().startswith(self.WRITES)], [])
                self.assertEqual({model.__name__: model.objects.count() for model in self.WATCHED}, before)
        # the control: with the stamp aged the same way, a call the contract lets through writes it
        for label, signed_in in (('reviewer', page), ('owner', owners_page)):
            with self.subTest(control=label):
                self.age_activity_stamps(signed_in)
                with CaptureQueriesContext(connection) as ran:
                    response = signed_in.get('/api/session', **{client_contract.WSGI_KEY: client_contract.VERSION})
                self.assertEqual(response.status_code, 200)
                self.assertTrue(any(query['sql'].lstrip().startswith('UPDATE "django_session"')
                                    for query in ran.captured_queries))


class OneValueTests(SimpleTestCase):
    def test_the_build_is_the_second_fix_pass_build(self):
        self.assertEqual(client_contract.VERSION, CURRENT_BUILD)

    def test_the_test_package_acts_as_the_current_page(self):
        self.assertEqual(Client().defaults[client_contract.WSGI_KEY], client_contract.VERSION)
        self.assertEqual(RequestFactory().defaults[client_contract.WSGI_KEY], client_contract.VERSION)
        self.assertEqual(client_contract.WSGI_KEY, 'HTTP_X_CPT_STUDIO_CLIENT')

    def test_every_copy_is_the_server_s(self):
        app = (ROOT / 'studio' / 'static' / 'studio' / 'app.js').read_text(encoding='utf-8')
        self.assertIn(f"const CLIENT_HEADER = '{client_contract.HEADER}';", app)
        self.assertIn(f"const CLIENT_VERSION = '{client_contract.VERSION}';", app)
        self.assertRegex(app, r"\[CLIENT_HEADER\]: CLIENT_VERSION")  # api() sends it on every call
        spec = importlib.util.spec_from_file_location('cux_contract_verify_login', ROOT / 'ops' / 'verify_login.py')
        login = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(login)
        self.assertEqual((login.CLIENT_HEADER, login.CLIENT_VERSION), (client_contract.HEADER, client_contract.VERSION))
        walk = (ROOT / 'ops' / 'walk.cjs').read_text(encoding='utf-8')
        self.assertIn(f"const CLIENT_HEADERS = {{ '{client_contract.HEADER}': '{client_contract.VERSION}' }};", walk)
        contract = (ROOT / 'ops' / 'verification' / 'customer-contract.json').read_text(encoding='utf-8')
        self.assertIn(client_contract.VERSION, contract)  # the contract the scanner and the walk read names its build
        # every direct customer API call the walk makes names it: its JSON reader (getJson, which every polled read goes
        # through) and each call written with an /api/ path (downloads and the page's own assets excepted: a call to one
        # of DOWNLOADS, its ${...} parts read as {id}, may go without the header, as the browser's navigation does)
        reader = re.search(r'async function getJson\(page, ctx, where\) \{\n[^\n]*request\.get\([^\n]*', walk)
        self.assertIsNotNone(reader)
        self.assertIn('...CLIENT_HEADERS', reader.group(0))
        direct = list(re.finditer(r'request\.(?:get|post)\(`[^`]*(/api/[^`]*)`[^\n]*', walk))
        checked = 0
        for match in direct:
            if re.sub(r'\$\{[^}]*\}', '{id}', match.group(1)) in DOWNLOADS:
                continue
            checked += 1
            with self.subTest(match.group(1)):
                self.assertIn('CLIENT_HEADERS', match.group(0))
        self.assertTrue(checked)  # at least one call of the walk's own was held to the rule

    def test_every_copy_the_release_lists_names_this_build(self):
        # RELEASE-2-SPEC section 7's table, file by file: the server, the page, the tools, the tests and the documents
        # (the image ships no ops/: deploy/.dockerignore)
        shipped_ops = (ROOT / 'ops').is_dir()
        for name in VERSION_COPIES:
            if name.startswith('ops/') and not shipped_ops:
                continue
            with self.subTest(copy=name):
                self.assertIn(client_contract.VERSION, (ROOT / name).read_text(encoding='utf-8'))

    def test_the_build_before_this_one_is_named_nowhere_else(self):
        # one value everywhere (R2-24; release 3, D-X-43): a copy left at an earlier build's value - release 2's, the
        # build before this one, or release 1's - in code, a test or a document fails here; a sentence about an earlier
        # release names its build by date ("the build of 2026-11-26"), as releases 1 and 2 did for their own
        self.assertEqual(BUILDS_BEFORE[-1], RELEASE_1_BUILD)
        self.assertNotIn(CURRENT_BUILD, BUILDS_BEFORE)
        here = Path(__file__).resolve()
        needles = [build.encode('ascii') for build in BUILDS_BEFORE]
        found, seen = [], set()
        for folder, dirs, files in os.walk(ROOT):
            dirs[:] = sorted(name for name in dirs if name not in NOT_THE_TREES_OWN_FILES | SEALED_FOLDERS)
            for name in files:
                path = Path(folder) / name
                relative = path.relative_to(ROOT).as_posix()
                seen.add(relative)
                if relative in RECORDS or path.resolve() == here:
                    continue
                data = path.read_bytes()
                found += [f'{relative}: {needle.decode()}' for needle in needles if needle in data]
        # the walk read the tree (the page and the server among it), so an empty list is the tree's
        self.assertLessEqual({'studio/static/studio/app.js', 'studio/client_contract.py', 'API.md'}, seen)
        self.assertEqual(found, [])
