"""D452: what a practice's doctors signed that no coded document holds - a letter, a schedule, a note whose coding waits -
opens for every member at /signed/, whatever becomes of the practice's Dictation switch, each page and each file recorded
as read before it is served (dictation.practice). Through the real routes. Synthetic data only."""
from __future__ import annotations

import hashlib
import uuid
from datetime import timedelta
from unittest import mock

from django.db import connection
from django.test import override_settings
from django.utils import timezone

from dictation import audio_store, handoff, practice
from dictation import models as dm
from studio import billing, intake, read_audit
from studio import models as house
from tests import dictation_agent_support as a
from tests import dictation_support as ds
from tests.test_dictation_members import WORD
from tests.test_dictation_page import PLAIN_STATIC
from tests.test_dictation_review import NAME, PATIENT, ReviewCase

LINK = '<a href="/signed/" id="signedNav">'


@override_settings(STORAGES=PLAIN_STATIC)
class SignedDocumentsTests(ReviewCase):
    def setUp(self):
        super().setUp()
        self.colleague = ds.doctor_client(ds.viewer(self.practice)[0])

    def signed(self, **more):
        dictation = self.in_review(**more)
        self.assertEqual(self.sign(dictation).status_code, 200)
        return dictation

    def shown(self, client=None, query='', status=200) -> str:
        answer = (client or self.colleague).get(f'/signed/{query}')
        self.assertEqual(answer.status_code, status, answer.content[:300])
        return answer.content.decode()

    def reads(self, view) -> list:
        return [(row.outcome, row.workspace_id, row.count, row.filters, row.encounter_ids) for row in
                house.AccessRecord.objects.filter(view=view).order_by('created_at')]

    def test_a_colleague_finds_what_is_signed_and_not_coded_and_nothing_else(self):
        letter, taper = self.signed(kind=a.LETTER), self.signed(kind=a.TAPER)
        coded, unsigned = self.signed(), self.in_review(kind=a.LETTER)
        page = self.shown()
        titles = [dm.NoteSignature.objects.get(dictation=one).draft.answer['note']['title'] for one in (taper, letter)]
        self.assertEqual([f'/signed/{one.pk}/' in page for one in (letter, taper, coded, unsigned)],
                         [True, True, False, False])
        self.assertLess(page.index(f'/signed/{taper.pk}/'), page.index(f'/signed/{letter.pk}/'), 'the newest first')
        for words in (*titles, PATIENT, 'Born 1 Jan 1970', 'Date of service 14 Jan 2027', NAME):
            self.assertIn(words, page)
        self.assertNotIn('Waits to be coded', page)
        self.assertEqual(self.reads(read_audit.DICTATION_LIST), [(read_audit.SERVED, self.practice.pk, 2, {
            'signed': 'practice', 'before': '', 'dictations': [str(taper.pk), str(letter.pk)]}, [])])

    def test_each_file_is_the_one_signed_and_each_download_is_recorded(self):
        letter = self.signed(kind=a.LETTER)
        for fmt, media_type in (('pdf', 'application/pdf'), ('docx', WORD)):
            row = dm.NoteFile.objects.get(fmt=fmt)
            answer = self.colleague.get(f'/signed/{letter.pk}/{fmt}')
            self.assertEqual((answer.status_code, answer['Content-Type'], hashlib.sha256(answer.content).hexdigest(),
                              answer['Content-Disposition']),
                             (200, media_type, row.sha256, f'attachment; filename="{row.download_name}"'))
        self.assertEqual(self.reads(read_audit.DICTATION_FILE), [
            (read_audit.SERVED, self.practice.pk, None,
             {'dictation': str(letter.pk), 'signed': 'practice', 'format': fmt}, []) for fmt in ('pdf', 'docx')])

    def test_the_signed_text_is_given_as_it_was_signed_to_be_copied_and_the_read_is_recorded(self):
        """The page holds no text: it is asked for by a row's button, which a script of the page shows."""
        letter = self.signed(kind=a.LETTER)
        signature = dm.NoteSignature.objects.get(dictation=letter)
        page = self.shown()
        title = signature.text.splitlines()[0]
        self.assertIn(f'data-copy="/signed/{letter.pk}/text" aria-label="Copy text of {title}, {PATIENT}" hidden>'
                      'Copy text</button> <span role="status"></span>', page)
        self.assertIn('<script defer src="/static/dictation/signed.js"></script>', page)
        self.assertNotIn('Electronically signed', page)
        answer = self.colleague.get(f'/signed/{letter.pk}/text')
        self.assertEqual((answer.status_code, answer['Content-Type'], answer['Cache-Control'], answer.content),
                         (200, 'text/plain; charset=utf-8', 'no-store', signature.text.encode('utf-8')))
        self.assertEqual(hashlib.sha256(answer.content).hexdigest(), signature.text_sha256)
        self.assertEqual(self.reads(read_audit.DICTATION_FILE), [(read_audit.SERVED, self.practice.pk, None, {
            'dictation': str(letter.pk), 'signed': 'practice', 'format': 'text'}, [])])

    def test_nobody_outside_the_practice_reads_one_and_nobody_reads_an_unsigned_one(self):
        letter, unsigned = self.signed(kind=a.LETTER), self.in_review(kind=a.LETTER)
        elsewhere = ds.doctor_client(ds.owner(ds.practice('Another synthetic practice'))[0])
        self.assertNotIn(str(letter.pk), self.shown(elsewhere))
        for fmt in ('pdf', 'text'):
            self.assertEqual(elsewhere.get(f'/signed/{letter.pk}/{fmt}').status_code, 404)
            for missing in (unsigned.pk, uuid.uuid4()):
                self.assertEqual(self.colleague.get(f'/signed/{missing}/{fmt}').status_code, 404)
        self.assertEqual(self.reads(read_audit.DICTATION_FILE), [
            (read_audit.REFUSED, self.practice.pk, None,
             {'dictation': str(letter.pk), 'signed': 'practice', 'format': fmt}, []) for fmt in ('pdf', 'text')])
        self.assertEqual(self.colleague.get(f'/signed/{letter.pk}/txt').status_code, 404)
        left, membership = ds.viewer(self.practice)
        membership.active = False
        membership.save(update_fields=['active'])
        for path in ('/signed/', f'/signed/{letter.pk}/pdf', f'/signed/{letter.pk}/text'):
            self.assertEqual(ds.doctor_client(left).get(path).status_code, 404)
            asked = self.client_class(HTTP_HOST='cpt.quillmd.com').get(path)
            self.assertEqual((asked.status_code, asked['Location']), (302, f'/login/?next={path}'))
            self.assertEqual(self.colleague.post(path).status_code, 405)

    def test_it_stays_readable_with_dictation_off_and_the_practice_closed(self):
        letter = self.signed(kind=a.LETTER)
        ds.set_access(self.practice, False)
        house.Workspace.objects.filter(pk=self.practice.pk).update(closed_at=timezone.now())
        for client in (self.client, self.colleague):
            self.assertIn(f'/signed/{letter.pk}/pdf', self.shown(client))
            self.assertEqual(client.get(f'/signed/{letter.pk}/docx').status_code, 200)
            self.assertIn(LINK, client.get('/').content.decode())
        self.assertEqual(self.client.get(f'/api/dictations/{letter.pk}').status_code, 404, 'the dictation itself is behind it')

    def test_the_menu_names_it_only_where_there_is_something(self):
        self.signed()
        self.in_review(kind=a.LETTER)
        self.assertNotIn(LINK, self.colleague.get('/').content.decode())
        self.assertIn('Nothing here.', self.shown())
        self.signed(kind=a.LETTER)
        self.assertIn(LINK, self.colleague.get('/').content.decode())

    def test_older_ones_follow_page_by_page_in_one_number_of_statements(self):
        letters = [self.signed(kind=a.LETTER) for _ in range(3)]
        with mock.patch.object(practice, 'PAGE_ROWS', 1), self.assertNumQueries(self.statements('')):
            self.shown()
        with mock.patch.object(practice, 'PAGE_ROWS', 2):
            first = self.shown()
            self.assertEqual([str(one.pk) in first for one in letters], [False, True, True])
            self.assertNotIn('Newest', first)
            older = first.split('href="/signed/?before=', 1)[1].split('"', 1)[0]
            last = self.shown(query=f'?before={older}')
            self.assertEqual([str(one.pk) in last for one in letters], [True, False, False])
            self.assertIn('<a class="button" href="/signed/">Newest</a>', last)
            self.assertNotIn('Older</a>', last)
        self.shown(query='?before=not-a-cursor', status=404)

    def statements(self, query) -> int:
        """How many statements the whole list asks: as many as a page of one asks."""
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        with CaptureQueriesContext(connection) as asked:
            self.shown(query=query)
        return len(asked)

    def test_what_cannot_be_read_or_recorded_is_not_served(self):
        letter = self.signed(kind=a.LETTER)
        paths = ('/signed/', f'/signed/{letter.pk}/pdf', f'/signed/{letter.pk}/text')
        with mock.patch.object(read_audit, 'record', side_effect=read_audit.NotRecorded('no')):
            for path in paths:
                answer = self.colleague.get(path)
                self.assertEqual(answer.status_code, 503)
                self.assertContains(answer, read_audit.NOT_RECORDED, status_code=503)
                for words in (PATIENT, 'Electronically signed'):
                    self.assertNotIn(words, answer.content.decode())
        for entry in audio_store.stored_entries(self.practice.pk):
            entry.path.write_bytes(entry.path.read_bytes() + b' ')
        with connection.cursor() as cursor:
            cursor.execute("UPDATE dictation_notesignature SET text = 'A text nobody signed.'")
        for path in paths[1:]:
            self.assertContains(self.colleague.get(path), practice.UNREADABLE, status_code=409)
        self.assertEqual(self.reads(read_audit.DICTATION_FILE), [])
        with override_settings(DICTATION_PRINT_TIME_ZONE='Nowhere/None'):
            self.assertNotIn(PATIENT, self.shown(status=503))
        self.assertEqual(self.reads(read_audit.DICTATION_LIST), [])

    @override_settings(BILLING='enforce')
    def test_a_note_stands_here_only_while_its_coding_waits(self):
        note = self.in_review()
        for number in range(2):
            intake.create_encounter(membership=self.membership, user=self.user, title=f'Synthetic pasted note {number}',
                                    text=f'Synthetic pasted note number {number}.', client_key=uuid.uuid4())
        self.assertEqual(self.sign(note).status_code, 200)
        page = self.shown()
        self.assertIn(f'/signed/{note.pk}/pdf', page)
        self.assertIn('Waits to be coded', page)
        billing.give_bonus(billing.account_for(self.practice), amount_cents=1600, reason='goodwill', note='Synthetic.',
                           requested_by='Synthetic Operator', by=None, nonce=uuid.uuid4())
        self.assertEqual(handoff.hand_off_waiting(timezone.now() + timedelta(seconds=1))['handed_off'], 1)
        self.assertNotIn(str(note.pk), self.shown())
        # the page drawn before still opens it, and the read names the document it became
        self.assertEqual(self.colleague.get(f'/signed/{note.pk}/pdf').status_code, 200)
        encounter = dm.DictationLink.objects.get(dictation=note).revision.encounter_id
        self.assertEqual(self.reads(read_audit.DICTATION_FILE)[-1][-1], [str(encounter)])

    def test_a_note_signed_under_an_earlier_release_shows_who_signed_it_and_its_files(self):
        letter = self.signed(kind=a.LETTER)
        draft = dm.NoteSignature.objects.get().draft
        other = self.signed(kind=a.LETTER)
        for spoil in (lambda: dm.NoteEdit.objects.create(draft=draft, op={'op': 'line', 'id': 'N99', 'text': 'Gone.'}),
                      lambda: dm.NoteDraft.objects.filter(pk=draft.pk).update(answer={'schema': 'an earlier release'})):
            spoil()  # an act this release does not take, then a form of draft it does not read
            page = self.shown()
            self.assertEqual([page.count(f'/signed/{one.pk}/pdf') for one in (letter, other)], [1, 1])
            self.assertEqual((page.count('Signed document<'), page.count(f'<span>{PATIENT}<br>'), page.count(NAME)),
                             (1, 1, 2))

    def test_the_page_signs_itself_out_with_the_apps_tabs(self):
        page = self.shown()
        for part in ('data-channel="cpt-studio-session"', 'studio/ops_session', 'action="/logout/"',
                     'data-session="', 'url=/login/?reason=idle'):
            self.assertIn(part, page)
        self.assertRegex(page, r'data-idle-seconds="(?:900|8[89]\d)"')  # whole seconds, and the sign-in may be one ago
        self.assertNotIn('data-session=""', page)
        self.assertNotIn('The console', page)
