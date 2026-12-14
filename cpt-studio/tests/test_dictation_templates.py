"""D562's templates, for every category (templates/TEMPLATES.md; DICTATION-SPEC 3.7 and 2.4; the owner's 2026-12-03
direction "Dictaiton should be for all medical categories").

Each test names the bad shape it fails on:
- a released template the loader, the validator or lane N's answer schema refuses (every one, gastroenterology's two
  included, loads and validates as it is offered);
- a template offered to the wrong category: a practice is offered its own specialty's templates, then the general set,
  and nothing else, by its Category slug (dictation.library.offered); gastroenterology's two unchanged;
- a fixed line - a print title, a section title, a fact label, the clinician label, the sedation line - that asserts a
  fact the doctor did not dictate: SPEC 3.7, "Settings change wording and order, never facts", and D3 4.3, no "normal"
  block. The product holds no word list (SPEC 2.4: its validator reads characters only, and refuses a digit, a colon or a
  sentence's end on a @2 fixed line); this test holds the words: ASSERTING below, read against every template's fixed
  lines, and shown to refuse planted ones;
- an instruction that invites the writer to add what was not said;
- a question that asks two things, or asks whether something was present, by its marks and words (the structure the
  question has; whether it asks one thing, its label names that thing and each one-click answer it offers can read true
  is a judgment of meaning, held by the offline review's pin, tests/test_dictation_template_review.py - round 2's
  FID2R-1: this file's word check passed "Which joint, on which side?" and pinned it as a control);
- a template missing an element its standard requires (REQUIRED below: the sections, each a dictated part, and the
  questions each template must carry);
- each rule of the format's second version broken once, from a valid @2 template;
- a fixture (tests/dictation_template_fixtures.py) whose segments the confirmation would cut otherwise, or that lane N's
  reader refuses;
- lane N reading the clinician label or the coding flag wrongly; the start, Write it again and the note stage taking a
  template the practice is not offered; the access command refusing a category the general set serves;
- lane B's B1, T9 (BUILD-PLAN 3.2, 5.1; the lead's D777): vein.duplex offered at version 3 - format @4, Superficial
  veins and Perforator veins as tables with BUILD-PLAN 3.2's columns and cues, Deep veins as paragraphs - and its
  every other key, title, fact, question and one-click answer version 2's word for word; a column title that states
  what a fixed line may not (fixed_lines reads it as the fixed line it is: the header its cells print under);
  version 2 offered, or started, after it - or no longer loading for a draft written in it before.
Synthetic data only.
"""
from __future__ import annotations

import copy
import json
import re
import shutil
import tempfile
import uuid
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from django.test import SimpleTestCase, TestCase, override_settings

from dictation import library
from dictation import models as dm
from dictation import views
from dictation.management.commands import dictation_access as access_command
from dictation.note import checks, prompt, replay_answers
from dictation.note import schema as note_schema
from tests import dictation_support as ds
from tests import dictation_table_support as tables
from tests import dictation_template_fixtures as fixtures
from tests.test_dictation_api import doctor_client, typed
from tests.test_frontend import PLAIN_STATIC

GI = 'gastroenterology'
CATEGORIES = ('gastroenterology', 'neurosurgery', 'orthopedic-surgery', 'vascular-surgery-vein', 'bariatrics-weight-loss')
# The brief (D562), category by category, in picker order; then the general set every category is offered.
GENERAL = ['general.consultation', 'general.follow_up', 'general.procedure', 'general.postoperative', 'general.letter']
OWN = {
    'gastroenterology': ['gi.colonoscopy', 'gi.egd'],
    'neurosurgery': ['neuro.lumbar_spine', 'neuro.acdf', 'neuro.cranial', 'neuro.office_visit'],
    'orthopedic-surgery': ['ortho.arthroscopy', 'ortho.arthroplasty', 'ortho.fracture_fixation', 'ortho.joint_injection',
                           'ortho.office_visit'],
    'vascular-surgery-vein': ['vein.consultation', 'vein.duplex', 'vein.thermal_ablation', 'vein.nonthermal_ablation',
                              'vein.sclerotherapy', 'vein.phlebectomy'],
    'bariatrics-weight-loss': ['bariatric.weight_management', 'bariatric.endoscopic_sleeve',
                               'bariatric.sleeve_gastrectomy', 'bariatric.gastric_bypass', 'bariatric.follow_up'],
}
GI_PINS = {'gi.colonoscopy': '808ea00db9409be2bb6abf765a44e8ecb9add6028b3784acf53840209c7ffa52',
           'gi.egd': '7927bd7dfe11dd26283a8792d6f8e2d13d8530e7e812d6cc31da159a08dcef0f'}

# What a fixed line may never say (this test's word list; never the product's): a negative or a normal, an outcome, an
# act done, a side, a unit, a count, a drug, or a verb that makes a name a statement. A fixed line names a part of the
# note; the doctor's dictation, or his own answer beside the label, says what happened.
ASSERTING = frozenset((
    # negatives and normals
    'no', 'none', 'not', 'nil', 'without', 'negative', 'normal', 'normally', 'unremarkable', 'wnl', 'denies', 'denied',
    'absent', 'intact', 'clear', 'benign', 'stable', 'unchanged', 'resolved', 'healed', 'healing', 'free',
    # outcomes
    'tolerated', 'uneventful', 'uneventfully', 'uncomplicated', 'successful', 'successfully', 'well', 'good',
    'excellent', 'adequate', 'satisfactory', 'complete', 'completed', 'fine', 'routine',
    # acts done
    'performed', 'obtained', 'administered', 'achieved', 'confirmed', 'verified', 'reviewed', 'discussed',
    'documented', 'signed', 'marked', 'sent', 'removed', 'placed', 'injected', 'prescribed', 'ordered', 'done',
    'treated', 'repaired', 'closed', 'drained', 'excised', 'biopsied', 'retrieved', 'achieved', 'used',
    # sides, units, counts
    'left', 'right', 'bilateral', 'unilateral', 'mg', 'mcg', 'ml', 'cc', 'cm', 'mm', 'kg', 'units', 'milligrams',
    'milliliters', 'centimeters', 'millimeters', 'minutes', 'hours', 'zero', 'one', 'two', 'three', 'four', 'five',
    'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve', 'hundred', 'single', 'double',
    # drugs
    'lidocaine', 'bupivacaine', 'ropivacaine', 'propofol', 'fentanyl', 'midazolam', 'ketamine', 'heparin', 'cefazolin',
    'vancomycin', 'polidocanol', 'tetradecyl', 'cyanoacrylate', 'triamcinolone', 'methylprednisolone',
    'dexamethasone', 'epinephrine', 'aspirin', 'enoxaparin', 'semaglutide', 'phentermine', 'metformin',
    # verbs that make a name a statement
    'is', 'was', 'were', 'are', 'has', 'had', 'have',
))
# The sedation line and its choice are the doctor's own answer, and print only when he chooses it ("My moderate sedation
# is documented in the other procedure note"): they may state that act, never a drug, a dose, a time, a side or a
# negative.
LINE_ASSERTING = frozenset(word for word in ASSERTING
                           if word not in ('documented', 'is', 'was', 'were', 'are', 'has', 'had', 'have'))


