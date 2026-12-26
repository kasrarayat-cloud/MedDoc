"""DS-16, the ElevenLabs adapter (dictation.speech.elevenlabs, contract, client.live_gate; lane W). Fake answers in the
vendor's own JSON only; no vendor call of any kind.

THE GOLDEN REQUEST IS PROVISIONAL (D-DB-20). It is pinned from SPEC 3.4's field list (SPEC:969-983:
model_id=scribe_v2_medical, file=dictation.wav as audio/wav, language_code=en, timestamps_granularity=word,
tag_audio_events=false, diarize=false, no_verbatim=false, temperature=0, seed=0; no keyterms, V1-D-6; no
enable_logging on the test account) until the probe's answer - or, on the owner's "no" to the probe, the first live
send - is read by a person. A mismatch found then is fixed together with this pin before any further live send. The
pin's test ids go into INT's CI must-run block (D-DB-25).

Mutations killed here: W-3 (no_verbatim=true or transcript_edit sent), W-4 (a logprob turned into a 0-1 confidence; an
audio_event item dropped), W-5's adapter half (a 202 read as success; an unidentified 429 read as busy with no hold),
W-14 (the live gate not asking SYNTHETIC_ONLY).
"""
import json
import struct
from pathlib import Path

from unittest import mock

from django.conf import settings
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone

from dictation import jobs, worker
from dictation import models as dm
from dictation.speech import audio, client, contract, elevenlabs, fake
from tests import dictation_speech_support as speech
from tests import dictation_support as ds

GOLDEN_WAV_SHA256 = '2a344f19c8803fd382bc06cbd2adc9b408cb00beef4cacdb52b6a8935c1490d1'
GOLDEN_STORED = {
    'method': 'POST',
    'url': 'https://api.elevenlabs.io/v1/speech-to-text',
    'fields': [['model_id', 'scribe_v2_medical'], ['language_code', 'en'], ['timestamps_granularity', 'word'],
               ['tag_audio_events', 'false'], ['diarize', 'false'], ['no_verbatim', 'false'], ['temperature', '0'],
               ['seed', '0']],
    'file': {'field': 'file', 'filename': 'dictation.wav', 'media_type': 'audio/wav', 'sha256': GOLDEN_WAV_SHA256,
             'bytes': 64044},
}
GOLDEN_REQUEST_SHA256 = 'd03ef652637c491a508194e8569e102b2d9b689f44ec8d94b69f0b80abe56daf'
GOLDEN_VISIT_SHA256 = 'e5a18565e906e41acfcf5a38e20f5a8aadc68641265cd9e1ded595411ab36d80'  # diarize true, all else the same
GOLDEN_DELETE_ID = 'synthABCDEFGHIJ01234'
GOLDEN_DELETE = {'method': 'DELETE', 'transcription_id': GOLDEN_DELETE_ID,
                 'url': 'https://api.elevenlabs.io/v1/speech-to-text/transcripts/synthABCDEFGHIJ01234'}
GOLDEN_DELETE_SHA256 = '29d1f38b717a20080199d489b595d3f6a26eb717c4e833428a5ca26415531ecc'
FORBIDDEN_FIELDS = ('transcript_edit', 'entity_redaction', 'entity_detection', 'webhook', 'webhook_id',
                    'webhook_metadata', 'source_url', 'cloud_storage_url', 'use_multi_channel', 'numbers_format',
                    'keyterms', 'enable_logging', 'detect_speaker_roles', 'additional_formats', 'num_speakers')
D454_DIR = Path(settings.BASE_DIR) / 'tests' / 'fixtures' / 'speech' / 'd454'
D454_COUNT = 16


def golden_wav():
    """2 s of a synthetic ramp: the golden request's audio, whose sha256 is pinned above."""
    return audio.build_wav([(1, b''.join(struct.pack('<h', (n * 7) % 30000) for n in range(16000 * 2)))])


def body(value) -> bytes:
    return json.dumps(value).encode('utf-8')


def ok_body(script=None, *, duration_ms=2000, tid='synthABCDEFGHIJ01234'):
    script = script or fake.script_from_text('The scope reached the cecum.')
    return fake.vendor_body(script, duration_ms=duration_ms, transcription_id=tid)


def answer(status, value=b'', **kwargs):
    return contract.Answer(status=status, body=value if isinstance(value, bytes) else body(value), **kwargs)


