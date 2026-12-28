"""The passkeys doctors sign with (dictation.passkeys, dictation.views_passkeys, the signature's own part of
dictation.views_note, the console's removal of a person's): the real py_webauthn verification of a software key
(tests.test_second_factor.Authenticator) made for the doctors' host. Synthetic data only."""
from __future__ import annotations

import json
from datetime import timedelta
from unittest import mock

from django.conf import settings
from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from dictation import export, owed, passkeys, printzone, views_note, views_passkeys
from dictation import models as dm
from studio import models as house
from studio import second_factor, zones
from studio import views as house_views
from studio.views import TOO_MANY_WRONG, WRONG_CURRENT, password_refusal
from tests import dictation_agent_support as a
from tests import dictation_support as ds
from tests.test_admin_console import AdminCase, page
from tests.test_dictation_api import answer_problems, shape_problems
from tests.test_dictation_review import ReviewCase
from tests.support import operator
from tests.test_second_factor import PASSWORD, Authenticator

URL = '/api/dictation-passkeys'
ORIGIN = 'https://cpt.quillmd.com'


def device() -> Authenticator:
    """One of the doctor's devices: a passkey for the doctors' host, which checks the person at every use."""
    return Authenticator(rp_id='cpt.quillmd.com', origin=ORIGIN)


def added(user, made=None, label='Synthetic phone') -> tuple:
    """(the device, its row): a passkey of ``user`` as setting one up stores it."""
    made = made or device()
    row = house.SecondFactorCredential.objects.create(user=user, rp_id=settings.SIGNING_RP_ID, label=label,
                                                      credential_id=made.id, public_key=made.public_key())
    return made, row


class PasskeyCase(ReviewCase):
    def send(self, path, body, client=None):
        return (client or self.client).post(path, json.dumps(body), content_type='application/json')

    def options(self, password=None, passkey=None, client=None):
        return self.send(f'{URL}/options', {'password': password, 'passkey': passkey}, client)

    def add(self, credential, label='', client=None):
        return self.send(URL, {'credential': credential, 'label': label}, client)

    def rows(self, user=None):
        return house.SecondFactorCredential.objects.filter(user=user or self.user, rp_id=settings.SIGNING_RP_ID)

    def shown(self, dictation) -> dict:
        return {**self.drawn(dictation), 'shown_sha256': self.review(dictation)['shown_sha256']}

    def asks(self, dictation, shown=None):
        """sign-options' answer for the drawing as it stands, or ``shown``."""
        return self.post(dictation, 'sign-options', shown or self.shown(dictation))

    def challenge(self, dictation, shown=None) -> dict:
        answer = self.asks(dictation, shown)
        self.assertEqual(answer.status_code, 200, answer.content[:300])
        return answer.json()['options']

    def signs(self, dictation, passkey, shown=None):
        return self.post(dictation, 'sign', {**(shown or self.shown(dictation)), 'passkey': passkey})


