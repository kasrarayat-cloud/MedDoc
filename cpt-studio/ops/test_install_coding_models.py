"""The switch to Claude Opus 5.6 (the owner's order of 2026-12-21; DECISIONS D1259): the installer's coding models.

ops/install.py holds the model of each coding send (CODING_MODELS), and runtime_env writes them, as CODING_MODELS_ENV
names them (nine variables), into every container it gives the coder's effort: the web and the worker of an app phase,
the incoming web of a blue/green install, and every one-shot of the app image; never the converter, which runs no coder.
Each app receipt records them as 'coding_models', from the same mapping (install.coding_models_env). A switch-back's
earlier pair is given its own revision's nine, read from that revision's installer (install.revision_coding_models,
D1273), and the switch-back's receipt records those.
The rule the values follow: a send is moved off Claude Fable 5.2 only where a paid test has shown the new model there.
TESTED names those six - the reader, the checker and the quote check of a document's own round, the specialty check, the
anesthesia rounds and the answered rounds - and every other line is Claude Fable 5.2. These are declared values: each moves only by a reviewed change of its line, on its own paid test,
and an app phase, so a change to any of them fails here until this test changes with it, in that same commit. The names
are the variables cptstudio/settings.py reads, each once, each value one the settings accept, and every setting's own
default stays Claude Fable 5.2 (D-X-41) - all read from settings.py's source; nothing is imported from it. What the
installed values send, byte for byte, is tests/test_coding_models.py's.
Run from cpt-studio/:  python3 -B -m unittest discover -s ops -p 'test_*.py' -v
"""
import ast
import re
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install  # noqa: E402
from test_install import TemporaryDirectoryTest, guard_host, release_host  # noqa: E402
from test_install_harness import AppWorld, app_args  # noqa: E402  (phase_app with Docker and the database stood in for)
import test_install_bluegreen as bluegreen  # noqa: E402  (phase_switch_back and the switch on their fake host)
import test_install_release3 as release3  # noqa: E402  (its switch and switch-back faults, one per step)

SETTINGS = Path(__file__).resolve().parents[1] / 'cptstudio' / 'settings.py'
GUIDE = Path(__file__).resolve().parent / 'INSTALL.md'
REVISION, EARLIER = 'a' * 40, 'b' * 40  # this revision's pair, a switch-back's earlier one
IMAGE, EARLIER_IMAGE = 'sha256:' + 'c' * 64, 'sha256:' + 'd' * 64
RULING = 'docs/foundation/rulings/2026-10-23-cpt-studio-gi.md'
FABLE, OPUS = 'claude-fable-5-2', 'claude-opus-5-6'
DECLARED = {'CPT_STUDIO_CODER_MODEL': FABLE, 'CPT_STUDIO_MODEL_READER': OPUS, 'CPT_STUDIO_MODEL_CHECKER': OPUS,
            'CPT_STUDIO_MODEL_QUOTE_CHECK': OPUS, 'CPT_STUDIO_MODEL_SPECIALTY': OPUS,
            'CPT_STUDIO_MODEL_ANSWER': FABLE, 'CPT_STUDIO_MODEL_DATE': FABLE, 'CPT_STUDIO_MODEL_ANESTHESIA': OPUS,
            'CPT_STUDIO_MODEL_ANSWERED': OPUS}
TESTED = {'CPT_STUDIO_MODEL_READER', 'CPT_STUDIO_MODEL_CHECKER', 'CPT_STUDIO_MODEL_QUOTE_CHECK',
          'CPT_STUDIO_MODEL_SPECIALTY', 'CPT_STUDIO_MODEL_ANESTHESIA', 'CPT_STUDIO_MODEL_ANSWERED'}
