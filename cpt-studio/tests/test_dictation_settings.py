"""Dictation Studio's settings (lane F; DS-2 as revision 5 shrinks and widens it): every value refused at import when it
is not allowed, so neither the web nor the worker starts with it; and the warm-up compiling Dictation's page template.

Each bad value is imported in a fresh interpreter of its own (`python -c "import cptstudio.settings"`), which must exit
with the RuntimeError and its sentence; the defaults and the allowed edges are read by executing cptstudio/settings.py
afresh (tests.test_r1_foundation.load_settings' way), with every Dictation variable cleared first, so a value set in this
process's environment never decides a test.
"""
import importlib.util
import os
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.template import engines
from django.test import SimpleTestCase, override_settings

ROOT = Path(settings.BASE_DIR)
VARIABLES = ('DICTATION', 'SPEECH_MODE', 'SPEECH_ENGINE', 'SPEECH_CREDENTIALS_FILE', 'SPEECH_REPLAY_DIR',
             'SPEECH_FAKE_SCRIPT', 'SPEECH_AUTHORIZATION_REF', 'SPEECH_READ_TIMEOUT_SECONDS', 'NOTE_MODE',
             'NOTE_REPLAY_DIR', 'NOTE_AUTHORIZATION_REF', 'DICTATION_CEILING_USD', 'CONCURRENT_DICTATIONS',
             'DICTATION_MAX_SECONDS', 'DICTATION_PREROLL_MS', 'DICTATION_POSTROLL_MS', 'DICTATION_AUDIO_KEEP_DAYS',
             'DICTATION_UNSIGNED_KEEP_DAYS', 'DICTATION_PRINT_TIME_ZONE', 'DICTATION_VENDOR_DELETE', 'VISIT_CEILING_USD',
             'VISIT_MAX_SECONDS')
# (variable, value, words the refusal holds): DS-2's own cases, revision 5's additions, and the edges of each range
REFUSED = [
    ('DICTATION', 'maybe', 'must be off or on'), ('DICTATION', 'ON', 'must be off or on'),
    ('DICTATION', '', 'must be off or on'),
    ('SPEECH_MODE', 'fakes', 'disabled, fake, replay or live'), ('SPEECH_MODE', 'Live', 'disabled, fake, replay or live'),
    ('SPEECH_ENGINE', 'scribe_v3', 'scribe_v2_medical'), ('SPEECH_ENGINE', 'scribe_v2', 'scribe_v2_medical'),
    ('NOTE_MODE', 'fake', 'disabled, replay or live'), ('NOTE_MODE', 'LIVE', 'disabled, replay or live'),
    ('DICTATION_CEILING_USD', '-1', 'non-negative amount'), ('DICTATION_CEILING_USD', 'NaN', 'non-negative amount'),
    ('DICTATION_CEILING_USD', 'Infinity', 'non-negative amount'), ('DICTATION_CEILING_USD', 'three', 'non-negative'),
    ('VISIT_CEILING_USD', '-1', 'non-negative amount'), ('VISIT_CEILING_USD', '', 'non-negative amount'),
    ('VISIT_MAX_SECONDS', '59', 'from 60 to 5400'), ('VISIT_MAX_SECONDS', '5401', 'from 60 to 5400'),
    ('CONCURRENT_DICTATIONS', '0', 'at least 1'), ('CONCURRENT_DICTATIONS', '-2', 'at least 1'),
    ('CONCURRENT_DICTATIONS', '1.5', 'at least 1'), ('CONCURRENT_DICTATIONS', '２', 'at least 1'),
    ('DICTATION_MAX_SECONDS', '0', 'at least 1'), ('SPEECH_READ_TIMEOUT_SECONDS', '0', 'at least 1'),
    ('DICTATION_AUDIO_KEEP_DAYS', '0', 'at least 1'), ('DICTATION_UNSIGNED_KEEP_DAYS', '', 'at least 1'),
    ('DICTATION_PREROLL_MS', '299', 'from 300 to 500'), ('DICTATION_PREROLL_MS', '501', 'from 300 to 500'),
    ('DICTATION_POSTROLL_MS', '299', 'from 300 to 500'), ('DICTATION_POSTROLL_MS', '501', 'from 300 to 500'),
    ('DICTATION_PRINT_TIME_ZONE', 'America/Los Angeles', 'time zone name'),
    ('DICTATION_PRINT_TIME_ZONE', 'America/../../etc/passwd', 'time zone name'),
    ('DICTATION_PRINT_TIME_ZONE', '/America/Los_Angeles', 'time zone name'),
    ('DICTATION_PRINT_TIME_ZONE', 'America//Los_Angeles', 'time zone name'),
    ('DICTATION_PRINT_TIME_ZONE', '', 'time zone name'), ('DICTATION_PRINT_TIME_ZONE', 'A' * 65, 'time zone name'),
    ('DICTATION_PRINT_TIME_ZONE', 'América/Los_Angeles', 'time zone name'),
    ('DICTATION_PRINT_TIME_ZONE', '1America/X', 'time zone name'),
    ('DICTATION_VENDOR_DELETE', 'maybe', 'must be hold or delete'), ('DICTATION_VENDOR_DELETE', 'Delete', 'hold or'),
]
IMPORT = 'import cptstudio.settings'


