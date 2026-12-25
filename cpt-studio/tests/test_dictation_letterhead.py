"""The practice's letterhead (dictation.letterhead): an owner sets the address, the phone and the fax once, and each
document signed from then on prints them under the practice's name, as the page showed them over it. Through the real
routes, the file store and both renderers. Synthetic data only."""
from __future__ import annotations

import json
from unittest import mock

from django.db import connection
from django.test.utils import CaptureQueriesContext

from dictation import letterhead, views_note, views_passkeys
from dictation import models as dm
from dictation.render import note_document
from studio import models as house
from tests import dictation_agent_support as a
from tests import dictation_support as ds
from tests.test_dictation_api import answer_problems
from tests.test_dictation_render import docx_read, pdf_pages
from tests.test_dictation_review import ReviewCase

URL = '/api/dictation-practice-details'
PRACTICE = 'Synthetic review practice'
FULL = {'address': '100 Synthetic Way\nSuite 2\nSan Diego, CA 92100', 'phone': '(619) 555-0100',
        'fax': '(619) 555-0101'}
LINES = ['100 Synthetic Way', 'Suite 2', 'San Diego, CA 92100', 'Phone: (619) 555-0100 \u00b7 Fax: (619) 555-0101']
NONE = dict.fromkeys(FULL, '')


class LetterheadCase(ReviewCase):
    def setUp(self):
        super().setUp()
        self.owner, self.owns = ds.owner(self.practice)
        self.office = ds.doctor_client(self.owner)

    def set(self, client=None, **typed):
        """The answer to a Save of ``typed`` by the owner, or by ``client``'s person; a box not named is empty, and one of
        None was not typed in."""
        return (client or self.office).post(URL, json.dumps({**NONE, **typed}), content_type='application/json')

    def now(self, client=None):
        answer = (client or self.client).get(URL)
        self.assertEqual((answer.status_code, answer_problems(answer.json(), 'practice_details')), (200, []))
        return answer.json()


