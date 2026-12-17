"""Release 4, lane S0 (the scaffold and the contract freeze; the lead's R4-1 to R4-6, on the owner's D477-D479): what lane
S0 put in the shared files so that the parallel lanes never write the same one, held while billing is off and while it
is on. The contract the lanes build against is /home/claude/cpt-r4-20261130/s0/CONTRACT.md.

- The settings: their defaults (billing off, $8.00, three documents, the credit tiers of R4-3, the money terms of R4-4),
  each refused at import outside its values (cptstudio/settings.py executed afresh, tests.test_r1_foundation's way),
  each refused again by its one reader when only an override in a test could give it, and the source test: no module of
  studio/ or cptstudio/ but studio/billing.py (and the settings file) reads one, in any form a read takes.
- The money terms as dates: the UTC month a charge goes on, when it closes, when it is due, when it pauses uploads.
- The hooks, each inert while billing is off - nothing registered, nothing read, nothing refused - and each called, in
  its place, while it is on: state.refresh's settle after the commit; the upload's check before the encounter and its
  billable row before round 1; the guard around a member's resume and retry and an operator's retry; the session's
  block; the worker's tick and its start; the console's two fragments. A refusal answers the contract's 409.
- The routes: each new route keeps the gates its view keeps whoever builds it (a member's sign-in and page build; for
  anyone who may not use the console, exactly an unknown address's answer on that host), and answers its stub's 501
  while the stub comment stands above it in its lane's module; each host's 404 page comes from its own template, and
  is Django's own byte for byte while that template opens with its stub comment. A lane removes a marker in its own
  file as it replaces the stub, so no lane edits this file (S0's repair of its review's finding 2).
- Every path that starts a document's next round - answers, a change, a date correction, a resume, a retry, an
  operator's retry - runs inside billing.restart_guard, and a source scan fails any other (finding 1).
- The contract file's billing entries: frozen, each answer's sample held to them, no key the denylist forbids.

Synthetic data only; nothing is sent.
"""
from __future__ import annotations

import ast
import contextlib
import html
import io
import json
import logging
import re
import signal
import uuid
from datetime import date, datetime, timedelta, timezone as dt_timezone
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db import connection, transaction
from django.http import JsonResponse
from django.template.loader import render_to_string
from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.urls import resolve
from django.utils import timezone
from django.views import defaults

from studio import (billing, billing_api, billing_console, client_contract, decisions, intake, jobs, maintenance,
                    models, operator, state)
from tests.support import operator as ops
from tests.support import rounds as r
from tests.support.found_answers import CODES, QUESTIONS, qid
from tests.test_frontend import PLAIN_STATIC
from tests.test_r1_foundation import load_settings
from tests.test_route_coverage import r4_stub_lane

ROOT = Path(__file__).resolve().parents[1]
Round = models.CodingRound
# The settings only studio.billing reads, and the variables the installer gives two of them as
BILLING_SETTINGS = ('BILLING', 'BILLING_MODES', 'DOCUMENT_PRICE_CENTS', 'LOW_BALANCE_DOCUMENTS', 'BILLING_CREDIT_TIERS',
                    'BILL_DUE_DAYS', 'BILL_PAUSE_DAYS', 'FUNDS_REQUEST_MIN_CENTS', 'FUNDS_REQUEST_MAX_CENTS')
BILLING_VARIABLES = ('CPT_STUDIO_BILLING', 'CPT_STUDIO_DOCUMENT_PRICE_CENTS')
READERS_ALLOWED = {'cptstudio/settings.py', 'studio/billing.py'}
NOT_FOUND_PAGE = (defaults.ERROR_PAGE_TEMPLATE % {
    'title': 'Not Found', 'details': 'The requested resource was not found on this server.'}).encode('utf-8')
WORKSPACE = 'fa000000-0000-4000-8000-000000000002'
GASTRO = 'gastroenterology'  # a category in release 3's feature scope, so ICD-10 is on and a date may be corrected
# The calls that start a document's next round (CONTRACT P1): studio.jobs' and studio.decisions' public restarts. Each
# call of one outside those two modules (the coding path's own, frozen: there a round written done starts the automatic
# round, whose document that round charged) runs inside billing.restart_guard - except the upload's round 1, which
# studio.intake bills through check_upload and record_billable. S0's repair of its review's finding 1 (a date
# correction restarted a never-charged document with no hook on its path): a new path fails here until it is guarded.
RESTARTS = {('jobs', 'start_round'), ('jobs', 'retry'), ('jobs', 'resume'), ('decisions', 'retry'),
            ('decisions', 'record_answers'), ('decisions', 'record_changes')}
RESTART_HOMES = {'studio/jobs.py', 'studio/decisions.py'}
GUARDED_RESTARTS = {('studio/api.py', 'answers', 'decisions.record_answers'),
                    ('studio/api.py', 'answers', 'decisions.record_changes'),
                    ('studio/api.py', 'resume', 'jobs.resume'), ('studio/api.py', 'retry', 'decisions.retry'),
                    ('studio/operator.py', 'retry', 'jobs.retry'),
                    # the bulk upload (studio.bulk): a document's round 1, once its date of service is read or a
                    # person gives it - after its upload's own admission, so inside the one hook every start passes
                    ('studio/bulk.py', 'settle', 'jobs.start_round')}
UPLOAD_ROUND = ('studio/intake.py', '_create', 'jobs.start_round')


def billing_reads(source: str) -> list:
    """Every place in ``source`` that reads one of BILLING_SETTINGS, as 'line N: what': an attribute of that name on any
    object, the bare name, the name or its CPT_STUDIO_ variable as a string, or an import of it (or of every name of the
    settings module). A docstring or comment that names one in prose is not a read; nor is a longer name."""
    found = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Attribute) and node.attr in BILLING_SETTINGS:
            found.append(f'line {node.lineno}: .{node.attr}')
        elif isinstance(node, ast.Name) and node.id in BILLING_SETTINGS:
            found.append(f'line {node.lineno}: {node.id}')
        elif (isinstance(node, ast.Constant) and isinstance(node.value, str)
              and node.value in BILLING_SETTINGS + BILLING_VARIABLES):
            found.append(f'line {node.lineno}: {node.value!r}')
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                if alias.name in BILLING_SETTINGS or (node.module == 'cptstudio.settings' and alias.name == '*'):
                    found.append(f'line {node.lineno}: import {alias.name} from {node.module}')
    return found


def _is_restart_guard(node) -> bool:
    return (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == 'restart_guard'
            and isinstance(node.func.value, ast.Name) and node.func.value.id == 'billing')