class SettingOneUpTests(PasskeyCase):
    def test_the_first_is_set_up_with_the_password_and_the_next_with_a_passkey(self):
        elsewhere = ds.practice('Synthetic second practice')
        house.Membership.objects.create(user=self.user, workspace=elsewhere, role=house.Membership.REVIEWER)
        self.assertEqual(self.client.get(URL).json(), {'passkeys': [], 'asked': ''})
        answer = self.options(PASSWORD)
        self.assertEqual((answer.status_code, answer.json()['ask']), (200, 'create'))
        asked = answer.json()['options']
        self.assertEqual((asked['rp'], asked['user']['name'], asked['excludeCredentials']),
                         ({'id': 'cpt.quillmd.com', 'name': 'CPT Studio'}, self.user.username, []))
        self.assertEqual((asked['authenticatorSelection']['userVerification'],
                          asked['authenticatorSelection']['residentKey'], asked['attestation']),
                         ('required', 'preferred', 'none'))
        phone = device()
        answer = self.add(phone.register(asked), '  Office   computer ')
        self.assertEqual(answer.status_code, 200, answer.content[:300])
        row = self.rows().get()
        self.assertEqual((row.label, row.credential_id, row.rp_id), ('Office computer', phone.id, 'cpt.quillmd.com'))
        self.assertEqual(answer.json(), {'asked': 'use', 'passkeys': [
            {'id': str(row.pk), 'label': 'Office computer', 'used': 'Not used yet',
             'added': f'Set up on {printzone.day(row.created_at, zones.name_of(self.practice))}'}]})
        self.assertEqual(answer.json(), self.client.get(URL).json())
        event = house.SecurityEvent.objects.get(event='passkey.added')
        self.assertEqual((event.actor_id, event.subject_id, event.data), (self.user.pk, self.user.pk,
                                                                          {'key': str(row.pk), 'keys': 1}))
        self.assertEqual({(audit.workspace_id, audit.data['passkey']) for audit in
                          house.AuditEvent.objects.filter(event='dictation.passkey_added')},
                         {(self.practice.pk, str(row.pk)), (elsewhere.pk, str(row.pk))})

        # the next: the password opens nothing now, a passkey there is asked for first
        answer = self.options(PASSWORD)
        self.assertEqual((answer.status_code, answer.json()['ask']), (200, 'get'))
        asked = answer.json()['options']
        self.assertEqual(([one['id'] for one in asked['allowCredentials']], asked['userVerification'], asked['rpId']),
                         ([phone.id], 'required', 'cpt.quillmd.com'))
        answer = self.options(passkey=phone.assertion(asked))
        self.assertEqual((answer.status_code, answer.json()['ask']), (200, 'create'))
        self.assertEqual([one['id'] for one in answer.json()['options']['excludeCredentials']], [phone.id])
        answer = self.add(device().register(answer.json()['options']))
        self.assertEqual([one['label'] for one in answer.json()['passkeys']], ['Office computer', 'Passkey'])
        row.refresh_from_db()
        self.assertEqual(answer.json()['passkeys'][0]['used'],
                         f'Last used {printzone.stamp(row.last_used_at, zones.name_of(self.practice))}')

    def test_its_times_are_the_practices_as_it_is_now(self):
        _phone, row = added(self.user)
        house.SecondFactorCredential.objects.filter(pk=row.pk).update(created_at=ds.NIGHT, last_used_at=ds.NIGHT)
        for zone, said in ((None, ('Set up on 14 Jan 2027', 'Last used 14 Jan 2027, 10:00 PM PST')),
                           (ds.NEW_YORK, ('Set up on 15 Jan 2027', 'Last used 15 Jan 2027, 1:00 AM EST'))):
            house.Workspace.objects.filter(pk=self.practice.pk).update(time_zone=zone)
            [key] = self.client.get(URL).json()['passkeys']
            self.assertEqual((key['added'], key['used']), said)

    def test_two_asked_for_at_once_are_two_to_a_device(self):
        """It keeps one passkey for a site and a handle: under one handle, the second window's would take the first's place
        there, though the server keeps the first."""
        handles = {self.options(PASSWORD).json()['options']['user']['id'] for _ in range(2)}
        self.assertEqual(len(handles | {second_factor.bytes_to_base64url(self.user.pk.bytes)}), 3)

    def test_no_password_or_a_wrong_one_makes_none(self):
        for typed, said in ((None, views_passkeys.PASSWORD), ('wrong-password-123', WRONG_CURRENT)):
            with self.subTest(typed=typed):
                answer = self.options(typed)
                self.assert_refused(answer, 'password')
                self.assertIn(said, answer.json()['error'])
        self.assertFalse(house.OneTimeToken.objects.exists())

    def test_what_the_page_cannot_have_sent_is_refused(self):
        for body in ({}, {'password': PASSWORD}, {'password': 1, 'passkey': None}, {'password': None, 'passkey': 'x'},
                     {'password': PASSWORD, 'passkey': None, 'more': 1}, {'password': '\ud800', 'passkey': None}):
            self.assertEqual(self.send(f'{URL}/options', body).status_code, 400, body)
        for body in ({}, {'credential': 'x', 'label': ''}, {'credential': {}, 'label': None}, {'credential': {}},
                     {'credential': {}, 'label': 'a\x00b'}, {'credential': {}, 'label': 'a\ud800'},
                     {'credential': {}, 'label': 'a\x07b'}):
            self.assertEqual(self.send(URL, body).status_code, 400, body)
        self.assertFalse(self.rows().exists())

    def test_what_a_device_says_of_how_it_is_reached_is_kept_as_far_as_it_is_known(self):
        made = device().register(self.options(PASSWORD).json()['options'])
        made['response']['transports'] = [{}, ['usb'], 'internal', 'by post', 7]
        self.assertEqual(self.add(made).status_code, 200)
        self.assertEqual(self.rows().get().transports, ['internal'])

    def test_wrong_passwords_typed_here_are_counted_with_the_account_pages_but_an_operators_apart(self):
        def wrong_ones():
            for _ in range(settings.SIGNIN_USER_DELAY_AFTER):
                self.assertIn(WRONG_CURRENT, self.options('wrong-password-123').json()['error'])
            answer = self.options(PASSWORD)
            self.assert_refused(answer, 'password')
            self.assertIn(TOO_MANY_WRONG[:24], answer.json()['error'])
        wrong_ones()
        self.assertIn(TOO_MANY_WRONG[:24], password_refusal(self.user, PASSWORD))
        house.RateWindow.objects.all().delete()
        operator.grant(self.user)
        wrong_ones()
        with mock.patch.object(house_views, 'ACCOUNT_CHECKS_LIMIT', settings.SIGNIN_USER_DELAY_AFTER):
            self.assertEqual(password_refusal(self.user, PASSWORD), '', 'the console still takes the right one')

    def test_one_asked_for_on_the_password_alone_is_never_the_second(self):
        """Two windows of the same sign-in, or somebody at the open computer who knows the password: the first set up
        ends every other asked for beside none."""
        mine, theirs = (self.options(PASSWORD).json()['options'] for _ in range(2))
        phone, other = device(), device()
        self.assertEqual(self.add(phone.register(mine)).status_code, 200)
        self.assert_refused(self.add(other.register(theirs)), 'passkey_expired')
        self.assertEqual(self.rows().get().credential_id, phone.id)

    def test_of_two_kept_at_the_same_moment_the_second_is_refused(self):
        made, checked = device().register(self.options(PASSWORD).json()['options']), second_factor.checked_registration

        def meanwhile(*given):
            answer = checked(*given)
            added(self.user)
            return answer
        with mock.patch.object(second_factor, 'checked_registration', meanwhile):
            self.assert_refused(self.add(made), 'passkey_expired')
        self.assertEqual(self.rows().count(), 1)

    def test_none_is_kept_once_the_one_that_vouched_for_it_was_removed(self):
        phone, row = added(self.user)
        asked = self.options(passkey=phone.assertion(self.options().json()['options'])).json()['options']
        self.rows().filter(pk=row.pk).update(removed_at=timezone.now())
        self.assert_refused(self.add(device().register(asked)), 'passkey_expired')
        self.assertFalse(self.rows().filter(removed_at__isnull=True).exists())

    def test_what_the_browser_made_serves_once_and_only_as_it_was_asked_for(self):
        def fresh():
            return self.options(PASSWORD).json()['options']
        unchecked = device()
        unchecked.person = 0
        elsewhere = Authenticator(rp_id='quillmd.com', origin=ORIGIN)
        for label, made in (('no person was checked', unchecked.register(fresh())),
                            ('for another host', elsewhere.register(fresh())),
                            ('from another origin', device().register(fresh(), origin='https://evil.example')),
                            ('inside another page', device().register(fresh(), cross_origin=True)),
                            ('for the console', Authenticator().register(fresh())), ('nothing', {})):
            with self.subTest(label):
                self.assert_refused(self.add(made), 'passkey_not_verified')
        asked = fresh()
        self.assert_refused(self.add(device().register({**asked, 'challenge': 'AAAA'})), 'passkey_expired')
        with mock.patch.object(second_factor, '_now', return_value=timezone.now() + timedelta(
                seconds=settings.SECOND_FACTOR_PENDING_SECONDS + 1)):
            self.assert_refused(self.add(device().register(asked)), 'passkey_expired')
        self.assertFalse(self.rows().exists())
        phone = device()
        made = phone.register(asked)
        self.assertEqual(self.add(made).status_code, 200)
        self.assert_refused(self.add(made), 'passkey_expired')
        asked = self.options(passkey=phone.assertion(self.options().json()['options'])).json()['options']
        self.assert_refused(self.add(phone.register(asked)), 'passkey_known')
        self.assertEqual(self.rows().count(), 1)

    def test_only_a_passkey_of_the_account_vouches_for_the_next(self):
        added(self.user)
        stranger, _ = added(ds.reviewer(self.practice)[0])
        unchecked = device()
        added(self.user, unchecked)
        unchecked.person = 0
        for made in (stranger, unchecked, device()):
            self.assert_refused(self.options(passkey=made.assertion(self.options().json()['options'])),
                                'passkey_not_verified')
        self.assertEqual(self.rows().count(), 2)

    def test_an_account_has_ten_at_most(self):
        phone, _ = added(self.user)
        for _ in range(views_passkeys.MOST - 2):
            added(self.user)
        asked = self.options(passkey=phone.assertion(self.options().json()['options'])).json()['options']
        added(self.user)
        answer = self.options()
        self.assert_refused(answer, 'passkeys_full')
        self.assertIn('10 passkeys', answer.json()['error'])
        self.assert_refused(self.add(device().register(asked)), 'passkey_expired')
        self.assertEqual(self.rows().count(), views_passkeys.MOST)

    def test_a_session_that_was_ended_keeps_none(self):
        asked = self.options(PASSWORD).json()['options']
        with mock.patch.object(views_passkeys.sessions, 'act_still_stands', return_value=False):
            self.assert_refused(self.add(device().register(asked)), 'session_ended')
        self.assertFalse(self.rows().exists())

    def test_none_is_kept_while_no_time_can_be_shown(self):
        asked = self.options(PASSWORD).json()['options']
        with override_settings(DICTATION_PRINT_TIME_ZONE='Synthetic/Nowhere'):
            for answer in (self.client.get(URL), self.add(device().register(asked))):
                self.assertEqual((answer.status_code, answer.json()['error']), (503, printzone.ZONE_UNAVAILABLE))
        self.assertFalse(self.rows().exists())

    def test_every_ask_counts_against_the_doctors_own_limit(self):
        colleague, _ = ds.reviewer(self.practice)
        with override_settings(DICTATION_PASSKEY_LIMIT_PER_MEMBER=(2, 600)):
            self.assertEqual([self.options(PASSWORD).status_code for _ in range(3)], [200, 200, 429])
            self.assertEqual(self.add({}).status_code, 429)
            self.assertEqual(self.options(PASSWORD, client=ds.doctor_client(colleague)).status_code, 200)

    def test_the_answers_are_the_contracts(self):
        added(self.user)
        self.assertEqual(answer_problems(self.client.get(URL).json(), 'passkeys'), [])
        self.assertEqual(answer_problems(self.options().json(), 'passkey_options'), [])