def asserting(text, words=ASSERTING) -> list:
    """The words of ``text`` a fixed line may not hold, in order (empty: it only names). Two words offered as a choice
    ("Open or closed") name the question and assert neither, so they are read as one name."""
    named = re.sub(r'\b[a-z]+ or [a-z]+\b', ' ', text.lower())
    return [word for word in re.findall(r'[a-z]+', named) if word in words]


def released():
    return [library.load(ref.split('@')[0], int(ref.split('@')[1])) for ref in library.read_ledger()]


def offered_templates():
    """Every template a practice is offered (each category's list, the general set once), as offered: version 2, format
    @3 (repair 2: the offline review's questions and one-click answers; version 1 stays released, offered no more) - but
    vein.duplex at version 3, format @4 (lane B's T9: its tables; version 2 stays released, offered no more)."""
    seen = []
    for category in CATEGORIES:
        for pair in library.offered(category):
            if pair not in seen:
                seen.append(pair)
    return [library.load(*pair) for pair in seen]


def d562():
    """D562's twenty-five, as offered (every one but gastroenterology's own two)."""
    return [template for template in offered_templates() if template.specialty != GI]


def fixed_lines(template) -> list:
    """(where, text, words) of each fixed line of ``template``: what prints whatever the doctor dictates (the print
    title, each section title, each table column title - the header its cells print under, and the title before each
    cell in a row's line (lane B's B1, BUILD-PLAN 3.1) - the clinician label) or only beside his own answer (each fact's
    label, the sedation line and its choice)."""
    lines = [('print_title', template.print_title, ASSERTING), ('title', template.title, ASSERTING),
             ('clinician_label', template.clinician_label, ASSERTING)]
    lines += [(f'section {section.key}', section.title, ASSERTING) for section in template.sections]
    lines += [(f'column {section.key}.{column.key}', column.title, ASSERTING) for section in template.sections
              for column in section.table_columns]
    lines += [(f'label {fact.key}', fact.label, ASSERTING) for fact in template.facts]
    if template.sedation_elsewhere is not None:
        lines += [('sedation line', template.sedation_elsewhere.line, LINE_ASSERTING),
                  ('sedation choice', template.sedation_elsewhere.choice, LINE_ASSERTING)]
    return lines


class LibraryCase(SimpleTestCase):
    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)


# --- every template loads, validates and builds what the note writer is sent ----------------------------------------

class EveryTemplateLoadsTests(LibraryCase):
    def test_every_released_template_loads_validates_and_builds_its_schema_and_text_in_each_category_it_is_offered(self):
        templates = released()
        # gastroenterology's two and D562's twenty-five, each at versions 1 and 2, and vein.duplex's 3 (lane B's T9)
        self.assertEqual(len(templates), 55)
        for template in templates:
            with self.subTest(template=template.ref):
                library.validate(template.as_data())
                self.assertEqual(template.sha256, library.sha256_hex(library.canonical(template.as_data())))
                categories = [category for category in CATEGORIES
                              if (template.id, template.version) in library.offered(category)]
                # released, never edited, and offered no more: every version 1 (repair 2), and vein.duplex@2 (T9)
                if template.version == 1 or template.ref == 'vein.duplex@2':
                    self.assertEqual(categories, [], f'{template.ref} is offered')
                    continue
                tabled = [section.key for section in template.sections if section.shape == 'table']
                self.assertEqual(template.format, library.FORMAT_4 if template.ref == 'vein.duplex@3'
                                 else library.FORMAT_3)
                self.assertEqual(tabled, ['superficial', 'perforators'] if template.ref == 'vein.duplex@3' else [])
                self.assertTrue(categories, 'offered to no category')
                for category in categories:
                    others = library.other_templates(template, category)
                    schema = note_schema.answer_schema(template, tuple(other.id for other in others))
                    self.assertEqual(schema['properties'].get('tables', {}).get('required', []), tabled)
                    self.assertEqual(schema['properties']['sections']['items']['properties']['section']['enum'],
                                     [section.key for section in template.sections])
                    self.assertEqual(schema['properties']['template_fit']['properties']['better_template']['enum'],
                                     [''] + [other.id for other in others])
                    text = prompt.template_text(template, others)
                    self.assertIn(f'The chosen template: {template.title} (id {template.id}', text)

    def test_every_d562_template_is_format_two_its_id_its_specialty_and_its_clinician_label_words(self):
        templates = d562()
        self.assertEqual(sorted(template.id for template in templates),
                         sorted(GENERAL + [i for category in CATEGORIES[1:] for i in OWN[category]]))
        for template in templates:
            with self.subTest(template=template.ref):
                self.assertEqual(template.id.split('.')[0], library.ID_PREFIX[template.specialty])
                self.assertRegex(template.clinician_label, r'^[A-Z][a-z]+( [a-z]+)*$')
                self.assertEqual(template.typed_fields, library.TYPED_FIELDS)
                self.assertEqual({section.mode for section in template.sections}, {'exact'})
                self.assertEqual(template.sections[-1].title, 'Additional comments')
                self.assertFalse(template.sections[-1].required)
                self.assertEqual(template.form, 'report')
                for fact in template.facts:
                    self.assertTrue(fact.label.strip() and fact.ask.strip() and fact.why.strip())
                    self.assertEqual(fact.allows_not_applicable, bool(fact.applies))
                    if fact.scope == 'finding':
                        self.assertEqual(template.section(fact.section).shape, 'numbered')

    def test_gastroenterology_keeps_its_two_released_templates_unchanged(self):
        for template_id, sha256 in GI_PINS.items():
            template = library.load(template_id, 1)
            self.assertEqual((template.sha256, template.format, template.clinician_label),
                             (sha256, library.FORMAT, 'Endoscopist'))
            self.assertNotIn('clinician_label', template.as_data())