def child_environment(**values):
    """This process's environment with every Dictation variable cleared, then ``values`` (CPT_STUDIO_ prefixed)."""
    environment = {name: value for name, value in os.environ.items()
                   if name not in {f'CPT_STUDIO_{variable}' for variable in VARIABLES}}
    environment.setdefault('CPT_STUDIO_SECRET_KEY', 'dictation-settings-test-only')
    environment.update({f'CPT_STUDIO_{name}': value for name, value in values.items()})
    return environment


def load_settings(**values):
    """cptstudio/settings.py executed afresh with every Dictation variable cleared, then ``values`` set."""
    spec = importlib.util.spec_from_file_location(f'dictation_settings_{uuid.uuid4().hex}',
                                                  ROOT / 'cptstudio' / 'settings.py')
    module = importlib.util.module_from_spec(spec)
    with mock.patch.dict(os.environ, child_environment(**values), clear=True):
        spec.loader.exec_module(module)
    return module


class RefusedAtImportTests(SimpleTestCase):
    def test_each_value_not_allowed_stops_a_fresh_interpreter_with_its_sentence(self):
        for name, value, words in REFUSED:
            with self.subTest(variable=name, value=value):
                done = subprocess.run([sys.executable, '-B', '-c', IMPORT], cwd=ROOT, capture_output=True, timeout=60,
                                      env=child_environment(**{name: value}))
                self.assertNotEqual(done.returncode, 0)
                error = done.stderr.decode('utf-8', 'replace')
                self.assertIn('RuntimeError', error)
                self.assertIn(f'CPT_STUDIO_{name}', error)
                self.assertIn(words, error)

    def test_the_control_the_defaults_import_in_a_fresh_interpreter(self):
        done = subprocess.run([sys.executable, '-B', '-c', IMPORT], cwd=ROOT, capture_output=True, timeout=60,
                              env=child_environment())
        self.assertEqual(done.returncode, 0, done.stderr.decode('utf-8', 'replace')[-2000:])