# A reviewed change that moves every one of the nine off its declared value
CHANGED = {send: FABLE if model == OPUS else OPUS for send, model in install.CODING_MODELS.items()}
CHANGED_ENV = {name: FABLE if model == OPUS else OPUS for name, model in DECLARED.items()}
# Release 4.9's own two constants, as its ops/install.py holds them (0ed1c68c16aa): the one real earlier installer that
# names models, kept as text because CI's checkout is shallow and has no earlier commit to read
RELEASE_49_CONSTANTS = """\
CODING_MODELS_ENV = {'coder': 'CPT_STUDIO_CODER_MODEL', 'reader': 'CPT_STUDIO_MODEL_READER',
                     'checker': 'CPT_STUDIO_MODEL_CHECKER', 'quote_check': 'CPT_STUDIO_MODEL_QUOTE_CHECK',
                     'specialty_check': 'CPT_STUDIO_MODEL_SPECIALTY', 'document_search': 'CPT_STUDIO_MODEL_ANSWER',
                     'date_reads': 'CPT_STUDIO_MODEL_DATE', 'anesthesia_rounds': 'CPT_STUDIO_MODEL_ANESTHESIA',
                     'answered_rounds': 'CPT_STUDIO_MODEL_ANSWERED'}
CODING_MODELS = {'coder': 'claude-fable-5-2', 'reader': 'claude-opus-5-6', 'checker': 'claude-opus-5-6',
                 'quote_check': 'claude-opus-5-6', 'specialty_check': 'claude-fable-5-2',
                 'document_search': 'claude-fable-5-2', 'date_reads': 'claude-fable-5-2',
                 'anesthesia_rounds': 'claude-fable-5-2', 'answered_rounds': 'claude-fable-5-2'}
"""


def setUpModule():
    guard_host()  # no test here reaches Docker, sudo, nginx or a live port (test_install)


def tearDownModule():
    release_host()


def entries(argv) -> list:
    """Every -e entry of ``argv`` as (name, value), in order, a repeated name kept twice."""
    return [argv[i + 1].partition('=')[::2] for i, part in enumerate(argv) if part == '-e']


def models_of(argv) -> dict:
    """The nine as a container was given them, by name; one it was not given reads None."""
    written = dict(entries(argv))
    return {name: written.get(name) for name in DECLARED}


def model_reads() -> dict:
    """{variable: [its default, as written, ...]} of every _coder_model('<name>', default) call of the settings."""
    found = {}
    for node in ast.walk(ast.parse(SETTINGS.read_text(encoding='utf-8'))):
        if isinstance(node, ast.Call) and getattr(node.func, 'id', None) == '_coder_model':
            found.setdefault(f'CPT_STUDIO_{node.args[0].value}', []).append(ast.unparse(node.args[1]))
    return found


def accepted_models() -> tuple:
    for node in ast.parse(SETTINGS.read_text(encoding='utf-8')).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], 'id', None) == 'CODER_MODELS':
            return ast.literal_eval(node.value)
    raise AssertionError('the settings name no CODER_MODELS')


