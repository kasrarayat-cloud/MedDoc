"""Unit tests for the harness@2 additions to ops/install.py (cpt-studio/HARNESS.md section 11): the license-note phase,
the peer-review stages on an undo, and migration 0008 in the image phase's receipt. No Docker, sudo or network.

Run from cpt-studio/:  python3 -B -m unittest discover -s ops -p 'test_*.py' -v

Every refusal is proven to refuse BEFORE it acts: the acting call (the in-image correction, the close) is recorded and
asserted not to have happened. The in-image scripts themselves (LICENSE_NOTE_FIX, CLOSE_STAGES) also run, as
`manage shell -c` runs them, on a real PostgreSQL database when one is configured the way CI configures it
(CPT_STUDIO_DB_* naming a port that is not the live database's): these tests create a throwaway database there and drop
it again. Without one those tests are skipped, never passed. Synthetic data only.
"""
import ast
import base64
import datetime as dt
import hashlib
import io
import json
import os
import sys
import tarfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install  # noqa: E402
from test_install import TemporaryDirectoryTest, guard_host, release_host  # noqa: E402


def setUpModule():
    guard_host()  # no test here reaches Docker, sudo, nginx or a live port (test_install)


APP_ROOT = Path(__file__).resolve().parents[1]
REVISION = 'a' * 40
OTHER = 'b' * 40
IMAGE = 'sha256:' + 'c' * 64
OLDER_IMAGE = 'sha256:' + 'd' * 64
# The owner's texts (2026-11-01), as the task that ordered this phase gave them.
OLD_NOTE = ('CPT codes are copyright the American Medical Association; descriptors are not imported or displayed. Used '
            'for internal synthetic evaluation only; commercial CPT use requires an AMA license.')
NEW_NOTE = ('CPT codes are copyright the American Medical Association; descriptors are not imported or displayed. CPT '
            'Studio holds no AMA licence; whether its use of CPT content needs one is an open owner decision.')
MIGRATION_0008 = '0008_harness2_exchanges_tools_confirmations'
# Release 4 (lane S0's contract, section M; lane BC's migration, lane RL's entry): billing's tables, new tables only
MIGRATION_0029 = '0029_r4_billing'
# D572 (its build specification 2.3): the specialty check's two migrations after 0029, each adding one nullable column to
# one table - with the one reason the installer's gate reads for each (tests/test_specialty_migrations.py pins their shape)
D572_MIGRATIONS = {'0030_workspace_added_specialties': 'workspace.added_specialties: nullable',
                   '0031_codinground_specialty_check': 'codinground.specialty_check: nullable'}
# Release 4.5 (the page check): one nullable column on one table after D572's, read safe with its one reason
# (tests/test_pagecheck_migration.py pins its shape)
R45_MIGRATIONS = {'0032_codinground_page_facts': 'codinground.page_facts: nullable',
                  # the legal hold: one new table (tests/test_legal_hold.py)
                  '0033_legal_hold': 'LegalHold: a new table no older revision reads',
                  # a practice's time zone (tests/test_zones.py)
                  '0034_workspace_time_zone': 'workspace.time_zone: nullable'}
BILLING_MODELS = ('BillingAccount', 'BillableDocument', 'LedgerEntry', 'MonthlyBill', 'FundsRequest')
NEW_TABLE = ': a new table no older revision reads'
ON_A_NEW_TABLE = ('a constraint on a table this migration creates', 'an index (writes are not refused)')


def billing_verdict_problems(verdict) -> list:
    """What makes the gate's ``verdict`` on 0029 other than lane S0's contract (section M) allows: read safe, each of
    BILLING_MODELS created once and no other table, and every other reason a constraint or an index on one of them
    (never a column, a constraint or an index on a table an older revision reads)."""
    problems = [] if verdict.get('safe') is True else ['the gate does not read it safe']
    why = list(verdict.get('why') or [])
    created = sorted(reason[:-len(NEW_TABLE)] for reason in why if reason.endswith(NEW_TABLE))
    if created != sorted(BILLING_MODELS):
        problems.append(f'it creates {created}, not {sorted(BILLING_MODELS)}')
    tables = {name.lower() for name in BILLING_MODELS}
    for reason in why:
        table, _, said = reason.partition(': ')
        if not reason.endswith(NEW_TABLE) and (table not in tables or said not in ON_A_NEW_TABLE):
            problems.append(f'the gate reads {reason!r}')
    return problems
WHY_0008 = ['FindingConfirmation: a new table no older revision reads',
            'ProviderExchange: a new table no older revision reads',
            'ToolCall: a new table no older revision reads',
            'providerexchange: a constraint on a table this migration creates',
            'toolcall: a constraint on a table this migration creates']


def module_constants(path, names, *, within=None):
    """Literal values of the names assigned in ``path`` (at module level, or in class ``within``), read with ast: no
    Django code is imported here. A tuple of earlier names is resolved."""
    tree = ast.parse(Path(path).read_text(encoding='utf-8'))
    body = tree.body
    if within:
        body = next(node.body for node in body if isinstance(node, ast.ClassDef) and node.name == within)
    found = {}
    for node in body:
        if not (isinstance(node, ast.Assign) and len(node.targets) == 1):
            continue
        target, value = node.targets[0], node.value
        pairs = (list(zip(target.elts, value.elts)) if isinstance(target, ast.Tuple) and isinstance(value, ast.Tuple)
                 else [(target, value)])
        for name, item in pairs:
            if not isinstance(name, ast.Name):
                continue
            if isinstance(item, ast.Tuple) and all(isinstance(e, ast.Name) and e.id in found for e in item.elts):
                found[name.id] = tuple(found[e.id] for e in item.elts)
            else:
                try:
                    found[name.id] = ast.literal_eval(item)
                except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError):
                    pass
    return {name: found[name] for name in names}


def job_kinds():
    return module_constants(APP_ROOT / 'studio' / 'models.py', ('PARTICIPANT_KINDS', 'PEER_KINDS'), within='Job')


# --- the notes --------------------------------------------------------------------------------------------------------

class LicenseNoteTextTests(unittest.TestCase):
    def test_the_two_notes_are_the_owners_texts_exactly(self):
        self.assertEqual(install.LICENSE_NOTE_OLD, OLD_NOTE)
        self.assertEqual(install.LICENSE_NOTE_NEW, NEW_NOTE)
        # the corrected note states a fact, never a permission (HARNESS.md 11.6)
        for wording in ('internal synthetic evaluation', 'commercial', 'requires an AMA license'):
            self.assertNotIn(wording, install.LICENSE_NOTE_NEW)

    def test_the_importer_writes_one_of_the_two_notes_and_never_a_third(self):
        # The phase runs only where the image's importer writes the corrected note (LICENSE_NOTE_FIX refuses otherwise),
        # so the installer's texts must be the importer's: the old one until the importer's correction is merged, the
        # new one after. A third wording is drift between the two packages.
        note = module_constants(APP_ROOT / 'studio' / 'reference' / 'importers.py', ('LICENSE_NOTE',))['LICENSE_NOTE']
        self.assertIn(note, (install.LICENSE_NOTE_OLD, install.LICENSE_NOTE_NEW))


# --- arguments and the phase table ------------------------------------------------------------------------------------

class LicenseNoteArgumentTests(unittest.TestCase):
    BASE = ['--revision', REVISION, '--receipts', '/tmp/receipts', '--phase', 'license-note']

    def test_the_phase_takes_no_argument_of_its_own(self):
        with mock.patch('sys.stderr', io.StringIO()):
            self.assertEqual(install.parse_args(self.BASE).phase, 'license-note')
        self.assertIs(install.PHASES['license-note'], install.phase_license_note)
        for extra in (('--pfs-zip', '/x/a.zip'), ('--provider-mode', 'disabled'), ('--astra-mode', 'live'),
                      ('--access-check',), ('--owner-username', 'owner'), ('--reset-passwords',)):
            with self.subTest(extra=extra), self.assertRaises(SystemExit) as caught, \
                    mock.patch('sys.stderr', io.StringIO()):
                install.parse_args([*self.BASE, *extra])
            self.assertEqual(caught.exception.code, 2)


# --- the phase, with its surroundings replaced ------------------------------------------------------------------------

def counts_answer(**overrides):
    answer = {'rows': 3, 'before': {'old': 2, 'new': 0, 'other': 1}, 'after': {'old': 0, 'new': 2, 'other': 1},
              'updated': 2, 'updated_keys': ['cms-mue-practitioner-2026q4', 'cms-pfs-rvu26d'],
              'other_keys': ['cms-pfs-synthetic'], 'assessments_with_old_note': 5}
    answer.update(overrides)
    return answer


