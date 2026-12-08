"""A one-click answer never prints a statement about something its question did not single out (FID2R-1 and FID2R-2 of
Dictation's refutation round 2; laneINT2/REVIEW-REPAIR-2.md; T-D-13).

Lane N prints "<label>: not done." or "<label>: not applicable." for the doctor's one-click answer. Round 2 showed two
ways that line says what nobody said: a question that asks two things ("Which joint, on which side?") prints one line
for both, so his true answer about the side states the joint does not apply too (HIGH); and a choice or value question
every such note answers ("Was the treatment closed, open or percutaneous?") offers lines that can never read true
(MEDIUM). Whether a question asks one thing, whether its label names that thing, and whether each fixed answer can read
true are judgments of meaning: the product holds no word list (SPEC 2.4, D568), and the templates' own word check had
passed the comma-joined question and pinned it as a control. So every template was read once, offline, by a Fable
reviewer (laneINT2/repair2/review/: the brief, its 228 verdicts), its answers applied as each template's version 2 in
the format dictation-template@3 - every question carries `answers`, the fixed answers it offers - with three joined
questions it had kept as one overruled and split (round 2's finding), and the verdicts pinned here
(tests/dictation_template_review.json): a question offered to a practice is exactly a reviewed one, judged to ask one
thing named by its label, and offers exactly the fixed answers judged able to read true. A template edited after the
review fails here until it is reviewed again. vein.duplex@3 (lane B's T9: format @4, its tables) asks version 2's
questions word for word, so their reviewed rows carry over to it unchanged (its pin's rows are version 2's), and version
2, offered no more, leaves the pin. Synthetic data only; no AI call (NOTE_MODE replay)."""
from __future__ import annotations

import copy
import json
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.test import SimpleTestCase, override_settings

from dictation import library
from dictation import models as dm
from dictation.note import checks, replay_answers
from tests import dictation_support as ds
from tests import dictation_template_fixtures as fixtures
from tests import test_dictation_template_sign as template_sign

PIN = json.loads((Path(settings.BASE_DIR) / 'tests' / 'dictation_template_review.json').read_text(encoding='utf-8'))
ND, NA = 'not_done', 'not_applicable'
CATEGORIES = tuple(library.OFFERED)


def offered_pairs() -> list:
    pairs = []
    for category in CATEGORIES:
        for pair in library.offered(category):
            if pair not in pairs:
                pairs.append(pair)
    return pairs


FIELDS = ('key', 'kind', 'scope', 'section', 'ask', 'label', 'applies', 'answers', 'why')  # every field of a question


def asked(template) -> list:
    """Each question of ``template`` whole (DR2AT-2 of this repair's attack: a pin of five fields let a question's scope
    move unpinned - a per-finding question asked once per note)."""
    return [{'key': fact.key, 'kind': fact.kind, 'scope': fact.scope, 'section': fact.section, 'ask': fact.ask,
             'label': fact.label, 'applies': fact.applies,
             'answers': list(fact.answers) if fact.answers is not None else None, 'why': fact.why}
            for fact in template.facts]


class LibraryCase(SimpleTestCase):
    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)


