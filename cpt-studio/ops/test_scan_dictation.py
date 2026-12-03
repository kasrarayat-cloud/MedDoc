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



class DigestExemptionTests(unittest.TestCase):
    """ACC-6 of the note path's refutation, the lead's ruling D584 (laneINT2/MERGE-TEMPLATES.md), widening D563's
    scoped exception narrowly: in a Dictation answer a value is exempt only when its key ends in "sha256" and it is
    exactly 64 lowercase hexadecimal characters, or a non-empty list of such. Nothing else is exempt."""
    D1 = hashlib.sha256(b'synthetic dictated words').hexdigest()
    D2 = hashlib.sha256(b'synthetic dictated audio').hexdigest()
    D3 = hashlib.sha256(b'synthetic signed note').hexdigest()
    IDS = ('0b6f6a2e-3c1d-4f7a-9e2b-5d8c7a6b4e3f', '1f2e3d4c-5b6a-4978-8a9b-0c1d2e3f4a5b',
           '5b2d8f0e-1a2b-4c3d-8e9f-0a1b2c3d4e5f', '9c8b7a6d-5e4f-4a3b-8c2d-1e0f9a8b7c6d')
    CONTRACT = json.loads((HERE / 'verification' / 'dictation-contract.json').read_text(encoding='utf-8'))

    def scan(self, answer):
        return scan_dictation.scan_answer(answer)

    def test_a_digest_under_a_key_ending_in_sha256_is_exempt(self):
        d1, d2 = self.D1, self.D2
        for answer in ({'sha256': d1}, {'text_sha256': d1}, {'shown_sha256': d1}, {'machine_sha256': d1},
                       {'segments_sha256': d1}, {'segments_sha256': [d1, d2]},
                       {'transcript': {'machine': {'text': 'Colonoscopy to the cecum.', 'sha256': d1},
                                       'doctor': {'text': 'Colonoscopy to the cecum.', 'sha256': d2},
                                       'machine_sha256': d1}},
                       {'review': {'lines': [], 'shown_sha256': d2}}):
            with self.subTest(answer=answer):
                self.assertEqual(self.scan(answer), [])

    def test_the_api_answers_that_carry_a_digest_pass_whole(self):
        """The four answers the contract gives a digest key (a segment, Finish, the confirmation, the Sign), in its
        exact keys: before ACC-6 each failed on its own digest (the forbidden keys sha256 and text_sha256, the word
        sha256, a long hex value); now each passes."""
        a, b, c, d = self.IDS
        answers = {
            'segments': {'id': 41, 'index': 1, 'size': 32000, 'sha256': self.D1},
            'finish': {'id': a, 'state': 'transcribing', 'segment_count': 2, 'byte_total': 64000,
                       'segments_sha256': self.D2, 'job': 7},
            'transcript': {'id': a, 'state': 'writing', 'transcript': 12, 'sha256': self.D1, 'words': 40,
                           'words_changed': 1, 'job': 8},
            'sign': {'dictation': a, 'signature': b, 'state': 'signed', 'text_sha256': self.D3,
                     'files': [{'id': c, 'fmt': 'pdf', 'sha256': self.D1, 'size': 2048},
                               {'id': d, 'fmt': 'docx', 'sha256': self.D2, 'size': 4096}]},
        }
        routes = {route['name']: route for route in self.CONTRACT['routes']}
        for name, answer in answers.items():
            with self.subTest(route=name):
                self.assertEqual(set(answer), set(routes[name]['answer']['keys']), 'the contract\'s own keys')
                self.assertEqual(self.scan(answer), [])
        self.assertEqual(set(answers['sign']['files'][0]), set(self.CONTRACT['types']['note_file']['keys']))

    def test_a_64_hex_value_under_any_other_key_is_still_a_hit(self):
        for key in ('digest', 'hash', 'id', 'text', 'value', 'sha', 'sha256x', 'sha256_text', 'sha256s', 'shown_sha',
                    'Sha256', 'SHA256', 'shown_SHA256', 'sha-256', 'sha256 ', 'shown_sha256 ', '', 'sha_256'):
            with self.subTest(key=key):
                self.assertIn('long_hex', ids(self.scan({key: self.D1})))
                self.assertIn('long_hex', ids(self.scan({'review': {key: [self.D1]}})))

    def test_a_value_that_is_not_exactly_a_digest_under_a_sha256_key_is_still_a_hit(self):
        d1 = self.D1
        for key in ('sha256', 'text_sha256', 'shown_sha256', 'machine_sha256', 'segments_sha256'):
            for value in (d1[:63], d1 + 'a', d1[:32], d1.upper(), d1[:63] + 'G', ' ' + d1, d1 + ' ', d1 + '\n',
                          d1 + d1, [d1, d1[:63]], [d1 + '0'], [d1.upper()]):
                with self.subTest(key=key, value=value):
                    found = ids(self.scan({key: value}))
                    self.assertIn('long_hex', found)
                    if key in scan_dictation.scan_customer.FORBIDDEN_KEYS:
                        self.assertIn('forbidden_key', found)
        # a sha256 key holding no digest at all is read as before (an empty list holds none)
        for answer, rule in (({'sha256': 'x'}, 'forbidden_key'), ({'sha256': []}, 'forbidden_key'),
                             ({'text_sha256': 7}, 'forbidden_key'), ({'text_sha256': None}, 'forbidden_key'),
                             ({'shown_sha256': {'a': d1}}, 'long_hex'), ({'sha256': [[d1]]}, 'long_hex')):
            with self.subTest(answer=answer):
                self.assertIn(rule, ids(self.scan(answer)))

    def test_nothing_else_is_exempt(self):
        d1 = self.D1
        # ACC-6's other two: the failure kind's key and the review's schema id stay hits (the ruling: nothing else)
        self.assertEqual(ids(self.scan({'failure_kind': 'unknown'})), ['forbidden_key'])
        self.assertIn('versioned_id', ids(self.scan({'review': {'schema': 'dictation-review@1'}})))
        # a digest's key is still read for everything else: a name in it is a hit
        self.assertEqual(ids(self.scan({'gemini_sha256': d1})), ['provider_name'])
        self.assertEqual(ids(self.scan({'elevenlabs_sha256': d1})), ['speech_service_name'])
        # an exempt digest beside a forbidden key leaves that key a hit
        self.assertEqual(ids(self.scan({'text_sha256': d1, 'model': 'm'})), ['forbidden_key'])
        # a key holding a dot cannot hide another place's hit printed at the same place
        both = self.scan({'a.sha256': d1, 'a': {'sha256': 'x'}})
        self.assertIn('forbidden_key', ids(both))
        self.assertIn('$.a.sha256', [hit['where'] for hit in both])
        # and a digest-shaped value is exempt only under its own key: the same value one level down is a hit
        self.assertIn('long_hex', ids(self.scan({'shown_sha256': {'value': d1}})))

    def test_the_command_reads_an_answer_with_digests_and_fails_on_a_planted_hash(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            clean, planted = Path(folder) / 'clean.json', Path(folder) / 'planted.json'
            clean.write_text(json.dumps({'state': 'signed', 'text_sha256': self.D1}), encoding='utf-8')
            planted.write_text(json.dumps({'state': 'signed', 'checksum': self.D1}), encoding='utf-8')
            command = [sys.executable, '-B', str(HERE / 'scan_dictation.py'), '--answer']
            self.assertEqual(subprocess.run(command + [str(clean)], capture_output=True, timeout=120).returncode, 0)
            refused = subprocess.run(command + [str(planted)], capture_output=True, text=True, timeout=120)
            self.assertEqual(refused.returncode, 1)
            self.assertIn('"id": "long_hex"', refused.stdout)
            self.assertNotIn(self.D1, refused.stdout, 'a hit names its rule and place, never the value')


if __name__ == '__main__':
    unittest.main()
