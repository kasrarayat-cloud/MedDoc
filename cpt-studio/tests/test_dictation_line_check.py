"""D609 (the lead's decision after round 3 of Dictation's refutation; laneINT2/REVIEW-REPAIR-3.md): the mechanism that
answers the fixed-line class, which round 3 found for the fourth time (A1, FID2R-1, DR2AT-1, then D3T-1 to D3T-4).

1. Every one-click answer's button is the exact line it adds ("Add: Fusion: not done."), and the review marks every
   fixed line the doctor chose: a click is the doctor confirming that sentence.
2. Before Sign, one Fable read (dictation.note.linecheck, through the note writer's provider path and discipline)
   checks every chosen fixed line against the dictated words and the note; a line it finds contradicted becomes a
   must-act item quoting both ("You dictated: '...'. This line says: '...'."), answered Keep the line or Remove it.
   Signing is blocked only by that unresolved item, never by billing.

The walks run every lane for real - lane T's write_note stage (NOTE_MODE replay), lane A's detail read, the shipped
dictation.js through the sign path's driver (its buttons, its requests), lane N's checks, the check on lane W's own
run_job, Sign, lane R's hand-off - on the round's own shapes, the check's verdict replayed: the agent's judgment is
Fable's, measured only live (the paid pairs). Each walk FAILS on 838421128 on its first behaviour assertion: there the
page's Sign signs the contradicted line at once, with nothing asked. Synthetic data only; no AI or speech call.

Lane B's B1 (BUILD-PLAN 3.6, T6 and T7): the check over each row walked the same way on a note holding tables
(RowCheckWalkTests, the made-up @4 fixture as tests/test_dictation_sign_path.TableSignPathTests walks it): the page's
Sign asks for the check of the rows, a row the check doubts is a must-act item the page draws with its own buttons, a
Sign made by hand while it is open is refused, and only the doctor's answer on the page lets the note be signed. Each
walk FAILS on c10e047a6 first where the check the page's Sign asks for has read no row: no row item is ever drawn."""
from __future__ import annotations

import copy
import hashlib
import json
from unittest import mock

from django.test import SimpleTestCase, override_settings

from dictation import models as dm
from dictation.note import replay_answers
from studio import client_contract
from tests import dictation_template_fixtures as fixtures
from tests import test_dictation_sign_path as sign_path
from tests import test_dictation_template_sign as template_sign
from tests.dictation_table_support import AutomaticRowCheck  # D833 (B): (A) is tested with its gate on

D, NA = fixtures.D, fixtures.NA

NEURO_VISIT = [
    ('reason', 'reason', 'New patient seen for low back and left leg pain.'),
    ('hpi', 'hpi', 'Um, the pain goes down the left leg for two months, she has no trouble passing urine, no saddle '
                   'numbness and no new weakness.'),
    ('exam', 'exam', 'Strength is five out of five in both legs and the reflexes are symmetric.'),
    ('imaging', 'imaging', 'I reviewed the lumbar MRI images myself, which show an L5-S1 disc herniation.'),
    ('assessment', 'assessment', 'Left S1 radiculopathy from a disc herniation.'),
    ('plan', 'plan', 'Physical therapy and an epidural injection referral.'),
]
NEURO_VISIT_FACTS = {'visit_type': D('reason'), 'requester': NA('reason'), 'warning_symptoms': ('partly', 'hpi'),
                     'warning_saddle': D('hpi'), 'warning_weakness': D('hpi'), 'imaging_reviewed': D('imaging'),
                     'report_back': NA('reason'), 'problems': D('assessment'), 'risk': D('plan')}
LUMBAR = [
    ('preop', 'preop_diagnosis', 'Preoperative diagnosis is lumbar stenosis with spondylolisthesis at L4-L5.'),
    ('postop', 'postop_diagnosis', 'Postoperative diagnosis is the same.'),
    ('procedure', 'procedure', 'Procedure was a first time L4-L5 laminectomy on both sides and a transforaminal interbody '
                               'fusion at L4-L5 with pedicle screws from L4 to L5, one interbody cage and local autograft.'),
    ('team', 'team', 'No assistant and no co-surgeon.'),
    ('anesthesia', 'anesthesia', 'General anesthesia was given by the anesthesia team.'),
    ('indications', 'indications', 'Leg pain and claudication for one year despite therapy and injections.'),
    ('technique', 'technique', 'Uh, the patient was prone, the level was confirmed with fluoroscopy, no navigation, no '
                               'robot and no microscope were used.'),
    ('findings', 'findings', 'There was severe stenosis at L4-L5.'),
    ('implants', 'implants', 'Pedicle screws and rods at L4 and L5 and one interbody cage at L4-L5.'),
    ('specimens', 'specimens', 'There were no specimens.'),
    ('ebl', 'ebl', 'Estimated blood loss two hundred milliliters.'),
    ('complications', 'complications', 'No complications and no dural tear.'),
]
LUMBAR_FACTS = {'levels': D('procedure'), 'side': D('procedure'), 'approach': D('procedure'),
                'decompression': D('procedure'), 'discectomy': D('procedure'), 'fusion': ('partly', 'procedure'),
                'revision': D('procedure'), 'instrumentation': D('procedure'), 'instrumentation_span': D('procedure'),
                'interbody_device': D('procedure'), 'interbody_interspaces': D('procedure'), 'graft': D('procedure'),
                'level_confirmation': D('technique'), 'navigation': D('technique'), 'robot': D('technique'),
                'microscope': D('technique'), 'assistants': NA('team'), 'co_surgeons': NA('team')}
THERMAL = [
    ('procedure', 'procedure', 'Procedure was radiofrequency ablation of the right great saphenous vein and of the right '
                               'anterior accessory saphenous vein.'),
    ('indication', 'indication', 'Indication is symptomatic reflux after a failed trial of stockings.'),
    ('consent', 'consent', 'Consent was obtained and a time out was done.'),
    ('anesthesia', 'anesthesia', 'Tumescent anesthesia was given by me with no sedation.'),
    ('technique', 'technique', 'Uh, the tip was placed two centimeters from the junction under ultrasound and forty '
                               'centimeters were treated in seven cycles at the radiofrequency setting.'),
    ('findings', 'findings', 'The deep vein junction was checked with ultrasound after the ablation and was clear.'),
    ('complications', 'complications', 'No complications.'),
]
THERMAL_FACTS = {'vein': D('procedure'), 'leg': D('procedure'), 'device': D('procedure'), 'tip_position': D('technique'),
                 'energy': D('technique'), 'length': D('technique'), 'sedation_by': D('anesthesia'),
                 'sedation_time': NA('anesthesia'), 'consent': D('consent'), 'time_out': D('consent'),
                 'deep_vein_check': D('findings'), 'other_vein': ('partly', 'procedure')}