class DeclaredModelsTests(unittest.TestCase):
    def test_the_one_mapping_is_the_declared_one(self):
        self.assertEqual(install.coding_models_env(), DECLARED)
        self.assertEqual(set(install.CODING_MODELS), set(install.CODING_MODELS_ENV))
        self.assertEqual(install.CODING_MODELS_ENV, {  # which send each name moves: two that hold one model today too
            'coder': 'CPT_STUDIO_CODER_MODEL', 'reader': 'CPT_STUDIO_MODEL_READER',
            'checker': 'CPT_STUDIO_MODEL_CHECKER', 'quote_check': 'CPT_STUDIO_MODEL_QUOTE_CHECK',
            'specialty_check': 'CPT_STUDIO_MODEL_SPECIALTY', 'document_search': 'CPT_STUDIO_MODEL_ANSWER',
            'date_reads': 'CPT_STUDIO_MODEL_DATE', 'anesthesia_rounds': 'CPT_STUDIO_MODEL_ANESTHESIA',
            'answered_rounds': 'CPT_STUDIO_MODEL_ANSWERED'})

    def test_only_a_tested_send_is_off_claude_fable_5_2(self):
        self.assertEqual({name for name, model in install.coding_models_env().items() if model != FABLE}, TESTED)

    def test_the_names_are_every_model_the_settings_read_each_once(self):
        # a model setting added later without a line here fails: every send's model is written out, never left to a default
        read = model_reads()
        self.assertEqual(set(read), set(DECLARED))
        self.assertEqual({name: len(defaults) for name, defaults in read.items()}, dict.fromkeys(DECLARED, 1))

    def test_the_settings_defaults_stay_claude_fable_5_2(self):
        self.assertEqual(model_reads(), {**dict.fromkeys(DECLARED, ['CODER_MODEL']),
                                         'CPT_STUDIO_CODER_MODEL': [repr(FABLE)]})

    def test_each_value_is_one_the_settings_accept(self):
        for name, model in {**DECLARED, 'changed': OPUS}.items():
            with self.subTest(variable=name):
                self.assertIn(model, accepted_models())

    def test_none_of_the_nine_is_given_by_another_mapping(self):
        others = {*install.FEATURE_SETTINGS_ENV.values(), *install.DICTATION_SETTINGS_ENV.values(),
                  install.CODER['mode_env'], install.CODER['effort_env'], *install.coding_figures(),
                  *install.billing_settings_env(None)}
        self.assertFalse(set(DECLARED) & others)

    def test_the_guides_table_says_what_is_installed(self):
        section = GUIDE.read_text(encoding='utf-8').split('\n## The model of each coding send', 1)[1].split('\n## ', 1)[0]
        rows = re.findall(r'^\| `(\w+)`[^|]*\| `(CPT_STUDIO_\w+)` \| `([\w-]+)`', section, re.M)
        self.assertEqual(sorted(rows), sorted((send, install.CODING_MODELS_ENV[send], model)
                                              for send, model in install.CODING_MODELS.items()))


