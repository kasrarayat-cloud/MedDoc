"""Release 4's installer (the lead's R4-1 to R4-6, on the owner's D477-D479; lane S0's contract, sections 0, 9 and 10;
lane RL): billing's mode and price in every container, the app phase's --billing and its receipt, the serving pair's
billing in preflight and verify, the manage phase's billing-grant, and the vhost admitting billing's routes as it is.

- runtime_env writes BILLING_ENV (CPT_STUDIO_BILLING) and the price (CPT_STUDIO_DOCUMENT_PRICE_CENTS, the revision's
  settings value, read with ast as the coder's figures are) into every container it starts, each once: the mode the
  app phase's --billing gives into its web and worker - the incoming web of a blue/green install and the new worker -
  the mode a switch-back's --billing gives the earlier pair it starts (round 1, RL-r1-0-7: off when not given to a
  revision without billing - one with billing is refused unless it is named, INT-r1-5-3 - and a mode other than off
  only for a revision with billing; recorded in its receipt) - with billing on, at that
  revision's own price, read from its tree before anything starts (round 3, RL-r3-0-2) - and 'off' everywhere
  else: every one-shot, the migrate and dispose ones included.
  An app line names --billing always, as it names --coding-mode (round 1, RL-r1-0-4: one without it is refused before
  anything runs); a phase called with args that name none runs billing off (release 3.2's behaviour, G1), never on; an
  unknown mode is refused before anything starts.
- The app phase's receipt records billing as {'mode', 'given', 'env'} - in the receipt of a success and in that of a
  failure once the new pair runs, and a blue/green switch's record carries billing's env beside release 3's four - and
  its summary names the mode.
- preflight and verify report the serving pair's billing as each container was started with it, read from its
  Config.Env by name alone (the env-file's secrets are there too); verify refuses a pair whose two containers differ.
- manage billing-grant gives one bonus (one of the bonus amounts, one of its reasons) into one practice, only when the
  committed declaration approves it ("Approved: --billing-grant <workspace> <amount-cents>") and the serving pair runs
  billing (record or enforce) in one mode, which its one-shot is given; its nonce is fixed by what the approval line
  names - the declaration's path, the practice and the amount - so the act run again writes no second bonus: with the
  same reason (after an amendment of the declaration too) lane BS's command answers it as already granted, exit 0,
  and with another reason it refuses it, exit 1 and nothing granted, which fails the phase (round 3, RL-r3-0-3).
  Every refusal of the installer's own comes before anything runs.
- The vhost (deploy/nginx/cpt-quillmd-https.conf, which release 4 does not change: the plan's R4-10) admits billing's
  routes as they are: each is served by the one proxied location with the 64 KiB body limit, a POST counted in the
  write zone and nothing else, a read in the site-wide zone.
- The image phase's migration gate, which reads 0029 among every migration after 0005, credits SQL with setting a
  column's default only when each of its statements is one ALTER TABLE ... ALTER COLUMN ... SET DEFAULT of a literal
  (round 5, RL-r5-1-1).

No Docker, sudo, nginx or network: test_install's host guard, and every call that would start a container replaced by
a recorder. Synthetic values only.

Run from cpt-studio/:  python3 -B -m unittest discover -s ops -p 'test_install_release4.py' -v
"""
import argparse
import ast
import io
import re
import sys
import unittest
import uuid
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install  # noqa: E402
from test_install import REAL_HAS_BILLING, TemporaryDirectoryTest, guard_host, release_host  # noqa: E402
from test_install_harness import AppWorld, app_args  # noqa: E402  (phase_app with Docker and the database stood in for)
import test_install_bluegreen as bluegreen  # noqa: E402  (phase_app's blue/green switch on its fake host)
import test_install_r1 as r1  # noqa: E402  (the manage phase's host, ManageWorld)

APP_ROOT = Path(__file__).resolve().parents[1]
REVISION = 'a' * 40
IMAGE = 'sha256:' + 'c' * 64
EARLIER = 'b' * 40
EARLIER_IMAGE = 'sha256:' + 'd' * 64
RULING = 'docs/foundation/rulings/2026-10-23-cpt-studio-gi.md'
PRICE = {'CPT_STUDIO_DOCUMENT_PRICE_CENTS': '800'}
WORKSPACE = 'fa000000-0000-4000-8000-000000000002'
BASE = ['--revision', REVISION, '--receipts', '/tmp/cpt-receipts']


def setUpModule():
    guard_host()  # no test here reaches Docker, sudo, nginx or a live port (test_install)


def tearDownModule():
    release_host()


def entries(argv):
    """The -e entries of a docker command line, as (name, value) pairs, in order."""
    return [tuple(argv[i + 1].split('=', 1)) for i, part in enumerate(argv) if part == '-e']


def settings_source() -> str:
    return (APP_ROOT / 'cptstudio' / 'settings.py').read_text(encoding='utf-8')


def parse(*extra):
    with mock.patch('sys.stderr', io.StringIO()):
        return install.parse_args([*BASE, *extra])


def refused(*extra) -> str:
    stderr = io.StringIO()
    with mock.patch('sys.stderr', stderr):
        try:
            install.parse_args([*BASE, *extra])
        except SystemExit as exc:
            assert exc.code == 2, exc.code
            return stderr.getvalue()
    raise AssertionError(f'{extra} was accepted')


class SettingsTests(unittest.TestCase):
    """The mode and the price are named as cptstudio/settings.py reads them (read from its source; nothing imported)."""

    def test_the_modes_the_name_and_the_price_are_the_settings_own(self):
        tree = ast.parse(settings_source())
        modes = next(node.value for node in tree.body if isinstance(node, ast.Assign)
                     and getattr(node.targets[0], 'id', None) == 'BILLING_MODES')
        self.assertEqual(set(install.BILLING_MODES), ast.literal_eval(modes.args[0]))  # frozenset({...})
        self.assertEqual(install.BILLING_MODES[0], 'off')  # the default comes first, as the settings' default is off
        reads = [node.args for node in ast.walk(tree) if isinstance(node, ast.Call)
                 and getattr(node.func, 'id', None) == '_env' and node.args
                 and getattr(node.args[0], 'value', None) in ('BILLING', 'DOCUMENT_PRICE_CENTS')]
        self.assertEqual(sorted((args[0].value, args[1].value) for args in reads),
                         [('BILLING', 'off'), ('DOCUMENT_PRICE_CENTS', '800')])
        self.assertEqual((install.BILLING_ENV, install.BILLING_FIGURES), ('CPT_STUDIO_BILLING', ('DOCUMENT_PRICE_CENTS',)))
        self.assertEqual(install.billing_figures(), PRICE)  # this revision's own settings
        self.assertEqual(install.billing_figures(settings_source()), PRICE)
        # the value as written, never re-formatted
        self.assertEqual(install.billing_figures("_env('DOCUMENT_PRICE_CENTS', '1250')\n"),
                         {'CPT_STUDIO_DOCUMENT_PRICE_CENTS': '1250'})

    def test_a_missing_repeated_or_malformed_price_refuses_and_starts_nothing(self):
        source = settings_source()
        line = "_price = _env('DOCUMENT_PRICE_CENTS', '800')"
        self.assertEqual(source.count(line), 1)
        cases = {
            'missing': source.replace(line, "_price = '800'"),
            'given twice': source + "\nOTHER = _env('DOCUMENT_PRICE_CENTS', '900')\n",
            'a keyword default is not read': source.replace(line, "_price = _env('DOCUMENT_PRICE_CENTS', default='800')"),
            'a computed default is not read': source.replace(line, "_price = _env('DOCUMENT_PRICE_CENTS', str(800))"),
            'no cents': source.replace(line, "_price = _env('DOCUMENT_PRICE_CENTS', '0')"),
            'a negative price': source.replace(line, "_price = _env('DOCUMENT_PRICE_CENTS', '-800')"),
            'dollars, not cents': source.replace(line, "_price = _env('DOCUMENT_PRICE_CENTS', '8.00')"),
            'empty': source.replace(line, "_price = _env('DOCUMENT_PRICE_CENTS', '')"),
            'a space': source.replace(line, "_price = _env('DOCUMENT_PRICE_CENTS', ' 800')"),
            'a digit that is not ASCII': source.replace(line, "_price = _env('DOCUMENT_PRICE_CENTS', '٨٠٠')"),
        }
        for label, text in cases.items():
            with self.subTest(label), self.assertRaises(install.InstallError) as caught:
                install.billing_figures(text)
            self.assertIn('nothing was started', str(caught.exception))
            self.assertIn('cptstudio/settings.py gives DOCUMENT_PRICE_CENTS ', str(caught.exception))

    def test_the_mode_is_off_unless_given_and_nothing_else_is_taken(self):
        self.assertEqual(install.billing_mode(SimpleNamespace()), 'off')  # an args object that names none
        self.assertEqual(install.billing_mode(SimpleNamespace(billing=None)), 'off')
        for mode in ('off', 'record', 'enforce'):
            self.assertEqual(install.billing_mode(SimpleNamespace(billing=mode)), mode)
            self.assertEqual(install.billing_settings_env(mode), {'CPT_STUDIO_BILLING': mode, **PRICE})
        self.assertEqual(install.billing_settings_env(), {'CPT_STUDIO_BILLING': 'off', **PRICE})
        for mode in ('on', 'ENFORCE', 'live', 'enforced', 'disabled'):
            with self.subTest(mode=mode):
                with self.assertRaises(install.InstallError):
                    install.billing_mode(SimpleNamespace(billing=mode))
                with self.assertRaises(install.InstallError):
                    install.billing_settings_env(mode)
                with self.assertRaises(install.InstallError):
                    install.runtime_env('disabled', '', billing=mode)