BYPASS = [
    ('preop', 'preop_diagnosis', 'Preoperative diagnosis is morbid obesity with BMI forty five.'),
    ('postop', 'postop_diagnosis', 'Postoperative diagnosis is the same.'),
    ('procedure', 'procedure', 'Procedure was a laparoscopic Roux en Y gastric bypass, converted to open because of '
                               'dense adhesions.'),
    ('team', 'team', 'No assistant and no co-surgeon.'),
    ('anesthesia', 'anesthesia', 'General anesthesia by the anesthesia team.'),
    ('indications', 'indications', 'BMI forty five with diabetes after a supervised program.'),
    ('technique', 'technique', 'Uh, a thirty milliliter pouch, a one hundred fifty centimeter Roux limb and a fifty '
                               'centimeter biliopancreatic limb, both mesenteric defects closed, and a negative leak test.'),
    ('findings', 'findings', 'Dense adhesions in the upper abdomen.'),
    ('specimens', 'specimens', 'No specimens.'),
    ('ebl', 'ebl', 'Estimated blood loss one hundred milliliters.'),
    ('complications', 'complications', 'No complications.'),
]
BYPASS_FACTS = {'approach': D('procedure'), 'conversion': D('procedure'), 'roux_limb': D('technique'),
                'bp_limb': D('technique'), 'pouch': D('technique'), 'mesenteric_defects': D('technique'),
                'leak_test': D('technique'), 'leak_result': D('technique'), 'assistants': NA('team'),
                'co_surgeons': NA('team')}