class SigningWithOneTests(PasskeyCase):
    def setUp(self):
        super().setUp()
        self.phone, self.key = added(self.user)

    def test_the_signature_names_the_passkey_that_approved_it(self):
        dictation = self.in_review()
        self.assertEqual((self.review(dictation)['passkey'], self.review(dictation)['can_sign']), ('use', True))
        asked = self.challenge(dictation)
        self.assertEqual(([one['id'] for one in asked['allowCredentials']], asked['userVerification'], asked['rpId']),
                         ([self.phone.id], 'required', 'cpt.quillmd.com'))
        made, shown = self.phone.assertion(asked), self.shown(dictation)
        with CaptureQueriesContext(connection) as statements:
            answer = self.signs(dictation, made, shown)
        self.assertEqual(answer.status_code, 200, answer.content[:300])
        self.assertEqual(sum('"studio_secondfactorcredential"' in one['sql'] and one['sql'].endswith('FOR NO KEY UPDATE')
                             for one in statements), 1, 'it cannot be removed while the note is being signed')
        signature = dm.NoteSignature.objects.get()
        self.assertEqual(signature.passkey, self.key)
        [event] = house.AuditEvent.objects.filter(event='dictation.signed')
        self.assertEqual(event.data['passkey'], str(self.key.pk))
        self.assertEqual(export.record(signature)['passkey'], str(self.key.pk))
        self.key.refresh_from_db()
        self.assertEqual((self.key.sign_count, self.key.last_used_at is not None), (1, True))
        self.assertFalse(any('challenge' in name for name in self.client.session.keys()), 'no session holds it')

    def test_the_same_sign_sent_again_answers_the_signature_it_made(self):
        dictation = self.in_review()
        shown = self.shown(dictation)
        made = self.phone.assertion(self.challenge(dictation))
        first, again = self.signs(dictation, made, shown), self.signs(dictation, made, shown)
        self.assertEqual((first.status_code, again.status_code, again.json()), (200, 200, first.json()))
        # the page that lost the answer asks for the passkey again: there is nothing to ask, for this drawing alone
        challenges = house.OneTimeToken.objects.count()
        answer = self.asks(dictation, shown)
        self.assertEqual((answer.status_code, answer.json()), (200, {'options': None}))
        self.assertEqual(answer_problems(answer.json(), 'sign_options'), [])
        self.assertEqual(self.signs(dictation, None, shown).json(), first.json())
        self.assert_refused(self.asks(dictation, {**shown, 'shown_sha256': ds.sha('else')}), 'changed')
        self.assertEqual((dm.NoteSignature.objects.count(), house.OneTimeToken.objects.count()), (1, challenges))

    def test_an_earlier_drawing_of_the_same_words_is_not_answered_as_signed(self):
        """The insurance is not printed: a page that still shows the older one is told, never "Signed"."""
        dictation = self.in_review()
        older = self.shown(dictation)
        self.act(dictation, {'op': 'field', 'field': 'insurance', 'value': 'medicare'})
        shown = self.shown(dictation)
        self.assertEqual((older['draft'], older['shown_sha256']), (shown['draft'], shown['shown_sha256']))
        self.assertEqual(self.signs(dictation, self.phone.assertion(self.challenge(dictation)), shown).status_code, 200)
        self.assert_refused(self.asks(dictation, older), 'changed')
        self.assert_refused(self.signs(dictation, None, older), 'changed')
        self.assertEqual(self.signs(dictation, None, shown).status_code, 200)

    def test_without_one_nothing_is_signed(self):
        dictation = self.in_review()
        self.assert_refused(self.signs(dictation, None), 'passkey')
        unchecked = device()
        added(self.user, unchecked)
        unchecked.person = 0
        colleague, _ = added(ds.reviewer(self.practice)[0])
        for label, passkey in (('no person was checked', unchecked.assertion(self.challenge(dictation))),
                               ('a colleague\'s', colleague.assertion(self.challenge(dictation))),
                               ('from another origin', self.phone.assertion(self.challenge(dictation), origin=f'{ORIGIN}.x')),
                               ('for another host', self.phone.assertion(self.challenge(dictation), rp_id='quillmd.com')),
                               ('signed by another key', self.phone.assertion(self.challenge(dictation),
                                                                              signer=device().key)),
                               ('nothing', {})):
            with self.subTest(label):
                self.assert_refused(self.signs(dictation, passkey), 'passkey_not_verified')
        self.assert_nothing_signed(dictation)

    def test_what_it_approved_signs_that_drawing_and_no_other(self):
        dictation, other = self.in_review(), self.in_review()
        before = self.shown(dictation)
        made = self.phone.assertion(self.challenge(dictation))
        self.assert_refused(self.signs(other, made), 'passkey_expired')
        self.act(dictation, {'op': 'line', 'id': 'N1', 'text': 'Another line.'})
        self.assert_refused(self.signs(dictation, made), 'passkey_expired')
        # the drawing it approved is not the note any more; and what it was used for once, it is not used for again
        self.assert_refused(self.signs(dictation, made, before), 'changed')
        self.assert_refused(self.signs(dictation, made, before), 'passkey_expired')
        # what vouches for a new passkey signs nothing
        asked = self.options().json()['options']
        self.assert_refused(self.signs(dictation, self.phone.assertion(asked)), 'passkey_expired')
        self.assert_nothing_signed(dictation)
        self.assertEqual(self.signs(dictation, self.phone.assertion(self.challenge(dictation))).status_code, 200)
        self.assertEqual(self.signs(other, self.phone.assertion(self.challenge(other))).status_code, 200)

    def test_what_it_approved_is_the_whole_drawing_in_the_same_sign_in(self):
        dictation = self.in_review()

        def written_again():
            with a.answering({a.WRITE: [a.note()], a.CHECK: [a.NOTHING_WRONG]}):
                self.assertEqual(self.again(dictation, a.COLONOSCOPY).status_code, 200)
                a.loop()
        # another draft in the same words; the insurance, which the printed words do not show; the name it is signed
        # under and the letterhead over it, which are no change of the note
        for change in (written_again,
                       lambda: self.act(dictation, {'op': 'field', 'field': 'insurance', 'value': 'medicare'}),
                       lambda: ds.print_name(self.membership, 'Dr Another Synthetic'),
                       lambda: ds.practice_details(self.membership, phone='555 0100')):
            before, made = self.shown(dictation), self.phone.assertion(self.challenge(dictation))
            change()
            self.assertEqual(len(before.items() ^ self.shown(dictation).items()), 2, 'one part of the drawing changed')
            self.assert_refused(self.signs(dictation, made), 'passkey_expired')
        # another sign-in of the same doctor
        shown, made = self.shown(dictation), self.phone.assertion(self.challenge(dictation))
        self.assert_refused(self.send(f'/api/dictations/{dictation.pk}/sign', {**shown, 'passkey': made},
                                      ds.doctor_client(self.user)), 'passkey_expired')
        self.assertEqual(self.signs(dictation, made, shown).status_code, 200)

    def test_the_newest_asked_for_and_the_one_before_it_each_sign_their_own(self):
        """Two windows with two notes: asking in one takes nothing from the other."""
        one, two = self.in_review(), self.in_review()
        first, second = self.challenge(one), self.challenge(two)
        self.assertEqual(self.signs(one, self.phone.assertion(first)).status_code, 200)
        self.assertEqual(self.signs(two, self.phone.assertion(second)).status_code, 200)

    def test_it_is_not_asked_for_while_the_note_cannot_be_signed(self):
        dictation = self.in_review()
        shown = self.shown(dictation)
        self.assert_refused(self.asks(dictation, {**shown, 'shown_sha256': ds.sha('else')}), 'changed')
        self.assert_refused(self.asks(dictation, {**shown, 'draft': shown['draft'] + 1}), 'draft')
        self.assertEqual(self.asks(dictation, {**shown, 'passkey': None}).status_code, 400)
        self.assertEqual(self.asks(dictation, {**shown, 'shown_sha256': 'x'}).status_code, 400)
        self.act(dictation, {'op': 'field', 'field': 'patient', 'value': ''})
        self.assert_refused(self.asks(dictation, {**self.drawn(dictation), 'shown_sha256': shown['shown_sha256']}), 'open')
        self.assertFalse(house.OneTimeToken.objects.exists())

    def test_one_removed_since_signs_nothing(self):
        dictation = self.in_review()
        shown = self.shown(dictation)
        made = self.phone.assertion(self.challenge(dictation))
        self.rows().update(removed_at=timezone.now())
        self.assert_refused(self.signs(dictation, made, shown), 'passkey_not_verified')
        self.assert_refused(self.asks(dictation, shown), 'open')
        added(self.user)  # another stands: the removed one's answer is no answer of it
        made = self.phone.assertion(self.challenge(dictation))
        self.assert_refused(self.signs(dictation, made), 'passkey_not_verified')
        self.assert_nothing_signed(dictation)

    def test_one_removed_between_its_check_and_the_signature_signs_nothing(self):
        dictation = self.in_review()
        shown = self.shown(dictation)
        for module, name, why in ((passkeys, 'signed_with', 'open'), (views_note, '_ready', 'passkey_gone')):
            with self.subTest(name):
                self.rows().update(removed_at=None)
                step = getattr(module, name)

                def then_removed(*given):
                    done = step(*given)
                    self.rows().update(removed_at=timezone.now())
                    return done
                made = self.phone.assertion(self.challenge(dictation, shown))
                with mock.patch.object(module, name, then_removed):
                    self.assert_refused(self.signs(dictation, made, shown), why)
        self.assert_nothing_signed(dictation)

    def test_who_has_had_one_sets_up_the_next_before_signing(self):
        """A lost device: CPT Studio removes its passkey, and the session left open beside it still signs nothing."""
        dictation = self.in_review()
        shown = self.shown(dictation)
        self.rows().update(removed_at=timezone.now())
        self.assertEqual(self.client.get(URL).json(), {'passkeys': [], 'asked': 'set_up'})
        review = self.review(dictation)
        self.assertEqual((review['passkey'], review['open'], review['can_sign']), ('set_up', {'passkey': ['set_up']}, False))
        self.assert_refused(self.signs(dictation, None, shown), 'open')
        self.assert_nothing_signed(dictation)
        phone = device()
        self.assertEqual(self.add(phone.register(self.options(PASSWORD).json()['options'])).json()['asked'], 'use')
        self.assertEqual(self.signs(dictation, phone.assertion(self.challenge(dictation))).status_code, 200)
        self.assertEqual(dm.NoteSignature.objects.get().passkey.credential_id, phone.id)

    def test_a_key_of_the_console_is_no_passkey_of_the_doctors(self):
        self.rows().delete()
        console = Authenticator()
        house.SecondFactorCredential.objects.create(user=self.user, rp_id=settings.WEBAUTHN_RP_ID, label='Console',
                                                    credential_id=console.id, public_key=console.public_key())
        dictation = self.in_review()
        self.assertEqual((self.client.get(URL).json(), self.review(dictation)['passkey']),
                         ({'passkeys': [], 'asked': ''}, ''))
        self.assert_refused(self.asks(dictation), 'passkey_gone')
        added(self.user)
        self.assert_refused(self.signs(dictation, console.assertion(self.challenge(dictation), origin=ORIGIN,
                                                                    rp_id='cpt.quillmd.com')), 'passkey_not_verified')
        self.assertEqual(second_factor.active_keys(self.user).get().credential_id, console.id)  # and the other way round

    def test_asking_counts_against_the_doctors_own_limit(self):
        dictation = self.in_review()
        shown = self.shown(dictation)
        with override_settings(DICTATION_PASSKEY_LIMIT_PER_MEMBER=(1, 600)):
            self.assertEqual([self.asks(dictation, shown).status_code for _ in range(2)], [200, 429])

    def test_the_answers_are_the_contracts(self):
        dictation = self.in_review()
        self.assertEqual(answer_problems(self.asks(dictation).json(), 'sign_options'), [])
        self.assertEqual(shape_problems(self.review(dictation), {'ref': 'review'}), [])