class EveryContainerTests(unittest.TestCase):
    """Billing's mode and the price, each named once, in every kind of container the installer starts."""

    def assert_billing(self, argv, mode):
        given = entries(argv)
        names = [name for name, _ in given]
        for name, value in {'CPT_STUDIO_BILLING': mode, **PRICE}.items():
            with self.subTest(variable=name):
                self.assertEqual(names.count(name), 1)
                self.assertEqual(dict(given)[name], value)

    def test_every_one_shot_runs_billing_off(self):
        self.assert_billing(install.runtime_env('disabled', ''), 'off')
        self.assert_billing(install.runtime_env('disabled', '', coding_file=True), 'off')
        started = []

        def recorder(argv, **_kwargs):
            started.append(argv)
            return SimpleNamespace(returncode=0, stdout=b'', stderr=b'')

        with mock.patch.object(install, 'run', recorder), mock.patch.object(install, 'journal'):
            install.oneshot(IMAGE, ['manage', 'check'], b'ENV=1\n')
        self.assertEqual(started[0][:2], [install.DOCKER, 'run'])
        self.assert_billing(started[0], 'off')
        calls = []

        def migrate(image_id, command, env_bytes, **kwargs):
            calls.append(kwargs)
            return SimpleNamespace(returncode=0, stdout=b'OK\n', stderr=b'')

        with mock.patch.object(install, 'oneshot', migrate):
            install.migrate_bounded(IMAGE, b'ENV=1\n')
        self.assert_billing(calls[0]['environment'], 'off')

    def test_the_web_and_the_worker_run_the_mode_they_are_given_and_off_without_one(self):
        for billing, expected in ((None, 'off'), ('off', 'off'), ('record', 'record'), ('enforce', 'enforce')):
            for role in ('web', 'worker'):
                with self.subTest(role=role, billing=billing):
                    argv = install.service_args(role, IMAGE, REVISION, 'disabled', '',
                                                **({'billing': billing} if billing else {}))
                    self.assertEqual(argv[-2:], [IMAGE, role])
                    self.assert_billing(argv, expected)
        incoming = install.service_args('web', IMAGE, REVISION, 'disabled', '', name=install.INCOMING_WEB, port=9151,
                                        billing='enforce')
        self.assert_billing(incoming, 'enforce')
        live = install.service_args('worker', IMAGE, REVISION, 'disabled', RULING, coding='live', billing='record')
        self.assert_billing(live, 'record')  # beside a live coder, as given
        with self.assertRaises(install.InstallError):
            install.service_args('web', IMAGE, REVISION, 'disabled', '', billing='on')

    def test_an_earlier_pair_named_no_mode_runs_billing_off(self):
        # service_args' own default, which a switch-back not given --billing starts the earlier pair with (release 3's
        # pair reads no billing setting); SwitchBackBillingTests drives the REAL switch-back
        web = install.service_args('web', EARLIER_IMAGE, EARLIER, 'disabled', '', name=install.INCOMING_WEB, port=9151)
        worker = install.service_args('worker', EARLIER_IMAGE, EARLIER, 'disabled', '')
        self.assert_billing(web, 'off')
        self.assert_billing(worker, 'off')


