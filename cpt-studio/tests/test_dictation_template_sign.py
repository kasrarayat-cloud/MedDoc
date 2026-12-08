"""Every template of D562's set, replayed, reviewed and signed through the real lanes, byte for byte
(templates/TEMPLATES.md; the sign repair's path test, laneINT2/SIGN-REPAIR.md, DICT-R-1 to DICT-R-6, run once per
template).

For each template one synthetic dictation (tests/dictation_template_fixtures.py: its confirmed transcript and a
hand-written answer, read by lane N's reader; no AI call) is dictated in a practice of the template's category, whose
page shell offers it: lane T's write_note stage stores the draft (NOTE_MODE replay, the answer stored under the sha256 of
the request the stage itself builds for that practice); lane A's detail read; the shipped page's own code
(tests/frontend/dictation_review_driver.cjs) draws the review and builds every request the doctor's clicks send - each
open part acted on, an [Edit] of a typed field, the Sign; lane N's checks and sign; lane R's note document, renderings
and, for every template but the letter, hand-off into CPT Studio; lane F's note-file store; lane A's two downloads.
tests.test_dictation_sign_path.SignPathTests holds each walk to the same claims (its own two GI walks are not repeated
here):
- the page draws exactly the review payload's lines; joined by LF they are the shown text, whose sha256 the page's Sign
  carries and the signature stores (N12); the header's clinician line is the template's own label;
- the signed text is the shown text less its two identity lines, then a line end and lane R's signature line; for a
  coded template the coded document is the signed text with the signature's sha256 (N13); for the letter nothing is
  handed off (no link, no encounter) and the signed screen says it is not sent for coding;
- both files are the stored files, the Word file's paragraphs and the PDF's text the signed lines;
- what is refused writes nothing: a Sign while parts are open, another doctor's read or Sign, a stale Sign.
Each walk also holds that the template is the one the practice's category is offered, that every dictated segment's
words print in its section as dictated, and that nothing the doctor did not dictate or choose prints in a section.
Synthetic data only.
"""
import itertools
import json
import re
import shutil
import tempfile
from collections import Counter
from unittest import mock

from django.test import override_settings

from dictation import library
from dictation.note import replay_answers
from studio import models as house
from tests import dictation_support as ds
from tests import dictation_template_fixtures as fixtures
from tests import test_dictation_sign_path as sign_path

# D558's two categories, named as provisioning names them (provision.SPECIALTIES on its own branch); this branch's
# provisioning knows the first three, so a test practice of the last two gets its category made here.
D558 = {'vascular-surgery-vein': 'Vascular surgery (vein)', 'bariatrics-weight-loss': 'Bariatrics (weight loss)'}
_counter = itertools.count(1)


def category(slug):
    try:
        return ds.category(slug)
    except KeyError:
        found, _ = house.Category.objects.get_or_create(slug=slug, defaults={'name': D558[slug],
                                                                              'profiles_version': 'fable-coding@1'})
        return found


def practice(slug):
    """A synthetic practice of the category ``slug``, Dictation switched on for it (tests.dictation_support.practice's
    shape, for every category)."""
    workspace = house.Workspace.objects.create(name=f'Synthetic {slug} practice {next(_counter)}',
                                               category=category(slug))
    ds.set_access(workspace, True)
    return workspace


@override_settings(DICTATION='on', NOTE_MODE='replay', SYNTHETIC_ONLY=True, FILES_ENCRYPTION='off', FILES_KEK_FILE='',
                   STORAGES=sign_path.PLAIN_STATIC)
