"""An addendum to a signed document in a real browser against the real server (tests/frontend/
dictation_addendum_browser.cjs): begun on the signed document's page, dictated, read and signed as any other, its two
files taken, and the ways from one document to the other in Dictation Studio, among the practice's signed documents and
on the coded document's page. The harness is tests/test_dictation_walk.py's; the agents' answers are given. Synthetic
data only."""
import hashlib

from dictation import audio_store, printzone
from dictation import models as dm
from dictation.render import note_document
from tests import dictation_agent_support as agents
from tests import dictation_support as ds
from tests import test_dictation_walk as walk
from tests.test_dictation_addendum import ADDED, CORRECTION, SAID


class AddendumBrowserTests(walk.SpokenDictation):
    HEARD = ' '.join(SAID)

    def files_of(self, dictation) -> dict:
        """The signed files as they are stored now: {the name a download has: the sha256 of its bytes}."""
        return {row.download_name: hashlib.sha256(
            audio_store.read_note_file(dictation, row.stored_name, row.sha256)).hexdigest()
            for row in dm.NoteFile.objects.filter(signature__dictation=dictation)}

    def test_a_doctor_adds_to_a_signed_document_and_everyone_is_led_from_one_to_the_other(self):
        user, membership = ds.reviewer(ds.practice(), name_to_print=walk.NAME)
        first = agents.in_review(membership, typed=walk.TYPED)
        with agents.answering({agents.WRITE: [ADDED], agents.CHECK: [agents.NOTHING_WRONG]}):
            shown = self.drive('dictation_addendum_browser.cjs', user, seconds=300, id=str(first.pk))
        self.assertEqual({name: wide for name, wide in shown['wide'].items() if wide}, {}, 'every screen fits a phone')
        self.assertEqual({request['status'] for request in shown['requests']}, {200, 201})
        added, signature = dm.Dictation.objects.get(adds_to=first), dm.NoteSignature.objects.get(dictation=first)
        when, own = printzone.stamp(signature.signed_at), dm.NoteSignature.objects.get(dictation=added)
        name = f'Colonoscopy Report, {note_document.reference(signature.pk)}, signed {when}'
        about = (f'This is an addendum to Colonoscopy Report ({note_document.reference(signature.pk)}), signed {when}. '
                 'That document itself does not change.')

        # begun on the signed document's page: its header drawn, nothing to type and no kind to choose
        form = shown['form']
        self.assertEqual((form['title'], form['about'], form['asks']), ('New addendum', about, ['attest']))
        self.assertEqual(form['header'], ['ZZPATIENTZZ Synthetic', '1 Jan 1970', '14 Jan 2027',
                                          'Synthetic Endoscopy Center', 'Dr Referring Example', 'Commercial or other'])
        self.assertEqual(len(form['lines']), 1)
        self.assertEqual(shown['list'], [f'Adds to Colonoscopy report, signed {when}'])
        self.assertEqual(shown['review'], {
            'steps': ['Writing the document', 'Checking it against your words'], 'kind': 'Addendum',
            'title': 'Addendum: Colonoscopy Report', 'lines': [CORRECTION], 'last': f'Addendum to {name} Open it',
            'kinds': 0, 'header': 0})
        self.assertIn(f'It adds to {name}.', shown['box'])
        by_itself = ('An addendum is not sent to coding by itself. Your practice opens it in CPT Studio, under Signed documents, and '
                     'can have a coded note coded again with it.')
        self.assertEqual(shown['signed'], {'title': 'Addendum', 'about': [f'{about} Open that document', by_itself], 'coded': 0})

        # its files are the ones signed, the first document's never changed, and each leads to the other
        self.assertEqual(shown['files'], self.files_of(added))
        self.assertEqual(self.files_of(first), {row.download_name: row.sha256 for row in signature.files.all()})
        self.assertIn(CORRECTION, own.text)
        self.assertEqual(shown['first'], {'at': f'#d/{first.pk}', 'title': 'Colonoscopy report', 'about': [
            f'An addendum was signed on {printzone.stamp(own.signed_at)}. Open the addendum']})
        coded = f'#doc/{first.link.revision.encounter_id}'
        self.assertEqual(shown['practice'], [[f'Adds to Colonoscopy Report, signed {when}', f'/{coded}']])
        self.assertEqual(shown['coded'], {  # its coding review waits here: no worker runs
            'at': coded, 'coded': f'/{coded}', 'leads': [f'/signed/{added.pk}/pdf', f'/signed/{added.pk}/docx'],
            'says': f'An addendum to this document was signed on {printzone.stamp(own.signed_at)} (PDF, Word). The '
                    'coding review is made without it.'})
        self.assertIn(shown['opened'][1], self.files_of(added).values())
