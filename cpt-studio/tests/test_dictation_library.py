"""Dictation's template library (lane T, T1; DS-27 as revision 5 shrinks it; D-DB-18; V1-D-1, -2, -3, -8, -21, -25, -26).

Each test names the bad shape it fails on: a template carrying logic or a default (an unknown key), a code-shaped token,
a v1.1 feature (tidy, by_organ, alt_titles, fixed_text, a part field, a letter), a typed field outside the Dictate
screen's six, a released file edited in place, a ledger row changed, and anything Dictation's library loads or checks at
import (D-DB-18: no Django system check; a broken file fails here, in CI, and inside Dictation at first use).

The pinned rows (RELEASED) are the released files' identities. A failure there is the alarm working: a released file is
never edited (SPEC 3.7, D4 R9), so a changed template is a new version with its own row, never a re-pin of these.
"""
from __future__ import annotations

import copy
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.core import checks
from django.core.management import call_command
from django.test import SimpleTestCase

from dictation import library
from tests import dictation_support as ds

# The released templates (LEDGER.json): the sha256 of each one's canonical JSON, of its file's bytes, and its date.
RELEASED = {
    'gi.colonoscopy@1': ('gastroenterology/gi.colonoscopy@1.json',
                         '808ea00db9409be2bb6abf765a44e8ecb9add6028b3784acf53840209c7ffa52',
                         '76f3550c955713b70dde825c5c887376279f633f899f075ccd44d2f745cfaa46', '2026-11-28'),
    'gi.egd@1': ('gastroenterology/gi.egd@1.json',
                 '7927bd7dfe11dd26283a8792d6f8e2d13d8530e7e812d6cc31da159a08dcef0f',
                 '4f050e0f23155cb1b71492d5ee8a8480f47ea6aa41d5301d1290023d4c710a10', '2026-11-28'),
    # D562's templates for every category (templates/TEMPLATES.md), format @2; gastroenterology's two rows above unchanged
    'general.consultation@1': ('general/general.consultation@1.json',
        '71d158893156477d10da8066ad5627b1e5e41f34efd6449509a39aa9473bc90d',
        '431a74b40a1ebdc79dc5d484625073284c400ece59896dde0563e5f3bbb0056d', '2026-12-03'),
    'general.follow_up@1': ('general/general.follow_up@1.json',
        '075860b0ecc80e63a8c7ef2869538c9639e3b9099ee1d7fd6674761eebea41db',
        '8c6a02abe77b39207b1ed5b01b696de69e6ea31b1ed6b21914e6a411e7ea17c2', '2026-12-03'),
    'general.procedure@1': ('general/general.procedure@1.json',
        '07c1f34e64d817d803e2d077efaf233edf30de961c5650d42e0ee3b9a1064bfd',
        '0e3f53e08265cafff070c801f321ea0bfdbe7b8a4839024670ede8df264f0f9a', '2026-12-03'),
    'general.postoperative@1': ('general/general.postoperative@1.json',
        '5152437f5f567a24c771550e00c2ea2c978f81dea2dca0dec9be13193503261f',
        '4436ad1e95961284d5db40dff716c09eeb57365d793f756a75d311e7df1849c6', '2026-12-03'),
    'general.letter@1': ('general/general.letter@1.json',
        '176bc02f5aa235d407a9ab2404b257929995d5c18885278c2f0bd4e6e9ebbd1f',
        '592654b2ef80c1a63fc9dfd560a5e2be6002b8981da41e99bb3b352e68d2eb7b', '2026-12-03'),
    'neuro.lumbar_spine@1': ('neurosurgery/neuro.lumbar_spine@1.json',
        '91c357b44a53495a27a35488c95e66afcb63de60a4876a30418727d1c93830bd',
        '88e116a7bc7434e6bb0e6dd424f2ca86c1602b63538b112fca630b3daa7549ae', '2026-12-03'),
    'neuro.acdf@1': ('neurosurgery/neuro.acdf@1.json',
        '8c5613955b060e8acb950006a5f9e6ed65ed5f219d55b392904128adb788b63f',
        '05602b19abc38d621e44b4199575befdb1e11afd7224b9b6b169af53661efd28', '2026-12-03'),
    'neuro.cranial@1': ('neurosurgery/neuro.cranial@1.json',
        '7a6512a6ed7900d45225bb5a4b1fe73eb97f3fc41c839a5bf7b35f370029719e',
        'ca5526e1a67ffb3df3ca6d45890b85e1656747c071da918ff104304ec7e90934', '2026-12-03'),
    'neuro.office_visit@1': ('neurosurgery/neuro.office_visit@1.json',
        'eb3768aa349d5efe3ec831cb0451b9f224234587f421db949d212f96cbc71f9c',
        '7438e707fc3ce34ab5c5d81572d0f339924ccc937dfd9c36bbaec07910eb7919', '2026-12-03'),
    'ortho.arthroscopy@1': ('orthopedic-surgery/ortho.arthroscopy@1.json',
        'd3a169bbd5a74a62e8a249f761193b67d1b08f1437bf78d235e67fc13fd8c2d3',
        '3564a64b37ed1c20c88da2f8094a69a4e0be341ef5ca03a89307da466fce13c6', '2026-12-03'),
    'ortho.arthroplasty@1': ('orthopedic-surgery/ortho.arthroplasty@1.json',
        '11cbe3eba5607d205a0c5b9417b9348edd4a1dce96521e8464704ca7846d0457',
        '1d9cd774dc48deb5702e5559ae81619fc9311d8be2977379391445ee848a9dc8', '2026-12-03'),
    'ortho.fracture_fixation@1': ('orthopedic-surgery/ortho.fracture_fixation@1.json',
        '49b8ab1f0afa8d4f7ffd2e96ba8df2c70ea9ae711abb3f6c2f0fc9767ae20305',
        '18cde2d57bbd72a194879b5dc7bbfadc04dc29bf9d14d07f6db2741bbc13f7af', '2026-12-03'),
    'ortho.joint_injection@1': ('orthopedic-surgery/ortho.joint_injection@1.json',
        '1e9ddff995276e0f21c2a32954e19e77a21e71749eed93c3b7f20f70413fd979',
        '00640d25b0994e66a9782db953b34fd1c593eeff55ab381446ffc0d5374a9435', '2026-12-03'),
    'ortho.office_visit@1': ('orthopedic-surgery/ortho.office_visit@1.json',
        '7f811fa8bcb3da870b1a1270a3500d64737cfc8b5ab8be8a5626925f9d1cfc51',
        '1d7149e9055ad5b415baa7bf102c68b0d830455ce371000d3d90a968c3345946', '2026-12-03'),
    'vein.consultation@1': ('vascular-surgery-vein/vein.consultation@1.json',
        'd4f611954f425d6043b27e6d5571e5bd5ca118812e6a397d0ee2b332a17c4203',
        '21640deb8e1d4f5012f1172ffd14c57349cf5aeb7ec88dae21d963c562fa166a', '2026-12-03'),
    'vein.duplex@1': ('vascular-surgery-vein/vein.duplex@1.json',
        '3700598b5a72510e5bbc27479738da8982c8eabe6b812c64bef277896434c991',
        '10ca0156fd043d656e12946c0964814e603d1d92844532a735a05ae4599f4ea2', '2026-12-03'),
    'vein.thermal_ablation@1': ('vascular-surgery-vein/vein.thermal_ablation@1.json',
        '6285a5094310ce6281a79f5b54a7d4d83b6438752350c90319d892a62e2f6581',
        '87fa5741a5d12561213924b01f0608c5a197840ee721434ade9e1eacb661406c', '2026-12-03'),
    'vein.nonthermal_ablation@1': ('vascular-surgery-vein/vein.nonthermal_ablation@1.json',
        'ba17a466275dcb5c89065c38a1facec33f498ab35e3619b2219e7ed0803d6b48',
        '1f48b1905e9731491393c0a2b2eb89f6ef82a9bfb3d3dac72919bd7e94dcef9e', '2026-12-03'),
    'vein.sclerotherapy@1': ('vascular-surgery-vein/vein.sclerotherapy@1.json',
        'ba287564b81e91299a69749ee8b90dd60306651ed842c1f35ee41b137de2a800',
        'e0d91ce81f1cb591f5549d3665e04e9bc0c5e7c85c8682f8b526cb44e2d6d7be', '2026-12-03'),
    'vein.phlebectomy@1': ('vascular-surgery-vein/vein.phlebectomy@1.json',
        '788693e1010b262aa27d1cbed87d5a61934ee62dd7bd13012b50b543ea1b7ecc',
        '6089ba59cb18664f678eb6bb52af4e8b1e4875eae34f49fa6c40caeedc7a3960', '2026-12-03'),
    'bariatric.weight_management@1': ('bariatrics-weight-loss/bariatric.weight_management@1.json',
        'c86532c648761e6036d8872468afb48fb4440ad3e92d1686014a5164f3da001d',
        'd6e1b96553278cd1eb3bae5f0536826040dcf8aaf27b2fc9c402828081a1417c', '2026-12-03'),
    'bariatric.endoscopic_sleeve@1': ('bariatrics-weight-loss/bariatric.endoscopic_sleeve@1.json',
        '48022019c452b61cb466393984a727c83fbe7333b6e1bc104a151c8ba41af8bd',
        '1459858bf8d30c9adeedb12890d47fd0b2e8a76006828e6dea4d60e34bc9ad24', '2026-12-03'),
    'bariatric.sleeve_gastrectomy@1': ('bariatrics-weight-loss/bariatric.sleeve_gastrectomy@1.json',
        'c0862418925c5c35768bf218a214fa55c4112f5bc2ff89510512339d446f6e53',
        'e64870e34c1158d95a9f959cb7a8a00e7a8d388d46c0a0bfbadb19ef76a13182', '2026-12-03'),
    'bariatric.gastric_bypass@1': ('bariatrics-weight-loss/bariatric.gastric_bypass@1.json',
        '846d696e5d67f74c2e42042e5a17b04b8d8b89e9f84742e7a64dfca7ae7a49a3',
        'c4534dd2f1fc4f469c3d55dbd6fc87125c937b18a35ea80f3cfd51aeb52ea18b', '2026-12-03'),
    'bariatric.follow_up@1': ('bariatrics-weight-loss/bariatric.follow_up@1.json',
        '086275ffb7574ad1784866c7191c5a9478a49cf46bd42cc74ee09b47cb5b5ca2',
        '999c3bbc65c2e12e72ea117d2edb308ce8addc9d3ff79a8646937bd1c5f547e9', '2026-12-03'),
}
GI_TWO = (('gi.colonoscopy', 1), ('gi.egd', 1))
# Revision 5's words, verbatim: the Dictate screen's two lines (V1-D-21, V1-D-26 point 3), upper endoscopy's Findings
# cue (V1-D-8) and the fixed line of the third sedation-time answer, with the other procedure named (V1-D-26 point 1).
DICTATE_LINES = ('One procedure per dictation. Both in one session? Dictate each as its own note.',
                 'Two procedures in one session? Give the sedation times in one note only, and say so in the other.')