class LicenseNotePhaseTests(TemporaryDirectoryTest):
    """The REAL phase_license_note; Docker, the database and the in-image script are replaced and recorded."""

    def setUp(self):
        super().setUp()
        self.calls, self.migrated, self.answer = [], 0, counts_answer()

    def oneshot(self, image_id, command, env_bytes, **kwargs):
        self.calls.append(('oneshot', image_id, command, kwargs))
        return SimpleNamespace(returncode=self.migrated, stdout=b'', stderr=b'')

    def app_script(self, image_id, env_bytes, body, params, **kwargs):
        self.calls.append(('script', image_id, body, params, kwargs))
        return self.answer

    def run_phase(self, **patches):
        ctx = install.Context(SimpleNamespace(phase='license-note', revision=REVISION), self.tmp)
        defaults = {'installed_image': mock.Mock(return_value=IMAGE), 'require_db': mock.Mock(),
                    'read_protected_env': mock.Mock(return_value=b'CPT_STUDIO_SECRET_KEY=synthetic\n'),
                    'oneshot': self.oneshot, 'app_script': self.app_script}
        defaults.update(patches)
        with mock.patch.multiple(install, **defaults):
            return install.phase_license_note(ctx)

    def acted(self):
        return [call for call in self.calls if call[0] == 'script']

    def test_it_checks_the_schema_then_corrects_in_this_revisions_image_and_records_the_counts(self):
        details = self.run_phase()
        self.assertEqual([call[0] for call in self.calls], ['oneshot', 'script'])
        _, image, command, kwargs = self.calls[0]
        self.assertEqual((image, command, kwargs), (IMAGE, ['manage', 'migrate', '--check'], {'timeout': 120}))
        _, image, body, params, kwargs = self.calls[1]
        self.assertEqual((image, body), (IMAGE, install.LICENSE_NOTE_FIX))
        self.assertEqual(params, {'old': OLD_NOTE, 'new': NEW_NOTE})
        self.assertEqual(kwargs, {'what': 'Correcting the reference licence note'})
        self.assertEqual({key: details[key] for key in install.LICENSE_NOTE_ANSWER}, counts_answer())
        self.assertEqual((details['old_note'], details['new_note']), (OLD_NOTE, NEW_NOTE))
        self.assertEqual(details['old_note_sha256'], hashlib.sha256(OLD_NOTE.encode()).hexdigest())
        self.assertEqual(details['new_note_sha256'], hashlib.sha256(NEW_NOTE.encode()).hexdigest())
        self.assertEqual(details['image_id'], IMAGE)
        self.assertEqual(details['summary'], 'licence note corrected on 2 reference source(s): '
                                             'cms-mue-practitioner-2026q4, cms-pfs-rvu26d')

    def test_with_no_old_note_left_it_changes_nothing_and_says_so(self):
        self.answer = counts_answer(before={'old': 0, 'new': 2, 'other': 1}, updated=0, updated_keys=[])
        details = self.run_phase()
        self.assertEqual(details['summary'], 'no reference source holds the old licence note; nothing changed')
        self.assertEqual((details['updated'], details['before'], details['after']),
                         (0, {'old': 0, 'new': 2, 'other': 1}, {'old': 0, 'new': 2, 'other': 1}))
        self.answer = counts_answer(rows=0, before={'old': 0, 'new': 0, 'other': 0},
                                    after={'old': 0, 'new': 0, 'other': 0}, updated=0, updated_keys=[], other_keys=[],
                                    assessments_with_old_note=0)
        self.assertIn('nothing changed', self.run_phase()['summary'])  # no source imported yet

    def test_every_refusal_comes_before_the_correction(self):
        refusals = {
            'no image of this revision': {'installed_image': mock.Mock(side_effect=install.InstallError(
                'No successful --phase image receipt for this revision.'))},
            'no database': {'require_db': mock.Mock(side_effect=install.InstallError(
                'cpt-studio-db is not present; run --phase db first.'))},
            'no secrets': {'read_protected_env': mock.Mock(side_effect=install.InstallError(
                'A protected environment file lacks: CPT_STUDIO_DB_PASSWORD.'))},
        }
        for label, patches in refusals.items():
            self.calls.clear()
            with self.subTest(label), self.assertRaises(install.InstallError):
                self.run_phase(**patches)
            self.assertEqual(self.calls, [])  # not even the schema check ran
        self.calls.clear()
        self.migrated = 1  # migrations pending
        with self.assertRaises(install.InstallError) as caught:
            self.run_phase()
        self.assertIn('run --phase app first. Nothing was changed.', str(caught.exception))
        self.assertEqual(self.acted(), [])

    def test_an_image_whose_importer_writes_another_note_is_refused_with_nothing_changed(self):
        reason = ('this image writes another note on a source it imports (studio.reference.importers.LICENSE_NOTE is '
                  'not the corrected text), so its next import would undo the correction')
        self.answer = {'refused': reason}
        with self.assertRaises(install.InstallError) as caught:
            self.run_phase()
        self.assertEqual(str(caught.exception), f'{reason}; nothing was changed. Install a revision whose importer '
                                                'writes the corrected note, then run this phase.')
        self.assertEqual(caught.exception.details, {'refused': reason})

    def test_an_answer_that_does_not_add_up_fails_the_phase(self):
        cases = {
            'not the counts': {'closed': 2},
            'not a dict': ['rows', 3],
            'a count that is not a number': counts_answer(updated='2'),
            'more updated than were old': counts_answer(updated=3),
            'an old note left': counts_answer(after={'old': 1, 'new': 1, 'other': 1}),
            'another note changed': counts_answer(after={'old': 0, 'new': 3, 'other': 0}),
            'a row gained': counts_answer(rows=4),
            'keys that do not match the count': counts_answer(updated_keys=['cms-pfs-rvu26d']),
            'other keys that do not match the count': counts_answer(other_keys=[]),
            'no assessment count': {key: value for key, value in counts_answer().items()
                                    if key != 'assessments_with_old_note'},
        }
        for label, answer in cases.items():
            self.answer = answer
            with self.subTest(label), self.assertRaises(install.InstallError) as caught:
                self.run_phase()
            self.assertIn('The licence note correction answered, but', str(caught.exception))
            self.assertIn('Run --phase license-note again', str(caught.exception))
            self.assertEqual(caught.exception.details, {'answer': answer})

    def test_the_problem_reader(self):
        self.assertEqual(install.license_note_problem(counts_answer()), '')
        self.assertEqual(install.license_note_problem(counts_answer(before={'old': 0, 'new': 2, 'other': 1},
                                                                    updated=0, updated_keys=[])), '')
        self.assertEqual(install.license_note_problem(None), 'its answer is not the counts this phase reads')
        self.assertEqual(install.license_note_problem(counts_answer(before={'old': 2, 'new': 0})),
                         'its answer is not the counts this phase reads')
        self.assertIn('do not add up', install.license_note_problem(counts_answer(updated=1)))

    def test_through_main_the_receipt_records_both_texts_and_the_counts(self):
        receipts = self.tmp / 'receipts'
        stdout = io.StringIO()
        umask = os.umask(0o077)
        os.umask(umask)
        try:
            with mock.patch.multiple(install, installed_image=mock.Mock(return_value=IMAGE), require_db=mock.Mock(),
                                     read_protected_env=mock.Mock(return_value=b''), oneshot=self.oneshot,
                                     app_script=self.app_script,
                                     check_door=mock.Mock(return_value={'declaration_commit': OTHER}),
                                     check_tree=mock.Mock(return_value={'mode': 'exact'})), \
                    mock.patch('sys.stdout', stdout):
                code = install.main(['--phase', 'license-note', '--revision', REVISION, '--receipts', str(receipts)])
        finally:
            os.umask(umask)
        self.assertEqual(code, 0, stdout.getvalue())
        line = json.loads(stdout.getvalue())
        self.assertEqual((line['phase'], line['ok']), ('license-note', True))
        record = json.loads(Path(line['receipt']).read_text())
        self.assertEqual(Path(line['receipt']).name[:len('license-note-')], 'license-note-')
        self.assertTrue(record['ok'])
        for key, value in counts_answer().items():
            self.assertEqual(record['details'][key], value)
        self.assertEqual((record['details']['old_note'], record['details']['new_note']), (OLD_NOTE, NEW_NOTE))


# --- the peer reviews on an undo --------------------------------------------------------------------------------------