# --- who is offered what --------------------------------------------------------------------------------------------

class OfferedByCategoryTests(LibraryCase):
    def test_each_category_is_offered_its_own_then_the_general_set(self):
        for category in CATEGORIES:
            with self.subTest(category=category):
                self.assertEqual([template_id for template_id, _ in library.offered(category)], OWN[category] + GENERAL)
                enabled = library.enabled_templates(category)
                self.assertEqual([template.id for template in enabled], OWN[category] + GENERAL)
                for template in enabled:
                    self.assertIn(template.specialty, (category, library.GENERAL))
                    self.assertTrue(library.is_enabled(template.id, template.version, category))

    def test_no_template_is_offered_to_a_category_of_another_specialty(self):
        for category in CATEGORIES:
            for other in CATEGORIES:
                if other == category:
                    continue
                for template_id in OWN[other]:
                    with self.subTest(category=category, template=template_id):
                        self.assertFalse(library.is_enabled(template_id, 2, category))
                        self.assertNotIn(template_id, [t.id for t in library.enabled_templates(category)])

    def test_the_offer_names_the_categories_provisioning_makes(self):
        # a slug spelled otherwise than provisioning's would silently leave its practices with the general set alone
        from django.utils.text import slugify
        from studio.management.commands import provision
        d558 = {slugify(name) for name in ('Vascular surgery (vein)', 'Bariatrics (weight loss)')}  # D558's two
        self.assertEqual(d558, {'vascular-surgery-vein', 'bariatrics-weight-loss'})
        self.assertLessEqual(set(library.OFFERED), set(provision.SPECIALTIES) | d558)
        self.assertEqual(set(library.OFFERED), set(CATEGORIES))
        self.assertEqual(set(library.FOLDERS), set(CATEGORIES) | {library.GENERAL})

    def test_a_category_with_no_list_of_its_own_gets_the_general_set_and_no_category_gets_nothing(self):
        self.assertEqual([template_id for template_id, _ in library.offered('cardiology')], GENERAL)
        self.assertFalse(library.is_enabled('gi.colonoscopy', 2, 'cardiology'))
        for nothing in (None, '', 7):
            with self.subTest(category=nothing):
                with self.assertRaises(library.TemplateUnavailable):
                    library.offered(nothing)
                self.assertFalse(library.is_enabled('general.consultation', 1, nothing))

    def test_the_other_templates_are_the_categorys_less_the_chosen_one(self):
        template = library.load('ortho.arthroscopy', 1)
        others = [other.id for other in library.other_templates(template, 'orthopedic-surgery')]
        self.assertEqual(others, [i for i in OWN['orthopedic-surgery'] if i != 'ortho.arthroscopy'] + GENERAL)
        letter = library.load('general.letter', 1)
        self.assertEqual([o.id for o in library.other_templates(letter, GI)], OWN[GI] + GENERAL[:-1])


# --- fixed lines name, they never state ------------------------------------------------------------------------------

class FixedLinesTests(LibraryCase):
    def test_no_fixed_line_of_any_template_asserts_a_fact(self):
        for template in released():  # gastroenterology's two are the control: written before this list existed
            for where, text, words in fixed_lines(template):
                with self.subTest(template=template.ref, where=where):
                    self.assertEqual(asserting(text, words), [], text)

    def test_the_check_refuses_a_planted_fixed_line_that_asserts_a_fact(self):
        base = library.load('general.procedure', 1)
        planted = {
            ('sections', 'title', 'Complications: none'): ['none'],
            ('sections', 'title', 'No complications'): ['no'],
            ('sections', 'title', 'Procedure tolerated well'): ['tolerated', 'well'],
            ('facts', 'label', 'Consent obtained'): ['obtained'],
            ('facts', 'label', 'Normal exam'): ['normal'],
            ('facts', 'label', 'Left side'): ['left'],
            ('print_title', None, 'Uncomplicated Procedure Note'): ['uncomplicated'],
            ('clinician_label', None, 'Normal'): ['normal'],
            ('sedation', 'line', 'Moderate sedation: midazolam two milligrams given by me.'): ['midazolam', 'two',
                                                                                              'milligrams'],
        }
        for (part, field, text), words in planted.items():
            with self.subTest(planted=text):
                data = copy.deepcopy(base.as_data())
                if part in ('sections', 'facts'):
                    data[part][1][field] = text
                elif part == 'sedation':
                    data['sedation_elsewhere'][field] = text
                else:
                    data[part] = text
                template = library.build(data, 'x' * 64)
                found = [found for _, line, check in fixed_lines(template) if line == text
                         for found in asserting(line, check)]
                self.assertEqual(found, words)
        # and the product's validator, which reads characters only, refuses the ones a character shows
        for change, fragment in (
                (lambda d: d['sections'][1].update(title='Complications: none'), 'holds a colon'),
                (lambda d: d['facts'][1].update(label='Sedation: 2 mg'), 'holds a digit'),
                (lambda d: d['sections'][1].update(title='There were no complications.'), 'ends as a sentence'),
                (lambda d: d['sedation_elsewhere'].update(line='Moderate sedation: 20 minutes.'), 'holds a digit')):
            data = copy.deepcopy(base.as_data())
            change(data)
            with self.subTest(refused=fragment):
                with self.assertRaises(library.TemplateRefused) as caught:
                    library.validate(data)
                self.assertIn(fragment, caught.exception.reason)

    def test_the_check_refuses_a_planted_column_title_that_asserts_a_fact(self):
        # lane B's T9 (BUILD-PLAN 3.1): a column title is a fixed line - the header its cells print under, and the title
        # before each cell in a row's line - so it names and never states: "Diameter" may, "Diameter (mm)" may not, nor
        # a side, a normal or an act. The product's validator reads characters only and lets each of these through
        # (letters, spaces and the name marks): this word check is what refuses them, so fixed_lines must read columns.
        base = library.load('vein.duplex', 3)
        planted = {'Diameter (mm)': ['mm'], 'Normal reflux': ['normal'], 'Left vein and segment': ['left'],
                   'Reflux absent': ['absent'], 'Vein treated': ['treated']}
        at = next(index for index, section in enumerate(base.as_data()['sections']) if section['key'] == 'superficial')
        for text, words in planted.items():
            for column in range(3):
                with self.subTest(planted=text, column=column):
                    data = copy.deepcopy(base.as_data())
                    data['sections'][at]['table_columns'][column]['title'] = text
                    library.validate(data)  # characters only: the validator passes it
                    template = library.build(data, 'x' * 64)
                    found = [found for where, line, check in fixed_lines(template) if where.startswith('column ')
                             and line == text for found in asserting(line, check)]
                    self.assertEqual(found, words)
        # the control: the released titles assert nothing
        self.assertEqual([found for where, line, check in fixed_lines(base) if where.startswith('column ')
                          for found in asserting(line, check)], [])
        self.assertEqual(sorted(line for where, line, _ in fixed_lines(base) if where.startswith('column ')),
                         sorted(['Vein and segment', 'Diameter', 'Reflux', 'Perforator and site', 'Diameter', 'Reflux']))

    def test_every_instruction_keeps_the_doctors_words_and_none_invites_an_addition(self):
        keeps = ('as dictated', 'as said', 'only as', 'in the doctor\'s words', 'in his words', 'only what', 'only the',
                 'exactly as', 'only if')
        invites = ('fill in', 'assume', 'if not mentioned', 'if not said, write', 'by default', 'standard language',
                   'boilerplate', 'typical', 'usual', 'routinely', 'infer', 'complete the', 'normal values')
        for template in d562():
            for section in template.sections:
                with self.subTest(template=template.ref, section=section.key):
                    text = section.instruct.lower()
                    self.assertTrue(any(phrase in text for phrase in keeps), section.instruct)
                    self.assertFalse([phrase for phrase in invites if phrase in text], section.instruct)


