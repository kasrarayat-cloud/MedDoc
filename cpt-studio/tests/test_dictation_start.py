"""Starting a dictation and the name to print (lane A; DS-10, DS-11; revision 5's V1-D-3; D-DB-7): every refusal of
the start writes no row - without the attestation, with no template chosen or one not enabled, while the name to print
is unset, blank, the username or failing a rule, while the practice's name fails N11 or prints no ink, while the print
zone cannot load - and a repeat of the page's start answers the stored dictation. The name to print is stored as the
console stores a name and every rule is applied to that stored form; the fixtures include the console's add-person with
its name left empty and provision run with no display name, whose display names Dictation never reads. Synthetic data
only."""
from __future__ import annotations

import io
import tempfile
import uuid
import zoneinfo
from pathlib import Path
from unittest import mock

from django.core.management import call_command
from django.test import RequestFactory, override_settings
from django.utils import timezone

from dictation import library
from dictation import models as dm
from dictation import views
from studio import api as house_api
from studio import models
from tests import dictation_support as ds
from tests.support import operator as ops
from tests.test_dictation_api import (COLONOSCOPY, EGD, DictationCase, answer_problems, doctor_client, start_body,
                                      typed)
from tests.test_frontend import PLAIN_STATIC


def auto_body(**changes) -> dict:
    """An Automatic start as the page sends it: auto true and no template id or version."""
    body = {'client_key': str(uuid.uuid4()), 'auto': True, 'typed': typed(), 'synthetic_attestation': True}
    body.update(changes)
    return body