def restart_calls(source: str) -> list:
    """(the function it is in, 'module.name', whether it is inside a `with billing.restart_guard(...)` block's body) for
    each call in ``source`` of one of RESTARTS, written module.name; and ('import', 'module.name', False) for a name of
    RESTARTS imported on its own (which would call it unseen)."""
    found = []

    def visit(node, function, guarded):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            function, guarded = node.name, False
        if isinstance(node, ast.ImportFrom) and (node.module or '').split('.')[-1] in {'jobs', 'decisions'}:
            module = node.module.split('.')[-1]
            for alias in node.names:
                if (module, alias.name) in RESTARTS or alias.name == '*':
                    found.append(('import', f'{module}.{alias.name}', False))
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name)
                and (node.func.value.id, node.func.attr) in RESTARTS):
            found.append((function, f'{node.func.value.id}.{node.func.attr}', guarded))
        if isinstance(node, (ast.With, ast.AsyncWith)):
            for item in node.items:
                visit(item, function, guarded)
            inside = guarded or any(_is_restart_guard(item.context_expr) for item in node.items)
            for child in node.body:
                visit(child, function, inside)
            return
        for child in ast.iter_child_nodes(node):
            visit(child, function, guarded)

    visit(ast.parse(source), None, False)
    return found


def billing_block(**changes) -> dict:
    """A billing_session as lane BS's session_block would serve it (CONTRACT J1): a prepaid practice using $4.00 of its
    $16.00 credit, with a document held."""
    block = {'method': 'prepaid', 'price_cents': 800, 'balance_cents': 400, 'held_cents': 800,
             'credit_limit_cents': 1600, 'credit_used_cents': 400, 'available_cents': 1200, 'documents_left': 1,
             'state': 'low', 'paused': None, 'can_upload': True, 'can_act': False, 'bill': None, 'unpaid_bill': None,
             'funds_request': {'id': '0b6f6a2e-3c1d-4f7a-9e2b-5d8c7a6b4e3f', 'amount_cents': 8000,
                               'at': '2026-11-30T10:00:00Z', 'by': 'Owner', 'answered': False}}
    return {**block, **changes}


def bill(**changes) -> dict:
    return {'period': '2026-11-01', 'documents': 2, 'amount_cents': 1600, 'paid_cents': 0, 'state': 'due',
            'due_on': '2026-12-15', 'pauses_on': '2026-12-30', **changes}


def ledger_row(**changes) -> dict:
    return {'id': '1', 'at': '2026-11-30T10:05:00Z', 'kind': 'document_charge', 'text': 'Document', 'detail': None,
            'document': {'id': '9d2c1f0e-0000-4000-8000-000000000003', 'title': 'Synthetic colonoscopy note'},
            'amount_cents': -800, 'on_bill': False, 'bill_period': None, 'balance_after_cents': 400, **changes}


def shell_session(response) -> dict:
    """The session the page shell carries in <body data-session-json> (release 2, R2-17)."""
    found = re.search(r'<body [^>]*data-session-json="([^"]*)"', response.content.decode())
    assert found is not None, 'the shell carries no session'
    return json.loads(html.unescape(found.group(1)))


# --- the settings and their one reader ---------------------------------------------------------------------------------