# --- each template carries its standard's required elements ---------------------------------------------------------

OPERATIVE = ('preop_diagnosis', 'postop_diagnosis', 'procedure', 'anesthesia', 'indications', 'technique', 'findings',
             'specimens', 'ebl', 'complications')  # TJC RC.02.01.03 and CMS 482.51(b)(6), each a dictated section
# the surgeons and assistants with their tasks; consent and the time-out (TJC Universal Protocol); the operation's
# times; the condition after
OPERATIVE_OPTIONAL = ('team', 'consent', 'times', 'disposition')
VISIT = ('reason', 'assessment', 'plan')
# medical decision making's elements, asked one at a time (AMA 2023), and the total time of a visit reported by time
MDM = ('problems', 'risk', 'total_time')
# a consultation: the visit type, who asked for it, and the opinion sent back
CONSULT = ('visit_type', 'requester', 'report_back')
SAFETY = ('consent', 'time_out')  # TJC Universal Protocol: informed consent and the time-out, each its own question
# template: (required sections, sections present (optional allowed), questions it must ask)
REQUIRED = {
    'general.consultation': (VISIT + ('hpi',), ('exam', 'data', 'copy_to', 'time'),
                             CONSULT + MDM + ('data_reviewed',)),
    'general.follow_up': (VISIT + ('interval',), ('exam', 'data', 'time'), ('patient_status', 'data_reviewed') + MDM),
    'general.procedure': (('procedure', 'indication', 'postop_diagnosis', 'anesthesia', 'technique', 'findings',
                           'specimens', 'ebl', 'complications'), ('team', 'consent', 'implants', 'disposition'),
                          ('side', 'guidance', 'sedation_by', 'sedation_time', 'assistants') + SAFETY),
    'general.postoperative': (('operation', 'interval', 'exam', 'assessment', 'plan'), ('data', 'time'),
                              ('wound', 'pathology')),
    'general.letter': (('purpose', 'recommendations'), ('summary', 'results', 'follow_up'), ('subject', 'next_step')),
    'neuro.lumbar_spine': (OPERATIVE, OPERATIVE_OPTIONAL + ('implants', 'neuromonitoring', 'drains'),
                           ('levels', 'side', 'approach', 'decompression', 'discectomy', 'fusion', 'revision',
                            'instrumentation', 'interbody_device', 'graft', 'level_confirmation', 'navigation',
                            'microscope', 'assistants')),
    'neuro.acdf': (OPERATIVE, OPERATIVE_OPTIONAL + ('implants', 'neuromonitoring', 'drains'),
                   ('levels', 'approach_side', 'interbody_device', 'plate', 'graft', 'level_confirmation',
                    'assistants')),
    'neuro.cranial': (OPERATIVE, OPERATIVE_OPTIONAL + ('implants', 'neuromonitoring', 'drains'),
                      ('region', 'side', 'approach', 'navigation', 'bone_flap', 'resection_extent', 'frozen_section',
                       'microscope', 'assistants')),
    'neuro.office_visit': (VISIT + ('hpi', 'exam'), ('spine_exam', 'imaging', 'scores', 'data', 'time'),
                           CONSULT + MDM + ('warning_symptoms', 'imaging_reviewed')),
    'ortho.arthroscopy': (OPERATIVE, OPERATIVE_OPTIONAL + ('implants',),
                          ('joint', 'side', 'compartments', 'finding_treatment', 'cartilage_grade', 'repair',
                           'tourniquet', 'assistants')),
    'ortho.arthroplasty': (OPERATIVE + ('implants',), OPERATIVE_OPTIONAL + ('drains',),
                           ('joint', 'side', 'conversion_revision', 'revised_components', 'approach', 'fixation',
                            'component_labels', 'tourniquet', 'navigation', 'clot_prevention', 'assistants')),
    'ortho.fracture_fixation': (OPERATIVE + ('implants',), OPERATIVE_OPTIONAL + ('imaging', 'drains'),
                                ('classification', 'open_grade', 'treatment', 'fixation', 'debridement',
                                 'neurovascular', 'assistants')),
    'ortho.joint_injection': (('procedure', 'indication', 'technique', 'complications'), ('consent', 'instructions'),
                              ('joint', 'side', 'guidance', 'drugs', 'discarded', 'aspirate', 'aspirate_tests')
                              + SAFETY),
    'ortho.office_visit': (VISIT + ('hpi', 'exam'), ('imaging', 'data', 'time'),
                           CONSULT + MDM + ('injury', 'injury_date', 'imaging_reviewed')),
    'vein.consultation': (VISIT + ('hpi', 'exam'),
                          ('venous_history', 'conservative', 'classification', 'duplex', 'time'),
                          CONSULT + MDM + ('symptoms_by_leg', 'ceap', 'compression_trial', 'duplex_reviewed')),
    'vein.duplex': (('study', 'indication', 'technique', 'deep', 'superficial', 'impression'),
                    ('perforators', 'comparison'),
                    ('legs', 'extent', 'reflux_position', 'reflux_times', 'diameters', 'clot_notified')),
    'vein.thermal_ablation': (('procedure', 'indication', 'anesthesia', 'technique', 'complications'),
                              ('consent', 'findings', 'aftercare'),
                              ('vein', 'leg', 'other_vein', 'device', 'tip_position', 'energy', 'length', 'sedation_by',
                               'sedation_time', 'deep_vein_check') + SAFETY),
    'vein.nonthermal_ablation': (('procedure', 'indication', 'anesthesia', 'technique', 'complications'),
                                 ('consent', 'findings', 'aftercare'),
                                 ('vein', 'leg', 'other_vein', 'method', 'agent_amount', 'tip_position', 'sedation_by',
                                  'sedation_time') + SAFETY),
    'vein.sclerotherapy': (('procedure', 'indication', 'technique', 'complications'), ('consent', 'aftercare'),
                           ('legs', 'veins_per_leg', 'sclerosant_form', 'guidance') + SAFETY),
    'vein.phlebectomy': (('procedure', 'indication', 'anesthesia', 'technique', 'complications'),
                         ('consent', 'aftercare'),
                         ('leg', 'incisions', 'sedation_by', 'sedation_time') + SAFETY),
    'bariatric.weight_management': (VISIT + ('comorbidities', 'exam'),
                                    ('weight_history', 'medications', 'lifestyle', 'data', 'counseling', 'time'),
                                    CONSULT + ('problems', 'data_reviewed', 'total_time', 'bmi', 'conditions',
                                               'weight_medicine', 'counseling_time')),
    'bariatric.endoscopic_sleeve': (('procedure', 'indication', 'anesthesia', 'technique', 'findings',
                                     'complications', 'recommendations'),
                                    ('consent', 'history', 'specimens', 'disposition'),
                                    ('bmi', 'sutures', 'extent', 'antithrombotics')),
    'bariatric.sleeve_gastrectomy': (OPERATIVE, OPERATIVE_OPTIONAL + ('drains',),
                                     ('approach', 'conversion', 'revision', 'bougie', 'pylorus_distance',
                                      'staple_line', 'leak_test', 'leak_result', 'hiatal_hernia', 'assistants')),
    'bariatric.gastric_bypass': (OPERATIVE, OPERATIVE_OPTIONAL + ('drains',),
                                 ('approach', 'conversion', 'revision', 'roux_limb', 'bp_limb', 'pouch',
                                  'mesenteric_defects', 'leak_test', 'leak_result', 'assistants')),
    'bariatric.follow_up': (('reason', 'interval', 'supplements', 'exam', 'assessment', 'plan'),
                            ('medications', 'data', 'time'),
                            ('operation', 'weight_change', 'supplements_taken', 'nutrition_labs', 'contraception')
                            + MDM),
}
# a procedure whose clinician may give moderate sedation himself asks for its times and offers V1-D-26's third answer
SEDATION = ('general.procedure', 'vein.thermal_ablation', 'vein.nonthermal_ablation', 'vein.phlebectomy')