class StartTests(DictationCase):
    def assertNothingWritten(self, before):
        self.assertEqual(dm.Dictation.objects.count(), before['dictations'])
        self.assertEqual(models.AuditEvent.objects.filter(event='dictation.started').count(), 0)
        self.assertEqual(models.AccessRecord.objects.count(), 0)

    def counts(self):
        return {'dictations': dm.Dictation.objects.count()}

    def test_a_start_stores_the_dictation_and_its_ids_only_audit_row(self):
        body = start_body(mic_settings={'echoCancellation': False, 'noiseSuppression': False,
                                        'autoGainControl': False, 'sampleRate': 48000, 'channelCount': 1,
                                        'latency': 0.01})
        response = self.post_json('/api/dictations', body)
        self.assertEqual(response.status_code, 201, response.content)
        made = dm.Dictation.objects.get(pk=response.json()['id'])
        self.assertEqual(response.json(), {'id': str(made.pk), 'state': dm.Dictation.RECORDING})
        self.assertEqual((made.workspace_id, made.author_id, made.attested_by_id, str(made.client_key)),
                         (self.ws.pk, self.user.pk, self.user.pk, body['client_key']))
        self.assertEqual((made.template_id, made.template_version, made.template_sha256),
                         (COLONOSCOPY['id'], 1, COLONOSCOPY['sha256']))
        self.assertEqual(made.typed, typed())
        self.assertEqual(made.mic_settings['sampleRate'], 48000)
        event = models.AuditEvent.objects.get(event='dictation.started')
        self.assertEqual(event.data, {'dictation': str(made.pk), 'template': COLONOSCOPY['id'], 'version': 1})
        self.assertEqual((event.workspace_id, event.actor_id, event.encounter_id), (self.ws.pk, self.user.pk, None))
        # the page's repeat answers the stored dictation; the same key with other details is refused
        again = self.post_json('/api/dictations', body)
        self.assertEqual((again.status_code, again.json()), (200, {'id': str(made.pk), 'state': 'recording'}))
        other = self.post_json('/api/dictations', {**body, 'typed': typed(patient='ZZPATIENTZZ Other')})
        self.assertRefusedWith(other, 409, 'client_key_used')
        colleague, _ = ds.reviewer(self.ws, name_to_print='Dr Colleague Synthetic')
        stolen = self.post_json('/api/dictations', body, client=doctor_client(colleague))
        self.assertRefusedWith(stolen, 409, 'client_key_used')
        self.assertEqual(dm.Dictation.objects.count(), 1)
        self.assertEqual(models.AuditEvent.objects.filter(event='dictation.started').count(), 1)

    def test_the_id_of_a_dictation_of_the_practice_is_no_key(self):
        """What stands in for a dictation deleted under a send has its id for a key (dictation.sweeps.keep_runs), and a
        practice has each key once."""
        first = self.post_json('/api/dictations', start_body()).json()['id']
        colleague, _ = ds.reviewer(self.ws, name_to_print='Dr Colleague Synthetic')
        for user in (self.user, colleague):
            self.assertRefusedWith(self.post_json('/api/dictations', start_body(client_key=first), client=doctor_client(user)),
                                   409, 'client_key_used')
        self.assertEqual(dm.Dictation.objects.count(), 1)
        stranger, _ = ds.reviewer(ds.practice(), name_to_print='Dr Stranger Synthetic')
        self.assertEqual(self.post_json('/api/dictations', start_body(client_key=first), client=doctor_client(stranger))
                         .status_code, 201)  # and is told nothing of it

    def test_the_other_template_and_an_empty_insurance_start_too(self):
        response = self.post_json('/api/dictations', start_body(template_id=EGD['id'], typed=typed(insurance='')))
        self.assertEqual(response.status_code, 201, response.content)
        made = dm.Dictation.objects.get(pk=response.json()['id'])
        self.assertEqual((made.template_id, made.template_sha256, made.typed['insurance']),
                         (EGD['id'], EGD['sha256'], 'unknown'))

    def test_each_refusal_of_the_body_writes_no_row(self):
        before = self.counts()
        too_long = 'Z' * (views.TYPED_TEXT_CHARS + 1)
        cases = (
            ('no attestation', start_body(synthetic_attestation=None), 400, 'attestation_required'),
            ('attestation false', start_body(synthetic_attestation=False), 400, 'attestation_required'),
            ('attestation as words', start_body(synthetic_attestation='yes'), 400, 'attestation_required'),
            ('no template', start_body(template_id=''), 400, 'template_required'),
            ('no version', start_body(template_version=None), 400, 'template_required'),
            ('version as text', start_body(template_version='1'), 400, 'template_required'),
            ('version as a boolean', start_body(template_version=True), 400, 'template_required'),
            ('a type the library does not hold', start_body(template_id='gi.colonoscopy'), 400, 'template_unavailable'),
            ('the hearing agent\'s other', start_body(template_id='other'), 400, 'template_unavailable'),
            ('another version', start_body(template_version=2), 400, 'template_unavailable'),
            ('no client key', start_body(client_key=None), 400, 'client_key_required'),
            ('a client key not a UUID', start_body(client_key='key-1'), 400, 'client_key_required'),
            ('typed not an object', start_body(typed=['ZZPATIENTZZ']), 400, 'typed_unreadable'),
            ('a typed field missing', start_body(typed={k: v for k, v in typed().items() if k != 'insurance'}), 400,
             'typed_unreadable'),
            ('a typed field more', start_body(typed={**typed(), 'record_number': '123'}), 400, 'typed_unreadable'),
            ('a typed field not text', start_body(typed=typed(patient=5)), 400, 'typed_unreadable'),
            ('a NUL', start_body(typed=typed(patient='ZZPATIENTZZ\x00')), 400, 'typed_unstorable'),
            ('a lone surrogate', start_body(typed=typed(referring_clinician='Dr \ud83d')), 400, 'typed_unstorable'),
            ('too long', start_body(typed=typed(place_of_service=too_long)), 400, 'typed_too_long'),
            ('a date of birth not a date', start_body(typed=typed(date_of_birth='1970-02-30')), 400,
             'date_of_birth_form'),
            ('a date of birth in another form', start_body(typed=typed(date_of_birth='01/01/1970')), 400,
             'date_of_birth_form'),
            ('a date of service in another form', start_body(typed=typed(date_of_service='2027-1-14')), 400,
             'date_of_service_form'),
            ('an insurance outside the house list', start_body(typed=typed(insurance='other')), 400,
             'insurance_choice'),
            ('an insurance in capitals', start_body(typed=typed(insurance='MEDICARE')), 400, 'insurance_choice'),
            ('a device id with the microphone', start_body(mic_settings={'deviceId': 'abc'}), 400, 'mic_unreadable'),
            ('a setting of another kind', start_body(mic_settings={'sampleRate': '48000'}), 400, 'mic_unreadable'),
            ('settings not an object', start_body(mic_settings=['x']), 400, 'mic_unreadable'),
        )
        for label, body, status, name in cases:
            with self.subTest(case=label):
                self.assertRefusedWith(self.post_json('/api/dictations', body), status, name)
        self.assertNothingWritten(before)
        response = self.client.post('/api/dictations', 'not json', content_type='text/plain')
        self.assertEqual((response.status_code, response.json()['error']), (400, 'Send the request as JSON.'))
        self.assertNothingWritten(before)

    def test_any_document_of_the_library_whatever_the_practices_specialty(self):
        for type_id in ('anesthesia.general_anesthesia_record', 'general.letter', 'schedules.tapering_schedule'):
            with self.subTest(type=type_id):
                response = self.post_json('/api/dictations', start_body(template_id=type_id))
                self.assertEqual(response.status_code, 201, response.content)
                made = dm.Dictation.objects.get(pk=response.json()['id'])
                self.assertEqual((made.template_id, made.template_version, made.template_sha256),
                                 (type_id, 1, library.find(type_id).sha256))

    def test_the_name_to_print_unset_blank_the_username_or_failing_refuses_the_start(self):
        """V1-D-3 and A-7: the start reads the name in force (the membership's latest PrintName row) and applies every
        rule to it again, so a row the route never wrote - blank, the username, padded, a hidden character - refuses too;
        it never reads the account's display name."""
        before = self.counts()
        user, membership = ds.member(self.ws, display_name='Dr Display Name Never Printed')
        client = doctor_client(user)
        self.assertRefusedWith(self.post_json('/api/dictations', start_body(), client=client), 409, 'name_unset')
        for name, refusal in (('', 'name_unset'), ('   ', 'name_unset'), (user.username.upper(), 'name_not_printable'),
                              (f' {user.username} ', 'name_not_printable'), ('Dr Pad  Ded', 'name_not_printable'),
                              ('Dr ‮Reversed', 'name_not_printable'), ('Dr Soft­Hyphen', 'name_not_printable'),
                              ('José Decomposed', 'name_not_printable')):
            with self.subTest(name=repr(name)):
                ds.print_name(membership, name)
                self.assertRefusedWith(self.post_json('/api/dictations', start_body(), client=client), 409, refusal)
        self.assertNothingWritten(before)
        ds.print_name(membership, 'Dr Finally Synthetic')
        self.assertEqual(self.post_json('/api/dictations', start_body(), client=client).status_code, 201)

    def test_a_practice_name_that_fails_n11_or_prints_no_ink_refuses_the_start(self):
        before = self.counts()
        for name in ('Synthetic ‮Reversed Practice', 'Synthetic Practice­', 'Café Practice',
                     'Synthetic 中 Practice', 'Synthetic \U0001f600 Practice', '', ' ', '⠀'):
            with self.subTest(name=repr(name)):
                models.Workspace.objects.filter(pk=self.ws.pk).update(name=name)
                self.assertRefusedWith(self.post_json('/api/dictations', start_body()), 409,
                                       'practice_name_not_printable')
        self.assertNothingWritten(before)
        models.Workspace.objects.filter(pk=self.ws.pk).update(name='Synthetic Endoscopy Partners')
        self.assertEqual(self.post_json('/api/dictations', start_body()).status_code, 201)

    def test_with_the_zone_database_removed_the_start_answers_v1_d_3s_sentence_and_writes_nothing(self):
        before = self.counts()
        with mock.patch('dictation.printzone.zoneinfo.ZoneInfo',
                        side_effect=zoneinfo.ZoneInfoNotFoundError('synthetic: the zone data was removed')):
            self.assertRefusedWith(self.post_json('/api/dictations', start_body()), 503, 'zone_unavailable')
        with override_settings(DICTATION_PRINT_TIME_ZONE='Nowhere/Synthetic_Zone'):
            self.assertRefusedWith(self.post_json('/api/dictations', start_body()), 503, 'zone_unavailable')
        self.assertNothingWritten(before)