class WhenRealPatientsAreAllowedTests(PasskeyCase):
    """A signature then always asks for one: with none set up, nothing can be signed, and the page says what to do."""

    def setUp(self):
        super().setUp()
        self.dictation = self.in_review()
        self.enterContext(mock.patch.object(owed, 'OWED', ()))
        self.enterContext(override_settings(SYNTHETIC_ONLY=False))

    def test_one_is_set_up_first(self):
        review = self.review(self.dictation)
        self.assertEqual((review['passkey'], review['open'], review['can_sign'], review['shown_sha256']),
                         ('set_up', {'passkey': ['set_up']}, False, ''))
        shown = {**self.drawn(self.dictation), 'shown_sha256': '0' * 64}
        self.assert_refused(self.asks(self.dictation, shown), 'open')
        for passkey, why in ((None, 'open'), ({}, 'passkey_not_verified')):
            self.assert_refused(self.signs(self.dictation, passkey, shown), why)
        self.assert_nothing_signed(self.dictation)
        phone = device()
        self.assertEqual(self.add(phone.register(self.options(PASSWORD).json()['options'])).json()['asked'], 'use')
        review = self.review(self.dictation)
        self.assertEqual((review['passkey'], review['open'], review['can_sign']), ('use', {}, True))
        self.assertEqual(self.signs(self.dictation, phone.assertion(self.challenge(self.dictation))).status_code, 200)