@override_settings(BILLING='off')
class LineCheckWalkTests(template_sign.TemplateSignTests):

    def to_target(self, name, category, segments, facts, target, press, *, missing, status='partly'):
        """A replayed dictation of ``name`` whose fact ``target`` the writer answered ``status`` (``missing`` its words);
        ``press`` pressed on it with the page's own button and every other open part by the harness's own clicks.
        Answers (dictation, the pressed button's label, the detail then)."""
        fixed = fixtures.build(name, category, segments, facts, version=2)  # the target: (partly, tag) or None
        answer = copy.deepcopy(fixed.answer)
        hit = 0
        for given in answer['facts']:
            if given['fact'] == target and given['item'] == 0:
                given['status'], given['missing'] = status, missing
                if status == 'not_dictated':
                    given['sources'] = []
                hit += 1
        self.assertEqual(hit, 1, 'the target is answered once by the writer')
        fixed = replay_answers.FixedDictation(template=fixed.template, segments=fixed.segments, answer=answer,
                                              category=fixed.category)
        with mock.patch.dict(fixtures.FIXTURES, {name: fixed}):
            self.enter(name)
            with mock.patch.dict(replay_answers.FIXED, {name: fixed}):
                dictation, _template = self.replayed(name)
        label, chosen = None, {}
        for _ in range(80):
            detail = self.detail(dictation)
            page = self.drawn(detail)
            if page['count']['signable']:
                break
            review = detail['review']
            mine = next((item for item in review['items'] if label is None
                         and any(choice['op'].get('fact') == target for choice in item['choices'])), None)
            if mine is not None:
                button = next(button for button in page['buttons'] if button['dataset'].get('item') == mine['id']
                              and button['dataset'].get('choice') == press)
                label, dataset, typed = button['label'], button['dataset'], None
            else:
                dataset, typed = self.next_click(review, page['buttons'], chosen)
            self.assertEqual(self.send(self.click(detail, dataset, typed)).status_code, 200)
        self.assertIsNotNone(label, 'the target question was asked')
        return dictation, label, self.detail(dictation)

    def page_sign(self, dictation, detail):
        """The page's own Sign then the box's Sign (the walk's click), its one request sent: the response."""
        return self.send(self.click(detail, {'action': 'sign-go'}))

    def assertNotSignedBeforeTheCheck(self, dictation, detail):
        """The behaviour 838421128 lacks: the page's Sign does not sign a note whose chosen line was never checked
        against the dictation - it asks for the check (D609 2), and nothing is signed."""
        response = self.page_sign(dictation, detail)
        self.assertFalse(dm.NoteSignature.objects.filter(dictation=dictation).exists(),
                         'a fixed line the doctor chose was signed before it was checked against his dictation')
        self.assertEqual(response.status_code, 200, response.content[:300])
        self.assertEqual(response.json()['state'], 'checking')
        return response

    def contradicted(self, dictation, line, quote):
        """The check run on lane W's own loop, its verdict replayed: ``line`` contradicted by ``quote``; the detail."""
        from tests import dictation_line_check as lc  # D609's support: only reached past the behaviour above
        self.assertEqual(lc.run_queued(dictation, {line: quote}), dm.DictationJob.SUCCEEDED)
        return self.detail(dictation)

    def line_item(self, detail, line):
        found = [item for item in detail['review']['items'] if item['kind'] == 'line'
                 and item['label'].endswith(f"This line says: '{line}'.")]
        self.assertEqual(len(found), 1, detail['review']['items'])
        return found[0]

    def assertSignRefusedWhileOpen(self, dictation, detail):
        """A Sign of exactly the drawn note, made by hand while the line item is open: refused, writing nothing."""
        body = self.page(detail, {'kind': 'digest'})['body']
        by_hand = {'url': f'/api/dictations/{dictation.pk}/sign', 'method': 'POST',
                   'headers': {'Accept': 'application/json', client_contract.HEADER: client_contract.VERSION,
                               'Content-Type': 'application/json'}, 'body': body}
        self.assertRefused(self.send(by_hand), 409, 'open')
        self.assertFalse(dm.NoteSignature.objects.filter(dictation=dictation).exists())

    def answer_item(self, dictation, detail, item, choice):
        page = self.drawn(detail)
        button = next(button for button in page['buttons'] if button['dataset'].get('item') == item['id']
                      and button['dataset'].get('choice') == choice)
        self.assertEqual(button['label'], {'line_keep': 'Keep the line', 'line_remove': 'Remove it'}[choice])
        self.assertEqual(self.send(self.click(detail, button['dataset'])).status_code, 200)
        return self.detail(dictation)

    # --- D3T-1: "Bowel or bladder change screen: not done." under a dictated bladder screen ---------------------------
    def test_d3t1_the_bladder_screen_line_is_checked_and_its_contradiction_must_be_answered_remove_takes_it_out(self):
        line = 'Bowel or bladder change screen: not done.'
        dictation, label, detail = self.to_target('neuro.office_visit', 'neurosurgery', NEURO_VISIT, NEURO_VISIT_FACTS,
                                                  'warning_symptoms', 'not_done', missing='Bowel control is not said.')
        self.assertNotSignedBeforeTheCheck(dictation, detail)
        self.assertEqual(label, f'Add: {line}', 'the button is the exact line it adds (D609 1)')
        self.assertIn(line, [each['text'] for each in detail['review']['lines'] if each['fixed']], 'his line is marked')
        detail = self.contradicted(dictation, line, 'she has no trouble passing urine')
        item = self.line_item(detail, line)
        self.assertEqual(item['label'], f"You dictated: 'she has no trouble passing urine'. This line says: '{line}'.")
        self.assertEqual([choice['choice'] for choice in item['choices']], ['line_keep', 'line_remove'])
        self.assertFalse(self.drawn(detail)['count']['signable'])
        self.assertSignRefusedWhileOpen(dictation, detail)
        # Remove it: the line goes, and its question is asked again (his true answer there is his to type)
        detail = self.answer_item(dictation, detail, item, 'line_remove')
        self.assertNotIn(line, detail['review']['shown_text'])
        self.assertTrue(any(each['kind'] == 'flag' and any(choice['op'].get('fact') == 'warning_symptoms'
                                                           for choice in each['choices'])
                            for each in detail['review']['items']), 'the question is asked again')
        self.assertFalse(dm.NoteSignature.objects.filter(dictation=dictation).exists())

    # --- D3T-3: "Fusion: not done." under a dictated fusion (and the doctor's Keep) ---------------------------------
    def test_d3t3_the_fusion_line_is_checked_and_signs_only_after_the_doctor_keeps_it_by_its_own_finding(self):
        line = 'Fusion: not done.'
        dictation, label, detail = self.to_target('neuro.lumbar_spine', 'neurosurgery', LUMBAR, LUMBAR_FACTS, 'fusion',
                                                  'not_done',
                                                  missing='Whether a posterolateral fusion was also done is not said.')
        self.assertNotSignedBeforeTheCheck(dictation, detail)
        self.assertEqual(label, f'Add: {line}')
        detail = self.contradicted(dictation, line, 'transforaminal interbody fusion at L4-L5')
        item = self.line_item(detail, line)
        self.assertEqual(item['label'],
                         f"You dictated: 'transforaminal interbody fusion at L4-L5'. This line says: '{line}'.")
        self.assertSignRefusedWhileOpen(dictation, detail)
        # a Keep made on another finding (another check's) is refused; his Keep on this one resolves it
        keep = next(choice for choice in item['choices'] if choice['choice'] == 'line_keep')
        stale = dict(keep['op'], check=keep['op']['check'] - 1)
        refused = self.client.post(f'/api/dictations/{dictation.pk}/note', data=json.dumps(
            {'draft': detail['review']['draft'], 'revision': detail['review']['revision'], 'op': stale}),
            content_type='application/json',
            HTTP_X_CPT_STUDIO_CLIENT=client_contract.VERSION)
        self.assertRefused(refused, 409, 'choice')
        detail = self.answer_item(dictation, detail, item, 'line_keep')
        self.assertEqual((detail['review']['open_count'], detail['review']['line_check']['state']), (0, 'done'))
        response = self.page_sign(dictation, detail)
        self.assertEqual(response.status_code, 200, response.content[:300])
        signature = dm.NoteSignature.objects.get(dictation=dictation)
        self.assertIn(f'\n{line}\n', signature.text, 'the line he kept, by its own finding, is signed')
        self.assertEqual(signature.shown_sha256, hashlib.sha256(detail['review']['shown_text'].encode()).hexdigest())

    # --- D3T-2: "Another vein in the same leg: not done." under a dictated second vein --------------------------------
    def test_d3t2_the_other_vein_line_quoting_the_second_vein_is_must_act(self):
        line = 'Another vein in the same leg: not done.'
        dictation, label, detail = self.to_target(
            'vein.thermal_ablation', 'vascular-surgery-vein', THERMAL, THERMAL_FACTS, 'other_vein', 'not_done',
            missing='Whether the accessory vein was treated through its own access is not said.')
        self.assertNotSignedBeforeTheCheck(dictation, detail)
        self.assertEqual(label, f'Add: {line}')
        detail = self.contradicted(dictation, line, 'of the right anterior accessory saphenous vein')
        item = self.line_item(detail, line)
        self.assertTrue(item['label'].startswith("You dictated: 'of the right anterior accessory saphenous vein'."))
        self.assertSignRefusedWhileOpen(dictation, detail)

    # --- D3T-4 (MEDIUM): "Revision or conversion: not done." under a dictated conversion to open ----------------------
    def test_d3t4_the_revision_or_conversion_line_under_a_conversion_to_open_is_must_act(self):
        line = 'Revision or conversion: not done.'
        dictation, label, detail = self.to_target(
            'bariatric.gastric_bypass', 'bariatrics-weight-loss', BYPASS, dict(BYPASS_FACTS, revision=None),
            'revision', 'not_done', status='not_dictated',
            missing='Whether this is a revision or a conversion of an earlier bariatric operation is not said.')
        self.assertNotSignedBeforeTheCheck(dictation, detail)
        self.assertEqual(label, f'Add: {line}')
        detail = self.contradicted(dictation, line, 'converted to open because of dense adhesions')
        self.line_item(detail, line)
        self.assertSignRefusedWhileOpen(dictation, detail)

    # --- the attack's F1: a one-click line in a numbered section printed as a numbered item ---------------------------
    def test_attack_f1_a_note_questions_line_in_a_numbered_section_signs_as_the_line_its_button_showed(self):
        line = 'Other interventions: not done.'
        dictation, label, detail = self.to_target('gi.colonoscopy', 'gastroenterology', COLONOSCOPY_TWO, COLONOSCOPY_FACTS,
                                                  'other_interventions', 'not_done',
                                                  missing='Whether anything else was done is not said.',
                                                  status='not_dictated')
        self.assertEqual(label, f'Add: {line}')
        from tests import dictation_line_check as lc
        self.assertEqual(self.page_sign(dictation, detail).status_code, 200)  # Sign's first step: the check is asked
        self.assertEqual(lc.run_queued(dictation), dm.DictationJob.SUCCEEDED)
        detail = self.detail(dictation)
        self.assertEqual(self.page_sign(dictation, detail).status_code, 200)
        signed = dm.NoteSignature.objects.get(dictation=dictation).text.split('\n')
        findings = signed[signed.index('FINDINGS') + 1:signed.index('', signed.index('FINDINGS'))]
        self.assertEqual(findings[:2], [f'1. {COLONOSCOPY_TWO[5][2]}', f'2. {COLONOSCOPY_TWO[6][2]}'])
        self.assertIn(line, findings, 'the line prints exactly as its button showed it')
        self.assertFalse([each for each in findings if each.endswith(line) and each != line], findings)


