"""The passkey a doctor signs with, in a real browser against the real server (tests/frontend/
dictation_passkeys_browser.cjs): Chromium's own virtual device answers what the page asks of it, so the server's options,
the page's bytes, the device's answer and the server's check of it are all the real ones. The harness is
tests/test_dictation_walk.py's. Synthetic data only."""
from unittest import mock

from django.test import override_settings

from dictation import models as dm
from dictation import owed
from studio import models as house
from tests import dictation_agent_support as agents
from tests import dictation_support as ds
from tests import test_dictation_walk as walk


class PasskeysBrowserTests(walk.LiveDictation):
    host = 'localhost'  # a browser has passkeys only for a site it trusts, and an address without https is trusted there

    def test_a_doctor_sets_up_a_passkey_and_signs_with_it_and_nothing_is_signed_without_it(self):
        """As it is once real patients are allowed: the signature waits for the first passkey."""
        user, membership = ds.reviewer(ds.practice(), name_to_print=walk.NAME)
        dictation = agents.in_review(membership, typed=walk.TYPED)
        with (mock.patch.object(owed, 'OWED', ()),
              override_settings(SYNTHETIC_ONLY=False, SIGNING_RP_ID='localhost', SIGNING_ORIGIN=self.live_server_url)):
            shown = self.drive('dictation_passkeys_browser.cjs', user, seconds=240, id=str(dictation.pk))
        self.assertEqual({name: wide for name, wide in shown['wide'].items() if wide}, {}, 'every screen fits a phone')
        self.assertEqual(shown['waits'], {'open': ['Your passkey, set up once'], 'can_sign': False})
        self.assertEqual(shown['refused'], ['passkeysError: The current password is not correct.'])
        self.assertEqual(shown['made'], {'said': ['Your passkey is set up. Every signature asks for it now.'],
                                         'rows': 1, 'asks_password': False})
        self.assertEqual(shown['again'], ['passkeysError: This device already holds a passkey of yours.'])
        self.assertTrue(shown['box'].endswith('Your browser asks for your passkey when you press Sign.'))
        unused = ('noteError: Your passkey was not used, so nothing was signed. Press Sign to try again. If this computer '
                  'has none of your passkeys, open “Your passkeys” below.')
        self.assertEqual(shown['unchecked'], {'said': [unused], 'can_sign': True})
        self.assertEqual(shown['signed'], 'Colonoscopy report')

        key = house.SecondFactorCredential.objects.get()
        self.assertEqual((key.user_id, key.rp_id, key.label), (user.pk, 'localhost', 'Office computer'))
        self.assertIsNotNone(key.last_used_at)
        self.assertEqual(dm.NoteSignature.objects.get(dictation=dictation).passkey_id, key.pk)
        signs = [request for request in shown['requests'] if request['path'].endswith('/sign')]
        self.assertEqual([request['status'] for request in signs], [200], 'one Sign was sent: the one the device approved')