class RemovedOnTheConsoleTests(AdminCase):
    """Remove passkeys for signing: every one the person signs documents with, as when a device is lost."""

    def act(self, person=None, **body):
        return self.ops.post(f'/ops/people/{(person or self.reviewer).pk}/passkeys', body)

    def test_all_of_them_go_and_what_they_signed_still_names_them(self):
        self.assertNotIn('Remove passkeys for signing', page(self.ops.get('/ops/people')))
        rows = [added(self.reviewer)[1], added(self.reviewer)[1]]
        console = house.SecondFactorCredential.objects.create(
            user=self.reviewer, rp_id=settings.WEBAUTHN_RP_ID, label='Console', credential_id='console', public_key=b'x')
        colleague = added(self.owner)[1]
        self.assertIn('Remove passkeys for signing (2)', page(self.ops.get('/ops/people')))
        self.assertIn('Remove passkeys for signing (2)', page(self.ops.get(f'/ops/workspaces/{self.ws.pk}')))
        answer = self.act(back=str(self.ws.pk), requested_by='Ticket 81')
        self.assertEqual((answer.status_code, answer['Location']), (303, f'/ops/workspaces/{self.ws.pk}?done=passkeys'))
        self.assertIn('The passkeys were removed.', page(self.ops.get(answer['Location'])))
        for row in (*rows, console, colleague):
            row.refresh_from_db()
        self.assertEqual([(row.removed_at is not None, row.removed_reason) for row in rows],
                         [(True, 'removed on the console')] * 2)
        self.assertEqual((console.removed_at, colleague.removed_at), (None, None))
        self.assertEqual((passkeys.asked(self.reviewer), passkeys.asked(self.owner)), ('set_up', 'use'))
        event = house.SecurityEvent.objects.get(event='passkey.removed')
        self.assertEqual((event.subject_id, event.actor_id, event.data), (self.reviewer.pk, self.operator_user.pk, {'keys': 2}))
        [row] = house.AuditEvent.objects.filter(event='operator.passkeys_removed')
        self.assertEqual((row.workspace_id, row.data), (self.ws.pk, {'user': str(self.reviewer.pk), 'keys': 2,
                                                                     'username': self.reviewer.username,
                                                                     'requested_by': 'Ticket 81'}))
        self.assertIn('Passkeys for signing removed', page(self.ops.get('/ops/activity')))
        self.assertNotIn('Remove passkeys for signing (2)', page(self.ops.get('/ops/people')))

    def test_a_person_with_none_and_an_operator_are_refused(self):
        other = ds.account(username='second-operator')
        operator.grant(other)
        added(other)
        self.assertEqual(self.act(other).status_code, 409)
        self.assertEqual(passkeys.keys(other).count(), 1)
        answer = self.act()
        self.assertEqual(answer.status_code, 409)
        self.assertIn('The person has no passkey now', page(answer))
        self.assertFalse(house.SecurityEvent.objects.filter(event='passkey.removed').exists())
        self.assertFalse(house.AuditEvent.objects.filter(event='operator.passkeys_removed').exists())


class ResetOnTheServerTests(TestCase):
    def test_a_reset_of_the_account_takes_its_passkeys_too(self):
        user = ds.account()
        added(user)
        second_factor.reset(user, 'Synthetic Admin')
        self.assertFalse(passkeys.keys(user).exists())
        self.assertEqual(passkeys.asked(user), 'set_up')
