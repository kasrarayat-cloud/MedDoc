"""The speech adapter's contract (DS-16; SPEC 3.4 "Modules", 3.5 "Segments"; D2 4.2-4.6; lane W).

Vendor-neutral and pure: no database, no network, no clock. The web may import it (lane A re-segments the confirmed
transcript with segments_of); nothing here sends.

- canonical(value): the one byte form a request or a transcript is hashed and stored as - the coder's JSON form
  (studio/fable/client.py `canonical`), copied, not imported, so the web never loads the coder's sender module.
- Audio: one WAV exactly as stored, its sha256 and its length counted from its samples (dictation.speech.audio).
- Request: what one send carries; Answer: what a transport brings back. `stored` is everything sent except the audio's
  bytes, which it names by sha256 (as the coder's stored request names a PDF); `sha256` is of canonical(stored): the
  request's identity and its replay key. The key is never in a Request: the live transport adds it at send time
  (dictation.speech.transport).
- Word, Segment, Transcript: the parsed answer (dictation.speech.elevenlabs.transcript). Rules, all plumbing: `text` is
  never changed; character offsets come from the vendor's items, else a forward search, else `aligned` is False; times
  are whole milliseconds with a range check (`timing_valid`), never clamped; no invented value (no timing is None, a
  logprob is never turned into a 0-1 confidence, a non-finite number is None). A visit's differs in what is said there.
- segments_of(text, words, boundaries_ms): segments@1 - a new segment at each press boundary and after each sentence end
  in the text ('.', '?' or '!' followed by white space, or a line break); a segment never holds a line break; labels
  S1..Sn in text order; times from its first word's start to its last word's end. Characters and positions only: no
  word of the text is read for its meaning.
- lines_of(text, words): the lines of a visit, whose service tells the voices apart (Options.voices): its segments, each
  also ended where the voice changes. The voice is the service's own name for it, never read or guessed here.
"""
from __future__ import annotations

import hashlib
import itertools
import json
import re
from dataclasses import dataclass, field, replace
from typing import Optional

SCHEMA = 'cptstudio-transcript@1'
SEGMENTS_SCHEMA = 'segments@1'
WORD, EVENT = 'word', 'event'
SENTENCE_ENDS = '.?!'
_VISIBLE = re.compile(r'\S+')


def canonical(value) -> bytes:
    """The exact bytes a request or a transcript is hashed and stored as (the coder's JSON form)."""
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class Audio:
    """One stored WAV (dictation.speech.audio.read_wav's shape) and its length from its samples, never the browser's."""
    data: bytes = field(repr=False)
    sha256: str
    frames: int
    duration_ms: int
    whole_seconds: int


@dataclass(frozen=True)
class Options:
    """What a send may vary: the language (US English only in v1), and whether the voices are told apart (a visit's). The
    engine is settings.SPEECH_ENGINE, which the adapter checks again (V1-D-7)."""
    language: str = 'en'
    voices: bool = False


@dataclass(frozen=True)
class Request:
    """One send (see the module). ``fields`` are the form fields in the order the transport writes them; ``data`` is
    the audio (never stored, never in a repr)."""
    method: str
    url: str
    fields: tuple = ()
    file_field: str = ''
    file_name: str = ''
    media_type: str = ''
    data: bytes = field(default=b'', repr=False)
    model: str = ''
    stored: dict = field(default_factory=dict)
    sha256: str = ''


# How a send ended when no whole answer was read (Answer.failure).
NOT_SENT = 'not_sent'  # nothing left this process: the key refused, no connection made, nothing recorded to replay
TIMEOUT = 'timeout'  # a timeout after the request began
LOST = 'lost'  # the connection broke after the request began
RAISED = 'raised'  # anything else after the request began
TOO_LARGE = 'too_large'  # the answer was over the 8 MiB the transport reads; its body was not kept
FAILURES = (NOT_SENT, TIMEOUT, LOST, RAISED, TOO_LARGE)


@dataclass(frozen=True)
class Answer:
    """What a transport (live, fake or replay) brings back from one request: the HTTP status and the body as received,
    or how it ended without one. ``sent`` is whether any byte of the request may have left this process; ``error`` is
    fixed words for the operator (never a key, never a byte of the body)."""
    status: Optional[int] = None
    body: bytes = field(default=b'', repr=False)
    request_id: str = ''
    latency_ms: Optional[float] = None
    sent: bool = True
    failure: str = ''
    error: str = ''


@dataclass(frozen=True)
class Word:
    i: int
    text: str  # exactly as the vendor wrote it
    kind: str  # WORD, or EVENT for an audio-event item the vendor sent anyway (kept, never dropped)
    char_start: Optional[int]  # where it sits in Transcript.text; None when it could not be located
    char_end: Optional[int]
    start_ms: Optional[int]  # None when the engine gave no time
    end_ms: Optional[int]
    logprob: Optional[float]  # the engine's natural-log probability as given; None when absent or not finite
    voice: Optional[str] = None  # the engine's name for who said it, asked for a visit alone; its lines keep it

    def stored(self) -> dict:
        return {'i': self.i, 'text': self.text, 'kind': self.kind, 'char_start': self.char_start,
                'char_end': self.char_end, 'start_ms': self.start_ms, 'end_ms': self.end_ms, 'logprob': self.logprob}