class PeerStagesOnUndoTests(TemporaryDirectoryTest):
    """harness@2's stage kinds astra_peer and fable_peer (Job.PEER_KINDS) are closed, as astra and fable are, by every
    undo whose next worker does not run them; one that does keeps them."""

    def pair(self, revision=REVISION, image=IMAGE):
        return {role: {'Id': f'{role}-id', 'Image': image, 'Created': '2026-11-01T12:00:00.000000Z',
                       'State': {'Running': True},
                       'Config': {'Labels': {install.LABEL: '1', install.ROLE_LABEL: role,
                                             install.REVISION_LABEL: revision}}}
                for role in ('web', 'worker')}

    def test_the_peer_kinds_are_the_models_and_no_worker_before_harness2_runs_them(self):
        kinds = job_kinds()
        self.assertEqual(kinds, {'PARTICIPANT_KINDS': ('astra', 'fable'), 'PEER_KINDS': ('astra_peer', 'fable_peer')})
        for kind in kinds['PARTICIPANT_KINDS'] + kinds['PEER_KINDS']:
            self.assertNotIn(kind, install.COMMON_STAGE_KINDS)
        # with no next worker to ask, the close keeps only the four common kinds: every harness stage is closed
        self.assertEqual(install.stage_kinds_of(None, b''), list(install.COMMON_STAGE_KINDS))
        self.assertEqual(install.stage_kinds_of('not-an-image-id', b''), list(install.COMMON_STAGE_KINDS))
        with mock.patch.object(install, 'app_script', side_effect=install.InstallError('the image did not answer')):
            self.assertEqual(install.stage_kinds_of(OLDER_IMAGE, b''), list(install.COMMON_STAGE_KINDS))
        self.assertIn('Job.objects.exclude(kind__in=kept)', install.CLOSE_STAGES)

    def rollback(self, parked_kinds):
        """phase_rollback_app over this revision's pair, a parked pair whose worker runs ``parked_kinds``."""
        live = {install.SERVICES[role]: container for role, container in self.pair().items()}
        live.update({install.SERVICES[role] + '-previous': container
                     for role, container in self.pair(OTHER, OLDER_IMAGE).items()})
        closed = {}

        def docker(*args, **kwargs):
            if args[0] == 'rm':
                for name, container in list(live.items()):
                    if container['Id'] == args[2] and not name.endswith('-previous'):
                        del live[name]
            return SimpleNamespace(returncode=0, stdout=b'', stderr=b'')

        def script(image_id, env_bytes, body, params, **kwargs):
            self.assertEqual((image_id, body), (OLDER_IMAGE, install.UNRUNNABLE_STAGES))  # asked of the next worker
            return {'known': parked_kinds, 'stuck': 0, 'kinds': []}

        def close(image_id, env_bytes, since, revision, reason, kinds):
            closed.update(image=image_id, kinds=kinds)
            return {'closed': 2, 'kinds': ['astra_peer', 'fable_peer'], 'hazards': {}, 'relabel': []}
        with mock.patch.multiple(install, inspect=mock.Mock(side_effect=lambda kind, name: live.get(name)),
                                 docker=docker, read_protected_env=mock.Mock(return_value=b''),
                                 require_db=mock.Mock(), undo_hazards=mock.Mock(return_value={}),
                                 app_script=script, close_undone_stages=close,
                                 keep_container_log=mock.Mock(return_value={'kept': 0}),  # A13, before each rm
                                 put_back_states=mock.Mock(return_value={'encounters': 0, 'changed': {}})):
            details = install.phase_rollback_app(install.Context(SimpleNamespace(phase='rollback-app',
                                                                                 revision=REVISION), self.tmp))
        return closed, details

    def test_rollback_app_closes_with_the_next_workers_own_kinds(self):
        # a next worker that runs the participants' first readings but no peer review keeps astra and fable stages and
        # closes the peer reviews; one before the harness runs neither
        harness1 = ['analyze', 'assess', 'astra', 'extract', 'fable', 'predict', 'review2']
        for kinds in (harness1, ['analyze', 'assess', 'extract', 'predict', 'review2']):
            with self.subTest(kinds=kinds):
                closed, details = self.rollback(kinds)
                self.assertEqual(closed, {'image': IMAGE, 'kinds': kinds})  # closed with the undone pair's image
                for peer in job_kinds()['PEER_KINDS']:
                    self.assertNotIn(peer, closed['kinds'])
                self.assertEqual(details['stages_closed']['kinds'], ['astra_peer', 'fable_peer'])

    def test_a_failed_replacement_closes_with_the_parked_workers_kinds(self):
        old = self.pair(OTHER, OLDER_IMAGE)
        live = {install.SERVICES[role]: container for role, container in old.items()}
        closed = {}

        def docker(*args, **kwargs):
            if args[0] == 'rename':
                live[args[2]] = live.pop(args[1])
            elif args[0] == 'run':
                name = args[args.index('--name') + 1]
                role = 'web' if name == install.SERVICES['web'] else 'worker'
                live[name] = {**old[role], 'Id': f'new-{role}', 'Image': IMAGE}
            elif args[0] == 'rm':
                for name, container in list(live.items()):
                    if container['Id'] == args[2]:
                        del live[name]
            return SimpleNamespace(returncode=0, stdout=b'', stderr=b'')

        def wait(role, revision, image_id):
            if role == 'worker':
                raise install.InstallError('cpt-studio-worker did not become ready')
            return {'id': 'new-web'}

        def close(image_id, env_bytes, since, revision, reason, kinds):
            closed.update(image=image_id, kinds=kinds, reason=reason)
            return {'closed': 1, 'kinds': ['astra_peer'], 'hazards': {}, 'relabel': []}
        parked_kinds = ['analyze', 'assess', 'extract', 'predict', 'review2']
        ctx = install.Context(SimpleNamespace(phase='app', revision=REVISION), self.tmp)
        with mock.patch.multiple(install, inspect=mock.Mock(side_effect=lambda kind, name: live.get(name)),
                                 docker=docker, wait_service=wait, close_undone_stages=close,
                                 app_script=mock.Mock(return_value={'known': parked_kinds, 'stuck': 0, 'kinds': []}),
                                 keep_container_log=mock.Mock(return_value={'kept': 0}),  # A13, before each rm
                                 put_back_states=mock.Mock(return_value={'encounters': 0, 'changed': {}})), \
                self.assertRaises(install.InstallError):
            install.replace_services(ctx, IMAGE, b'', 'disabled', '', {'astra': 'live', 'fable': 'live'})
        self.assertEqual(closed['image'], IMAGE)
        self.assertEqual(closed['kinds'], parked_kinds)
        self.assertEqual(closed['reason'], 'its installation failed and the previous revision was restored')
        self.assertEqual({name: container['Id'] for name, container in live.items()},
                         {install.SERVICES['web']: 'web-id', install.SERVICES['worker']: 'worker-id'})


# --- migration 0008 in the image phase's receipt ----------------------------------------------------------------------

CONVERTED = {'head': '%PDF-', 'bytes': 8123, 'sha256': 'e' * 64}  # what the image's conversion gate answers here


