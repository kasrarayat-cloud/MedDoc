"""D448: a leaving practice's export (export_workspace) holds each signed dictation, coded or not - its files, its text, the
words the doctor confirmed, the note as data -, no recording, and of what is not signed only the count. The record of the
document a note became, here and in that document's own bundle, holds each addendum signed to it (ruling DA-18). Synthetic
data only."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import tempfile
import zipfile
import zoneinfo
from pathlib import Path
from unittest import mock

from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from dictation import audio_store, compose, export, sweeps, visit
from dictation import models as dm
from dictation.agents import note as notes
from studio import customer
from studio import models as house
from tests import dictation_agent_support as a
from tests import dictation_support as ds
from tests.test_dictation_review import NAME, PATIENT, ReviewCase
from tests.test_dictation_visit import visit_in_review

UNSIGNED, HEARD = 'ZZ-UNSIGNED-WORDS-ZZ', b'ZZ-A-RECORDING-ZZ'  # in no export: another's words, and any recording


class TheExportHoldsWhatWasSignedTests(ReviewCase):
    def setUp(self):
        super().setUp()
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.scratch = Path(scratch.name)
        (self.scratch / 'reason.txt').write_text('Synthetic: the practice ended its contract.', encoding='utf-8')

    def signed(self, **more):
        dictation = self.in_review(**more)
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.sign(dictation).status_code, 200)
        return dictation

    def export(self, practice=None, name='export'):
        out = io.StringIO()
        call_command('export_workspace', '--workspace', str((practice or self.practice).pk), '--out',
                     str(self.scratch / name), '--by', 'Synthetic Operator', '--reason-file',
                     str(self.scratch / 'reason.txt'), stdout=out)
        folder = self.scratch / name
        return folder, json.loads((folder / 'manifest.json').read_text(encoding='utf-8')), out.getvalue()

    def test_each_signed_dictation_is_there_whole_and_nothing_else_of_dictation_is(self):
        letter = self.signed(kind=a.LETTER)
        ds.practice_details(self.membership, address='100 Synthetic Way', phone='555 0100')
        note = self.signed()
        self.in_review(kind=a.LETTER, said=(*a.SAID[:4], f'Say nothing yet of {UNSIGNED}.'))
        self.assertTrue(dm.TranscriptVersion.objects.filter(text__contains=UNSIGNED).exists(), 'the control')
        for dictation in (letter, note):
            audio_store.store_wav(dictation, HEARD)
        folder, manifest, receipt = self.export()
        encounter = dm.DictationLink.objects.get(dictation=note).revision.encounter_id
        self.assertEqual([(row['id'], row['document'], row['signed_by']) for row in manifest['dictations']],
                         [(str(letter.pk), None, NAME), (str(note.pk), str(encounter), NAME)])
        self.assertEqual(manifest['unsigned_dictations'], 1)
        self.assertEqual({path.name for path in (folder / 'dictations').iterdir()}, {str(letter.pk), str(note.pk)})
        under_the_name = {letter: [], note: ['100 Synthetic Way', 'Phone: 555 0100']}
        for dictation, row in zip((letter, note), manifest['dictations']):
            signature, home = dm.NoteSignature.objects.get(dictation=dictation), folder / row['folder']
            files = {one.download_name: one.sha256 for one in signature.files.all()}
            held = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in home.iterdir()}
            self.assertEqual(set(held), {*files, 'signed-text.txt', 'confirmed-words.txt', 'record.json'})
            self.assertEqual({name: held[name] for name in files}, files, 'the files are the ones signed')
            self.assertEqual({item['path'].rsplit('/', 1)[1]: item['sha256'] for item in row['files']}, held)
            self.assertEqual(held['signed-text.txt'], signature.text_sha256)
            self.assertEqual((home / 'confirmed-words.txt').read_text(encoding='utf-8'), signature.draft.transcript.text)
            record = json.loads((home / 'record.json').read_text(encoding='utf-8'))
            self.assertEqual((record['id'], record['document'], record['signed_by'], record['fields']['date_of_service'],
                              record['note']['title'], record['note']['identity'][0]['text']),
                             (row['id'], row['document'], NAME, '2027-01-14', row['title'], PATIENT))
            self.assertEqual(len(record['note']['sections']), len(signature.draft.answer['note']['sections']))
            self.assertEqual(record['practice_details'], under_the_name[dictation])
        with open(folder / 'dictations.csv', newline='', encoding='utf-8') as handle:
            self.assertEqual([(row['id'], row['title'], row['document']) for row in csv.DictReader(handle)],
                             [(row['id'], row['title'], row['document'] or '') for row in manifest['dictations']])
        sums = dict(reversed(line.split('  ', 1)) for line in (folder / 'SHA256SUMS').read_text().splitlines())
        everything = {str(path.relative_to(folder)): path.read_bytes() for path in folder.rglob('*') if path.is_file()}
        self.assertEqual(sums, {path: hashlib.sha256(data).hexdigest() for path, data in everything.items()
                                if path != 'SHA256SUMS'})
        self.assertEqual([path for path, data in everything.items() if UNSIGNED.encode() in data or HEARD in data], [])
        event = house.DisposalEvent.objects.get(stage=house.DisposalEvent.EXPORTED)
        self.assertEqual((event.counts['dictations'], event.counts['unsigned_dictations']), (2, 1))
        self.assertIn('2 signed dictation(s) (1 not signed, left out)', receipt)
        for name in (PATIENT, NAME, manifest['dictations'][0]['title']):
            self.assertNotIn(name, receipt)

    def test_an_addendum_stands_in_the_folder_of_the_document_it_adds_to_and_names_it(self):
        # one of them signed before its document by a clock that was set back: its folder waits for the document's
        first, letter, note, second = (self.signed(kind=kind) for kind in (a.LETTER, a.LETTER, a.COLONOSCOPY, a.LETTER))
        dm.Dictation.objects.filter(pk__in=(first.pk, second.pk)).update(adds_to=note)
        folder, manifest, _ = self.export()
        self.assertEqual([(row['id'], row['folder'], row['adds_to']) for row in manifest['dictations']], [
            (str(letter.pk), f'dictations/{letter.pk}', None), (str(note.pk), f'dictations/{note.pk}', None),
            (str(first.pk), f'dictations/{note.pk}/addendum-{first.pk}', str(note.pk)),
            (str(second.pk), f'dictations/{note.pk}/addendum-{second.pk}', str(note.pk))])
        for row in manifest['dictations']:
            record = json.loads((folder / row['folder'] / 'record.json').read_text(encoding='utf-8'))
            self.assertEqual((record['id'], record['adds_to']), (row['id'], row['adds_to']))
            self.assertNotIn('addendum_to', [line['key'] for line in record['note']['header']],
                             'it was signed before that line was printed, and the record says what was printed')
            for item in row['files']:
                self.assertEqual(hashlib.sha256((folder / item['path']).read_bytes()).hexdigest(), item['sha256'])
        with open(folder / 'dictations.csv', newline='', encoding='utf-8') as handle:
            self.assertEqual([row['adds_to'] for row in csv.DictReader(handle)], ['', '', str(note.pk), str(note.pk)])

    def test_the_record_of_a_coded_note_hands_out_each_addendum_signed_to_it(self):
        """The bundle of the document the note became, which a payer may be given, and that document's folder in the
        practice's export hold the same: the note as it was signed, and every addendum signed to it, oldest first and
        named as Dictation names it - none begun and not signed. Of a note without one they hold the note alone."""
        note, other, later, earlier = (self.signed(), self.signed(), *(self.signed(kind=a.LETTER) for _ in range(2)))
        begun = self.in_review(kind=a.LETTER)
        dm.Dictation.objects.filter(pk__in=(later.pk, earlier.pk, begun.pk)).update(adds_to=note)
        dm.Dictation.objects.filter(pk=earlier.pk).update(signed_at=note.created_at)
        exported = self.export()[0] / 'documents'
        for first, addenda in ((note, (earlier, later)), (other, ())):
            document = dm.DictationLink.objects.get(dictation=first).revision.encounter_id
            signed = [(f'{folder}/{one.download_name}', one.sha256)
                      for folder, made in (('original', first), *(('addenda', added) for added in addenda))
                      for one in sorted(made.signature.files.all(), key=lambda one: one.fmt, reverse=True)]
            self.assertEqual(len(signed), 2 * (1 + len(addenda)))
            with CaptureQueriesContext(connection) as asked:
                answer = self.client.get(f'/api/encounters/{document}/bundle')
            self.assertEqual(answer.status_code, 200)
            self.assertEqual(sum(item['sql'].startswith('SELECT "dictation_dictation"')
                                 for item in asked.captured_queries), 2, 'its record names them, its files are read')
            with zipfile.ZipFile(io.BytesIO(answer.content)) as archive:
                held = [(name, hashlib.sha256(archive.read(name)).hexdigest()) for name in archive.namelist()]
                listed = json.loads(archive.read('manifest.json'))['files']
            pasted = [('original/pasted-text.txt', first.signature.text_sha256)]
            self.assertEqual([item for item in held if '/' in item[0]], pasted + signed)
            self.assertEqual([(item['path'], item['sha256']) for item in listed if '/' in item['path']], pasted + signed)
            folder = exported / str(document)
            self.assertEqual({str(path.relative_to(folder)): hashlib.sha256(path.read_bytes()).hexdigest()
                              for path in folder.glob('*/*')}, dict(pasted + signed))

    def test_the_record_of_an_addendum_keeps_the_line_that_was_printed(self):
        first, added = self.signed(kind=a.LETTER), self.in_review(kind=a.LETTER)
        dm.Dictation.objects.filter(pk=added.pk).update(adds_to=first)
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.sign(added).status_code, 200)
        load = zoneinfo.ZoneInfo

        def loaded(name):
            if name == 'Pacific/Honolulu':
                raise OSError('no such file')
            return load(name)
        # the second as if a release put back had signed it, which prints the site's always; the third while the zone's data
        # cannot be loaded: nothing is told anew
        for number, zone in enumerate(('', ds.NEW_YORK, 'Pacific/Honolulu')):
            dm.Dictation.objects.filter(pk=first.pk).update(time_zone=zone)
            with mock.patch('dictation.printzone.zoneinfo.ZoneInfo', side_effect=loaded):
                folder, manifest, _ = self.export(name=f'export{number}')
            home = folder / manifest['dictations'][1]['folder']
            header = json.loads((home / 'record.json').read_text(encoding='utf-8'))['note']['header']
            [line] = [one for one in header if one['key'] == 'addendum_to']
            self.assertIn(f"\n{line['label']}: {line['text']}\n",
                          (home / 'signed-text.txt').read_text(encoding='utf-8'), zone)

    def test_only_the_header_of_a_signed_text_names_what_it_adds_to(self):
        for text, named in (('Letter\nClinician: Dr A\nAddendum to: Letter, DS-1\n\nAddendum to: ours', 'Letter, DS-1'),
                            ('Letter\nClinician: Dr A\n\nAddendum to: ours', ''), ('Addendum to: ours\n\nDear Dr. B', '')):
            self.assertEqual(compose.said_to_add_to(dm.NoteSignature(text=text)), named, text)

    def test_a_visit_is_there_with_what_the_machine_wrote_down_of_it_and_when_everyone_agreed(self):
        coughed = 'ZZCOUGHZZ, sorry.'  # said on the visit, and nothing its note rests on
        said = (*ds.TALK, (4, 'Shall I book it now?'), (None, coughed))
        stops = [{'after': 0, 'why': visit.LOST, 'seconds': 120, 'at_ms': 900},
                 {'after': 2, 'why': visit.PAUSED, 'seconds': 240, 'at_ms': 2900},
                 {'after': 2, 'why': visit.UNREAD, 'seconds': 180, 'at_ms': 2900},
                 {'after': len(said), 'why': visit.PAUSED, 'seconds': 59, 'at_ms': 60_000}]
        with mock.patch.dict(a.VISIT_NOTE['voices'], {'V3': ''}):  # the agent could not say whose the third voice is
            made = visit_in_review(self.membership, said, breaks=stops, agreed_at=timezone.now() - timezone.timedelta(hours=1))
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.sign(made).status_code, 200)
        beside = self.signed()
        folder, manifest, _ = self.export()
        home, other = (folder / 'dictations' / str(one.pk) for one in (made, beside))
        names = {one.download_name for one in made.signature.files.all()}
        self.assertEqual({path.name for path in home.iterdir()},
                         {*names, 'signed-text.txt', 'conversation-by-machine.txt', 'record.json'})
        shown = [f'S{number} | {({1: "doctor", 2: "patient", None: "?"}).get(voice, voice)} | {words}'
                 for number, (voice, words) in enumerate(said, 1)]
        self.assertEqual(shown[-2:], ['S23 | 4 | Shall I book it now?', f'S24 | ? | {coughed}'])
        self.assertEqual((home / 'conversation-by-machine.txt').read_text(encoding='utf-8').split('\n'), [
            'Nothing was recorded here for 2 minutes.', *shown[:2], 'The recording was paused here for 4 minutes.',
            '3 minutes of the recording could not be written down here.', *shown[2:],
            'The recording was paused here for 59 seconds.'])
        record, dictated = (json.loads((one / 'record.json').read_text(encoding='utf-8')) for one in (home, other))
        self.assertEqual({key: record[key] for key in record if key not in dictated}, {
            'recorded_as': 'visit', 'agreed_at': customer.iso(made.agreed_at), 'agreed_words': 'visit-agreed-1'})
        self.assertEqual([path.relative_to(folder) for path in folder.rglob('*')
                          if path.is_file() and b'ZZCOUGHZZ' in path.read_bytes()],
                         [Path('dictations', str(made.pk), 'conversation-by-machine.txt')])
        with open(folder / 'dictations.csv', newline='', encoding='utf-8') as handle:
            self.assertEqual(next(csv.reader(handle)),
                             ['id', 'folder', 'title', 'signed_by', 'signed_at', 'document', 'adds_to'])
        self.assertEqual({frozenset(row) for row in manifest['dictations']}, {frozenset(manifest['dictations'][0])})

    def test_a_stop_is_told_to_the_second_below_a_minute_and_to_the_minute_from_there_on(self):
        for seconds, words in ((1, '1 second'), (59, '59 seconds'), (60, '1 minute'), (89, '1 minute'),
                               (91, '2 minutes'), (3600, '60 minutes')):
            made = ds.visit(self.membership, state=dm.Dictation.CHOOSING, said=((1, 'Hello.'),), breaks=[
                {'after': 1, 'why': visit.LOST, 'seconds': seconds, 'at_ms': 2000}])
            self.assertEqual(export.conversation(made.transcripts.get(), {}),
                             f'S1 | 1 | Hello.\nNothing was recorded here for {words}.')
        for why, words in ((visit.LOST, 'The recording broke off here.'),
                           (visit.PAUSED, export.STOPPED[visit.PAUSED].format('1 second')),
                           (visit.UNREAD, export.STOPPED[visit.UNREAD].format('1 second'))):
            made = ds.visit(self.membership, state=dm.Dictation.CHOOSING, said=((1, 'Hello.'),), breaks=[
                {'after': 1, 'why': why, 'seconds': 0, 'at_ms': 2000}])
            self.assertEqual(export.conversation(made.transcripts.get(), {}), f'S1 | 1 | Hello.\n{words}')

    def test_a_voice_is_named_as_on_the_page_by_no_vendor_unless_somebody_there_said_the_name(self):
        def named(signature):
            words = dict(export.files(signature))['conversation-by-machine.txt'].decode('utf-8')
            return {line.split(' | ')[1] for line in words.split('\n')}

        for said, name in ((ds.TALK, 'The system, a machine'), ((*ds.TALK, (3, 'I am Claude.')), 'Claude, a machine')):
            with mock.patch.dict(a.VISIT_NOTE['voices'], {'V3': 'Claude, a machine'}):
                made = visit_in_review(self.membership, said)
            with self.captureOnCommitCallbacks(execute=True):
                self.assertEqual(self.sign(made).status_code, 200)
            signature = dm.NoteSignature.objects.get(dictation=made)
            self.assertEqual(named(signature), {'doctor', 'patient', name})
            with mock.patch.object(notes, 'SCHEMA', 'of another release'):  # whose notes this one cannot read
                self.assertEqual(named(signature), {'doctor', 'patient', 'The system, a machine'})

    def test_a_visit_whose_words_its_doctor_confirmed_is_there_with_those(self):
        """An earlier release, put back while a visit was recorded, wrote it down as the dictation it took it for."""
        made = self.in_review()
        dm.Dictation.objects.filter(pk=made.pk).update(recorded_as=dm.Dictation.VISIT, agreed_at=made.created_at,
                                                       agreed_words=visit.AGREED)
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.sign(made).status_code, 200)
        home = self.export()[0] / 'dictations' / str(made.pk)
        self.assertEqual((home / 'confirmed-words.txt').read_text(encoding='utf-8'), made.signature.draft.transcript.text)
        self.assertFalse((home / 'conversation-by-machine.txt').exists())
        self.assertEqual(json.loads((home / 'record.json').read_text(encoding='utf-8'))['recorded_as'], 'visit')

    def test_what_is_kept_of_a_discarded_one_for_a_hold_is_none_nobody_signed(self):
        dictation = self.in_review(kind=a.LETTER)
        dm.DictationHold.objects.create(account='anthropic', reason='auth', http_status=401, run=dictation.runs.latest('id'))
        self.assertEqual(self.export()[1]['unsigned_dictations'], 1)
        self.assertTrue(sweeps.discard(dictation, dictation.author)['runs_kept'])
        self.assertEqual(dm.Dictation.objects.get().state, sweeps.HELD_ANCHOR, 'the control: a row stands in for it')
        _, manifest, receipt = self.export(name='after')
        self.assertEqual(manifest['unsigned_dictations'], 0)
        self.assertIn('0 signed dictation(s) (0 not signed, left out)', receipt)

    def test_another_practice_gets_none_of_it(self):
        self.signed(kind=a.LETTER)
        self.in_review(kind=a.LETTER)
        folder, manifest, _ = self.export(ds.practice('Another synthetic practice'))
        self.assertEqual((manifest['dictations'], manifest['unsigned_dictations']), ([], 0))
        self.assertEqual(list((folder / 'dictations').iterdir()), [])

    def test_a_stored_file_that_is_not_the_one_signed_ends_the_export_and_nothing_is_kept(self):
        self.signed(kind=a.LETTER)
        names = {row.stored_name for row in dm.NoteFile.objects.filter(fmt='docx')}
        for entry in audio_store.stored_entries(self.practice.pk):
            if entry.name in names:
                entry.path.write_bytes(entry.path.read_bytes() + b' ')
        with self.assertRaisesMessage(CommandError, 'the export was abandoned and nothing was kept'):
            self.export()
        self.assertEqual([path.name for path in self.scratch.iterdir()], ['reason.txt'])
        self.assertFalse(house.DisposalEvent.objects.exists())

    def test_a_draft_this_release_cannot_read_leaves_its_files_and_its_text(self):
        letter = self.signed(kind=a.LETTER)
        dm.NoteEdit.objects.create(draft=dm.NoteSignature.objects.get().draft, op={'op': 'line', 'id': 'N99', 'text': 'x'})
        folder, manifest, _ = self.export()
        home = folder / 'dictations' / str(letter.pk)
        self.assertEqual((manifest['dictations'][0]['title'], len(list(home.iterdir()))), (None, 5))
        record = json.loads((home / 'record.json').read_text(encoding='utf-8'))
        self.assertEqual((record['note'], record['fields'], record['signed_by']), (None, None, NAME))
