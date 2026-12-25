"""D452: the PDF and the Word file of a signed, coded note are the practice's: every member downloads them from the coded
document, recorded like any other read, and they go into its exports. What is not signed stays the dictating doctor's; a
signed document that is never coded opens on the practice's own page (tests/test_dictation_practice.py). Through the real
routes. Synthetic data only."""
from __future__ import annotations

import hashlib
import io
import uuid
import zipfile
from datetime import timedelta
from types import SimpleNamespace

from dictation import audio_store
from dictation import models as dm
from studio import customer, physician_report, read_audit, record_bundle
from studio import models as house
from tests import dictation_support as ds
from tests.support import coding
from tests.test_dictation_api import with_files
from tests.test_dictation_review import ReviewCase

WORD = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
FORMATS = (('', 'pdf', 'application/pdf'), ('?format=original', 'docx', WORD))


class ASignedNoteIsThePracticesTests(ReviewCase):
    def setUp(self):
        super().setUp()
        self.dictation = self.in_review()
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.sign(self.dictation).status_code, 200)
        self.encounter = dm.DictationLink.objects.get().revision.encounter
        self.base = f'/api/encounters/{self.encounter.pk}/original'
        self.files = {row.fmt: row for row in dm.NoteFile.objects.all()}
        self.colleague = ds.doctor_client(ds.viewer(self.practice)[0])

    def reads(self) -> list:
        return [(row.outcome, row.filters, row.encounter_ids) for row in
                house.AccessRecord.objects.filter(view=read_audit.MEMBER_DOWNLOAD).order_by('created_at')]

    def test_a_colleague_downloads_what_was_signed_and_each_download_is_recorded(self):
        block = self.colleague.get(f'/api/encounters/{self.encounter.pk}').json()['document']
        self.assertEqual((block['name'], block['kind'], block['media_type'], block['original_url'], block['view_url']),
                         ('Dictated note', 'paste', 'text/plain', self.base, f'{self.base}?view=1'))
        for query, fmt, media_type in FORMATS:
            answer = self.colleague.get(self.base + query)
            self.assertEqual((answer.status_code, answer['Content-Type']), (200, media_type))
            self.assertEqual(hashlib.sha256(answer.content).hexdigest(), self.files[fmt].sha256)
            self.assertEqual(answer['Content-Disposition'], f'attachment; filename="{self.files[fmt].download_name}"')
        self.assertEqual(self.reads(), [(read_audit.SERVED, {'format': f'signed_{fmt}'}, [str(self.encounter.pk)])
                                        for _, fmt, _ in FORMATS])
        shown = self.colleague.get(f'{self.base}?view=1')
        self.assertEqual(shown.content.decode(), dm.NoteSignature.objects.get().text, 'the page shows the text that is coded')

    def test_they_stay_the_notes_own_once_addenda_were_coded_with_it(self):
        """A release after this one codes the document again together with addenda to its note, and links each, as the note
        is linked, to the revision it came into. The note is the one the document was made of, whichever of their random
        ids sorts first; and the record still hands out each addendum signed to it."""
        note = dm.NoteSignature.objects.get()
        copied = {name: getattr(note, name) for name in ('draft', 'print_name', 'text', 'text_sha256', 'shown_sha256',
                                                         'signed_by', 'signed_at')}
        record = [('original/pasted-text.txt', note.text.encode('utf-8')),
                  *((f'original/{self.files[fmt].download_name}',
                     audio_store.read_note_file(self.dictation, self.files[fmt].stored_name, self.files[fmt].sha256))
                    for fmt in ('pdf', 'docx'))]
        for minute, place in enumerate((2 ** 128 - 1, 0), 1):  # one whose id sorts after the note's, then one before it
            added = ds.addendum_to(self.dictation)
            signature = dm.NoteSignature.objects.create(pk=uuid.UUID(int=place), dictation=added, **copied)
            dm.Dictation.objects.filter(pk=added.pk).update(state=dm.Dictation.SIGNED,
                                                            signed_at=note.signed_at + timedelta(minutes=minute))
            data = with_files(audio_store, added)
            ds.handed_over(added, coding.paste(self.encounter, self.dictation.author, text=signature.text))
            record += [(f'addenda/QuillMD-note-DS-SYNTH-v1.{fmt}', data[fmt]) for fmt in ('pdf', 'docx')]
            with self.subTest(sorts=place):
                self.assertEqual(customer.signed_note(self.encounter), note)
                for query, fmt, _ in FORMATS:
                    answer = self.colleague.get(self.base + query)
                    self.assertEqual((answer.status_code, hashlib.sha256(answer.content).hexdigest()),
                                     (200, self.files[fmt].sha256))
                self.assertEqual(record_bundle.document_files(self.encounter), record)

    def test_nobody_else_reads_them(self):
        elsewhere = ds.doctor_client(ds.owner(ds.practice('Another synthetic practice'))[0])
        for query, *_ in FORMATS:
            self.assertEqual(elsewhere.get(self.base + query).status_code, 404)
        self.assertEqual([outcome for outcome, *_ in self.reads()], [read_audit.REFUSED] * 2)
        self.assertEqual(self.colleague.get(f'/api/dictations/{self.dictation.pk}/files/pdf').status_code, 404,
                         "the dictation itself is still its doctor's alone")
        # the operator's console, which opens a document for a reason, has its text and no file, as of any pasted text
        self.assertIsNone(customer.download_content(self.encounter, recorded=True))

    def test_a_pasted_text_has_none(self):
        made = self.client.post('/api/encounters', {'text': 'Synthetic pasted note.', 'insurance': 'unknown',
                                                    'synthetic_attestation': 'yes'})
        self.assertEqual(made.status_code, 201, made.content[:300])
        pasted = f'/api/encounters/{made.json()["id"]}'
        block = self.client.get(pasted).json()['document']
        self.assertEqual((block['name'], block['original_url']), (None, None))
        self.assertEqual(self.client.get(f'{pasted}/original').status_code, 404)

    def test_the_lists_the_search_and_the_history_call_it_a_dictated_note(self):
        made = self.client.post('/api/encounters', {'text': 'Synthetic pasted note.', 'insurance': 'unknown',
                                                    'synthetic_attestation': 'yes'})
        self.assertEqual(made.status_code, 201, made.content[:300])
        dictated, pasted = str(self.encounter.pk), made.json()['id']
        kinds = {dictated: 'dictated', pasted: 'paste'}
        for query in ('?list=documents', '?list=recent', '?list=documents&sort=title'):
            rows = self.colleague.get(f'/api/encounters{query}').json()['encounters']
            self.assertEqual({row['id']: row['kind'] for row in rows}, kinds, query)
        for words, found in (('dictated note', {dictated}), ('pasted text', {pasted}), ('Synthetic zzz', set())):
            answer = self.colleague.post('/api/encounters/search', {'text': words}, content_type='application/json')
            self.assertEqual(answer.status_code, 200, answer.content[:300])
            self.assertEqual({row['id']: row['kind'] for row in answer.json()['encounters']},
                             {key: kinds[key] for key in found}, words)
        doctor = self.user.label()
        for key, first in ((dictated, f'Sent from Dictation Studio by {doctor}.'), (pasted, f'Pasted by {doctor}.')):
            self.assertEqual(self.colleague.get(f'/api/encounters/{key}').json()['activity'][0]['text'], first)

    def test_a_stored_file_that_is_not_the_one_signed_is_never_served(self):
        stored = {entry.name: entry.path for entry in audio_store.stored_entries(self.practice.pk)}
        pdf, word = (stored[self.files[fmt].stored_name] for fmt in ('pdf', 'docx'))
        pdf.write_bytes(pdf.read_bytes() + b' ')
        word.unlink()
        for query, *_ in FORMATS:
            answer = self.colleague.get(self.base + query)
            self.assertEqual(answer.status_code, 409, answer.content[:300])
        self.assertEqual(self.reads(), [], 'nothing was served, so nothing is recorded as read')
        self.assertEqual(self.colleague.get(f'/api/encounters/{self.encounter.pk}/bundle').status_code, 409)

    def test_the_practices_export_and_the_coding_report_hold_it(self):
        answer = self.colleague.get(f'/api/encounters/{self.encounter.pk}/bundle')
        self.assertEqual(answer.status_code, 200, answer.content[:300])
        with zipfile.ZipFile(io.BytesIO(answer.content)) as archive:
            held = {name.rsplit('/', 1)[-1]: hashlib.sha256(archive.read(name)).hexdigest()
                    for name in archive.namelist() if name.startswith('original/')}
        self.assertEqual(held, {'pasted-text.txt': ds.sha(dm.NoteSignature.objects.get().text),
                                **{row.download_name: row.sha256 for row in self.files.values()}})
        round_ = SimpleNamespace(revision=SimpleNamespace(number=1))
        self.assertEqual(physician_report._source_words(self.encounter, round_), 'Dictated note · revision 1')
