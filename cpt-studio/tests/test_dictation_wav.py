"""DS-15, the one recording format (dictation.speech.audio; lane W). Pure: no database, no file, synthetic tones only.

Mutation W-1 (segments joined in arrival order, not index order) is killed by
SegmentOrderTests.test_segments_join_in_index_order_whatever_order_they_arrive_in.
"""
import io
import itertools
import math
import struct
import wave

from django.test import SimpleTestCase

from dictation.speech import audio


def tone(samples, *, frequency=440, start=0):
    """``samples`` 16-bit little-endian PCM samples of a synthetic tone, phase continuing from ``start``."""
    return b''.join(struct.pack('<h', int(8000 * math.sin(2 * math.pi * frequency * (start + n) / audio.RATE)))
                    for n in range(samples))


def ramp(samples, *, start=0):
    """Samples that each hold their own position (mod 30000), so any reordering of segments shows in the bytes."""
    return b''.join(struct.pack('<h', (start + n) % 30000) for n in range(samples))


class RoundTripTests(SimpleTestCase):
    def test_build_and_read_round_trip_and_the_duration_is_exact(self):
        pcm = tone(16_000 * 3 + 8)  # 3 s and half a millisecond
        wav = audio.build_wav([(1, pcm)])
        info = audio.read_wav(wav)
        self.assertEqual(wav[:4], b'RIFF')
        self.assertEqual(len(wav), audio.HEADER_BYTES + len(pcm))
        self.assertEqual(wav[audio.HEADER_BYTES:], pcm)  # the PCM exactly, after the canonical 44-byte header
        self.assertEqual((info.frames, info.data_bytes), (48_008, len(pcm)))
        self.assertEqual(info.duration_ms, 3000)  # 48,008 frames fill 3,000.5 ms: whole milliseconds, rounded down
        self.assertEqual(info.whole_seconds, 4)  # a part of a second counts as a second (the worst case's figure)
        self.assertEqual(audio.pcm_of(wav), pcm)

    def test_the_standard_library_reads_what_is_built(self):
        pcm = tone(1600)
        with wave.open(io.BytesIO(audio.build_wav([(1, pcm)]))) as reader:
            self.assertEqual((reader.getnchannels(), reader.getsampwidth(), reader.getframerate(), reader.getnframes()),
                             (1, 2, 16_000, 1600))
            self.assertEqual(reader.readframes(1600), pcm)

    def test_durations_are_counted_from_samples(self):
        for frames, ms, seconds in ((0, 0, 0), (1, 0, 1), (15, 0, 1), (16, 1, 1), (16_000, 1000, 1),
                                    (16_001, 1000, 2), (900 * 16_000, 900_000, 900)):
            with self.subTest(frames=frames):
                info = audio.info_for(frames * 2)
                self.assertEqual((info.duration_ms, info.whole_seconds), (ms, seconds))


class SegmentOrderTests(SimpleTestCase):
    def test_segments_join_in_index_order_whatever_order_they_arrive_in(self):
        first, second, third = ramp(500), ramp(700, start=500), ramp(300, start=1200)
        arrived = [(3, third), (1, first), (2, second)]  # the order they reached the server
        wav = audio.build_wav(arrived)
        self.assertEqual(audio.pcm_of(wav), first + second + third)
        self.assertNotEqual(audio.pcm_of(wav), third + first + second)

    def test_a_missing_doubled_or_extra_segment_is_refused_never_joined_around(self):
        part = ramp(10)
        for segments in ([(1, part), (3, part)], [(1, part), (1, part)], [(2, part)], [(0, part), (1, part)], [],
                         [('1', part)], [(True, part)]):
            with self.subTest(indexes=[index for index, _ in segments]):
                with self.assertRaises(audio.AudioRefused):
                    audio.build_wav(segments)

    def test_an_odd_byte_count_is_refused(self):
        with self.assertRaises(audio.AudioRefused):
            audio.build_wav([(1, ramp(10)), (2, ramp(10) + b'\x00')])
        with self.assertRaises(audio.AudioRefused):
            audio.wav_of_pcm(b'\x00\x01\x02')