class EveryContainerTests(unittest.TestCase):
    """The nine, at their declared values, in every kind of container the installer starts, each named once."""

    def assert_carries_them(self, argv):
        names = [name for name, _ in entries(argv)]
        self.assertEqual({name: names.count(name) for name in DECLARED}, dict.fromkeys(DECLARED, 1))
        self.assertEqual(models_of(argv), DECLARED)
        self.assertIn(('CPT_STUDIO_CODING_EFFORT', 'high'), entries(argv))  # beside the coder's effort

    def test_the_one_shots(self):
        self.assert_carries_them(install.runtime_env('disabled', ''))
        self.assert_carries_them(install.runtime_env('disabled', RULING, coding='live', billing='enforce'))
        started, migrated = [], []

        def run(argv, **_kwargs):
            started.append(argv)
            return SimpleNamespace(returncode=0, stdout=b'', stderr=b'')

        def oneshot(image_id, command, env_bytes, **kwargs):
            migrated.append(kwargs['environment'])
            return SimpleNamespace(returncode=0, stdout=b'Applying studio... OK\n', stderr=b'')

        with mock.patch.object(install, 'run', run), mock.patch.object(install, 'journal'):
            install.oneshot(IMAGE, ['manage', 'check'], b'ENV=1\n')
        with mock.patch.object(install, 'oneshot', oneshot):
            install.migrate_bounded(IMAGE, b'ENV=1\n')
        for argv in (*started, *migrated):
            self.assert_carries_them(argv)
        self.assertEqual((len(started), len(migrated)), (1, 1))

    def test_the_web_the_worker_and_the_incoming_web(self):
        for coding in ('disabled', 'live'):
            for role, extra in (('web', {}), ('worker', {}), ('web', {'name': install.INCOMING_WEB, 'port': 9151})):
                with self.subTest(role=role, coding=coding, incoming=bool(extra)):
                    argv = install.service_args(role, IMAGE, REVISION, 'disabled', RULING, coding=coding, **extra)
                    self.assertEqual(argv[-2:], [IMAGE, role])
                    self.assert_carries_them(argv)

    def test_a_switch_backs_earlier_pair(self):
        # its own revision's nine, each named once (D1273); this installer's when that revision's names none (release
        # 4.8 and earlier, whose settings read none, so they code on Fable whatever they are given)
        for role in ('web', 'worker'):
            with self.subTest(role=role):
                argv = install.service_args(role, EARLIER_IMAGE, EARLIER, 'disabled', RULING, None, coding='live')
                self.assertEqual(argv[-2:], [EARLIER_IMAGE, role])
                self.assert_carries_them(argv)
                argv = install.service_args(role, EARLIER_IMAGE, EARLIER, 'disabled', RULING, None, coding='live',
                                            models=CHANGED_ENV)
                self.assertEqual(argv[-2:], [EARLIER_IMAGE, role])
                names = [name for name, _ in entries(argv)]
                self.assertEqual({name: names.count(name) for name in DECLARED}, dict.fromkeys(DECLARED, 1))
                self.assertEqual(models_of(argv), CHANGED_ENV)

    def test_no_other_setting_that_shapes_a_request_is_given(self):
        # with one of these a moved request would no longer be release 4.8's with the model's name alone changed
        unnamed = {f'CPT_STUDIO_{name}' for name in ('PROMPT_CACHE', 'READER_EFFORT', 'CHECKER_EFFORT',
                                                     'SPECIALTY_CHECK_EFFORT', 'QUOTE_CHECK_EFFORT')}
        for name in unnamed:  # each is one the settings read
            self.assertIn(f"_env('{name.removeprefix('CPT_STUDIO_')}'", SETTINGS.read_text(encoding='utf-8'))
        for argv in (install.runtime_env('disabled', RULING, coding='live', billing='enforce'),
                     *(install.service_args(role, IMAGE, REVISION, 'disabled', RULING, coding='live')
                       for role in ('web', 'worker'))):
            self.assertFalse(unnamed & {name for name, _ in entries(argv)})

    def test_never_the_converter(self):
        names = {name for name, _ in entries(install.converter_args(IMAGE, REVISION))}
        self.assertFalse(names & set(DECLARED), names)

    def test_a_reviewed_change_is_what_every_container_is_given(self):
        with mock.patch.object(install, 'CODING_MODELS', CHANGED):
            given = (models_of(install.runtime_env('disabled', '')),
                     models_of(install.service_args('worker', IMAGE, REVISION, 'disabled', RULING, coding='live')))
        self.assertEqual(given, (CHANGED_ENV, CHANGED_ENV))


class ReceiptCase(TemporaryDirectoryTest):
    def clear(self):
        for path in [*self.tmp.glob('*.json'), *self.tmp.glob('*.log')]:
            path.unlink()

    def started(self, world, role, image):
        """The nine as ``role`` of the pair of ``image`` was started with them on test_install_bluegreen's fake host."""
        argv = world.runs.get(bluegreen.NEXT if role == 'web' else bluegreen.WORKER) or []
        self.assertEqual(argv[-2:], [image, role])
        return models_of(argv)


class AppReceiptTests(ReceiptCase):
    """The REAL phase_app (Docker, the database and the in-image scripts stood in for) records the nine it started its
    pair with as 'coding_models', on a success and once the new pair runs on a failure, following CODING_MODELS."""

    def app(self, world):
        patches = world.patches()
        for patcher in patches:
            patcher.start()
        try:
            return install.phase_app(install.Context(app_args(self.tmp), self.tmp))
        finally:
            for patcher in reversed(patches):
                patcher.stop()

    def test_a_success(self):
        self.assertEqual(self.app(AppWorld(self.tmp)).get('coding_models'), DECLARED)
        self.clear()
        with mock.patch.object(install, 'CODING_MODELS', CHANGED):
            self.assertEqual(self.app(AppWorld(self.tmp)).get('coding_models'), CHANGED_ENV)

    def test_a_failure_once_the_new_pair_runs(self):
        world = AppWorld(self.tmp)
        answer = world.app_script

        def recompute_fails(image_id, env_bytes, body, params, **kwargs):
            if body == install.RECOMPUTE_STATES:
                raise install.InstallError('synthetic: the recompute did not finish')
            return answer(image_id, env_bytes, body, params, **kwargs)

        with mock.patch.object(world, 'app_script', recompute_fails), self.assertRaises(install.InstallError) as caught:
            self.app(world)
        details = caught.exception.details or {}
        self.assertIn('states_recomputed', details)  # the receipt of a pair that runs, not an earlier refusal
        self.assertEqual(details.get('coding_models'), DECLARED)