EGD_FINDINGS_CUE = 'Each finding: the organ and where, what, size, grade, what you did.'
OTHER_PROCEDURE = {'gi.colonoscopy': 'upper endoscopy', 'gi.egd': 'colonoscopy'}
FIVE_DIGITS = re.compile(r'(?<!\d)\d{5}(?!\d)')
LETTER_FOUR_DIGITS = re.compile(r'[^\W\d_]\d{4}(?!\d)')


def fresh():
    """A valid template's data (gi.colonoscopy@1), to break one rule at a time."""
    return copy.deepcopy(library.load('gi.colonoscopy', 1).as_data())


def gi_two():
    """Gastroenterology's own two templates (revision 5's V1-D-1), in their picker order."""
    return [library.load(template_id, version) for template_id, version in GI_TWO]


class LibraryCase(SimpleTestCase):
    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)

    def refused(self, data, fragment):
        with self.assertRaises(library.TemplateRefused) as caught:
            library.validate(data)
        self.assertIn(fragment, caught.exception.reason)
        return caught.exception.reason


class TheTwoTemplatesTests(LibraryCase):
    def test_both_templates_load_valid_in_picker_order_and_none_is_preselected(self):
        # a gastroenterology practice is offered its own two first, then the general set every category is (D562)
        enabled = library.enabled_templates('gastroenterology')
        general = [f'{template_id}@{version}' for template_id, version in library.GENERAL_SET]
        self.assertEqual([template.ref for template in enabled], ['gi.colonoscopy@1', 'gi.egd@1'] + general)
        self.assertEqual([template.title for template in enabled[:2]], ['Colonoscopy', 'Upper endoscopy'])
        for template in enabled:
            library.validate(template.as_data())  # the record's own data passes the validator again
            self.assertEqual(template.sha256, library.sha256_hex(library.canonical(template.as_data())))
        general_ids = [template_id for template_id, _ in library.GENERAL_SET]
        self.assertEqual([o.id for o in library.other_templates(enabled[0], 'gastroenterology')],
                         ['gi.egd'] + general_ids)
        self.assertEqual([o.id for o in library.other_templates(enabled[1], 'gastroenterology')],
                         ['gi.colonoscopy'] + general_ids)

    def test_every_section_is_exact_and_each_template_ends_with_additional_comments(self):
        for template in gi_two():
            with self.subTest(template=template.ref):
                self.assertEqual({section.mode for section in template.sections}, {'exact'})
                self.assertLessEqual({section.shape for section in template.sections}, {'paragraphs', 'numbered'})
                self.assertEqual(template.sections[-1].title, 'Additional comments')
                self.assertFalse(template.sections[-1].required)
                self.assertTrue(any(section.required for section in template.sections))
                self.assertEqual(template.section('findings').shape, 'numbered')
                self.assertEqual(template.section('specimens').shape, 'numbered')  # DS-D-17: no table sections

    def test_upper_endoscopy_findings_are_numbered_with_the_organ_cue(self):
        findings = library.load('gi.egd', 1).section('findings')
        self.assertEqual((findings.shape, findings.speak), ('numbered', EGD_FINDINGS_CUE))

    def test_both_carry_the_two_dictate_lines_and_the_fixed_lines_words(self):
        for template in gi_two():
            with self.subTest(template=template.ref):
                self.assertEqual(template.dictate_lines, DICTATE_LINES)
                other = OTHER_PROCEDURE[template.id]
                elsewhere = template.sedation_elsewhere
                self.assertEqual(elsewhere.fact, 'sedation_time')
                self.assertEqual(elsewhere.choice, f'My moderate sedation is documented in the {other} note of this '
                                                   f'session')
                self.assertEqual(elsewhere.line, f'Moderate sedation: documented in the {other} note of this session.')
                fact = template.fact(elsewhere.fact)
                self.assertEqual((fact.scope, fact.section), ('note', 'sedation'))
                # the sedation cues are D4's again (D4:311, :388; V1-D-26 point 3)
                self.assertIn('Who gave sedation; drugs and doses;', template.section('sedation').speak)

    def test_every_fact_has_a_label_and_only_an_applies_fact_may_be_not_applicable(self):
        for template in gi_two():
            for fact in template.facts:
                with self.subTest(template=template.ref, fact=fact.key):
                    self.assertTrue(fact.label.strip())
                    self.assertLessEqual(len(fact.label), 40)
                    self.assertTrue(fact.ask.strip())
                    self.assertEqual(fact.allows_not_applicable, bool(fact.applies))
                    self.assertIn(fact.section, {section.key for section in template.sections})
                    if fact.scope == 'finding':
                        self.assertEqual(template.section(fact.section).shape, 'numbered')
            applies = [fact.key for fact in template.facts if fact.allows_not_applicable]
            others = [fact.key for fact in template.facts if not fact.allows_not_applicable]
            self.assertTrue(applies and others, template.ref)  # both kinds exist, so the rule is exercised

    def test_the_typed_fields_are_exactly_the_dictate_screens_six(self):
        self.assertEqual(library.TYPED_FIELDS, tuple(ds.TYPED))  # lane F's factories name the same six
        for template in [library.load(ref.split('@')[0], int(ref.split('@')[1])) for ref in RELEASED]:
            self.assertEqual(template.typed_fields, library.TYPED_FIELDS)

    def test_no_code_shaped_token_anywhere_in_the_data(self):
        for row in RELEASED.values():
            text = (library.LIBRARY / row[0]).read_text(encoding='utf-8')
            with self.subTest(file=row[0]):
                self.assertEqual(FIVE_DIGITS.findall(text), [])
                self.assertEqual(LETTER_FOUR_DIGITS.findall(text), [])
                # and every string as JSON decodes it (a \\u escape cannot hide one)
                for found in _strings(json.loads(text)):
                    self.assertIsNone(FIVE_DIGITS.search(found), found)
                    self.assertIsNone(LETTER_FOUR_DIGITS.search(found), found)


