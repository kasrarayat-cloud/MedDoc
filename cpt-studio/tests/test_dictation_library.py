"""Dictation's template library (lane T, T1; DS-27 as revision 5 shrinks it; D-DB-18; V1-D-1, -2, -3, -8, -21, -25, -26).

Each test names the bad shape it fails on: a template carrying logic or a default (an unknown key), a code-shaped token,
a v1.1 feature (tidy, by_organ, alt_titles, fixed_text, a part field, a letter), a typed field outside the Dictate
screen's six, a released file edited in place, a ledger row changed, and anything Dictation's library loads or checks at
import (D-DB-18: no Django system check; a broken file fails here, in CI, and inside Dictation at first use).

Format @4's table sections (the lead's D777; lane B's BUILD-PLAN 3.1), tested with a made-up @4 fixture
(tests/dictation_table_support.py): it loads with its columns; each rule of a table broken once is refused with its own
reason; and @1, @2 and @3 still refuse a table and its columns with DS-D-17's words. vein.duplex@3 (lane B's T9) is the
one released table template: its tables are BUILD-PLAN 3.2's, and it is offered in place of version 2.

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
from tests import dictation_table_support as tables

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
        'f42c0ea6f9a06ce5d7086371ff0cc8ff71b170017d49fc37eb02e23909952f60',
        '0b4d46f4bbacd8b72c179e82c7c48c0f90a5a29b00c44ae4813ae16386697ef0', '2026-12-03'),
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
        '46c5c896b080f16741ad0032af89e072a5b8112ff9fe71686ac9e71777853e77',
        '5d94db4ad5a80242fddae1451f43863eb57cf5618ab478427192b2ea310efea8', '2026-12-03'),
    'bariatric.endoscopic_sleeve@1': ('bariatrics-weight-loss/bariatric.endoscopic_sleeve@1.json',
        '9cbe83255a44a9420b8f2c88ead050555bd341fb5873104450b85f5484432f4d',
        '2ad9cdc38ad0b111fa0ee99911ceb016848b2ba53f1d6d7c73145492565a70e5', '2026-12-03'),
    'bariatric.sleeve_gastrectomy@1': ('bariatrics-weight-loss/bariatric.sleeve_gastrectomy@1.json',
        '26bd59f0281c7dec45f83375c2aa13c0d666a7d6169f4ba64d738a67b061953f',
        'ec7ff9b589798fd1119e4f307f9299fa8dfed37374c79f55c600cf272e30ebde', '2026-12-03'),
    'bariatric.gastric_bypass@1': ('bariatrics-weight-loss/bariatric.gastric_bypass@1.json',
        '31aaa0537fe89e2ff368c33ca8a8ebacd307fee061c7a067058a6a26c6f23875',
        'c5716d66a38eec550e124b922088e8c2e85e4ee942ab43ed9134d5cb20c7fbd4', '2026-12-03'),
    'bariatric.follow_up@1': ('bariatrics-weight-loss/bariatric.follow_up@1.json',
        '03d41161607199393acab325e265c814d8b79fd489c8861435d17e725a110ec3',
        'd264b685e4d459854c378ee201ce1af5123caa634f38b16b3fe5eacddbd60474', '2026-12-03'),
    # every template's version 2, format @3: the offline review's questions and one-click answers (FID2R-1, FID2R-2 of
    # round 2; laneINT2/REVIEW-REPAIR-2.md); version 1's rows above unchanged, released and offered no more
    'gi.colonoscopy@2': ('gastroenterology/gi.colonoscopy@2.json',
        'dd1328696ed92bc45fa2de541d3afe54dd1a68dd14e4998241e7e5c140473648',
        'e609ae771e78d5e1b5af496d1c2449f15e41667affe34219a86b38c78c37de6a', '2026-12-03'),
    'gi.egd@2': ('gastroenterology/gi.egd@2.json',
        '2fbb7399f9cb431c5ff996f129508650beaf4389f69df656d521633d0c37c492',
        '608019226f8e1cb4057c3a9231f2d315c5d54969b4de4b7b9adfd5deb3dc2135', '2026-12-03'),
    'general.consultation@2': ('general/general.consultation@2.json',
        '98400a2bc161814328ba28408b02a23f15620fdd34cac36d6cd447af3622e1b4',
        '634713a49df751c111ba92e1b933c14dda0f808d0b256fcf774d8e2e4974b61a', '2026-12-03'),
    'general.follow_up@2': ('general/general.follow_up@2.json',
        'f0b839dd45a0b5f54454cdfffc14404164b113cf66f434d22303a20e2ef7f914',
        'f5b0e106e6d618a368fef8bfc1f536555c803670a14a5bd0632610f0b1c52024', '2026-12-03'),
    'general.procedure@2': ('general/general.procedure@2.json',
        'b70da640692d40cb5d327edbd614da0f52b7c64738e5e740a7bf7fdfeb6ae24d',
        '21045ff0ca913508d3b2dc8aa568a15eaa192cb812247ef72f77180b5101c431', '2026-12-03'),
    'general.postoperative@2': ('general/general.postoperative@2.json',
        '5b62195f3d2446b7164bfe5f8ecd4a4149feee2ff074e3f0f01fd509d20cb69a',
        'fa8d9b4ff876600306f0ee155ee5c477a91d92146ff38d514ce935ad69a21402', '2026-12-03'),
    'general.letter@2': ('general/general.letter@2.json',
        '98d83a5ecfdcd6081ace18762672e833ddf4a8d1c814e8445d2e5f41d70e08f7',
        'ff2a4373afa97b41235f7a65c6e1d055719ebeb572eca8a21376603822045610', '2026-12-03'),
    'neuro.lumbar_spine@2': ('neurosurgery/neuro.lumbar_spine@2.json',
        '1c44111c6df4be7269054f5a2d02c7feb76d4f35b7ff58fae38b7937668a1782',
        '28327792c8761b4401becf346ce2788a28babab0d73fee6e27c78dc85285b79e', '2026-12-03'),
    'neuro.acdf@2': ('neurosurgery/neuro.acdf@2.json',
        '695cb765787bcef0ff7492a918d8f2fae88c8310ed2ae0211ba1b975d86c5c4f',
        '876f9547e27b3e59f8aba9738b4ecd70c824557be7cfd1d038475ace8bb179d0', '2026-12-03'),
    'neuro.cranial@2': ('neurosurgery/neuro.cranial@2.json',
        'e6be5ceb79e9380bacb537cbe80e8ce1afdf59759c030114f1e2f7fd7f590e9c',
        '1642a024510010fcf8a53744feabb01fb1ca1502d2a9fc0a1ebd27b05e489346', '2026-12-03'),
    'neuro.office_visit@2': ('neurosurgery/neuro.office_visit@2.json',
        'b1b80ac1498babc13fc666cff47851e90c6af8b29323f4f75d2e8584c0c57ddd',
        '9ad304ffe16614be249f0349f8633cdeac885803ee26f4b0bc9c4db1b46c56c5', '2026-12-03'),
    'ortho.arthroscopy@2': ('orthopedic-surgery/ortho.arthroscopy@2.json',
        'd3c16e48ae32088cc5f7d60105c4f1db4cd05663d6dde1c2bab93dcf701c35fb',
        'd0431dd9786f66582d873805cf12576927a6d5a4967f3d2265914fd8e4ab4f65', '2026-12-03'),
    'ortho.arthroplasty@2': ('orthopedic-surgery/ortho.arthroplasty@2.json',
        'bd03aabdd76afd4dd4e5c64658815088e9f30bfd25f93a89f51ab9172bff6616',
        '2bd3f8f6a852e4561485ed8a09de28068dfe79d05055edea7254f353d88226e0', '2026-12-03'),
    'ortho.fracture_fixation@2': ('orthopedic-surgery/ortho.fracture_fixation@2.json',
        '296331f43efee4c3571c0823020dff7506269a9ad1e45cd17b8faad6bd405e41',
        '2be44d0318ef603ba8fec582b2b18434a1f6ce3b7eb41d73ac6b1d523630373f', '2026-12-03'),
    'ortho.joint_injection@2': ('orthopedic-surgery/ortho.joint_injection@2.json',
        'fdda8d528b4cf8a718e9ffc96375f73b0e7d92dd384e16fc3bcec916320f49ed',
        '31306c5433b3893d862934b8d1e51180ede41c94e17d2f70d30ed37ef40e7a02', '2026-12-03'),
    'ortho.office_visit@2': ('orthopedic-surgery/ortho.office_visit@2.json',
        'cecc8b9dbbd19d34cc2dd8f5d2e5b03d6aeb7836f601bdc1c442e3770a1f1c2d',
        '63d7f4f0e30553bf1a4064e96a901309a5cbe6c61a014253ff9ffdee3870ca62', '2026-12-03'),
    'vein.consultation@2': ('vascular-surgery-vein/vein.consultation@2.json',
        '10bade05d21b675da73ed0e72e22a3427997d3a8bbfedc7500b65ba111f14e0e',
        '7477080eaabbc582abd2f16b5bcc9c530e9d48ab56e5635bc1071baa1006f58b', '2026-12-03'),
    'vein.duplex@2': ('vascular-surgery-vein/vein.duplex@2.json',
        '27420605401316b6416d8351ad208b82b125bdb813f81e6e79f9a735865757f5',
        '69c286bdb070baa8e4f88b1fc89108ac358f33fa5333c0649ddc2dea27b07620', '2026-12-03'),
    'vein.thermal_ablation@2': ('vascular-surgery-vein/vein.thermal_ablation@2.json',
        'bf40fb3e12cf4ee720f306b105ae7f6c4d1abbd69047afa33b02b8eb2bc12bf2',
        '9e73666eebe25e8bf576935b9df1021078150164c6756ba62c1b096f3e2d4c67', '2026-12-03'),
    'vein.nonthermal_ablation@2': ('vascular-surgery-vein/vein.nonthermal_ablation@2.json',
        'f494037d09f8427d8d9a1a7fcb83dde7395650e9bcd48bb0a758d6bfdaa438bf',
        '57237f6355c10c36c8cc23eb27b06d6b45719fdcf605a78d9147f4c911ab2eb1', '2026-12-03'),
    'vein.sclerotherapy@2': ('vascular-surgery-vein/vein.sclerotherapy@2.json',
        'b6be6698430daf89e183d0bd95c60577619b5e035d64a0ad7fa782ba45e1b516',
        'fc895a28067d05d1b98264878010b44ed7d744c6f0150bfdd1b18da319e56fae', '2026-12-03'),
    'vein.phlebectomy@2': ('vascular-surgery-vein/vein.phlebectomy@2.json',
        '82976d7733bde609a10432d92c9706eedebae0c7e4e342b122e649cee4f76d8c',
        'a1184c764fad8073fd6204d1b48c0c249709b12ab183a44e533474964258da73', '2026-12-03'),
    'bariatric.weight_management@2': ('bariatrics-weight-loss/bariatric.weight_management@2.json',
        '705577447bd02847e64e40346819fe6b497bfd3aff31fec6acfe8ee3f4834b08',
        '62aafd83a36b4994964dbaacfeb1dd861df771c538dce5d1218a7af8a2e8dc07', '2026-12-03'),
    'bariatric.endoscopic_sleeve@2': ('bariatrics-weight-loss/bariatric.endoscopic_sleeve@2.json',
        '6ab4e6b9cf052ae10c8d83b6447200566a4e35505e255cca4018a63d451af9e1',
        '7b381078018bd9c8b73974ed3df65391223f0c4c09347deae1c4517cb3ce9ff7', '2026-12-03'),
    'bariatric.sleeve_gastrectomy@2': ('bariatrics-weight-loss/bariatric.sleeve_gastrectomy@2.json',
        'bb4c6789a04e7b5ad74e823051a82b06d0fb7f0bb1607c98972e2bd3ca482d0f',
        '962e013b4ba5f4d1c53afff5afef2cff610caec91b21026e570b4a606619fa68', '2026-12-03'),
    'bariatric.gastric_bypass@2': ('bariatrics-weight-loss/bariatric.gastric_bypass@2.json',
        '4ae2558aabf04830b4370c16d632c6d2e233c4ebe3c27c8c33f53c27d012c3a8',
        'f2439596ca7492e2d047d8a8d389d69c217a9be727617baf018ffb261bbf11be', '2026-12-03'),
    'bariatric.follow_up@2': ('bariatrics-weight-loss/bariatric.follow_up@2.json',
        'c0b41188f9f3105ae2a5cdea17880975c14ad3a966ec194ab362233cd8e17559',
        'c402610b008b38d6aeb4acb7290801646e90e2840b467d42ad13a0ad662a10bd', '2026-12-03'),
    # lane B's B1, T9: vein.duplex's version 3, format @4 - Superficial veins and Perforator veins as tables (BUILD-PLAN
    # 3.2; the lead's D777), every other word of version 2 kept; version 2's row above unchanged, released and offered
    # no more
    'vein.duplex@3': ('vascular-surgery-vein/vein.duplex@3.json',
        '7e622fb0484c434ccdfe8e42ed63347848ef87cb044c85649162f272722d0cd5',
        '92ef3032b6b4c75e7a3a95391b98cdf58f028c43a262731d5852f90f6cf01d00', '2026-12-08'),
}
GI_TWO = (('gi.colonoscopy', 1), ('gi.egd', 1))  # revision 5's two, as released (their words are held below)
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
        self.assertEqual([template.ref for template in enabled], ['gi.colonoscopy@2', 'gi.egd@2'] + general)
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
        # each template's newest released version is offered - its version 2, vein.duplex's 3 (lane B's T9) - and no
        # older one: a released file is never edited, and a change is a version
        newest = {}
        for ref in RELEASED:
            template_id, version = ref.split('@')[0], int(ref.split('@')[1])
            newest[template_id] = max(version, newest.get(template_id, 0))
        self.assertEqual(sorted(offered), sorted(newest.items()))
        self.assertEqual({version for template_id, version in offered if template_id != 'vein.duplex'}, {2})
        self.assertIn(('vein.duplex', 3), offered)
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
            'schema': (lambda d: d.update(schema='dictation-template@5'), 'schema is not'),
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
        (broken / RELEASED['gi.egd@2'][0]).write_text('{"schema": "broken"}', encoding='utf-8')
        with mock.patch.object(library, 'LIBRARY', broken):
            call_command('check', verbosity=0)  # CPT Studio's own check runs to the end
            with self.assertRaises(library.TemplateUnavailable) as caught:
                library.load('gi.egd', 2)
            with self.assertRaises(library.TemplateUnavailable):
                library.enabled_templates('gastroenterology')  # no list with one template silently missing
        self.assertEqual(str(caught.exception), library.UNAVAILABLE)
        self.assertIn('its bytes changed', caught.exception.reason)

    def test_an_unknown_template_is_refused_with_the_sentence_and_no_template_text(self):
        for template_id, version in (('gi.flexsig', 1), ('gi.egd', 3), ('gi.egd', '1'), ('../gi.egd', 1)):
            with self.subTest(template=(template_id, version)):
                with self.assertRaises(library.TemplateUnavailable) as caught:
                    library.load(template_id, version)
                self.assertEqual(str(caught.exception), library.UNAVAILABLE)
        self.assertFalse(library.is_enabled('gi.flexsig', 1, 'gastroenterology'))
        self.assertTrue(library.is_enabled('gi.egd', 2, 'gastroenterology'))
        self.assertFalse(library.is_enabled('gi.egd', 1, 'gastroenterology'))  # released, and offered no more

    def test_a_loaded_template_is_validated_once_and_a_callers_copy_reaches_no_one(self):
        first = library.load('gi.colonoscopy', 1)
        self.assertIs(library.load('gi.colonoscopy', 1), first)
        data = first.as_data()
        data['sections'].clear()
        self.assertEqual(len(library.load('gi.colonoscopy', 1).as_data()['sections']), 14)


class TheTableFormatTests(LibraryCase):
    """Format @4 (BUILD-PLAN 3.1; the lead's D777: DS-D-17 superseded for @4 only, a cell being a sentence): a template
    with table sections loads with its columns; each rule of a table broken once, from a valid @4 fixture, is refused
    with its own reason; and @1, @2 and @3 still refuse a table and its columns with DS-D-17's words."""

    def accepted(self, data):
        try:
            library.validate(data)
        except library.TemplateRefused as refused:
            self.fail(f'refused: {refused.reason}')

    def test_the_table_fixture_base_is_valid(self):
        self.accepted(tables.table_data())  # the control: every case below breaks exactly one rule of it

    def test_a_format_4_template_with_two_tables_loads_with_its_columns(self):
        data = tables.table_data()
        self.accepted(data)
        raw = (json.dumps(data, indent=2, ensure_ascii=False) + '\n').encode('utf-8')
        template = library.parse(raw, specialty='vascular-surgery-vein', file_name=f'{tables.TABLE_ID}@1.json')
        self.assertEqual((template.format, template.ref), (tables.FORMAT_4, f'{tables.TABLE_ID}@1'))
        self.assertEqual(template.sha256, library.sha256_hex(library.canonical(data)))
        self.assertEqual(template.as_data(), data)
        for key, columns in tables.TABLES.items():
            section = template.section(key)
            self.assertEqual(section.shape, 'table')
            self.assertIsInstance(section.table_columns, tuple)
            self.assertEqual([(column.key, column.title) for column in section.table_columns], columns)
        self.assertEqual(template.section('superficial').table_columns[0],
                         library.Column(key='vein', title='Vein and segment'))
        for key in ('study', 'deep', 'impression', 'additional'):  # paragraphs and numbered sections have none
            self.assertEqual(template.section(key).table_columns, ())
        # @4 is @3 and its tables: each fact keeps its one-click answers, the template its clinician label
        self.assertEqual([fact.answers for fact in template.facts], [tuple(fact['answers']) for fact in data['facts']])
        self.assertEqual(template.clinician_label, data['clinician_label'])
        library.validate(template.as_data())

    def test_vein_duplex_3_alone_of_the_released_templates_has_tables_and_they_are_build_plan_3_2s(self):
        # lane B's T9: the first released table template (BUILD-PLAN 3.2: Superficial veins and Perforator veins, each
        # three columns; Deep veins kept as paragraphs); every other released template holds no table and no column
        for ref in RELEASED:
            template = library.load(ref.split('@')[0], int(ref.split('@')[1]))
            with self.subTest(template=ref):
                tabled = {section.key: [(column.key, column.title) for column in section.table_columns]
                          for section in template.sections if section.shape == 'table'}
                if ref == 'vein.duplex@3':
                    self.assertEqual(template.format, tables.FORMAT_4)
                    self.assertEqual(tabled, tables.TABLES)
                    self.assertEqual(template.section('deep').shape, 'paragraphs')
                else:
                    self.assertNotEqual(template.format, tables.FORMAT_4)
                    self.assertEqual(tabled, {})
                for section in template.sections:
                    if section.key not in tabled:
                        self.assertEqual(section.table_columns, ())
                        self.assertIn(section.shape, ('paragraphs', 'numbered'))

    def test_each_rule_of_a_table_broken_once_is_refused_with_its_own_reason(self):
        def section(data, key):
            return next(entry for entry in data['sections'] if entry['key'] == key)

        def columns(data, key='superficial'):
            return section(data, key)['table_columns']

        def title(data, text, key='superficial'):
            columns(data, key)[1]['title'] = text

        def fact(data, key):
            return next(entry for entry in data['facts'] if entry['key'] == key)

        def rename(data, old, new):  # a section's key, and every fact naming it
            section(data, old)['key'] = new
            for fact in data['facts']:
                if fact['section'] == old:
                    fact['section'] = new

        cases = {
            'a table of no column': (lambda d: columns(d).clear(),
                                     'table_columns holds 0: a table has 2 to 5 columns'),
            'a table of one column': (lambda d: columns(d).__delitem__(slice(1, None)),
                                      'table_columns holds 1: a table has 2 to 5 columns'),
            'a table of six columns': (lambda d: columns(d).extend(
                {'key': key, 'title': key.capitalize()} for key in ('site', 'depth', 'flow')),
                'table_columns holds 6: a table has 2 to 5 columns'),
            'columns on a paragraphs section': (lambda d: section(d, 'deep').update(
                table_columns=[{'key': 'vein', 'title': 'Vein'}, {'key': 'clot', 'title': 'Clot'}]),
                'and its shape is paragraphs: only a table section has columns'),
            'columns on a numbered section': (lambda d: section(d, 'impression').update(
                table_columns=[{'key': 'vein', 'title': 'Vein'}, {'key': 'clot', 'title': 'Clot'}]),
                'and its shape is numbered: only a table section has columns'),
            'a repeated column key': (lambda d: columns(d)[2].update(key='diameter'),
                                      "two columns of sections[4] have the key 'diameter'"),
            'a repeated column title': (lambda d: columns(d)[2].update(title='Diameter'),
                                        'two columns of sections[4] have one title'),
            'a column title with a digit': (lambda d: title(d, 'Diameter 2'),
                                            'holds a digit: a fixed line names, it never counts or measures'),
            'a column title with a colon': (lambda d: title(d, 'Diameter: mm'), 'holds a colon: a fixed line names'),
            'a column title ending as a sentence': (lambda d: title(d, 'Diameter.'), 'ends as a sentence'),
            'a column title over its limit': (lambda d: title(d, 'D' + 'i' * 30), 'longer than 30 characters'),
            'a column title holding the field separator': (lambda d: title(d, 'Diameter | Reflux'),
                                                           "the character '|'"),
            'an empty column title': (lambda d: title(d, ''), 'title is empty'),
            'a column key in capitals': (lambda d: columns(d)[1].update(key='Diameter'),
                                         'is not a key of lowercase letters and underscores'),
            'an empty column key': (lambda d: columns(d)[1].update(key=''), 'key is empty'),
            'a column with an unknown key': (lambda d: columns(d)[1].update(width='wide'), "unknown key 'width'"),
            'a column without its title': (lambda d: columns(d)[1].pop('title'), "lacks the key 'title'"),
            'a column that is a name alone': (lambda d: columns(d).__setitem__(1, 'Diameter'), 'is not an object'),
            'columns that are not a list': (lambda d: section(d, 'superficial').update(table_columns='Vein, Diameter'),
                                            'table_columns is not a list of columns'),
            'a table section without its columns key': (lambda d: section(d, 'superficial').pop('table_columns'),
                                                        "lacks the key 'table_columns'"),
            'a paragraphs section without its columns key': (lambda d: section(d, 'deep').pop('table_columns'),
                                                             "lacks the key 'table_columns'"),
            'a shape outside the set': (lambda d: section(d, 'superficial').update(shape='grid'),
                                        'outside paragraphs, numbered, table'),
            'a finding fact in a table section': (lambda d: fact(d, 'diameters').update(scope='finding'),
                                                  'a finding fact outside a numbered section'),
            'a table key the request never carries': (lambda d: rename(d, 'superficial', 'tools'),
                                                       "key 'tools' is a key the note writer's request never carries"),
        }
        for name, (change, fragment) in cases.items():
            with self.subTest(case=name):
                data = tables.table_data()
                change(data)
                self.refused(data, fragment)

    def test_the_bounds_and_the_limit_are_accepted_at_their_edge(self):
        data = tables.table_data()
        columns = next(s for s in data['sections'] if s['key'] == 'superficial')['table_columns']
        columns.pop()
        self.accepted(data)  # two columns
        columns.extend({'key': key, 'title': title} for key, title in (('reflux', 'Reflux'), ('site', 'Site'),
                                                                        ('flow', 'Flow')))
        self.accepted(data)  # five columns
        columns[1]['title'] = 'D' + 'i' * 29
        self.accepted(data)  # a title of thirty characters
        data = tables.table_data()
        renamed = next(s for s in data['sections'] if s['key'] == 'deep')
        renamed['key'] = 'tools'
        self.accepted(data)  # a forbidden key names no table in a paragraphs section: it is only an enum value there

    def test_formats_1_to_3_still_refuse_a_table_and_its_columns_with_ds_d_17s_words(self):
        for ref, schema in (('gi.colonoscopy@1', 'dictation-template@1'), ('general.consultation@1',
                                                                          'dictation-template@2'),
                            ('vein.duplex@2', 'dictation-template@3')):
            base = library.load(ref.split('@')[0], int(ref.split('@')[1])).as_data()
            self.assertEqual(base['schema'], schema)
            with self.subTest(template=ref):
                library.validate(copy.deepcopy(base))  # the control
                data = copy.deepcopy(base)
                data['sections'][1]['shape'] = 'table'
                self.refused(data, 'shape table: no table sections in v1 (DS-D-17)')
                data = copy.deepcopy(base)
                data['sections'][1]['table_columns'] = [{'key': 'vein', 'title': 'Vein'}, {'key': 'size',
                                                                                            'title': 'Size'}]
                self.refused(data, 'table sections are not in v1 (DS-D-17)')
                data = copy.deepcopy(base)
                data['sections'][1]['table_columns'] = []  # @4's key, even empty, is no @1-@3 key
                self.refused(data, 'table sections are not in v1 (DS-D-17)')