class ReviewPinTests(LibraryCase):
    def test_every_question_a_practice_is_offered_is_the_reviewed_one(self):
        pairs = offered_pairs()
        self.assertEqual(len(pairs), 27)
        self.assertEqual(sorted(PIN['templates']), sorted(f'{template_id}@{version}' for template_id, version in pairs))
        for template_id, version in pairs:
            template = library.load(template_id, version)
            with self.subTest(template=template.ref):
                # every question offered carries its answers: format @3, or @4 - @3 and its tables (lane B's T9)
                self.assertIn(template.format, (library.FORMAT_3, library.FORMAT_4))
                rows = [row for row in PIN['templates'][template.ref] if not row.get('dropped')]
                self.assertEqual(asked(template), [{name: row[name] for name in FIELDS} for row in rows])

    def test_vein_duplex_3_asks_version_2s_reviewed_questions_word_for_word_and_version_2_leaves_the_pin(self):
        # lane B's T9 (BUILD-PLAN 3.2): version 3 changes two sections' shape and cues and no question, so the
        # review's verdicts on version 2's questions are its verdicts; any question of it edited fails here
        two, three = library.load('vein.duplex', 2), library.load('vein.duplex', 3)
        self.assertEqual(three.format, library.FORMAT_4)
        self.assertEqual(asked(three), asked(two))
        rows = [row for row in PIN['templates']['vein.duplex@3'] if not row.get('dropped')]
        self.assertEqual(asked(three), [{name: row[name] for name in FIELDS} for row in rows])
        self.assertNotIn('vein.duplex@2', PIN['templates'])  # offered no more; it still loads for a draft written in it
        self.assertIn(('vein.duplex', 3), offered_pairs())
        self.assertNotIn(('vein.duplex', 2), offered_pairs())

    def test_every_offered_question_asks_one_thing_named_by_its_label_and_offers_only_fixed_answers_that_read_true(self):
        for ref, rows in PIN['templates'].items():
            for row in rows:
                if row.get('dropped'):
                    continue
                with self.subTest(template=ref, question=row['key']):
                    judged = row['judgment']
                    self.assertTrue(judged['one_thing'], row['ask'])
                    self.assertTrue(judged['label_names_exactly_it'], row['label'])
                    self.assertFalse(judged['presence_question'], row['ask'])
                    self.assertEqual(row['answers'], ([ND] if judged['not_done_reads_true'] else [])
                                     + ([NA] if judged['not_applicable_reads_true'] else []))
                    if NA in row['answers']:
                        self.assertTrue(row['applies'], 'Not applicable only where the question can not apply')

    def test_the_review_read_every_question_of_version_one_once(self):
        for ref, rows in PIN['templates'].items():
            template_id = ref.split('@')[0]
            first = library.load(template_id, 1)
            with self.subTest(template=ref):
                read = []
                for row in rows:
                    if not read or read[-1] != row['from']['key']:
                        read.append(row['from']['key'])
                self.assertEqual(read, [fact.key for fact in first.facts])
                for row in rows:
                    if row.get('dropped'):  # only a question of presence, which is dictated in its section
                        self.assertTrue(row['from']['review']['presence_question'], row['from']['key'])
                    elif row['source'] == 'override':  # a joined question the review kept as one: round 2's FID2R-1
                        self.assertIn('FID2R-1', row['reason'])

    def test_the_round_two_cases_are_asked_one_thing_at_a_time_and_the_value_questions_take_no_fixed_line(self):
        def fact(ref, key):
            return library.load(*ref.split('@')[:1], int(ref.split('@')[1])).fact(key)

        def answers(ref, key):
            return list(fact(ref, key).answers)
        # FID2R-1: the joined questions are each two questions; the side takes Not applicable where a site can be
        # midline (a joint injection, a cranial region), and nowhere else
        for ref in ('ortho.joint_injection@2', 'ortho.arthroscopy@2', 'ortho.arthroplasty@2'):
            with self.subTest(template=ref):
                labels = [f.label for f in library.load(ref.split('@')[0], 2).facts]
                self.assertNotIn('Joint and side', labels)
                self.assertEqual((fact(ref, 'joint').ask, fact(ref, 'side').ask), ('Which joint?', 'Which side?'))
                self.assertEqual(answers(ref, 'joint'), [])
        self.assertEqual(answers('ortho.joint_injection@2', 'side'), [NA])
        self.assertEqual(answers('ortho.arthroscopy@2', 'side'), [])
        self.assertEqual(answers('neuro.cranial@2', 'region'), [])
        self.assertEqual(answers('neuro.cranial@2', 'side'), [NA])
        self.assertNotIn('Side and location', [f.label for f in library.load('neuro.cranial', 2).facts])
        for ref in ('vein.thermal_ablation@2', 'vein.nonthermal_ablation@2'):
            self.assertEqual((answers(ref, 'vein'), answers(ref, 'leg')), ([], []))
        # FID2R-2's lines: a choice or a value every such note has is answered by typing
        for ref, key in (('ortho.fracture_fixation@2', 'treatment'), ('ortho.fracture_fixation@2', 'fixation'),
                         ('bariatric.follow_up@2', 'operation'), ('general.consultation@2', 'visit_type'),
                         ('general.consultation@2', 'problems'), ('general.consultation@2', 'risk'),
                         ('general.letter@2', 'subject'), ('general.letter@2', 'next_step')):
            with self.subTest(template=ref, question=key):
                self.assertEqual(answers(ref, key), [])
        # DR2AT-1 (this repair's own attack): the same class in five more shapes - each part its own question now
        for ref in ('bariatric.gastric_bypass@2', 'bariatric.sleeve_gastrectomy@2', 'neuro.acdf@2', 'neuro.cranial@2',
                    'neuro.lumbar_spine@2', 'ortho.arthroplasty@2', 'ortho.arthroscopy@2', 'ortho.fracture_fixation@2'):
            with self.subTest(template=ref):
                self.assertEqual((fact(ref, 'assistants').label, fact(ref, 'co_surgeons').label),
                                 ('Assistants', 'Co-surgeons'))
                self.assertEqual((answers(ref, 'assistants'), answers(ref, 'co_surgeons')), ([NA], [NA]))
        for ref in ('neuro.lumbar_spine@2', 'ortho.arthroplasty@2'):
            self.assertEqual((fact(ref, 'navigation').label, fact(ref, 'robot').label), ('Navigation', 'Robotic assistance'))
        self.assertEqual([fact('neuro.office_visit@2', key).label for key in ('warning_symptoms', 'warning_saddle',
                                                                               'warning_weakness')],
                         ['Bowel or bladder change screen', 'Saddle numbness screen', 'Worsening weakness screen'])
        self.assertEqual((answers('bariatric.gastric_bypass@2', 'mesenteric_defects'), answers('gi.egd@2', 'photo_landmarks')),
                         ([], []))
        for ref, rows in PIN['templates'].items():
            for row in rows:
                with self.subTest(template=ref, question=row.get('key')):
                    self.assertNotIn(row.get('label'), ('Assistants and co-surgeons', 'Navigation or robot',
                                                        'Warning symptom screen'))
        # "Tests and records" was two acts under one line: each is its own question, and "not done" reads true of each
        self.assertEqual((answers('general.consultation@2', 'data_reviewed'),
                          answers('general.consultation@2', 'data_ordered')), ([ND], [ND]))
        # the templates' own HIGH A1 shape in gastroenterology's: "Any adverse event, and what was done?" is not asked
        # (complications are dictated in their required section)
        for ref in ('gi.colonoscopy@2', 'gi.egd@2'):
            self.assertNotIn('complications', [f.key for f in library.load(ref.split('@')[0], 2).facts])