class SwitchBackBillingTests(TemporaryDirectoryTest):
    """Round 1, RL-r1-0-7: the REAL phase_switch_back on test_install_bluegreen's fake host starts the earlier pair - its
    web at B2, its worker at B8 - in the billing mode --billing gives (the previous pair's, as its own app gave it; off
    when not given), as it starts it in the coder's mode it is given, and records billing as an app receipt does
    ({'mode', 'given', 'env'}) in the receipt of a success and of a failure from B2 on. An unknown mode, and a mode
    other than off for a previous revision with no billing (its tree has no studio/billing.py, so its pair reads none),
    are refused before anything starts. Round 3, RL-r3-0-2: with billing on, the earlier pair runs at its own revision's
    price (revision_billing_figures, read from its tree before anything starts; the fake host's git shows nothing, so
    the read is stood in for), never this revision's, and its receipt's env says so."""

    def world(self):
        """This revision serving on 9151 after a successful app that replaced the earlier pair (release 3's
        SwitchBackReceiptTests')."""
        for path in [*self.tmp.glob('*.json'), *self.tmp.glob('*.log')]:
            path.unlink()
        world = bluegreen.BlueGreenWorld(self.tmp, live=9151, serving=(bluegreen.REVISION, bluegreen.IMAGE))
        install.write_receipt(self.tmp, 'app', {'phase': 'app', 'ok': True, 'revision': bluegreen.REVISION, 'details': {
            'replaced': {'web': {'id': 'web-old', 'image': bluegreen.OLD_IMAGE, 'revision': bluegreen.OLD},
                         'worker': {'id': 'worker-old', 'image': bluegreen.OLD_IMAGE, 'revision': bluegreen.OLD}}}})
        return world

    def switch_back(self, world, **extra):
        return bluegreen.run_holding_the_key(world, install.phase_switch_back,
                                             bluegreen.switch_back_args(self.tmp, **extra))

    def started_with(self, world, role):
        """The earlier pair's ``role`` as its docker run was given billing: B2's incoming web, B8's worker."""
        argv = world.runs.get(bluegreen.NEXT if role == 'web' else bluegreen.WORKER) or []
        self.assertEqual(argv[-2:], [bluegreen.OLD_IMAGE, role])  # the earlier image, started as that role
        given = dict(entries(argv))
        return {name: given.get(name) for name in ('CPT_STUDIO_BILLING', 'CPT_STUDIO_DOCUMENT_PRICE_CENTS')}

    def test_a_revision_with_billing_is_never_started_off_by_an_omitted_mode(self):
        """INT-r1-5-3 (the half RL-r1-0-7 left for a release 4.1): a switch-back to a revision WITH billing that names
        no --billing - a line copied from release 3's - is refused before anything starts or stops (this revision's
        app receipt is not read for it: its billing names this revision's pair's mode, never the earlier pair's); one
        to a revision without billing (release 3's pair) leaves it out and runs off as before, its summary unchanged."""
        world = self.world()
        with mock.patch.object(install, 'has_billing', return_value=True) as asked, \
                mock.patch.object(install, 'revision_billing_figures', side_effect=AssertionError('priced')):
            details, error = self.switch_back(world)
        self.assertIsNone(details, 'the switch-back passed')
        self.assertIsInstance(error, install.InstallError)
        self.assertIn(f'--phase switch-back to {bluegreen.OLD[:12]} needs an explicit --billing', str(error))
        self.assertIn('nothing was started or stopped', str(error))
        asked.assert_called_once_with(bluegreen.OLD)
        self.assertEqual(world.acts('run', 'stop', 'rename', 'rm', 'start'), [])  # nothing started or stopped
        self.assertNotIn('billing', error.details or {})
        world = self.world()
        with mock.patch.object(install, 'has_billing', return_value=False) as asked:
            details, error = self.switch_back(world)
        self.assertIsNone(error, error and str(error))
        asked.assert_called_once_with(bluegreen.OLD)
        for role in ('web', 'worker'):
            self.assertEqual(self.started_with(world, role), {'CPT_STUDIO_BILLING': 'off', **PRICE}, role)
        self.assertEqual(details.get('billing'), {'mode': 'off', 'given': False,
                                                  'env': {'CPT_STUDIO_BILLING': 'off', **PRICE}})
        self.assertNotIn('billing', details['summary'])

    def test_the_earlier_pair_runs_the_mode_given_and_the_receipt_says_so(self):
        for billing, mode in (('off', 'off'), ('record', 'record'), ('enforce', 'enforce')):
            with self.subTest(billing=billing):
                world = self.world()
                with mock.patch.object(install, 'has_billing', return_value=True) as asked, \
                        mock.patch.object(install, 'revision_billing_figures', return_value=PRICE) as priced:
                    details, error = self.switch_back(world, billing=billing)
                self.assertIsNone(error, error and str(error))
                # the previous revision's tree is asked only for a mode other than off (release 3's has no billing),
                # and so is its price (round 3, RL-r3-0-2: release 3's tree has none)
                self.assertEqual(asked.call_args_list, [] if mode == 'off' else [mock.call(bluegreen.OLD)])
                self.assertEqual(priced.call_args_list, [] if mode == 'off' else [mock.call(bluegreen.OLD)])
                for role in ('web', 'worker'):
                    self.assertEqual(self.started_with(world, role), {'CPT_STUDIO_BILLING': mode, **PRICE}, role)
                self.assertEqual(details.get('billing'), {'mode': mode, 'given': billing is not None,
                                                          'env': {'CPT_STUDIO_BILLING': mode, **PRICE}})
                if mode == 'off':  # named as the coder is: only when it is not off, so release 3's line reads as before
                    self.assertNotIn('billing', details['summary'])
                else:
                    self.assertIn(f', billing {mode}) on ', details['summary'])

    def test_a_failure_from_b2_on_records_the_mode_too(self):
        world = self.world()
        world.unhealthy.add(bluegreen.WORKER)  # B8: the earlier worker never becomes ready
        with mock.patch.object(install, 'has_billing', return_value=True), \
                mock.patch.object(install, 'revision_billing_figures', return_value=PRICE):
            details, error = self.switch_back(world, billing='enforce')
        self.assertIsNone(details, 'the switch-back passed')
        self.assertEqual((error.details or {}).get('failed_at'), 'B8')
        self.assertEqual((error.details or {}).get('billing'), {'mode': 'enforce', 'given': True,
                                                                'env': {'CPT_STUDIO_BILLING': 'enforce', **PRICE}})
        for role in ('web', 'worker'):
            self.assertEqual(self.started_with(world, role)['CPT_STUDIO_BILLING'], 'enforce', role)

    def test_an_unknown_mode_or_one_the_previous_pair_cannot_run_is_refused_before_anything_starts(self):
        world = self.world()
        details, error = self.switch_back(world, billing='on')
        self.assertIsInstance(error, install.InstallError)
        self.assertIn("not 'on'", str(error))
        self.assertEqual(world.acts('run'), [])  # nothing was started
        self.assertNotIn('billing', error.details or {})
        world = self.world()
        with mock.patch.object(install, 'has_billing', return_value=False) as asked:
            details, error = self.switch_back(world, billing='enforce')
        self.assertIsInstance(error, install.InstallError)
        self.assertIn(f'--billing enforce names a mode the previous revision {bluegreen.OLD[:12]} does not run',
                      str(error))
        self.assertIn('nothing was started or stopped', str(error))
        asked.assert_called_once_with(bluegreen.OLD)
        self.assertEqual(world.acts('run'), [])
        # off is never refused for it: a release-3 pair is started as before, its tree never asked
        world = self.world()
        with mock.patch.object(install, 'has_billing', return_value=False) as asked:
            details, error = self.switch_back(world, billing='off')
        self.assertIsNone(error, error and str(error))
        asked.assert_not_called()

    def test_the_earlier_pair_runs_at_its_own_revisions_price(self):
        """Round 3, RL-r3-0-2: this revision (800) switching back to a release-4 revision whose own settings give
        another price (1000) starts B2's web and B8's worker at THAT price, and its receipt's env records it - before
        the repair both were given this revision's 800, which the earlier revision's settings read before their own
        default. The price is read once, of the previous revision, before anything starts."""
        earlier = {'CPT_STUDIO_DOCUMENT_PRICE_CENTS': '1000'}
        self.assertNotEqual(earlier, install.billing_figures())  # this revision's own is another
        for billing in ('record', 'enforce'):
            with self.subTest(billing=billing):
                world = self.world()
                with mock.patch.object(install, 'has_billing', return_value=True), \
                        mock.patch.object(install, 'revision_billing_figures', return_value=earlier,
                                          create=True) as priced:
                    details, error = self.switch_back(world, billing=billing)
                self.assertIsNone(error, error and str(error))
                priced.assert_called_once_with(bluegreen.OLD)
                for role in ('web', 'worker'):
                    self.assertEqual(self.started_with(world, role), {'CPT_STUDIO_BILLING': billing, **earlier}, role)
                self.assertEqual(details['billing']['env'], {'CPT_STUDIO_BILLING': billing, **earlier})
        # a failure from B2 on records the price the pair was started with too
        world = self.world()
        world.unhealthy.add(bluegreen.WORKER)
        with mock.patch.object(install, 'has_billing', return_value=True), \
                mock.patch.object(install, 'revision_billing_figures', return_value=earlier, create=True):
            details, error = self.switch_back(world, billing='enforce')
        self.assertEqual((error.details or {}).get('billing', {}).get('env'),
                         {'CPT_STUDIO_BILLING': 'enforce', **earlier})
        # billing off: never asked (release 3's tree has no price), and given this revision's, which nothing reads
        world = self.world()
        with mock.patch.object(install, 'revision_billing_figures', side_effect=AssertionError('asked'),
                               create=True) as priced:
            details, error = self.switch_back(world, billing='off')
        self.assertIsNone(error, error and str(error))
        priced.assert_not_called()
        for role in ('web', 'worker'):
            self.assertEqual(self.started_with(world, role), {'CPT_STUDIO_BILLING': 'off', **PRICE}, role)

    def test_an_earlier_price_that_cannot_be_read_is_refused_before_anything_starts(self):
        world = self.world()
        refusal = install.InstallError(f'Cannot read the price of {bluegreen.OLD[:12]}: this checkout cannot read its '
                                       'cptstudio/settings.py. Nothing was started or stopped.')
        with mock.patch.object(install, 'has_billing', return_value=True), \
                mock.patch.object(install, 'revision_billing_figures', side_effect=refusal, create=True):
            details, error = self.switch_back(world, billing='enforce')
        self.assertIsNone(details)
        self.assertIs(error, refusal)
        self.assertEqual(world.acts('run'), [])  # nothing was started
        self.assertNotIn('billing', error.details or {})
        # the reader itself (its git read stood in for): the revision's own text read with ast, or refused
        later = settings_source().replace("_price = _env('DOCUMENT_PRICE_CENTS', '800')",
                                          "_price = _env('DOCUMENT_PRICE_CENTS', '1000')")
        self.assertIn("'1000'", later)
        answers = {'shown': SimpleNamespace(returncode=0, stdout=later.encode('utf-8'), stderr=b'')}
        with mock.patch.object(install, 'run', side_effect=lambda argv, **kwargs: answers['shown']) as ran:
            self.assertEqual(install.revision_billing_figures(EARLIER), {'CPT_STUDIO_DOCUMENT_PRICE_CENTS': '1000'})
            self.assertEqual(ran.call_args.args[0], ['git', '-C', str(install.ROOT), 'show',
                                                     f'{EARLIER}:cpt-studio/cptstudio/settings.py'])
            shown = lambda code, out: SimpleNamespace(returncode=code, stdout=out, stderr=b'')  # noqa: E731
            for label, answer, said in (
                    ('a tree it cannot read', shown(128, b''), 'this checkout cannot read its'),
                    ('release 3: no price', shown(0, b"_env('CODER', 'x')\n"),
                     'its cptstudio/settings.py gives DOCUMENT_PRICE_CENTS 0 defaults, not one'),
                    ('a price it would refuse', shown(0, b"_env('DOCUMENT_PRICE_CENTS', '0')\n"),
                     "gives DOCUMENT_PRICE_CENTS the default '0', which it would refuse"),
                    ('a file that does not parse', shown(0, b"_env('DOCUMENT_PRICE_CENTS', \n"),
                     'does not parse (SyntaxError)'),
                    ('bytes that are not UTF-8', shown(0, b'\xff\xfe'), 'does not parse (UnicodeDecodeError)')):
                answers['shown'] = answer
                with self.subTest(label), self.assertRaises(install.InstallError) as caught:
                    install.revision_billing_figures(EARLIER)
                self.assertIn(said, str(caught.exception))
                self.assertIn(EARLIER[:12], str(caught.exception))
                self.assertTrue(str(caught.exception).endswith('Nothing was started or stopped.'),
                                str(caught.exception))
        with self.assertRaises(install.InstallError):
            install.revision_billing_figures('HEAD')  # not a 40-character revision: nothing is read

    def test_has_billing_reads_the_revisions_tree(self):
        # this checkout's own head has studio/billing.py (lane S0's stub on); the running release's revision - release
        # 3.2's merge 706f9221a, live as cpt-studio:706f9221a313, the earlier pair a switch-back from release 4 starts -
        # has none (re-based from main's old base 31e44a32, release 3's tree, at main's merge 78a1073ee) - read as
        # has_converter reads the converter (a revision it cannot read is refused, never guessed).
        # INT-r1-5-3: the real function (the host guard answers has_billing from BILLING_REVISIONS)
        has_billing = REAL_HAS_BILLING
        head = install.git('rev-parse', 'HEAD')
        self.assertTrue(has_billing(head))
        # round 3, RL-r3-0-2: and its price is read from its own tree, as committed (the real git)
        self.assertEqual(install.revision_billing_figures(head), PRICE)
        with self.assertRaises(install.InstallError):
            install.revision_billing_figures('f' * 40)  # a revision this checkout cannot read
        base = '706f9221a31307a2a6e29f41cce1863a51a2a84f'  # release 3.2, the running release
        if install.run(['git', '-C', str(install.ROOT), 'cat-file', '-e', f'{base}^{{commit}}'], check=False,
                       quiet=True).returncode:
            self.skipTest('release 3.2\'s revision 706f9221a is not in this checkout')
        self.assertFalse(has_billing(base))
        with self.assertRaises(install.InstallError) as caught:  # release 3.2's tree gives no price
            install.revision_billing_figures(base)
        self.assertIn('gives DOCUMENT_PRICE_CENTS 0 defaults', str(caught.exception))
        with self.assertRaises(install.InstallError):
            has_billing('f' * 40)  # a revision this checkout cannot read
        with self.assertRaises(install.InstallError):
            has_billing('HEAD')  # not a 40-character revision