class SwitchReceiptTests(ReceiptCase):
    """The same phase as a blue/green switch, its faults one per step (test_install_release3.SwitchFailureReceiptTests')."""

    def test_a_success_records_what_the_pair_was_started_with(self):
        world = bluegreen.BlueGreenWorld(self.tmp)
        details, error = bluegreen.run_app(world)
        self.assertIsNone(error, error and str(error))
        self.assertEqual((details or {}).get('coding_models'), DECLARED)
        for role in ('web', 'worker'):
            self.assertEqual(self.started(world, role, bluegreen.IMAGE), DECLARED)

    def test_a_failure_from_s1_on_records_them(self):
        for step in release3.SwitchFailureReceiptTests.STEPS:
            self.clear()
            with self.subTest(failed_at=step):
                world = release3.SwitchFailureReceiptTests.fail_at(bluegreen.BlueGreenWorld(self.tmp), step)
                details, error = bluegreen.run_app(world)
                self.assertIsNone(details, 'the phase passed')
                self.assertEqual((error.details or {}).get('failed_at'), step)
                self.assertEqual(error.details.get('coding_models'), DECLARED)
                self.assertEqual(self.started(world, 'web', bluegreen.IMAGE), DECLARED)

    def test_a_refusal_before_s1_records_none(self):
        world = bluegreen.BlueGreenWorld(self.tmp)
        world.ingress_answers = [list(release3.SwitchFailureReceiptTests.DRIFT)]
        details, error = bluegreen.run_app(world)
        self.assertIsNone(details, 'the phase passed')
        self.assertEqual(world.acts('run'), [])  # nothing was started
        self.assertNotIn('coding_models', error.details or {})