class GoldenRequestTests(SimpleTestCase):
    """PROVISIONAL until the probe's answer is read by a person (D-DB-20; see the module)."""

    def test_the_one_request_is_pinned(self):
        request = elevenlabs.build(elevenlabs.audio_of(golden_wav()))
        self.assertEqual(request.stored, GOLDEN_STORED)
        self.assertEqual(request.sha256, GOLDEN_REQUEST_SHA256)
        self.assertEqual(request.sha256, contract.sha256_hex(contract.canonical(GOLDEN_STORED)))
        self.assertEqual((request.method, request.url), ('POST', 'https://api.elevenlabs.io/v1/speech-to-text'))
        self.assertEqual(list(map(list, request.fields)), GOLDEN_STORED['fields'])  # the wire's field order too
        self.assertEqual((request.file_field, request.file_name, request.media_type),
                         ('file', 'dictation.wav', 'audio/wav'))
        self.assertEqual(request.data, golden_wav())  # the stored WAV as is: never trimmed, gained or re-encoded
        self.assertEqual(request.data[:4], b'RIFF')

    def test_a_part_of_a_visit_asks_for_its_voices_and_differs_in_nothing_else(self):
        recording = elevenlabs.audio_of(golden_wav())
        request = elevenlabs.build(recording, contract.Options(voices=True))
        fields = [[name, 'true' if name == 'diarize' else value] for name, value in GOLDEN_STORED['fields']]
        self.assertEqual(request.stored, {**GOLDEN_STORED, 'fields': fields})
        self.assertEqual(request.sha256, GOLDEN_VISIT_SHA256)
        self.assertEqual(list(map(list, request.fields)), fields)
        self.assertEqual(request.data, golden_wav())
        self.assertEqual(set(FORBIDDEN_FIELDS) & set(dict(request.fields)), set())
        self.assertEqual(elevenlabs.build(recording).sha256, GOLDEN_REQUEST_SHA256)  # and a dictation after it does not

    def test_the_vendor_copy_delete_is_pinned_method_path_and_id_only(self):
        request = elevenlabs.delete_request(GOLDEN_DELETE_ID)
        self.assertEqual(request.stored, GOLDEN_DELETE)
        self.assertEqual(request.sha256, GOLDEN_DELETE_SHA256)
        self.assertEqual((request.method, request.url, request.fields, request.data), ('DELETE', GOLDEN_DELETE['url'],
                                                                                        (), b''))

    def test_every_forbidden_field_is_absent_and_the_two_named_flags_are_false(self):
        request = elevenlabs.build(elevenlabs.audio_of(golden_wav()))
        sent = dict(request.fields)
        for name in FORBIDDEN_FIELDS:
            with self.subTest(name=name):
                self.assertNotIn(name, sent)
        self.assertEqual(sent['no_verbatim'], 'false')  # true asks the model to edit the transcript (D440)
        self.assertEqual(sent['diarize'], 'false')
        self.assertEqual(sent['tag_audio_events'], 'false')
        self.assertNotIn('?', request.url)  # no query: no enable_logging on the test account
        self.assertEqual(set(request.stored), {'method', 'url', 'fields', 'file'})

    def test_any_other_engine_or_language_is_refused(self):
        recording = elevenlabs.audio_of(golden_wav())
        for engine in ('scribe_v3', 'scribe_v2', ''):
            with self.subTest(engine=engine), override_settings(SPEECH_ENGINE=engine):
                with self.assertRaises(elevenlabs.EngineRefused):
                    elevenlabs.build(recording)
        with self.assertRaises(elevenlabs.EngineRefused):
            elevenlabs.build(recording, contract.Options(language='de'))

    def test_audio_that_is_not_what_it_claims_is_refused(self):
        recording = elevenlabs.audio_of(golden_wav())
        for changed in (contract.Audio(data=recording.data + b'\x00\x00', sha256=recording.sha256,
                                       frames=recording.frames, duration_ms=recording.duration_ms,
                                       whole_seconds=recording.whole_seconds),
                        contract.Audio(data=recording.data, sha256=recording.sha256, frames=recording.frames + 1,
                                       duration_ms=recording.duration_ms, whole_seconds=recording.whole_seconds)):
            with self.subTest(changed=changed):
                with self.assertRaises(elevenlabs.EngineRefused):
                    elevenlabs.build(changed)

    def test_an_unreadable_id_builds_no_delete(self):
        for ident in ('', 'a/../b', 'id?x=1', 'id#x', 'x' * 65, None, 12345678, 'id with space', 'é' * 20):
            with self.subTest(ident=ident):
                with self.assertRaises(elevenlabs.EngineRefused):
                    elevenlabs.delete_request(ident)

    def test_the_request_names_the_audio_by_sha256_and_never_holds_its_bytes(self):
        request = elevenlabs.build(elevenlabs.audio_of(golden_wav()))
        stored = contract.canonical(request.stored)
        self.assertNotIn(b'RIFF', stored)
        self.assertLess(len(stored), 1000)
        self.assertNotIn('data=', repr(request))  # the audio never reaches a repr, a log or an exception