class TemplateSignTests(sign_path.SignPathTests):
    # the two GI walks are the sign path module's own; this class runs one walk per D562 template (below)
    test_a_replayed_colonoscopy_is_signed_shown_coded_and_printed_byte_for_byte = None
    test_a_replayed_upper_endoscopy_signs_v1_d_26s_line_from_lane_ts_template = None

    def setUp(self):
        self.node = shutil.which('node')
        if self.node is None:
            self.skipTest('node is not installed; the page code that draws the review and builds its requests needs it')
        replay, state = tempfile.TemporaryDirectory(), tempfile.TemporaryDirectory()
        self.addCleanup(replay.cleanup)
        self.addCleanup(state.cleanup)
        self.replay_dir = replay.name
        settings_override = override_settings(NOTE_REPLAY_DIR=replay.name, STATE_DIR=state.name)
        settings_override.enable()
        self.addCleanup(settings_override.disable)

    def enter(self, name):
        """The practice of fixture ``name``'s category, its doctor signed in, the page shell he is served, and the
        fixture's answer stored for the request the stage will build in that practice."""
        fixed = fixtures.FIXTURES[name]
        with mock.patch.dict(replay_answers.FIXED, {name: fixed}):
            replay_answers.store(name, self.replay_dir)
        self.practice = practice(fixed.category)
        self.user, self.membership = ds.reviewer(self.practice, name_to_print=sign_path.NAME)
        self.client.force_login(self.user)
        page = self.client.get('/dictation/')
        self.assertEqual(page.status_code, 200)
        body = sign_path._Body()
        body.feed(page.content.decode('utf-8'))
        self.dataset = body.dataset
        return fixed

    def walk_template(self, name):
        fixed = self.enter(name)
        template = library.load(*fixed.template)
        offered = [(item['id'], item['version']) for item in json.loads(self.dataset['templatesJson'])]
        self.assertEqual(offered, list(library.offered(fixed.category)), 'the shell offers the category\'s list')
        self.assertIn(fixed.template, offered)
        with mock.patch.dict(replay_answers.FIXED, {name: fixed}):
            dictation, template, detail, page, body, answer = self.walk(name)
        self.assertShownSignedCodedPrinted(dictation, template, detail, page, body, answer,
                                           coded=template.goes_to_coding)
        self.assertDictatedWordsPrintedInTheirSections(fixed, template, detail)
        return dictation, template, detail

    def assertDictatedWordsPrintedInTheirSections(self, fixed, template, detail):
        """Each dictated sentence prints in its own section as dictated (N3: a capital first letter); and nothing in a
        section is a word the doctor did not dictate there or choose: every printed word of a section, less the
        doctor's typed answer, his fixed answer lines (the template's own labels) and "Not documented.", is one of the
        words he dictated in that section or an identifier he put back."""
        by_section = {}
        for line in detail['review']['lines']:
            if line['kind'] in ('sentence', 'fixed'):
                by_section.setdefault(line['section'], []).append(line['text'])
        sentences = {section['section']: [sentence['text'] for item in section['items'] for sentence in item['sentences']]
                     for section in fixed.answer['sections']}
        for key, texts in sentences.items():
            printed = ' '.join(by_section.get(key, ()))
            for words in texts:
                with self.subTest(section=key, sentence=words):
                    self.assertIn(words[0].upper() + words[1:], printed)

        def keys(text):
            return [word.lower().strip('.,;:?!') for word in text.split() if word.strip('.,;:?!')]

        put_back = Counter(key for entry in fixed.answer['set_aside'] if entry['why'] == 'identifier'
                           for key in keys(entry['words']))
        labels = {fact.label for fact in template.facts}
        for key, texts in by_section.items():
            allowed = Counter(word for text in sentences.get(key, ()) for word in keys(text)) + put_back
            printed = Counter()
            for text in texts:
                body = re.sub(r'^[0-9]+\. ', '', text.lstrip(' '))
                if body == 'Not documented.' or (body.endswith((': not done.', ': not applicable.'))
                                                 and body.rsplit(':', 1)[0] in labels):
                    continue
                printed.update(keys(body.replace(sign_path.TYPED, '')))
            with self.subTest(section=key):
                self.assertEqual(printed - allowed, Counter(), f'words printed in {key} that were not dictated there')


def _walk_test(name):
    def test(self):
        self.walk_template(name)
    test.__doc__ = f'{name}: replayed, reviewed and signed through the real lanes, byte for byte.'
    return test


for _name in fixtures.FIXTURES:
    setattr(TemplateSignTests, f'test_{_name.replace(".", "_")}_is_signed_shown_and_printed_byte_for_byte',
            _walk_test(_name))