class MigrationReceiptTests(TemporaryDirectoryTest):
    def archive(self):
        """git archive of a revision whose migrations are the committed ones, as the image phase reads it."""
        buffer = io.BytesIO()
        with tarfile.open(fileobj=buffer, mode='w') as tar:
            for directory in ('cpt-studio', 'cpt-studio/studio', 'cpt-studio/studio/migrations', 'cpt-studio/deploy'):
                info = tarfile.TarInfo(directory)
                info.type = tarfile.DIRTYPE
                info.mode = 0o755
                tar.addfile(info)
            files = {f'cpt-studio/studio/migrations/{path.name}': path.read_bytes()
                     for path in sorted((APP_ROOT / 'studio' / 'migrations').glob('*.py'))}
            files.update({'cpt-studio/deploy/.dockerignore': b'', 'cpt-studio/deploy/Dockerfile': b'FROM synthetic\n'})
            for name, data in files.items():
                info = tarfile.TarInfo(name)
                info.size, info.mode = len(data), 0o644
                tar.addfile(info, io.BytesIO(data))
        return buffer.getvalue()

    def test_the_image_phase_accepts_0008_and_its_receipt_says_why(self):
        image = {'Id': IMAGE, 'Size': 1,
                 'Config': {'User': f'{install.APP_UID}:{install.APP_UID}',
                            'Env': [f'CPT_STUDIO_RELEASE_SHA={REVISION}'],
                            'Labels': {install.LABEL: '1', install.ROLE_LABEL: 'app-image',
                                       install.REVISION_LABEL: REVISION}}}
        built = []

        def docker(*args, **kwargs):
            built.append(args[0] if args[0] == 'build' else args[-1])
            if 'soffice' in args and '--version' in args:  # the Fable coding build's image checks (ops/install.py)
                return SimpleNamespace(returncode=0, stdout=b'LibreOffice 7.4.7.2 40(Build:2)\n', stderr=b'')
            if install.ANTHROPIC_SDK_SCRIPT in args:
                return SimpleNamespace(returncode=0, stdout=install.ANTHROPIC_SDK_VERSION.encode() + b'\n', stderr=b'')
            if args[-3:-1] == ('shell', '-c') and install.CONVERSION_GATE in args[-1]:  # the conversion gate
                return SimpleNamespace(returncode=0, stdout=(install.CONVERSION_ANSWER + json.dumps(CONVERTED)
                                                             + '\n').encode(), stderr=b'')
            return SimpleNamespace(returncode=0, stdout=b'', stderr=b'')
        receipts = self.tmp / 'receipts'
        stdout = io.StringIO()
        umask = os.umask(0o077)
        os.umask(umask)
        try:
            with mock.patch.multiple(install, run=mock.Mock(return_value=SimpleNamespace(returncode=0,
                                                                                       stdout=self.archive())),
                                     docker=docker, inspect=mock.Mock(return_value=image),
                                     check_door=mock.Mock(return_value={'declaration_commit': OTHER}),
                                     check_tree=mock.Mock(return_value={'mode': 'exact'})), \
                    mock.patch('sys.stdout', stdout):
                code = install.main(['--phase', 'image', '--revision', REVISION, '--receipts', str(receipts)])
        finally:
            os.umask(umask)
        self.assertEqual(code, 0, stdout.getvalue())
        self.assertEqual(built[0], 'build')  # the gate passed: the build ran
        record = json.loads(Path(json.loads(stdout.getvalue())['receipt']).read_text())
        self.assertEqual((record['details']['soffice'], record['details']['anthropic']),
                         ('LibreOffice 7.4.7.2 40(Build:2)', install.ANTHROPIC_SDK_VERSION))  # the image checks ran
        migrations = record['details']['migrations']
        self.assertEqual(migrations['baseline'], '0005')
        # the core repair's three additive migrations (2026-11-03: decision modifiers, operator grants and report
        # audience, member answers and the upload key), each read safe by the same gate (the last assertion)
        # completion repair (2026-11-06, U11): 0013 binds a member's answer to the question it answered and closes a
        # question with its answer - a column with a database default and a nullable foreign key, read safe
        # Gemini migration (2026-11-09, S05): 0014 adds the persisted event inventory and the interpreter hold and its
        # release - three new tables, an index and a constraint on a table it creates - and three nullable columns
        # that bind a context and an assessment to the inventory they were made from, read safe
        # release 1 (RELEASE-1-SPEC 3.1): 0017 adds eight tables, twelve nullable columns and an index, read safe (its
        # reasons: ops/test_install.py ReleaseOneMigrationTests)
        # refutation rounds 1 and 2 of release 1: 0018 adds two tables, a nullable column, ten non-unique indexes and a
        # constraint on a table it creates, read safe (its reasons: tests/test_r1_repair_s.py StoreContractTests)
        # release 2 (RELEASE-2-SPEC R2-23, D-R2-15): 0019, 0020 and 0021 each add Django's own non-unique indexes to one
        # existing table (the paged lists' two to studio_encounter, a round's runs and the runs in flight to
        # studio_providerrun, the open rounds to studio_codinground), read safe (ops/test_install.py
        # ReleaseTwoMigrationTests also pins the one-table rule)
        # release 3 (RELEASE-3 R3-2 and section 6; D-X-51 (c)): 0022 creates the two ICD-10-CM tables with their own
        # constraints and index - CreateModel only, locking no existing table - read safe (its verdict below)
        self.assertEqual(sorted(migrations['after_baseline']), ['0006_services_completeness_second_review',
                                                                '0007_harness_participants_retrieval', MIGRATION_0008,
                                                                '0009_cux_review', '0010_cux_operator', '0011_cux_flow',
                                                                '0012_cux_worker_beat',
                                                                '0013_completion_answer_binding',
                                                                '0014_event_inventory',
                                                                '0015_inventory_appraisal', '0016_fable_coding',
                                                                '0017_r1_security', '0018_r1_availability',
                                                                '0019_r2_document_lists', '0020_r2_run_lookups',
                                                                '0021_r2_round_sweep', '0022_r3_icd10cm',
                                                                '0023_r3_round_diagnoses',
                                                                '0024_r3_round_answers', '0025_r3_found_answer',
                                                                '0026_r3_found_actions', '0027_r3_answer_replaces',
                                                                '0028_r3_run_lookups',
                                                                # release 4: lane BC's 0029, once it is on the
                                                                # branch (ReleaseFourBillingMigrationTests)
                                                                *([MIGRATION_0029] if (APP_ROOT / 'studio' / 'migrations' / f'{MIGRATION_0029}.py').is_file() else []),
                                                                # D572: the specialty check's two, after it
                                                                *D572_MIGRATIONS,
                                                                # release 4.5: the page check's one
                                                                *R45_MIGRATIONS])
        # D572: 0030 and 0031 each add one nullable JSON column to one table, read safe with that one reason; release
        # 4.5's 0032 likewise
        for name, why in {**D572_MIGRATIONS, **R45_MIGRATIONS}.items():
            self.assertEqual(migrations['after_baseline'][name], {'safe': True, 'why': [why]})
        # release 3 (R3-8, D-X-51): 0023 adds two nullable JSON columns to studio_codinground - a round's diagnoses and
        # its lookups of the official lists - read safe (ReleaseThreeDiagnosisMigrationTests below pins its shape)
        self.assertEqual(migrations['after_baseline']['0023_r3_round_diagnoses'],
                         {'safe': True, 'why': ['codinground.diagnoses: nullable',
                                                'codinground.diagnosis_reference: nullable']})
        for name, model, indexes in (('0019_r2_document_lists', 'encounter', 2), ('0020_r2_run_lookups', 'providerrun', 2),
                                     ('0021_r2_round_sweep', 'codinground', 1)):
            self.assertEqual(migrations['after_baseline'][name],
                             {'safe': True, 'why': [f'{model}: an index (writes are not refused)'] * indexes})
        self.assertEqual(migrations['after_baseline'][MIGRATION_0008], {'safe': True, 'why': WHY_0008})
        self.assertEqual(migrations['after_baseline']['0013_completion_answer_binding'],
                         {'safe': True, 'why': ['memberanswer.question: NOT NULL with a database default (db_default)',
                                                'clarification.answer: nullable']})
        self.assertEqual(migrations['after_baseline']['0014_event_inventory'],
                         {'safe': True, 'why': ['EventInventory: a new table no older revision reads',
                                                'eventinventory: an index (writes are not refused)',
                                                'eventinventory: a constraint on a table this migration creates',
                                                'encountercontext.event_inventory: nullable',
                                                'assessment.event_inventory: nullable',
                                                'assessment.interpretation: nullable',
                                                'InterpreterHold: a new table no older revision reads',
                                                'InterpreterHoldRelease: a new table no older revision reads']})
        # design v2 (FINAL-V2 6.3, 2026-11-12): 0015 adds EventInventory.appraisal_run, nullable, read safe; and, by
        # FINAL-V2 amendment 1 (D208; its section 10's first row, step 1d-A1), EncounterContext.earlier_assessment,
        # nullable, and the ProviderHold and ProviderHoldRelease tables, read safe
        self.assertEqual(migrations['after_baseline']['0015_inventory_appraisal'],
                         {'safe': True, 'why': ['eventinventory.appraisal_run: nullable',
                                                'encountercontext.earlier_assessment: nullable',
                                                'ProviderHold: a new table no older revision reads',
                                                'ProviderHoldRelease: a new table no older revision reads']})
        # the Fable coding build (BUILD-SPEC 2): 0016 creates its four tables - CodingRound's two nullable columns of the
        # converted Word view among its own columns - and a constraint on one of them, read safe
        self.assertEqual(migrations['after_baseline']['0016_fable_coding'],
                         {'safe': True, 'why': ['CodingRound: a new table no older revision reads',
                                                'CodingAnswer: a new table no older revision reads',
                                                'CodeDecision: a new table no older revision reads',
                                                'ExportArtifact: a new table no older revision reads',
                                                'codinground: a constraint on a table this migration creates']})
        # release 3, lane R (D-X-51 (c)): 0022's two tables, their constraints and index inside CreateModel's options
        self.assertEqual(migrations['after_baseline']['0022_r3_icd10cm'],
                         {'safe': True, 'why': ['DiagnosisRelease: a new table no older revision reads',
                                                'DiagnosisCode: a new table no older revision reads']})
        # release 3, lane A (FEATURES-SPEC R3-11 to R3-13 and section 6; D-F-22; ruling D-X-51 (c)): 0024 adds two
        # nullable columns to studio_codinground - the search's record and the automatic round's origin - read safe
        self.assertEqual(migrations['after_baseline']['0024_r3_round_answers'],
                         {'safe': True, 'why': ['codinground.answer_result: nullable',
                                                'codinground.automatic_from: nullable']})
        # 0025 creates FoundAnswer, one row per askable question, and its one-row-per-question constraint, read safe
        self.assertEqual(migrations['after_baseline']['0025_r3_found_answer'],
                         {'safe': True, 'why': ['FoundAnswer: a new table no older revision reads',
                                                'foundanswer: a constraint on a table this migration creates']})
        # 0026 creates the answer hold, its release and the acts on found answers, read safe
        self.assertEqual(migrations['after_baseline']['0026_r3_found_actions'],
                         {'safe': True, 'why': ['AnswerHold: a new table no older revision reads',
                                                'AnswerHoldRelease: a new table no older revision reads',
                                                'FoundAnswerAction: a new table no older revision reads']})
        # 0027 adds two nullable keys to FoundAnswer on studio_codinganswer (a member's change, a passage he chose), read
        # safe
        self.assertEqual(migrations['after_baseline']['0027_r3_answer_replaces'],
                         {'safe': True, 'why': ['codinganswer.replaces_found: nullable',
                                                'codinganswer.chosen_from: nullable']})
        # 0028 adds Django's own non-unique index of a round's runs of the four coding purposes to studio_providerrun,
        # read safe
        self.assertEqual(migrations['after_baseline']['0028_r3_run_lookups'],
                         {'safe': True, 'why': ['providerrun: an index (writes are not refused)']})
        # release 4 (lane S0's contract, M): 0029 creates billing's five tables and their constraints and indexes,
        # nothing else, read safe - as the image phase's receipt records it
        if MIGRATION_0029 in migrations['after_baseline']:
            self.assertEqual(billing_verdict_problems(migrations['after_baseline'][MIGRATION_0029]), [])
        self.assertEqual(record['details']['conversion'], CONVERTED)  # the conversion gate ran on the built image
        self.assertTrue(all(verdict['safe'] for verdict in migrations['after_baseline'].values()))

    def test_0008_adds_no_column_to_an_existing_table(self):
        tree = ast.parse((APP_ROOT / 'studio' / 'migrations' / f'{MIGRATION_0008}.py').read_text(encoding='utf-8'))
        migration = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'Migration')
        operations = next(item.value for item in migration.body
                          if isinstance(item, ast.Assign) and item.targets[0].id == 'operations')
        kinds = [install._call(element)[0] for element in operations.elts]
        self.assertEqual(kinds, ['CreateModel', 'CreateModel', 'CreateModel', 'AddConstraint', 'AddConstraint'])
        # control: the same check refuses 0008 with a NOT NULL column added to an existing table
        source = (APP_ROOT / 'studio' / 'migrations' / f'{MIGRATION_0008}.py').read_text(encoding='utf-8')
        anchor = '    operations = [\n'
        self.assertEqual(source.count(anchor), 1)
        mutated = source.replace(anchor, anchor + "        migrations.AddField(model_name='providerrun', name='loop', "
                                                  "field=models.CharField(default='', max_length=8)),\n")
        self.assertNotEqual(mutated, source)
        verdict = install.migration_verdict(mutated)
        self.assertFalse(verdict['safe'])
        self.assertEqual(verdict['why'], ['providerrun.loop: NOT NULL with no database default, so an older pair\'s '
                                          'insert is refused'])


# --- the in-image scripts on a real database --------------------------------------------------------------------------

LIVE_DB_PORT = install.DB_PORT  # the live database's port, also the settings' default: never connected to here
_DATABASE = {}


def port_number(value):
    try:
        return int(str(value).strip())
    except ValueError:
        return None