class AutoStartTests(DictationCase):
    """An Automatic start names no type: the page sends auto true and no template, and the server stores template
    '' / 0 / '' and choose_mode auto, audited dictation.started with auto. A repeat of the page's start answers it, before
    and after its type is heard; every refusal of the start but the type's holds for it; a start by hand is never
    answered by an Automatic dictation of the same key."""

    def counts(self):
        return {'dictations': dm.Dictation.objects.count()}

    def assertNothingWritten(self, before):
        self.assertEqual(dm.Dictation.objects.count(), before['dictations'])
        self.assertEqual(models.AuditEvent.objects.filter(event='dictation.started').count(), 0)
        self.assertEqual(models.AccessRecord.objects.count(), 0)

    def test_an_auto_start_stores_no_type_its_mode_and_an_audit_row_naming_auto(self):
        body = auto_body(mic_settings={'sampleRate': 48000, 'channelCount': 1})
        response = self.post_json('/api/dictations', body)
        self.assertEqual(response.status_code, 201, response.content)
        made = dm.Dictation.objects.get(pk=response.json()['id'])
        self.assertEqual(response.json(), {'id': str(made.pk), 'state': dm.Dictation.RECORDING})
        self.assertEqual(answer_problems(response.json(), 'start'), [])
        self.assertEqual((made.template_id, made.template_version, made.template_sha256, made.choose_mode),
                         ('', 0, '', dm.Dictation.AUTO), 'no type until it is read or chosen')
        self.assertEqual((made.workspace_id, made.author_id, made.attested_by_id, str(made.client_key)),
                         (self.ws.pk, self.user.pk, self.user.pk, body['client_key']))
        self.assertEqual((made.typed, made.mic_settings['sampleRate'], made.state), (typed(), 48000, 'recording'))
        event = models.AuditEvent.objects.get(event='dictation.started')
        self.assertEqual(event.data, {'dictation': str(made.pk), 'template': '', 'version': 0, 'auto': True})
        self.assertEqual((event.workspace_id, event.actor_id, event.encounter_id), (self.ws.pk, self.user.pk, None))

    def test_a_start_by_hand_is_still_the_doctors_choice_and_its_audit_row_is_as_it_was(self):
        for label, body in (('no auto key', start_body()), ('auto false', start_body(auto=False))):
            with self.subTest(start=label):
                response = self.post_json('/api/dictations', body)
                self.assertEqual(response.status_code, 201, response.content)
                made = dm.Dictation.objects.get(pk=response.json()['id'])
                self.assertEqual((made.template_id, made.template_version, made.template_sha256, made.choose_mode),
                                 (COLONOSCOPY['id'], 1, COLONOSCOPY['sha256'], dm.Dictation.DOCTOR))
                event = models.AuditEvent.objects.get(event='dictation.started', data__dictation=str(made.pk))
                self.assertEqual(event.data, {'dictation': str(made.pk), 'template': COLONOSCOPY['id'], 'version': 1})

    def test_only_auto_true_starts_auto_any_other_value_is_a_start_by_hand(self):
        before = self.counts()
        for value in (False, None, 'true', 1, 'yes', {}):
            with self.subTest(auto=value):
                self.assertRefusedWith(self.post_json('/api/dictations', auto_body(auto=value)), 400,
                                       'template_required')
        self.assertNothingWritten(before)

    def test_an_auto_start_that_names_a_type_too_is_refused_and_writes_nothing(self):
        before = self.counts()
        for label, changes in (('a template id', {'template_id': COLONOSCOPY['id']}),
                               ('a version', {'template_version': 1}),
                               ('both', {'template_id': COLONOSCOPY['id'], 'template_version': 1}),
                               ('an empty template id', {'template_id': ''}),
                               ('a null version', {'template_version': None})):
            with self.subTest(case=label):
                self.assertRefusedWith(self.post_json('/api/dictations', auto_body(**changes)), 400,
                                       'auto_and_template')
        self.assertNothingWritten(before)

    def test_every_refusal_of_the_start_but_the_types_holds_for_an_auto_start_and_writes_nothing(self):
        before = self.counts()
        cases = (
            ('no attestation', auto_body(synthetic_attestation=None), 400, 'attestation_required'),
            ('attestation false', auto_body(synthetic_attestation=False), 400, 'attestation_required'),
            ('no client key', auto_body(client_key=None), 400, 'client_key_required'),
            ('a client key not a UUID', auto_body(client_key='key-1'), 400, 'client_key_required'),
            ('typed not an object', auto_body(typed=['ZZPATIENTZZ']), 400, 'typed_unreadable'),
            ('a typed field more', auto_body(typed={**typed(), 'record_number': '123'}), 400, 'typed_unreadable'),
            ('a NUL', auto_body(typed=typed(patient='ZZPATIENTZZ\x00')), 400, 'typed_unstorable'),
            ('too long', auto_body(typed=typed(place_of_service='Z' * (views.TYPED_TEXT_CHARS + 1))), 400,
             'typed_too_long'),
            ('a date of birth not a date', auto_body(typed=typed(date_of_birth='1970-02-30')), 400,
             'date_of_birth_form'),
            ('a date of service in another form', auto_body(typed=typed(date_of_service='2027-1-14')), 400,
             'date_of_service_form'),
            ('an insurance outside the house list', auto_body(typed=typed(insurance='other')), 400,
             'insurance_choice'),
            ('a device id with the microphone', auto_body(mic_settings={'deviceId': 'abc'}), 400, 'mic_unreadable'),
        )
        for label, body, status, name in cases:
            with self.subTest(case=label):
                self.assertRefusedWith(self.post_json('/api/dictations', body), status, name)
        user, membership = ds.member(self.ws)
        self.assertRefusedWith(self.post_json('/api/dictations', auto_body(), client=doctor_client(user)), 409,
                               'name_unset')
        models.Workspace.objects.filter(pk=self.ws.pk).update(name='Synthetic ‮Reversed Practice')
        self.assertRefusedWith(self.post_json('/api/dictations', auto_body()), 409, 'practice_name_not_printable')
        models.Workspace.objects.filter(pk=self.ws.pk).update(name='Synthetic Endoscopy Partners')
        with override_settings(DICTATION_PRINT_TIME_ZONE='Nowhere/Synthetic_Zone'):
            self.assertRefusedWith(self.post_json('/api/dictations', auto_body()), 503, 'zone_unavailable')
        self.assertNothingWritten(before)

    def test_a_repeat_answers_the_auto_dictation_before_and_after_its_type_is_heard(self):
        body = auto_body()
        made = self.post_json('/api/dictations', body).json()
        again = self.post_json('/api/dictations', body)
        self.assertEqual((again.status_code, again.json()), (200, made))
        # its type stored since: the page's repeat is still that start
        dm.Dictation.objects.filter(pk=made['id']).update(template_id=COLONOSCOPY['id'], template_version=1,
                                                          template_sha256=COLONOSCOPY['sha256'],
                                                          state=dm.Dictation.WRITING)
        again = self.post_json('/api/dictations', body)
        self.assertEqual((again.status_code, again.json()), (200, {'id': made['id'], 'state': 'writing'}))
        # the same key with other typed fields, or as a start by hand of the type it holds now, is another start
        self.assertRefusedWith(self.post_json('/api/dictations', {**body, 'typed': typed(patient='ZZPATIENTZZ Other')}),
                               409, 'client_key_used')
        by_hand = start_body(client_key=body['client_key'], template_id=COLONOSCOPY['id'], template_version=1)
        self.assertRefusedWith(self.post_json('/api/dictations', by_hand), 409, 'client_key_used')
        colleague, _ = ds.reviewer(self.ws, name_to_print='Dr Colleague Synthetic')
        self.assertRefusedWith(self.post_json('/api/dictations', body, client=doctor_client(colleague)), 409,
                               'client_key_used')
        self.assertEqual(dm.Dictation.objects.count(), 1)
        self.assertEqual(models.AuditEvent.objects.filter(event='dictation.started').count(), 1)

    def test_a_start_by_hand_is_never_answered_by_an_auto_dictation_and_an_auto_start_never_by_one_by_hand(self):
        by_hand = start_body()
        made = self.post_json('/api/dictations', by_hand).json()
        self.assertRefusedWith(self.post_json('/api/dictations', auto_body(client_key=by_hand['client_key'])), 409,
                               'client_key_used')
        self.assertEqual(self.post_json('/api/dictations', by_hand).json(), made)  # its own repeat, as before
        self.assertEqual(dm.Dictation.objects.count(), 1)


