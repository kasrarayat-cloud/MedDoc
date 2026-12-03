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
        '977d1bfd82317c5089d0da053ba3d4508b19c7fbb750ce61829b80386ce00901',
        'cdd8aaf5efc8c45baf74f4f9210cf7a4ff6958a6a9f659ee175c93a23e5a6688', '2026-12-03'),
    'general.follow_up@1': ('general/general.follow_up@1.json',
        '449262260cdee645bc4f92e64135469874fe6f428e385b2408f64df30b22912f',
        '39571513e2f3b6e7e9c102f6d9ea1eacb0b76990c2d5b3e3987b50314657582d', '2026-12-03'),
    'general.procedure@1': ('general/general.procedure@1.json',
        '5bc195e8825aba15cd33926f5e9f979a2dafb1aab50e5af850b37dbd8737ac1d',
        '002f9ac526f29a919e1a6034e3f02da12e244da0070ded115c3390e6382c0c0d', '2026-12-03'),
    'general.postoperative@1': ('general/general.postoperative@1.json',
        '5c5560d2625f6abecb36ceac0be4685060cefe82bbb5f59f20a1209188429f9e',
        '7e1da06f2c9291f3fbc7d4bc7e5434fda7e09b1f66c83f29a43797d22dcd27e0', '2026-12-03'),
    'general.letter@1': ('general/general.letter@1.json',
        '733970d06cacdf2c430ce062823a7deae252a4c468710f5e42619f1807c75e9a',
        '8576418ef0ab8f24dd4e7fd015dbdc599f6e11292e335316ccc0cb6c74eb2ba4', '2026-12-03'),
    'neuro.lumbar_spine@1': ('neurosurgery/neuro.lumbar_spine@1.json',
        '1af8ce89f2d99f2bb081fb3bc2a31afb671ab7a14a2d6a52322e409c66e864a3',
        'c689ff183c7eced9e7c3fefc0b144eccb93ee7d7e232e38b3cb44875953d6e76', '2026-12-03'),
    'neuro.acdf@1': ('neurosurgery/neuro.acdf@1.json',
        'feff915f510ffb7a4d23e90bb0acd82463abeee323df24943d4cbb856d3548ab',
        '71b8e4237ad601cfc23a04991bc3b233b42e63f6bd39b3cd6dde8090043dc02d', '2026-12-03'),
    'neuro.cranial@1': ('neurosurgery/neuro.cranial@1.json',
        '46ff3c5c98184656788c7a1c0d1c18b6d5f9be06e58f7965da938ca76d66a424',
        'c73dad95039f207ccf9e98867d48bbe2b9f9fb4ecc980b8a08171191a0d95d1f', '2026-12-03'),
    'neuro.office_visit@1': ('neurosurgery/neuro.office_visit@1.json',
        '022d06c8adec3591f1fb52eb67bf12cd9c1f0d59af9e5f2829ef2621b2d3155d',
        '9f8535ae5b95ed26144981193f0fa272e6550f36f1607b4a251f6972433f000c', '2026-12-03'),
    'ortho.arthroscopy@1': ('orthopedic-surgery/ortho.arthroscopy@1.json',
        'a8b0685af6146844610ba6aaaffadcd2733bae1748d87d9a4e3c6ed90cdb5233',
        'dd1741d8d5b7d755f5d28c70818592b6bf49b7c980a6deb3fb2276dba85b3ed6', '2026-12-03'),
    'ortho.arthroplasty@1': ('orthopedic-surgery/ortho.arthroplasty@1.json',
        '9d2b65714f4d8f337eaff5612586d26e91c8a0a0986f9570d80e894a70919906',
        'c98db47257cb914933a62149c55c5071d7decd8e1bc7098cf46e9f9dfa692078', '2026-12-03'),
    'ortho.fracture_fixation@1': ('orthopedic-surgery/ortho.fracture_fixation@1.json',
        'd656766e7b13868279c2b9911bfac9057d6dbb772cf54aee6f8808bab255b1ad',
        '9751f0e51a57c1bcfb8a5306b68f13b35b6eed820d0869c37c29ed92bb294847', '2026-12-03'),
    'ortho.joint_injection@1': ('orthopedic-surgery/ortho.joint_injection@1.json',
        'a9ddadb3c75fba00a50400da8dcaeb792a637a958012a468016c00842db728ab',
        '3e61fb7e9fa8270d5d2f3c859bf637d0df8391443fc3a755841748d32c5a2627', '2026-12-03'),
    'ortho.office_visit@1': ('orthopedic-surgery/ortho.office_visit@1.json',
        '160e210ba107588e8b2b435b604db580fa33869f6673b38125657b6ba697f813',
        '1dac4e71b0b6e4c8ee9690579f4357218a33d06377a4d4b53be4229fd8c90721', '2026-12-03'),
    'vein.consultation@1': ('vascular-surgery-vein/vein.consultation@1.json',
        '0ed3f4a9fd17cc23a5883cd74bf4216de0370e3e14355db75cba57288455f986',
        '74e2dd1beacaf0d14bdbd3c3bc63d3b2a2094f7b660766fc937c1538dd3ef824', '2026-12-03'),
    'vein.duplex@1': ('vascular-surgery-vein/vein.duplex@1.json',
        '9471b23295bd809857cd28699390ea943b876effa10b52a05079ddc9ccbd3a39',
        '5df87ec9341a89094ff66d934ca2bdcc2102d63a835f5e3b367d0abefa6f1a8e', '2026-12-03'),
    'vein.thermal_ablation@1': ('vascular-surgery-vein/vein.thermal_ablation@1.json',
        '783995bb74d94dfa465d8953522e6afdce8966e4be274ecd40de5bbbc5e05660',
        '89c09c82ebfee31a4945836f9278fe39c92200cbcb829343c4d52a15bba4535f', '2026-12-03'),
    'vein.nonthermal_ablation@1': ('vascular-surgery-vein/vein.nonthermal_ablation@1.json',
        '4ba3ad3a0a4badc5f3d532f3bdcab67a1d8ac804bc127896a23573c504267983',
        '229c6179a0da6f6c2a788b066b6470508bcaa8c178476f1ff7366290c70802bc', '2026-12-03'),
    'vein.sclerotherapy@1': ('vascular-surgery-vein/vein.sclerotherapy@1.json',
        '4c89d89d05401fd945d1c81b82a8db77271f64cf9c137d03b10ad0a960d25adc',
        '7ec923fdba6b44b11a5b68b832a1bfeadc2f31d8353d15e6bbbd735b0f541b39', '2026-12-03'),
    'vein.phlebectomy@1': ('vascular-surgery-vein/vein.phlebectomy@1.json',
        '050b7dc812bcd0373c5be704823ac93e221f654da49517ceda48e6db41697fff',
        '2de78de7d1c599ba5c192e207e0e899e05efb6ba88a6f3b3ded27f9ffe7e4945', '2026-12-03'),
    'bariatric.weight_management@1': ('bariatrics-weight-loss/bariatric.weight_management@1.json',
        '155d91e8be5ac7725d0fb026d8ac984b5be598d424349e16653a43029bfc67e4',
        '2ee7fee498cb457d599fd2683f034232e090ee79944e9aac775b7f2abe7b0008', '2026-12-03'),
    'bariatric.endoscopic_sleeve@1': ('bariatrics-weight-loss/bariatric.endoscopic_sleeve@1.json',
        '9cbe83255a44a9420b8f2c88ead050555bd341fb5873104450b85f5484432f4d',
        '2ad9cdc38ad0b111fa0ee99911ceb016848b2ba53f1d6d7c73145492565a70e5', '2026-12-03'),
    'bariatric.sleeve_gastrectomy@1': ('bariatrics-weight-loss/bariatric.sleeve_gastrectomy@1.json',
        '26bd59f0281c7dec45f83375c2aa13c0d666a7d6169f4ba64d738a67b061953f',
        'ec7ff9b589798fd1119e4f307f9299fa8dfed37374c79f55c600cf272e30ebde', '2026-12-03'),
    'bariatric.gastric_bypass@1': ('bariatrics-weight-loss/bariatric.gastric_bypass@1.json',
        '35381f3f1e898b2d79d1b93e01051364143e688e90f21e99a02e907e5ba1aaf5',
        'cfacff34c8c86741fbe9f948b6f0b036853977db8c8604248756f850d871e47b', '2026-12-03'),
    'bariatric.follow_up@1': ('bariatrics-weight-loss/bariatric.follow_up@1.json',
        '03d41161607199393acab325e265c814d8b79fd489c8861435d17e725a110ec3',
        'd264b685e4d459854c378ee201ce1af5123caa634f38b16b3fe5eacddbd60474', '2026-12-03'),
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