class ErrorMapTests(SimpleTestCase):
    """Every row of SPEC 3.4's error map, and where it is silent the fail-closed reading."""

    def test_each_status_reaches_its_outcome_kind_and_hold(self):
        rows = (
            (200, ok_body(), jobs.SUCCEEDED, '', ''),
            (202, {'message': 'accepted', 'transcription_id': 'synthABCDEFGHIJ01234'}, jobs.UNKNOWN,
             jobs.UNKNOWN_KIND, ''),
            (201, ok_body(), jobs.UNKNOWN, jobs.UNKNOWN_KIND, ''),
            (204, b'', jobs.UNKNOWN, jobs.UNKNOWN_KIND, ''),
            (301, b'', jobs.UNKNOWN, jobs.UNKNOWN_KIND, ''),
            (302, b'', jobs.UNKNOWN, jobs.UNKNOWN_KIND, ''),
            (400, fake.error_body('invalid_audio', 'invalid_request'), jobs.FAILED, jobs.DOCUMENT, ''),
            (422, fake.error_body('validation_error'), jobs.FAILED, jobs.DOCUMENT, ''),
            (401, fake.error_body('invalid_api_key', 'authentication_error'), jobs.FAILED, jobs.HOLD, jobs.AUTH),
            (402, fake.error_body('insufficient_credits'), jobs.FAILED, jobs.HOLD, jobs.QUOTA),
            (403, fake.error_body('model_access_denied'), jobs.FAILED, jobs.HOLD, jobs.PERMISSION),
            (404, fake.error_body('model_not_found'), jobs.FAILED, jobs.HOLD, jobs.REFUSED),
            (429, fake.error_body('rate_limit_exceeded'), jobs.FAILED, jobs.BUSY, ''),
            (429, fake.error_body('concurrent_limit_exceeded'), jobs.FAILED, jobs.BUSY, ''),
            (429, fake.error_body('system_busy'), jobs.FAILED, jobs.BUSY, ''),
            (429, {'detail': {'type': 'system_busy'}}, jobs.FAILED, jobs.BUSY, ''),
            (429, {'detail': {'status': 'rate_limit_exceeded'}}, jobs.FAILED, jobs.BUSY, ''),
            (429, fake.error_body('daily_generation_limit_reached'), jobs.FAILED, jobs.HOLD, jobs.QUOTA),
            (429, {'detail': {'code': 'quota_exceeded', 'type': 'rate_limit_exceeded'}}, jobs.FAILED, jobs.HOLD,
             jobs.QUOTA),
            (429, {'detail': {'code': None, 'type': 'rate_limit_exceeded'}}, jobs.FAILED, jobs.BUSY, ''),
            (429, {'detail': {'code': 5, 'type': 'rate_limit_exceeded'}}, jobs.FAILED, jobs.HOLD, jobs.QUOTA),
            (429, {'detail': {'type': 'rate_limit_error'}}, jobs.FAILED, jobs.HOLD, jobs.QUOTA),
            (429, {'detail': 'Too Many Requests'}, jobs.FAILED, jobs.HOLD, jobs.QUOTA),
            (429, b'not json', jobs.FAILED, jobs.HOLD, jobs.QUOTA),
            (429, b'', jobs.FAILED, jobs.HOLD, jobs.QUOTA),
            (408, b'', jobs.FAILED, jobs.FAILED_KIND, ''),
            (413, b'', jobs.FAILED, jobs.FAILED_KIND, ''),
            (500, fake.error_body('internal_error'), jobs.FAILED, jobs.FAILED_KIND, ''),
            (501, b'', jobs.FAILED, jobs.FAILED_KIND, ''),
            (503, fake.error_body('service_unavailable'), jobs.FAILED, jobs.BUSY, ''),
            (502, b'<html></html>', jobs.UNKNOWN, jobs.UNKNOWN_KIND, ''),
            (504, b'<html></html>', jobs.UNKNOWN, jobs.UNKNOWN_KIND, ''),
            (599, b'', jobs.FAILED, jobs.FAILED_KIND, ''),
            (600, b'', jobs.UNKNOWN, jobs.UNKNOWN_KIND, ''),
        )
        for status, value, state, kind, hold in rows:
            with self.subTest(status=status, value=value if isinstance(value, bytes) else json.dumps(value)[:60]):
                outcome = elevenlabs.read(answer(status, value))
                self.assertEqual((outcome.state, outcome.failure_kind, outcome.hold), (state, kind, hold))
                self.assertEqual(outcome.http_status, status)
                self.assertTrue(outcome.sent)

    def test_a_202_is_unknown_never_a_success_and_keeps_no_id(self):
        outcome = elevenlabs.read(answer(202, {'transcription_id': 'synthABCDEFGHIJ01234', 'text': 'x', 'words': []}))
        self.assertEqual(outcome.state, jobs.UNKNOWN)
        self.assertEqual(outcome.transcription_id, '')

    def test_failures_without_an_answer(self):
        for failure, state, sent in ((contract.TIMEOUT, jobs.UNKNOWN, True), (contract.LOST, jobs.UNKNOWN, True),
                                     (contract.RAISED, jobs.UNKNOWN, True), (contract.NOT_SENT, jobs.NOT_SENT, False)):
            with self.subTest(failure=failure):
                outcome = elevenlabs.read(contract.Answer(failure=failure, sent=sent))
                self.assertEqual((outcome.state, outcome.sent), (state, sent))
                self.assertIsNone(outcome.http_status)
        self.assertEqual(elevenlabs.read(contract.Answer(status=None)).state, jobs.UNKNOWN)

    def test_an_answer_over_the_size_read_is_a_success_with_no_readable_id(self):
        outcome = elevenlabs.read(contract.Answer(status=200, failure=contract.TOO_LARGE))
        self.assertEqual((outcome.state, outcome.transcription_id, outcome.response_bytes), (jobs.SUCCEEDED, '', b''))
        self.assertTrue(jobs.leaves_unnamed_copy('transcribe', outcome.state, 200, outcome.transcription_id))

    def test_a_200_keeps_only_a_readable_id_and_the_vendors_duration(self):
        for tid, kept in (('synthABCDEFGHIJ01234', 'synthABCDEFGHIJ01234'), ('../x', ''), ('', ''), (None, ''),
                          (123, ''), ('a' * 65, '')):
            with self.subTest(tid=tid):
                value = dict(ok_body(), transcription_id=tid)
                self.assertEqual(elevenlabs.read(answer(200, value)).transcription_id, kept)
        outcome = elevenlabs.read(answer(200, ok_body(duration_ms=2500)))
        self.assertEqual(outcome.usage, {'audio_duration_secs': 2.5})
        self.assertEqual(elevenlabs.read(answer(200, b'{bad json')).transcription_id, '')

    def test_the_vendors_free_text_message_is_never_copied_into_the_error(self):
        value = {'detail': {'code': 'invalid_audio', 'message': 'ZZPATIENTZZ said something'}}
        outcome = elevenlabs.read(answer(400, value))
        self.assertNotIn('ZZPATIENTZZ', outcome.error)
        self.assertEqual(outcome.vendor_code, 'invalid_audio')
        self.assertEqual(elevenlabs.read(answer(400, {'detail': {'code': 'ZZ PATIENT <b>'}})).vendor_code, '')