class PartsTests(SimpleTestCase):
    """How the sound of a visit is written out and where a long take of it is cut."""

    def sound(self, *stretches):
        """(how many blocks of 20 ms, the level of every sample in them), one after another."""
        return b''.join(struct.pack('<h', level) * (blocks * audio.QUIET_BLOCK) for blocks, level in stretches)

    def test_pieces_are_written_one_after_another_as_if_they_were_one(self):
        pieces = [ramp(500), ramp(700, start=500), b'', ramp(300, start=1200)]
        self.assertEqual(audio.wav_of(memoryview(piece) for piece in pieces), audio.wav_of_pcm(b''.join(pieces)))
        with self.assertRaises(audio.AudioRefused):
            audio.wav_of([b'\x00', b'\x00'])  # each odd, the two together not

    def test_the_cut_falls_in_the_middle_of_the_quietest_fifth_of_a_second(self):
        for label, stretches, block in (
                ('the only quiet place', ((20, 900), (10, 5), (70, 900)), 25),
                ('the quieter of two, not the first', ((20, 900), (10, 9), (40, 900), (10, 8), (20, 900)), 75),
                ('ten blocks together, not the one quietest', ((20, 900), (1, 0), (40, 900), (10, 500), (29, 900)), 66),
                ('loud below zero is not quiet', ((20, 900), (10, -30_000), (40, 900), (10, 500), (20, 900)), 75),
                ('of two alike the one nearer to the middle', ((10, 900), (10, 5), (40, 900), (10, 5), (30, 900)), 65),
                ('of two as near the earlier', ((20, 900), (10, 5), (40, 900), (10, 5), (20, 900)), 25),
                ('silence all through', ((100, 0),), 50), ('the same noise all through', ((100, 7),), 50)):
            with self.subTest(label):
                self.assertEqual(audio.quiet_place(self.sound(*stretches)), block * audio.QUIET_BLOCK)

    def test_a_take_goes_in_even_parts_of_at_most_a_quarter_of_an_hour(self):
        most, reach, asked = 15 * 60 * audio.RATE, 30 * audio.RATE, []

        def read(first, last):
            asked.append((first, last))
            half = (last - first) // 2 * audio.BLOCK
            return [bytes(half), bytes((last - first) * audio.BLOCK - half)]
        for frames, count in ((0, 1), (1, 1), (most, 1), (most + 1, 2), (2 * most, 2), (2 * most + 1, 3), (4 * most, 4)):
            with self.subTest(frames=frames):
                asked.clear()
                parts = audio.parts_of(1000, 1000 + frames, read)
                even = [1000 + frames * number // count for number in range(count)] + [1000 + frames]
                self.assertEqual(parts, list(itertools.pairwise(even)))  # in silence each cut stays where it is even
                self.assertEqual(asked, [(cut - reach, cut + reach) for cut in even[1:-1]])  # and only there it is read

    def test_a_cut_moves_to_the_quiet_place_near_it(self):
        most = audio.PART_FRAMES
        half_minute = 30 * audio.RATE // audio.QUIET_BLOCK

        def read(first, last):
            return [self.sound((half_minute + 100, 900), (10, 5), (half_minute - 110, 900))]
        self.assertEqual(audio.parts_of(0, 2 * most, read), [(0, most + 105 * audio.QUIET_BLOCK),
                                                             (most + 105 * audio.QUIET_BLOCK, 2 * most)])


def header(*, riff=b'RIFF', size_delta=0, wave_tag=b'WAVE', fmt=b'fmt ', fmt_size=16, audio_format=1, channels=1,
           rate=16_000, byte_rate=32_000, block=2, bits=16, data_tag=b'data', data_size=None, pcm=b'\x00\x00' * 10,
           extra=b''):
    """A WAV header written by hand around ``pcm`` (so one field at a time can be wrong)."""
    size = len(pcm) if data_size is None else data_size
    body = (wave_tag + fmt + struct.pack('<IHHIIHH', fmt_size, audio_format, channels, rate, byte_rate, block, bits)
            + data_tag + struct.pack('<I', size) + pcm + extra)
    return riff + struct.pack('<I', len(body) + size_delta) + body


class StrictReadTests(SimpleTestCase):
    def test_the_hand_written_header_is_read_when_every_field_is_right(self):
        info = audio.read_wav(header())
        self.assertEqual(info.frames, 10)

    def test_another_rate_channel_count_or_sample_width_is_refused(self):
        for name, wav in (
                ('rate 48000', header(rate=48_000, byte_rate=96_000)),
                ('rate 8000', header(rate=8000, byte_rate=16_000)),
                ('stereo', header(channels=2, byte_rate=64_000, block=4)),
                ('8-bit', header(bits=8, block=1, byte_rate=16_000)),
                ('24-bit', header(bits=24, block=3, byte_rate=48_000, pcm=b'\x00' * 30)),
                ('float', header(audio_format=3)),
                ('extensible', header(audio_format=0xFFFE)),
                ('a byte rate that lies', header(byte_rate=32_002)),
                ('a block that lies', header(block=4)),
        ):
            with self.subTest(name):
                with self.assertRaises(audio.AudioRefused):
                    audio.read_wav(wav)

    def test_an_odd_data_size_is_refused(self):
        with self.assertRaises(audio.AudioRefused):
            audio.read_wav(header(pcm=b'\x00' * 21))

    def test_any_data_after_the_data_chunk_is_refused(self):
        for extra in (b'\x00\x00', b'LIST\x04\x00\x00\x00INFO', b'x'):
            with self.subTest(extra=extra):
                with self.assertRaises(audio.AudioRefused) as refused:
                    audio.read_wav(header(extra=extra))
                self.assertIn('after its data chunk', str(refused.exception))

    def test_a_header_claiming_more_or_less_than_follows_is_refused(self):
        for wav in (header(data_size=40), header(data_size=10), header(size_delta=2), header(size_delta=-2)):
            with self.subTest(wav=wav[:44]):
                with self.assertRaises(audio.AudioRefused):
                    audio.read_wav(wav)

    def test_anything_but_the_one_layout_is_refused(self):
        for wav in (b'', b'RIFF', header(riff=b'RIFX'), header(wave_tag=b'AVI '), header(fmt=b'junk'),
                    header(fmt_size=18), header(data_tag=b'fact'), 'RIFF', None):
            with self.subTest(wav=repr(wav)[:30]):
                with self.assertRaises(audio.AudioRefused):
                    audio.read_wav(wav)

    def test_a_refusal_names_no_byte_of_the_audio(self):
        secret = b'ZZPATIENTZZ'
        with self.assertRaises(audio.AudioRefused) as refused:
            audio.read_wav(header(extra=secret))
        self.assertNotIn('ZZPATIENTZZ', str(refused.exception))