class RequiredElementsTests(LibraryCase):
    def test_each_template_carries_its_standards_required_elements(self):
        self.assertEqual(sorted(REQUIRED), sorted(template.id for template in d562()))
        for template in d562():
            required, present, facts = REQUIRED[template.id]
            keys = {section.key: section for section in template.sections}
            with self.subTest(template=template.ref):
                for key in required:
                    self.assertIn(key, keys, f'{key} missing')
                    self.assertTrue(keys[key].required, f'{key} is not required')
                for key in present:
                    self.assertIn(key, keys, f'{key} missing')
                self.assertLessEqual(set(facts), {fact.key for fact in template.facts})

    def test_a_letter_is_never_coded_and_every_other_template_is(self):
        for template in released():
            with self.subTest(template=template.ref):
                self.assertEqual(template.goes_to_coding, template.kind != 'letter')
                if template.kind == 'letter':
                    self.assertEqual({fact.kind for fact in template.facts}, {'letter'})
                else:
                    self.assertLessEqual({fact.kind for fact in template.facts}, {'coding', 'quality'})

    def test_the_templates_where_the_clinician_may_give_moderate_sedation_offer_the_third_answer(self):
        for template in d562():
            with self.subTest(template=template.ref):
                if template.id in SEDATION:
                    elsewhere = template.sedation_elsewhere
                    self.assertEqual(elsewhere.fact, checks.SEDATION_TIME)  # the one fact lane N offers it on
                    self.assertEqual(template.fact('sedation_time').applies, 'only when you gave moderate sedation')
                    self.assertEqual(elsewhere.line,
                                     'Moderate sedation: documented in the other procedure note of this session.')
                else:
                    self.assertIsNone(template.sedation_elsewhere)
                    self.assertNotIn('sedation_time', [fact.key for fact in template.facts])


# --- lane B's B1, T9: vein.duplex at version 3 switches table sections on (BUILD-PLAN 3.2, 5.1; the lead's D777) -------

# BUILD-PLAN 3.2's two table sections of vein.duplex@3: (columns as (key, title), speaking cue) - written out here,
# never read from the library or from the made-up fixture
DUPLEX_TABLES = {
    'superficial': ([('vein', 'Vein and segment'), ('diameter', 'Diameter'), ('reflux', 'Reflux')],
                    'By leg: each vein and segment, then its diameter, then its reflux.'),
    'perforators': ([('perforator', 'Perforator and site'), ('diameter', 'Diameter'), ('reflux', 'Reflux')],
                    'Each refluxing perforator: its site, then its diameter, then its reflux.'),
}