class ArgumentTests(unittest.TestCase):
    def test_the_app_phase_alone_takes_billing_and_only_a_mode(self):
        dictation = ('--speech-mode', 'disabled', '--note-mode', 'disabled')  # release 4.2 (D682): always named too
        self.assertEqual(parse('--phase', 'app', '--coding-mode', 'disabled', '--billing', 'enforce', *dictation).billing,
                         'enforce')
        self.assertEqual(parse('--phase', 'app', '--coding-mode', 'live', '--authorization-ref', RULING, '--billing',
                               'record', *dictation).billing, 'record')
        given = parse('--phase', 'app', '--coding-mode', 'disabled', '--billing', 'off', *dictation)
        self.assertEqual((given.billing, install.billing_mode(given)), ('off', 'off'))
        # round 1, RL-r1-0-4 (the plan's R4-16: an explicit mode, as --coding-mode is): an app not given --billing is
        # refused before anything runs - release 3's command line copied, the same-revision re-runs INSTALL.md names
        # (a key rotation, a restore, coming back to a revision) - never installed with billing off unnoticed
        for line in (('--coding-mode', 'live', '--authorization-ref', RULING), ('--coding-mode', 'disabled')):
            with self.subTest(line=line):
                self.assertIn('--phase app needs an explicit --billing (off, record or enforce)',
                              refused('--phase', 'app', *line))
        self.assertIn("invalid choice: 'on'", refused('--phase', 'app', '--coding-mode', 'disabled', '--billing', 'on'))
        for phase in ('preflight', 'secrets', 'image', 'db', 'verify', 'rollback-app', 'license-note', 'operators',
                      'manage', 'provision'):
            with self.subTest(phase=phase):
                self.assertIn(f'--billing is not used by --phase {phase}',
                              refused('--phase', phase, '--billing', 'enforce'))
        # round 1, RL-r1-0-7: a switch-back takes the previous pair's billing mode, as it takes its --coding-mode (off
        # when not given: release 3's pair reads none)
        self.assertEqual(parse('--phase', 'switch-back', '--provider-mode', 'disabled', '--billing', 'enforce').billing,
                         'enforce')
        self.assertIsNone(parse('--phase', 'switch-back', '--provider-mode', 'disabled').billing)
        self.assertIn("invalid choice: 'on'", refused('--phase', 'switch-back', '--provider-mode', 'disabled',
                                                      '--billing', 'on'))

    GRANT = ('--phase', 'manage', '--command', 'billing-grant', '--workspace-id', WORKSPACE, '--amount-cents', '4000',
             '--bonus-reason', 'welcome', '--reason-file', '/srv/reason.txt', '--by', 'Ada Lovelace')

    def test_a_grant_needs_its_practice_one_bonus_amount_a_reason_and_a_person(self):
        args = parse(*self.GRANT)
        self.assertEqual((args.command, args.workspace_id, args.amount_cents, args.bonus_reason),
                         ('billing-grant', WORKSPACE, 4000, 'welcome'))
        for amount in ('800', '1600', '4000', '8000'):
            self.assertEqual(parse(*[amount if part == '4000' else part for part in self.GRANT]).amount_cents,
                             int(amount))
        for missing in ('--workspace-id', '--amount-cents', '--bonus-reason', '--reason-file', '--by'):
            at = self.GRANT.index(missing)
            with self.subTest(missing=missing):
                self.assertIn(f'--command billing-grant needs {missing}',
                              refused(*self.GRANT[:at], *self.GRANT[at + 2:]))
        for amount in ('0', '799', '801', '9999', '-800', '8001', '80000'):
            with self.subTest(amount=amount):
                self.assertIn('--amount-cents must be one of the bonus amounts, 800, 1600, 4000, 8000',
                              refused(*[amount if part == '4000' else part for part in self.GRANT]))
        self.assertIn("invalid int value: '40.00'", refused(*['40.00' if part == '4000' else part for part in self.GRANT]))
        self.assertIn("invalid choice: 'because'", refused(*['because' if part == 'welcome' else part
                                                             for part in self.GRANT]))
        self.assertIn('--workspace-id must be a lowercase UUID', refused(*[
            'not-a-uuid' if part == WORKSPACE else part for part in self.GRANT]))
        self.assertIn('names a role', refused(*['operator' if part == 'Ada Lovelace' else part for part in self.GRANT]))
        # each of the grant's own arguments is refused by every other act and every other phase
        self.assertIn('--amount-cents is not used by --command export-workspace', refused(
            '--phase', 'manage', '--command', 'export-workspace', '--workspace-id', WORKSPACE, '--reason-file', '/r',
            '--by', 'Ada Lovelace', '--amount-cents', '800'))
        self.assertIn('--bonus-reason is not used by --command revoke-operator', refused(
            '--phase', 'manage', '--command', 'revoke-operator', '--username', 'ops-agent', '--reason-file', '/r',
            '--by', 'Ada Lovelace', '--bonus-reason', 'welcome'))
        self.assertIn('--amount-cents is not used by --phase app', refused(
            '--phase', 'app', '--coding-mode', 'disabled', '--amount-cents', '800'))
        self.assertEqual(install.GRANT_AMOUNTS, (800, 1600, 4000, 8000))  # lane S0's contract, P2: BONUS_AMOUNTS
        self.assertEqual(install.GRANT_REASONS, ('review_failed', 'service_down', 'welcome', 'goodwill'))  # BONUS_REASONS


class BillingAppWorld(AppWorld):
    """test_install_harness's AppWorld whose stand-in of replace_services also takes billing's mode by name."""

    billing = None  # the billing mode replace_services was named with (None: not named)

    def replace(self, ctx, image_id, env_bytes, mode, reference, participants=None, **named):
        self.billing = named.pop('billing', None)
        return super().replace(ctx, image_id, env_bytes, mode, reference, participants, **named)


class AppPhaseTests(TemporaryDirectoryTest):
    """The REAL phase_app in the AppWorld: the pair is named billing's mode only when it is not off, and the receipt
    records billing as {'mode', 'given', 'env'} - the env as runtime_env writes it - and its summary names the mode."""

    def app(self, world, args):
        patches = world.patches()
        for patcher in patches:
            patcher.start()
        try:
            return install.phase_app(install.Context(args, self.tmp))
        finally:
            for patcher in reversed(patches):
                patcher.stop()

    def test_the_pair_is_started_in_the_mode_given_and_the_receipt_says_so(self):
        for mode in ('enforce', 'record'):
            with self.subTest(mode=mode):
                world = BillingAppWorld(self.tmp)
                args = app_args(self.tmp, coding='disabled')
                args.billing = mode
                details = self.app(world, args)
                self.assertEqual(world.billing, mode)
                self.assertEqual(details.get('billing'), {'mode': mode, 'given': True,
                                                          'env': {'CPT_STUDIO_BILLING': mode, **PRICE}})
                self.assertIn(f'(coding disabled, effort high); billing {mode};', details['summary'])

    def test_without_billing_the_pair_runs_it_off_and_is_never_named_it(self):
        for given in (False, True):
            with self.subTest(given_off=given):
                world = BillingAppWorld(self.tmp)
                args = app_args(self.tmp, coding='live')
                if given:
                    args.billing = 'off'
                details = self.app(world, args)
                self.assertIsNone(world.billing)  # off is the containers' own default (runtime_env), never named
                self.assertEqual(details.get('billing'), {'mode': 'off', 'given': given,
                                                          'env': {'CPT_STUDIO_BILLING': 'off', **PRICE}})
                self.assertIn('(coding live, effort high); billing off;', details['summary'])

    def test_an_unknown_mode_is_refused_before_anything_is_replaced(self):
        world = BillingAppWorld(self.tmp)
        args = app_args(self.tmp, coding='disabled')
        args.billing = 'on'
        with self.assertRaises(install.InstallError):
            self.app(world, args)
        self.assertEqual(world.timeline, [])  # nothing read, migrated or replaced: refused first

    def test_a_failure_once_the_new_pair_runs_records_billing_too(self):
        world = BillingAppWorld(self.tmp)
        answer = world.app_script

        def recompute_fails(image_id, env_bytes, body, params, **kwargs):
            if body == install.RECOMPUTE_STATES:
                raise install.InstallError('synthetic: the recompute did not finish')
            return answer(image_id, env_bytes, body, params, **kwargs)

        args = app_args(self.tmp, coding='disabled')
        args.billing = 'enforce'
        with mock.patch.object(world, 'app_script', recompute_fails), self.assertRaises(install.InstallError) as caught:
            self.app(world, args)
        details = caught.exception.details or {}
        self.assertIn('states_recomputed', details)  # the receipt of a pair that runs, not an earlier refusal
        self.assertEqual(details.get('billing'), {'mode': 'enforce', 'given': True,
                                                  'env': {'CPT_STUDIO_BILLING': 'enforce', **PRICE}})


class ReplacementTests(TemporaryDirectoryTest):
    """Billing's mode reaches the containers through the REAL replacement: a blue/green switch's incoming web (S1) and
    new worker (S4), on test_install_bluegreen's fake host; and a fresh host's swap, which is named it and starts both."""

    def test_a_blue_green_switch_starts_the_incoming_web_and_the_new_worker_in_the_mode_given(self):
        for billing, expected in (('enforce', 'enforce'), ('record', 'record'), (None, 'off')):
            with self.subTest(billing=billing):
                world = bluegreen.BlueGreenWorld(self.tmp)
                extra = {'billing': billing} if billing else {}
                details, error = bluegreen.run_app(world, bluegreen.app_args(self.tmp, **extra))
                self.assertIsNone(error, error and str(error))
                for name in (bluegreen.NEXT, bluegreen.WORKER):
                    given = dict(entries(world.runs[name]))
                    self.assertEqual((given['CPT_STUDIO_BILLING'], given['CPT_STUDIO_DOCUMENT_PRICE_CENTS']),
                                     (expected, '800'), name)
                self.assertEqual(details['billing']['mode'], expected)
                self.assertEqual(details['billing']['env'], {'CPT_STUDIO_BILLING': expected, **PRICE})

    def test_a_failed_switch_records_the_settings_its_incoming_pair_was_started_with(self):
        world = bluegreen.BlueGreenWorld(self.tmp)
        world.fail[('smoke',)] = install.InstallError('synthetic: the incoming web did not serve its sign-in page')
        details, error = bluegreen.run_app(world, bluegreen.app_args(self.tmp, billing='enforce'))
        self.assertIsNone(details)
        self.assertIsNotNone(error)
        self.assertEqual((error.details or {}).get('billing'), {'CPT_STUDIO_BILLING': 'enforce', **PRICE})

    def test_a_fresh_host_is_swapped_with_the_mode_named(self):
        world = bluegreen.BlueGreenWorld(self.tmp)
        world.checking = False
        patches = world.patches() + [mock.patch.object(install, 'vhost_state', return_value={
            'file_exists': False, 'file_sha256': None, 'link_exists': False, 'link_target': None})]
        for patcher in patches:
            patcher.start()
        try:
            with mock.patch.object(install, 'swap_services', return_value={'started': {}, 'replaced': {}}) as swap, \
                    mock.patch.object(install, 'switch_services') as switch:
                install.phase_app(install.Context(bluegreen.app_args(self.tmp, billing='enforce'), self.tmp))
        finally:
            for patcher in reversed(patches):
                patcher.stop()
        switch.assert_not_called()
        self.assertEqual(swap.call_args.kwargs, {'port': 9150, 'billing': 'enforce'})

    def test_the_swap_starts_both_containers_in_the_mode_it_is_named(self):
        started = []

        def docker(*args, **kwargs):
            started.append(list(args))
            return SimpleNamespace(returncode=0, stdout=b'', stderr=b'')

        ctx = install.Context(SimpleNamespace(phase='app', revision=REVISION, receipts=str(self.tmp)), self.tmp)
        with mock.patch.multiple(install, inspect=mock.Mock(return_value=None), park=mock.Mock(return_value=None),
                                 docker=docker, wait_service=mock.Mock(return_value={'running': True})):
            install.swap_services(ctx, IMAGE, b'ENV=1\n', 'disabled', '', None, port=9150, billing='enforce')
        runs = [argv for argv in started if argv[:2] == ['run', '-d']]
        self.assertEqual([argv[-1] for argv in runs], ['web', 'worker'])
        for argv in runs:
            self.assertEqual(dict(entries(argv))['CPT_STUDIO_BILLING'], 'enforce')