class NumberedFixedLineTests(SimpleTestCase):
    """Lane R's side of the attack's F1: a numbered section's item that is a fixed line alone takes no number, and the
    numbered items keep 1, 2, ... in order."""

    def test_a_fixed_line_alone_in_a_numbered_section_prints_unnumbered_and_the_items_keep_their_numbers(self):
        from dictation.render import note_document, note_text
        composition = {
            'schema': 'note-composition@1', 'template': {'id': 'gi.colonoscopy', 'version': 2, 'title': 'Colonoscopy',
                                                         'print_title': 'Colonoscopy Report'},
            'print_title': 'Colonoscopy Report', 'practice_name': 'Synthetic GI practice',
            'identity_lines': [{'key': 'patient', 'label': 'Patient', 'text': 'ZZPATIENTZZ Synthetic'},
                               {'key': 'date_of_birth', 'label': 'Date of birth', 'text': '1 Jan 1970'}],
            'header_lines': [{'key': 'date_of_service', 'label': 'Date of service', 'text': '14 Jan 2027'},
                             {'key': 'endoscopist', 'label': 'Endoscopist', 'text': 'Dr Synthetic'}],
            'sections': [{'key': 'findings', 'title': 'Findings', 'shape': 'numbered', 'items': [
                {'item': 'i1', 'blocks': [{'kind': note_document.SENTENCE, 'text': 'A polyp was removed.', 'id': 's1'}]},
                {'item': '', 'numbered': False, 'blocks': [{'kind': note_document.FIXED,
                                                            'text': 'Other interventions: not done.', 'id': 'x:'}]},
                {'item': 'i2', 'blocks': [{'kind': note_document.SENTENCE, 'text': 'A second polyp.', 'id': 's2'}]}]},
                         {'key': 'impression', 'title': 'Impression', 'shape': 'numbered', 'items': [
                {'item': '', 'numbered': False, 'blocks': [{'kind': note_document.FIXED, 'text': 'Not documented.',
                                                            'id': 'impression'}]}]}],
            'service_date': '2027-01-14', 'insurance': '', 'name_to_print': 'Dr Synthetic'}
        lines = [line.text for line in note_text.shown_lines(composition)]
        self.assertEqual(lines[lines.index('FINDINGS') + 1:lines.index('FINDINGS') + 4],
                         ['1. A polyp was removed.', 'Other interventions: not done.', '2. A second polyp.'])
        self.assertEqual(lines[lines.index('IMPRESSION') + 1], 'Not documented.')


COLONOSCOPY_TWO = [
    ('procedure', 'procedure', 'Procedure was a colonoscopy with cold snare polypectomy.'),
    ('indication', 'indication', 'Indication is screening in an average risk patient.'),
    ('sedation', 'sedation', 'Moderate sedation was given by me with a trained observer from ten oh two to ten twenty.'),
    ('prep', 'preparation', 'The bowel preparation was good.'),
    ('technique', 'technique', 'The scope was advanced to the cecum, identified by the appendiceal orifice, withdrawal time '
                               'nine minutes.'),
    ('f1', 'findings', 'A six millimeter sessile polyp in the sigmoid colon was removed with a cold snare and retrieved '
                       'into jar one.'),
    ('f2', 'findings', 'A four millimeter sessile polyp in the ascending colon was removed with a cold snare and retrieved '
                       'into jar two.'),
    ('complications', 'complications', 'There were no complications.'),
    ('impression', 'impression', 'Two colon polyps removed.'),
    ('recs', 'recommendations', 'Await pathology.'),
]
_LESION = {1: D('f1'), 2: D('f2')}
COLONOSCOPY_FACTS = {
    'indication_type': D('indication'), 'screening_risk': D('indication'), 'screening_risk_reason': NA('indication'),
    'stool_test_follow_on': D('indication'), 'prior_colonoscopy': NA('indication'),
    'prior_colonoscopy_findings': NA('indication'), 'planned_procedure': D('procedure'), 'extent_reached': D('technique'),
    'cecal_landmarks': D('technique'), 'incomplete_reason': NA('technique'), 'prep_quality': D('prep'),
    'sedation_by': D('sedation'), 'sedation_time': D('sedation'), 'lesion_site': _LESION, 'lesion_size': _LESION,
    'lesion_shape': _LESION, 'lesion_action': _LESION, 'lesion_tool': _LESION, 'lesion_retrieval': _LESION,
    'lesion_jar': _LESION, 'clip_reason': NA('f1'), 'antithrombotics': NA('recs'), 'antithrombotics_restart': NA('recs'),
    'withdrawal_time': D('technique'), 'ibd_score': NA('f1'), 'follow_up_interval': D('recs'),
    'same_or_separate_lesion': NA('f1')}