def database_problem() -> str:
    """Why the database tests cannot run here ('' when they can): they need the variables CI sets, naming a disposable
    PostgreSQL, never the live database."""
    needed = ('CPT_STUDIO_SECRET_KEY', 'CPT_STUDIO_DB_PASSWORD', 'CPT_STUDIO_DB_HOST', 'CPT_STUDIO_DB_PORT')
    missing = [name for name in needed if not os.environ.get(name)]
    if missing:
        return 'no disposable database is configured (' + ', '.join(missing) + ' not set)'
    port = port_number(os.environ['CPT_STUDIO_DB_PORT'])
    if port is None or port == LIVE_DB_PORT:
        return f'CPT_STUDIO_DB_PORT is not a disposable database\'s port (the live one is {LIVE_DB_PORT}); refused'
    if os.environ.get('CPT_STUDIO_PROVIDER_MODE', 'disabled') != 'disabled':
        return 'these tests run with CPT_STUDIO_PROVIDER_MODE=disabled only'
    if os.environ.get('DJANGO_SETTINGS_MODULE', 'cptstudio.settings') != 'cptstudio.settings':
        return 'DJANGO_SETTINGS_MODULE names other settings'
    try:
        import django  # noqa: F401
    except ImportError:
        return 'Django is not installed here'
    return ''


def database():
    """The throwaway database these tests share (migrated; created once, dropped by tearDownModule). Its name is the
    run's test-database name with '_installer' appended, so a Django suite running beside it never shares it."""
    if 'connection' not in _DATABASE:
        os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'cptstudio.settings')
        if str(APP_ROOT) not in sys.path:
            sys.path.insert(0, str(APP_ROOT))
        import django
        django.setup()
        from django.conf import settings
        from django.db import connection
        if port_number(settings.DATABASES['default']['PORT']) in (None, LIVE_DB_PORT):
            raise unittest.SkipTest('the settings name the live database, or no port; refused')
        test = dict(connection.settings_dict.get('TEST') or {})
        test['NAME'] = f"test_cptstudio_{os.environ.get('CPT_STUDIO_TEST_DB_SUFFIX') or 'default'}_installer"
        connection.settings_dict['TEST'] = test
        _DATABASE['old_name'] = connection.creation.create_test_db(verbosity=0, autoclobber=True, serialize=False)
        _DATABASE['connection'] = connection
    return _DATABASE['connection']


def tearDownModule():
    try:
        if 'connection' in _DATABASE:
            connection = _DATABASE.pop('connection')
            connection.creation.destroy_test_db(_DATABASE.pop('old_name'), verbosity=0)
    finally:
        release_host()


def run_in_image(body, params):
    """``body`` as `manage shell -c` runs it in the image (app_script's prelude first), here, on the test database."""
    payload = base64.b64encode(json.dumps(params).encode()).decode()
    lines = []
    namespace = {'print': lambda *args, **kwargs: lines.append(' '.join(str(a) for a in args))}
    exec(compile(install.APP_SCRIPT_PRELUDE.format(payload=payload, answer=install.APP_SCRIPT_ANSWER) + body,
                 '<app-script>', 'exec'), namespace)
    answers = [line for line in lines if line.startswith(install.APP_SCRIPT_ANSWER)]
    assert len(answers) == 1, lines
    return json.loads(answers[0][len(install.APP_SCRIPT_ANSWER):])


class DatabaseGuardTests(unittest.TestCase):
    def test_the_live_database_is_never_used_and_an_unset_one_is_a_skip(self):
        base = {'CPT_STUDIO_SECRET_KEY': 'synthetic-key', 'CPT_STUDIO_DB_PASSWORD': 'synthetic-password',
                'CPT_STUDIO_DB_HOST': '127.0.0.1', 'CPT_STUDIO_PROVIDER_MODE': 'disabled'}
        for port in ('55451', ' 55451', '055451', 'live', ''):
            with self.subTest(port=port), mock.patch.dict(os.environ, {**base, 'CPT_STUDIO_DB_PORT': port}, clear=True):
                self.assertTrue(database_problem())
        with mock.patch.dict(os.environ, base, clear=True):
            self.assertIn('CPT_STUDIO_DB_PORT not set', database_problem())
        with mock.patch.dict(os.environ, {**base, 'CPT_STUDIO_DB_PORT': '55461', 'CPT_STUDIO_PROVIDER_MODE': 'live'},
                             clear=True):
            self.assertIn('disabled only', database_problem())
        with mock.patch.dict(os.environ, {**base, 'CPT_STUDIO_DB_PORT': '55461'}, clear=True):
            self.assertIn(database_problem(), ('', 'Django is not installed here'))