class ServingBillingTests(unittest.TestCase):
    """preflight and verify read the serving pair's billing from each container's Config.Env by name alone."""

    @staticmethod
    def container(role, env, revision=REVISION):
        return {'Id': f'{role}-id', 'Image': IMAGE, 'State': {'Running': True},
                'Config': {'Env': env, 'Labels': {install.LABEL: '1', install.ROLE_LABEL: role,
                                                  install.REVISION_LABEL: revision}}}

    def test_a_container_is_read_by_the_two_names_alone_never_a_secret(self):
        env = ['CPT_STUDIO_SECRET_KEY=synthetic-secret-0123456789', 'CPT_STUDIO_DB_PASSWORD=synthetic-password',
               'CPT_STUDIO_BILLING=enforce', 'CPT_STUDIO_DOCUMENT_PRICE_CENTS=800', 'CPT_STUDIO_BILLING_X=1']
        read = install.container_billing(self.container('web', env))
        self.assertEqual(read, {'CPT_STUDIO_BILLING': 'enforce', 'CPT_STUDIO_DOCUMENT_PRICE_CENTS': '800'})
        self.assertNotIn('synthetic-secret', repr(read))
        self.assertEqual(install.container_billing(self.container('web', ['CPT_STUDIO_ICD10=on'])),
                         {'CPT_STUDIO_BILLING': None, 'CPT_STUDIO_DOCUMENT_PRICE_CENTS': None})  # release 3's pair
        self.assertIsNone(install.container_billing(None))

    def serving(self, web, worker):
        containers = {install.SERVICES['web']: web, install.SERVICES['worker']: worker}
        with mock.patch.object(install, 'inspect', side_effect=lambda kind, name: containers.get(name)):
            return install.serving_billing()

    def test_the_pairs_mode_is_the_one_both_containers_were_started_with(self):
        on = ['CPT_STUDIO_BILLING=enforce', 'CPT_STUDIO_DOCUMENT_PRICE_CENTS=800']
        both = self.serving(self.container('web', on), self.container('worker', on))
        self.assertEqual(both['mode'], 'enforce')
        self.assertEqual(both['web'], both['worker'])
        for web, worker, why in (
                (self.container('web', on), self.container('worker', ['CPT_STUDIO_BILLING=off']), 'they differ'),
                (self.container('web', on), None, 'no worker'),
                (None, None, 'no pair'),
                (self.container('web', []), self.container('worker', []), 'release 3 names none'),
                (self.container('web', ['CPT_STUDIO_BILLING=on']), self.container('worker', ['CPT_STUDIO_BILLING=on']),
                 'a mode no setting reads'),
                (self.container('worker', on), self.container('worker', on), 'a web that is not a web')):
            with self.subTest(why=why):
                self.assertIsNone(self.serving(web, worker)['mode'])

    def test_verify_refuses_a_pair_whose_two_containers_differ(self):
        on = {'CPT_STUDIO_BILLING': 'enforce', 'CPT_STUDIO_DOCUMENT_PRICE_CENTS': '800'}
        self.assertEqual(install.pair_billing_problem(on, dict(on)), '')
        self.assertEqual(install.pair_billing_problem(None, on), '')  # a missing container is verify's own refusal
        none = {'CPT_STUDIO_BILLING': None, 'CPT_STUDIO_DOCUMENT_PRICE_CENTS': None}
        self.assertEqual(install.pair_billing_problem(none, dict(none)), '')  # release 3's pair
        for worker in ({**on, 'CPT_STUDIO_BILLING': 'off'}, {**on, 'CPT_STUDIO_DOCUMENT_PRICE_CENTS': '900'},
                       {**on, 'CPT_STUDIO_BILLING': None}):
            with self.subTest(worker=worker):
                self.assertIn('different billing settings', install.pair_billing_problem(on, worker))
        odd = {**on, 'CPT_STUDIO_BILLING': 'on'}
        self.assertIn("the billing mode 'on'", install.pair_billing_problem(odd, dict(odd)))
        # verify calls it on the pair it read, and preflight reports serving_billing
        source = (APP_ROOT / 'ops' / 'install.py').read_text(encoding='utf-8')
        verify = source[source.index('def phase_verify('):source.index('def keep_layout(')]
        self.assertIn("problems += [problem for problem in [pair_billing_problem(billing['web'], billing['worker'])]",
                      verify)
        preflight = source[source.index('def phase_preflight('):source.index('def phase_secrets(')]
        self.assertIn("details['billing'] = serving_billing()", preflight)


class GrantWorld(r1.ManageWorld):
    """test_install_r1's ManageWorld whose serving pair carries billing's settings in its containers' Config.Env."""

    def __init__(self, tmp, *, billing=('enforce', 'enforce'), **kwargs):
        super().__init__(tmp, **kwargs)
        self.billing = dict(zip(('web', 'worker'), billing))

    def inspect(self, kind, name):
        found = super().inspect(kind, name)
        for role in ('web', 'worker'):
            if found is not None and kind == 'container' and name == install.SERVICES[role]:
                mode = self.billing.get(role)
                found['Config']['Env'] = ['CPT_STUDIO_SECRET_KEY=synthetic-secret',
                                          *([f'CPT_STUDIO_BILLING={mode}'] if mode else []),
                                          'CPT_STUDIO_DOCUMENT_PRICE_CENTS=800']
        return found


def command_parser(source: str) -> argparse.ArgumentParser:
    """The parser a Django command's add_arguments builds, rebuilt from its source with ast - each parser.add_argument
    call's literal arguments, type=int and type=str read as those types - so the installer's command line is parsed by
    the command's own arguments with nothing imported (round 1, RL-r1-0-1). Anything else it cannot read literally
    raises ValueError: a parser it cannot rebuild is never taken for one that takes everything."""
    tree = ast.parse(source)
    command = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'Command')
    method = next(node for node in command.body if isinstance(node, ast.FunctionDef) and node.name == 'add_arguments')
    parser = argparse.ArgumentParser(prog='manage.py', add_help=False)
    calls = [node for node in ast.walk(method) if isinstance(node, ast.Call)
             and isinstance(node.func, ast.Attribute) and node.func.attr == 'add_argument']
    if not calls:
        raise ValueError('add_arguments adds no argument')
    for call in calls:
        names = [ast.literal_eval(arg) for arg in call.args]
        options = {}
        for keyword in call.keywords:
            if keyword.arg == 'type' and isinstance(keyword.value, ast.Name) and keyword.value.id in ('int', 'str'):
                options['type'] = {'int': int, 'str': str}[keyword.value.id]
            else:
                options[keyword.arg] = ast.literal_eval(keyword.value)  # ValueError on anything not literal
        if not names or not all(isinstance(name, str) and name.startswith('--') for name in names):
            raise ValueError(f'an argument that is not a --option: {names}')
        parser.add_argument(*names, **options)
    return parser


def reference_rule():
    """studio/operator.py's clean_reference, read from the tree with ast and run as written (REFERENCE_CHARS,
    REFERENCE_RE and the function itself; nothing else of the module, so nothing of Django is imported): the rule lane
    BS's billing_grant holds its --grant-ref to."""
    tree = ast.parse((APP_ROOT / 'studio' / 'operator.py').read_text(encoding='utf-8'))
    wanted = [node for node in tree.body if (isinstance(node, ast.Assign) and len(node.targets) == 1
                                             and getattr(node.targets[0], 'id', None) in ('REFERENCE_CHARS', 'REFERENCE_RE'))
              or (isinstance(node, ast.FunctionDef) and node.name == 'clean_reference')]
    if len(wanted) != 3:
        raise ValueError(f'studio/operator.py: {len(wanted)} of the reference rule\'s three parts found')
    namespace = {'re': re, 'REFERENCE_RULE': 'the reference rule'}
    exec(compile(ast.Module(body=wanted, type_ignores=[]), 'studio/operator.py', 'exec'), namespace)  # noqa: S102
    return namespace['clean_reference']


# Lane BS's billing_grant command line as it built it (studio/management/commands/billing_grant.py at 280cf1f50, its
# add_arguments word for word): the command line lane RL's NEEDS.md item 1 asks the lead to freeze in the contract
# (CONTRACT P3). The control below reads it exactly as the join test reads the real file once lane BS's joins.
CONTRACT_GRANT_COMMAND = '''
class Command(BaseCommand):
    def add_arguments(self, parser):
        parser.add_argument('--workspace', action='append', required=True, help='A practice to fund; repeat it.')
        parser.add_argument('--amount-cents', type=int, required=True, help='One of the bonus amounts, in cents.')
        parser.add_argument('--bonus-reason', required=True, help='The bonus reason the practice reads.')
        parser.add_argument('--grant-ref', required=True, help="The act's reference: it keys the grant's bonuses.")
        parser.add_argument('--by', required=True, help='The person who runs the act (never a role).')
        parser.add_argument('--reason-file', required=True)
        parser.add_argument('--note', default='', help='The words the practice reads with its bonus (optional).')
'''