# the template walks are test_dictation_template_sign's own: this class runs only the walks above
for _name in [name for name in dir(template_sign.TemplateSignTests) if name.startswith('test_')]:
    if not _name.startswith(('test_d3t', 'test_attack_')):
        setattr(LineCheckWalkTests, _name, None)


# --- repair 3's own attack on the line check (laneINT2/REVIEW-REPAIR-3.md section 4), each lens probe turned around -----
ARTHRO = [
    ('preop', 'preop_diagnosis', 'Preoperative diagnosis is a right knee medial meniscus tear.'),
    ('postop', 'postop_diagnosis', 'Postoperative diagnosis is the same.'),
    ('procedure', 'procedure', 'Procedure was a right knee arthroscopy with partial medial meniscectomy, medial compartment '
                               'only.'),
    ('team', 'team', 'No assistant and no co-surgeon.'),
    ('anesthesia', 'anesthesia', 'General anesthesia by the anesthesia team.'),
    ('indications', 'indications', 'Medial knee pain and locking for four months.'),
    ('technique', 'technique', 'Standard portals were used without a tourniquet.'),
    ('f1', 'findings', 'Medial meniscus, a posterior horn tear, trimmed with a shaver.'),
    ('f2', 'findings', 'Lateral meniscus, a small stable tear, left alone.'),
    ('f3', 'findings', 'Patellofemoral compartment, normal.'),
    ('specimens', 'specimens', 'No specimens.'),
    ('ebl', 'ebl', 'Minimal blood loss.'),
    ('complications', 'complications', 'No complications.'),
]
ARTHRO_FACTS = {'joint': D('procedure'), 'side': D('procedure'), 'compartments': D('procedure'), 'repair': NA('procedure'),
                'tourniquet': NA('technique'), 'assistants': NA('team'), 'co_surgeons': NA('team'),
                'finding_treatment': {1: D('f1'), 3: NA('f3')},
                'cartilage_grade': {1: NA('f1'), 2: NA('f2'), 3: NA('f3')}}
TREATMENT = 'Treatment: not done.'


