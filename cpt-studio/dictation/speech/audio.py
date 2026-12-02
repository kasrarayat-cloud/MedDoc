"""The one recording format (DS-15; SPEC 3.3 "One file per dictation", 3.4 "Length and money"; lane W).

Every segment the page uploads is raw 16 kHz mono 16-bit little-endian PCM (lane A refuses an odd byte count at upload).
The transcription job joins a dictation's segments in INDEX order, never arrival order, and writes one WAV: the
canonical 44-byte RIFF header and the PCM, nothing else. That WAV is what is stored, played and sent.

Pure: no database, no file, no clock, no network; the web and the worker may both import it.

- build_wav(segments): [(index, pcm bytes), ...] -> the WAV's bytes. The indexes must be 1, 2, ... n, each once (a lost,
  doubled or reordered segment is refused, never repaired); every segment's byte count must be even.
- read_wav(data) -> WavInfo: the WAV parsed strictly as build_wav writes it: PCM, 1 channel, 2 bytes a sample,
  16,000 Hz, the data chunk's size even and equal to what follows the header, and nothing after the data chunk. Any
  other shape is refused (AudioRefused), never read leniently: a header claiming more or less than the bytes that follow
  it is how a length could be misstated, and the length is what money and the cap are counted from.
- The duration is counted from samples (frames), never from a browser's clock: `frames` is exact; `duration_ms` is the
  whole milliseconds the frames fill (floor), as the spec's `data bytes x 1000 / 32,000`; `whole_seconds` is the
  seconds rounded up, which the worst case is priced from (dictation.speech.pricing).
"""
from __future__ import annotations

import io
import struct
import wave
from dataclasses import dataclass

RATE = 16_000  # samples a second: the only rate accepted
CHANNELS = 1
WIDTH = 2  # bytes a sample (16-bit)
BLOCK = CHANNELS * WIDTH  # bytes a frame
BYTES_PER_SECOND = RATE * BLOCK  # 32,000
HEADER_BYTES = 44  # RIFF (12) + fmt chunk (8 + 16) + data chunk header (8)
MIN_FRAMES = RATE // 10  # 100 ms: under it a recording is refused (the vendor's minimum; nothing to transcribe)
PCM_FORMAT = 1  # WAVE_FORMAT_PCM


class AudioRefused(Exception):
    """The audio is not in the one accepted shape. The message is a fixed sentence naming no byte of the audio."""


@dataclass(frozen=True)
class WavInfo:
    frames: int  # samples of the one channel
    data_bytes: int  # the PCM's byte count (frames x 2)
    duration_ms: int  # whole milliseconds the frames fill (floor)
    whole_seconds: int  # the seconds the frames fill, rounded up

    @property
    def pcm_offset(self) -> int:
        return HEADER_BYTES


def frames_of(byte_count: int) -> int:
    """The frames ``byte_count`` bytes of the accepted PCM hold; AudioRefused for a negative or odd count."""
    if type(byte_count) is not int or byte_count < 0:
        raise AudioRefused('A byte count is a whole number of bytes.')
    if byte_count % BLOCK:
        raise AudioRefused('The audio holds an odd number of bytes, which is not whole 16-bit samples.')
    return byte_count // BLOCK


def duration_ms(frames: int) -> int:
    """Whole milliseconds ``frames`` fill, rounded down (16 frames a millisecond)."""
    return frames * 1000 // RATE


def whole_seconds(frames: int) -> int:
    """The seconds ``frames`` fill, rounded up: a part of a second counts as a second."""
    return -(-frames // RATE)


def info_for(data_bytes: int) -> WavInfo:
    frames = frames_of(data_bytes)
    return WavInfo(frames=frames, data_bytes=data_bytes, duration_ms=duration_ms(frames),
                   whole_seconds=whole_seconds(frames))


def join_segments(segments) -> bytes:
    """The PCM of ``segments`` ([(index, bytes), ...], in any order) joined in index order. The indexes must be exactly
    1 to n, each once; each segment's byte count even. AudioRefused otherwise: nothing is joined around a gap."""
    ordered = sorted(((index, data) for index, data in segments), key=lambda item: item[0])
    if not ordered:
        raise AudioRefused('There is no segment to join.')
    for position, (index, data) in enumerate(ordered, start=1):
        if type(index) is not int or index != position:
            raise AudioRefused('The segments are not numbered 1 to n, each once: one is missing, repeated or extra.')
        if not isinstance(data, (bytes, bytearray, memoryview)):
            raise AudioRefused('A segment is not bytes.')
        frames_of(len(data))
    return b''.join(bytes(data) for _, data in ordered)


def build_wav(segments) -> bytes:
    """One WAV of ``segments`` (see join_segments): the canonical 44-byte header (written by the standard library's
    wave module) and the PCM, joined in index order."""
    pcm = join_segments(segments)
    return wav_of_pcm(pcm)


def wav_of_pcm(pcm: bytes) -> bytes:
    """The WAV of ``pcm``, 16 kHz mono 16-bit, an even byte count; AudioRefused otherwise."""
    frames_of(len(pcm))
    out = io.BytesIO()
    with wave.open(out, 'wb') as writer:
        writer.setnchannels(CHANNELS)
        writer.setsampwidth(WIDTH)
        writer.setframerate(RATE)
        writer.writeframes(pcm)
    data = out.getvalue()
    read_wav(data)  # what is written is exactly what is read: never a header the reader would refuse
    return data


def read_wav(data) -> WavInfo:
    """``data`` parsed as the one accepted WAV (see the module); AudioRefused for anything else."""
    if not isinstance(data, (bytes, bytearray, memoryview)):
        raise AudioRefused('The recording is not bytes.')
    data = bytes(data)
    if len(data) < HEADER_BYTES:
        raise AudioRefused('The recording is shorter than its header.')
    riff, riff_size, wave_tag = struct.unpack('<4sI4s', data[:12])
    if riff != b'RIFF' or wave_tag != b'WAVE':
        raise AudioRefused('The recording is not a RIFF WAVE file.')
    fmt_tag, fmt_size, audio_format, channels, rate, byte_rate, block, bits = struct.unpack('<4sIHHIIHH', data[12:36])
    if fmt_tag != b'fmt ' or fmt_size != 16 or audio_format != PCM_FORMAT:
        raise AudioRefused('The recording is not plain PCM in the one accepted header.')
    if channels != CHANNELS:
        raise AudioRefused('The recording is not one channel.')
    if rate != RATE:
        raise AudioRefused('The recording is not 16,000 samples a second.')
    if bits != WIDTH * 8 or block != BLOCK or byte_rate != BYTES_PER_SECOND:
        raise AudioRefused('The recording is not 16-bit samples.')
    data_tag, data_size = struct.unpack('<4sI', data[36:44])
    if data_tag != b'data':
        raise AudioRefused('The recording\'s data chunk is not where the one accepted header puts it.')
    if data_size % BLOCK:
        raise AudioRefused('The recording holds an odd number of bytes, which is not whole 16-bit samples.')
    following = len(data) - HEADER_BYTES
    if following > data_size:
        raise AudioRefused('The recording holds data after its data chunk.')
    if following < data_size:
        raise AudioRefused('The recording is shorter than its header says.')
    if riff_size != len(data) - 8:
        raise AudioRefused('The recording\'s RIFF size does not match its length.')
    return info_for(data_size)


def pcm_of(data) -> bytes:
    """The PCM of the accepted WAV ``data`` (read_wav's checks first)."""
    read_wav(data)
    return bytes(data)[HEADER_BYTES:]