class Format3Tests(LibraryCase):
    def fresh(self):
        return copy.deepcopy(library.load('general.procedure', 2).as_data())

    def refused(self, data, fragment):
        with self.assertRaises(library.TemplateRefused) as caught:
            library.validate(data)
        self.assertIn(fragment, caught.exception.reason)

    def test_the_answers_are_structure_checked_and_not_applicable_needs_an_applies_text(self):
        library.validate(self.fresh())
        side = next(i for i, fact in enumerate(self.fresh()['facts']) if fact['key'] == 'side')
        consent = next(i for i, fact in enumerate(self.fresh()['facts']) if fact['key'] == 'consent')
        cases = {
            'no answers': (lambda d: d['facts'][side].pop('answers'), "lacks the key 'answers'"),
            'answers not a list': (lambda d: d['facts'][side].update(answers='not_applicable'), 'is not a list'),
            'an unknown answer': (lambda d: d['facts'][side].update(answers=['not_sure']), "names 'not_sure'"),
            'out of order': (lambda d: d['facts'][side].update(answers=[NA, ND]), 'out of order'),
            'a repeat': (lambda d: d['facts'][side].update(answers=[NA, NA]), 'repeats an answer'),
            'not applicable with no applies text': (lambda d: d['facts'][consent].update(answers=[ND, NA]),
                                                    'no applies text'),
            'answers on a version two record': (lambda d: d.update(schema=library.FORMAT_2), "unknown key 'answers'"),
        }
        for name, (change, fragment) in cases.items():
            with self.subTest(case=name):
                data = self.fresh()
                change(data)
                self.refused(data, fragment)

    def test_lane_n_offers_exactly_the_answers_a_question_carries_and_both_on_an_older_record(self):
        def choices(template, key):
            view = checks.TemplateView(template)
            evaluation = checks.Evaluation.__new__(checks.Evaluation)
            evaluation.doctor_answers, evaluation.template = {}, view
            evaluation.find_sentence = lambda _sentence: None
            return evaluation._slot_state(view.fact[key], '', [])['choices']
        injection = library.load('ortho.joint_injection', 2)
        self.assertEqual(choices(injection, 'joint'), ['typed'])
        self.assertEqual(choices(injection, 'side'), ['typed', NA])
        self.assertEqual(choices(injection, 'consent'), ['typed', ND])
        self.assertEqual(choices(injection, 'aspirate_tests'), ['typed', ND, NA])
        older = library.load('ortho.joint_injection', 1)  # a note made in version 1 is answered as it was
        self.assertEqual(choices(older, 'joint_side'), ['typed', ND, NA])