class TheSettingTests(LetterheadCase):
    def test_an_owner_sets_it_and_whoever_dictates_reads_what_prints(self):
        self.assertEqual(self.now(), {'letterhead': {'practice': PRACTICE, 'lines': []}, **NONE, 'may_change': False})
        answer = self.set(**FULL)
        now = {'letterhead': {'practice': PRACTICE, 'lines': LINES}, **FULL}
        self.assertEqual((answer.status_code, answer.json()), (200, {**now, 'may_change': True, 'changed': True}),
                         'what is in force now, as a read answers it')
        self.assertEqual(answer_problems(answer.json(), 'practice_details_set'), [])
        for client, may_change in ((self.client, False), (self.office, True)):
            self.assertEqual(self.now(client), {**now, 'may_change': may_change})
        self.assertEqual(self.set(**FULL).json(), {**now, 'may_change': True, 'changed': False},
                         'in force already: nothing is written')
        row = dm.PracticeDetails.objects.get()
        event = house.AuditEvent.objects.get(event='dictation.practice_details_set')
        self.assertEqual((row.membership, event.workspace, event.actor, event.data),
                         (self.owns, self.practice, self.owner, {'practice_details': row.pk}))

    def test_what_is_empty_prints_nothing(self):
        for typed, lines in (({'address': 'One Street'}, ['One Street']), ({'phone': '555 0100'}, ['Phone: 555 0100']),
                             ({'fax': '555 0101'}, ['Fax: 555 0101']), ({}, [])):
            self.assertTrue(self.set(**typed).json()['changed'])
            self.assertEqual(self.now()['letterhead']['lines'], lines)

    def test_a_save_changes_only_what_was_typed_whatever_another_window_set_meanwhile(self):
        # a page drawn before anything was set, and one drawn before the address moved: neither takes back the other's
        self.set(**FULL)
        for typed, now in (({'phone': '555 0177'}, {**FULL, 'phone': '555 0177'}),
                           ({'address': '900 New Street'}, {**FULL, 'phone': '555 0177', 'address': '900 New Street'}),
                           ({'fax': ''}, {'phone': '555 0177', 'address': '900 New Street', 'fax': ''})):
            answer = self.set(**{**dict.fromkeys(FULL), **typed}).json()
            shown = self.now()
            self.assertEqual(answer, {**self.now(self.office), 'changed': True}, 'the other window\'s part too')
            self.assertEqual({name: shown[name] for name in FULL}, now)
        self.assertFalse(self.set(**dict.fromkeys(FULL)).json()['changed'], 'nothing typed, nothing written')
        self.assertFalse(self.set(**{**dict.fromkeys(FULL), 'fax': ''}).json()['changed'])
        self.assertEqual(dm.PracticeDetails.objects.count(), 4)

    def test_two_owners_set_it_one_after_the_other(self):
        with CaptureQueriesContext(connection) as asked:
            self.set(**FULL)
        locks = [one['sql'] for one in asked if 'FOR NO KEY UPDATE' in one['sql'] and 'studio_workspace' in one['sql']]
        self.assertEqual(len(locks), 1)
        self.assertIn(self.practice.pk.hex, locks[0].replace('-', ''))

    def test_only_an_owner_of_this_practice_changes_it(self):
        answer = self.set(self.client, **FULL)
        self.assert_refused(answer, 'owners_only', 403)
        self.assertEqual(answer.json()['error'], letterhead.OWNERS_ONLY)
        self.assertEqual(self.set(ds.doctor_client(ds.viewer(self.practice)[0]), **FULL).status_code, 404)
        elsewhere = ds.doctor_client(ds.owner(ds.practice('Another synthetic practice'))[0])
        self.assertTrue(self.set(elsewhere, **FULL).json()['changed'])
        self.assertEqual((self.now(elsewhere)['letterhead']['lines'], self.now()['letterhead']['lines']), (LINES, []))

    def test_what_cannot_print_is_said_at_its_field_and_nothing_is_kept(self):
        for typed, fields in (({'address': '1\n2\n3\n4'}, {'address': letterhead.MANY}),
                              ({**FULL, 'address': '1\n \n3'}, {'address': letterhead.EMPTY}),
                              ({'address': f'1\n{"x" * 81}'}, {'address': letterhead.LONG}),
                              ({'phone': '555\t0100', 'fax': '555  0101'},
                               {'phone': letterhead.SPACES, 'fax': letterhead.SPACES}),
                              ({'phone': '5' * 81, 'fax': '\U0001f4e0 555'},
                               {'phone': letterhead.LONG, 'fax': 'This character cannot be printed: fax machine'})):
            with self.subTest(typed):
                answer = self.set(**typed)
                self.assertEqual((answer.status_code, answer.json()['error'], answer.json()['details']),
                                 (400, letterhead.NOT_SAVED, {'refusal': 'not_printable', 'fields': fields}))
        for body in ({}, {**NONE, 'more': ''}, {**NONE, 'fax': 5}, {**NONE, 'fax': 'a\u0000'}):
            answer = self.office.post(URL, json.dumps(body), content_type='application/json')
            self.assertEqual((answer.status_code, answer.json()['error']), (400, views_passkeys.SHAPE), body)
        self.assertFalse(dm.PracticeDetails.objects.exists())

    def test_a_line_is_kept_exactly_as_typed_but_for_the_white_space_at_its_ends(self):
        self.set(address='  100 Synthetic Way \r\n\tSuite 2\n\n', phone=' 555\u00a00100 ', fax='5' * 80)
        now = self.now()
        self.assertEqual([now[name] for name in FULL], ['100 Synthetic Way\nSuite 2', '555\u00a00100', '5' * 80])

    def test_a_line_is_refused_exactly_when_no_file_can_print_it(self):
        lines = ('P.O. Box 5 & 6 <x>', '5\u201310 Main St., #3', 'M\u00fcnchen \u00bd', 'a\u00a0b', 'a  b', 'a\tb',
                 'a\u2009b', 'a\u2028b', 'a\u200bb', 'a\u00adb', '\ufeffa', '\u05d0', 'Suite \u0663', '\U0001f4de 555',
                 '\u6771\u4eac', 'e\u0301')
        refused = [line for line in lines if letterhead._problem(line)]
        self.assertEqual(refused, [line for line in lines if note_document.printable_problem(line) is not None])
        self.assertEqual(len(refused), len(lines) - 4)