class SettingsTests(SimpleTestCase):
    def test_the_defaults_are_billing_off_and_the_leads_figures(self):
        self.assertEqual((settings.BILLING, billing.mode(), billing.enabled(), billing.enforced()),
                         ('off', 'off', False, False))
        self.assertEqual(settings.BILLING_MODES, frozenset({billing.OFF, billing.RECORD, billing.ENFORCE}))
        self.assertEqual((billing.price_cents(), billing.low_balance_documents()), (800, 3))
        self.assertEqual(billing.credit_tiers(), ((0, 1600), (4000, 4000), (20000, 20000), (40000, 40000)))
        self.assertEqual((billing.bill_due_days(), billing.bill_pause_days()), (15, 15))
        self.assertEqual(billing.funds_request_bounds(), (800, 200000))
        for mode, (enabled, enforced) in ((billing.RECORD, (True, False)), (billing.ENFORCE, (True, True))):
            with self.subTest(mode=mode), override_settings(BILLING=mode):
                self.assertEqual((billing.mode(), billing.enabled(), billing.enforced()), (mode, enabled, enforced))

    def test_the_credit_limit_follows_what_was_paid_in_total(self):
        # R4-3's table: nothing yet $16 (2 documents), $40 or more $40 (5), $200 or more $200 (25), $400 or more $400 (50)
        for paid, limit in ((0, 1600), (3999, 1600), (4000, 4000), (19999, 4000), (20000, 20000), (39999, 20000),
                            (40000, 40000), (10 ** 9, 40000)):
            with self.subTest(paid=paid):
                self.assertEqual(billing.credit_limit_for(paid), limit)
        self.assertEqual([limit // billing.price_cents() for _paid, limit in billing.credit_tiers()], [2, 5, 25, 50])
        for paid in (-1, 1.5, '800', True, None):
            with self.subTest(paid=paid), self.assertRaises(ValueError):
                billing.credit_limit_for(paid)

    def test_each_setting_is_refused_at_import_outside_its_values(self):
        for value in (billing.OFF, billing.RECORD, billing.ENFORCE):
            self.assertEqual(load_settings(CPT_STUDIO_BILLING=value).BILLING, value)
        for value in ('on', 'OFF', 'Enforce', '', ' off', 'enforce '):
            with self.subTest(billing=value), self.assertRaises(RuntimeError):
                load_settings(CPT_STUDIO_BILLING=value)
        self.assertEqual(load_settings(CPT_STUDIO_DOCUMENT_PRICE_CENTS='1200').DOCUMENT_PRICE_CENTS, 1200)
        # '\u0668\u0660\u0660' is 800 in Arabic-Indic digits, which str.isdigit accepts and the setting refuses
        for value in ('0', '-800', '8.00', '800 ', '', '\u0668\u0660\u0660', '1e3'):
            with self.subTest(price=value), self.assertRaises(RuntimeError):
                load_settings(CPT_STUDIO_DOCUMENT_PRICE_CENTS=value)

    def test_a_value_settings_never_gives_is_refused_by_its_reader(self):
        readers = {'BILLING': billing.mode, 'DOCUMENT_PRICE_CENTS': billing.price_cents,
                   'LOW_BALANCE_DOCUMENTS': billing.low_balance_documents, 'BILL_DUE_DAYS': billing.bill_due_days,
                   'BILL_PAUSE_DAYS': billing.bill_pause_days, 'BILLING_CREDIT_TIERS': billing.credit_tiers}
        values = {'BILLING': ('on', None, 'OFF'), 'DOCUMENT_PRICE_CENTS': (0, -1, '800', 8.0, True),
                  'LOW_BALANCE_DOCUMENTS': (0, '3', None), 'BILL_DUE_DAYS': (0, '15'), 'BILL_PAUSE_DAYS': (0, 1.5),
                  'BILLING_CREDIT_TIERS': ((), ((1, 1600),), ((0, 1600), (0, 4000)), ((0, 4000), (4000, 1600)),
                                           [(0, 1600)], ((0, -1),), ((0, 1600, 1),))}
        for name, refused in values.items():
            for value in refused:
                with self.subTest(name=name, value=value), override_settings(**{name: value}):
                    with self.assertRaises(ImproperlyConfigured):
                        readers[name]()
        for least, most in ((900, 200000), (2400, 1600), (0, 800)):
            with self.subTest(least=least, most=most), override_settings(FUNDS_REQUEST_MIN_CENTS=least,
                                                                         FUNDS_REQUEST_MAX_CENTS=most):
                with self.assertRaises(ImproperlyConfigured):
                    billing.funds_request_bounds()

    def test_the_money_terms_as_dates(self):
        utc = dt_timezone.utc
        self.assertEqual(billing.bill_period(datetime(2026, 11, 30, 23, 59, 59, tzinfo=utc)), date(2026, 11, 1))
        self.assertEqual(billing.bill_period(datetime(2026, 12, 1, tzinfo=utc)), date(2026, 12, 1))
        # a moment written in another zone is read in UTC: 20:30 on 30 November at -05:00 is 01:30 UTC on 1 December
        new_york = dt_timezone(timedelta(hours=-5))
        self.assertEqual(billing.bill_period(datetime(2026, 11, 30, 20, 30, tzinfo=new_york)), date(2026, 12, 1))
        self.assertEqual(billing.bill_closes_at(date(2026, 11, 1)), datetime(2026, 12, 1, tzinfo=utc))
        self.assertEqual(billing.bill_closes_at(date(2026, 12, 1)), datetime(2027, 1, 1, tzinfo=utc))
        self.assertEqual(billing.bill_closes_at(date(2028, 2, 1)), datetime(2028, 3, 1, tzinfo=utc))
        # R4-4: due 15 days after the month's last day; uploads pause 15 days after that
        for period, due, pauses in ((date(2026, 11, 1), date(2026, 12, 15), date(2026, 12, 30)),
                                    (date(2027, 1, 1), date(2027, 2, 15), date(2027, 3, 2)),
                                    (date(2028, 2, 1), date(2028, 3, 15), date(2028, 3, 30))):
            with self.subTest(period=period):
                self.assertEqual((billing.bill_due_on(period), billing.bill_pauses_on(period)), (due, pauses))
        for bad in (date(2026, 11, 2), datetime(2026, 11, 1, tzinfo=utc), '2026-11-01', None):
            with self.subTest(period=bad), self.assertRaises(ValueError):
                billing.bill_closes_at(bad)
        for bad in (datetime(2026, 11, 1), date(2026, 11, 1), None):
            with self.subTest(moment=bad), self.assertRaises(ValueError):
                billing.bill_period(bad)

    def test_a_refusal_carries_its_sentence_and_one_reason(self):
        refused = billing.Refused(billing.UPLOAD_PAUSED_BILL, code=billing.BILL_OVERDUE)
        self.assertEqual((refused.message, refused.code, str(refused)),
                         (billing.UPLOAD_PAUSED_BILL, 'bill_overdue', billing.UPLOAD_PAUSED_BILL))
        self.assertEqual(billing.PAUSE_REASONS, ('funds', 'bill_overdue'))
        with self.assertRaises(ValueError):
            billing.Refused('A sentence.', code='cost')


class SourceTests(SimpleTestCase):
    def test_no_module_but_studio_billing_reads_the_billing_settings(self):
        offenders = {}
        for folder in ('studio', 'cptstudio'):
            for path in sorted((ROOT / folder).rglob('*.py')):
                relative = path.relative_to(ROOT).as_posix()
                if '__pycache__' in path.parts or relative in READERS_ALLOWED:
                    continue
                found = billing_reads(path.read_text(encoding='utf-8'))
                if found:
                    offenders[relative] = found
        self.assertEqual(offenders, {})
        # the reader finds studio/billing.py's own reads, and each form a read takes
        self.assertGreaterEqual(len(billing_reads((ROOT / 'studio' / 'billing.py').read_text(encoding='utf-8'))), 9)
        for source in ('settings.BILLING', "getattr(settings, 'DOCUMENT_PRICE_CENTS')", "os.getenv('CPT_STUDIO_BILLING')",
                       'from cptstudio.settings import BILL_DUE_DAYS', 'from cptstudio.settings import *',
                       'x = LOW_BALANCE_DOCUMENTS'):
            with self.subTest(source=source):
                self.assertEqual(len(billing_reads(source)), 1, billing_reads(source))
        for source in ('"""BILLING in prose."""', '# settings.BILLING', 'settings.BILLINGS', "x = 'BILLING_MODE'"):
            with self.subTest(source=source):
                self.assertEqual(billing_reads(source), [])

    def test_every_call_that_starts_a_round_runs_inside_the_restart_guard(self):
        # CONTRACT P1 (S0's repair of its review's finding 1): answers, a change or a date correction, a resume, a retry
        # (Review again included) and an operator's retry each pass the one hook; the upload's round 1 is billed by
        # check_upload. A call of a restart anywhere else in studio/ or cptstudio/ fails here.
        seen = set()
        for folder in ('studio', 'cptstudio'):
            for path in sorted((ROOT / folder).rglob('*.py')):
                relative = path.relative_to(ROOT).as_posix()
                if '__pycache__' in path.parts or relative in RESTART_HOMES:
                    continue
                for function, call, guarded in restart_calls(path.read_text(encoding='utf-8')):
                    with self.subTest(file=relative, function=function, call=call):
                        self.assertIn((relative, function, call), GUARDED_RESTARTS | {UPLOAD_ROUND})
                        self.assertEqual(guarded, (relative, function, call) in GUARDED_RESTARTS)
                    seen.add((relative, function, call))
        self.assertEqual(seen, GUARDED_RESTARTS | {UPLOAD_ROUND})
        # the reader sees a call inside the guard, outside it, after it closes, and in a function made inside it
        self.assertEqual(restart_calls(
            'def a():\n    with billing.restart_guard(e):\n        jobs.retry(e, u)\n    jobs.resume(e, u)\n'
            'def b():\n    with transaction.atomic(), billing.restart_guard(e):\n        decisions.retry(e, u)\n'
            'def c():\n    with billing.restart_guard(e):\n        def d():\n            jobs.start_round(e, v, t, u)\n'
            'from studio.jobs import resume\nfrom .decisions import record_changes as changes\n'),
            [('a', 'jobs.retry', True), ('a', 'jobs.resume', False), ('b', 'decisions.retry', True),
             ('d', 'jobs.start_round', False), ('import', 'jobs.resume', False),
             ('import', 'decisions.record_changes', False)])


# --- the hooks -----------------------------------------------------------------------------------------------------

@override_settings(STORAGES=PLAIN_STATIC)  # the shell and the console name their files by the static tag
class HookCase(r.CustomerCase, TestCase):
    def setUp(self):
        super().setUp()
        # release 4.5: a round's coding stage runs the page check, which reads the fixture's f.PDF_BYTES (no PDF
        # pypdf can parse) and logs the reader's class name at INFO. scripts/ci/verify-cpt-studio.sh judges each
        # class here by a test line ending '... ok', so that line must carry nothing else; the page check's own
        # modules test what it logs
        page_log = logging.getLogger('studio.pagecheck')
        self.addCleanup(page_log.setLevel, page_log.level)
        page_log.setLevel(logging.WARNING)
        self.sc = r.scan_customer()
        self.owner = r.f.member(self.ws, role=models.Membership.OWNER)
        self.client = self.client_for(self.reviewer)

    def membership(self, user=None):
        return models.Membership.objects.get(user=user or self.reviewer, workspace=self.ws)

    def on_the_admin_host(self, user):
        """``user`` signed in at the admin door with a key - and no operator grant: what the console refuses."""
        client = Client(HTTP_HOST=settings.ADMIN_HOST)
        client.force_login(user)
        return ops.mark_signed_in(client, door='admin')

    def failed(self):
        """A document whose round 1 failed (not at the spending limit) and whose job ended: Retry is offered."""
        enc = self.done(title='Synthetic failed note')
        Round.objects.filter(encounter=enc).update(state=Round.FAILED, failure_kind='busy')
        return enc

    def stopped(self):
        """A document whose queued round 1 a member stopped: Resume is offered."""
        enc = self.started(title='Synthetic stopped note')
        jobs.stop_encounter(enc, self.reviewer)
        return enc

    def upload(self, client=None, **fields):
        return (client or self.client).post('/api/encounters', {'text': r.f.NOTE, 'synthetic_attestation': 'yes',
                                                                **fields})

    def recording_guard(self, seen):
        """A restart_guard that records ('enter', document) and ('exit', document) around what it guards."""
        @contextlib.contextmanager
        def guard(encounter):
            seen.append(('enter', encounter.pk))
            yield
            seen.append(('exit', encounter.pk))
        return guard


class OffTests(HookCase):
    def test_off_every_hook_reads_nothing_writes_nothing_and_refuses_nothing(self):
        membership, enc = self.membership(), self.started()
        with CaptureQueriesContext(connection) as queries:
            self.assertIsNone(billing.check_upload(membership))
            self.assertIsNone(billing.record_billable(enc, None))
            self.assertIsInstance(billing.restart_guard(enc), contextlib.nullcontext)
            self.assertIsNone(billing.worker_start())
            self.assertIsNone(maintenance.billing_sweep())
            self.assertIsNone(billing_api.session_block(membership))
            self.assertIsNone(billing_console.workspace_card(self.ws))
            self.assertIsNone(billing_console.encounter_line(enc))
        self.assertEqual(queries.captured_queries, [])

    def test_off_a_refresh_registers_nothing(self):
        enc = self.started()
        with self.captureOnCommitCallbacks() as callbacks:
            state.refresh(enc)
        self.assertEqual(callbacks, [])

    def test_off_an_upload_a_retry_and_a_resume_are_release_3s(self):
        failed, stopped = self.failed(), self.stopped()  # first: the worker's next job is then the failed one's
        response = self.upload()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Round.objects.filter(encounter_id=response.json()['id']).count(), 1)
        self.assertEqual(self.client.post(f'/api/encounters/{failed.pk}/retry').status_code, 201)
        self.assertEqual(self.client.post(f'/api/encounters/{stopped.pk}/resume').status_code, 201)
        session = self.client.get('/api/session').json()
        self.assertIsNone(session['billing'])
        self.assertEqual(self.sc.shape_problems(session, self.sc.CONTRACT['session']), [])
        self.assertIsNone(shell_session(self.client.get('/'))['billing'])

    def test_the_fragments_draw_nothing_for_none(self):
        for name, key in (('studio/ops_billing_card.html', 'billing_card'), ('studio/ops_billing_line.html',
                                                                             'billing_line')):
            with self.subTest(name=name):
                self.assertEqual(render_to_string(name, {key: None}), '')
                self.assertEqual(render_to_string(name, {}), '')
        for name, fragment in (('ops_workspace.html', 'studio/ops_billing_card.html'),
                               ('ops_encounter.html', 'studio/ops_billing_line.html')):
            text = (ROOT / 'studio' / 'templates' / 'studio' / name).read_text(encoding='utf-8')
            self.assertEqual(text.count(f'{{% include "{fragment}" %}}'), 1, name)


class SettleHookTests(HookCase):
    def test_on_a_refresh_settles_the_document_after_its_commit(self):
        enc = self.started()
        for mode in (billing.RECORD, billing.ENFORCE):
            with self.subTest(mode=mode), override_settings(BILLING=mode), \
                    mock.patch.object(billing, 'settle_soon') as settle:
                with self.captureOnCommitCallbacks() as callbacks:
                    state.refresh(enc)
                self.assertEqual(len(callbacks), 1)
                settle.assert_not_called()  # registered, not run: it runs once the outermost transaction commits
                callbacks[0]()
                settle.assert_called_once_with(enc.pk)

    def test_a_refresh_that_rolls_back_settles_nothing(self):
        enc = self.started()
        with override_settings(BILLING=billing.RECORD), mock.patch.object(billing, 'settle_soon') as settle:
            with self.captureOnCommitCallbacks(execute=True) as callbacks:
                with contextlib.suppress(RuntimeError), transaction.atomic():
                    state.refresh(enc)
                    raise RuntimeError('rolled back')
        self.assertEqual(callbacks, [])
        settle.assert_not_called()

    def test_a_round_the_worker_finishes_settles_its_document(self):
        enc = self.started()
        with override_settings(BILLING=billing.RECORD), mock.patch.object(billing, 'settle_soon') as settle:
            with self.captureOnCommitCallbacks(execute=True):
                self.code_round(enc)
        self.assertEqual(Round.objects.get(encounter=enc).state, Round.DONE)
        self.assertIn(mock.call(enc.pk), settle.call_args_list)

    def test_the_settle_is_registered_robust_so_a_raise_never_reaches_the_commit(self):
        # S0's repair of its review's finding 8: lane BC's settle_soon never raises; were it to, the commit that ran it
        # (an upload's, a round the worker wrote) must not fail after the fact, nor its other callbacks be dropped
        enc = self.started()
        with override_settings(BILLING=billing.RECORD), \
                mock.patch.object(billing, 'settle_soon', side_effect=RuntimeError('a synthetic failure')) as settle:
            state.refresh(enc)
            self.assertIs(connection.run_on_commit[-1][2], True)  # (savepoint ids, the callback, robust)
            later = []
            with self.assertLogs('django.test', 'ERROR') as logged, \
                    self.captureOnCommitCallbacks(execute=True) as callbacks:
                state.refresh(enc)
                transaction.on_commit(lambda: later.append('ran'))
        self.assertEqual((len(callbacks), later, settle.call_count), (2, ['ran'], 1))
        self.assertTrue(any('refresh.<locals>.<lambda>' in line for line in logged.output), logged.output)


class UploadHookTests(HookCase):
    def test_the_check_comes_first_and_the_billable_row_before_round_one(self):
        admission = billing.Admission(account_id=7, price_cents=800, method=billing.PREPAID, mode=billing.RECORD)
        calls = []

        def check(membership):
            calls.append(('check', membership.pk, models.Encounter.objects.count()))
            return admission

        def record(encounter, given):
            calls.append(('record', encounter.pk, given, Round.objects.filter(encounter=encounter).count()))
        with mock.patch.object(billing, 'check_upload', side_effect=check), \
                mock.patch.object(billing, 'record_billable', side_effect=record):
            response = self.upload()
        self.assertEqual(response.status_code, 201)
        enc = models.Encounter.objects.get(pk=response.json()['id'])
        self.assertEqual(calls, [('check', self.membership().pk, 0), ('record', enc.pk, admission, 0)])
        self.assertEqual(Round.objects.filter(encounter=enc).count(), 1)

    def test_a_refused_upload_answers_the_contracts_409_and_keeps_nothing(self):
        for code, sentence in ((billing.NO_FUNDS, billing.UPLOAD_PAUSED_FUNDS_MEMBER),
                               (billing.BILL_OVERDUE, billing.UPLOAD_PAUSED_BILL)):
            with self.subTest(code=code), mock.patch.object(billing, 'check_upload',
                                                            side_effect=billing.Refused(sentence, code=code)):
                response = self.upload(file=SimpleUploadedFile('synthetic-egd.pdf', r.f.PDF_BYTES,
                                                               content_type='application/pdf'), text='')
            self.assertEqual(response.status_code, 409)
            self.assertEqual(response.json(), {'error': sentence, 'details': {'billing': code}})
            self.assertEqual(self.sc.shape_problems(response.json(), self.sc.CONTRACT['billing_refused']), [])
        self.assertFalse(models.Encounter.objects.exists())
        self.assertEqual([path for path in Path(settings.ORIGINALS_DIR).rglob('*') if path.is_file()], [])

    def test_a_refused_second_post_of_one_attempt_answers_its_own_document(self):
        # S0's repair of its review's finding 4: the concurrent second POST of one upload attempt - the API's own look
        # for the attempt ran before the first upload committed - meets billing once the first's hold took what was
        # available; it is the attempt's duplicate, answered with the first's document as with billing off
        key = str(uuid.uuid4())
        first = self.upload(client_key=key)
        self.assertEqual(first.status_code, 201)
        find_upload, looks = intake.find_upload, []

        def racing(**kwargs):  # the API's look finds nothing (the first had not committed); intake's, made after
            looks.append(kwargs['client_key'])  # billing's refusal, finds the first's document
            return None if len(looks) == 1 else find_upload(**kwargs)
        refusal = billing.Refused(billing.UPLOAD_PAUSED_FUNDS_MEMBER, code=billing.NO_FUNDS)
        with mock.patch.object(intake, 'find_upload', side_effect=racing), \
                mock.patch.object(billing, 'check_upload', side_effect=refusal):
            second = self.upload(client_key=key)
        self.assertEqual((second.status_code, second.json()), (201, first.json()))
        self.assertEqual(len(looks), 2)
        self.assertEqual(models.Encounter.objects.filter(client_key=key).count(), 1)

    def test_a_refused_upload_that_is_no_attempts_duplicate_stays_refused(self):
        membership = self.membership()
        made = intake.create_encounter(membership=membership, user=self.reviewer, title='Synthetic note',
                                       text=r.f.NOTE, client_key=uuid.uuid4())
        refusal = billing.Refused(billing.UPLOAD_PAUSED_BILL, code=billing.BILL_OVERDUE)
        with mock.patch.object(billing, 'check_upload', side_effect=refusal):
            for client_key in (None, uuid.uuid4()):  # no attempt key, and a key no document carries
                with self.subTest(client_key=client_key), self.assertRaises(billing.Refused):
                    intake.create_encounter(membership=membership, user=self.reviewer, title='Synthetic note',
                                            text=r.f.NOTE, client_key=client_key)
            # the attempt's key on another document is refused as find_upload refuses it, as with billing off
            with self.assertRaises(intake.UploadKeyRefused) as refused:
                intake.create_encounter(membership=membership, user=self.reviewer, title='Synthetic note',
                                        text='Synthetic other note.', client_key=made.client_key)
        self.assertEqual(str(refused.exception), intake.KEY_OTHER_DOCUMENT)
        self.assertEqual(models.Encounter.objects.count(), 1)

    def test_a_closed_practice_is_refused_as_closed_before_billing_is_asked(self):
        models.Workspace.objects.filter(pk=self.ws.pk).update(closed_at=timezone.now())
        with mock.patch.object(billing, 'check_upload') as check:
            response = self.upload()
        self.assertEqual(response.status_code, 400)
        check.assert_not_called()


class RestartHookTests(HookCase):
    def test_a_retry_a_resume_and_an_operators_retry_run_inside_the_guard(self):
        failed, stopped, other = self.failed(), self.stopped(), self.failed()
        seen = []
        retry, resume = jobs.retry, jobs.resume
        console = ops.admin_client(r.f.user('platform-operator'))
        with mock.patch.object(billing, 'restart_guard', side_effect=self.recording_guard(seen)), \
                mock.patch.object(jobs, 'retry', side_effect=lambda e, u: seen.append(('retry', e.pk)) or retry(e, u)), \
                mock.patch.object(jobs, 'resume', side_effect=lambda e, u: seen.append(('resume', e.pk)) or resume(e, u)):
            self.assertEqual(self.client.post(f'/api/encounters/{failed.pk}/retry').status_code, 201)
            self.assertEqual(self.client.post(f'/api/encounters/{stopped.pk}/resume').status_code, 201)
            self.assertEqual(console.post(f'/ops/encounters/{other.pk}/retry')['Location'],
                             f'/ops/encounters/{other.pk}?done=retried')
        self.assertEqual(seen, [('enter', failed.pk), ('retry', failed.pk), ('exit', failed.pk),
                                ('enter', stopped.pk), ('resume', stopped.pk), ('exit', stopped.pk),
                                ('enter', other.pk), ('retry', other.pk), ('exit', other.pk)])

    def test_nothing_to_resume_is_answered_outside_the_guard(self):
        # jobs.resume may write a round's end and answer None (an abandoned send); the 409 is raised after the guard has
        # closed, so a guard's transaction never rolls that write back
        enc = self.done()
        seen = []
        with mock.patch.object(billing, 'restart_guard', side_effect=self.recording_guard(seen)):
            response = self.client.post(f'/api/encounters/{enc.pk}/resume')
        self.assertEqual((response.status_code, response.json()['error']),
                         (409, 'There is no stopped coding review to resume.'))
        self.assertEqual(seen, [('enter', enc.pk), ('exit', enc.pk)])

    def test_a_refused_restart_answers_the_contracts_409_and_starts_nothing(self):
        failed, stopped = self.failed(), self.stopped()
        rounds = sorted(Round.objects.values_list('pk', 'state'))

        @contextlib.contextmanager
        def refusing(encounter):
            raise billing.Refused(billing.RESTART_PAUSED, code=billing.NO_FUNDS)
            yield  # pragma: no cover - never reached
        console = ops.admin_client(r.f.user('platform-operator'))
        with mock.patch.object(billing, 'restart_guard', side_effect=refusing):
            for url in (f'/api/encounters/{failed.pk}/retry', f'/api/encounters/{stopped.pk}/resume'):
                with self.subTest(url=url):
                    response = self.client.post(url)
                    self.assertEqual((response.status_code, response.json()),
                                     (409, {'error': billing.RESTART_PAUSED, 'details': {'billing': 'funds'}}))
            answer = console.post(f'/ops/encounters/{failed.pk}/retry')
        self.assertEqual((answer.status_code, answer['Location']), (303, f'/ops/encounters/{failed.pk}?error=billing'))
        self.assertEqual(operator.ERRORS['billing'], billing.OPERATOR_RESTART_REFUSED)
        self.assertIn(billing.OPERATOR_RESTART_REFUSED, html.unescape(console.get(answer['Location']).content.decode()))
        self.assertEqual(sorted(Round.objects.values_list('pk', 'state')), rounds)


@override_settings(ICD10='on', AUTO_ANSWER='off', FEATURE_SPECIALTIES=(GASTRO,))
class AnswersRestartHookTests(HookCase):
    """S0's repair of its review's finding 1: every send of the answers endpoint starts the document's next round - a
    date correction after a failed round 1 restarts a document never charged, as a Retry does - so each runs inside
    the guard, and a refused one starts nothing. The practice is in release 3's feature scope (ICD-10 on), where a date
    may be corrected."""

    def setUp(self):
        super().setUp()
        category, _ = models.Category.objects.get_or_create(
            slug=GASTRO, defaults={'name': 'Gastroenterology', 'profiles_version': 'synthetic@1'})
        models.Workspace.objects.filter(pk=self.ws.pk).update(category=category)

    def send(self, enc, body):
        return self.client.post(f'/api/encounters/{enc.pk}/answers', data=json.dumps(body),
                                content_type='application/json')

    def asking(self):
        """A document whose round 1 is done and asks questions, and the body of release 2's send answering q1."""
        enc = self.encounter(pdf=False, title='Synthetic asking note')
        round_ = r.write_round(enc, codes=CODES, questions=QUESTIONS)
        return enc, {'answers': [{'question_id': qid(round_, 'q1'), 'text': 'Yes, from the cecum.'}]}

    def failed_once(self):
        """A document whose only round failed (not at the spending ceiling): a billable one was never charged."""
        enc = self.encounter(pdf=False, title='Synthetic failed note')
        r.write_round(enc, codes=[r.row('45385', 'ready')])
        Round.objects.filter(encounter=enc).update(state=Round.FAILED, failure_kind='busy')
        state.refresh(enc)
        return enc

    def kept(self, enc):
        """What a send could change: the document's rounds, answers, values and audit rows."""
        return (list(Round.objects.filter(encounter=enc).order_by('number').values_list('number', 'state', 'trigger')),
                models.CodingAnswer.objects.filter(encounter=enc).count(),
                models.Encounter.objects.get(pk=enc.pk).user_values,
                models.AuditEvent.objects.filter(encounter=enc).count())

    def test_answers_and_a_date_correction_run_inside_the_guard(self):
        (asking, body), failed = self.asking(), self.failed_once()
        seen = []
        record_answers, record_changes = decisions.record_answers, decisions.record_changes
        with mock.patch.object(billing, 'restart_guard', side_effect=self.recording_guard(seen)), \
                mock.patch.object(decisions, 'record_answers', side_effect=lambda e, u, items: seen.append(
                    ('answers', e.pk)) or record_answers(e, u, items)), \
                mock.patch.object(decisions, 'record_changes', side_effect=lambda e, u, send: seen.append(
                    ('changes', e.pk)) or record_changes(e, u, send)):
            answered = self.send(asking, body)
            corrected = self.send(failed, {'service_date': '2026-10-30'})
        self.assertEqual((answered.status_code, corrected.status_code), (201, 201), corrected.content[:300])
        self.assertEqual(seen, [('enter', asking.pk), ('answers', asking.pk), ('exit', asking.pk),
                                ('enter', failed.pk), ('changes', failed.pk), ('exit', failed.pk)])
        # the correction started round 2 of a document whose round 1 failed: the restart the guard exists for
        self.assertEqual(self.kept(failed)[0], [(1, Round.FAILED, Round.UPLOAD), (2, Round.QUEUED, Round.ANSWERS)])

    def test_a_refused_send_answers_the_contracts_409_and_starts_nothing(self):
        (asking, body), failed = self.asking(), self.failed_once()

        @contextlib.contextmanager
        def refusing(encounter):
            raise billing.Refused(billing.RESTART_PAUSED, code=billing.NO_FUNDS)
            yield  # pragma: no cover - never reached
        with mock.patch.object(billing, 'restart_guard', side_effect=refusing):
            for enc, sent in ((asking, body), (failed, {'service_date': '2026-10-30'}),
                              (failed, {'service_date': '2026-10-30', 'answers': []})):
                with self.subTest(sent=sent):
                    before = self.kept(enc)
                    response = self.send(enc, sent)
                    self.assertEqual((response.status_code, response.json()),
                                     (409, {'error': billing.RESTART_PAUSED, 'details': {'billing': 'funds'}}))
                    self.assertEqual(self.kept(enc), before)

    def test_a_send_refused_for_its_shape_is_answered_before_the_guard_opens(self):
        (asking, _body), failed = self.asking(), self.failed_once()
        seen = []
        with mock.patch.object(billing, 'restart_guard', side_effect=self.recording_guard(seen)):
            for enc, sent, error in ((asking, {'answers': []}, 'Write an answer to at least one question, then send.'),
                                     (failed, {'service_date': ''}, 'Service date must be a date in YYYY-MM-DD form.'),
                                     (failed, {'service_date': '30/10/2026'},
                                      'Service date must be a date in YYYY-MM-DD form.'),
                                     (failed, {'service_date': '2026-10-30', 'found': {}}, decisions.FOUND_ITEM)):
                with self.subTest(sent=sent):
                    response = self.send(enc, sent)
                    self.assertEqual((response.status_code, response.json()['error']), (400, error))
        self.assertEqual(seen, [])


class SessionHookTests(HookCase):
    def test_the_session_serves_the_members_practices_block(self):
        block = billing_block()
        with mock.patch.object(billing_api, 'session_block', return_value=block) as hook:
            session = self.client.get('/api/session').json()
            shell = shell_session(self.client.get('/'))
        self.assertEqual((session['billing'], shell['billing']), (block, block))
        self.assertEqual(hook.call_args_list, [mock.call(self.membership())] * 2)
        self.assertEqual(self.sc.shape_problems(session, self.sc.CONTRACT['session']), [])


class SweepHookTests(HookCase):
    def tick(self, now=None):
        # the due runs wait (a failed due run's retry window), so the tick does billing's part and returns
        return maintenance.tick({'hourly_at': 0.0, 'due_failed_at': 0.0}, clock=lambda: 10.0, now=now)

    def test_off_the_tick_never_asks_billing_and_on_it_sweeps_at_every_tick(self):
        moment = timezone.now()
        with mock.patch.object(billing, 'sweep') as sweep:
            answer = self.tick()
            sweep.assert_not_called()
            with override_settings(BILLING=billing.RECORD):
                self.assertEqual(self.tick(moment), answer)  # the tick's own answer is release 3's
                self.tick(moment)
        self.assertEqual(sweep.call_args_list, [mock.call(moment)] * 2)
        self.assertEqual(answer, {'work_dirs_removed': None, 'daily': None, 'verified': None, 'locked': False})

    def test_a_failed_sweep_is_logged_by_its_class_and_never_stops_the_tick(self):
        with override_settings(BILLING=billing.ENFORCE), \
                mock.patch.object(billing, 'sweep', side_effect=RuntimeError('a synthetic failure, never logged')):
            with self.assertLogs('studio.maintenance', 'ERROR') as logged:
                answer = self.tick()
        self.assertEqual(answer['locked'], False)
        self.assertEqual(logged.output, ['ERROR:studio.maintenance:the billing sweep failed (RuntimeError)'])

    def test_the_worker_calls_its_start_hook_once_before_its_loop(self):
        handlers = signal.getsignal(signal.SIGINT), signal.getsignal(signal.SIGTERM)
        self.addCleanup(signal.signal, signal.SIGINT, handlers[0])
        self.addCleanup(signal.signal, signal.SIGTERM, handlers[1])
        for options, loop in (({}, 'work'), ({'once': True}, 'drain')):
            order = []
            thread = mock.Mock()
            with self.subTest(options=options), \
                    mock.patch.object(jobs, 'beat', side_effect=lambda **kw: order.append(
                        f"beat:{kw['name']}" if kw.get('name') else 'beat')), \
                    mock.patch.object(jobs, 'start_heartbeat', side_effect=lambda stop, **kw: order.append('thread')
                                      or thread), \
                    mock.patch.object(jobs, 'mark_stale'), \
                    mock.patch.object(jobs, loop, side_effect=lambda stop, **kw: order.append(loop)), \
                    mock.patch.object(billing, 'worker_start', side_effect=lambda: order.append('billing')):
                call_command('run_worker', stdout=io.StringIO(), **options)
            # Dictation Studio (the join of 2026-12-02, re-measured on the joined tree): --once then drains Dictation's
            # queue, which beats its own WorkerBeat row (dictation.worker.drain, LOOP_BEAT); the process's beat,
            # the heartbeat thread and billing's hook stay first, once each, before the coder's loop
            self.assertEqual(order, ['beat', 'thread', 'billing', loop] + (['beat:dictation'] if loop == 'drain' else []))


class ConsoleSlotTests(HookCase):
    def test_the_workspace_and_document_pages_give_billings_fragments_their_context(self):
        enc = self.done()
        console = ops.admin_client(r.f.user('platform-operator'))
        card, line = {'card': 'synthetic'}, {'line': 'synthetic'}
        with mock.patch.object(billing_console, 'workspace_card', return_value=card) as cards, \
                mock.patch.object(billing_console, 'encounter_line', return_value=line) as lines:
            page = console.get(f'/ops/workspaces/{self.ws.pk}')
            document = console.get(f'/ops/encounters/{enc.pk}')
        self.assertEqual((page.status_code, document.status_code), (200, 200))
        self.assertEqual((page.context['billing_card'], document.context['billing_line']), (card, line))
        self.assertEqual((cards.call_args_list, lines.call_args_list), ([mock.call(self.ws)], [mock.call(enc)]))


# --- the routes and the 404 pages ---------------------------------------------------------------------------------
# S0's repair of its review's finding 2: these tests read each stub's marker where its lane keeps it - the comment
# '# R4 stub: lane <ID> replaces this' above a view's decorators (in the lane's own module), the comment
# '{# R4 stub: lane <ID> restyles this.' opening a 404 template (the lane's own template) - so no lane edits this file.
# While a marker stands its stub answers exactly as S0 made it (a view's 501, Django's own 404 page); once the lane
# removes it, only what every view and page keeps whoever builds it is held here (CONTRACT section R), and the lane's
# own tests hold the rest.

CUSTOMER_ROUTES = (('get', '/api/billing'), ('get', '/api/billing/activity.csv'), ('post', '/api/billing/funds-request'),
                   ('post', '/api/billing/method'))
STUB_JSON = JsonResponse({'error': 'This is not available yet.', 'details': {}}, status=501).content
STUB_TEXT = b'Not available yet.'
TEMPLATE_STUB = re.compile(r'\{# R4 stub: lane ([A-Z]{2}) restyles this\.')
NOT_FOUND_TEMPLATES = (('testserver', 'studio/error_404.html', 'CU'), (settings.ADMIN_HOST, 'studio/ops_error_404.html',
                                                                         'OP'))


def stub_lane(url, urlconf='cptstudio.urls'):
    """The lane the release 4 stub comment above the view ``url`` resolves to names (tests.test_route_coverage's reader),
    or None once that lane has replaced the view."""
    return r4_stub_lane(resolve(url, urlconf=urlconf).func)


def template_stub_lane(name):
    """The lane the release 4 stub comment opening the template ``name`` names, or None once that lane restyled it."""
    found = TEMPLATE_STUB.match((ROOT / 'studio' / 'templates' / name).read_text(encoding='utf-8'))
    return found.group(1) if found else None


def seen_as(response):
    """What anyone sees of an answer: its status, its body and every header but the cookies set."""
    return (response.status_code, response.content,
            sorted((name, value) for name, value in response.items() if name.lower() != 'set-cookie'))


@override_settings(STORAGES=PLAIN_STATIC)
class RouteTests(HookCase):
    def console_routes(self):
        account = f'/ops/billing/{self.ws.pk}'
        return ([('get', url) for url in ('/ops/billing', '/ops/billing/export.csv', account, '/ops/spending/export.csv')]
                + [('post', f'{account}/{act}') for act in ('bonus', 'refund', 'method', 'payment', 'credit-limit')])

    def test_each_customer_route_keeps_the_apis_gates_and_its_stub_answers_501(self):
        outdated = Client()
        outdated.defaults.pop(client_contract.WSGI_KEY, None)
        outdated.force_login(self.reviewer)
        for method, url in CUSTOMER_ROUTES:
            lane = stub_lane(url)
            with self.subTest(url=url, stub=lane):
                for member in (self.client, self.client_for(self.viewer), self.client_for(self.owner)):
                    response = getattr(member, method)(url)
                    if lane is not None:  # the stub: 501 to every member, exactly
                        self.assertEqual((response.status_code, response.content), (501, STUB_JSON))
                    else:  # its lane's view: never the stub's answer (the lane's tests hold what it answers)
                        self.assertNotEqual((response.status_code, response.content), (501, STUB_JSON))
                self.assertEqual(getattr(Client(), method)(url).status_code, 401)
                self.assertEqual(getattr(self.client, 'post' if method == 'get' else 'get')(url).status_code, 405)
                # a page of the build before this one is told to reload; the CSV is a download, outside the contract
                answered = getattr(outdated, method)(url).status_code
                if url.endswith('.csv'):
                    self.assertNotEqual(answered, 409)
                    self.assertEqual(answered == 501, lane is not None)
                else:
                    self.assertEqual(answered, 409)
                # the customer API is the doctors' host's alone
                self.assertEqual(getattr(self.on_the_admin_host(self.reviewer), method)(url).status_code, 404)

    def test_each_console_route_keeps_the_consoles_gates_and_its_stub_answers_501(self):
        console = ops.admin_client(r.f.user('platform-operator'))
        # anyone who may not use the console, on either host: a member of a practice, and the same person signed in at
        # the admin door with a key and no operator grant - each answered exactly as an unknown address on that host
        outsiders = (('a member', self.client_for(self.reviewer)), ('the admin door', self.on_the_admin_host(self.reviewer)))
        unknown = {who: client.get('/opsx/nothing-here') for who, client in outsiders}
        for method, url in self.console_routes():
            lane = stub_lane(url, 'cptstudio.urls_admin')
            with self.subTest(url=url, stub=lane):
                response = getattr(console, method)(url)
                if lane is not None:
                    self.assertEqual((response.status_code, response.content), (501, STUB_TEXT))
                else:
                    self.assertNotEqual((response.status_code, response.content), (501, STUB_TEXT))
                self.assertEqual(getattr(console, 'post' if method == 'get' else 'get')(url).status_code, 405)
                for who, client in outsiders:
                    refused = getattr(client, method)(url)
                    self.assertEqual(refused.status_code, 404, who)
                    self.assertEqual(seen_as(refused), seen_as(unknown[who]), who)

    def test_each_host_answers_its_404_through_its_own_handler(self):
        # the seam the lanes restyle (studio.views.not_found's template is lane CU's, admin_not_found's lane OP's)
        from django.urls import get_resolver
        from studio import views
        self.assertIs(get_resolver('cptstudio.urls').resolve_error_handler(404), views.not_found)
        self.assertIs(get_resolver('cptstudio.urls_admin').resolve_error_handler(404), views.admin_not_found)
        for host, template, _lane in NOT_FOUND_TEMPLATES:
            with self.subTest(host=host):
                response = Client(HTTP_HOST=host).get('/no-such-page/')
                self.assertEqual([used.name for used in response.templates], [template])

    def test_each_hosts_404_page_is_djangos_own_while_its_stub_comment_stands(self):
        for host, template, lane in NOT_FOUND_TEMPLATES:
            marker = template_stub_lane(template)
            with self.subTest(host=host, stub=marker):
                response = Client(HTTP_HOST=host).get('/no-such-page/')
                self.assertEqual(response.status_code, 404)
                if marker is not None:  # S0's page, release 3's bytes; the lane deletes the comment as it restyles
                    self.assertEqual(marker, lane)
                    self.assertEqual(response.content, NOT_FOUND_PAGE,
                                     f'{template} still opens with its R4 stub comment: delete it once restyled')

    def test_the_stub_readers_read_only_a_stubs_own_marker(self):
        self.assertEqual(TEMPLATE_STUB.match('{# R4 stub: lane CU restyles this. The page. #}\n').group(1), 'CU')
        for source in ('{# Release 4: the page lane CU restyles. #}\n', '<!doctype html>{# R4 stub: lane CU restyles this. #}',
                       '{# R4 stub: lane CU restyles it. #}'):
            with self.subTest(source=source):
                self.assertIsNone(TEMPLATE_STUB.match(source))
        self.assertIsNone(stub_lane('/api/session'))  # a view that never was a stub
        self.assertEqual(stub_lane('/api/billing/method'), r4_stub_lane(billing_api.method))


# --- the contract file's billing entries ---------------------------------------------------------------------------

class ContractTests(SimpleTestCase):
    def test_the_billing_entries_are_frozen_with_billings_own_values(self):
        contract = r.scan_customer().CONTRACT
        self.assertEqual(contract['session']['keys']['billing'], {'ref': 'billing_session', 'nullable': True})
        block = contract['types']['billing_session']['keys']
        self.assertEqual(sorted(block), sorted([
            'method', 'price_cents', 'balance_cents', 'held_cents', 'credit_limit_cents', 'credit_used_cents',
            'available_cents', 'documents_left', 'state', 'paused', 'can_upload', 'can_act', 'bill', 'unpaid_bill',
            'funds_request']))
        self.assertEqual(block['method']['enum'], [billing.PREPAID, billing.MONTHLY])
        self.assertEqual(block['state']['enum'], [billing.OK, billing.LOW, billing.PAUSED])
        self.assertEqual(block['paused']['enum'], list(billing.PAUSE_REASONS))
        self.assertEqual(contract['billing_refused']['keys']['details']['keys']['billing']['enum'],
                         list(billing.PAUSE_REASONS))
        self.assertEqual(contract['types']['ledger_row']['keys']['kind']['enum'], list(billing.LEDGER_KINDS))
        self.assertEqual(billing.LEDGER_KINDS, ('document_charge', 'not_charged', 'payment', 'bonus', 'refund',
                                                'method_changed', 'funds_requested', 'credit_limit_changed'))

    def test_a_sample_of_each_answer_holds_and_a_key_left_out_or_added_is_a_difference(self):
        sc = r.scan_customer()
        contract = sc.CONTRACT
        block = billing_block(bill=bill(state='open', documents=0, amount_cents=0, due_on='2026-12-15'),
                              unpaid_bill=bill())
        self.assertEqual(sc.shape_problems(block, {'ref': 'billing_session'}), [])
        self.assertEqual(sc.shape_problems(billing_block(method='monthly', available_cents=None, documents_left=None,
                                                         state='paused', paused='bill_overdue', can_upload=False),
                                           {'ref': 'billing_session'}), [])
        self.assertTrue(sc.shape_problems({**block, 'cost_cents': 1}, {'ref': 'billing_session'}))
        self.assertTrue(sc.shape_problems({key: value for key, value in block.items() if key != 'held_cents'},
                                          {'ref': 'billing_session'}))
        self.assertTrue(sc.shape_problems(billing_block(state='empty'), {'ref': 'billing_session'}))
        page = {'billing': block, 'workspace': WORKSPACE, 'next': None, 'bills': [bill(state='paid', paid_cents=1600)],
                'funds_requests': [block['funds_request']],
                'ledger': [ledger_row(), ledger_row(id='2', kind='not_charged', text='Not charged', amount_cents=0,
                                                    detail='The coding review could not finish.'),
                           ledger_row(id='3', kind='payment', text='Payment received', document=None,
                                      detail='Bank transfer', amount_cents=8000, balance_after_cents=8400),
                           ledger_row(id='4', document={'id': None, 'title': 'A destroyed document'},
                                      on_bill=True, bill_period='2026-11-01', balance_after_cents=None)]}
        self.assertEqual(sc.shape_problems(page, contract['billing']), [])
        self.assertEqual(sc.shape_problems({'funds_request': block['funds_request'], 'message': 'Received.'},
                                           contract['billing_funds_request']), [])
        self.assertEqual(sc.shape_problems({'billing': block, 'message': 'Your method is now a prepaid balance.'},
                                           contract['billing_method']), [])
        hits = sc.scan_json(page, sc.scan_context())
        self.assertEqual([hit for hit in hits if hit['severity'] == 'hard'], [])

    def test_no_billing_key_is_one_the_denylist_forbids(self):
        contract, denylist = r.scan_customer().CONTRACT, r.denylist()
        keys = set()

        def collect(node):
            if isinstance(node, dict):
                keys.update(node.get('keys', {}))
                for value in node.values():
                    collect(value)
        for name in ('billing_session', 'bill', 'funds_request', 'ledger_document', 'ledger_row'):
            collect(contract['types'][name])
        for name in ('billing', 'billing_funds_request', 'billing_method', 'billing_refused'):
            collect(contract[name])
        self.assertGreater(len(keys), 30)
        self.assertEqual(keys & set(denylist['forbidden_keys']), set())