class ParserTests(SimpleTestCase):
    def parse(self, value, duration_ms=2000, **kwargs):
        return elevenlabs.transcript(body(value) if not isinstance(value, bytes) else value, duration_ms=duration_ms,
                                     **kwargs)

    def test_text_is_never_changed_and_words_have_offsets_and_times(self):
        script = fake.script_from_text('  Polyp at 15 cm?  Yes.', name='edge')
        value = ok_body(script)
        value['text'] = '  Polyp at 15 cm?  Yes.'  # the vendor's own spacing kept: the items no longer rebuild it
        parsed = self.parse(value)
        self.assertEqual(parsed.text, '  Polyp at 15 cm?  Yes.')
        self.assertTrue(parsed.aligned)  # found by the forward search
        for word in parsed.words:
            self.assertEqual(parsed.text[word.char_start:word.char_end], word.text)
        self.assertEqual([(word.start_ms, word.end_ms) for word in parsed.words],
                         [(start, end) for _, start, end, _ in script.words])

    def test_concatenated_items_rebuild_the_text_and_set_offsets(self):
        parsed = self.parse(ok_body(fake.script_from_text('One two three.')))
        self.assertTrue(parsed.aligned)
        self.assertEqual([(word.char_start, word.char_end) for word in parsed.words], [(0, 3), (4, 7), (8, 14)])

    def test_a_word_not_in_the_text_leaves_it_unaligned_and_changes_nothing(self):
        value = ok_body(fake.script_from_text('One two three.'))
        value['text'] = 'One three.'
        parsed = self.parse(value)
        self.assertFalse(parsed.aligned)
        self.assertEqual(parsed.text, 'One three.')
        self.assertEqual([word.char_start for word in parsed.words], [0, None, 4])

    def test_a_word_that_comes_again_is_looked_for_after_the_one_before(self):
        value = ok_body(fake.script_from_text('No. No. No.'))
        value['text'] = 'No.  No.\nNo.'  # other white space than its items', so each is looked for
        parsed = self.parse(value)
        self.assertEqual([(word.char_start, word.char_end) for word in parsed.words], [(0, 3), (5, 8), (9, 12)])
        self.assertEqual([(line.start_ms, line.end_ms) for line in parsed.segments],
                         [(word.start_ms, word.end_ms) for word in parsed.words])

    def test_no_space_is_put_between_the_items_of_a_dictation(self):
        value = ok_body(fake.script_from_text('One two.'))
        one, _, two = value['words']
        value.update(text='One  two.', words=[one, {**one, 'text': ''}, two])  # with one between each two it would be this
        parsed = self.parse(value)
        self.assertEqual(([word.char_start for word in parsed.words], parsed.aligned), ([0, None, 5], False))

    def test_times_are_whole_milliseconds_half_up_and_the_range_is_checked_never_clamped(self):
        value = ok_body(fake.script_from_text('a b'))
        value['words'][0].update(start=0.0005, end=0.0014)
        parsed = self.parse(value)
        self.assertEqual((parsed.words[0].start_ms, parsed.words[0].end_ms), (1, 1))
        self.assertTrue(parsed.timing_valid)
        for change, label in ((dict(start=3.5, end=3.6), 'past the end plus 1 s'), (dict(start=-0.1), 'negative'),
                              (dict(start=0.5, end=0.4), 'end before start')):
            with self.subTest(label):
                moved = ok_body(fake.script_from_text('a b'))
                moved['words'][2].update(change)
                parsed = self.parse(moved)
                self.assertFalse(parsed.timing_valid)
                self.assertEqual(parsed.words[1].start_ms, round(moved['words'][2]['start'] * 1000))  # kept as given
        backwards = ok_body(fake.script_from_text('a b c'))
        backwards['words'][4].update(start=0.1, end=0.2)
        self.assertFalse(self.parse(backwards).timing_valid)
        untimed = ok_body(fake.script_from_text('a b'))
        del untimed['words'][2]['start']
        self.assertFalse(self.parse(untimed).timing_valid)
        self.assertIsNone(self.parse(untimed).words[1].start_ms)  # no time is None, never an estimate

    def test_a_logprob_is_kept_as_given_and_never_becomes_a_confidence(self):
        raw = (b'{"text":"a b c","transcription_id":"synthABCDEFGHIJ01234","words":['
               b'{"text":"a","type":"word","start":0.1,"end":0.2,"logprob":-Infinity},'
               b'{"text":" ","type":"spacing"},'
               b'{"text":"b","type":"word","start":0.3,"end":0.4,"logprob":-3.25},'
               b'{"text":" ","type":"spacing"},'
               b'{"text":"c","type":"word","start":0.5,"end":0.6,"logprob":NaN}]}')
        parsed = self.parse(raw)
        self.assertEqual([word.logprob for word in parsed.words], [None, -3.25, None])
        self.assertFalse(hasattr(parsed.words[0], 'confidence'))
        self.assertNotIn('confidence', parsed.words[1].stored())
        self.assertEqual(parsed.signal, 'logprob')
        self.assertEqual(json.loads(contract.canonical(parsed.stored()))['words'][1]['logprob'], -3.25)

    def test_an_audio_event_is_kept_as_an_event_never_dropped(self):
        parsed = self.parse(fake.vendor_body(fake.script_from_text('Scope in.'), duration_ms=5000,
                                             transcription_id='synthABCDEFGHIJ01234',
                                             events=(('(cough)', 2000, 2300),)))
        self.assertEqual([(word.text, word.kind) for word in parsed.words],
                         [('Scope', 'word'), ('in.', 'word'), ('(cough)', 'event')])
        self.assertEqual(parsed.counts()['events'], 1)
        self.assertIn('(cough)', parsed.text)

    def test_shape_drift_and_bad_json_are_unreadable(self):
        good = ok_body()
        for label, value in (
                ('bad json', b'{"text": "a'), ('not an object', b'[]'), ('no text', {k: v for k, v in good.items()
                                                                                    if k != 'text'}),
                ('text not a string', dict(good, text=5)), ('no words', {k: v for k, v in good.items()
                                                                          if k != 'words'}),
                ('words not a list', dict(good, words={})), ('no id', {k: v for k, v in good.items()
                                                                         if k != 'transcription_id'}),
                ('an id no path may carry', dict(good, transcription_id='a/b')),
                ('an unknown item type', dict(good, words=[{'text': 'a', 'type': 'phoneme'}])),
                ('an item without a type', dict(good, words=[{'text': 'a'}])),
                ('a time as a string', dict(good, words=[{'text': 'a', 'type': 'word', 'start': '0.1'}])),
                ('a logprob as a string', dict(good, words=[{'text': 'a', 'type': 'word', 'logprob': 'high'}])),
                ('a duration as a string', dict(good, audio_duration_secs='2')),
                ('a language as a number', dict(good, language_code=1)),
                ('not UTF-8', b'\xff\xfe'),
        ):
            with self.subTest(label):
                with self.assertRaises(elevenlabs.Unreadable):
                    self.parse(value)

    def test_an_empty_answer_is_an_empty_transcript(self):
        parsed = self.parse(dict(ok_body(), text='', words=[]))
        self.assertEqual((parsed.text, parsed.words, parsed.segments, parsed.timing), ('', (), (), 'none'))

    def test_read_raw_equals_stored(self):
        """The same raw answer always gives the same stored transcript (a stored one can be checked against its run)."""
        raw = body(ok_body(fake.load_script('colonoscopy_short'), duration_ms=40_000))
        first = elevenlabs.transcript(raw, duration_ms=40_000)
        again = elevenlabs.transcript(bytes(bytearray(raw)), duration_ms=40_000)
        self.assertEqual(first.stored(), again.stored())
        self.assertEqual(first.sha256(), contract.sha256_hex(contract.canonical(again.stored())))

    def test_segments_at_sentence_ends_and_takes(self):
        parsed = self.parse(ok_body(fake.script_from_text('First one. Second? Third! Fourth')), duration_ms=10_000)
        self.assertEqual([parsed.text[s.char_start:s.char_end] for s in parsed.segments],
                         ['First one.', 'Second?', 'Third!', 'Fourth'])
        self.assertEqual([s.label for s in parsed.segments], ['S1', 'S2', 'S3', 'S4'])
        self.assertEqual(parsed.segments[0].start_ms, parsed.words[0].start_ms)
        takes = fake.script_from_text('one two three four')
        cut = self.parse(ok_body(takes), duration_ms=10_000, boundaries_ms=(takes.words[2][1],))  # 'three' opens take 2
        self.assertEqual([cut.text[s.char_start:s.char_end] for s in cut.segments], ['one two', 'three four'])
        no_break = contract.segments_of('line one\nline two')
        self.assertEqual([(s.char_start, s.char_end) for s in no_break], [(0, 8), (9, 17)])

    def test_every_fake_answer_of_a_200_reads_through_the_same_parser(self):
        request = elevenlabs.build(elevenlabs.audio_of(speech.wav(3)))
        for behaviour in ('ok', 'times_out_of_range', 'duration_longer', 'empty', 'event_tag', 'masked',
                          'drift_keeps_id', 'shape_drift', 'bad_json'):
            with self.subTest(behaviour=behaviour):
                given = fake.FakeTransport(behaviour, script=fake.load_script('parser_edge')).send(request)
                outcome = elevenlabs.read(given)
                self.assertEqual(outcome.state, jobs.SUCCEEDED)
                if behaviour in ('drift_keeps_id', 'shape_drift', 'bad_json'):
                    with self.assertRaises(elevenlabs.Unreadable):
                        elevenlabs.transcript(outcome.response_bytes, duration_ms=3000)
                    self.assertEqual(bool(outcome.transcription_id), behaviour == 'drift_keeps_id')
                else:
                    parsed = elevenlabs.transcript(outcome.response_bytes, duration_ms=3000)
                    self.assertEqual(parsed.text, json.loads(given.body)['text'])
        flagged = elevenlabs.transcript(fake.FakeTransport('times_out_of_range').send(request).body, duration_ms=3000)
        self.assertFalse(flagged.timing_valid)
        self.assertIn('****', elevenlabs.transcript(fake.FakeTransport('masked').send(request).body,
                                                    duration_ms=3000).text)