class TheSignedDocumentTests(LetterheadCase):
    def signed(self, dictation):
        self.assertEqual(self.sign(dictation).status_code, 200)
        return dm.NoteSignature.objects.get(dictation=dictation)

    def over_title(self, dictation) -> list:
        """The lines from the practice's name to the title on page 1 of the PDF and of the Word file."""
        pdf, word = (self.client.get(f'/api/dictations/{dictation.pk}/files/{fmt}').content for fmt in ('pdf', 'docx'))
        title = dm.NoteSignature.objects.get(dictation=dictation).text.split('\n', 1)[0]
        return [lines[lines.index(PRACTICE):lines.index(title)] for lines in (
            [line.strip() for line in pdf_pages(pdf)[0].split('\n')], docx_read(word)['body'])]

    def test_a_document_prints_what_is_in_force_when_it_is_signed_and_names_it(self):
        bare, letter = self.in_review(kind=a.LETTER), self.in_review(kind=a.LETTER)
        before = self.signed(bare)
        self.set(**FULL)
        self.assertEqual(self.review(letter)['letterhead'], {'practice': PRACTICE, 'lines': LINES})
        signature, row = self.signed(letter), dm.PracticeDetails.objects.get()
        self.assertEqual((before.practice_details, signature.practice_details), (None, row))
        self.assertEqual(self.over_title(bare), [[PRACTICE]] * 2)
        self.assertEqual(self.over_title(letter), [[PRACTICE, *LINES]] * 2)
        self.assertEqual(signature.text.split('\n')[:-1], before.text.split('\n')[:-1], 'the signed text has none')
        # a document already signed stays as it is
        self.set(phone='555 0199')
        self.assertEqual(self.over_title(letter), [[PRACTICE, *LINES]] * 2)
        signature.refresh_from_db()
        self.assertEqual(signature.practice_details, row)

    def test_one_that_changed_since_the_page_was_drawn_is_looked_at_before_it_is_signed(self):
        letter = self.in_review(kind=a.LETTER)
        for typed in (FULL, {**FULL, 'fax': ''}, {}):  # the first ever set, one line of it changed, all of it taken out
            shown = self.review(letter)['shown_sha256']
            self.assertTrue(self.set(**typed).json()['changed'])
            answer = self.sign(letter, shown)
            self.assert_refused(answer, 'changed')
            self.assertEqual(answer.json()['error'], views_note.CHANGED)
        self.assert_nothing_signed(letter)
        # changed and changed back: what the page shows is what prints, and the row in force is the one named
        self.set(**FULL)
        shown = self.review(letter)['shown_sha256']
        self.set()
        self.set(**FULL)
        self.assertEqual(self.sign(letter, shown).status_code, 200)
        self.assertEqual(dm.NoteSignature.objects.get().practice_details, dm.PracticeDetails.objects.latest('id'))

    def test_what_was_compared_is_what_prints_whatever_is_set_meanwhile(self):
        self.set(**FULL)
        letter, row, ready = self.in_review(kind=a.LETTER), dm.PracticeDetails.objects.get(), views_note._ready

        def then_changed(*given):
            done = ready(*given)
            ds.practice_details(self.owns, phone='555 0199')
            return done
        with mock.patch.object(views_note, '_ready', then_changed):
            signature = self.signed(letter)
        self.assertEqual((signature.practice_details, self.over_title(letter)), (row, [[PRACTICE, *LINES]] * 2))
