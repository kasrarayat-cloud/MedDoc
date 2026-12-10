"""A practice's category bounds every door after the start too (D562; templates/TEMPLATES.md): Write it again takes only
a template the practice is offered; the note stage writes in no other, whatever its job names, and sends nothing; and the
review never offers a better template the practice is not offered (N10), whatever a stored answer names - each against
its control, a template the practice is offered. The replayed dictations, the page's own code and the real lanes are
tests.test_dictation_template_sign's (its walks are not repeated here). Lane B's B2, step A4 (Auto mode: the
lead's D777; BUILD-PLAN 4.1): "Choose the note type" takes only a type the practice is offered too, at its offered
version (ChooseTypeDoorTests: the real library, no page). Synthetic data only.
"""
import json
import tempfile
from unittest import mock

from django.test import TestCase, override_settings

from dictation import library, views
from dictation import models as dm
from dictation.note import replay_answers, stage
from studio import models as house
from tests import dictation_support as ds
from tests import dictation_template_fixtures as fixtures
from tests import test_dictation_sign_path as sign_path
from tests import test_dictation_template_sign as template_sign


class TemplateDoorTests(template_sign.TemplateSignTests):

    def test_write_it_again_only_in_a_template_the_practice_is_offered(self):
        name = 'ortho.office_visit'
        fixed = self.enter(name)
        with mock.patch.dict(replay_answers.FIXED, {name: fixed}):
            dictation, template = self.replayed(name)
        # the replayed write_note job, settled as lane W's loop settles it (the stage was called directly)
        dm.DictationJob.objects.filter(dictation=dictation, state=dm.DictationJob.RUNNING).update(
            state=dm.DictationJob.SUCCEEDED)
        jobs = dm.DictationJob.objects.filter(dictation=dictation).count()
        for other in ('gi.egd', 'neuro.cranial', 'vein.duplex', 'bariatric.follow_up'):
            with self.subTest(template=other):
                response = self.client.post(f'/api/dictations/{dictation.pk}/write-again',
                                            json.dumps({'template': other}), content_type='application/json')
                self.assertEqual(response.status_code, 409, response.content[:300])
                self.assertEqual(response.json()['details']['refusal'], 'template')
                self.assertEqual(dm.DictationJob.objects.filter(dictation=dictation).count(), jobs)
                self.assertEqual(dm.Dictation.objects.get(pk=dictation.pk).state, dm.Dictation.REVIEW)
        for offered in ('ortho.arthroplasty', 'general.follow_up'):  # the control: its own, and the general set's
            with self.subTest(template=offered):
                response = self.client.post(f'/api/dictations/{dictation.pk}/write-again',
                                            json.dumps({'template': offered}), content_type='application/json')
                self.assertEqual(response.status_code, 200, response.content[:300])
                job = dm.DictationJob.objects.filter(dictation=dictation).order_by('-id').first()
                self.assertEqual(job.params, {'template_id': offered,
                                              'template_version': dict(library.offered(fixed.category))[offered]})
                dm.DictationJob.objects.filter(pk=job.pk).update(state=dm.DictationJob.CANCELLED)
                dm.Dictation.objects.filter(pk=dictation.pk).update(state=dm.Dictation.REVIEW)

    def test_the_note_stage_writes_in_no_template_the_practice_is_not_offered(self):
        name = 'ortho.office_visit'
        fixed = self.enter(name)
        with mock.patch.dict(replay_answers.FIXED, {name: fixed}):
            dictation, template = self.replayed(name)
        runs = dm.DictationRun.objects.filter(dictation=dictation).count()
        drafts = dm.NoteDraft.objects.filter(dictation=dictation).count()
        for other in ('gi.colonoscopy', 'neuro.lumbar_spine'):
            with self.subTest(template=other):
                dm.Dictation.objects.filter(pk=dictation.pk).update(state=dm.Dictation.WRITING)
                job = dm.DictationJob.objects.create(dictation=dictation, kind=dm.DictationJob.WRITE_NOTE,
                                                     state=dm.DictationJob.RUNNING, requested_by=self.user,
                                                     params={'template_id': other, 'template_version': 1})
                outcome = stage.write_note(job, now=sign_path.NOW)
                self.assertEqual((outcome.state, outcome.failure_kind), (dm.DictationJob.FAILED, stage.UNAVAILABLE))
                self.assertEqual(dm.DictationRun.objects.filter(dictation=dictation).count(), runs, 'nothing sent')
                self.assertEqual(dm.NoteDraft.objects.filter(dictation=dictation).count(), drafts)

    def test_a_better_template_the_practice_is_not_offered_is_never_offered(self):
        name = 'ortho.office_visit'
        fixed = fixtures.FIXTURES[name]
        for better, kind in (('gi.egd', 'none'), ('neuro.office_visit', 'none'), ('ortho.arthroplasty', 'other'),
                             ('general.follow_up', 'other')):
            with self.subTest(better=better):
                answer = dict(fixed.answer, template_fit={'fits': False, 'better_template': better,
                                                          'why': 'Synthetic misfit.'})
                misfit = replay_answers.FixedDictation(template=fixed.template, segments=fixed.segments,
                                                       answer=answer, category=fixed.category)
                replay = tempfile.TemporaryDirectory()  # one answer per request: each case its own directory
                self.addCleanup(replay.cleanup)
                self.replay_dir = replay.name
                with override_settings(NOTE_REPLAY_DIR=replay.name), \
                        mock.patch.dict(fixtures.FIXTURES, {name: misfit}):
                    self.enter(name)
                    with mock.patch.dict(replay_answers.FIXED, {name: misfit}):
                        dictation, template = self.replayed(name)
                detail = self.detail(dictation)
                fit = detail['review']['fit']
                self.assertEqual((fit['misfit'], fit['kind']), (True, kind))
                self.assertEqual(fit['better_template'], better if kind == 'other' else '')
                buttons = [button['dataset'] for button in self.page(detail, {'kind': 'draw'})['buttons']
                           if button['dataset'].get('action') == 'write-again']
                offered = {template_id for template_id, _ in library.offered(fixed.category)}
                self.assertTrue(buttons)
                self.assertLessEqual({button['template'] for button in buttons}, offered)
                if kind == 'other':
                    self.assertEqual(buttons[0]['template'], better)