class VisitAnswerTests(SimpleTestCase):
    """What came back for a part of a visit: its voices are read, and only its words are required."""

    def setUp(self):
        self.value = ok_body(fake.script_from_text('a b c d e f'))

    def parse(self, **changes):
        return elevenlabs.transcript(body({**self.value, **changes}), duration_ms=10_000, visit=True)

    def with_words(self, **changes):
        """The answer's items, the first word's changed so."""
        return [{**self.value['words'][0], **changes}, *self.value['words'][1:]]

    def test_a_words_voice_is_the_vendors_own_name_for_it_and_never_a_guess(self):
        named = ('speaker_1', None, 7, '', ['speaker_2'], 'speaker_0')
        for item, voice in zip(self.value['words'][::2], named):
            item['speaker_id'] = voice
        self.assertEqual([word.voice for word in self.parse().words], ['speaker_1', None, None, None, None, 'speaker_0'])

    def test_no_voice_enters_a_dictations_stored_transcript(self):
        plain = elevenlabs.transcript(body(self.value), duration_ms=10_000)
        named = elevenlabs.transcript(body({**self.value, 'words': self.with_words(speaker_id='speaker_0')}),
                                      duration_ms=10_000)
        self.assertEqual((named.words[0].voice, plain.words[0].voice), ('speaker_0', None))
        self.assertEqual((named.stored(), named.sha256()), (plain.stored(), plain.sha256()))

    def test_what_is_wrong_beside_the_words_loses_none_of_them(self):
        whole = self.parse()
        for label, change in (
                ('no id', {'transcription_id': None}), ('an id no path may carry', {'transcription_id': 'a/b'}),
                ('a language as a number', {'language_code': 1}), ('one no database stores', {'language_code': 'e\x00'}),
                ('a duration as a string', {'audio_duration_secs': '2'}),
                ('a time as a string', {'words': self.with_words(start='0.1')}),
                ('a logprob as a string', {'words': self.with_words(logprob='high')})):
            with self.subTest(label):
                parsed = self.parse(**change)
                self.assertEqual((parsed.text, [word.text for word in parsed.words]),
                                 (whole.text, [word.text for word in whole.words]))
                with self.assertRaises(elevenlabs.Unreadable):  # a dictation's is refused, as it was
                    elevenlabs.transcript(body({**self.value, **change}), duration_ms=10_000)
        self.assertIsNone(self.parse(audio_duration_secs='2').vendor_duration_ms)
        self.assertEqual(self.parse(audio_duration_secs=12.5).vendor_duration_ms, 12_500)

    def test_a_time_outside_the_recording_is_none_and_every_other_is_kept(self):
        for given, kept in ((0, 0), (0.5, 500), (11, 11_000), (11.001, None), (-0.001, None), ('0.5', None), (True, None),
                            (None, None), ([], None), (float('nan'), None), (float('inf'), None), (10 ** 400, None)):
            with self.subTest(given=str(given)[:8]):
                parsed = self.parse(words=self.with_words(start=given, end=given))
                self.assertEqual((parsed.words[0].start_ms, parsed.words[0].end_ms), (kept, kept))
                self.assertEqual(parsed.words[1].start_ms, round(self.value['words'][2]['start'] * 1000))

    def test_without_its_words_it_is_unreadable_as_a_dictations_is(self):
        for label, change in (
                ('no text', {'text': None}), ('a text no database stores', {'text': 'a\x00'}), ('no words', {'words': None}),
                ('an item that is none', {'words': ['a']}), ('an item without a text', {'words': self.with_words(text=None)}),
                ('an unknown item type', {'words': self.with_words(type='phoneme')})):
            with self.subTest(label):
                with self.assertRaises(elevenlabs.Unreadable):
                    self.parse(**change)
        for raw in (b'{"text": "a', b'[]', b''):
            with self.subTest(raw=raw), self.assertRaises(elevenlabs.Unreadable):
                elevenlabs.transcript(raw, duration_ms=10_000, visit=True)

    def test_a_text_with_fewer_words_than_the_list_is_the_items_in_a_row(self):
        items = self.value['words']
        spaced = [{**item, 'text': f' {item["text"]}'} for item in items[::2]]
        for given, differing in (('', 6), (' \n', 6), ('a b c d', 2), ('a b x f', 4)):
            for label, words, text in (
                    ('as they come', items, 'a b c d e f'), ('a space before each', spaced, ' a b c d e f'),
                    ('no space between any', items[::2], 'a b c d e f'),
                    ('two words in one', [{**items[0], 'text': 'a b'}, *items[4::2]], 'a b c d e f')):
                with self.subTest(label, given=given):
                    parsed = self.parse(text=given, words=words)
                    self.assertEqual((parsed.text, parsed.unplaced), (text, differing))
                    found = ' '.join(text[one.char_start:one.char_end].strip() for one in parsed.words)
                    self.assertEqual(found, 'a b c d e f')
            with self.subTest('a dictation', given=given):  # its text stays as it came
                alone = elevenlabs.transcript(body({**self.value, 'text': given}), duration_ms=10_000)
                self.assertEqual((alone.text, alone.unplaced), (given, 0))
        alike = self.parse(text='abcdef', words=items[::2])  # neither has a space: none is put between them
        self.assertEqual((alike.text, alike.unplaced, alike.words[1].char_start), ('abcdef', 0, 1))

    def test_a_noise_is_no_word(self):
        a, _, b, space, c = self.value['words'][:5]
        noise = {**c, 'type': 'audio_event', 'text': '(cough)'}
        for given, items, text, differing in (
                ('', [noise], '', 0), ('a b', [a, space, b, space, noise], 'a b', 0),
                ('(cough) a b', [noise, space, a, space, b], '(cough) a b', 0),
                ('(cough)  a b', [noise, space, a, space, b, space, c], '(cough) a b c', 1)):
            with self.subTest(given=given):
                parsed = self.parse(text=given, words=items)
                self.assertEqual((parsed.text, parsed.unplaced), (text, differing))