class BillingGrantTests(TemporaryDirectoryTest):
    """manage billing-grant: approved by the committed declaration, into a balance billing reads, in the serving pair's
    mode, with a nonce the approval line fixes (the declaration's path, the practice, the amount) - every refusal before
    anything runs."""

    GRANT = ('--command', 'billing-grant', '--workspace-id', WORKSPACE, '--amount-cents', '4000', '--bonus-reason',
             'welcome', '--reason-file', 'REASON', '--by', 'Ada Lovelace')
    APPROVED = (f'--billing-grant {WORKSPACE} 4000',)

    def test_an_approved_grant_runs_once_in_the_serving_mode_with_its_nonce(self):
        world = GrantWorld(self.tmp, declared=self.APPROVED)
        details = world.run(*self.GRANT)
        nonce = str(uuid.uuid5(install.GRANT_NONCE_NAMESPACE, '\n'.join(
            ('billing-grant', r1.DECLARATION, WORKSPACE, '4000'))))
        # round 1, RL-r1-0-1: lane BS's command line - its --grant-ref, never a --nonce or an --authorization-ref
        self.assertEqual(world.acts(), [['manage', 'billing_grant', '--workspace', WORKSPACE, '--amount-cents', '4000',
                                         '--bonus-reason', 'welcome', '--grant-ref', f'R4 grant {nonce}',
                                         '--reason-file', '/run/cpt-manage/reason', '--by', 'Ada Lovelace']])
        _command, kwargs = world.oneshots[-1]
        given = dict(entries(kwargs['environment']))
        self.assertEqual((given['CPT_STUDIO_BILLING'], given['CPT_STUDIO_DOCUMENT_PRICE_CENTS']), ('enforce', '800'))
        self.assertEqual(given['CPT_STUDIO_CODING_MODE'], 'disabled')  # the grant sends nothing
        self.assertEqual(details['grant'], {'workspace': WORKSPACE, 'amount_cents': 4000, 'bonus_reason': 'welcome',
                                            'nonce': nonce, 'grant_ref': f'R4 grant {nonce}',
                                            'billing_mode': 'enforce'})
        self.assertNotIn('synthetic-secret', repr(details))
        self.assertIn('billing-grant', details['summary'])
        # the same act again under the same declaration: the same nonce, so the command writes no second bonus - lane
        # BS's command answers the reference's bonus as already granted, exit 0 (round 3, RL-r3-0-3: its real answer -
        # round 4, RL-r4-0-6: naming the reference as it folds it, upper case with no space; nothing parses this output)
        again = GrantWorld(self.tmp, declared=self.APPROVED, output=(
            f'Billing grant R4GRANT{nonce.upper()}: a bonus of $40.00 recorded for 0 practice(s); 1 already granted by '
            f'this reference: {WORKSPACE}.\n').encode())
        again.run(*self.GRANT)
        self.assertEqual(again.acts(), world.acts())
        # round 1, RL-r1-0-0: nor with another reason, after an amendment moved the declaration's commit - the line
        # approves one bonus, so the act runs with the one nonce (the reason is the command's, the nonce the line's).
        # Round 3, RL-r3-0-3: that re-run is no repeat, though - lane BC's writer refuses a key reused for another act
        # and lane BS's command checks the row it is answered with, so the command refuses it (ANOTHER, exit 1,
        # nothing granted) and the phase fails; the first run's reason stays the one the practice reads
        other = GrantWorld(self.tmp, declared=self.APPROVED, exit_code=1, output=(
            b'CommandError: This grant reference already granted a practice another amount, reason or note; nothing '
            b'was granted.\n'))
        with mock.patch.object(r1, 'COMMIT', 'e' * 40), self.assertRaises(install.InstallError) as refused:
            other.run(*['goodwill' if part == 'welcome' else part for part in self.GRANT])
        self.assertIn('manage billing_grant failed (exit 1)', str(refused.exception))
        self.assertEqual(other.acts()[0][other.acts()[0].index('--grant-ref') + 1], f'R4 grant {nonce}')

    def test_the_nonce_is_what_the_approval_line_names_and_nothing_else(self):
        def nonce(declaration=r1.DECLARATION, commit=r1.COMMIT, workspace=WORKSPACE, amount=4000, reason='welcome'):
            ctx = SimpleNamespace(door={'declaration': declaration, 'declaration_commit': commit})
            return install.billing_grant_nonce(ctx, SimpleNamespace(workspace_id=workspace, amount_cents=amount,
                                                                     bonus_reason=reason))
        first = nonce()
        self.assertEqual(nonce(), first)
        self.assertTrue(re.fullmatch(r'[0-9a-f]{8}-[0-9a-f]{4}-5[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}', first))
        self.assertEqual(first, str(uuid.uuid5(install.GRANT_NONCE_NAMESPACE, '\n'.join(
            ('billing-grant', r1.DECLARATION, WORKSPACE, '4000')))))
        # what the approval line names moves it: the declaration (its path), the practice, the amount
        others = {nonce(declaration='docs/foundation/mutations/y.md'),
                  nonce(workspace='fa000000-0000-4000-8000-000000000003'), nonce(amount=8000)}
        self.assertEqual(len(others), 3)
        self.assertNotIn(first, others)
        # what it does not name never does (round 1, RL-r1-0-0): an amendment's commit, or another bonus reason
        self.assertEqual({nonce(commit='e' * 40), *(nonce(reason=key) for key in install.GRANT_REASONS)}, {first})
        with self.assertRaises(install.InstallError):  # no declaration known: no grant, never a made-up nonce
            install.billing_grant_nonce(SimpleNamespace(door=None), SimpleNamespace(
                workspace_id=WORKSPACE, amount_cents=4000, bonus_reason='welcome'))

    def test_one_approval_line_is_one_nonce_under_the_real_declaration_reader(self):
        """Round 1, RL-r1-0-0: the REAL declaration_names on a declaration file (GrantWorld's reads `words in
        declared`): its one line approves the grant with every bonus reason, before and after an amendment moves the
        declaration's commit - and every one of those runs is one nonce, so the ledger keeps one bonus for the line
        (it held 8 distinct nonces, $320 against an approved $40, before the repair)."""
        name = 'docs/foundation/mutations/x.md'
        path = self.tmp / 'repo' / name
        path.parent.mkdir(parents=True)
        line = f'Approved: --billing-grant {WORKSPACE} 4000\n'
        serving = {'web': {'CPT_STUDIO_BILLING': 'enforce'}, 'worker': {'CPT_STUDIO_BILLING': 'enforce'},
                   'mode': 'enforce'}
        nonces, runs = set(), 0
        with mock.patch.object(install, 'ROOT', self.tmp / 'repo'):
            for text, commit in ((f'# Release 4\n\n{line}', 'd' * 40),
                                 (f'# Release 4\n\n{line}\nAmended: one more practice joins.\n', 'e' * 40)):
                path.write_text(text, encoding='utf-8')
                for reason in install.GRANT_REASONS:
                    args = SimpleNamespace(command='billing-grant', workspace_id=WORKSPACE, amount_cents=4000,
                                           bonus_reason=reason)
                    ctx = SimpleNamespace(args=args, door={'declaration': name, 'declaration_commit': commit})
                    self.assertEqual(install.billing_grant_problem(ctx, serving), '')  # approved, every time
                    nonces.add(install.billing_grant_nonce(ctx, args))
                    runs += 1
            # the control: it is the file that is read - the same line approves no other amount, nor another practice
            for amount, workspace in ((8000, WORKSPACE), (4000, 'fa000000-0000-4000-8000-000000000003')):
                ctx.args = SimpleNamespace(command='billing-grant', workspace_id=workspace, amount_cents=amount,
                                           bonus_reason='welcome')
                self.assertIn('does not approve this grant', install.billing_grant_problem(ctx, serving))
        self.assertEqual((runs, len(nonces)), (8, 1))

    def test_a_grant_the_declaration_does_not_approve_is_refused_before_anything_runs(self):
        for declared in ((), (f'--billing-grant {WORKSPACE} 8000',), ('--billing-grant fa000000-0000-4000-8000-000000000003 4000',),
                         (f'--billing-grant {WORKSPACE}',)):
            with self.subTest(declared=declared):
                world = GrantWorld(self.tmp, declared=declared)
                with self.assertRaises(install.InstallError) as caught:
                    world.run(*self.GRANT)
                self.assertIn(f'"Approved: --billing-grant {WORKSPACE} 4000"', str(caught.exception))
                self.assertIn('Nothing was run', str(caught.exception))
                self.assertEqual(world.acts(), [])

    def test_a_grant_is_refused_unless_the_serving_pair_runs_billing_in_one_mode(self):
        for billing in (('off', 'off'), ('enforce', 'off'), ('record', 'enforce'), (None, None), ('enforce', None)):
            with self.subTest(billing=billing):
                world = GrantWorld(self.tmp, declared=self.APPROVED, billing=billing)
                with self.assertRaises(install.InstallError) as caught:
                    world.run(*self.GRANT)
                self.assertIn('does not run billing in one mode', str(caught.exception))
                self.assertEqual(world.acts(), [])
        for serving in ({'web': None, 'worker': None}, {'web': REVISION, 'worker': None}):
            with self.subTest(serving=serving):
                world = GrantWorld(self.tmp, declared=self.APPROVED, serving=serving)
                with self.assertRaises(install.InstallError):
                    world.run(*self.GRANT)
                self.assertEqual(world.acts(), [])
        # recording is enough: the bonus is written, and nothing is refused for money
        world = GrantWorld(self.tmp, declared=self.APPROVED, billing=('record', 'record'))
        world.run(*self.GRANT)
        self.assertEqual(dict(entries(world.oneshots[-1][1]['environment']))['CPT_STUDIO_BILLING'], 'record')

    def test_a_failed_grant_fails_the_phase_and_keeps_its_record(self):
        world = GrantWorld(self.tmp, declared=self.APPROVED, exit_code=3, output=b'refused: closed\n')
        with self.assertRaises(install.InstallError) as caught:
            world.run(*self.GRANT)
        self.assertIn('manage billing_grant failed (exit 3)', str(caught.exception))
        self.assertEqual((caught.exception.details or {}).get('grant', {}).get('amount_cents'), 4000)