class TheDuplexTablesTests(LibraryCase):
    def test_the_vein_practice_is_offered_vein_duplex_at_3_with_build_plan_3_2s_two_tables(self):
        self.assertEqual(dict(library.offered('vascular-surgery-vein'))['vein.duplex'], 3)
        self.assertEqual((library.current('vein.duplex'), library.is_current('vein.duplex', 3)),
                         (('vein.duplex', 3), True))
        three = library.load('vein.duplex', 3)
        self.assertEqual(three.format, library.FORMAT_4)
        self.assertEqual({section.key: ([(column.key, column.title) for column in section.table_columns],
                                        section.speak)
                          for section in three.sections if section.shape == 'table'}, DUPLEX_TABLES)
        for _columns, cue in DUPLEX_TABLES.values():
            self.assertLessEqual(len(cue), library.LIMITS['speak'])  # the library's limit for a cue
        self.assertEqual(three.section('deep').shape, 'paragraphs')  # BP-12: one statement over several veins
        self.assertEqual((three.section('superficial').required, three.section('perforators').required),
                         (True, False))  # REQUIRED: Superficial veins required, Perforator veins optional
        required, present, facts = REQUIRED['vein.duplex']
        self.assertLessEqual(set(required) | set(present), {section.key for section in three.sections})
        self.assertLessEqual(set(facts), {fact.key for fact in three.facts})

    def test_version_3_keeps_every_key_title_fact_question_and_answer_of_version_2_word_for_word(self):
        two, three = library.load('vein.duplex', 2).as_data(), library.load('vein.duplex', 3).as_data()
        expected = copy.deepcopy(two)
        expected.update(schema=library.FORMAT_4, version=3)
        for section in expected['sections']:
            columns, cue = DUPLEX_TABLES.get(section['key'], ([], None))
            section['table_columns'] = [{'key': key, 'title': title} for key, title in columns]
            if columns:
                section.update(shape='table', speak=cue)
        self.assertEqual(three, expected)  # nothing else moved: keys, titles, instructions, facts, questions, answers
        # and it is the table content lane B's stages built and tested on (tests/dictation_table_support.py's made-up
        # @4 fixture) but for that fixture's own id, version and titles
        made_up = tables.table_data()
        made_up.update(id='vein.duplex', version=3, title=two['title'], print_title=two['print_title'])
        self.assertEqual(three, made_up)

    def test_version_2_still_loads_for_a_draft_written_in_it_and_is_offered_no_more(self):
        from tests.test_dictation_checks import FixedSession
        two = library.load('vein.duplex', 2)  # released and never edited (library.load_released: its ledger row)
        self.assertEqual(two.format, library.FORMAT_3)
        self.assertFalse(library.is_current('vein.duplex', 2))  # a write in it is refused: Try again moves it on
        self.assertEqual([category for category in CATEGORIES if library.is_enabled('vein.duplex', 2, category)], [])
        # a draft written in it before the change is read, composed and reviewed in it, as 4.2 read it (its fixture,
        # RETIRED; tests/test_dictation_checks.py pins its composition and review byte for byte)
        fixed = fixtures.RETIRED['vein.duplex']
        self.assertEqual(fixed.template, ('vein.duplex', 2))
        for with_template in (False, True):
            with self.subTest(with_template=with_template):
                evaluation = FixedSession(fixed, with_template=with_template).evaluation()
                self.assertTrue(evaluation.readable, evaluation.reason)
                self.assertEqual([line['kind'] for line in evaluation.review()['lines'] if line['kind'] == 'row'], [])
                self.assertEqual(evaluation.composition['print_title'], two.print_title)


# --- each question asks one thing -------------------------------------------------------------------------------------

# Lane N offers "Not done" and "Not applicable" on every labelled question, and prints "<label>: not done." for the
# first: so a question joined to a second ("Was consent obtained, and was a time-out done?") would print one line for
# two things, and a question whether something was present ("Any complications?") would print "Complications: not
# done." - a sentence nobody said. Whether something was present is dictated in its section (a required one where a standard
# asks for it); a question asks one thing.
SECOND_QUESTION = re.compile(
    r'\b(and|or) (how|when|where|why|was|were|did|do|does|is|are|has|have|what|who|whom|which)\b', re.I)
PRESENCE = re.compile(r'(any|was there|were there|did .* occur)\b', re.I)


def asks_two(ask) -> bool:
    """True when ``ask`` is not one question (one question mark, at its end), joins a second question to it, or asks
    whether something was present."""
    return (ask.count('?') != 1 or not ask.endswith('?') or bool(SECOND_QUESTION.search(ask))
            or bool(PRESENCE.match(ask)))


class QuestionsTests(LibraryCase):
    def test_each_question_asks_one_thing_and_none_asks_whether_something_was_present(self):
        for template in d562():
            for fact in template.facts:
                with self.subTest(template=template.ref, fact=fact.key):
                    self.assertFalse(asks_two(fact.ask), fact.ask)

    def test_the_check_refuses_a_planted_question_that_asks_two_things_or_asks_for_a_presence(self):
        for ask in ('Was consent obtained, and was a time-out done?', 'How and when did the injury happen?',
                    'Which levels, and how was the level confirmed?', 'Was consent obtained? Was a time-out done?',
                    'Any complications?', 'Was there a clot?', 'Were there complications, and what was done?',
                    'Did any complication occur?', 'The bougie size'):
            with self.subTest(ask=ask):
                self.assertTrue(asks_two(ask))
        # the controls; round 2's FID2R-1 showed this list's "Which joint, on which side?" asks two things - a comma
        # joins them, which no word check reads; the review pin holds the class (test_dictation_template_review)
        for ask in ('Was informed consent obtained?', 'Was a time-out done before the procedure?',
                    'Who assisted you or operated with you?'):
            with self.subTest(control=ask):
                self.assertFalse(asks_two(ask))


# --- the second format's rules, each broken once ----------------------------------------------------------------------

def fresh2(template_id='general.procedure'):
    return copy.deepcopy(library.load(template_id, 1).as_data())