@dataclass(frozen=True)
class Segment:
    label: str  # 'S1'..'Sn', in text order
    char_start: int
    char_end: int  # exclusive; a segment never spans a line break
    start_ms: Optional[int]
    end_ms: Optional[int]

    def stored(self) -> dict:
        return {'label': self.label, 'char_start': self.char_start, 'char_end': self.char_end,
                'start_ms': self.start_ms, 'end_ms': self.end_ms}


@dataclass(frozen=True)
class Transcript:
    text: str  # the vendor's full text, character for character (of a visit without one, its words in a row)
    words: tuple
    segments: tuple
    language: Optional[str]  # as the vendor reported it
    timing: str  # 'word' when any word has a time, else 'none'
    signal: str  # 'logprob' when any word has one, else 'none'
    aligned: bool  # every word located in `text`
    timing_valid: bool  # every word timed, times in order and inside the recording (plus 1,000 ms)
    vendor_duration_ms: Optional[int]
    schema: str = SCHEMA
    unplaced: int = 0  # how many words of a visit's text its list of words has not: they have no voice and no time

    def stored(self) -> dict:
        """The transcript as TranscriptVersion stores it; its sha256 is of canonical(stored())."""
        return {'schema': self.schema, 'text': self.text, 'words': [word.stored() for word in self.words],
                'segments': [segment.stored() for segment in self.segments], 'segments_schema': SEGMENTS_SCHEMA,
                'language': self.language, 'timing': self.timing, 'signal': self.signal, 'aligned': self.aligned,
                'timing_valid': self.timing_valid, 'vendor_duration_ms': self.vendor_duration_ms}

    def sha256(self) -> str:
        return sha256_hex(canonical(self.stored()))

    def counts(self) -> dict:
        """Counts and flags only (TranscriptVersion.counts holds no text)."""
        return {'words': sum(1 for word in self.words if word.kind == WORD),
                'events': sum(1 for word in self.words if word.kind == EVENT),
                'segments': len(self.segments), 'aligned': self.aligned, 'timing_valid': self.timing_valid,
                'vendor_duration_ms': self.vendor_duration_ms}


def _sentence_cuts(text: str) -> list:
    """Character positions where segments@1's text rules start a new segment, and the line breaks to drop."""
    cuts = []
    index = 0
    while index < len(text):
        char = text[index]
        if char in '\r\n':
            cuts.append(index)
            index += 1
            continue
        if char in SENTENCE_ENDS and index + 1 < len(text) and text[index + 1].isspace():
            cuts.append(index + 1)
        index += 1
    return cuts


def segments_of(text: str, words=(), boundaries_ms=(), cuts=()) -> tuple:
    """segments@1 over ``text`` (see the module): ``words`` are Word rows with offsets into ``text`` (their times give
    each segment its range); ``boundaries_ms`` are the starts of the takes after the first, in the recording's ms (a
    word belongs to the take its start falls in); ``cuts`` are positions where one ends besides (lines_of). White space
    at a segment's ends stays outside it, a line break is never inside one, and an empty stretch makes no segment."""
    cut_points = {*_sentence_cuts(text), *cuts}
    located = [word for word in words if word.char_start is not None and word.char_end is not None]
    for boundary in sorted(set(int(value) for value in boundaries_ms if value is not None and value > 0)):
        # the first located word that starts at or after the boundary opens a new segment
        for word in located:
            if word.start_ms is not None and word.start_ms >= boundary:
                cut_points.add(word.char_start)
                break
    edges = sorted(point for point in cut_points if 0 < point < len(text))
    pieces, start = [], 0
    for edge in edges + [len(text)]:
        pieces.append((start, edge))
        start = edge
    out = []
    for begin, end in pieces:
        # a line break is never inside a segment: split the piece at each one and drop the breaks themselves
        part_start = begin
        for position in range(begin, end + 1):
            if position == end or text[position] in '\r\n':
                lo, hi = part_start, position
                while lo < hi and text[lo].isspace():
                    lo += 1
                while hi > lo and text[hi - 1].isspace():
                    hi -= 1
                if hi > lo:
                    inside = [word for word in located if word.char_start >= lo and word.char_end <= hi]
                    starts = [word.start_ms for word in inside if word.start_ms is not None]
                    ends = [word.end_ms for word in inside if word.end_ms is not None]
                    out.append(Segment(label=f'S{len(out) + 1}', char_start=lo, char_end=hi,
                                       start_ms=inside[0].start_ms if inside and starts else None,
                                       end_ms=inside[-1].end_ms if inside and ends else None))
                part_start = position + 1
    return tuple(out)


def lines_of(text: str, words=()) -> list:
    """What was said in ``text``, line by line: [(Segment, its voice or None), ...]. A line is a segment that also ends
    between two words of different voices. A word without a voice ends none and is of its line's; a line of which no
    word has one has none. A word is where its visible characters are: white space in it is nobody's, and one that is
    nothing else, or empty, is nowhere."""
    words = [replace(word, char_start=run.start(), char_end=run.end()) for word in words if word.char_start is not None
             for run in _VISIBLE.finditer(text, word.char_start, word.char_end)]
    heard = [word for word in words if word.voice is not None]

    def inside(segment):
        return [word for word in heard if segment.char_start <= word.char_start and word.char_end <= segment.char_end]
    cuts = [word.char_start for segment in segments_of(text)
            for before, word in itertools.pairwise(inside(segment)) if word.voice != before.voice]
    return [(line, next((word.voice for word in inside(line)), None)) for line in segments_of(text, words, cuts=cuts)]