class DatabaseTest(unittest.TestCase):
    """Each test runs in a transaction that is rolled back when it ends."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        problem = database_problem()
        if problem:
            raise unittest.SkipTest(problem)
        database()

    def setUp(self):
        super().setUp()
        from django.db import transaction
        atomic = transaction.atomic()
        atomic.__enter__()

        def rollback():
            transaction.set_rollback(True)
            atomic.__exit__(None, None, None)
        self.addCleanup(rollback)

    def encounter(self, tag):
        """A workspace, member, encounter and its current revision (pasted, not yet extracted). Synthetic."""
        from django.utils import timezone
        from studio import models
        category, _ = models.Category.objects.get_or_create(slug='synthetic-gi', defaults={
            'name': 'Synthetic GI', 'profiles_version': 'synthetic@1'})
        workspace = models.Workspace.objects.create(name=f'Synthetic {tag}', category=category)
        user = models.User.objects.create(username=f'synthetic-{tag}')
        encounter = models.Encounter.objects.create(workspace=workspace, title=f'Synthetic {tag}', created_by=user)
        revision = models.SourceRevision.objects.create(
            encounter=encounter, number=1, kind=models.SourceRevision.PASTE, pasted_text='Synthetic colonoscopy note.',
            synthetic_attested_by=user, synthetic_attested_at=timezone.now(), created_by=user)
        encounter.current_revision = revision
        encounter.save(update_fields=['current_revision', 'updated_at'])
        return encounter


class LicenseNoteOnTheDatabaseTests(DatabaseTest):
    """LICENSE_NOTE_FIX on real rows: exactly the old note becomes exactly the new one, nothing else changes, and a
    second run changes nothing."""

    def source(self, key, note, **fields):
        from studio import models
        values = dict(key=key, kind='cms-pfs', publisher='Centers for Medicare & Medicaid Services (CMS)',
                      title=f'Synthetic source {key}', release='SYN1',
                      url='https://www.cms.gov/files/zip/synthetic.zip',
                      sha256=hashlib.sha256(key.encode()).hexdigest(),
                      retrieved_at=dt.datetime(2026, 10, 23, 20, 59, tzinfo=dt.timezone.utc),
                      effective_start=dt.date(2026, 10, 1), effective_end=dt.date(2026, 12, 31), license_note=note,
                      scope_note='Synthetic scope note', row_count=3)
        values.update(fields)
        return models.ReferenceSource.objects.create(**values)

    def rows(self):
        from studio import models
        return list(models.ReferenceSource.objects.order_by('key').values())

    def fix(self, importer_note=NEW_NOTE):
        with mock.patch('studio.reference.importers.LICENSE_NOTE', importer_note):
            return run_in_image(install.LICENSE_NOTE_FIX, {'old': install.LICENSE_NOTE_OLD,
                                                           'new': install.LICENSE_NOTE_NEW})

    def test_exactly_the_old_note_is_replaced_and_a_second_run_changes_nothing(self):
        from studio import models
        self.source('cms-pfs-rvu26d', OLD_NOTE)
        self.source('cms-mue-practitioner-2026q4', OLD_NOTE, kind='cms-mue-practitioner')
        self.source('cms-pfs-already', NEW_NOTE, release='SYN2')
        self.source('cms-pfs-spaced', OLD_NOTE + ' ', release='SYN3')  # differs by one space: another note
        self.source('cms-pfs-other', 'Recorded licence wording.', release='SYN4')
        passage = models.PassageSource.objects.create(
            key='cms-synthetic-passages', kind='cms-ncci-policy-manual', publisher='CMS', title='Synthetic passages',
            release='SYN', url='https://www.cms.gov/files/synthetic.pdf', sha256='0' * 64,
            retrieved_at=dt.datetime(2026, 11, 1, tzinfo=dt.timezone.utc), effective_start=dt.date(2026, 1, 1),
            effective_end=dt.date(2026, 12, 31), license_note=OLD_NOTE, scope_note='Synthetic')
        before = self.rows()
        answer = self.fix()
        self.assertEqual(answer, {
            'rows': 5, 'before': {'old': 2, 'new': 1, 'other': 2}, 'after': {'old': 0, 'new': 3, 'other': 2},
            'updated': 2, 'updated_keys': ['cms-mue-practitioner-2026q4', 'cms-pfs-rvu26d'],
            'other_keys': ['cms-pfs-other', 'cms-pfs-spaced'], 'assessments_with_old_note': 0})
        self.assertEqual(install.license_note_problem(answer), '')
        after = self.rows()
        corrected = {'cms-mue-practitioner-2026q4', 'cms-pfs-rvu26d'}
        self.assertEqual(after, [dict(row, license_note=NEW_NOTE) if row['key'] in corrected else row
                                 for row in before])  # every other column of every row, and every other row, as it was
        self.assertEqual(models.PassageSource.objects.get(pk=passage.pk).license_note, OLD_NOTE)  # never touched
        again = self.fix()
        self.assertEqual(again, {
            'rows': 5, 'before': {'old': 0, 'new': 3, 'other': 2}, 'after': {'old': 0, 'new': 3, 'other': 2},
            'updated': 0, 'updated_keys': [], 'other_keys': ['cms-pfs-other', 'cms-pfs-spaced'],
            'assessments_with_old_note': 0})
        self.assertEqual(self.rows(), after)

    def test_with_no_source_it_answers_zero_and_changes_nothing(self):
        self.assertEqual(self.fix(), {'rows': 0, 'before': {'old': 0, 'new': 0, 'other': 0},
                                      'after': {'old': 0, 'new': 0, 'other': 0}, 'updated': 0, 'updated_keys': [],
                                      'other_keys': [], 'assessments_with_old_note': 0})

    def test_an_importer_still_writing_the_old_note_is_refused_before_anything_changes(self):
        self.source('cms-pfs-rvu26d', OLD_NOTE)
        before = self.rows()
        for importer_note in (OLD_NOTE, NEW_NOTE + ' ', None):
            with self.subTest(importer_note=importer_note):
                answer = self.fix(importer_note)
                self.assertEqual(list(answer), ['refused'])
                self.assertIn('so its next import would undo the correction', answer['refused'])
                self.assertEqual(self.rows(), before)

    def test_recorded_assessments_keep_the_note_they_were_made_with_and_are_counted(self):
        from studio import models
        source = self.source('cms-pfs-rvu26d', OLD_NOTE)
        encounter = self.encounter('assessed')
        revision = encounter.current_revision
        context = models.EncounterContext.objects.create(encounter=encounter, revision=revision, facts={},
                                                         version='synthetic@1', sha256='1' * 64)
        routing = models.RoutingRun.objects.create(revision=revision, version='synthetic@1', result={}, sha256='2' * 64)
        entries = [{'key': source.key, 'license_note': OLD_NOTE, 'scope_note': 'Synthetic scope note'},
                   {'key': 'ama-cpt', 'license_note': 'No CPT edition is licensed.', 'scope_note': 'NOT CONNECTED'}]
        assessment = models.Assessment.objects.create(
            encounter=encounter, revision=revision, context=context, routing=routing, profiles_version='synthetic@1',
            engine_version='synthetic@1', reference_sources=entries, sha256='3' * 64)
        answer = self.fix()
        self.assertEqual((answer['updated'], answer['assessments_with_old_note']), (1, 1))
        self.assertEqual(models.Assessment.objects.get(pk=assessment.pk).reference_sources, entries)  # never rewritten

    def test_a_correction_that_would_change_anything_else_is_rolled_back(self):
        # A trigger (synthetic, rolled back with the test) changes another column whenever a note changes: the script's
        # own before-and-after reading must refuse that and leave every row as it was.
        from django.db import connection
        self.source('cms-pfs-rvu26d', OLD_NOTE)
        before = self.rows()
        with connection.cursor() as cursor:
            cursor.execute("CREATE FUNCTION synthetic_touch() RETURNS trigger AS $$ BEGIN "
                           "NEW.scope_note := NEW.scope_note || ' (touched)'; RETURN NEW; END $$ LANGUAGE plpgsql")
            cursor.execute('CREATE TRIGGER synthetic_touch BEFORE UPDATE ON studio_referencesource '
                           'FOR EACH ROW EXECUTE FUNCTION synthetic_touch()')
        with self.assertRaisesRegex(RuntimeError, 'would have changed more than the old notes; nothing was changed'):
            self.fix()
        self.assertEqual(self.rows(), before)


class PeerStagesOnTheDatabaseTests(DatabaseTest):
    """CLOSE_STAGES on real rows: a peer-review stage the next worker cannot run is closed as failed with the
    installer's message; one it can run, and the participants' first readings when it runs them, are kept."""

    NOTE = 'Closed by the installer: its web and worker were removed (rollback-app) (revision aaaaaaaaaaaa), so this ' \
           'stage will not run. Change the context, add an addendum or upload the document again to process it.'

    def job(self, encounter, kind, state):
        from django.utils import timezone
        from studio import models
        return models.Job.objects.create(
            encounter=encounter, revision=encounter.current_revision, kind=kind, state=state,
            idempotency_key=f'{kind}:{encounter.pk}:{state}', deadline_at=timezone.now() + dt.timedelta(minutes=10),
            started_at=timezone.now() if state == models.Job.RUNNING else None)

    def close(self, kinds):
        from django.utils import timezone
        since = timezone.now()  # every job below was created before: only the kinds decide what is closed
        return run_in_image(install.CLOSE_STAGES, {'since': since.isoformat(), 'note': self.NOTE, 'kinds': kinds})

    def stages(self, encounters):
        from studio import models
        return {(job.encounter_id, job.kind): (job.state, job.error)
                for job in models.Job.objects.filter(encounter__in=encounters)}

    def scenario(self):
        from studio import models
        queued = self.encounter('queued')
        for kind in ('astra', 'fable', 'astra_peer'):
            self.job(queued, kind, models.Job.QUEUED)
        running = self.encounter('running')
        self.job(running, 'fable_peer', models.Job.RUNNING)
        stopped = self.encounter('stopped')  # a peer review a member stopped: its encounter's latest stage, resumable
        self.job(stopped, 'astra_peer', models.Job.CANCELLED)
        return queued, running, stopped

    def test_a_next_worker_without_peer_reviews_has_them_closed_and_keeps_the_first_readings(self):
        from studio import models
        queued, running, stopped = self.scenario()
        kinds = sorted([*install.COMMON_STAGE_KINDS, 'astra', 'fable', 'review2'])
        answer = self.close(kinds)
        self.assertEqual((answer['closed'], answer['kinds'], answer['encounters']),
                         (3, ['astra_peer', 'fable_peer'], 3))
        failed = (models.Job.FAILED, self.NOTE)
        self.assertEqual(self.stages([queued, running, stopped]), {
            (queued.pk, 'astra'): (models.Job.QUEUED, ''), (queued.pk, 'fable'): (models.Job.QUEUED, ''),
            (queued.pk, 'astra_peer'): failed, (running.pk, 'fable_peer'): failed, (stopped.pk, 'astra_peer'): failed})

    def test_with_no_next_worker_to_ask_every_harness_stage_is_closed(self):
        from studio import models
        queued, running, stopped = self.scenario()
        answer = self.close(list(install.COMMON_STAGE_KINDS))
        self.assertEqual(answer['kinds'], ['astra', 'astra_peer', 'fable', 'fable_peer'])
        self.assertEqual(set(self.stages([queued, running, stopped]).values()), {(models.Job.FAILED, self.NOTE)})

    def test_controls_a_next_worker_that_runs_them_keeps_them_all(self):
        from studio import models
        queued, running, stopped = self.scenario()
        before = self.stages([queued, running, stopped])
        kinds = sorted([*install.COMMON_STAGE_KINDS, 'astra', 'astra_peer', 'fable', 'fable_peer', 'review2'])
        answer = self.close(kinds)
        self.assertEqual((answer['closed'], answer['kinds']), (0, []))
        self.assertEqual(self.stages([queued, running, stopped]), before)
        self.assertNotIn(models.Job.FAILED, {state for state, _ in before.values()})


class SentRunsOnTheDatabaseTests(DatabaseTest):
    """CLOSE_STAGES on real rows: every coding run the undone pair left reserved or sending whose round has no open job
    - an orphan its stage left, as studio.jobs.mark_stale's own sweep finds one - is settled before the next pair runs:
    sending becomes unknown, and sent when the run called a vendor (studio.jobs.may_have_reached_vendor: its reservation
    names an endpoint; a replay names none), reserved becomes not sent. A run of a coding job a next worker of this
    design keeps is that job's own and is left; and the earlier pipeline's runs are that pipeline's, never touched."""

    NOTE = 'Closed by the installer: undone (revision aaaaaaaaaaaa), so this stage will not run.'
    ENDPOINT = 'https://api.anthropic.com/v1/messages'
    maxDiff = None

    def round_(self, encounter, number=1, state='failed'):
        from studio import models
        return models.CodingRound.objects.create(
            encounter=encounter, revision=encounter.current_revision, number=number, trigger='upload',
            context={'service_date': None, 'insurance': 'unknown', 'answers': []}, state=state)

    def coding_run(self, encounter, round_, *, state='sending', endpoint=ENDPOINT, purpose='coding_reader'):
        from studio import models
        return models.ProviderRun.objects.create(
            encounter=encounter, revision=encounter.current_revision, provider='anthropic',
            adapter_version='cptstudio-fable-coder@1', request_sha256='e' * 64, request_body={}, contexts=[],
            state=state, purpose=purpose, endpoint=endpoint, scope={'round': str(round_.pk)})

    def close(self, kinds):
        from django.utils import timezone
        return run_in_image(install.CLOSE_STAGES, {'since': timezone.now().isoformat(), 'note': self.NOTE,
                                                   'kinds': kinds})

    def settled(self, runs):
        from studio import models
        return {tag: tuple(models.ProviderRun.objects.filter(pk=run.pk).values_list('state', 'sent', 'error').get())
                for tag, run in runs.items()}

    def test_an_orphaned_coding_run_is_settled_and_sent_only_when_it_called_a_vendor(self):
        from django.utils import timezone
        from studio import models
        encounter = self.encounter('orphans')
        round_ = self.round_(encounter)  # its stage ended (failed) without recording its runs
        runs = {'live': self.coding_run(encounter, round_),
                'replayed': self.coding_run(encounter, round_, endpoint='', purpose='coding_checker'),
                'reserved': self.coding_run(encounter, round_, state='reserved')}
        earlier = models.ProviderRun.objects.create(  # the earlier pipeline's own run in flight: its own to settle
            encounter=encounter, revision=encounter.current_revision, provider='corti', adapter_version='synthetic@1',
            request_sha256='a' * 64, request_body={}, contexts=[], state='sending', purpose='primary',
            started_at=timezone.now())
        answer = self.close(list(install.COMMON_STAGE_KINDS))
        self.assertEqual((answer['runs_unknown'], answer['runs_not_sent'], answer['closed']), (2, 1, 0))
        unknown = 'The worker stopped while the request was in flight.'
        self.assertEqual(self.settled(runs), {
            'live': ('unknown', True, unknown), 'replayed': ('unknown', False, unknown),
            'reserved': ('not_sent', False, 'The worker stopped before sending.')})
        self.assertEqual(models.ProviderRun.objects.get(pk=earlier.pk).state, 'sending')
        # the unknown outcome is what the next pair would act on: named, so the undo holds until it is reconciled
        self.assertEqual(answer['hazards'], {str(encounter.pk): ['unknown']})

    def test_the_runs_of_a_coding_job_a_next_worker_of_this_design_keeps_are_left_to_it(self):
        from django.utils import timezone
        from studio import models
        encounter = self.encounter('kept')
        round_ = self.round_(encounter, state='running')
        job = models.Job.objects.create(
            encounter=encounter, revision=encounter.current_revision, kind='code', state='running',
            idempotency_key=f'code:{round_.pk}', deadline_at=timezone.now() + dt.timedelta(minutes=120),
            started_at=timezone.now() - dt.timedelta(hours=3))
        models.Job.objects.filter(pk=job.pk).update(created_at=timezone.now() - dt.timedelta(hours=3))
        run = self.coding_run(encounter, round_)
        answer = self.close(sorted(['code']))  # this pair began after that job: the next worker settles it itself
        self.assertEqual((answer['closed'], answer['runs_unknown']), (0, 0))
        self.assertEqual(models.ProviderRun.objects.get(pk=run.pk).state, 'sending')
        self.assertEqual(models.Job.objects.get(pk=job.pk).state, 'running')