@override_settings(DICTATION='on', SYNTHETIC_ONLY=True, FILES_ENCRYPTION='off', FILES_KEK_FILE='')
class ChooseTypeDoorTests(TestCase):
    """Lane B's B2, A4: the doctor's choice at "Choose the note type" (POST /api/dictations/<id>/choose-type) takes only a
    type his practice's category is offered (D562; D777's Q3), at the version it is offered, as Write it again does -
    each refused type against its control, a type the practice is offered: its own specialty's and the general set's.
    Lane T's real library. Fails first on cf5e8154f: there is no choose-type route."""

    def test_his_choice_is_only_of_a_type_the_practice_is_offered_at_its_offered_version(self):
        from tests.test_dictation_api import auto_dictation, doctor_client
        slug = 'orthopedic-surgery'
        practice = template_sign.practice(slug)
        user, membership = ds.reviewer(practice, name_to_print=sign_path.NAME)
        client = doctor_client(user)
        offered = dict(library.offered(slug))

        def choose(dictation, template):
            return client.post(f'/api/dictations/{dictation.pk}/choose-type', json.dumps({'template': template}),
                               content_type='application/json')
        for other in ('gi.egd', 'neuro.cranial', 'vein.duplex', 'bariatric.follow_up', 'general.letter_v9'):
            with self.subTest(template=other):
                dictation = auto_dictation(membership, offered=('ortho.office_visit',))
                response = choose(dictation, other)
                self.assertEqual((response.status_code, response.json()),
                                 (400, {'error': views.SENTENCES['template_unavailable'], 'details': {}}))
                self.assertFalse(dm.DictationJob.objects.filter(dictation=dictation,
                                                                kind=dm.DictationJob.WRITE_NOTE).exists())
                found = dm.Dictation.objects.get(pk=dictation.pk)
                self.assertEqual((found.state, found.template_id, found.template_version), ('choosing', '', 0))
        for chosen in ('ortho.arthroplasty', 'general.follow_up'):  # the control: its own, and the general set's
            with self.subTest(template=chosen):
                dictation = auto_dictation(membership, offered=('ortho.office_visit',))
                response = choose(dictation, chosen)
                self.assertEqual(response.status_code, 200, response.content[:300])
                job = dm.DictationJob.objects.get(pk=response.json()['job'])
                self.assertEqual(job.params, {'template_id': chosen, 'template_version': offered[chosen]})
                found = dm.Dictation.objects.get(pk=dictation.pk)
                self.assertEqual((found.template_id, found.template_version, found.template_sha256),
                                 (chosen, offered[chosen], library.load(chosen, offered[chosen]).sha256))
        self.assertEqual(house.AuditEvent.objects.filter(event='dictation.type_chosen').count(), 2)


# the walks are tests.test_dictation_template_sign's own: none of them runs again here
for _name in [name for name in vars(template_sign.TemplateSignTests) if name.startswith('test_')]:
    setattr(TemplateDoorTests, _name, None)