# --- the round's own reproductions, through the real lanes and the shipped page ---------------------------------------

def offered_version(template_id, category):
    return dict(library.offered(category))[template_id]


@override_settings(BILLING='off')
class MidlineSiteTests(template_sign.TemplateSignTests):
    """FID2R-1 as the verifier ran it: a midline site dictated, the writer finds the side not said, the doctor presses
    Not applicable on the side's question - the signed line speaks of the side alone."""

    def walk_midline(self, name, category, segments, version_one_facts, version_two_facts, side_keys):
        version = offered_version(name, category)
        template = library.load(name, version)
        keys = {fact.key for fact in template.facts}
        facts = version_two_facts if keys >= set(version_two_facts) else version_one_facts
        fixed = fixtures.build(name, category, segments, facts, version=version)
        with mock.patch.dict(fixtures.FIXTURES, {name: fixed}):
            self.enter(name)
            with mock.patch.dict(replay_answers.FIXED, {name: fixed}):
                dictation, template = self.replayed(name)
        side = next(key for key in side_keys if key in keys)
        chosen, pressed = {}, []
        for _ in range(40):
            detail = self.detail(dictation)
            page = self.drawn(detail)
            if page['count']['signable']:
                break
            review = detail['review']
            target = next((item for item in review['items']
                           if any(choice['op'].get('fact') == side for choice in item['choices'])), None)
            if target is not None:
                choices = {choice['choice'] for choice in target['choices']}
                pressed.append(sorted(choices))
                dataset = next(button['dataset'] for button in page['buttons']
                               if button['dataset'].get('item') == target['id']
                               and button['dataset'].get('choice') == NA)
                typed = None
            else:
                dataset, typed = self.next_click(review, page['buttons'], chosen)
            self.assertEqual(self.send(self.click(detail, dataset, typed)).status_code, 200)
        self.assertTrue(pressed, 'the side was asked')
        detail = self.detail(dictation)
        detail, _page = self.checked(dictation, detail, self.drawn(detail))  # D609: the lines he chose, checked first
        sign = self.click(detail, {'action': 'sign-go'})
        self.assertEqual(self.send(sign).status_code, 200)
        return dm.NoteSignature.objects.get(dictation=dictation).text

    def test_a_joint_injection_of_the_pubic_symphysis_signs_side_not_applicable_and_nothing_of_the_joint(self):
        signed = self.walk_midline(
            'ortho.joint_injection', 'orthopedic-surgery', [
                ('procedure', 'procedure', 'Procedure was an injection of the pubic symphysis.'),
                ('indication', 'indication', 'Pain over the pubic symphysis after a fall.'),
                ('technique', 'technique', 'Forty milligrams of triamcinolone with lidocaine under fluoroscopy.'),
                ('complications', 'complications', 'There were no complications.'),
            ], {'joint_side': ('partly', 'procedure')}, {'joint': ('dictated', 'procedure')}, ('side', 'joint_side'))
        lines = [line.strip() for line in signed.split('\n')]
        self.assertIn('Side: not applicable.', lines)
        self.assertNotIn('Joint and side: not applicable.', lines)
        self.assertFalse([line for line in lines if line.startswith('Joint') and line.endswith(': not applicable.')])

    def test_a_midline_cranial_approach_signs_side_not_applicable_and_nothing_of_the_region(self):
        signed = self.walk_midline(
            'neuro.cranial', 'neurosurgery', [
                ('preop', 'preop_diagnosis', 'Preoperative diagnosis is a vermis mass.'),
                ('procedure', 'procedure', 'Procedure was a midline suboccipital craniotomy for resection of the vermis '
                                           'mass.'),
                ('anesthesia', 'anesthesia', 'General anesthesia by the anesthesia team.'),
                ('complications', 'complications', 'There were no complications.'),
            ], {'side_location': ('partly', 'procedure')}, {'region': ('dictated', 'procedure')},
            ('side', 'side_location'))
        lines = [line.strip() for line in signed.split('\n')]
        self.assertIn('Side: not applicable.', lines)
        self.assertNotIn('Side and location: not applicable.', lines)