class SwitchBackReceiptTests(ReceiptCase):
    """The REAL phase_switch_back on test_install_bluegreen's fake host: what it gave the earlier pair, in the receipt of
    a success and of a failure from B2 on; none in a refusal before it. The fake host's git shows an empty file, an
    installer that names no models, so revision_coding_models is stood in for where the earlier revision has its own."""

    def switch_back(self, world, **flags):
        return bluegreen.run_holding_the_key(world, install.phase_switch_back,
                                             bluegreen.switch_back_args(self.tmp, **flags))

    def test_a_success_and_a_failure_from_b2_on(self):
        for step in (None, *release3.SwitchBackReceiptTests.STEPS):
            self.clear()
            with self.subTest(failed_at=step):
                world = release3.SwitchBackReceiptTests.world(self)
                if step is not None:
                    world = release3.SwitchBackReceiptTests.fail_at(world, step)
                details, error = self.switch_back(world)
                self.assertEqual((error is None, details is None), (step is None, step is not None))
                got = details if step is None else (error.details or {})
                self.assertEqual(got.get('failed_at'), step)
                self.assertEqual(got.get('coding_models'), DECLARED)
                self.assertEqual(self.started(world, 'web', bluegreen.OLD_IMAGE), DECLARED)

    def test_the_earlier_pair_is_given_its_own_revisions_models(self):
        """D1273: the way back from a release that moved a send takes the send back: B2's web and B8's worker are started
        with the earlier revision's own nine, and the receipt says so, on a success and on a failure from B2 on. They
        are read once, of the earlier revision; this revision's own pair keeps this installer's."""
        self.assert_given_its_own()

    def test_the_earlier_pair_is_given_them_with_the_live_sites_flags(self):
        """The same, run as the live site is (INSTALL.md: --coding-mode live under its ruling, --billing enforce), where
        the earlier pair is given its own revision's price beside its models: its models kept only with billing off
        passed every other test here, and would have left the live pair on this release's models."""
        with mock.patch.object(install, 'has_billing', return_value=True), \
                mock.patch.object(install, 'revision_billing_figures',
                                  return_value={'CPT_STUDIO_DOCUMENT_PRICE_CENTS': '300'}):
            self.assert_given_its_own(coding_mode='live', authorization_ref=RULING, billing='enforce')

    def assert_given_its_own(self, **flags):
        """The earlier pair started with CHANGED_ENV, its own revision's nine here, by a switch-back given ``flags``."""
        for step in (None, *release3.SwitchBackReceiptTests.STEPS):
            self.clear()
            with self.subTest(failed_at=step):
                world = release3.SwitchBackReceiptTests.world(self)
                if step is not None:
                    world = release3.SwitchBackReceiptTests.fail_at(world, step)
                with mock.patch.object(install, 'revision_coding_models', return_value=CHANGED_ENV) as read:
                    details, error = self.switch_back(world, **flags)
                read.assert_called_once_with(bluegreen.OLD)
                self.assertEqual((error is None, details is None), (step is None, step is not None), error)
                got = details if step is None else (error.details or {})
                self.assertEqual(got.get('failed_at'), step)
                self.assertEqual(got.get('coding_models'), CHANGED_ENV)
                self.assertEqual(self.started(world, 'web', bluegreen.OLD_IMAGE), CHANGED_ENV)
                written = dict(entries(world.runs[bluegreen.NEXT]))  # the flags did reach the pair
                self.assertEqual((written['CPT_STUDIO_CODING_MODE'], written['CPT_STUDIO_BILLING']),
                                 (flags.get('coding_mode', 'disabled'), flags.get('billing', 'off')))
                if step is None:
                    self.assertEqual(self.started(world, 'worker', bluegreen.OLD_IMAGE), CHANGED_ENV)
        self.assertEqual(install.coding_models_env(), DECLARED)

    def test_models_that_cannot_be_read_are_refused_before_anything_starts(self):
        world = release3.SwitchBackReceiptTests.world(self)
        refusal = install.InstallError('synthetic: the earlier installer cannot be read')
        with mock.patch.object(install, 'revision_coding_models', side_effect=refusal):
            details, error = self.switch_back(world)
        self.assertIsNone(details, 'the switch-back passed')
        self.assertIs(error, refusal)
        self.assertEqual(world.acts('run', 'stop', 'rename', 'rm', 'start'), [])  # nothing started or stopped
        self.assertNotIn('coding_models', error.details or {})

    def test_a_refusal_before_b2_records_none(self):
        world = release3.SwitchBackReceiptTests.world(self)
        world.hazards_answer = {'e1': ['unknown']}  # a record the earlier revision would act on wrongly (D51)
        details, error = self.switch_back(world)
        self.assertIsNone(details, 'the switch-back passed')
        self.assertEqual(world.acts('run'), [])  # nothing was started
        self.assertNotIn('coding_models', error.details or {})