class VisitLinesTests(SimpleTestCase):
    """The lines of a visit (contract.lines_of): a segment, ended besides where the voice changes."""
    TALK = ((0, 'Any pain in the knee?'), (1, 'No, the knee is fine.'), (0, 'And the hip?'), (1, 'No.'), (0, 'Good.'))

    def read(self, items, text=None) -> tuple:
        """([(who, the words, start, end), ...], how many words only one of the two has) of an answer with this ``text``
        and these ``items``: the vendor's own, or (text, who, start and end in seconds), or a spacing's text alone."""
        items = [item if isinstance(item, dict) else {'text': item, 'type': 'spacing'} if isinstance(item, str) else
                 dict(zip(('text', 'speaker_id', 'start', 'end'), item), type='word') for item in items]
        text = ''.join(item['text'] for item in items) if text is None else text
        parsed = elevenlabs.transcript(body({'text': text, 'words': items}), duration_ms=60_000, visit=True)
        return [(voice, ' '.join(parsed.text[line.char_start:line.char_end].split()), line.start_ms, line.end_ms)
                for line, voice in contract.lines_of(parsed.text, parsed.words)], parsed.unplaced

    def lines(self, *said, text=None):
        """[(voice, words)] of an answer in which ``said`` was heard, (who or None, the words); each line's times are its
        first and its last word's."""
        value = fake.vendor_body(fake.script_of_lines(said), duration_ms=60_000, transcription_id='', voices=True)
        parsed = elevenlabs.transcript(body({**value, 'text': text or value['text']}), duration_ms=60_000, visit=True)
        found = contract.lines_of(parsed.text, parsed.words)
        placed = [word for word in parsed.words if word.char_start is not None]
        for line, _ in found:
            words = [word for word in placed if line.char_start <= word.char_start < line.char_end]
            self.assertEqual((line.start_ms, line.end_ms), (words[0].start_ms, words[-1].end_ms))
        self.assertEqual([line.label for line, _ in found], [f'S{n}' for n in range(1, len(found) + 1)])
        return [(voice, parsed.text[line.char_start:line.char_end]) for line, voice in found]

    def test_a_line_ends_with_its_sentence_and_where_another_voice_begins(self):
        self.assertEqual(self.lines((0, 'Two a day. With food.'), (1, 'And at'), (0, 'night none.'), (1, 'Fine.')), [
            ('speaker_0', 'Two a day.'), ('speaker_0', 'With food.'), ('speaker_1', 'And at'),
            ('speaker_0', 'night none.'), ('speaker_1', 'Fine.')])

    def test_a_word_without_a_voice_ends_no_line_and_is_of_the_one_it_stands_in(self):
        self.assertEqual(self.lines((0, 'I took'), (None, 'it'), (0, 'yesterday.'), (None, 'Well'), (1, 'yes.')),
                         [('speaker_0', 'I took it yesterday.'), ('speaker_1', 'Well yes.')])
        self.assertEqual(self.lines((0, 'Did you'), (None, 'ever'), (1, 'no never.')),
                         [('speaker_0', 'Did you ever'), ('speaker_1', 'no never.')])

    def test_a_line_of_which_no_word_has_a_voice_has_none(self):
        self.assertEqual(self.lines((0, 'Sit down.'), (None, 'Thank you.'), (0, 'So.')),
                         [('speaker_0', 'Sit down.'), (None, 'Thank you.'), ('speaker_0', 'So.')])

    def test_a_line_break_ends_a_line_and_a_word_that_is_not_in_the_text_is_not_lost(self):
        self.assertEqual(self.lines((0, 'one two three'), text='one\ntwo three'),
                         [('speaker_0', 'one'), ('speaker_0', 'two three')])
        self.assertEqual(self.lines((0, 'one'), (1, 'more'), (0, 'three'), text='one three'),
                         [('speaker_0', 'one'), ('speaker_1', 'more'), ('speaker_0', 'three')])
        self.assertEqual(contract.lines_of(''), [])

    def test_where_the_text_and_the_words_differ_no_line_goes_to_somebody_else(self):
        """A word that only one of them has is not taken for the next like it further on, with all that lies between."""
        value = fake.vendor_body(fake.script_of_lines(self.TALK), duration_ms=60_000, transcription_id='', voices=True)
        text, items = value['text'], value['words']
        true, _ = self.read(items)
        self.assertEqual([line[:2] for line in true], [(f'speaker_{who}', said) for who, said in self.TALK])

        def stop_apart(item):
            stop = item['text'][-1]
            return [{**item, 'text': item['text'][:-1]}, {**item, 'text': stop}] if stop in '.,?' else [item]
        the, knee = items[6], items[14]
        for label, changed, written, unplaced in (
                ('a word fewer', [item for item in items if item is not knee], text, 1),
                ('another word', [{**item, 'text': 'leg'} if item is knee else item for item in items], text, 2),
                ('a word twice, one fewer', items[:7] + [items[1], the] + [one for one in items[7:] if one is not knee],
                 text, 2),
                ('no capitals and no stops', [{**item, 'text': item['text'].lower().rstrip('.,?')} for item in items],
                 text, 0),
                ('other spaces in the text', items, f' {text.replace(" ", "  ")}\n', 0),
                ('no spaces in the list', items[::2], text, 0),
                ('each stop by itself', [one for item in items for one in stop_apart(item)], f'{text} ', 0),
                ('two words in one', [{**items[0], 'text': 'Any pain', 'end': items[2]['end']}, *items[3:]],
                 f'{text} ', 0)):
            with self.subTest(label):
                self.assertEqual(self.read(changed, written), (true, unplaced))

    def test_what_only_the_list_has_stands_in_a_line_with_its_own_voice_and_time(self):
        value = fake.vendor_body(fake.script_of_lines(self.TALK), duration_ms=60_000, transcription_id='', voices=True)
        text, items = value['text'], value['words']
        true, _ = self.read(items)
        for label, written, differing in (
                ('empty', '', 15), ('it ends early', 'Any pain in the knee? No, the', 8),
                ('it begins late', text[len('Any pain in the knee? '):], 5),
                ('a sentence missing in its middle', text.replace(' And the hip?', ''), 3),
                ('a word missing', text.replace(' fine', ''), 1)):
            for spaces, listed in (('with its spaces', items), ('without', items[::2])):
                with self.subTest(label, spaces=spaces):
                    self.assertEqual(self.read(listed, written), (true, differing))
        twice = items[:7] + [items[1], items[6]] + items[7:]
        true[0] = ('speaker_0', 'Any pain in the the knee?', *true[0][2:])
        self.assertEqual(self.read(twice, text), (true, 1))

    def test_in_a_long_talk_a_word_that_comes_often_is_found_as_well(self):
        value = fake.vendor_body(fake.script_of_lines(self.TALK * 20), duration_ms=1, transcription_id='', voices=True)
        found, unplaced = self.read(value['words'], f'So. {value["text"]}')
        self.assertEqual([(voice, said) for voice, said, *_ in found],
                         [(None, 'So.')] + [(f'speaker_{who}', said) for who, said in self.TALK * 20])
        self.assertEqual(unplaced, 1)

    def test_a_word_that_is_not_in_the_list_has_no_voice_and_no_time(self):
        value = fake.vendor_body(fake.script_of_lines(self.TALK), duration_ms=60_000, transcription_id='', voices=True)
        true, _ = self.read(value['words'])
        kept = [item for item in value['words'] if item['text'] != 'No.']  # and not the "No," three lines before it
        self.assertEqual(self.read(kept, value['text']), (true[:3] + [(None, 'No.', None, None)] + true[4:], 1))
        self.assertEqual(self.read([], value['text']), ([(None, said, None, None) for _, said in self.TALK], 15))

    def test_a_line_begins_with_the_quote_or_the_sign_of_its_first_word(self):
        for first, second, text in (('about', '-5', 'about  -5'), ('it is', '"mild"', 'It is "mild"'),
                                    ('ache?', 'No', 'ache?No')):
            with self.subTest(text=text):
                found, unplaced = self.read([(first, 'a', 1, 2), ' ', (second, 'b', 3, 4)], text)
                self.assertEqual([(who, said.lower(), *times) for who, said, *times in found],
                                 [('a', first, 1000, 2000), ('b', second.lower(), 3000, 4000)])
                self.assertEqual(unplaced, 0)

    def test_a_word_is_where_its_visible_characters_are(self):
        ask, asked = [('Any', 'a', 1, 1.2), ' ', ('pain?', 'a', 1.3, 1.6), ' '], ('a', 'Any pain?', 1000, 1600)
        say, said = [('No', 'b', 2, 2.2), ' ', ('none.', 'b', 2.3, 2.6)], ('b', 'No none.', 2000, 2600)
        for label, items, lines in (
                ('nothing, of the one before', [*ask, ('', 'a', 1.7, 1.7), *say], [asked, said]),
                ('nothing, of a third', [*ask, ('', 'c', 1.7, 1.7), *say], [asked, said]),
                ('nothing, last of all', [*ask, *say, ('', 'a', 9, 9)], [asked, said]),
                ('a space alone', [*ask[:-1], (' ', 'c', 1.7, 1.7), *say], [asked, said]),
                ('a space before each', [('Any', 'a', 1, 1.2), (' pain?', 'a', 1.3, 1.6), (' No', 'b', 2, 2.2),
                                         (' good', 'a', 3, 3.2), (' then.', 'a', 3.3, 3.6)],
                 [asked, ('b', 'No', 2000, 2200), ('a', 'good then.', 3000, 3600)]),
                ('a line break in one', [('No\nnone', 'b', 2, 2.6), ' ', ('good', 'a', 3, 3.2)],
                 [('b', 'No', 2000, 2600), ('b', 'none', 2000, 2600), ('a', 'good', 3000, 3200)]),
                ('two sentences in one', [('Any pain? Tell me.', 'a', 1, 2), ' ', *say],
                 [('a', 'Any pain?', 1000, 2000), ('a', 'Tell me.', 1000, 2000), said]),
                ('no letter in one', [*ask, ('...', 'b', 2, 2.6), ' ', ('good', 'a', 3, 3.2)],
                 [asked, ('b', '...', 2000, 2600), ('a', 'good', 3000, 3200)])):
            with self.subTest(label):
                self.assertEqual(self.read(items), (lines, 0))
        # and a dictation's segments ask no such thing, as they never did
        words = [contract.Word(0, 'No.', contract.WORD, 0, 3, 2000, 2600, None, 'b'),
                 contract.Word(1, '', contract.WORD, 3, 3, 9000, 9000, None, 'a')]
        self.assertEqual([(line.start_ms, line.end_ms) for line in contract.segments_of('No.', words)], [(2000, 9000)])
        self.assertEqual([(line.start_ms, line.end_ms) for line, _ in contract.lines_of('No.', words)], [(2000, 2600)])

    def test_without_voices_the_lines_are_a_dictations_segments(self):
        script = fake.load_script('colonoscopy_short')
        parsed = elevenlabs.transcript(body(ok_body(script)), duration_ms=60_000)
        self.assertGreater(len(parsed.segments), 3)
        self.assertEqual(contract.lines_of(parsed.text, parsed.words), [(line, None) for line in parsed.segments])