# --- release 3, lane C: migration 0023 (R3-8, section 6; D-X-51) ----------------------------------------------------

class ReleaseThreeDiagnosisMigrationTests(unittest.TestCase):
    """0023 adds two nullable JSON columns to studio_codinground and nothing else: read safe by the installer's own gate,
    one existing table (release 2's rule, which counts tables an operation names), and it follows the migration before
    it in the folder - release 2's last now, lane R's 0022 once that is on the branch (the merge re-points it)."""
    NAME = '0023_r3_round_diagnoses'
    FOLDER = APP_ROOT / 'studio' / 'migrations'

    def source(self):
        return (self.FOLDER / f'{self.NAME}.py').read_text(encoding='utf-8')

    def test_two_nullable_columns_on_one_table_read_safe(self):
        from test_install import r2_migration_operations, r2_one_table_problems
        self.assertEqual(install.migration_verdict(self.source()),
                         {'safe': True, 'why': ['codinground.diagnoses: nullable',
                                                'codinground.diagnosis_reference: nullable']})
        self.assertEqual(r2_migration_operations(self.source()),
                         [('AddField', 'codinground', False), ('AddField', 'codinground', False)])
        self.assertEqual(r2_one_table_problems({self.NAME: self.source()}), {})
        code = '\n'.join(line for line in self.source().splitlines() if not line.lstrip().startswith('#'))
        self.assertEqual(code.count('field=models.JSONField(blank=True, null=True)'), 2)
        for word in ('RunSQL', 'RunPython', 'AddIndex', 'AddConstraint', 'default=', 'db_default', 'unique'):
            with self.subTest(word=word):
                self.assertNotIn(word, code)

    def test_it_follows_the_migration_before_it_in_the_folder(self):
        names = sorted(path.stem for path in self.FOLDER.glob('[0-9][0-9][0-9][0-9]_*.py'))
        before = [name for name in names if name < self.NAME]
        # 0021 on this branch; 0022_r3_icd10cm once lane R's migration is merged in, so 0023 never sits beside it as a
        # second leaf of the graph
        self.assertEqual(ast.literal_eval(self.dependencies()), [('studio', before[-1])])
        self.assertIn(before[-1], ('0021_r2_round_sweep', '0022_r3_icd10cm'))

    def dependencies(self):
        tree = ast.parse(self.source())
        migration = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'Migration')
        value = next(item.value for item in migration.body
                     if isinstance(item, ast.Assign) and item.targets[0].id == 'dependencies')
        return ast.unparse(value)


# --- release 4, lane BC: migration 0029 (lane S0's contract, section M; lane RL's entry) -----------------------------

def contract_shaped_0029(*, models=BILLING_MODELS, extra='') -> str:
    """A synthetic 0029 of the contract's shape: one CreateModel a model (an id and a cents column; the ledger's
    unique idem_key and its index inside its options), a constraint and an index added to tables it creates, and
    ``extra`` operations after them."""
    lines = ['from django.db import migrations, models', '', '', 'class Migration(migrations.Migration):',
             "    dependencies = [('studio', '0028_r3_run_lookups')]", '', '    operations = [']
    for name in models:
        lines += [f"        migrations.CreateModel(name='{name}', fields=[",
                  "            ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False)),",
                  "            ('amount_cents', models.BigIntegerField(default=0)),",
                  *(["            ('idem_key', models.CharField(max_length=120, unique=True)),"] if name == 'LedgerEntry'
                    else []),
                  '        ]' + (", options={'indexes': [models.Index(fields=['id'], name='ledger_idx')]}"
                                if name == 'LedgerEntry' else '') + '),']
    if 'MonthlyBill' in models:
        lines.append("        migrations.AddConstraint(model_name='monthlybill', constraint=models.UniqueConstraint("
                     "fields=['id', 'amount_cents'], name='one_bill_a_month')),")
    if 'LedgerEntry' in models:
        lines.append("        migrations.AddIndex(model_name='ledgerentry', index=models.Index("
                     "fields=['amount_cents'], name='ledger_amount_idx')),")
    return '\n'.join(lines + [extra, '    ]', ''])