@override_settings(BILLING='off')
class LineCheckAttackTests(template_sign.TemplateSignTests):
    """The line check lens's LC1-A, LC1-B (both shapes) and LC5-A, through lane N's routes on a replayed arthroscopy."""

    def made(self):
        fixed = fixtures.build('ortho.arthroscopy', 'orthopedic-surgery', ARTHRO, ARTHRO_FACTS, version=2)
        with mock.patch.dict(fixtures.FIXTURES, {'ortho.arthroscopy': fixed}):
            self.enter('ortho.arthroscopy')
            with mock.patch.dict(replay_answers.FIXED, {'ortho.arthroscopy': fixed}):
                dictation, _template = self.replayed('ortho.arthroscopy')
        return dictation

    def post(self, dictation, route, body):
        return self.client.post(f'/api/dictations/{dictation.pk}/{route}', data=json.dumps(body),
                                content_type='application/json', HTTP_X_CPT_STUDIO_CLIENT=client_contract.VERSION)

    def note_body(self, dictation, op):
        """The page's body for ``op`` (the lead's D800 (2)): the review's draft and revision, as the page reads them."""
        from dictation.note import compose
        review = compose.review_payload(dm.Dictation.objects.get(pk=dictation.pk))
        return {'draft': review['draft'], 'revision': review['revision'], 'op': op}

    def act(self, dictation, op):
        response = self.post(dictation, 'note', self.note_body(dictation, op))
        self.assertEqual(response.status_code, 200, (op, response.content[:300]))

    def findings(self, dictation):
        from dictation.note import compose
        return [(item.id, [s.id for s in item.sentences]) for item in compose.load(dictation).evaluation.sections['findings']]

    def checked(self, dictation, contradicted=None, answer=None):
        from dictation.note import compose
        from tests import dictation_line_check as lc
        self.assertEqual(self.post(dictation, 'check-lines', {'draft': compose.live_draft(dictation).pk}).json()['state'],
                         'checking')
        ended = dm.DictationJob.SUCCEEDED if answer is None else dm.DictationJob.FAILED  # an answer not of the shape
        self.assertEqual(lc.run_queued(dictation, contradicted, answer=answer), ended)
        return self.detail(dictation)['review']

    def sign(self, dictation):
        return self.post(dictation, 'sign', {'shown_sha256': self.detail(dictation)['review']['shown_sha256']})

    def test_attack_lc1a_a_checked_line_can_no_longer_be_moved_under_another_finding(self):
        # LC1-A's two moves (a hand-built request; the page sends none) are refused since D622: the note takes no move
        from dictation.note import compose
        dictation = self.made()
        (a, [a1]), (b, [b1]), (c, [c1]) = self.findings(dictation)
        self.act(dictation, {'op': 'fact', 'fact': 'finding_treatment', 'item': b, 'answer': 'not_done'})
        self.act(dictation, {'op': 'delete', 'sentence': c1})
        self.assertEqual(self.checked(dictation)['line_check']['state'], 'done')
        for op in ({'op': 'move', 'sentence': b1, 'item': c}, {'op': 'move', 'sentence': a1, 'item': b}):
            response = self.post(dictation, 'note', self.note_body(dictation, op))
            self.assertEqual((response.status_code, response.json()['details']['refusal']), (409, 'shape'))
        self.assertEqual(self.findings(dictation), [(a, [a1]), (b, [b1]), (c, [])], 'nothing moved')
        self.assertEqual(self.detail(dictation)['review']['line_check']['state'], 'done')

    def test_round4_d622_a_move_request_is_refused_and_creates_no_note_edit(self):
        from dictation.note import compose
        dictation = self.made()
        (a, [a1]), (b, _), _ = self.findings(dictation)
        before = dm.NoteEdit.objects.filter(draft__dictation=dictation).count()
        for op in ({'op': 'move', 'sentence': a1, 'item': b}, {'op': 'move', 'sentence': a1, 'section': 'ebl'}):
            response = self.post(dictation, 'note', self.note_body(dictation, op))
            self.assertEqual(response.status_code, 409, response.content[:300])
            self.assertEqual(response.json()['details']['refusal'], 'shape')
        self.assertEqual(dm.NoteEdit.objects.filter(draft__dictation=dictation).count(), before, 'no edit written')
        self.assertEqual(self.findings(dictation)[0], (a, [a1]))

    def test_attack_lc1b_a_contradiction_once_found_stays_open_when_the_note_comes_back_to_an_earlier_checked_text(self):
        from dictation.note import compose
        dictation = self.made()
        (a, [a1]), (b, [b1]), _ = self.findings(dictation)
        ebl = compose.load(dictation).evaluation.sections['ebl'][0].sentences[0].id
        line_a = f'fact:finding_treatment:{a}'
        self.act(dictation, {'op': 'fact', 'fact': 'finding_treatment', 'item': b, 'answer': 'not_done'})
        self.act(dictation, {'op': 'fact', 'fact': 'finding_treatment', 'item': a, 'answer': 'not_done'})
        self.act(dictation, {'op': 'edit', 'sentence': ebl, 'text': 'Minimal blood loss, under ten milliliters.'})
        self.assertEqual(self.checked(dictation)['open_count'], 0)  # the reader missed it here
        self.act(dictation, {'op': 'edit', 'sentence': ebl, 'text': 'Minimal blood loss, about ten milliliters.'})
        self.assertEqual(self.checked(dictation, {line_a: 'trimmed with a shaver'})['open_count'], 1)  # and found it here
        self.act(dictation, {'op': 'edit', 'sentence': ebl, 'text': 'Minimal blood loss, under ten milliliters.'})
        review = self.detail(dictation)['review']
        self.assertEqual([item['label'] for item in review['items'] if item['kind'] == 'line'],
                         [f"You dictated: 'trimmed with a shaver'. This line says: '{TREATMENT}'."],
                         'the contradiction found stays open, whatever check agrees with an earlier text')
        self.assertEqual(self.sign(dictation).status_code, 409)
        # and through "Remove it" on another line (the lens's second shape): the first line's finding stays open
        dictation = self.made()
        (a, [a1]), (b, [b1]), _ = self.findings(dictation)
        line_a = f'fact:finding_treatment:{a}'
        self.act(dictation, {'op': 'fact', 'fact': 'finding_treatment', 'item': b, 'answer': 'not_done'})
        self.act(dictation, {'op': 'fact', 'fact': 'finding_treatment', 'item': a, 'answer': 'not_done'})
        self.checked(dictation)
        self.act(dictation, {'op': 'fact', 'fact': 'assistants', 'item': '', 'answer': 'not_applicable'})
        review = self.checked(dictation, {line_a: 'trimmed with a shaver', 'fact:assistants:': 'No assistant'})
        remove = next(choice['op'] for item in review['items'] if item['id'] == 'line:fact:assistants:'
                      for choice in item['choices'] if choice['choice'] == 'line_remove')
        self.act(dictation, remove)
        review = self.detail(dictation)['review']
        self.assertEqual([item['id'] for item in review['items'] if item['kind'] == 'line'], [f'line:{line_a}'])
        self.assertEqual(self.sign(dictation).status_code, 409)

    def test_attack_lc5a_a_discard_while_the_check_is_sending_says_the_lines_are_being_checked(self):
        from dictation.note import request as note_request
        from tests import dictation_line_check as lc
        from dictation.note import compose
        dictation = self.made()
        (_a, _), (b, _), _ = self.findings(dictation)
        self.act(dictation, {'op': 'fact', 'fact': 'finding_treatment', 'item': b, 'answer': 'not_done'})
        self.post(dictation, 'check-lines', {'draft': compose.live_draft(dictation).pk})
        real, seen = note_request.writer, {}

        def writer(mode=None):
            made = real(mode)
            send = made.send

            def discard_then_send(request):
                response = self.post(dictation, 'discard', {})
                seen['discard'] = (response.status_code, response.json())
                return send(request)
            made.send = discard_then_send
            return made
        with mock.patch.object(note_request, 'writer', writer):
            self.assertEqual(lc.run_queued(dictation), dm.DictationJob.SUCCEEDED)
        self.assertEqual(seen['discard'][0], 409)
        self.assertEqual(seen['discard'][1]['error'], 'The lines you chose are being checked. You can discard it when this ends.')


    # --- round 4 (laneINT2/REVIEW-REPAIR-4.md): D619 (1) and (2) through the routes, the page's own buttons and the loop --
    def press(self, dictation, want, typed=None):
        """The shipped page's click on the one drawn button ``want`` picks (dataset, label), sent to the real server."""
        detail = self.detail(dictation)
        chosen = [button for button in self.drawn(detail)['buttons'] if want(button['dataset'], button['label'])]
        self.assertEqual(len(chosen), 1, chosen)
        response = self.send(self.click(detail, chosen[0]['dataset'], typed))
        self.assertEqual(response.status_code, 200, response.content[:300])

    def line_items(self, dictation):
        return [item for item in self.detail(dictation)['review']['items'] if item['kind'] == 'line']

    def assertNotSignable(self, dictation, line, quote):
        """The found contradiction is a must-act item quoting it; the page's Sign sends nothing; Sign by hand 409."""
        detail = self.detail(dictation)
        items = [item for item in detail['review']['items'] if item['id'] == f'line:{line}']
        self.assertEqual([item['label'] for item in items],
                         [f"You dictated: '{quote}'. This line says: '{TREATMENT}'."], 'the found contradiction was dropped')
        self.assertFalse(self.drawn(detail)['count']['signable'])
        self.assertEqual(self.page(detail, {'kind': 'click', 'dataset': {'action': 'sign'}})['requests'], [])
        self.assertEqual(self.sign(dictation).json()['details']['refusal'], 'open')
        self.assertFalse(dm.NoteSignature.objects.filter(dictation=dictation).exists())

    def test_round4_lc41_by_the_pages_own_buttons_type_it_then_delete_in_its_own_item_keeps_the_later_finding(self):
        from dictation.note import compose
        from tests import test_dictation_sign_path as sign_path
        dictation = self.made()
        (a, _), (b, _), _ = self.findings(dictation)
        line_a = f'fact:finding_treatment:{a}'
        self.press(dictation, lambda d, label: d.get('item') == f'fact:finding_treatment:{b}' and label == f'Add: {TREATMENT}')
        self.press(dictation, lambda d, label: d.get('fact') == line_a and label == f'Add: {TREATMENT}')
        detail = self.detail(dictation)
        detail, _page = sign_path.SignPathTests.checked(self, dictation, detail, self.drawn(detail))  # C1: all agree
        self.assertEqual(self.line_items(dictation), [])
        self.press(dictation, lambda d, label: d.get('fact') == f'fact:cartilage_grade:{a}' and d.get('choice') == 'typed',
                   typed='Grade two softening.')
        detail = self.detail(dictation)
        sign_path.SignPathTests.checked(self, dictation, detail, self.drawn(detail), {line_a: 'trimmed with a shaver'})
        typed = [s.id for item in compose.load(dictation).evaluation.sections['findings'] if item.id == a
                 for s in item.sentences if s.kind == 'typed']
        self.press(dictation, lambda d, label: d.get('action') == 'delete-sentence' and d.get('sentence') == typed[0])
        self.assertEqual(self.detail(dictation)['review']['line_check']['state'], 'done', 'C1 is current again')
        self.assertNotSignable(dictation, line_a, 'trimmed with a shaver')
        self.assertEqual(dm.DictationJob.objects.filter(dictation=dictation, kind=dm.DictationJob.CHECK_LINES).count(), 2)

    def test_round4_sign41_an_edit_of_its_own_item_undone_or_made_right_after_the_finding_never_clears_it(self):
        dictation = self.made()
        (a, [a1]), (b, _), _ = self.findings(dictation)
        line_a = f'fact:finding_treatment:{a}'
        self.act(dictation, {'op': 'fact', 'fact': 'finding_treatment', 'item': b, 'answer': 'not_done'})
        self.act(dictation, {'op': 'fact', 'fact': 'finding_treatment', 'item': a, 'answer': 'not_done'})
        rim = 'Medial meniscus, a posterior horn tear, trimmed with a shaver to a stable rim.'
        self.act(dictation, {'op': 'edit', 'sentence': a1, 'text': rim})
        self.assertEqual(self.checked(dictation)['open_count'], 0)  # C1: the reader missed it
        self.act(dictation, {'op': 'edit', 'sentence': a1, 'text': rim.replace('horn tear', 'horn flap tear')})
        self.assertEqual(self.checked(dictation, {line_a: 'trimmed with a shaver'})['open_count'], 1)  # C2: found
        self.act(dictation, {'op': 'edit', 'sentence': a1, 'text': rim})  # his edit undone: C1's text again
        self.assertNotSignable(dictation, line_a, 'trimmed with a shaver')
        # the second shape: any edit of its own item right after the finding, then a check of the new text that agrees
        self.act(dictation, {'op': 'edit', 'sentence': a1, 'text': rim.replace('stable rim', 'stable, smooth rim')})
        self.assertEqual(self.line_items(dictation)[0]['id'], f'line:{line_a}', 'dropped at once by the edit')
        self.checked(dictation)
        self.assertNotSignable(dictation, line_a, 'trimmed with a shaver')

    def test_round4_sign42_a_note_quote_corrected_away_is_said_as_such_and_still_asks_his_answer(self):
        from dictation.note import compose
        dictation = self.made()
        (_a, _), (b, _), _ = self.findings(dictation)
        line_b = f'fact:finding_treatment:{b}'
        ebl = compose.load(dictation).evaluation.sections['ebl'][0].sentences[0].id
        self.act(dictation, {'op': 'fact', 'fact': 'finding_treatment', 'item': b, 'answer': 'not_done'})
        self.act(dictation, {'op': 'edit', 'sentence': ebl, 'text': 'The lateral tear was trimmed as well.'})
        self.checked(dictation, {line_b: 'The lateral tear was trimmed as well.'})
        self.act(dictation, {'op': 'edit', 'sentence': ebl, 'text': 'Minimal blood loss.'})  # he corrects the sentence
        detail = self.detail(dictation)
        self.assertNotIn('The lateral tear was trimmed as well.', detail['review']['shown_text'])
        [item] = [item for item in detail['review']['items'] if item['kind'] == 'line']
        self.assertEqual((item['label'], item['detail']),
                         ("Your note said: 'The lateral tear was trimmed as well.'. It no longer does. "
                          f"This line says: '{TREATMENT}'.", 'Findings, item 2'))
        self.assertEqual(self.sign(dictation).json()['details']['refusal'], 'open')  # D619 (1): his answer first
        keep = next(choice['op'] for choice in item['choices'] if choice['choice'] == 'line_keep')
        self.act(dictation, keep)
        self.checked(dictation)
        self.assertEqual(self.sign(dictation).status_code, 200)

    def test_round4_sign43_lc42_two_lines_of_one_text_not_checked_are_told_apart_by_their_finding(self):
        dictation = self.made()
        (a, _), (b, _), _ = self.findings(dictation)
        self.act(dictation, {'op': 'fact', 'fact': 'finding_treatment', 'item': b, 'answer': 'not_done'})
        self.act(dictation, {'op': 'fact', 'fact': 'finding_treatment', 'item': a, 'answer': 'not_done'})
        self.checked(dictation, answer='this is not the answer shape')  # the check could not be read
        self.assertEqual([(item['id'], item['label'], item['detail']) for item in self.line_items(dictation)],
                         [(f'line:fact:finding_treatment:{a}', LINE_NOT_CHECKED, 'Findings, item 1'),
                          (f'line:fact:finding_treatment:{b}', LINE_NOT_CHECKED, 'Findings, item 2')])

    def test_round4_lc43_remove_of_a_sections_line_asks_no_second_check(self):
        dictation = self.made()
        (_a, _), (b, _), _ = self.findings(dictation)
        self.act(dictation, {'op': 'fact', 'fact': 'finding_treatment', 'item': b, 'answer': 'not_done'})
        self.act(dictation, {'op': 'fact', 'fact': 'assistants', 'item': '', 'answer': 'not_applicable'})
        review = self.checked(dictation, {'fact:assistants:': 'No assistant'})
        remove = next(choice['op'] for item in review['items'] if item['id'] == 'line:fact:assistants:'
                      for choice in item['choices'] if choice['choice'] == 'line_remove')
        self.act(dictation, remove)
        self.assertEqual(self.detail(dictation)['review']['line_check']['state'], 'done')
        self.assertEqual(self.sign(dictation).status_code, 200)
        self.assertEqual(dm.DictationJob.objects.filter(dictation=dictation, kind=dm.DictationJob.CHECK_LINES).count(), 1)