class Format2RefusalTests(LibraryCase):
    def refused(self, data, fragment):
        with self.assertRaises(library.TemplateRefused) as caught:
            library.validate(data)
        self.assertIn(fragment, caught.exception.reason)

    def test_the_fixture_bases_are_valid(self):
        for template_id in ('general.procedure', 'general.letter', 'general.consultation'):
            library.validate(fresh2(template_id))

    def test_each_rule_broken_once(self):
        cases = {
            'no clinician label': (lambda d: d.pop('clinician_label'), "lacks the key 'clinician_label'"),
            'a clinician label with a colon': (lambda d: d.update(clinician_label='Surgeon: Dr'),
                                               'not a label of words'),
            'a clinician label in lower case': (lambda d: d.update(clinician_label='surgeon'), 'not a label of words'),
            'a clinician label with a digit': (lambda d: d.update(clinician_label='Surgeon one2'),
                                               'not a label of words'),
            'a title with a digit': (lambda d: d.update(title='Procedure note 2'), 'holds a digit'),
            'a print title as a sentence': (lambda d: d.update(print_title='Procedure Note.'), 'ends as a sentence'),
            'a section title with a colon': (lambda d: d['sections'][2].update(title='Consent: obtained'),
                                             'holds a colon'),
            'a label as a sentence': (lambda d: d['facts'][0].update(label='Site and side?'), 'ends as a sentence'),
            'a sedation choice with a digit': (lambda d: d['sedation_elsewhere'].update(
                choice='My sedation of 12 minutes is in the other note'), 'holds a digit'),
            'a procedure not coded': (lambda d: d.update(goes_to_coding=False), 'goes_to_coding is not true'),
            'an id of another specialty': (lambda d: d.update(id='ortho.procedure'), 'its specialty\'s prefix'),
            'a specialty outside the list': (lambda d: d.update(specialty='cardiology'), 'specialty is'),
            'the letter form': (lambda d: d.update(form='letter'), 'a letter prints in the report form'),
            'fixed text': (lambda d: d.update(fixed_text={'closing': 'Yours'}), 'fixed_text is not built'),
            'a tidy section': (lambda d: d['sections'][0].update(mode='tidy'), 'mode tidy'),
            'a fact of kind letter outside a letter': (lambda d: d['facts'][0].update(kind='letter'),
                                                       "a letter's facts are of kind letter"),
            'a sedation answer on a missing fact': (lambda d: d['sedation_elsewhere'].update(fact='sedation_minutes'),
                                                    'names a fact the template does not have'),
            'no additional comments last': (lambda d: d['sections'].pop(), 'does not end with an optional'),
            'a sedation time without its third answer': (lambda d: d.update(sedation_elsewhere=None),
                                                         'exactly when it asks the sedation time'),
            'a third answer without the sedation time': (
                lambda d: d.update(facts=[fact for fact in d['facts'] if fact['key'] != 'sedation_time']),
                'exactly when it asks the sedation time'),
            'a third answer on another fact': (lambda d: d['sedation_elsewhere'].update(fact='sedation_by'),
                                               'names a fact other than'),
            'a title with a superscript two': (lambda d: d.update(title='Procedure note \u00b2'), 'holds a digit'),
            'a label with a fraction': (lambda d: d['facts'][0].update(label='Side \u00bd'), 'holds a digit'),
            'a section title with a roman numeral': (lambda d: d['sections'][1].update(title='Indication \u2162'),
                                                     'holds a digit'),
            'a label with a full-width colon': (lambda d: d['facts'][0].update(label='Side\uff1aleft'),
                                                'holds a colon'),
            'a label with a semicolon': (lambda d: d['facts'][0].update(label='Side; left'),
                                         'holds a mark a name does not'),
            'a print title with a plus': (lambda d: d.update(print_title='Procedure Note+'),
                                          'holds the character U+002B'),
            'a sedation line with a superscript': (
                lambda d: d['sedation_elsewhere'].update(line='Moderate sedation: in the other note\u00b2.'),
                'holds a digit'),
        }
        for name, (change, fragment) in cases.items():
            with self.subTest(case=name):
                data = fresh2()
                change(data)
                self.refused(data, fragment)
        letter = {
            'a letter coded': (lambda d: d.update(goes_to_coding=True), 'a letter is never coded'),
            'a letter with a coding fact': (lambda d: d['facts'][0].update(kind='coding'),
                                            "a letter's facts are of kind letter"),
        }
        for name, (change, fragment) in letter.items():
            with self.subTest(case=name):
                data = fresh2('general.letter')
                change(data)
                self.refused(data, fragment)

    def test_a_null_sedation_answer_is_a_second_format_s_and_a_label_key_is_not_a_first_format_s(self):
        data = fresh2('general.consultation')
        self.assertIsNone(data['sedation_elsewhere'])
        library.validate(data)  # @2: no sedation-time question, no third answer
        gi = copy.deepcopy(library.load('gi.colonoscopy', 1).as_data())
        gi['sedation_elsewhere'] = None
        self.refused(gi, 'sedation_elsewhere is not an object')  # @1 keeps it required
        gi = copy.deepcopy(library.load('gi.colonoscopy', 1).as_data())
        gi['clinician_label'] = 'Surgeon'
        self.refused(gi, "unknown key 'clinician_label'")  # @1's label is its format's own, never data
        gi = copy.deepcopy(library.load('gi.colonoscopy', 1).as_data())
        gi['specialty'] = 'neurosurgery'
        self.refused(gi, 'specialty is')  # @1 is gastroenterology's alone


# --- the fixtures, lane N's view of a template, the routes and the access command -------------------------------------

class FixturesTests(LibraryCase):
    def test_one_fixture_per_d562_template_each_read_by_lane_n_and_kept_whole_by_the_confirmation(self):
        self.assertEqual(sorted(fixtures.FIXTURES), sorted(template.id for template in d562()))
        categories = set()
        for name, fixed in fixtures.FIXTURES.items():
            with self.subTest(fixture=name):
                self.assertTrue(library.is_enabled(*fixed.template, fixed.category))
                note_schema.read_answer(json.dumps(fixed.answer))
                text = ' '.join(fixed.segments)
                cut = views.doctor_transcript(text, SimpleNamespace(words=[]))['segments']
                self.assertEqual([segment['text'] for segment in cut], list(fixed.segments))
                categories.add(fixed.category)
        self.assertEqual(categories, set(CATEGORIES))  # the general set is walked in every category


class TemplateViewTests(LibraryCase):
    def test_lane_n_reads_the_clinician_label_and_the_coding_flag_from_lane_ts_record(self):
        cases = {'gi.colonoscopy': ('Endoscopist', True), 'neuro.lumbar_spine': ('Surgeon', True),
                 'general.consultation': ('Clinician', True), 'vein.duplex': ('Interpreting physician', True),
                 'general.letter': ('Clinician', False)}
        for template_id, (label, coded) in cases.items():
            with self.subTest(template=template_id):
                view = checks.TemplateView(library.load(template_id, 1))
                self.assertEqual((view.clinician_label, view.goes_to_coding), (label, coded))
        # a record without them (lane N's own stand-ins) reads as gastroenterology's: the endoscopist, coded
        view = checks.TemplateView({'id': 'gi.stand_in', 'version': 1, 'title': 'Stand-in', 'print_title': 'Stand-in',
                                    'sections': [{'key': 'procedure', 'title': 'Procedure', 'required': True,
                                                  'shape': 'paragraphs'}], 'facts': []})
        self.assertEqual((view.clinician_label, view.goes_to_coding), ('Endoscopist', True))