class DefaultsTests(SimpleTestCase):
    def test_the_defaults_install_dictation_off_and_sending_nothing(self):
        module = load_settings()
        expected = {'DICTATION': 'off', 'SPEECH_MODE': 'disabled', 'SPEECH_ENGINE': 'scribe_v2_medical',
                    'NOTE_MODE': 'disabled', 'DICTATION_CEILING_USD': '3', 'CONCURRENT_DICTATIONS': 4,
                    'VISIT_CEILING_USD': '12', 'VISIT_MAX_SECONDS': 3600, 'DICTATION_MAX_SECONDS': 900, 'DICTATION_PREROLL_MS': 400, 'DICTATION_POSTROLL_MS': 300,
                    'DICTATION_AUDIO_KEEP_DAYS': 30, 'DICTATION_UNSIGNED_KEEP_DAYS': 30,
                    'DICTATION_PRINT_TIME_ZONE': 'America/Los_Angeles', 'DICTATION_VENDOR_DELETE': 'hold',
                    'SPEECH_READ_TIMEOUT_SECONDS': 300, 'DICTATION_SEGMENT_LIMIT_PER_MEMBER': (300, 600),
                    'SPEECH_CREDENTIALS_FILE': '', 'SPEECH_REPLAY_DIR': '', 'SPEECH_FAKE_SCRIPT': '',
                    'SPEECH_AUTHORIZATION_REF': '', 'NOTE_REPLAY_DIR': '', 'NOTE_AUTHORIZATION_REF': ''}
        self.assertEqual({name: getattr(module, name) for name in expected}, expected)
        self.assertFalse(hasattr(module, 'SPEECH_HINTS'))  # V1-D-6: no key terms
        self.assertEqual(module.INSTALLED_APPS[-2:], ['studio', 'dictation'])

    def test_the_allowed_edges_are_taken(self):
        cases = {'DICTATION': ('on', 'on'), 'SPEECH_MODE': ('replay', 'replay'), 'NOTE_MODE': ('live', 'live'),
                 'DICTATION_PREROLL_MS': ('300', 300), 'DICTATION_POSTROLL_MS': ('500', 500),
                 'DICTATION_VENDOR_DELETE': ('delete', 'delete'), 'DICTATION_CEILING_USD': ('0', '0'),
                 'VISIT_CEILING_USD': ('12.50', '12.50'),
                 'DICTATION_PRINT_TIME_ZONE': ('Etc/GMT+8', 'Etc/GMT+8')}
        for name, (given, read) in cases.items():
            with self.subTest(variable=name):
                self.assertEqual(getattr(load_settings(**{name: given}), name), read)
        self.assertEqual([load_settings(VISIT_MAX_SECONDS=given).VISIT_MAX_SECONDS for given in ('60', '5400')], [60, 5400])
        both = load_settings(DICTATION_PREROLL_MS='500', DICTATION_POSTROLL_MS='300')
        self.assertEqual((both.DICTATION_PREROLL_MS, both.DICTATION_POSTROLL_MS), (500, 300))

    def test_the_zone_name_is_checked_but_its_data_never_loaded_at_import(self):
        # a well-formed name whose data does not exist imports (V1-D-3: start, signing and reads refuse instead)
        self.assertEqual(load_settings(DICTATION_PRINT_TIME_ZONE='Nowhere/Synthetic_Zone').DICTATION_PRINT_TIME_ZONE,
                         'Nowhere/Synthetic_Zone')
        source = (ROOT / 'cptstudio' / 'settings.py').read_text(encoding='utf-8')
        self.assertNotIn('zoneinfo', source)


class WarmUpTests(SimpleTestCase):
    """DS-2: cptstudio/warm.py compiles dictation/templates as it compiles studio/templates, so the web's first
    request for Dictation's page waits for nothing. A synthetic tree stands in for lane P's dictation/page.html."""

    def test_the_warm_up_compiles_dictations_page_into_the_cached_loader(self):
        from cptstudio import warm
        self.assertEqual(warm.WARMED_TEMPLATE_APPS, ('studio', 'dictation'))
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            pages = {'studio': ('studio/index.html', 'synthetic house page'),
                     'dictation': ('dictation/page.html', 'synthetic dictation page')}
            for app, (name, text) in pages.items():
                path = base / app / 'templates' / name
                path.parent.mkdir(parents=True)
                path.write_text(text, encoding='utf-8')
            templates = [{'BACKEND': 'django.template.backends.django.DjangoTemplates',
                          'DIRS': [str(base / 'studio' / 'templates'), str(base / 'dictation' / 'templates')],
                          'APP_DIRS': False,
                          'OPTIONS': {'loaders': [('django.template.loaders.cached.Loader',
                                                   ['django.template.loaders.filesystem.Loader'])]}}]
            with override_settings(BASE_DIR=base, TEMPLATES=templates):
                warm.warm_up()
                cached = sorted(str(name) for name in
                                engines['django'].engine.template_loaders[0].get_template_cache)
        self.assertEqual(cached, ['dictation/page.html', 'studio/index.html'])