class PrintNameTests(DictationCase):
    def name(self, value, client=None):
        return self.post_json('/api/dictation-print-name', {'name': value}, client=client)

    def test_each_refused_name_writes_no_row(self):
        username = self.user.username
        rows = dm.PrintName.objects.count()
        cases = (
            ('empty', '', 'print_name_required'),
            ('spaces only', '    ', 'print_name_required'),
            ('no-break spaces only', '  ', 'print_name_required'),
            ('not text', None, 'print_name_required'),
            ('a number', 7, 'print_name_required'),
            ('marks only', '́̂', 'print_name_letter'),
            ('punctuation only', '.-.', 'print_name_letter'),
            ('the username in another case', username.upper(), 'print_name_username'),
            ('the username with a trailing space', f'{username} ', 'print_name_username'),
            ('the username after a leading no-break space', f' {username}', 'print_name_username'),
            ('the username in another case, padded', f' {username.title()}  ', 'print_name_username'),
            ('a right-to-left override', 'Dr ‮Ana Ruiz', 'print_name_hidden'),
            ('a soft hyphen', 'Dr Ana­Ruiz', 'print_name_hidden'),
            ('a zero-width space', 'Dr Ana​Ruiz', 'print_name_hidden'),
            ('a character the fonts cannot draw', 'Dr 中 Ruiz', 'print_name_not_printable'),
            ('a character past the fonts', 'Dr Ruiz \U0001f600', 'print_name_not_printable'),
            ('over 120 characters', 'Dr ' + 'A' * 118, 'print_name_too_long'),
        )
        for label, value, refusal in cases:
            with self.subTest(case=label):
                self.assertRefusedWith(self.name(value), 400, refusal)
        self.assertEqual(dm.PrintName.objects.count(), rows)
        self.assertFalse(models.AuditEvent.objects.filter(event='dictation.print_name_set').exists())
        self.assertEqual(len('Dr ' + 'A' * 117), 120)
        self.assertEqual(self.name('Dr ' + 'A' * 117).status_code, 200)  # exactly 120 is allowed

    def test_a_padded_name_is_stored_normalised_and_the_same_name_again_writes_nothing(self):
        response = self.name('  Dr  José\t Ruiz  ')
        self.assertEqual(response.status_code, 200, response.content)
        row = dm.PrintName.objects.get(pk=response.json()['id'])
        self.assertEqual(response.json(), {'id': row.pk, 'changed': True})
        self.assertEqual((row.name, row.membership_id), ('Dr José Ruiz', self.membership.pk))
        event = models.AuditEvent.objects.get(event='dictation.print_name_set')
        self.assertEqual(event.data, {'print_name': row.pk})
        self.assertNotIn('Ruiz', response.content.decode())
        again = self.name('Dr José Ruiz')
        self.assertEqual(again.json(), {'id': row.pk, 'changed': False})
        self.assertEqual(models.AuditEvent.objects.filter(event='dictation.print_name_set').count(), 1)
        changed = self.name('Dr Ana Ruiz')
        self.assertEqual(changed.json()['changed'], True)
        self.assertEqual(views.name_in_force(self.membership).name, 'Dr Ana Ruiz')
        self.assertEqual(dm.PrintName.objects.filter(membership=self.membership).count(), 3)  # the factory's, then two

    def test_an_automated_agent_is_refused_even_past_the_gate(self):
        """D-DB-7: the gate already gives an agent the unknown URL (tests/test_dictation_api.py); the route refuses one
        on its own too, called here directly past the gate."""
        agent, membership = ds.agent(self.ws)
        request = RequestFactory().post('/api/dictation-print-name', '{"name": "Dr Agent"}',
                                        content_type='application/json')
        request.user, request.dictation_membership = agent, membership
        response = house_api.api_view(views.print_name)(request)
        self.assertEqual(response.status_code, 403)
        self.assertFalse(dm.PrintName.objects.filter(membership=membership).exists())


