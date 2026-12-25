"""The voice half of a run: recordings of the dictations made elsewhere (README.md says how), the small room they may be
heard in, and how many words the engine wrote otherwise. Standard library only; nothing is made or sent here."""
from __future__ import annotations

import math
import random
import re
import wave
from array import array
from itertools import repeat
from operator import add, mul

RATE = 16_000  # what the app records: 16 kHz, one channel, 16 bits
# the room of the voice test of November 2026: its echoes (seconds after the voice, how loud beside it), and how many
# decibels its steady noise lies under the voice
ECHOES = ((0.019, 0.38), (0.037, 0.26), (0.061, 0.17), (0.089, 0.11), (0.127, 0.07))
NOISE_DB = 20
PEAK = 0.89  # the loudest sample after both, of the most a sample can be


def recording(path) -> bytes:
    """The samples of the WAV file ``path``; ValueError unless they are as the app records them."""
    with wave.open(str(path), 'rb') as held:
        if (held.getframerate(), held.getnchannels(), held.getsampwidth()) != (RATE, 1, 2):
            raise ValueError(f'{path.name} is not a recording of 16 kHz, one channel and 16 bits')
        return held.readframes(held.getnframes())


def _loudness(sound) -> float:
    """The mean loudness of ``sound`` where somebody speaks: over a fiftieth of its loudest sample."""
    least = max(map(abs, sound), default=0) / 50
    spoken = [one * one for one in sound if abs(one) > least]
    return math.sqrt(sum(spoken) / len(spoken)) if spoken else 0.0


def in_a_room(samples, seed) -> bytes:
    """``samples`` as they sound in a small room with steady noise; the same ``seed`` makes the same noise."""
    voice = array('h', samples)
    count, sound = len(voice), array('d', voice)
    for after, loud in ECHOES:
        late = round(after * RATE)
        sound[late:] = array('d', map(add, sound[late:], map(mul, voice[:max(0, count - late)], repeat(loud))))
    chance = random.Random(seed)
    raw = array('d', (chance.gauss(0, 1) for _ in range(count + 2)))
    noise = array('d', (raw[at] / 4 + raw[at + 1] / 2 + raw[at + 2] / 4 for at in range(count)))
    scale = _loudness(sound) / 10 ** (NOISE_DB / 20) / (math.sqrt(sum(map(mul, noise, noise)) / max(1, count)) or 1)
    sound = array('d', map(add, sound, map(mul, noise, repeat(scale))))
    down = min(1, PEAK * 32767 / (max(map(abs, sound), default=0) or 1))
    return array('h', (round(one * down) for one in sound)).tobytes()


def words_apart(said, heard) -> tuple:
    """(how many words of ``heard`` are wrong, left out or put in beside ``said``, how many ``said`` holds): the word
    count of a speech test, capitals and punctuation aside. A number written another way counts as wrong, so this is the
    most that was misheard; what it means to a doctor is the ear's to say (judge.EAR)."""
    said, heard = (re.findall(r"[a-z0-9]+(?:['.][a-z0-9]+)*", text.lower()) for text in (said, heard))
    row = list(range(len(heard) + 1))
    for number, word in enumerate(said, 1):
        before, row[0] = row[0], number
        for at, other in enumerate(heard, 1):
            before, row[at] = row[at], min(before + (word != other), row[at] + 1, row[at - 1] + 1)
    return row[-1], len(said)