def _strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield key
            yield from _strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _strings(item)


class TheLedgerTests(LibraryCase):
    def test_the_ledger_is_the_released_rows_and_every_file_has_one(self):
        ledger = library.read_ledger()
        self.assertEqual({ref: (row['file'], row['sha256'], row['file_sha256'], row['released'])
                          for ref, row in ledger.items()}, RELEASED)
        on_disk = sorted(str(path.relative_to(library.LIBRARY)) for path in library.LIBRARY.rglob('*.json')
                         if path.name != library.LEDGER_NAME)
        self.assertEqual(on_disk, sorted(row[0] for row in RELEASED.values()))
        offered = {pair for category in library.OFFERED for pair in library.offered(category)}
        self.assertEqual(sorted(offered), sorted((ref.split('@')[0], int(ref.split('@')[1])) for ref in RELEASED))
        for ref, (path, content_sha, file_sha, _) in RELEASED.items():
            raw = (library.LIBRARY / path).read_bytes()
            self.assertEqual(library.sha256_hex(raw), file_sha, ref)
            self.assertEqual(library.sha256_hex(library.canonical(json.loads(raw))), content_sha, ref)

    def copy_of_library(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name) / 'library'
        shutil.copytree(library.LIBRARY, root)
        return root

    def test_one_byte_changed_in_a_released_file_is_refused(self):
        name = RELEASED['gi.egd@1'][0]
        original = (library.LIBRARY / name).read_bytes()
        content_byte = original.index(b'Upper endoscopy')  # a letter of the title: the content changes
        layout_byte = original.index(b'\n  "id"')  # the newline before a key: only the layout changes
        for position, replacement in ((content_byte, b'u'), (layout_byte + 1, b'\t')):
            with self.subTest(position=position):
                root = self.copy_of_library()
                changed = original[:position] + replacement + original[position + 1:]
                self.assertNotEqual(changed, original)
                (root / name).write_bytes(changed)
                with self.assertRaises(library.TemplateRefused) as caught:
                    library.load_released('gi.egd', 1, root)
                self.assertIn('its bytes changed', caught.exception.reason)
        # the control: the unchanged copy loads
        self.assertEqual(library.load_released('gi.egd', 1, self.copy_of_library()).sha256, RELEASED['gi.egd@1'][1])

    def test_a_changed_file_with_its_file_hash_updated_is_still_refused_by_its_content_hash(self):
        root = self.copy_of_library()
        name = RELEASED['gi.egd@1'][0]
        data = json.loads((root / name).read_bytes())
        data['title'] = 'Upper endoscopy changed'
        raw = (json.dumps(data, indent=2, ensure_ascii=False) + '\n').encode('utf-8')
        (root / name).write_bytes(raw)
        ledger = json.loads((root / library.LEDGER_NAME).read_bytes())
        for row in ledger['released']:
            if row['template'] == 'gi.egd@1':
                row['file_sha256'] = library.sha256_hex(raw)
        (root / library.LEDGER_NAME).write_text(json.dumps(ledger, indent=2), encoding='utf-8')
        with self.assertRaises(library.TemplateRefused) as caught:
            library.load_released('gi.egd', 1, root)
        self.assertIn('is not the content that was released', caught.exception.reason)

    def test_a_ledger_row_that_goes_or_a_file_that_is_missing_is_refused(self):
        root = self.copy_of_library()
        ledger = json.loads((root / library.LEDGER_NAME).read_bytes())
        ledger['released'] = [row for row in ledger['released'] if row['template'] != 'gi.egd@1']
        (root / library.LEDGER_NAME).write_text(json.dumps(ledger), encoding='utf-8')
        with self.assertRaises(library.TemplateRefused) as caught:
            library.load_released('gi.egd', 1, root)
        self.assertIn('is not a released template', caught.exception.reason)
        root = self.copy_of_library()
        (root / RELEASED['gi.colonoscopy@1'][0]).unlink()
        with self.assertRaises(library.TemplateRefused) as caught:
            library.load_released('gi.colonoscopy', 1, root)
        self.assertIn('cannot be read', caught.exception.reason)

    def test_ledger_rows_of_the_wrong_shape_are_refused(self):
        good = json.loads((library.LIBRARY / library.LEDGER_NAME).read_bytes())
        cases = {
            'a path out of the library': ('file', '../gastroenterology/gi.egd@1.json', 'names a file'),
            'another file name': ('file', 'gastroenterology/gi.colonoscopy@1.json', 'names a file'),
            'a short sha256': ('sha256', 'abc', 'is not a sha256'),
            'an upper-case file sha256': ('file_sha256', 'A' * 64, 'is not a sha256'),
            'a date in words': ('released', '28 Nov 2026', 'is not a date'),
            'a version with a zero in front': ('template', 'gi.egd@01', 'does not name an id@version'),
        }
        for name, (key, value, fragment) in cases.items():
            with self.subTest(case=name):
                root = self.copy_of_library()
                ledger = copy.deepcopy(good)
                ledger['released'][1][key] = value
                (root / library.LEDGER_NAME).write_text(json.dumps(ledger), encoding='utf-8')
                with self.assertRaises(library.TemplateRefused) as caught:
                    library.read_ledger(root)
                self.assertIn(fragment, caught.exception.reason)
        root = self.copy_of_library()
        ledger = copy.deepcopy(good)
        ledger['released'].append(copy.deepcopy(ledger['released'][0]))
        (root / library.LEDGER_NAME).write_text(json.dumps(ledger), encoding='utf-8')
        with self.assertRaises(library.TemplateRefused) as caught:
            library.read_ledger(root)
        self.assertIn('twice', caught.exception.reason)


