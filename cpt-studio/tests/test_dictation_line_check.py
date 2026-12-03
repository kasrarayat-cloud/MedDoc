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
page's Sign signs the contradicted line at once, with nothing asked. Synthetic data only; no AI or speech call."""
from __future__ import annotations

import copy
import hashlib
import json
from unittest import mock

from django.test import override_settings

from dictation import models as dm
from dictation.note import replay_answers
from studio import client_contract
from tests import dictation_template_fixtures as fixtures
from tests import test_dictation_template_sign as template_sign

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
            {'draft': detail['review']['draft'], 'op': stale}), content_type='application/json',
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


# the template walks are test_dictation_template_sign's own: this class runs only the walks above
for _name in [name for name in dir(template_sign.TemplateSignTests) if name.startswith('test_')]:
    if not _name.startswith('test_d3t'):
        setattr(LineCheckWalkTests, _name, None)