class D454ReplayTests(SimpleTestCase):
    """D454's 16 stored answers, with synthetic 20-character transcription ids (D-DB-21), from the lead's file list
    after reading them (D-DB-27). Lane W never opens HARNESS's folders: until the lead's list arrives the folder is
    empty and this test says so (lane W's AFTER.md and NEEDS.md); once any file is there, exactly 16 must be."""

    def answers(self):
        return sorted(path for path in D454_DIR.glob('*.json'))

    def test_the_parser_reads_every_d454_answer(self):
        found = self.answers()
        if not found:
            self.skipTest('D454\'s 16 answers are not committed yet (D-DB-27: the lead\'s file list); see lane W\'s '
                          'NEEDS.md')
        self.assertEqual(len(found), D454_COUNT)
        for path in found:
            with self.subTest(name=path.name):
                raw = path.read_bytes()
                data = json.loads(raw)
                self.assertTrue(jobs.readable_id(data['transcription_id']))
                self.assertEqual(len(data['transcription_id']), 20)
                outcome = elevenlabs.read(contract.Answer(status=200, body=raw))
                self.assertEqual(outcome.state, jobs.SUCCEEDED)
                parsed = elevenlabs.transcript(raw, duration_ms=int(data['audio_duration_secs'] * 1000))
                self.assertEqual(parsed.text, data['text'])
                self.assertEqual(elevenlabs.transcript(raw, duration_ms=int(data['audio_duration_secs'] * 1000))
                                 .stored(), parsed.stored())