class TheValidatorRefusesTests(LibraryCase):
    """SPEC 3.7's list and revision 5's additions, one fixture per rule, each from a valid template."""

    def test_the_fixture_base_is_valid(self):
        library.validate(fresh())  # the control: every case below breaks exactly one rule of a valid template

    def test_an_unknown_key_anywhere_so_no_template_carries_logic_or_a_default(self):
        for where in ('template', 'section', 'fact', 'sedation_elsewhere'):
            with self.subTest(where=where):
                data = fresh()
                target = {'template': data, 'section': data['sections'][2], 'fact': data['facts'][3],
                          'sedation_elsewhere': data['sedation_elsewhere']}[where]
                target['default'] = 'none'
                self.refused(data, "unknown key 'default'")
        data = fresh()
        data['sections'][0]['when'] = 'screening'
        self.refused(data, "unknown key 'when'")

    def test_a_missing_key(self):
        for where, key in (('template', 'facts'), ('template', 'dictate_lines'), ('section', 'speak'),
                           ('fact', 'label'), ('fact', 'applies'), ('sedation_elsewhere', 'line')):
            with self.subTest(where=where, key=key):
                data = fresh()
                target = {'template': data, 'section': data['sections'][0], 'fact': data['facts'][0],
                          'sedation_elsewhere': data['sedation_elsewhere']}[where]
                del target[key]
                self.refused(data, f"lacks the key '{key}'")

    def test_revision_5s_v1_refusals(self):
        cases = {
            'kind letter': (lambda d: d.update(kind='letter'), 'kind letter: letters are not in v1'),
            'form letter': (lambda d: d.update(form='letter'), 'form letter: letters are not in v1'),
            'fixed_text': (lambda d: d.update(fixed_text={'closing': 'Yours'}), 'fixed_text belongs to letters'),
            'alt_titles': (lambda d: d['sections'][1].update(alt_titles=['Reason']), 'alt_titles are chosen titles'),
            'mode tidy': (lambda d: d['sections'][3].update(mode='tidy'), 'mode tidy: every v1 section is exact'),
            'by_organ': (lambda d: d['sections'][7].update(shape='by_organ'), 'shape by_organ'),
            'groups': (lambda d: d['sections'][7].update(groups=['esophagus']), 'organ groups belong to the by_organ'),
            'table': (lambda d: d['sections'][8].update(shape='table'), 'shape table: no table sections in v1'),
            'table_columns': (lambda d: d['sections'][8].update(table_columns=['Jar']), 'table sections are not in v1'),
            'parts': (lambda d: d.update(parts=['upper', 'lower']), 'the part field left v1'),
            'part': (lambda d: d['sections'][4].update(part='upper'), 'the part field left v1'),
            'composes': (lambda d: d.update(composes=['gi.egd']), 'never composed of other templates'),
            'a fact of kind letter': (lambda d: d['facts'][0].update(kind='letter'), 'kind letter: letters'),
        }
        for name, (change, fragment) in cases.items():
            with self.subTest(case=name):
                data = fresh()
                change(data)
                self.refused(data, fragment)

    def test_a_typed_field_outside_the_six_or_the_six_not_whole(self):
        for name in ('endoscopist', 'assistants', 'record_number', 'patient_name', 'Patient'):
            with self.subTest(field=name):
                data = fresh()
                data['typed_fields'].append(name)
                self.refused(data, 'a typed field outside the Dictate screen\'s six')
        data = fresh()
        data['typed_fields'].remove('insurance')
        self.refused(data, 'not exactly the Dictate screen\'s six')
        data = fresh()
        data['typed_fields'].reverse()
        self.refused(data, 'not exactly the Dictate screen\'s six')
        data = fresh()
        data['typed_fields'].append('patient')
        self.refused(data, 'not exactly the Dictate screen\'s six')

    def test_values_outside_their_sets(self):
        cases = {
            'specialty': (lambda d: d.update(specialty='cardiology'), 'specialty is'),
            'kind': (lambda d: d.update(kind='operation'), 'kind is'),
            'form': (lambda d: d.update(form='summary'), 'form is'),
            'shape': (lambda d: d['sections'][0].update(shape='bullets'), 'shape is'),
            'mode': (lambda d: d['sections'][0].update(mode='loose'), 'mode is'),
            'fact kind': (lambda d: d['facts'][0].update(kind='billing'), 'kind is'),
            'fact scope': (lambda d: d['facts'][0].update(scope='specimen'), 'scope is'),
            'schema': (lambda d: d.update(schema='dictation-template@3'), 'schema is not'),
            'id': (lambda d: d.update(id='Colonoscopy'), 'id is not of the form'),
            'version zero': (lambda d: d.update(version=0), 'version is not a whole number'),
            'version true': (lambda d: d.update(version=True), 'version is not a whole number'),
            'version text': (lambda d: d.update(version='1'), 'version is not a whole number'),
            'goes_to_coding false': (lambda d: d.update(goes_to_coding=False), 'goes_to_coding is not true'),
            'goes_to_coding one': (lambda d: d.update(goes_to_coding=1), 'goes_to_coding is not true'),
            'required as text': (lambda d: d['sections'][0].update(required='yes'), 'is not true or false'),
            'movable as a number': (lambda d: d['sections'][0].update(movable=0), 'is not true or false'),
            'no standards': (lambda d: d.update(standards=[]), 'standards are not a list'),
            'a standard twice': (lambda d: d['standards'].append('MST-3.0'), 'names one standard twice'),
            'a standard in lower case': (lambda d: d['standards'].append('mst-3.0'), 'is not a source id'),
            'one dictate line': (lambda d: d['dictate_lines'].pop(), 'dictate_lines are not 2 lines'),
            'three dictate lines': (lambda d: d['dictate_lines'].append('Another line.'), 'are not 2 lines'),
            'a dictate line twice': (lambda d: d.update(dictate_lines=[d['dictate_lines'][0]] * 2), 'repeat a line'),
        }
        for name, (change, fragment) in cases.items():
            with self.subTest(case=name):
                data = fresh()
                change(data)
                self.refused(data, fragment)

    def test_the_structure_rules(self):
        cases = {
            'two sections, one key': (lambda d: d['sections'][2].update(key='indication'), 'two sections have the key'),
            'two facts, one key': (lambda d: d['facts'][1].update(key='indication_type'), 'two facts have the key'),
            'a fact naming a missing section': (lambda d: d['facts'][0].update(section='pathology'),
                                                'names a section the template does not have'),
            'a finding fact outside a numbered section': (lambda d: d['facts'][10].update(section='technique'),
                                                          'a finding fact outside a numbered section'),
            'no required section': (lambda d: [s.update(required=False) for s in d['sections']],
                                    'has no required section'),
            'additional comments not last': (lambda d: d['sections'].insert(0, d['sections'].pop()),
                                             'does not end with an optional "Additional comments"'),
            'additional comments required': (lambda d: d['sections'][-1].update(required=True),
                                             'does not end with an optional "Additional comments"'),
            'additional comments renamed': (lambda d: d['sections'][-1].update(title='Other comments'),
                                            'does not end with an optional "Additional comments"'),
            'additional comments twice': (lambda d: d['sections'][0].update(title='Additional comments'),
                                          '"Additional comments" is not the last section alone'),
            'two sections, one title': (lambda d: d['sections'][2].update(title='Indication'),
                                        'two sections have one title'),
            'no sections': (lambda d: d.update(sections=[]), 'has no sections'),
            'a section key in capitals': (lambda d: d['sections'][2].update(key='Consent'), 'is not a key of lowercase'),
            'the sedation answer on a missing fact': (lambda d: d['sedation_elsewhere'].update(fact='sedation_minutes'),
                                                      'sedation_elsewhere names a fact the template does not have'),
            'the sedation answer on a finding fact': (lambda d: d['sedation_elsewhere'].update(fact='lesion_site'),
                                                      'sedation_elsewhere names a finding fact'),
            'the sedation choice equal to its line': (lambda d: d['sedation_elsewhere'].update(
                choice=d['sedation_elsewhere']['line']), 'choice and line are the same words'),
        }
        for name, (change, fragment) in cases.items():
            with self.subTest(case=name):
                data = fresh()
                change(data)
                self.refused(data, fragment)

    def test_text_over_its_limit(self):
        for where, key, limit in (('template', 'title', 40), ('template', 'print_title', 60),
                                  ('section', 'title', 60), ('section', 'speak', 120), ('section', 'instruct', 600),
                                  ('fact', 'ask', 160), ('fact', 'label', 40), ('fact', 'why', 200),
                                  ('fact', 'applies', 200), ('sedation_elsewhere', 'choice', 160),
                                  ('sedation_elsewhere', 'line', 160)):
            with self.subTest(where=where, key=key):
                data = fresh()
                target = {'template': data, 'section': data['sections'][0], 'fact': data['facts'][0],
                          'sedation_elsewhere': data['sedation_elsewhere']}[where]
                target[key] = 'a' * limit
                library.validate(data)  # the control: at its limit, accepted
                target[key] = 'a' * (limit + 1)
                self.refused(data, f'longer than {limit} characters')
        data = fresh()
        data['dictate_lines'][0] = 'a' * 161
        self.refused(data, 'longer than 160 characters')

    def test_text_not_nfc_or_holding_a_character_no_print_can_show(self):
        decomposed = unicodedata.normalize('NFD', 'Café')
        self.assertNotEqual(decomposed, 'Café')
        cases = {'not NFC': (decomposed, 'not NFC'), 'a bell': ('Pro\x07cedure', 'U+0007'),
                 'a right-to-left override': ('Pro‮cedure', 'U+202E'),
                 'a zero-width space': ('Pro​cedure', 'U+200B'), 'a soft hyphen': ('Pro­cedure', 'U+00AD'),
                 'a line separator': ('Pro cedure', 'U+2028'), 'a line break': ('Pro\ncedure', 'U+000A'),
                 'a tab': ('Pro\tcedure', 'U+0009'), 'a no-break space': ('Pro cedure', 'U+00A0'),
                 'the field separator': ('Pro | cedure', "the character '|'"),
                 'white space at an end': (' Procedure', 'starts or ends with white space'),
                 'two spaces': ('Pro  cedure', 'two spaces in a row'), 'empty': ('', 'is empty')}
        for name, (text, fragment) in cases.items():
            with self.subTest(case=name):
                data = fresh()
                data['sections'][0]['title'] = text
                self.refused(data, fragment)
        data = fresh()
        data['facts'][0]['label'] = ''
        self.refused(data, 'is empty')
        data = fresh()
        data['facts'][0]['applies'] = ''
        library.validate(data)  # an empty applies text is "none", not a refusal

    def test_a_code_shape_anywhere(self):
        cases = {'a CPT code in an instruction': ('instruct', 'Remove polyps by snare (45385).'),
                 'a HCPCS code in a cue': ('speak', 'Screening, as G0105.'),
                 'a code in other numerals': ('speak', 'Code ４５３８５ here.'),
                 'a code in Arabic-Indic digits': ('instruct', 'Code ٤٥٣٨٥ here.')}
        for name, (key, text) in cases.items():
            with self.subTest(case=name):
                data = fresh()
                data['sections'][1][key] = unicodedata.normalize('NFC', text)
                self.refused(data, 'a code shape')
        data = fresh()
        data['facts'][2]['ask'] = 'Was it code G0121?'
        self.refused(data, 'a letter followed by four digits')
        data = fresh()
        data['facts'][2]['why'] = 'Six digits 123456 and four 2024 are not code shapes.'
        library.validate(data)  # the control: neither shape

    def test_the_file_rules(self):
        good = (library.LIBRARY / RELEASED['gi.egd@1'][0]).read_bytes()
        cases = {
            'a byte-order mark': (b'\xef\xbb\xbf' + good, 'byte-order mark'),
            'a carriage return': (good.replace(b'\n', b'\r\n', 1), 'carriage return'),
            'not UTF-8': (good.replace(b'Upper', b'Upp\xe9r', 1), 'not UTF-8'),
            'not JSON': (good[:-3], 'not JSON'),
            'a repeated key': (good.replace(b'{\n  "schema"', b'{\n  "title": "Again",\n  "schema"', 1),
                               "appears twice"),
            'NaN': (good.replace(b'"version": 1', b'"version": NaN', 1), 'NaN is not a JSON value'),
            'a fractional version': (good.replace(b'"version": 1', b'"version": 1.0', 1), 'no fractional number'),
            'a five-digit number': (good.replace(b'"version": 1', b'"version": 45385', 1), 'a code shape'),
            'too large': (good + b' ' * library.MAX_FILE_BYTES, 'larger than a template may be'),
        }
        for name, (raw, fragment) in cases.items():
            with self.subTest(case=name):
                self.assertNotEqual(raw, good)
                with self.assertRaises(library.TemplateRefused) as caught:
                    library.parse(raw)
                self.assertIn(fragment, caught.exception.reason)
        library.parse(good, specialty='gastroenterology', file_name='gi.egd@1.json')  # the control
        with self.assertRaises(library.TemplateRefused) as caught:
            library.parse(good, file_name='gi.egd@2.json')
        self.assertIn('<id>@<version>.json', caught.exception.reason)