class ReleaseFourBillingMigrationTests(unittest.TestCase):
    """0029 (lane BC's) creates billing's five tables (lane S0's contract, M), their constraints and indexes, and
    nothing else: read safe by the installer's own gate (no RunPython, no data migration, no existing table named),
    and it follows the migration before it in the folder. Until lane BC's file is on the branch the tests of the file
    are skipped, never passed; the gate's reading of a migration of the contract's shape is held here either way."""
    FOLDER = APP_ROOT / 'studio' / 'migrations'

    def source(self):
        path = self.FOLDER / f'{MIGRATION_0029}.py'
        if not path.is_file():
            self.skipTest("lane BC's 0029 is not on this branch: it joins at integration")
        return path.read_text(encoding='utf-8')

    def operations(self, source):
        tree = ast.parse(source)
        migration = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'Migration')
        # the last assignment of each, as Django reads them (round 4 of lane RL, RL-r4-0-2: the first was read; the gate
        # now refuses a file that assigns either twice)
        listed = next(item.value for item in reversed(migration.body)
                      if isinstance(item, ast.Assign) and item.targets[0].id == 'operations')
        dependencies = next(item.value for item in reversed(migration.body)
                            if isinstance(item, ast.Assign) and item.targets[0].id == 'dependencies')
        return [install._call(element)[0] for element in listed.elts], ast.literal_eval(dependencies)

    def test_0029_creates_billings_tables_only_and_the_gate_reads_it_safe(self):
        source = self.source()
        self.assertEqual(billing_verdict_problems(install.migration_verdict(source)), [])
        kinds, _dependencies = self.operations(source)
        self.assertLessEqual(set(kinds), {'CreateModel', 'AddConstraint', 'AddIndex'})
        self.assertEqual(kinds.count('CreateModel'), len(BILLING_MODELS))

    def test_0029_follows_the_migration_before_it_in_the_folder(self):
        source = self.source()
        names = sorted(path.stem for path in self.FOLDER.glob('[0-9][0-9][0-9][0-9]_*.py'))
        before = [name for name in names if name < MIGRATION_0029]
        self.assertEqual(self.operations(source)[1], [('studio', before[-1])])
        self.assertEqual(before[-1], '0028_r3_run_lookups')
        # release 4's leaf; D572's two follow it, then release 4.5's, each naming the one before
        # (tests/test_specialty_migrations.py, tests/test_pagecheck_migration.py)
        self.assertEqual([name for name in names if name > MIGRATION_0029], [*D572_MIGRATIONS, *R45_MIGRATIONS])

    def test_the_gate_reads_the_contracts_shape_safe_and_nothing_wider(self):
        # a control that needs no file of lane BC's: the contract's shape reads safe with exactly its reasons
        verdict = install.migration_verdict(contract_shaped_0029())
        self.assertEqual(billing_verdict_problems(verdict), [])
        self.assertEqual(verdict['why'], [f'{name}{NEW_TABLE}' for name in BILLING_MODELS]
                         + ['monthlybill: a constraint on a table this migration creates',
                            'ledgerentry: an index (writes are not refused)'])
        # and every way wider is refused: a column on a table an older revision reads, a data migration, a table
        # the contract does not name (the payment company's, which R4-5 dropped), one of its tables missing, and a
        # unique index on an existing table
        for label, source in (
                ('a column on an existing table', contract_shaped_0029(extra=(
                    "        migrations.AddField(model_name='encounter', name='price_cents', "
                    "field=models.IntegerField(default=800)),"))),
                ('a data migration', contract_shaped_0029(extra='        migrations.RunPython(migrations.RunPython.noop),')),
                ('a table the contract does not name', contract_shaped_0029(models=(*BILLING_MODELS, 'PaymentAttempt'))),
                ('a table missing', contract_shaped_0029(models=BILLING_MODELS[:-1])),
                ('a constraint on an existing table', contract_shaped_0029(extra=(
                    "        migrations.AddConstraint(model_name='encounter', constraint=models.UniqueConstraint("
                    "fields=['title'], name='one_title')),")))):
            with self.subTest(label):
                self.assertTrue(billing_verdict_problems(install.migration_verdict(source)))

    def test_the_gate_reads_only_the_plain_shape_makemigrations_writes(self):
        # Round 4 of lane RL (RL-r4-0-2): Django runs whatever the module leaves in Migration.operations once it is
        # imported, and the gate read only the plain `operations = [...]` assignments of the class body, passing over
        # every other statement. It now reads the one shape makemigrations writes - top-level imports, then one class
        # Migration of migrations.Migration whose body is plain assignments of one name each, no name twice, every
        # value but operations' a literal, each operation called by its own name in django.db.migrations, then
        # nothing - and refuses any other, for every migration it gates, naming why. Each shape is the contract's 0029
        # with one change. The first nine read safe while Django ran a column added to or removed from
        # studio_encounter, a data migration or a field altered (the verifier's ten forms, the finding's own two among
        # them); so did the eight after them (round 5: RL-r5-0-0 and RL-r5-1-0, an operation imported under another's
        # name before the class and by its own name again after it - the class body runs with the names bound before
        # it, while the reader resolved each name through its last import wherever it stood - and RL-r5-0-1, an
        # assignment expression in one operation's argument rebinding the name the next is called by, the finding's
        # form and three others; Django ran a column removed, a table deleted or a data migration); the rest are no
        # wider for Django but are not the shape the reader can vouch for.
        base = contract_shaped_0029()
        title = "migrations.RemoveField(model_name='encounter', name='title')"
        imports = 'from django.db import migrations, models\n'
        in_class = 'a statement in class Migration this reader does not read'
        at_module = 'a module-level statement this reader does not read'
        not_plain = 'a class Migration other than a plain migrations.Migration'
        walrus = 'an assignment expression, a binding this reader does not read'

        def rebinding(argument):
            # the contract's 0029 with two operations added: the first holds ``argument``, the second is called by
            # the name AddField, which the file imports by its own name (round 5, RL-r5-0-1)
            return contract_shaped_0029(extra=(
                "        migrations.AddField(model_name='encounter', name='note_a', field=models.IntegerField(\n"
                f"            null=True, {argument})),\n"
                "        AddField(model_name='encounter', name='title', field=models.CharField(max_length=4, null=True)),"
            )).replace(imports, imports + 'from django.db.migrations import AddField\n', 1)
        for label, source, why in (
                ('a column added and a data migration by += in the class (the finding)', base + (
                    "    operations += [migrations.AddField(model_name='encounter', name='price_cents', "
                    "field=models.IntegerField(default=800)), migrations.RunPython(migrations.RunPython.noop)]\n"), in_class),
                ('a data migration alone by += in the class, which changes no state', base + (
                    '    operations += [migrations.RunPython(migrations.RunPython.noop)]\n'), in_class),
                ('operations.append in the class', base + f'    operations.append({title})\n', in_class),
                ('an if block in the class', base + f'    if True:\n        operations = operations + [{title}]\n', in_class),
                ('an annotated reassignment in the class', base + f'    operations: list = operations + [{title}]\n',
                 in_class),
                ('Migration.operations.append after the class (the finding)', base + f'\nMigration.operations.append({title})\n',
                 at_module),
                ('Migration.operations reassigned after the class', base + (
                    f'\nMigration.operations = Migration.operations + [{title}]\n'), at_module),
                ('a globals() append after the class, which never names Migration', base + (
                    f"\nglobals()['Migration'].operations.append({title})\n"), at_module),
                ('AlterField imported as AddField', contract_shaped_0029(extra=(
                    "        AddField(model_name='encounter', name='title', field=models.CharField(max_length=4, null=True)),"))
                 .replace(imports, imports + 'from django.db.migrations import AlterField as AddField\n', 1),
                 'AddField, not called as django.db.migrations.AddField'),
                ('RemoveField imported as AddField, AddField imported again after the class (RL-r5-0-0)',
                 contract_shaped_0029(extra=("        AddField(model_name='encounter', name='title', "
                                             "field=models.CharField(max_length=4, null=True)),"))
                 .replace(imports, imports + 'from django.db.migrations import RemoveField as AddField\n', 1)
                 + '\n\nfrom django.db.migrations import AddField  # noqa: E402,F811\n', at_module),
                ('RemoveField imported as CreateModel, CreateModel imported again after the class (RL-r5-0-0)',
                 contract_shaped_0029(extra="        CreateModel(name='title', model_name='encounter'),")
                 .replace(imports, imports + 'from django.db.migrations import RemoveField as CreateModel\n', 1)
                 + '\n\nfrom django.db.migrations import CreateModel  # noqa: E402,F811\n', at_module),
                ('DeleteModel imported as CreateModel, CreateModel imported again after the class (RL-r5-1-0)',
                 contract_shaped_0029(extra="        CreateModel(name='Encounter'),")
                 .replace(imports, imports + 'from django.db.migrations import DeleteModel as CreateModel\n', 1)
                 + '\n\nfrom django.db.migrations import CreateModel\n', at_module),
                ('RunPython imported as CreateModel, CreateModel imported again after the class (RL-r5-1-0)',
                 contract_shaped_0029(extra=("        CreateModel(code=lambda apps, schema_editor: "
                                             "schema_editor.execute('DELETE FROM studio_encounter')),"))
                 .replace(imports, imports + 'from django.db.migrations import RunPython as CreateModel\n', 1)
                 + '\n\nfrom django.db.migrations import CreateModel\n', at_module),
                ('an assignment expression in an argument rebinding the next operation (RL-r5-0-1)',
                 rebinding("help_text=(AddField := migrations.RemoveField) and ''"), walrus),
                ('the same in an f-string (RL-r5-0-1)', rebinding("help_text=f'{(AddField := migrations.RemoveField)}'"),
                 walrus),
                ('the same in a lambda default (RL-r5-0-1)',
                 rebinding('default=lambda x=(AddField := migrations.RemoveField): 0'), walrus),
                ('the same in a list (RL-r5-0-1)', rebinding('validators=[(AddField := migrations.RemoveField)][:0]'),
                 walrus),
                ('operations assigned twice', base.replace('    operations = [', f'    operations = [{title}]\n    operations = [', 1),
                 'operations assigned again in class Migration'),
                ('dependencies, a value no literal', base.replace(
                    "    dependencies = [('studio', '0028_r3_run_lookups')]",
                    "    dependencies = list([('studio', '0028_r3_run_lookups')])", 1),
                 'dependencies, a value this reader does not read'),
                ('a class Migration of no base', base.replace('class Migration(migrations.Migration):', 'class Migration:', 1),
                 not_plain),
                ('a class Migration with a keyword', base.replace(
                    'class Migration(migrations.Migration):', 'class Migration(migrations.Migration, metaclass=type):', 1),
                 not_plain),
                ('a decorated class Migration', base.replace(imports, 'import dataclasses\n' + imports, 1).replace(
                    'class Migration(migrations.Migration):', '@dataclasses.dataclass\nclass Migration(migrations.Migration):', 1),
                 not_plain),
                ('a second class Migration after the first', base + (
                    "\n\nclass Migration(migrations.Migration):\n    dependencies = [('studio', '0028_r3_run_lookups')]\n"
                    '    operations = []\n'), at_module),
                ('a statement before the class', base.replace('\n\n\nclass Migration', '\nEXTRA = []\n\n\nclass Migration', 1),
                 at_module),
                ('the real CreateModel imported before the class, DeleteModel as CreateModel after it (RL-r5-1-0)',
                 contract_shaped_0029(extra="        CreateModel(name='Thing', fields=[]),")
                 .replace(imports, imports + 'from django.db.migrations import CreateModel\n', 1)
                 + '\n\nfrom django.db.migrations import DeleteModel as CreateModel\n', at_module)):
            with self.subTest(label):
                self.assertNotEqual(source, base)
                verdict = install.migration_verdict(source)
                self.assertIs(verdict['safe'], False, verdict)
                self.assertTrue(any(why in reason for reason in verdict['why']), verdict)
                self.assertTrue(billing_verdict_problems(verdict))
        # what makemigrations writes, and the forms of it the reader still reads: a module docstring, comments, another
        # import, a class docstring, literal settings, an operation imported by its own name
        for label, source in (
                ('as written', base),
                ('a module docstring and comments', '"""A synthetic 0029."""\n# Generated by Django\n' + base),
                ('another import', base.replace(imports, 'from django.conf import settings\n' + imports, 1)),
                ('a class docstring and literal settings', base.replace(
                    'class Migration(migrations.Migration):\n',
                    'class Migration(migrations.Migration):\n    """Billing\'s tables."""\n    initial = False\n    atomic = True\n', 1)),
                ('an operation imported by its own name', contract_shaped_0029(extra=(
                    "        AddIndex(model_name='ledgerentry', index=models.Index(fields=['id'], name='ledger_id_idx')),"))
                 .replace(imports, imports + 'from django.db.migrations import AddIndex\n', 1))):
            with self.subTest(label):
                self.assertEqual(billing_verdict_problems(install.migration_verdict(source)), [])


if __name__ == '__main__':
    unittest.main()