@override_settings(DICTATION='on', SYNTHETIC_ONLY=True, FILES_ENCRYPTION='off', FILES_KEK_FILE='')
class CategoryRouteTests(TestCase):
    """The start takes only a template the practice's category is offered; the page shell lists exactly those."""

    def practice_doctor(self, slug):
        practice = ds.practice(slug=slug)
        user, membership = ds.reviewer(practice)
        return practice, user, doctor_client(user)

    def start(self, client, template_id, version=2):
        body = {'client_key': str(uuid.uuid4()), 'template_id': template_id, 'template_version': version,
                'typed': typed(), 'synthetic_attestation': True}
        return client.post('/api/dictations', json.dumps(body), content_type='application/json')

    def test_a_start_with_a_template_the_practice_is_not_offered_is_refused_and_writes_nothing(self):
        cases = (('neurosurgery', 'gi.colonoscopy', 400), ('neurosurgery', 'ortho.arthroscopy', 400),
                 (GI, 'neuro.lumbar_spine', 400), ('orthopedic-surgery', 'vein.duplex', 400),
                 ('neurosurgery', 'neuro.lumbar_spine', 201), ('neurosurgery', 'general.letter', 201),
                 (GI, 'general.consultation', 201), ('orthopedic-surgery', 'ortho.joint_injection', 201))
        for slug, template_id, status in cases:
            with self.subTest(category=slug, template=template_id):
                practice, user, client = self.practice_doctor(slug)
                before = dm.Dictation.objects.count()
                response = self.start(client, template_id)
                self.assertEqual(response.status_code, status, response.content[:300])
                if status == 400:
                    self.assertEqual(response.json()['error'], views.SENTENCES['template_unavailable'])
                    self.assertEqual(dm.Dictation.objects.count(), before)
                else:
                    made = dm.Dictation.objects.get(pk=response.json()['id'])
                    self.assertEqual((made.template_id, made.template_sha256),
                                     (template_id, library.load(template_id, 2).sha256))

    def test_a_vein_practice_starts_vein_duplex_at_3_and_a_start_at_2_is_refused_and_writes_nothing(self):
        # lane B's T9: version 2 is offered no more (a page drawn before the switch names it: its start is
        # refused with the sentence, and the page's list, read again, names version 3)
        practice, user, client = self.practice_doctor('vascular-surgery-vein')
        before = dm.Dictation.objects.count()
        response = self.start(client, 'vein.duplex', 2)
        self.assertEqual(response.status_code, 400, response.content[:300])
        self.assertEqual(response.json()['error'], views.SENTENCES['template_unavailable'])
        self.assertEqual(dm.Dictation.objects.count(), before)
        response = self.start(client, 'vein.duplex', 3)
        self.assertEqual(response.status_code, 201, response.content[:300])
        made = dm.Dictation.objects.get(pk=response.json()['id'])
        self.assertEqual((made.template_id, made.template_version, made.template_sha256),
                         ('vein.duplex', 3, library.load('vein.duplex', 3).sha256))
        with override_settings(STORAGES=PLAIN_STATIC):
            shown = json.loads(client.get('/dictation/').context['templates_json'])
        self.assertEqual([item['version'] for item in shown if item['id'] == 'vein.duplex'], [3])

    def test_the_page_shell_offers_exactly_the_categorys_templates_and_says_which_are_coded(self):
        for slug in ('neurosurgery', 'orthopedic-surgery'):
            with self.subTest(category=slug):
                practice, user, client = self.practice_doctor(slug)
                with override_settings(STORAGES=PLAIN_STATIC):
                    response = client.get('/dictation/')
                self.assertEqual(response.status_code, 200)
                shown = json.loads(response.context['templates_json'])
                self.assertEqual([(item['id'], item['version']) for item in shown], list(library.offered(slug)))
                self.assertEqual({item['id']: item['coded'] for item in shown}['general.letter'], False)
                self.assertTrue(all(item['coded'] for item in shown if item['id'] != 'general.letter'))


class AccessCommandGeneralSetTests(SimpleTestCase):
    """`manage.py dictation_access` switches a practice on only where it has templates: its own folder, or the general
    set's, which every category is offered (D562)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.library = Path(self.tmp.name) / 'library'
        (self.library / 'gastroenterology').mkdir(parents=True)
        (self.library / 'gastroenterology' / 'gi.colonoscopy@1.json').write_text('{}', encoding='utf-8')
        patcher = mock.patch.object(access_command, 'library_dir', return_value=self.library)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_the_general_set_serves_a_category_without_a_folder_of_its_own(self):
        self.assertFalse(access_command.has_library('cardiology'))  # the control: no general set yet
        (self.library / 'general').mkdir()
        self.assertFalse(access_command.has_library('cardiology'))  # an empty folder is no library
        (self.library / 'general' / 'general.letter@1.json').write_text('{}', encoding='utf-8')
        for slug in ('cardiology', 'neurosurgery', 'gastroenterology'):
            self.assertTrue(access_command.has_library(slug), slug)
        for slug in ('../library/general', 'Cardiology', '', None):
            self.assertFalse(access_command.has_library(slug), slug)
        shutil.rmtree(self.library / 'general')
        (self.library / 'general').symlink_to(self.library / 'gastroenterology', target_is_directory=True)
        self.assertFalse(access_command.has_library('cardiology'))  # a linked general folder is no library

    def test_the_real_library_has_a_folder_for_each_category_and_the_general_set(self):
        patcher = mock.patch.object(access_command, 'library_dir', return_value=library.LIBRARY)
        patcher.start()
        self.addCleanup(patcher.stop)
        for slug in CATEGORIES + ('cardiology',):
            self.assertTrue(access_command.has_library(slug), slug)
        for folder in library.FOLDERS:
            self.assertTrue((library.LIBRARY / folder).is_dir(), folder)
