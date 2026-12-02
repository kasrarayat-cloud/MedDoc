"""DS-32 as revision 5's V1-D-14 corrects it: ops/scan_dictation.py's own list of the speech service's and models' names,
the shared customer denylist and CPT Studio's runtime names left as they are, and the page and its answers scanned.

Run from cpt-studio/: python -B -m unittest ops.test_scan_dictation (CI: discover -s ops)."""
import hashlib
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import scan_dictation  # noqa: E402

ROOT = HERE.parent
DENYLIST = HERE / 'verification' / 'customer-denylist.json'
CUSTOMER = ROOT / 'studio' / 'customer.py'
# CPT Studio's runtime name rules as release 3 carries them (studio/customer.py), pinned here so that a speech service's
# name added to them fails Dictation's own test too (tests/test_api_customer.py holds them equal to the shared file)
NAMES = 'corti|astra|fable|openai|anthropic|claude|gemini|google'
JOINED_NAMES = 'Corti|Astra|Fable|Openai|OpenAI|Anthropic|Claude|Gemini|Google'
SPEECH_WORDS = ('elevenlabs', 'eleven_labs', 'eleven-labs', 'scribe')


def ids(hits):
    return sorted({hit['id'] for hit in hits})


class OwnListTests(unittest.TestCase):
    def test_the_scan_names_the_speech_service_and_its_models(self):
        for text, rule in (('Transcribing with ElevenLabs', 'speech_service_name'), ('elevenlabs.io', 'speech_service_name'),
                           ('ELEVENLABS', 'speech_service_name'), ('eleven_labs', 'speech_service_name'),
                           ('the xi-api-key header', 'speech_service_name'), ('callElevenLabs()', 'speech_service_joined'),
                           ('ElevenLabsClient', 'speech_service_joined'), ('scribe_v2_medical', 'speech_model_id'),
                           ('model scribe_v3', 'speech_model_id'), ('scribe-v1', 'speech_model_id')):
            with self.subTest(text=text):
                self.assertIn(rule, ids(scan_dictation.name_hits(text, 'dom', '$')))

    def test_the_two_word_form_and_ordinary_words_are_not_names(self):
        for text in ('eleven labs were drawn', 'describe v2 of the plan', 'transcribed', 'a scribe wrote it', 'Eleven Labs'):
            with self.subTest(text=text):
                self.assertEqual(scan_dictation.name_hits(text, 'dom', '$'), [])

    def test_the_shared_list_and_cpt_studios_runtime_names_are_left_as_they_are(self):
        source = CUSTOMER.read_text(encoding='utf-8')
        self.assertIn(f"NAMES = '{NAMES}'", source)
        self.assertIn(f"JOINED_NAMES = '{JOINED_NAMES}'", source)
        denylist = json.loads(DENYLIST.read_text(encoding='utf-8'))
        patterns = {pattern['id']: pattern['source'] for pattern in denylist['patterns']}
        self.assertEqual(patterns['provider_name'], rf'(?<![a-z0-9])(?:{NAMES})(?![a-z0-9])')
        self.assertEqual(patterns['provider_name_joined'], rf'(?:{JOINED_NAMES})(?=[A-Z])|(?<=[a-z])(?:{JOINED_NAMES})')
        raw = DENYLIST.read_text(encoding='utf-8').lower()
        for word in SPEECH_WORDS:
            with self.subTest(word=word):
                self.assertNotIn(word, raw, 'the speech names live in the dictation scan alone (V1-D-14)')
                self.assertNotIn(word, NAMES.lower() + JOINED_NAMES.lower())

    def test_the_scan_reads_the_shared_file_and_never_writes_it(self):
        before = hashlib.sha256(DENYLIST.read_bytes()).hexdigest()
        scan_dictation.scan_page(ROOT)
        scan_dictation.scan_answer({'state': 'review'})
        self.assertEqual(hashlib.sha256(DENYLIST.read_bytes()).hexdigest(), before)
        source = (HERE / 'scan_dictation.py').read_text(encoding='utf-8')
        self.assertIsNone(re.search(r"write_text|write_bytes|open\([^)]*['\"][wa]", source))


class PageTests(unittest.TestCase):
    def test_the_page_and_its_files_pass(self):
        hits = scan_dictation.scan_page(ROOT)
        self.assertEqual(scan_dictation.hard(hits), [], hits)
        self.assertEqual(len(scan_dictation.PAGE_FILES), 4)

    def test_a_page_string_naming_the_speech_service_fails(self):
        rules = ids(scan_dictation.name_hits('<p>Transcribing with scribe_v2_medical</p>', 'bundle', 'page.html'))
        self.assertEqual(rules, ['speech_model_id'])
        # the page's own files are read whole: a name in them is never a quotation
        self.assertTrue(scan_dictation.name_hits('ElevenLabs', 'bundle', 'page.html', own_text='ElevenLabs'))

    def test_the_command_scans_the_page_and_fails_on_a_planted_name(self):
        ok = subprocess.run([sys.executable, '-B', str(HERE / 'scan_dictation.py'), '--page', '--root', str(ROOT)],
                            capture_output=True, text=True, timeout=120, check=False)
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
        self.assertIn('scan_dictation: 0 hard', ok.stdout)


class AnswerTests(unittest.TestCase):
    def test_a_transcript_naming_another_company_is_the_doctors_own_words(self):
        words = 'The patient said Google showed her the diet. Claude, her brother, drove her home.'
        answer = {'state': 'transcribed', 'transcript': {'machine': {'text': words, 'words': [{'text': 'Google', 'start': 0.5}]}}}
        self.assertEqual(scan_dictation.hard(scan_dictation.scan_answer(answer, [words])), [])
        # the same name anywhere else is the product's own wording, and fails
        self.assertIn('provider_name', ids(scan_dictation.scan_answer({'error': 'Google could not transcribe this.'}, [words])))
        self.assertIn('speech_service_name', ids(scan_dictation.scan_answer({'error': 'ElevenLabs is busy.'}, [words])))

    def test_no_answer_carries_a_name_tokens_costs_or_hashes(self):
        for answer, rule in (({'model': 'm'}, 'forbidden_key'), ({'cost': 1}, 'forbidden_key'), ({'usage': {}}, 'forbidden_key'),
                             ({'note': '5,000 tokens used'}, 'token'), ({'digest': 'a' * 64}, 'long_hex'),
                             ({'engine': 'scribe_v2_medical'}, 'speech_model_id'), ({'request_id': 'r'}, 'forbidden_key'),
                             ({'sha256': 'x'}, 'forbidden_key')):
            with self.subTest(answer=answer):
                self.assertIn(rule, ids(scan_dictation.scan_answer(answer)))

    def test_the_command_reads_an_answer_with_the_doctors_words_set_aside(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            answer = Path(folder) / 'answer.json'
            own = Path(folder) / 'own.txt'
            answer.write_text(json.dumps({'transcript': {'text': 'Google search history reviewed.'}}), encoding='utf-8')
            own.write_text('Google search history reviewed.', encoding='utf-8')
            command = [sys.executable, '-B', str(HERE / 'scan_dictation.py'), '--answer', str(answer)]
            self.assertEqual(subprocess.run(command + ['--own-text', str(own)], capture_output=True, timeout=120).returncode, 0)
            refused = subprocess.run(command, capture_output=True, text=True, timeout=120)
            self.assertEqual(refused.returncode, 1)
            self.assertIn('"id": "provider_name"', refused.stdout)
            self.assertNotIn('search history', refused.stdout, 'a hit names its rule and place, never the words around it')


if __name__ == '__main__':
    unittest.main()