class GrantCommandLineTests(TemporaryDirectoryTest):
    """Round 1, RL-r1-0-1: the command line manage billing-grant runs is one lane BS's billing_grant takes - parsed by
    the command's own add_arguments (command_parser) - and its --grant-ref is one the command's reference rule keeps
    (studio/operator.py's clean_reference, reference_rule). The join test reads the real command once lane BS's file
    is on the branch, and is skipped (never passed) until then; the control reads the contract's command line, lane BS's
    as built, now."""
    COMMAND = APP_ROOT / 'studio' / 'management' / 'commands' / 'billing_grant.py'

    def installer_argv(self, **swap):
        world = GrantWorld(self.tmp, declared=BillingGrantTests.APPROVED)
        world.run(*[swap.get(part, part) for part in BillingGrantTests.GRANT])
        [argv] = world.acts()
        self.assertEqual(argv[:2], ['manage', 'billing_grant'])
        return argv

    def assert_taken(self, source):
        parser = command_parser(source)
        clean_reference = reference_rule()
        refs = set()
        for reason in install.GRANT_REASONS:
            argv = self.installer_argv(welcome=reason)
            parsed = parser.parse_args(argv[2:])  # SystemExit (2) when the command would refuse its line
            self.assertEqual((parsed.workspace, parsed.amount_cents, parsed.bonus_reason, parsed.by, parsed.reason_file),
                             ([WORKSPACE], 4000, reason, 'Ada Lovelace', '/run/cpt-manage/reason'))
            self.assertEqual(clean_reference(parsed.grant_ref), parsed.grant_ref)  # kept as given, never refused
            refs.add(parsed.grant_ref)
        self.assertEqual(len(refs), 1)  # one approval line, one reference, so one bonus however it is run

    def test_the_installers_command_line_is_one_the_real_command_takes(self):
        if not self.COMMAND.is_file():
            self.skipTest("lane BS's studio/management/commands/billing_grant.py is not on this branch: it joins at "
                          'integration')
        self.assert_taken(self.COMMAND.read_text(encoding='utf-8'))

    def test_the_contracts_command_takes_it_and_never_round_zeros_line(self):
        self.assert_taken(CONTRACT_GRANT_COMMAND)
        parser, clean_reference = command_parser(CONTRACT_GRANT_COMMAND), reference_rule()
        # the line round 0 built - a --nonce and an --authorization-ref, no --grant-ref - is refused by the command
        nonce = install.billing_grant_nonce(SimpleNamespace(door={'declaration': r1.DECLARATION,
                                                                  'declaration_commit': r1.COMMIT}),
                                            SimpleNamespace(workspace_id=WORKSPACE, amount_cents=4000))
        before = ['--workspace', WORKSPACE, '--amount-cents', '4000', '--bonus-reason', 'welcome', '--nonce', nonce,
                  '--reason-file', '/run/cpt-manage/reason', '--by', 'Ada Lovelace', '--authorization-ref',
                  f'{r1.DECLARATION}@{r1.COMMIT}']
        with mock.patch('sys.stderr', io.StringIO()) as said, self.assertRaises(SystemExit) as caught:
            parser.parse_args(before)
        self.assertEqual(caught.exception.code, 2)
        self.assertIn('the following arguments are required: --grant-ref', said.getvalue())
        # nor could the declaration and its commit be the reference: '@' and over 60 characters
        with self.assertRaises(ValueError):
            clean_reference(f'{r1.DECLARATION}@{r1.COMMIT}')
        # the reader fails closed: a parser it cannot rebuild literally is refused, never read as taking everything
        with self.assertRaises(ValueError):
            command_parser(CONTRACT_GRANT_COMMAND.replace("type=int", 'type=self.amount'))
        with self.assertRaises(StopIteration):
            command_parser('class Command:\n    pass\n')


class VhostAdmitsBillingTests(unittest.TestCase):
    """The vhost release 4 does not change (the plan's R4-10; lane S0's contract, section 10) admits billing's routes as
    they are: none has a location of its own, so each takes the proxied location's 64 KiB body limit (each billing POST
    is a small JSON or form body, as the answers' are), a POST counts in the write zone and no other zone, a read in the
    site-wide zone alone."""
    VHOST = APP_ROOT / 'deploy' / 'nginx' / 'cpt-quillmd-https.conf'
    ROUTES = (('GET', '/api/billing'), ('GET', '/api/billing/activity.csv'), ('POST', '/api/billing/funds-request'),
              ('POST', '/api/billing/method'), ('GET', '/ops/billing'), ('GET', '/ops/billing/export.csv'),
              ('GET', f'/ops/billing/{WORKSPACE}'), ('GET', '/ops/spending/export.csv'),
              *(('POST', f'/ops/billing/{WORKSPACE}/{act}') for act in ('bonus', 'refund', 'method', 'payment',
                                                                         'credit-limit')))

    def maps(self, text):
        """{variable: [(key, value), ...]} of every 'map "<source>" $<variable> { ... }' block."""
        found = {}
        for match in re.finditer(r'map\s+"?[^"{]*"?\s+\$(\w+)\s*\{(.*?)\n\}', text, re.S):
            rows = []
            for line in match.group(2).splitlines():
                line = line.split('#', 1)[0].strip()
                pair = re.fullmatch(r'("[^"]*"|\S+)\s+("[^"]*"|\S+);', line)
                if pair:
                    rows.append((pair.group(1).strip('"'), pair.group(2).strip('"')))
            found[match.group(1)] = rows
        return found

    @staticmethod
    def keyed(rows, request):
        """The value a map gives ``request`` ('0:<method> <uri>'): an exact key first, then the first expression."""
        for key, value in rows:
            if key == request:
                return value
        for key, value in rows:
            if key.startswith('~') and re.search(key[1:], request):
                return value
        return next((value for key, value in rows if key == 'default'), '')

    def test_each_route_is_the_proxied_locations_with_its_body_limit_and_zones(self):
        text = self.VHOST.read_text(encoding='utf-8')
        locations = re.findall(r'^\s*location\s+([^{]+?)\s*\{', text, re.M)
        # the 443 block's locations: the root, the upload, the answers, and the named ones; no billing route has one
        self.assertIn('/', locations)
        self.assertFalse([location for location in locations if 'billing' in location or 'spending' in location])
        prefix = [location for location in locations if not location.startswith(('@', '~', '='))]
        exact = [location.split(None, 1)[1] for location in locations if location.startswith('=')]
        regex = [location.split(None, 1)[1] for location in locations if location.startswith('~')]
        maps = self.maps(text)
        for method, uri in self.ROUTES:
            with self.subTest(route=f'{method} {uri}'):
                self.assertNotIn(uri, exact)
                self.assertFalse([pattern for pattern in regex if re.search(pattern, uri)])
                self.assertEqual(max((p for p in prefix if uri.startswith(p)), key=len), '/')  # location /: 64 KiB
                request = f'0:{method} {uri}'
                zones = {name: self.keyed(rows, request) for name, rows in maps.items()
                         if name in ('cpt_all_key', 'cpt_signin_key', 'cpt_write_key', 'cpt_upload_key',
                                     'cpt_export_key', 'cpt_bytes_key')}
                self.assertEqual(zones['cpt_all_key'], '$cpt_client')
                self.assertEqual(zones['cpt_write_key'], '$cpt_client' if method == 'POST' else '')
                for zone in ('cpt_signin_key', 'cpt_upload_key', 'cpt_export_key', 'cpt_bytes_key'):
                    self.assertEqual(zones[zone], '', zone)
        # the root location's body limit is 64k, and the reader above read the real maps (a control)
        self.assertRegex(text, r'location / \{\s*client_max_body_size 64k;')
        self.assertEqual(self.keyed(maps['cpt_upload_key'], '0:POST /api/encounters'), '$cpt_client')
        self.assertEqual(self.keyed(maps['cpt_write_key'], '0:POST /api/encounters/search'), '')


SQL_MIGRATION = ('from django.db import migrations, models\n\n\nclass Migration(migrations.Migration):\n'
                 "    dependencies = [('studio', '0028_r3_run_lookups')]\n\n    operations = [\n{operations}\n    ]\n")
NOT_NULL_COLUMN = ("migrations.AddField(model_name='encounter', name='billing_state', "
                   "field=models.CharField(default='none', max_length=12))")
NO_DATABASE_DEFAULT = "encounter.billing_state: NOT NULL with no database default, so an older pair's insert is refused"
SQL_DEFAULT = "encounter.billing_state: NOT NULL, given a database default by this migration's SQL"
OTHER_SQL = 'SQL other than ALTER TABLE ... ALTER COLUMN ... SET DEFAULT <a literal>, one per statement'
ALTER = 'ALTER TABLE studio_encounter ALTER COLUMN'


def sql_verdict(*operations):
    """The image phase's gate on a synthetic migration of ``operations`` (each an operation's source)."""
    return install.migration_verdict(SQL_MIGRATION.format(operations='\n'.join(f'        {op},' for op in operations)))