class InsideDictationOnlyTests(LibraryCase):
    """D-DB-18 and V1-D-11: nothing loaded or checked at import; a refusal stays inside Dictation."""

    def test_importing_the_library_reads_no_file_and_validates_nothing(self):
        # a fresh interpreter (this process imported the library long ago), where reading any file makes the import fail
        probe = (
            'import builtins, pathlib, sys\n'
            f'sys.path.insert(0, {str(settings.BASE_DIR)!r})\n'
            'def refuse(*args, **kwargs):\n'
            '    raise SystemExit("a file was read at import")\n'
            'pathlib.Path.read_bytes = pathlib.Path.read_text = pathlib.Path.open = builtins.open = refuse\n'
            'import dictation.library as library\n'
            'print("loaded", len(library._loaded))\n')
        done = subprocess.run([sys.executable, '-I', '-B', '-c', probe], capture_output=True, text=True, timeout=60)
        self.assertEqual((done.returncode, done.stdout.strip()), (0, 'loaded 0'), done.stderr)
        # the control: the same probe that reads a template at import fails
        failing = probe.replace('print(', 'library.load("gi.egd", 1); print(')
        done = subprocess.run([sys.executable, '-I', '-B', '-c', failing], capture_output=True, text=True, timeout=60)
        self.assertNotEqual(done.returncode, 0)
        self.assertEqual(library.load('gi.egd', 1).id, 'gi.egd')  # in this process it reads the file on first use

    def test_dictation_registers_no_system_check_and_a_broken_template_does_not_stop_check(self):
        dictation_checks = [check for check in checks.registry.registry.get_checks(include_deployment_checks=True)
                            if getattr(check, '__module__', '').startswith('dictation')]
        self.assertEqual(dictation_checks, [])
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        broken = Path(folder.name) / 'library'
        shutil.copytree(library.LIBRARY, broken)
        (broken / RELEASED['gi.egd@1'][0]).write_text('{"schema": "broken"}', encoding='utf-8')
        with mock.patch.object(library, 'LIBRARY', broken):
            call_command('check', verbosity=0)  # CPT Studio's own check runs to the end
            with self.assertRaises(library.TemplateUnavailable) as caught:
                library.load('gi.egd', 1)
            with self.assertRaises(library.TemplateUnavailable):
                library.enabled_templates('gastroenterology')  # no list with one template silently missing
        self.assertEqual(str(caught.exception), library.UNAVAILABLE)
        self.assertIn('its bytes changed', caught.exception.reason)

    def test_an_unknown_template_is_refused_with_the_sentence_and_no_template_text(self):
        for template_id, version in (('gi.flexsig', 1), ('gi.egd', 2), ('gi.egd', '1'), ('../gi.egd', 1)):
            with self.subTest(template=(template_id, version)):
                with self.assertRaises(library.TemplateUnavailable) as caught:
                    library.load(template_id, version)
                self.assertEqual(str(caught.exception), library.UNAVAILABLE)
        self.assertFalse(library.is_enabled('gi.flexsig', 1, 'gastroenterology'))
        self.assertTrue(library.is_enabled('gi.egd', 1, 'gastroenterology'))

    def test_a_loaded_template_is_validated_once_and_a_callers_copy_reaches_no_one(self):
        first = library.load('gi.colonoscopy', 1)
        self.assertIs(library.load('gi.colonoscopy', 1), first)
        data = first.as_data()
        data['sections'].clear()
        self.assertEqual(len(library.load('gi.colonoscopy', 1).as_data()['sections']), 14)