for _name in list(vars(template_sign.TemplateSignTests)):
    if _name.startswith('test_'):
        setattr(MidlineSiteTests, _name, None)


@override_settings(BILLING='off')
class ValueQuestionTests(template_sign.TemplateSignTests):
    """FID2R-2: a choice or a value every such note has, flagged at review, is answered by typing - no one-click line."""

    def test_a_choice_every_such_note_has_offers_only_type_it(self):
        # one question per template: a replayed answer is stored once per request (its fixation, the pin test above)
        for name, key in (('ortho.fracture_fixation', 'treatment'), ('bariatric.follow_up', 'operation'),
                          ('general.consultation', 'visit_type'), ('general.letter', 'subject')):
            with self.subTest(template=name, question=key):
                fixed = fixtures.FIXTURES[name]
                answer = copy.deepcopy(fixed.answer)
                for given in answer['facts']:
                    if given['fact'] == key:  # the writer judges it not dictated
                        given.update(status='not_dictated', sources=[], missing='Not said in this dictation.')
                changed = replay_answers.FixedDictation(template=fixed.template, segments=fixed.segments,
                                                        answer=answer, category=fixed.category)
                with mock.patch.dict(fixtures.FIXTURES, {name: changed}):
                    self.enter(name)
                    with mock.patch.dict(replay_answers.FIXED, {name: changed}):
                        dictation, _template = self.replayed(name)
                review = self.detail(dictation)['review']
                item = next(item for item in review['items']
                            if any(choice['op'].get('fact') == key for choice in item['choices']))
                self.assertEqual([choice['choice'] for choice in item['choices']], ['typed'])


for _name in list(vars(template_sign.TemplateSignTests)):
    if _name.startswith('test_'):
        setattr(ValueQuestionTests, _name, None)


@override_settings(BILLING='off')
class JudgedFindingTests(template_sign.TemplateSignTests):
    """FID2R-3 (LOW): a question asked of each finding, judged from the doctor's words in two findings, lists two rows
    the page told apart by nothing; each now names its finding, as its flag does."""

    def test_each_findings_judged_fact_names_its_finding(self):
        name, category = 'ortho.arthroscopy', 'orthopedic-surgery'
        version = offered_version(name, category)
        fixed = fixtures.build(name, category, [
            ('procedure', 'procedure', 'Procedure was a right knee arthroscopy with partial meniscectomy.'),
            ('medial', 'findings', 'A medial meniscus tear was debrided.'),
            ('lateral', 'findings', 'A lateral meniscus fray was debrided.'),
            ('complications', 'complications', 'There were no complications.'),
        ], {'finding_treatment': {1: ('dictated', 'medial'), 2: ('dictated', 'lateral')}}, version=version)
        with mock.patch.dict(fixtures.FIXTURES, {name: fixed}):
            self.enter(name)
            with mock.patch.dict(replay_answers.FIXED, {name: fixed}):
                dictation, _template = self.replayed(name)
        review = self.detail(dictation)['review']
        judged = [fact for fact in review['facts'] if fact['fact'] == 'finding_treatment']
        self.assertEqual([fact['state'] for fact in judged], ['resolved', 'resolved'])
        self.assertEqual([fact.get('where') for fact in judged], ['Findings, item 1', 'Findings, item 2'])
        self.assertEqual(self.contract_problems(review, 'review'), [])
        self.assertEqual([fact.get('where') for fact in review['facts'] if fact['item'] == ''],
                         [''] * len([fact for fact in review['facts'] if fact['item'] == '']))


for _name in list(vars(template_sign.TemplateSignTests)):
    if _name.startswith('test_'):
        setattr(JudgedFindingTests, _name, None)