@override_settings(STORAGES=PLAIN_STATIC)
class FixtureAccountTests(DictationCase):
    """The two ways the platform makes an account with no name of its own: the console's add-person with its name left
    empty (display name '') and provision with no display name (display name = the username). Neither name is ever read
    as the name to print."""

    def setUp(self):
        super().setUp()
        from tests.test_admin_console import ActsClient, use_throttle
        use_throttle(self)
        operator_user = models.User.objects.create_user(username='synthetic-operator-a', password='synthetic-Pass-77!')
        self.ops = ActsClient(ops.admin_client(operator_user))

    def ready(self, user):
        """The account past its first sign-in's forced password change, so the session lets its requests through."""
        models.User.objects.filter(pk=user.pk).update(password_change_required_at=None)
        user.refresh_from_db()
        return doctor_client(user)

    def test_the_consoles_add_person_with_its_name_empty(self):
        response = self.ops.post('/ops/people/add', {'workspace': str(self.ws.pk), 'username': 'dr.unnamed',
                                                     'name': '', 'role': 'reviewer'})
        self.assertEqual(response.status_code, 200, response.content[:500])
        person = models.User.objects.get(username='dr.unnamed')
        self.assertEqual(person.display_name, '')
        client = self.ready(person)
        self.assertRefusedWith(self.post_json('/api/dictations', start_body(), client=client), 409, 'name_unset')
        self.assertEqual(client.get('/api/dictations').json()['print_name'],
                         {'set': False, 'name': None, 'printable': False})
        for value in ('DR.UNNAMED', ' dr.unnamed', ' Dr.Unnamed '):
            self.assertRefusedWith(self.post_json('/api/dictation-print-name', {'name': value}, client=client), 400,
                                   'print_name_username')
        self.assertEqual(self.post_json('/api/dictation-print-name', {'name': 'Dr Unnamed Synthetic'},
                                        client=client).status_code, 200)
        self.assertEqual(self.post_json('/api/dictations', start_body(), client=client).status_code, 201)

    def test_provision_with_no_display_name(self):
        with tempfile.TemporaryDirectory() as folder:
            secret = Path(folder) / 'owner'
            secret.write_text('owner-Pass-0rd-for-tests-4417\n', encoding='utf-8')
            call_command('provision', '--owner-username', 'owner-plain', '--owner-password-file', str(secret),
                         '--workspace-name', 'Synthetic Provisioned Practice', stdout=io.StringIO())
        owner = models.User.objects.get(username='owner-plain')
        self.assertEqual(owner.display_name, 'owner-plain')  # provisioning stores the username as the display name
        workspace = models.Membership.objects.get(user=owner).workspace
        ds.set_access(workspace, True)
        client = self.ready(owner)
        self.assertRefusedWith(self.post_json('/api/dictations', start_body(), client=client), 409, 'name_unset')
        self.assertRefusedWith(self.post_json('/api/dictation-print-name', {'name': 'OWNER-PLAIN'}, client=client), 400,
                               'print_name_username')
        self.assertFalse(dm.PrintName.objects.filter(membership__user=owner).exists())
        self.assertFalse(dm.Dictation.objects.filter(author=owner).exists())