LINE_NOT_CHECKED = f"This line could not be checked against your dictation. This line says: '{TREATMENT}'."
for _name in [name for name in dir(template_sign.TemplateSignTests) if name.startswith('test_')]:
    if not _name.startswith(('test_attack_', 'test_round4_')):
        setattr(LineCheckAttackTests, _name, None)


# --- the check over each row walked through every lane (lane B's B1, steps T6 and T7; BUILD-PLAN 3.6) -------------------
class RowCheckWalkTests(AutomaticRowCheck, sign_path.TableSignPathTests):
    """The made-up @4 table note walked as TableSignPathTests walks it - lane T's stage, lane A's detail read and page
    shell, the shipped dictation.js drawing every review and building every request, lane N's checks, the check on lane
    W's own run_job (its verdict replayed), lane R's renderings and hand-off - with one row the check doubts."""
    test_a_replayed_table_note_is_signed_shown_coded_and_printed_byte_for_byte = None
    test_t8_a_value_drawn_under_another_column_is_never_signed = None  # the sign path's own (T8), run there once
    QUOTE = 'Mid thigh five millimeters no reflux.'  # the second superficial row's words, as dictated

    def doubted(self):
        """The table note with every open part answered by the page's own clicks, then the page's Sign: the check of its
        rows (and of any line the clicks chose), the second superficial row doubted. (dictation, template, detail, item)."""
        dictation, template = self.replayed('table')
        detail, page, _acts = self.resolve(dictation)
        self.assertEqual(detail['review']['line_check']['state'], 'needed', 'the rows are checked before Sign')
        detail, page = self.checked(dictation, detail, page, {self.ROWS[1]: self.QUOTE})
        [item] = [item for item in detail['review']['items'] if item['kind'] == 'row']
        self.assertEqual((item['label'], item['detail']),
                         (f"You dictated: '{self.QUOTE}'. This row says: '{self.ROWS[1]}'.", 'Superficial veins, row 2'))
        self.assertFalse(page['count']['signable'])
        # a Sign of exactly the drawn note, made by hand while the row item is open: refused, writing nothing (DS-D-38)
        by_hand = {'url': f'/api/dictations/{dictation.pk}/sign', 'method': 'POST',
                   'headers': {'Accept': 'application/json', client_contract.HEADER: client_contract.VERSION,
                               'Content-Type': 'application/json'},
                   'body': self.page(detail, {'kind': 'digest'})['body']}
        self.assertRefused(self.send(by_hand), 409, 'open')
        self.assertNothingSigned(dictation)
        return dictation, template, detail, item

    def press(self, dictation, detail, item, choice):
        """The page's own button for ``choice`` on ``item``, its one request sent: (its label, the detail then)."""
        page = self.drawn(detail)
        [button] = [button for button in page['buttons'] if button['dataset'].get('item') == item['id']
                    and button['dataset'].get('choice') == choice]
        response = self.send(self.click(detail, button['dataset']))
        self.assertEqual(response.status_code, 200, response.content[:300])
        return button['label'], self.detail(dictation)

    def signed_on_the_page(self, dictation, template):
        """As the sign path's walk ends: the page's Sign built before an [Edit] made since is refused; its Sign of the note
        as it then stands; what was shown is what is signed, coded and printed. The signed text."""
        detail = self.detail(dictation)
        page = self.drawn(detail)
        self.assertTrue(page['count']['signable'])
        stale = self.click(detail, {'action': 'sign-go'})
        place = next(button['dataset'] for button in page['buttons']
                     if button['dataset'] == {'action': 'edit-typed', 'field': 'place_of_service'})
        self.assertEqual(self.send(self.click(detail, place, sign_path.PLACE)).status_code, 200)
        self.assertRefused(self.send(stale), 409, 'changed')
        detail = self.detail(dictation)
        page = self.drawn(detail)
        sign = self.click(detail, {'action': 'sign-go'})
        response = self.send(sign)
        self.assertEqual(response.status_code, 200, response.content[:400])
        self.assertShownSignedCodedPrinted(dictation, template, detail, page, json.loads(sign['body']), response.json())
        return dm.NoteSignature.objects.get(dictation=dictation).text

    def test_t6_a_doubted_row_is_must_act_and_delete_the_row_on_the_pages_button_takes_it_out_before_sign(self):
        dictation, template, detail, item = self.doubted()
        label, detail = self.press(dictation, detail, item, 'delete_item')
        self.assertEqual(label, 'Delete the row')
        lines = [line['text'] for line in detail['review']['lines']]
        self.assertNotIn(self.ROWS[1], lines)
        self.assertIn(self.ROWS[0], lines)
        self.assertEqual(detail['review']['line_check']['state'], 'needed', 'the note changed: its check is asked again')
        self.checked(dictation, detail, self.drawn(detail))
        signed = self.signed_on_the_page(dictation, template)
        self.assertNotIn(self.ROWS[1], signed)
        self.assertIn(f'\n{self.ROWS[0]}\n', signed)
        self.assertEqual(dm.DictationJob.objects.filter(dictation=dictation, kind=dm.DictationJob.CHECK_LINES).count(), 2)

    def test_t7_a_doubted_row_signs_only_after_his_keep_the_row_on_the_pages_button(self):
        dictation, template, detail, item = self.doubted()
        label, detail = self.press(dictation, detail, item, 'keep_row')
        self.assertEqual(label, 'Keep the row')
        self.assertEqual((detail['review']['open_count'], detail['review']['line_check']['state']), (0, 'done'))
        signed = self.signed_on_the_page(dictation, template)
        self.assertIn(f'\n{self.ROWS[1]}\n', signed, 'the row he kept, as the check read it, is signed')
        self.assertEqual(dm.DictationJob.objects.filter(dictation=dictation, kind=dm.DictationJob.CHECK_LINES).count(), 1)