class EarlierRevisionTests(unittest.TestCase):
    """install.revision_coding_models (D1273): an earlier revision's own nine, from its ops/install.py in git."""

    RELEASE_49, RELEASE_48 = '0ed1c68c16aa7a5b584e90d43ae96cdb94dc5643', '2bd81d4e443f'

    def read(self, text, code=0):
        shown = SimpleNamespace(returncode=code, stdout=text if isinstance(text, bytes) else text.encode('utf-8'),
                                stderr=b'')
        with mock.patch.object(install, 'run', return_value=shown) as ran:
            answer = install.revision_coding_models(EARLIER)
        self.assertEqual(ran.call_args.args[0], ['git', '-C', str(install.ROOT), 'show',
                                                 f'{EARLIER}:cpt-studio/ops/install.py'])
        return answer

    def test_this_installers_own_text_reads_as_its_own_mapping(self):
        text = Path(install.__file__).read_text(encoding='utf-8')
        self.assertEqual(self.read(text), DECLARED)
        moved = text.replace("'specialty_check': 'claude-opus-5-6'", "'specialty_check': 'claude-fable-5-2'")
        self.assertNotEqual(moved, text)
        self.assertEqual(self.read(moved), {**DECLARED, 'CPT_STUDIO_MODEL_SPECIALTY': FABLE})

    def test_an_installer_that_names_none(self):
        self.assertIsNone(self.read("CODING_EFFORT = 'high'\n"))

    def test_what_cannot_be_read_is_refused(self):
        names = "CODING_MODELS_ENV = {'reader': 'CPT_STUDIO_MODEL_READER', 'checker': 'CPT_STUDIO_MODEL_CHECKER'}\n"
        models = "CODING_MODELS = {'reader': 'claude-opus-5-6', 'checker': 'claude-opus-5-6'}\n"
        self.assertEqual(self.read(names + models), {'CPT_STUDIO_MODEL_READER': OPUS, 'CPT_STUDIO_MODEL_CHECKER': OPUS})
        one_each = 'does not name one model for each coding send'
        for label, text, code, said in (
                ('a tree it cannot read', b'', 128, 'this checkout cannot read its ops/install.py'),
                ('a file that does not parse', names + 'CODING_MODELS = {\n', 0, 'does not parse (SyntaxError)'),
                ('bytes that are not UTF-8', b'\xff\xfe', 0, 'does not parse (UnicodeDecodeError)'),
                ('models that are not written out', names + 'CODING_MODELS = dict(reader=MODEL)\n', 0,
                 'does not parse (ValueError)'),
                ('models with no names', models, 0, one_each), ('names with no models', names, 0, one_each),
                ('a send with no model', names + "CODING_MODELS = {'reader': 'claude-opus-5-6'}\n", 0, one_each),
                ('an empty model', names + "CODING_MODELS = {'reader': '', 'checker': 'claude-opus-5-6'}\n", 0, one_each),
                ('two sends of one name', names.replace('MODEL_CHECKER', 'MODEL_READER') + models, 0, one_each)):
            with self.subTest(label), self.assertRaises(install.InstallError) as caught:
                self.read(text, code)
            self.assertIn(said, str(caught.exception))
            self.assertIn(EARLIER[:12], str(caught.exception))
            self.assertTrue(str(caught.exception).endswith('Nothing was started or stopped.'), str(caught.exception))
        with mock.patch.object(install, 'run', side_effect=AssertionError('asked')), \
                self.assertRaises(install.InstallError):
            install.revision_coding_models('HEAD')  # not a 40-character revision: nothing is read

    def test_release_4_9_and_release_4_8_as_committed(self):
        """Release 4.9's own constants, the pair this release goes back to: its three on Claude Opus 5.6 and no other.
        Held as text (RELEASE_49_CONSTANTS), so this never skips; where the checkout has the two commits, as CI's does
        not, the installers they hold are read too: 4.9's says what the text says, and 4.8's names no model."""
        on_opus = {'CPT_STUDIO_MODEL_READER', 'CPT_STUDIO_MODEL_CHECKER', 'CPT_STUDIO_MODEL_QUOTE_CHECK'}
        release_49 = {name: OPUS if name in on_opus else FABLE for name in DECLARED}
        self.assertEqual(self.read(RELEASE_49_CONSTANTS), release_49)
        for revision, models in ((self.RELEASE_49, release_49), (self.RELEASE_48, None)):
            if install.run(['git', '-C', str(install.ROOT), 'cat-file', '-e', f'{revision}^{{commit}}'], check=False,
                           quiet=True).returncode == 0:
                with self.subTest(revision=revision):
                    self.assertEqual(install.revision_coding_models(install.git('rev-parse', revision)), models)


if __name__ == '__main__':
    unittest.main()