class MigrationGateSqlTests(unittest.TestCase):
    """Round 5 of lane RL (RL-r5-1-1; the rule stood since bb41dff79): the image phase's gate reads a RunSQL as SQL that
    only sets column defaults - and credits each column it names with a database default, which lets a NOT NULL column
    added to an existing table through - only when each of its statements is exactly one ALTER TABLE ... ALTER COLUMN
    ... SET DEFAULT whose default is one literal (a quoted string, a quote in it only doubled and no backslash or
    semicolon, optionally cast as '{}'::jsonb; a number; true or false), with at most one closing semicolon. Django's
    postgresql backend sends a RunSQL string whole and the server runs every statement in it, and every action of one
    ALTER TABLE, and a NULL default is none for a NOT NULL column. Each refused form read safe before, the gate taking
    anything after the default's first character (SET\\s+DEFAULT\\s+\\S.* under re.DOTALL)."""

    def test_sql_that_does_more_than_set_one_literal_default_is_refused_and_credits_no_column(self):
        title, state = f"{ALTER} title SET DEFAULT ''", f'{ALTER} billing_state SET DEFAULT'
        for label, sql, credited in (
                ('(a) a statement after the default, in one string', f'{title}; DELETE FROM studio_encounter', False),
                ('(a) the same as the one element of a list', [f'{title}; DELETE FROM studio_encounter'], False),
                ('TRUNCATE ... CASCADE after the default', f'{title}; TRUNCATE studio_encounter CASCADE', False),
                ('a statement after the default on its own line', f'{title};\nDELETE FROM studio_encounter', False),
                ('(b) the default it credits dropped in the same string',
                 f"{state} 'none'; {ALTER} billing_state DROP DEFAULT", True),
                ('a second action of the same ALTER TABLE: a column dropped', f'{title}, DROP COLUMN title', False),
                ('a second action of the same ALTER TABLE: the default dropped',
                 f"{state} 'none', ALTER COLUMN billing_state DROP DEFAULT", True),
                ('a NULL default, which is none for a NOT NULL column', f'{state} NULL', True),
                ('a default that is no literal: a function call', f'{state} now()', True),
                ('a backslash in the quoted default, which a server not conforming to the standard reads as an escape',
                 f"{state} 'a\\'' , DROP COLUMN title -- '", True),
                ('an escape string', f"{state} E'none'", True),
                ('a comment after the default', f"{state} 'none' -- why", True),
                ('a cast to no type name, which the server refuses', f"{state} ''::12", True)):
            with self.subTest(label):
                found = sql_verdict(*([NOT_NULL_COLUMN] if credited else []), f'migrations.RunSQL(sql={sql!r})')
                self.assertIs(found['safe'], False, found)
                self.assertEqual(found['why'], [NO_DATABASE_DEFAULT] * credited + [OTHER_SQL])

    def test_controls_one_literal_default_a_statement_reads_safe_and_credits_its_column(self):
        state, once = f'{ALTER} billing_state SET DEFAULT', 'SQL that only sets column defaults (1 statement(s))'
        for label, sql, said in (
                ('an empty string, as 0007 writes', f"{state} ''", once),
                ('a string, as 0006 writes', f"{state} 'primary'", once),
                ('a string cast to jsonb, as 0006, 0007 and 0009 write', f"{state} '{{}}'::jsonb", once),
                ('a list cast to jsonb', f"{state} '[]'::jsonb", once),
                ('a quote doubled, then a closing semicolon and white space', f"{state} 'it''s' ;\n", once),
                ('a number', f'{state} 0', once),
                ('a negative decimal number', f'{state} -1.5', once),
                ('true', f'{state} true', once),
                ('FALSE', f'{state} FALSE', once),
                ('quoted names and lower-case words',
                 'alter table "studio_encounter" alter column "billing_state" set default \'none\'', once),
                ('two statements as a list',
                 [f"{state} 'none'", "ALTER TABLE studio_job ALTER COLUMN tier SET DEFAULT 'x';"],
                 'SQL that only sets column defaults (2 statement(s))')):
            with self.subTest(label):
                found = sql_verdict(NOT_NULL_COLUMN, f'migrations.RunSQL(sql={sql!r})')
                self.assertEqual(found, {'safe': True, 'why': [SQL_DEFAULT, said]})


class InstallMdSaysTests(unittest.TestCase):
    """Round 3 of lane RL: ops/INSTALL.md says what the installer does, read with its white space folded (the doc-test
    style of test_install_coding and test_install_bluegreen)."""

    @classmethod
    def setUpClass(cls):
        cls.said = ' '.join((APP_ROOT / 'ops' / 'INSTALL.md').read_text(encoding='utf-8').split())

    def test_a_switch_backs_earlier_pair_runs_at_its_own_revisions_price(self):
        # RL-r3-0-2: round 2 said only "The price changes only with the revision", while the earlier pair was given
        # this revision's
        for phrase in ("With billing on, the earlier pair is given its own revision's price, never this revision's",
                       "with `ast` (`revision_billing_figures`, `git show` of its tree, nothing imported or run) before "
                       "anything starts, and a revision whose price cannot be read is refused with nothing started or stopped",
                       "With billing `off` the pair is given this revision's price, which nothing reads while billing is off",
                       "a switch-back's earlier pair with billing on: its own revision's"):
            self.assertIn(phrase, self.said)

    def test_a_grant_run_again_with_another_reason_is_refused_by_the_command(self):
        # RL-r3-0-3: round 1 said the act run again "with another reason ... writes no second bonus", as a harmless
        # repeat; lane BS's command refuses it (exit 1, nothing granted) and the phase fails
        for phrase in ("With the same reason (after an amendment of the declaration too) the command answers `1 already "
                       "granted by this reference` and exits 0",
                       "With another reason it refuses (`This grant reference already granted a practice another amount, "
                       "reason or note; nothing was granted.`, exit 1",
                       "and the phase fails, `manage billing_grant failed (exit 1)`, with nothing granted",
                       "Either way the first run's reason is the one the practice reads"):
            self.assertIn(phrase, self.said)
        self.assertNotIn('so the act run again - with another reason, or after the declaration was amended and committed '
                         'again - writes no second bonus', self.said)

    def test_the_console_shows_the_grant_reference_as_lane_bss_command_folds_it(self):
        # round 4, RL-r4-0-6: lane BS's command reads --grant-ref case and spaces aside (its BS-r3-1-3) and keys,
        # records and shows that one spelling, so the console shows "Ruled act R4GRANT<NONCE>" - never the "Ruled act R4
        # grant <nonce>" this file and billing_grant_ref's docstring said - while the receipt keeps the reference as given
        for phrase in ("the command reads it case and spaces aside (lane BS's round 3, BS-r3-1-3: upper case, every "
                       "space removed) and keys the practice's bonus by that one spelling",
                       'show that spelling, with the nonce upper-cased: "Ruled act R4GRANT<NONCE>" as who asked',
                       'The receipt keeps the reference as given, with the nonce in lower case'):
            self.assertIn(phrase, self.said)
        self.assertNotIn('console shows "Ruled act R4 grant <nonce>" as who asked', self.said)
        said = ' '.join(install.billing_grant_ref.__doc__.split())
        self.assertIn('the console shows "Ruled act R4GRANT<NONCE>" (the nonce upper-cased) as who asked', said)
        self.assertIn("uuid5 of '<folded reference>:<practice>'", said)
        self.assertNotIn('Ruled act R4 grant <nonce>', said)

    def test_the_migration_gate_reads_only_the_plain_shape_makemigrations_writes(self):
        # round 4, RL-r4-0-2: the image phase's gate passed over every statement of a migration file but its plain
        # operations assignment, and this file said nothing of a file's shape
        for phrase in ("A file of any shape but the plain one `makemigrations` writes - imports, then one `class "
                       "Migration(migrations.Migration)` whose body is plain assignments of one name each",
                       "is such a form, and is refused before any operation is read",
                       "An argument's value is read as data, never run"):
            self.assertIn(phrase, self.said)

    def test_the_migration_gate_reads_an_import_before_the_class_only(self):
        # round 5, RL-r5-0-0 and RL-r5-1-0: an import after the class rebound a name the gate resolved operations
        # through, so an operation imported under another's name read as itself, and this file said "imports, then one
        # class Migration" of a shape the gate did not hold
        for phrase in ("each operation called by its own name in `django.db.migrations`, then nothing - is such a form",
                       "An import after the class is such a form too: the class body runs with the names bound before "
                       "it, so an operation imported under another's name before the class and imported again by its "
                       "own name after it read as itself while Django ran the other"):
            self.assertIn(phrase, self.said)

    def test_the_migration_gate_refuses_an_assignment_expression(self):
        # round 5, RL-r5-0-1: an assignment expression in one operation's argument rebound the name the next operation
        # is called by, inside the plain shape this file says the gate vouches for
        for phrase in ("So is an assignment expression anywhere in the file: in one operation's argument, `(AddField := "
                       "migrations.RemoveField)` makes the next `AddField(...)` a `RemoveField`",):
            self.assertIn(phrase, self.said)

    def test_the_migration_gate_credits_sql_with_one_literal_default_a_statement(self):
        # round 5, RL-r5-1-1: "SQL that only sets column defaults" was read from a statement's first words, and SQL
        # running more statements, a second action or a NULL default read safe
        for phrase in ("SQL each statement of which is exactly one `ALTER TABLE ... ALTER COLUMN ... SET DEFAULT` of a "
                       "literal - a quoted string (a quote in it doubled, no backslash or semicolon; optionally cast, "
                       "as `'{}'::jsonb`), a number, `true` or `false` - with at most one closing semicolon",
                       "PostgreSQL runs every statement of a `RunSQL` string and every action of one `ALTER TABLE`, "
                       "and a NULL default is none for a NOT NULL column",
                       "a NULL default read as a default for a NOT NULL column, whose older pair's inserts the server "
                       "then refuses"):
            self.assertIn(phrase, self.said)
        self.assertNotIn('SQL that only sets column defaults', self.said)
        self.assertNotIn('or a NULL default read safe while the server deleted rows', self.said)


if __name__ == '__main__':
    unittest.main()