class LiveGateTests(TestCase):
    def setUp(self):
        self.workspace = ds.practice()
        self.user, self.membership = ds.reviewer(self.workspace)
        self.dictation = ds.dictation(self.membership)

    @override_settings(SPEECH_AUTHORIZATION_REF='docs/foundation/rulings/synthetic-speech-go.md', SYNTHETIC_ONLY=True)
    def test_a_live_send_needs_every_condition(self):
        self.assertEqual(client.live_gate(self.dictation, self.user), '')
        owner_user, _ = ds.owner(self.workspace)
        self.assertEqual(client.live_gate(self.dictation, owner_user), '')

    @override_settings(SPEECH_AUTHORIZATION_REF='docs/foundation/rulings/synthetic-speech-go.md')
    def test_the_gate_refuses_while_synthetic_only_is_false(self):
        for value in (False, None, 0, 'True'):
            with self.subTest(value=value), override_settings(SYNTHETIC_ONLY=value):
                self.assertEqual(client.live_gate(self.dictation, self.user), client.NOT_SYNTHETIC_ONLY)

    @override_settings(SPEECH_AUTHORIZATION_REF='', SYNTHETIC_ONLY=True)
    def test_the_gate_refuses_without_the_speech_authority(self):
        self.assertEqual(client.live_gate(self.dictation, self.user), client.NOT_AUTHORIZED)
        with override_settings(AUTHORIZATION_REF='docs/coder-ref.md'):  # the coder's authority covers no new vendor
            self.assertEqual(client.live_gate(self.dictation, self.user), client.NOT_AUTHORIZED)

    @override_settings(SPEECH_AUTHORIZATION_REF='docs/foundation/rulings/synthetic-speech-go.md', SYNTHETIC_ONLY=True)
    def test_the_gate_refuses_a_visit_to_which_not_everybody_in_the_room_has_agreed(self):
        made = ds.visit(self.membership)
        self.assertEqual(client.live_gate(made, self.user), '')
        made.agreed_at = None
        self.assertEqual(client.live_gate(made, self.user), client.NOT_AGREED)

    @override_settings(SPEECH_AUTHORIZATION_REF='docs/foundation/rulings/synthetic-speech-go.md', SYNTHETIC_ONLY=True)
    def test_the_gate_refuses_an_unattested_dictation_an_agent_a_viewer_and_a_stranger(self):
        self.dictation.attested_at = None
        self.assertEqual(client.live_gate(self.dictation, self.user), client.NOT_ATTESTED)
        self.dictation.refresh_from_db()
        agent_user, _ = ds.agent(self.workspace)
        viewer_user, _ = ds.viewer(self.workspace)
        stranger, _ = ds.reviewer(ds.practice())
        inactive, _ = ds.reviewer(self.workspace, active=False)
        for requester in (agent_user, viewer_user, stranger, inactive, None):
            with self.subTest(requester=getattr(requester, 'username', None)):
                self.assertEqual(client.live_gate(self.dictation, requester), client.NOT_A_DOCTOR)


class CanaryTests(TestCase):
    """A canary patient name typed on the dictation reaches no field, file name, form value or stored request of the
    send: build() is given the audio and the options and nothing else (the live transport's headers are held by
    tests.test_dictation_transport.CanaryThroughALiveSendTests)."""

    def test_the_typed_patient_reaches_nothing_the_vendor_is_sent(self):
        with override_settings(DICTATION='on'), speech.sealing('off'), speech.memory_store() as store, \
                mock.patch('dictation.sweeps.run', return_value={}):
            workspace = ds.practice()
            _, membership = ds.reviewer(workspace)
            typed = dict(ds.TYPED, patient=f'{speech.CANARY} Canary', referring_clinician=f'Dr {speech.CANARY}')
            dictation, _ = speech.recorded(membership, [speech.pcm(16_000)], store=store, typed=typed)
            sender = fake.FakeTransport()
            with mock.patch.object(client, 'engine', return_value=sender):
                worker.tick(timezone.now(), engine=sender)
        self.assertEqual(len(sender.sent), 1)
        sent = sender.sent[0]
        self.assertNotIn(speech.CANARY, json.dumps({key: value for key, value in sent.items() if key != 'data'}))
        self.assertNotIn(speech.CANARY.encode(), sent['data'])
        self.assertEqual((sent['file_name'], sent['media_type']), ('dictation.wav', 'audio/wav'))
        run = dm.DictationRun.objects.get(dictation=dictation)
        self.assertNotIn(speech.CANARY, json.dumps(run.request_body))
        self.assertEqual(run.request_body, {**GOLDEN_STORED, 'file': {**GOLDEN_STORED['file'],
                                                                      'sha256': run.audio_sha256,
                                                                      'bytes': run.request_body['file']['bytes']}})
